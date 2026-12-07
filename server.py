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

PORT = int(os.environ.get("PORT") or (sys.argv[1] if len(sys.argv) > 1 else 8000))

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
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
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
        body = self._read_body()
        if path == "/lead":
            body.setdefault("ts", now())
            body.setdefault("source", "site-chatbot")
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
        else:
            self._json({"ok": False, "error": "unknown endpoint"}, 404)

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path == "/admin":
            # 后台: 自己生成, 保持原样(no-store), 不走静态缓存逻辑
            self._send(200, render_admin(), "text/html; charset=utf-8")
        elif path == "/api/review":
            self._json({"ok": True, "pending": load_json(PENDING, [])})
        elif path == "/api/content":
            self._json({"ok": True, "content": seed_content(), "pending": load_json(PENDING, [])})
        elif path == "/api/leads":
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
        elif path == "/api/subscribers":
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
        else:
            # serve static; fall back to 404.html for missing files
            fpath = os.path.join(BASE, path.lstrip("/"))
            is_dir = os.path.isdir(fpath)
            if is_dir:
                fpath = os.path.join(fpath, "index.html")
            exists = os.path.exists(fpath)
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
<header><b>Yinuo Archery — 内容后台</b><span>本地管理 · 文案直改 / 结构价存人工审</span></header>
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
    <h3>④ 线索收件箱（聊天机器人自动写入 · 按意向排序）</h3>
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
    <h3>⑤ 聊天记录（完整对话回放）</h3>
    <p class="sub">每条线索都保存了机器人和访客的完整对话。点「查看聊天」展开。</p>
    <div id="chat_logs" style="margin-top:12px"><p class="sub">加载中…</p></div>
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
load();loadLeads();renderChatLogs();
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
