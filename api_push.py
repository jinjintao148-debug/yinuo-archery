#!/usr/bin/env python
# Push local-ahead commits via GitHub Contents API (git protocol blocked by node).
# Preserves commit messages, batches per commit.
import os, sys, json, subprocess, urllib.request

REPO = "jinjintao148-debug/yinuo-archery"
API = f"https://api.github.com/repos/{REPO}"
TOKEN = os.environ.get("GH_TOKEN", "").strip()
if not TOKEN:
    sys.exit("NO_TOKEN")
REPO_DIR = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site"
BR = "main"

def gh(method, path, payload=None, raw=False):
    url = path if path.startswith("http") else f"https://api.github.com{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"token {TOKEN}")
    req.add_header("Accept", "application/vnd.github+json")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read()
            return r.status, (body if raw else json.loads(body or b"null"))
    except urllib.error.HTTPError as e:
        body = e.read()
        print("HTTP", e.code, e.headers.get("X-RateLimit-Remaining"))
        try:
            print(json.loads(body).get("message", body[:300]))
        except Exception:
            print(body[:300])
        return e.code, None

def local(path, args):
    p = subprocess.run(["git", "-C", REPO_DIR] + args, capture_output=True, text=True)
    if p.returncode != 0:
        print("git fail:", path, p.stderr[:200]); sys.exit(1)
    return p.stdout

# 1) remote HEAD
st, head = gh("GET", f"{API}/commits/{BR}")
assert st == 200, "get remote head failed"
sha = head["sha"]
print("remote head:", sha[:10])

# 2) local ahead commits (oldest first)
log = local("log", ["log", f"{sha}..HEAD", "--reverse", "--name-status", "--pretty=format:COMMIT|%H|%s"])
commits = []
cur = None
for line in log.splitlines():
    if line.startswith("COMMIT|"):
        _, h, s = line.split("|", 2)
        cur = {"hash": h, "msg": s, "files": []}
        commits.append(cur)
    elif cur is not None and line.strip():
        # NUL-separated: status \0 new \0 old
        parts = line.split("\x00")
        status = parts[0]
        newpath = parts[1] if len(parts) > 1 else ""
        oldpath = parts[2] if len(parts) > 2 else ""
        if status[0] == "R":
            cur["files"].append(("A", newpath, oldpath))
        else:
            cur["files"].append((status[0], newpath, newpath))
print(f"{len(commits)} commits to push")

# 3) remote tree: file -> sha
tree = {}
st, t = gh("GET", f"{API}/git/trees/{BR}?recursive=1")
assert st == 200, "tree failed"
for e in t["tree"]:
    if e["type"] == "blob":
        tree[e["path"]] = e["sha"]

ok = True
for c in commits:
    actions = []
    for status, newpath, oldpath in c["files"]:
        full = os.path.join(REPO_DIR, newpath.replace("/", os.sep))
        if not os.path.isfile(full):
            print("skip missing:", newpath); continue
        with open(full, "rb") as f:
            b64 = __import__("base64").b64encode(f.read()).decode()
        actions.append({
            "sha": tree.get(newpath) or tree.get(oldpath),
            "path": newpath, "content": b64, "encoding": "base64",
        })
    if not actions:
        continue
    tree_actions = []
    for a in actions:
        ta = {"path": a["path"], "content": a["content"], "encoding": a["encoding"]}
        if a["sha"]:
            ta["sha"] = a["sha"]
        tree_actions.append(ta)
    st, r = gh("PUT", f"{API}/commits", {
        "message": f"{c['msg']} (via api push 12-26)",
        "tree": tree_actions,
        "parents": [sha],
    })
    if st in (200, 201):
        sha = r["sha"]
        print(f"OK  {c['hash'][:8]} {c['msg'][:50]}  -> {sha[:8]}")
    else:
        ok = False
        print(f"FAIL {c['hash'][:8]} {c['msg'][:50]} (st={st}), stopping")
        break

print("FINAL:", sha[:10], "ALL_OK" if ok else "INCOMPLETE")
