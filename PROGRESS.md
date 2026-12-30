# PROGRESS — 海外获客站整改（2026-12-30 续）

> 上个会话在「核实 Tradewheel/LinkedIn 真实链接」阶段中断。本文件防丢：每完成一项立即更新并提交 git。

## 已核实事实（勿重复劳动）
- ✅ Tradewheel 店铺真实链接：`https://www.tradewheel.com/co/linyi-yinuo-bow-products-45068/`（web_extract 确认存在，公司名 Linyi Yinuo Bow Products，山东临沂）
- ❌ LinkedIn 公司页：cron 任务 110a374c891e 状态 error，web_search 未找到 → **页脚不放 LinkedIn 链接（不得编造）**
- 真实联系方式：WhatsApp 8617658707328 · jinjintao148@gmail.com · Linyi, Shandong, China
- kb.json：24 SKU，price_range 格式 `USD 15 - 60 per bow (FOB, indicative range only)`，policy 已有 moq/lead_time/sample/shipping/payment 中英双语
- region.html 第 11 行已注入 `window.__REGION__`（server.py 渲染），chatbot 可直接读
- chatbot.js 注入现状：25 个产品页 + index 有；**404.html / region.html / product-detail.html 缺**
- 残留问题：3 个产品页 `v_Bow Length`；/us /uk /de 表单 placeholder 是 `<span class='rq-ph-…'>` 字面量（浏览器显示原始 HTML）

## P0 清单（用户验收口径）
1. [ ] chatbot.js：地区上下文（/de 默认德语、/uk GBP、/us USD）+ 回复去重 + 留资最多一次（拒绝后继续正常答）
2. [ ] chatbot.js 注入 404 / region 页 / product-detail
3. [ ] 博客链接 404 修复 + 卡片配图 + 导航 Blog 入口 + 新建 /podcast 页
4. [ ] 联系页占位文案清除（"(add your export contact here)" 等）+ 真实联系方式 + 全站页脚补 Tradewheel 真实链接
5. [ ] /us /uk /de 询价表单 placeholder 原始 HTML 修复（改纯文本 + JS 设翻译）
6. [ ] 产品规格清洗（v_Bow Length 等占位规格）+ 标题截断 + 补价格区间/材质/包装/交期/MOQ
7. [ ] 无证据承诺核查（英国仓/Klarna/CE/UKCA/EN71 — 只留有据可查的）
8. [ ] kb.json 客服知识库补齐：运费 DDP、私标 MOQ、样品、交期、备件、保修、左右手、青少年拉力、EU 合规
9. [ ] 本地起服务全站自测 + 逐项汇报
10. [ ] git 分批 commit + 推送 GitHub

## 进度日志
- 12-30 会话2：盘点完成，PROGRESS.md 建立。开始改 chatbot.js。