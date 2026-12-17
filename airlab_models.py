"""Original procedural teaching meshes. Units/layout are schematic, not anatomy scans.
Science references and model limitations: README.md. No downloaded model assets.
"""
from dataclasses import dataclass
import numpy as np

@dataclass
class Mesh:
    vertices: np.ndarray  # xyz, normals
    indices: np.ndarray
    colors: np.ndarray | None = None

@dataclass
class Part:
    id: str
    name: str
    description: str
    color: tuple
    center: tuple
    spread: tuple
    mesh: Mesh
    shell: bool = False
    unnamed: bool = False

@dataclass
class Model:
    id: str
    name: str
    subtitle: str
    question: str
    answer: str
    parts: list


def ellipsoid(scale=(1,1,1), exponent=1., rings=22, sides=40):
    phi=np.linspace(0,np.pi,rings+1)[:,None]
    theta=np.linspace(0,2*np.pi,sides+1)[None,:]
    xyz=np.stack(np.broadcast_arrays(np.sin(phi)*np.cos(theta),np.cos(phi),np.sin(phi)*np.sin(theta)),axis=-1)
    p=np.sign(xyz)*np.abs(xyz)**exponent*np.array(scale)
    # Gradient of sum(abs(x/scale)**(2/exponent)) = 1.
    n=np.sign(p)*np.maximum(np.abs(p/scale),1e-8)**(2/exponent-1)/scale
    n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-8)
    idx=[]
    for j in range(rings):
        for i in range(sides):
            a=j*(sides+1)+i;b=a+sides+1
            idx.extend((a,b,a+1,a+1,b,b+1))
    return Mesh(np.concatenate((p,n),axis=-1).reshape(-1,6).astype('f4'),np.array(idx,'i4'))


def tube(path,radius=.08,sides=12):
    path=np.asarray(path,float);verts=[];indices=[]
    for i,p in enumerate(path):
        direction=path[min(i+1,len(path)-1)]-path[max(0,i-1)]
        direction/=max(np.linalg.norm(direction),1e-9)
        helper=np.array([0.,1.,0.]) if abs(direction[1])<.9 else np.array([1.,0.,0.])
        u=np.cross(direction,helper);u/=np.linalg.norm(u);v=np.cross(direction,u)
        for t in np.linspace(0,2*np.pi,sides,endpoint=False):
            n=np.cos(t)*u+np.sin(t)*v;verts.append(np.r_[p+radius*n,n])
        if i:
            for k in range(sides):
                a=(i-1)*sides+k;b=(i-1)*sides+(k+1)%sides;c=i*sides+k;d=i*sides+(k+1)%sides
                indices.extend((a,c,b,b,c,d))
    # Open lumen ends intentionally retained for tubes and vessels.
    return Mesh(np.array(verts,'f4'),np.array(indices,'i4'))


def shifted(mesh,offset):
    v=mesh.vertices.copy();v[:,:3]+=offset
    return Mesh(v,mesh.indices.copy())


def combine(*meshes):
    vertices=[];indices=[];n=0
    for m in meshes:
        vertices.append(m.vertices);indices.append(m.indices+n);n+=len(m.vertices)
    return Mesh(np.concatenate(vertices),np.concatenate(indices))


def ring(radius=.28,thickness=.045):
    t=np.linspace(0,2*np.pi,45)
    return tube(np.c_[radius*np.cos(t),np.zeros_like(t),radius*np.sin(t)],thickness)


def mitochondrion():
    body=ellipsoid((.35,.16,.15))
    # Raised folds are a schematic indication of the inner membrane.
    folds=[]
    for x in np.linspace(-.23,.23,5):
        folds.append(tube([(x,-.09,.13),(x+.035,0,.175),(x,.09,.13)],.025,8))
    return combine(body,*folds)


