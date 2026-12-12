import csv, io

DATE = '2026-12-10'
OUT = r'C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\seo\keywords-archery-202612-expanded.csv'

# 第一批43词 (从已有CSV读取)
with open(r'C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\seo\keywords-archery-202612.csv', encoding='utf-8-sig') as f:
    first = list(csv.reader(f))[1:]
first = [r for r in first if r and r[0].strip()]
existing = set(r[0].strip().lower() for r in first)
print(f'第一批: {len(first)} 词, 去重 {len(existing)}')

# 第二批新增57词: 配件/复合弓/猎弓/儿童弓/趋势长尾
# 格式: 关键词, 搜索意图, 搜索量, 难度, 长尾词, 来源, 日期
new_rows = [
# ---- 配件 (17词) ----
('bow sight for compound bow','交易型','中','低','yes','google serp 2026-12-10',DATE),
('archery stabilizer set','交易型','中','低','yes','google serp 2026-12-10',DATE),
('bow stringer tool','交易型','低','低','yes','google serp 2026-12-10',DATE),
('arrow rest for compound bow','交易型','中','低','yes','google serp 2026-12-10',DATE),
('bow case for compound bow','交易型','中','低','yes','google serp 2026-12-10',DATE),
('arrow rest for compound bow','交易型','中','低','yes','google serp 2026-12-10',DATE),
('bow press for draw length change','交易型','低','低','yes','google serp 2026-12-10',DATE),
('release aid for compound bow','交易型','中','低','yes','google serp 2026-12-10',DATE),
('bow stand and archery accessories','交易型','低','低','yes','google serp 2026-12-10',DATE),
('compound bow accessories kit','交易型','中','低','yes','google serp 2026-12-10',DATE),
('archery finger tab and protection','交易型','低','低','yes','google serp 2026-12-10',DATE),
('bow arrow fletching tools','交易型','低','低','yes','google serp 2026-12-10',DATE),
('wholesale bow parts and strings','交易型','低','低','no','google serp 2026-12-10',DATE),
('OEM bow accessories private label','交易型','低','低','no','google serp 2026-12-10',DATE),
('archery accessories wholesale supplier','交易型','中','低','no','google serp 2026-12-10',DATE),
('custom compound bow accessories manufacturer','交易型','低','中','no','google serp 2026-12-10',DATE),
('bow maintenance tools for archers','信息型','低','低','yes','google serp 2026-12-10',DATE),
# ---- 复合弓 (12词) ----
('compound bow wholesale','交易型','中','中','no','google serp 2026-12-10',DATE),
('compound bow manufacturer China','交易型','中','低','no','google serp 2026-12-10',DATE),
('compound bow factory','交易型','中','低','no','google serp 2026-12-10',DATE),
('custom compound bow OEM','交易型','低','中','no','google serp 2026-12-10',DATE),
('ready to hunt compound bow package','交易型','中','低','no','google serp 2026-12-10',DATE),
('best compound bow for beginners 2026','信息型','中','中','no','google serp 2026-12-10',DATE),
('compound bow draw weight guide','信息型','低','低','yes','google serp 2026-12-10',DATE),
('compound bow draw length calculator','信息型','中','低','yes','google serp 2026-12-10',DATE),
('how to buy compound bow online','信息型','低','低','yes','google serp 2026-12-10',DATE),
('compound bow vs recurve for hunting','信息型','低','低','yes','google serp 2026-12-10',DATE),
('compound bow RTH package wholesale','交易型','低','低','no','google serp 2026-12-10',DATE),
('compound bow let-off explained','信息型','低','低','yes','google serp 2026-12-10',DATE),
# ---- 猎弓 (14词) ----
('best compound bow for hunting 2026','信息型','高','高','no','google serp 2026-12-10',DATE),
('compound bow for deer hunting','商业型','中','中','no','google serp 2026-12-10',DATE),
('bow hunting season 2026','信息型','中','中','no','google serp 2026-12-10',DATE),
('hunting bow accessories kit','交易型','中','低','no','google serp 2026-12-10',DATE),
('bow hunting gear checklist','信息型','低','低','yes','google serp 2026-12-10',DATE),
('best broadhead for bow hunting','交易型','中','中','no','google serp 2026-12-10',DATE),
('hunting compound bow with stabilizer','商业型','低','低','yes','google serp 2026-12-10',DATE),
('best arrow for bow hunting deer','交易型','中','中','no','google serp 2026-12-10',DATE),
('bow hunting tips for beginners','信息型','低','低','yes','google serp 2026-12-10',DATE),
('compound bow hunting accessories wholesale','交易型','低','低','no','google serp 2026-12-10',DATE),
('best hunting bow for large game','信息型','中','中','no','google serp 2026-12-10',DATE),
('bow hunting clothing and gear','交易型','中','中','no','google serp 2026-12-10',DATE),
('compound bow for elk hunting','商业型','低','低','yes','google serp 2026-12-10',DATE),
('bow hunting season calendar 2026','信息型','低','低','yes','google serp 2026-12-10',DATE),
# ---- 儿童弓 (8词) ----
('youth archery bow for kids','交易型','中','低','no','google serp 2026-12-10',DATE),
('kids archery set for beginners','交易型','中','低','no','google serp 2026-12-10',DATE),
('best compound bow for kids','信息型','低','低','yes','google serp 2026-12-10',DATE),
('youth recurve bow set','交易型','低','低','yes','google serp 2026-12-10',DATE),
('archery set for ages 8 to 12','交易型','低','低','yes','google serp 2026-12-10',DATE),
('beginner archery set for adults','交易型','中','低','no','google serp 2026-12-10',DATE),
('archery for kids safety guide','信息型','低','低','yes','google serp 2026-12-10',DATE),
('youth bow and arrow set wholesale','交易型','低','低','no','google serp 2026-12-10',DATE),
# ---- 趋势长尾 (6词) ----
('women compound bow 2026','商业型','低','低','yes','google serp 2026-12-10',DATE),
('3D archery bow for tournament','商业型','低','低','yes','google serp 2026-12-10',DATE),
('traditional bow hunting 2026 trend','信息型','低','低','yes','google serp 2026-12-10',DATE),
('archery for women beginners','商业型','低','低','yes','google serp 2026-12-10',DATE),
('best 3D archery target bow','信息型','低','低','yes','google serp 2026-12-10',DATE),
('compound bow for target practice 2026','商业型','低','低','yes','google serp 2026-12-10',DATE),
]

# 去重
deduped_new = []
for r in new_rows:
    kw = r[0].strip().lower()
    if kw not in existing:
        deduped_new.append(r)
        existing.add(kw)
print(f'第二批新增(去重后): {len(deduped_new)} 词')

# 合并: 表头 + 第一批43 + 新增57 = 100
header = ['关键词','搜索意图','搜索量','难度','长尾词','来源','日期']
all_rows = first + deduped_new
print(f'合并后总词数: {len(all_rows)}')

with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(all_rows)
print('已写入:', OUT)

# 统计
from collections import Counter
intents = Counter(r[1] for r in all_rows)
print('意图分布:', dict(intents))
tail = sum(1 for r in all_rows if r[4] == 'yes')
print(f'长尾词: {tail}, 非长尾: {len(all_rows)-tail}')
