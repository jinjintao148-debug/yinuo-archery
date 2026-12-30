# -*- coding: utf-8 -*-
"""P0-2/P0-3: nav Blog+Podcast on all pages; footer Tradewheel; podcast.html; contact.html placeholder cleanup."""
import io, os, re, glob

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)
TW = "https://www.tradewheel.com/co/linyi-yinuo-bow-products-45068/"

def load(p): return io.open(p, encoding="utf-8").read()
def save(p, s): io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---------- 0. re-verify blog links (absolute /path = BASE-relative) ----------
missing = []
for f in glob.glob("*.html") + glob.glob("products/*.html") + glob.glob("blog/*.html"):
    d = os.path.dirname(f)
    for m in re.findall(r'href="([^"]+\.html)"', load(f)):
        if m.startswith("http") or m.startswith("#") or m.startswith("mailto"): continue
        t = m.lstrip("/") if m.startswith("/") else os.path.normpath(os.path.join(d, m)).replace("\\", "/")
        if not os.path.exists(t): missing.append((f, m))
print("REAL MISSING blog/page links:", len(missing))
for x in missing[:10]: print("  ", x)

# ---------- 1. nav + footer injection ----------
pages = [p for p in glob.glob("*.html") + glob.glob("products/*.html") + glob.glob("blog/*.html")
         if not p.startswith("_")]
nav_done = foot_done = skip = 0
for p in pages:
    s = load(p)
    orig = s
    depth = p.count(os.sep)
    pre = "../" * depth
    # nav: insert Blog + Podcast before the Contact link inside <nav ... id="mainNav">
    m = re.search(r'(<a href="((?:\.\./)*)contact\.html"[^>]*>Contact</a>)', s)
    if m and 'id="mainNav"' in s and "blog/index.html\">Blog</a>" not in s:
        pre2 = m.group(2)  # actual prefix found in this page
        ins = ('<a href="%sblog/index.html">Blog</a>\n      '
               '<a href="%spodcast.html">Podcast</a>\n      ' % (pre2, pre2))
        s = s[:m.start()] + ins + s[m.start():]
        nav_done += 1
    # footer: add Blog / Podcast / Tradewheel after "Get a Quote" li
    fm = re.search(r'(<li><a href="[^"]*contact\.html">Get a Quote</a></li>)', s)
    if fm and "Tradewheel" not in s:
        add = (fm.group(1) +
               '\n          <li><a href="%sblog/index.html">Blog</a></li>'
               '\n          <li><a href="%spodcast.html">Podcast</a></li>'
               '\n          <li><a href="%s" target="_blank" rel="noopener">Tradewheel Store</a></li>' % (pre, pre, TW))
        s = s.replace(fm.group(1), add, 1)
        foot_done += 1
    if s != orig: save(p, s)
    else: skip += 1
print("nav injected: %d, footer injected: %d, untouched: %d" % (nav_done, foot_done, skip))

# ---------- 2. region.html template nav (absolute paths) ----------
p = "templates/region.html"; s = load(p)
m = re.search(r'(<a href="/contact\.html">Contact</a>)', s)
assert m, "region nav contact not found"
if "blog/index.html" not in s:
    s = s.replace(m.group(1),
        '<a href="/blog/index.html">Blog</a>\n      <a href="/podcast.html">Podcast</a>\n      ' + m.group(1), 1)
    save(p, s); print("region.html: nav injected")
# footer in region template: add Tradewheel if it has Get a Quote li
if "Tradewheel" not in s:
    s2 = re.sub(r'(<li><a href="/contact\.html">Get a Quote</a></li>)',
        r'\1\n          <li><a href="/blog/index.html">Blog</a></li>\n          <li><a href="/podcast.html">Podcast</a></li>\n          <li><a href="' + TW + r'" target="_blank" rel="noopener">Tradewheel Store</a></li>', s, count=1)
    if s2 != s: save(p, s2); print("region.html: footer injected")

# ---------- 3. podcast.html (built from contact.html skeleton) ----------
c = load("contact.html")
head = re.search(r"<head>.*?</head>", c, re.S).group(0)
head = head.replace("<title>Yinuo Archery</title>", "<title>Podcast — Yinuo Archery</title>")
head = re.sub(r'(<meta name="description" content=")[^"]*(")',
              r'\g<1>Yinuo Archery podcast — short episodes on archery manufacturing, OEM sourcing and product knowledge for retailers and importers. Episodes in production; subscribe to be notified.\g<2>', head)
