#!/usr/bin/env python3
"""Yinuo Archery — site health scanner (dead links, images, tags, perf).
Run: python site_health.py   -> writes data/site_health_report.json + prints summary
Read-only: does NOT modify site files.
"""
import os, re, json, html, datetime, socket

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
OUT = os.path.join(BASE, "data", "site_health_report.json")

ASSET_IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")

# ---- collect all html pages ----
pages = []
for root, dirs, files in os.walk(BASE):
    dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
    for f in files:
        if f.lower().endswith(".html"):
            pages.append(os.path.relpath(os.path.join(root, f), BASE).replace("\\", "/"))
pages.sort()

report = {
    "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "base": BASE,
    "page_count": len(pages),
    "dead_links": [],       # internal link targets missing
    "broken_images": [],    # img src missing
    "missing_alt": [],      # img without alt
    "large_images": [],     # images > 300KB (perf)
    "tag_status": {},
    "perf": {},
    "sitemap": {},
    "summary": {},
}

# external domains to ignore in dead-link check
def is_external(href):
    return bool(re.match(r"^(https?:)?//", href)) or href.startswith("mailto:") or href.startswith("tel:") or href.startswith("javascript:") or href.startswith("wa.me")

def resolve_internal(href, page):
    """Resolve a relative internal href to a filesystem path (or None if non-file link)."""
    href = html.unescape(href)
    href = href.split("#")[0].split("?")[0]
    if not href:
        return None  # just an anchor on same page
    if href.startswith("/"):
        path = href.lstrip("/")
    else:
        d = os.path.dirname(page)
        path = os.path.normpath(os.path.join(d, href)).replace("\\", "/")
    # try as-is, then /index.html
    for cand in (path, path + "/index.html"):
        if os.path.isfile(os.path.join(BASE, cand)):
            return os.path.join(BASE, cand)
    return path  # may not exist -> caller flags

def page_size(p):
    return os.path.getsize(os.path.join(BASE, p)) if os.path.exists(os.path.join(BASE, p)) else 0

A_HREF = re.compile(r'<a\s[^>]*href\s*=\s*["\']([^"\']+)["\']', re.I)
IMG_SRC = re.compile(r'<img\s[^>]*src\s*=\s*["\']([^"\']+)["\']', re.I)

total_img_bytes = 0
for page in pages:
    full = os.path.join(BASE, page)
    if not os.path.isfile(full):
        continue
    try:
        txt = open(full, encoding="utf-8", errors="replace").read()
    except Exception as e:
        report["dead_links"].append({"page": page, "note": f"unreadable: {e}"})
        continue
    # links
    for m in A_HREF.finditer(txt):
        href = m.group(1).strip()
        if is_external(href):
            continue
        res = resolve_internal(href, page)
        if res is None:
            continue
        target = res if isinstance(res, str) and res.startswith(os.sep) else os.path.join(BASE, res)
        if not os.path.exists(target):
            report["dead_links"].append({"page": page, "href": href})
    # images
    for m in IMG_SRC.finditer(txt):
        src = m.group(1).strip()
        if is_external(src) or src.startswith("data:"):
            continue
        # resolve relative
        d = os.path.dirname(page)
        ipath = os.path.normpath(os.path.join(d, src)).replace("\\", "/")
        if not os.path.exists(os.path.join(BASE, ipath)):
            report["broken_images"].append({"page": page, "src": src})
        else:
            sz = os.path.getsize(os.path.join(BASE, ipath))
            total_img_bytes += sz
            if sz > 300 * 1024:
                report["large_images"].append({"page": page, "src": ipath, "kb": round(sz / 1024)})
    # alt check
    for m in re.finditer(r"<img\b[^>]*>", txt, re.I):
        tag = m.group(0)
        if not re.search(r"\balt\s*=\s*[\"\']", tag, re.I):
            report["missing_alt"].append({"page": page, "img": tag[:120]})

# ---- image audit across assets (whole folder) ----
assets_img = os.path.join(BASE, "assets", "images")
img_stats = []
if os.path.isdir(assets_img):
    for root, _, files in os.walk(assets_img):
        for f in files:
            if f.lower().endswith(ASSET_IMG_EXTS):
                p = os.path.join(root, f)
                sz = os.path.getsize(p)
                img_stats.append({"file": os.path.relpath(p, BASE).replace("\\", "/"), "kb": round(sz / 1024)})
report["perf"]["total_image_kb"] = round(total_img_bytes / 1024)
report["perf"]["largest_images"] = sorted(img_stats, key=lambda x: -x["kb"])[:15]

# ---- tag / analytics status ----
def has_in(text, *needles):
    return all(n in text for n in needles)

index_txt = open(os.path.join(BASE, "index.html"), encoding="utf-8", errors="replace").read()
cfg = json.load(open(os.path.join(BASE, "assets", "config.json"), encoding="utf-8"))
report["tag_status"] = {
    "ga4_id_set": bool(cfg.get("ga4Id")),
    "gtm_id_set": bool(cfg.get("gtmId")),
    "meta_pixel_present": ("fbq(" in index_txt) or ("connect.facebook.net" in index_txt) or ("fbevents.js" in index_txt),
    "ga4_framework_present": ("googletagmanager.com" in index_txt) or ("analytics.js" in index_txt),
    "og_tags": bool(re.search(r'property="og:title"', index_txt)),
    "jsonld": bool(re.search(r'application/ld\+json', index_txt)),
    "robots_txt": os.path.exists(os.path.join(BASE, "robots.txt")),
    "sitemap": os.path.exists(os.path.join(BASE, "sitemap.xml")),
}

