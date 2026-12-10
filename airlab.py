#!/usr/bin/env python3
"""AirLab — gesture-controlled, true 3D science exploration.
Default: feed a virtual camera for Discord, without a separate video window.
python airlab.py --preview-only    # local camera classroom mode
python airlab.py --mouse           # no camera, mouse-only exploration
See README.md for setup and gesture guide.
"""
import argparse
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

# Optional personal setup: put your Sketchfab token in sketchfab_token.txt next to this
# script (git ignores that file), or set the SKETCHFAB_API_TOKEN environment variable.
# Never paste the token into this file: it is shared with the code.
def _local_token():
    path=Path(__file__).resolve().with_name('sketchfab_token.txt')
    try:return path.read_text(encoding='utf-8').strip()
    except OSError:return ''
SKETCHFAB_API_TOKEN = _local_token()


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
    return p.parse_args(argv)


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
        if args.start_in_model:app.library_open=False
        if args.import_model:
            import hashlib
            if args.import_model.suffix.lower() not in ('.glb','.gltf'):raise ValueError('Import a GLB or glTF file')
            entry={'id':'local:'+hashlib.sha256(args.import_model.read_bytes()).hexdigest()[:24],'name':args.import_model.stem,'provider':'Local import','author':'User supplied','license':'Check original model license','source':''}
            app.install_model(load_model(args.import_model,entry))
        if args.render_preview:
            scene.explode=scene.target_explode=.25;scene.selected=scene.model.parts[3].id
            args.render_preview.parent.mkdir(parents=True,exist_ok=True)
            if not cv2.imwrite(str(args.render_preview),app.frame(0,0)):raise RuntimeError('Could not write preview')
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
            print('Select in Discord:',cam.device)
        if local:
            cv2.namedWindow('AirLab',cv2.WINDOW_AUTOSIZE);resources.callback(cv2.destroyAllWindows)
            cv2.setMouseCallback('AirLab',app.mouse)
        print('AirLab ready. Pinch-drag: rotate. Two pinches: zoom. Two open hands: separate.')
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
                    if tick>=next_detection:
                        # Track in the same mirrored coordinate space the student sees in a local preview.
                        frame=cv2.flip(frame,1);small=cv2.resize(frame,(640,360));rgb=cv2.cvtColor(small,cv2.COLOR_BGR2RGB)
                        ts=max(last_ts+1,int(now*1000));last_ts=ts
                        result=recognizer.recognize_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb)),ts)
                        hands=reader.read(result,pen_key=app.stroke_owner)
                        app.update(hands,now);last_inference=now
                        next_detection=tick+1/(fps if app.mode=='Write' else detect_rate)
                    # Input never accumulates an inference queue; stale hands cannot keep a gesture active.
                    if now-last_inference>.35:app.update([],now)
                else:app.input_status='Mouse mode / drag + scroll'
                output=app.frame(dt,now)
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
