"""Download the website's contact-form submissions from Netlify and write a CSV that SalesCRM's
importer (projects/sales_crm/app/importer.py) maps automatically.

    set NETLIFY_TOKEN=...            (PowerShell: $env:NETLIFY_TOKEN = "...")
    python tools/netlify_leads_to_csv.py <site-id> [-o leads.csv] [--form contact] [--since 2026-12-01]

    # offline / testing: convert a saved JSON list of submissions instead of calling the API
    python tools/netlify_leads_to_csv.py --from-json submissions.json -o leads.csv

The token is a Netlify personal access token (User settings > Applications). It is read from the
environment only and never written anywhere. The site id is in Site configuration > Site details.

Column headers are chosen to match SalesCRM's header synonyms exactly, so the import preview maps them
without manual work: name, phone, email, business type, source ref, tags, notes.
"source" is left out on purpose: SalesCRM only accepts its own source codes and sets "import" by default;
leads from the site are tagged "website" instead. "source ref" holds the Netlify submission id, so
re-importing the same file lets SalesCRM spot duplicates by phone and you can trace each lead back.
"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.netlify.com/api/v1"
COLUMNS = ["name", "phone", "email", "business type", "source ref", "tags", "notes"]

# Option values used by the contact forms (contact.html and en/contact.html) -> readable labels.
SERVICES = {
    "websites": "مواقع وتطبيقات ويب", "software": "برامج إدارة الشغل", "automation": "أتمتة وربط الأنظمة",
    "design": "تصميم وفيديو", "marketing": "تسويق رقمي وإعلانات", "cafepos": "CafePOS",
    "playstation": "إدارة البلايستيشن", "sales-crm": "Sales CRM", "excel-templates": "قوالب إكسل ACC30",
    "retail-pos": "كاشير المحلات", "package-basic": "باقة أساسي", "package-pro": "باقة احترافي",
    "package-custom": "باقة مخصص", "other": "حاجة تانية / مش متأكد",
}
# These codes are the same as SalesCRM's default business_type lookups (cafe, restaurant, playstation,
# retail, other); "company" isn't one of them and is kept as free text by the importer.
BUSINESS_TYPES = {"cafe", "restaurant", "playstation", "retail", "company", "other"}

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_phone(raw):
    """Same rules as the website form and SalesCRM: local format 01xxxxxxxxx."""
    d = re.sub(r"\D", "", str(raw or "").translate(_AR_DIGITS))
    if d.startswith("0020"):
        d = d[4:]
    elif d.startswith("20") and len(d) == 12:
        d = d[2:]
    if len(d) == 10 and d.startswith("1"):
        d = "0" + d
    return d


def api_get(path, token):
    req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {token}",
                                                      "User-Agent": "novatrix-leads-export"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_submissions(site_id, token, form_name):
    forms = api_get(f"/sites/{site_id}/forms", token)
    form = next((f for f in forms if f.get("name") == form_name), None)
    if not form:
        names = ", ".join(f.get("name", "?") for f in forms) or "none"
        sys.exit(f"form '{form_name}' not found on this site (forms: {names}). Has the site been deployed "
                 "and received at least one submission?")
    out, page = [], 1
    while True:
        batch = api_get(f"/forms/{form['id']}/submissions?per_page=100&page={page}", token)
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def to_row(sub):
    d = sub.get("data") or {}
    service = (d.get("service") or "").strip()
    btype = (d.get("business_type") or "").strip()
    created = (sub.get("created_at") or "")[:16].replace("T", " ")
    notes = []
    if service:
        notes.append(f"المطلوب: {SERVICES.get(service, service)}")
    if d.get("message"):
        notes.append(f"الرسالة: {d['message'].strip()}")
    notes.append(f"من فورم الموقع ({'English' if d.get('lang') == 'en' else 'عربي'}) {created}".strip())
    tags = ["website"] + ([f"service:{service}"] if service else [])
    return {
        "name": (d.get("name") or sub.get("name") or "").strip(),
        "phone": normalize_phone(d.get("phone")),
        "email": (d.get("email") or sub.get("email") or "").strip(),
        "business type": btype if btype in BUSINESS_TYPES else "",
        "source ref": f"netlify:{sub.get('id', '')}",
        "tags": ",".join(tags),
        "notes": " | ".join(notes),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("site_id", nargs="?", help="Netlify site id (API id)")
    ap.add_argument("-o", "--output", default="netlify_leads.csv")
    ap.add_argument("--form", default="contact", help="Netlify form name (default: contact)")
    ap.add_argument("--since", help="only submissions on/after this date (YYYY-MM-DD)")
    ap.add_argument("--from-json", help="read submissions from a JSON file instead of the API")
    args = ap.parse_args(argv)

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            subs = json.load(f)
    else:
        token = os.environ.get("NETLIFY_TOKEN")
        if not token or not args.site_id:
            ap.error("set NETLIFY_TOKEN in the environment and pass the site id")
        try:
            subs = fetch_submissions(args.site_id, token, args.form)
        except urllib.error.HTTPError as e:
            sys.exit(f"Netlify API error {e.code}: check the token and site id")

    if args.since:
        subs = [s for s in subs if (s.get("created_at") or "")[:10] >= args.since]
    rows = [to_row(s) for s in subs]
    rows = [r for r in rows if r["phone"] or r["name"]]
    # utf-8-sig so Excel shows Arabic correctly if someone opens the file before importing
    with open(args.output, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} lead(s) -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
