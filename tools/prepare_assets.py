"""Copy selected QA screenshots into assets/img/<product>/ (sources are only read, never modified),
resize to max 1600px wide, save as optimised JPEG. The CafePOS demo tabs get WebP copies (≤ 200 KB each)
in assets/img/demo/. The logo and favicons are drawn by tools/make_brand_assets.py."""
from pathlib import Path
from PIL import Image

SITE = Path(__file__).resolve().parent.parent
PROJ = SITE.parent
CAFE = PROJ / "cafe_pos" / "qa_screens"
CRM = PROJ / "sales_crm" / "qa_screens"

PICKS = {
    "cafepos": [
        (CAFE / "demo/02_pos.png", "pos-screen"),
        (CAFE / "demo/04_tables.png", "tables"),
        (CAFE / "demo/03_pos_item_options.png", "item-options"),
        (CAFE / "demo/07_kitchen_board.png", "kitchen-board"),
        (CAFE / "ps_orders/5_one_bill_pay.png", "payment"),
        (CAFE / "demo/09_shift_open.png", "shift-summary"),
        (CAFE / "demo/08_reports_week.png", "reports"),
        (CAFE / "demo/10_orders.png", "orders-log"),
        (CAFE / "demo/11_menu.png", "menu"),
        (CAFE / "2026-11-28/11_delivery_apps.png", "delivery-apps"),
        (CAFE / "2026-12-04/v120_3_exe_receipt_customer.png", "receipt"),
        (CAFE / "2026-12-04/v120_4_exe_browser_kitchen_ticket_customer.png", "kitchen-ticket"),
    ],
    "playstation": [
        (CAFE / "demo/05_ps_board.png", "ps-board"),
        (CAFE / "ps_orders/6_ps_board_device_order.png", "ps-board-orders"),
        (CAFE / "ps_orders/3_room_session_cart.png", "session-cart"),
        (CAFE / "demo/06_ps_reservations.png", "reservations"),
        (CAFE / "ps_orders/5_one_bill_pay.png", "one-bill"),
        (CAFE / "demo/08_reports_week.png", "ps-reports"),
    ],
    "sales-crm": [
        (CRM / "part1/02_dashboard.png", "dashboard"),
        (CRM / "part1/03_kanban.png", "pipeline"),
        (CRM / "part1/07_leads_list.png", "leads-list"),
        (CRM / "part1/04_lead_timeline.png", "lead-timeline"),
        (CRM / "part1/09_log_call_modal.png", "log-call"),
        (CRM / "part1/05_agent_today.png", "agent-today"),
        (CRM / "part1/06_import_mapping.png", "excel-import"),
        (CRM / "part2/02_form_mapping.png", "meta-form-mapping"),
        (CRM / "part2/04_meta_lead_in_list.png", "meta-leads"),
        (CRM / "part3/04_results_preview.png", "maps-results"),
        (CRM / "part1/10_tablet_lead.png", "tablet-lead"),
    ],
}


# CafePOS page demo tabs: (source, name, crop box or None). Phone shots are cropped to one 390x844 screen.
DEMO = [
    (CAFE / "demo/02_pos.png", "cafe-pos", None),
    (CAFE / "2026-12-10/a1_waiter_tablet_portrait_tables.png", "cafe-waiter-tablet", (0, 0, 800, 900)),
    (CAFE / "2026-11-28/11_delivery_apps.png", "cafe-delivery-apps", None),
    (CAFE / "2026-12-10/a7_shift_summary_branch.png", "cafe-shift-report", None),
    (CAFE / "2026-12-11/b1_inventory_items_1366.png", "cafe-inventory", None),
    (CAFE / "2026-12-11/b2_inventory_recipe_editor.png", "cafe-recipes", None),
    (CAFE / "2026-12-16/v150_customers_list.png", "cafe-customers", None),
    (CAFE / "2026-12-16/cloud_home_390.png", "phone-home", (0, 0, 390, 844)),
    (CAFE / "2026-12-16/cloud_shift_detail_390.png", "phone-shift", (0, 0, 390, 844)),
    (CAFE / "2026-12-10/a8_ps_board_sound_bar.png", "ps-board", None),
    (CAFE / "2026-12-10/a9_ps_board_time_up.png", "ps-time-up", None),
    (CAFE / "ps_orders/3_room_session_cart.png", "ps-session-cart", None),
    (CAFE / "ps_orders/5_one_bill_pay.png", "ps-one-bill", None),
    (CAFE / "2026-12-16/cloud_branch_390.png", "phone-branch", (0, 0, 390, 844)),
]
DEMO_MAX_BYTES = 200 * 1024

