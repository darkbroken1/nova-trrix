assets/img/logo-novatrix.svg  wordmark (header/footer), drawn from BRAND by tools/make_brand_assets.py
assets/img/og-logo.jpg   social-share image (same tool)
assets/img/favicon-32.png, apple-touch-icon.png, ../favicon.ico  icons (same tool)
assets/img/<product>/    compressed copies of real QA screenshots (originals untouched in cafe_pos / sales_crm)
assets/img/demo/         CafePOS demo tabs: WebP copies (<= 200 KB) made by tools/prepare_assets.py --demo
assets/img/bg/           decorative backgrounds made by tools/make_backgrounds.py (ambient page backdrop, CTA band, login artwork); each JPEG has a lighter .webp copy (make_backgrounds.py --webp) that style.css prefers
assets/css/style.css     all styles; colours are CSS variables at the top
assets/js/main.js        all behaviour (nav, forms, login); contains no user-facing text. N8N_WEBHOOK_URL there is empty = disabled.
assets/js/pointer-fx.js  canvas layer: twinkling stars + a glowing orb that follows mouse / touch (off for reduced motion)
The old brand's logo files are kept in _work/old_brand/ only.
