"""Headless QA for the whole site (Arabic + English).

- Serves the site locally WITH the headers from _headers (so CSP violations show up as console errors).
- Opens every page at 1440px and 390px (contact + pricing also at 360px; home pages also at 1100/1025px
  for header overflow) and records console errors, failed requests and horizontal overflow.
- Saves full-page screenshots into qa_screens/novatrix/.
- Interaction checks: mobile menu (both languages), gallery lightbox, and the contact form
  (validation messages, honeypot, ?service= preselect, WhatsApp fallback — over http and file://),
  the CafePOS demo tabs (+ #playstation, lightbox per tab), the generated price table with null prices,
  the ?service=cafepos-trial form (and that nothing but the Netlify POST is sent: the n8n hook is empty),
  and that no page shows the retired brand name.
Exit code 1 if anything fails."""
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path
from urllib.parse import unquote, urlsplit, parse_qs

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent.parent
OUT = SITE / "qa_screens" / "novatrix"
OUT.mkdir(parents=True, exist_ok=True)
SKIP_DIRS = {"_work", "qa_screens", "tools"}

PAGES = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html")
               if not SKIP_DIRS & set(p.relative_to(SITE).parts))
VIEWPORTS = {"desktop": (1440, 900), "mobile": (390, 844)}
NARROW = {"contact.html", "pricing.html", "en/contact.html", "en/pricing.html",
          "products/cafepos.html", "en/products/cafepos.html"}  # also at 360px
LAPTOP = {"index.html", "en/index.html", "products/cafepos.html", "en/products/cafepos.html"}  # 1100 / 1025


def load_headers():
    headers, active = {}, False
    for line in (SITE / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            active = line.strip() == "/*"
            continue
        if active and ":" in line:
            k, v = line.strip().split(":", 1)
            headers[k.strip()] = v.strip()
    return headers


SITE_HEADERS = load_headers()


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        for k, v in SITE_HEADERS.items():
            self.send_header(k, v)
        super().end_headers()


def serve():
    handler = functools.partial(Handler, directory=str(SITE))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def shot_name(path, vp):
    return path.replace("/", "_").replace(".html", "") + f"_{vp}.png"


def check_page(ctx, base, path, vp, screenshot=True):
    page = ctx.new_page()
    errs, failed = [], []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda ex: errs.append(str(ex)))
    page.on("requestfailed", lambda r: failed.append(r.url))
    page.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.goto(base + path, wait_until="load", timeout=45000)
    try:
        page.wait_for_load_state("networkidle", timeout=4000)
    except Exception:
        pass  # Google Fonts can be slow; the page itself is loaded
    page.evaluate("""async () => { for (let y = 0; y < document.body.scrollHeight; y += 400) {
        window.scrollTo({top: y, behavior: 'instant'}); await new Promise(r => setTimeout(r, 80)); }
        window.scrollTo({top: document.body.scrollHeight, behavior: 'instant'}); await new Promise(r => setTimeout(r, 120));
        window.scrollTo({top: 0, behavior: 'instant'}); }""")
    revealed = page.evaluate("[document.querySelectorAll('.reveal.is-visible').length, document.querySelectorAll('.reveal').length]")
    page.wait_for_timeout(1000)
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    if "ox" "ivia" in page.content().lower():  # retired brand name (written split on purpose)
        errs.append("old brand name in the rendered page")
    if screenshot:
        page.screenshot(path=str(OUT / shot_name(path, vp)), full_page=True)
    page.close()
    entry = dict(page=path, viewport=vp, console_errors=errs, failed_requests=failed,
                 horizontal_overflow_px=overflow, revealed=revealed)
    ok = not errs and not failed and overflow <= 0 and revealed[0] >= revealed[1]
    return entry, ok


def check_menu(ctx, base, path, contact_href):
    page = ctx.new_page()
    page.goto(base + path, wait_until="load", timeout=45000)
    page.click(".menu-toggle")
    page.wait_for_timeout(500)
    assert page.is_visible("#nav-menu .dropdown-toggle"), f"{path}: mobile menu did not open"
    menu_h = page.locator("#nav-menu").bounding_box()["height"]
    assert menu_h > 500, f"{path}: mobile menu is clipped (height {menu_h}px)"
    assert page.locator(f"#nav-menu a[href='{contact_href}']").is_visible(), f"{path}: menu items hidden"
    assert page.locator(".lang-switch").is_visible(), f"{path}: language switcher hidden on mobile"
    page.click("#nav-menu .dropdown-toggle")
    page.wait_for_timeout(300)
    assert page.is_visible("#nav-menu .dropdown-menu a[href*='sales-crm']"), f"{path}: dropdown did not open"
    page.screenshot(path=str(OUT / shot_name(path, "menu_open_mobile")))
    page.close()


