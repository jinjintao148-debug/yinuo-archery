import os, re, urllib.request, urllib.error, ssl, collections

base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
ctx = ssl.create_default_context()
SITE = "https://yinuo-archery-production.up.railway.app"

def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, None

def resolve(ref, page_rel):
    """把页面里的相对引用解析成网站根路径"""
    ref = ref.split("?")[0]
    parts = (page_rel + "/" + ref).replace("\\", "/").split("/")
    out = []
    for p in parts:
        if p in ("", "."):
            continue
        if p == "..":
            if out:
                out.pop()
        else:
            out.append(p)
    return "/" + "/".join(out)

# 所有 html（根 + products + ru，排除 dist/docs）
htmls = []
for root, dirs, fs in os.walk("."):
    dirs[:] = [d for d in dirs if d not in (".git", "dist", "data", "docs")]
    for f in fs:
        if f.endswith(".html"):
            htmls.append(os.path.relpath(os.path.join(root, f), ".").replace("\\", "/"))
print("html 总数(含 ru):", len(htmls))

status_pages = collections.Counter()
missing = {}
for rel in htmls:
    code, body = get(SITE + "/" + rel)
    if code != 200:
        print("页面本身404:", rel, code)
        continue
    html = body.decode("utf-8", "ignore")
    refs = re.findall(r'(?:src|href)="([^"]+\.(?:jpg|jpeg|png|webp|gif|css|js))[^"]*"', html)
    for r in refs:
        if r.startswith("http") or r.startswith("//") or r.startswith("data:"):
            continue
        target = resolve(r, rel)
        code2, _ = get(SITE + target)
        if code2 != 200:
            missing.setdefault(target, set()).add(rel)
        else:
            status_pages["ok"] += 1

print("\n=== 线上真实 404 资源汇总 ===")
if not missing:
    print("无缺失：全站资源引用均 200")
for t, pages in sorted(missing.items()):
    print(f"{t}  <- 被 {len(pages)} 个页面引用: {sorted(pages)[:4]}")
print("\n200 资源引用数:", status_pages["ok"])
