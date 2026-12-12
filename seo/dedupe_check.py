import csv
rows = list(csv.reader(open('keywords-archery-202612.csv', encoding='utf-8-sig')))
data = [r for r in rows[1:] if r and r[0].strip()]
print('总行(不含表头):', len(data))
kw = set(r[0].strip().lower() for r in data)
print('去重关键词数:', len(kw))
