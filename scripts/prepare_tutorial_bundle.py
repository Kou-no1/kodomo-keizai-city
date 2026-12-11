#!/usr/bin/env python3
"""Build a separate playable review bundle; never modifies source checkout or pushes."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
def sha(data): return hashlib.sha256(data).hexdigest()
def timecode(sec): return f'{sec//3600:02}:{sec//60%60:02}:{sec%60:02}.000'

def prepare(source,mode):
    catalog=json.loads((ROOT/'tutorial-catalog.json').read_text(encoding='utf-8'))
    index=json.loads((source/'preview-index.json').read_text(encoding='utf-8'))
    if index.get('status')!='review-only' or len(index['videos'])!=len(catalog): raise ValueError('Bad preview manifest')
    reviewed=json.loads((ROOT/'docs/TUTORIAL-REVIEWED.json').read_text(encoding='utf-8'))
    if mode=='reviewed' and index['source_commit']!=reviewed['source_commit']: raise ValueError('Wrong reviewed source')
    if set(v['id'] for v in index['videos'])!=set(v['id'] for v in catalog): raise ValueError('Missing or unexpected video')
    rows=[];files={}
    for c in catalog:
        id=c['id'];v=next(x for x in index['videos'] if x['id']==id);expected=next(x for x in reviewed['videos'] if x['id']==id)
        seconds=sum(s['seconds'] for s in c['steps'])
        if v['seconds']!=seconds or v['frames']!=len(c['steps']) or v['resolution']!=[1280,720]: raise ValueError('Bad duration or frame metadata')
        names=[id+'.mp4',id+'.vtt',id+'-poster.png']
        for name in names:
            b=(source/name).read_bytes();meta={'bytes':len(b),'sha256':sha(b)}
            if v['files'][name]!=meta: raise ValueError('Hash mismatch: '+name)
            if mode=='reviewed' and expected['files'][name]!=meta: raise ValueError('Not the visually reviewed file: '+name)
            if len(b)>5_000_000: raise ValueError('Asset too large: '+name)
            files[name]=b
        # Burned-in caption text also appears in matching VTT and transcript.
        expected_vtt=['WEBVTT',''];now=0
        for s in c['steps']:
            end=now+s['seconds'];expected_vtt.extend([timecode(now)+' --> '+timecode(end),s['caption'],'']);now=end
        if files[names[1]].decode('utf-8')!='\n'.join(expected_vtt)+'\n': raise ValueError('Caption mismatch')
        with Image.open(source/names[2]) as im:
            if im.format!='PNG' or im.size!=(1280,720): raise ValueError('Bad poster')
            im.verify()
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height,pix_fmt:format=duration','-of','json',str(source/names[0])]))
        streams=probe['streams']
        if len(streams)!=1 or streams[0]['codec_type']!='video' or streams[0]['codec_name']!='h264' or streams[0]['pix_fmt']!='yuv420p' or (streams[0]['width'],streams[0]['height'])!=(1280,720) or abs(float(probe['format']['duration'])-seconds)>0.15: raise ValueError('Bad media stream')
        subprocess.run(['ffmpeg','-v','error','-i',str(source/names[0]),'-f','null','-'],check=True)
        prefix='assets/tutorial/'+id
        rows.append({'id':id,'seconds':seconds,'src':prefix+'.mp4','poster':prefix+'-poster.png','captions':prefix+'.vtt','bytes':len(files[names[0]]),'sha256':sha(files[names[0]])})
    return {'status':mode,'source_commit':index['source_commit'],'videos':rows},files

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--mode',choices=['preview','reviewed'],default='preview')
    p.add_argument('--media-only',action='store_true')
    args=p.parse_args()
    source=args.source.resolve();out=args.output.resolve()
    if out==ROOT or (out.exists() and any(out.iterdir())): raise ValueError('Choose a separate empty directory')
    manifest,files=prepare(source,args.mode)
    out.mkdir(parents=True,exist_ok=True)
    if not args.media_only:
        # Only runtime resources; no paid workbook, original art, tests or internal docs.
        for path in ROOT.iterdir():
            if path.is_file() and path.suffix in {'.html','.mjs','.js','.css','.json','.webmanifest','.png'} and path.name!='preview.html':
                shutil.copyfile(path,out/path.name)
        shutil.copytree(ROOT/'assets',out/'assets',ignore=shutil.ignore_patterns('tutorial','originals'))
        pdf=Path('docs/samples/keizai-free-sample.pdf')
        (out/pdf).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/pdf,out/pdf)
    folder=out/'assets/tutorial';folder.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():(folder/name).write_bytes(data)
    (out/'tutorial-media.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Prepared',args.mode,len(manifest['videos']),'videos; source checkout unchanged.')

if __name__=='__main__':main()
