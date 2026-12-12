# 大屏 ↔ 独立站数据同步 诊断报告
生成: 2026-12-10 17:35 (调度总控, 轻量实测)

## 结论(先说)
**大屏目前显示的"流量/活动"绝大部分不是真实海外访客, 而是本机的自动化/心跳数据。**
根本原因有两处断点:
1. **前端页面根本没有流量埋点** — 站点所有 HTML(index/products/about/contact/blog)里没有任何
   beacon 上报代码。`server.py` 有 `POST /api/beacon` 后端, 但**没有页面会调用它**。
   → 真实海外访客浏览网站时, 不会产生任何流量记录。
2. **本地 data/ 与线上 Railway /data 是两套独立数据, 没有任何同步机制**。
   线上真实线索/流量写进 Railway 持久卷, 本地 `workspace/foreign-site/data/` 靠人工拷贝,
   没有 cron / 脚本自动拉取。大屏读的是本地这份(滞后的、混入测试数据的)副本。

## 证据(实测)
- 本地 `data/beacon.jsonl` 最后一条: 2026-12-10 12:50, UA 是 `localhost:8000` 的 Windows Chrome
  → 是本地自动化测试/心跳产生的, 不是海外访客。
- 本地 `data/leads.jsonl` 最后一条: `hb-test-1210 / hb@test.local / heartbeat` → 心跳自检线索。
- `curl 线上 /beacon` = **404**; `线上 /api/leads` = 200。首页 `grep beacon` 无上报代码, 只有
  一个 `/subscribe` (exit-recovery) 埋点。
- `grep -l beacon *.html products/*.html` = 无命中 → 前端零埋点确认。
- cron jobs: 只有一个 10 分钟【系统心跳】(nxnos_heartbeat_context.py), **没有任何
  "从线上拉 data 到本地" 的同步任务**。

## 数据链路(现状, 断点已标)
```
海外访客浏览器 ──(无埋点, 断①)──✗──> 线上 /api/beacon ──> Railway /data/beacon.jsonl
                                                            │
                        (无任何同步机制, 断②)────────────────┤
                                                            ▼
                 大屏(8011) ──读──> 本地 workspace/foreign-site/data/  (滞后+混测试数据)
```
真实线索链路(表单提交)是通的: 访客填表单 → 线上 `/api/leads` → Railway /data/leads.jsonl,
但这份数据**不会**自动到本地, 所以大屏看不到最新真实线索。

## 修复方案
### 方案A (推荐): 大屏直连线上 Railway, 不再依赖本地副本
- 大屏后端(dash_manage_server.py)的 overview/leads/health 等 API, 数据源改成
  **直接 HTTP 拉线上 `https://yinuo-archery-production.up.railway.app/api/*`** (带 admin 鉴权),
  本地 data/ 只作离线备份。
- 优点: 大屏=上帝窗口, 看到的是**真实最新**数据; 一处数据源, 无同步烦恼。
- 成本: 给 server.py 的 /api/* 加读接口鉴权(线上已有 YINUO_ADMIN_PASSWORD 可复用)。
- 实施: 改 dash_manage_server.py 的 collect() 数据源 + 部署。

### 方案B: 补前端埋点 + 定时同步
- ① 给站点所有页面加 `fetch('/api/beacon')` 轻量埋点(页面浏览/停留/滚动);
- ② 加一个 cron 每 5 分钟从线上拉 /api/leads、/api/beacon 覆盖本地 data/。
- 优点: 本地大屏不依赖网络。缺点: 两条链路, 延迟≤5min, 埋点要重新部署验证。

### 方案C: 混合(最稳, 建议最终态)
方案A(大屏读线上)为主 + 方案B①(补前端 beacon 埋点)让"流量"这个维度**真的有数据**。
因为当前连真实流量都测不到, 不补埋点的话大屏"页面流量"模块永远是空的/假的。

## 建议动作
1. 立即: 方案A — 大屏数据源切到线上 (集成子代理已在改 dash_manage_server.py, 让它数据源直连线上)。
2. 补埋点: 方案B① — 站点加 beacon 上报 (需重新部署 foreign-site)。
3. 保留本地 data/ 作备份, 不再作为大屏主数据源。
