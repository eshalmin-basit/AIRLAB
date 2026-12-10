"""Public catalogue search and bounded, authenticated model downloads.
No credentials are embedded, printed, or stored in the catalogue/cache.
"""
import hashlib,json,os,re,shutil,struct,urllib.request,urllib.parse,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MAX_DOWNLOAD=60*1024*1024
MAX_EXPANDED=180*1024*1024
CATEGORIES=[
 ('plants','Plants',[('plant_cells','Plant cells','plant cell'),('leaves','Leaves','leaf anatomy'),('flowers','Flowers','flower anatomy'),('roots','Roots','plant roots')]),
 ('human','Human Body',[('cells','Cells','human cell'),('organs','Organs','human organs'),('heart','Heart','human heart anatomy'),('lungs','Lungs','human lungs'),('brain','Brain','human brain'),('skeleton','Bones & skeleton','human skeleton')]),
 ('animals','Animals',[('animal_cells','Animal cells','animal cell'),('anatomy','Animal anatomy','animal anatomy'),('insects','Insects','insect'),('marine','Marine life','coral')]),
 ('environment','Environment',[('water_cycle','Water cycle','water cycle'),('volcanoes','Volcanoes','volcano cross section'),('ecosystems','Ecosystems','ecosystem'),('rocks','Rocks & fossils','fossil')]),
 ('chemistry','Chemistry',[('atoms','Atoms','atomic structure'),('particles','Protons & electrons','proton electron neutron'),('molecules','Molecules','molecule'),('crystals','Crystals','crystal structure')]),
 ('physics','Physics & Space',[('solar_system','Solar system','solar system'),('spacecraft','Spacecraft','spacecraft'),('electricity','Electricity','electric circuit'),('machines','Mechanics','mechanical gear')])]


def safe_id(value):return hashlib.sha256(value.encode()).hexdigest()[:24]


class AssetRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urllib.parse.urlparse(newurl).scheme!='https':raise ValueError('Insecure download redirect')
        redirected=super().redirect_request(req,fp,code,msg,headers,newurl)
        if urllib.parse.urlparse(req.full_url).netloc!=urllib.parse.urlparse(newurl).netloc:
            redirected.remove_header('Authorization')
        return redirected


def http_bytes(url,limit=MAX_DOWNLOAD,headers=None,timeout=25):
    if urllib.parse.urlparse(url).scheme!='https':raise ValueError('Only HTTPS downloads are supported')
    h={'User-Agent':'AirLab/0.2 (educational 3D browser)'};h.update(headers or {})
    with urllib.request.build_opener(AssetRedirect()).open(urllib.request.Request(url,headers=h),timeout=timeout) as r:
        if int(r.headers.get('Content-Length') or 0)>limit:raise ValueError('File exceeds the download size limit')
        chunks=[];total=0
        while True:
            b=r.read(min(1024*1024,limit-total+1))
            if not b:break
            total+=len(b)
            if total>limit:raise ValueError('File exceeds the download size limit')
            chunks.append(b)
    return b''.join(chunks)


def http_json(url,headers=None):return json.loads(http_bytes(url,8*1024*1024,headers))


def sketchfab_auth():
    oauth=os.environ.get('SKETCHFAB_OAUTH_TOKEN','').strip()
    token=os.environ.get('SKETCHFAB_API_TOKEN','').strip()
    if oauth:return {'Authorization':'Bearer '+oauth}
    if token:return {'Authorization':'Token '+token}
    raise ValueError('Sketchfab download needs your account token. See the setup guide. Browsing works without it.')


def clean_label(value,limit=180):return re.sub(r'<[^>]+>','',str(value or '')).replace('\n',' ')[:limit]


def relevant_model(model,query):
    text=(str(model.get('name',''))+' '+' '.join(t.get('name','') for t in model.get('tags',[]))).lower()
    checks={
      'plant cell':lambda: 'plant' in str(model.get('name','')).lower() and 'cell' in str(model.get('name','')).lower(),
      'animal cell':lambda: 'animal' in text and 'cell' in text,
      'human cell':lambda: 'cell' in text and any(w in text for w in ('human','blood','neuron','nerve','stem','animal')),
      'leaf anatomy':lambda: 'leaf' in text or 'leaves' in text,
      'human heart anatomy':lambda: 'heart' in text and any(w in text for w in ('human','anatom','organ','cardiac','medical')),
      'human organs':lambda: any(w in text for w in ('heart','lung','kidney','liver','brain','organ','intestin','stomach')),
      'water cycle':lambda: 'water' in text and 'cycle' in text,
      'atomic structure':lambda: any(w in text for w in ('atom','electron','proton','neutron')),
      'proton electron neutron':lambda: any(re.search(r'\b'+w+r's?\b',text) for w in ('electron','proton','neutron')),
      'solar system':lambda: any(w in text for w in ('solar','planet','sun','orbit')),
    }
    return checks.get(query.lower(),lambda:True)()


