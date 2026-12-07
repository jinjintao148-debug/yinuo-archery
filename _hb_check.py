import json, os, re
data = json.load(open('data/site_health_report.json', encoding='utf-8'))
bi = data.get('broken_images', [])
real = [e for e in bi if not re.match(r'^(chk|fix|qa|src|test|pg|hi_|hr_|tile)', os.path.basename(e['src'].split('?')[0]))]
dbg = len(bi) - len(real)
print('total broken_images:', len(bi), '| debug-screenshot-like:', dbg, '| real-like:', len(real))
for e in real[:15]:
    print('REAL:', e['page'], e['src'])
