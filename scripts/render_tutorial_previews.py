#!/usr/bin/env python3
"""Render review-only silent MP4s from real local app screens and authored captions.
No real learner records, external URLs, upload, publication or production changes.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
CATALOG=json.loads((ROOT/'tutorial-catalog.json').read_text(encoding='utf-8'))
W,H,SCREEN_H=1280,720,600
KEY='manabitane.s09.economy-city.v1'

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def font(size,bold=False):
    path=Path('/usr/share/fonts/opentype/noto')/('NotoSansCJK-Bold.ttc' if bold else 'NotoSansCJK-Regular.ttc')
    if not path.exists():
        raise RuntimeError('Install fonts-noto-cjk before rendering Japanese captions')
    return ImageFont.truetype(str(path),size,index=0)

def wrap(draw,text,f,width):
    lines=[]; line=''
    for ch in text:
        if line and draw.textlength(line+ch,font=f)>width:
            lines.append(line);line=ch
        else:
            line+=ch
    return lines+[line]

def frame(page,target,caption,title,n,total,out):
    loc=page.locator(target).first
    loc.wait_for(state='visible')
    loc.evaluate("(e)=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
    page.evaluate("()=>document.fonts.ready")
    page.wait_for_timeout(150)
    # All recorded pages are actual UI. The temporary outline indicates the operation.
    previous=loc.evaluate("(e)=>{let old=e.getAttribute('style');e.style.outline='4px solid #b76c13';e.style.outlineOffset='3px';return old}")
    try:
        shot=page.screenshot(animations='disabled')
    finally:
        loc.evaluate("(e,old)=>{if(old===null)e.removeAttribute('style');else e.setAttribute('style',old)}",previous)
    screen=Image.open(io.BytesIO(shot)).convert('RGB')
    assert screen.size==(W,SCREEN_H),screen.size
    canvas=Image.new('RGB',(W,H),'#163f36');canvas.paste(screen,(0,0))
    draw=ImageDraw.Draw(canvas);small=font(21);large=font(31,True)
    draw.rectangle((0,SCREEN_H,W,SCREEN_H+4),fill='#e8b95c')
    draw.text((28,SCREEN_H+10),'まなびたね  /  '+title,font=small,fill='#ecf3e9')
    badge=f'{n}/{total}'
    draw.text((W-28-draw.textlength(badge,font=small),SCREEN_H+10),badge,font=small,fill='#f3d694')
    lines=wrap(draw,caption,large,W-56)
    if len(lines)>2:raise ValueError('Caption too long: '+caption)
    for i,line in enumerate(lines):draw.text((28,SCREEN_H+40+i*35),line,font=large,fill='white')
    canvas.save(out)

def capture(page,video,base,folder):
    paths=[]; steps=video['steps']
    def shot(target):
        i=len(paths);path=folder/f'{i:03}.png'
        frame(page,target,steps[i]['caption'],video['title'],i+1,len(steps),path)
        paths.append(path)
    def click(sel):page.locator(sel).first.click()
    page.goto(base+video['entry'],wait_until='domcontentloaded')
    if video['id']=='first-shopping':
        shot('[data-worksheet-cta]')
        click('[data-worksheet-cta]')
        shot('[data-action=market-adjust][data-id=water][data-by="1"]')
        click('[data-action=market-adjust][data-id=water][data-by="1"]')
        click('[data-action=market-adjust][data-id=bread][data-by="1"]')
        state=page.evaluate('k=>JSON.parse(localStorage.getItem(k))',KEY)
        assert state['shopping']['draft']['cart']['water']==1 and state['shopping']['draft']['cart']['bread']==1
        shot('[data-action=market-pay]')
        click('[data-action=market-pay]')
        shot('[data-action=market-payment][data-id="20"]')
        click('[data-action=market-payment][data-id="20"]')
        page.locator('#change-answer').fill('10')
        shot('#market-change-form')
        click('#market-change-form button[type=submit]')
        page.locator('[data-action=market-finish]').wait_for()
        d=page.evaluate('k=>JSON.parse(localStorage.getItem(k)).shopping.draft',KEY)
        assert d['step']=='reflect' and d['answer']==10
        shot('[data-action=market-finish]')
        click('[data-action=market-finish]')
        assert page.evaluate('k=>JSON.parse(localStorage.getItem(k)).shopping.history.length',KEY)==1
    elif video['id']=='glossary':
        shot('.word-definition')
        shot('[data-word-action=visual][data-id="3"]')
        click('[data-word-action=visual][data-id="3"]')
        assert '-4 C' in page.locator('.word-loss').inner_text()
        shot('[data-word-action=compare-toggle]')
        click('[data-word-action=compare-toggle]')
        assert page.locator('.word-comparison-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))')==[-4,12,17,21]
        shot('.word-comparison-chart')
        click('[data-word-action=compare-metric][data-id="0"]')
        assert page.locator('.word-comparison-row[data-selected=true]').get_attribute('data-amount')=='30'
        shot('.word-comparison-chart')
        assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None
    elif video['id']=='teacher-demo':
        shot('.demo-intro')
        click('[data-demo-action=choice][data-id=route]')
        assert page.locator('.demo-results').count()==0
        shot('[data-demo-action=choice][data-id=route]')
        shot('[data-demo-action=reveal]')
        click('[data-demo-action=reveal]')
        assert page.locator('.demo-difference tbody tr').evaluate_all('(els)=>els.map(e=>Number(e.dataset.delta))')==[-8,0,8]
        shot('.demo-diff-wrap')
        click('#big');click('#demo-ruby');click('#demo-contrast')
        shot('.demo-header .demo-actions')
        shot('.demo-next')
        assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None
    else:
        raise ValueError('Unknown capture sequence')
    assert len(paths)==len(steps)
    return paths

def timecode(sec):
    return f'{sec//3600:02}:{sec//60%60:02}:{sec%60:02}.000'

def render(video,paths,out,folder):
    concat=folder/'frames.txt'
    lines=[]
    for path,step in zip(paths,video['steps']):
        # Filenames are fixed ASCII basenames within a temporary directory.
        lines.extend([f"file '{path.name}'",f"duration {step['seconds']}"])
    lines.append(f"file '{paths[-1].name}'")
    concat.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    total=sum(x['seconds'] for x in video['steps'])
    stem=video['id'];mp4=out/(stem+'.mp4')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','1','-i',str(concat),'-t',str(total),'-vf','fps=24,format=yuv420p','-c:v','libx264','-preset','fast','-crf','21','-threads','2','-movflags','+faststart','-an',str(mp4)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,codec_type,pix_fmt:format=duration','-of','json',str(mp4)]))
    streams=probe['streams'];assert len(streams)==1 and streams[0]['codec_type']=='video'
    assert streams[0]['codec_name']=='h264' and streams[0]['pix_fmt']=='yuv420p'
    assert (streams[0]['width'],streams[0]['height'])==(W,H)
    assert abs(float(probe['format']['duration'])-total)<0.15
    vtt=['WEBVTT',''];transcript=['# '+video['title'],'',video['description'],''];now=0
    for i,step in enumerate(video['steps']):
        end=now+step['seconds']
        vtt.extend([f'{timecode(now)} --> {timecode(end)}',step['caption'],''])
        transcript.extend([f'{i+1}. {step["caption"]}（{step["seconds"]}秒）',''])
        now=end
    (out/(stem+'.vtt')).write_text('\n'.join(vtt)+'\n',encoding='utf-8')
    (out/(stem+'.md')).write_text('\n'.join(transcript),encoding='utf-8')
    shutil.copyfile(paths[0],out/(stem+'-poster.png'))
    files={}
    for suffix in ['.mp4','.vtt','.md','-poster.png']:
        path=out/(stem+suffix);files[path.name]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    return {'id':stem,'seconds':total,'frames':len(paths),'resolution':[W,H],'files':files}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError('Output directory must be empty')
    font(31,True)
    for exe in ['ffmpeg','ffprobe']:
        if not shutil.which(exe):raise RuntimeError('Missing '+exe)
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        root=Path(tmp)
        # Use an isolated HTTP subpath, as in production Pages routing.
        shutil.copytree(ROOT,root/'kodomo-keizai-city',ignore=shutil.ignore_patterns('.git','qa-device','qa-video','__pycache__'))
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=root))
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        base=f'http://127.0.0.1:{server.server_port}/kodomo-keizai-city/'
        options={'headless':True}
        if os.environ.get('CHROMIUM_PATH'):options['executable_path']=os.environ['CHROMIUM_PATH']
        browser=pw.chromium.launch(**options)
        try:
            results=[]
            for video in CATALOG:
                folder=root/video['id'];folder.mkdir()
                ctx=browser.new_context(viewport={'width':W,'height':SCREEN_H},device_scale_factor=1,locale='ja-JP',service_workers='block',reduced_motion='reduce')
                # Never capture personal data from a user's browser or connect to other sites.
                ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) or r.request.url.startswith('data:') else r.abort())
                page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.set_default_timeout(10000)
                try:
                    paths=capture(page,video,base,folder)
                    assert not errors,errors
                    item=render(video,paths,out,folder);results.append(item)
                    print('Rendered',item['id'],item['seconds'],'seconds',item['frames'],'screens')
                finally:ctx.close()
            manifest={'status':'review-only','source_commit':os.environ.get('GITHUB_SHA','local'),'video_type':'actual UI screenshots, no audio','videos':results}
            (out/'preview-index.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        finally:
            browser.close();server.shutdown();server.server_close();t.join(timeout=5)

if __name__=='__main__':
    main()
