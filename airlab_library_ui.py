"""Scrollable science catalogue inside the same AirLab video feed."""
import time,webbrowser,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2,numpy as np
from airlab_app import AirLab,BG,PANEL,EDGE,TEXT,MUTED,MINT,GOLD,AA,text,rect,wrap
from airlab_catalog import CATEGORIES,Catalogue,sketchfab_auth
from airlab_import import load_model
from airlab_offline import prepare_all,summary
from airlab_tracking import paint_gesture_icon
from airlab_controls import sticky_hit,SwipeDetector


class LibraryAirLab(AirLab):
    def __init__(self,scene,renderer,notes_path,catalogue=None):
        self.library_open=False;self.part_scroll=0;self.auto_rotate=False;self.ready_only=False;self.hands_active=False
        self.bulk_stop=threading.Event();self.bulk_progress=None
        super().__init__(scene,renderer,notes_path)
        self.catalogue=catalogue or Catalogue();self.category='plants';self.group='plant_cells'
        self.provider='Sketchfab';self.items=[];self.item_scroll=0;self.chosen=None;self.next_cursor=None
        self.query='plant cell';self.edit_search=False;self.search_buffer=''
        self.job=None;self.job_kind=None;self.job_generation=0;self.generation=0
        self.worker=ThreadPoolExecutor(max_workers=1,thread_name_prefix='airlab-models')
        self.thumb_worker=ThreadPoolExecutor(max_workers=2,thread_name_prefix='airlab-images');self.thumbs={};self.thumb_jobs={};self.thumb_failed=set()
        self.library_message='Choose a subject, then a model. Online results are supplied by their credited providers.'
        self.library_drag=None;self.library_mouse_y=None;self.library_mouse_scrolled=False
        self.swipe=SwipeDetector();self.pages=[];self.page_index=-1;self.restoring=None;self.swipe_flash=None
        self.choose_group('plants','plant_cells');self.library_open=True

    # ---------- page history: swipe left = back, swipe right = forward ----------
    def current_page(self):
        if self.library_open:return {'key':f'library:{self.category}:{self.group}','library':True,'category':self.category,'group':self.group}
        m=self.scene.model;return {'key':f'model:{m.id}','library':False,'id':m.id,'name':m.name}

    def track_page(self,now):
        page=self.current_page()
        if self.restoring:
            idle=self.job is None or self.job.done()
            if page['key']==self.restoring['key'] or now>self.restoring['until'] or (idle and now>self.restoring['started']+.3):self.restoring=None
            else:return
        if 0<=self.page_index<len(self.pages) and self.pages[self.page_index]['key']==page['key']:return
        self.pages=self.pages[:self.page_index+1]+[page]
        if len(self.pages)>50:self.pages.pop(0)
        self.page_index=len(self.pages)-1

    def group_name(self,page):
        cat=next((c for c in CATEGORIES if c[0]==page['category']),None)
        return next((g[1] for g in cat[2] if g[0]==page['group']),cat[1]) if cat else 'models'

    def navigate(self,step,now=None):
        now=getattr(self,'clock',0.) if now is None else now
        index=self.page_index+step;page=self.pages[index] if 0<=index<len(self.pages) else None
        word='Back' if step<0 else 'Forward'
        self.swipe_flash={'dir':'left' if step<0 else 'right','until':now+.7,'ok':page is not None}
        if page is None:
            self.message=self.library_message='Nothing to go back to yet.' if step<0 else 'Nothing to go forward to.';return False
        self.finish_stroke();self.manip=None;self.zoom_control.reset();self.selection.reset();self.library_drag=None
        self.page_index=index;self.restoring={'key':page['key'],'until':now+20,'started':now}
        if page['library']:
            self.library_open=True;self.hover=None;self.ui_latched=None
            if (page['category'],page['group'])!=(self.category,self.group):self.choose_group(page['category'],page['group'])
            self.message=self.library_message=f"{word}: {self.group_name(page)} in the library.";return True
        slot=next((i for i,m in enumerate(self.scene.models) if m.id==page['id']),None)
        if slot is not None:
            self.scene.switch(slot);self.library_open=False;self.mode='Explore';self.challenge=False;self.part_scroll=0
            self.hover=None;self.ui_latched=None;self.rebuild_buttons()
            self.message=f"{word}: {page['name']}.";return True
        entry=next((e for e in list(self.catalogue.all_entries())+list(self.items) if e['id']==page['id']),None)
        if entry is None or (self.job and not self.job.done()):
            self.restoring=None;self.message=self.library_message=f"{page['name']} can't be opened right now.";return False
        self.message=self.library_message=f"{word}: loading {page['name']}..."
        self.start_job('load',self.import_entry,dict(entry));return True

    def draw_swipe_flash(self,image,now):
        f=self.swipe_flash
        if not f or now>f['until']:return
        x,y,s=(150 if f['dir']=='left' else 1130),360,(-1 if f['dir']=='left' else 1)
        overlay=image.copy();cv2.circle(overlay,(x,y),62,BG,-1,AA)
        color=MINT if f['ok'] else MUTED
        for a,b in (((x-28*s,y),(x+26*s,y)),((x+4*s,y-24),(x+28*s,y)),((x+28*s,y),(x+4*s,y+24))):cv2.line(overlay,a,b,color,9,AA)
        label=('Back' if s<0 else 'Forward') if f['ok'] else 'No page'
        text(overlay,label,x-len(label)*5,y+90,.5,TEXT)
        alpha=.85*min(1.,(f['until']-now)/.35);image[:]=cv2.addWeighted(overlay,alpha,image,1-alpha,0)

    def close(self):
        if self.tutor:self.tutor.close()
        self.bulk_stop.set()
        self.worker.shutdown(wait=False,cancel_futures=True);self.thumb_worker.shutdown(wait=False,cancel_futures=True)

    def rebuild_buttons(self):
        super().rebuild_buttons()
        self.buttons=[b for b in self.buttons if not b[0].startswith(('model:','part:'))]
        self.buttons.append(('browse',(28,83,206,47),'Browse models'))
        self.buttons.append(('auto_rotate',(770,78,225,40),'Stop rotation' if self.auto_rotate else 'Auto rotate'))
        self.buttons=[b for b in self.buttons if b[0]!='labels']+[('labels',(1010,78,230,40),'Labels: on' if self.show_labels else 'Labels: off')]
        parts=self.scene.model.parts;self.part_scroll=min(getattr(self,'part_scroll',0),max(0,len(parts)-10))
        for i,p in enumerate(parts[self.part_scroll:self.part_scroll+10]):self.buttons.append((f'part:{p.id}',(35,193+i*31,203,27),p.name[:26]))
        if len(parts)>10:
            self.buttons.extend([('parts_up',(35,518,97,33),'Up'),('parts_down',(141,518,97,33),'Down')])
        if not self.scene.model.question:self.buttons=[b for b in self.buttons if b[0]!='challenge']

    def activate(self,id):
        if id=='auto_rotate':
            self.auto_rotate=not self.auto_rotate;self.rebuild_buttons();return
        if id=='browse':
            self.finish_stroke();self.manip=None;self.zoom_control.reset();self.selection.reset();self.library_open=True;self.hover=None;self.ui_latched=None;return
        if id.startswith('parts_'):
            self.part_scroll=int(np.clip(self.part_scroll+(-8 if id=='parts_up' else 8),0,max(0,len(self.scene.model.parts)-10)));self.rebuild_buttons();return
        if getattr(self.scene.model,'imported',False):
            if id=='cut':self.message='This asset has no prepared cutaway. Surface geometry cannot create missing anatomy.';return
            if id=='explode' and len(self.scene.model.parts)==1:self.message='One mesh: rotate, zoom and annotate. No separate parts are supplied.';return
            if id=='source':
                url=self.scene.model.attribution.get('source')
                if url:webbrowser.open(url)
                return
        super().activate(id)

    def choose_group(self,category,group):
        self.generation+=1;self.category=category;self.group=group;self.item_scroll=0;self.next_cursor=None
        groups=next(c[2] for c in CATEGORIES if c[0]==category)
        self.query=next(g[2] for g in groups if g[0]==group)
        self.items=self.catalogue.initial(category,group)
        if self.ready_only:self.items=[e for e in self.items if self.catalogue.offline_ready(e)]
        self.chosen=self.items[0]['id'] if self.items else None
        self.library_message=f'{len(self.items)} starter entries. Search online for more models in this topic.'
        self.hover=None;self.library_drag=None

    def selected_entry(self):return next((i for i in self.items if i['id']==self.chosen),None)

    def library_buttons(self):
        buttons=[('lib:close',(1090,25,163,42),'Return to model'),('lib:search',(264,153,448,42),'Search: '+self.query[:38]),('lib:fetch',(726,153,134,42),'Search online'),('lib:provider',(872,153,157,42),self.provider),('lib:more',(1041,153,210,42),'More online results')]
        buttons.extend([('lib:download_all',(565,25,220,42),'Stop downloads' if self.job_kind=='bulk' and self.job else 'Download all'),('lib:ready',(800,25,270,42),'Show all models' if self.ready_only else 'Show ready offline')])
        for i,(id,label,_) in enumerate(CATEGORIES):buttons.append(('cat:'+id,(24,139+i*76,216,64),label))
        groups=next(c[2] for c in CATEGORIES if c[0]==self.category)
        width=min(185,974//len(groups))
        for i,(id,label,_) in enumerate(groups):buttons.append(('group:'+id,(265+i*width,88,width-10,44),label))
        for i,e in enumerate(self.items[self.item_scroll:self.item_scroll+4]):buttons.append(('entry:'+e['id'],(265,216+i*94,700,84),e['name']))
        buttons.extend([('lib:up',(265,606,136,39),'Scroll up'),('lib:down',(414,606,136,39),'Scroll down'),('lib:load',(987,492,264,45),'Load selected model'),('lib:source',(987,550,264,39),'View source & license')])
        return buttons

    def library_hit(self,point):
        if point is None:return None
        x,y=point
        return next((id for id,(a,b,w,h),_ in self.library_buttons() if a<=x<=a+w and b<=y<=b+h),None)

    def scroll_library(self,amount):
        self.item_scroll=int(np.clip(self.item_scroll+amount,0,max(0,len(self.items)-4)));self.hover=None;self.ui_latched=None

    def start_job(self,kind,fn,*args):
        if self.job and not self.job.done():self.library_message='One request is already running. You can keep browsing.';return
        self.job_kind=kind;self.job_generation=self.generation;self.job=self.worker.submit(fn,*args)
        self.library_message='Loading model...' if kind=='load' else 'Searching online...'

    def import_entry(self,entry):
        path=self.catalogue.obtain(entry);return load_model(path,entry)

    def install_model(self,model):
        self.finish_stroke()
        self.zoom_control.reset();self.selection.reset()
        self.auto_rotate=False
        # Keep one external model resident, preserving notes for all catalogue IDs.
        if len(self.scene.models)>4:self.scene.models[4]=model
        else:self.scene.models.append(model)
        self.scene.notes.setdefault(model.id,[]);self.scene.switch(4)
        if self.renderer:self.renderer.clear_meshes()
        self.part_scroll=0;self.rebuild_buttons();self.mode='Explore';self.challenge=False
        self.library_open=False;self.library_drag=None;self.hover=None;self.ui_latched=None
        self.message=f'Loaded {len(model.parts)} part{"" if len(model.parts)==1 else "s"}. '+('Animation is not played in this build.' if model.animated else 'Rotate, zoom, select and annotate.')

    def library_action(self,id):
        if id=='lib:download_all':
            if self.job and self.job_kind=='bulk':self.bulk_stop.set();self.library_message='Stopping after the current model...';return
            if self.job and not self.job.done():self.library_message='Wait for the current request before Download all.';return
            self.bulk_stop.clear();self.bulk_progress=None
            def progress(value):self.bulk_progress=value
            self.start_job('bulk',prepare_all,self.catalogue,self.catalogue.all_entries(),progress,self.bulk_stop)
            self.library_message='Preparing all known models for offline use...';return
        if id=='lib:ready':self.ready_only=not self.ready_only;self.choose_group(self.category,self.group);return
        if id.startswith('cat:'):
            category=id[4:];self.choose_group(category,next(c[2][0][0] for c in CATEGORIES if c[0]==category));return
        if id.startswith('group:'):self.choose_group(self.category,id[6:]);return
        if id.startswith('entry:'):self.chosen=id[6:];return
        if id=='lib:close':self.library_open=False;self.hover=None;self.ui_latched=None;return
        if id=='lib:up':self.scroll_library(-3);return
        if id=='lib:down':self.scroll_library(3);return
        if id=='lib:search':self.edit_search=True;self.search_buffer=self.query;return
        if id=='lib:provider':self.generation+=1;self.provider='Smithsonian' if self.provider=='Sketchfab' else 'Sketchfab';self.next_cursor=None;return
        if id=='lib:fetch':self.generation+=1;self.next_cursor=None;self.start_job('search',self.catalogue.search,self.provider,self.query,None);return
        if id=='lib:more':
            if self.next_cursor is None:self.library_message='Search online first; more results appear when the provider has another page.';return
            self.start_job('more',self.catalogue.search,self.provider,self.query,self.next_cursor);return
        entry=self.selected_entry()
        if not entry:self.library_message='Select a model in the list first.';return
        if id=='lib:source':
            if entry.get('source'):webbrowser.open(entry['source'])
            else:self.library_message='This teaching model is bundled with AirLab.'
            return
        if id=='lib:load':
            if entry['download']=='builtin':
                self.auto_rotate=False
                self.scene.switch(next(i for i,m in enumerate(self.scene.models) if m.id==entry['model']));self.library_open=False;self.mode='Explore';self.challenge=False;self.part_scroll=0;self.rebuild_buttons();self.hover=None;return
            if entry['provider']=='Sketchfab' and not self.catalogue.has_cached(entry):
                try:sketchfab_auth()
                except ValueError as exc:self.library_message=str(exc);return
            self.start_job('load',self.import_entry,dict(entry))

    def poll_jobs(self):
        if self.job and self.job.done():
            job,kind,generation=self.job,self.job_kind,self.job_generation;self.job=None
            try:
                result=job.result()
                if kind=='bulk':
                    self.bulk_progress=None
                    if self.ready_only:self.choose_group(self.category,self.group)
                    self.library_message=summary(result);return
                if generation!=self.generation:
                    self.library_message='Previous request finished. Choose Load again for the current topic.';return
                if kind=='load':self.install_model(result);return
                # Preserve bundled entries and selected NIH direct models when refreshing a topic.
                originals=self.items if kind=='more' else [e for e in self.catalogue.initial(self.category,self.group) if e['provider']!='Sketchfab']
                seen={e['id'] for e in originals};self.items=originals+[e for e in result['items'] if e['id'] not in seen]
                self.catalogue.remember(result['items'],self.category,self.group)
                if self.ready_only:self.items=[e for e in self.items if self.catalogue.offline_ready(e)]
                self.next_cursor=result['cursor'];self.item_scroll=min(self.item_scroll,max(0,len(self.items)-4))
                if not any(e['id']==self.chosen for e in self.items):self.chosen=self.items[0]['id'] if self.items else None
                self.library_message=('Offline cached results. ' if result.get('cached') else 'Online results loaded. ')+f'{len(self.items)} models; source categories are search matches, not expert review.'
            except Exception as exc:
                # Do not expose credential-bearing URLs or signed download links in UI/logs.
                self.library_message=('Download/search failed: '+str(exc))[:210] if isinstance(exc,ValueError) else 'Provider request failed. Check internet/access, or use a cached/bundled model.'
        for id,future in list(self.thumb_jobs.items()):
            if not future.done():continue
            del self.thumb_jobs[id]
            try:
                path=future.result()
                image=cv2.imread(str(path)) if path else None
                if image is not None and image.size<12000000:self.thumbs[id]=image
                else:self.thumb_failed.add(id)
            except Exception:self.thumb_failed.add(id)
        if len(self.thumbs)>32:self.thumbs.pop(next(iter(self.thumbs)))

    def update(self,hands,now):
        self.hands_active=bool(hands)
        # Swipe one open hand left = back, right = forward. Off while writing or dragging.
        swipe=self.swipe.update(hands,now,self.mode!='Write' and not self.stroke and not self.library_drag)
        if swipe:self.navigate(-1 if swipe=='left' else 1,now);self.cursor=None;return
        if not self.library_open:
            super().update(hands,now)
            if getattr(self.scene.model,'imported',False):
                self.scene.open=False
                if len(self.scene.model.parts)==1:self.scene.target_explode=0
            return
        if not hands:
            self.selection.miss(now);self.cursor=None;self.prev_pinches=set();self.library_drag=None
            if self.selection.target is None:self.hover=None;self.ui_latched=None
            return
        h=next((h for h in hands if h.key==self.pointer.owner),sorted(hands,key=lambda h:h.key)[0]);self.cursor=self.pointer.update(h,now)
        target=sticky_hit(self.cursor,self.library_buttons(),self.selection.target)
        pinched={v.key for v in hands if v.pinch};rising=pinched-self.prev_pinches;self.prev_pinches=pinched
        # Pinch and drag in the model list scrolls; release without dragging selects the card.
        if h.pinch and 265<self.cursor[0]<965 and 211<self.cursor[1]<596:
            self.selection.miss(now)
            if self.library_drag is None:
                if h.key not in rising:return
                self.library_drag=(h.key,float(h.tip[1]),self.item_scroll,target,False)
            else:
                key,y,start,original,moved=self.library_drag
                if key==h.key:
                    delta=y-float(h.tip[1]);moved=moved or abs(delta)>24
                    self.library_drag=(key,y,start,original,moved)
                    self.item_scroll=int(np.clip(start+int(delta/55),0,max(0,len(self.items)-4)))
            return
        if self.library_drag is not None:
            key,y,start,original,moved=self.library_drag;self.library_drag=None
            if key==h.key and not h.pinch and not moved and abs(y-float(h.tip[1]))<22 and original and target==original:
                self.library_action(original);self.selection.update(original,False,True,now,h.key)
            self.hover=None;return
        if target and (h.pointing or h.pinch):
            fire=self.selection.update(target,h.pointing,h.key in rising,now,h.key)
            self.hover=target;self.hover_progress=self.selection.progress
            if fire:
                self.library_action(target);self.ui_latched=target
        else:self.selection.miss(now);self.hover=None;self.ui_latched=None;self.hover_progress=0.

    def mouse(self,event,x,y,flags,param=None):
        if not self.library_open:
            if event==cv2.EVENT_LBUTTONDOWN and self.button_at((x,y))!='auto_rotate':self.auto_rotate=False
            if event==cv2.EVENT_MOUSEWHEEL and x<253:
                delta=(flags>>16)&65535;delta=delta-65536 if delta>=32768 else delta
                self.part_scroll=int(np.clip(self.part_scroll+(-3 if delta>0 else 3),0,max(0,len(self.scene.model.parts)-10)));self.rebuild_buttons();return
            super().mouse(event,x,y,flags,param);return
        self.cursor=np.array([x,y],float)
        if event==cv2.EVENT_MOUSEWHEEL:
            delta=(flags>>16)&65535;delta=delta-65536 if delta>=32768 else delta;self.scroll_library(-3 if delta>0 else 3)
        elif event==cv2.EVENT_LBUTTONDOWN:
            target=self.library_hit(self.cursor)
            if target:self.library_action(target)

    def handle_key(self,key):
        if self.edit_search:
            if key==27:self.edit_search=False
            elif key in (10,13):
                self.query=self.search_buffer.strip() or self.query;self.edit_search=False;self.next_cursor=None;self.generation+=1
                self.start_job('search',self.catalogue.search,self.provider,self.query,None)
            elif key in (8,127):self.search_buffer=self.search_buffer[:-1]
            elif 32<=key<127 and len(self.search_buffer)<100:self.search_buffer+=chr(key)
            return True
        if key in (ord('['),ord(']')):self.navigate(-1 if key==ord('[') else 1);return True
        if key==ord('b'):self.activate('browse');return True
        if key==ord('a') and not self.library_open:self.activate('auto_rotate');return True
        if self.library_open:
            if key in (ord('j'),84):self.scroll_library(3)
            elif key in (ord('k'),82):self.scroll_library(-3)
            elif key==ord('/'):self.edit_search=True;self.search_buffer=self.query
            elif key not in (27,ord('q'),255):return True
        return False

    def frame(self,dt,now):
        self.clock=now;self.poll_jobs();self.track_page(now)
        image=self.draw_frame(dt,now);self.draw_swipe_flash(image,now)
        return image

    def draw_frame(self,dt,now):
        if not self.library_open:
            if self.auto_rotate and self.mode=='Explore' and not self.hands_active and not self.mouse_down and not self.stroke:self.scene.yaw+=max(0,min(dt,.1))*.45
            image=super().frame(dt,now)
            rect(image,(0,72,1280,73),BG);rect(image,(28,83,206,47),(65,81,53));rect(image,(28,83,206,47),MINT,False)
            text(image,'Browse models',44,112,.52,TEXT)
            text(image,self.scene.model.name[:35],267,111,.64,TEXT)
            rect(image,(770,78,225,40),PANEL);rect(image,(770,78,225,40),MINT,False)
            text(image,'Stop rotation' if self.auto_rotate else 'Auto rotate',785,104,.46,TEXT)
            rect(image,(1010,78,230,40),(65,81,53) if self.show_labels else PANEL);rect(image,(1010,78,230,40),MINT if self.show_labels else EDGE,False)
            text(image,'Labels: on' if self.show_labels else 'Labels: off',1025,104,.46,TEXT)
            text(image,'B: library  /  N: labels  /  wheel over structures: scroll',267,135,.34,MUTED)
            if getattr(self.scene.model,'imported',False):
                a=self.scene.model.attribution
                if not self.tutor_visible:
                    rect(image,(1019,455,229,127),PANEL)
                    text(image,a.get('provider','')[:26],1027,474,.36,MINT)
                    wrap(image,a.get('author','')[:58],1027,495,31,.35,MUTED,17)
                    wrap(image,a.get('license',''),1027,536,31,.34,MUTED,17)
                rect(image,(254,566,740,30),BG);text(image,'IMPORTED MODEL / LABELS CHECKED BY AIRLAB',339,586,.30,MUTED)
                if not self.scene.selected and not self.tutor_visible:
                    rect(image,(1020,376,230,76),PANEL);wrap(image,'Labels are checked by AirLab. Parts the creator did not build cannot be revealed.',1027,392,29,.38,MUTED,19)
                for id,box,label in self.buttons:
                    if id=='cut' or id=='explode' and len(self.scene.model.parts)==1:
                        rect(image,box,PANEL);rect(image,box,EDGE,False);text(image,'No cutaway' if id=='cut' else 'One mesh',box[0]+12,box[1]+27,.43,MUTED)
            return image
        image=np.full((720,1280,3),BG,np.uint8)
        text(image,'AIRLAB',27,48,.94,TEXT,2);text(image,'SCIENCE MODEL LIBRARY',211,45,.47,MINT)
        text(image,'SUBJECTS',27,111,.37,MUTED)
        entry=self.selected_entry()
        rect(image,(978,215,280,382),PANEL)
        for id,box,label in self.library_buttons():
            active=(id=='cat:'+self.category or id=='group:'+self.group or id=='entry:'+str(self.chosen))
            rect(image,box,(65,81,53) if active else PANEL);rect(image,box,MINT if active else EDGE,False)
            x,y,w,h=box
            if id.startswith('entry:'):
                e=next(v for v in self.items if 'entry:'+v['id']==id)
                thumb=self.thumbs.get(e['id'])
                if thumb is not None:
                    th,tw=thumb.shape[:2];factor=min(104/tw,68/th);res=cv2.resize(thumb,(max(1,round(tw*factor)),max(1,round(th*factor))))
                    image[y+8:y+8+res.shape[0],x+8:x+8+res.shape[1]]=res
                else:
                    rect(image,(x+8,y+8,104,68),(54,49,37));text(image,'3D',x+35,y+50,.70,MUTED)
                    if e.get('thumbnail') and e['id'] not in self.thumb_jobs and e['id'] not in self.thumb_failed and len(self.thumb_jobs)<6:
                        self.thumb_jobs[e['id']]=self.thumb_worker.submit(self.catalogue.thumbnail,dict(e))
                text(image,label[:55],x+126,y+24,.46,TEXT)
                text(image,(e['provider']+' / '+e.get('author',''))[:73],x+126,y+46,.34,MUTED)
                badge='READY OFFLINE / 3D' if self.catalogue.offline_ready(e) else ('CACHED / OFFLINE' if self.catalogue.has_cached(e) else ('ACCOUNT FOR DOWNLOAD' if e['download']=='account' else 'ONLINE DOWNLOAD'))
                text(image,badge+(' / STATIC' if e.get('animated') else '')+'  |  '+e.get('license','')[:42],x+126,y+68,.32,MINT)
            else:text(image,label[:42],x+12,y+int(h*.63),.43 if id.startswith('group:') else .46,TEXT)
            if id==self.hover:cv2.line(image,(x,y+h-2),(x+int(w*self.hover_progress),y+h-2),GOLD,2,AA)
        if entry:
            y=wrap(image,entry['name'],991,242,26,.55,TEXT,25)+9
            y=wrap(image,entry.get('description',''),991,y,34,.36,MUTED,19)
            y=max(378,y+10)
            wrap(image,'By '+entry.get('author','Unknown'),991,y,36,.34,MINT,17)
            wrap(image,entry.get('license',''),991,min(446,y+37),36,.34,MUTED,17)
        else:wrap(image,'No starter models in this topic yet. Select Search online to find them.',991,247,29,.44,MUTED,23)
        shown=min(len(self.items),self.item_scroll+4)
        text(image,f'{self.item_scroll+1 if self.items else 0}-{shown} of {len(self.items)} loaded entries',568,630,.39,MUTED)
        message=self.library_message
        if self.job and self.job_kind=='bulk' and self.bulk_progress:
            p=self.bulk_progress;message=f"Downloading: {p['processed']}/{p['total']} checked | {p['ready']} ready | {p['failed']} failed | {p['current'][:60]}"
        wrap(image,message,27,674,155,.38,MUTED,19)
        paint_gesture_icon(image,'point',26,695,21);text(image,'Point + hold: choose',54,711,.32,TEXT)
        paint_gesture_icon(image,'pinch',259,695,21);text(image,'Drag list: scroll',287,711,.32,TEXT)
        paint_gesture_icon(image,'palm',395,695,21);text(image,'Swipe: back / forward',423,711,.32,TEXT)
        text(image,'Mouse wheel: scroll  /  B: library  /  /: search  /  [ ]: back / forward',565,711,.32,MUTED)
        if self.edit_search:
            rect(image,(264,151,448,46),(56,70,47));text(image,self.search_buffer[-42:]+'_',275,181,.48,TEXT)
            text(image,'Type in local preview; Enter searches',273,209,.32,MINT)
        if self.cursor is not None:
            p=tuple(np.clip(self.cursor,[0,0],[1279,719]).astype(int));cv2.circle(image,p,10,MINT,2,AA)
            if self.hover:cv2.ellipse(image,p,(16,16),-90,0,360*self.hover_progress,GOLD,2,AA)
        return image