head = re.sub(r'(<link rel="canonical" href=")[^"]*(")', r'\g<1>/podcast.html\g<2>', head)
head = re.sub(r'(<meta property="og:url" content=")[^"]*(")', r'\g<1>/podcast.html\g<2>', head)
head = re.sub(r'(<meta property="og:title" content=")[^"]*(")', r'\g<1>Podcast — Yinuo Archery\g<2>', head)
header = re.search(r"<header.*?</header>", c, re.S).group(0)
footer = re.search(r"<footer.*?</footer>", c, re.S).group(0)
# deactivate Contact in header nav for podcast page
header = header.replace('<a href="contact.html" class="active">Contact</a>', '<a href="contact.html">Contact</a>')

main = """<main>
  <section class="page-hero">
    <div class="container">
      <h1>Yinuo Archery Podcast</h1>
      <p class="section-sub">Short, practical episodes for archery retailers, importers and club buyers — straight from the factory floor in Linyi, China.</p>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:820px">
      <div class="card" style="padding:28px">
        <h2 style="margin-top:0">What we cover</h2>
        <ul style="line-height:1.9">
          <li><strong>Sourcing from China</strong> — how to vet a factory, what to ask, what to watch out for.</li>
          <li><strong>OEM &amp; private label</strong> — MOQs, artwork review, packaging, realistic timelines.</li>
          <li><strong>Product knowledge</strong> — bow types, arrow spine, materials, QC checks buyers should demand.</li>
          <li><strong>Market notes</strong> — freight, tariffs and what's moving in US / EU / UK archery retail.</li>
        </ul>
      </div>

      <div class="card" style="padding:28px;margin-top:24px">
        <h2 style="margin-top:0">Status: first season in production</h2>
        <p>We are recording the first episodes now. Subscribe below and we will email you the moment the first episode is out — no spam, one email per episode.</p>
        <form id="edmForm" novalidate style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
          <input type="email" name="email" placeholder="Business email" aria-label="Business email" required
                 style="flex:1;min-width:240px;padding:12px;border:1px solid var(--border,#ccc);border-radius:8px">
          <button type="submit" class="btn btn-primary">Notify me</button>
        </form>
        <span class="edm-msg" style="display:block;margin-top:8px"></span>
      </div>

      <div class="card" style="padding:28px;margin-top:24px">
        <h2 style="margin-top:0">Prefer reading?</h2>
        <p>The full written library is in our <a href="blog/index.html">Blog</a> — 30+ guides on sourcing, OEM and product selection. Or browse the <a href="products.html">full catalog</a> and <a href="contact.html">request a quote</a>.</p>
      </div>
    </div>
  </section>
</main>"""

html = head + "\n<body>\n" + header + "\n" + main + "\n" + footer + \
       '\n<script src="/assets/js/main.js"></script>\n<script src="/assets/js/chatbot.js" defer></script>\n</body>\n</html>\n'
# contact.html loads main.js how? check — if via relative assets/js/main.js, keep same pattern
html = html.replace('<script src="/assets/js/main.js"></script>', '<script src="assets/js/main.js"></script>')
save("podcast.html", html)
print("podcast.html created (%d bytes)" % len(html))

# ---------- 4. contact.html cleanup ----------
p = "contact.html"; s = load(p)
# 4a. remove video placeholder section (video line frozen; "coming soon" is an unfulfilled promise)
vs = re.search(r'\s*<section class="section video-section">.*?</section>', s, re.S)
assert vs, "video section not found"
s = s.replace(vs.group(0), "")
# 4b. real contact info
s = s.replace("<strong>Email / WhatsApp</strong><br>(add your export contact here)",
              "<strong>Email</strong><br><a href=\"mailto:jinjintao148@gmail.com\">jinjintao148@gmail.com</a><br><br>"
              "<strong>WhatsApp</strong><br><a href=\"https://wa.me/8617658707328\" target=\"_blank\" rel=\"noopener\">+86 176 5870 7328</a>")
assert "(add your export contact here)" not in s
save(p, s); print("contact.html: video placeholder removed, real contacts added")
print("ALL DONE")