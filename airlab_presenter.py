#!/usr/bin/env python3
"""AirLab Presenter — live face, hand gestures and the full 3D workspace.
Default: feed a virtual camera for Zoom or Discord, without a separate video window.
python airlab_presenter.py --preview-only    # local camera classroom mode
python airlab_presenter.py --mouse           # no camera, mouse-only exploration
See README.md for setup and gesture guide.
"""
import argparse
import airlab as existing_setup
from contextlib import ExitStack
from pathlib import Path
import os, sys, time
import cv2
import numpy as np
from airlab_models import build_models
from airlab_scene import Scene,Renderer,W,H
from airlab_library_ui import LibraryAirLab
from airlab_catalog import Catalogue
from airlab_import import load_model
from airlab_tracking import Hands,ensure_model,MODEL_PATH

# Uses the token already configured in airlab.py; no need to copy it.
SKETCHFAB_API_TOKEN = getattr(existing_setup,"SKETCHFAB_API_TOKEN","")


def arguments(argv=None):
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--preview-only',action='store_true',help='Local classroom window, no virtual camera')
    p.add_argument('--preview',action='store_true',help='Also show a local control window')
    p.add_argument('--mouse',action='store_true',help='No webcam or hand model; local mouse controls')
    p.add_argument('--camera',type=int,default=0)
    p.add_argument('--performance',choices=['light','balanced'],default='light')
    p.add_argument('--notes',type=Path,default=Path(__file__).resolve().with_name('airlab_notes.json'))
    p.add_argument('--self-view',choices=['normal','mirrored'],default='normal',help='Mirrored preflips outgoing virtual-camera image for a mirrored self-view; remote viewers then see reversed text')
    p.add_argument('--render-preview',type=Path,help='Render a still PNG without webcam or a window')
    p.add_argument('--cache',type=Path,default=Path(__file__).resolve().with_name('model_cache'))
    p.add_argument('--download-all',action='store_true',help='Download and validate the known catalogue, then exit; no webcam or virtual camera')
    p.add_argument('--start-in-model',action='store_true',help='Start in the model instead of the library')
    p.add_argument('--import-model',type=Path,help='Open a local GLB or glTF scene')
    p.add_argument('--model',choices=['plant','animal','heart','lungs'],default='plant')
    p.add_argument('--no-ai',action='store_true',help='Disable the local AI tutor')
    p.add_argument('--ai-model',default=os.environ.get('AIRLAB_AI_MODEL','llama3.2:latest'),help='Installed Ollama model name')
    return p.parse_args(argv)


