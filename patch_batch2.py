# -*- coding: utf-8 -*-
"""第二批: t3收尾 + blog注入 + 假号替换
1) 全站假WhatsApp号 wa.me/8613800000000 -> 真号 8617658707328 (blog/ru/products, 跳过_blog_recycle)
2) about.html / products.html 删除 "Video coming soon" 视频占位 section
3) ru/contact.html 占位联系方式 -> 真实 email/WhatsApp
4) region.html 页脚加 email/WhatsApp/Tradewheel
5) blog/*.html 注入 chatbot.js (34页)
"""
import os, re, glob

BASE = "C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site"
REAL_WA = "8617658707328"
FAKE_WA = "8613800000000"
TRADEWHEEL = "https://www.tradewheel.com/co/linyi-yinuo-bow-products-45068/"
EMAIL = "jinjintao148@gmail.com"

log = []
def P(*a): log.append(" ".join(str(x) for x in a))

def read(p): return open(p, encoding="utf-8", errors="ignore").read()
def write(p, s): open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---- 1) 假号替换 ----
n_wa = 0
targets = []
for d in ["blog", "ru", "products"]:
    targets += glob.glob(f"{BASE}/{d}/**/*.html", recursive=True)
for f in targets:
    s = read(f)
    if FAKE_WA in s:
        s2 = s.replace(f"wa.me/{FAKE_WA}", f"wa.me/{REAL_WA}")
        if s2 != s:
            write(f, s2); n_wa += 1
P(f"[1] 假WhatsApp号替换: {n_wa} 个文件 -> 真号 {REAL_WA}")

# ---- 2) 删视频占位 section ----
def strip_video_section(path):
    s = read(path)
    # 匹配包含 "Video coming soon" 的 video-section 整块
    pat = re.compile(r'\n?[ \t]*<section class="section video-section">.*?</section>', re.DOTALL)
    def repl(m):
        return "" if "Video coming soon" in m.group(0) else m.group(0)
    s2, cnt = pat.subn(repl, s)
    if s2 != s:
        write(path, s2)
    return cnt

for name in ["about.html", "products.html"]:
    c = strip_video_section(f"{BASE}/{name}")
    P(f"[2] {name} 删除 video-section 占位: {c} 处")

# ---- 3) ru/contact.html 占位联系方式 ----
p = f"{BASE}/ru/contact.html"
s = read(p)
old = "<strong>Email / WhatsApp</strong><br>(add your export contact here)"
new = (f"<strong>Email</strong><br><a href=\"mailto:{EMAIL}\">{EMAIL}</a>"
       f"<br><br><strong>WhatsApp</strong><br>"
       f"<a href=\"https://wa.me/{REAL_WA}\" target=\"_blank\" rel=\"noopener\">+86 176 5870 7328</a>")
if old in s:
    write(p, s.replace(old, new)); P("[3] ru/contact.html 占位联系方式 -> 真实 email/WhatsApp: OK")
else:
    P("[3] ru/contact.html 未找到占位 (可能已改), 跳过")

# ---- 4) region.html 页脚加联系方式 ----
p = f"{BASE}/templates/region.html"
s = read(p)
old_footer = '<span>Yinuo Archery · Linyi, Shandong, China · <a href="/privacy.html" style="color:inherit">Privacy</a></span>'
new_footer = (f'<span>Yinuo Archery · Linyi, Shandong, China · '
              f'<a href="mailto:{EMAIL}" style="color:inherit">{EMAIL}</a> · '
              f'<a href="https://wa.me/{REAL_WA}" target="_blank" rel="noopener" style="color:inherit">WhatsApp</a> · '
              f'<a href="{TRADEWHEEL}" target="_blank" rel="noopener" style="color:inherit">Tradewheel</a> · '
              f'<a href="/privacy.html" style="color:inherit">Privacy</a></span>')
if old_footer in s:
    write(p, s.replace(old_footer, new_footer)); P("[4] region.html 页脚加 email/WhatsApp/Tradewheel: OK")
else:
    P("[4] region.html 页脚未匹配旧文案, 跳过 (检查)")

# ---- 5) blog/*.html 注入 chatbot ----
n_cb = 0
for f in glob.glob(f"{BASE}/blog/*.html"):
    s = read(f)
    if "chatbot.js" in s:
        continue
    if '<script src="../assets/js/main.js"></script>' in s:
        s2 = s.replace('<script src="../assets/js/main.js"></script>',
                       '<script src="../assets/js/main.js"></script>\n<script src="../assets/js/chatbot.js" defer></script>', 1)
    elif "</body>" in s:
        s2 = s.replace("</body>", '<script src="../assets/js/chatbot.js" defer></script>\n</body>', 1)
    else:
        continue
    if s2 != s:
        write(f, s2); n_cb += 1
P(f"[5] blog/*.html 注入 chatbot.js: {n_cb} 个文件")

open(f"{BASE}/_patch2_log.txt", "w", encoding="utf-8").write("\n".join(log))
print("\n".join(log))