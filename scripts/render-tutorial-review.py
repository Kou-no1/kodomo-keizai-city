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
W,H,SCREEN_H=1280,720,568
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

def frame(page,target,caption,title,n,total,out,context=None):
    loc=page.locator(target).first
    loc.wait_for(state='visible')
    if context:
        # Keep the introductory heading and the action in one natural viewport.
        page.locator(context).first.evaluate("e=>window.scrollTo({top:Math.max(0,window.scrollY+e.getBoundingClientRect().top-16),behavior:'instant'})")
    else:
        loc.evaluate("(e)=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
    page.evaluate("()=>document.fonts.ready")
    page.wait_for_timeout(150)
    # Interactive targets must be completely visible, not merely present in the DOM.
    # Some large explanatory panels are intentionally cropped around their center.
    bounds=loc.evaluate("""e=>{const r=e.getBoundingClientRect();return {
        x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height,
        interactive:e.matches('button,a,input,[role=button]')}}""")
    if bounds['interactive']:
        if bounds['y']<4 or bounds['bottom']>SCREEN_H-4:
            loc.evaluate("(e)=>e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
            bounds=loc.evaluate("""e=>{const r=e.getBoundingClientRect();return {
                x:r.x,y:r.y,right:r.right,bottom:r.bottom}}""")
        assert bounds['x']>=0 and bounds['right']<=W and bounds['y']>=0 and bounds['bottom']<=SCREEN_H, (target,bounds)
    else:
        assert bounds['right']>0 and bounds['x']<W and bounds['bottom']>0 and bounds['y']<SCREEN_H, (target,bounds)
    # All recorded pages are actual UI. The temporary outline indicates the operation.
    previous=loc.evaluate("(e)=>{let old=e.getAttribute('style');e.style.outline='4px solid #b76c13';e.style.outlineOffset='3px';return old}")
    try:
        shot=page.screenshot(animations='disabled')
    finally:
        loc.evaluate("(e,old)=>{if(old===null)e.removeAttribute('style');else e.setAttribute('style',old)}",previous)
    screen=Image.open(io.BytesIO(shot)).convert('RGB')
    assert screen.size==(W,SCREEN_H),screen.size
    canvas=Image.new('RGB',(W,H),'#163f36');canvas.paste(screen,(0,0))
    draw=ImageDraw.Draw(canvas);small=font(20);large=font(29,True)
    draw.rectangle((0,SCREEN_H,W,SCREEN_H+4),fill='#e8b95c')
    draw.text((28,SCREEN_H+10),'まなびたね  /  '+title,font=small,fill='#ecf3e9')
    badge=f'{n}/{total}'
    draw.text((W-28-draw.textlength(badge,font=small),SCREEN_H+10),badge,font=small,fill='#f3d694')
    lines=wrap(draw,caption,large,W-56)
    if len(lines)>2:raise ValueError('Caption too long: '+caption)
    for i,line in enumerate(lines):draw.text((28,SCREEN_H+40+i*34),line,font=large,fill='white')
    # Burn the credit into every source frame, not a DOM overlay.
    overlay=Image.new('RGBA',(W,H),(0,0,0,0))
    od=ImageDraw.Draw(overlay);credit_font=font(18)
    credit='まなびたね / manabitane.jp'
    right=W-int(W*.03);bottom=H-int(H*.03)
    x=int(right-od.textlength(credit,font=credit_font))
    od.text((x,bottom-23),credit,font=credit_font,fill=(255,255,255,160))
    od.line((x-20,bottom-4,x-20,bottom-18),fill=(214,245,212,160),width=2)
    od.ellipse((x-32,bottom-24,x-20,bottom-15),fill=(214,245,212,160))
    od.ellipse((x-20,bottom-26,x-8,bottom-17),fill=(214,245,212,160))
    canvas=Image.alpha_composite(canvas.convert('RGBA'),overlay).convert('RGB')
    canvas.save(out)

def capture(page,video,base,folder):
    paths=[]; steps=video['steps'];timing=[]
    # Capture before AND after actual UI events for the most important steps.
    # Each step may contain several genuine browser screenshots; total duration stays fixed.
    def shot(target,context=None):
        i=len(timing)
        path=folder/f'{len(paths):03}.png'
        frame(page,target,steps[i]['caption'],video['title'],i+1,len(steps),path,context)
        paths.append(path);timing.append([path])
    def follow(target):
        i=len(timing)-1
        path=folder/f'{len(paths):03}.png'
        frame(page,target,steps[i]['caption'],video['title'],i+1,len(steps),path)
        paths.append(path);timing[-1].append(path)
    def click(sel):page.locator(sel).first.click()
    page.goto(base+video['entry'],wait_until='domcontentloaded')
    # Capture the real ready state. Blocking service workers puts a misleading
    # "offline preparation failed" message in the actual tutorial UI.
    page.evaluate("async()=>{await navigator.serviceWorker.register('./sw.js');await navigator.serviceWorker.ready;}")
    page.wait_for_function("navigator.serviceWorker.controller?.state==='activated'",timeout=30000)
    if video['id']=='first-shopping':
        shot('[data-worksheet-cta]','.worksheet-guide')
        click('[data-worksheet-cta]')
        shot('.market-pick-add[data-id=water]')
        click('.market-pick-add[data-id=water]')
        follow('.market-pick-add[data-id=bread]')
        click('.market-pick-add[data-id=bread]')
        follow('.market-object-basket')
        state=page.evaluate('k=>JSON.parse(localStorage.getItem(k))',KEY)
        assert state['shopping']['draft']['cart']['water']==1 and state['shopping']['draft']['cart']['bread']==1
        shot('[data-action=market-pay]')
        click('[data-action=market-pay]')
        shot('[data-action=market-payment][data-id="20"]')
        click('[data-action=market-payment][data-id="20"]')
        shot('[data-change-add="10"]')
        click('[data-change-add="10"]')
        assert page.locator('#change-answer').input_value()=='10'
        assert page.locator('[data-change-remove]').count()==1
        follow('#market-change-form button[type=submit]')
        click('#market-change-form button[type=submit]')
        page.locator('[data-action=market-finish]').wait_for()
        d=page.evaluate('k=>JSON.parse(localStorage.getItem(k)).shopping.draft',KEY)
        assert d['step']=='reflect' and d['answer']==10
        shot('[data-action=market-finish]')
        click('[data-action=market-finish]')
        assert page.evaluate('k=>JSON.parse(localStorage.getItem(k)).shopping.history.length',KEY)==1
        follow('.result-purchases')
    elif video['id']=='glossary':
        shot('.word-definition','.word-detail-card')
        shot('[data-word-action=visual][data-id="3"]')
        click('[data-word-action=visual][data-id="3"]')
        assert '-4 C' in page.locator('.word-loss').inner_text()
        follow('.word-loss')
        shot('[data-word-action=compare-toggle]')
        click('[data-word-action=compare-toggle]')
        assert page.locator('.word-comparison-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))')==[-4,12,17,21]
        follow('.word-comparison-chart')
        shot('.word-comparison-chart')
        shot('[data-word-action=compare-metric][data-id="0"]')
        click('[data-word-action=compare-metric][data-id="0"]')
        assert page.locator('.word-comparison-row[data-selected=true]').get_attribute('data-amount')=='30'
        follow('.word-comparison-chart')
        assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None
    elif video['id']=='teacher-demo':
        shot('.demo-intro')
        click('[data-demo-action=choice][data-id=route]')
        assert page.locator('.demo-results').count()==0
        shot('[data-demo-action=choice][data-id=route]')
        shot('[data-demo-action=reveal]')
        click('[data-demo-action=reveal]')
        assert page.locator('.demo-difference tbody tr').evaluate_all('(els)=>els.map(e=>Number(e.dataset.delta))')==[-8,0,8]
        follow('.demo-results')
        shot('.demo-diff-wrap')
        click('#big');click('#demo-ruby');click('#demo-contrast')
        shot('.demo-header .demo-actions')
        shot('.demo-next')
        follow('[data-demo-action=print]')
        assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None
    else:
        raise ValueError('Unknown capture sequence')
    assert len(timing)==len(steps)
    return timing

def timecode(sec):
    return f'{sec//3600:02}:{sec//60%60:02}:{sec%60:02}.000'

def frame_durations(video_id,index,count,seconds):
    # Keep the actual button on screen longer than the result for the final save step.
    # Water -> bread -> basket gets three individually visible screenshots.
    if count==1:return [seconds]
    if count==3 and seconds>=6:return [2,2,seconds-4]
    if count==2:
        first=4 if video_id=='first-shopping' and index==5 else max(2,seconds//2)
        assert seconds-first>=2,(video_id,index,seconds)
        return [first,seconds-first]
    raise ValueError((video_id,index,count,seconds))

def render(video,timing,out,folder):
    paths=[path for group in timing for path in group]
    concat=folder/'frames.txt'
    lines=[]
    step_frames=[]
    for i,(group,step) in enumerate(zip(timing,video['steps'])):
        durations=frame_durations(video['id'],i,len(group),step['seconds'])
        assert len(group)==len(durations) and min(durations)>=2 and sum(durations)==step['seconds']
        step_frames.append(durations)
        for path,duration in zip(group,durations):
            lines.extend([f"file '{path.name}'",f"duration {duration}"])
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
    # Preserve all actual source screenshots for visual approval.
    frame_dir=out/'screens'/stem;frame_dir.mkdir(parents=True)
    for path in paths:shutil.copyfile(path,frame_dir/path.name)
    return {'id':stem,'seconds':total,'frames':len(paths),'step_frame_seconds':step_frames,'resolution':[W,H],'files':files}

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
        shutil.copytree(ROOT,root/'kodomo-keizai-city',ignore=shutil.ignore_patterns('.git','qa-device','qa-video','qa-tutorial-review','__pycache__'))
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
                ctx=browser.new_context(viewport={'width':W,'height':SCREEN_H},device_scale_factor=1,locale='ja-JP',service_workers='allow',reduced_motion='reduce')
                # Never capture personal data from a user's browser or connect to other sites.
                ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) or r.request.url.startswith('data:') else r.abort())
                page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.set_default_timeout(10000)
                try:
                    timing=capture(page,video,base,folder)
                    assert not errors,errors
                    item=render(video,timing,out,folder);results.append(item)
                    print('Rendered',item['id'],item['seconds'],'seconds',item['frames'],'screens')
                finally:ctx.close()
            manifest={'status':'review-only','source_commit':os.environ.get('GITHUB_SHA','local'),'video_type':'actual UI screenshots before and after actions, silent step-by-step video; burned-in credit','videos':results}
            (out/'preview-index.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        finally:
            browser.close();server.shutdown();server.server_close();t.join(timeout=5)

if __name__=='__main__':
    main()