# RetailPOS page gallery: QA screenshots from ../retail_pos (demo data only). Crops drop the
# "no licence / trial mode" bar at the top, and dialogs are cut out of their dimmed background.
# Shots with customer phone numbers or real brand names in the demo data are left out on purpose.
RETAIL = PROJ / "retail_pos" / "qa_screens"
RETAIL_DEMO = [
    (RETAIL / "phase_a/supermarket_1366x768_01_pos_cart.png", "retail-pos", (0, 37, 1366, 768)),
    (RETAIL / "phase_b2/supermarket_1366x768_07_pos_promotion.png", "retail-pos-promotion", (0, 37, 1366, 768)),
    (RETAIL / "phase_b1/clothing_1366x768_16_pos_credit_pay.png", "retail-credit-pay", (253, 74, 1113, 694)),
    (RETAIL / "phase_b2/supermarket_1366x768_01_promotions.png", "retail-promotions", (0, 37, 1366, 768)),
    (RETAIL / "phase_b2/supermarket_1920x1080_06_price_list_editor.png", "retail-price-list", (530, 116, 1390, 964)),
    (RETAIL / "phase_b1/clothing_1366x768_03_purchase_invoices.png", "retail-purchases", (0, 37, 1366, 768)),
    (RETAIL / "phase_b2/supermarket_1366x768_11_expiry_batches.png", "retail-expiry", (0, 37, 1366, 690)),
    (RETAIL / "phase_a/clothing_1366x768_07_labels_a4.png", "retail-labels", (0, 37, 1366, 700)),
]


def save_webp(im, dest, crop=None, max_w=1366):
    im = im.convert("RGB")
    if crop:
        im = im.crop(crop)
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    for quality in (82, 74, 66, 58, 50):
        im.save(dest, "WEBP", quality=quality, method=6)
        if dest.stat().st_size <= DEMO_MAX_BYTES:
            break
    assert dest.stat().st_size <= DEMO_MAX_BYTES, f"{dest.name} is still over 200 KB"
    return im.size, dest.stat().st_size


def save(im, dest, max_w=1600):
    im = im.convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=84, optimize=True, progressive=True)
    return im.size


def retail():
    for src, name, crop in RETAIL_DEMO:
        with Image.open(src) as im:
            size, nbytes = save_webp(im, SITE / "assets/img/demo" / f"{name}.webp", crop)
        print(f"demo/{name}.webp {size} {nbytes // 1024} KB")


def main(demo_only=False):
    if not demo_only:
        for product, items in PICKS.items():
            for src, name in items:
                with Image.open(src) as im:
                    size = save(im, SITE / "assets/img" / product / f"{name}.jpg")
                print(f"{product}/{name}.jpg {size}")
    for src, name, crop in DEMO:
        with Image.open(src) as im:
            size, nbytes = save_webp(im, SITE / "assets/img/demo" / f"{name}.webp", crop)
        print(f"demo/{name}.webp {size} {nbytes // 1024} KB")


if __name__ == "__main__":
    import sys
    if "--retail" in sys.argv:   # only the RetailPOS gallery
        retail()
    else:
        main(demo_only="--demo" in sys.argv)
        retail()
