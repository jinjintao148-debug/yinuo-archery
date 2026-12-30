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

## 2026-12-30 第二阶段成果（本会话）
### P0-5/P0-6 产品页与承诺核查（commit 676873d）
- v_Bow Length 等脏 key 清除（kb.json + 全部产品页 + ru/ 镜像）
- m122 补 Material=Wood（产品名有依据）；其余 9 个缺 Material 的 SKU 待工厂确认，未编造
- 9 个被 68 字符截断的标题重写为干净格式（≤60 字符）
- 无证据承诺核查：英国仓/Klarna/CE/UKCA/EN71 全站零匹配（本来就不存在，安全）

### P0-7 客服知识库（commit 25e6b21 + 后续修复）
- kb.json 新增 support 节（8 主题）+ i18n 答案 + chatbot 5 个新分支（保修/备件/左手/青少年拉力/EU合规）
- 分支作用域 bug 修复：新分支误插入 analyze() 评分函数（ReferenceError 导致崩溃），已移到 botReply() 产品匹配前
- 德语关键词补齐（10 分支）+ ship 关键词补丁（匹配 "Do you ship to UK?"）
- 浏览器实测：/de 德语提问→德语回复、保修分支、产品卡片、/us USD 价格 全部通过

### 旧域名/占位邮箱大清理
- sales@yinuoarchery.com 是 replace_contact.py 的占位邮箱，上次一键替换漏了 templates/ 和 ru/ 镜像
- yinuoarchery.com 域名 DNS 不存在，但 JSON-LD url/SITE/siteUrl 共 58 文件仍指向它
- 处置：全站统一为生产域名 yinuo-archery-production.up.railway.app + 真实邮箱 jinjintao148@gmail.com
- 校验：JSON 全合法、JS node --check 全过、git grep 无残留（排除笔记/回收站/健康报告/占位脚本）
- 遗留：9 个 SKU 缺 Material 待工厂确认；LinkedIn 公司页 cron 执行失败待重跑；_blog_recycle/ 2 篇旧文含死链（回收站不对外，未动）
