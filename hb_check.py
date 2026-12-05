import urllib.request, ssl, json, re, urllib.error

base = "https://yinuo-archery-production.up.railway.app"
ctx = ssl.create_default_context()

def get(path, timeout=90):
    req = urllib.request.Request(base + path, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
    return resp.status, resp.read()

# 1. config.json — crmWebhook
code, body = get("/assets/config.json")
cfg = json.loads(body)
print("crmWebhook =", cfg.get("crmWebhook"))
print("ga4Id =", repr(cfg.get("ga4Id")), "| gtmId =", repr(cfg.get("gtmId")), "| highIntentScore =", cfg.get("highIntentScore"))

# 2. 首页 analytics.js
code, idx = get("/index.html")
idxh = idx.decode("utf-8", "ignore")
m = re.findall(r'["\'][^"\']*analytics\.js[^"\']*["\']', idxh)
print("index.html analytics.js 引用:", m[:3])
code2, ajs = get("/assets/js/analytics.js")
print("analytics.js 线上:", code2, len(ajs), "bytes")

# 3. 产品页 analytics.js 引用解析
code, pbody = get("/products/blade.html")
phtml = pbody.decode("utf-8", "ignore")
m2 = re.findall(r'["\'][^"\']*analytics\.js[^"\']*["\']', phtml)
print("products/blade.html analytics.js 引用:", m2)
for ref in m2:
    ref2 = ref.strip("\"'")
    if ref2.startswith("../"):
        url = "/assets/js/analytics.js"
    elif ref2.startswith("assets/"):
        url = "/products/" + ref2
    else:
        url = "/products/" + ref2
    try:
        c, b = get(url)
        print(f"  解析为 {url} -> HTTP {c}")
    except urllib.error.HTTPError as e:
        print(f"  解析为 {url} -> HTTP {e.code}")

# 4. hero_model.jpg
m3 = re.findall(r'["\']([^"\']*hero_model\.jpg[^"\']*)["\']', idxh)
print("首页 hero_model 引用:", m3[:2])
if m3:
    url = m3[0].strip("\"'").split("?")[0]
    if not url.startswith("http"):
        url = "/" + url.lstrip("/")
    try:
        c, b = get(url)
        print(f"hero_model {url} -> HTTP {c}, {len(b)}B")
    except urllib.error.HTTPError as e:
        print(f"hero_model {url} -> HTTP {e.code}")

# 5. POST /lead 测试
data = json.dumps({
    "name": "MentorHeartbeatBot",
    "email": "hb_test_20261205@mentortest.dev",
    "company": "Heartbeat Check Co.",
    "country": "Heartbeat Test Country",
    "message": "HEARTBEAT_TEST_20261205 please ignore - automated health check, no real inquiry",
    "intent": "high",
    "productInterest": ["blades"]
}).encode()
req = urllib.request.Request(base + "/lead", data=data,
    headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}, method="POST")
resp = urllib.request.urlopen(req, timeout=60, context=ctx)
print("POST /lead ->", resp.status, resp.read()[:200])
