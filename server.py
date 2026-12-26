#!/usr/bin/env python3
"""Yinuo Archery — local B2B site server (P0 + 后台).
Replaces bare `python http.server` so the static build can also:
  - POST /lead          -> append to leads.jsonl (lead-escalator reads this)
  - POST /subscribe     -> append to subscribers.jsonl (EDM)
  - GET  /admin         -> B2B content dashboard (HTML)
  - POST /api/update    -> write content change
  - GET  /api/review    -> pending review queue
  - POST /api/review    -> approve / reject a pending change
  - 404                  -> serve 404.html for unknown paths
Run:  python server.py [port]      (default 8000)
Content store:  data/content.json   (copyable overrides, seeded from kb.json)
Audit store:    data/audit.jsonl    (every write, for traceability)
"""
import json, os, sys, datetime, hashlib
import re as _re
import base64 as _base64
import subprocess as _subprocess
import time as _time
import shutil as _shutil
try:
    from PIL import Image  # 后台换图自动调规格 (requirements.txt 已声明; 缺失则降级原样直写)
except ImportError:
    Image = None

BASE = os.path.dirname(os.path.abspath(__file__))
# Railway mounts a persistent volume at /data (survives redeploys/restarts).
# Locally /data is not writable, so fall back to ./data next to server.py.
_VOL = "/data" if os.path.isdir("/data") else None
DATA = _VOL or os.path.join(BASE, "data")
os.makedirs(DATA, exist_ok=True)
LEADS = os.path.join(DATA, "leads.jsonl")
SUBS = os.path.join(DATA, "subscribers.jsonl")
AUDIT = os.path.join(DATA, "audit.jsonl")
CONTENT = os.path.join(DATA, "content.json")
PENDING = os.path.join(DATA, "pending.json")
KB = os.path.join(BASE, "assets", "kb.json")
BEACON = os.path.join(DATA, "beacon.jsonl")
UPLOAD_TMP = os.path.join(DATA, "upload_tmp")
os.makedirs(UPLOAD_TMP, exist_ok=True)

# ---- 地区本地化市场页 (方案A: 一个站 + 地区路由) ----
# assets/regions.json 定义各地区: 产品组合/货币/支付/物流/信任/合规/促销
# 页面由 templates/region.html 服务端注入 regions.json 数据渲染, 不改静态页
REGIONS_FILE = os.path.join(BASE, "assets", "regions.json")
REGION_TEMPLATE = os.path.join(BASE, "templates", "region.html")


def _load_regions():
    try:
        return load_json(REGIONS_FILE, {})
    except Exception:
        return {}


def _region_products():
    """kb.json 产品列表 + 详情页实际引用图 (与 /api/products_img 同款扫描)"""
    prods = []
    try:
        kb = load_json(KB, {})
    except Exception:
        kb = {}
    for p in kb.get("products", []):
        if not isinstance(p, dict):
            continue
        img = ""
        pf = os.path.join(BASE, "products", p.get("slug", "") + ".html")
        if os.path.exists(pf):
            try:
                t = open(pf, encoding="utf-8").read()
                m = _re.search(r"assets/images/archery/([\w-]+\.(?:jpg|png))", t)
                img = m.group(1) if m else ""
            except Exception:
                pass
        prods.append({"id": p.get("id"), "slug": p.get("slug"), "name": p.get("name"),
                      "category": p.get("category"), "specs": p.get("specs", {}), "img": img})
    return prods


def render_region_page(code):
    regions = _load_regions()
    r = regions.get(code)
    if not isinstance(r, dict) or not r.get("enabled"):
        return None
    if not os.path.exists(REGION_TEMPLATE):
        return None
    tpl = open(REGION_TEMPLATE, encoding="utf-8").read()
    # 只保留该产品组合内且 slug 唯一的条目 (kb 里有重复 id)
    ids = [i for i in (r.get("product_ids") or [])]
    prods = _region_products()
    by_id = {}
    for p in prods:
        by_id.setdefault(p["id"], p)
    picks = [by_id[i] for i in ids if i in by_id]
    # 去重 slug
    seen, final = set(), []
    for p in picks:
        if p["slug"] and p["slug"] not in seen:
            seen.add(p["slug"])
            final.append(p)
    region_json = json.dumps(r, ensure_ascii=False).replace("</", "<\\/")  # 防 </script> 提前闭合
    products_json = json.dumps(final, ensure_ascii=False).replace("</", "<\\/")
    markets_json = json.dumps([{"code": c} for c, v in regions.items() if isinstance(v, dict) and v.get("enabled")])
    html = (tpl.replace("@@DATA_REGION@@", region_json)
                .replace("@@DATA_PRODUCTS@@", products_json)
                .replace("@@DATA_MARKETS@@", markets_json))
    # 地区视觉主题: assets/css/regions/{code}.css 存在才注入 (文件缺失不 404, 不改动主站 style.css)
    _theme_css = os.path.join(BASE, "assets", "css", "regions", code + ".css")
    if os.path.exists(_theme_css):
        html = html.replace('<link rel="stylesheet" href="/assets/css/style.css">',
                            '<link rel="stylesheet" href="/assets/css/style.css">\n<link rel="stylesheet" href="/assets/css/regions/' + code + '.css">', 1)
    # 每个地区独立 title/description/canonical (SEO: 地区页互不为重复内容)
    html = html.replace("<title>Yinuo Archery</title>",
                        "<title>%s</title>" % r.get("market_title", "Yinuo Archery"))
    html = html.replace('content="Yinuo Archery regional market page."',
                        'content="%s"' % r.get("market_desc", "").replace('"', "'"))
    html = html.replace('<html lang="en">', '<html lang="%s">' % r.get("lang", "en"))
    html = html.replace("</head>", '<link rel="canonical" href="https://yinuo-archery-production.up.railway.app/%s">\n</head>' % code, 1)
    # hreflang: 三地区页互为 alternate（Google 按访问者地区/语言分发正确版本）
    alternates = []
    for c, v in regions.items():
        if not (isinstance(v, dict) and v.get("enabled")):
            continue
        tag = v.get("lang_tag") or v.get("lang", "en")  # 如 en-us / en-gb / de
        alternates.append('<link rel="alternate" hreflang="%s" href="https://yinuo-archery-production.up.railway.app/%s">' % (tag, c))
    alternates.append('<link rel="alternate" hreflang="x-default" href="https://yinuo-archery-production.up.railway.app/">')
    html = html.replace("</head>", "\n".join(alternates) + "\n</head>", 1)
    return html


def tag_lead_region(body, path, query=""):
    """POST /lead: 带上地区标记 (source=region-page-us 或 ?utm_geo=de)"""
    src = str(body.get("source") or "")
    if src.startswith("region-page-"):
        body.setdefault("region", src[len("region-page-"):])
    if "utm_geo=" in query:
        geo = query.split("utm_geo=", 1)[1].split("&", 1)[0].strip()
        if geo:
            body.setdefault("utm_geo", geo)

PORT = int(os.environ.get("PORT") or (sys.argv[1] if len(sys.argv) > 1 else 8000))

# ---- 后台登录 (可选, 公网部署强烈建议开启) ----
# 本地不设 = 完全现状 (演示零影响); 设了 YINUO_ADMIN_PASSWORD = /admin 需登录 + 敏感 API 要凭证
ADMIN_PASSWORD = os.environ.get("YINUO_ADMIN_PASSWORD", "")
try:
    import secrets as _secrets
    import hmac as _hmac
    import http.cookies as _cookies
except Exception:
    _secrets, _hmac, _cookies = None, None, None
_ADMIN_SESSIONS = {}  # token_hash -> 过期时间戳
_ADMIN_TTL = 7 * 86400  # 7 天

# 敏感 API: 未认证访问直接 401。前台 (/lead /subscribe /api/content) 保持公开
PROTECTED_POST = {"/api/update", "/api/review", "/api/image_upload",
                  "/api/publish", "/api/blog_delete", "/api/lead_update"}
PROTECTED_GET = {"/api/leads", "/api/review", "/api/subscribers", "/api/traffic",
                 "/api/speed_test", "/api/blog_list", "/api/sitemap_regen",
                 "/api/overview", "/api/activity"}


def _admin_token_hash():
    import hashlib as _h
    return _h.sha256(ADMIN_PASSWORD.encode("utf-8")).hexdigest()


def _admin_issue_token():
    import hashlib as _h
    tok = _secrets.token_urlsafe(32)
    _ADMIN_SESSIONS[_h.sha256(tok.encode()).hexdigest()] = _time.time() + _ADMIN_TTL
    return tok


def _admin_authenticated(self):
    if not ADMIN_PASSWORD or _secrets is None:
        return True  # 未开启登录
    for key, val in self.headers.items():
        if key.lower() == "x-admin-token":
            if _hmac.compare_digest(val.strip(), ADMIN_PASSWORD):
                return True
    cookie = _cookies.SimpleCookie(self.headers.get("Cookie", ""))
    if "yinuo_admin" in cookie:
        import hashlib as _h
        t = cookie["yinuo_admin"].value
        h = _h.sha256(t.encode()).hexdigest()
        exp = _ADMIN_SESSIONS.get(h)
        if exp and _time.time() < exp:
            return True
    return False


