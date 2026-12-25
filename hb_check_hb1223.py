import urllib.request, time

urls = [
    ("L", "http://127.0.0.1:8000/"),
    ("L", "http://127.0.0.1:8000/admin"),
    ("L", "http://127.0.0.1:8000/blog/"),
    ("L", "http://127.0.0.1:8000/contact.html"),
    ("L", "http://127.0.0.1:8000/sitemap.xml"),
    ("O", "https://yinuo-archery-production.up.railway.app/"),
    ("O", "https://yinuo-archery-production.up.railway.app/blog/"),
    ("O", "https://yinuo-archery-production.up.railway.app/sitemap.xml"),
]

for tag, u in urls:
    t0 = time.time()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 heartbeat"})
        with urllib.request.urlopen(req, timeout=25) as r:
            print(f"{tag} {u} -> {r.status} {round(time.time()-t0,2)}s")
    except Exception as e:
        print(f"{tag} {u} -> ERR {type(e).__name__}: {e}")
