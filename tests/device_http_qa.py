"""HTTP device-emulation smoke test: all 44 starts, real localStorage, layout and images.
This is not a physical iOS/Android or OS-level PWA installation test.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import shutil
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'qa-device'
OUT.mkdir(exist_ok=True)
KEY = 'manabitane.s09.economy-city.v1'
GRADES = ['p1','p2','p3','p4','p5','p6','j1','j2','j3','high','free']
MODES = {'lesson':(None,'lesson'),'market':('shopping','mission'),
         'shop':('store','shop'),'bank':('bank','mode'),
         'mayor':('mayor','scenario'),'logistics':('logistics','scenario'),
         'cycle':('cycle','scenario'),'story':('story','caseId'),'trade':('trade','course')}
PROFILES = {'desktop':('chromium','Desktop Chrome'),
            'android':('chromium','Pixel 7'),
            'iphone':('webkit','iPhone 13')}

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def check_layout(page, label):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), label

def check_profile(pw, url, name):
    engine, device = PROFILES[name]
    options = dict(pw.devices[device])
    options.pop('default_browser_type', None)
    launcher = getattr(pw, engine)
    launch_options = {'headless': True}
    if engine == 'chromium' and os.environ.get('CHROMIUM_PATH'):
        launch_options['executable_path'] = os.environ['CHROMIUM_PATH']
    browser = launcher.launch(**launch_options)
    try:
        ctx = browser.new_context(**options)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        def activate(locator):
            if options.get('has_touch'):
                locator.tap()
            else:
                locator.click()
        page.goto(url, wait_until='domcontentloaded')
        page.locator('.learning-path').wait_for()
        page.wait_for_function('document.querySelector(".town-art").complete && document.querySelector(".town-art").naturalWidth>0')
        check_layout(page, (name,'home'))
        page.screenshot(path=str(OUT / (name+'-home.png')))
        count = 0
        for grade in GRADES:
            activate(page.locator(f'[data-action=grade][data-id={grade}]'))
            assert page.locator('[data-path-step]').count() == 4
            assert page.locator('.path-recommended').count() == 1
            check_layout(page, (name,grade))
            assert page.locator('[data-path-cta]').evaluate_all(
                '(els)=>els.every(e=>e.getBoundingClientRect().height>=48 && e.getBoundingClientRect().width>=48)'), (name,grade,'touch size')
            if grade in ['p1','p2']:
                assert page.locator('[data-path-cta]').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=56)'), (name,grade,'low grade CTA')
            for step in range(1,5):
                cta = page.locator(f'[data-path-step="{step}"] [data-path-cta]')
                action = cta.get_attribute('data-action')
                expected = cta.get_attribute('data-id')
                kind = action.split('-')[0] if action != 'resume' else 'lesson'
                key, field = MODES[kind]
                activate(cta)
                page.locator('main h1').wait_for()
                state = page.evaluate('k=>JSON.parse(localStorage.getItem(k))', KEY)
                draft = state[key]['draft'] if key else state['draft']['input']
                assert draft[field] == expected, (name,grade,step,action,expected)
                assert page.locator('.learning-path').count() == 0
                check_layout(page, (name,grade,step))
                count += 1
                activate(page.locator('header [data-action=home]'))
                page.locator('.learning-path').wait_for()
        assert count == 44
        # RC17: read-only resume of all nine drafts populated by the 44 curriculum starts.
        assert page.locator('.resume-card').count() == 9
        assert page.locator('.learning-hub-card').count() == 6
        assert page.locator('.learning-hub-card a,.learning-hub-card button').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=56)')
        assert page.locator('.home-quick-nav button').count() == 3
        before_resume = page.evaluate('k=>localStorage.getItem(k)', KEY)
        for kind in ['family','market','shop','bank','mayor','logistics','cycle','story','trade']:
            activate(page.locator(f'[data-resume-kind="{kind}"]'))
            assert page.locator('.resume-hub').count() == 0
            assert page.evaluate('k=>localStorage.getItem(k)', KEY) == before_resume
            check_layout(page, (name,'resume',kind))
            activate(page.locator('header [data-action=home]'))
            page.locator('.learning-path').wait_for()
        for action,target in [('grade-jump','grade-select'),('town-jump','town-heading'),('hub-jump','learning-hub')]:
            nav = page.locator(f'.home-quick-nav [data-action="{action}"]')
            nav.focus()
            nav.press('Enter')
            assert page.evaluate('document.activeElement.id') == target
        assert page.evaluate('k=>localStorage.getItem(k)', KEY) == before_resume
        check_layout(page, (name,'home-hub'))
        page.locator('#learning-hub').screenshot(path=str(OUT / (name+'-home-hub.png')))
        print(f'PASS: {name} all nine resumes, six hub destinations, keyboard quick navigation and unchanged storage.')
        # Dedicated worksheet context: entry must be read-only, explicit starts use existing engines.
        paper_ctx = browser.new_context(**options)
        try:
            paper = paper_ctx.new_page()
            paper.set_default_timeout(12000)
            paper.on('pageerror', lambda e: errors.append(str(e)))
            targets = [('shopping','mission','first'),(None,'lesson','budget'),('store','shop','stationery'),('bank','mode','interest'),('mayor','scenario','everyday'),('logistics','scenario','route'),('cycle','scenario','normal'),('story','caseId','bread-price'),('trade','course','import'),('story','caseId','empty-shelf')]
            paper.goto(url, wait_until='domcontentloaded')
            paper.locator('.learning-path').wait_for()
            activate(paper.locator('[data-action=worksheet-menu]'))
            assert paper.locator('.worksheet-card').count() == 10
            assert paper.evaluate('k=>localStorage.getItem(k)', KEY) is None
            check_layout(paper, (name,'worksheet-list'))
            for i,(key,field,target) in enumerate(targets,1):
                wid = f'S09-W{i:02d}'
                before = paper.evaluate('k=>localStorage.getItem(k)', KEY)
                paper.goto(url+'index.html?worksheet='+wid, wait_until='domcontentloaded')
                card = paper.locator(f'[data-worksheet-id="{wid}"]')
                card.wait_for()
                assert paper.locator('.worksheet-card').count() == 1
                assert paper.evaluate('k=>localStorage.getItem(k)', KEY) == before
                cta = card.locator('[data-worksheet-cta]')
                assert cta.evaluate('e=>e.getBoundingClientRect().height>=56')
                check_layout(paper, (name,wid))
                if i == 10:
                    paper.once('dialog', lambda d: d.dismiss())
                    activate(cta)
                    assert card.count() == 1
                    assert paper.evaluate('k=>localStorage.getItem(k)', KEY) == before
                    paper.once('dialog', lambda d: d.accept())
                activate(cta)
                paper.locator('.worksheet-guide').wait_for(state='detached')
                state = paper.evaluate('k=>JSON.parse(localStorage.getItem(k))', KEY)
                draft = state[key]['draft'] if key else state['draft']['input']
                assert draft[field] == target, (name,wid,target)
                if i == 1:
                    saved_paper = paper.evaluate('k=>localStorage.getItem(k)', KEY)
                    paper.goto(url+'index.html?worksheet='+wid, wait_until='domcontentloaded')
                    resume = paper.locator('[data-worksheet-cta]')
                    assert resume.get_attribute('data-action') == 'market-resume'
                    activate(resume)
                    assert paper.evaluate('k=>localStorage.getItem(k)', KEY) == saved_paper
            before = paper.evaluate('k=>localStorage.getItem(k)', KEY)
            paper.goto(url+'index.html?worksheet=unknown', wait_until='domcontentloaded')
            paper.locator('.worksheet-guide').wait_for()
            assert paper.locator('.worksheet-card').count() == 10
            assert paper.locator('.worksheet-guide [role=status]').count() == 1
            assert paper.evaluate('k=>localStorage.getItem(k)', KEY) == before
            print(f'PASS: {name} ten worksheet routes, resume, cancellation, invalid ID, touch targets and unchanged records on entry.')
        finally:
            paper_ctx.close()
        # Check a real saved draft across reload, not mocked storage.
        activate(page.locator('[data-action=grade][data-id=p1]'))
        activate(page.locator('[data-path-step="1"] [data-path-cta]'))
        water = page.locator('[data-action=market-adjust][data-id=water][data-by="1"]')
        activate(water)
        support=page.locator('.w01-coin-support')
        assert support.get_attribute('data-budget') == '20'
        assert support.get_attribute('data-spent') == '4'
        assert support.get_attribute('data-remaining') == '16'
        assert support.locator('.w01-five').count() == 4
        assert support.locator('.w01-coin.used').count() == 4
        assert support.locator('.w01-coin:not(.used)').count() == 16
        check_layout(page, (name,'w01-coins'))
        page.screenshot(path=str(OUT / (name+'-w01-coins.png')))
        saved = page.evaluate('k=>localStorage.getItem(k)', KEY)
        assert page.evaluate('k=>JSON.parse(localStorage.getItem(k)).shopping.draft.cart.water', KEY) >= 1
        page.screenshot(path=str(OUT / (name+'-market.png')))
        page.reload(wait_until='domcontentloaded')
        page.locator('.learning-path').wait_for()
        assert page.evaluate('k=>localStorage.getItem(k)', KEY) == saved
        activate(page.locator('[data-action=grade][data-id=p1]'))
        page.locator('[data-path-step="1"]').get_by_text('途中の記録あり', exact=True).wait_for()
        # Reading aids must not re-render forms, change saved data, or introduce overflow.
        toggle = page.locator('[data-action=reading-guide]')
        activate(toggle)
        assert toggle.get_attribute('aria-pressed') == 'true'
        assert page.locator('main p ruby[data-reading-ruby]').count() > 0
        check_layout(page, (name,'ruby-home'))
        activate(page.locator('[data-path-step="1"] [data-path-cta]'))
        assert page.locator('main p ruby[data-reading-ruby]').count() > 0
        check_layout(page, (name,'ruby-market'))
        page.screenshot(path=str(OUT / (name+'-reading.png')))
        activate(page.locator('[data-action=market-pay]'))
        activate(page.locator('[data-action=market-payment]').first)
        assert page.locator('.w01-coin-support').count() == 0
        answer = page.locator('#change-answer')
        answer.fill('3')
        before = page.evaluate('k=>localStorage.getItem(k)', KEY)
        activate(toggle)
        assert answer.input_value() == '3'
        assert page.locator('ruby[data-reading-ruby]').count() == 0
        activate(toggle)
        assert answer.input_value() == '3'
        assert page.evaluate('k=>localStorage.getItem(k)', KEY) == before
        check_layout(page, (name,'ruby-pay'))
        # Separate classroom page must never read or write the learner's storage.
        original = page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())')
        page.goto(url+'teacher.html', wait_until='domcontentloaded')
        page.locator('[data-demo-action=topic]').first.wait_for()
        for topic_id, count_choices in [('market',2),('logistics',4),('mayor',3),('interest',3),('trade',4)]:
            activate(page.locator(f'[data-demo-action=topic][data-id={topic_id}]'))
            assert page.locator('.demo-results').count() == 0
            assert page.locator('[data-demo-action=choice]').count() == count_choices
            for i in range(count_choices):
                activate(page.locator('[data-demo-action=choice]').nth(i))
                assert page.locator('.demo-results').count() == 0
                activate(page.locator('[data-demo-action=reveal]'))
                assert page.locator('.demo-column').count() == 2
                check_layout(page, (name,topic_id,i))
        activate(page.locator('#big'))
        assert page.locator('body').evaluate("el=>el.classList.contains('demo-big')")
        check_layout(page, (name,'projection'))
        page.screenshot(path=str(OUT / (name+'-teacher.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        page.reload(wait_until='domcontentloaded')
        page.locator('[data-demo-action=topic]').first.wait_for()
        assert page.locator('.demo-results').count() == 0
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Glossary: all categories, entries and answer states; no learner-state writes.
        page.goto(url+'glossary.html', wait_until='domcontentloaded')
        page.locator('.word-card').first.wait_for()
        assert page.locator('.word-card').count() == 30
        ids = page.locator('.word-card').evaluate_all('(els)=>els.map(e=>e.dataset.id)')
        for term_id in ids:
            activate(page.locator(f'.word-card[data-id={term_id}]'))
            assert page.locator('.word-detail-card').count() == 1
            assert page.locator('[data-word-action=answer]').count() == 2
            activate(page.locator('[data-word-action=answer][data-id="0"]'))
            assert page.locator('.word-correct,.word-retry').count() == 1
            activate(page.locator('[data-word-action=answer][data-id="1"]'))
            assert page.locator('.word-correct,.word-retry').count() == 1
            check_layout(page, (name,'glossary',term_id))
            activate(page.locator('[data-word-action=close]'))
        activate(page.locator('[data-word-action=category][data-id=bank]'))
        assert page.locator('.word-card').count() == 5
        activate(page.locator('[data-word-action=category][data-id=all]'))
        page.locator('#word-search').fill('ヨサン')
        assert page.locator('.word-card[data-id=budget]').count() == 1
        activate(page.locator('.word-card[data-id=budget]'))
        activate(page.locator('[data-word-action=ruby]'))
        check_layout(page, (name,'glossary-ruby'))
        page.screenshot(path=str(OUT / (name+'-glossary.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        page.goto(url+'teacher.html?topic=trade', wait_until='domcontentloaded')
        page.locator('[data-demo-action=topic][data-id=trade][aria-pressed=true]').wait_for()
        assert page.locator('.demo-results').count() == 0
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Research lab: all cases, incorrect/correct answers, 23 comparisons and unchanged storage.
        page.goto(url+'research.html', wait_until='domcontentloaded')
        page.locator('[data-research-action=topic]').first.wait_for()
        assert page.locator('[data-research-action=topic]').count() == 6
        for case_id, correct, count_conditions in [('prices',[0,1],4),('exchange',[1,1],4),('fuel',[2,0],4),('interest',[0,1],4),('wages',[1,1],4),('tax',[2,1],3)]:
            activate(page.locator(f'[data-research-action=topic][data-id={case_id}]'))
            assert page.locator('.research-table tbody tr').count() == 3
            assert page.locator('.research-locked').count() == 1
            for i, answer_id in enumerate(correct):
                wrong_id = (answer_id + 1) % 2
                activate(page.locator(f'[data-research-action=answer][data-id="{i}-{wrong_id}"]'))
                assert page.locator('.research-retry').count() == 1
                activate(page.locator(f'[data-research-action=answer][data-id="{i}-{answer_id}"]'))
                assert page.locator('.research-correct').count() == i + 1
            assert page.locator('.research-locked').count() == 0
            assert page.locator('[data-research-action=condition]').count() == count_conditions
            for i in range(count_conditions):
                activate(page.locator('[data-research-action=condition]').nth(i))
                assert page.locator('.research-results').count() == 0
                activate(page.locator('[data-research-action=reveal]'))
                assert page.locator('.research-result').count() == 2
                check_layout(page, (name,'research',case_id,i))
        activate(page.locator('[data-research-action=ruby]'))
        check_layout(page, (name,'research-ruby'))
        page.screenshot(path=str(OUT / (name+'-research.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        activate(page.locator('[data-research-action=reset]'))
        assert page.locator('.research-locked').count() == 1
        page.goto(url+'research.html?case=exchange', wait_until='domcontentloaded')
        page.locator('[data-research-action=topic][data-id=exchange][aria-pressed=true]').wait_for()
        assert page.locator('.research-locked').count() == 1
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Grade review: 44 prompts, wrong/correct, hint/explain and temporary summary.
        page.goto(url+'review.html?grade=p1', wait_until='domcontentloaded')
        page.locator('[data-review-action=grade][data-id=p1][aria-pressed=true]').wait_for()
        catalog = page.evaluate("async()=> (await import('./review-model.mjs')).REVIEW_COURSES.map(c=>({grade:c.grade,answers:c.questions.map(q=>q.correct)}))")
        assert len(catalog) == 11
        total = 0
        for course in catalog:
            grade = course['grade']
            activate(page.locator(f'[data-review-action=grade][data-id={grade}]'))
            for i, correct in enumerate(course['answers']):
                assert page.locator('.review-panel').get_attribute('data-question-id') == f'{grade}-{i+1}'
                assert page.locator('[data-review-action=answer]').count() == 3
                assert page.locator('[data-review-action=next]').count() == 0
                activate(page.locator(f'[data-review-action=answer][data-id="{(correct+1)%3}"]'))
                assert page.locator('.review-hint').count() == 1
                assert page.locator('.review-retry').count() == 1
                activate(page.locator(f'[data-review-action=answer][data-id="{correct}"]'))
                assert page.locator('.review-feedback').count() == 1
                assert page.locator('.review-right').count() == 1
                check_layout(page, (name,grade,'review',i))
                activate(page.locator('[data-review-action=next]'))
                total += 1
            assert page.locator('.review-summary-card').count() == 4
        assert total == 44
        activate(page.locator('[data-review-action=grade][data-id=p1]'))
        activate(page.locator('#review-ruby'))
        activate(page.locator('[data-review-action=hint]'))
        assert page.locator('.review-hint').count() == 1
        activate(page.locator('[data-review-action=explain]'))
        assert page.locator('.review-feedback').count() == 1
        check_layout(page, (name,'review-ruby'))
        page.screenshot(path=str(OUT / (name+'-review.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        page.locator('.review-feedback a').click()
        page.locator('#selected-word-title').wait_for()
        assert page.locator('.word-detail-card').count() == 1
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        page.goto(url+'review.html?grade=j2', wait_until='domcontentloaded')
        page.locator('[data-review-action=grade][data-id=j2][aria-pressed=true]').wait_for()
        assert page.locator('.review-panel').get_attribute('data-question-id') == 'j2-1'
        assert page.locator('.review-feedback').count() == 0
        # Dedicated money illustrations, every interactive example, related term navigation.
        page.goto(url+'glossary.html?term=budget', wait_until='domcontentloaded')
        page.locator('.word-figure img').wait_for()
        total_visuals = 0
        for term_id, count_choices in [('budget',3),('income',3),('spending',3),('change',3),('saving',4)]:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            page.locator('.word-figure img').wait_for()
            page.locator('.word-figure img').evaluate("el=>el.scrollIntoView()")
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=506&&i.src.includes('/assets/glossary/');}")
            assert page.locator('[data-word-action=visual]').count() == count_choices
            assert page.locator('[data-word-action=related]').count() == 3
            for i in range(count_choices):
                activate(page.locator('[data-word-action=visual]').nth(i))
                assert page.locator('.word-formula').count() == 1
                assert page.locator('.word-metric').count() >= 1
                check_layout(page, (name,'money-visual',term_id,i))
                total_visuals += 1
        assert total_visuals == 16
        page.goto(url+'glossary.html?term=budget', wait_until='domcontentloaded')
        page.locator('[data-word-action=related][data-id=income]').wait_for()
        activate(page.locator('[data-word-action=related][data-id=income]'))
        assert page.locator('#selected-word-title').inner_text() == '収入'
        activate(page.locator('[data-word-action=visual][data-id="30"]'))
        assert page.locator('.word-formula').inner_text() == '40 ＋ 30 ＝ 70 C'
        page.screenshot(path=str(OUT / (name+'-money-visual.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Shop visual series, every condition and mixed units / loss.
        shop_visuals = 0
        for term_id in ['purchase','sales','cost','profit','stock']:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=503&&i.src.includes('/assets/glossary/');}")
            assert page.locator('[data-word-action=visual]').count() == 4
            for i in range(4):
                activate(page.locator('[data-word-action=visual]').nth(i))
                assert page.locator('.word-formula').count() == 1
                assert page.locator('.word-metric').count() >= 2
                check_layout(page, (name,'shop-visual',term_id,i))
                shop_visuals += 1
        assert shop_visuals == 20
        page.goto(url+'glossary.html?term=profit', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=visual][data-id="3"]'))
        assert page.locator('.word-loss').count() == 1
        assert '-4 C' in page.locator('.word-loss').inner_text()
        page.screenshot(path=str(OUT / (name+'-shop-visual.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Bank visual series: all presets, schedules, no learner storage changes.
        bank_visuals = 0
        for term_id in ['deposit','interest','simple','compound','repayment']:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=503&&i.src.includes('/assets/glossary/');}")
            assert page.locator('[data-word-action=visual]').count() == 4
            for i in range(4):
                activate(page.locator('[data-word-action=visual]').nth(i))
                assert page.locator('.word-formula').count() == 1
                assert page.locator('.word-metric').count() >= 3
                if term_id in ['simple','compound','repayment']:
                    assert page.locator('.word-year-table tbody tr').count() >= 2
                check_layout(page, (name,'bank-visual',term_id,i))
                bank_visuals += 1
        assert bank_visuals == 20
        page.goto(url+'glossary.html?term=compound', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=visual][data-id="5"]'))
        assert page.locator('.word-formula').inner_text() == '127.61 − 125 ＝ 2.61 C（残高の差）'
        assert page.locator('.word-year-table tbody tr').count() == 6
        page.screenshot(path=str(OUT / (name+'-bank-visual.png')))
        page.goto(url+'glossary.html?term=repayment', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=visual][data-id="5"]'))
        assert page.locator('.word-formula').inner_text() == '100 ＋ 12.5 ＝ 112.5 C（総支払額）'
        assert page.locator('.word-year-table tbody tr').count() == 4
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Municipal glossary: 18 options, dedicated images, budget/service tables.
        city_visuals = 0
        for term_id, count_choices in [('tax',3),('public',4),('revenue',3),('allocation',4),('carry',4)]:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=503&&i.src.includes('/assets/glossary/');}")
            assert page.locator('[data-word-action=visual]').count() == count_choices
            for i in range(count_choices):
                activate(page.locator('[data-word-action=visual]').nth(i))
                assert page.locator('.word-formula').count() == 1
                assert page.locator('.word-metric').count() >= 3
                if term_id in ['public','allocation']:
                    assert page.locator('.word-year-table tbody tr').count() == 5
                if term_id == 'carry':
                    assert page.locator('.word-year-table tbody tr').count() == 2
                check_layout(page, (name,'city-visual',term_id,i))
                city_visuals += 1
        assert city_visuals == 18
        page.goto(url+'glossary.html?term=carry', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=visual][data-id="24"]'))
        assert page.locator('.word-formula').inner_text() == '36 − 24 ＝ 12 C（翌年への残額）'
        assert page.locator('.word-year-table tbody tr').nth(1).locator('td').last.inner_text() == '30'
        page.screenshot(path=str(OUT / (name+'-city-visual.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        # Supply-chain glossary: 20 model-backed conditions, exact visible diagram values, no record changes.
        supply_visuals = 0
        for term_id in ['production','logistics','supply','demand','prices']:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            page.locator('.word-diagram').wait_for()
            assert page.locator('[data-word-action=visual]').count() == 4
            for i in range(4):
                activate(page.locator('[data-word-action=visual]').nth(i))
                assert page.locator('.word-formula').count() == 1
                assert page.locator('.word-metric').count() >= 4
                rows = page.locator('.word-bar-row')
                assert rows.count() >= 4
                assert rows.evaluate_all('(els)=>els.every(e=>{const n=Number(e.dataset.amount),w=parseFloat(e.querySelector(".word-bar-fill").style.width),max=document.querySelector("#selected-word-title").innerText==="物価"?12:24;return Number.isInteger(n)&&n>=0&&n<=max&&Math.abs(w-n/max*100)<0.001&&e.querySelector("strong").textContent.startsWith(n+" ");})')
                assert page.locator('[data-word-action=visual]').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=48)')
                check_layout(page, (name,'supply-visual',term_id,i))
                supply_visuals += 1
        assert supply_visuals == 20
        page.goto(url+'glossary.html?term=logistics', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=visual][data-id="1"]'))
        assert page.locator('.word-formula').inner_text() == '16 − 8 ＝ 8 袋（工場に残る分）'
        assert page.locator('.word-bar-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))') == [16,16,16,8,8]
        page.screenshot(path=str(OUT / (name+'-supply-visual.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        page.locator('a[href="index.html?worksheet=S09-W06"]').click()
        page.locator('[data-worksheet-id="S09-W06"]').wait_for()
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        print(f'PASS: {name} supply glossary: 5 terms, 20 conditions, exact bars, worksheet link and unchanged storage.')
        # Final world-economy series: exact yen values, signed outcomes and all 30 term examples.
        world_visuals = 0
        for term_id in ['import','export','exchange','weak-yen','trade-balance']:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            page.locator('.word-diagram').wait_for()
            assert page.locator('[data-word-action=visual]').count() == 4
            for i in range(4):
                activate(page.locator('[data-word-action=visual]').nth(i))
                assert page.locator('.word-formula').count() == 1
                assert page.locator('.word-metric').count() >= 3
                rows = page.locator('.word-bar-row')
                assert rows.count() >= 2
                assert rows.evaluate_all('(els)=>els.every(e=>{const n=Number(e.dataset.amount),max=Number(e.dataset.scale),w=parseFloat(e.querySelector(".word-bar-fill").style.width);return Number.isInteger(n)&&max>0&&n>=0&&n<=max&&Math.abs(w-n/max*100)<0.001;})')
                if term_id == 'weak-yen':
                    assert page.locator('.word-year-table tbody tr').count() == 2
                assert page.locator('[data-word-action=visual]').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=48)')
                check_layout(page, (name,'world-visual',term_id,i))
                world_visuals += 1
        assert world_visuals == 20
        page.goto(url+'glossary.html?term=export', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=visual][data-id="100"]'))
        assert page.locator('.word-loss').count() == 1
        assert '-250 円' in page.locator('.word-loss').inner_text()
        page.goto(url+'glossary.html?term=trade-balance', wait_until='domcontentloaded')
        for quantity,label in [(3,'輸出超過'),(6,'同額'),(8,'輸入超過'),(10,'輸入超過')]:
            activate(page.locator(f'[data-word-action=visual][data-id="{quantity}"]'))
            assert label in page.locator('.word-balance').inner_text()
        assert page.locator('.word-bar-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))') == [7200,12000]
        assert '-4,800 円' in page.locator('.word-balance').inner_text()
        page.screenshot(path=str(OUT / (name+'-world-visual.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        page.locator('a[href="index.html?worksheet=S09-W09"]').click()
        page.locator('[data-worksheet-id="S09-W09"]').wait_for()
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        print(f'PASS: {name} world glossary: 5 terms, 20 conditions, signed differences, exact bars, worksheet link and unchanged storage.')
        # Cross-topic map: 4 topics, 11 conditions, exact causal nodes and no record writes.
        page.goto(url, wait_until='domcontentloaded')
        page.locator('.learning-path').wait_for()
        page.locator('a[href="economy-map.html"]').click()
        page.locator('#map-topics .map-topic').first.wait_for()
        assert page.locator('#map-topics .map-topic').count() == 4
        map_conditions = 0
        for topic, choices in [('fuel',['normal','fuel']),('delivery',['normal','route']),('exchange',['100','120','150','180']),('tax',['5','10','15'])]:
            activate(page.locator(f'[data-map-action=topic][data-id="{topic}"]'))
            for choice in choices:
                activate(page.locator(f'[data-map-action=choice][data-id="{choice}"]'))
                assert page.locator('.map-result').count() == 0
                assert page.locator('[data-map-action=reveal]').is_disabled()
                activate(page.locator('[data-map-action=predict][data-id="same"]'))
                activate(page.locator('[data-map-action=reveal]'))
                page.locator('.map-result').wait_for()
                assert page.locator('.map-node').count() >= 4
                assert page.locator('.map-node').evaluate_all('(els)=>els.every(e=>Number(e.dataset.after)-Number(e.dataset.before)===Number(e.dataset.delta))')
                assert page.locator('[data-map-action=choice],[data-map-action=predict]').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=48)')
                check_layout(page, (name,'economy-map',topic,choice))
                map_conditions += 1
        assert map_conditions == 11
        page.goto(url+'economy-map.html?case=fuel', wait_until='domcontentloaded')
        activate(page.locator('[data-map-action=predict][data-id="down"]'))
        activate(page.locator('[data-map-action=reveal]'))
        assert '予想と同じ結果' in page.locator('.map-feedback').inner_text()
        assert page.locator('[data-node=wallet]').get_attribute('data-after') == '20'
        assert page.locator('[data-node=gross]').get_attribute('data-after') == '28'
        page.screenshot(path=str(OUT / (name+'-economy-map.png')))
        activate(page.locator('[data-map-action=ruby]'))
        assert page.locator('.map-result').count() == 1
        activate(page.locator('[data-map-action=ruby]'))
        page.locator('[data-node=price] a').click()
        page.locator('#selected-word-title').wait_for()
        assert page.locator('#selected-word-title').inner_text() == '物価'
        page.locator('a[href="economy-map.html?case=fuel"]').click()
        page.locator('#map-topics').wait_for()
        assert page.locator('.map-result').count() == 0
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        print(f'PASS: {name} economy map: 4 themes, 11 conditions, prediction, reset, term links and unchanged storage.')
        # RC16: every plan condition, signed values and no save writes.
        page.goto(url, wait_until='domcontentloaded')
        page.locator('.learning-path').wait_for()
        page.locator('a[href^="mission.html?grade="]').click()
        page.locator('#mission-topics .mission-topic').first.wait_for()
        assert page.locator('.mission-topic').count() == 4
        combinations = 0
        for case, environments, plans in [('family',['first'],['needed','sticker','cookie','both']),('store',['stationery'],[f'{q}-{p}' for q in [4,7,10] for p in [5,6,8]]),('city',['5','10','15'],['wide','school','roads']),('cycle',['normal','harvest','transport'],['normal','stock','price'])]:
            activate(page.locator(f'[data-mission-action=topic][data-id="{case}"]'))
            for env in environments:
                activate(page.locator(f'[data-mission-action=env][data-id="{env}"]'))
                for plan in plans:
                    activate(page.locator(f'[data-mission-action=plan-b][data-id="{plan}"]'))
                    assert page.locator('.mission-result').count() == 0
                    activate(page.locator('[data-mission-action=compare]'))
                    page.locator('.mission-comparison').wait_for()
                    assert page.locator('.mission-comparison tr[data-metric]').evaluate_all('(els)=>els.every(e=>Number(e.dataset.b)-Number(e.dataset.a)===Number(e.dataset.delta))')
                    assert page.locator('[data-mission-action=plan-a],[data-mission-action=plan-b]').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=56)')
                    check_layout(page, (name,'mission',case,env,plan))
                    combinations += 1
        assert combinations == 31
        page.goto(url+'mission.html?grade=p1', wait_until='domcontentloaded')
        assert page.locator('[data-mission-action=topic][data-id=family]').get_attribute('aria-pressed') == 'true'
        activate(page.locator('[data-mission-action=plan-b][data-id=both]'))
        activate(page.locator('[data-mission-action=compare]'))
        assert page.locator('[data-plan=B]').get_attribute('data-valid') == 'false'
        assert page.locator('[data-metric=remaining]').get_attribute('data-b') == '-2'
        activate(page.locator('[data-mission-action=priority][data-id=reserve]'))
        page.locator('.mission-reflection').wait_for()
        activate(page.locator('[data-mission-action=ruby]'))
        assert page.locator('.mission-reflection').count() == 1
        activate(page.locator('[data-mission-action=ruby]'))
        page.screenshot(path=str(OUT / (name+'-mission-family.png')))
        activate(page.locator('[data-mission-action=reset]'))
        assert page.locator('.mission-result').count() == 0
        page.goto(url+'mission.html?grade=high', wait_until='domcontentloaded')
        assert page.locator('[data-mission-action=topic][data-id=cycle]').get_attribute('aria-pressed') == 'true'
        activate(page.locator('[data-mission-action=compare]'))
        assert page.locator('[data-metric=cash]').get_attribute('data-a') == '300'
        assert page.locator('[data-metric=cash]').get_attribute('data-b') == '300'
        page.screenshot(path=str(OUT / (name+'-mission-cycle.png')))
        page.locator('a[href="index.html?worksheet=S09-W07"]').click()
        page.locator('[data-worksheet-id="S09-W07"]').wait_for()
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        print(f'PASS: {name} mission: 4 roles, 31 conditions, compare/reset, reflection, links and unchanged storage.')
        # RC18: all words have across-condition comparisons, with exact signed bars and retained selections.
        count_compare = 0
        for term_id in ['budget','income','spending','change','saving','purchase','sales','cost','profit','stock','deposit','interest','simple','compound','repayment','tax','public','revenue','allocation','carry','production','logistics','supply','demand','prices','import','export','exchange','weak-yen','trade-balance']:
            page.goto(url+'glossary.html?term='+term_id, wait_until='domcontentloaded')
            toggle = page.locator('[data-word-action=compare-toggle]')
            toggle.wait_for()
            assert toggle.get_attribute('aria-expanded') == 'false'
            activate(toggle)
            assert page.locator('.word-comparison').is_visible()
            rows = page.locator('.word-comparison-row')
            assert rows.count() == page.locator('[data-word-action=visual]').count()
            assert rows.evaluate_all('(els)=>els.every(e=>{const p=e.parentElement,v=Number(e.dataset.amount),min=Number(p.dataset.min),max=Number(p.dataset.max),z=Number(p.dataset.zero),b=e.querySelector(".word-comparison-fill"),left=parseFloat(b.style.left),w=parseFloat(b.style.width);return v>=min&&v<=max&&Math.abs(left-Math.min(z,(v-min)/(max-min)*100))<0.001&&Math.abs(w-Math.abs(v/(max-min)*100))<0.001;})')
            assert page.locator('.word-comparison-row[data-selected=true]').count() == 1
            check_layout(page, (name,'all-comparison',term_id))
            count_compare += rows.count()
            if term_id in ['production','logistics','supply','demand','prices','import','export','exchange','weak-yen','trade-balance']:
                assert page.locator('.word-scenes').count() == 1
                page.locator('.word-scene').first.scroll_into_view_if_needed()
                page.wait_for_function("()=>[...document.querySelectorAll('.word-scene img')].every(i=>i.complete&&i.naturalWidth>0)")
        assert count_compare == 114
        page.goto(url+'glossary.html?term=profit', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=compare-toggle]'))
        assert page.locator('.word-comparison-row .negative').count() == 1
        activate(page.locator('[data-word-action=visual][data-id="3"]'))
        assert page.locator('.word-comparison-row[data-selected=true]').get_attribute('data-amount') == '-4'
        activate(page.locator('[data-word-action=compare-metric][data-id="0"]'))
        assert page.locator('.word-comparison-row[data-selected=true]').get_attribute('data-amount') == '30'
        assert page.locator('[data-word-action=visual][data-id="3"]').get_attribute('aria-pressed') == 'true'
        page.screenshot(path=str(OUT / (name+'-glossary-compare.png')))
        activate(page.locator('[data-word-action=compare-toggle]'))
        assert not page.locator('.word-comparison').is_visible()
        page.goto(url+'glossary.html?term=trade-balance', wait_until='domcontentloaded')
        activate(page.locator('[data-word-action=compare-toggle]'))
        assert page.locator('.word-comparison-row').evaluate_all('(els)=>els.map(e=>Number(e.dataset.amount))') == [3600,0,-2400,-4800]
        assert page.locator('.word-comparison-row .negative').count() == 2
        page.screenshot(path=str(OUT / (name+'-glossary-trade-compare.png')))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        print(f'PASS: {name} comparison: all 30 words, 114 conditions, ten scene panels, signed scales and unchanged storage.')
        # RC19: each category has an illustration header; only reviewed groups get dedicated assets.
        page.goto(url+'glossary.html', wait_until='domcontentloaded')
        assert not page.locator('#word-category-overview').is_visible()
        for category in ['money','shop','bank','city','supply','world']:
            activate(page.locator(f'[data-word-action=category][data-id="{category}"]'))
            overview = page.locator('#word-category-overview')
            assert overview.is_visible()
            assert overview.get_attribute('data-category') == category
            overview.scroll_into_view_if_needed()
            page.wait_for_function("()=>{const i=document.querySelector('#word-category-overview img');return i&&i.complete&&i.naturalWidth>0}")
            check_layout(page,(name,'category-overview',category))
        activate(page.locator('[data-word-action=category][data-id=all]'))
        assert not page.locator('#word-category-overview').is_visible()
        extra = page.evaluate("async()=>Object.keys((await import('./glossary-extra-art.mjs')).ADDITIONAL_ART.terms)")
        for term in extra:
            page.goto(url+'glossary.html?term='+term,wait_until='domcontentloaded')
            page.locator('.word-figure img').wait_for()
            page.wait_for_function("()=>{const i=document.querySelector('.word-figure img');return i&&i.complete&&i.naturalWidth>=480&&i.src.includes('/assets/glossary/')}")
            check_layout(page,(name,'registered-art',term))
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())') == original
        print(f'PASS: {name} category overview, {len(extra)} additionally registered term images, unchanged storage.')
        # RC25: differences, ruby and high contrast retain selected conditions and remain read-only.
        page.goto(url+'teacher.html?topic=market',wait_until='domcontentloaded')
        activate(page.locator('[data-demo-action=choice][data-id=high]'))
        assert page.locator('.demo-difference').count()==0
        assert page.locator('[data-demo-action=reveal]').get_attribute('aria-expanded')=='false'
        activate(page.locator('[data-demo-action=reveal]'))
        assert page.locator('[data-demo-action=reveal]').get_attribute('aria-expanded')=='true'
        assert page.locator('.demo-difference tbody tr').evaluate_all('(els)=>els.map(e=>Number(e.dataset.delta))')==[6,-6]
        activate(page.locator('#demo-ruby'))
        assert page.locator('#demo-ruby').get_attribute('aria-pressed')=='true'
        assert page.locator('#demo ruby[data-reading-ruby]').count()>0
        activate(page.locator('#demo-contrast'))
        assert page.locator('body').evaluate("e=>e.classList.contains('demo-contrast')")
        assert page.locator('[data-demo-action=choice][data-id=high]').get_attribute('aria-pressed')=='true'
        assert page.locator('.demo-difference tbody tr').evaluate_all('(els)=>els.map(e=>Number(e.dataset.delta))')==[6,-6]
        check_layout(page,(name,'teacher-accessibility'))
        page.screenshot(path=str(OUT/(name+'-teacher-accessible.png')))
        activate(page.locator('#demo-ruby'))
        activate(page.locator('#demo-contrast'))
        activate(page.locator('[data-demo-action=reveal]'))
        assert page.locator('.demo-difference').count()==0
        assert page.locator('.demo-next').count()==0
        activate(page.locator('[data-demo-action=topic][data-id=trade]'))
        activate(page.locator('[data-demo-action=reveal]'))
        assert page.locator('.demo-difference tbody tr').evaluate_all('(els)=>els.map(e=>Number(e.dataset.delta))')==[1200,1800]
        page.locator('.demo-next a[href="glossary.html?term=exchange"]').click()
        page.locator('#selected-word-title').wait_for()
        assert page.locator('#selected-word-title').inner_text()=='為替'
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())')==original
        print(f'PASS: {name} teacher differences, ruby, contrast, reveal and related learning link; no save writes.')
        # RC26: actual parent/teacher entry, 9 activity plans, exact minutes, images and no record changes.
        page.goto(url,wait_until='domcontentloaded')
        activate(page.locator('header [data-action=adult]'))
        page.locator('a[href="guide.html?audience=family"]').click()
        page.locator('[data-guide-plan]').first.wait_for()
        assert page.locator('[data-guide-plan]').count()==4
        for audience,ids in [('family',['home-first','home-shop','home-rice','home-world']),('teacher',['class-buying','class-logistics','class-civic','class-interest','class-trade'])]:
            page.locator(f'#guide-audiences a[href="guide.html?audience={audience}"]').click()
            page.locator('[data-guide-plan]').first.wait_for()
            assert page.locator('[data-guide-plan]').count()==len(ids)
            for plan in ids:
                page.locator(f'[data-guide-plan="{plan}"] a').click()
                detail=page.locator(f'#guide-detail[data-plan="{plan}"]')
                detail.wait_for()
                assert sum(map(int,detail.locator('[data-minutes]').evaluate_all('(els)=>els.map(e=>e.dataset.minutes)'))) in ([10,15] if audience=='family' else [45])
                assert detail.locator('.guide-links a').count()==3
                assert detail.locator('.guide-links a').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=48)')
                check_layout(page,(name,'adult-guide',plan))
                assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())')==original
        page.screenshot(path=str(OUT/(name+'-adult-guide.png')))
        page.locator('#guide-detail a[href="teacher.html?topic=trade"]').click()
        page.locator('[data-demo-action=topic][data-id=trade][aria-pressed=true]').wait_for()
        page.locator('a[href="guide.html?audience=teacher"]').click()
        page.locator('[data-guide-plan=class-buying]').wait_for()
        page.goto(url+'guide.html?audience=teacher&plan=unknown',wait_until='domcontentloaded')
        page.locator('#guide-plans [role=status]').wait_for()
        assert not page.locator('#guide-detail').is_visible()
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())')==original
        print(f'PASS: {name} nine home/classroom guides, activity durations, links, layout and unchanged storage.')
        # RC27: transcript cards are real, read-only, and never advertise unregistered videos.
        page.goto(url+'guide.html?audience=family',wait_until='domcontentloaded')
        page.locator('[data-tutorial=first-shopping]').wait_for()
        assert page.locator('.tutorial-card').count()==3
        for id,steps in [('first-shopping',6),('glossary',5),('teacher-demo',6)]:
            card=page.locator(f'[data-tutorial="{id}"]')
            activate(card.locator('summary'))
            assert card.locator('li').count()==steps
            assert card.locator('li').first.is_visible()
            assert card.locator('.guide-link').evaluate('(e)=>e.getBoundingClientRect().height>=48')
            check_layout(page,(name,'tutorial',id))
        assert page.locator('#guide-tutorials video').count()==0
        assert page.locator('.tutorial-play').count()==3
        assert page.evaluate('()=>JSON.stringify(Object.entries(localStorage).sort())')==original
        print(f'PASS: {name} three registered tutorial buttons, no eager video element, 17 transcript steps and unchanged records.')
        assert not errors, errors
        print(f'PASS: {name} city glossary: 5 illustrations, 18 interactive values, service and carryover tables and unchanged storage.')
        print(f'PASS: {name} bank glossary: 5 illustrations, 20 interactive values, interest schedules, loan breakdown and unchanged storage.')
        print(f'PASS: {name} shop glossary: 5 illustrations, 20 interactive values, units, negative profit and unchanged storage.')
        print(f'PASS: {name} money glossary: 5 original images, 16 interactive values, related navigation and unchanged learner storage.')
        print(f'PASS: {name} grade review: 11 courses, 44 questions, 88 wrong/correct interactions, summary, hints, explanation, glossary link, no learner storage changes.')
        print(f'PASS: {name} research lab: 6 cases, 12 questions (correct/incorrect), 23 comparisons, reset, ruby, deep link, unchanged storage.')
        print(f'PASS: {name} glossary: 30 terms, 60 answer interactions, category/kana search, ruby, demo deep link and unchanged storage.')
        print(f'PASS: {name} teacher demo: 5 topics, 16 conditions, reveal/reset, projection layout and unchanged learner storage.')
        print(f'PASS: {name} reading aids: authored text rubies, toggle preserves numeric input and storage, no horizontal overflow.')
        print(f'PASS: {name} ({engine}, {device} emulation): 44/44 starts, real persisted draft after reload, CTA >=48px (p1/p2 >=56px), no horizontal overflow or JS errors.')
    finally:
        browser.close()

def main():
    selected = sys.argv[1:] or list(PROFILES)
    if any(name not in PROFILES for name in selected):
        raise ValueError('Choose desktop, android or iphone.')
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        web = Path(temp)
        shutil.copytree(ROOT, web/'kodomo-keizai-city', ignore=shutil.ignore_patterns('.git','qa-device','preview.html','__pycache__'))
        server = ThreadingHTTPServer(('127.0.0.1',0), partial(QuietHandler, directory=web))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/kodomo-keizai-city/'
            for name in selected:
                check_profile(pw,url,name)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

if __name__ == '__main__':
    main()
