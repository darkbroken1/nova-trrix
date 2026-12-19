"""Optional maintenance helper (not a build step — the site is plain static HTML).

Every page contains shared blocks inline, between marker comments:
    <!-- HEAD:START --> ... <!-- HEAD:END -->        canonical, hreflang, Open Graph url/locale, icons, CSS
    <!-- HEADER:START --> ... <!-- HEADER:END -->    skip link + header + language switcher
    <!-- FOOTER:START --> ... <!-- FOOTER:END -->    footer
    <!-- FAQLD:START --> ... <!-- FAQLD:END -->      FAQPage JSON-LD, generated from the page's .faq <details>
    <!-- ORGLD:START --> ... <!-- ORGLD:END -->      Organization JSON-LD (home pages only)
    <!-- PRICES:START --> ... <!-- PRICES:END -->    CafePOS package cards, generated from tools/prices.json
    <!-- RETAIL_PRICES:START --> ... <!-- RETAIL_PRICES:END -->  RetailPOS package cards, same source
Edit the templates below, then run `python tools/sync_chrome.py` to rewrite those blocks in all pages
(Arabic pages at the root, English pages under en/). It also regenerates sitemap.xml and robots.txt.

The active nav item is read from <body data-page="...">, the language from <html lang="...">.
The brand name lives in BRAND / BRAND_UPPER below — change it everywhere with `python tools/set_brand.py NewName`.
The site's absolute URL lives in DOMAIN below — change it with `python tools/set_domain.py https://new-domain`.
"""
import html as htmllib
import json
import re
from pathlib import Path

BRAND = "Novatrix"            # display name, used in titles, header/footer, JSON-LD and copy (Latin script on both languages)
BRAND_UPPER = "NOVATRIX"      # upper-case form (kept for any all-caps use; set_brand.py rewrites it too)
LOGO = "assets/img/logo-novatrix.svg"  # wordmark drawn from BRAND by tools/make_brand_assets.py

SITE = Path(__file__).resolve().parent.parent
DOMAIN = "https://novatrix.example"
PRICES_FILE = SITE / "tools" / "prices.json"

SKIP_DIRS = {"_work", "qa_screens", "tools"}
# Netlify serves 404.html for any missing path, so its links must be root-absolute.
ROOT_ABSOLUTE = {"404.html"}

HEAD = """<!-- HEAD:START -->
<meta name="theme-color" content="#07060b">
<meta property="og:site_name" content="{brand}">
{seo}
<link rel="icon" href="{r}favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{r}assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="{r}assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap">
<link rel="stylesheet" href="{r}assets/css/style.css">
<!-- HEAD:END -->"""

HEADER_AR = """<!-- HEADER:START -->
<a class="skip-link" href="#main">تخطّى إلى المحتوى</a>
<header class="site-header">
  <div class="container nav">
    <a href="{p}index.html" class="brand" aria-label="{brand} - الرئيسية">
      <img class="brand-logo" src="{r}{logo}" alt="{brand}" width="{logo_w}" height="48">
    </a>
    <ul class="nav-menu" id="nav-menu">
      <li><a href="{p}index.html"{a_home}>الرئيسية</a></li>
      <li class="dropdown">
        <button class="dropdown-toggle" type="button" aria-expanded="false" aria-haspopup="true"{a_products}>البرامج
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
        </button>
        <ul class="dropdown-menu">
          <li><a href="{p}products/cafepos.html"><span class="dm-icon" aria-hidden="true">☕</span><span><strong>CafePOS</strong><small>للكافيهات وصالات البلايستيشن</small></span></a></li>
          <li><a href="{p}products/cafepos.html#playstation"><span class="dm-icon" aria-hidden="true">🎮</span><span><strong>صالات البلايستيشن</strong><small>عدّاد لكل جهاز جوه CafePOS</small></span></a></li>
          <li><a href="{p}products/sales-crm.html"><span class="dm-icon" aria-hidden="true">📞</span><span><strong>Sales CRM</strong><small>للكول سنتر وفرق المبيعات</small></span></a></li>
          <li><a href="{p}products/excel-templates.html"><span class="dm-icon" aria-hidden="true">📊</span><span><strong>قوالب إكسل ACC30</strong><small>15 قالب محاسبة عربي وإنجليزي</small></span></a></li>
          <li><a href="{p}products/retail-pos.html"><span class="dm-icon" aria-hidden="true">🛒</span><span><strong>كاشير المحلات</strong><small>للسوبر ماركت ومحلات الملابس</small></span></a></li>
        </ul>
      </li>
      <li><a href="{p}services.html"{a_services}>الخدمات</a></li>
      <li><a href="{p}pricing.html"{a_pricing}>الباقات</a></li>
      <li><a href="{p}about.html"{a_about}>من نحن</a></li>
      <li><a href="{p}contact.html"{a_contact}>تواصل</a></li>
      <li class="mobile-only"><a href="{p}login.html"{a_login}>دخول العملاء</a></li>
    </ul>
    <div class="nav-actions">
      <a href="{alt}" class="lang-switch" hreflang="en" lang="en" aria-label="English version">EN</a>
      <a href="{p}login.html" class="btn btn-primary btn-sm">دخول العملاء</a>
      <button class="menu-toggle" type="button" aria-controls="nav-menu" aria-expanded="false" aria-label="فتح القائمة"><span></span></button>
    </div>
  </div>
</header>
<!-- HEADER:END -->"""

