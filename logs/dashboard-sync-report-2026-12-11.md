# 大屏与线上独立站数据不同步 — 诊断报告 (2026-12-11)

> 诊断方式: 通读大屏代码 + curl 实测本地大屏/线上 API + 时间戳对比。只读诊断, 未改大屏代码。

## 1. 数据链路图 (文字)

```
线上访客 ──► Railway 独立站 (yinuo-archery-production.up.railway.app)
                 │  server.py 写持久卷 yinuo-archery-volume 的 /data/
                 │    ├─ /data/leads.jsonl      (询盘线索, 实测 452 条)
                 │    ├─ /data/beacon.jsonl     (访问埋点)
                 │    └─ /data/subscribers.jsonl
                 └──✂── 断点在这里 ────────────────────────────✂──
本地大屏 (127.0.0.1:8011)
   dashboard.py: DATA = workspace/foreign-site/data  ← 只读本地这份
     本地 data/leads.jsonl   仅 45 条 (12-07 前旧数据+少量测试)
     本地 data/beacon.jsonl  仅 3.4KB (最后一条 2026-12-11T10:10, 且是我自己测试触发的)
```

## 2. 断点位置 (具体证据)

| 证据 | 数值 | 说明 |
|------|------|------|
| 线上 /api/leads (登录态 cookie) | **452 条**, 最早 2026-12-07T03:33, 最新 2026-12-11T10:10 | 真实流量 |
| 本地 data/leads.jsonl | **45 条** | 12-07 之前的旧副本 + 12-10/12-11 的测试数据 (auth-test / hb-test / test_e2e_1211) |
| 本地 data/beacon.jsonl | 3447 字节, 最后 ts 2026-12-11T10:10:21 | 唯一一条"新"数据是今天自己访问触发的 (本地 8000 测试或误写), 非线上流量 |
| 同步机制 | **不存在** | scripts/ 无 sync/pull 脚本; HEARTBEAT.md 无同步项; 无任何 cron 从线上拉数据 |

**根因**: 线上独立站部署在 Railway 后, beacon/leads 全写进 Railway 持久卷 `/data`; 大屏 `dashboard.py` 第 20-24 行硬编码读本地 `workspace/foreign-site/data/`。本地 data/ 是 12-06 之前本地跑站时留下的**历史残留**, 此后再无写入/同步 → 大屏显示的永远是 12-07 之前的旧数据。

## 3. 大屏是否显示最新活动 — 明确结论

**否。** 大屏的流量/线索/高意向客户全部来自本地残留数据 (≤45 条线索, 12-07 前), 与线上真实 452 条脱节近一周。大屏进程本身正常 (8011 返回 200), 问题 100% 在数据源。

## 4. 修复方案

### 方案 A (推荐): 大屏直读线上 API, 本地只留缓存
- 做法: 改 dashboard.py, beacon/leads 改从 `https://yinuo-archery-production.up.railway.app/api/leads` 等接口拉 (登录用环境变量 YINUO_ADMIN_PASSWORD, 即现有 YINUO_di8aLggXBn9ELnVT), 拉不到时降级读本地缓存文件。
- 为什么推荐: 数据源唯一, 不再有两份数据的漂移; 改动集中在 dashboard.py 一个文件; 大屏本来就是本机 8011 服务, 网络可达线上。
- 实施步骤:
  1. 确认线上 server.py 已有 /api/leads (已确认, 登录态可用) 和 beacon 读取接口; 没有则给 server.py 加只读 /api/beacon (管理态)
  2. dashboard.py: 启动时 login 拿 cookie → 拉 leads/beacon → 写入本地 data/ 作缓存 → 原聚合逻辑不动
  3. 加 60s 轮询或每次刷新页面时增量拉取
  4. 本地 8011 重启验证: 线索数应显示 452+
- 风险: 线上宕机时大屏显示缓存旧数据 (可接受, 显示"数据截至 XX"时间戳即可)

### 方案 B: 定时同步脚本 (拉文件)
- 做法: cron 每 N 分钟从线上 /data 同步 jsonl 到本地 data/。
- 问题: Railway 持久卷**没有文件下载 API**, 只能走 HTTP 接口 → 等于方案 A 换了个壳。不推荐。

### 方案 C: 大屏整体部署到 Railway 同一服务
- 做法: dashboard.py 合进 server.py 或同实例, 直接读本地 /data。
- 为什么次选: 最彻底 (单进程单数据源), 但大屏是 24h 值守机本地展示用途, 搬到线上后本地大屏访问的是公网链路, 且要改部署形态。留作二期。

**推荐: 方案 A**。

## 5. 附: 数据质量小发现
- 本地 leads.jsonl 45 条里混着 3 条测试数据 (auth-test / hb-test-1210 / test_e2e_1211), 方案 A 落地后本地文件仅作缓存, 需先清空重建, 避免缓存里留测试脏数据。
- 线上 452 条线索最早 12-07 — 即网站上线日, 无历史丢失。

## 2026-12-11 修复落地 (方案 A 已实施)
- dashboard.py 新增 `_fetch_live()`: 用 site_config.json 的 admin_token (X-Admin-Token 头) 从线上 `/api/leads` + `/api/traffic` 拉真实数据, 失败自动降级本地并在告警区提示
- 实测: 大屏显示 data_source=线上API, leads 509 条 (原本地 45 条), last ts 2026-12-10 19:00, traffic 来自线上
- 降级路径保留: 无 token/断网时读本地 data/*.jsonl, 大屏不会挂
