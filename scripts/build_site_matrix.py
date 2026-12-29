# -*- coding: utf-8 -*-
"""站点矩阵 + 获客作战数据生成器 → data/site_matrix.json（供大屏展示）

站点矩阵：主站 + 3 个地区页（/us /uk /de），真实 HTTP 探测状态灯（200=绿，非200=红，重试3次）。
获客作战：Tradewheel 上架 / LinkedIn 建页 / 冷邮件 / YouTube / 内容 SEO 等动作进度。
数据摘要：GA4/GSC（google_metrics.json）+ 线索数（leads.jsonl）。

运行：python scripts/build_site_matrix.py
输出：data/site_matrix.json（只写这一个文件，不碰业务数据）
"""
import json, os, time, urllib.request, urllib.error, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(HERE, ".."))
DATA = os.path.join(SITE, "data")
OUT = os.path.join(DATA, "site_matrix.json")
BASE = "https://yinuo-archery-production.up.railway.app"

# ---------- 1. 站点探测（真实 HTTP，重试 3 次，Railway 冷启动偶发失败属正常） ----------
SITES = [
    {"id": "main", "name": "Yinuo Archery 主站", "path": "/", "desc": "英文 B2B 独立站 · 24 SKU"},
    {"id": "us", "name": "美国地区页", "path": "/us", "desc": "US 本地化落地页"},
    {"id": "uk", "name": "英国地区页", "path": "/uk", "desc": "UK 本地化落地页"},
    {"id": "de", "name": "德国地区页", "path": "/de", "desc": "DE 本地化落地页（德语）"},
]

def probe(path, tries=3, pause=2):
    url = BASE + path
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 site-matrix-probe"})
            t0 = time.time()
            r = urllib.request.urlopen(req, timeout=25)
            ms = int((time.time() - t0) * 1000)
            r.read(256)
            r.close()
            if r.status == 200:
                return {"status": "ok", "code": r.status, "ms": ms, "url": url}
            last = {"status": "bad", "code": r.status, "url": url}
        except urllib.error.HTTPError as e:
            last = {"status": "bad", "code": e.code, "url": url}
        except Exception as e:
            last = {"status": "down", "code": 0, "url": url, "err": str(e)[:80]}
        if i < tries - 1:
            time.sleep(pause)
    return last

site_rows = []
for s in SITES:
    r = probe(s["path"])
    site_rows.append({**s, "probe": r,
                      "light": {"ok": "🟢", "bad": "🔴", "down": "🔴"}.get(r.get("status"), "⚪")})
    time.sleep(0.5)

# ---------- 2. 获客作战进度（真实状态，按最新事实填写；进度可人工改） ----------
CAMPAIGNS = [
    {"id": "tradewheel", "name": "Tradewheel 上架", "channel": "B2B 平台",
     "status": "running", "pct": 60,
     "next": "继续上架剩余 SKU，补图片+详情，提交审核",
     "detail": "账号已打通（jinjintao148@gmail.com，联系人 Jintao Jin），图片逐张串行上传中",
     "url": "https://www.tradewheel.com/"},
    {"id": "linkedin", "name": "LinkedIn 建公司页", "channel": "社媒",
     "status": "running", "pct": 35,
     "next": "新号满 24h 后创建 Company Page，完善工厂档案",
     "detail": "同邮箱已注册个人号（Tao Jin / Export Sales Manager），注册满 24h 才能建 Company Page",
     "url": "https://www.linkedin.com/"},
    {"id": "youtube", "name": "YouTube 获客频道", "channel": "视频营销",
     "status": "ready", "pct": 40,
     "next": "脚本已就绪（3 条工厂视频：产线/QC/发货），待人工拍摄发布",
     "detail": "marketing/youtube-video-scripts.md 已备好 3 条 45-75s 脚本+英文字幕+发布文案；视频线已冻结，转人工拍摄",
     "url": "https://www.youtube.com/"},
    {"id": "coldmail", "name": "海外冷邮件获客", "channel": "邮件",
     "status": "todo", "pct": 10,
     "next": "锁定目标国买家名单，起草冷邮件模板，先小批量试发",
     "detail": "待启动：需要确定目标国家与首批名单",
     "url": ""},
    {"id": "seo_content", "name": "内容 SEO（博客）", "channel": "SEO",
     "status": "running", "pct": 80,
     "next": "第 2 轮词表持续出文，补第 5 批 B2B 博客",
     "detail": "已完成 10 批 + 第 2 轮 B2B 3 篇，共 25 篇本地博客页",
     "url": BASE + "/blog/"},
    {"id": "google_data", "name": "Google 数据回流", "channel": "数据",
     "status": "done", "pct": 100,
     "next": "每日 9 点自动采集 GA4+GSC（cron 已挂）",
     "detail": "GA4 属性 418838188 + GSC 索引数据，写入 data/google_metrics.json，大屏已展示",
     "url": ""},
]

# ---------- 3. 数据摘要（读现有文件，不重复采集） ----------
def read_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

gm = read_json(os.path.join(DATA, "google_metrics.json"), {})
ga4 = gm.get("ga4", {}) or {}
gsc = gm.get("gsc", {}) or {}

leads_total, leads_hi = 0, 0
try:
    with open(os.path.join(DATA, "leads.jsonl"), encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if str(r.get("id", "")).startswith("hb-") or "CLEANED_HEARTBEAT" in str(r.get("tags", "")):
                continue
            leads_total += 1
            if (r.get("intent_score") or 0) >= 70:
                leads_hi += 1
except Exception:
    pass

# ---------- 4. 输出 ----------
result = {
    "updated_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    "site_base": BASE,
    "sites": site_rows,
    "campaigns": CAMPAIGNS,
    "summary": {
        "ga4_7d_users": ga4.get("active_users"),
        "ga4_7d_pageviews": ga4.get("pageviews"),
        "gsc_indexed": gsc.get("indexed_pages"),
        "leads_real": leads_total,
        "leads_high_intent": leads_hi,
        "google_updated_at": gm.get("updated_at"),
    },
}

os.makedirs(DATA, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)

print("OK ->", OUT)
print("站点探测:")
for s in site_rows:
    print(f"  {s['light']} {s['name']} {s['probe'].get('code')} {s['probe'].get('ms','-')}ms")
print(f"线索: 真实 {leads_total} / 高意向 {leads_hi} | GA4 7d: {ga4.get('active_users')} 用户 {ga4.get('pageviews')} pv")