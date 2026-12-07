# -*- coding: utf-8 -*-
"""yinuoarchery 速度巡检 — cron 用
抓关键页 TTFB/总耗时, 追加到 data/speed_log.jsonl, 打印摘要.
判定: TTFB > 4s 视为慢(Railway 冷启动可达, 但连续慢要人工看).
输出确定性(只输出统计, 不带时间戳), 便于 cron monitor 模式对比.
"""
import json, time, urllib.request, datetime, os, statistics

BASE = "https://yinuo-archery-production.up.railway.app"
PAGES = ["/", "/products.html", "/products/blade.html", "/about.html"]
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "speed_log.jsonl")


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0 speed-check"})
    t0 = time.time()
    r = urllib.request.urlopen(req, timeout=60)
    ttfb = time.time() - t0
    body = r.read()
    total = time.time() - t0
    r.close()
    return {"url": path, "status": r.status, "ttfb_s": round(ttfb, 3), "total_s": round(total, 3), "bytes": len(body)}


def main():
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    results = []
    for p in PAGES:
        try:
            results.append(fetch(p))
        except Exception as e:
            results.append({"url": p, "status": "ERR", "error": str(e)[:80], "ttfb_s": -1, "total_s": -1, "bytes": 0})
        time.sleep(1)

    # 追加日志(含时间戳, 落盘文件可以有)
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    with open(LOG, "a", encoding="utf-8") as f:
        for r in results:
            r2 = dict(r)
            r2["checked_at"] = ts
            f.write(json.dumps(r2, ensure_ascii=False) + "\n")

    # 确定性摘要(不带时间戳)
    ttfbs = [r["ttfb_s"] for r in results if r.get("status") == 200]
    totals = [r["total_s"] for r in results if r.get("status") == 200]
    errs = [r for r in results if r.get("status") != 200]
    print("speed-check summary:")
    print("pages ok: %d/%d" % (len(ttfbs), len(PAGES)))
    if ttfbs:
        print("ttfb median: %.2fs max: %.2fs" % (statistics.median(ttfbs), max(ttfbs)))
        print("total median: %.2fs max: %.2fs" % (statistics.median(totals), max(totals)))
    for r in results:
        flag = ""
        if r.get("status") != 200:
            flag = "  <-- ERROR " + r.get("error", "")
        elif r.get("ttfb_s", 0) > 4:
            flag = "  <-- SLOW (TTFB>4s)"
        print("  %-24s ttfb=%-7s total=%-7s %dKB%s" % (r["url"], r.get("ttfb_s"), r.get("total_s"), r.get("bytes", 0) // 1024, flag))
    if errs:
        print("ALERT: %d page(s) unreachable" % len(errs))
    elif ttfbs and max(ttfbs) > 6:
        print("WARN: max TTFB %.1fs (possible Railway sleep or regression)" % max(ttfbs))
    else:
        print("ALL OK")


if __name__ == "__main__":
    main()
