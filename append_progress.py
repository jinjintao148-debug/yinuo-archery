# -*- coding: utf-8 -*-
import io
p = "PROGRESS.md"
s = io.open(p, encoding="utf-8").read()
add = """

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
"""
io.open(p, "a", encoding="utf-8", newline="\n").write(add)
print("PROGRESS updated, total chars:", len(s) + len(add))