def cell(plant):
    parts=[]
    def add(id,name,desc,color,center,spread,mesh,shell=False):
        parts.append(Part(id,name,desc,color,center,spread,mesh,shell))
    if plant:
        add('wall','Cell wall','A cellulose-rich layer that supports and protects the cell.',(.25,.66,.43),(0,0,0),(0,0,-.35),ellipsoid((1.58,1.2,.83),.34),True)
    add('membrane','Cell membrane','A selective boundary controlling movement into and out of the cell.',(.28,.78,.70),(0,0,0),(0,0,-.16),ellipsoid((1.48,1.1,.75),.4 if plant else 1),True)
    add('cytoplasm','Cytoplasm','Contains the cytosol and organelles; many cellular reactions occur here.',(.18,.40,.45),(0,0,0),(0,0,-.05),ellipsoid((1.39,1.02,.67),.45 if plant else 1),True)
    if plant:
        add('vacuole','Central vacuole','Stores water and solutes and helps maintain turgor pressure.',(.32,.63,.85),(.45,-.03,.1),(.52,-.14,.25),ellipsoid((.69,.73,.48)))
    nucleus=(-.65,.22,.18) if plant else (-.35,.17,.1)
    add('nucleus','Nucleus','Houses most of the cell\'s DNA inside a nuclear envelope.',(.61,.43,.88),nucleus,(-.46,.3,.35),ellipsoid((.43,.43,.38)),True)
    add('nucleolus','Nucleolus','A region inside the nucleus where ribosomal subunits are assembled.',(.92,.57,.85),(nucleus[0]+.08,nucleus[1]+.02,nucleus[2]+.10),(-.45,.35,.7),ellipsoid((.14,.14,.13)))
    mito_mesh=combine(shifted(mitochondrion(),(0,0,0)),shifted(mitochondrion(),(.35,.12,-.15)))
    add('mitochondria','Mitochondria','Produce much of the cell\'s ATP through aerobic respiration.',(.99,.59,.27),(-.55,-.59,.25),(-.55,-.45,.3),mito_mesh)
    if plant:
        chloros=[]
        for center in [(-1.02,-.2,.2),(.86,.7,.15),(.95,-.75,.18)]:
            chloros.append(shifted(ellipsoid((.25,.12,.13)),center))
            for dx in [-.1,0,.1]:chloros.append(shifted(ellipsoid((.045,.08,.025)),(center[0]+dx,center[1],center[2]+.12)))
        add('chloroplasts','Chloroplasts','Use light energy in photosynthesis. Both plant and animal cells have mitochondria.',(.47,.84,.30),(0,0,0),(.4,.4,.5),combine(*chloros))
    else:
        add('lysosome','Lysosome','Breaks down macromolecules and worn-out cell components.',(.96,.72,.30),(.85,-.27,.25),(.5,-.4,.35),ellipsoid((.19,.19,.19)))
    stacks=[]
    for i in range(4):
        x=np.linspace(-.32,.32,20);y=.15*np.cos(x*5)+i*.09
        stacks.append(tube(np.c_[x,y,np.zeros_like(x)],.035))
    add('golgi','Golgi apparatus','Modifies, sorts and packages proteins and lipids.',(.96,.43,.48),(.45,.55,.4) if not plant else (.1,-.73,.43),(.4,.36,.6),combine(*stacks))
    er=[]
    for i in range(4):
        x=np.linspace(-.33,.33,26)
        er.append(tube(np.c_[x,.07*np.sin(x*17)+i*.1,np.zeros_like(x)],.026))
    add('er','Endoplasmic reticulum','Rough ER supports protein processing; smooth ER participates in lipid synthesis.',(.44,.67,.97),(-.35,.65,.1),(-.2,.55,.15),combine(*er))
    beads=[]
    rng=np.random.default_rng(14)
    for i in range(22):
        p=rng.uniform([-1,-.7,.4],[1,.7,.55])
        beads.append(shifted(ellipsoid((.035,.035,.035),rings=5,sides=8),p))
    add('ribosomes','Ribosomes','Build proteins by translating messenger RNA.',(.98,.88,.58),(0,0,0),(0,.1,.8),combine(*beads))
    return Model('plant' if plant else 'animal','Plant cell' if plant else 'Animal cell',
        'Organelles / structure & function','Find the organelle that produces much of the cell\'s ATP.','mitochondria',parts)


def heart():
    p=[]
    def add(id,name,desc,c,pos,spread,mesh,shell=False):p.append(Part(id,name,desc,c,pos,spread,mesh,shell))
    # Schematic envelope, deliberately not a diagnostic anatomical model.
    mesh=ellipsoid((1.02,1.18,.66),rings=30,sides=48)
    v=mesh.vertices.copy();y=v[:,1];v[:,0]*=.74+.26*(y+1.18)/2.36;v[:,0]+=.18*(-y)
    # Recompute normals after deformation by averaged triangle face normals.
    mesh=Mesh(v,mesh.indices);mesh=recompute_normals(mesh)
    add('muscle','Heart muscle','The myocardium contracts to pump blood through the circulation.',(.73,.22,.33),(0,-.04,0),(0,0,-.35),mesh,True)
    add('ra','Right atrium','Receives blood returning from the body through the venae cavae.',(.30,.57,.92),(-.43,.43,.05),(-.4,.38,.3),ellipsoid((.35,.34,.38)))
    add('rv','Right ventricle','Pumps blood toward the lungs through the pulmonary trunk.',(.35,.66,.91),(-.35,-.42,.04),(-.44,-.4,.35),ellipsoid((.37,.48,.39)))
    add('la','Left atrium','Receives oxygenated blood returning from the lungs through pulmonary veins.',(.97,.44,.49),(.43,.43,-.04),(.4,.38,.3),ellipsoid((.33,.31,.34)))
    add('lv','Left ventricle','Pumps blood into the aorta for distribution to the body.',(.94,.30,.40),(.38,-.43,0),(.44,-.4,.35),ellipsoid((.4,.52,.39)))
    add('septum','Septum','Separates the right and left sides of the heart.',(.96,.67,.55),(0,-.12,.02),(0,-.3,.55),ellipsoid((.08,.76,.32)))
    add('tricuspid','Tricuspid valve','Helps prevent backflow from the right ventricle into the right atrium.',(.95,.85,.65),(-.39,.08,.15),(-.55,0,.6),ring(.24))
    add('mitral','Mitral valve','Helps prevent backflow from the left ventricle into the left atrium.',(.97,.79,.56),(.4,.07,.12),(.55,0,.6),ring(.23))
    add('aorta','Aorta','Carries blood from the left ventricle into systemic circulation.',(.94,.35,.34),(.2,.86,0),(.2,.5,.2),tube([(0,-.3,0),(0,.15,0),(.1,.5,0),(.4,.58,0),(.63,.4,-.1),(.63,0,-.2)],.14,20))
    add('pulmonary','Pulmonary trunk','Carries blood from the right ventricle toward the lungs.',(.39,.61,.97),(-.18,.77,.25),(-.3,.5,.45),combine(tube([(0,-.3,0),(0,.3,0),(-.4,.46,0)],.12),tube([(0,.25,0),(.38,.45,0)],.095)))
    add('vena','Venae cavae','Return systemic venous blood to the right atrium.',(.41,.54,.87),(-.78,.22,-.14),(-.55,.1,.05),tube([(0,-.8,0),(0,.15,0),(0,.95,0)],.12))
    add('pv','Pulmonary veins','Return blood from the lungs to the left atrium.',(.93,.50,.57),(.77,.43,-.15),(.65,.15,.05),combine(tube([(-.2,0,0),(.2,.18,0)],.09),tube([(-.2,0,0),(.25,-.15,0)],.09)))
    return Model('heart','Human heart','Schematic / patient right is screen left', 'Find the chamber that pumps blood to the body.','lv',p)


