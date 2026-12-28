#!/usr/bin/env python
# 一键替换联系方式占位 + 验证
# 用法: python replace_contact.py --wa 8613812345678 --email sales@xx.com
import re, sys, os, json, argparse

ROOT = os.path.dirname(os.path.abspath(__file__))
PLACE_WA = "8613800000000"
PLACE_EMAIL = "sales@yinuoarchery.com"

ap = argparse.ArgumentParser()
ap.add_argument("--wa", help="真实 WhatsApp 号, 带国家码纯数字, 如 8613812345678")
ap.add_argument("--email", help="真实对外邮箱")
args = ap.parse_args()
if not args.wa and not args.email:
    print("用法: python replace_contact.py --wa 86138... --email sales@xx.com")
    sys.exit(1)

targets = []
for name in os.listdir(ROOT):
    if name.endswith(".html") and os.path.isfile(os.path.join(ROOT, name)):
        targets.append(name)
for sub in ("assets/js", "assets/css"):
    d = os.path.join(ROOT, sub)
    for name in os.listdir(d):
        if name.endswith((".js", ".css")):
            targets.append(f"{sub}/{name}")

def rep(text, old, new):
    return text.replace(old, new)

changed = []
for rel in targets:
    p = os.path.join(ROOT, rel)
    t = open(p, encoding="utf-8").read()
    o = t
    if args.wa:
        t = rep(t, PLACE_WA, args.wa)
    if args.email:
        t = rep(t, PLACE_EMAIL, args.email)
    if t != o:
        open(p, "w", encoding="utf-8").write(t)
        changed.append(rel)

# config.json
cp = os.path.join(ROOT, "assets/config.json")
cfg = json.load(open(cp, encoding="utf-8"))
before = (cfg.get("whatsapp"), cfg.get("email"))
if args.wa:
    cfg["whatsapp"] = args.wa
if args.email:
    cfg["email"] = args.email
json.dump(cfg, open(cp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if before != (cfg.get("whatsapp"), cfg.get("email")):
    changed.append("assets/config.json")

print("changed files:")
for c in changed:
    print("  -", c)

# 验证残留
left_wa, left_email = [], []
for rel in targets + ["assets/config.json"]:
    t = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    if PLACE_WA in t:
        left_wa.append(rel)
    if PLACE_EMAIL in t:
        left_email.append(rel)
print("残留占位号:", left_wa or "无")
print("残留占位邮箱:", left_email or "无")
if left_wa or left_email:
    sys.exit(2)
