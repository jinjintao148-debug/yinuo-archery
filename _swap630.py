import os, shutil, hashlib
from PIL import Image

arch = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\assets\images\archery"
dbg  = os.path.join(arch, "_dbg")
bak  = os.path.join(arch, "_backup_630main_20261208")
os.makedirs(bak, exist_ok=True)

def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()[:12]

# 1) 备份原 main
for f in ["p28_main.jpg","p29_main.jpg"]:
    src=os.path.join(arch,f); dst=os.path.join(bak,f)
    if os.path.exists(src) and not os.path.exists(dst):
        shutil.copy2(src,dst)
        print("备份", f, os.path.getsize(src)//1024, "KB ->", os.path.basename(bak))
    elif os.path.exists(dst):
        print("备份已存在", f)

# 2) full_p28(360x1121 完整弓) 放大到 480 宽(LANCZOS) 满足 retina, 白底
full = os.path.join(dbg,"full_p28.jpg")
im = Image.open(full).convert("RGB")
w,h = im.size
nw = 480; nh = round(h*nw/w)
im2 = im.resize((nw,nh), Image.LANCZOS)
im2.save(os.path.join(bak,"full_p28_scaled.jpg"), quality=92)
print("完整弓放大", im.size, "->", im2.size, f"{os.path.getsize(os.path.join(bak,'full_p28_scaled.jpg'))//1024}KB")

# 3) 两款 main 都换成完整弓(两款 h1 同为 S630 TEENAGE, 实为同一弓)
for f in ["p28_main.jpg","p29_main.jpg"]:
    shutil.copy2(os.path.join(bak,"full_p28_scaled.jpg"), os.path.join(arch,f))
    print("替换", f, "md5", md5(os.path.join(arch,f)))

print("DONE")
