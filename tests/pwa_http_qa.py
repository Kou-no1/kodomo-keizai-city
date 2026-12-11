"""Real HTTP, storage and SW test on a GitHub-Pages-like subdirectory.
No storage/worker mocks. This test requires a browser allowed to visit localhost.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = 'manabitane.s09.economy-city.v1'

def verify_offline_art(page):
    return page.evaluate("""async()=>{
        const {VERSION}=await import('./core.mjs');
        const {TERM_ART,CATEGORY_ART}=await import('./glossary-visual.mjs');
        const {ADDITIONAL_ART}=await import('./glossary-extra-art.mjs');
        const {ART_REVISION}=await import('./glossary-art-ready.mjs');
        const registration=await navigator.serviceWorker.getRegistration(location.href);
        if(!registration||!navigator.serviceWorker.controller)throw Error('Current worker does not control page');
        const key='manabitane-s09-keizai:'+registration.scope+':v'+VERSION+ART_REVISION;
        const keys=await caches.keys();
        if(!keys.includes(key))throw Error('Current art cache missing: '+key+'; available: '+keys.join(', '));
        const cache=await caches.open(key);
        const termPaths=Object.values(TERM_ART).map(a=>'assets/'+a.path);
        const categoryPaths=Object.values(CATEGORY_ART).map(p=>'assets/'+p);
        const paths=[...termPaths,...categoryPaths],newPaths=new Set(ADDITIONAL_ART.paths);
        if(new Set(paths).size!==36||termPaths.length!==30||categoryPaths.length!==6||newPaths.size!==12)
            throw Error('Incomplete dedicated image catalog');
        const results=[];
        // Decode serially to avoid keeping dozens of image bitmaps in memory.
        for(const p of paths){
            const url=new URL(p,registration.scope).href;
            const cached=await cache.match(url);
            if(!cached||!cached.ok)throw Error('Registered image missing from offline cache: '+p);
            const response=await fetch(url);
            if(!response.ok)throw Error('Offline image load failed: '+p);
            const [a,b]=await Promise.all([cached.arrayBuffer(),response.arrayBuffer()]);
            const x=new Uint8Array(a),y=new Uint8Array(b);
            if(x.length!==y.length||!x.every((v,i)=>v===y[i]))throw Error('Worker response differs from cached image: '+p);
            const bitmap=await createImageBitmap(new Blob([b],{type:'image/webp'}));
            results.push({path:p,width:bitmap.width,height:bitmap.height,new:newPaths.has(p)});
            bitmap.close();
        }
        return {key,newImages:newPaths.size,termImages:termPaths.length,categoryImages:categoryPaths.length,results};
    }""")

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with TemporaryDirectory() as temp, sync_playwright() as pw:
    temp = Path(temp)
    web = temp / 'web'
    web.mkdir()
    project = web / 'kodomo-keizai-city'
    shutil.copytree(ROOT, project, ignore=shutil.ignore_patterns('.git', 'preview.html', 'qa', '__pycache__'))
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=web))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f'http://127.0.0.1:{server.server_port}/kodomo-keizai-city/'
    profile = str(temp / 'profile')
    options = dict(headless=True, viewport={'width':390,'height':844}, args=['--no-sandbox'])
    if os.environ.get('CHROMIUM_PATH'):
        options['executable_path'] = os.environ['CHROMIUM_PATH']
    errors=[]
    try:
        ctx = pw.chromium.launch_persistent_context(profile, **options)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(url)
            page.locator('.learning-path').wait_for()
            page.wait_for_function('navigator.serviceWorker.controller !== null', timeout=30000)
            assert page.evaluate('navigator.serviceWorker.controller.scriptURL') == url + 'sw.js'
            page.wait_for_function('document.querySelector(".town-art").complete && document.querySelector(".town-art").naturalWidth>0')
            page.locator('[data-action=grade][data-id=p1]').click()
            page.locator('[data-path-step="1"] [data-path-cta]').click()
            page.locator('[data-action=market-adjust][data-id=water][data-by="1"]').click()
            saved = page.evaluate('k => localStorage.getItem(k)', KEY)
            assert saved and 'water' in saved
            page.reload()
            page.locator('.learning-path').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == saved
            # Two real tabs: the stale tab must not overwrite a newer grade.
            other = ctx.new_page()
            other.goto(url)
            other.locator('.learning-path').wait_for()
            other.locator('[data-action=grade][data-id=p6]').click()
            newer = other.evaluate('k => localStorage.getItem(k)', KEY)
            assert newer != saved
            page.locator('[data-action=grade][data-id=p3]').click()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('[data-save-warning]').wait_for()
            # RC24: the stale tab cannot delete or restore over the newer tab.
            page.locator('header [data-action=history]').click()
            page.locator('[data-action=clear]').click()
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            page.locator('#file').set_input_files({'name':'old.json','mimeType':'application/json','buffer':saved.encode('utf-8')})
            page.wait_for_function("()=>document.querySelector('#file').value===''",timeout=5000)
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            with page.expect_download() as info:
                page.locator('[data-action=stored-export]').click()
            original_download=info.value
            assert original_download.suggested_filename=='kodomo-keizai-city-stored-original.json'
            assert Path(original_download.path()).read_text(encoding='utf-8')==newer
            print('PASS: stale tab deletion and restore blocked; original backup is exact latest stored bytes.')
            other.close()
            # A real offline reload with all assets served from the worker.
            ctx.set_offline(True)
            page.reload()
            page.locator('.learning-path').wait_for()
            assert page.locator('.learning-hub-card').count() == 6
            assert page.locator('[data-resume-kind=market]').count() == 1
            page.locator('[data-resume-kind=market]').click()
            page.locator('.w01-coin-support').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('header [data-action=home]').click()
            page.locator('.learning-path').wait_for()
            print('PASS: offline home hub and direct resume preserve the existing record.')
            page.wait_for_function('document.querySelector(".town-art").complete && document.querySelector(".town-art").naturalWidth>0')
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            assert page.evaluate('navigator.serviceWorker.controller !== null')
            page.goto(url+'index.html?worksheet=S09-W01')
            page.locator('[data-worksheet-id="S09-W01"]').wait_for()
            assert page.locator('[data-worksheet-cta]').get_attribute('data-action') == 'market-resume'
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('[data-worksheet-cta]').click()
            page.locator('.w01-coin-support').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline worksheet link and resume preserve existing learning record.')
            page.goto(url+'glossary.html')
            page.locator('.word-card').first.wait_for()
            assert page.locator('.word-card').count() == 30
            page.locator('#word-search').fill('ヨサン')
            page.locator('.word-card[data-id=budget]').click()
            page.locator('[data-word-action=answer][data-id="0"]').click()
            page.locator('.word-correct').wait_for()
            page.locator('a[href="teacher.html?topic=market"]').click()
            page.locator('[data-demo-action=topic][data-id=market][aria-pressed=true]').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline glossary, quiz and linked classroom demo; learning storage unchanged.')
            page.goto(url+'research.html?case=prices')
            page.locator('[data-research-action=topic][data-id=prices][aria-pressed=true]').wait_for()
            page.locator('[data-research-action=answer][data-id="0-0"]').click()
            page.locator('[data-research-action=answer][data-id="1-1"]').click()
            page.locator('[data-research-action=reveal]').click()
            assert page.locator('.research-result').count() == 2
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline research lab, evidence questions, comparison; learning storage unchanged.')
            page.goto(url+'review.html?grade=p1')
            page.locator('[data-review-action=grade][data-id=p1][aria-pressed=true]').wait_for()
            page.locator('[data-review-action=answer][data-id="0"]').click()
            page.locator('.review-feedback').wait_for()
            page.locator('.review-feedback a').click()
            page.locator('#selected-word-title').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline grade review and linked glossary; learning storage unchanged.')
            page.goto(url+'glossary.html?term=budget')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=506&&i.src.includes('/assets/glossary/');}")
            page.locator('[data-word-action=visual][data-id="5"]').click()
            assert page.locator('.word-formula').inner_text() == '20 − (6 ＋ 4 ＋ 5) ＝ 5 C'
            page.locator('[data-word-action=related][data-id=income]').click()
            assert page.locator('#selected-word-title').inner_text() == '収入'
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline dedicated glossary illustration, interactive calculation, related term and unchanged storage.')
            page.goto(url+'glossary.html?term=profit')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=503;}")
            page.locator('[data-word-action=visual][data-id="3"]').click()
            assert page.locator('.word-loss').count() == 1
            assert '-4 C' in page.locator('.word-loss').inner_text()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline shop glossary illustration and profit/loss; learning storage unchanged.')
            page.goto(url+'glossary.html?term=compound')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=503;}")
            page.locator('[data-word-action=visual][data-id="5"]').click()
            assert page.locator('.word-formula').inner_text() == '127.61 − 125 ＝ 2.61 C（残高の差）'
            assert page.locator('.word-year-table tbody tr').count() == 6
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline bank glossary and interest schedule; learning storage unchanged.')
            page.goto(url+'glossary.html?term=carry')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=503;}")
            page.locator('[data-word-action=visual][data-id="24"]').click()
            assert page.locator('.word-formula').inner_text() == '36 − 24 ＝ 12 C（翌年への残額）'
            assert page.locator('.word-year-table tbody tr').nth(1).locator('td').last.inner_text() == '30'
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.goto(url)
            page.locator('.learning-path').wait_for()
            print('PASS: offline municipal glossary and two-year budget comparison; learning storage unchanged.')
            page.goto(url+'glossary.html?term=logistics')
            page.locator('.word-diagram').wait_for()
            page.locator('[data-word-action=visual][data-id="1"]').click()
            assert page.locator('.word-formula').inner_text() == '16 − 8 ＝ 8 袋（工場に残る分）'
            assert page.locator('.word-bar-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))') == [16,16,16,8,8]
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('a[href="index.html?worksheet=S09-W06"]').click()
            page.locator('[data-worksheet-id="S09-W06"]').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline supply glossary exact diagram and paper-linked route; learning storage unchanged.')
            page.goto(url+'glossary.html?term=trade-balance')
            page.locator('.word-diagram').wait_for()
            page.locator('[data-word-action=visual][data-id="10"]').click()
            assert '-4,800 円' in page.locator('.word-balance').inner_text()
            assert '輸入超過' in page.locator('.word-balance').inner_text()
            assert page.locator('.word-bar-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))') == [7200,12000]
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('a[href="index.html?worksheet=S09-W09"]').click()
            page.locator('[data-worksheet-id="S09-W09"]').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline world glossary signed balance and paper-linked route; learning storage unchanged.')
            page.goto(url+'economy-map.html?case=fuel')
            page.locator('[data-map-action=predict][data-id="down"]').click()
            page.locator('[data-map-action=reveal]').click()
            assert page.locator('[data-node=wallet]').get_attribute('data-after') == '20'
            assert page.locator('[data-node=gross]').get_attribute('data-after') == '28'
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('[data-node=price] a').click()
            page.locator('#selected-word-title').wait_for()
            page.locator('a[href="economy-map.html?case=fuel"]').click()
            page.locator('#map-topics').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline economy map, prediction and glossary round trip; learning storage unchanged.')
            page.goto(url+'mission.html?grade=p1')
            page.locator('[data-mission-action=plan-b][data-id=both]').click()
            page.locator('[data-mission-action=compare]').click()
            assert page.locator('[data-metric=remaining]').get_attribute('data-b') == '-2'
            assert page.locator('[data-plan=B]').get_attribute('data-valid') == 'false'
            page.locator('[data-mission-action=priority][data-id=reserve]').click()
            page.locator('.mission-reflection').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.locator('a[href="index.html?worksheet=S09-W01"]').click()
            page.locator('[data-worksheet-id="S09-W01"]').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline mission compare, reflection and worksheet link; learning storage unchanged.')
            page.goto(url+'glossary.html?term=trade-balance')
            page.locator('[data-word-action=compare-toggle]').click()
            assert page.locator('.word-comparison-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))') == [3600,0,-2400,-4800]
            assert page.locator('.word-comparison-row .negative').count() == 2
            page.locator('.word-scene').first.scroll_into_view_if_needed()
            page.wait_for_function("()=>[...document.querySelectorAll('.word-scene img')].every(i=>i.complete&&i.naturalWidth>0)")
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline all-condition comparison, scene images and unchanged learner storage.')
            page.goto(url+'teacher.html?topic=market')
            page.locator('[data-demo-action=reveal]').click()
            assert page.locator('.demo-difference tbody tr').evaluate_all('(els)=>els.map(e=>Number(e.dataset.delta))')==[6,-6]
            page.locator('#demo-ruby').click()
            assert page.locator('#demo ruby[data-reading-ruby]').count()>0
            page.locator('#demo-contrast').click()
            assert page.locator('body').evaluate("e=>e.classList.contains('demo-contrast')")
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            page.locator('.demo-next a[href="glossary.html?term=budget"]').click()
            page.locator('#selected-word-title').wait_for()
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            print('PASS: offline teacher comparison, reading options and glossary navigation; storage unchanged.')
            page.goto(url+'guide.html?audience=teacher&plan=class-logistics')
            page.locator('#guide-detail[data-plan=class-logistics]').wait_for()
            assert sum(map(int,page.locator('#guide-detail [data-minutes]').evaluate_all('(els)=>els.map(e=>e.dataset.minutes)')))==45
            page.locator('#guide-detail a[href="teacher.html?topic=logistics"]').click()
            page.locator('[data-demo-action=topic][data-id=logistics][aria-pressed=true]').wait_for()
            page.locator('a[href="guide.html?audience=teacher"]').click()
            page.locator('[data-guide-plan=class-civic]').wait_for()
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            print('PASS: offline adult guide and classroom links; storage unchanged.')
            page.goto(url+'guide.html?audience=family')
            page.locator('[data-tutorial=first-shopping]').wait_for()
            assert page.locator('.tutorial-card').count()==3
            page.locator('[data-tutorial=first-shopping] summary').click()
            assert page.locator('[data-tutorial=first-shopping] li').count()==6
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            assert page.locator('.tutorial-play').count()==0
            print('PASS: offline tutorial transcripts; no learner storage writes.')
            # RC23: use the actual running module version and exact SW scope, never a hardcoded RC suffix.
            # Verify all thirty dedicated terms and all six overviews, including all new art.
            registered_art = verify_offline_art(page)
            assert registered_art['newImages'] == 12
            assert registered_art['termImages'] == 30
            assert registered_art['categoryImages'] == 6
            assert len(registered_art['results']) == 36
            assert all(480 <= min(x['width'],x['height']) and max(x['width'],x['height']) <= 2048 for x in registered_art['results'])
            assert all(x['width']==500 and x['height']==500 for x in registered_art['results'] if x['new'])
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: all 36 dedicated glossary images decode offline from exact current scoped cache; learner storage unchanged.')
            ctx.set_offline(False)
        finally:
            ctx.close()
        # Reopen the same persisted browser profile, then start offline.
        ctx = pw.chromium.launch_persistent_context(profile, **options)
        try:
            ctx.set_offline(True)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(url)
            page.locator('.learning-path').wait_for()
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            page.wait_for_function('navigator.serviceWorker.controller !== null')
            # Verify the same full art cache after restarting the persistent browser profile offline.
            restarted_art = verify_offline_art(page)
            assert restarted_art['key'] == registered_art['key']
            assert restarted_art['results'] == registered_art['results']
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: all 36 glossary images survive offline persistent-profile restart.')
            ctx.set_offline(False)
            page.reload()
            page.locator('.learning-path').wait_for()
            # RC24: real file restore, cancellation, corrupt-original recovery and successful explicit clear.
            page.locator('header [data-action=history]').click()
            page.once('dialog',lambda d:d.dismiss())
            page.locator('#file').set_input_files({'name':'valid.json','mimeType':'application/json','buffer':saved.encode('utf-8')})
            page.wait_for_function("()=>document.querySelector('#file').value===''",timeout=5000)
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            page.once('dialog',lambda d:d.accept())
            page.locator('#file').set_input_files({'name':'valid.json','mimeType':'application/json','buffer':saved.encode('utf-8')})
            page.wait_for_function("([k,expected])=>localStorage.getItem(k)===expected",arg=[KEY,saved],timeout=10000)
            page.locator('#storage-heading').wait_for()
            assert page.evaluate('k=>JSON.parse(localStorage.getItem(k)).shopping.draft.cart.water',KEY)==1
            # Only this disposable browser profile is deliberately corrupted.
            page.evaluate("k=>localStorage.setItem(k,'{broken')",KEY)
            page.reload()
            page.locator('[data-save-warning]').wait_for()
            page.locator('header [data-action=history]').click()
            with page.expect_download() as info:
                page.locator('[data-action=stored-export]').click()
            assert Path(info.value.path()).read_text(encoding='utf-8')=='{broken'
            page.once('dialog',lambda d:d.accept())
            page.locator('#file').set_input_files({'name':'restore.json','mimeType':'application/json','buffer':newer.encode('utf-8')})
            page.wait_for_function("([k,expected])=>localStorage.getItem(k)===expected",arg=[KEY,newer],timeout=10000)
            page.locator('#storage-heading').wait_for()
            assert page.locator('[data-save-warning]').count()==0
            page.once('dialog',lambda d:d.dismiss())
            page.locator('[data-action=clear]').click()
            assert page.evaluate('k=>localStorage.getItem(k)',KEY)==newer
            page.once('dialog',lambda d:d.accept())
            page.locator('[data-action=clear]').click()
            page.locator('.learning-path').wait_for()
            assert page.evaluate('k=>localStorage.getItem(k)',KEY) is None
            print('PASS: current restore and clear require confirmation; corrupt original exported exactly and recovered.')
            assert not errors, errors
        finally:
            ctx.close()
        print('PASS: actual HTTP subpath, service worker control, persistent storage, two-tab stale-write protection, offline reload and persistent-profile restart, online recovery.')
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