HEADER_EN = """<!-- HEADER:START -->
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container nav">
    <a href="{p}index.html" class="brand" aria-label="{brand} - Home">
      <img class="brand-logo" src="{r}{logo}" alt="{brand}" width="{logo_w}" height="48">
    </a>
    <ul class="nav-menu" id="nav-menu">
      <li><a href="{p}index.html"{a_home}>Home</a></li>
      <li class="dropdown">
        <button class="dropdown-toggle" type="button" aria-expanded="false" aria-haspopup="true"{a_products}>Products
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
        </button>
        <ul class="dropdown-menu">
          <li><a href="{p}products/cafepos.html"><span class="dm-icon" aria-hidden="true">☕</span><span><strong>CafePOS</strong><small>For cafés and PlayStation lounges</small></span></a></li>
          <li><a href="{p}products/cafepos.html#playstation"><span class="dm-icon" aria-hidden="true">🎮</span><span><strong>PlayStation lounges</strong><small>A timer per console, inside CafePOS</small></span></a></li>
          <li><a href="{p}products/sales-crm.html"><span class="dm-icon" aria-hidden="true">📞</span><span><strong>Sales CRM</strong><small>For call centers and sales teams</small></span></a></li>
          <li><a href="{p}products/excel-templates.html"><span class="dm-icon" aria-hidden="true">📊</span><span><strong>ACC30 Excel templates</strong><small>15 accounting templates, Arabic &amp; English</small></span></a></li>
          <li><a href="{p}products/retail-pos.html"><span class="dm-icon" aria-hidden="true">🛒</span><span><strong>Retail POS</strong><small>For supermarkets and clothing shops</small></span></a></li>
        </ul>
      </li>
      <li><a href="{p}services.html"{a_services}>Services</a></li>
      <li><a href="{p}pricing.html"{a_pricing}>Pricing</a></li>
      <li><a href="{p}about.html"{a_about}>About</a></li>
      <li><a href="{p}contact.html"{a_contact}>Contact</a></li>
      <li class="mobile-only"><a href="{p}login.html"{a_login}>Client login</a></li>
    </ul>
    <div class="nav-actions">
      <a href="{alt}" class="lang-switch" hreflang="ar" lang="ar" aria-label="النسخة العربية">عربي</a>
      <a href="{p}login.html" class="btn btn-primary btn-sm">Client login</a>
      <button class="menu-toggle" type="button" aria-controls="nav-menu" aria-expanded="false" aria-label="Open menu"><span></span></button>
    </div>
  </div>
</header>
<!-- HEADER:END -->"""

