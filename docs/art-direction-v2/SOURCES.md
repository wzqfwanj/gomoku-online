# 美术 v2 · 合法素材源清单（许可 / 下载 / 格式 / 引擎可用性）

> 任务：`art-direction-v2-engineering` · 核查时间：**2026-12-18 20:30–20:55（Asia/Shanghai）**  
> 原则：**不把「免费」当「可商用」**；每条都查官方许可页/资产页；生产只接受 **CC0 / CC-BY（明确署名）/ 自有原创 / 已购买并可商用的自定义许可**；**不使用 NC / ND / SA / fan art / 来源不明**；第三方原始文件不直接入公开仓库。
> 说明：以下是工程尽调，不是法律意见；最终上线前由项目负责人确认可接受的风险级别并保存许可快照。

## 0. 一句话结论（给 lead）

- **可以放心拿来做底/参考/材质（CC0）**：**Poly Haven**（HDRI/PBR 纹理/道具模型，官方 CC0，API 可下载）、**ambientCG**（PBR 材质，CC0）、**Kenney**（2D UI/图标/3D 低模，CC0）、**Quaternius 多数旧包**（页面 CC0，但新许可页已改 QAL，需逐包留证）。
- **需要逐件核对/登录/署名（CC0/CC-BY 混合）**：**Sketchfab**（仅 Downloadable 且 CC0/CC-BY；要账号；逐模型登记作者/URL/许可）、**OpenGameArt**（逐条目 CC0/CC-BY/SA；大量 CC-BY-SA/GPL，生产慎用）、**itch.io**（逐包自定义许可：Tiny Swords 允许商用但禁止再分发；Sprout Lands 免费版仅非商用——**不能把「免费包」默认当可商用**）。
- **只能当 moodboard/风格参考（不建议直接贴图）**：公版黄金时代绘本（Rackham / Dulac / Crane / Potter / Smith / Bilibili 等）、Project Gutenberg / Internet Archive / Wikimedia Commons / 博物馆 Open Access；**逐件核权**（作者逝世年 + 出版年 + 发行地 + 角色商标），且 Internet Archive 用户上传扫描存在**错标 PD**（实测看到 1963 年现代绘本被标 “Public Domain Mark 1.0”，不可信）。
- **角色/主视觉**：没有一个「直接下载就顶级且贴合」的 CC0/CC-BY 角色包。**顶配最终画面必须原创绘制/约稿；第三方只做草稿/材质/参考。**

---

## 1. 素材源总表（源 → 可用资产 → 许可 → 链接）

> 状态：**A=官方页已核验且推荐**；**B=可核验但需逐件/逐包确认**；**C=仅参考**；**D=本次不可达/不推荐**。  
> 「质量」是工程主观估计（1–5，针对本项目「温暖手绘童书/治愈」方向），不是平台评分。

