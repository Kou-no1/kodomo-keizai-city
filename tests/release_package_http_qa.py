"""Fresh installation smoke test for the exact runtime-only release package."""
import hashlib, json, os, sys, tempfile
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
from playwright.sync_api import sync_playwright

package=Path(sys.argv[1]).resolve()
inventory=json.loads((package/'release-inventory.json').read_text(encoding='utf-8'))
KEY='manabitane.s09.economy-city.v1'
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()

with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    directory=Path(temp)
    shutil.copytree(package/'site',directory/'kodomo-keizai-city')
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=directory))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}/kodomo-keizai-city/'
    cache='manabitane-s09-keizai:'+base+':v'+inventory['version']+inventory['artRevision']
    options={'headless':True}
    if os.environ.get('CHROMIUM_PATH'):options['executable_path']=os.environ['CHROMIUM_PATH']
    browser=pw.chromium.launch(**options)
    ctx=browser.new_context(viewport={'width':390,'height':844})
    page=ctx.new_page();page.set_default_timeout(15000)
    errors=[];failed=[];external=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('response',lambda r:failed.append((r.status,r.url)) if r.status>=400 and r.url.startswith(base) else None)
    page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None)
    try:
        page.goto(base);page.locator('.learning-path').wait_for()
        page.wait_for_function("navigator.serviceWorker.controller?.state==='activated'",timeout=60000)
        assert page.evaluate("async()=> (await import('./core.mjs')).VERSION")==inventory['version']
        assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None
        files=[f for f in inventory['files'] if f['delivery']=='precache']
        checked=page.evaluate("""async([key,base,files])=>{
            if(!(await caches.keys()).includes(key))throw Error('Release cache missing');
            const c=await caches.open(key),keys=(await c.keys()).map(r=>r.url);
            for(const f of files){
                const r=await c.match(new URL(f.path,base).href);
                if(!r||!r.ok)throw Error('Missing '+f.path+' in '+key);
                const b=await r.arrayBuffer();
                const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
                if(b.byteLength!==f.bytes||h!==f.sha256)throw Error('Cached file mismatch: '+f.path);
            }
            return {files:files.length,keys:keys.length};
        }""",[cache,base,files])
        assert checked['files']==len(files)
        # The root and index are both cached, though the package inventory counts index only.
        assert checked['keys']==len(files)+1
        for offline in [False,True]:
            ctx.set_offline(offline)
            for route,selector in [
                ('index.html','.learning-path'),
                ('glossary.html?term=profit','#selected-word-title'),
                ('review.html?grade=p1','[data-review-action=grade][data-id=p1][aria-pressed=true]'),
                ('research.html?case=fuel','[data-research-action=topic][data-id=fuel][aria-pressed=true]'),
                ('economy-map.html?case=fuel','[data-map-action=topic][data-id=fuel][aria-pressed=true]'),
                ('mission.html?case=city','[data-mission-action=topic][data-id=city][aria-pressed=true]'),
                ('teacher.html?topic=logistics','[data-demo-action=topic][data-id=logistics][aria-pressed=true]'),
                ('guide.html?audience=teacher&plan=class-logistics','#guide-detail[data-plan=class-logistics]')]:
                page.goto(base+route);page.locator(selector).first.wait_for()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),route
                assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None,route
            page.locator('[data-tutorial=first-shopping]').wait_for()
            assert page.locator('.tutorial-card').count()==3
            assert page.locator('.tutorial-play').count()==(0 if offline else 3)
            for i in range(1,11):
                wid=f'S09-W{i:02}'
                page.goto(base+'index.html?worksheet='+wid)
                page.locator(f'[data-worksheet-id="{wid}"]').wait_for()
                assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None,wid
            pdf=page.evaluate("""async()=>{const r=await fetch('docs/samples/keizai-free-sample.pdf');
                const b=await r.arrayBuffer();
                return {status:r.status,sha:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('')};}""")
            assert pdf=={'status':200,'sha':next(f['sha256'] for f in inventory['files'] if f['path']=='docs/samples/keizai-free-sample.pdf')}
        assert not errors,errors
        assert not failed,failed
        assert not external,external
        print('PASS: fresh runtime package',inventory['version'],checked['files'],'precache file hashes; 8 pages, 10 worksheet links and exact PDF online/offline, no save writes.')
    finally:
        ctx.close();browser.close();server.shutdown();server.server_close();thread.join(timeout=5)