FOOTER_AR = """<!-- FOOTER:START -->
<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-about">
        <a href="{p}index.html" class="brand"><img class="brand-logo" src="{r}{logo}" alt="{brand}" width="{logo_w}" height="48" loading="lazy"></a>
        <p>شركة برمجيات مصرية. بنعمل برامج كاشير ومبيعات ومحاسبة للمحلات والشركات، شغالة جوه المحل من غير نت وبتوصلك تقاريرها على الموبايل.</p>
      </div>
      <div>
        <h4>البرامج</h4>
        <ul>
          <li><a href="{p}products/cafepos.html">CafePOS</a></li>
          <li><a href="{p}products/cafepos.html#playstation">صالات البلايستيشن</a></li>
          <li><a href="{p}products/sales-crm.html">Sales CRM</a></li>
          <li><a href="{p}products/excel-templates.html">قوالب إكسل ACC30</a></li>
          <li><a href="{p}products/retail-pos.html">كاشير المحلات</a></li>
        </ul>
      </div>
      <div>
        <h4>الشركة</h4>
        <ul>
          <li><a href="{p}services.html">الخدمات</a></li>
          <li><a href="{p}pricing.html">الباقات</a></li>
          <li><a href="{p}about.html">من نحن</a></li>
          <li><a href="{p}blog/index.html">المدونة</a></li>
          <li><a href="{p}login.html">دخول العملاء</a></li>
        </ul>
      </div>
      <div>
        <h4>تواصل</h4>
        <ul>
          <li><a href="https://wa.me/201018626507" target="_blank" rel="noopener">واتساب: <span class="ltr">0101 862 6507</span></a></li>
          <li><a href="{p}contact.html">صفحة التواصل</a></li>
          <li><a href="{alt}" hreflang="en" lang="en">English</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© <span data-year>2026</span> {brand}. كل الحقوق محفوظة.</span>
      <span>صُنع في مصر</span>
    </div>
  </div>
</footer>
<script src="{r}assets/js/pointer-fx.js" defer></script>
<!-- FOOTER:END -->"""

FOOTER_EN = """<!-- FOOTER:START -->
<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-about">
        <a href="{p}index.html" class="brand"><img class="brand-logo" src="{r}{logo}" alt="{brand}" width="{logo_w}" height="48" loading="lazy"></a>
        <p>An Egyptian software company. We build POS, sales and accounting software for shops and companies. It runs inside the shop without internet and sends its reports to your phone.</p>
      </div>
      <div>
        <h4>Products</h4>
        <ul>
          <li><a href="{p}products/cafepos.html">CafePOS</a></li>
          <li><a href="{p}products/cafepos.html#playstation">PlayStation lounges</a></li>
          <li><a href="{p}products/sales-crm.html">Sales CRM</a></li>
          <li><a href="{p}products/excel-templates.html">ACC30 Excel templates</a></li>
          <li><a href="{p}products/retail-pos.html">Retail POS</a></li>
        </ul>
      </div>
      <div>
        <h4>Company</h4>
        <ul>
          <li><a href="{p}services.html">Services</a></li>
          <li><a href="{p}pricing.html">Pricing</a></li>
          <li><a href="{p}about.html">About</a></li>
          <li><a href="{p}blog/index.html">Blog</a></li>
          <li><a href="{p}login.html">Client login</a></li>
        </ul>
      </div>
      <div>
        <h4>Contact</h4>
        <ul>
          <li><a href="https://wa.me/201018626507" target="_blank" rel="noopener">WhatsApp: <span class="ltr">+20 101 862 6507</span></a></li>
          <li><a href="{p}contact.html">Contact page</a></li>
          <li><a href="{alt}" hreflang="ar" lang="ar">العربية</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© <span data-year>2026</span> {brand}. All rights reserved.</span>
      <span>Made in Egypt</span>
    </div>
  </div>
</footer>
<script src="{r}assets/js/pointer-fx.js" defer></script>
<!-- FOOTER:END -->"""

NAV_KEYS = ["home", "products", "services", "pricing", "about", "contact", "login"]

# Tags that used to sit loose in Part 1 <head>s and now live inside the HEAD block (removed once, on migration).
LEGACY_HEAD = re.compile(
    r'^[ \t]*<(?:meta name="theme-color"|meta property="og:site_name"|meta property="og:locale"|meta property="og:url"'
    r'|link rel="icon"|link rel="apple-touch-icon"|link rel="preconnect"|link rel="stylesheet")[^>]*>\n', re.M)


def site_pages():
    return sorted(p for p in SITE.rglob("*.html") if not SKIP_DIRS & set(p.relative_to(SITE).parts))


def rel_of(path):
    return path.relative_to(SITE).as_posix()


