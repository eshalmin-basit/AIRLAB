"""Small, time-based filters for gesture pointing, dwell and zoom."""
import math
import numpy as np
from airlab_tracking import OneEuro,W,H


class GesturePointer:
    def __init__(self):
        self.filters=[OneEuro(3.0,.03),OneEuro(3.0,.03)]
        self.owner=None;self.last_seen=-100.;self.point=None;self.pinched=False

    def update(self,hand,now):
        # Always use the index tip: changing to the pinch midpoint makes UI jump.
        # Clamp to the screen: overshooting the edge still lands on edge buttons.
        raw=np.clip(np.asarray(hand.tip,float),[0,0],[W-1,H-1])
        lock=(hand.pinch and not self.pinched and hand.key==self.owner and now-self.last_seen<.22
              and self.point is not None and np.linalg.norm(raw-self.point)<80)
        self.pinched=hand.pinch
        if lock:
            self.last_seen=now;return self.point.copy()
        if hand.key!=self.owner or now-self.last_seen>.25 or self.point is not None and np.linalg.norm(raw-self.point)>250:
            for f in self.filters:f.reset()
        self.owner=hand.key;self.last_seen=now
        self.point=np.array([f(float(v),now) for f,v in zip(self.filters,raw)])
        return self.point.copy()


def sticky_hit(point,buttons,previous=None,margin=9):
    if point is None:return None
    x,y=point
    for key,(a,b,w,h),_ in buttons:
        if key==previous and a-margin<=x<=a+w+margin and b-margin<=y<=b+h+margin:return key
    return next((key for key,(a,b,w,h),_ in buttons if a<=x<=a+w and b<=y<=b+h),None)


class DwellSelection:
    def __init__(self):self.reset()

    def reset(self):
        self.target=None;self.elapsed=0.;self.progress=0.;self.latched=None
        self.owner=None;self.last_seen=-100.;self.last_time=None;self.paused=False

    def miss(self,now):
        self.paused=True
        if now-self.last_seen>.22:self.reset()

    def update(self,target,pointing,pinch_rise,now,owner,duration=.32):
        if owner!=self.owner or now-self.last_seen>.22:self.reset()
        dt=0. if self.last_time is None or self.paused else max(0,min(now-self.last_time,.18))
        self.last_time=now;self.paused=False;self.owner=owner
        if target is None:
            self.miss(now);return False
        self.last_seen=now
        if target!=self.target:
            self.target=target;self.elapsed=0.;self.progress=0.;self.latched=None
        elif pointing:self.elapsed+=dt
        self.progress=min(1.,self.elapsed/duration)
        fire=self.latched!=target and (pinch_rise or pointing and self.progress>=1.)
        if fire:self.latched=target
        return fire


class SmoothZoom:
    def __init__(self):self.reset()

    def reset(self):
        self.signature=None;self.last=-100.;self.anchor=None;self.start_zoom=1.
        self.filter=OneEuro(2.0,.025)

    def update(self,signature,distance,zoom,now):
        if not math.isfinite(distance) or distance<=0:self.reset();return zoom
        if signature!=self.signature or now-self.last>.25:
            self.reset();self.signature=signature;self.last=now
            self.anchor=distance;self.start_zoom=zoom;self.filter(distance,now);return zoom
        dt=max(0,min(now-self.last,.15));self.last=now
        value=self.filter(distance,now)
        ratio=value/self.anchor
        if abs(math.log(ratio))<.025:ratio=1.0
        target=float(np.clip(self.start_zoom*ratio,.55,2.2))
        # A bounded change prevents one noisy frame from snapping to a limit.
        step=float(np.clip(math.log(target/zoom)*(1-math.exp(-dt*14)),-dt*2.5,dt*2.5))
        return float(np.clip(zoom*math.exp(step),.55,2.2))
