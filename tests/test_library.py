import io,json,os,struct,sys,tempfile,unittest,zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from airlab_catalog import Catalogue,CATEGORIES,safe_extract,validate_uris,sketchfab_search,sketchfab_auth,relevant_model
from airlab_import import load_model
from airlab_models import build_models
from airlab_scene import Scene,Renderer
from airlab_library_ui import LibraryAirLab


def fixture(path):
    import trimesh
    s=trimesh.Scene()
    a=trimesh.creation.icosphere(subdivisions=1,radius=.3);a.visual.vertex_colors=[240,50,30,255]
    b=trimesh.creation.box(extents=[.3,.4,.3]);b.visual.vertex_colors=[30,220,80,255]
    s.add_geometry(a,node_name='Nucleus',geom_name='Nucleus')
    t=np.eye(4);t[0,3]=.7;s.add_geometry(b,node_name='Membrane',geom_name='Membrane',transform=t)
    path.write_bytes(s.export(file_type='glb'));return path

ENTRY={'id':'test:two','name':'Two part fixture','provider':'Test','author':'Tester','license':'CC0','source':''}

class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.catalogue=Catalogue(self.root/'cache');self.scene=Scene(build_models());self.app=LibraryAirLab(self.scene,None,self.root/'notes.json',self.catalogue);self.addCleanup(self.app.close)

    def test_swipe_left_goes_back_and_right_goes_forward(self):
        from airlab_tracking import Hand
        def hand(x,**kw):
            p=np.array([x,380.]);v=dict(pinch=False,pointing=False,gesture='Open_Palm');v.update(kw)
            return Hand('Right',p,p,p,40.,v['pinch'],v['pointing'],False,v['gesture'],p)
        def sweep(a,b,t0,seconds=.3,**kw):
            for i in range(11):self.app.update([hand(a+(b-a)*i/10,**kw)],t0+seconds*i/10)
            self.app.track_page(t0+seconds+.5)
        app=self.app;app.track_page(0.)
        app.library_action('cat:human');app.track_page(.1)
        app.library_action('lib:close');app.track_page(.2)   # back in the plant cell model
        keys=[p['key'] for p in app.pages];self.assertEqual(len(keys),3)
        sweep(900,400,1.,seconds=1.5);self.assertEqual(app.page_index,2)          # slow: ignored
        sweep(900,400,4.,pointing=True,gesture=None);self.assertEqual(app.page_index,2)  # pointing: ignored
        sweep(900,400,6.);self.assertEqual(app.current_page()['key'],keys[1])     # swipe left: back
        sweep(400,900,6.9);self.assertEqual(app.current_page()['key'],keys[1])    # swinging back: ignored
        sweep(400,900,10.);self.assertEqual(app.current_page()['key'],keys[2])    # swipe right: forward
        sweep(400,900,13.);self.assertEqual(app.page_index,2);self.assertIn('Nothing to go forward',app.message)
        app.handle_key(ord('['));app.track_page(20.);self.assertEqual(app.current_page()['key'],keys[1])

    def test_categories_and_real_seed_metadata(self):
        self.assertEqual([c[1] for c in CATEGORIES],['Plants','Human Body','Animals','Environment','Chemistry','Physics & Space'])
        items=self.catalogue.seed['items'];self.assertGreater(len(items),75)
        self.assertEqual(len(items),len({e['id'] for e in items}))
        for e in items:
            self.assertTrue(e['license']);self.assertTrue(e['author'])
            if e['provider']!='AirLab':self.assertTrue(e['source'].startswith('https://'))

    def test_hierarchical_navigation_resets_scroll(self):
        self.app.scroll_library(10);self.assertGreater(self.app.item_scroll,0)
        self.app.library_action('cat:human');self.assertEqual(self.app.item_scroll,0);self.assertEqual(self.app.group,'cells')
        self.app.library_action('group:heart');self.assertTrue(all(['human','heart'] in e['groups'] for e in self.app.items))

    def test_scroll_clamps_both_ends(self):
        self.app.scroll_library(999);self.assertEqual(self.app.item_scroll,len(self.app.items)-4)
        self.app.scroll_library(-999);self.assertEqual(self.app.item_scroll,0)

    def test_library_gesture_scroll_does_not_rotate_model(self):
        def hand(y,pinch=True):return SimpleNamespace(key='Right',tip=np.array([600.,y]),pinch_point=np.array([600.,y]),pinch=pinch,pointing=not pinch)
        yaw=self.scene.yaw
        self.app.update([hand(550)],0);self.app.update([hand(320)],.1);self.app.update([hand(320,False)],.2)
        self.assertGreater(self.app.item_scroll,0);self.assertEqual(self.scene.yaw,yaw)

    def test_builtin_load_requires_no_network(self):
        self.app.chosen='builtin:plant'
        with patch('airlab_catalog.http_bytes',side_effect=AssertionError('No network')):self.app.library_action('lib:load')
        self.assertFalse(self.app.library_open);self.assertEqual(self.scene.model.id,'plant')

    def test_missing_auth_is_clear_and_never_downloads(self):
        e=next(e for e in self.app.items if e['provider']=='Sketchfab');self.app.chosen=e['id']
        with patch.dict(os.environ,{'SKETCHFAB_API_TOKEN':'','SKETCHFAB_OAUTH_TOKEN':''}):self.app.library_action('lib:load')
        self.assertIn('token',self.app.library_message);self.assertIsNone(self.app.job)

    def test_search_filters_licenses_and_obvious_false_matches(self):
        source={'name':'Plant Cell','uid':'abc','license':{'label':'CC Attribution'},'viewerUrl':'https://sketchfab.com/3d-models/abc','user':{'displayName':'Author'},'tags':[]}
        denied=dict(source,uid='def',license={'label':'CC Attribution-NoDerivs'})
        rock=dict(source,uid='ghi',name='Rock Hand Painted Cell Shading',tags=[{'name':'plant'}])
        with patch('airlab_catalog.http_json',return_value={'results':[source,denied,rock],'cursors':{'next':'24'}}):d=sketchfab_search('plant cell')
        self.assertEqual(len(d['items']),1);self.assertEqual(d['cursor'],'24');self.assertIn('by/4.0',d['items'][0]['license_url'])

    def test_offline_search_uses_explicit_cache_flag(self):
        result={'items':[],'cursor':None,'query':'leaf'}
        with patch('airlab_catalog.sketchfab_search',return_value=result):self.catalogue.search('Sketchfab','leaf')
        with patch('airlab_catalog.sketchfab_search',side_effect=OSError('offline')):d=self.catalogue.search('Sketchfab','leaf')
        self.assertTrue(d['cached'])

    def test_zip_escape_and_expansion_guard(self):
        for filename in ['../../escape.txt','/absolute.txt','..\\escape.txt']:
            raw=io.BytesIO()
            with zipfile.ZipFile(raw,'w') as z:z.writestr(filename,'bad')
            with self.assertRaises(ValueError):safe_extract(raw.getvalue(),self.root/'zip')
        self.assertFalse((self.root/'escape.txt').exists())

    def test_external_gltf_uri_is_rejected(self):
        for uri in ['../../private.bin','https://example.org/file.bin','file:///private.bin','%2e%2e/private.bin']:
            p=self.root/'scene.gltf';p.write_text(json.dumps({'asset':{'version':'2.0'},'buffers':[{'uri':uri}]}))
            with self.assertRaises(ValueError):validate_uris(p)

    def test_transforms_colors_names_and_capabilities_survive_import(self):
        model=load_model(fixture(self.root/'fixture.glb'),ENTRY)
        self.assertEqual(len(model.parts),2);self.assertTrue(model.capabilities['separate']);self.assertFalse(model.capabilities['cutaway'])
        self.assertEqual({p.name for p in model.parts},{'Nucleus','Membrane'})
        self.assertGreater(np.linalg.norm(np.array(model.parts[0].center)-model.parts[1].center),.5)
        self.assertTrue(all(p.mesh.colors is not None for p in model.parts));self.assertEqual(model.attribution['author'],'Tester')

    def test_external_notes_survive_restart_before_model_is_loaded(self):
        m=load_model(fixture(self.root/'fixture.glb'),ENTRY);self.app.install_model(m)
        self.scene.add_note({'kind':'label','part':m.parts[0].id,'points':[[0,0,0]]});self.scene.save(self.app.notes_path)
        fresh=Scene(build_models());fresh.load(self.app.notes_path)
        self.assertEqual(len(fresh.notes[m.id]),1)
        self.assertEqual(fresh.notes[m.id][0]['part'],m.parts[0].id)

    def test_one_external_model_resident_and_previous_notes_kept(self):
        m=load_model(fixture(self.root/'fixture.glb'),ENTRY);self.app.install_model(m)
        self.scene.add_note({'kind':'label','part':m.parts[0].id,'points':[[0,0,0]]})
        other=load_model(self.root/'fixture.glb',dict(ENTRY,id='test:other'));self.app.install_model(other)
        self.assertEqual(len(self.scene.models),5);self.assertEqual(len(self.scene.notes[m.id]),1)

    def test_unsupported_cutaway_cannot_be_triggered(self):
        m=load_model(fixture(self.root/'fixture.glb'),ENTRY);self.app.install_model(m);self.app.activate('cut')
        self.assertFalse(self.scene.open);self.assertIn('no prepared cutaway',self.app.message)

    def test_cached_sketchfab_model_loads_without_credentials(self):
        raw=fixture(self.root/'fixture.glb').read_bytes()
        entry=next(e for e in self.app.items if e['provider']=='Sketchfab')
        with patch.dict(os.environ,{'SKETCHFAB_API_TOKEN':'test-secret','SKETCHFAB_OAUTH_TOKEN':''}),patch('airlab_catalog.http_json',return_value={'glb':{'url':'https://assets.example/model.glb','size':len(raw)}}),patch('airlab_catalog.http_bytes',return_value=raw):self.catalogue.obtain(entry)
        self.app.chosen=entry['id']
        with patch.dict(os.environ,{'SKETCHFAB_API_TOKEN':'','SKETCHFAB_OAUTH_TOKEN':''}),patch('airlab_catalog.http_bytes',side_effect=AssertionError('Offline load must not use the network')):
            self.app.library_action('lib:load');self.assertIsNotNone(self.app.job)
            self.app.job.result(timeout=5);self.app.poll_jobs()
        self.assertFalse(self.app.library_open);self.assertEqual(self.scene.model.id,entry['id'])

    def test_redirect_never_forwards_token_to_another_host(self):
        import urllib.request
        from airlab_catalog import AssetRedirect
        req=urllib.request.Request('https://api.sketchfab.com/v3/models/a/download',headers={'Authorization':'Token test-secret'})
        redirected=AssetRedirect().redirect_request(req,None,302,'Moved',{},'https://assets.example/scene.glb')
        self.assertIsNone(redirected.get_header('Authorization'))
        with self.assertRaises(ValueError):AssetRedirect().redirect_request(req,None,302,'Moved',{},'http://assets.example/scene.glb')

    def test_draco_compressed_glb_decodes_actual_positions(self):
        import DracoPy
        vertices=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],dtype=np.float64)
        faces=np.array([[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]],dtype=np.uint32)
        binary=DracoPy.encode(vertices,faces);decoded=DracoPy.decode(binary)
        attr=next(a['unique_id'] for a in decoded.attributes if a['attribute_type']==0)
        document={'asset':{'version':'2.0'},'buffers':[{'byteLength':len(binary)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(binary)}],
          'accessors':[{'componentType':5126,'count':len(decoded.points),'type':'VEC3','min':[-1,-1,-1],'max':[1,1,1]},{'componentType':5125,'count':decoded.faces.size,'type':'SCALAR'}],
          'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1,'extensions':{'KHR_draco_mesh_compression':{'bufferView':0,'attributes':{'POSITION':attr}}}}]}],
          'nodes':[{'mesh':0,'name':'Compressed mesh'}],'scenes':[{'nodes':[0]}],'scene':0,'extensionsUsed':['KHR_draco_mesh_compression']}
        raw=json.dumps(document).encode();raw+=b' '*((-len(raw))%4);binary+=b'\0'*((-len(binary))%4)
        payload=struct.pack('<III',0x46546c67,2,28+len(raw)+len(binary))+struct.pack('<II',len(raw),0x4e4f534a)+raw+struct.pack('<II',len(binary),0x004e4942)+binary
        path=self.root/'compressed.glb';path.write_bytes(payload)
        model=load_model(path,ENTRY);self.assertEqual(model.triangle_count,8)
        self.assertGreater(float(np.ptp(model.parts[0].mesh.vertices[:,0])),2.)

    def test_imported_gpu_colors_and_release(self):
        m=load_model(fixture(self.root/'fixture.glb'),ENTRY);self.app.install_model(m);r=Renderer(.5)
        try:
            image=r.render(self.scene,np.zeros((720,1280,3),np.uint8))
            self.assertGreater(np.count_nonzero(image[:,:,2]>image[:,:,1]*1.4),100)
            self.assertGreater(np.count_nonzero(image[:,:,1]>image[:,:,2]*1.4),100)
            self.assertTrue(r.meshes);r.clear_meshes();self.assertFalse(r.meshes);self.assertFalse(r.mesh_resources)
        finally:r.close()

    def test_direct_download_caches_and_token_stays_off_cdn(self):
        raw=fixture(self.root/'fixture.glb').read_bytes();entry=dict(ENTRY,provider='Sketchfab',uid='abc')
        with patch.dict(os.environ,{'SKETCHFAB_API_TOKEN':'test-secret','SKETCHFAB_OAUTH_TOKEN':''}),patch('airlab_catalog.http_json',return_value={'glb':{'url':'https://assets.example/scene.glb','size':len(raw)}}) as api,patch('airlab_catalog.http_bytes',return_value=raw) as download:
            path=self.catalogue.obtain(entry);self.assertTrue(path.exists());self.assertIn('Authorization',api.call_args.args[1])
            self.assertEqual(download.call_args.args,('https://assets.example/scene.glb',))
        with patch('airlab_catalog.http_bytes',side_effect=AssertionError('Cached asset must not download')):self.assertEqual(path,self.catalogue.obtain(entry))
        receipts=list(self.catalogue.cache.rglob('receipt.json'));self.assertNotIn('test-secret',receipts[0].read_text())

if __name__=='__main__':unittest.main()
