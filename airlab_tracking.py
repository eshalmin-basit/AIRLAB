"""Hand input and pen smoothing adapted from Gesture Studio.
Embedded Twemoji icons: Twitter, Inc. and contributors, CC BY 4.0.
https://github.com/jdecked/twemoji | https://creativecommons.org/licenses/by/4.0/
"""
import math, base64, urllib.request, zipfile
from pathlib import Path
from dataclasses import dataclass
import cv2
import numpy as np
W,H=1280,720
MIN_CUTOFF=1.6
BETA=.015
GESTURE_FX={k:k for k in ('Thumb_Up','Thumb_Down','Victory','ILoveYou','Open_Palm')}
MODEL_PATH=Path(__file__).resolve().with_name('gesture_recognizer.task')
MODEL_URL='https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task'
_GESTURE_CACHE={}
# Reach box: the part of the camera picture (as fractions) that maps to the whole screen.
# Your fingertip reaches the screen edges well before your hand leaves the camera,
# so the bottom toolbar is reachable without the wrist dropping out of view.
REACH_X=(.10,.90)
REACH_Y=(.06,.72)


def screen_point(x,y):
    """Camera fraction (0-1) -> screen pixels, through the reach box. Not clamped,
    so movement keeps registering past the edges (rotation, zoom, scrolling)."""
    return np.array([(x-REACH_X[0])/(REACH_X[1]-REACH_X[0])*W,(y-REACH_Y[0])/(REACH_Y[1]-REACH_Y[0])*H])
def smooth_ink(points):
    """Bounded quadratic interpolation, preserving endpoints and avoiding overshoot."""
    p=np.asarray(points,np.float32)
    if len(p)<3:return p.copy()
    middle=(p[:-1]+p[1:])*.5
    t=np.linspace(0,1,5,dtype=np.float32)[None,:,None]
    curve=(1-t)**2*middle[:-1,None,:]+2*(1-t)*t*p[1:-1,None,:]+t*t*middle[1:,None,:]
    return np.vstack((p[:1],curve.reshape(-1,p.shape[1]),p[-1:]))

