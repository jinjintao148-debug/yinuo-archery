import json, os, re

base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)

# 1. 本地 products/ 页面引用 analytics.js 的路径分布
refs = {}
for root, dirs, files in os.walk(base):
    if "dist" in root or ".git" in root:
        continue
    for f in files:
        if f.endswith(".html"):
            p = os.path.join(root, f)
            txt = open(p, encoding="utf-8", errors="ignore").read()
            for m in re.findall(r'["\']([^"\']*analytics\.js[^"\']*)["\']', txt):
                refs.setdefault(m, []).append(os.path.relpath(p, base))

for k, v in refs.items():
    print(f"引用 {k!r}: {len(v)} 个文件")
    for sample in v[:3]:
        print("   例:", sample)
    print("   ...")

# 2. server.py 是否有 analytics.js 兜底路由
srv = open("server.py", encoding="utf-8", errors="ignore").read()
print("\nserver.py 含 'analytics' 次数:", srv.count("analytics"))
for line in srv.splitlines():
    if "analytics" in line.lower():
        print("   ", line.strip())

# 3. 本地 hero_model.jpg 是否存在
print("\nhero_model.jpg 本地存在:", os.path.exists(os.path.join(base, "assets", "images", "archery", "hero_model.jpg")))

# 4. git 状态
import subprocess
r = subprocess.run(["git", "status", "--short"], capture_output=True, text=True)
print("\n=== git status ===")
print(r.stdout[:2000] if r.stdout else "(clean)")
r2 = subprocess.run(["git", "log", "-5", "--oneline"], capture_output=True, text=True)
print("=== git log ===")
print(r2.stdout)
