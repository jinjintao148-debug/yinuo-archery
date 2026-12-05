import os, re, glob, urllib.request, urllib.error, ssl

base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)

# 1. ru/ 目录里有哪些文件
ru_files = []
for root, dirs, fs in os.walk("ru"):
    for f in fs:
        ru_files.append(os.path.relpath(os.path.join(root, f), ".").replace("\\", "/"))
print("ru/ 文件总数:", len(ru_files))
for f in sorted(ru_files):
    print("  ", f)

# 2. ru/ 页面引用的资源路径形式（抽样 ru/index.html）
if os.path.exists("ru/index.html"):
    txt = open("ru/index.html", encoding="utf-8", errors="ignore").read()
    refs = re.findall(r'(?:src|href)="([^"]+\.(?:css|js|jpg|jpeg|png|webp))[^"]*"', txt)
    print("\nru/index.html 资源引用(前12个):")
    for r in refs[:12]:
        print("  ", r)
    # 这些引用相对 ru/ 解析后的本地文件是否存在
    missing = []
    for r in refs:
        r2 = r.split("?")[0]
        local = os.path.normpath(os.path.join("ru", r2))
        if not os.path.exists(local):
            missing.append((r, local))
    print("ru/ 内缺失的本地资源文件:", missing[:10] if missing else "无")

# 3. 线上 ru 页面引用的 analytics.js 实际解析路径
ctx = ssl.create_default_context()
def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, None

ru_url = "https://yinuo-archery-production.up.railway.app/ru/index.html"
code, body = get(ru_url)
if body:
    rhtml = body.decode("utf-8", "ignore")
    m = re.findall(r'["\']([^"\']*analytics\.js[^"\']*)["\']', rhtml)
    print("\n线上 ru/index.html analytics 引用:", m)
    for ref in m:
        ref2 = ref.strip("\"'")
        if ref2.startswith("../"):
            url = "https://yinuo-archery-production.up.railway.app/assets/js/analytics.js"
        elif ref2.startswith("assets/"):
            url = "https://yinuo-archery-production.up.railway.app/ru/" + ref2
        else:
            url = "https://yinuo-archery-production.up.railway.app/ru/" + ref2
        c, _ = get(url)
        print(f"  {ref2} -> HTTP {c}")

# 4. 线上 ru 首页引用的一张图片抽查
m2 = re.findall(r'src="([^"]+\.jpg[^"]*)"', rhtml)
if m2:
    r = m2[0]
    r2 = r.split("?")[0]
    url = ("https://yinuo-archery-production.up.railway.app/ru/" + r2) if not r2.startswith("http") else r2
    c, _ = get(url)
    print(f"\n线上 ru 首页首图 {r2} -> HTTP {c}")