class Presenter:
    """Compose the full workspace and an uncropped live camera in a 720p frame."""
    workspace=(16,100,928,522)
    camera=(960,100,304,228)
    edges=((0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
           (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),
           (15,16),(13,17),(0,17),(17,18),(18,19),(19,20))

    def __init__(self,app):
        self.app=app;self.camera_frame=None;self.landmarks=[];self.tracked_at=-100.

    def tracking(self,result,now):
        self.landmarks=[[(float(p.x),float(p.y)) for p in hand] for hand in result.hand_landmarks]
        self.tracked_at=now

    def mouse(self,event,x,y,flags,param=None):
        left,top,width,height=self.workspace
        inside=left<=x<left+width and top<=y<top+height
        if inside or event==cv2.EVENT_LBUTTONUP and self.app.mouse_down:
            ax=int(np.clip((x-left)*W/width,0,W-1));ay=int(np.clip((y-top)*H/height,0,H-1))
            self.app.mouse(event,ax,ay,flags,param)

    def frame(self,workspace,now):
        from airlab_app import BG,PANEL,TEXT,MUTED,MINT,GOLD,text,rect,wrap
        output=np.full((H,W,3),BG,np.uint8)
        text(output,'AIRLAB',22,43,.94,TEXT,2)
        text(output,'PRESENTER VIEW',211,40,.48,MINT)
        text(output,'Explore science with your hands',22,76,.46,MUTED)
        rect(output,(16,99,928,524),MINT,False)
        x,y,w,h=self.workspace
        output[y:y+h,x:x+w]=cv2.resize(workspace,(w,h),interpolation=cv2.INTER_AREA)
        x,y,w,h=self.camera
        rect(output,(x,y,w,492),PANEL)
        text(output,'YOU / LIVE CAMERA' if self.camera_frame is not None else 'CAMERA OFF',x+14,y-20,.47,MINT)
        if self.camera_frame is not None:
            frame=self.camera_frame;fh,fw=frame.shape[:2]
            factor=min(w/fw,h/fh);cw,ch=max(1,round(fw*factor)),max(1,round(fh*factor))
            ox,oy=x+(w-cw)//2,y+(h-ch)//2
            output[oy:oy+ch,ox:ox+cw]=cv2.resize(frame,(cw,ch),interpolation=cv2.INTER_AREA)
            if 0<=now-self.tracked_at<.25:
                for hand in self.landmarks:
                    points=[(int(np.clip(px,0,1)*(cw-1))+ox,int(np.clip(py,0,1)*(ch-1))+oy) for px,py in hand]
                    if len(points)!=21:continue
                    for a,b in self.edges:cv2.line(output,points[a],points[b],MINT,1,cv2.LINE_AA)
                    for p in points:cv2.circle(output,p,2,GOLD,-1,cv2.LINE_AA)
            text(output,'LIVE',x+10,y+h-10,.35,MINT)
        else:
            wrap(output,'Webcam appears here in gesture mode.',x+18,y+80,28,.43,MUTED,23)
        active=len(self.landmarks) if 0<=now-self.tracked_at<.25 else 0
        text(output,f'{active} hand'+('s' if active!=1 else '')+' tracked',x+14,y+h+30,.47,MINT)
        wrap(output,self.app.input_status,x+14,y+h+59,31,.40,TEXT,21)
        wrap(output,'Keep your face and both hands inside the camera view.',x+14,472,31,.39,MUTED,21)
        wrap(output,'Point to choose. Pinch to rotate. Finger zoom to resize.',x+14,540,32,.38,MUTED,20)
        text(output,'Your face, gestures and the 3D workspace are in the same video feed.',22,658,.46,TEXT)
        text(output,'Ctrl+C in the terminal: stop',22,690,.39,MUTED)
        return output


def main(argv=None):
    args=arguments(argv);cv2.setNumThreads(2)
    if SKETCHFAB_API_TOKEN.strip():os.environ['SKETCHFAB_API_TOKEN']=SKETCHFAB_API_TOKEN.strip()
    if args.download_all:
        from airlab_offline import prepare_all,summary
        import threading
        stop=threading.Event()
        try:
            report=prepare_all(Catalogue(args.cache),progress=lambda r:print(f"{r['processed']}/{r['total']} checked | {r['ready']} ready | {r['failed']} failed | {r['current']}",flush=True),stop=stop)
        except KeyboardInterrupt:
            stop.set();print('Stopped. Run the same command to resume.');return 130
        print(summary(report));return 0 if report['complete'] else 2
    models=build_models();scene=Scene(models);scene.switch([m.id for m in models].index(args.model))
    # A damaged file is not silently overwritten.
    try:scene.load(args.notes)
    except (OSError,ValueError,TypeError,KeyError) as exc:raise RuntimeError(f'Cannot load notes at {args.notes}: {exc}. Choose another --notes path or repair the file.') from exc
    local=args.preview or args.preview_only or args.mouse
    fps=24 if args.performance=='light' else 30
    detect_rate=12 if args.performance=='light' else 20
    with ExitStack() as resources:
        renderer=Renderer(.5 if args.performance=='light' and not args.render_preview else .75)
        resources.callback(renderer.close);app=LibraryAirLab(scene,renderer,args.notes,Catalogue(args.cache));resources.callback(app.close)
        if not args.no_ai:app.enable_tutor(args.ai_model)
        presenter=Presenter(app)
        if args.start_in_model:app.library_open=False
        if args.import_model:
            import hashlib
            if args.import_model.suffix.lower() not in ('.glb','.gltf'):raise ValueError('Import a GLB or glTF file')
            entry={'id':'local:'+hashlib.sha256(args.import_model.read_bytes()).hexdigest()[:24],'name':args.import_model.stem,'provider':'Local import','author':'User supplied','license':'Check original model license','source':''}
            app.install_model(load_model(args.import_model,entry))
        if args.render_preview:
            scene.explode=scene.target_explode=.25;scene.selected=scene.model.parts[min(3,len(scene.model.parts)-1)].id
            args.render_preview.parent.mkdir(parents=True,exist_ok=True)
            if not cv2.imwrite(str(args.render_preview),presenter.frame(app.frame(0,0),0)):raise RuntimeError('Could not write preview')
            print('Rendered',args.render_preview);return
        cap=recognizer=cam=None;reader=Hands();last_ts=-1
        if not args.mouse:
            import mediapipe as mp
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision
            ensure_model()
            recognizer=vision.GestureRecognizer.create_from_options(vision.GestureRecognizerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
                running_mode=vision.RunningMode.VIDEO,num_hands=2,min_hand_detection_confidence=.5,
                min_hand_presence_confidence=.5,min_tracking_confidence=.5))
            resources.callback(recognizer.close)
            cap=cv2.VideoCapture(args.camera,cv2.CAP_DSHOW) if os.name=='nt' else cv2.VideoCapture(args.camera)
            resources.callback(cap.release)
            if not cap.isOpened():raise RuntimeError('Webcam unavailable. Close another camera app or try --camera 1. Use --mouse to explore without it.')
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,360)
            cap.set(cv2.CAP_PROP_FPS,fps);cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
        if not (args.preview_only or args.mouse):
            import pyvirtualcam
            try:cam=resources.enter_context(pyvirtualcam.Camera(width=W,height=H,fps=fps,fmt=pyvirtualcam.PixelFormat.BGR))
            except Exception as exc:raise RuntimeError('Virtual camera unavailable. Configure the same virtual camera used by Gesture Studio, or use --preview-only. '+str(exc)) from exc
            print('Select this camera in Zoom:',cam.device)
        if local:
            cv2.namedWindow('AirLab',cv2.WINDOW_AUTOSIZE);resources.callback(cv2.destroyAllWindows)
            cv2.setMouseCallback('AirLab',presenter.mouse)
        print('AirLab Presenter ready. Your live webcam is included in the outgoing video.')
        print('Pinch-drag: rotate. Finger zoom or two pinches: zoom. Keep face and hands in view.')
        print('Point and hold: select. Choose Write for air notes. Ctrl+C stops and saves.')
        if args.self_view=='mirrored' and cam:print('Outgoing view is preflipped. Your mirrored self-view is readable; remote viewers see reversed labels.')
        print('Local keys: 1-4 models | W write | E explore | X cutaway | O separate | L label | Z undo | N labels | R reset | S save | Q quit')
        start=last=time.monotonic();next_detection=start;last_inference=0.
        try:
            while True:
                tick=time.monotonic();now=tick-start;dt=min(.1,tick-last);last=tick
                if cap:
                    ok,frame=cap.read()
                    if not ok:raise RuntimeError('Webcam stopped returning frames.')
                    # Mirror every frame consistently, including frames between inference steps.
                    frame=cv2.flip(frame,1);presenter.camera_frame=frame
                    if tick>=next_detection:
                        # Track in the same mirrored coordinate space the student sees in a local preview.
                        small=cv2.resize(frame,(640,360));rgb=cv2.cvtColor(small,cv2.COLOR_BGR2RGB)
                        ts=max(last_ts+1,int(now*1000));last_ts=ts
                        result=recognizer.recognize_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb)),ts)
                        presenter.tracking(result,now)
                        hands=reader.read(result,pen_key=app.stroke_owner)
                        app.update(hands,now);last_inference=now
                        next_detection=tick+1/(fps if app.mode=='Write' else detect_rate)
                    # Input never accumulates an inference queue; stale hands cannot keep a gesture active.
                    if now-last_inference>.35:app.update([],now)
                else:app.input_status='Mouse mode / drag + scroll'
                output=presenter.frame(app.frame(dt,now),now)
                if cam:cam.send(cv2.flip(output,1) if args.self_view=='mirrored' else output)
                if local:
                    cv2.imshow('AirLab',output);key=cv2.waitKey(1)&255
                    if app.handle_key(key):continue
                    if key in (27,ord('q')):break
                    shortcuts={ord(k):v for k,v in {'w':'write','e':'explore','x':'cut','o':'explode','l':'label','z':'undo','r':'reset','s':'save','n':'labels'}.items()}
                    if key in shortcuts:app.activate(shortcuts[key])
                    if ord('1')<=key<=ord('4'):app.activate('model:'+str(key-ord('1')))
                    if cv2.getWindowProperty('AirLab',cv2.WND_PROP_VISIBLE)<1:break
                if cam:cam.sleep_until_next_frame()
                else:time.sleep(max(0,1/fps-(time.monotonic()-tick)))
        finally:
            app.finish_stroke()
            if scene.dirty:app.save_notes()


if __name__=='__main__':
    try:raise SystemExit(main())
    except KeyboardInterrupt:print('\nAirLab stopped.')
    except Exception as exc:
        print('AirLab:',exc,file=sys.stderr)
        print('Install dependencies: python -m pip install -r requirements.txt',file=sys.stderr)
        raise SystemExit(1)
