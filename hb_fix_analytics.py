import os, re

base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
files = []
for root, dirs, fs in os.walk(base):
    dirs[:] = [d for d in dirs if d not in (".git", "dist", "data", "docs")]
    for f in fs:
        if f.endswith(".html"):
            files.append(os.path.join(root, f))

fixed = 0
for p in files:
    txt = open(p, encoding="utf-8", errors="ignore").read()
    if 'src="assets/js/analytics.js"' in txt:
        txt2 = txt.replace('src="assets/js/analytics.js"', 'src="../assets/js/analytics.js"')
        if txt2 != txt:
            # 只替换 products/ 子目录下的页面（根级页面保持原样）
            rel = os.path.relpath(p, base)
            if rel.startswith("products/") or rel.startswith("ru/products/"):
                open(p, "w", encoding="utf-8").write(txt2)
                fixed += 1
                print("fixed:", rel)
print("共修复", fixed, "个文件")
