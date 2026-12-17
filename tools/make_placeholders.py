"""One-off generator for the simple 'قريباً' placeholder pages (Part 2/3 will replace them).
Output is plain static HTML; after running, run sync_chrome.py to fill header/footer."""
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
WA_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.1.6a2.6 2.6 0 0 0 1.7-1.2 2.1 2.1 0 0 0 .2-1.2c-.1-.1-.3-.2-.5-.3Z"/></svg>')

PAGES = [
    dict(file="services.html", key="services", icon="🧩", title="الخدمات",
         desc="خدمات Novatrix: مواقع وتطبيقات، أتمتة الشغل وربط الأنظمة، تصميم وفيديو، وتسويق وإعلانات.",
         h1="صفحة الخدمات <span class=\"text-grad\">قريباً</span>",
         p="بنجهّز صفحة فيها كل خدماتنا بالتفصيل: مواقع وتطبيقات، أتمتة وربط أنظمة، تصميم وفيديو، وتسويق. لحد ما تجهز، كلّمنا على الواتساب وقولنا محتاج إيه.",
         msg="عايز%20أستفسر%20عن%20خدماتكم"),
    dict(file="about.html", key="about", icon="👑", title="من نحن",
         desc="تعرّف على Novatrix — شركة برمجيات مصرية بتعمل برامج كاشير ومبيعات ومحاسبة للمحلات والشركات.",
         h1="من نحن <span class=\"text-grad\">قريباً</span>",
         p="Novatrix شركة برمجيات مصرية بتعمل برامج للمحلات والشركات، شغالة من غير نت وبتتابعها من موبايلك. الصفحة الكاملة عن الشركة والفريق جاية قريباً.",
         msg="أهلاً%20Novatrix،%20عايز%20أعرف%20أكتر%20عنكم"),
    dict(file="contact.html", key="contact", icon="💬", title="تواصل معانا",
         desc="تواصل مع Novatrix على الواتساب 01018626507 لطلب تجربة مجانية أو أي استفسار.",
         h1="تواصل <span class=\"text-grad\">معانا</span>",
         p="فورم التواصل جاي قريباً. دلوقتي أسرع طريقة إنك تكلّمنا على الواتساب: <span class=\"ltr\">0101 862 6507</span>",
         msg="أهلاً%20Novatrix،%20عايز%20أتواصل%20معاكم"),
    dict(file="pricing.html", key="pricing", icon="💎", title="الباقات",
         desc="باقات برامج Novatrix: CafePOS، إدارة البلايستيشن، Sales CRM، وقوالب إكسل ACC30.",
         h1="الباقات <span class=\"text-grad\">قريباً</span>",
         p="بنجهّز صفحة الباقات. السعر بيختلف حسب البرنامج وعدد الأجهزة والفروع، فابعتلنا تفاصيل شغلك على الواتساب ونرشّحلك الباقة المناسبة.",
         msg="عايز%20أعرف%20الباقات%20والأسعار"),
    dict(file="login.html", key="login", icon="🔐", title="دخول العملاء",
         desc="بوابة عملاء Novatrix — تابع مبيعات محلاتك وشيفتاتك من أي مكان. قريباً.",
         h1="بوابة العملاء <span class=\"text-grad\">قريباً</span>",
         p="من هنا هتقدر تدخل بحسابك وتشوف كل البرامج اللي شغال عليها، ومبيعات كل فرع، والشيفتات، والزباين اللي محتاجين متابعة. البوابة لسه تحت التجهيز.",
         msg="أهلاً%20Novatrix،%20عندي%20سؤال%20عن%20حساب%20العميل"),
    dict(file="blog/index.html", key="blog", icon="📝", title="المدونة",
         desc="مدونة Novatrix: نصايح لإدارة الكافيهات ومحلات البلايستيشن وفرق المبيعات. قريباً.",
         h1="المدونة <span class=\"text-grad\">قريباً</span>",
         p="هننزّل هنا نصايح عملية لإدارة الكافيه ومحل البلايستيشن وفريق المبيعات. تابعنا.",
         msg="أهلاً%20Novatrix،%20عايز%20أعرف%20أكتر%20عن%20برامجكم"),
]

TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl" class="no-js">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Novatrix</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#07060b">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Novatrix">
<meta property="og:locale" content="ar_EG">
<meta property="og:title" content="{title} | Novatrix">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="https://novatrix.example/{file}">
<meta property="og:image" content="https://novatrix.example/assets/img/og-logo.jpg">
<meta name="twitter:card" content="summary">
{robots}<link rel="icon" href="{p}favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{p}assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="{p}assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap">
<link rel="stylesheet" href="{p}assets/css/style.css">
</head>
<body data-page="{key}">
<!-- HEADER:START -->
<!-- HEADER:END -->

<main id="main">
  <section class="soon-page">
    <div class="container">
      <div class="soon-card reveal">
        <div class="big-icon" aria-hidden="true">{icon}</div>
        <span class="tag tag-soon">قريباً</span>
        <h1>{h1}</h1>
        <p>{p_text}</p>
        <div class="cta-actions">
          <a href="https://wa.me/201018626507?text={msg}" class="btn btn-wa btn-lg" target="_blank" rel="noopener">{wa_svg} كلّمنا على واتساب</a>
          <a href="{p}index.html" class="btn btn-ghost btn-lg">ارجع للرئيسية</a>
        </div>
      </div>
    </div>
  </section>
</main>

<!-- FOOTER:START -->
<!-- FOOTER:END -->

<a href="https://wa.me/201018626507?text={msg}" class="wa-float" target="_blank" rel="noopener" aria-label="كلّمنا على واتساب">
  {wa_svg}
</a>

<script src="{p}assets/js/main.js" defer></script>
</body>
</html>
"""


def main():
    for page in PAGES:
        depth = page["file"].count("/")
        out = SITE / page["file"]
        out.parent.mkdir(parents=True, exist_ok=True)
        robots = '<meta name="robots" content="noindex">\n' if page["key"] == "login" else ""
        out.write_text(TEMPLATE.format(p="../" * depth, p_text=page["p"], wa_svg=WA_SVG, robots=robots,
                                       **{k: v for k, v in page.items() if k != "p"}),
                       encoding="utf-8", newline="\n")
        print("wrote", page["file"])


if __name__ == "__main__":
    main()