| # | 源 | 可用资产（本项目相关） | 许可（官方核对） | 文件格式 / 下载 | Web / Blender 可用性 | 质量/适配 | 风险与备注 | 链接 |
|---|---|---|---|---|---|---|---|---|
| 1 | **Kenney**（`kenney.nl`）**A · CC0** | **Nature Kit**（330 assets：树/石/叶/草等 3D 低模）；**UI Pack**（430 assets：按钮/面板/滑块/输入）；**Fantasy UI Borders**；**Foliage Pack / Foliage Sprites**（2D 植被）；Board Game Icons/Input Prompts 等（同站 CC0） | **CC0 1.0**；支持页原文：“all game assets… public domain licensed (CC0)… free to use, even in commercial projects”；无需署名 | 2D：PNG / SVG；3D：常见 **GLB / FBX / OBJ**（以 zip 内 README/许可为准）；网页 Download 免费取包（无需登录，可跳过捐赠） | 2D 直接 web；3D GLB 可直接 three.js/Blender；FBX/OBJ 可转 glTF；**Blender 可导入** | 干净的低模/卡通；**3.0/5**；UI 形状规整、适合做原型/图标几何底；**直接上成片会「Kenney 味」** | 许可风险最低；但「素材感」强，不能当主视觉；只做**草稿/占位/UI 原型/几何底**；注意同名免费包与付费合集区分（不用买） | [assets](https://kenney.nl/assets) · [Nature Kit](https://kenney.nl/assets/nature-kit) · [UI Pack](https://kenney.nl/assets/ui-pack) · [support/许可](https://kenney.nl/support) |
| 2 | **Poly Haven**（`polyhaven.com`）**A · CC0** | **HDRI**（林间光/晨昏：`forest_grove`、`forest_slope`、`epping_forest_01`、`autumn_forest_*` 等）；**PBR 材质**（`bark_brown_02`、`bark_willow` 等；1K–8K）；**模型**（`Lantern_01`、`WoodenTable_02`、`book_encyclopedia_set_01`、`Rockingchair_01`、`boulder_01` 等 522 个） | **全站 CC0**；许可页原文：“All assets… licensed as CC0… commercial… no attribution required… can redistribute” | **HDRI**：`.hdr` / `.exr`（1K–16K）；**材质**：JPG/PNG + EXR，含 Diffuse/Normal/Rough/AO/Displacement 等，部分 .blend/.gltf；**模型**：`.blend` / `.gltf` / `.fbx` / `.usd`（1K–4K/8K） | **Blender 全支持**（HDRI 打光/材质/参考）；Web：glTF 可加载，但**不要直接放 4K/HDRI 到首屏**；最终烘成 2D 成片/压缩贴图 | 写实光影/材质/道具 **4.5/5**；不是角色/童书风；适合做**光影基准、PBR 底材、道具/环境参考** | 许可最稳；模型风格偏写实/自然主义，直接拼贴会与手绘角色脱节（需重绘统一）；API `api.polyhaven.com/files/{id}` 可程序化取文件；**不要整站抓取**（ToS 禁止 scraping/data mining without permission；按需用 API/单文件） | [polyhaven.com](https://polyhaven.com/) · [license](https://polyhaven.com/license) · [API](https://polyhaven.com/our-api) · [files/forest_grove](https://api.polyhaven.com/files/forest_grove) |
| 3 | **ambientCG**（`ambientcg.com`）**A · CC0** | 5,000+ PBR 材质/HDRIs/3D：纸/木/苔/石/布/水面等（用于手绘叠材质、3D 底材、UI 纸纹） | **全站 CC0**；首页明文“All assets are released under CC0… free… commercial… without attribution” | JPG / PNG / EXR 等多分辨率（PBR 贴图/材质）；3D 资产 | Blender/贴图绘制/合成可用；Web 仅最终压缩图/少量纸纹 | 写实 PBR **4.5/5**；需要挑低对比/暖色材质并重绘，否则「照片贴图」感 | 许可低风险；避免把高分辨率 PBR 原图直接上 web；适合**纸张/木纹/苔藓/石**的质感参考与底材 | [ambientcg.com](https://ambientcg.com/) · [license](https://docs.ambientcg.com/license/) |
| 4 | **Quaternius**（`quaternius.com`）**B · 当前 QAL v1.0（旧包页或写 CC0，逐包留证）** | **Stylized Nature MegaKit**（116 个：40 树 + 35 花/草 + 27 石等；"Ghibli-inspired"）；**Ultimate Fantasy RTS**（128 个：房屋/自然/进化阶段）；Stylized Tree Pack、Ultimate Fantasy、Medieval Village、RPG Characters 等 | **官方 License 页当前为 QAL v1.0（2026-08-28 更新）：可商用、无需署名、不得把素材本身单独转售/再分发**；但部分旧包页仍写 CC0（Stylized Nature / Ultimate Fantasy RTS 页面 200 显示 CC0）→ **默认按 QAL 处理；以下载时 zip 内 LICENSE 为准并留证**（咨询 `research/02-asset-sources.md` 亦独立核对为 QAL） | **免费 Standard**：FBX / OBJ / glTF（部分含 Blend；Source/Pro 付费才有全部 .blend + 引擎工程）；网页 Download（部分免费/付费档） | glTF 可直接 web/Blender；FBX/OBJ → Blender 可导；风格统一、低模 | 风格化低模 **3.0–3.5/5**（环境/树石比 Kenney 更自然，但仍低模）；**不适合直接当顶级主视觉** | ①许可页与包页不一致，必须逐包截图；②QAL 限制再分发 → **不要把原始 glTF/Blend 提交公开仓库**，只放忽略目录/只提交成片；③低模+水彩叠滤镜 = 上版翻车路径，只做**构图/场景底模**或线稿参考 | [quaternius.com](https://quaternius.com/) · [Stylized Nature](https://quaternius.com/packs/stylizednaturemegakit.html) · [Ultimate Fantasy RTS](https://quaternius.com/packs/ultimatefantasyrts.html) · [License/QAL](https://quaternius.com/license.html) |
| 5 | **Sketchfab**（`sketchfab.com`）**B · CC0/CC-BY 混合** | 高质 3D 角色/动物/建筑/道具/环境（需筛选：**Downloadable** + **CC0 / CC-BY**；例：风格化狐狸/猫头鹰/童话小屋/手绘风道具；**本次未逐模型锁定**，需 1–2h 选品） | 每个模型单独许可：**CC0**（无需署名）/ **CC BY**（须署名）/ CC BY-NC（禁用）/ CC BY-ND/SA（不建议）/ **Standard License**（非 CC，需核条款）；下载按钮仅当作者开启；需登录账号 | 原始文件（多为 .blend/.fbx/.obj/.glb）+ **转码 glTF/GLB** + USDZ；可选贴图分辨率 | Blender 导入好；GLB 可 web；需清理拓扑/材质/贴图 | 上限 **4.5–5/5**（选到对的作者/模型时）；但风格/质量参差，**找齐同一世界观的角色+环境很难** | ①账号/下载权限；②作者可改许可（下载时版本为准）；③**记录 URL/作者/许可/下载日期/hash**；④CC-BY 必须署名；⑤警惕 AI 生成/盗版/无来源上传；⑥素材拼贴感风险高 | [sketchfab.com](https://sketchfab.com/) · [Downloads](https://sketchfab.com/features/free-3d-models) · [下载/许可帮助](https://help.sketchfab.com/en/articles/16152217-downloading-3d-models) |
| 6 | **OpenGameArt**（`opengameart.org`）**B · 逐条** | 2D 背景/角色/UI/图块、3D、音效；例：**Forest Background Art**（ramtam + Bertram，3 张手绘森林 bg，PNG 1–1.8MB）；**Forest scene**（Ironthunder，CC-BY 4.0，含 .blend/PSD）；**Hand Painted Mountainside**（OGA-BY 3.0）；大量 CC0/CC-BY 2D 素材 | **每个条目单独许可**：CC0 / CC-BY 3.0/4.0 / OGA-BY / CC-BY-SA（share-alike）/ GPL 等；**Forest Background Art = CC-BY-SA 3.0**（须署名 Tamara Ramsay + 衍生同许可）；下载直链免登录 | PNG/JPG/SVG/PSD/Blend/OBJ 等按条目；直接下载 | PNG 直接 web；PSD 可改；Blend 可 Blender | 有真正画得好的手绘背景 **4.0/5**（但风格偏奇幻 RPG/旧式概念图）；UI/角色参差；**1–5/5** | ①**逐条看 license 字段**；②CC-BY-SA/GPL 有传染性，不进生产；③老条目可能只在评论区更新许可；④要保留作者/来源/许可；⑤高质条目最好用作**moodboard/风格参考**，直接使用要按许可署名 | [opengameart.org](https://opengameart.org/) · [Forest Background Art](https://opengameart.org/content/forest-background-art) · [Forest scene](https://opengameart.org/content/forest-scene) · [FAQ](https://opengameart.org/content/faq) |
| 7 | **itch.io**（`itch.io/game-assets`）**B/C · 逐包** | 免费/付费 indie 素材：像素/手绘/3D/UI/背景；高质量小包多，但**没有全站统一许可** | **逐个 pack 页面**：CC0 / CC-BY / 自定义「可商用，不可再分发」/「免费版仅非商用」等；实测：**Tiny Swords**（Pixel Frog）免费包：可商用、可不署名、**不得再分发/转售/重打包**（PNG + Aseprite；另有旧版 CC0 zip）；**Sprout Lands**（Cup Nooble）：**免费版仅非商用**；premium $3.99 才可商用且须 credit；CC0 包（Kenney/KayKit/Quaternius 镜像）有；部分手绘背景包如 Duskforge **Enchanted Forest**（10 张 1376×768，作者称免费商用免署名；页面/相关标签涉及 AI 辅助，须核 provenance） | PNG/PSD/Aseprite/GLB/FBX 等；多为 pay-what-you-want/免费下载，需保留 zip 内 LICENSE | 2D 直接；3D 视格式；**像素风/低模居多，和「水彩童书」不同路** | 上限 **4.0/5**（个别手绘背景/UI 很好）；但风格匹配要靠运气；像素/等距/低模不贴主方向 | ①**最容易被「免费」误导**：先看 license 原文（免费版可能仅非商用）；②保存 zip 与 LICENSE；③不把自定义许可素材放公开仓库；④「AI-assisted」标签需回避或透明披露；⑤不把任何 pack 当默认方案 | [game-assets](https://itch.io/game-assets) · [Tiny Swords](https://pixelfrog-assets.itch.io/tiny-swords) · [Sprout Lands](https://cupnooble.itch.io/sprout-lands-asset-pack) · [Enchanted Forest](https://doomguizz.itch.io/enchanted-forest-rpg-backgrounds) |
| 8 | **公版绘本 / 博物馆 Open Access** **C · 仅参考为主** | **黄金时代插画**：Arthur Rackham（墨线+淡彩、盘根老树）、Edmund Dulac（宝石色水粉）、Walter Crane、Jessie Willcox Smith、Warwick Goble、Ivan Bilibin、Beatrix Potter（动物拟人/田园）；书籍：Alice（Tenniel）、Wizard of Oz（Denslow）、Blue Fairy Book（H.J. Ford）、Peter Rabbit 等 | 公版状态**逐件判断**：作者逝世年 + 出版年 + 发行地（life+70 / US pre-1929 等）；**角色商标/形象权仍可能独立存在**（如 Peter Rabbit）；Project Gutenberg 多为 US PD，封面/现代编者内容可能有额外声明；Internet Archive 用户上传标注**不可盲信**（实测 1963 年《Where the Wild Things Are》被标 Public Domain Mark 1.0）；Wikimedia 按文件标签；博物馆 Open Access 有各自条款（Met/Smithsonian/Rijksmuseum 常见 CC0，但本次抓取遇 403/429，需人工核） | 高清扫描 JPG/PNG/TIFF/PDF；Gutenberg EPUB/HTML/图片；Wikimedia 原图；下载视站点；部分需账号/API | **只做 moodboard/构图/配色/笔触参考**；直接当贴图会：分辨率/色偏/扫描纹理不可控、风格年代感过强、角色商标/权利链风险 | 艺术性 **5/5**（参考价值）；直接素材适配 **1.5–2.5/5**（年代/风格/权利） | ①**不进生产图**，除非逐件 PD 证明 + 无商标 + 高清扫图；②可用作「风格圣经」引证（不复制具体构图/角色）；③不要把整页扫描/现代重印本当 PD；④注明来源链接/馆藏号/作者/年份；⑤避免直接使用 Potter 等受保护角色 | [Gutenberg 儿童书架](https://www.gutenberg.org/ebooks/bookshelf/20) · [Internet Archive](https://archive.org/) · [Wikimedia Commons](https://commons.wikimedia.org/) · [Rackham category](https://commons.wikimedia.org/wiki/Category:Arthur_Rackham) · [Dulac category](https://commons.wikimedia.org/wiki/Category:Edmund_Dulac) |
| 9 | **现有自托管字体 / 纸纹 / 功能图标** **A · 保留** | **LXGW WenKai** Regular/Bold（霞鹜文楷，OFL 1.1）；**ZCOOL KuaiLe**（站酷快乐体，OFL 1.1）；`paper-grain.svg` / `paper-fiber.svg`（原创 0.4KB）；功能 SVG（播放/暂停/下一首/静音/音量/复制/关闭等） | 字体：**SIL OFL 1.1**（`web/assets/fonts/LICENSES.md` + OFL 文本）；纸纹：本项目原创；功能图标：可重绘、语义/ID/ARIA 保留 | WOFF2 / SVG / CSS | 直接 web；OFL 可自托管/分发（改名/子集需守 OFL）；纸纹可直接叠 | 字体 **4.5/5**（WenKai 很适合手账/童话正文；ZCOOL 偏幼态/模板感，建议降级为小标签或替换）；纸纹可留但需降噪 | 与视觉「丑」无关的资产**保留**；字体不要换无授权商用字；LXGW 分片 9.2MB 可后续子集化（OFL 允许）减体积；ZCOOL 仅作辅助 | [fonts LICENSES](../../web/assets/fonts/LICENSES.md) · [LXGW](https://github.com/lxgw/LxgwWenKai) · [ZCOOL KuaiLe](https://github.com/googlefonts/zcool-kuaile) |
| 10 | **原创 / 自绘 / 约稿（推荐主路径）** **A · 自有** | 角色设计、主视觉（hero）、场景、游戏图标、LLK 图块、棋盘/道具、UI 手绘组件、墨线/水彩/纸纹叠层 | **自有版权**；若约稿需合同明确「买断/可商用/可修改/源文件交付」；若用 AI 辅助，需披露并人工重绘，不直接出成片（本环境无稳定图像生成工具，不依赖） | 交付 PSD/Krita/Procreate 分层 + PNG/WebP/AVIF 导出 + `.blend`（若 3D 草稿）；矢量 SVG（图标） | 2D 位图/矢量直接 web；Blender 只做草稿/光影参考；完全可复现（母版+导出脚本） | **上限 5/5**：唯一能同时控制角色、配色、构图、笔触、UI 统一性的路线；下限取决于画师/主美能力（纯程序 SVG/低模必回落到 2.5–3） | 成本最高的是「画」而不是「下载」；必须有参考图 + 验收 rubric + 盲测；不要再用「批量生成 20 个可爱贴纸」思路；**1 张 hero 先过闸** | 本文件 §4 工作流；参考图见 `references/`、`boards/`（咨询） |


### 1.1 与咨询 `research/02-asset-sources.md` 的交叉核对（补充/修正）

咨询（`游戏平台 / 咨询`）独立做了素材源调研（`research/02-asset-sources.md`，2026-12-18），与本文互相印证并补充如下；**本报告已采纳**：

| 补充源 | 许可/核对（咨询 2026-12-18） | 可用/格式 | 用法与备注 |
|---|---|---|---|
| **KayKit（Kay Lousberg，itch.io）** | **CC0**（Adventurers 页面明确 CC0；Free 2.0 档含 5 个绑定动画角色 + 25+ 配件；另 Forest Nature Pack / Furniture Bits / Medieval Hexagon 等，逐包以页面 Asset license 为准） | 风格化低模 3D 角色/配件（GLB/FBX 等，以包内为准） | B 方向 Q 版角色首选之一；也可做 C 的 3D 预演/白模。**我 20:34 访问其 itch 页遇 522，采信咨询已核对结果；下载前再复核页面/README**；免费档即可，不买付费；不转售未修改素材 |
| **itch.io CC0 标签页** | `https://itch.io/game-assets/free/tag-cc0`（咨询核对日 770 results） | 逐包确认 CC0/Asset license/README；PNG/PSD/3D 等 | 发现 CC0 包的入口；**标签只是筛选，仍要看作品页**；免费≠可商用（Sprout Lands 免费版即非商用） |
| **Library of Congress · Free to Use and Reuse** | `https://www.loc.gov/free-to-use/`：“rights-free” 精选集（Classic Children's Books / Art of the Book / Gardens / Birds 等）；**每件仍需看 item 页 rights 信息**（部分有商标/隐私等第三方权利） | 历史图像/扫描；JPG/TIFF/PDF 等 | 公版/参考补充；**参考为主**；逐件核权，不整馆当 PD |
| **Noto Serif SC / Noto Sans SC（OFL）** | OFL 1.1（Google Fonts / Source Han Serif 系） | WOFF2（可子集化） | 可选 v2 展示宋体/西文数字；与 LXGW WenKai 配 ≤2 中文字体家族；OFL 随附；不要微软雅黑/华文等付费字库上 web |
| **Open Library 封面** | 仅封面缩略图，版权归出版方；**不是素材库** | 仅内部参考 | 咨询 01-references 已用；不进产品/不进生产 |

> 分歧/口径统一：**Quaternius 按当前 QAL v1.0**（不是 CC0；旧包页可能残留 CC0 字样，以随包 LICENSE 为准）；**KayKit=CC0**（采信咨询核对）；**OpenGameArt/itch 逐项**；**公版绘本/馆藏参考为主、逐件核权**。咨询 `research/01-references.md` 的 12 个样本（Spiritfarer / Cozy Grove / A Short Hike / Little Witch in the Woods / Dorfromantik / GRIS / Ori / Stardew Valley / Potter / Jeffers / Carson Ellis / Aaron Becker + Tiny Glade）与「有限色板/明度层级/形状语言/留白/材质统一」结论，已作为 `ACCEPTANCE-CRITERIA.md` 的方向输入。

---

## 2. 按「项目需要什么」反查：source → 可用资产 → 许可

| 需要 | 首选（可进入生产/参考） | 次选 / 仅参考 | 不要用 |
|---|---|---|---|
| **主视觉 hero / 角色 / 关键场景成片** | **原创绘制/约稿（Route C）**；参考公版黄金时代绘本 + 咨询 moodboard；纸/木/苔材质可取自 Poly Haven/ambientCG（CC0） | Sketchfab/Quaternius/Kenney 仅作 **3D 草稿/构图/光影 previs**，不直接上成片 | Quaternius/Kenney 低模直接渲染；OGA CC-BY-SA 背景直接贴；itch 免费非商用包；Steam/ArtStation/Pinterest 截图 |
| **3D previs / 打光参考** | **Poly Haven HDRI**：`forest_grove` / `forest_slope` / `epping_forest_01`（CC0）；**Poly Haven 模型**：`Lantern_01` / `WoodenTable_02` / `book_encyclopedia_set_01` / `Rockingchair_01` | Kenney Nature Kit（CC0）；Quaternius Stylized Nature（CC0/QAL，逐包留证） | 写实 HDRI 直接当背景；4K/8K 原图进 web |
| **PBR/手绘底材**（树皮、木、苔、石、纸） | **Poly Haven** `bark_brown_02` 等；**ambientCG**（CC0）；现有 `paper-grain/fiber` 纸纹 | 自制水彩/水粉纹理、纸纹扫描（自有） | 高饱和照片贴图；来源不明素材站 |
| **UI 形状/图标原型** | **Kenney UI Pack / Fantasy UI Borders / Board Game Icons**（CC0）做原型/几何底；最终按 v2 风格重绘墨线+填色 | 现有功能 SVG（仅保留语义） | 直接把 Kenney 默认 UI 当最终视觉；emoji 当图标 |
| **LLK 图块/棋盘/棋子/大富翁道具** | 原创绘制（同一套 16 个森林小物；统一墨线/上色/留白）；棋具可用原创木/瓷质感 | 参考 Poly Haven 木/石 PBR 打光；OGA PD/CC0 道具作造型参考 | 低模渲染小图；emoji；不同作者素材混拼 |
| **字体/纸纹** | 保留 **LXGW WenKai**（正文/标题可主用）、纸纹 utility；可选 OFL 展示宋体（Noto Serif SC/Source Han Serif，子集） | ZCOOL KuaiLe 仅小标签或退役 | 无授权商用字体、盗版字库 |
| **moodboard/参考** | 咨询 12 正式参考（Spiritfarer / Cozy Grove / A Short Hike / Little Witch in the Woods / Dorfromantik / GRIS / Ori / Stardew Valley + Potter / Oliver Jeffers / Carson Ellis / Aaron Becker；Tiny Glade 补充观察）（Steam/官网图**仅内部参考**，不上线）；公版黄金时代绘本 | OGA 的 CC-BY-SA 手绘背景作参考；itch 手绘包参考 | 把 Steam 截图/画师作品直接贴进游戏；把参考构图 1:1 复刻 |

---

## 3. 已核实的下载与格式证据（2026-12-18）

| 源 | 检查 | 结果 |
|---|---|---|
| Kenney | `nature-kit` / `ui-pack` 页面 200 | page 标注 **CC0 License**、330/430 assets；页面有 Download（免费、可跳过捐赠）；支持页确认全站 CC0 / 商用 / 无需署名；**zip 下载直链由页面 JS 触发，未在 HTML 暴露 .zip**（需浏览器点击拿包）；文件格式以 zip 内 README 为准（2D PNG/SVG；3D 常见 GLB/FBX/OBJ） |
| Quaternius | 包页 + license 页 200 | Stylized Nature MegaKit：116 models、textured、FBX/OBJ/Blend/glTF、**CC0**、免费档为部分内容、Source 付费含全部 .blend/引擎；Ultimate Fantasy RTS：128、FBX/OBJ/Blend/glTF、**CC0**；**license 页（2026-08-28）为 QAL v1.0**：可商用/无需署名/**不可单独再分发或转售 Assets** → 逐包留证，不把原始资产入公开库 |
| Poly Haven | license 页 200；API `assets` 返回 **1004 HDRIs / 877 textures / 522 models** | 全站 CC0；`forest_grove` / `forest_slope` / `epping_forest_01` 的 files：HDRI 1k–16k，`.hdr/.exr`；`bark_brown_02`：JPG/PNG + EXR + `.blend/.gltf`，1k–8k；`Lantern_01` / `WoodenTable_02` / `book_encyclopedia_set_01`：`.blend/.gltf/.fbx/.usd` + 贴图 1k–4k/8k → **Blender/Web 可用**（web 只上压缩成片） |
| ambientCG | 首页 200 | 全站 **CC0**；“All assets... CC0... commercial... without attribution”；PBR 材质/HDRIs/3D |
| Sketchfab | 帮助文档 200 | 只有作者开启 **Downloadable** 才可下；账号；提供原始文件 + 转码 glTF + 多分辨率 GLB + USDZ；许可有 **CC0 / CC-BY / CC-BY-NC / ND / SA / Standard**，逐模型确认；CC-BY 需 credit |
| OpenGameArt | `Forest Background Art` 页 200 | 作者 ramtam + Bertram，2012；**CC-BY-SA 3.0**（署名 Tamara Ramsay）；3 个 PNG（约 1–1.8MB，5019/4211/3662 下载）；2D 手绘森林背景，质量好但 **share-alike** → 只参考，或接受 SA 才用；OGA 其他条目见 `Forest scene`（CC-BY 4.0，含 .blend/PSD）、`Hand Painted Mountainside`（OGA-BY 3.0） |
| itch.io | Tiny Swords / Sprout Lands 页 200 | **Tiny Swords**（Pixel Frog，免费 Pack）：可商用/可改/可不署名/**不得再分发或重打包**；PNG + Aseprite，64×64，10fps；另有旧版 CC0 zip；**Sprout Lands**（Cup Nooble）：**免费版仅非商用**；premium $3.99 商用 + credit；不得转售/再分发；**不是 CC0**；同页多像素/低模，不贴主方向 |
| 公版/馆藏 | Gutenberg 儿童书架 200；Internet Archive/Wikimedia 搜索可用；Met 429、Smithsonian 403、NGA 403、KayKit itch 522 | Gutenberg 儿童书架可查；PD 状态/角色商标**逐件核**；IA 出现现代书误标 PD → 不可盲信；被反爬/超时的站点不作为已核来源（KayKit 不在推荐清单，需后续人工复核） |

> 未锁定 Sketchfab 具体模型（需登录 + 逐件筛选）；若走 3D 路线，需 **1–2h 选品 + 1h 许可登记**，本次不把未验证模型写进推荐。

---

## 4. 取用流程（License Ledger，硬性）

1. **先建需求单**：资产 ID、用途（参考/草稿/成片）、目标风格、颜色/比例要求；避免「先下 10G 素材再想怎么用」。
2. **逐件登记** `docs/art-direction-v2/ASSET-LEDGER-v2.csv`（或 `assets-src/v2/thirdparty/LEDGER.md`）：`asset_id, source, page_url, author, license, license_url, downloaded_at, file_hash, formats, used_in, attribution_text, license_snapshot`。
3. **保存许可快照**：下载时的 pack 页面截图/HTML + zip 内 LICENSE/README；QAL/自定义许可尤其要留；作者可改许可，下载时版本为准。
4. **原始文件隔离**：第三方 raw 放 `assets-src/v2/thirdparty/`（**gitignored**；不进公开 repo）；只有最终自制/重绘成片（或明确 CC0 且允许再分发的少量素材）进入 `web/` 与 git。
5. **署名**：CC-BY 资产进入 `web/ART-CREDITS-v2.md` + 游戏「关于/版权」可达页面（可参考音乐 CC BY 的展示方式）；CC0 也建议列来源；自定义许可按条款。
6. **禁止清单**：CC-BY-NC、ND、SA（除非全项目接受 SA，不推荐）、GPL 美术、fan art、影视/游戏截图、Pinterest/ArtStation 未授权图、无 AI 披露的 AI 生成图、来源不明搬运、无授权字体/emoji 素材。
7. **上线前复核**：逐项对照 `web/ART-CREDITS-v2.md`；删除未使用 raw；保留 ledger 与许可快照。

---

## 5. 推荐素材组合（按路线）

### 若走推荐路线 C（手绘主导混合）
- **成片**：100% 原创绘制/约稿（角色、hero、3 个场景、图标、LLK 图块、棋具/大富翁、UI 手绘组件）。
- **参考/草稿**：咨询 moodboard（12 正式参考：Spiritfarer / Cozy Grove / A Short Hike / Little Witch / Dorfromantik / GRIS / Ori / Stardew + Potter / Oliver Jeffers / Carson Ellis / Aaron Becker；Tiny Glade 补充；Steam/绘本图仅内部参考）；公版绘本只做参考；Steam 图片仅内部参考、绝不入包。
- **底材/打光参考**：Poly Haven（`forest_grove` HDRI、`bark_brown_02` 树皮、`Lantern_01`/`WoodenTable_02` 道具）、ambientCG（纸/木/苔）；CC0，最终重绘/合成。
- **3D 草稿**：Kenney Nature Kit / Quaternius Stylized Nature（可选；只做构图/透视/遮挡，不直接渲染成片）；如用 Sketchfab，仅 CC0/CC-BY + 逐件登记。
- **字体/纸纹/功能图标**：保留 LXGW WenKai + 纸纹 utility；ZCOOL 降级；功能图标重绘（语义/ID/aria 不动）。

### 若走路线 B（3D 主导）
- 环境：Poly Haven 材质/HDRI + Quaternius/Kenney 场景底 + 必要时 Sketchfab CC0/CC-BY 精修模型；角色最难（无统一高质量 CC0 角色），需自建/雕刻/拼装或高质 Sketchfab；Blender Cycles 打光/景深/合成；成片仍建议最后手绘叠层统一（即滑向 C）。
- **风险**：素材拼贴感 / 风格分裂 / 低模感 / 许可/署名/不可再分发；需要主美把 3D 当「摄影棚」而不是「素材搬运」。

> 详细路线对比、成本、验收与 1-hero 试点见 `ROUTE-EVALUATION.md`、`ACCEPTANCE-CRITERIA.md`、`HERO-PILOT-PLAN.md`。

---

## 6. 参考来源（仅研究，不上生产）
- 咨询 moodboard/候选图：`docs/art-direction-v2/references/`、`boards/`（由「游戏平台 / 咨询」维护；Steam 截图等版权归原作者，仅内部参考）。
- 公版/馆藏：Project Gutenberg、Internet Archive、Wikimedia Commons、Met/Rijksmuseum/Smithsonian/NYPL Open Access（逐件核验）；本次浏览器抓取 Met/Smithsonian 遇 403/429，未完成逐件核对，仅作来源线索。
- 官方许可页：Kenney support、Poly Haven license、ambientCG license、Quaternius license、Sketchfab help、OpenGameArt asset 页、itch 各 pack 页（见上表链接，均 2026-12-18 访问）。