def check_lightbox(ctx, base, path, vp):
    page = ctx.new_page()
    page.goto(base + path, wait_until="load", timeout=45000)
    page.locator("[data-lightbox]").first.scroll_into_view_if_needed()
    page.locator("[data-lightbox]").first.click()
    page.wait_for_timeout(400)
    assert page.is_visible("#lightbox img"), f"{path}: lightbox did not open"
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / shot_name(path, f"lightbox_{vp}")))
    page.keyboard.press("Escape")
    assert not page.is_visible("#lightbox"), f"{path}: lightbox did not close"
    page.close()


def check_tabs(ctx, base, path, vp):
    """CafePOS demo tabs: cafe first, PlayStation on click and from #playstation; lightbox stays in its tab."""
    page = ctx.new_page()
    page.goto(base + path, wait_until="load", timeout=45000)
    page.locator("#demo").scroll_into_view_if_needed()
    assert page.is_visible("#demo [role=tablist]"), f"{path}: tab buttons hidden"
    assert page.is_visible("#demo-cafe") and not page.is_visible("#playstation"), f"{path}: cafe tab not first"
    page.click("#tab-ps")
    page.wait_for_timeout(200)
    assert page.is_visible("#playstation") and not page.is_visible("#demo-cafe"), f"{path}: PlayStation tab did not open"
    assert page.get_attribute("#tab-ps", "aria-selected") == "true", f"{path}: aria-selected not updated"
    btns = page.locator("#playstation [data-lightbox]")
    n = btns.count()
    btns.first.click()
    page.wait_for_timeout(300)
    first = page.get_attribute("#lightbox img", "src")
    assert "/demo/ps-" in first, f"{path}: lightbox opened the wrong image {first}"
    for _ in range(n):
        page.click(".lb-next")
    assert page.get_attribute("#lightbox img", "src") == first, f"{path}: lightbox left the PlayStation gallery"
    page.screenshot(path=str(OUT / shot_name(path, f"lightbox_ps_{vp}")))
    page.keyboard.press("Escape")
    page.screenshot(path=str(OUT / shot_name(path, f"tab_ps_{vp}")), full_page=False)
    # a link to #playstation (nav + the old playstation.html page) opens that tab directly
    page.goto(base + path + "#playstation", wait_until="load")
    page.wait_for_timeout(400)
    assert page.is_visible("#playstation") and not page.is_visible("#demo-cafe"), f"{path}: #playstation did not open the tab"
    page.close()


def check_prices(ctx, base, path, soon_text):
    """The generated price table: every price cell shows the 'coming soon' text while prices.json has nulls."""
    page = ctx.new_page()
    page.goto(base + path, wait_until="load", timeout=45000)
    page.locator(".price-table").scroll_into_view_if_needed()
    soon = page.locator(".price-table td.pt-soon")
    assert soon.count() == 15, f"{path}: expected 15 price cells, got {soon.count()}"
    texts = set(t.strip() for t in soon.all_inner_texts())
    assert texts == {soon_text}, f"{path}: unexpected price cell text {texts}"
    assert page.locator(".price-table td.pt-price").count() == 0, f"{path}: a real price is shown"
    assert page.locator(".price-table thead th").count() == 4, f"{path}: table needs 3 package columns"
    page.locator(".price-table").screenshot(path=str(OUT / shot_name(path, "price_table")))
    page.close()


def check_trial_form(ctx, url, base, lang, results):
    """?service=cafepos-trial: trial fields shown + required, message optional, WhatsApp fallback carries them,
    and the only request is the Netlify POST to the site itself (the n8n hook is empty, so it sends nothing)."""
    page = ctx.new_page()
    requests = []
    page.on("request", lambda r: requests.append((r.method, r.url)) if r.method != "GET" else None)
    page.goto(url + "?service=cafepos-trial", wait_until="load")
    assert page.input_value("#f-service") == "cafepos-trial", f"{lang}: trial not preselected"
    assert page.is_visible("#f-shop") and page.is_visible("#f-shop-type") and page.is_visible("#f-city"), \
        f"{lang}: trial fields hidden"
    assert not page.is_visible("#f-business"), f"{lang}: business type should be hidden for the trial"
    page.fill("#f-name", "QA Trial")
    page.fill("#f-phone", "01200000000")
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_timeout(200)
    for fid in ("f-shop", "f-shop-type", "f-city"):
        assert page.text_content(f"#{fid}-error").strip() == page.get_attribute(f"#{fid}", "data-msg-required"), \
            f"{lang}: {fid} not required"
    assert not page.text_content("#f-message-error").strip(), f"{lang}: message should be optional for the trial"
    assert not requests, f"{lang}: sent while invalid"
    page.screenshot(path=str(OUT / f"trial_form_{lang}_errors.png"), full_page=False)
    page.fill("#f-shop", "QA Cafe")
    page.select_option("#f-shop-type", "both")
    page.fill("#f-city", "QA City")
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_selector("#form-error:not([hidden])", timeout=8000)
    text = wa_text(page.get_attribute("#wa-fallback", "href"))
    for needle in ("QA Trial", "01200000000", "QA Cafe", "QA City"):
        assert needle in text, f"{lang}: trial WhatsApp text lacks '{needle}': {text}"
    assert requests and all(u.startswith(base) for _, u in requests), f"{lang}: unexpected request(s) {requests}"
    results["trial_whatsapp_text"] = text
    results["requests"] = [f"{m} {u.replace(base, '/')}" for m, u in requests]
    page.screenshot(path=str(OUT / f"trial_form_{lang}_fallback.png"), full_page=False)
    # switching to another service hides and disables the trial fields again
    page.select_option("#f-service", "automation")
    assert not page.is_visible("#f-shop") and page.is_disabled("#f-shop"), f"{lang}: trial fields stay on"
    page.close()


