#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过 GitHub Contents API 把本地 commit 的文件逐文件推送到远程 main。
用法: python push_github_api.py <token>
只推送相对 BASE (默认 b43e616) 有变更的文件; 远程无 sha 时 POST, 有 sha 时 PUT。
"""
import json, os, subprocess, sys, time, urllib.request, urllib.error

TOKEN = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 else "b43e616"
REPO = "jinjintao148-debug/yinuo-archery"
BRANCH = "main"
SITE = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site"

def git(*args):
    r = subprocess.run(["git", *args], cwd=SITE, capture_output=True, text=True)
    if r.returncode != 0:
        print("git fail:", " ".join(args), r.stderr[:300]); sys.exit(1)
    return r.stdout

# 本地 commit
subprocess.run(["git", "add", "-A"], cwd=SITE, check=True)
subprocess.run(["git", "commit", "-m",
    "sync via contents api %s" % time.strftime("%m-%d %H:%M")],
    cwd=SITE, capture_output=True, text=True)
head = git("rev-parse", "HEAD").strip()
parent = git("rev-parse", BASE).strip()

# 变更文件
diff = git("diff", "--name-status", parent, head).strip()
files = []
for ln in diff.splitlines():
    parts = ln.split("\t")
    st = parts[0][0]
    path = parts[-1]
    if st == "R":
        continue
    if path in ("_token_dialog.ps1", "push_github_api.py", "logs/server_8000.log",
                "data/beacon.jsonl", "data/data/speed_log.jsonl"):
        continue  # 本机辅助/日志/纯埋点, 不入远程
    if os.path.exists(os.path.join(SITE, path)):
        files.append(path)
    else:
        print("skip missing:", path)
print("pushing %d files..." % len(files))

API = "https://api.github.com"
def req(method, url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Authorization", "token " + TOKEN)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("User-Agent", "yinuo-sync")
    if data:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

def remote_sha(path):
    if not path:
        return None
    code, j = req("GET", "%s/repos/%s/contents/%s?ref=%s" % (API, REPO, path, BRANCH))
    return j.get("sha") if code == 200 else None

ok = fail = 0
for i, path in enumerate(files):
    full = os.path.join(SITE, path)
    with open(full, "rb") as f:
        b64 = __import__("base64").b64encode(f.read()).decode()
    sha = remote_sha(path)
    url = "%s/repos/%s/contents/%s" % (API, REPO, path)
    payload = {"message": "sync %s" % path, "content": b64, "branch": BRANCH}
    if sha:
        payload["sha"] = sha
    code, j = req("PUT" if sha else "POST", url, payload)
    if code in (200, 201):
        ok += 1
        print("  ok  %-40s %s" % (path[:40], code))
    else:
        fail += 1
        print("  FAIL %-40s %s %s" % (path[:40], code, str(j.get("message"))[:120]))
    time.sleep(0.15)
print("done: ok=%d fail=%d  HEAD=%s" % (ok, fail, head))
