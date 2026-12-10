"""Optional integration: actual MediaPipe + OpenGL, simulated camera/sink.
Set AIRLAB_TEST_MODEL to a local gesture_recognizer.task before running tests.
This does not test a physical webcam, virtual-camera driver, or Discord.
"""
import os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

@unittest.skipUnless(os.environ.get('AIRLAB_TEST_MODEL'),'Set AIRLAB_TEST_MODEL for actual-model integration')
class Pipeline(unittest.TestCase):
    def test_actual_model_and_renderer_no_window_default(self):
        import airlab,pyvirtualcam
        class Capture:
            released=False
            def __init__(self,*a):pass
            def isOpened(self):return True
            def set(self,*a):pass
            def read(self):return True,np.full((360,640,3),80,np.uint8)
            def release(self):Capture.released=True
        class Sink:
            frames=0;closed=False;device='Simulated test sink'
            def __init__(self,**kw):self.kw=kw
            def __enter__(self):return self
            def __exit__(self,*a):Sink.closed=True
            def send(self,frame):
                assert frame.shape==(720,1280,3) and frame.dtype==np.uint8
                Sink.frames+=1
                if Sink.frames==12:raise KeyboardInterrupt
            def sleep_until_next_frame(self):pass
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(airlab,'MODEL_PATH',Path(os.environ['AIRLAB_TEST_MODEL'])),patch.object(airlab,'ensure_model',lambda:None),patch('airlab_catalog.Catalogue.thumbnail',return_value=None),patch.object(airlab.cv2,'VideoCapture',Capture),patch.object(pyvirtualcam,'Camera',Sink),patch.object(airlab.cv2,'imshow',side_effect=AssertionError('Default must not open a preview')),patch.object(airlab.cv2,'namedWindow',side_effect=AssertionError('Default must not open a window')):
                with self.assertRaises(KeyboardInterrupt):airlab.main(['--notes',str(Path(temp)/'notes.json')])
        self.assertEqual(Sink.frames,12);self.assertTrue(Sink.closed);self.assertTrue(Capture.released)
