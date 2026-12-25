"""Yinuo 独立站心跳体检 — 线上真实数据 (不写任何站点文件)

流程:
  1. 从线上 GET /admin 探测登录需求 (不传凭证, 避免误写审计)
  2. 用本地配置的 admin 凭证 (site_config.json 的 YINUO_ADMIN_TOKEN / YINUO_ADMIN_PASSWORD)
     尝试 X-Admin-Token 头登录
  3. 拉取 /api/overview /api/leads /api/traffic /api/activity /api/speed_test
  4. 打印摘要, 不修改任何远程/本地文件
"""
import json, os, sys, urllib.request, urllib.error, ssl

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://yinuo-archery-production.up.railway.app"
ctx = ssl.create_default_context()

def get(url, headers=None, timeout=60):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return resp.status, resp.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "ignore")
        except Exception:
            body = ""
        return e.code, body
    except Exception as e:
        return -1, str(e)

def post(url, payload, headers=None, timeout=60):
    h = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return resp.status, resp.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "ignore")
        except Exception:
            body = ""
        return e.code, body
    except Exception as e:
        return -1, str(e)

# 1) 探测 /admin 登录需求
code, body = get(SITE + "/admin")
needs_login = ("自助后台" in body) or ("请输入后台密码" in body) or code == 401
print(f"[1] GET /admin -> {code}, needs_login={needs_login}, body_len={len(body)}")

# 2) 尝试本地配置的凭证
admin_token = os.environ.get("YINUO_ADMIN_TOKEN", "")
admin_pw = os.environ.get("YINUO_ADMIN_PASSWORD", "")
cfg_file = os.path.join(BASE, "data", "site_config.json")
if os.path.exists(cfg_file):
    try:
        cfg = json.load(open(cfg_file, encoding="utf-8"))
        admin_token = admin_token or cfg.get("YINUO_ADMIN_TOKEN", "") or cfg.get("admin_token", "")
        admin_pw = admin_pw or cfg.get("YINUO_ADMIN_PASSWORD", "") or cfg.get("admin_password", "")
    except Exception as e:
        print("   site_config.json 读取失败:", e)

auth_headers = {}
if admin_token:
    auth_headers["X-Admin-Token"] = admin_token
print(f"[2] admin_token set={bool(admin_token)}, admin_pw set={bool(admin_pw)}")

# 3) 拉取核心 API
def fetch(path):
    code, body = get(SITE + path, headers={"User-Agent": "Mozilla/5.0", **auth_headers})
    try:
        return code, json.loads(body) if body else {}
    except Exception:
        return code, {"_raw": body[:200] if isinstance(body, str) else body}

results = {}
for path in ["/api/overview", "/api/traffic", "/api/leads", "/api/activity", "/api/speed_test"]:
    code, j = fetch(path)
    results[path] = {"code": code, "j": j}
    print(f"[3] GET {path} -> {code}, ok={j.get('ok') if isinstance(j, dict) else 'n/a'}")

# 4) 摘要
ov = results["/api/overview"]["j"]
if isinstance(ov, dict) and ov.get("ok"):
    leads = ov.get("leads", {})
    traffic = ov.get("traffic", {})
    print("\n=== 线上数据摘要 ===")
    print(f"线索总数: {leads.get('total')}  7天: {leads.get('last_7d')}  30天: {leads.get('last_30d')}")
    print(f"高意向(PUSH_TO_SALES): {leads.get('hot')}")
    print(f"线索状态分布: {leads.get('status_dist')}")
    print(f"流量(近5000): 总 {traffic.get('total')}  设备 {traffic.get('devices')}")
    print(f"近14天: {traffic.get('daily')}")
    print(f"Top 页面: {traffic.get('top_pages')[:5]}")
    print(f"订阅者: {ov.get('subscribers', {}).get('total')}")
    print(f"待审内容: {ov.get('pending_review')}  产品数: {ov.get('products')}")
    print(f"服务器时间: {ov.get('server_time')}")
    recent = ov.get("recent_leads", [])
    print(f"最近线索 {len(recent)} 条:")
    for l in recent[:5]:
        print(f"  {l.get('ts')} | {l.get('name') or l.get('email') or '?'} | {l.get('status')} | {(l.get('message') or '')[:60]}")
else:
    print(f"\n[WARN] overview 不可用: {ov}")

# 速度测试
sp = results["/api/speed_test"]["j"]
if isinstance(sp, dict) and sp.get("ok"):
    print("\n=== 页面速度 (Railway 自身测) ===")
    for r in sp.get("results", []):
        print(f"  {r.get('page')}: TTFB {r.get('ttfb')}s  总 {r.get('total')}s  ok={r.get('ok')}")

# 活动流
act = results["/api/activity"]["j"]
if isinstance(act, dict) and act.get("ok"):
    print(f"\n=== 近30天活动流 ({act.get('count')} 条) ===")
    for it in act.get("items", [])[:10]:
        print(f"  {it.get('ts')} | {it.get('type')} | {it.get('title', '')[:80]}")

print("\n[完成] hb_check7 体检结束")