def _admin_login_page():
    return (
        '<!DOCTYPE html><html lang="zh"><head><meta charset="UTF-8">'
        '<meta name="robots" content="noindex,nofollow">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Yinuo Archery — 后台登录</title><style>'
        'body{font:15px/1.6 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;'
        'margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;'
        'background:#1a1a1a;color:#eee}'
        '.box{background:#262626;border:1px solid #3a3a3a;border-radius:12px;padding:36px 32px;width:320px}'
        'h1{font-size:17px;margin:0 0 6px}p{font-size:12px;color:#9ca3af;margin:0 0 18px}'
        'input{width:100%;padding:10px 12px;border:1px solid #4b4b4b;border-radius:7px;'
        'background:#1a1a1a;color:#eee;font:inherit;box-sizing:border-box}'
        'button{width:100%;margin-top:12px;padding:10px;border:0;border-radius:7px;'
        'background:#b45309;color:#fff;font:inherit;font-weight:600;cursor:pointer}'
        '.err{color:#f87171;font-size:13px;margin-top:10px;display:none}'
        '</style></head><body><form class="box" onsubmit="return login()">'
        '<h1>Yinuo Archery — 自助后台</h1><p>请输入后台密码</p>'
        '<input type="password" name="pw" placeholder="密码" autofocus>'
        '<button type="submit">登录</button><div class="err" id="e">密码错误, 请重试</div>'
        '</form><script>async function login(){var f=document.querySelector("form");'
        'var pw=f.pw.value;var r=await fetch("/api/login",{method:"POST",'
        'headers:{"Content-Type":"application/json"},body:JSON.stringify({password:pw})});'
        'if(r.ok){location.reload();return false}document.getElementById("e").style.display="block";'
        'f.pw.value="";f.pw.focus();return false}</script></body></html>'
    )

# ---- change classification ----
# direct = 文案/标签 (immediate apply)
# review = 结构/售价/库存 (manual approval required)
DIRECT_KEYS = {"description", "meta_description", "og_description", "hero_sub",
               "tags", "keywords", "labels", "name_display", "copy"}
REVIEW_KEYS = {"price", "price_range", "moq", "inventory", "stock",
               "lead_time", "category", "structure", "variants", "order"}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def audit(event, detail):
    append_jsonl(AUDIT, {"ts": now(), "event": event, "detail": detail})


# ---- content store ----
def seed_content():
    if not os.path.exists(CONTENT):
        kb = load_json(KB, {})
        prods = kb.get("products", [])
        content = {
            "site": {
                "description": (kb.get("company") or {}).get("tagline", ""),
                "tags": []
            },
            "products": {}
        }
        for p in prods:
            content["products"][p.get("id") or p.get("slug")] = {
                "name_display": p.get("name", ""),
                "keywords": p.get("keywords", []),
                "tags": [],
                "copy": ""
            }
        save_json(CONTENT, content)
        audit("seed", "initialized data/content.json from kb.json")
        return content
    return load_json(CONTENT, {"site": {}, "products": {}})


def apply_change(change):
    """Validate + route a content change. Returns (status, message)."""
    kind = change.get("kind")          # "site" | "product"
    field = change.get("field")
    value = change.get("value")
    pid = change.get("product_id")
    actor = change.get("actor", "admin")

    if field not in DIRECT_KEYS and field not in REVIEW_KEYS:
        return "error", f"unknown field: {field}"

    if field in DIRECT_KEYS:
        if kind == "product" and not pid:
            return "error", "product_id is required for product changes"
        c = seed_content()
        if kind == "site":
            c.setdefault("site", {})[field] = value
        else:
            c.setdefault("products", {}).setdefault(pid, {})[field] = value
        save_json(CONTENT, c)
        audit("apply_direct", {"actor": actor, "kind": kind, "product_id": pid, "field": field})
        # write-through: also patch the live kb.json copy for keywords/tags/name_display
        if kind == "product" and field in ("keywords", "name_display"):
            write_through_kb(pid, field, value)
        return "applied", "change applied (direct edit)"

    # review path: queue it
    q = load_json(PENDING, [])
    item = {
        "id": hashlib.sha1((now() + str(change)).encode()).hexdigest()[:12],
        "ts": now(), "actor": actor, "kind": kind, "product_id": pid,
        "field": field, "value": value, "status": "pending"
    }
    q.append(item)
    save_json(PENDING, q)
    audit("queue_review", {"id": item["id"], "actor": actor, "field": field})
    return "queued", f"change queued for review (id {item['id']})"


def write_through_kb(pid, field, value):
    kb = load_json(KB, {})
    for p in kb.get("products", []):
        if (p.get("id") or p.get("slug")) == pid:
            if field == "keywords":
                p["keywords"] = value
            elif field == "name_display":
                p["name"] = value
            break
    save_json(KB, kb)


# ---- traffic (访问统计) ----
def read_jsonl(path, limit=None):
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    if limit:
        rows = rows[-limit:]
    return rows


def traffic_summary():
    rows = read_jsonl(BEACON, limit=5000)
    from collections import Counter, OrderedDict
    daily = Counter()
    pages = Counter()
    uas = Counter()
    for r in rows:
        day = (r.get("ts") or "")[:10]
        if day:
            daily[day] += 1
        p = (r.get("page") or "/").split("?")[0]
        pages[p] += 1
        ua = "mobile" if _re.search(r"mobile|iphone|android", r.get("ua") or "", _re.I) else "desktop"
        uas[ua] += 1
    days = sorted(daily.items())[-14:]
    return {
        "total": len(rows),
        "daily": [[d, n] for d, n in days],
        "top_pages": [[p, n] for p, n in pages.most_common(12)],
        "devices": dict(uas),
    }


# ---- image upload (拖图换图 + 自动调规格) ----
MAIN_SPEC = (900, 1218)    # 主图规格: 全站主图41%的主流尺寸 (900x1218 竖图)
DETAIL_SPEC = (900, 900)   # 细节图规格: 全站细节图主流为900x900方图
HERO_SPEC_W = 1600         # 大图类(cover/hero): 只限宽, 保留原比例


