"""Import static glTF scenes while retaining node geometry, color and attribution."""
from pathlib import Path
import hashlib
import numpy as np
from airlab_catalog import validate_uris
from airlab_models import Mesh,Part,Model
from airlab_labels import model_domain,whole_label,part_label,UNNAMED_DESCRIPTION

MAX_TRIANGLES=300000
MAX_PARTS=180


_DRACO_REGISTERED=False

def register_draco():
    global _DRACO_REGISTERED
    if _DRACO_REGISTERED:return
    from trimesh.exchange.gltf.extensions import register_handler
    @register_handler('KHR_draco_mesh_compression',scope='primitive_preprocess')
    def decode(context):
        import DracoPy
        extension=context['data'];primitive=context['primitive'];access=context['accessors']
        mesh=DracoPy.decode(bytes(context['views'][extension['bufferView']]))
        if len(mesh.faces)>MAX_TRIANGLES:raise ValueError('Compressed mesh exceeds triangle limit')
        for semantic,attribute_id in extension['attributes'].items():
            if semantic in primitive['attributes']:
                value=mesh.get_attribute_by_unique_id(attribute_id)['data']
                access[primitive['attributes'][semantic]]=np.asarray(value)
        if 'indices' in primitive:access[primitive['indices']]=np.asarray(mesh.faces).reshape(-1)
    _DRACO_REGISTERED=True


def load_model(path,entry):
    import trimesh
    path=Path(path);document=validate_uris(path)
    if document and 'KHR_draco_mesh_compression' in document.get('extensionsUsed',[]):register_draco()
    if document:
        declared=sum(document['accessors'][p['indices']]['count']//3 for m in document.get('meshes',[]) for p in m.get('primitives',[]) if 'indices' in p)
        if declared>MAX_TRIANGLES:raise ValueError('Model exceeds the 300,000 triangle limit')
    imported=trimesh.load_scene(path,process=False)
    nodes=sorted(imported.graph.nodes_geometry,key=str)
    if not nodes:raise ValueError('This asset contains no triangle meshes')
    if len(nodes)>MAX_PARTS:raise ValueError('Too many separate meshes for Light mode (limit 180). Export a simpler model.')
    counts=sum(len(imported.geometry[imported.graph[n][1]].faces) for n in nodes)
    if counts>MAX_TRIANGLES:raise ValueError(f'This asset has {counts:,} triangles. Choose a model below {MAX_TRIANGLES:,} for this build.')
    bounds=np.asarray(imported.bounds,float)
    if bounds.shape!=(2,3) or not np.isfinite(bounds).all():raise ValueError('Invalid model bounds')
    center=bounds.mean(0);extent=float(np.max(bounds[1]-bounds[0]))
    if extent<1e-9:raise ValueError('Model has no measurable size')
    scale=2.35/extent;parts=[]
    domain=model_domain(entry);whole=whole_label(entry)
    parents=getattr(imported.graph.transforms,'parents',{}) or {}
    root=imported.graph.base_frame
    for index,node in enumerate(nodes):
        transform,geometry=imported.graph[node];g=imported.geometry[geometry].copy()
        if not len(g.faces):continue
        g.apply_transform(transform)
        xyz=(np.asarray(g.vertices)-center)*scale
        if not np.isfinite(xyz).all() or len(g.vertices)>1200000:raise ValueError('Invalid or oversized mesh')
        anchor=(xyz.min(0)+xyz.max(0))/2;local=xyz-anchor
        normals=np.asarray(g.vertex_normals);vertices=np.c_[local,normals].astype('f4')
        # Creator names are matched against AirLab's science glossary (airlab_labels.py).
        ancestors=[];p=parents.get(node)
        while p is not None and p!=root and len(ancestors)<4:ancestors.append(str(p));p=parents.get(p)
        material=getattr(getattr(g.visual,'material',None),'name',None)
        label=part_label(entry,domain,[str(node),str(geometry)]+([material] if material else [])+ancestors)
        colors=None
        try:
            visual=g.visual
            if visual.kind=='texture':
                raw=np.asarray(visual.to_color().vertex_colors)
                if raw.ndim==1:raw=np.tile(raw,(len(vertices),1))
                colors=raw[:,:3]/255.
                # glTF PBR baseColorFactor is linear; image/vertex colors are already display colors.
                material=getattr(visual,'material',None)
                if getattr(material,'baseColorTexture',None) is None and getattr(material,'baseColorFactor',None) is not None:
                    colors=np.where(colors<=.0031308,colors*12.92,1.055*colors**(1/2.4)-.055)
            elif visual.kind in ('vertex','face'):colors=np.asarray(visual.vertex_colors)[:,:3]/255.
        except (AttributeError,ValueError,TypeError,IndexError):colors=None
        if colors is None or colors.shape!=(len(vertices),3):colors=np.tile([.72,.78,.81],(len(vertices),1))
        colors=np.clip(colors,0,1).astype('f4')
        mesh=Mesh(vertices,np.asarray(g.faces,'i4').reshape(-1),colors)
        direction=anchor/max(float(np.linalg.norm(anchor)),.01)
        if np.linalg.norm(direction)<.1:
            angle=index*2.39996;direction=np.array([np.cos(angle),np.sin(angle),.25])
        spread=direction*.65 if len(nodes)>1 else np.zeros(3)
        part_id='node_'+hashlib.sha256(str(node).encode()).hexdigest()[:16]
        parts.append(Part(part_id,(label[0] if label else '')[:80],label[1] if label else '',tuple(colors.mean(0)),tuple(anchor),tuple(spread),mesh,False,not label))
    if parts and (len(parts)==1 or all(p.unnamed for p in parts)):
        # One solid piece, or nothing named: the largest piece carries the model's own label.
        largest=max(parts,key=lambda p:len(p.mesh.indices))
        largest.name,largest.description=whole;largest.unnamed=False
    count=0
    for p in parts:
        if p.unnamed:count+=1;p.name=f'Unnamed piece {count}';p.description=UNNAMED_DESCRIPTION
    uid=entry['id'];model=Model(uid,entry['name'],'Imported model / labels checked by AirLab','','',parts)
    model.attribution={k:entry.get(k,'') for k in ('name','provider','source','author','license','license_url')}
    model.imported=True;model.animated=bool(document and document.get('animations'))
    model.capabilities={'separate':len(parts)>1,'cutaway':False,'named_anatomy':False,'animation':False}
    model.triangle_count=counts
    return model
