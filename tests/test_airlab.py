"""Run: python -m unittest discover -s tests -v"""
import tempfile, unittest, sys, json, io, zipfile
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from airlab_models import build_models,Part,Model,ellipsoid
from airlab_scene import Scene,Renderer
from airlab_app import AirLab

MODELS=build_models()
def hand(x=600,y=370,key='Right',pinch=False,pointing=False,palm=False):
    return SimpleNamespace(key=key,tip=np.array([x,y],float),pinch_point=np.array([x,y],float),palm=np.array([x,y],float),pinch=pinch,pointing=pointing,gesture='Open_Palm' if palm else None)

class Interactions(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.scene=Scene(MODELS);self.app=AirLab(self.scene,None,Path(self.tmp.name)/'notes.json')

    def test_incomplete_cached_model_is_replaced_only_with_valid_archive(self):
        from airlab_tracking import ensure_model
        path=Path(self.tmp.name)/'model.task';path.write_bytes(b'partial download')
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('hand_landmarker.task',b'fixture')
            z.writestr('hand_gesture_recognizer.task',b'fixture')
        payload=stream.getvalue()
        with patch('airlab_tracking.urllib.request.urlopen',return_value=io.BytesIO(payload)):
            ensure_model(path)
        self.assertEqual(path.read_bytes(),payload)
        with patch('airlab_tracking.urllib.request.urlopen',side_effect=AssertionError('Valid cache should not download')):
            ensure_model(path)
        path.write_bytes(b'old incomplete file')
        with patch('airlab_tracking.urllib.request.urlopen',return_value=io.BytesIO(b'bad transfer')):
            with self.assertRaises(RuntimeError):ensure_model(path)
        self.assertEqual(path.read_bytes(),b'old incomplete file')
        self.assertFalse(path.with_suffix('.download').exists())

    def test_all_four_meshes_finite_and_indexed(self):
        self.assertEqual(len(MODELS),4)
        for m in MODELS:
            self.assertIn(m.answer,[p.id for p in m.parts])
            self.assertEqual(len(m.parts),len({p.id for p in m.parts}))
            for p in m.parts:
                self.assertTrue(np.isfinite(p.mesh.vertices).all());self.assertEqual(p.mesh.indices.size%3,0)
                self.assertLess(p.mesh.indices.max(),len(p.mesh.vertices));self.assertGreaterEqual(p.mesh.indices.min(),0)

    def test_rotation_and_pitch_bound(self):
        self.app.update([hand(pinch=True)],0)
        yaw=self.scene.yaw
        for i in range(1,20):self.app.update([hand(600+i*5,370+i*3,pinch=True)],i/30)
        self.assertGreater(self.scene.yaw,yaw);self.assertLessEqual(self.scene.pitch,1.35)

    def test_tracking_gap_does_not_jump_rotation(self):
        self.app.update([hand(pinch=True)],0);yaw=self.scene.yaw
        self.app.update([],0.1);self.app.update([hand(900,pinch=True)],.4)
        self.assertEqual(self.scene.yaw,yaw)

    def test_changed_owner_does_not_jump_rotation(self):
        self.app.update([hand(pinch=True)],0);yaw=self.scene.yaw
        self.app.update([hand(900,key='Left',pinch=True)],.04)
        self.assertEqual(self.scene.yaw,yaw)

    def test_two_pinches_zoom_and_clamp(self):
        self.app.update([hand(500,key='Left',pinch=True),hand(700,pinch=True)],0)
        self.app.update([hand(400,key='Left',pinch=True),hand(800,pinch=True)],.05)
        self.assertAlmostEqual(self.scene.zoom,2)
        self.app.update([hand(100,key='Left',pinch=True),hand(1100,pinch=True)],.1)
        self.assertEqual(self.scene.zoom,2.2)
        self.assertEqual(self.scene.index,0)

    def test_two_palms_separate_and_assemble(self):
        self.app.update([hand(480,key='Left',palm=True),hand(740,palm=True)],0)
        self.app.update([hand(320,key='Left',palm=True),hand(900,palm=True)],.05)
        self.assertAlmostEqual(self.scene.target_explode,1)
        self.app.update([hand(490,key='Left',palm=True),hand(730,palm=True)],.1)
        self.assertEqual(self.scene.target_explode,0)

    def test_dwell_fires_once_until_leaving(self):
        # Cutaway starts enabled; a continuous hold toggles it once only.
        for t in np.arange(0,3,.05):self.app.update([hand(520,632,pointing=True)],t)
        self.assertFalse(self.scene.open)
        self.app.update([],3.1)
        for t in np.arange(3.2,4.2,.05):self.app.update([hand(520,632,pointing=True)],t)
        self.assertTrue(self.scene.open)

    def test_pinch_click_fires_once(self):
        self.app.update([hand(520,632,pinch=True)],0)
        self.assertFalse(self.scene.open)
        self.app.update([hand(520,632,pinch=True)],.1)
        self.assertFalse(self.scene.open)

    def test_write_needs_selected_part(self):
        self.app.activate('write');self.assertEqual(self.app.mode,'Explore')

    def test_writing_short_gap_is_continuous(self):
        self.app.activate('part:nucleus');self.app.activate('write')
        for i in range(5):self.app.update([hand(580+i*5,370,pointing=True)],i*.04)
        self.app.update([],.24);self.assertIsNotNone(self.app.stroke)
        self.app.update([hand(607,371,pointing=True)],.32)
        self.assertEqual(len(self.scene.annotations),0)
        self.app.update([],.7)
        self.assertEqual(len(self.scene.annotations),1)
        self.assertGreater(len(self.scene.annotations[0]['points']),5)

    def test_second_hand_does_not_take_over_a_short_pen_gap(self):
        self.app.activate('part:nucleus');self.app.activate('write')
        self.app.update([hand(540,350,pointing=True)],0)
        self.app.update([hand(560,360,pointing=True)],.05)
        self.app.update([hand(650,350,key='Left',pointing=True)],.15)
        self.assertEqual(self.app.stroke_owner,'Right')
        self.assertEqual(len(self.scene.annotations),0)
        self.app.update([hand(570,360,pointing=True)],.25)
        self.assertEqual(self.app.stroke_owner,'Right')

    def test_distant_reappearance_starts_new_stroke(self):
        self.app.activate('part:nucleus');self.app.activate('write')
        self.app.update([hand(540,350,pointing=True)],0)
        self.app.update([hand(560,360,pointing=True)],.05)
        self.app.update([hand(850,500,pointing=True)],.15)
        self.assertEqual(len(self.scene.annotations),1)
        self.assertEqual(len(self.app.stroke['points']),1)

    def test_note_moves_with_part_rotation_zoom_explosion(self):
        part=self.scene.parts['nucleus'];self.scene.selected=part.id
        self.app.activate('write');self.app.pen([600,400],'Right',0);self.app.pen([620,400],'Right',.05);self.app.finish_stroke()
        points=np.array(self.scene.annotations[0]['points']);before,_=self.scene.project(points,part)
        self.scene.yaw=.9;self.scene.zoom=1.4;self.scene.explode=.7
        after,_=self.scene.project(points,part)
        self.assertGreater(np.linalg.norm(after-before),40)
        self.assertTrue(np.allclose(points,self.scene.annotations[0]['points']))
        # Screen->local plane round trip at a transformed pose.
        p=self.scene.ink_point([620,400],part,.3);screen,_=self.scene.project([p],part)
        np.testing.assert_allclose(screen[0],[620,400],atol=1e-8)

    def test_bottom_toolbar_is_reachable_and_holds_are_quick(self):
        from airlab_tracking import screen_point
        # The reach box maps to the whole screen; the bottom toolbar needs the fingertip
        # only about two thirds of the way down the camera picture, not at its edge.
        np.testing.assert_allclose(screen_point(.10,.06),[0,0]);np.testing.assert_allclose(screen_point(.90,.72),[1280,720])
        self.assertGreater(screen_point(.5,.68)[1],634)
        # Overshooting the bottom edge still targets the toolbar button below the cursor.
        self.app.update([hand(400,900,pointing=True)],0.)
        self.assertEqual(self.app.cursor[1],719)
        # A steady point fires a toolbar button within 0.4 s at the 20 Hz detection rate.
        from airlab_controls import GesturePointer
        self.app.selection.reset();self.app.pointer=GesturePointer();t=0.;fired=None
        while fired is None and t<1:
            self.app.update([hand(400,634,pointing=True)],t)
            if self.app.selection.latched:fired=t
            t+=.05
        self.assertIsNotNone(fired);self.assertLess(fired,.4)

    def test_every_part_of_every_model_gets_a_label(self):
        from airlab_app import BG
        drawn=[]
        with patch('airlab_app.text',side_effect=lambda image,value,*a,**k:drawn.append(str(value))):
            for i,model in enumerate(MODELS):
                self.app.activate(f'model:{i}');drawn.clear()
                self.app.draw_part_labels(np.full((720,1280,3),BG,np.uint8))
                self.assertEqual(sorted(drawn),sorted(p.name for p in model.parts),model.id)
            # Hidden while a challenge is unanswered, and after the toggle.
            self.app.activate('challenge');drawn.clear();self.app.draw_part_labels(np.zeros((720,1280,3),np.uint8))
            self.assertEqual(drawn,[])
            self.app.activate('challenge');self.app.activate('labels');self.assertFalse(self.app.show_labels)
            self.app.draw_part_labels(np.zeros((720,1280,3),np.uint8));self.assertEqual(drawn,[])

    def test_save_reload_and_per_model_undo(self):
        self.app.select('nucleus');self.app.activate('label')
        self.app.activate('model:2');self.app.select('lv');self.app.activate('label')
        self.app.activate('model:0');self.app.activate('undo')
        self.assertEqual(self.scene.annotations,[]);self.assertEqual(len(self.scene.notes['heart']),1)
        self.scene.save(self.app.notes_path);new=Scene(MODELS);new.load(self.app.notes_path)
        self.assertEqual(self.scene.notes,new.notes)

    def test_bad_note_is_rejected_without_partial_load(self):
        data={'format':'airlab-notes','version':1,'models':{'plant':[{'kind':'ink','part':'nucleus','points':[[0,float('nan'),0]]}]}}
        self.app.notes_path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):self.scene.load(self.app.notes_path)
        self.assertEqual(self.scene.annotations,[])

    def test_challenge_right_and_wrong(self):
        self.app.activate('challenge');self.app.select('nucleus');self.assertFalse(self.app.completed)
        self.app.select('mitochondria');self.assertTrue(self.app.completed)

    def test_ray_picks_front_surface_not_hidden_part(self):
        self.scene.yaw=self.scene.pitch=0;self.scene.open=False
        hit=self.scene.pick([610,368]);self.assertEqual(hit[0],'wall')
        self.scene.open=True;hit=self.scene.pick([610,368]);self.assertIsNotNone(hit);self.assertNotEqual(hit[0],'wall')

    def test_ray_picking_matches_projection_across_poses(self):
        lone=Part('ball','Ball','',(.8,.3,.2),(0,0,0),(.4,.2,0),ellipsoid((.4,.5,.3)))
        scene=Scene([Model('test','Test','','','ball',[lone])]);rng=np.random.default_rng(812)
        for _ in range(50):
            scene.yaw=rng.uniform(-3,3);scene.pitch=rng.uniform(-1,1);scene.zoom=rng.uniform(.6,2);scene.explode=rng.uniform(0,1)
            point,_=scene.project([[0,0,0]],lone);hit=scene.pick(point[0]);self.assertEqual(hit[0],'ball')
            surface,_=scene.project([hit[1]],lone);np.testing.assert_allclose(surface,point,atol=1e-7)

    def test_model_switch_finishes_note_on_old_model(self):
        self.app.select('nucleus');self.app.activate('write');self.app.pen([550,350],'Right',0);self.app.pen([570,370],'Right',.05)
        self.app.activate('model:1');self.assertEqual(len(self.scene.notes['plant']),1);self.assertEqual(self.scene.annotations,[])

class RealRendering(unittest.TestCase):
    def test_four_models_and_cutaways_render_real_geometry(self):
        renderer=Renderer(.5)
        try:
            scene=Scene(MODELS);background=np.zeros((720,1280,3),np.uint8)
            for i in range(4):
                scene.switch(i);scene.open=False;a=renderer.render(scene,background)
                scene.open=True;b=renderer.render(scene,background)
                self.assertGreater(np.count_nonzero(np.any(a!=b,axis=2)),1000)
                self.assertGreater(np.count_nonzero(b),20000)
                scene.yaw+=.8;c=renderer.render(scene,background)
                self.assertGreater(np.count_nonzero(np.any(c!=b,axis=2)),1000)
        finally:renderer.close()

if __name__=='__main__':unittest.main()
