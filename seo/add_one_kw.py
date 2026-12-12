import csv

DATE = '2026-12-10'
OUT = r'C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\seo\keywords-archery-202612-expanded.csv'

with open(OUT, encoding='utf-8-sig') as f:
    rows = list(csv.reader(f))
header = rows[0]
data = rows[1:]
print(f'当前: {len(data)} 词')
existing = set(r[0].strip().lower() for r in data)

extra = ('archery bow and arrow set for target shooting','交易型','低','低','yes','google serp 2026-12-10',DATE)
if extra[0].strip().lower() not in existing:
    data.append(list(extra))
    print(f'补1词后: {len(data)} 词')
else:
    print('已存在,跳过')

with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(data)
print('已写入:', OUT, f'共{len(data)}词')
