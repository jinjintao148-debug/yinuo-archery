#!/usr/bin/env python3
"""多地区站上线前体检：产品 ID 对齐 + 假联系方式扫描。
用法: python scripts/verify_regions.py [BASE_DIR]
退出码 0=全绿, 1=有问题(打印明细)。
"""
import json, os, re, sys

BASE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                       else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
kb = json.load(open(os.path.join(BASE, "assets", "kb.json"), encoding="utf-8"))
regions = json.load(open(os.path.join(BASE, "assets", "regions.json"), encoding="utf-8"))
ids = {p["id"]: p["slug"] for p in kb.get("products", [])}
problems = []

# 1) 产品 ID 交叉核对
for code, r in regions.items():
    for pid in r.get("product_ids", []):
        if pid not in ids:
            problems.append(f"[{code}] 产品 {pid} 不在 kb.json")
    if len(set(r.get("product_ids", []))) != len(r.get("product_ids", [])):
        problems.append(f"[{code}] product_ids 有重复")
    # 2) 地区差异化检查：product 组合应与全站不同（完全相同=没做差异化）
    if sorted(r.get("product_ids", [])) == sorted(ids.keys()):
        problems.append(f"[{code}] 与全站 SKU 完全相同，未做地区裁剪")

# 3) 假联系方式扫描（红线）
raw = json.dumps(regions, ensure_ascii=False)
for m in re.finditer(r"0{3,}\s?0{3,}|000-000|\+1 \(800\) 000|0000 0000", raw):
    problems.append(f"疑似占位假号码: {m.group(0)!r}")
# 邮箱必须等于 kb.json 公司真实邮箱（防止编造 us-sales@ 之类）
real_email = (kb.get("company") or {}).get("email", "").lower()
for m in re.finditer(r"[\w.-]+@[\w-]+\.[\w.]+", raw):
    if real_email and m.group(0).lower() != real_email:
        problems.append(f"非公司真实邮箱: {m.group(0)}")

# 4) 基础字段齐全
for code, r in regions.items():
    for field in ["currency", "payment", "logistics", "trust", "compliance",
                  "product_ids", "market_title", "hero_title", "promo"]:
        if field not in r:
            problems.append(f"[{code}] 缺字段 {field}")
    if not (r.get("compliance") or {}).get("gdpr", False):
        pass  # 非 GDPR 地区正常
    if r.get("lang") == "de" and "imprint" not in (r.get("compliance") or {}):
        problems.append(f"[{code}] 德文页缺 Impressum")

if problems:
    print("体检未通过 ❌")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print(f"体检通过 ✅  {len(regions)} 个地区 x {len(ids)} 个 SKU，产品组合已差异化，无假联系方式")
