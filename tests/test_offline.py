import json,os,sys,tempfile,threading,unittest,urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from airlab_catalog import Catalogue,safe_id,validate_uris
from airlab_offline import prepare_all
from airlab_import import load_model
from airlab_scene import Scene,Renderer
from airlab_models import build_models
from airlab_library_ui import LibraryAirLab
from test_library import fixture,ENTRY


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.cat=Catalogue(self.root/'cache');self.raw=fixture(self.root/'model.glb').read_bytes()
        self.entry=dict(ENTRY,download='direct',download_url='https://example.org/model.glb',groups=[['plants','plant_cells']])

    def test_bulk_verified_permanent_offline_and_resume(self):
        with patch('airlab_catalog.http_bytes',return_value=self.raw):r=prepare_all(self.cat,[self.entry],delay=0)
        self.assertTrue(r['complete']);self.assertTrue(self.cat.offline_ready(self.entry))
        self.cat.prune(self.root/'unrelated',budget=0)
        self.assertTrue(self.cat.has_cached(self.entry))
        with patch('airlab_catalog.http_bytes',side_effect=AssertionError('Must use disk')):
            r=prepare_all(self.cat,[self.entry],delay=0);m=load_model(self.cat.obtain(self.entry),self.entry)
        self.assertTrue(r['complete']);self.assertGreater(m.triangle_count,0)

    def test_failure_not_ready_and_following_model_continues(self):
        bad=dict(self.entry,id='test:bad')
        with patch('airlab_catalog.http_bytes',side_effect=[b'no mesh',self.raw]):r=prepare_all(self.cat,[bad,self.entry],delay=0)
        self.assertFalse(r['complete']);self.assertEqual(r['failed'],1);self.assertEqual(r['ready'],1)
        self.assertFalse(self.cat.offline_ready(bad));self.assertTrue(self.cat.offline_ready(self.entry))
        self.assertEqual(json.loads((self.cat.cache/'download_report.json').read_text())['failed'],1)

    def test_no_token_does_not_attempt_sketchfab_and_builtin_is_ready(self):
        sk=dict(self.entry,id='sketchfab:fake',provider='Sketchfab',uid='fake',download='account')
        builtin=next(e for e in self.cat.seed['items'] if e['download']=='builtin')
        with patch.dict(os.environ,{'SKETCHFAB_API_TOKEN':'','SKETCHFAB_OAUTH_TOKEN':''}),patch('airlab_catalog.http_bytes',side_effect=AssertionError('No network')):
            r=prepare_all(self.cat,[sk,builtin],delay=0)
        self.assertEqual(r['failed'],1);self.assertEqual(r['ready'],1);self.assertIn('token missing',r['results'][0]['reason'])

    def test_stop_after_current_and_resume(self):
        stop=threading.Event();other=dict(self.entry,id='test:next')
        def progress(r):
            if r['processed']==1:stop.set()
        with patch('airlab_catalog.http_bytes',return_value=self.raw):r=prepare_all(self.cat,[self.entry,other],progress,stop,0)
        self.assertTrue(r['cancelled']);self.assertEqual(r['processed'],1)
        with patch('airlab_catalog.http_bytes',return_value=self.raw) as fetch:r=prepare_all(self.cat,[self.entry,other],delay=0)
        self.assertTrue(r['complete']);self.assertEqual(fetch.call_count,1)

    def test_rate_limit_stops_provider_requests_without_exposing_url(self):
        with patch('airlab_catalog.http_bytes',side_effect=urllib.error.HTTPError('https://example.org/?secret=private',429,'Too many',{},None)) as fetch:
            r=prepare_all(self.cat,[self.entry,dict(self.entry,id='test:next')],delay=0)
        self.assertEqual(fetch.call_count,1);self.assertEqual(r['failed'],2);self.assertNotIn('secret',json.dumps(r))

    def test_search_models_remain_in_category_after_restart(self):
        self.cat.remember([self.entry],'plants','plant_cells');self.cat.remember([self.entry],'human','cells')
        fresh=Catalogue(self.cat.cache)
        for c,g in [('plants','plant_cells'),('human','cells')]:self.assertIn(self.entry['id'],[e['id'] for e in fresh.initial(c,g)])
        self.assertEqual(sum(e['id']==self.entry['id'] for e in fresh.all_entries()),1)

    def test_external_buffer_missing_and_corruption_detected(self):
        import trimesh,io,zipfile
        files=trimesh.Scene(trimesh.creation.box()).export(file_type='gltf')
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:
            for name,content in files.items():z.writestr(name,content)
        with patch('airlab_catalog.http_bytes',return_value=data.getvalue()):prepare_all(self.cat,[self.entry],delay=0)
        folder=self.cat.cache/safe_id(self.entry['id']);buffer=next(folder.glob('*.bin'));buffer.write_bytes(b'corrupt')
        with patch('airlab_catalog.http_bytes',return_value=data.getvalue()) as fetch:prepare_all(self.cat,[self.entry],delay=0)
        self.assertEqual(fetch.call_count,1)
        buffer.unlink()
        with self.assertRaisesRegex(ValueError,'missing'):validate_uris(next(folder.glob('*.gltf')))

    def test_download_cli_never_opens_camera_or_renderer(self):
        import airlab
        report={'complete':True,'cancelled':False,'ready':119,'failed':0,'total':119}
        with patch('airlab_offline.prepare_all',return_value=report),patch.object(airlab,'Renderer',side_effect=AssertionError('No GPU')),patch.object(airlab.cv2,'VideoCapture',side_effect=AssertionError('No webcam')):
            self.assertEqual(airlab.main(['--download-all','--cache',str(self.cat.cache)]),0)

    def test_imported_rotation_gesture_mouse_auto_and_render(self):
        model=load_model(self.root/'model.glb',self.entry);scene=Scene(build_models())
        r=Renderer(.5);self.addCleanup(r.close)
        app=LibraryAirLab(scene,r,self.root/'notes.json',self.cat);self.addCleanup(app.close);app.install_model(model)
        def hand(x,y):return SimpleNamespace(key='R',tip=np.array([x,y],float),pinch_point=np.array([x,y],float),pinch=True,pointing=False,gesture='None')
        yaw=scene.yaw;pitch=scene.pitch
        app.update([hand(600,300)],0);app.update([hand(640,325)],.1)
        self.assertNotEqual(scene.yaw,yaw);self.assertNotEqual(scene.pitch,pitch)
        yaw=scene.yaw
        app.mouse(cv2.EVENT_LBUTTONDOWN,620,350,0);app.mouse(cv2.EVENT_MOUSEMOVE,680,370,0);app.mouse(cv2.EVENT_LBUTTONUP,680,370,0)
        self.assertNotEqual(scene.yaw,yaw)
        app.update([],1);app.activate('auto_rotate');yaw=scene.yaw;app.frame(.1,1)
        self.assertGreater(scene.yaw,yaw)
        app.mode='Write';yaw=scene.yaw;app.frame(.1,1.1);self.assertEqual(scene.yaw,yaw)
        app.mode='Explore';app.update([hand(600,300)],2);yaw=scene.yaw;app.frame(.1,2);self.assertEqual(scene.yaw,yaw)
        bg=np.zeros((720,1280,3),np.uint8);scene.pitch=.3;scene.yaw=0
        front=r.render(scene,bg);scene.yaw=np.pi/2;side=r.render(scene,bg);scene.yaw=2*np.pi;full=r.render(scene,bg)
        self.assertGreater(np.mean(np.abs(front.astype(float)-side.astype(float))),.1)
        self.assertLess(np.mean(np.abs(front.astype(float)-full.astype(float))),.01)

    def test_ready_only_filter_excludes_undownloaded_entries(self):
        app=LibraryAirLab(Scene(build_models()),None,self.root/'notes.json',self.cat);self.addCleanup(app.close)
        app.library_action('lib:ready');self.assertTrue(app.items)
        self.assertTrue(all(e['download']=='builtin' for e in app.items))

if __name__=='__main__':unittest.main()
