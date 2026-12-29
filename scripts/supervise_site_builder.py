# -*- coding: utf-8 -*-
# 监督 site-builder(建站专家) 会话健康。monitor 门控模式只输出确定性令牌:
# HEALTHY / STALL_15_45 / STALL_45PLUS / SESSION_ENDED / DEADLINE_REACHED
# --detail 输出完整诊断 JSON 与网关状态, 供被唤醒的 agent 使用。
import sqlite3, sys, time, json, datetime, urllib.request

sys.stdout.reconfigure(encoding='utf-8')
DB = r'file:C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\profiles\site-builder\state.db?mode=ro'
DEADLINE = datetime.datetime(2026, 12, 30, 9, 30).timestamp()  # 监督截止: 明早9:30(本地时区)

def gateway_ok():
    try:
        with urllib.request.urlopen('http://127.0.0.1:18080/v1/models', timeout=5) as r:
            return r.status == 200
    except Exception:
        return False

def main():
    now = time.time()
    if now >= DEADLINE:
        print('DEADLINE_REACHED')
        return
    con = sqlite3.connect(DB, uri=True)
    cur = con.cursor()
    cols = 'id, title, last_activity_at, last_activity_description, message_count, ended_at, end_reason'
    row = cur.execute(
        "select " + cols + " from sessions where profile_name='site-builder' "
        "and archived=0 and hidden=0 and ended_at is null "
        "order by last_activity_at desc limit 1").fetchone()
    if row is None:
        row2 = cur.execute(
            "select " + cols + " from sessions where profile_name='site-builder' "
            "and archived=0 and hidden=0 order by last_activity_at desc limit 1").fetchone()
        con.close()
        if row2 and row2[5] and now - row2[5] < 1800:
            print('SESSION_ENDED')
        else:
            print('NO_ACTIVE_SESSION')
        return
    sid, title, la, ladesc, mc, _, _ = row
    stale = now - (la or 0)
    con.close()
    if '--detail' in sys.argv:
        print(json.dumps({
            'session_id': sid, 'title': title, 'message_count': mc,
            'stale_minutes': round(stale / 60, 1),
            'last_activity': datetime.datetime.fromtimestamp(la).strftime('%m-%d %H:%M:%S') if la else None,
            'last_activity_description': (ladesc or '')[:300],
            'gateway_18080_ok': gateway_ok(),
            'now': datetime.datetime.fromtimestamp(now).strftime('%m-%d %H:%M:%S'),
        }, ensure_ascii=False, indent=1))
        return
    if stale <= 900:
        print('HEALTHY')
    elif stale <= 2700:
        print('STALL_15_45')
    else:
        print('STALL_45PLUS')

main()
