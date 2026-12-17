"""AirLab input arbitration and classroom interface."""
import math, textwrap, time, unicodedata
import cv2
import numpy as np
from airlab_scene import W,H
from airlab_tracking import OneEuro, smooth_ink, paint_gesture_icon
from airlab_controls import GesturePointer,DwellSelection,SmoothZoom,sticky_hit
from airlab_tutor import Tutor,context_for

BG=(25,22,17);PANEL=(38,33,26);EDGE=(65,58,45);TEXT=(231,237,233);MUTED=(158,162,150);MINT=(174,235,143);GOLD=(108,202,246)
AA=cv2.LINE_AA

def text(image,value,x,y,size=.5,color=TEXT,thick=1):
    cv2.putText(image,str(value),(int(x),int(y)),cv2.FONT_HERSHEY_SIMPLEX,size,color,thick,AA)


def rect(image,box,color,fill=True):
    x,y,w,h=map(int,box);cv2.rectangle(image,(x,y),(x+w,y+h),color,-1 if fill else 1,AA)


def wrap(image,value,x,y,width=29,size=.46,color=MUTED,line=22):
    for row in textwrap.wrap(value,width=width):text(image,row,x,y,size,color);y+=line
    return y


class AirLab:
    def __init__(self,scene,renderer,notes_path):
        self.scene=scene;self.renderer=renderer;self.notes_path=notes_path
        self.tutor=None;self.tutor_visible=False;self.tutor_context=None
        self.mode='Explore';self.cursor=None;self.hover=None;self.hover_since=0.;self.hover_progress=0.;self.ui_latched=None
        self.prev_pinches=set();self.manip=None;self.manip_time=-100.;self.stroke=None;self.stroke_owner=None;self.stroke_time=0.
        self.pointer=GesturePointer();self.selection=DwellSelection();self.zoom_control=SmoothZoom()
        self.filters=[OneEuro(1.7,.018),OneEuro(1.7,.018)];self.last_pen=None
        self.message='Point at a part to inspect it.';self.challenge=False;self.completed=False
        self.last_save=0.;self.mouse_down=False;self.mouse_last=None;self.mouse_capture=False
        self.show_labels=True;self.label_anchors={}
        self.buttons=[];self.rebuild_buttons();self.base=self.background()
        self.input_status='Waiting for hands';self.camera_thumb=None;self.note_error=False

    def background(self):
        image=np.full((H,W,3),BG,np.uint8)
        for x in range(270,1000,34):
            for y in range(163,591,34):cv2.circle(image,(x,y),1,(48,43,33),-1)
        cv2.ellipse(image,(612,554),(220,30),0,0,360,(43,40,28),1,AA)
        cv2.ellipse(image,(612,554),(158,21),0,0,360,(38,35,25),1,AA)
        return image

    def rebuild_buttons(self):
        self.buttons=[]
        for i,m in enumerate(self.scene.models):self.buttons.append((f'model:{i}',(267+i*178,83,165,47),m.name))
        for i,p in enumerate(self.scene.model.parts):self.buttons.append((f'part:{p.id}',(35,193+i*31,203,27),p.name))
        for i,(id,label) in enumerate([('explore','Explore'),('write','Write'),('label','Pin label'),('cut','Cutaway'),('explode','Separate'),('undo','Undo note'),('reset','Reset view'),('save','Save notes')]):
            self.buttons.append((id,(25+i*155,613,144,42),label))
        self.buttons.append(('challenge',(1026,530,214,39),'Exit challenge' if self.challenge else 'Try a challenge'))
        self.buttons.append(('zoom',(565,25,210,42),'Finger zoom'))
        self.buttons.append(('labels',(1010,83,230,40),'Labels: on' if self.show_labels else 'Labels: off'))
        if self.tutor:
            self.buttons.append(('tutor:toggle',(790,25,210,42),'Tutor on' if self.tutor_visible else 'Tutor off'))
        if self.tutor_visible:
            self.buttons=[b for b in self.buttons if b[0]!='challenge']
            for i,(key,label) in enumerate([('simple','Explain simply'),('deep','Go deeper'),('quiz','Quiz me'),('retry','Retry'),('prev','Previous'),('next','Next page')]):
                self.buttons.append(('tutor:'+key,(1023+(i%2)*113,441+(i//2)*43,107,36),label))
            self.buttons.append(('tutor:source',(1023,399,220,32),'Reference / open source'))

    def enable_tutor(self,model=None):
        if self.tutor:self.tutor.close()
        self.tutor=Tutor(model);self.tutor_visible=True;self.tutor_context=None;self.rebuild_buttons()

    def sync_tutor(self):
        if not self.tutor or not self.tutor_visible:return
        key=(self.scene.model.id,self.scene.selected)
        if key!=self.tutor_context:
            self.tutor_context=key;self.tutor.request(context_for(self.scene.model,self.scene.selected))
        self.tutor.poll()

    def tutor_action(self,key):
        if key=='toggle':
            self.tutor_visible=not self.tutor_visible;self.tutor.cancel();self.tutor_context=None
            self.rebuild_buttons();return
        self.sync_tutor()
        if key in ('simple','deep','quiz','retry'):
            self.tutor.request(context_for(self.scene.model,self.scene.selected),'explain' if key=='retry' else key,retry=key=='retry')
        elif key=='prev':self.tutor.page=max(0,self.tutor.page-1)
        elif key=='next':self.tutor.page+=1
        elif key=='source' and self.tutor.url:
            import webbrowser
            webbrowser.open(self.tutor.url)

    def draw_tutor(self,image):
        t=self.tutor
        rect(image,(1011,151,245,287),PANEL)
        text(image,'AI SCIENCE TUTOR',1026,177,.43,MINT)
        text(image,t.status,1026,199,.33,GOLD)
        title=self.scene.parts[self.scene.selected].name if self.scene.selected else self.scene.model.name
        text(image,title[:30],1026,221,.40,TEXT)
        # Fixed-height pages never cover gestures, notes, or control buttons.
        lines=textwrap.wrap(t.text.encode('ascii','replace').decode(),width=31) or ['Select a structure.']
        pages=max(1,math.ceil(len(lines)/8));t.page=min(t.page,pages-1)
        for i,line in enumerate(lines[t.page*8:(t.page+1)*8]):text(image,line,1026,246+i*17,.37,TEXT)
        text(image,f'{t.page+1}/{pages}  /  '+t.source,1026,389,.29,MUTED)
        rect(image,(1023,399,220,32),(45,40,31));rect(image,(1023,399,220,32),EDGE,False)
        text(image,'Reference / open source',1031,420,.36,MINT)
        text(image,'Generated text may need correction.',1023,582,.29,MUTED)

    def button_at(self,point):
        if point is None:return None
        x,y=point
        for id,(a,b,w,h),_ in self.buttons:
            if a<=x<=a+w and b<=y<=b+h:return id
        return None

    def activate(self,id):
        self.finish_stroke();self.manip=None
        self.zoom_control.reset()
        if id.startswith('tutor:'):
            self.tutor_action(id.split(':',1)[1]);return
        if id.startswith('model:'):
            self.scene.switch(int(id.split(':')[1]));self.mode='Explore';self.challenge=False;self.completed=False
            self.message='New model ready. Point at a part.'
        elif id.startswith('part:'):self.select(id.split(':',1)[1])
        elif id in ('explore','write','zoom'):
            if id=='write' and not self.scene.selected:
                self.message='Select a part before writing.';return
            self.mode=id.title()
            if id=='write':self.scene.explode=self.scene.target_explode
            self.message='Point to write. Curl your index or open your hand to lift the pen; point again for the next word.' if id=='write' else 'Pinch and move to rotate.'
            if id=='zoom':self.message='Keep other fingers curled. Spread thumb + index to zoom in; bring them together to zoom out.'
        elif id=='labels':
            self.show_labels=not self.show_labels
            self.message='Part labels shown.' if self.show_labels else 'Part labels hidden.'
        elif id=='cut':self.scene.open=not self.scene.open
        elif id=='explode':
            self.scene.target_explode=0. if self.scene.target_explode>.5 else 1.
            if self.scene.target_explode:self.scene.open=True
        elif id=='reset':self.scene.reset_pose();self.message='View reset. Your notes are kept.'
        elif id=='undo':self.message='Last note removed.' if self.scene.undo_note() else 'No note to undo on this model.'
        elif id=='label':
            if not self.scene.selected:self.message='Select a part first.'
            else:
                if len(self.scene.annotations)>=500:self.message='Note limit reached. Undo a note first.';return
                self.scene.add_note({'kind':'label','part':self.scene.selected,'points':[[0,0,0]]});self.message='Part label attached.'
        elif id=='save':self.save_notes()
        elif id=='challenge':self.challenge=not self.challenge;self.completed=False;self.message='Point to your answer.'
        self.rebuild_buttons()

    def select(self,part):
        self.scene.selected=part
        if self.challenge:
            self.completed=part==self.scene.model.answer
            self.message='Correct! Explain how its structure helps its function.' if self.completed else 'Not yet. Read the part description and try again.'
        else:self.message='Selected '+self.scene.parts[part].name+'. Choose Write to attach notes.'

    def save_notes(self):
        try:self.scene.save(self.notes_path);self.message='Notes saved on this computer.';self.note_error=False
        except (OSError,ValueError) as exc:self.message='Could not save notes; see terminal.';self.note_error=True;print('Notes save failed:',exc)

    def finish_stroke(self):
        if self.stroke and len(self.stroke['points'])>=2:
            points=smooth_ink(self.stroke['points'])
            # Bound note size while retaining both endpoints.
            if len(points)>1800:points=points[np.linspace(0,len(points)-1,1800).astype(int)]
            self.scene.add_note({'kind':'ink','part':self.stroke['part'],'points':points.tolist()})
        self.stroke=None;self.stroke_owner=None;self.last_pen=None
        for f in self.filters:f.reset()

    def pen(self,point,owner,now):
        if not self.scene.selected:return
        point=np.asarray(point,float)
        # A long gap or a distant reappearance starts a new stroke rather than bridging empty space.
        if self.stroke and (owner!=self.stroke_owner or now-self.stroke_time>.30 or np.linalg.norm(point-self.last_pen)>105):self.finish_stroke()
        if not self.stroke:
            if len(self.scene.annotations)>=500:self.message='Note limit reached. Undo a note first.';return
            part=self.scene.parts[self.scene.selected]
            center=self.scene.matrix(part)@np.array([0,0,0,1.])
            self.stroke={'part':part.id,'points':[],'plane':float(center[2]+.3)}
            self.stroke_owner=owner
        part=self.scene.parts[self.stroke['part']]
        point=np.array([f(float(v),now) for f,v in zip(self.filters,point)])
        local=self.scene.ink_point(point,part,self.stroke['plane'])
        if local is not None:
            if not self.stroke['points'] or np.linalg.norm(local-self.stroke['points'][-1])>.004:self.stroke['points'].append(local.tolist())
        self.stroke_time=now;self.last_pen=point
        if len(self.stroke['points'])>=600:self.finish_stroke()

    def update(self,hands,now):
        pinches={h.key for h in hands if h.pinch};rising=pinches-self.prev_pinches;self.prev_pinches=pinches
        if not hands:
            self.selection.miss(now);self.zoom_control.reset()
            self.cursor=None;self.manip=None;self.input_status='Waiting for hands'
            if self.selection.target is None:self.hover=None;self.hover_progress=0.;self.ui_latched=None
            if self.stroke and now-self.stroke_time>.30:self.finish_stroke()
            return
        hands=sorted(hands,key=lambda h:h.key)
        # Keep the pen owner; a second hand must not replace an active stroke.
        owner=self.stroke_owner or self.pointer.owner
        hand=next((h for h in hands if h.key==owner),hands[0])
        self.cursor=self.pointer.update(hand,now)
        button=sticky_hit(self.cursor,self.buttons,self.selection.target)
        if button and (hand.pointing or hand.pinch) and sum(h.pinch for h in hands)<2:
            self.manip=None;self.input_status='Selecting a control'
            self.zoom_control.reset()
            if self.stroke:self.finish_stroke()
            fire=self.selection.update(button,hand.pointing,hand.key in rising,now,hand.key)
            self.hover=button;self.hover_progress=self.selection.progress
            if fire:
                self.activate(button);self.ui_latched=button
            return
        self.ui_latched=None
        if self.mode=='Write':
            self.selection.miss(now)
            self.manip=None;self.input_status='Air pen active'
            if self.stroke and not any(h.key==self.stroke_owner for h in hands):
                if now-self.stroke_time<=.30:return
                self.finish_stroke()
            if hand.pointing and 252<hand.tip[0]<997 and 145<hand.tip[1]<595:self.pen(hand.tip,hand.key,now)
            else:
                # A visible lifted/relaxed finger is an intentional pen-up, not tracking loss.
                # End immediately so repositioning for the next word never draws a bridge.
                self.finish_stroke();self.input_status='Pen lifted / move, then point to write'
            self.hover=None;self.hover_progress=0.;return
        self.finish_stroke()
        pinched=[h for h in hands if h.pinch]
        palms=[h for h in hands if h.gesture=='Open_Palm']
        if self.mode=='Zoom' and len(pinched)<2:
            self.selection.miss(now)
            self.manip=None;self.hover=None;self.hover_progress=0.
            if len(hands)==1 and getattr(hand,'zoom_pose',False) and 252<self.cursor[0]<997 and 145<self.cursor[1]<595:
                span=float(np.clip(hand.finger_span,.12,2.0))
                self.scene.zoom=self.zoom_control.update(('fingers',hand.key),span,self.scene.zoom,now)
                self.input_status=f'Finger zoom: {self.scene.zoom:.2f}x'
            else:self.zoom_control.reset();self.input_status='Thumb + index in model area'
            return
        if len(pinched)>=2:
            self.selection.miss(now)
            a,b=pinched[:2];distance=np.linalg.norm(a.pinch_point-b.pinch_point)
            signature=('zoom',a.key,b.key)
            self.scene.zoom=self.zoom_control.update(signature,max(distance,50),self.scene.zoom,now)
            self.manip=None
            self.manip_time=now;self.input_status='Two pinches: zoom';self.hover=None;return
        self.zoom_control.reset()
        if len(palms)>=2:
            self.selection.miss(now)
            a,b=palms[:2];distance=np.linalg.norm(a.palm-b.palm);signature=('separate',a.key,b.key)
            if self.manip and self.manip[0]==signature and now-self.manip_time<.25:
                start,amount=self.manip[1:];self.scene.target_explode=float(np.clip(amount+(distance-start)/320,0,1))
                self.scene.open=True
            else:self.manip=(signature,distance,self.scene.target_explode)
            self.manip_time=now;self.input_status='Two open hands: separate';self.hover=None;return
        if len(pinched)==1:
            self.selection.miss(now)
            h=pinched[0];signature=('rotate',h.key);point=h.pinch_point
            if self.manip and self.manip[0]==signature and now-self.manip_time<.25:
                delta=point-self.manip[1]
                if np.linalg.norm(delta)<110:
                    self.scene.yaw+=float(delta[0])*.008;self.scene.pitch=float(np.clip(self.scene.pitch+delta[1]*.007,-1.35,1.35))
            self.manip=(signature,point.copy());self.manip_time=now;self.hover=None;self.input_status='Pinch and drag: rotate';return
        self.manip=None;self.input_status='Point and hold: inspect'
        if hand.pointing and 252<hand.tip[0]<997 and 145<hand.tip[1]<595:
            hit=self.scene.pick(self.cursor);target='surface:'+hit[0] if hit else None
            fire=self.selection.update(target,True,False,now,hand.key,duration=.28)
            self.hover=target;self.hover_progress=self.selection.progress
            if hit and fire and self.scene.selected!=hit[0]:self.select(hit[0])
        else:self.selection.miss(now);self.hover=None;self.hover_progress=0.

    def mouse(self,event,x,y,flags,param=None):
        now=time.monotonic();self.cursor=np.array([float(x),float(y)]);button=self.button_at(self.cursor)
        if event==cv2.EVENT_LBUTTONDOWN:
            self.mouse_capture=bool(button)
            if button:self.activate(button);return
            if not (252<x<997 and 145<y<595):return
            self.mouse_down=True;self.mouse_last=self.cursor.copy()
            if self.mode=='Write':self.pen(self.cursor,'mouse',now)
            else:
                hit=self.scene.pick(self.cursor)
                if hit:self.select(hit[0])
        elif event==cv2.EVENT_MOUSEMOVE and self.mouse_down and not self.mouse_capture:
            if self.mode=='Write':
                if 252<x<997 and 145<y<595:self.pen(self.cursor,'mouse',now)
            else:
                delta=self.cursor-self.mouse_last;self.scene.yaw+=delta[0]*.008;self.scene.pitch=float(np.clip(self.scene.pitch+delta[1]*.007,-1.35,1.35))
            self.mouse_last=self.cursor.copy()
        elif event==cv2.EVENT_LBUTTONUP:
            self.mouse_down=False;self.mouse_capture=False;self.finish_stroke()
        elif event==cv2.EVENT_MOUSEWHEEL:
            delta=(flags>>16)&0xffff
            if delta>=32768:delta-=65536
            self.scene.zoom=float(np.clip(self.scene.zoom*(1.1 if delta>0 else 1/1.1),.55,2.2))

    def label_anchor(self,part,shell_index=0):
        """A point on the part's own surface, in part coordinates, for its leader line.
        Solid parts use the vertex nearest their centroid, so scattered groups (ribosomes,
        chloroplasts) point at a real piece. Shells use a point on the cutaway rim,
        fanned out by shell order so nested layers do not share one anchor.
        """
        key=(id(part.mesh),part.shell,shell_index)
        if key not in self.label_anchors:
            v=part.mesh.vertices[:,:3].astype(float)
            if part.shell:
                angle=math.radians((100,130,60,155,30)[shell_index%5])
                score=v[:,0]*math.cos(angle)+v[:,1]*math.sin(angle)-2*np.abs(v[:,2])
                i=int(np.argmax(score))
                point=v[i]
            else:
                # Triangle centres, not vertices: long tubes only have vertices at their ends.
                tri=part.mesh.indices.reshape(-1,3)
                centres=v[tri].mean(1) if len(tri) else v
                point=centres[int(np.argmin(((centres-v.mean(0))**2).sum(1)))]
            size=float(np.ptp(v,axis=0).max()) if len(v) else 0.
            self.label_anchors[key]=(point,size)
            if len(self.label_anchors)>800:self.label_anchors.clear()
        return self.label_anchors[key]

    def draw_part_labels(self,image):
        """Name every part of the current model with a leader line to its surface."""
        s=self.scene
        # Labels would give the answer away during a challenge.
        if not self.show_labels or (self.challenge and not self.completed):return
        left_x,right_x,top,bottom,gap=262,990,208,556,21
        capacity=(bottom-top)//gap+1
        items=[];shell_count=0
        best={}
        for part in s.model.parts:
            anchor,size=self.label_anchor(part,shell_count)
            if part.shell:shell_count+=1
            # Unnamed pieces get no floating label; repeated names get one, on the largest piece.
            if getattr(part,'unnamed',False) and part.id!=s.selected:continue
            point,ok=s.project([anchor],part)
            x,y=point[0]
            if not ok[0] or not (left_x<x<right_x and 150<y<590):continue
            item={'part':part,'x':float(x),'y':float(y),'size':size,'selected':part.id==s.selected}
            seen=best.get(part.name)
            if seen is None or item['selected'] or (not seen['selected'] and size>seen['size']):best[part.name]=item
        items=list(best.values())
        # Too many parts for the margins: keep the selected one, then the largest.
        if len(items)>2*capacity:
            items=sorted(items,key=lambda i:(not i['selected'],-i['size']))[:2*capacity]
        items.sort(key=lambda i:i['x'])
        middle=(left_x+right_x)/2
        left=[i for i in items if i['x']<middle];right=[i for i in items if i['x']>=middle]
        while len(left)>capacity:right.insert(0,left.pop())
        while len(right)>capacity:left.append(right.pop(0))
        for side,group in (('left',left),('right',right)):
            group.sort(key=lambda i:i['y'])
            slots=[float(np.clip(i['y'],top,bottom)) for i in group]
            for k in range(1,len(slots)):slots[k]=max(slots[k],slots[k-1]+gap)
            if slots and slots[-1]>bottom:
                slots[-1]=bottom
                for k in range(len(slots)-2,-1,-1):slots[k]=min(slots[k],slots[k+1]-gap)
            for item,ly in zip(group,slots):
                part=item['part']
                # OpenCV's font is ASCII only; fold accents (e.g. c-cedilla to c) instead of drawing '??'.
                name=unicodedata.normalize('NFKD',part.name).encode('ascii','ignore').decode().strip() or 'Part'
                if len(name)>24:name=name[:23]+'.'
                size=.38;tw=cv2.getTextSize(name,cv2.FONT_HERSHEY_SIMPLEX,size,1)[0][0]
                ly=int(ly);bx=left_x if side=='left' else right_x-tw-12
                edge=bx+tw+12 if side=='left' else bx
                elbow=edge+14 if side=='left' else edge-14
                ax,ay=int(item['x']),int(item['y'])
                accent=MINT if item['selected'] else (120,128,112)
                cv2.polylines(image,[np.array([(ax,ay),(elbow,ly-5),(edge,ly-5)],np.int32)],False,accent,1,AA)
                color=tuple(int(v*255) for v in part.color[::-1])
                cv2.circle(image,(ax,ay),4,BG,-1,AA);cv2.circle(image,(ax,ay),3,color,-1,AA)
                rect(image,(bx,ly-16,tw+12,21),PANEL);rect(image,(bx,ly-16,tw+12,21),MINT if item['selected'] else EDGE,False)
                text(image,name,bx+6,ly,size,MINT if item['selected'] else TEXT)

    def draw_notes(self,image):
        notes=self.scene.annotations+([dict(self.stroke,kind='ink')] if self.stroke else [])
        for note in notes:
            part=self.scene.parts.get(note['part'])
            if not part or not note['points']:continue
            points,valid=self.scene.project(note['points'],part)
            if not valid.all():continue
            points=np.clip(points,-3000,4000).astype(np.int32)
            if note['kind']=='ink' and len(points)>1:
                cv2.polylines(image,[points],False,(44,68,53),7,AA);cv2.polylines(image,[points],False,MINT,3,AA)
            elif note['kind']=='label':
                x,y=points[0];tx,ty=int(np.clip(x+38,265,815)),int(np.clip(y-38,165,570))
                cv2.line(image,(int(x),int(y)),(tx,ty),MINT,1,AA)
                width=cv2.getTextSize(part.name,cv2.FONT_HERSHEY_SIMPLEX,.45,1)[0][0]+20
                rect(image,(tx-5,ty-20,width,29),PANEL);text(image,part.name,tx+3,ty,.45,MINT)
        if self.scene.selected:
            part=self.scene.parts[self.scene.selected];point,_=self.scene.project([[0,0,0]],part)
            x,y=point[0]
            if 253<x<994 and 148<y<590:cv2.circle(image,(int(x),int(y)),6,MINT,1,AA)

    def frame(self,dt,now):
        self.sync_tutor()
        self.scene.tick(dt)
        image=self.renderer.render(self.scene,self.base)
        self.draw_part_labels(image)
        self.draw_notes(image)
        # Panels deliberately cover any geometry/ink outside the work area.
        rect(image,(0,0,W,144),BG);rect(image,(0,596,W,124),BG)
        rect(image,(0,144,253,452),BG);rect(image,(998,144,282,452),BG)
        text(image,'AIRLAB',27,48,.94,TEXT,2);text(image,'SCIENCE, WITH YOUR HANDS',211,45,.38,MINT)
        text(image,'01 / '+self.mode.upper(),1027,34,.37,MUTED)
        text(image,'REAL 3D  /  LOCAL CAMERA',1027,55,.32,MINT)
        text(image,'MODEL LIBRARY',28,104,.43,MUTED)
        text(image,'4 interactive studies',28,125,.37,MUTED)
        rect(image,(24,151,223,438),PANEL);text(image,'STRUCTURES',38,177,.40,MINT)
        rect(image,(1011,151,245,438),PANEL)
        s=self.scene
        for id,box,label in self.buttons:
            active=(id==f'model:{s.index}' or id==f'part:{s.selected}' or id.lower()==self.mode.lower() or id=='cut' and s.open or id=='explode' and s.target_explode>.5 or id=='labels' and self.show_labels)
            color=(65,81,53) if active else (45,40,31)
            if id==self.hover:color=(76,88,61)
            rect(image,box,color);rect(image,box,MINT if active else EDGE,False)
            x,y,w,h=box
            if id.startswith('part:'):
                part=s.parts[id.split(':')[1]];rgb=tuple(int(v*255) for v in part.color[::-1]);cv2.circle(image,(x+11,y+14),3,rgb,-1,AA)
                if self.challenge and not self.completed and s.selected!=part.id:label='Structure '+str(list(s.parts).index(part.id)+1)
                text(image,label,x+23,y+19,.39,TEXT)
            else:text(image,label,x+8,y+int(h*.65),.33 if id.startswith('tutor:') else .46,TEXT,1)
            if id==self.hover:cv2.line(image,(x,y+h-2),(x+int(w*self.hover_progress),y+h-2),MINT,2,AA)
        text(image,s.model.name.upper(),274,166,.35,MINT)
        text(image,s.model.subtitle,274,188,.36,MUTED)
        text(image,'SIMPLIFIED TEACHING MODEL / NOT TO SCALE',354,586,.30,MUTED)
        text(image,'PART INSPECTOR',1027,178,.37,MINT)
        if s.selected and not self.tutor_visible:
            part=s.parts[s.selected]
            y=wrap(image,part.name,1027,212,22,.63,TEXT,26)+15
            y=wrap(image,part.description,1027,y,29,.44,TEXT,22)
            count=sum(n['part']==part.id for n in s.annotations)
            text(image,f'{count} attached note'+('s' if count!=1 else ''),1027,max(365,y+30),.40,MINT)
            wrap(image,'Choose Write, then draw in the central workspace. Notes follow this part.',1027,max(392,y+57),29,.38,MUTED,19)
        elif not self.tutor_visible:
            wrap(image,'Reach into the model.',1027,216,22,.61,TEXT,27)
            wrap(image,'Point and hold on a visible structure, or select a name in the list.',1027,289,28,.44,MUTED,23)
            wrap(image,'Cutaway reveals the inside. Separate spreads the parts apart.',1027,390,28,.42,MUTED,22)
        if self.challenge:
            rect(image,(268,202,715,65),(41,54,38));text(image,'CORRECT' if self.completed else 'FIND IT',281,223,.4,MINT)
            wrap(image,s.model.question,281,245,85,.42,TEXT,18)
        if self.tutor_visible:self.draw_tutor(image)
        text(image,self.message[:110],29,684,.39,MUTED)
        if self.mode=='Write':
            paint_gesture_icon(image,'point',28,691,23);text(image,'Write',56,709,.35,TEXT)
            paint_gesture_icon(image,'palm',145,691,23);text(image,'Lift / move',174,709,.35,TEXT)
            paint_gesture_icon(image,'point',310,691,23);text(image,'Next word / same part',338,709,.35,TEXT)
        else:
            paint_gesture_icon(image,'pinch',28,691,23);text(image,'Rotate',56,709,.35,TEXT)
            paint_gesture_icon(image,'pinch',145,691,23);paint_gesture_icon(image,'pinch',166,691,23);text(image,'Zoom',194,709,.35,TEXT)
            paint_gesture_icon(image,'point',278,691,23);text(image,'Inspect / write',306,709,.35,TEXT)
            paint_gesture_icon(image,'palm',477,691,23);paint_gesture_icon(image,'palm',500,691,23);text(image,'Separate',530,709,.35,TEXT)
            paint_gesture_icon(image,'palm',615,691,23);text(image,'Swipe: back / forward',643,709,.35,TEXT)
        text(image,self.input_status[:48],827,709,.32,MINT)
        if self.cursor is not None:
            point=tuple(np.clip(self.cursor,[0,0],[W-1,H-1]).astype(int));cv2.circle(image,point,11,MINT,2,AA);cv2.circle(image,point,2,TEXT,-1,AA)
            if self.hover:cv2.ellipse(image,point,(17,17),-90,0,360*self.hover_progress,GOLD,2,AA)
        if s.dirty and now-self.last_save>2:
            self.save_notes();self.last_save=now
        return image
