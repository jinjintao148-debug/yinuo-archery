# -*- coding: utf-8 -*-
"""Legacy domain/email cleanup: align JSON-LD/siteUrl/SITE/fallback-email to railway production domain + real gmail."""
import io, os, subprocess, json

ROOT = os.path.dirname(os.path.abspath(__file__))
OLD_URL = "https://yinuoarchery.com"
NEW_URL = "https://yinuo-archery-production.up.railway.app"
OLD_EMAIL = "sales@yinuoarchery.com"
NEW_EMAIL = "jinjintao148@gmail.com"

# skip: internal notes, recycle bin, health report data, the placeholder tool itself, progress doc
SKIP_PREFIX = ("heartbeat-notes/", "_blog_recycle/", "dist/")
SKIP_FILES = {"data/site_health_report.json", "replace_contact.py", "PROGRESS.md"}

files = subprocess.check_output(["git", "ls-files"], cwd=ROOT).decode("utf-8").splitlines()
changed = []
for rel in files:
    if rel in SKIP_FILES or rel.startswith(SKIP_PREFIX):
        continue
    if not rel.endswith((".html", ".js", ".json")):
        continue
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    try:
        s = io.open(p, encoding="utf-8").read()
    except (FileNotFoundError, UnicodeDecodeError):
        continue
    o = s
    n_url = s.count(OLD_URL)
    n_email = s.count(OLD_EMAIL)
    if n_url:
        s = s.replace(OLD_URL, NEW_URL)
    if n_email:
        s = s.replace(OLD_EMAIL, NEW_EMAIL)
    if s != o:
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)
        changed.append((rel, n_url, n_email))

print("changed files: %d" % len(changed))
for rel, nu, ne in changed:
    print("  %s  url:%d email:%d" % (rel, nu, ne))

# ---- validation ----
errs = []
for rel, _, _ in changed:
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    if rel.endswith(".json"):
        try:
            json.load(io.open(p, encoding="utf-8"))
        except Exception as e:
            errs.append("%s JSON: %s" % (rel, e))
print("json errors:", errs if errs else "none")

# ---- residual check ----
res = subprocess.check_output(
    ["git", "grep", "-l", "yinuoarchery.com"], cwd=ROOT).decode("utf-8", "replace").splitlines()
res = [r for r in res if not r.startswith(SKIP_PREFIX) and r not in SKIP_FILES]
print("residual (excl skip):", res if res else "CLEAN")