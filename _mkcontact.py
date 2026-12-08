import os
from PIL import Image, ImageDraw

dbg = r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\assets\images\archery\_dbg"
files = ["full_p28.jpg","full_p29.jpg","hi_p28.jpg","hi_p29.jpg","hr_p28.jpg",
         "re_p28.jpg","re_p29.jpg","src_p28.jpg","src_p29.jpg","qa_s630_p28.jpg",
         "qa_s630_p29.jpg","v_p28.jpg","v_p29.jpg","top3_p28.jpg","top3_p29.jpg",
         "pg_p28_29.jpg","pg_p29_29.jpg"]

# 去重(内容相同只留一个)
import hashlib
def h(p): return hashlib.md5(open(p,"rb").read()).hexdigest()[:10]
seen={}
uniq=[]
for f in files:
    p=os.path.join(dbg,f)
    if not os.path.exists(p): continue
    if h(p) not in seen:
        seen[h(p)]=f
        uniq.append(f)
print("去重后候选:", uniq)

# 拼版: 每格 240x240, 横向排列
cell=240
n=len(uniq)
cols=5
rows=(n+cols-1)//cols
pad=6
label=22
W=cols*cell+(cols+1)*pad
H=rows*(cell+label)+(rows+1)*pad
canvas=Image.new("RGB",(W,H),(255,255,255))
d=ImageDraw.Draw(canvas)
for i,f in enumerate(uniq):
    r,c=divmod(i,cols)
    x=pad+c*(cell+pad); y=pad+r*(cell+label+pad)
    im=Image.open(os.path.join(dbg,f)).convert("RGB")
    im.thumbnail((cell,cell))
    canvas.paste(im,(x+(cell-im.width)//2, y+label+(cell-im.height)//2))
    d.text((x+2,y+2), f, fill=(180,0,0))
out=r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\_contact_p2829.jpg"
canvas.save(out,quality=88)
print("拼版已存:", out, "尺寸", canvas.size)