# ---- sitemap vs disk ----
sm = os.path.join(BASE, "sitemap.xml")
sm_urls = []
if os.path.exists(sm):
    smt = open(sm, encoding="utf-8", errors="replace").read()
    sm_urls = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", smt)
missing_in_sm, stale_in_sm = [], []
disk_pages = set(pages)
for u in sm_urls:
    path = u.split("//")[-1].split("/", 1)[-1].strip("/")
    path = path or "index.html"
    if path == "" : path = "index.html"
    if path not in disk_pages:
        stale_in_sm.append(u)
for p in disk_pages:
    norm = p if p.endswith(".html") else p + ".html"
    if not any(u.split("//")[-1].split("/", 1)[-1].strip("/").rstrip("/") in (p, p.replace("index.html", "")) for u in sm_urls):
        # simpler: check p stem appears
        stem = os.path.splitext(p)[0]
        if not any(stem in u for u in sm_urls):
            missing_in_sm.append(p)
report["sitemap"] = {
    "urls_listed": len(sm_urls),
    "pages_on_disk": len(pages),
    "stale_urls_not_on_disk": stale_in_sm,
    "pages_missing_from_sitemap": missing_in_sm,
}

# ---- perf quick notes ----
css_files = []
for root, _, files in os.walk(os.path.join(BASE, "assets", "css")):
    for f in files:
        if f.endswith(".css"):
            cp = os.path.join(root, f)
            css_files.append({"file": os.path.relpath(cp, BASE).replace("\\", "/"), "kb": round(os.path.getsize(cp) / 1024)})
js_files = []
for root, _, files in os.walk(os.path.join(BASE, "assets", "js")):
    for f in files:
        if f.endswith(".js"):
            jp = os.path.join(root, f)
            js_files.append({"file": os.path.relpath(jp, BASE).replace("\\", "/"), "kb": round(os.path.getsize(jp) / 1024)})
report["perf"]["css"] = css_files
report["perf"]["js"] = js_files
report["perf"]["index_html_kb"] = round(page_size("index.html") / 1024, 1)
report["perf"]["products_html_kb"] = round(page_size("products.html") / 1024, 1) if os.path.exists("products.html") else 0

# ---- summary ----
report["summary"] = {
    "dead_links": len(report["dead_links"]),
    "broken_images": len(report["broken_images"]),
    "missing_alt": len(report["missing_alt"]),
    "large_images_over_300kb": len(report["large_images"]),
    "stale_sitemap": len(stale_in_sm),
    "missing_from_sitemap": len(missing_in_sm),
    "healthy": (len(report["dead_links"]) == 0 and len(report["broken_images"]) == 0
                and len(stale_in_sm) == 0 and len(missing_in_sm) == 0),
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(report, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ---- print summary ----
print("=" * 60)
print("YINUO ARCHERY — SITE HEALTH SCAN")
print("=" * 60)
print(f"Pages scanned:        {len(pages)}")
print(f"Dead internal links:  {len(report['dead_links'])}")
for d in report["dead_links"][:20]:
    print(f"   [{d['page']}] -> {d.get('href', d.get('note'))}")
print(f"Broken images:        {len(report['broken_images'])}")
for d in report["broken_images"][:20]:
    print(f"   [{d['page']}] -> {d['src']}")
print(f"Images missing alt:   {len(report['missing_alt'])}")
for d in report["missing_alt"][:10]:
    print(f"   [{d['page']}]")
print(f"Images > 300KB:       {len(report['large_images'])}")
for d in report["large_images"][:10]:
    print(f"   [{d['src']}] {d['kb']}KB")
print("-" * 60)
print("Tag status:")
for k, v in report["tag_status"].items():
    print(f"   {k:24} {'YES' if v else 'no '}")
print("-" * 60)
print(f"Sitemap: {len(sm_urls)} urls listed / {len(pages)} pages on disk")
print(f"   stale (in sitemap, not on disk): {len(stale_in_sm)}")
for u in stale_in_sm: print(f"      {u}")
print(f"   missing (on disk, not in sitemap): {len(missing_in_sm)}")
for p in missing_in_sm: print(f"      {p}")
print("-" * 60)
print(f"Perf: index {report['perf']['index_html_kb']}KB | products {report['perf']['products_html_kb']}KB | total img {report['perf']['total_image_kb']}KB")
print("   CSS:", [(c['file'].split('/')[-1], str(c['kb'])+'KB') for c in css_files])
print("   JS: ", [(c['file'].split('/')[-1], str(c['kb'])+'KB') for c in js_files])
print("   Top 5 images:", [(i['file'].split('/')[-1], str(i['kb'])+'KB') for i in report["perf"]["largest_images"][:5]])
print("=" * 60)
print("OVERALL:", "HEALTHY (no dead links / broken images / sitemap drift)" if report["summary"]["healthy"] else "ISSUES FOUND (see above)")
print(f"Report: {OUT}")