def equivalent(rel):
    """The same page in the other language, if it exists (used for hreflang)."""
    other = rel[3:] if rel.startswith("en/") else "en/" + rel
    return other if (SITE / other).exists() else None


def switch_target(rel):
    """Where the language switcher goes: the equivalent page, or the closest index if there is none."""
    eq = equivalent(rel)
    if eq:
        return eq
    en = rel.startswith("en/")
    if "blog/" in rel:
        return "blog/index.html" if en else "en/blog/index.html"
    return "index.html" if en else "en/index.html"


def url_of(rel):
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    return f"{DOMAIN}/{rel}"


def is_noindex(html):
    return bool(re.search(r'<meta name="robots" content="[^"]*noindex', html))


def seo_lines(rel, lang, html):
    url = url_of(rel)
    out = [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">',
           f'<meta property="og:locale" content="{"en_US" if lang == "en" else "ar_EG"}">']
    eq = equivalent(rel)
    if eq and not is_noindex(html):
        out.append(f'<meta property="og:locale:alternate" content="{"ar_EG" if lang == "en" else "en_US"}">')
        ar_rel, en_rel = (eq, rel) if lang == "en" else (rel, eq)
        out += [f'<link rel="alternate" hreflang="ar" href="{url_of(ar_rel)}">',
                f'<link rel="alternate" hreflang="en" href="{url_of(en_rel)}">',
                f'<link rel="alternate" hreflang="x-default" href="{url_of(ar_rel)}">']
    return "\n".join(out)


def faq_jsonld(html):
    items = re.findall(r"<summary>(.*?)</summary>\s*<div class=\"faq-body\">(.*?)</div>", html, re.S)
    if not items:
        return None

    def plain(s):
        return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", "", s))).strip()

    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
        for q, a in items]}
    body = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<!-- FAQLD:START -->\n<script type="application/ld+json">\n{body}\n</script>\n<!-- FAQLD:END -->'


ORG_DESCRIPTION = {
    "ar": "شركة برمجيات وأتمتة مصرية بتعمل برامج كاشير ومبيعات ومحاسبة وأدوات عملية للشركات والمحلات الصغيرة.",
    "en": "An Egyptian software and automation studio building POS, sales and accounting software and practical tools "
          "for small businesses.",
}
# TODO: Hossam — this is the current WhatsApp placeholder number (also in main.js WA_NUMBER and the pages).
ORG_PHONE = "+201018626507"
LEGACY_ORG = re.compile(r'<script type="application/ld\+json">\n\{\n "@context": "https://schema.org",\n'
                        r' "@type": "Organization".*?</script>\n', re.S)


def org_jsonld(lang):
    data = {"@context": "https://schema.org", "@type": "Organization", "@id": f"{DOMAIN}/#org", "name": BRAND,
            "url": f"{DOMAIN}/en/" if lang == "en" else f"{DOMAIN}/", "logo": f"{DOMAIN}/assets/img/og-logo.jpg",
            "description": ORG_DESCRIPTION[lang], "areaServed": {"@type": "Country", "name": "Egypt"},
            "contactPoint": {"@type": "ContactPoint", "telephone": ORG_PHONE, "contactType": "customer service",
                             "availableLanguage": ["ar", "en"]}}
    body = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<!-- ORGLD:START -->\n<script type="application/ld+json">\n{body}\n</script>\n<!-- ORGLD:END -->'


