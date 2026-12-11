"""Serve only the allowlisted package; verify RC29->current worker update with isolated learner data."""
import hashlib, json, os, shutil, sys, time
from urllib.parse import urlsplit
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

def wait_evaluated(page,expression,arg=None,timeout=60,label='browser condition'):
    """Await each JS evaluation, not the truthiness of a Promise in wait_for_function."""
    deadline=time.monotonic()+timeout
    last=None
    while time.monotonic()<deadline:
        last=page.evaluate(expression,arg)
        if last is True:
            return
        page.wait_for_timeout(100)
    raise AssertionError(f'Timed out: {label}; last result={last!r}')

server_events=[]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def log_request(self,code='-',size='-'):
        u=urlsplit(self.path)
        if u.path.endswith('/sw.js') or 's09-release=' in u.query:
            server_events.append({'path':u.path,'query':u.query,'status':str(code)})
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def do_GET(self):
        if 'If-Modified-Since' in self.headers: del self.headers['If-Modified-Since']
        super().do_GET()

with TemporaryDirectory() as temp,sync_playwright() as pw:
    site=Path(temp)/'web'/'kodomo-keizai-city'
    shutil.copytree(old/'site',site)
    (site.parent/'qa-observer.html').write_text('<!doctype html><meta charset="utf-8"><title>Isolated update observer</title>',encoding='utf-8')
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
    errors=[];external=[];failed=[];checkpoints=[]
    def observe(p):
        p.set_default_timeout(15000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None)
        p.on('response',lambda r:failed.append(r.url) if r.status>=400 and r.url.startswith(base) else None)
        return p
    def snapshot(p,label):
        try:
            data=p.evaluate("""async(scope)=>{
                const r=await navigator.serviceWorker.getRegistration(scope);
                const describe=w=>w?{state:w.state,url:w.scriptURL}:null;
                const keys=await caches.keys(),entries=[];
                for(const key of keys){
                    if(!key.startsWith('manabitane-s09-keizai:'))continue;
                    const cache=await caches.open(key),urls=(await cache.keys()).map(x=>x.url);
                    entries.push({key,count:urls.length,urls});
                }
                return {active:describe(r?.active),waiting:describe(r?.waiting),installing:describe(r?.installing),controller:describe(navigator.serviceWorker.controller),keys,entries};
            }""",base)
            checkpoints.append({'label':label,'browser':data,'serverEvents':len(server_events)})
        except Exception as exc:
            checkpoints.append({'label':label,'diagnosticError':str(exc)})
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
        second.wait_for_function("navigator.serviceWorker.controller?.state==='activated'")
        # An observer on the same origin but outside the service worker's scope.
        observer=ctx.new_page()
        observer.goto(base+'../qa-observer.html')
        assert observer.evaluate('navigator.serviceWorker.controller===null')
        snapshot(page,'before update')
        # Replace only the isolated server files. Old clients should continue using their old cache.
        shutil.copytree(new/'site',site,dirs_exist_ok=True)
        assert hashlib.sha256((site/'sw.js').read_bytes()).hexdigest()==next(x['sha256'] for x in new_inv['files'] if x['path']=='sw.js')
        assert hashlib.sha256((site/'core.mjs').read_bytes()).hexdigest()==next(x['sha256'] for x in new_inv['files'] if x['path']=='core.mjs')
        page.evaluate("async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update()}")
        expected=[f for f in new_inv['files'] if f['delivery']=='precache']
        # RC33 diagnostics showed an async wait_for_function returned while the worker was
        # still installing (27 -> 40 -> 64 keys). Await concrete booleans via evaluate.
        wait_evaluated(page,"""async([scope,key,count])=>{
            const r=await navigator.serviceWorker.getRegistration(scope),names=await caches.keys();
            if(r?.waiting?.state!=='installed'||r.installing||r.active?.state!=='activated'||!names.includes(key))return false;
            const c=await caches.open(key);
            return (await c.keys()).length===count;
        }""",[base,new_key,len(expected)+1],label='new worker installed and exact canonical cache complete')
        snapshot(page,'installation completed before hash verification')
        keys=page.evaluate('()=>caches.keys()')
        assert old_key in keys and new_key in keys and 's09-unrelated-test-cache' in keys
        # A cached import alone cannot prove which worker responds to a new request.
        for tab in [page,second]:
            assert tab.evaluate("async()=> (await import('./core.mjs')).VERSION")==old_inv['version']
            body=tab.evaluate("async()=> (await fetch('core.mjs?update-check=old',{cache:'no-store'})).text()")
            assert "VERSION = '"+old_inv['version']+"'" in body,body[:200]
            assert tab.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        # Verify all new precached bytes before allowing the update to activate.
        # An installed waiting worker need not respond to a message before activation.
        # Inspect its canonical cache bytes without requiring a message or opening a new scoped tab.
        snapshot(page,'waiting before hash verification')
        verified=page.evaluate("""async([key,base,files])=>{
            if(!(await caches.keys()).includes(key))throw Error('Waiting cache absent: '+key);
            const cache=await caches.open(key),keys=(await cache.keys()).map(r=>r.url);
            if(keys.length!==files.length+1)throw Error('Wrong waiting cache count: '+key+'; expected='+(files.length+1)+'; actual='+keys.length+'; sample='+JSON.stringify(keys.slice(0,5)));
            const root=await cache.match(base),index=await cache.match(new URL('index.html',base).href);
            if(!root?.ok||!index?.ok)throw Error('Root or index missing');
            const [rootBytes,indexBytes]=await Promise.all([root.arrayBuffer(),index.arrayBuffer()]);
            const a=new Uint8Array(rootBytes),b=new Uint8Array(indexBytes);
            if(a.length!==b.length||!a.every((x,i)=>x===b[i]))throw Error('Root and index differ');
            for(const f of files){
                const url=new URL(f.path,base).href,r=await cache.match(url);
                if(!r||!r.ok)throw Error('Missing new cache resource '+f.path+'; key count='+keys.length+'; first keys='+JSON.stringify(keys.slice(0,5)));
                const b=await r.arrayBuffer(),hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
                if(b.byteLength!==f.bytes||hash!==f.sha256)throw Error('Wrong new cache resource '+f.path+'; bytes='+b.byteLength+'; sha='+hash);
            }
            return files.length;
        }""",[new_key,base,expected])
        assert verified==len(expected)
        print('PASS: both old tabs served old module bytes; waiting cache matches',verified,'new package resources.')
        snapshot(page,'all waiting cache bytes verified')
        page.close()
        # One old tab still open: new version must remain waiting.
        assert second.evaluate("async()=> (await navigator.serviceWorker.getRegistration())?.waiting?.state")== 'installed'
        assert second.evaluate("async()=> (await fetch('core.mjs?update-check=last-old-tab',{cache:'no-store'})).text()").find("VERSION = '"+old_inv['version']+"'")>=0
        assert second.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        snapshot(second,'last old tab still controls its old release')
        second.close()
        # Wait outside scope until activation (including waitUntil cleanup and claim) completes.
        # Opening another scoped tab before this point can attach it to the old worker.
        wait_evaluated(observer,"""async([scope,oldKey,newKey])=>{
            const r=await navigator.serviceWorker.getRegistration(scope),k=await caches.keys();
            return Boolean(r?.active?.state==='activated'&&!r.waiting&&!r.installing&&!k.includes(oldKey)&&k.includes(newKey)&&k.includes('s09-unrelated-test-cache'));
        }""",[base,old_key,new_key],label='new worker fully activated after closing both old tabs')
        snapshot(observer,'activation completed outside scope')
        observer.close()
        page=observe(ctx.new_page());page.goto(base+'?update-check=new')
        page.locator('.learning-path').wait_for()
        page.wait_for_function("navigator.serviceWorker.controller?.state==='activated'",timeout=30000)
        # Prove which version is actually served, even when the network is unavailable.
        # A controller message is not used as a gate: the executable bytes are the evidence.
        snapshot(page,'new controlled document')
        actual=page.evaluate("async()=> (await import('./core.mjs')).VERSION")
        assert actual==new_inv['version'],(actual,new_inv['version'])
        expected_core=next(x for x in new_inv['files'] if x['path']=='core.mjs')
        expected_app=next(x for x in new_inv['files'] if x['path']=='app.mjs')
        ctx.set_offline(True)
        hashes=page.evaluate("""async()=> {
            const result={};
            for(const p of ['core.mjs','app.mjs']){
                const r=await fetch(p+'?update-check=new',{cache:'no-store'});
                if(!r.ok)throw Error('New offline code response: '+p+' '+r.status);
                const b=await r.arrayBuffer();
                result[p]=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
            }
            return result;
        }""")
        assert hashes=={'core.mjs':expected_core['sha256'],'app.mjs':expected_app['sha256']},hashes
        ctx.set_offline(False)
        print('PASS: activated release serves exact packaged core and app code with network disabled.')
        assert page.evaluate('k=>localStorage.getItem(k)',KEY)==saved
        assert page.locator('[data-resume-kind=market]').count()==1
        # Exercise the actual packaged site on the final deployment-style subpath.
        routes=[
            ('index.html','.learning-path'),
            ('glossary.html?term=trade-balance','#selected-word-title'),
            ('review.html?grade=p1','[data-review-action=grade][data-id=p1][aria-pressed=true]'),
            ('research.html?case=fuel','[data-research-action=topic][data-id=fuel][aria-pressed=true]'),
            ('economy-map.html?case=fuel','[data-map-action=topic][data-id=fuel][aria-pressed=true]'),
            ('mission.html?case=city','[data-mission-action=topic][data-id=city][aria-pressed=true]'),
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
        # Expected online-only media manifest is requested only while online; all HTTP errors are failures.
        assert not failed,failed
        print('PASS: RC29 ->',new_inv['version'],'old worker waits for both tabs; new worker activates; exact learner bytes preserved.')
        print('PASS: asynchronous lifecycle polls awaited actual booleans, canonical cache includes root and all 129 package files.')
        print('PASS: packaged site 8 pages + 10 worksheet links online/offline, PDF, transcript fallback, no external requests or JS errors.')
    except Exception:
        for tab in ctx.pages:
            snapshot(tab,'failure')
        raise
    finally:
        Path('qa-update-diagnostics.json').write_text(json.dumps({'from':old_inv['version'],'to':new_inv['version'],'checkpoints':checkpoints,'serverEvents':server_events,'pageErrors':errors,'failedResponses':failed,'externalRequests':external},ensure_ascii=False,indent=2),encoding='utf-8')
        ctx.close();browser.close();server.shutdown();server.server_close();thread.join(timeout=5)
