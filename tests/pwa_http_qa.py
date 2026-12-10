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
            # RC21: check actual registered binary images in the offline cache and decode every image.
            registered_art = page.evaluate("""async()=>{
                const {ADDITIONAL_ART}=await import('./glossary-extra-art.mjs');
                const {ART_REVISION}=await import('./glossary-art-ready.mjs');
                const keys=await caches.keys();
                const key=keys.find(k=>k.startsWith('manabitane-s09-keizai:')&&k.endsWith('v1.0.0-rc.21'+ART_REVISION));
                if(!key)throw Error('Current art cache missing');
                const cache=await caches.open(key);
                const results=await Promise.all(ADDITIONAL_ART.paths.map(async p=>{
                    const url=new URL(p,location.href).href;
                    const cached=await cache.match(url);
                    if(!cached)throw Error('Registered image missing from offline cache: '+p);
                    const r=await fetch(url);
                    if(!r.ok)throw Error('Offline image load failed: '+p);
                    const blob=await r.blob();
                    const bmp=await createImageBitmap(blob);
                    const result={path:p,width:bmp.width,height:bmp.height};
                    bmp.close();return result;
                }));
                return {expected:ADDITIONAL_ART.paths.length,results};
            }""")
            assert registered_art['expected'] == len(registered_art['results'])
            assert all(x['width']==x['height'] and 480<=x['width']<=2048 for x in registered_art['results'])
            assert page.evaluate('k => localStorage.getItem(k)', KEY) == newer
            print('PASS: offline registered dedicated art:',registered_art['expected'],'images (0 means pending, not complete).')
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
            ctx.set_offline(False)
            page.reload()
            page.locator('.learning-path').wait_for()
            assert not errors, errors
        finally:
            ctx.close()
        print('PASS: actual HTTP subpath, service worker control, persistent storage, two-tab stale-write protection, offline reload and persistent-profile restart, online recovery.')
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
