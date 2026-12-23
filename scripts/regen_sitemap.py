#!/usr/bin/env python3
"""Regenerate sitemap.xml from the live site tree.

Scans BASE (root *.html) + products/ + blog/ + about/contact/privacy etc.
Every .html file under BASE, except:
  - ru/          (separate localized site with its own pipeline)
  - dist/        (build output, not served)
  - docs/        (internal agent docs)
  - admin (pages/names containing "admin")
  - _blog_recycle/ (blog trash)
  - *.html containing "admin" in the relative path

Uses SITE_URL as the origin. Format matches the existing sitemap.xml:
  <?xml version="1.0" encoding="UTF-8"?>
  <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url><loc>https://.../index.html</loc></url>
    ...
  </urlset>

Usage:
  python scripts/regen_sitemap.py          # writes BASE/sitemap.xml
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://yinuo-archery-production.up.railway.app"

EXCLUDE_DIRS = {"ru", "dist", "docs", "_blog_recycle", "assets", "__pycache__", ".git"}

# 不应被 Google 收录的内部/错误页
EXCLUDE_FILES = {"404.html", "_chatbot_test.html"}


def collect_html(base):
    found = []
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for f in files:
            if not f.endswith(".html"):
                continue
            full = os.path.join(root, f)
            rel = os.path.relpath(full, base).replace(os.sep, "/")
            # exclude admin pages just in case
            if "admin" in rel.lower():
                continue
            if f in EXCLUDE_FILES:
                continue
            found.append(rel)
    return sorted(found)


def collect_region_routes(base):
    """方案A 地区市场页是 server 端虚拟路由 (无 .html 文件)，单独纳入 sitemap。"""
    reg_file = os.path.join(base, "assets", "regions.json")
    codes = []
    try:
        with open(reg_file, encoding="utf-8") as f:
            for code, cfg in json.load(f).items():
                if isinstance(cfg, dict) and cfg.get("enabled"):
                    codes.append(code)
    except Exception:
        pass
    return sorted(codes)


def build_sitemap(base):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel in collect_html(base):
        url = "%s/%s" % (SITE_URL.rstrip("/"), rel)
        lines.append('  <url><loc>%s</loc></url>' % url)
    for code in collect_region_routes(base):
        # 虚拟路由，无 lastmod；priority 稍高于普通页（广告落地页）
        url = "%s/%s" % (SITE_URL.rstrip("/"), code)
        lines.append('  <url><loc>%s</loc><priority>0.8</priority></url>' % url)
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def main():
    base = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else BASE)
    content = build_sitemap(base)
    out = os.path.join(base, "sitemap.xml")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    n = content.count("<url>")
    blog_n = content.count("/blog/")
    reg_n = len(collect_region_routes(base))
    print("sitemap.xml written: %d urls (%d blog, %d region) -> %s" % (n, blog_n, reg_n, out))


if __name__ == "__main__":
    main()
