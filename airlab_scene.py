"""Perspective GPU rendering, ray/triangle picking, and model-local annotations."""
import json, math
from pathlib import Path
import numpy as np
import cv2

W,H=1280,720

def rotation(yaw,pitch):
    c,s=math.cos(yaw),math.sin(yaw);a,b=math.cos(pitch),math.sin(pitch)
    return np.array([[c,0,s,0],[b*s,a,-b*c,0],[-a*s,b,a*c,0],[0,0,0,1]],float)


def translation(p):
    m=np.eye(4);m[:3,3]=p;return m


class Scene:
    def __init__(self,models):
        self.models=models;self.index=0;self.yaw=-.15;self.pitch=.10;self.zoom=1.
        self.open=True;self.explode=0.;self.target_explode=0.
        self.selected=None;self.notes={m.id:[] for m in models};self.undo=[]
        self.view=translation((0,0,-6.2));self.projection=np.zeros((4,4))
        f=1/math.tan(math.radians(42)/2);near,far=.1,40
        self.projection[:]=[[f/(W/H),0,-(2*610/W-1),0],[0,f,2*368/H-1,0],[0,0,-(far+near)/(far-near),-2*far*near/(far-near)],[0,0,-1,0]]
        self.inv_camera=np.linalg.inv(self.projection@self.view)
        self.dirty=False;self.triangles={}

    @property
    def model(self):return self.models[self.index]
    @property
    def parts(self):return {p.id:p for p in self.model.parts}
    @property
    def annotations(self):return self.notes[self.model.id]

    def switch(self,index):
        self.index=index;self.selected=None;self.triangles.clear();self.notes.setdefault(self.model.id,[]);self.reset_pose()

    def reset_pose(self):
        self.yaw=-.15;self.pitch=.10;self.zoom={'heart':.82,'lungs':.85}.get(self.model.id,1.);self.explode=0.;self.target_explode=0.;self.open=not getattr(self.model,'imported',False)
        if getattr(self.model,'imported',False):self.pitch=.55

    def tick(self,dt):
        self.explode+=(self.target_explode-self.explode)*(1-math.exp(-dt*9))

    def matrix(self,part):
        global_m=rotation(self.yaw,self.pitch);global_m[:3,:3]*=self.zoom
        return global_m@translation(np.array(part.center)+np.array(part.spread)*self.explode)

    def project(self,points,part=None):
        p=np.atleast_2d(points);m=self.view if part is None else self.view@self.matrix(part)
        clip=np.c_[p,np.ones(len(p))]@(self.projection@m).T
        good=clip[:,3]>.1;ndc=clip[:,:3]/np.maximum(clip[:,3,None],.001)
        return np.c_[(ndc[:,0]+1)*W/2,(1-ndc[:,1])*H/2],good

    def ray(self,point):
        x,y=point;v=[]
        for z in [-1,1]:
            p=self.inv_camera@np.array([2*x/W-1,1-2*y/H,z,1]);v.append(p[:3]/p[3])
        d=v[1]-v[0];return v[0],d/np.linalg.norm(d)

    def pick(self,point):
        origin,direction=self.ray(point);best=float('inf');hit=None
        for part in self.model.parts:
            inv=np.linalg.inv(self.matrix(part));o=(inv@np.r_[origin,1])[:3];d=inv[:3,:3]@direction
            key=id(part.mesh)
            if key not in self.triangles:
                v=part.mesh.vertices[:,:3][part.mesh.indices.reshape(-1,3)].astype(float)
                self.triangles[key]=(v[:,0],v[:,1]-v[:,0],v[:,2]-v[:,0])
            v0,e1,e2=self.triangles[key]
            h=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,h)
            ok=np.abs(det)>1e-9;invdet=np.divide(1,det,out=np.zeros_like(det),where=ok)
            s=o-v0;u=np.einsum('ij,ij->i',s,h)*invdet
            q=np.cross(s,e1);v=q@d*invdet;t=np.einsum('ij,ij->i',e2,q)*invdet
            ok&=(u>=0)&(v>=0)&(u+v<=1)&(t>.001)
            if part.shell and self.open:ok&=(o[2]+t*d[2]<=0.)
            t=np.where(ok,t,np.inf);i=int(t.argmin())
            if t[i]<best:best=float(t[i]);hit=(part.id,o+d*t[i])
        return hit

    def ink_point(self,point,part,plane):
        """Intersect a screen ray with a camera-parallel plane through the selected part.
        Store the result in the part's own coordinate system, not screen coordinates.
        """
        o,d=self.ray(point)
        if abs(d[2])<1e-9:return None
        t=(plane-o[2])/d[2]
        world=o+d*t
        return (np.linalg.inv(self.matrix(part))@np.r_[world,1])[:3]

    def add_note(self,note):
        self.undo.append((self.model.id,json.loads(json.dumps(self.annotations))))
        self.undo=self.undo[-30:];self.annotations.append(note)
        self.dirty=True

    def undo_note(self):
        # Undo only within the active model, even after switching models.
        for i in range(len(self.undo)-1,-1,-1):
            key,notes=self.undo[i]
            if key==self.model.id:
                self.notes[key]=notes;del self.undo[i];self.dirty=True;return True
        return False

    def save(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        data={'format':'airlab-notes','version':1,'models':self.notes}
        temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(data,indent=2),encoding='utf-8');temp.replace(path);self.dirty=False

    def load(self,path):
        path=Path(path)
        if not path.exists():return
        data=json.loads(path.read_text(encoding='utf-8'))
        if data.get('format')!='airlab-notes' or data.get('version')!=1:raise ValueError('Unsupported AirLab notes file')
        clean={m.id:[] for m in self.models}
        known={m.id:{p.id for p in m.parts} for m in self.models}
        for model_id,notes in data.get('models',{}).items():
            valid=known.get(model_id)
            clean[model_id]=[]
            if not isinstance(notes,list) or len(notes)>500:raise ValueError('Invalid note count')
            for note in notes:
                if not isinstance(note.get('part'),str):raise ValueError('Invalid note part')
                if valid is not None and note['part'] not in valid:continue
                points=np.asarray(note.get('points'),float)
                if points.ndim!=2 or points.shape[1]!=3 or not 1<=len(points)<=1800 or not np.isfinite(points).all() or np.abs(points).max()>30:raise ValueError('Invalid note geometry')
                kind=note.get('kind')
                if kind not in ('ink','label'):raise ValueError('Invalid note kind')
                clean[model_id].append({'part':note['part'],'kind':kind,'points':points.tolist()})
        self.notes=clean;self.dirty=False;self.undo=[]