def _auto_fit(img, kind):
    """把任意图片自动调成站点规格: 居中裁剪到目标比例 -> 缩放到目标尺寸 -> RGB白底.
    返回 (new_img, notes). kind: 'main'/'detail'/'other'."""
    notes = []
    w, h = img.size
    if kind == "main":
        tw, th = MAIN_SPEC
    elif kind == "detail":
        tw, th = DETAIL_SPEC
    else:
        tw, th = (w, h)
        if w > HERO_SPEC_W:
            th = int(h * HERO_SPEC_W / w)
            tw = HERO_SPEC_W
    # 1) 居中裁剪到目标比例 (保住中间主体, 裁掉多余边)
    target_ratio = tw / th
    cur_ratio = w / h
    if abs(cur_ratio - target_ratio) > 0.02:
        if cur_ratio > target_ratio:  # 图太宽 -> 裁左右
            nw = int(h * target_ratio)
            x0 = (w - nw) // 2
            img = img.crop((x0, 0, x0 + nw, h))
            notes.append("宽图居中裁剪: %dx%d 去左右各%dpx" % (w, h, (w - nw) // 2))
        else:  # 图太长 -> 裁上下
            nh = int(w / target_ratio)
            y0 = (h - nh) // 2
            img = img.crop((0, y0, w, y0 + nh))
            notes.append("长图居中裁剪: %dx%d 去上下各%dpx" % (w, h, (h - nh) // 2))
    # 2) 缩放到目标尺寸
    img = img.resize((tw, th), Image.LANCZOS)
    notes.append("缩放定稿: %dx%d" % (tw, th))
    # 3) 白底压平 (透明/灰底/彩底 -> 统一白底, 符合商品图红线)
    if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.convert("RGBA").split()[-1])
        img = bg
        notes.append("透明底已压成白底")
    elif img.mode != "RGB":
        img = img.convert("RGB")
    return img, notes


def _redline_qc(img, kind):
    """商品图红线自动预检. 返回 (issues, warnings)."""
    issues, warns = [], []
    w, h = img.size
    if kind == "main" and (w, h) != MAIN_SPEC:
        issues.append("主图尺寸 %dx%d 与规格 %dx%d 不一致" % (w, h, MAIN_SPEC[0], MAIN_SPEC[1]))
    if kind == "detail" and (w, h) != DETAIL_SPEC:
        issues.append("细节图尺寸 %dx%d 与规格 %dx%d 不一致" % (w, h, DETAIL_SPEC[0], DETAIL_SPEC[1]))
    px = img.convert("RGB")
    corners = [px.getpixel(p) for p in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    nonwhite = sum(1 for r, g, b in corners if min(r, g, b) < 235)
    if nonwhite >= 3:
        issues.append("四角%d处非白底 — 商品图红线要求白底 (原图可能带背景色/阴影, 换一张或先抠图)" % nonwhite)
    elif nonwhite:
        warns.append("部分角点非纯白(%d/4), 已放行, 建议人工瞄一眼" % nonwhite)
    return issues, warns


def handle_image_upload(headers, raw):
    ctype = headers.get("Content-Type") or ""
    if "multipart/form-data" not in ctype:
        return {"ok": False, "error": "需要 multipart/form-data 上传"}
    m = _re.search(r'boundary=(?:"([^"]+)"|([^;]+))', ctype)
    if not m:
        return {"ok": False, "error": "无 boundary"}
    boundary = ("--" + (m.group(1) or m.group(2))).encode()
    parts = raw.split(boundary)
    name = filename = None
    body = None
    fields = {}
    for part in parts:
        if b"Content-Disposition" not in part:
            continue
        head, _, rest = part.partition(b"\r\n\r\n")
        rest = rest.rstrip(b"\r\n")
        head_s = head.decode("utf-8", "replace")
        nm = _re.search(r'name="([^"]+)"', head_s)
        fn = _re.search(r'filename="([^"]*)"', head_s)
        if not nm:
            continue
        if fn and fn.group(1):
            name, filename, body = nm.group(1), fn.group(1), rest      # 文件部件
        else:
            fields[nm.group(1)] = rest.decode("utf-8", "replace")       # 文本字段(如 target)
    if not filename or not body:
        return {"ok": False, "error": "未收到文件"}
    base = os.path.basename(filename)
    target_name = fields.get("target") or ""
    def _find(sub, fname):
        cand = os.path.join("assets", "images", sub, fname) if sub else os.path.join("assets", "images", fname)
        return cand if os.path.isfile(os.path.join(BASE, cand)) else None
    target_rel = None
    for sub in ("archery", ""):
        if target_name and _find(sub, target_name):
            target_rel = _find(sub, target_name)        # 前端指定: 任意图名 -> 替换指定目标
        elif _find(sub, base):
            target_rel = _find(sub, base)               # 回退: 同名替换
        if target_rel:
            break
    is_new = False
    if not target_rel:
        # 目标图不存在: 允许新建, 直接写进 archery 目录 (文件名必须合法: 字母数字下划线+图片扩展名)
        new_name = target_name or base
        if _re.fullmatch(r"[A-Za-z0-9_\-]+\.(jpg|jpeg|png|webp)", new_name, _re.I):
            target_rel = os.path.join("assets", "images", "archery", new_name)
            is_new = True
        else:
            return {"ok": False, "error": "目标图片不存在且文件名不合法, 无法新建: " + (target_name or base) + " (允许格式如 p01_main.jpg)"}
    target = os.path.join(BASE, target_rel)
    # 大小限制 12MB
    if len(body) > 12 * 1024 * 1024:
        return {"ok": False, "error": "文件超过 12MB, 请压缩后再传"}
    # ---- 自动调规格管线: 任意图 -> 居中裁到站点比例 -> 缩放定稿 -> 白底 -> 红线预检 (PIL 缺失则原样直写) ----
    notes, issues, warns = [], [], []
    proc = "raw(PIL缺失,已原样直写)"
    try:
        import io as _io
        from PIL import Image as _Img
        img = _Img.open(_io.BytesIO(body))
        img.load()
        tname = os.path.basename(target_rel)
        if "_main" in tname:
            kind = "main"
        elif _re.search(r"_d\d\.(jpg|jpeg|png|webp)$", tname, _re.I):
            kind = "detail"
        else:
            kind = "other"
        img, notes = _auto_fit(img, kind)
        issues, warns = _redline_qc(img, kind)
        if issues:
            return {"ok": False, "error": "红线预检未过: " + "; ".join(issues) + " — 已放弃写入, 请换一张更合适的图", "qc": notes + issues}
        buf = _io.BytesIO()
        img.save(buf, "JPEG", quality=85, optimize=True)
        body = buf.getvalue()
        proc = "auto(" + kind + ")->%dx%d" % img.size
    except ImportError:
        warns = ["环境缺 Pillow, 未自动调规格"]
    except Exception as e:
        return {"ok": False, "error": "图片解析失败(不是有效图片?): " + str(e)[:120]}
    # 写入前备份旧图 (同目录 _img_backup_<ts>/, 可回滚); 新建图无旧图可备, 跳过
    if not is_new:
        try:
            bdir = os.path.join(os.path.dirname(target), "_img_backup_%d" % int(_time.time()))
            os.makedirs(bdir, exist_ok=True)
            _shutil.copy2(target, os.path.join(bdir, os.path.basename(target)))
        except Exception:
            pass
    with open(target, "wb") as f:
        f.write(body)
    # 自动处理缓存: 图片内容变了, 全站 ?v= 版本号立刻刷新, 浏览器不会再拿旧图
    bust_ver = str(int(_time.time()))
    r = _subprocess.run("python ../bust_all.py " + bust_ver, cwd=BASE, shell=True, capture_output=True, text=True, timeout=300)
    bust_ok = r.returncode == 0
    audit("image_upload", {"file": os.path.basename(target_rel), "from": base, "size": len(body), "proc": proc, "qc": notes + warns, "bust": bust_ver, "bust_ok": bust_ok})
    return {"ok": True, "file": os.path.basename(target_rel), "from": base, "relpath": target_rel.replace(os.sep, "/"), "size": len(body),
            "processed": proc, "auto_notes": notes + warns, "cache_bust": bust_ver, "cache_bust_ok": bust_ok}


# ---- speed test (后台实时测速) ----
SPEED_PAGES = ["/", "/products.html", "/products/blade.html", "/contact.html"]


def run_speed_test():
    import urllib.request
    out = []
    for p in SPEED_PAGES:
        try:
            t0 = _time.time()
            req = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, p), headers={"User-Agent": "yinuo-speed/1.0", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=15) as r:
                ttfb = _time.time() - t0
                r.read()
            total = _time.time() - t0
            out.append({"page": p, "ttfb": round(ttfb, 2), "total": round(total, 2), "ok": True})
        except Exception as e:
            out.append({"page": p, "ok": False, "error": str(e)[:60]})
    return out


# ---- blog management ----
BLOG_DIR = os.path.join(BASE, "blog")
BLOG_RECYCLE = os.path.join(BASE, "_blog_recycle")
os.makedirs(BLOG_RECYCLE, exist_ok=True)


def list_blog():
    """Scan blog/*.html -> [{file, title, date}] (newest first). index.html excluded."""
    out = []
    if os.path.isdir(BLOG_DIR):
        for f in sorted(os.listdir(BLOG_DIR)):
            if not f.endswith(".html") or f == "index.html":
                continue
            full = os.path.join(BLOG_DIR, f)
            title = f
            try:
                t = open(full, encoding="utf-8", errors="replace").read(4000)
                m = _re.search(r"<title>([^<]+)</title>", t, _re.I)
                if m:
                    title = m.group(1).strip()
            except Exception:
                pass
            out.append({"file": f, "title": title, "date": _time.strftime("%Y-%m-%d %H:%M",
                                                                         _time.localtime(os.path.getmtime(full)))})
    out.sort(key=lambda x: x["file"], reverse=True)
    return out


def blog_recycle(file_name):
    """Move blog/<file_name> into _blog_recycle/. Returns (ok, message)."""
    if not file_name or "/" in file_name or "\\" in file_name or file_name.startswith("."):
        return False, "invalid file name"
    src = os.path.join(BLOG_DIR, file_name)
    if not os.path.isfile(src) or not file_name.endswith(".html") or file_name == "index.html":
        return False, "file not found in blog/"
    dest = os.path.join(BLOG_RECYCLE, file_name)
    if os.path.exists(dest):
        n = 1
        stem, ext = os.path.splitext(file_name)
        while os.path.exists(dest):
            dest = os.path.join(BLOG_RECYCLE, "%s.%d%s" % (stem, n, ext))
            n += 1
    os.replace(src, dest)
    audit("blog_recycle", {"file": file_name, "to": dest})
    return True, "moved to _blog_recycle/"


def run_regen_sitemap():
    """Run scripts/regen_sitemap.py; returns (ok, message)."""
    script = os.path.join(BASE, "scripts", "regen_sitemap.py")
    try:
        r = _subprocess.run([sys.executable, script], cwd=BASE,
                            capture_output=True, text=True, timeout=120)
        out = ((r.stdout or "") + (r.stderr or "")).strip()
        return r.returncode == 0, out[-300:] or ("ok" if r.returncode == 0 else "failed")
    except Exception as e:
        return False, "regen_sitemap error: %s" % e


def run_publish():
    def sh(cmd, cwd=BASE):
        return _subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True, timeout=900)
    # auto-regenerate sitemap.xml before committing (blog/ included)
    sm_ok, sm_msg = run_regen_sitemap()
    sm_note = ("sitemap 已自动更新 ✅\n" if sm_ok else "⚠ sitemap 重新生成失败(%s)\n" % sm_msg)
    r0 = sh("git add -A")
    r1 = sh("git diff --cached --quiet")
    if r1.returncode == 0:
        return {"ok": True, "published": False, "message": "没有需要发布的改动 (工作区是干净的)"}
    r2 = sh('git commit -m "自助后台发布 %s"' % _time.strftime("%Y-%m-%d %H:%M"))
    if r2.returncode != 0:
        return {"ok": False, "message": "git commit 失败: " + (r2.stderr or r2.stdout)[:200]}
    r3 = sh("railway up")
    tail = (r3.stdout or "") + (r3.stderr or "")
    if r3.returncode != 0:
        return {"ok": False, "message": "railway up 失败: " + tail[-400:]}
    audit("publish", {"commit": (r2.stdout or "").split()[-1] if r2.stdout else "?"})
    return {"ok": True, "published": True, "message": sm_note + "已提交并发布成功 ✅ 约 30 秒后线上生效: " + tail[-200:]}


def review_decision(item_id, approve, reviewer="admin"):
    q = load_json(PENDING, [])
    for item in q:
        if item["id"] == item_id:
            item["status"] = "approved" if approve else "rejected"
            item["reviewer"] = reviewer
            item["reviewed_at"] = now()
            if approve:
                apply_on_approve(item)
            save_json(PENDING, q)
            audit("review", {"id": item_id, "approve": approve, "reviewer": reviewer})
            return "ok", "approved" if approve else "rejected"
    return "error", "not found"


def apply_on_approve(item):
    c = seed_content()
    if item["kind"] == "site":
        c.setdefault("site", {})[item["field"]] = item["value"]
    else:
        c.setdefault("products", {}).setdefault(item["product_id"], {})[item["field"]] = item["value"]
    save_json(CONTENT, c)
    if item["kind"] == "product" and item["field"] in ("price_range", "moq", "lead_time", "keywords"):
        write_through_kb(item["product_id"], item["field"], item["value"])


# ---- HTTP ----
try:
    from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
except ImportError:
    from http.server import HTTPServer as ThreadingHTTPServer, SimpleHTTPRequestHandler

os.chdir(BASE)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass  # quiet

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _read_body(self):
        if self._raw_bytes is None:
            n = int(self.headers.get("Content-Length") or 0)
            self._raw_bytes = self.rfile.read(n) if n else b""
        raw = self._raw_bytes
        try:
            return json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            return {"_raw": raw.decode("utf-8", "replace")}

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        self._raw_bytes = None
        body = self._read_body()
        if path == "/api/login":
            # 登录: 正确密码 -> 发 session cookie; 未开启登录 -> 直接 ok
            if not ADMIN_PASSWORD:
                self._json({"ok": True, "auth": "off"})
                return
            pw = body.get("password", "")
            if _hmac.compare_digest(pw, ADMIN_PASSWORD):
                tok = _admin_issue_token()
                audit("admin_login", {"ip": self.client_address[0]})
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Set-Cookie", "yinuo_admin=" + tok +
                                 "; Path=/; HttpOnly; SameSite=Lax; Max-Age=" + str(_ADMIN_TTL))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(b'{"ok": true}')
            else:
                import time as _t
                _t.sleep(1.0)  # 慢一点, 提高爆破成本
                audit("admin_login_failed", {"ip": self.client_address[0]})
                self._json({"ok": False, "error": "bad password"}, 401)
            return
        if path in PROTECTED_POST and not _admin_authenticated(self):
            self._json({"ok": False, "error": "unauthorized"}, 401)
            return
        if path == "/lead":
            body.setdefault("ts", now())
            body.setdefault("source", "site-chatbot")
            tag_lead_region(body, path, self.path.split("?", 1)[1] if "?" in self.path else "")
            append_jsonl(LEADS, body)
            audit("lead", {"why": body.get("why"), "score": body.get("score"), "status": body.get("status")})
            self._json({"ok": True, "stored": "leads.jsonl"})
        elif path == "/subscribe":
            body.setdefault("ts", now())
            append_jsonl(SUBS, body)
            self._json({"ok": True, "stored": "subscribers.jsonl"})
        elif path == "/api/update":
            status, msg = apply_change(body)
            self._json({"ok": status != "error", "status": status, "message": msg},
                       200 if status != "error" else 400)
        elif path == "/api/review":
            ok, msg = review_decision(body.get("id"), body.get("approve", False), body.get("reviewer", "admin"))
            self._json({"ok": ok, "message": msg}, 200 if ok else 404)
        elif path == "/api/beacon":
            try:
                b = json.loads((self._raw_bytes or b"{}").decode("utf-8"))
            except Exception:
                b = {}
            b.setdefault("ts", now())
            append_jsonl(BEACON, b)
            self._json({"ok": True})
        elif path == "/api/image_upload":
            # multipart 上传: 不能走 JSON 解析, 用缓存的原始字节
            res = handle_image_upload(self.headers, self._raw_bytes or b"")
            self._json(res, 200 if res.get("ok") else 400)
        elif path == "/api/publish":
            self._json(run_publish())
        elif path == "/api/blog_delete":
            ok, msg = blog_recycle(body.get("file", ""))
            if ok:
                run_regen_sitemap()  # keep sitemap in sync right away
            self._json({"ok": ok, "message": msg}, 200 if ok else 400)
        elif path == "/api/review":
            ok, msg = review_decision(body.get("id"), body.get("approve", False), body.get("reviewer", "admin"))
            self._json({"ok": ok, "message": msg}, 200 if ok else 404)
        elif path == "/api/lead_update":
            # 线索跟进: 按 ts 定位, 改 status / 加 note (原子重写 jsonl)
            ts = (body.get("ts") or "").strip()
            if not ts:
                self._json({"ok": False, "error": "ts required"}, 400)
                return
            rows = read_jsonl(LEADS)
            hit = None
            for row in rows:
                if row.get("ts") == ts:
                    hit = row
                    break
            if not hit:
                self._json({"ok": False, "error": "lead not found"}, 404)
                return
            if body.get("status"):
                hit["status"] = body["status"]
            if body.get("note") is not None:
                hit.setdefault("notes", [])
                if isinstance(hit["notes"], str):
                    hit["notes"] = [hit["notes"]]
                hit["notes"].append({"ts": now(), "text": body["note"]})
            hit["updated_ts"] = now()
            tmp = LEADS + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                for row in rows:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            os.replace(tmp, LEADS)
            audit("lead_update", {"ts": ts, "status": hit.get("status"), "note": (body.get("note") or "")[:120]})
            self._json({"ok": True, "lead": hit})
        else:
            self._json({"ok": False, "error": "unknown endpoint"}, 404)

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        # 地区本地化市场页: /us /uk /de (方案A 短路径) 及 /region/us 等长路径
        m_region = _re.fullmatch(r"/(region/)?([a-z]{2})\b", path or "/")
        if m_region and m_region.group(2) in _load_regions():
            html = render_region_page(m_region.group(2))
            if html:
                self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            else:
                self._send(404, b"<h1>404 Not Found</h1>", "text/html; charset=utf-8")
            return
        if path == "/api/regions":
            self._json({"ok": True, "regions": {c: {"enabled": isinstance(v, dict) and v.get("enabled", False),
                                                    "country": (v or {}).get("country") if isinstance(v, dict) else None,
                                                    "currency": (v or {}).get("currency") if isinstance(v, dict) else None}
                                          for c, v in _load_regions().items()}})
        if path == "/admin":
            # 后台: 自己生成, 保持原样(no-store), 不走静态缓存逻辑
            if not _admin_authenticated(self):
                self._send(200, _admin_login_page(), "text/html; charset=utf-8")
                return
            self._send(200, render_admin(), "text/html; charset=utf-8")
        elif path == "/api/review":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            self._json({"ok": True, "pending": load_json(PENDING, [])})
        elif path == "/api/content":
            self._json({"ok": True, "content": seed_content(), "pending": load_json(PENDING, [])})
        elif path == "/api/leads":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            leads = []
            if os.path.exists(LEADS):
                with open(LEADS, encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            leads.append(json.loads(line))
                        except Exception:
                            pass
            leads.sort(key=lambda x: x.get("intent_score", 0), reverse=True)
            hot = [l for l in leads if l.get("status") == "PUSH_TO_SALES"]
            self._json({"ok": True, "leads": leads, "count": len(leads), "hot": len(hot)})
        elif path == "/api/products_img":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            imgs = []
            for f in sorted(os.listdir(os.path.join(BASE, "products"))):
                if not f.endswith(".html"):
                    continue
                try:
                    t = open(os.path.join(BASE, "products", f), encoding="utf-8").read()
                    m = _re.search(r"assets/images/archery/(\w+_main\.jpg)", t)
                    n = _re.search(r"<h1[^>]*>([^<]+)</h1>", t)
                    if m:
                        imgs.append({"file": m.group(1), "slug": f[:-5], "name": n.group(1).strip() if n else f[:-5]})
                except Exception:
                    pass
            self._json({"ok": True, "images": imgs})
        elif path == "/api/traffic":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            self._json({"ok": True, "traffic": traffic_summary()})
        elif path == "/api/speed_test":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            self._json({"ok": True, "results": run_speed_test()})
        elif path == "/api/subscribers":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            subs = []
            if os.path.exists(SUBS):
                with open(SUBS, encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            subs.append(json.loads(line))
                        except Exception:
                            pass
            self._json({"ok": True, "subscribers": subs, "count": len(subs)})
        elif path == "/api/blog_list":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            self._json({"ok": True, "posts": list_blog()})
        elif path == "/api/sitemap_regen":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            ok, msg = run_regen_sitemap()
            self._json({"ok": ok, "message": msg}, 200 if ok else 500)
        elif path == "/api/overview":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            import datetime as _dt
            now_iso = now()
            cutoff = lambda days: _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=days)
            leads = read_jsonl(LEADS)
            def _in_days(ts, days):
                if not ts:
                    return False
                try:
                    return _dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) >= cutoff(days)
                except Exception:
                    return False
            status_dist = {}
            for l in leads:
                st = l.get("status") or "NEW"
                status_dist[st] = status_dist.get(st, 0) + 1
            subs = read_jsonl(SUBS)
            pending = load_json(PENDING, [])
            content = seed_content()
            products = content.get("products", []) if isinstance(content, dict) else []
            self._json({
                "ok": True, "server_time": now_iso,
                "leads": {
                    "total": len(leads),
                    "last_7d": sum(1 for l in leads if _in_days(l.get("ts"), 7)),
                    "last_30d": sum(1 for l in leads if _in_days(l.get("ts"), 30)),
                    "status_dist": status_dist,
                    "hot": sum(1 for l in leads if l.get("status") == "PUSH_TO_SALES"),
                },
                "traffic": traffic_summary(),
                "subscribers": {"total": len(subs)},
                "pending_review": len(pending),
                "products": len(products),
                "recent_leads": leads[-10:][::-1],
            })
        elif path == "/api/activity":
            if not _admin_authenticated(self):
                self._json({"ok": False, "error": "unauthorized"}, 401)
                return
            import datetime as _dt
            cutoff = lambda days: _dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=days)
            def _in_days(ts, days):
                if not ts:
                    return False
                try:
                    return _dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) >= cutoff(days)
                except Exception:
                    return False
            from urllib.parse import urlsplit, parse_qs
            q = parse_qs(urlsplit(self.path).query)
            days = min(int(q.get("days", ["30"])[0]), 90)
            items = []
            for l in read_jsonl(LEADS):
                if _in_days(l.get("ts"), days):
                    items.append({"ts": l.get("ts"), "type": "lead",
                                  "title": "%s <%s> %s" % (l.get("name") or l.get("email") or "?", l.get("status") or "NEW", (l.get("message") or "")[:80])})
            for r in read_jsonl(BEACON, limit=5000):
                if _in_days(r.get("ts"), days):
                    items.append({"ts": r.get("ts"), "type": "pageview",
                                  "title": "%s (%s)" % (r.get("page", "/"), (r.get("ua") or "")[:40])})
            for a in read_jsonl(AUDIT, limit=1000):
                if _in_days(a.get("ts"), days):
                    items.append({"ts": a.get("ts"), "type": "audit",
                                  "title": "%s: %s" % (a.get("event"), a.get("detail", ""))})
            for p in load_json(PENDING, []):
                if not isinstance(p, dict):
                    p = {"text": str(p)}
                ts = p.get("ts")
                if _in_days(ts, days):
                    items.append({"ts": ts or "", "type": "pending",
                                  "title": (p.get("text") or p.get("title") or str(p))[:80]})
            items.sort(key=lambda x: x.get("ts") or "", reverse=True)
            self._json({"ok": True, "count": len(items), "items": items[:300]})
        else:
            # 地区前缀静态页: /jp/products.html, /jp/products/foo.html, /jp/assets/... →
            # 剥离地区前缀服务根目录对应文件 (首段为地区码即剥离, 任意深度)
            _r = path.lstrip("/").split("/", 1)
            if _r[0] in _load_regions() and len(_r) > 1:
                path = "/" + _r[1]
            fpath = os.path.join(BASE, path.lstrip("/"))
            is_dir = os.path.isdir(fpath)
            if is_dir:
                fpath = os.path.join(fpath, "index.html")
            exists = os.path.exists(fpath)
            if not exists and path != "/" and "." not in path.rsplit("/", 1)[-1]:
                # 干净短路径兜底: /blog/xxx 或 /about → 尝试对应 .html 文件
                _clean = os.path.join(BASE, path.lstrip("/") + ".html")
                if os.path.isfile(_clean):
                    fpath = _clean
                    exists = True
            if not exists and path.split("/")[-1] == "analytics.js":
                # deep pages reference assets/js/analytics.js relative to /products/
                for cand in (
                    os.path.join(BASE, "assets", "js", "analytics.js"),
                    os.path.join(BASE, "assets", "analytics.js"),
                ):
                    if os.path.exists(cand):
                        fpath = cand
                        exists = True
                        break
            if not exists:
                nf = os.path.join(BASE, "404.html")
                if os.path.exists(nf):
                    body = open(nf, "rb").read()
                    self._send(404, body, "text/html; charset=utf-8")
                else:
                    self._send(404, b"<h1>404 Not Found</h1>", "text/html; charset=utf-8")
            else:
                # 地区前缀 HTML 页: 注入该地区主题 CSS
                _r2 = self.path.split("?")[0].lstrip("/").split("/", 1)
                if len(_r2) == 2 and _r2[0] in _load_regions() and fpath.lower().endswith(".html"):
                    _rc = _r2[0]
                    _tc = os.path.join(BASE, "assets", "css", "regions", _rc + ".css")
                    if os.path.exists(_tc):
                        try:
                            _html = open(fpath, encoding="utf-8").read()
                            if "style.css" in _html and "regions/" + _rc + ".css" not in _html:
                                _link = '<link rel="stylesheet" href="/assets/css/regions/%s.css">' % _rc
                                _html = _html.replace('</head>', _link + '\n</head>', 1)
                        except Exception:
                            pass
                        data = _html.encode("utf-8")
                        self._send(200, data, "text/html; charset=utf-8")
                        return
                self._serve_static(fpath)

    def _serve_static(self, fpath):
        """Serve a static file with proper cache headers.
        - HTML: Cache-Control: no-cache (revalidate every visit via ETag)
        - Images: 30 days immutable (never change unless filename changes)
        - JS/CSS: 7 days + ETag revalidation
        """
        try:
            st = os.stat(fpath)
            mtime = int(st.st_mtime)
            size = st.st_size
            etag = '"%x-%x"' % (size, mtime)
            if fpath.lower().endswith(".html") or fpath.lower().endswith("/") or fpath.lower().endswith((".js", ".css")):
                cc = "no-cache, must-revalidate"
            elif fpath.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".gif", ".ico")):
                cc = "public, max-age=2592000"
            else:
                cc = "public, max-age=604800, must-revalidate"
            # 304 Not Modified 支持: 浏览器带旧 ETag 来, 文件没变就只回 304 头
            ifetag = self.headers.get("If-None-Match")
            if ifetag and ifetag == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", cc)
                self.end_headers()
                return
            self.send_response(200)
            ctype = self.guess_type(fpath)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cc)
            self.end_headers()
            with open(fpath, "rb") as f:
                self.wfile.write(f.read())
        except Exception as e:
            self._send(500, "server error: %s" % e)


