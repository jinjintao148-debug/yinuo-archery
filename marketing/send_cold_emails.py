# -*- coding: utf-8 -*-
"""冷邮件自动发送：Gmail 网页版 compose URL 预填 + 点 Send。
队列: marketing/send-queue-17.json  日志: marketing/cold-mail-send-log.jsonl
节奏: 每封间隔 75s。失败重试一次。stdout 追加写 send-log。"""
import json, time, urllib.request, urllib.parse, websocket, os, sys, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE = os.path.join(BASE, "send-queue-17.json")
LOG = os.path.join(BASE, "cold-mail-send-log.jsonl")
CDP = "http://127.0.0.1:18800"
SITE = "https://yinuo-archery-production.up.railway.app"
SIG = ("Best regards,\nTao Jin\nSales Manager, Yinuo Archery Co.\n"
       "OEM/ODM Factory | Linyi, Shandong, China\nWebsite: " + SITE)

def sig_fr():
    return ("Cordialement,\nTao Jin\nSales Manager, Yinuo Archery Co.\n"
            "OEM/ODM Factory | Linyi, Shandong, China\nWebsite: " + SITE)

def body_a(name, team):
    return (f"Hi {team},\n\n"
            "I'll keep this short. We're Yinuo Archery, a bow factory in Shandong, China - we build compound, recurve and 3D target bows plus sights, stabilizers and complete ready-to-shoot packages for brands doing OEM/ODM.\n\n"
            "Three things that usually matter to a brand:\n"
            "1. Spec control - cam systems, draw weight range, let-off, finish colors, logo/engraving all customizable\n"
            "2. QC before shipment - every bow shot and tuned at our range before packing\n"
            "3. MOQ flexibility - we work with brands scaling up, not only big-volume orders\n\n"
            "If you're comparing suppliers for your next production run, I can send our catalog and current lead times within 24h.\n\n"
            "Worth a look?\n\n" + SIG)

def body_b(name, kind):
    return (f"Hi {kind},\n\n"
            "I'm reaching out because your business carries archery equipment, and I think we can add a profitable line to it.\n\n"
            "Yinuo Archery is a factory in China (compound/recurve/3D target bows + accessories). For dealers we offer:\n"
            "- Dealer pricing with clear margin room, not end-consumer sticker\n"
            "- Mix orders - mix models and accessories to test what sells in your market\n"
            "- Private label option later, if you want your own branded line\n\n"
            "Current catalog and price list available on request. What does your archery segment look like right now - hunting, target, or both?\n\n" + SIG)

def body_fr(name, team):
    greet = ("Bonjour " + team + ",") if team else "Bonjour,"
    return (greet + "\n\n"
            "Je me pr\u00e9sente bri\u00e8vement : Yinuo Archery est une manufacture chinoise (compound, recurve, 3D, accessoires) sp\u00e9cialis\u00e9e en OEM/ODM pour les marques d'archerie.\n\n"
            "Ce qui compte g\u00e9n\u00e9ralement pour une marque :\n"
            "- Ma\u00eetrise des specs - cam, tirage, let-off, finitions, logo personnalisables\n"
            "- Contr\u00f4le qualit\u00e9 - chaque arc est tir\u00e9 et r\u00e9gl\u00e9 sur notre parcours avant exp\u00e9dition\n"
            "- MOQ flexible - nous accompagnons aussi les marques en phase de croissance\n\n"
            "Si vous comparez des fournisseurs pour votre prochaine s\u00e9rie, je vous envoie catalogue et d\u00e9lais sous 24h.\n\n" + sig_fr())

def compose(d):
    name, ctype, email = d["name"], d["type"], d["email"]
    local = email.split("@")[0].lower()
    if ctype == "brand":
        if d["country"] == "FR":
            team = "" if local.startswith(("info", "site", "contact", "sales", "support")) else local.capitalize()
            su = ("OEM/ODM arcs depuis la Chine - usine " + name)[:55]
            return su, body_fr(name, team)
        team = name + " team" if local.startswith(("info", "contact", "sales", "support", "hello")) else (local.capitalize() if len(local) < 12 else name + " team")
        su = ("OEM archery bows for " + name)[:38]
        if len(su + " - China factory") <= 55:
            su += " - China factory"
        return su, body_a(name, team)
    # retail / proshop -> B1
    if local in ("jesse", "esse"):
        kind = "Jesse"
    else:
        kind = name + " team"
    su = "Wholesale archery gear from China - dealer pricing"
    return su, body_b(name, kind)

