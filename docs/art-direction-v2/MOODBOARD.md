# 美术方向 v2 · 咨询 Moodboard 交付（★ 推荐视觉方向 A「晨露绘本」）

> 任务：`art-direction-v2-research`（来源会话 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7` / top）· 出品：游戏平台「咨询」会话 · 2026-12-18
> 状态：**第一版 moodboard 已交付，等 top 选定方向**。**未改线上 `web/`、未部署、未批量产 60 张、未购买付费素材、未开 Batch4。**
> 本文是咨询侧最终摘要；工程/素材源侧的配套文档见本目录 [`README.md`](README.md)（总目录）· [`ENGINEERING-FEASIBILITY.md`](ENGINEERING-FEASIBILITY.md) · [`SOURCES.md`](SOURCES.md) · [`ASSET-AUDIT.md`](ASSET-AUDIT.md) · [`ROUTE-EVALUATION.md`](ROUTE-EVALUATION.md) · [`ACCEPTANCE-CRITERIA.md`](ACCEPTANCE-CRITERIA.md) · [`HERO-PILOT-PLAN.md`](HERO-PILOT-PLAN.md)。两线已对齐为**联合推荐：视觉方向 A「晨露绘本」+ 手绘为主落地（3D 只做可选预演，不进成片）**。
> 第三方参考图有版权：`references/*/` 与 `boards/board-A/B/C-*.png|html` 已 `.gitignore`，**只在本机内部查看，不提交公开 GitHub、不进入线上**（原因见 §7）。

> **⚠ 先对齐命名（两套 A/B/C 不要混）：** 本文的 A/B/C 是**视觉风格方向**（A 晨露绘本 / B 柔光微缩 / C 雾林诗篇）；工程文档的 A/B/C 是**生产方式**（A 自绘 2D / B CC0 3D+Blender / C 3D 打底+手绘叠层）。联合结论：**视觉方向选 A 晨露绘本；生产方式用 A（自绘 2D，允许可选 3D 预演/透视参考，但成片 100% 手绘/重绘，不含未重绘的 3D 渲染）**。工程侧补充：若没有人类插画师/主美，重绘是最大瓶颈——建议先内部做 3 缩略 + 色板 + 4 角色 brief，再约稿 1 张 hero + 4 角色设定（是否约稿/预算由 top 拍板；本轮不采购）。

---

## 1. 给 lead / top 的 30 秒摘要

- **问题诊断**：现版不是"素材不够多"，而是**美术纪律缺失**——3D 写实玩偶 + 水彩晕染底 + 手绘抖边框 + 3D 图标 + 圆体手写混搭；低对比粉雾色、没有明暗主次；装饰盖过主体。参考样本（Spiritfarer、GRIS、Ori、Potter、Jeffers 等）赢在有限色板、清晰明暗、统一媒介、大留白、一致线稿。
- **三案**：
  - **A 晨露绘本（★ 推荐）**：铅笔/墨线 + 透明水彩的英式经典绘本；自绘矢量轮廓 + 水彩/纸纹；奶油纸、苔绿、罂粟红、蜂蜜金；首张 hero 2.5–4 人日，全站 10–14 人日，许可最干净。
  - **B 柔光微缩（备选，仅当坚持 3D）**：CC0 模型重塑 + Blender 高级打光/材质/景深/后期的桌面微缩剧场；暮蓝深底 + 琥珀灯；首张 hero 3.5–6 人日，全站 16–24 人日，风险高。
  - **C 雾林诗篇（进取备选）**：Blender 白模打底 + 手绘水彩/厚涂叠层 + 网页多层视差；GRIS/Ori 式暗部框景 + 单一发光焦点；首张 hero 5–8 人日，全站 20–30 人日，上限最高但最费力。
- **推荐理由**：A 最直接解决"丑"的根因（统一媒介、提高对比、留白、字体入构图、角色靠姿态演戏），最快、最省、许可风险最低、最易延展到图标/头像/内页。
- **与工程侧对齐**：工程评分为"生产 C 手绘主导混合 4.5 > A 自绘 4.2 > B 3D 精修 2.9（在有人类画师前提下）"，并认同 **A 视觉方向 + 可选 3D 预演** 是同一结论；两线一致：不做低模水彩滤镜/素材拼贴，先 1 张 hero，过闸才铺开。
- **下一步**：等 top 选方向（推荐 A）→ 只精修 **1 张 hero** 验收（灰度 / 25% 缩略图 / 色数≤6 / 对比度与 375px；工程侧另加 ≥5 人盲测 ≥4/5 选新、0 人觉得"像素材/AI/模板/低模"）→ 过了才全量。

## 2. 交付物地图

| 交付物 | 路径（相对本目录） | 说明 |
|---|---|---|
| 咨询交付摘要（本文） | [`MOODBOARD.md`](MOODBOARD.md) | 推荐视觉方向 A、三案、素材许可、hero 计划、下一步 |
| 工程/素材源配套文档 | [`README.md`](README.md)、[`ENGINEERING-FEASIBILITY.md`](ENGINEERING-FEASIBILITY.md)、[`SOURCES.md`](SOURCES.md)、[`ASSET-AUDIT.md`](ASSET-AUDIT.md)、[`ROUTE-EVALUATION.md`](ROUTE-EVALUATION.md)、[`ACCEPTANCE-CRITERIA.md`](ACCEPTANCE-CRITERIA.md)、[`HERO-PILOT-PLAN.md`](HERO-PILOT-PLAN.md) | 现有资产盘点、工程可行性、生产路线评分、Art Quality Gate、1-hero 试点计划、许可细则 |
| Moodboard A（含真实参考拼贴 + 色板 + 规则） | [`boards/board-A-morning-dew.png`](boards/board-A-morning-dew.png) · [HTML](boards/board-A-morning-dew.html) | **推荐方向**；本地文件（含版权参考图，不提交公开仓库） |
| Moodboard B | [`boards/board-B-lamplit-miniature.png`](boards/board-B-lamplit-miniature.png) · [HTML](boards/board-B-lamplit-miniature.html) | 3D 精修备选；本地文件 |
| Moodboard C | [`boards/board-C-mistwood-poem.png`](boards/board-C-mistwood-poem.png) · [HTML](boards/board-C-mistwood-poem.html) | 混合路线备选；本地文件 |
| 首张 hero 构图草图（原创） | [`boards/hero-sketch-A.png`](boards/hero-sketch-A.png) · [HTML](boards/hero-sketch-A.html) | **推荐方向的《橡树下的午后棋局》**：1440×900 开本式布局、角色/场景/配色/镜头/四个验收关口；原创绘制，本地文件 |
| 参考研究（12 个样本） | [`research/01-references.md`](research/01-references.md) | 来源链接、视觉特征、为什么好看、可借鉴/不照搬 |
| 合法素材源与许可 | [`research/02-asset-sources.md`](research/02-asset-sources.md) | Kenney / Poly Haven / KayKit / Quaternius（QAL，不是 CC0！）/ Sketchfab / OpenGameArt / itch.io / PD / 字体；覆盖对照 + 不碰清单 |
| 三案完整规则与推荐 | [`research/03-directions.md`](research/03-directions.md) | 色板、视觉规则、落地流程、工作量/风险/许可、对比、hero 设计 |
| 参考图来源台账 | [`references/SOURCES.md`](references/SOURCES.md) | 每张图的来源 URL、版权状态、用途 |

> 可直接双击 `boards/board-A-morning-dew.html`、`board-B-lamplit-miniature.html`、`board-C-mistwood-poem.html`、`hero-sketch-A.html` 查看；PNG 版为 1600px 宽整页渲染（`research/render-boards.mjs` 可重渲染）。因为 `.gitignore` 排除了整个 `research/`、`boards/`、`references/`（工程侧策略：避免含第三方版权图误入公开仓库），这些文件目前在本地可见、不随公开仓库分发；本摘要 `MOODBOARD.md` 入库。

## 3. 三案一览

| | **A 晨露绘本（推荐）** | B 柔光微缩 | C 雾林诗篇 |
|---|---|---|---|
| 气质 | 温暖、书卷气、手作感 | 精致、玩具感、夜色灯火 | 电影感、诗意、梦幻 |
| 参考 | Potter、Oliver Jeffers、Carson Ellis、Aaron Becker、Spiritfarer、A Short Hike | Dorfromantik、Tiny Glade（补充）、Spiritfarer、Cozy Grove、Ori | GRIS、Ori、Little Witch、Spiritfarer、Stardew Valley、A Short Hike |
| 落地 | **A 自绘**：手绘矢量轮廓 + 水彩/纸纹 | **B 3D 精修**：CC0 模型重塑 + Blender 高级光材/景深/后期 | **C 混合**：Blender 白模打底 + 手绘水彩叠层 + 视差 |
| 色板 | `#F6EEDF` `#2E2A26` `#4F6B4A` `#C9523C` `#E0A458` `#8FAFB5` | `#24344D` `#F2A65A` `#C96A4B` `#9DB38C` `#F4E7D3` `#D9928F` | `#1F2A44` `#F3C969` `#5C8A8A` `#6B5B8E` `#E8735A` `#F2E9D8` |
| Hero 精修 | **2.5–4 人日** | 3.5–6 人日 | 5–8 人日 |
| 全站视觉 | **10–14 人日** | 16–24 人日 | 20–30 人日 |
| 风险 | 中低 | 高 | 高 |
| 许可 | **最低**（全原创 + OFL 字体） | 中低（CC0 + QAL + CC-BY 台账） | 低–中（原创 + CC0 参考） |

完整规则见各 board 与 [`research/03-directions.md`](research/03-directions.md)。

## 4. 推荐方向 A ·「晨露绘本」速览

- **关键词**：暖纸白、墨棕手绘线、透明水彩、五色纪律、**留白 ≥ 35%**、一件标志配饰、姿态演戏、宋体标题入构图、纸面章节行（不要玻璃卡片）。
- **反面清单**：粉色雾化背景、3D 写实玩偶质感、圆体标题 + 手写 + 印章混搭、彩色标题底条、随机藤蔓/彩旗/水彩团/碎贴纸、章鱼烧等语义错位图标、均匀无光影。
- **色板面积**：暖纸白 45–55% / 苔绿 15–20% / 墨棕 8–12% / 蜂蜜金 ≤8% / 罂粟红 ≤8% / 雾蓝 ≤10%；**全画面色数 ≤ 6**。
- **媒介**：SVG 手绘路径轮廓 + 自绘水彩/纸纹 PNG 叠层，HTML/CSS 合成；零构建、自托管、CSP 兼容（`img-src 'self'`）；不新增外部依赖。
- **字体**：标题 Noto Serif SC（思源宋体）Bold 或霞鹜文楷大字重（二选一）；正文/手写小注 **LXGW WenKai 霞鹜文楷（OFL 1.1）**；全站 ≤ 2 个中文字族；自托管并附 OFL。

### 4.1 首张 hero：《橡树下的午后棋局 / The Afternoon Table》

- **概念**：把首页做成**一本摊开的书**（桌面 1440×900）：左页 0–46% 是午后森林插画，右页 46–100% 是暖纸 UI；书脊只是一条极淡竖影。
- **角色**：**阿栗**（红狐，主人，2.5 头身、梨形身体、苔绿针织背心）右手捏白子停在棋盘上方，弯月眼笑；**小团**（白兔，客人，圆滚滚、一只耳朵耷拉、**罂粟红围巾**——全画面唯一高饱和大色块）双手捧蜂蜜金茶杯，弯眼看狐狸。点缀：一只小蓝鸟停在枝上。
- **场景**：橡树干/枝叶做前景框景，远山两层薄涂；橡木圆桌上同时摆着**三个游戏的"实体道具"**：五子棋木盘 + 黑白石子（已落十余子，有一个红虚线标记的落点）、三张连连看卡（蘑菇/雏菊/橡果，罂粟红牌背）、一座小木屋 + 两颗骰子（大富翁）；蜂蜜金茶壶与两只茶杯、细线茶汽；几片落叶。
- **构图/视线**：左上来暖光 → 阿栗的脸与夹棋子的手（第一焦点）→ 桌面三件游戏道具（第二焦点）→ 小团与茶汽 → 右页标题，S 形阅读流；右上浅金纸面 + 桌下纸面保持干净留白 ≥ 35%。
- **镜头**：略高于桌面的 3/4 俯视（约 25–30°），不做广角畸变；焦点在狐狸脸与手，兔子略柔。手机 375px：上下结构，4:5 竖构图，狐狸 + 兔子 + 三件道具落在中央竖条安全区。
- **配色分配**：暖纸白 50% · 苔绿/森林 22% · 墨棕 10% · 蜂蜜金 8% · 雾蓝 5% · 罂粟红 5%（只给围巾、牌背、加入按钮、两颗浆果）。
- **右页 UI**：小标 "ONLINE GAMES · 双人联机 · 第 01 页"；主标题「联机小游戏」Noto Serif SC Bold 96–104px 墨棕，不加底条/描边；副标霞鹜文楷 20px；三个游戏做成**纸面章节行**（01/02/03 斜体编号 + 手绘小图标 + 宋体 34px 标题 + 一句说明 + 墨色「邀请朋友 →」；1px 墨线分隔，hover 变罂粟红）；房号输入是手绘细线底框，加入按钮像平涂罂粟红藏书票印章；音乐条缩成"书签"；右下页码「— 01 —」。
- **夜版**：同构图同线稿；纸底→深墨蓝 `#22324A`，纸白→月白，蜂蜜金→月金提灯，罂粟红仍是唯一暖点；亮部 ≤15%，保留纸纹，不做发光糊。
- **先看草图**：[`boards/hero-sketch-A.png`](boards/hero-sketch-A.png)（原创构图与光线示意，不是最终插画）。

## 5. 合法素材源 · 关键结论（详见 [`research/02-asset-sources.md`](research/02-asset-sources.md)）

| 来源 | 许可 | 覆盖 | 备注 |
|---|---|---|---|
| **Kenney** <https://kenney.nl/assets> | **CC0**（所有 asset pages；免署名可商用） | UI Pack 430 assets、Nature Kit 330 assets、图标/2D/3D/音效 | 已验证两包页面；默认风格偏通用，A 方向不直接用默认皮肤 |
| **KayKit（itch.io）** | **CC0**（Adventurers 页面明确写 CC0，免费档 5 个绑定动画角色 + 25+ 配件）<https://kaylousberg.itch.io/kaykit-adventurers> | 3D Q 版角色、森林/地城/家具/六边形地块（逐包核对） | B 方向角色首选之一；付费 Extra/Source 本轮不买 |
| **Poly Haven** <https://polyhaven.com/> | **CC0**（HDRI/textures/models；可商用免署名） | HDRI `autumn_forest_01`、`autumn_field`、`belfast_sunset`、`art_studio`；模型 `Lantern_01`、`WoodenTable_01/02`、`Rockingchair_01`、`book_encyclopedia_set_01`、`fir_tree_01`、`fern_02` 等；木/灰泥/织物材质 | 网站 logo/预览渲染图不属 CC0，下载资产本体 |
| **Quaternius** <https://quaternius.com/> | ⚠ **QAL v1.0，不是 CC0**（<https://quaternius.com/license.html>，页面标注 last updated 8/28/2026）：可商用、可改、免署名；**禁止把素材本身再分发/转售** | Stylized Nature MegaKit、Ultimate Animated Animal Pack、Medieval Village MegaKit、Fantasy Props MegaKit 等 | 仍可用于网页成品；台账必须写 QAL v1.0；用户给的"Quaternius=CC0"已过时 |
| **Sketchfab** | 逐模型：Downloadable + **CC0 或 CC-BY**；CC-BY 必须署名；NC/ND/SA/Standard 慎用/不碰（<https://help.sketchfab.com/en/articles/16152215-crediting-users-for-3d-model-downloads>） | 补角色/动物/家具/道具模型 | 记录模型名/作者/URL/许可/日期；不拿"仅预览"的模型 |
| **OpenGameArt** <https://opengameart.org/> | **逐项许可**（CC0/CC-BY/CC-BY-SA/GPL 等；<https://opengameart.org/content/faq>） | 2D/3D/贴图/音效 | 只挑 CC0/CC-BY；避开 SA/GPL 传染 |
| **itch.io 免费包** | **逐项**；CC0 标签页 <https://itch.io/game-assets/free/tag-cc0>（770 个） | KayKit、Tiny Texture Pack 1/2/3、Isometric Tiles Town Pack、800+ Rounded Icons 等 | 必须看作品页 Asset license + README；**Sprout Lands 免费版按作者说明非商用 → 排除**（商用需买高级版，本轮不买） |
| **Project Gutenberg** | 多数为美国公有领域（逐本看声明；<https://www.gutenberg.org/policy/permission.html>） | 《The Tale of Peter Rabbit》#14838 及经典儿童绘本 | 非美国地区自核期限；老图直接拼贴未必搭，优先自绘 |
| **Library of Congress Free to Use** | "rights-free" 精选集；逐件看 item 页（<https://www.loc.gov/free-to-use/>） | Classic Children's Books、Art of the Book 等 100+ 套 | 逐件核对第三方权利 |
| **Wikimedia Commons** | 逐文件：PD/CC0/CC-BY/CC-BY-SA（<https://commons.wikimedia.org/wiki/Commons:Licensing>） | Potter/Rackham/Dulac 等 PD 插画 | 只取 PD-old/CC0/CC-BY 高置信项 |
| **字体** | OFL 1.1：**霞鹜文楷** <https://github.com/lxgw/LxgwWenKai>、**Noto Serif SC / Noto Sans SC**（Google Fonts）；现有 ZCOOL KuaiLe（OFL） | 中文标题/正文 | 自托管并附 OFL；OFL 禁止单独售字体；不要把 Windows 商业字体当 webfont 分发 |
| 付费 | — | — | **本轮 0 采购**；如 B/C 需付费项会先报链接/许可/价格 |

**不碰清单**：仅个人/教育用途、非商用（NC）、禁止改编（ND）、许可不明、无下载按钮的搬运图、带第三方 IP/商标的成品截图、同人/盗版素材包。**参考 ≠ 素材**：内部截图与封面不得裁切/描摹/滤镜后上线。

## 6. 我方落地路径（三案）

- **A 自绘（推荐）**：手绘 SVG 轮廓 + 自绘水彩/纸纹 → HTML/CSS；工具任意（Krita/Inkscape 等开源即可）；不依赖外部美术素材；hero 出三版拇指稿 → 线稿 → 5 色平涂 + 水彩肌理 → 灰度/缩略图/对比度测试 → 嵌入首页对照。
- **B 3D 精修**：Poly Haven HDRI/模型/材质（CC0）+ KayKit（CC0）+ Kenney（CC0）+ 可选 Quaternius（QAL）+ Sketchfab CC0/CC-BY 补缺 → Blender 重材质/布光（3200K 暖主光 + 暮蓝冷补 + 轮廓光 3:1）/ Cycles AgX / 移轴景深 / 轻微辉光 + 颗粒 → 2K/3K 静帧 WebP；不是把模型摆一起，必须重做材质与灯光。
- **C 混合**：Blender 白模/简单体块打底（透视/遮挡/光源）→ 4–6 层手绘水彩/厚涂重绘（远天、远山、中景、角色、前景框、光效）→ 网页极轻视差（`translate3d`，尊重 reduced-motion）；不直接用 3D 渲染成品。

## 7. 版权与公开仓库策略（必读）

- 仓库 `wzqfwanj/gomoku-online` 是 **public**。参考图（游戏截图/绘本封面）即使标注来源，放到公开仓库也是向公众再分发，与"仅内部参考"冲突。因此：
- ✅ 提交到公开仓库：本摘要 `MOODBOARD.md`，以及工程侧的 README / ROUTE-EVALUATION / ENGINEERING-FEASIBILITY / SOURCES / ASSET-AUDIT / ACCEPTANCE-CRITERIA / HERO-PILOT-PLAN 等纯文字文档（由工程侧维护）。
- 🚫 不提交（`.gitignore`，工程侧设置）：`references/`、`research/`、`boards/` 整个目录（含三张 moodboard 的真实参考拼贴 PNG/HTML、参考图、`research/01-03` 全文、`boards/hero-sketch-A.*` 原创构图草图）。它们仍在本地 `docs/art-direction-v2/` 内可看；公开 GitHub 上只有本摘要文字与本地路径说明。
- 若 top 要把 moodboard 对外发布：需替换为"仅文字 + 来源链接"或取得授权；本轮默认内部使用。
- 真正上线的美术必须：自绘原创，或 CC0 / CC-BY（记录署名）/ 已核对的公有领域；生产素材另建 `web/assets/<模块>/SOURCES.md` 台账。

## 8. 待 top 决策 & 下一步

1. **请 top 圈定**：A（推荐）/ B（坚持 3D）/ C（要电影感、愿等周期）。
2. 选定后只做 **1 张 hero 精修**（桌面 1440×900 + 375px 手机预览 + 与现网同框 before/after）→ 按四个验收关口：**灰度测试 / 25% 缩略图 3 秒可读 / 色数 ≤6 与系统一致 / 对比度 ≥4.5:1 且 375px 不溢出、零构建 CSP 兼容**。
3. 过了才全量（A 估 10–14 人日）；未过只返工 hero，不扩范围。
4. **本轮不动**：`web/` 线上文件、部署、玩法/协议、批量 60 张、付费采购。
