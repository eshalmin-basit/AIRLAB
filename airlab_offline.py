"""Resumable sequential downloads; verify actual meshes before marking ready."""
import gc
import threading
import urllib.error
from pathlib import Path
from airlab_catalog import safe_id, sketchfab_auth, validate_uris
from airlab_import import load_model


def prepare_all(catalogue,entries=None,progress=None,stop=None,delay=1.0):
    entries=list({e['id']:dict(e) for e in (entries if entries is not None else catalogue.all_entries())}.values())
    stop=stop or threading.Event()
    report={'total':len(entries),'processed':0,'ready':0,'failed':0,'complete':False,'cancelled':False,'results':[]}
    report_path=catalogue.cache/'download_report.json'
    try:sketchfab_auth();has_auth=True
    except ValueError:has_auth=False
    blocked=set()
    for entry in entries:
        if stop.is_set():report['cancelled']=True;break
        row={'id':entry['id'],'name':entry['name'],'status':'failed'}
        network_needed=entry.get('download')!='builtin' and not catalogue.has_cached(entry)
        if progress:progress(dict(report,current=entry['name']))
        try:
            if entry.get('download')=='builtin':row.update(status='ready',rotation=True,bundled=True)
            else:
                if network_needed and entry['provider'] in blocked:raise ValueError('Provider paused after an access/rate-limit error. Run Download all again later.')
                if network_needed and entry['provider']=='Sketchfab' and not has_auth:raise ValueError('Sketchfab token missing. Set it on this computer and run Download all again.')
                path=catalogue.obtain(entry,prune=False)
                model=load_model(path,entry)
                # The importer supplies normalized triangle meshes to the common rotation renderer.
                if not model.parts or not any(len(p.mesh.indices)>=3 for p in model.parts):raise ValueError('No rotatable triangle geometry')
                folder=catalogue.cache/safe_id(entry['id'])
                # Upgrade older receipts to protect external glTF buffers/textures too.
                import hashlib,json
                info=json.loads((folder/'receipt.json').read_text())
                info['files']={str(f.relative_to(folder)):hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.rglob('*') if f.is_file() and f.name not in ('receipt.json','offline_ready.json')}
                catalogue.write_json(folder/'receipt.json',info)
                marker={'rotation':True,'triangles':model.triangle_count,'parts':len(model.parts),'sha256':info['sha256']}
                catalogue.write_json(folder/'offline_ready.json',marker)
                row.update(status='ready',rotation=True,triangles=model.triangle_count,parts=len(model.parts))
                del model;gc.collect()
                # Optional thumbnails never determine whether the model is usable offline.
                try:catalogue.thumbnail(entry)
                except Exception:pass
        except urllib.error.HTTPError as exc:
            row['reason']=f'Provider returned HTTP {exc.code}. Check account access or retry later.'
            if exc.code in (401,403,429):blocked.add(entry['provider'])
        except ValueError as exc:row['reason']=str(exc)[:240]
        except Exception:row['reason']='Download/import failed. Check connection, disk space and model compatibility, then retry.'
        if row['status']!='ready':
            marker=catalogue.cache/safe_id(entry['id'])/'offline_ready.json'
            if marker.exists():marker.unlink()
        report['results'].append(row);report['processed']+=1
        report['ready' if row['status']=='ready' else 'failed']+=1
        catalogue.write_json(report_path,report)
        if progress:progress(dict(report,current=entry['name']))
        if network_needed and row['status']=='ready' and delay:stop.wait(delay)
    report['complete']=report['processed']==report['total'] and report['failed']==0 and not report['cancelled']
    catalogue.write_json(report_path,report)
    return report


def summary(report):
    state='All models ready' if report['complete'] else ('Stopped' if report['cancelled'] else 'Some models need attention')
    return f"{state}: {report['ready']}/{report['total']} ready, {report['failed']} failed. See model_cache/download_report.json (or your --cache folder)."
