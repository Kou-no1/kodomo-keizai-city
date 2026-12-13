"""RC49 isolated HTTP browser smoke tests. Only temporary local test storage is used."""
import argparse
import functools
import json
import re
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = "manabitane.s09.economy-city.v1"
PROFILES = {
    "desktop": ("chromium", {"viewport": {"width": 1280, "height": 900}}),
    "android": ("chromium", {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True, "device_scale_factor": 2}),
    "tablet": ("chromium", {"viewport": {"width": 820, "height": 1180}, "has_touch": True, "is_mobile": True, "device_scale_factor": 2}),
    "webkit": ("webkit", {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True, "device_scale_factor": 2}),
}

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

def run(profile, site=ROOT):
    assert (site/'index.html').is_file() and (site/'sw.js').is_file(), site
    engine, options = PROFILES[profile]
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/"
    output = ROOT / "qa-device" / profile
    output.mkdir(parents=True, exist_ok=True)
    completed, errors = [], []
    server_stopped = False
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(**options, reduced_motion="reduce", locale="ja-JP")
        # Event-only diagnostic ring buffer; no learner information beyond synthetic test IDs.
        context.add_init_script("""(() => {
            window.qaGestureTrace=[];
            for(const type of ['pointerdown','pointerup','pointercancel','touchstart','touchend','touchcancel','click']){
                for(const capture of [true,false]){
                    window.addEventListener(type,e=>{
                        const el=e.target?.closest?.('[data-action],[data-touch-grip]');
                        const log=window.qaGestureTrace;
                        log.push({type,phase:capture?'capture':'bubble',at:Math.round(performance.now()),
                            action:el?.dataset.action||null,id:el?.dataset.id||null,
                            by:el?.dataset.by||null,trusted:e.isTrusted,prevented:e.defaultPrevented,
                            pointer:e.pointerType||null,screen:document.body?.dataset.screen||null});
                        if(log.length>100)log.shift();
                    },capture);
                }
            }
        })();""")
        page = context.new_page()
        page.set_default_timeout(10000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        def loc(selector):
            return page.locator(selector).first
        def press(selector):
            target = loc(selector)
            target.wait_for(state="visible")
            target.scroll_into_view_if_needed()
            if options.get("has_touch"): target.tap()
            else: target.click()
        def state():
            return page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", KEY)
        def equal(actual, expected, label):
            assert actual == expected, f"{label}: {actual!r} != {expected!r}"
        def expect_owned_gesture(path, expected, label):
            # A grip/coin touch deliberately defers its canonical click until pointerup
            # completes. Check the actual committed save, not the return time of tap().
            # No retry tap is allowed; a missed event or extra action still fails.
            try:
                page.wait_for_function("""({key,path,expected})=>{
                    let v=JSON.parse(localStorage.getItem(key));
                    for(const k of path)v=v?.[k];
                    return v===expected;
                }""",arg={"key":KEY,"path":path,"expected":expected},timeout=5000)
            except Exception:
                print("OWNED_GESTURE_FAILURE",json.dumps({"label":label,"expected":expected,
                    "state":state(),"events":page.evaluate("window.qaGestureTrace || []")},ensure_ascii=False),flush=True)
                raise
            # Observe beyond the old mobile compatibility-click window: do not accept
            # a transient correct value followed by a duplicate operation.
            page.wait_for_timeout(400)
            v=state()
            for k in path:v=v[k]
            equal(v,expected,label+" stable once")
        def check_screen(screen, required):
            page.wait_for_function("(screen) => document.body.dataset.screen === screen", arg=screen)
            loc(required).wait_for(state="visible")
        def screen(label):
            width = page.evaluate("({ actual: document.documentElement.scrollWidth, visible: window.innerWidth })")
            assert width["actual"] <= width["visible"] + 2, f"{label}: horizontal page overflow {width}"
            assert not errors, f"{label}: JS page errors {errors}"
            page.screenshot(path=str(output / (label + ".png")), full_page=False)
            completed.append(label)
        def enter(menu, starter, ident, required, view=None):
            press('header [data-action="home"]')
            press('[data-town-mode="list"]')
            press(f'#main [data-action="{menu}"]:visible')
            press(f'#main [data-action="{starter}"][data-id="{ident}"]:visible')
            check_screen(view or menu.removesuffix("-menu"), required)
        def click_action(action, extra=""):
            press(f'#main [data-action="{action}"]{extra}:visible')
        try:
            page.goto(url, wait_until="domcontentloaded")
            check_screen("home", "#town-heading")
            assert page.evaluate("Array.isArray(window.qaGestureTrace)"), "gesture diagnostic not installed"
            screen("01-home")
            enter("market-menu", "market-start", "first", ".market-product-grid")
            click_action("market-adjust", '[data-id="bread"][data-by="1"]')
            equal(state()["shopping"]["draft"]["cart"], {"bread": 1}, "tap bread")
            click_action("market-adjust", '[data-id="water"][data-by="1"]')
            equal(state()["shopping"]["draft"]["cart"], {"bread": 1, "water": 1}, "tap water")
            press('.market-basket-piece[data-id="bread"]')
            equal(state()["shopping"]["draft"]["cart"], {"water": 1}, "basket removal")
            click_action("market-adjust", '[data-id="bread"][data-by="1"]')
            assert page.evaluate("""()=>Array.from(document.querySelectorAll('.market-pick-add')).every(tile=>{
                const im=tile.querySelector('.market-product-image img'),label=tile.querySelector('.market-product-label');
                if(!im||!label||im.hidden)return true;
                return im.getBoundingClientRect().bottom<=label.getBoundingClientRect().top+1;
            })"""), "product art overlaps name"
            screen("02-shopping")
            assert loc(".market-play-board").count() == 1
            assert page.locator(".market-pick-count").count() == 0
            assert page.locator(".market-phase-cart .market-wallet").count() == 0
            assert page.locator(".market-basket-piece[data-piece]").count() == 2
            click_action("market-pay")
            click_action("market-payment", '[data-id="20"]')
            assert loc("#change-answer").input_value() == "", "answer must not be prefilled"
            press('[data-change-add="5"]')
            press('[data-change-add="1"]')
            equal(loc("#change-answer").input_value(), "6", "coin total")
            snapshot = state()["shopping"]["draft"]
            press('#market-change-form button[type="submit"]')
            assert "もう一度" in loc("#market-feedback").inner_text()
            equal(state()["shopping"]["draft"], snapshot, "wrong answer not saved")
            press('[data-change-remove="1"]')
            equal(loc("#change-answer").input_value(), "5", "coin removal")
            press('[data-change-add="5"]')
            equal(loc("#change-answer").input_value(), "10", "two five coins")
            assert page.locator('[data-change-remove]').count() == 2
            screen("02b-register")
            loc("#change-answer").fill("7")
            assert page.locator('[data-change-remove]').count() == 3
            press('[data-change-zero]')
            equal(loc("#change-answer").input_value(), "0", "explicit zero")
            press('[data-change-clear]')
            equal(loc("#change-answer").input_value(), "", "clear")
            press('[data-change-add="10"]')
            equal(loc("#change-answer").input_value(), "10", "correct coin answer")
            press('#market-change-form button[type="submit"]')
            equal(state()["shopping"]["draft"]["step"], "reflect", "payment")
            click_action("market-finish")
            check_screen("market-result", ".result-purchases")
            equal(len(state()["shopping"]["history"]), 1, "shopping saved")
            screen("03-receipt")
            enter("market-menu", "market-start", "compare", ".market-compare-shelf")
            for item, ids in [("notebook", ["notebook-a", "notebook-b"]), ("pencil", ["pencil-a", "pencil-b"])]:
                group = loc(f'[data-compare-item="{item}"]')
                buttons = group.locator(".market-pick-add")
                equal(buttons.count(), 2, "paired stores")
                equal(buttons.evaluate_all("(els) => els.map(e => e.dataset.id)"), ids, "store identities")
                a, b = [buttons.nth(i).bounding_box() for i in range(2)]
                assert a and b and abs(a["y"]-b["y"]) <= 2 and a["x"]+a["width"] <= b["x"]+2, "prices not adjacent"
            screen("03b-price-comparison")
            click_action("market-adjust", '[data-id="notebook-a"][data-by="1"]')
            click_action("market-adjust", '[data-id="notebook-b"][data-by="1"]')
            equal(state()["shopping"]["draft"]["cart"], {"notebook-a": 1, "notebook-b": 1}, "two stores distinct")
            press('.market-basket-piece[data-id="notebook-a"]')
            click_action("market-adjust", '[data-id="pencil-b"][data-by="1"]')
            click_action("market-adjust", '[data-id="pencil-b"][data-by="1"]')
            equal(state()["shopping"]["draft"]["cart"], {"notebook-b": 1, "pencil-b": 2}, "comparison chosen cart")
            assert "19" in loc(".basket-board-heading").inner_text()
            assert "21 C" in loc(".basket-balance").inner_text()
            click_action("market-pay")
            click_action("market-payment", '[data-id="20"]')
            press('[data-change-add="1"]')
            press('#market-change-form button[type="submit"]')
            equal(state()["shopping"]["draft"]["step"], "reflect", "comparison paid")
            click_action("market-finish")
            check_screen("market-result", ".result-purchases")
            equal(len(state()["shopping"]["history"]), 2, "both shopping records preserved")
            assert not loc(".facility-help-fold").is_visible() or not loc(".facility-help-fold").evaluate("(el) => el.open")
            enter("shop-menu", "shop-start", "stationery", ".shop-shelf-grid")
            press(".shop-supply-item")
            equal(state()["store"]["draft"]["plan"]["qty"], 1, "stock add")
            equal(loc("[data-shop-forecast]").get_attribute("data-sold"), "1", "forecast stock bound")
            equal(loc("[data-shop-forecast]").get_attribute("data-sales"), "6", "forecast revenue")
            click_action("shop-adjust", '[data-key="price"][data-by="1"]')
            equal(loc("[data-shop-forecast]").get_attribute("data-sales"), "7", "price change updates forecast")
            click_action("shop-adjust", '[data-key="price"][data-by="-1"]')
            press(".shop-new")
            equal(state()["store"]["draft"]["plan"]["qty"], 0, "stock remove")
            press(".shop-supply-item")
            click_action("shop-open")
            loc(".shop-sale-board").wait_for(state="visible")
            equal(len(state()["store"]["draft"]["decisions"]), 1, "day committed")
            screen("04-store")
            enter("bank-menu", "bank-start", "account", ".bank-object-board")
            # Repeated real taps on owned coins must each commit exactly once.
            for repeat in range(3):
                press('.bank-coin[data-bank-token^="wallet-"][data-by="5"]')
                expect_owned_gesture(["bank","draft","plan","transfer"],5,f"bank deposit {repeat+1}")
                equal(loc("[data-bank-preview]").get_attribute("data-deposit"), "5", "preview savings")
                equal(loc("[data-bank-preview]").get_attribute("data-total"), "48", "transfer conserves total")
                press('.bank-coin[data-bank-token^="bank-"][data-by="-5"]')
                expect_owned_gesture(["bank","draft","plan","transfer"],0,f"bank withdrawal {repeat+1}")
            press('[data-spend-add]')
            equal(state()["bank"]["draft"]["plan"]["spend"], 4, "physical spending")
            press('[data-spend-piece="0"]')
            equal(state()["bank"]["draft"]["plan"]["spend"], 0, "undo spending")
            screen("05-bank")
            enter("mayor-menu", "mayor-start", "everyday", ".civic-board")
            press('[data-civic-add="school"]')
            equal(state()["mayor"]["draft"]["plan"]["allocations"]["school"], 4, "allocation")
            equal(loc("[data-civic-preview]").get_attribute("data-allocated"), "4", "allocation summary")
            equal(loc("[data-civic-preview]").get_attribute("data-remaining"), "32", "remaining city budget")
            press('[data-civic-token^="school-"]')
            expect_owned_gesture(["mayor","draft","plan","allocations","school"],0,"return budget")
            screen("06-mayor")
            enter("logistics-menu", "logistics-start", "normal", ".cargo-order-board")
            press(".cargo-order-source")
            equal(state()["logistics"]["draft"]["plan"]["order"], 20, "cargo order")
            press(".cargo-order-piece")
            equal(state()["logistics"]["draft"]["plan"]["order"], 16, "cargo remove")
            equal(page.locator("[data-route-outcome]").count(), 2, "both route previews")
            previous_route = state()["logistics"]["draft"]["plan"]["route"]
            alternative = "direct" if previous_route == "shared" else "shared"
            option = loc(f'.cargo-route-choice[data-by="{alternative}"]')
            shipped = option.locator("[data-route-outcome]").get_attribute("data-shipped")
            press(f'.cargo-route-choice[data-by="{alternative}"]')
            equal(state()["logistics"]["draft"]["plan"]["route"], alternative, "route selected")
            equal(loc(".cargo-truck-load").locator(".cargo-load-piece").count(), int(shipped), "same route forecast and truck")
            press(f'.cargo-route-choice[data-by="{previous_route}"]')
            click_action("logistics-advance")
            loc('[data-cargo-step="next"]').wait_for(state="visible")
            snapshot = state()["logistics"]["draft"]
            press('[data-cargo-step="next"]')
            equal(state()["logistics"]["draft"], snapshot, "cargo playback read-only")
            screen("07-logistics")
            enter("town-home", "lesson", "budget", ".scenario-grid", "mission")
            click_action("next")
            press('.family-bread-source[data-key="stock"]')
            equal(state()["draft"]["input"]["stock"], 5, "family stock")
            click_action("next")
            press('.family-bread-tile[data-key="buy"]')
            equal(state()["draft"]["input"]["buy"], 3, "family basket")
            screen("08-family")
            enter("cycle-menu", "cycle-start", "normal", ".cycle-object-plan")
            press('.cycle-rice-source[data-key="produce"]')
            equal(state()["cycle"]["draft"]["plan"]["produce"], 7, "cycle production")
            if not options.get("has_touch"):
                source = loc('[data-city-source="cycle-buy"]')
                target = loc('[data-city-drop="cycle-buy"]')
                source.drag_to(target)
                equal(state()["cycle"]["draft"]["plan"]["buy"], 5, "native drag cycle purchase")
            snapshot = state()["cycle"]["draft"]
            press('[data-cycle-trace-action="next"]')
            equal(state()["cycle"]["draft"], snapshot, "cycle playback read-only")
            loc('summary:has-text("今日の7つの残高をくらべる")').click()
            equal(loc("[data-cycle-balances]").get_attribute("data-before-total"), "300", "opening money")
            equal(loc("[data-cycle-balances]").get_attribute("data-after-total"), "300", "closing money")
            equal(page.locator("[data-balance-place]").count(), 7, "seven accounts")
            equal(state()["cycle"]["draft"], snapshot, "balance comparison read-only")
            screen("09-cycle")
            enter("story-menu", "story-start", "bread-price", ".story-unopened")
            click_action("story-visit", '[data-id="cost"]')
            equal(state()["story"]["draft"]["seen"], ["cost"], "story evidence")
            screen("10-story")
            for ident in ["shelf", "weather", "hours"]:
                click_action("story-visit", f'[data-id="{ident}"]')
            equal(page.locator("[data-story-doc]").count(), 4, "collected documents")
            click_action("story-advance")
            click_action("story-hypothesis", '[data-id="1"]')
            click_action("story-select", '[data-id="cost"]')
            click_action("story-select", '[data-id="weather"]')
            snapshot = state()["story"]["draft"]
            click_action("story-advance")
            assert "もう一度" in loc("#story-feedback").inner_text()
            equal(state()["story"]["draft"], snapshot, "wrong evidence not accepted")
            click_action("story-select", '[data-id="weather"]')
            if not options.get("has_touch"):
                loc('[data-story-source="desk"][data-id="shelf"]').drag_to(loc('[data-story-drop="board"]'))
            else:
                click_action("story-select", '[data-id="shelf"]')
            equal(state()["story"]["draft"]["selected"], ["cost", "shelf"], "two evidence cards")
            equal(page.locator('[data-story-source="board"]').count(), 2, "pinned cards")
            screen("10b-evidence-board")
            click_action("story-advance")
            equal(state()["story"]["draft"]["stage"], "compare", "confirmed reasoning")
            click_action("story-comparison", '[data-id="0"]')
            click_action("story-advance")
            equal(state()["story"]["draft"]["stage"], "compare", "incorrect comparison rejected")
            click_action("story-comparison", '[data-id="2"]')
            click_action("story-advance")
            equal(state()["story"]["draft"]["stage"], "reflect", "correct comparison")
            click_action("story-finish")
            check_screen("story-result", ".detective-proof")
            equal(len(state()["story"]["history"]), 1, "investigation saved")
            screen("10c-story-result")
            enter("trade-menu", "trade-start", "import", ".trade-object-board")
            press(".trade-cargo-source")
            equal(state()["trade"]["draft"]["quantity"], 6, "trade cargo")
            click_action("trade-predict", '[data-id="up"]')
            click_action("trade-advance")
            snapshot = state()["trade"]["draft"]
            press('[data-trade-send="import"]')
            equal(state()["trade"]["draft"], snapshot, "trade playback read-only")
            screen("11-trade")
            saved_before_journey = state()
            press('header [data-action="home"]')
            press('a[href="city-journey.html"]')
            loc('[data-journey-scenario="harvest"]').wait_for(state="visible")
            press('[data-journey-scenario="harvest"]')
            for role, choices in [
                ("farm", [("produce", 8)]),
                ("factory", [("process", 8)]),
                ("carrier", [("order", 8)]),
                ("shop", [("price", 5)]),
                ("home", [("buy", 6)]),
                ("city", [("tax", 20), ("service", 8)]),
                ("bank", [("deposit", 10)]),
            ]:
                loc(f'[data-journey-role="{role}"]').wait_for(state="visible")
                assert not loc('[data-journey-next]').is_enabled(), "must choose every field before advancing"
                for field, value in choices:
                    press(f'[data-journey-field="{field}"][data-journey-value="{value}"]')
                if role == "farm":
                    equal(loc('[data-journey-metric="produced"]').get_attribute("data-value"), "3", "harvest cap")
                if role == "factory":
                    equal(loc('[data-journey-metric="processed"]').get_attribute("data-value"), "3", "previous stage supply")
                if role == "home":
                    equal(loc('[data-journey-metric="bought"]').get_attribute("data-value"), "5", "household budget bound")
                if role == "city":
                    screen("11b-journey-city")
                press('[data-journey-next]')
            loc('[data-journey-final]').wait_for(state="visible")
            equal(loc('[data-journey-final]').get_attribute("data-total"), "300", "shared town total")
            equal(loc('[data-journey-final]').get_attribute("data-bought"), "5", "shared final purchases")
            equal(page.locator('[data-balance-place]').count(), 7, "seven accounts in journey")
            equal(state(), saved_before_journey, "journey leaves existing records intact")
            press('[data-journey-back]')
            loc('[data-journey-role="bank"]').wait_for(state="visible")
            equal(loc('[data-journey-field="deposit"][data-journey-value="10"]').get_attribute("aria-pressed"), "true", "back retains choice")
            press('[data-journey-field="deposit"][data-journey-value="0"]')
            press('[data-journey-next]')
            equal(loc('[data-journey-final]').get_attribute("data-savings"), "0", "edit recalculates final day")
            equal(state(), saved_before_journey, "edited journey still read-only")
            PASS_KEY="manabitane.s09.passport.v1"
            assert page.evaluate("(k)=>localStorage.getItem(k)",PASS_KEY) is None
            press('[data-passport-stamp="journey"]')
            assert not loc('[data-passport-stamp="journey"]').is_enabled()
            equal(json.loads(page.evaluate("(k)=>localStorage.getItem(k)",PASS_KEY))["stamps"],["journey"],"explicit journey stamp")
            equal(state(),saved_before_journey,"stamp preserves primary history")
            screen("11c-journey-result")
            page.goto(url,wait_until="domcontentloaded")
            press('a[href="city-lab.html?mode=job"]')
            loc('[data-job-id="shop"]').wait_for(state="visible")
            equal(page.locator('[data-job-id]').count(),7,"all seven roles")
            press('[data-job-id="shop"]')
            assert loc('[data-job-result]').count()==0
            assert page.locator('[data-passport-stamp]').count()==0
            press('[data-job-value="8"]')
            assert page.locator('[data-passport-stamp]').count()==0,"unchanged plan not an experiment"
            press('[data-job-value="5"]')
            row=loc('[data-lab-comparison="job"] [data-lab-row="price"]')
            equal(row.get_attribute("data-before"),"8","baseline price")
            equal(row.get_attribute("data-after"),"5","selected price")
            equal(loc('[data-job-result]').get_attribute("data-total"),"300","job money conserved")
            loc('summary:has-text("街全体への影響を見る")').click()
            row=loc('[data-lab-comparison="job-town"] [data-lab-row="bought"]')
            equal(row.get_attribute("data-before"),"4","baseline purchase")
            equal(row.get_attribute("data-after"),"4","chosen purchase")
            press('#lab-ruby')
            assert page.locator('ruby[data-reading-ruby]').count()>0
            press('#lab-contrast')
            equal(loc('#lab-contrast').get_attribute("aria-pressed"),"true","lab contrast")
            press('[data-passport-stamp="job-shop"]')
            screen("11d-city-job")
            equal(state(),saved_before_journey,"jobs read-only")
            press('[data-lab-tab="event"]')
            press('[data-event-id="transport"]')
            assert not loc('[data-event-reveal]').is_enabled()
            press('[data-event-prediction="same"]')
            press('[data-event-reveal]')
            equal(loc('[data-event-impact]').get_attribute("data-answer"),"less","event prediction comparison")
            row=loc('[data-lab-comparison="event-impact"] [data-lab-row="shipped"]')
            equal(row.get_attribute("data-before"),"6","normal delivery")
            equal(row.get_attribute("data-after"),"3","event delivery")
            press('[data-event-response="order-more"]')
            row=loc('[data-lab-comparison="event-response"] [data-lab-row="shipped"]')
            equal(row.get_attribute("data-after"),"3","capacity limits response")
            press('[data-event-response="lower-price"]')
            row=loc('[data-lab-comparison="event-response"] [data-lab-row="price"]')
            equal(row.get_attribute("data-before"),"8","same shock baseline")
            equal(row.get_attribute("data-after"),"5","new response")
            equal(loc('[data-event-result]').get_attribute("data-total"),"300","event money conserved")
            equal(state(),saved_before_journey,"events read-only")
            press('[data-passport-stamp="event-transport"]')
            screen("11e-city-event")
            page.goto(url,wait_until="domcontentloaded")
            press('a[href="city-free.html"]')
            press('[data-free-scenario="harvest"]')
            loc('[data-free-phase="plan"][data-day="1"]').wait_for()
            press('[data-free-field="produce"][data-free-dir="up"]')
            equal(loc('[data-free-plan="produce"]').get_attribute("data-value"),"7","free production control")
            press('[data-free-field="produce"][data-free-dir="up"]')
            press('[data-free-field="deposit"][data-free-dir="up"]')
            press('[data-free-confirm]')
            loc('[data-free-phase="report"][data-day="1"]').wait_for()
            raw_end=loc('[data-free-stock="raw"]').get_attribute("data-after")
            equal(raw_end,"2","surplus raw stock")
            FREE_KEY="manabitane.s09.free-city.v1"
            assert page.evaluate("(k)=>localStorage.getItem(k)",FREE_KEY) is None
            press('[data-free-save]')
            saved_free=page.evaluate("(k)=>localStorage.getItem(k)",FREE_KEY)
            assert json.loads(saved_free)["state"]["phase"]=="report"
            page.reload(wait_until="domcontentloaded")
            press('[data-free-resume]')
            loc('[data-free-phase="report"][data-day="1"]').wait_for()
            equal(loc('[data-free-stock="raw"]').get_attribute("data-after"),raw_end,"saved report replay")
            equal(page.evaluate("(k)=>localStorage.getItem(k)",FREE_KEY),saved_free,"resume does not write")
            press('[data-free-undo]')
            loc('[data-free-phase="plan"][data-day="1"]').wait_for()
            equal(loc('[data-free-plan="produce"]').get_attribute("data-value"),"8","undo retains plan")
            press('[data-free-confirm]')
            press('[data-free-next]')
            loc('[data-free-phase="plan"][data-day="2"]').wait_for()
            equal(loc('[data-free-stock="raw"]').get_attribute("data-before"),raw_end,"stock carry-over")
            press('[data-free-confirm]')
            press('[data-free-next]')
            loc('[data-free-phase="plan"][data-day="3"]').wait_for()
            equal(loc('[data-free-news]').get_attribute("data-cap"),"3","day three event")
            equal(loc('[data-free-flow-row="produce"]').get_attribute("data-actual"),"3","production capped")
            assert "生産上限" in loc('[data-free-flow-row="produce"]').inner_text()
            press('#free-ruby')
            assert page.locator('ruby[data-reading-ruby]').count()>0
            press('#free-contrast')
            equal(loc('#free-contrast').get_attribute("aria-pressed"),"true","free contrast")
            screen("11f-free-city-plan")
            for n in range(3,6):
                loc(f'[data-free-phase="plan"][data-day="{n}"]').wait_for()
                press('[data-free-confirm]')
                loc(f'[data-free-phase="report"][data-day="{n}"]').wait_for()
                equal(loc('[data-free-outcome]').get_attribute("data-total"),"300","daily money conserved")
                press('[data-free-next]')
            loc('[data-free-phase="final"]').wait_for()
            equal(page.locator('[data-free-history]').count(),5,"five committed days")
            equal(page.locator('[data-free-compare]').count(),3,"same plan scenario comparisons")
            equal(loc('[data-free-phase="final"]').get_attribute("data-total"),"300","final money conserved")
            equal(state(),saved_before_journey,"free town read-only")
            press('[data-passport-stamp="free-city"]')
            screen("11g-free-city-final")
            # Simulate a changed snapshot in the same document; the guard must catch it even without a storage event.
            page.evaluate("({k,v})=>localStorage.setItem(k,v)",{"k":FREE_KEY,"v":saved_free+" "})
            press('[data-free-save]')
            assert "別のタブ" in loc('[data-free-save-message]').inner_text()
            equal(page.evaluate("(k)=>localStorage.getItem(k)",FREE_KEY),saved_free+" ","stale slot not overwritten")
            equal(state(),saved_before_journey,"free save does not write primary key")
            page.goto(url+"learning-stories.html?grade=p1",wait_until="domcontentloaded")
            loc('[data-learning-chapter="first-change"]').wait_for()
            assert not loc('[data-learning-reveal]').is_enabled()
            assert page.locator('[data-learning-result]').count()==0
            press('[data-learning-answer="6"]')
            press('[data-learning-reveal]')
            equal(loc('[data-learning-result]').get_attribute("data-answer"),"10","canonical change")
            press('[data-learning-next]')
            loc('[data-learning-chapter="next-shopping"]').wait_for()
            press('[data-learning-answer="3"]')
            press('[data-learning-reveal]')
            press('[data-learning-next]')
            loc('[data-learning-summary]').wait_for()
            equal(page.locator('[data-learning-completed]').count(),2,"two completed chapters")
            equal(state(),saved_before_journey,"stories read-only")
            press('[data-passport-stamp="story-lower"]')
            screen("11h-learning-story")
            page.goto(url+"learning-stories.html?mode=teacher&band=upper",wait_until="domcontentloaded")
            loc('[data-story-teacher="upper"]').wait_for()
            equal(sum(int(n) for n in page.locator('[data-lesson-minutes]').evaluate_all("els=>els.map(e=>e.dataset.lessonMinutes)")),45,"lesson time")
            assert page.locator('[data-teacher-answer]').count()==0
            press('[data-teacher-answers]')
            equal(page.locator('[data-teacher-answer]').count(),2,"teacher key")
            assert "band=upper" in loc('#story-share-url').input_value()
            page.emulate_media(media="print")
            assert loc('[data-story-worksheet]').is_visible()
            assert not loc('[data-teacher-answer]').is_visible(),"answer key must not print"
            assert not loc('[data-teacher-print]').is_visible()
            page.emulate_media(media="screen")
            assert loc('[data-teacher-answer]').is_visible()
            press('[data-teacher-answers]')
            assert page.locator('[data-teacher-answer]').count()==0
            equal(state(),saved_before_journey,"teacher worksheet read-only")
            assert page.locator('[data-passport-stamp]').count()==0,"teacher mode not a learner achievement"
            screen("11i-teacher-story")
            passport_raw=page.evaluate("(k)=>localStorage.getItem(k)",PASS_KEY)
            assert set(json.loads(passport_raw)["stamps"])=={"journey","job-shop","event-transport","free-city","story-lower"}
            page.goto(url+"passport.html",wait_until="domcontentloaded")
            loc('[data-passport-id="market"]').wait_for()
            equal(page.locator('[data-passport-id]').count(),24,"passport collection")
            equal(loc('[data-passport-id="market"]').get_attribute("data-passport-state"),"earned","existing shopping history")
            equal(loc('[data-passport-id="job-shop"]').get_attribute("data-passport-state"),"earned","reflection stamp")
            equal(loc('[data-passport-id="job-farm"]').get_attribute("data-passport-state"),"open","uncompleted role")
            press('[data-passport-filter="earned"]')
            assert page.locator('[data-passport-state="open"]').count()==0
            equal(page.evaluate("(k)=>localStorage.getItem(k)",PASS_KEY),passport_raw,"collection read-only")
            equal(state(),saved_before_journey,"collection preserves primary key")
            screen("11j-learning-passport")
            # Browser mocks check the speech contract, not real hardware audio quality.
            speech_context=browser.new_context(**options,reduced_motion="reduce",locale="ja-JP",service_workers="block")
            speech_context.add_init_script("""(() => {
              const calls=[];let local=false;
              Object.defineProperty(window,'qaSpeech',{value:{calls,setLocal(v){local=v;}}});
              Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{
                getVoices:()=>[{lang:'ja-JP',localService:false},...(local?[{lang:'ja-JP',localService:true}]:[])],
                cancel:()=>calls.push({kind:'cancel'}),
                speak:u=>calls.push({kind:'speak',text:u.text,local:u.voice.localService,lang:u.lang})
              }});
              Object.defineProperty(window,'SpeechSynthesisUtterance',{configurable:true,value:class{constructor(text){this.text=text;}}});
            })();""")
            main_page=page
            page=speech_context.new_page()
            page.on("pageerror",lambda e: errors.append(str(e)))
            for name,entry,ready,transition in [
                ("journey","city-journey.html",'[data-journey-scenario="normal"]','[data-journey-scenario="normal"]'),
                ("job","city-lab.html?mode=job",'[data-job-id="shop"]','[data-job-id="shop"]'),
                ("event","city-lab.html?mode=event",'[data-event-id="transport"]','[data-event-id="transport"]'),
                ("free","city-free.html",'[data-free-scenario="normal"]','[data-free-scenario="normal"]'),
                ("story","learning-stories.html?grade=p1",'[data-learning-chapter]','[data-learning-answer="6"]'),
                ("passport","passport.html",'[data-passport-id="market"]','[data-passport-filter="open"]'),
            ]:
                page.goto(url+entry,wait_until="domcontentloaded")
                loc(ready).wait_for()
                assert page.evaluate("Array.isArray(window.qaSpeech?.calls)"), "speech test fixture not initialized: "+name
                assert page.evaluate("window.speechSynthesis.getVoices().every(v=>!v.localService)")
                press('[data-local-read]')
                assert "日本語音声" in loc('[data-local-reading-status]').inner_text()
                assert not page.evaluate("window.qaSpeech.calls.some(c=>c.kind==='speak')")
                page.evaluate("window.qaSpeech.setLocal(true)")
                press('[data-local-read]')
                spoken=page.evaluate("window.qaSpeech.calls.filter(c=>c.kind==='speak').at(-1)")
                assert spoken["local"] and spoken["lang"]=="ja-JP" and spoken["text"]
                assert "読み上げています" in loc('[data-local-reading-status]').inner_text()
                press('[data-local-stop]')
                assert "停止" in loc('[data-local-reading-status]').inner_text()
                equal(page.evaluate("window.qaSpeech.calls.at(-1).kind"),"cancel","explicit stop "+name)
                press('[data-local-read]')
                equal(page.evaluate("window.qaSpeech.calls.at(-1).kind"),"speak","speech restarted "+name)
                press(transition)
                equal(page.evaluate("window.qaSpeech.calls.at(-1).kind"),"cancel","speech stops on redraw "+name)
                assert loc('[data-local-reading-status]').inner_text()=="", "stale status after redraw: "+name
                screen("11k-reading-"+name)
            speech_context.close()
            page=main_page
            equal(state(),saved_before_journey,"speech mock context cannot alter learner records")
            for filename, selector in [
                ("glossary.html", ".word-card"),
                ("research.html", ".research-topic-card"),
                ("economy-map.html", ".map-topic"),
                ("mission.html", ".mission-topic"),
                ("review.html?grade=p1", ".review-choice-grid button"),
            ]:
                page.goto(url + filename, wait_until="domcontentloaded")
                loc(selector).wait_for(state="visible")
                screen("route-" + filename.split(".")[0])
            # The teacher and parent routes must remain usable without writing learner records.
            saved_before_guides = state()
            page.goto(url+"guide.html?audience=teacher&plan=class-logistics",wait_until="domcontentloaded")
            loc('#guide-detail[data-plan="class-logistics"]').wait_for(state="visible")
            loc('[data-tutorial="first-shopping"]').wait_for(state="visible")
            equal(page.locator(".tutorial-card").count(),3,"three current tutorials")
            equal(page.locator(".tutorial-play").count(),0,"old videos held for review")
            loc('[data-tutorial="first-shopping"] summary').click()
            assert "おつりトレーに10C" in loc('[data-tutorial="first-shopping"]').inner_text()
            equal(state(),saved_before_guides,"guide read-only")
            screen("route-guide")
            page.goto(url+"teacher.html?topic=logistics",wait_until="domcontentloaded")
            loc('[data-demo-action="topic"][data-id="logistics"][aria-pressed="true"]').wait_for()
            assert loc("#demo-reveal-content").is_hidden()
            press('[data-demo-action="reveal"]')
            loc(".demo-difference").wait_for(state="visible")
            rows=page.locator(".demo-difference tbody tr").evaluate_all("""rows=>rows.map(r=>({before:Number(r.dataset.before),after:Number(r.dataset.after),delta:Number(r.dataset.delta)}))""")
            assert rows and all(abs(row["after"]-row["before"]-row["delta"])<0.000001 for row in rows)
            press("#big")
            assert loc("#big").get_attribute("aria-pressed")=="true"
            press("#demo-contrast")
            assert loc("#demo-contrast").get_attribute("aria-pressed")=="true"
            press("#demo-ruby")
            assert loc("#demo-ruby").get_attribute("aria-pressed")=="true"
            equal(state(),saved_before_guides,"teacher demo read-only")
            screen("route-teacher")
            for number in range(1,11):
                wid=f"S09-W{number:02}"
                page.goto(url+"index.html?worksheet="+wid,wait_until="domcontentloaded")
                loc(f'[data-worksheet-id="{wid}"] [data-worksheet-cta]').wait_for(state="visible")
                equal(state(),saved_before_guides,"worksheet route "+wid+" read-only")
            screen("route-worksheet")
            # Independent context for the two advanced bank courses; preserve earlier test drafts.
            original_page = page
            advanced = browser.new_context(**options, reduced_motion="reduce", locale="ja-JP", service_workers="block")
            page = advanced.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url, wait_until="domcontentloaded")
            check_screen("home", "#town-heading")
            enter("bank-menu", "bank-start", "interest", ".bank-choice")
            click_action("bank-advance")
            loc('[data-bank-year="0"]').wait_for()
            snapshot = state()["bank"]["draft"]
            press('[data-bank-year-action="next"]')
            loc('[data-bank-year="1"]').wait_for()
            equal(state()["bank"]["draft"], snapshot, "interest playback does not save")
            press('[data-bank-year-action="all"]')
            loc('[data-bank-year="5"]').wait_for()
            assert "127.61 C" in loc('.bank-year-frame').inner_text()
            screen("05b-interest")
            press('[data-bank-year-action="back"]')
            loc('[data-bank-year="4"]').wait_for()
            click_action("bank-finish")
            check_screen("bank-result", ".bank-year-board")
            assert page.locator('[data-bank-year-action]').count() == 0
            enter("bank-menu", "bank-start", "loan", ".bank-choice")
            click_action("bank-advance")
            loc('[data-bank-year="0"]').wait_for()
            snapshot = state()["bank"]["draft"]
            press('[data-bank-year-action="next"]')
            assert "75.00 C" in loc('.bank-year-frame').inner_text()
            press('[data-bank-year-action="all"]')
            loc('[data-bank-year="4"]').wait_for()
            assert "残っている元金 0.00 C" in loc('.bank-year-frame').inner_text()
            equal(state()["bank"]["draft"], snapshot, "loan playback does not save")
            screen("05c-loan")
            advanced.close()
            page = original_page
            # Confirm the controller and actual cached entry points, not merely cache names.
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=90000)
            cache_info = page.evaluate("""async () => {
                const channel = new MessageChannel();
                const identity = await new Promise((resolve, reject) => {
                    const timeout = setTimeout(() => reject(new Error('SW identity timeout')), 5000);
                    channel.port1.onmessage = event => { clearTimeout(timeout); resolve(event.data); };
                    navigator.serviceWorker.controller.postMessage('S09_CACHE_ID', [channel.port2]);
                });
                const cache = await caches.open(identity.cache);
                const entrypoints = ['index.html','app.mjs','core.mjs','style.css','glossary.html','review.html','research.html','mission.html','economy-map.html'];
                const present = await Promise.all(entrypoints.map(async path => {
                    const response = await cache.match(new URL(path, identity.scope).href);
                    return !!response && response.ok && (await response.clone().arrayBuffer()).byteLength > 0;
                }));
                return { cache: identity.cache, present };
            }""")
            assert all(cache_info["present"]) and "rc.90" in cache_info["cache"], cache_info
            saved = state()
            online_page = page
            if engine == "chromium":
                context.set_offline(True)
                page.reload(wait_until="domcontentloaded")
                check_screen("home", "#town-heading")
                equal(state(), saved, "offline data unchanged")
                screen("12-offline-emulation")
                context.set_offline(False)
            # A new browser context ensures no learner state is modified by touch-only test.
            if engine == "chromium" and options.get("has_touch"):
                touch = browser.new_context(**options, reduced_motion="reduce", locale="ja-JP", service_workers="block")
                page = touch.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(url, wait_until="domcontentloaded")
                check_screen("home", "#town-heading")
                enter("market-menu", "market-start", "first", ".market-product-grid")
                grip = loc('.market-pick-add[data-id="bread"] [data-touch-grip]')
                grip.scroll_into_view_if_needed()
                drop = loc('[data-market-drop="basket"]')
                # Move the page only when needed so source and target are within the viewport.
                page.evaluate("""() => {
                    const source=document.querySelector('.market-pick-add[data-id="bread"]');
                    source.scrollIntoView({block:'end'});
                }""")
                g, d = grip.bounding_box(), drop.bounding_box()
                assert g and d, "touch drag targets missing"
                viewport = page.viewport_size
                x, y = g["x"] + g["width"]/2, g["y"] + g["height"]/2
                tx, ty = d["x"] + d["width"]/2, d["y"] + d["height"]/2
                assert 0 < y < viewport["height"] and 0 < ty < viewport["height"], "touch targets outside viewport"
                page.evaluate("""()=>{
                    window.qaTouchEvents=[];
                    for(const type of ['pointerdown','pointerup','pointercancel','touchstart','touchend','touchcancel','click']){
                        document.addEventListener(type,e=>{
                            const target=e.target.closest?.('[data-action],[data-touch-grip],[data-story-drop],[data-market-drop]');
                            window.qaTouchEvents.push({type,action:target?.dataset.action||null,
                              target:target?.tagName||e.target.tagName,prevented:e.defaultPrevented,
                              trusted:e.isTrusted,pointer:e.pointerType||null,screen:document.body.dataset.screen});
                            if(window.qaTouchEvents.length>80)window.qaTouchEvents.shift();
                        });
                    }
                }""")
                session = touch.new_cdp_session(page)
                def event(kind, points):
                    session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
                event("touchStart", [{"x": x, "y": y, "id": 1}])
                for step in range(1, 11):
                    event("touchMove", [{"x": x+(tx-x)*step/10, "y": y+(ty-y)*step/10, "id": 1}])
                event("touchEnd", [])
                page.wait_for_function("(key) => JSON.parse(localStorage.getItem(key)).shopping.draft.cart.bread === 1", arg=KEY)
                equal(state()["shopping"]["draft"]["cart"], {"bread": 1}, "touch drag exactly once")
                screen("13-touch-drag")
                # Keep all post-CDP actions in the same input stream. Verify a genuine
                # next touch navigates, rather than bypassing it with JS or a reload.
                original_press = press
                def cdp_press(selector):
                    target = loc(selector)
                    target.wait_for(state="visible")
                    target.scroll_into_view_if_needed()
                    box = target.bounding_box()
                    assert box, selector
                    xx, yy = box["x"] + box["width"]/2, box["y"] + box["height"]/2
                    assert 0 <= xx < page.viewport_size["width"] and 0 <= yy < page.viewport_size["height"], (selector, box)
                    assert target.evaluate("(el,p)=>el.contains(document.elementFromPoint(p.x,p.y))", {"x":xx,"y":yy}), f"obscured tap: {selector}"
                    event("touchStart", [{"x":xx,"y":yy,"id":1}])
                    event("touchEnd", [])
                    # Yield to the real compatibility click and any DOM redraw.
                    page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                press = cdp_press
                press('header [data-action="home"]')
                try:
                    check_screen("home", "#town-heading")
                except Exception:
                    print("TOUCH_TRACE",json.dumps(page.evaluate("window.qaTouchEvents"),ensure_ascii=False),flush=True)
                    raise
                press('[data-town-mode="list"]')
                press('#main [data-action="story-menu"]:visible')
                press('#main [data-action="story-start"][data-id="bread-price"]:visible')
                check_screen("story", ".story-unopened")
                def drag_evidence(source_selector, drop_selector):
                    grip = loc(source_selector + ' [data-touch-grip]')
                    grip.wait_for(state="visible")
                    loc(drop_selector).wait_for(state="visible")
                    coords = page.evaluate("""([sourceSelector,dropSelector])=>{
                        const source=document.querySelector(sourceSelector+' [data-touch-grip]'),target=document.querySelector(dropSelector);
                        const a=source.getBoundingClientRect(),b=target.getBoundingClientRect(),sy=a.top+a.height/2;
                        const ty=Math.max(b.top+12,Math.min(b.bottom-12,sy));
                        window.scrollBy({top:(sy+ty)/2-innerHeight/2,behavior:'instant'});
                        const c=source.getBoundingClientRect(),d=target.getBoundingClientRect(),x=c.left+c.width/2,y=c.top+c.height/2;
                        const tx=d.left+d.width/2,dy=Math.max(d.top+12,Math.min(d.bottom-12,y));
                        const hit=(xx,yy,selector)=>!!document.elementFromPoint(xx,yy)?.closest(selector);
                        return {x,y,tx,ty:dy,ok:x>=0&&x<innerWidth&&y>=12&&y<innerHeight-12&&tx>=0&&tx<innerWidth&&dy>=12&&dy<innerHeight-12&&hit(x,y,sourceSelector)&&hit(tx,dy,dropSelector)};
                    }""", [source_selector, drop_selector])
                    assert coords["ok"], f"evidence drag targets not visible: {coords}"
                    x, y, tx, ty = [coords[k] for k in ("x","y","tx","ty")]
                    event("touchStart", [{"x": x, "y": y, "id": 2}])
                    for step in range(1, 11):
                        event("touchMove", [{"x": x+(tx-x)*step/10, "y": y+(ty-y)*step/10, "id": 2}])
                    event("touchEnd", [])
                drag_evidence('[data-story-source="unopened"][data-id="hours"]','[data-story-drop="notebook"]')
                page.wait_for_function("(key)=>JSON.parse(localStorage.getItem(key)).story.draft.seen.includes('hours')",arg=KEY)
                equal(state()["story"]["draft"]["seen"], ["hours"], "touch evidence collection exactly once")
                for ident in ["cost","shelf","weather"]:
                    click_action("story-visit", f'[data-id="{ident}"]')
                click_action("story-advance")
                drag_evidence('[data-story-source="desk"][data-id="cost"]','[data-story-drop="board"]')
                page.wait_for_function("(key)=>JSON.parse(localStorage.getItem(key)).story.draft.selected.includes('cost')",arg=KEY)
                equal(state()["story"]["draft"]["selected"], ["cost"], "touch evidence pin exactly once")
                screen("13b-touch-evidence")
                press = original_press
                touch.close()
            # WebKit's set_offline + reload failed internally in RC49. Use a real closed
            # origin for ALL engines instead of hiding the failure or allowing network.
            page = online_page
            server.shutdown()
            server.server_close()
            server_stopped = True
            import socket
            with socket.socket() as probe:
                probe.settimeout(1)
                assert probe.connect_ex(("127.0.0.1", server.server_port)) != 0, "origin still reachable"
            offline_page = context.new_page()
            page = offline_page
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url + "index.html?offline=1", wait_until="domcontentloaded")
            check_screen("home", "#town-heading")
            equal(state(), saved, "real disconnected origin reopen")
            screen("14-origin-disconnected")
            page.reload(wait_until="domcontentloaded")
            check_screen("home", "#town-heading")
            equal(state(), saved, "real disconnected origin reload")
            screen("15-origin-disconnected-reload")
            page.goto(url + "glossary.html", wait_until="domcontentloaded")
            loc(".word-card").wait_for(state="visible")
            screen("16-offline-glossary")
            page.goto(url+"guide.html",wait_until="domcontentloaded")
            loc('[data-tutorial="first-shopping"]').wait_for(state="visible")
            equal(page.locator(".tutorial-play").count(),0,"offline guide")
            equal(state(),saved,"offline guide read-only")
            screen("17-offline-guide")
            page.goto(url+"teacher.html?topic=logistics",wait_until="domcontentloaded")
            press('[data-demo-action="reveal"]')
            loc(".demo-difference").wait_for(state="visible")
            equal(state(),saved,"offline demo read-only")
            screen("18-offline-teacher")
            page.goto(url+"city-journey.html",wait_until="domcontentloaded")
            press('[data-journey-scenario="normal"]')
            press('[data-journey-field="produce"][data-journey-value="4"]')
            equal(loc('[data-journey-metric="produced"]').get_attribute("data-value"), "4", "offline journey")
            press('[data-journey-next]')
            loc('[data-journey-role="factory"]').wait_for(state="visible")
            equal(state(),saved,"offline journey does not write learning records")
            screen("19-offline-journey")
            page.goto(url+"city-lab.html?mode=event",wait_until="domcontentloaded")
            press('[data-event-id="harvest"]')
            press('[data-event-prediction="less"]')
            press('[data-event-reveal]')
            press('[data-event-response="produce-more"]')
            equal(loc('[data-event-result]').get_attribute("data-total"),"300","offline event money conserved")
            equal(state(),saved,"offline event read-only")
            screen("20-offline-event")
            page.goto(url+"city-free.html",wait_until="domcontentloaded")
            press('[data-free-resume]')
            loc('[data-free-phase="report"][data-day="1"]').wait_for()
            equal(loc('[data-free-stock="raw"]').get_attribute("data-after"),"2","offline saved report")
            press('[data-free-next]')
            loc('[data-free-phase="plan"][data-day="2"]').wait_for()
            page.reload(wait_until="domcontentloaded")
            press('[data-free-scenario="normal"]')
            press('[data-free-field="produce"][data-free-dir="down"]')
            equal(loc('[data-free-plan="produce"]').get_attribute("data-value"),"5","offline free control")
            press('[data-free-confirm]')
            loc('[data-free-phase="report"]').wait_for()
            equal(loc('[data-free-outcome]').get_attribute("data-total"),"300","offline free city conserved")
            equal(state(),saved,"offline free city read-only")
            screen("21-offline-free-city")
            page.goto(url+"learning-stories.html?grade=p6",wait_until="domcontentloaded")
            press('[data-learning-answer="3"]')
            press('[data-learning-reveal]')
            equal(loc('[data-learning-result]').get_attribute("data-answer"),"3","offline story")
            page.goto(url+"learning-stories.html?mode=teacher&band=advanced",wait_until="domcontentloaded")
            loc('[data-story-teacher="advanced"]').wait_for()
            press('[data-teacher-answers]')
            equal(page.locator('[data-teacher-answer]').count(),2,"offline teacher keys")
            equal(state(),saved,"offline story/teacher read-only")
            screen("22-offline-learning-story")
            page.goto(url+"passport.html",wait_until="domcontentloaded")
            loc('[data-passport-id="job-shop"]').wait_for()
            equal(loc('[data-passport-id="job-shop"]').get_attribute("data-passport-state"),"earned","offline stamp")
            equal(page.evaluate("(k)=>localStorage.getItem(k)",PASS_KEY),passport_raw,"offline passport read-only")
            equal(state(),saved,"offline passport primary records unchanged")
            press('[data-local-stop]')
            assert "停止" in loc('[data-local-reading-status]').inner_text()
            screen("23-offline-passport")
            page.goto(url+"learning-pack.html",wait_until="domcontentloaded")
            loc('[data-pack-preparing],[data-pack-purchase]').wait_for()
            equal(page.locator('[data-pack-topic]').count(),14,"fourteen public pack topics")
            pack_config=page.evaluate("async()=>{const m=await import('./learning-pack-model.mjs');return {status:m.PRODUCT.status,offer:m.purchaseInfo()};}")
            if pack_config["status"]=="published":
                offer=pack_config["offer"]
                assert offer,"published config must pass gate"
                purchase=loc('[data-pack-purchase]')
                equal(page.locator('[data-pack-purchase]').count(),1,"published checkout link")
                equal(purchase.get_attribute("href"),offer["url"],"exact verified note article")
                equal(purchase.get_attribute("target"),"_blank","external note navigation")
                assert "noopener" in purchase.get_attribute("rel") and "noreferrer" in purchase.get_attribute("rel")
                assert f"{offer['price']:,}円" in purchase.inner_text(),"confirmed price displayed"
            else:
                assert pack_config["offer"] is None
                assert page.locator('[data-pack-purchase]').count()==0,"no checkout before verified publication or during pause"
                assert loc('[data-pack-preparing]').is_visible()
            press('a[href="learning-pack-sample.html"]')
            loc('[data-pack-sample-worksheet]').wait_for()
            equal(page.locator('.pack-print-sheet').count(),3,"free three-page sample")
            equal(state(),saved,"offline pack never writes primary history")
            official_w01="https://manabitane.jp/kodomo-keizai-city/index.html?worksheet=S09-W01"
            assert page.locator('[data-pack-official-link]').count()==2
            assert page.locator('[data-pack-official-link]').evaluate_all("els=>els.every(e=>e.href===e.getAttribute('href'))")
            assert all(x==official_w01 for x in page.locator('[data-pack-official-link]').evaluate_all("els=>els.map(e=>e.href)"))
            qrs=page.locator('img[src="assets/pack-w01-qr.svg"]')
            assert qrs.count()==2
            qrs.evaluate_all("async els=>{await Promise.all(els.map(e=>e.decode()));return true;}")
            assert qrs.evaluate_all("els=>els.every(e=>e.naturalWidth>0)")
            if profile=="desktop":
                # Chromium emits actual PDF page dictionaries; count actual pages rather than HTML sections.
                pdf=page.pdf(path=str(output/"free-sample-print.pdf"),format="A4",prefer_css_page_size=True,print_background=True)
                assert len(re.findall(rb"/Type\s*/Page\b",pdf))==3,"actual A4 print must be exactly 3 pages"
                assert official_w01.encode("ascii") in pdf,"official W01 PDF annotation missing"
            equal(state(),saved,"print and QR preview do not alter primary history")
            screen("24-offline-pack-sample")
            page.goto(url+"shop-pack.html",wait_until="domcontentloaded")
            loc('[data-shop-pack-preparing],[data-shop-pack-purchase]').wait_for()
            equal(page.locator('[data-shop-pack-topic]').count(),10,"second pack topic count")
            offer=page.evaluate("async()=>{const m=await import('./shop-pack-model.mjs');return {status:m.SHOP_PACK.status,offer:m.shopPurchaseInfo()};}")
            if offer["status"]=="published":
                assert offer["offer"]
                button=loc('[data-shop-pack-purchase]')
                equal(button.get_attribute("href"),offer["offer"]["url"],"verified product article URL")
                assert f"{offer['offer']['price']:,}円" in button.inner_text()
            else:
                assert offer["offer"] is None
                assert page.locator('[data-shop-pack-purchase]').count()==0
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            press('a[href="shop-pack-sample.html"]')
            loc('[data-shop-sample-worksheet]').wait_for()
            equal(page.locator('.pack-print-sheet').count(),2,"shop sample two sections")
            equal(page.locator('#shop-sample-answers tr').count(),5,"sample answer rows")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            if profile=="desktop":
                pdf=page.pdf(path=str(output/"shop-sample-print.pdf"),format="A4",prefer_css_page_size=True,print_background=True)
                assert len(re.findall(rb"/Type\s*/Page\b",pdf))==2,"shop sample exactly two A4 pages"
            equal(state(),saved,"second pack leaves primary history unchanged")
            screen("25-offline-shop-pack-sample")
            page.goto(url+"class-pack.html",wait_until="domcontentloaded")
            loc('[data-class-pack-preparing],[data-class-pack-purchase]').wait_for()
            equal(page.locator('[data-class-pack-topic]').count(),8,"third pack topic count")
            equal(page.locator('[data-class-pack-role]').count(),7,"seven roles")
            offer=page.evaluate("async()=>{const m=await import('./class-pack-model.mjs');return {status:m.CLASS_PACK.status,offer:m.classPurchaseInfo()};}")
            if offer["status"]=="published":
                assert offer["offer"]
                button=loc('[data-class-pack-purchase]')
                equal(button.get_attribute("href"),offer["offer"]["url"],"verified product article URL")
                assert f"{offer['offer']['price']:,}円" in button.inner_text()
            else:
                assert offer["offer"] is None
                assert page.locator('[data-class-pack-purchase]').count()==0
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            press('a[href="class-pack-sample.html"]')
            loc('[data-class-sample-worksheet]').wait_for()
            equal(page.locator('.pack-print-sheet').count(),2,"class sample sections")
            equal(page.locator('#class-sample-transactions tr').count(),4,"sample transactions")
            equal(page.locator('#class-sample-answers tr').count(),8,"sample answer rows")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            if profile=="desktop":
                pdf=page.pdf(path=str(output/"class-sample-print.pdf"),format="A4",prefer_css_page_size=True,print_background=True)
                assert len(re.findall(rb"/Type\s*/Page\b",pdf))==2,"class sample exactly two A4 pages"
                assert b'https://manabitane.jp/kodomo-keizai-city/city-free.html' in pdf
            equal(state(),saved,"third pack leaves primary history unchanged")
            screen("26-offline-class-pack-sample")
            page.goto(url+"pack-catalog.html",wait_until="domcontentloaded")
            loc('[data-catalog-pack="S09-PACK-03"]').wait_for()
            equal(page.locator('[data-catalog-pack]').count(),3,"three catalog products")
            for path in ["learning-pack","shop-pack","class-pack"]:
                assert page.locator(f'a[href="{path}.html"]').count()==1
                assert page.locator(f'a[href="{path}-sample.html"]').count()==1
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            equal(state(),saved,"catalog leaves primary history unchanged")
            screen("27-offline-pack-catalog")
            print(json.dumps({"profile": profile, "passed": completed, "cache_identity": cache_info["cache"]}, ensure_ascii=False))
        except Exception:
            try: page.screenshot(path=str(output / "failure.png"), full_page=True)
            except Exception: pass
            print(json.dumps({"profile": profile, "completed": completed, "page_errors": errors}, ensure_ascii=False))
            try:
                print("FINAL_GESTURE_TRACE",json.dumps(page.evaluate("window.qaGestureTrace || []"),ensure_ascii=False),flush=True)
            except Exception:
                pass
            raise
        finally:
            browser.close()
            if not server_stopped:
                server.shutdown()
                server.server_close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--site",type=Path,default=ROOT)
    args=parser.parse_args()
    run(args.profile,args.site.resolve())