# ---------- Package prices (single source: tools/prices.json) ----------
PRICE_TEXT = {
    "ar": {"money": "{v} ج.م", "once": "بتدفعها مرة واحدة", "featured": "الباقة المرشحة", "soon": "قريبًا",
           "pick": "اختار {name}", "trial": "اطلب نسخة تجريبية", "ask": "اسألنا عن الباقة المناسبة",
           "cafe_trial": "جرّبه 14 يوم ببلاش",
           "label": "باقات {product}",
           "first_year": "الدفع مرة واحدة، ومعاه أول سنة من الـ CRM أونلاين (قريبًا) والتحديثات والدعم.",
           "renewal_t": "التجديد من السنة التانية",
           "renewal": "{v} في السنة: الـ CRM أونلاين والتحديثات والدعم. لو مجددتش، الكاشير بيفضل شغال عادي.",
           "device_t": "جهاز كاشير زيادة", "device": "{v} للجهاز.",
           "sub_t": "اشتراك سنوي بدل الدفع مرة واحدة", "sub": "{v} في السنة.",
           "offer_t": "عرض الإطلاق", "offer": "خصم {pct}% لأول {n} محلات، مقابل رأيك مكتوب أو فيديو عن البرنامج.",
           "currency": "الأسعار بالجنيه المصري."},
    "en": {"money": "EGP {v}", "once": "paid once", "featured": "Recommended", "soon": "Coming soon",
           "pick": "Choose {name}", "trial": "Ask for a trial copy", "ask": "Ask which package fits",
           "cafe_trial": "Try it free for 14 days",
           "label": "{product} packages",
           "first_year": "Paid once, with the first year of online CRM (coming soon), updates and support included.",
           "renewal_t": "Renewal from the second year",
           "renewal": "{v} a year: online CRM, updates and support. If you don't renew, the till keeps working as normal.",
           "device_t": "Extra cashier PC", "device": "{v} per PC.",
           "sub_t": "Yearly subscription instead of paying once", "sub": "{v} a year.",
           "offer_t": "Launch offer", "offer": "{pct}% off for the first {n} shops, in return for a written review or a video about the program.",
           "currency": "Prices are in Egyptian pounds."},
}
PRODUCT_NAME = {"cafepos": {"ar": "CafePOS", "en": "CafePOS"},
                "retailpos": {"ar": "كاشير المحلات", "en": "Retail POS"}}


def load_prices():
    return json.loads(PRICES_FILE.read_text(encoding="utf-8"))


def money(value, t):
    return t["money"].format(v=f"{value:,}")


def price_block(product, lang, p):
    """Package cards + renewal / add-ons for one product, between its marker comments."""
    cfg = load_prices()
    prod, t = cfg["products"][product], PRICE_TEXT[lang]
    marker, service = prod["marker"], prod["service"]
    cards = []
    for i, pkg in enumerate(prod["packages"]):
        name = pkg["name"][lang]
        feats = []
        for f in pkg["features"]:
            tag = f' <span class="tag tag-soon">{t["soon"]}</span>' if f.get("soon") else ""
            feats.append(f'        <li>{f[lang]}{tag}</li>')
        featured = pkg.get("featured")
        badge = f'<span class="tag tag-purple">{t["featured"]}</span>' if featured else ""
        delay = f' style="--d:.{i * 8:02d}s"' if i else ""
        btn = "btn-primary" if featured else "btn-ghost"
        href = f'{p}contact.html?service={service}-{pkg["key"]}#form'
        cards.append(f"""    <div class="card plan price-plan{' featured' if featured else ''} reveal"{delay}>
      {badge}<h3>{name}</h3>
      <p class="plan-price"><strong>{money(pkg["price"], t)}</strong> <small>{t["once"]}</small></p>
      <p class="plan-for">{pkg["for"][lang]}</p>
      <ul class="check-list">
{chr(10).join(feats)}
      </ul>
      <a href="{href}" class="btn {btn}">{t["pick"].format(name=name)}</a>
    </div>""")
    offer = cfg.get("launch_offer")
    extras = [(t["renewal_t"], t["renewal"].format(v=money(prod["renewal_yearly"], t))),
              (t["device_t"], t["device"].format(v=money(prod["extra_device"], t))),
              (t["sub_t"], t["sub"].format(v=money(prod["annual_subscription"], t)))]
    if offer:
        extras.append((t["offer_t"], t["offer"].format(pct=offer["percent"], n=offer["shops"])))
    extra_html = "\n".join(f'    <li><strong>{k}:</strong> {v}</li>' for k, v in extras)
    trial_label = t["cafe_trial"] if product == "cafepos" else t["trial"]
    label = t["label"].format(product=PRODUCT_NAME[product][lang])
    return f"""<!-- {marker}:START -->
<div class="plans price-plans">
{chr(10).join(cards)}
</div>
<p class="pt-note">{t["first_year"]}</p>
<div class="pt-extras reveal">
  <ul>
{extra_html}
  </ul>
  <p class="pt-currency">{t["currency"]}</p>
</div>
<div class="pt-actions">
  <a href="{p}contact.html?service={prod["trial_service"]}#form" class="btn btn-primary">{trial_label}</a>
  <a href="{p}contact.html?service={service}#form" class="btn btn-ghost">{t["ask"]}</a>
</div>
<!-- {marker}:END -->"""


