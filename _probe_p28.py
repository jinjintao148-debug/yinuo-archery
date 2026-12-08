from PIL import Image
import os
dbg=r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\assets\images\archery\_dbg"
for f in ["full_p28.jpg","qa_s630_p28.jpg","v_p28.jpg"]:
    p=os.path.join(dbg,f)
    im=Image.open(p)
    print(f, im.size, f"{os.path.getsize(p)//1024}KB", im.mode)

# 把 full_p28 单独放大看清楚蓝色标注位置(供裁切决策)
im=Image.open(os.path.join(dbg,"full_p28.jpg")).convert("RGB")
im.save(r"C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\_full_p28_view.jpg",quality=90)
print("saved view", im.size)
