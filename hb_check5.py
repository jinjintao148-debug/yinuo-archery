import os, re, urllib.request, urllib.error, ssl

base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
ctx = ssl.create_default_context()

def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, None

SITE = "https://yinuo-archery-production.up.railway.app"

# ru 全部 html（含 ru/products/）
ru_htmls = []
for root, dirs, fs in os.walk("ru"):
    dirs[:] = [d for d in dirs if d not in (".git", "data", "docs")]
    for f in fs:
        if f.endswith(".html"):
            ru_htmls.append(os.path.relpath(os.path.join(root, f), ".").replace("\\", "/"))
print("ru/ html 总数:", len(ru_htmls))

missing_online = {}
for rel in ru_htmls:
    url = SITE + "/" + rel
    code, body = get(url)
    if code != 200:
        print("页面404:", rel, code)
        continue
    html = body.decode("utf-8", "ignore")
    refs = re.findall(r'(?:src|href)="([^"]+\.(?:jpg|jpeg|png|webp|css|js))[^"]*"', html)
    for r in refs:
        r2 = r.split("?")[0]
        if r2.startswith("http") or r2.startswith("//") or r2.startswith("data:"):
            continue
        if r2.startswith("../"):
            up = rel.split("/")[:-1]
            up.pop()  # 去掉页面自身目录再解析 ../
            target = "/".join(up) + "/" + r2[3:]
            target = re.sub(r"(?:^|/)\./", "", target)
            target = "/" + re.sub(r"^/+", "", os.path.normpath(target.replace("/", os.sep)).replace(os.sep, "/"))
        else:
            target = "/" + rel.split("/")[0] + "/" + os.path.join(*rel.split("/")[1:], r2).replace("\\", "/")
        code2, _ = get(SITE + target)
        if code2 != 200:
            missing_online.setdefault(target, []).append(rel)

print("\n=== ru/ 线上资源 404 汇总 ===")
if not missing_online:
    print("无缺失，ru/ 全部资源 200")
for t, pages in sorted(missing_online.items()):
    print(f"{t}  <- 被 {len(pages)} 个页面引用, 例: {pages[:3]}")
