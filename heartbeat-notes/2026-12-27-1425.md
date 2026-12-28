# 心跳巡检 2026-12-27 早(约 14:25 本地)

## 结果：正常，无故障

## 重要修正：巡检 URL 错误
- 之前心跳用 `https://foreign-site.up.railway.app/` —— 该子域名从未真实指向服务，Railway 边缘返回 `x-railway-fallback: true` + JSON 404（非站点内容 404）。
- `railway status` 确认真实服务：项目 yinuo-archery，服务 yinuo-archery，真实 URL = `https://yinuo-archery-production.up.railway.app`
- 真实 URL 巡检 5 页全部 200（0.65-0.84s）：/ /about /products /contact /blog
- 记忆已更新为真实 URL，以后心跳用真实 URL。

## 各项基线（与 12-27 夜2 持平）
- 线上 5 页 200 ✓
- git HEAD = 07fa64e（未变，JSON-LD 修复 + 2 篇 FAQ）
- data/: beacon 93 行 / leads 56 行 / subs 6 行 —— 全部与上次持平
- 最近 beacon = 12-25 geo_sim 测试流量
- 真实询盘仍停在 12-10，断流 17 天

## 看板
- assignee=diaodu-zongkong 无活跃任务（2 张历史博客卡均已 done，assignee=neirongshengchanchafazhinengti）

## 报警规则
- 上次心跳正常，无连续失败，不触发报警。

## 遗留
- yinuoarchery.com 自有域名仍未注册解析
- 工作区垃圾：.git-askpass.cmd / api_push.py / api_push2.py / api_push3.py / gitpush.py 未清理