def wa_text(href):
    return unquote(parse_qs(urlsplit(href).query).get("text", [""])[0])


def check_form(ctx, url, lang, results):
    """Validation, honeypot, ?service= preselect and the WhatsApp fallback."""
    page = ctx.new_page()
    posts = []
    page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
    errors_js = []
    page.on("pageerror", lambda ex: errors_js.append(str(ex)))

    # 1. preselect from ?service=
    page.goto(url + "?service=automation", wait_until="load")
    assert page.input_value("#f-service") == "automation", f"{lang}: ?service= preselect failed"
    page.goto(url + "?service=not-a-service", wait_until="load")
    assert page.input_value("#f-service") == "", f"{lang}: unknown ?service= should be ignored"

    # 2. empty submit -> required messages (in the page language), nothing posted
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_timeout(200)
    for fid in ("f-name", "f-phone", "f-message"):
        expected = page.get_attribute(f"#{fid}", "data-msg-required")
        got = page.text_content(f"#{fid}-error").strip()
        assert got == expected, f"{lang}: {fid} required message missing (got '{got}')"
        assert page.get_attribute(f"#{fid}", "aria-invalid") == "true", f"{lang}: {fid} not marked invalid"
    assert page.evaluate("document.activeElement.id") == "f-name", f"{lang}: focus not moved to first error"
    results["empty_errors"] = page.text_content("#f-phone-error").strip()
    page.screenshot(path=str(OUT / f"form_{lang}_errors.png"), full_page=False)

    # 3. bad phone / bad email
    page.fill("#f-name", "QA Test")
    page.fill("#f-message", "QA message")
    for bad in ("12345", "0123456789", "+20 155 1234 567 8", "02 2345 6789"):
        page.fill("#f-phone", bad)
        page.click("form[data-contact-form] [type=submit]")
        page.wait_for_timeout(100)
        assert page.text_content("#f-phone-error").strip() == page.get_attribute("#f-phone", "data-msg-invalid"), \
            f"{lang}: '{bad}' accepted as a mobile number"
    results["bad_phone_error"] = page.text_content("#f-phone-error").strip()
    page.fill("#f-phone", "+20 100 000 0000")
    page.fill("#f-email", "not-an-email")
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_timeout(100)
    assert page.text_content("#f-email-error").strip(), f"{lang}: bad email accepted"
    page.fill("#f-email", "")
    assert not posts, f"{lang}: form posted while invalid"

    # 4. valid Arabic-digit phone accepted; POST fails on the local server -> WhatsApp fallback
    page.fill("#f-phone", "٠١٠٠٠٠٠٠٠٠٠")
    page.select_option("#f-business", "cafe")
    page.select_option("#f-service", "cafepos")
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_selector("#form-error:not([hidden])", timeout=8000)
    assert posts, f"{lang}: valid form did not POST"
    href = page.get_attribute("#wa-fallback", "href")
    text = wa_text(href)
    assert href.startswith("https://wa.me/201018626507?text="), f"{lang}: bad fallback link {href}"
    for needle in ("QA Test", "01000000000", "QA message", "CafePOS"):
        assert needle in text, f"{lang}: WhatsApp fallback text lacks '{needle}': {text}"
    results["whatsapp_fallback_text"] = text
    page.screenshot(path=str(OUT / f"form_{lang}_fallback.png"), full_page=False)

    # 5. honeypot: filled -> shows success, sends nothing
    page.reload(wait_until="load")
    posts.clear()
    page.fill("#f-name", "Bot")
    page.fill("#f-phone", "01000000000")
    page.fill("#f-message", "spam")
    page.evaluate("document.querySelector('[name=bot-field]').value = 'http://spam.example'")
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_timeout(500)
    assert page.is_visible("#form-success"), f"{lang}: honeypot submit should look successful"
    assert not posts, f"{lang}: honeypot submission was sent"
    assert not errors_js, f"{lang}: JS errors {errors_js}"
    page.close()


