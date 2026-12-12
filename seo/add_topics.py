import csv

DATE = '2026-12-10'
TOPICS = r'C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\seo\topics-top10-202612.csv'

with open(TOPICS, encoding='utf-8-sig') as f:
    rows = list(csv.reader(f))
header = rows[0]
data = rows[1:]
print(f'当前选题: {len(data)} 条')

# 新增3个选题
new_topics = [
    ('How to Choose a Ready-to-Hunt Compound Bow Package: 2026 Buying Guide','信息型/产品型','ready to hunt compound bow package; best compound bow for beginners 2026','高','待写','2026-12-20','入门套装RTH是2026入门主流,高搜索量+2026年份词,覆盖5个SERP高频词'),
    ('Compound Bow Accessories OEM: Custom Sights, Stabilizers & More for Archery Brands','B2B/产品型','compound bow accessories OEM; archery accessories wholesale supplier; custom compound bow accessories manufacturer','高','待写','2026-12-25','配件OEM竞争极低,差异化B2B内容,竞品SERP少覆盖'),
    ('Women in Archery: 2026 Guide to Compound Bows & Gear for Female Archers','信息型/商业型','women compound bow 2026; archery for women beginners; compound bow for women','中','待写','2027-01-10','2026女性射箭趋势上升,竞争低,差异化人群内容'),
]

existing_titles = set(r[0].strip().lower() for r in data)
added = 0
for t in new_topics:
    if t[0].strip().lower() not in existing_titles:
        data.append(list(t))
        added += 1
        existing_titles.add(t[0].strip().lower())

print(f'新增: {added} 条, 总计: {len(data)} 条')

with open(TOPICS, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(data)
print('已写入:', TOPICS)