def sketchfab_search(query,cursor=None):
    params={'type':'models','q':query,'downloadable':'true','count':24,'max_face_count':300000}
    if cursor:params['cursor']=str(cursor)
    data=http_json('https://api.sketchfab.com/v3/search?'+urllib.parse.urlencode(params))
    items=[]
    for m in data.get('results',[]):
        if not relevant_model(m,query):continue
        license=m.get('license') or {};slug=license.get('slug','') or {'CC Attribution':'by','CC Attribution-ShareAlike':'by-sa','CC Attribution-NonCommercial':'by-nc','CC Attribution-NonCommercial-ShareAlike':'by-nc-sa','CC0 Public Domain':'cc0'}.get(license.get('label'),'')
        # Derivative/no-derivative and paid licenses are not mixed into the reusable catalogue.
        if slug not in ('by','by-sa','by-nc','by-nc-sa','cc0'):continue
        images=m.get('thumbnails',{}).get('images',[])
        thumb=min(images,key=lambda v:abs(v.get('width',0)-320)).get('url','') if images else ''
        items.append({'id':'sketchfab:'+m['uid'],'uid':m['uid'],'name':clean_label(m['name']),
          'provider':'Sketchfab','source':m['viewerUrl'],'author':clean_label(m.get('user',{}).get('displayName') or m.get('user',{}).get('username')),
          'license':license.get('label','Unknown'),'license_url':license.get('url') or ('https://creativecommons.org/publicdomain/zero/1.0/' if slug=='cc0' else 'https://creativecommons.org/licenses/'+slug+'/4.0/'),
          'description':'Community model. Inspect its accuracy and available mesh parts before teaching.',
          'triangles':m.get('faceCount',0),'thumbnail':thumb,'animated':m.get('animationCount',0)>0,'download':'account'})
    return {'items':items,'cursor':data.get('cursors',{}).get('next'),'query':query}


def smithsonian_search(query,start=0):
    params={'q':query,'file_type':'glb','file_quality':'Low','rows':24,'start':start}
    data=http_json('https://3d-api.si.edu/api/v1.0/content/file/search?'+urllib.parse.urlencode(params))
    items=[];seen=set()
    for row in data.get('rows',[]):
        c=row.get('content',{});uid=c.get('model_url') or row.get('url');url=c.get('uri','')
        if not uid or uid in seen or not url.endswith('.glb'):continue
        seen.add(uid)
        items.append({'id':'smithsonian:'+uid,'uid':uid,'name':clean_label(row.get('title')),
          'provider':'Smithsonian','source':'https://3d-api.si.edu/api/v1.0/content/file/search?'+urllib.parse.urlencode({'model_url':uid}),
          'author':'Smithsonian Institution','license':'Open Access / CC0','license_url':'https://www.si.edu/openaccess',
          'description':'Museum scan from the Smithsonian Open Access 3D API. Usually a surface model, not internal anatomy.',
          'download':'direct','download_url':url,'thumbnail':'','triangles':None})
    next_start=start+24 if start+24<int(data.get('rowCount',0)) else None
    return {'items':items,'cursor':next_start,'query':query}


def safe_extract(data,destination):
    import io
    dest=Path(destination).resolve();dest.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.infolist())>1000 or sum(i.file_size for i in z.infolist())>MAX_EXPANDED:raise ValueError('Expanded model is too large')
        for item in z.infolist():
            path=dest/item.filename
            if '\\' in item.filename or not path.resolve().is_relative_to(dest):raise ValueError('Unsafe archive path')
            if (item.external_attr>>16)&0o170000==0o120000:raise ValueError('Archive links are unsupported')
        z.extractall(dest)
    candidates=sorted(dest.rglob('*.glb')) or sorted(dest.rglob('*.gltf'))
    if not candidates:raise ValueError('Archive contains no GLB or glTF scene')
    return next((p for p in candidates if p.name in ('scene.glb','scene.gltf')),candidates[0])


def validate_uris(path):
    path=Path(path)
    if path.suffix.lower()=='.glb':
        b=path.read_bytes()
        if len(b)<20 or b[:4]!=b'glTF' or struct.unpack_from('<I',b,4)[0]!=2 or struct.unpack_from('<I',b,8)[0]!=len(b):raise ValueError('Incomplete or invalid GLB')
        length,kind=struct.unpack_from('<II',b,12)
        if kind!=0x4e4f534a or length>len(b)-20:raise ValueError('Invalid GLB JSON chunk')
        document=json.loads(b[20:20+length])
    elif path.suffix.lower()=='.gltf':document=json.loads(path.read_text())
    else:return
    for node in document.get('buffers',[])+document.get('images',[]):
        uri=node.get('uri','')
        if not uri or uri.startswith('data:'):continue
        if urllib.parse.urlparse(uri).scheme or '\\' in uri or not (path.parent/urllib.parse.unquote(uri)).resolve().is_relative_to(path.parent.resolve()):raise ValueError('External model resources are not allowed')
        if not (path.parent/urllib.parse.unquote(uri)).is_file():raise ValueError('A model buffer or texture is missing; download the complete model again')
    if document.get('skins'):raise ValueError('This model uses a skeleton/skin. Export a static posed GLB for AirLab.')
    return document


