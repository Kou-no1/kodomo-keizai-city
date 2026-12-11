"""Run on the generated playable bundle, never against the user's browser data."""
import sys, threading
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]).resolve()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
url=f'http://127.0.0.1:{server.server_port}/'
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
        page=ctx.new_page();page.set_default_timeout(12000);errors=[];requests=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url))
        page.goto(url+'guide.html?audience=family')
        page.locator('.tutorial-play').first.wait_for()
        assert page.locator('.tutorial-play').count()==3
        assert page.locator('#guide-tutorials video').count()==0
        assert not any(x.endswith('.mp4') for x in requests)
        supported=page.evaluate("()=>!!document.createElement('video').canPlayType('video/mp4; codecs=\"avc1.640028\"')")
        for id,seconds in [('first-shopping',34),('glossary',29),('teacher-demo',34)]:
            card=page.locator(f'[data-tutorial="{id}"]')
            card.locator('.tutorial-play').click()
            video=card.locator('video');video.wait_for()
            assert video.get_attribute('playsinline') is not None
            assert card.evaluate("e=>e.classList.contains('is-playing')")
            assert video.evaluate('(e)=>e.getBoundingClientRect().width')>=280
            if supported:
                page.wait_for_function("(id)=>{const v=document.querySelector('[data-tutorial=\"'+id+'\"] video');return v&&v.readyState>=1&&Number.isFinite(v.duration)}",arg=id)
                assert abs(video.evaluate('(e)=>e.duration')-seconds)<0.2
                video.evaluate('(e)=>e.play()')
                page.wait_for_function("(id)=>{const v=document.querySelector('[data-tutorial=\"'+id+'\"] video');return v&&v.currentTime>0.1}",arg=id)
                video.evaluate('(e)=>e.pause()')
            else:
                print('H.264 not advertised by this Chromium build; playback not verified for',id)
            assert card.locator('summary').count()==1
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert page.locator('#guide-tutorials video').count()==1
        assert page.locator('.tutorial-card.is-playing').count()==1
        page.locator('.tutorial-close').click()
        assert page.locator('#guide-tutorials video').count()==0
        assert page.locator('.tutorial-card.is-playing').count()==0
        assert page.locator('.tutorial-play:visible').count()==3
        assert page.evaluate('()=>Object.keys(localStorage).length')==0
        # A real failed media request must not remove the text instructions.
        page.reload();page.locator('.tutorial-play').first.wait_for()
        page.route('**/assets/tutorial/first-shopping.mp4',lambda r:r.abort())
        page.locator('[data-tutorial=first-shopping] .tutorial-play').click()
        page.locator('[data-tutorial=first-shopping] .tutorial-error').wait_for()
        assert page.locator('[data-tutorial=first-shopping] details').evaluate('e=>e.open')
        assert page.locator('.tutorial-card.is-playing').count()==0
        assert not errors,errors
        print('PASS: registered bundle, no eager MP4 request, one player, transcript fallback, unchanged storage; H264 supported:',supported)
        ctx.close();browser.close()
finally:
    server.shutdown();server.server_close();thread.join(timeout=5)
