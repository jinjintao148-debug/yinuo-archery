#!/usr/bin/env python3
"""inline_build.py — 把 foreign-site 打包成自包含 HTML（多端可打开）
- 每个 .html 的本地图片/CSS/JS 全部 base64 内联
- 输出到 dist/，每个文件独立可双击打开 / 丢微信/网盘/静态托管
- 保留原有响应式 CSS（@media 断点不动）
用法: python inline_build.py
"""
import base64, os, re, sys, mimetypes, hashlib

BASE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(BASE, "dist")
os.makedirs(DIST, exist_ok=True)

# 只打包这些目录下的 html（跳过 docs/ 内部文档、admin 后台）
SKIP_DIRS = {"docs", "admin", "dist", "node_modules", "__pycache__"}

def mime(path):
    m = mimetypes.guess_type(path)[0]
    return m or ("image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "application/octet-stream")

_cache = {}
def datauri(relpath):
    """relpath 相对于 BASE。返回 data URI，或 None（文件不存在）"""
    if relpath in _cache:
        return _cache[relpath]
    abspath = os.path.normpath(os.path.join(BASE, relpath))
    if not os.path.isfile(abspath):
        _cache[relpath] = None
        return None
    with open(abspath, "rb") as f:
        raw = f.read()
    uri = f"data:{mime(abspath)};base64," + base64.b64encode(raw).decode()
    _cache[relpath] = uri
    return uri

def resolve(ref, page_dir):
    """把 src/href 解析为相对 BASE 的路径。仅处理本地相对路径"""
    ref = ref.strip().strip('"').strip("'")
    if not ref or ref.startswith(("http://", "https://", "//", "mailto:", "tel:", "javascript:", "#", "data:")):
        return None
    # 去掉 query/hash
    ref = ref.split("?")[0].split("#")[0]
    if not ref:
        return None
    # 相对当前页面目录
    full = os.path.normpath(os.path.join(page_dir, ref))
    return full

def inline_html(html, page_path):
    page_dir = os.path.dirname(page_path)

    def sub_img(m):
        attr, ref = m.group(1), m.group(2)
        rel = resolve(ref, page_dir)
        if not rel:
            return m.group(0)
        du = datauri(rel)
        if not du:
            return m.group(0)
        # m.group(0) = '<img ... src="REF"' → replace the full src="REF" with src="DU"
        return m.group(0).replace(ref, du, 1)

    def sub_css(m):
        # <link rel="stylesheet" href="...">
        ref = re.search(r'href="([^"]+)"', m.group(0)).group(1)
        rel = resolve(ref, page_dir)
        if not rel:
            return m.group(0)
        css = datauri(rel)
        if not css:
            return m.group(0)
        return f'<style>{css.split(",", 1)[1]}</style>'

    def sub_js(m):
        ref = re.search(r'src="([^"]+)"', m.group(0)).group(1)
        rel = resolve(ref, page_dir)
        if not rel:
            return m.group(0)
        du = datauri(rel)
        if not du:
            return m.group(0)
        return f'<script>{du.split(",", 1)[1]}</script>'

    # 1. <img src=...>
    html = re.sub(r'(<img[^>]*?\bsrc=)"([^"]+)"', sub_img, html, flags=re.I)
    # 2. background-image: url(...)
    def sub_bg(m):
        url = m.group(1)
        rel = resolve(url, page_dir)
        if not rel:
            return m.group(0)
        du = datauri(rel)
        if not du:
            return m.group(0)
        return f'background-image: url({du})'
    html = re.sub(r'background-image:\s*url\(([^)]+)\)', sub_bg, html)
    # 3. <link rel=stylesheet>
    html = re.sub(r'<link[^>]*rel=["\']stylesheet["\'][^>]*>', sub_css, html, flags=re.I)
    # 4. <script src=...>（非模块、非外部 cdn）
    html = re.sub(r'<script[^>]*\ssrc="[^"]+"[^>]*></script>', sub_js, html, flags=re.I)

    return html

def main():
    count = 0
    total_in = 0
    for root, dirs, files in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if not fn.endswith(".html"):
                continue
            src = os.path.join(root, fn)
            rel_src = os.path.relpath(src, BASE)
            if rel_src.startswith("dist"):
                continue
            with open(src, encoding="utf-8") as f:
                html = f.read()
            total_in += len(html)
            out = inline_html(html, src)
            out_path = os.path.join(DIST, os.path.relpath(src, BASE))
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(out)
            count += 1

    dist_size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(DIST) for f in fs)
    print(f"packaged {count} html files")
    print(f"input html: {total_in/1024:.0f} KB -> dist total: {dist_size/1024/1024:.2f} MB")
    print(f"output: {DIST}")

if __name__ == "__main__":
    main()
