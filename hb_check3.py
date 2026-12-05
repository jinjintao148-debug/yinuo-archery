import os, re, glob

base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)

htmls = [p for p in glob.glob("**/*.html", recursive=True)
         if "dist" not in p and ".git" not in p and os.path.isdir(os.path.dirname(p) or ".")]

# 只看 products/ 子目录（深页，相对路径问题所在）
prod = [p for p in htmls if os.path.dirname(p) == "products" or (os.path.dirname(p) == "ru/products")]
root_pages = [p for p in htmls if os.path.dirname(p) in (".", "ru")]

def has(ref, p):
    txt = open(p, encoding="utf-8", errors="ignore").read()
    return f'"{ref}"' in txt or f"'{ref}'" in txt

wrong_prod = [p for p in prod if has("assets/js/analytics.js", p)]
right_prod = [p for p in prod if has("../assets/js/analytics.js", p)]
wrong_root = [p for p in root_pages if has("../assets/js/analytics.js", p)]
right_root = [p for p in root_pages if has("assets/js/analytics.js", p)]

print(f"products/ 页面总数: {len(prod)}")
print(f"  错误引用 assets/js/analytics.js (会404): {len(wrong_prod)}")
print(f"  正确引用 ../assets/js/analytics.js: {len(right_prod)}")
print(f"根/ru 页面总数: {len(root_pages)}")
print(f"  正确引用 assets/js/analytics.js: {len(right_root)}")
print(f"  错误引用(../): {len(wrong_root)}")
if wrong_prod[:5]:
    print("错误样例:", wrong_prod[:5])

# 统计 ?v= 版本号是否唯一（缓存机制健康度）
import collections
versions = collections.Counter()
for p in htmls:
    txt = open(p, encoding="utf-8", errors="ignore").read()
    for v in re.findall(r"\?v=(\d+)", txt):
        versions[v] += 1
print("\n?v= 版本号分布:", dict(versions))
