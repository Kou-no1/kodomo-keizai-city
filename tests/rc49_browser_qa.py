"""RC49 isolated HTTP browser smoke tests. Only temporary local test storage is used."""
import argparse
import functools
import json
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

def run(profile):
    engine, options = PROFILES[profile]
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/"
    output = ROOT / "qa-device" / profile
    output.mkdir(parents=True, exist_ok=True)
    completed, errors = [], []
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(**options, reduced_motion="reduce", locale="ja-JP")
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
            screen("01-home")
            enter("market-menu", "market-start", "first", ".market-product-grid")
            click_action("market-adjust", '[data-id="bread"][data-by="1"]')
            equal(state()["shopping"]["draft"]["cart"], {"bread": 1}, "tap bread")
            click_action("market-adjust", '[data-id="water"][data-by="1"]')
            equal(state()["shopping"]["draft"]["cart"], {"bread": 1, "water": 1}, "tap water")
            press('.market-basket-piece[data-id="bread"]')
            equal(state()["shopping"]["draft"]["cart"], {"water": 1}, "basket removal")
            click_action("market-adjust", '[data-id="bread"][data-by="1"]')
            screen("02-shopping")
            click_action("market-pay")
            click_action("market-payment", '[data-id="20"]')
            loc("#change-answer").fill("10")
            press('#market-change-form button[type="submit"]')
            equal(state()["shopping"]["draft"]["step"], "reflect", "payment")
            click_action("market-finish")
            check_screen("market-result", ".result-purchases")
            equal(len(state()["shopping"]["history"]), 1, "shopping saved")
            screen("03-receipt")
            enter("shop-menu", "shop-start", "stationery", ".shop-shelf-grid")
            press(".shop-supply-item")
            equal(state()["store"]["draft"]["plan"]["qty"], 1, "stock add")
            press(".shop-new")
            equal(state()["store"]["draft"]["plan"]["qty"], 0, "stock remove")
            press(".shop-supply-item")
            click_action("shop-open")
            loc(".shop-sale-board").wait_for(state="visible")
            equal(len(state()["store"]["draft"]["decisions"]), 1, "day committed")
            screen("04-store")
            enter("bank-menu", "bank-start", "account", ".bank-object-board")
            press('.bank-coin[data-bank-token^="wallet-"][data-by="5"]')
            equal(state()["bank"]["draft"]["plan"]["transfer"], 5, "bank deposit")
            press('.bank-coin[data-bank-token^="bank-"][data-by="-5"]')
            equal(state()["bank"]["draft"]["plan"]["transfer"], 0, "bank withdrawal")
            screen("05-bank")
            enter("mayor-menu", "mayor-start", "everyday", ".civic-board")
            press('[data-civic-add="school"]')
            equal(state()["mayor"]["draft"]["plan"]["allocations"]["school"], 4, "allocation")
            press('[data-civic-token^="school-"]')
            equal(state()["mayor"]["draft"]["plan"]["allocations"]["school"], 0, "return budget")
            screen("06-mayor")
            enter("logistics-menu", "logistics-start", "normal", ".cargo-order-board")
            press(".cargo-order-source")
            equal(state()["logistics"]["draft"]["plan"]["order"], 20, "cargo order")
            press(".cargo-order-piece")
            equal(state()["logistics"]["draft"]["plan"]["order"], 16, "cargo remove")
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
            snapshot = state()["cycle"]["draft"]
            press('[data-cycle-trace-action="next"]')
            equal(state()["cycle"]["draft"], snapshot, "cycle playback read-only")
            screen("09-cycle")
            enter("story-menu", "story-start", "bread-price", ".story-unopened")
            click_action("story-visit", '[data-id="cost"]')
            equal(state()["story"]["draft"]["seen"], ["cost"], "story evidence")
            screen("10-story")
            enter("trade-menu", "trade-start", "import", ".trade-object-board")
            press(".trade-cargo-source")
            equal(state()["trade"]["draft"]["quantity"], 6, "trade cargo")
            click_action("trade-predict", '[data-id="up"]')
            click_action("trade-advance")
            snapshot = state()["trade"]["draft"]
            press('[data-trade-send="import"]')
            equal(state()["trade"]["draft"], snapshot, "trade playback read-only")
            screen("11-trade")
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
            # The browser's actual service worker controls the reopened site.
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=90000)
            saved = state()
            context.set_offline(True)
            page.reload(wait_until="domcontentloaded")
            check_screen("home", "#town-heading")
            equal(state(), saved, "offline data unchanged")
            screen("12-offline")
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
                touch.close()
            print(json.dumps({"profile": profile, "passed": completed}, ensure_ascii=False))
        except Exception:
            try: page.screenshot(path=str(output / "failure.png"), full_page=True)
            except Exception: pass
            print(json.dumps({"profile": profile, "completed": completed, "page_errors": errors}, ensure_ascii=False))
            raise
        finally:
            browser.close()
            server.shutdown()
            server.server_close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=PROFILES)
    run(parser.parse_args().profile)
