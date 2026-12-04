# 内容生产模板包
**Yinuo Archery** · 供「内容生产&分发」角色使用
> 规则：① 产品/通用文案可直接出；② **促销与价格类文案需人工预审后发布**；③ 占位符 `{{...}}` 从 `assets/kb.json` 自动填充。

---

## 模板 A · 产品详情页（每 SKU 一份，独立静态页）

**URL**：`/p/{{slug}}.html`
**Title**：`Yinuo {{model}} {{category}} — Recurve Bow Manufacturer`
**H1**：`{{model}} — {{category}}`
**Meta description**：`{{model}} {{category}} from Linyi Yinuo Archery. {{material}}, MOQ {{moq}} pcs, OEM/ODM & private label. Factory-direct pricing, 7–15 day lead time. Get a quote.`

### 正文骨架

```
## {{model}} · {{category}}
[主图 + 4 细节图]

The {{model}} is a {{material}} {{bow-type}} built for {{use-case}}.
Lightweight, balanced, and consistent — ready for {{target-buyer}}.

### Specifications
| Spec | Value |
|---|---|
| Bow Length | {{bow_length}} |
| Draw Distance | {{draw_distance}} |
| Draw Weight | {{draw_weight}} |
| Riser | {{riser}} |
| String | {{bow_string}} |
| Weight | {{weight}} |
| Effective Range | {{range}} |
| Material | {{material}} |

### Why buy from Yinuo
- 🏭 Factory-direct: Linyi, Shandong — no middleman markup
- 🎨 OEM/ODM: logo, color, material & retail packaging
- 📦 MOQ {{moq}} pcs (negotiable for first order)
- ⏱ Lead time 7–15 days after order confirmation
- 🚚 FOB / CIF available, full export documentation

### Get your quote
[CTA button: Request Quote]  [CTA: WhatsApp]
```

### 内链规则
- 同分类其他 2–3 个 SKU
- 对应分类页
- 相关博客（场景指南）
- OEM 页（B2B 信号强时）

---

## 模板 B · OEM / ODM 专属页（`/oem.html`）

**Title**：`OEM & ODM Archery Equipment Manufacturer — Yinuo Archery`
**H1**：`Your Archery Brand, Made in Our Factory`

### 正文骨架

```
We design, manufacture and export archery equipment for brands and
distributors in 40+ countries. Turn your concept into a sellable product.

## What we customize
| Dimension | Options |
|---|---|
| Logo | Riser engraving, decals, custom grip |
| Color | Any RAL/Pantone, wood stain, anodize |
| Material | Maple, bamboo, fiberglass, carbon, maple-laminate |
| Specs | Draw weight, draw length, bow length, hand |
| Packaging | Retail box, blister, gift set, custom print |
| Docs | CE / RoHS / FDA where required, export certs |

## Process (5 steps)
1. Inquiry → 2. Sample (5–7 days) → 3. Confirmation
4. Bulk production (7–15 days) → 5. QC + Export

## MOQ & Pricing
- Sample: 1–3 pcs
- Bulk: from {{moq}} pcs (tiered pricing)
- First orders: MOQ negotiable

[CTA: Start Your OEM Project]
```

---

## 模板 C · 场景选品指南（内容营销，3 篇）

### C1 · `How to Choose a Recurve Bow (Beginner's Guide)`
- 反曲弓 vs 复合弓 vs 长弓（区别 + 谁适合谁）
- 拉重（draw weight）怎么选：新手 15–25 lbs
- 拉距（draw length）怎么量
- 一体式 vs 可拆卸
- 常见错误 + Yinuo 推荐 SKU（内链）

### C2 · `Youth Recurve Bow Guide by Age (4–18)`
- 4–7：10–15 lbs，38–48"
- 8–12：15–20 lbs，48–54"
- 13–18：20–30 lbs，54–62"
- 安全要点 + 套装包含物
- Yinuo 儿童系列（8 SKU）内链矩阵

### C3 · `Hunting Recurve Bow Buying Guide`
- 拉重与猎物匹配
- 弓长 / brace height
- 箭头类型（field / broadhead）
- 配件（arrow rest, sight, stabilizer）
- Yinuo 狩猎系列内链

> 每篇结尾：CTA 块 + 相关产品 3 个 + 「Get a Quote」

---

## 模板 D · 多语种改写规则

| 语种 | 策略 | 注意 |
|---|---|---|
| ES（西） | 主市场之一，优先 | `arco recurvo` / `arco de caza`（猎弓） |
| DE（德） | 高购买力 | `Recurvebogen` / `Bogensport-Ausrüstung`，正式语气 |
| FR（法） | 西欧 | `arc à poulies`，`tir à l'arc` |
| JA（日） | 精准市场 | 敬语，`リカーブ弓` / `アーチェリー` |
| KO（韩） | 增长市场 | `리커브 강` / `양궁` |
| ZH(外) | 华人华侨/转口 | 反曲弓 / 弓箭批发 |

**改写原则**：
1. 不是机翻——按当地用语习惯本地化（计量单位、弓类型叫法）
2. 保留品牌词 `Yinuo` 不译
3. 数字/MOQ/交期 与英文版一致
4. 价格/促销文案 → 人工预审
5. 加 `hreflang` 互相指向

---

## 模板 E · 信任信号文案（全站复用）

- 工厂：`Factory in Linyi, Shandong — 20+ years in archery equipment (est. 2015)`
- 出口：`Exporting to 40+ countries`
- 定制：`Full OEM/ODM: logo, color, material, retail packaging`
- 响应：`7×24 multilingual support (15 languages)`
- 质量：`100% QC before shipment · CE / RoHS compliant`
- 保障：`Sample before bulk · Trade Assurance`

> 以上「信任数字」（20+ years / 40+ countries）需用户确认真实值后定稿——**当前为占位，禁止未经核实直接上线**。

---

## 发布流程（遵循权限边界）

```
内容角色产出 → 普通文案：人工确认后发布
            → 促销/价格文案：人工预审通过后才发布
            → 信任数字：需用户提供真实数据后定稿
```