def logo_width():
    """Width of the wordmark at its 48 px height, read from the SVG so the <img> keeps the right aspect ratio."""
    m = re.search(r'viewBox="0 0 (\d+) 48"', (SITE / LOGO).read_text(encoding="utf-8"))
    return m.group(1) if m else "200"


def render(template, page, **vals):
    vals.setdefault("brand", BRAND)
    vals.setdefault("logo", LOGO)
    vals.setdefault("logo_w", logo_width())
    for k in NAV_KEYS:
        vals[f"a_{k}"] = ' aria-current="page"' if k == page else ""
    if page == "products":  # a <button> can't carry aria-current="page"; mark it with a class instead
        vals["a_products"] = ' data-active="true"'
    return template.format(**vals)


def replace_block(html, name, block, before="</head>"):
    pat = re.compile(rf"<!-- {name}:START -->.*?<!-- {name}:END -->", re.S)
    if pat.search(html):
        return pat.sub(lambda _: block or "", html)
    if block:
        return html.replace(before, block + "\n" + before, 1)
    return html


def sync_page(path):
    html = path.read_text(encoding="utf-8")
    rel = rel_of(path)
    depth = len(path.relative_to(SITE).parts) - 1
    lang = "en" if re.search(r'<html[^>]*lang="en"', html) else "ar"
    if rel in ROOT_ABSOLUTE:
        r = "/"
        p = "/en/" if lang == "en" else "/"
        alt = "/" + switch_target(rel)
    else:
        r = "../" * depth
        p = "../" * (depth - 1) if lang == "en" else r
        alt = r + switch_target(rel)
    m = re.search(r'<body[^>]*data-page="([^"]+)"', html)
    page = m.group(1) if m else ""

    if "<!-- HEAD:START -->" not in html:  # one-time migration of Part 1 heads
        html = LEGACY_HEAD.sub("", html)
    if page == "home" and "<!-- ORGLD:START -->" not in html:  # one-time migration of the hand-written block
        html = LEGACY_ORG.sub("", html, count=1)
    head = HEAD.format(r=r, seo=seo_lines(rel, lang, html), brand=BRAND)
    new = replace_block(html, "HEAD", head)
    new = replace_block(new, "HEADER", render(HEADER_EN if lang == "en" else HEADER_AR, page, p=p, r=r, alt=alt))
    new = replace_block(new, "FOOTER", render(FOOTER_EN if lang == "en" else FOOTER_AR, page, p=p, r=r, alt=alt))
    new = replace_block(new, "FAQLD", faq_jsonld(new))
    if page == "home":
        new = replace_block(new, "ORGLD", org_jsonld(lang))
    for product, prod in load_prices()["products"].items():  # only where a page asks for the block
        if f"<!-- {prod['marker']}:START -->" in new:
            new = replace_block(new, prod["marker"], price_block(product, lang, p))
    if new != path.read_text(encoding="utf-8"):
        path.write_text(new, encoding="utf-8", newline="\n")
        print("updated", rel)
    return rel, is_noindex(new)


def write_sitemap(entries):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for rel in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{url_of(rel)}</loc>")
        eq = equivalent(rel)
        if eq:
            ar_rel, en_rel = (eq, rel) if rel.startswith("en/") else (rel, eq)
            lines.append(f'    <xhtml:link rel="alternate" hreflang="ar" href="{url_of(ar_rel)}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="en" href="{url_of(en_rel)}"/>')
        lines.append("  </url>")
    lines.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (SITE / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /qa_screens/\nDisallow: /_work/\n\n"
        "# Generated by tools/sync_chrome.py — the domain comes from DOMAIN there (see tools/set_domain.py).\n"
        f"Sitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8", newline="\n")
    print(f"sitemap.xml: {len(entries)} urls")


def main():
    entries = []
    for path in site_pages():
        rel, noindex = sync_page(path)
        if not noindex:
            entries.append(rel)
    # Arabic first, then English, home pages on top
    entries.sort(key=lambda r: (r.startswith("en/"), r.count("/"), r != "index.html" and r != "en/index.html", r))
    write_sitemap(entries)


if __name__ == "__main__":
    main()