VERTEX='''#version 330
in vec3 in_position; in vec3 in_normal; in vec3 in_color;
uniform mat4 model; uniform mat4 view; uniform mat4 projection;
out vec3 position; out vec3 normal; out vec3 local_position; out vec3 vertex_color;
void main(){ vertex_color=in_color; vec4 world=model*vec4(in_position,1); position=world.xyz;
normal=normalize(mat3(model)*in_normal); local_position=in_position;
gl_Position=projection*view*world; }
'''
FRAGMENT='''#version 330
in vec3 position; in vec3 normal; in vec3 local_position; in vec3 vertex_color;
uniform vec3 color; uniform bool cutaway; uniform bool selected;
out vec4 fragment;
void main(){ if(cutaway && local_position.z>0.0) discard;
vec3 N=normalize(normal);
vec3 L=normalize(vec3(-.5,1.,1.4)); vec3 V=normalize(vec3(0,0,6.2)-position);
if(dot(N,V)<0.)N=-N;
float diffuse=max(dot(N,L),0.); float spec=pow(max(dot(N,normalize(L+V)),0.),42.);
float rim=pow(1.-max(dot(N,V),0.),2.5);
vec3 c=color*vertex_color*(.32+.68*diffuse)+vec3(.24)*spec+vec3(.12,.19,.20)*rim;
if(selected)c+=vec3(.12,.20,.15)+vec3(.2,.55,.35)*rim;
fragment=vec4(c,1.); }
'''

class Renderer:
    def __init__(self,scale=.75):
        import moderngl
        self.gl=moderngl;self.ctx=None;errors=[];self.resources=[];self.meshes={};self.mesh_resources=[]
        for options in ({},{'backend':'egl'}):
            try:self.ctx=moderngl.create_standalone_context(require=330,**options);break
            except Exception as exc:errors.append(str(exc))
        if self.ctx is None:raise RuntimeError('AirLab needs OpenGL 3.3. Update your GPU driver. '+str(errors))
        c=self.ctx;self.program=c.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT);self.resources.append(self.program)
        self.size=(round(W*scale),round(H*scale));texture=c.texture(self.size,4);depth=c.depth_renderbuffer(self.size)
        self.fbo=c.framebuffer([texture],depth);self.resources.extend([texture,depth,self.fbo])
        self.device=c.info.get('GL_RENDERER','OpenGL');print('AirLab 3D:',self.device)

    def render(self,scene,background):
        c=self.ctx;p=self.program;self.fbo.use();c.viewport=(0,0,*self.size);self.fbo.clear(0,0,0,0,depth=1)
        c.enable_only(self.gl.DEPTH_TEST)
        for name,m in [('view',scene.view),('projection',scene.projection)]:p[name].write(m.T.astype('f4').tobytes())
        for part in scene.model.parts:
            key=id(part.mesh)
            if key not in self.meshes:
                colors=part.mesh.colors if part.mesh.colors is not None else np.ones((len(part.mesh.vertices),3),dtype='f4')
                vbo=c.buffer(np.c_[part.mesh.vertices,colors].astype('f4').tobytes());ibo=c.buffer(part.mesh.indices.tobytes())
                vao=c.vertex_array(p,[(vbo,'3f 3f 3f','in_position','in_normal','in_color')],ibo)
                self.meshes[key]=vao;self.mesh_resources.extend([vbo,ibo,vao])
            p['model'].write(scene.matrix(part).T.astype('f4').tobytes())
            p['color'].value=part.color if part.mesh.colors is None else (1.,1.,1.);p['cutaway'].value=part.shell and scene.open;p['selected'].value=part.id==scene.selected
            self.meshes[key].render()
        raw=np.frombuffer(self.fbo.read(components=4,alignment=1),np.uint8).reshape(self.size[1],self.size[0],4)[::-1]
        if self.size!=(W,H):raw=cv2.resize(raw,(W,H),interpolation=cv2.INTER_LINEAR)
        alpha=raw[:,:,3:4].astype('f4')/255
        # RGB values at resized edges are already premultiplied against black.
        return np.clip(background.astype('f4')*(1-alpha)+raw[:,:,:3][:,:,::-1],0,255).astype('uint8')

    def clear_meshes(self):
        for r in reversed(self.mesh_resources):r.release()
        self.mesh_resources=[];self.meshes={}

    def close(self):
        self.clear_meshes()
        for r in reversed(self.resources):r.release()
        self.ctx.release()
