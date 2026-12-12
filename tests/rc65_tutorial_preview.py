"""Exercise only the isolated preview site, never user data or production."""
import functools
import json
import sys
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

def run(site):
    assert json.loads((site/'REVIEW_ONLY.json').read_text())['status']=='review-only-not-for-deployment'
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(site)))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    base=f'http://127.0.0.1:{server.server_port}/'
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            context=browser.new_context(service_workers='block',locale='ja-JP')
            context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
            page=context.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(base+'guide.html')
            page.locator('.tutorial-play').first.wait_for()
            assert page.locator('.tutorial-play').count()==3
            assert page.locator('.tutorial-video-box video').count()==0,'no autoplay'
            for ident in ('first-shopping','glossary','teacher-demo'):
                card=page.locator(f'[data-tutorial="{ident}"]')
                assert '公開前のレビュー版' in card.inner_text()
                card.locator('.tutorial-play').click()
                video=card.locator('video')
                # ffprobe already verified H.264, dimensions and duration at rendering.
                # Check actual decoder where supported, or the explicit transcript fallback.
                supported=page.evaluate("""()=>!!document.createElement('video').canPlayType('video/mp4; codecs="avc1.64001f"')""")
                if supported:
                    video.wait_for()
                    assert video.locator('track').get_attribute('srclang')=='ja'
                    video.evaluate("(v)=>new Promise((resolve,reject)=>{if(v.readyState>=1){resolve();return}v.addEventListener('loadedmetadata',resolve,{once:true});v.addEventListener('error',()=>reject(Error('video decode error')),{once:true});setTimeout(()=>reject(Error('video metadata timeout')),8000)})")
                    assert abs(video.evaluate('(v)=>v.duration')-{'first-shopping':34,'glossary':29,'teacher-demo':34}[ident])<0.2
                    card.locator('.tutorial-close').click()
                    assert card.locator('video').count()==0
                else:
                    card.locator('.tutorial-error').wait_for()
                    assert card.locator('details').evaluate('(e)=>e.open')
                assert card.locator('.tutorial-play').is_visible()
            # An unavailable manifest must not enable any player. Text stays usable.
            context.route('**/tutorial-media.json',lambda r:r.abort())
            page.reload()
            page.locator('.tutorial-card').first.wait_for()
            assert page.locator('.tutorial-play').count()==0
            page.locator('[data-tutorial="first-shopping"] summary').click()
            assert 'おつりトレーに10C' in page.locator('[data-tutorial="first-shopping"]').inner_text()
            assert not errors, errors
            context.close();browser.close()
    finally:
        server.shutdown();server.server_close();worker.join(timeout=5)
    print('Preview-only UI, video metadata/decoder support, no autoplay and transcript fallback checked')
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