def render_admin():
    return r"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Yinuo Archery — 后台</title>
<style>
*{box-sizing:border-box}body{font:14px/1.5 -apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;margin:0;background:#f6f4f0;color:#222}
header{background:#1a1a1a;color:#fff;padding:16px 24px;display:flex;justify-content:space-between;align-items:center}
header b{font-size:16px}a{color:#b45309}main{max-width:1080px;margin:0 auto;padding:24px}
h2{margin:0 0 4px;font-size:18px}p.sub{margin:0 0 20px;color:#666;font-size:13px}
.card{background:#fff;border:1px solid #e5e0d8;border-radius:10px;padding:18px;margin-bottom:20px}
label{display:block;font-size:12px;color:#666;margin:12px 0 4px}
input,select,textarea{width:100%;padding:9px 11px;border:1px solid #d8d2c8;border-radius:7px;font:inherit}
textarea{min-height:64px}
.row{display:flex;gap:12px;flex-wrap:wrap}.row>div{flex:1;min-width:180px}
button{background:#b45309;color:#fff;border:0;padding:10px 16px;border-radius:7px;font:inherit;cursor:pointer;font-weight:600}
button.sec{background:#555}button.ok{background:#15803d}button.no{background:#b91c1c}
.msg{margin-top:12px;padding:10px 12px;border-radius:7px;font-size:13px;display:none}
.msg.ok{background:#dcfce7;color:#166534;display:block}.msg.err{background:#fee2e2;color:#991b1b;display:block}.msg.info{background:#e0e7ff;color:#3730a3;display:block}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #eee}
.tag{display:inline-block;padding:2px 8px;border-radius:10px;font-size:11px;background:#fef3c7;color:#92400e}
.tag.pending{background:#fee2e2;color:#991b1b}.tag.applied{background:#dcfce7;color:#166534}
h3{font-size:13px;margin:0 0 12px;color:#555;text-transform:uppercase;letter-spacing:.04em}
</style></head><body>
<header><b>Yinuo Archery — 自助后台</b><span style="display:flex;gap:10px;align-items:center"><button id="btn_publish" style="background:#15803d;padding:8px 18px;border-radius:7px;border:0;color:#fff;font-weight:700;cursor:pointer">🚀 发布上线</button><span id="pub_status" style="font-size:12px;color:#9ca3af"></span></span></header><div id="pub_log" style="display:none;max-width:1080px;margin:12px auto;background:#0f172a;color:#7dd3fc;font:12px/1.6 monospace;padding:12px 16px;border-radius:8px;white-space:pre-wrap"></div>
<main>
  <div class="card">
    <h3>① 站点文案（直改，即时生效）</h3>
    <label>站点描述 / tagline</label>
    <textarea id="site_desc"></textarea>
    <label>标签 / keywords（逗号分隔）</label>
    <input id="site_tags" placeholder="recurve bow, OEM archery, factory direct">
    <div style="margin-top:14px"><button onclick="saveSite()">保存站点文案</button></div>
    <div id="m_site" class="msg"></div>
  </div>

  <div class="card">
    <h3>② 产品（选产品 → 编辑）</h3>
    <div class="row">
      <div><label>产品</label><select id="p_sel" onchange="loadProduct()"></select></div>
      <div><label>变更字段</label>
        <select id="p_field" onchange="markReview()">
          <optgroup label="文案/标签 — 直改">
            <option value="name_display">展示名称</option>
            <option value="keywords">关键词</option>
            <option value="tags">标签</option>
            <option value="copy">描述文案</option>
          </optgroup>
          <optgroup label="结构/售价/库存 — 需人工审核">
            <option value="price_range">售价区间</option>
            <option value="moq">起订量 MOQ</option>
            <option value="lead_time">交期</option>
            <option value="category">类目</option>
            <option value="variants">变体/结构</option>
          </optgroup>
        </select></div>
    </div>
    <label>新值</label><input id="p_value" placeholder="输入修改后的值">
    <div id="p_hint" class="msg info">选「文案/标签」→ 立即生效；选「结构/售价/库存」→ 进入人工审核队列。</div>
    <div style="margin-top:14px"><button onclick="saveProduct()">提交修改</button></div>
    <div id="m_prod" class="msg"></div>
  </div>

  <div class="card">
    <h3>③ 人工审核队列（结构 / 售价 / 库存变更）</h3>
    <div id="review"><p class="sub">加载中…</p></div>
  </div>

  <div class="card">
    <h3>④ 访问数据（真实访客统计 · 每会话记一次）</h3>
    <p class="sub">访客每打开一个页面（同一会话内不重复计），后台自动记一笔。这里看最近 14 天趋势和热门页面。GA4 后台（谷歌那边）24h 后开始出更细的报表，这里是本地兜底。</p>
    <div id="traffic_cards" style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:14px"></div>
    <div class="row">
      <div>
        <h3 style="margin-bottom:8px">近 14 天访问趋势</h3>
        <div id="traffic_chart" style="background:#f9f7f4;border-radius:8px;padding:12px;min-height:120px"></div>
      </div>
      <div>
        <h3 style="margin-bottom:8px">热门页面 TOP</h3>
        <div id="traffic_pages" style="font-size:13px;line-height:1.9"></div>
      </div>
    </div>
    <div style="margin-top:10px"><button class="sec" onclick="loadTraffic()">↻ 刷新访问数据</button></div>
  </div>

  <div class="card">
    <h3>⑤ 图片管理（拖个新图上去就换掉旧的 · 自动处理缓存）</h3>
    <p class="sub">左边选产品主图，把新图文件<b>拖进虚线框</b>（或点框选文件）→ 自动覆盖旧图 + 自动刷新全站缓存版本号 → 点顶部「发布上线」生效。<b>红线提醒：图片里不能有中文、不能有蓝色英文标题残留、长度标注线必须与 PDF 画册一致。</b>只允许替换已有图片，不能新建文件。</p>
    <div class="row" style="align-items:flex-start">
      <div style="flex:0 0 340px">
        <label>要替换的图片</label>
        <select id="img_sel" style="min-height:120px"></select>
      </div>
      <div style="flex:1">
        <label>新图拖到这里（或点击选择文件）· 随便什么文件名都行，自动调成站点规格</label>
        <div id="drop_zone" style="border:2px dashed #b45309;border-radius:10px;padding:28px;text-align:center;background:#fffbeb;cursor:pointer;min-height:120px">
          <div style="font-size:34px">🖼️</div>
          <div style="margin-top:6px;color:#92400e">拖新图到此处 · 任意文件名/JPG/PNG · ≤12MB · 自动裁规格+白底+红线预检</div>
          <div id="drop_name" style="margin-top:6px;font-size:12px;color:#555"></div>
        </div>
        <input type="file" id="img_file" accept="image/*" style="display:none">
        <div id="m_img" class="msg"></div>
      </div>
    </div>
    <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <span id="img_cur" style="font-size:13px;color:#555"></span>
    </div>
  </div>

  <div class="card">
    <h3>⑥ 网站速度持续监控（动图仪表盘）</h3>
    <p class="sub">实时测 4 个关键页面的打开速度。绿=正常(首屏 &lt;4s) · 黄=偏慢(4~6s) · 红=慢或挂了(&gt;6s)。每 6 小时后台自动巡检一次；Railway 免费额度空闲约 15 分钟会休眠，首次访问慢几秒属正常。</p>
    <div id="speed_dash" style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px"></div>
    <div id="speed_hist" style="font:12px/1.6 monospace;background:#f9f7f4;border-radius:8px;padding:10px;min-height:30px;white-space:pre-wrap"></div>
    <div style="margin-top:10px"><button onclick="runSpeed()">⚡ 立即测速</button> <span id="speed_auto" style="font-size:12px;color:#888;margin-left:8px">每 30 秒自动刷新</span></div>
  </div>

  <div class="card">
    <h3>⑦ 线索收件箱（聊天机器人自动写入 · 按意向排序）</h3>
    <p class="sub">访客在在线聊天里留下询盘即落库到这里（leads.jsonl，任何设备都看得到）。
      高意向（PUSH_TO_SALES）标红置顶。正式报价单 / 合同 / 账期一律由人工销售跟进。</p>
    <div id="lead_summary" class="msg info">加载中…</div>
    <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap">
      <button class="sec" onclick="loadLeads()">↻ 刷新</button>
      <button class="sec" onclick="exportLeads('csv')">导出 CSV</button>
      <button class="sec" onclick="exportLeads('json')">导出 JSON</button>
    </div>
    <div id="leads" style="margin-top:12px"><p class="sub">加载中…</p></div>
  </div>

  <div class="card" id="chat_log_card">
    <h3>⑧ 聊天记录（完整对话回放）</h3>
    <p class="sub">每条线索都保存了机器人和访客的完整对话。点「查看聊天」展开。</p>
    <div id="chat_logs" style="margin-top:12px"><p class="sub">加载中…</p></div>
  </div>

  <div class="card">
    <h3>⑨ 博客管理（blog/ 目录）</h3>
    <p class="sub">扫描 blog/ 下的文章：可预览、可删除。删除不直接删文件，而是移入 _blog_recycle/ 回收站（误删可手动恢复）。sitemap.xml 会在发布时自动重新生成（含 blog/ 全部文章）。</p>
    <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <button class="sec" onclick="loadBlog()">↻ 刷新列表</button>
      <button class="sec" onclick="regenSitemap()">🗺 立即重新生成 sitemap</button>
      <span id="m_blog" class="msg" style="margin-top:0"></span>
    </div>
    <div id="blog_list" style="margin-top:12px"><p class="sub">加载中…</p></div>
  </div>
</main>
<script>
var DATA={content:null,pending:[]};
function $(id){return document.getElementById(id)}
function flash(id,txt,cls){var e=$(id);e.className="msg "+cls;e.textContent=txt}
function markReview(){var f=$("p_field").value;var r=["price","price_range","moq","inventory","stock","lead_time","category","structure","variants"];
 $("p_hint").className="msg "+(r.indexOf(f)>=0?"err":"info");
 $("p_hint").textContent=r.indexOf(f)>=0?"⚠ 该字段属「结构/售价/库存」，提交后进入人工审核队列，需批准后才生效。":"选「文案/标签」类字段将立即生效。";}
async function load(){var r=await fetch("/api/content");var j=await r.json();DATA=j.content||{site:{},products:{}};DATA.pending=j.pending||[];
 var sel=$("p_sel");var ks=Object.keys(DATA.products);
 sel.innerHTML=ks.map(function(k){return '<option value="'+k+'">'+DATA.products[k].name_display+'</option>'}).join("");
 if(ks[0])loadProduct();$("site_desc").value=DATA.site.description||"";$("site_tags").value=(DATA.site.tags||[]).join(", ");
 loadReview();}
function loadProduct(){var k=$("p_sel").value;var p=DATA.products[k]||{};$("p_value").value=(p[$("p_field").value])?(Array.isArray(p[$("p_field").value])?p[$("p_field").value].join(", "):p[$("p_field").value]):"";markReview();}
async function saveSite(){var ch={kind:"site",field:"description",value:$("site_desc").value,actor:"admin"};
 var r1=await fetch("/api/update",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(ch)});var j1=await r1.json();
 var ch2={kind:"site",field:"tags",value:$("site_tags").value.split(",").map(function(s){return s.trim()}).filter(Boolean),actor:"admin"};
 var r2=await fetch("/api/update",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(ch2)});var j2=await r2.json();
 flash("m_site",j1.message+" / "+j2.message,(j1.ok&&j2.ok)?"ok":"err");load();}
async function saveProduct(){var pid=$("p_sel").value;var f=$("p_field").value;var v=$("p_value").value;
 if(f==="keywords"||f==="tags")v=v.split(",").map(function(s){return s.trim()}).filter(Boolean);
 var ch={kind:"product",product_id:pid,field:f,value:v,actor:"admin"};
 var r=await fetch("/api/update",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(ch)});var j=await r.json();
 flash("m_prod",j.message,j.ok?"ok":"err");load();}
function loadReview(){var p=DATA.pending;$("review").innerHTML=p.length?"<table><tr><th>ID</th><th>字段</th><th>值</th><th>状态</th><th>操作</th></tr>"+p.map(function(it){
 var st=it.status;var btns=(st==="pending"?'<button class="ok" onclick="rev(\''+it.id+'\',true)">批准</button> <button class="no" onclick="rev(\''+it.id+'\',false)">驳回</button>':"");
 return '<tr><td>'+it.id+'</td><td>'+(it.product_id||it.kind)+" · "+it.field+'</td><td style="max-width:220px">'+String(JSON.stringify(it.value)).slice(0,60)+'</td><td><span class="tag '+(st==="pending"?"pending":"applied")+'">'+st+'</span></td><td>'+btns+'</td></tr>'}).join("")+"</table>":'<p class="sub">暂无待审核变更。结构/售价/库存类修改提交后会出现在这里。</p>';
 if(window._pendingCount!==p.length){window._pendingCount=p.length}}
async function rev(id,ok){var r=await fetch("/api/review",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id:id,approve:ok,reviewer:"admin"})});var j=await r.json();if(j.ok)load();}
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
async function loadLeads(){
  var r=await fetch("/api/leads");var j=await r.json();var L=j.leads||[];window._leads=L;
  renderChatLogs();
  var sum=$( "lead_summary");
  if(!L.length){sum.className="msg info";sum.textContent="还没有线索。访客在在线聊天里留下询盘后会出现在这里（已接服务端 /lead 落库）。";}
  else{sum.className="msg ok";sum.textContent="共 "+j.count+" 条线索 · 其中高意向(PUSH_TO_SALES) "+j.hot+" 条 —— 请优先跟进。";}
  $("leads").innerHTML=L.length?("<table><tr><th>意向</th><th>时间</th><th>姓名/公司</th><th>联系方式</th><th>产品/数量</th><th>标签</th><th>状态</th></tr>"+L.map(function(l){
    var hot=l.status==="PUSH_TO_SALES";
    var tr="<tr"+(hot?' style="background:#fef2f2"':"")+">";
    tr+="<td><b>"+(l.intent_score||0)+"</b>"+(hot?" 🔴":"")+"</td>";
    tr+="<td>"+esc((l.created||"").slice(0,16).replace("T"," "))+"</td>";
    tr+="<td>"+esc(l.name||"")+"<br><small>"+esc(l.company||"")+"</small></td>";
    tr+="<td>"+esc(l.contact||"")+"</td>";
    tr+="<td>"+esc(l.product||"")+(l.qty?"<br><small>×"+esc(l.qty)+"</small>":"")+"</td>";
    tr+="<td>"+(l.tags||[]).map(function(t){return '<span class="tag">'+esc(t)+'</span>'}).join(" ")+"</td>";
    tr+="<td><span class=\"tag "+(hot?"pending":"applied")+"\">"+esc(l.status||"pending")+"</span></td></tr>";
    return tr;
  }).join("")+"</table>"):'<p class="sub">无</p>';
}
function exportLeads(fmt){
  var L=window._leads||[];
  if(!L.length){alert("暂无线索可导出");return;}
  var content,dl,mime;
  if(fmt==="json"){content=JSON.stringify(L,null,2);dl="leads.json";mime="application/json";}
  else{
    var cols=["created","intent_score","name","company","contact","product","category","qty","status","tags","why"];
    function cell(v){v=(v==null?"":(Array.isArray(v)?v.join("|"):v));v=String(v).replace(/"/g,'""');return '"'+v+'"';}
    var rows=L.map(function(l){return cols.map(function(c){return cell(l[c])}).join(",")});
    content="\ufeff"+cols.join(",")+"\n"+rows.join("\n");dl="leads.csv";mime="text/csv;charset=utf-8";
  }
  var blob=new Blob([content],{type:mime});var a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=dl;a.click();URL.revokeObjectURL(a.href);
}
function showTranscript(idx){
  var el=document.getElementById("tr_"+idx);
  if(el){el.style.display=el.style.display==="none"?"block":"none";}
}
function renderChatLogs(){
  var L=window._leads||[];
  var el=document.getElementById("chat_logs");
  if(!L.length){el.innerHTML='<p class="sub">还没有聊天数据。</p>';return;}
  var html=L.map(function(l,i){
    var hot=l.status==="PUSH_TO_SALES";
    var t=l.transcript;
    var chatHtml="";
    if(t && t.length){
      chatHtml="<div style=\"margin-top:8px;padding:10px;background:#f9f7f4;border-radius:6px;font-size:12px;line-height:1.7\">"+
        t.map(function(m){
          var who=m.from||m.role||"bot";
          var txt=m.text||m.message||"";
          var isBot=who==="bot"||who==="assistant";
          var bubble=isBot?"background:#fff;border:1px solid #e5e0d8":"background:#1a1a1a;color:#fff";
          var label=isBot?"🤖 机器人":"👤 访客";
          return '<div style="margin:4px 0"><small style="color:#888">'+label+'</small><div style="margin-top:2px;padding:6px 10px;border-radius:6px;display:inline-block;'+bubble+'">'+esc(txt)+'</div></div>';
        }).join("")+"</div>";
    } else {
      chatHtml='<div style="margin-top:8px;color:#999;font-size:12px">（此线索未保存聊天记录）</div>';
    }
    var tr="<div style=\"border:1px solid #e5e0d8;border-radius:8px;padding:12px;margin-bottom:10px;"+(hot?"background:#fef2f2":"")+'">'
      +"<div style=\"display:flex;justify-content:space-between;align-items:center\">"
      +"<div><b>"+esc(l.name||"匿名")+"</b> <small>"+esc(l.company||"")+"</small> · <span style=\"color:"+(hot?"#b91c1c":"#555")+'"><b>'+(l.intent_score||0)+"分</b> "+(hot?"🔴 PUSH_TO_SALES":"")+"</span></div>"
      +"<button class=\"sec\" style=\"padding:6px 12px;font-size:12px\" onclick=\"showTranscript("+i+')\">查看聊天 ▼</button></div>'
      +"<div id=\"tr_"+i+"\" style=\"display:none\">"+chatHtml+"</div>"
      +"</div>";
    return tr;
  }).join("");
  el.innerHTML=html;
}
/* ---- ⑨ 博客管理 ---- */
async function loadBlog(){
  var el=$("blog_list");
  try{
    var r=await fetch("/api/blog_list");var j=await r.json();
    var P=j.posts||[];
    if(!P.length){el.innerHTML='<p class="sub">暂无博客（blog/ 目录下没有文章）。</p>';return;}
    el.innerHTML="<table><tr><th>文件</th><th>标题</th><th>日期</th><th>操作</th></tr>"+P.map(function(p){
      return "<tr><td><code>"+esc(p.file)+"</code></td><td>"+esc(p.title)+"</td><td>"+esc(p.date)+"</td>"
        +"<td><a href=\"/blog/"+esc(p.file)+"\" target=\"_blank\" rel=\"noopener\">预览 ↗</a> "
        +"<button class=\"no\" style=\"padding:5px 12px;font-size:12px\" onclick=\"delBlog('"+esc(p.file)+"')\">删除</button></td></tr>";
    }).join("")+"</table>";
  }catch(e){el.innerHTML='<p class="sub">加载失败: '+esc(e)+"</p>";}
}
function delBlog(file){
  if(!confirm("确定删除这篇博客吗？\n\n"+file+"\n\n（不会直接删文件，移入 _blog_recycle/ 回收站，可手动恢复）"))return;
  fetch("/api/blog_delete",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({file:file})})
    .then(function(r){return r.json()})
    .then(function(j){flash("m_blog",j.message,j.ok?"ok":"err");loadBlog();});
}
async function regenSitemap(){
  flash("m_blog","正在重新生成 sitemap.xml …","info");
  var r=await fetch("/api/sitemap_regen");var j=await r.json();
  flash("m_blog",j.message+(j.ok?"":"（失败）"),j.ok?"ok":"err");
}
/* ---- ⑦ 发布 ---- */
async function publish(){
  var btn=$("btn_publish"),log=$("pub_log"),st=$("pub_status");
  if(!confirm("确认把本地所有改动提交并上线到 Railway 吗？\n（约需 1~3 分钟）"))return;
  btn.disabled=true;btn.textContent="⏳ 发布中…";st.textContent="git 提交 + railway up 运行中，别关页面";log.style.display="block";log.textContent="正在提交并发布…";
  try{
    var r=await fetch("/api/publish",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
    var j=await r.json();
    log.textContent="【"+new Date().toLocaleTimeString()+"】"+(j.ok?"成功 ✅":"失败 ❌")+"\n"+j.message;
    st.textContent=j.published?"已上线 "+new Date().toLocaleTimeString():(j.ok?"无改动可发布":"发布失败");
  }catch(e){log.textContent="请求出错: "+e}
  btn.disabled=false;btn.textContent="🚀 发布上线";
}
$("btn_publish").onclick=publish;

/* ---- ④ 访问数据 ---- */
function barChart(el,data,color){
  if(!data.length){el.innerHTML='<span class="sub">还没有访问记录（访客来过后自动出现）</span>';return}
  var max=Math.max.apply(null,data.map(function(d){return d[1]}))||1;
  el.innerHTML=data.map(function(d){
    var h=Math.max(4,Math.round(d[1]/max*80));
    var tip=d[0]+" · "+d[1]+" 次访问";
    return '<div title="'+tip+'" style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">'
      +'<div style="width:70%;max-width:34px;height:'+h+'px;background:'+color+';border-radius:4px 4px 0 0;animation:grow .6s ease"></div>'
      +'<small style="font-size:10px;color:#888;white-space:nowrap">'+d[0].slice(5)+'</small></div>';
  }).join("");
}
function loadTraffic(){
  fetch("/api/traffic").then(function(r){return r.json()}).then(function(j){
    var t=j.traffic||{total:0,daily:[],top_pages:[],devices:{}};
    var today=(t.daily[t.daily.length-1]||["?","?"])[1]||0;
    $("traffic_cards").innerHTML=
      cardStat(t.total,"总访问(近14天)",t.total>0?"#15803d":"#999")+
      cardStat(today,"今天",today>0?"#b45309":"#999")+
      cardStat((t.devices.mobile||0)+" / "+(t.devices.desktop||0),"手机 / 电脑","#2563eb");
    barChart($("traffic_chart"),t.daily,"#b45309");
    $("traffic_pages").innerHTML=t.top_pages.length?t.top_pages.map(function(p,i){
      return '<div><b>'+(i+1)+'</b> <a href="'+p[0]+'" target="_blank">'+p[0]+'</a> <span class="tag">'+p[1]+' 次</span></div>';
    }).join(""):'<span class="sub">暂无</span>';
  });
}
function cardStat(v,label,color){
  return '<div style="flex:1;min-width:120px;background:#f9f7f4;border-radius:8px;padding:12px;text-align:center">'
    +'<div style="font-size:22px;font-weight:700;color:'+color+'">'+v+'</div>'
    +'<small style="color:#666">'+label+'</small></div>';
}

/* ---- ⑤ 拖图换图 ---- */
function initImages(){
  fetch("/api/products_img").then(function(r){return r.json()}).then(function(j){
    var list=(j.images||[]).map(function(it){return [it.file, it.name]});
    list.push(["cover_story.jpg","Our Story 封面"]);
    list.push(["hero_factory.jpg","首页工厂大图"]);
    list.push(["hero_archer.jpg","首页射手图"]);
    list.push(["hero_model.jpg","首页模特图"]);
    var sel=$("img_sel");
    sel.innerHTML=list.map(function(it){return '<option value="'+it[0]+'">'+it[0]+' · '+it[1]+'</option>'}).join("");
    $("img_sel").dispatchEvent(new Event("change"));
    initDrop();
  });
}
function initDrop(){
  var dz=$("drop_zone"),fi=$("img_file");
  dz.onclick=function(){fi.click()};
  fi.onchange=function(){if(fi.files[0])doUpload(fi.files[0])};
  ["dragenter","dragover"].forEach(function(ev){dz.addEventListener(ev,function(e){e.preventDefault();dz.style.background="#fef3c7"})});
  ["dragleave","drop"].forEach(function(ev){dz.addEventListener(ev,function(e){e.preventDefault();dz.style.background="#fffbeb"})});
  dz.addEventListener("drop",function(e){if(e.dataTransfer.files[0])doUpload(e.dataTransfer.files[0])});
  $("img_sel").onchange=function(){$("img_cur").innerHTML="当前站点图片预览: <img src='assets/images/archery/"+$("img_sel").value+"' style='max-height:150px;vertical-align:middle;border-radius:6px;border:1px solid #e5e0d8'>"};
}
function doUpload(file){
  var name=$("img_sel").value;
  var dropName=$("drop_name");
  dropName.textContent="上传中: "+file.name+" → 替换 "+name+"（自动调规格）…";
  var fd=new FormData();fd.append("file",file);fd.append("target",name);
  fetch("/api/image_upload",{method:"POST",body:fd}).then(function(r){return r.json()}).then(function(j){
    if(!j.ok){dropName.innerHTML='<span style="color:#b91c1c">❌ '+j.error+'</span>';flash("m_img",j.error,"err");return}
    var auto=(j.auto_notes&&j.auto_notes.length)?"（已自动处理: "+j.auto_notes.join("，")+"）":"";
    flash("m_img","✅ "+file.name+" 已替换 "+j.file+"（"+(j.size/1024).toFixed(0)+"KB）"+auto+" · 全站缓存版本号已自动刷新 (v="+j.cache_bust+")。现在点顶部『🚀 发布上线』，访客就能看到新图。","ok");
    $("img_sel").dispatchEvent(new Event("change"));
  }).catch(function(e){dropName.innerHTML='<span style="color:#b91c1c">❌ 出错: '+e+'</span>'});
}

/* ---- ⑥ 速度监控动图 ---- */
function speedColor(t){return t<4?"#16a34a":(t<6?"#d97706":"#dc2626")}
function runSpeed(){
  var dash=$("speed_dash");
  dash.innerHTML="测速中… ⏳";
  fetch("/api/speed_test").then(function(r){return r.json()}).then(function(j){
    var res=j.results||[];
    dash.innerHTML=res.map(function(r){
      if(!r.ok)return '<div style="flex:1;min-width:130px;border:2px solid #dc2626;border-radius:10px;padding:12px;text-align:center;background:#fef2f2"><div style="font-size:12px;color:#666">'+r.page+'</div><div style="font-size:18px;font-weight:700;color:#dc2626">❌ 挂了</div></div>';
      var c=speedColor(r.ttfb);
      var pct=Math.min(100,Math.round(r.ttfb/8*100));
      return '<div style="flex:1;min-width:130px;border:2px solid '+c+'55;border-radius:10px;padding:12px;text-align:center;background:'+c+'0d">'
        +'<div style="font-size:12px;color:#666">'+r.page+'</div>'
        +'<div style="font-size:20px;font-weight:700;color:'+c+';animation:pulse 1.5s infinite">'+r.ttfb+'s</div>'
        +'<div style="font-size:11px;color:#888">总耗时 '+r.total+'s</div>'
        +'<div style="height:6px;background:#e5e7eb;border-radius:3px;margin-top:8px"><div style="height:6px;width:'+pct+'%;background:'+c+';border-radius:3px;transition:width .8s ease"></div></div></div>';
    }).join("");
    var line=res.map(function(r){return r.page+" "+(r.ok?r.ttfb+"s":"X")}).join(" | ");
    $("speed_hist").textContent="最近一次: "+line;
    var hist=localStorage.getItem("yn_speed_hist")||"";
    hist=(new Date().toLocaleTimeString()+"  "+line+"\n"+hist).split("\n").slice(0,15).join("\n");
    try{localStorage.setItem("yn_speed_hist",hist)}catch(e){}
    $("speed_hist").textContent=hist;
  });
}
setInterval(runSpeed,30000);

/* ---- 动图动画 ---- */
var st=document.createElement("style");
st.textContent="@keyframes grow{from{height:0}}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.55}}";
document.head.appendChild(st);

load();loadLeads();renderChatLogs();loadTraffic();initImages();runSpeed();loadBlog();
</script></body></html>
"""


if __name__ == "__main__":
    seed_content()
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    lan = ""
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        lan = s.getsockname()[0]
        s.close()
    except Exception:
        pass
    print(f"Yinuo B2B site server: http://127.0.0.1:{PORT}  (admin: /admin)")
    if lan:
        print(f"  局域网访问:   http://{lan}:{PORT}   (手机/同WiFi设备用这个)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
