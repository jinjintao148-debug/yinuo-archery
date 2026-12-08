import os, collections
from PIL import Image
arch = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\assets\images\archery"
mains, dets = collections.Counter(), collections.Counter()
msize, dsize = collections.Counter(), collections.Counter()
for f in os.listdir(arch):
    if not (f.endswith(".jpg") or f.endswith(".png")): continue
    if os.path.sep in f or "/" in f: continue
    p = os.path.join(arch, f)
    try:
        w, h = Image.open(p).size
    except Exception:
        continue
    if "_main" in f:
        mains[(w,h)] += 1; msize[round(w/h,2)] += 1
    elif f.endswith(("_d1.jpg","_d2.jpg","_d3.jpg","_d4.jpg","_d5.jpg","_d6.jpg","_d7.jpg")):
        dets[(w,h)] += 1; dsize[round(w/h,2)] += 1
print("=== 主图尺寸分布(top10) ===")
for k,v in mains.most_common(10): print(k, v)
print("=== 主图宽高比分布 ===")
for k,v in msize.most_common(8): print(k, v)
print("=== 细节图尺寸分布(top10) ===")
for k,v in dets.most_common(10): print(k, v)
print("=== 细节图宽高比分布 ===")
for k,v in dsize.most_common(8): print(k, v)
