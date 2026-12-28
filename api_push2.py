#!/usr/bin/env python
# Robust API push: retry on SSL/network failure, per-step resume.
import os, sys, json, time, subprocess, base64, urllib.request, urllib.error

REPO = "jinjintao148-debug/yinuo-archery"
API = "https://api.github.com/repos/" + REPO
TOKEN = os.environ.get("GH_TOKEN", "").strip()
if not TOKEN:
    sys.exit("NO_TOKEN")
REPO_DIR = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site"
STATE = os.path.join(REPO_DIR, "api_push_state.json")

def gh(method, path, payload=None, retries=8):
    url = API + path
    data = json.dumps(payload).encode() if payload is not None else None
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, data=data, method=method)
            req.add_header("Authorization", "token " + TOKEN)
            req.add_header("Accept", "application/vnd.github+json")
            if data:
                req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            body = e.read()
            try:
                msg = json.loads(body).get("message", "")
            except Exception:
                msg = body[:200]
            if e.code in (409, 422):
                return e.code, {"message": msg}
            last = f"HTTP {e.code}: {msg}"
            if e.code == 403 and "abuse" in msg.lower():
                wait = 60
            else:
                wait = 15
        except Exception as e:
            last = repr(e)[:120]
            wait = 20
        print(f"  retry {i+1}/{retries} ({last}) sleep {wait}s", flush=True)
        time.sleep(wait)
    return None, {"message": "GAVE_UP: " + str(last)}

def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {}

def save_state(s):
    json.dump(s, open(STATE, "w"))

st, head = gh("GET", "/commits/main")
if st != 200:
    print("FATAL: cannot read remote head:", head)
    sys.exit(1)
sha = head["sha"]
print("remote head:", sha[:10], flush=True)

log = subprocess.run(["git", "-C", REPO_DIR, "log", f"{sha}..HEAD", "--reverse",
                      "--name-status", "--pretty=format:COMMIT|%H|%s"],
                     capture_output=True, text=True).stdout
commits = []
cur = None
for line in log.splitlines():
    if line.startswith("COMMIT|"):
        _, h, s = line.split("|", 2)
        cur = {"hash": h, "msg": s, "files": []}
        commits.append(cur)
    elif cur is not None and line.strip():
        parts = line.split("\x00")
        status, newpath = parts[0], parts[1] if len(parts) > 1 else ""
        oldpath = parts[2] if len(parts) > 2 else ""
        cur["files"].append(("A" if status[0] == "R" else status[0], newpath,
                             oldpath if status[0] == "R" else newpath))
print(f"{len(commits)} commits ahead", flush=True)

state = load_state()
done = state.get("done", [])

st, t = gh("GET", "/git/trees/main?recursive=1")
tree = {e["path"]: e["sha"] for e in (t.get("tree") or []) if e["type"] == "blob"}

ok = True
for c in commits:
    if c["hash"] in done:
        continue
    actions = []
    for status, newpath, oldpath in c["files"]:
        full = os.path.join(REPO_DIR, newpath.replace("/", os.sep))
        if not os.path.isfile(full):
            print("skip missing:", newpath, flush=True)
            continue
        b64 = base64.b64encode(open(full, "rb").read()).decode()
        ta = {"path": newpath, "content": b64, "encoding": "base64"}
        if newpath in tree:
            ta["sha"] = tree[newpath]
        actions.append(ta)
    if not actions:
        done.append(c["hash"]); save_state({"done": done}); continue
    st, r = gh("POST", "/commits", {
        "message": c["msg"] + " (api push 12-26)",
        "tree": actions,
        "parents": [sha],
    })
    if st in (200, 201):
        sha = r["sha"]
        done.append(c["hash"]); save_state({"done": done})
        print(f"OK  {c['hash'][:8]} -> {sha[:8]}  {c['msg'][:45]}", flush=True)
    else:
        ok = False
        print(f"FAIL {c['hash'][:8]} st={st}: {r}", flush=True)
        break

print("FINAL_SHA " + sha[:10] + (" ALL_OK" if ok and len(done) == len(commits) else " INCOMPLETE"), flush=True)
if ok and len(done) == len(commits):
    os.remove(STATE)
