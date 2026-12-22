# 多地区建站模板包（B2B 询盘站 · 方案A 地区落地页）

把「一个公司 + 一批产品」快速扩展成「多个地区独立落地页」的可复用脚手架。
已验证样板：Yinuo Archery（`/us` `/uk` `/de`，各页独立产品组合/货币/支付/物流/信任/合规，lead 按地区归因）。

## 一、它解决什么问题

- 广告平台按地区投放时，落地页有**本地信任信号**（本地语言、本地货币、本地支付、本地合规），转化率更高
- 每个地区一个 URL（`/us`），投放时 UTM + `utm_geo` 参数，**询盘按地区归因**，能算出每个地区的真实 ROI
- 后期哪个地区赚钱，就能把它升级成子域名（方案B）或独立站（方案C）

## 二、换一家公司/产品，三步走

### Step 1：替换产品与公司数据
- `assets/kb.json` — 公司名/邮箱/电话/成立年份 + 全部产品（id/slug/category/specs/img）
- `assets/content.json` — 首页等静态页文案（按现有结构改）
- `assets/images/` — 产品图，文件名与 kb.json 的 `img` 字段一致

### Step 2：配置地区差异化（核心文件）
`assets/regions.json` — 每个地区一个 key，**只有这个地区才这样**的字段：

| 字段 | 作用 | 差异化要点 |
|---|---|---|
| `product_ids` | 本页展示哪些 SKU（顺序=展示顺序） | 按地区气候/习惯调组合，下架不适用 SKU（如德国不上狩猎弓、美国不上中式传统弓） |
| `currency` / `symbol` / `price_note` | 本地货币与报价口径 | USD / GBP / EUR / AED / SAR… |
| `promo` | 本地促销节奏 | 黑五（US/UK/DE）、斋月（中东）、双11（东南亚）…`active`=当前活动，`calendar`=全年节奏 |
| `payment` | 本地支付方式 | Klarna（欧美B2B账期）、PIX（巴西）、COD（中东/东南亚）、T/T、L/C |
| `logistics` | 本地仓时效/退换货 | 本地港口船期、本地仓、退件政策（用本地语言写） |
| `trust` | 信任信号 | **必须真实**：真实邮箱/电话、认证（CE/UKCA/FCC/CPSIA/EN71）、真实客户案例（没有就写通用出口记录，严禁编造客户名/电话） |
| `compliance` | 合规 | `gdpr` 控制 cookie banner；隐私政策/发票/认证说明按地区写（德国必须加 `imprint` Impressum） |
| `lang` / `lang_tag` | 语言 | `de` + `en-us` / `en-gb`（hreflang 用）；非英语地区整页文案要翻译（hero_*、promo、payment、logistics、trust、compliance 全字段） |

**红线：`trust.contact` 只能写真实能联系上的邮箱/电话。假号码（0000 0000）、不存在的地区邮箱（us-sales@）、编造的客户案例都会直接摧毁 B2B 信任，绝对禁止。**

### Step 3：换品牌名/域名
- `server.py` 顶部搜 `yinuo-archery-production.up.railway.app`（canonical/hreflang/sitemap 基准 URL），换成新域名
- `templates/region.html` + `index.html` 等页面里的品牌名/Logo 文字
- `scripts/regen_sitemap.py` 的 `SITE_URL`
- 部署新 Railway 服务（render.yaml 已在仓库，`railway init` 后直接 deploy）

## 三、新增一个地区的成本（最低）

1. `regions.json` 加一个 key（复制现有地区改）
2. 非英语地区：翻译该 key 下所有面向用户的字符串
3. 完。sitemap/hreflang/footer 跳转/lead 归因**全部自动生效**（都读 regions.json）

## 四、技术骨架（已验证可跑）

- **路由**：`server.py` 的 `render_region_page(code)` — `/us` `/uk` `/de` 短路径 + `/region/xx` 长路径，纯静态 stdlib HTTP，无框架依赖
- **模板**：`templates/region.html` — 服务端注入 `@@DATA_REGION@@` / `@@DATA_PRODUCTS@@` / `@@DATA_MARKETS@@`，前端 JS 渲染产品卡、表单、cookie banner
- **归因**：表单 `source=region-page-{code}`，URL 上的 `utm_geo=xx` 也写入 lead；`leads.jsonl` 每行带 `region`/`utm_geo` 字段 → 按地区算转化
- **SEO**：每地区独立 title/description/canonical + hreflang alternate（互为版本）+ sitemap 自动纳入虚拟路由
- **合规**：`gdpr:true` 的地区自动显示 cookie 同意条（localStorage 记忆，可拒绝）

## 五、投放侧配合（建站之外）

- 每地区广告活动落地到对应 URL：`https://site.com/us?utm_source=google&utm_medium=cpc&utm_geo=us&utm_campaign=...`
- Google Ads/Meta 按地区分广告系列，预算单独管
- 每周看 `data/leads.jsonl` 按 `region` 分组：询盘数/成本/成交 → 停掉亏的地区，加注赚的
- 某地区月询盘稳定盈利 → 升级方案B（`us.yourdomain.com` 子域名，需 DNS+证书）

## 六、验证清单（每次改动后必跑）

```
1. python server.py 8777
2. curl /us /uk /de 全 200
3. 每页 window.__PRODUCTS__ 数量 == regions.json product_ids 数量，无缺图
4. 产品 ID 全部存在于 kb.json（交叉核对脚本见 verify_region_ids.py）
5. 表单提交 → leads.jsonl 落库带 region + interest
6. trust 区无假电话/假邮箱/编造案例（grep 0{3,}）
7. 无效路径 /xx → 404
```