class OneEuro:
    """Adaptive low-pass filter: steady when you move slowly, fast when you move fast."""

    def __init__(self, min_cutoff=MIN_CUTOFF, beta=BETA, d_cutoff=1.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.reset()

    def reset(self):
        self.t = self.x = None
        self.dx = 0.0

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self.t is None:
            self.t, self.x, self.dx = t, x, 0.0
            return x
        dt = max(t - self.t, 1e-3)
        d = (x - self.x) / dt
        ad = self._alpha(self.d_cutoff, dt)
        self.dx = ad * d + (1 - ad) * self.dx
        a = self._alpha(self.min_cutoff + self.beta * abs(self.dx), dt)
        self.x = a * x + (1 - a) * self.x
        self.t = t
        return self.x

def finger_up(lm, tip, pip, ratio=1.1):
    wx, wy = lm[0].x * W, lm[0].y * H

    def d(i):
        return math.hypot(lm[i].x * W - wx, lm[i].y * H - wy)
    return d(tip) > d(pip) * ratio

def is_pointing(lm, pen_down=False):
    """Index extended, other fingers curled (any angle). Starting a stroke is
    strict; once drawing it is forgiving so lines don't break mid-letter."""
    others = sum(finger_up(lm, t, p, 1.1) for t, p in [(12, 10), (16, 14), (20, 18)])
    if pen_down:
        return finger_up(lm, 8, 6, 1.0) and others <= 1
    return finger_up(lm, 8, 6, 1.1) and others == 0

def _d(lm, i, j):
    return math.hypot((lm[i].x - lm[j].x) * W, (lm[i].y - lm[j].y) * H)

def classify_landmarks(lm):
    """Our own gesture rules from finger positions (works at any hand angle).
    Used together with MediaPipe's classifier so a single weak frame doesn't matter."""
    idx, mid, rng, pky = (finger_up(lm, t, p, 1.1)
                          for t, p in ((8, 6), (12, 10), (16, 14), (20, 18)))
    n = idx + mid + rng + pky
    palm = _d(lm, 0, 9) or 1.0
    # thumb counts as "out" when it is straight (not bent over the fingers) and
    # clearly away from the palm
    bent = (_d(lm, 2, 3) + _d(lm, 3, 4)) or 1.0
    thumb_out = (_d(lm, 2, 4) / bent > 0.85 and _d(lm, 4, 5) > 0.3 * palm
                 and _d(lm, 4, 0) > _d(lm, 3, 0))
    if n == 4:
        return "Open_Palm"
    if idx and mid and not rng and not pky:
        return "Victory"
    if idx and pky and not mid and not rng and thumb_out:
        return "ILoveYou"
    if n == 0:
        if not thumb_out:
            return "Closed_Fist"
        vx, vy = (lm[4].x - lm[2].x) * W, (lm[4].y - lm[2].y) * H
        length = math.hypot(vx, vy) or 1.0
        if vy < -0.7 * length:
            return "Thumb_Up"
        if vy > 0.7 * length:
            return "Thumb_Down"
    return None

_GESTURE_PNG = {'pinch': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAaVBMVEVHcEz/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3vlkXxoEj/3F33uVHvlkXzqEv0rE3+2Fz901r2tVD5wlT8z1nyo0r1sE74vVP7y1fwmkf6xlbxn0hSkJDPAAAAEnRSTlMAv5+PYEAw74AQz6/fIFBw799Fe+0SAAACL0lEQVR42u2W2ZLjIAxFA14w8dYjb9l7+f+PHFQTICaAcFdqnnIeDE+n0FWBvHvz5pm26CqkLwr5a0mXMVjBsrzdbCm4AB8N7zZpGESo88QyZQ0UdUqRhYAU9n0Z9+SQTJMVv/EM43gEF8FzufU8o+LmDaxvn/OBiAg5BwLL1oHJWM5HFE0QQlTSiupANtcFNxOaTpE+EoWNiguaDl+RIyGVFjUh0b1fQyQlRMQ7NozIQe0W3AwQ5p4SC2RzMkea1eZP3RCi0peNSfkHNze1+VDNLSq0hUrLgtl869o+caPfvK5iwht2E8/mZEWWMs/2tv26snA2FwzZiFxUoQJA6OZXkWyuajMZEQFbZTOvshm2iJxsPk029259pYhsRCab+SkbvbrTCumkHT5guY6KRWfjF5U938MDXJqsLedR8Y1V+kUy9wwrcTdxeOAHS3Kz0WsbGHncc9FmDMkI3DVA809kC/aXRIvA6T74S6JFe1fkF9Ci/EWibLdVRIwjWnT2iwTPUaKRtGjAbroi1mlDogiZZvxeHjWenwhBiRBnQvbR5whZdCZmNUw2nNJR+J5+nYlZNfNCeJzpeDGZ2Gxu8zyc4+dB2pXoNLq4fw86ZiJtuLqeyR1hQeqnvyHkqNfFuaBhelhzGDATtdpsLCX1+tPYC0qGRCNkVMQhlfxFf+psF0dCIgU5/dOTfkVtjSRFMrEwGp7WMZoCSPguCfaS89DXhJW0gm4cU6PrzZv/w1/jK8jFlzjxUQAAAABJRU5ErkJggg==', 'point': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAhFBMVEVHcEz/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3vlkX/3F3/3F3vlkX/3F33uVH6yFb3uVHvlkXwm0fvlkXvlkXvlkXvlkX/3F3vlkXzqEv0rE31sE7901rwmkf+2Fz8z1n5wlT2tVD3uVHyo0r7y1f4vVPxn0j6xlYAWrHKAAAAG3RSTlMAr4Bg378wQO9QEJ/PII8g73C/cJ+/349AgK8hU6tFAAABnUlEQVR4Xu3YWY+bMBSG4cNuIJOZ7st3bLMmmfb//79KFlY1g+NgrF5U4rny1StvIARtdThUaVpTPGoB4NRQrBRGQrEEDDxTJCyq/zN0hI7QETpCdQ7ktR0V5d7QJxg1PX00A1HuC33pYORPLwOMYlfoB2PxU2IRFsoEIDJ6YSx4XyiDkXFsSMAQ0SEs/kWolwu2g6/fd4VcvoWHZlYdVrrPoaEbKzjVgSHNHZzywNCVcUcZFpJ3Q2ns0qxT/GZv+m4bYAxsZ6LM8btk5KPtiljZ0FsXWAn5sB6AQbPSZiadYn1Tki3u/4bQkIdiQw3QbMxY/O5Zj9vvJG5KSnUz+6ylnEcsJu7HkAuAO8b+OuCdgjxyuF1X8wEEeRRwuvAr1sgjhcvQ/0JgqILLK09YK8hHuHcIDgn5tFjrWMPhA/mUWJt48jy1Aec28+h5jwRst+Sgp99KtoVyeqQRm0I1PVTjncsl8OytMx7KG9qixQOipG3a6I51ju5YtcA9p5JCPCdwOzcUqCqwVlS0Q9UKvJFUEX+MihzGqc18i/oDIo26gWkYb48AAAAASUVORK5CYII=', 'menu': 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAkFBMVEVHcEz/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3vlkXvlkXvlkXvlkX0qkzvlkXvlkX0qkz7yVb+11vwm0f8zljxoUnvlkX3uVH/3F3vlkXzqEv3uVH7y1f+2Fz4vVP1sE75wlTyo0r6xlb0rE3xn0jwmkf901r2tVD8z1mVL3DEAAAAH3RSTlMAMCDPQBCfv++AcN9gr1CPEEAgMN+fv3Cvz8/vz69gegXdjQAAAkhJREFUeNrtl8eS4yAQQK2IUfLM5tyAsuP//92KnfI2ZYGw3D7Ou+tV00mwWSJJAfJiQycCTUr2FPBGRRXl8EZEDuhKQs3QlZjkieFJohJFAcUTArKhkKKHPSugjBYQEpJKhjB6D9GLzwEpn3SwLWE+gi0gFdVDP1iFHkrpwxJM0kc12Iek0md4KsrcJyXMiCoz3uS+YkVgZcs0OWjyYmXR+07K/V6N9UybrfE0g5Aj2PA3epIDMogOnFT3T/soDuCGL3p2YNAJBW5i37QjUrTgpPnoTxCKlNvzybvGEOXMUdMfXpcCuhmMk7itWlPXrdrLoxCfXz94A0LOQhz6emJUqpP6e42Uqj3BROpqpdmkXoTBIDvV1hcwYL7bC2Z733bT9735vX8nlLOUClHDItl9J6uFgAdEAVhEDSD3Hi2DGUKMsMR3X/Fx2IalkE5frSJmaeCjGE7goFY/Xjwi5DIIcZD/OIhbvmiPX4TNbXKUmrNSqv1WBG6RNU0wzYj9gCzwiLyrBBf3ClG3tiM52GjFsQE33DuzZgc060QBWOn1TnKqKu/QIqPeZ8O5rS223HujNmna4dpEe9WbndD8cfyL3NS90r2NwnZqrv6X86Ho4TT5zlJehb9fvC9Fv3FU7U/Gq9A1JethuyJ2dcB6opLH4c2WJMDS2GgBGqlxP6LBjRstidy8a5Gwv0HWs90YJDt6tvEp4ib9v/WDuOI7FgESzXZvkuUOjWXhh3HGtS/n6DEIM7a9SUBZJI8+t2LOUzaRcj0E7zyHvzt/J95iDbMsAAAAAElFTkSuQmCC'}
def paint_gesture_icon(image,name,x,y,size=42):
    key=(name,size)
    if key not in _GESTURE_CACHE:
        rgba=cv2.imdecode(np.frombuffer(base64.b64decode(_GESTURE_PNG[name]),np.uint8),cv2.IMREAD_UNCHANGED)
        rgba=cv2.resize(rgba,(size,size),interpolation=cv2.INTER_AREA)
        _GESTURE_CACHE[key]=(rgba[:,:,:3].astype(np.float32),rgba[:,:,3:4].astype(np.float32)/255)
    color,alpha=_GESTURE_CACHE[key]
    h,w=image.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(w,x+size),min(h,y+size)
    if x0>=x1 or y0>=y1:return
    color=color[y0-y:y1-y,x0-x:x1-x];alpha=alpha[y0-y:y1-y,x0-x:x1-x]
    roi=image[y0:y1,x0:x1]
    roi[:]=(color*alpha+roi*(1-alpha)).astype(np.uint8)

@dataclass
class Hand:
    key: str
    tip: np.ndarray
    pinch_point: np.ndarray
    palm: np.ndarray
    palm_size: float
    pinch: bool
    pointing: bool
    two_fingers: bool
    gesture: str|None
    erase_point: np.ndarray
    tips: np.ndarray=None
    palm_facing: bool=False
    palm_axes: np.ndarray=None
    finger_span: float=0.
    zoom_pose: bool=False

def palm_faces_camera(lm,label,confidence):
    """Facing test for current MediaPipe Tasks handedness (not legacy Hands).

    In image coordinates, wrist->index MCP cross wrist->pinky MCP points
    toward the camera (negative z) for a right palm. Left palms reverse it.
    Mirroring reverses both the normal and the Tasks handedness label.
    """
    if label not in ('Left','Right') or confidence<.65:return False
    p=np.array([[lm[i].x*W,lm[i].y*H,getattr(lm[i],'z',0.)*W] for i in (0,5,17)],float)
    if not np.isfinite(p).all():return False
    normal=np.cross(p[1]-p[0],p[2]-p[0]);length=float(np.linalg.norm(normal))
    if length<1e-6:return False
    facing=(-1 if label=='Right' else 1)*normal[2]/length
    # Reject edge-on palms as well as back-of-hand views.
    return bool(facing>.45)

class Hands:
    def __init__(self): self.pinches={}

    def read(self,result,pen_key=None):
        hands=[]
        for index,lm in enumerate(result.hand_landmarks):
            category=result.handedness[index][0] if result.handedness[index] else None
            label=category.category_name if category else str(index)
            facing=palm_faces_camera(lm,label,getattr(category,'score',0.))
            if any(h.key==label for h in hands): label+=str(index)
            point=lambda i:screen_point(lm[i].x,lm[i].y)
            palm=max(_d(lm,5,17),_d(lm,0,9),20)
            ratio=_d(lm,4,8)/palm
            pinched=ratio < (.47 if self.pinches.get(label,False) else .30)
            self.pinches[label]=pinched
            index_up,middle_up,ring_up,pinky_up=[finger_up(lm,t,p) for t,p in ((8,6),(12,10),(16,14),(20,18))]
            gesture=classify_landmarks(lm)
            # Thumb + pinky only is the palette gesture, distinct from I-love-you.
            if pinky_up and not index_up and not middle_up and not ring_up and _d(lm,4,5)>palm*.4:
                gesture='Menu'
            if index<len(result.gestures) and result.gestures[index]:
                top=result.gestures[index][0]
                if top.score>.70 and top.category_name in GESTURE_FX and gesture!='Menu':
                    gesture=top.category_name
            if pinched: gesture=None
            hands.append(Hand(label,point(8),(point(4)+point(8))/2,point(9),palm,pinched,
                              is_pointing(lm,pen_down=label==pen_key) and not pinched,
                              bool(index_up and middle_up and not ring_up and not pinky_up),
                              gesture,(point(8)+point(12))/2,
                              tips=np.mean([point(i) for i in (8,12,16)],axis=0),
                              palm_facing=facing,palm_axes=np.array([_d(lm,5,17),_d(lm,0,9)]),
                              finger_span=ratio,
                              zoom_pose=bool(not middle_up and not ring_up and not pinky_up)))
        live={h.key for h in hands}
        self.pinches={k:v for k,v in self.pinches.items() if k in live}
        return hands

def ensure_model(path=MODEL_PATH,url=MODEL_URL,label='gesture'):
    def valid(candidate):
        try:
            with zipfile.ZipFile(candidate) as archive:
                expected={'hand_landmarker.task','hand_gesture_recognizer.task'}
                return expected.issubset(archive.namelist()) and archive.testzip() is None
        except (OSError,zipfile.BadZipFile):return False
    if path.is_file() and valid(path):return
    temp=path.with_suffix('.download')
    print('Downloading and validating the hand model once...')
    try:
        with urllib.request.urlopen(url,timeout=60) as src,temp.open('wb') as dst:
            while True:
                chunk=src.read(1024*1024)
                if not chunk:break
                dst.write(chunk)
        if not valid(temp):raise RuntimeError('Hand model download is incomplete or corrupt. Check your connection and run again.')
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)



_GESTURE_PNG['palm'] = 'iVBORw0KGgoAAAANSUhEUgAAAEgAAABICAMAAABiM0N1AAAAaVBMVEVHcEz/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F3/3F31r07yoknvlkX/3F3vlkX5wlT8z1nwmkfzqEv901r3uVH2tVDxn0j7y1f+2Fz1sE7yo0r0rE36xlYPWyq3AAAAE3RSTlMAYFCv798Qv4BAnzBwzyCP378gy9QL2AAAApJJREFUeNrFl1uTmzAMhTH4wp22glx3s9v+/x/ZwDA5trFrefLQ8xQP8FmSpQMp0moqY9queFslbWreBinaNLwNol3/E1QqIlnvi84D5Vd3JzU+qGm6vOpKF2T2XSQRqTKrKE0ApCWusUFlACT2VcVNDUXqHVCLVVpmv7ndVrUTw5AT0eTsWtvxadrVpzFIRrogFIxZbNx9BNWs7tT7NqOzbWWDDKPWjVnrq73zx7NiXch9MSXnosLReEE0dqzRzsbDo5VN64ME4a5UOwurpMYFoTFUFIPsW2tjaV9oWO2IdJR//qHfPaMLqbP6t7FBzHYcsRvSKS0Qux2Vlb/B+QOE9A1rVKVlFi0sW1p7TQmnRpFw/vA1Vjs6DlEDKh1QyWhHbyDxCgKI146eRcD/bZBhumNnlUC9fvaoO9cdMSXYfIKvsd0RT0v8VPA19D4sbL04lPEiiReIKtplDu6osYen/vgQJAW57aiH1zUdM32qFcVVghMp2kgsjSgoInLFA+EbIDp6isMZ/Fvb0PkzZLyABv0OCAFJcKA2Bbku98tPNMqqLjq2ccr9Y171q+gkoXdzQZ+XedP58qOyC50JevzeKF/L1T1BnQk6nddYbg+CUKAM0LJy7sDAlPNApzWcTzpKc0HI63wiCJXOA31HOCTyQLdnYsgrVWoYkq/rM7Fb3Ab4oK95/ogNXVyBTnwGtIRBPeOLBFqOAXFe3G0osyU7M/gV9Bz4RxgkOF8k0DxfwhxZ/FOVbx44e86cQcIHxZpRaea/R4CuORWCxAGUd2TQQI7CtZZjGtSRoz+n8Osf4llAejjY7c02tHxSXbA1UVxSFBkqZYxjxiJLOhyUQjh81PHzrwImT13fvr6YzSQS0/UXp5+2JWB37qkAAAAASUVORK5CYII='