def get_tab(url_frag):
    tabs = [t for t in json.loads(urllib.request.urlopen(CDP + "/json", timeout=10).read()) if t.get("type") == "page"]
    for t in tabs:
        if url_frag in t.get("url", ""):
            return t
    req = urllib.request.Request(CDP + "/json/new?https://mail.google.com/mail/u/0/", method="PUT")
    t = json.loads(urllib.request.urlopen(req, timeout=15).read())
    time.sleep(4)
    return t

class WS:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=60)
        self.mid = 0
    def ev(self, expr, wait=60):
        self.mid += 1
        self.ws.send(json.dumps({"id": self.mid, "method": "Runtime.evaluate",
                                 "params": {"expression": expr, "returnByValue": True, "awaitPromise": True}}))
        self.ws.settimeout(wait)
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.mid:
                return m.get("result", {}).get("result", {}).get("value")
    def nav(self, url):
        self.mid += 1
        self.ws.send(json.dumps({"id": self.mid, "method": "Page.navigate", "params": {"url": url}}))
        self.ws.settimeout(60)
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.mid:
                return m

SEND_JS = ("(() => { const b = [...document.querySelectorAll('div[role=\"button\"]')]"
           ".find(e => (e.getAttribute('aria-label')||'').startsWith('发送') || e.textContent.trim()==='发送');"
           "if (b) { b.click(); return 'SENT_CLICK'; } return 'NO_BTN'; })()")
CHECK_JS = "(() => !!document.querySelector('input[name=\"subjectbox\"]') ? 'COMPOSE_OPEN' : 'NO_DIALOG')()"

def main():
    queue = json.load(open(QUEUE, encoding="utf-8"))
    logf = open(LOG, "a", encoding="utf-8")
    tab = get_tab("mail.google.com")
    w = WS(tab["webSocketDebuggerUrl"])
    # 确认登录态（仅告警不中止：逐封流程自带失败上报）
    who = w.ev("document.body.innerText.match(/[A-Za-z0-9._%+-]+@gmail\\.com/)?.[0] || 'UNKNOWN'")
    logged = w.ev("(() => !!document.querySelector('input[name=\"q\"], textarea[name=\"q\"]') )()")
    print("gmail account:", who, "| inbox UI:", logged, flush=True)
    if who == "UNKNOWN" and not logged:
        print("WARN: cannot confirm login state, continuing with per-email guards", flush=True)
    for i, d in enumerate(queue, 1):
        su, body = compose(d)
        url = ("https://mail.google.com/mail/u/0/?view=cm&fs=1&tf=1&to=" + urllib.parse.quote(d["email"])
               + "&su=" + urllib.parse.quote(su) + "&body=" + urllib.parse.quote(body))
        rec = {"n": i, "to": d["email"], "name": d["name"], "country": d["country"],
               "type": d["type"], "subject": su, "ts": datetime.datetime.now().isoformat(timespec="seconds")}
        ok = False
        for attempt in (1, 2):
            w.nav(url)
            time.sleep(5)
            st = w.ev(CHECK_JS)
            if st != "COMPOSE_OPEN":
                time.sleep(4)
                st = w.ev(CHECK_JS)
            if st == "COMPOSE_OPEN":
                r = w.ev(SEND_JS)
                if r == "SENT_CLICK":
                    time.sleep(8)
                    st2 = w.ev(CHECK_JS)
                    if st2 != "COMPOSE_OPEN":
                        ok = True
                        break
                    toast = w.ev("(() => /已发送|Message sent|邮件已发送/.test(document.body.innerText) )()")
                    if toast:
                        ok = True
                        break
            time.sleep(5)
        rec["ok"] = ok
        print(("OK " if ok else "FAIL ") + str(i) + " " + d["email"] + " | " + su, flush=True)
        logf.write(json.dumps(rec, ensure_ascii=False) + "\n")
        logf.flush()
        if i < len(queue):
            time.sleep(75)
    print("DONE", flush=True)

if __name__ == "__main__":
    main()