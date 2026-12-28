#!/usr/bin/env python
# API push via GitHub Git Data API: blob -> tree -> commit -> ref update.
# Preserves each local commit. Retries on network blips. Resumable via state file.
import os, sys, json, time, subprocess, base64, urllib.request, urllib.error

REPO = "jinjintao148-debug/yinuo-archery"
API = "https://api.github.com/repos/" + REPO
TOKEN = os.environ.get("GH_TOKEN", "").strip()
if not TOKEN:
    sys.exit("NO_TOKEN")
REPO_DIR = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site"
STATE = os.path.join(REPO_DIR, "api_push_state.json")

def gh(method, path, payload=None, retries=10):
    url = API + path
    data = json.dumps(payload).encode() if payload is not None else None
    last = "n/a"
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
                msg = body[:200].decode(errors="replace")
            if e.code in (409, 422, 404, 401):
                return e.code, {"message": msg}
            last = "HTTP %s: %s" % (e.code, msg)
            wait = 60 if e.code in (403, 429) else 15
        except Exception as e:
            last = repr(e)[:120]
            wait = 20
        print("  retry %d/%d (%s) sleep %ds" % (i + 1, retries, last, wait), flush=True)
        time.sleep(wait)
    return None, {"message": "GAVE_UP " + str(last)}

def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE, encoding="utf-8"))
    return {"done": [], "tip": None}

def save_state(s):
    json.dump(s, open(STATE, "w", encoding="utf-8"))

# 1. remote head
st, head = gh("GET", "/commits/main")
if st != 200:
    print("FATAL remote head:", head, flush=True)
    sys.exit(1)
remote_tip = head["sha"]
print("remote tip:", remote_tip[:10], flush=True)

# 2. local ahead
log = subprocess.run(
    ["git", "-C", REPO_DIR, "log", "%s..HEAD" % remote_tip, "--reverse",
     "--name-status", "--pretty=format:COMMIT|%H|%s"],
    capture_output=True, text=True, check=True).stdout
commits, cur = [], None
for line in log.splitlines():
    if line.startswith("COMMIT|"):
        _, h, s = line.split("|", 2)
        cur = {"hash": h, "msg": s, "files": []}
        commits.append(cur)
    elif cur is not None and line.strip():
        p = line.split("\t")
        status = p[0][0]
        if status == "R" or status == "C":
            np = p[2] if len(p) > 2 else ""
        else:
            np = p[1] if len(p) > 1 else ""
        cur["files"].append((status, np))
print("%d commits ahead" % len(commits), flush=True)

# 3. full tree map path->(sha,type)
st, t = gh("GET", "/git/trees/main?recursive=1")
if st != 200 or t.get("truncated"):
    print("FATAL tree:", st, t, flush=True)
    sys.exit(1)
tree_map = {}
for e in t["tree"]:
    if e["type"] == "blob":
        tree_map[e["path"]] = e["sha"]

state = load_state()
done = state["done"]
tip = state.get("tip") or remote_tip

ok = True
running = dict(tree_map)  # 累积树：跨提交继承
for c in commits:
    if c["hash"] in done:
        tip = state.get("tip") or tip
        continue
    # 3a. blob for each changed file
    newmap = dict(running)
    for status, path in c["files"]:
        if status[0] == "D":
            newmap.pop(path, None)
            continue
        full = os.path.join(REPO_DIR, path.replace("/", os.sep))
        if not os.path.isfile(full):
            print("skip missing", path, flush=True)
            continue
        size = os.path.getsize(full)
        st, blob = gh("POST", "/git/blobs", {
            "content": base64.b64encode(open(full, "rb").read()).decode(),
            "encoding": "base64",
        })
        if st not in (200, 201):
            print("BLOB FAIL", path, st, blob, flush=True); ok = False; break
        newmap[path] = blob["sha"]
    if not ok:
        break
    # 3b. full tree
    entries = [{"path": p, "mode": "100644", "type": "blob", "sha": s}
               for p, s in sorted(newmap.items())]
    st, tree = gh("POST", "/git/trees", {"tree": entries})
    if st not in (200, 201):
        print("TREE FAIL", st, tree, flush=True); ok = False; break
    # 3c. commit
    st, cm = gh("POST", "/git/commits", {
        "message": c["msg"],
        "tree": tree["sha"],
        "parents": [tip],
    })
    if st not in (200, 201):
        print("COMMIT FAIL", st, cm, flush=True); ok = False; break
    tip = cm["sha"]
    # 3d. ref update
    st, ref = gh("PATCH", "/git/refs/heads/main", {"sha": tip, "force": True})
    if st not in (200, 201):
        print("REF FAIL", st, ref, flush=True); ok = False; break
    done.append(c["hash"])
    running = newmap
    save_state({"done": done, "tip": tip})
    print("OK %s -> %s  %s" % (c["hash"][:8], tip[:8], c["msg"][:45]), flush=True)

print("FINAL " + tip[:10] + (" ALL_OK" if ok and len(done) == len(commits) else " INCOMPLETE"), flush=True)
if ok and len(done) == len(commits):
    os.remove(STATE)
    sys.exit(0)
sys.exit(0 if ok else 2)
