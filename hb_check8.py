import json, os
base = r"C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site"
b = sum(1 for _ in open(os.path.join(base, "data/beacon.jsonl"), encoding="utf-8"))
print("beacon", b)
try:
    p = os.path.join(base, "data/subscribers.json")
    subs = json.load(open(p, encoding="utf-8"))
    print("subs", len(subs) if isinstance(subs, list) else subs)
except Exception as e:
    print("subs ERR", e)
lp = os.path.join(base, "data/leads.jsonl")
try:
    l = [json.loads(x) for x in open(lp, encoding="utf-8") if x.strip()]
    print("leads total", len(l))
    if l:
        print("last lead keys sample:", l[-1])
except Exception as e:
    print("leads ERR", e)
try:
    p = os.path.join(base, "data/pending.json")
    pd = json.load(open(p, encoding="utf-8"))
    print("pending", len(pd) if isinstance(pd, list) else pd)
except Exception as e:
    print("pending ERR", e)