class Catalogue:
    def __init__(self,cache=None):
        self.cache=Path(cache or ROOT/'model_cache');self.cache.mkdir(parents=True,exist_ok=True)
        self.seed=json.loads((ROOT/'catalogue.json').read_text())
        self.saved_file=self.cache/'saved_catalogue.json'
        self.saved=json.loads(self.saved_file.read_text()) if self.saved_file.exists() else []

    def all_entries(self):
        entries={e['id']:dict(e) for e in self.seed['items']}
        for e in self.saved:
            if e['id'] in entries:
                e=dict(e,groups=list({tuple(g) for g in entries[e['id']].get('groups',[])+e.get('groups',[])}))
            entries[e['id']]=e
        return list(entries.values())

    def remember(self,items,category,group):
        entries={e['id']:dict(e) for e in self.saved}
        for entry in items:
            e=dict(entry);groups=[list(g) for g in entries.get(e['id'],{}).get('groups',e.get('groups',[]))]
            if [category,group] not in groups:groups.append([category,group])
            e['groups']=groups;entries[e['id']]=e
        self.saved=list(entries.values());self.write_json(self.saved_file,self.saved)

    @staticmethod
    def write_json(path,value):
        path=Path(path);temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(value,indent=2),encoding='utf-8');temp.replace(path)

    def initial(self,category,group):
        return [dict(e) for e in self.all_entries() if (category,group) in [tuple(g) for g in e.get('groups',[])]]

    def search(self,provider,query,cursor=None):
        key=safe_id(provider+'|'+query+'|'+str(cursor));file=self.cache/('search_'+key+'.json')
        try:
            data=smithsonian_search(query,int(cursor or 0)) if provider=='Smithsonian' else sketchfab_search(query,cursor)
            file.write_text(json.dumps(data),encoding='utf-8');data['cached']=False;return data
        except Exception:
            if file.exists():data=json.loads(file.read_text());data['cached']=True;return data
            raise

    def has_cached(self,entry):
        return (self.cache/safe_id(entry['id'])/'receipt.json').is_file()

    def thumbnail(self,entry):
        if not entry.get('thumbnail'):return None
        file=self.cache/(safe_id(entry['id'])+'.image')
        if not file.exists():
            raw=http_bytes(entry['thumbnail'],2*1024*1024,timeout=10);file.write_bytes(raw)
        return file

    def prune(self,keep,budget=512*1024*1024):
        folders=[p for p in self.cache.iterdir() if p.is_dir() and re.fullmatch(r'[0-9a-f]{24}',p.name)]
        sizes={p:sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) for p in folders}
        # Explicit offline downloads are permanent; only disposable cache counts toward the budget.
        folders=[p for p in folders if not (p/'offline_ready.json').exists()]
        total=sum(sizes[p] for p in folders)
        for p in sorted(folders,key=lambda p:p.stat().st_mtime):
            if total<=budget:break
            if p!=keep:shutil.rmtree(p);total-=sizes[p]

    def obtain(self,entry,prune=True):
        key=safe_id(entry['id']);folder=self.cache/key;receipt=folder/'receipt.json'
        if receipt.exists():
            info=json.loads(receipt.read_text());path=(folder/info['file']).resolve()
            if path.is_relative_to(folder.resolve()) and path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==info['sha256'] and self.files_valid(folder,info):
                validate_uris(path);return path
        if entry['provider']=='Sketchfab':
            auth=sketchfab_auth()
            # Authorization is sent only to Sketchfab's API, never to the asset CDN.
            data=http_json('https://api.sketchfab.com/v3/models/'+entry['uid']+'/download',auth)
            asset=data.get('glb') or data.get('gltf')
            if not asset:raise ValueError('No compatible glTF/GLB download is provided for this model')
            if asset.get('size',0)>MAX_DOWNLOAD:raise ValueError('Model exceeds the 60 MB download limit')
            url=asset['url']
        else:url=entry.get('download_url','')
        data=http_bytes(url)
        stage=self.cache/(key+'.partial')
        if stage.exists():shutil.rmtree(stage)
        stage.mkdir()
        try:
            if data[:4]==b'glTF':path=stage/'scene.glb';path.write_bytes(data)
            elif data[:2]==b'PK':path=safe_extract(data,stage)
            else:raise ValueError('Provider returned no supported 3D scene')
            validate_uris(path)
            info={'file':str(path.relative_to(stage)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'attribution':entry,
                  'files':{str(f.relative_to(stage)):hashlib.sha256(f.read_bytes()).hexdigest() for f in stage.rglob('*') if f.is_file()}}
            (stage/'receipt.json').write_text(json.dumps(info,indent=2))
            if folder.exists():shutil.rmtree(folder)
            stage.replace(folder)
            if prune:self.prune(folder)
            return folder/info['file']
        finally:
            if stage.exists():shutil.rmtree(stage)

    @staticmethod
    def files_valid(folder,info):
        for relative,digest in info.get('files',{}).items():
            path=(folder/relative).resolve()
            if not path.is_relative_to(folder.resolve()) or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:return False
        return True

    def offline_ready(self,entry):
        if entry.get('download')=='builtin':return True
        return (self.cache/safe_id(entry['id'])/'offline_ready.json').is_file() and self.has_cached(entry)
