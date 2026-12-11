"""Serve only the allowlisted package; verify RC29->current worker update with isolated learner data."""
import json, os, shutil, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

KEY='manabitane.s09.economy-city.v1'
old=Path(sys.argv[1]).resolve()
new=Path(sys.argv[2]).resolve()
old_inv=json.loads((old/'release-inventory.json').read_text())
new_inv=json.loads((new/'release-inventory.json').read_text())
assert old_inv['version']=='1.0.0-rc.29'
assert new_inv['version']!=old_inv['version']

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def do_GET(self):
        if 'If-Modified-Since' in self.headers: del self.headers['If-Modified-Since']
        super().do_GET()

with TemporaryDirectory() as temp,sync_playwright() as pw:
    site=Path(temp)/'web'/'kodomo-keizai-city'
    shutil.copytree(old/'site',site)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=site.parent))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}/kodomo-keizai-city/'
    prefix='manabitane-s09-keizai:'+base+':v'
    old_key=prefix+old_inv['version']+old_inv['artRevision']
    new_key=prefix+new_inv['version']+new_inv['artRevision']
    opts={'headless':True}
    if os.environ.get('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
    browser=pw.chromium.launch(**opts)
    ctx=browser.new_context(viewport={'width':390,'height':844})
    errors=[];external=[];failed=[]
    def observe(p):
        p.set_default_timeout(15000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None)
        p.on('response',lambda r:failed.append(r.url) if r.status>=400 and r.url.startswith(base) else None)
        return p
    try:
        page=observe(ctx.new_page())
        page.goto(base);page.locator('.learning-path').wait_for()
        page.wait_for_function('navigator.serviceWorker.controller !== null',timeout=30000)
        assert page.evaluate("async()=> (await import('./core.mjs')).VERSION")==old_inv['version']
        page.evaluate("()=>caches.open('s09-unrelated-test-cache')")
        page.locator('[data-action=grade][data-id=p1]').click()
        page.locator('[data-path-step="1"] [data-path-cta]').click()
        page.locator('[data-action=market-adjust][data-id=water][data-by="1"]').click()
        page.locator('header [data-action=home]').click()
        saved=page.evaluate('k=>localStorage.getItem(k)',KEY)
        assert json.loads(saved)['shopping']['draft']['cart']['water']==1
        second=observe(ctx.new_page());second.goto(base);second.locator('.learning-path').wait_for()
        assert second.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        # Replace only the isolated server files. Old clients should continue using their old cache.
        shutil.copytree(new/'site',site,dirs_exist_ok=True)
        page.evaluate("async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update()}")
        page.wait_for_function("async()=>!!(await navigator.serviceWorker.getRegistration())?.waiting",timeout=60000)
        keys=page.evaluate('()=>caches.keys()')
        assert old_key in keys and new_key in keys and 's09-unrelated-test-cache' in keys
        assert page.evaluate("async()=> (await import('./core.mjs')).VERSION")==old_inv['version']
        assert second.evaluate("async()=> (await import('./core.mjs')).VERSION")==old_inv['version']
        assert page.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        page.close();second.close()
        # Activation after closing old tabs; no forced skipWaiting or cache deletion.
        page=observe(ctx.new_page());page.goto(base)
        page.wait_for_function("async([oldKey,newKey])=>{const k=await caches.keys();return navigator.serviceWorker.controller!==null&&!k.includes(oldKey)&&k.includes(newKey)&&k.includes('s09-unrelated-test-cache')}",arg=[old_key,new_key],timeout=60000)
        page.reload();page.locator('.learning-path').wait_for()
        assert page.evaluate("async()=> (await import('./core.mjs')).VERSION")==new_inv['version']
        assert page.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        assert page.locator('[data-resume-kind=market]').count()==1
        # Exercise the actual packaged site on the final deployment-style subpath.
        routes=[
            ('index.html','.learning-path'),
            ('glossary.html?term=trade-balance','#selected-word-title'),
            ('review.html?grade=p1','[data-review-action=grade][data-id=p1][aria-pressed=true]'),
            ('research.html?case=fuel','[data-research-action=topic][data-id=fuel][aria-pressed=true]'),
            ('economy-map.html?case=fuel','[data-map-action=topic][data-id=fuel][aria-pressed=true]'),
            ('mission.html?grade=p6','[data-mission-action=topic][data-id=city][aria-pressed=true]'),
            ('teacher.html?topic=logistics','[data-demo-action=topic][data-id=logistics][aria-pressed=true]'),
            ('guide.html?audience=teacher&plan=class-logistics','#guide-detail[data-plan=class-logistics]')]
        for offline in [False,True]:
            ctx.set_offline(offline)
            for route,selector in routes:
                page.goto(base+route);page.locator(selector).first.wait_for()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),route
                assert page.evaluate('k=>localStorage.getItem(k)',KEY)==saved,route
            # Registered videos are online-only; transcript survives either mode.
            page.locator('[data-tutorial=first-shopping]').wait_for()
            assert page.locator('.tutorial-card').count()==3
            assert page.locator('.tutorial-play').count()==(0 if offline else 3)
            for i in range(1,11):
                wid=f'S09-W{i:02}'
                page.goto(base+'index.html?worksheet='+wid)
                page.locator(f'[data-worksheet-id="{wid}"]').wait_for()
                assert page.evaluate('k=>localStorage.getItem(k)',KEY)==saved,wid
            assert page.evaluate("async()=>{const r=await fetch('docs/samples/keizai-free-sample.pdf');return r.ok&&(await r.blob()).size>0}")
        # Original draft still resumes after the worker change and offline routes.
        page.goto(base);page.locator('[data-resume-kind=market]').click()
        page.locator('.w01-coin-support').wait_for()
        assert page.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        assert not errors,errors
        assert not external,external
        assert not failed,failed
        print('PASS: RC29 ->',new_inv['version'],'old worker waits for both tabs; new worker activates; exact learner bytes preserved.')
        print('PASS: packaged site 8 pages + 10 worksheet links online/offline, PDF, transcript fallback, no external requests or JS errors.')
    finally:
        ctx.close();browser.close();server.shutdown();server.server_close();thread.join(timeout=5)
