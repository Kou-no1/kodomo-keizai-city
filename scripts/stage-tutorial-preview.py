"""Integrate generated media only into a separate review site; never edit source or deploy."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

IDS = ('first-shopping', 'glossary', 'teacher-demo')
def read(path):
    return json.loads(path.read_text(encoding='utf-8'))
def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def stage(base, media, output, commit):
    assert re.fullmatch(r'[0-9a-f]{40}', commit)
    assert not output.exists() and (base/'index.html').is_file()
    assert output != base and base not in output.parents and media not in output.parents
    catalog=read(base/'tutorial-catalog.json')
    assert tuple(c['id'] for c in catalog)==IDS
    assert all(c['media']['status']=='needs-review' for c in catalog), 'base must not already allow media'
    index=read(media/'preview-index.json')
    assert index['status']=='review-only' and index['source_commit']==commit, 'wrong capture commit'
    assert tuple(v['id'] for v in index['videos'])==IDS
    manifest={'status':'preview','source_commit':commit,'videos':[]}
    verified=[]
    for item,c in zip(index['videos'],catalog):
        ident=c['id']
        assert item['seconds']==sum(s['seconds'] for s in c['steps'])
        assert item['resolution']==[1280,720]
        assert item['frames']>=len(c['steps'])
        timing=item['step_frame_seconds']
        assert len(timing)==len(c['steps']) and sum(map(len,timing))==item['frames']
        assert all(all(type(t) is int and t>=2 for t in durations) and sum(durations)==step['seconds'] for durations,step in zip(timing,c['steps']))
        if ident=='first-shopping':
            assert timing[1]==[2,2,2], 'water/bread/basket visibility'
            assert timing[-1]==[4,2], 'save action needs four visible seconds'
        if ident=='glossary':
            assert len(timing[-1])==2,'show switch and result'
        if ident=='teacher-demo':
            assert len(timing[2])==2 and len(timing[-1])==2,'show reveal/result and print action'
        paths={k:ident+suffix for k,suffix in [('src','.mp4'),('poster','-poster.png'),('captions','.vtt')]}
        for name in (*paths.values(),ident+'.md'):
            src=media/name
            row=item['files'][name]
            assert src.is_file() and not src.is_symlink()
            assert src.stat().st_size==row['bytes'] and digest(src)==row['sha256'],name
            assert 0<row['bytes']<=5_000_000, name
        captions=(media/paths['captions']).read_text(encoding='utf-8')
        assert captions.startswith('WEBVTT')
        assert all(s['caption'] in captions for s in c['steps']),ident
        manifest['videos'].append({'id':ident,'seconds':item['seconds'],**{k:'assets/tutorial/'+v for k,v in paths.items()},**item['files'][paths['src']]})
        verified.extend(paths.values())
        c['media']={'status':'preview','reason':'現行画面から生成した確認用。公開前の目視レビューが必要です。'}
    # All content validated before creating the isolated site. Original ZIP and source remain untouched.
    shutil.copytree(base,output)
    dest=output/'assets/tutorial';dest.mkdir(parents=True,exist_ok=True)
    for name in verified:
        shutil.copyfile(media/name,dest/name)
        assert digest(media/name)==digest(dest/name)
    write(output/'tutorial-media.json',manifest)
    write(output/'tutorial-catalog.json',catalog)
    write(output/'REVIEW_ONLY.json',{'status':'review-only-not-for-deployment','source_commit':commit,'files':{n:digest(dest/n) for n in verified}})
    print('Integrated three current videos into isolated REVIEW ONLY site:',commit)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('base','media','output'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--commit',required=True)
    a=p.parse_args()
    stage(a.base.resolve(),a.media.resolve(),a.output.resolve(),a.commit)