def recompute_normals(mesh):
    v=mesh.vertices.copy();tri=mesh.indices.reshape(-1,3);xyz=v[:,:3];n=np.zeros_like(xyz)
    normal=np.cross(xyz[tri[:,1]]-xyz[tri[:,0]],xyz[tri[:,2]]-xyz[tri[:,0]])
    # Align with existing outward normals regardless of winding.
    normal*=np.where((normal*v[tri[:,0],3:]).sum(1)<0,-1,1)[:,None]
    for k in range(3):np.add.at(n,tri[:,k],normal)
    v[:,3:]=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
    return Mesh(v,mesh.indices)


def lungs():
    p=[]
    def add(id,name,desc,c,pos,spread,mesh,shell=False):p.append(Part(id,name,desc,c,pos,spread,mesh,shell))
    right=combine(shifted(ellipsoid((.47,.52,.44)),(0,.45,0)),shifted(ellipsoid((.49,.29,.44)),(0,-.07,0)),shifted(ellipsoid((.52,.45,.46)),(0,-.58,0)))
    left=combine(shifted(ellipsoid((.41,.62,.42)),(0,.35,0)),shifted(ellipsoid((.46,.48,.43)),(.03,-.53,0)))
    add('right_lung','Right lung','Has three lobes. Air travels through branching airways within it.',(.92,.49,.55),(-.72,-.04,0),(-.65,0,-.12),right,True)
    add('left_lung','Left lung','Has two lobes and space for the heart on its medial side.',(.94,.57,.61),(.73,-.05,0),(.65,0,-.12),left,True)
    add('trachea','Trachea','Conducts air toward the bronchi; cartilage supports its wall.',(.65,.83,.81),(0,.83,.1),(0,.4,0),tube([(0,-.47,0),(0,.55,0)],.13,20))
    add('bronchi','Primary bronchi','Carry air from the trachea into the right and left lungs.',(.95,.78,.47),(0,.2,.08),(0,.08,.4),combine(tube([(0,.18,0),(-.35,-.1,0),(-.66,-.25,0)],.105),tube([(0,.18,0),(.35,-.12,0),(.66,-.25,0)],.105)))
    branches=[]
    tips=[]
    for side in [-1,1]:
        for y in [.48,.03,-.5]:
            base=(side*.55,-.02,0);end=(side*1.02,y,.17)
            branches.append(tube([base,(side*.78,y*.65,.1),end],.047))
            for dy in [-.13,.13]:
                tip=(side*1.08,y+dy,.19);branches.append(tube([end,tip],.023,8));tips.append(tip)
    add('bronchioles','Bronchioles','Small branching airways that lead toward the gas-exchange regions.',(.94,.82,.58),(0,0,.06),(0,-.1,.65),combine(*branches))
    sacs=[]
    for pos in tips:
        for offset in [(0,0,0),(.06,.06,.03),(-.06,.04,.03),(0,-.06,.04)]:
            sacs.append(shifted(ellipsoid((.065,.065,.065),rings=8,sides=12),np.array(pos)+offset))
    add('alveoli','Alveoli','Tiny air sacs where oxygen and carbon dioxide diffuse between air and blood. Enlarged here.',(.96,.67,.51),(0,0,.06),(0,-.15,1.),combine(*sacs))
    add('diaphragm','Diaphragm','A muscle below the lungs; contraction helps expand the chest during inhalation.',(.55,.55,.86),(0,-1.22,-.1),(0,-.42,0),ellipsoid((1.37,.17,.65)))
    return Model('lungs','Human lungs','Schematic / alveoli enlarged for visibility','Find the structures where gases diffuse between air and blood.','alveoli',p)


def build_models():return [cell(True),cell(False),heart(),lungs()]
