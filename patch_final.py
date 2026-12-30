# -*- coding: utf-8 -*-
"""综合补丁: 修完 P0 残留缺口
1) blog/*.html (34) 注入 chatbot (../assets/js/chatbot.js)
2) 404.html (根) + ru/404.html 注入 chatbot
3) 假WhatsApp号 8613800000000 -> 真号 8617658707328 (blog/ru/products, 跳过备份目录)
4) about.html/products.html 删除 "Video coming soon" 占位块
5) ru/contact.html "(add your export contact here)" -> 真实邮箱+WhatsApp
6) ru/*.html (7页) 导航加 Блог/Подкаст + 页脚加 Tradewheel
"""
import os, re, glob

BASE = r"C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site"
REAL_WA = "8617658707328"
FAKE_WA = "8613800000000"
TRADEWHEEL = "https://www.tradewheel.com/co/linyi-yinuo-bow-products-45068/"
EMAIL = "jinjintao148@gmail.com"

log = []
def P(*a): log.append(" ".join(str(x) for x in a))

def read(fn):
    with open(os.path.join(BASE, fn), encoding="utf-8", errors="ignore") as f:
        return f.read()

def write(fn, s):
    with open(os.path.join(BASE, fn), "w", encoding="utf-8", newline="") as f:
        f.write(s)

# ---------- 1) blog/*.html 注入 chatbot ----------
blog_files = sorted(glob.glob(os.path.join(BASE, "blog", "*.html")))
injected = 0
for fp in blog_files:
    fn = os.path.relpath(fp, BASE).replace("\\", "/")
    s = read(fn)
    if "chatbot.js" in s:
        continue
    # 在 </body> 前插入 (blog 用 ../assets/)
    if "</body>" in s:
        s = s.replace("</body>",
            '<script src="../assets/js/chatbot.js" defer></script>\n</body>', 1)
        write(fn, s)
        injected += 1
P(f"[1] blog chatbot 注入: {injected}/{len(blog_files)}")

# ---------- 2) 404 页注入 chatbot ----------
# 根 404.html (用 assets/)
fn = "404.html"
s = read(fn)
if "chatbot.js" not in s and "</body>" in s:
    s = s.replace("</body>", '<script src="assets/js/chatbot.js" defer></script>\n</body>', 1)
    write(fn, s)
    P(f"[2] {fn} chatbot 注入: OK")
else:
    P(f"[2] {fn}: 跳过 (已有或无body)")
# ru/404.html (ru 有自己的 assets/js/chatbot.js, 用 assets/)
fn = "ru/404.html"
s = read(fn)
if "chatbot.js" not in s and "</body>" in s:
    s = s.replace("</body>", '<script src="assets/js/chatbot.js" defer></script>\n</body>', 1)
    write(fn, s)
    P(f"[2] {fn} chatbot 注入: OK")
else:
    P(f"[2] {fn}: 跳过")

# ---------- 3) 假WhatsApp号替换 ----------
targets = glob.glob(os.path.join(BASE, "blog", "*.html")) + \
          glob.glob(os.path.join(BASE, "ru", "*.html")) + \
          glob.glob(os.path.join(BASE, "products", "*.html")) + \
          glob.glob(os.path.join(BASE, "ru", "products", "*.html"))
replaced_files = 0
replaced_count = 0
for fp in targets:
    fn = os.path.relpath(fp, BASE).replace("\\", "/")
    if "_blog_recycle" in fn or "_recycle" in fn:  # 跳过备份
        continue
    s = read(fn)
    if FAKE_WA in s:
        n = s.count(FAKE_WA)
        s = s.replace(FAKE_WA, REAL_WA)
        write(fn, s)
        replaced_files += 1
        replaced_count += n
P(f"[3] 假WhatsApp号替换: {replaced_count} 处 / {replaced_files} 文件")

# ---------- 4) 删除 Video coming soon 占位块 ----------
# 结构: <div class="yt-embed" ...>...Video coming soon...</div>
for fn in ["about.html", "products.html"]:
    s = read(fn)
    # 匹配整个 yt-embed div (含 Video coming soon)
    pattern = r'\s*<div class="yt-embed"[^>]*>\s*<p class="yt-placeholder">Video coming soon[^<]*</p>\s*</div>'
    new_s, n = re.subn(pattern, '', s)
    if n > 0:
        write(fn, new_s)
        P(f"[4] {fn}: 删除 Video 占位块 x{n}")
    else:
        P(f"[4] {fn}: 未匹配 (可能已删)")

# ---------- 5) ru/contact.html 真实联系方式 ----------
fn = "ru/contact.html"
s = read(fn)
old = "(add your export contact here)"
new = (f'<a href="mailto:{EMAIL}">{EMAIL}</a><br>'
       f'<a href="https://wa.me/{REAL_WA}" target="_blank" rel="noopener">+86 176 5870 7328 (WhatsApp)</a>')
if old in s:
    s = s.replace(old, new)
    write(fn, s)
    P(f"[5] {fn}: 占位文案 -> 真实联系方式 OK")
else:
    P(f"[5] {fn}: 占位文案未找到")

# ---------- 6) ru 页导航 + 页脚 ----------
ru_pages = ["ru/index.html", "ru/about.html", "ru/products.html", "ru/contact.html",
            "ru/privacy.html", "ru/terms.html", "ru/sitemap.html"]
nav_added = 0
footer_added = 0
for fn in ru_pages:
    if not os.path.exists(os.path.join(BASE, fn)):
        P(f"[6] {fn}: 不存在, 跳过")
        continue
    s = read(fn)
    changed = False
    # 6a) 导航: 在 "Получить цену" 按钮前加 Блог/Подкаст
    if "Блог" not in s and 'class="btn btn-primary btn-sm">Получить цену' in s:
        s = s.replace(
            '<a href="contact.html" class="btn btn-primary btn-sm">Получить цену</a>',
            '<a href="../blog/index.html">Блог</a>\n      '
            '<a href="../podcast.html">Подкаст</a>\n      '
            '<a href="contact.html" class="btn btn-primary btn-sm">Получить цену</a>', 1)
        nav_added += 1
        changed = True
    # 6b) 页脚: footer-bottom 加 Tradewheel
    if "tradewheel" not in s.lower() and "footer-bottom" in s:
        # 在 footer-bottom 的第一个 <span> 后加 Tradewheel 链接
        s = re.sub(
            r'(<div class="footer-bottom">\s*<span>[^<]*</span>)',
            r'\1 <a href="' + TRADEWHEEL + r'" target="_blank" rel="noopener" style="color:inherit">Tradewheel</a>',
            s, count=1)
        footer_added += 1
        changed = True
    if changed:
        write(fn, s)
P(f"[6] ru 导航 Блог/Подкаст: +{nav_added} | ru 页脚 Tradewheel: +{footer_added}")

P("\n=== 完成 ===")
with open(os.path.join(BASE, "_patch_result.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log))
print("\n".join(log))