def check_form_file(ctx, lang):
    """Opened straight from disk (file://): POST can't work, the fallback must appear."""
    path = SITE / ("en/contact.html" if lang == "en" else "contact.html")
    page = ctx.new_page()
    page.goto(path.as_uri(), wait_until="load")
    page.fill("#f-name", "QA File")
    page.fill("#f-phone", "01100000000")
    page.fill("#f-message", "from file")
    page.click("form[data-contact-form] [type=submit]")
    page.wait_for_selector("#form-error:not([hidden])", timeout=5000)
    assert "QA File" in wa_text(page.get_attribute("#wa-fallback", "href")), f"{lang}: file:// fallback text wrong"
    page.close()


def main():
    httpd = serve()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/"
    report, problems, interactions = [], [], {}
    with sync_playwright() as p:
        browser = None
        for channel in ("chrome", "msedge", None):  # prefer an installed browser, no download needed
            try:
                browser = p.chromium.launch(channel=channel) if channel else p.chromium.launch()
                print("browser:", channel or "playwright chromium")
                break
            except Exception:
                continue
        if browser is None:
            sys.exit("No Chromium-based browser available for headless QA")

        runs = [(vp, w, h, PAGES, True) for vp, (w, h) in VIEWPORTS.items()]
        runs += [("narrow360", 360, 780, sorted(NARROW), True),
                 ("laptop1100", 1100, 800, sorted(LAPTOP), False),
                 ("laptop1025", 1025, 800, sorted(LAPTOP), False)]
        for vp, w, h, pages, shots in runs:
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            for path in pages:
                entry, ok = check_page(ctx, base, path, vp, screenshot=shots)
                print(f"  {'ok ' if ok else 'BAD'} {vp:10} {path}", flush=True)
                report.append(entry)
                if not ok:
                    problems.append(entry)
            ctx.close()

        failures = []

        def attempt(name, fn, *args):
            try:
                fn(*args)
                interactions[name] = "ok"
            except AssertionError as e:
                interactions[name] = f"FAIL: {e}"
                failures.append(str(e))

        mob = browser.new_context(viewport={"width": 390, "height": 844})
        attempt("menu_ar", check_menu, mob, base, "products/cafepos.html", "../contact.html")
        attempt("menu_en", check_menu, mob, base, "en/services.html", "contact.html")
        attempt("lightbox_en_mobile", check_lightbox, mob, base, "en/products/cafepos.html", "mobile")
        attempt("tabs_ar_mobile", check_tabs, mob, base, "products/cafepos.html", "mobile")
        attempt("prices_ar_cafepos_mobile", check_prices, mob, base, "products/cafepos.html", "السعر قريبًا — اسألنا")
        mob.close()
        desk = browser.new_context(viewport={"width": 1440, "height": 900})
        attempt("lightbox_ar_desktop", check_lightbox, desk, base, "products/cafepos.html", "desktop")
        attempt("tabs_ar_desktop", check_tabs, desk, base, "products/cafepos.html", "desktop")
        attempt("tabs_en_desktop", check_tabs, desk, base, "en/products/cafepos.html", "desktop")
        for path, soon in (("products/cafepos.html", "السعر قريبًا — اسألنا"), ("pricing.html", "السعر قريبًا — اسألنا"),
                           ("en/products/cafepos.html", "Price coming soon — ask us"),
                           ("en/pricing.html", "Price coming soon — ask us")):
            attempt(f"prices_{path.replace('/', '_')}", check_prices, desk, base, path, soon)
        for lang, path in (("ar", "contact.html"), ("en", "en/contact.html")):
            res = {}
            attempt(f"trial_form_{lang}", check_trial_form, desk, base + path, base, lang, res)
            interactions[f"trial_form_{lang}_details"] = res
        for lang, path in (("ar", "contact.html"), ("en", "en/contact.html")):
            res = {}
            attempt(f"form_{lang}", check_form, desk, base + path, lang, res)
            interactions[f"form_{lang}_details"] = res
            attempt(f"form_{lang}_file", check_form_file, desk, lang)
        desk.close()
        browser.close()
    httpd.shutdown()

    (OUT / "qa_report.json").write_text(json.dumps({"pages": report, "interactions": interactions},
                                                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"checked {len(report)} page loads over {len(PAGES)} pages; screenshots in {OUT}")
    for k, v in interactions.items():
        print(f"  {k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}")
    for pr in problems:
        print("PROBLEM", json.dumps(pr, ensure_ascii=False))
    for f in failures:
        print("FAIL", f)
    bad = problems or failures
    print("OK — no console errors, failed requests, overflow or interaction failures" if not bad
          else f"{len(problems)} page problem(s), {len(failures)} interaction failure(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
