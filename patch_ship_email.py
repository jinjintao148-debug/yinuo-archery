# -*- coding: utf-8 -*-
"""1) ship keyword fix (file-based); 2) dead email sales@yinuoarchery.com -> real gmail in live data files."""
import io, glob

# ---- 1. ship keyword ----
P = "assets/js/chatbot.js"
s = io.open(P, encoding="utf-8").read()
old = "\\bshipping|freight|logistics|sea|rail|air|incoterms|fob|ddp|dap|cfr|customs|duty|duties|"
new = "\\bship\\b|\\bshipping|\\bshipment|freight|logistics|sea|rail|air|incoterms|fob|ddp|dap|cfr|customs|duty|duties|"
c = s.count(old)
print("ship-fragment count:", c)
if c == 1:
    s = s.replace(old, new, 1)
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ship keyword added")
else:
    # debug: show what's around 'shipping|freight'
    i = s.find("shipping|freight")
    print("context:", repr(s[i-30:i+80]) if i >= 0 else "NOT FOUND AT ALL")

# ---- 2. dead email replacement ----
DEAD = "sales@yinuoarchery.com"
LIVE = "jinjintao148@gmail.com"
targets = ["assets/kb.json", "assets/regions.json",
           "ru/assets/kb.json", "ru/assets/config.json", "ru/index.html"]
for t in targets:
    try:
        s2 = io.open(t, encoding="utf-8").read()
    except FileNotFoundError:
        print("skip (missing):", t)
        continue
    n = s2.count(DEAD)
    if n:
        io.open(t, "w", encoding="utf-8", newline="\n").write(s2.replace(DEAD, LIVE))
    print("%s: %d replaced" % (t, n))