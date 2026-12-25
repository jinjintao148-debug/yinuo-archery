# -*- coding: utf-8 -*-
# 采集 GA4 + GSC 数据 → 写 data/google_metrics.json（供大屏展示）
# 运行方式: 由 browser_exec 环境执行 (exec(open(本文件).read()))
# 依赖: CDP 18800 的 Chrome 已登录 Google 账号 (browser_launcher_launch 先起)
import time, re, json, datetime

GA4_URL = "https://analytics.google.com/analytics/web/?hl=zh-CN#/a418838188p567650816/overview-rta"
GSC_URL = "https://search.google.com/search-console/index?resource_id=https%3A%2F%2Fyinuo-archery-production.up.railway.app%2F"
GA4_MID = "G-3Q6Y1YTBH6"
GSC_RESOURCE = "https://yinuo-archery-production.up.railway.app/"
OUT = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\data\google_metrics.json"

def wait_text(url, marker, tries=5, pause=5):
    new_tab(url)
    txt = ""
    for _ in range(tries):
        time.sleep(pause)
        try:
            txt = js("document.body.innerText.replace(/\\n{2,}/g,'\\n')") or ""
        except Exception:
            txt = ""
        if marker in txt and len(txt) > 80:
            break
    return txt

def num_after(txt, label):
    i = txt.find(label)
    if i < 0:
        return None
    m = re.search(r'(\d[\d,]*)', txt[i + len(label): i + len(label) + 30])
    return int(m.group(1).replace(",", "")) if m else None

warnings = []

# ---- GA4 (过去 7 天) ----
g = wait_text(GA4_URL, "活跃用户")
ga4 = {
    "measurement_id": GA4_MID,
    "period": "past_7d",
    "active_users": num_after(g, "活跃用户"),
    "pageviews": num_after(g, "浏览次数"),
    "events": num_after(g, "事件数"),
    "key_events": num_after(g, "关键事件数"),
    "countries": []
}
if not ga4["active_users"]:
    warnings.append("GA4 活跃用户抓取为空（页面未加载或 Google 登录态失效）")
# 国家分布：白名单过滤，只认国家/地区名（GA4 概览页其他卡片有渠道/公司名同格式行）
KNOWN = {"China", "United States", "Germany", "France", "Spain", "Japan", "Australia",
         "United Kingdom", "Canada", "Brazil", "India", "Italy", "Netherlands", "Mexico",
         "South Korea", "Saudi Arabia", "United Arab Emirates", "Thailand", "Vietnam",
         "Malaysia", "Indonesia", "Philippines", "Turkey", "Russia", "Poland", "Greece",
         "Belgium", "Austria", "Switzerland", "Sweden", "Norway", "Denmark", "Ireland",
         "Portugal", "Czechia", "Argentina", "Colombia", "Chile", "Peru", "Egypt",
         "Nigeria", "South Africa", "New Zealand", "Singapore", "Qatar", "Kuwait",
         "Oman", "Bangladesh", "Pakistan", "Israel", "UAE"}
seen, cl = set(), []
for m in re.finditer(r'([A-Z][A-Za-z .]{2,30}?)\s+(\d{1,4})\s+(?:-|\d[\d.]*%)', g):
    n, u = m.group(1).strip(), int(m.group(2))
    if n in KNOWN and n not in seen and u > 0:
        seen.add(n)
        cl.append({"name": n, "users": u})
cl.sort(key=lambda x: -x["users"])
ga4["countries"] = cl[:10]

# ---- GSC (索引编制-网页) ----
s = wait_text(GSC_URL, "已编入索引")
gsc = {
    "resource": GSC_RESOURCE,
    "indexed_pages": num_after(s, "已编入索引"),
    "not_indexed_pages": num_after(s, "未编入索引"),
    "sitemap_url": "/sitemap.xml",
}
def gsc_count(label):
    i = s.find(label)
    if i < 0:
        return None
    m = re.search(r'(\d+)', s[i + len(label): i + len(label) + 80])
    return int(m.group(1)) if m else None
bd = {
    "not_found_404": gsc_count("未找到 (404)"),
    "discovered_currently_not_indexed": gsc_count("已发现 - 尚未编入索引"),
    "crawled_currently_not_indexed": gsc_count("已抓取 - 尚未编入索引"),
}
gsc["not_indexed_breakdown"] = {k: v for k, v in bd.items() if v is not None}
if not gsc["indexed_pages"]:
    warnings.append("GSC 已编入索引抓取为空（页面未加载或登录态失效）")

out = {
    "_说明": "Google 流量源数据（GA4+GSC），建站专家每日采集，供大屏展示。",
    "_口径": {
        "ga4": "analytics.google.com 属性 418838188，过去 7 天",
        "gsc": "search.google.com 属性 " + GSC_RESOURCE + "，索引编制-网页",
        "note": "GA4 国家分布含本机心跳/测试流量（China/Singapore 部分），海外国家视为真实访客"
    },
    "updated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "ga4": ga4,
    "gsc": gsc,
}
if warnings:
    out["warnings"] = warnings

try:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=2))
    print("OK wrote", OUT)
except Exception as e:
    print("WRITE_FAIL", e)

print(json.dumps(out, ensure_ascii=False, indent=2))
