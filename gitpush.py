#!/usr/bin/env python
# push via git subprocess, token in URL, no tty
import subprocess, os, sys, shlex

token = os.environ.get("GH_TOKEN", "").strip()
if not token:
    sys.exit("NO_TOKEN")
repo_dir = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site"
url = f"https://x-access-token:{token}@github.com/jinjintao148-debug/yinuo-archery.git"

env = dict(os.environ)
env["GIT_TERMINAL_PROMPT"] = "0"
env["HTTP_PROXY"] = ""
env["HTTPS_PROXY"] = ""

def run(args, timeout=300):
    p = subprocess.run(["git"] + args, cwd=repo_dir, env=env,
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr

mode = sys.argv[1] if len(sys.argv) > 1 else "ls"
if mode == "ls":
    rc, out, err = run(["-c", "http.version=HTTP/1.1", "ls-remote", url, "HEAD"])
    print("RC", rc)
    print("OUT", out.strip()[:120])
    print("ERR", err.strip()[:200])
elif mode == "push":
    rc, out, err = run(["-c", "http.version=HTTP/1.1", "push", url, "main:main"], timeout=600)
    print("RC", rc)
    print("OUT", out.strip()[:300])
    print("ERR", err.strip()[:300])
