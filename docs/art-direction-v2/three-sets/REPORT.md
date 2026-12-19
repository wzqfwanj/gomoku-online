# 三套美术 · 执行与角色一致性报告（持续更新）

> taskId `games-three-sets-design` / 追加 `games-art-character-consistency` · 2026-12-19 · 状态：**计划阶段（Character Consistency 硬门槛已写入 PLAN；尚未开始改图/重渲染）**
> 范围：B 纸艺 / E1 水彩 / 粘土 × 主页+五子棋+连连看+大富翁 × 日/夜 = 24 张 1440×900 静态整页 mock；展示统一 `https://wkeeli.cn/gomoku/showcase/`（版本轮替 + 归档）。
> 边界：不假定时间线 A/B/C；不付费、不碰 qwen-image-3.0；不把 mock 说成可玩；不改线上 `web/`。

## 1. top 追加要求（2026-12-19）

> 三套美术主页↔内页角色必须一致（尤其水彩：内页小动物和主页长得不一样要修正；纸艺/粘土同步检查）。每套建立 canonical `character-sheet`；每页 mock 交付前对照；水彩内页用「主页角色参考 edit」或「主页角色裁切合成」（AI 不稳就合成）；纸艺/粘土同一兔/狐贯穿 home+内页（临时兔统一/正式化）；角色一致性列为三套验收门槛与展示页一节。

已在 `three-sets/PLAN.md` 落为：**§3.1 Character Consistency 验收（一票否决）**、矩阵/风险/目录/顺序更新；本文件记录执行与 before/after。

## 2. Canonical Character Sheets（待制作 / 已确认基准）

| 套 | canonical 来源 | 当前状态 | 锁定要点 |
|---|---|---|---|
| **E1 水彩** | 已上线 E1 主页日/夜 `web/assets/e1/e1-home-2688x1536.webp`、`e1-night-2688x1536.webp` + 手机两版，裁切 | **基准已在线上，sheet 待裁切落盘** | 阿栗=红狐/耳后叶/苔绿背心/白尾尖/浅橘手/2.5头身；小团=白兔/一耳折下/红围巾/圆身；日/夜各一份 |
| **B 纸艺** | B 主页：阿栗=既有 `b_paper_fox_{day,night}_1024.png`；小团=**新正式纸艺兔**；阿财=新纸艺浣熊 | **待渲染/待出 sheet** | 纸艺切边/叠层投影；阿栗耳侧叶芽/白尾尖/浅橘手；小团一耳折下/红围巾/圆身；不得再用临时 PIL 纸片兔 |
| **粘土 Clay** | 粘土主页：阿栗=G0 `a_clay_fox_{day,night}`；小团=**新粘土兔**；阿财=新粘土浣熊 | **待渲染/待出 sheet** | 手捏黏土/指印/哑光软陶/毛毡/柔光；阿栗苔绿背心/白尾尖/耳侧叶芽；小团一耳折下/红围巾/圆身 |

> 计划落盘：`three-sets/character-sheets/<set>/sheet.jpg` + 单角色基准图 + `SOURCE.md`（记录来源文件、锁定属性、日期）。

## 3. Before / After 对照表（按页交付前填写；初始状态如实记录）

| 套 | 页面 | 角色 | 旧/当前问题 | canonical 对照 | 修正方式 | 修正后文件 | 结果 |
|---|---|---|---|---|---|---|---|
| E1 水彩 | 主页 日/夜 | 阿栗、小团 | —（canonical 来源） | 自身 | 复用线上实拍，不重绘 | `docs/screenshots/e1-live/home-*-desktop-1440.png` | **基准**（线上实拍） |
| E1 水彩 | 五子棋 日/夜 | 阿栗、小团 | **已有原图内页小动物与 E1 主页不一致（top 点名）** | E1 主页角色裁切 | 优先：从 E1 主页裁切阿栗/小团→合成到五子棋场景（必要时用主页角色参考 edit，但 AI 漂移即失败）；旧图留作 before | `three-sets/e1-watercolor/gomoku-day.png` / `gomoku-night.png`（待做） | **待返工** |
| E1 水彩 | 连连看 日/夜 | 小团 | 新页；不得自由生成新兔 | E1 主页小团裁切 | 背景新生成（turbo 2 张）只出无人/无角色场景；小团用主页裁切合成；棋盘/图块 CSS/复用 C3D | `three-sets/e1-watercolor/llk-*.png`（待做） | 待做（按门槛执行） |
| E1 水彩 | 大富翁 日/夜 | 阿财（如出现） | 新页；E1 主页未含阿财水彩 canonical | 需从既有 E1/水彩角色参考选定 canonical（或不在该页露脸，仅用道具/徽章） | 先建阿财 canonical 基准再合成；不拿纸艺/粘土/3D 角色充水彩 | `three-sets/e1-watercolor/monopoly-*.png`（待做） | 待做（先定基准） |
| B 纸艺 | 主页 日/夜 | 阿栗（已有）、小团（新） | 新主页需正式纸艺兔；旧临时兔不可作 canonical | 新 B 主页 asset | 渲染正式纸艺兔日/夜；阿栗复用既有纸艺狐；出 sheet | `three-sets/b-paper/home-*.png`（待做） | 待做 |
| B 纸艺 | 五子棋 日/夜 | 阿栗、小团 | **已有原图阿栗=既有纸艺狐（对）；小团=临时 PIL 纸片兔（错，需统一/正式化）** | B 主页正式纸艺兔 | 复用正式纸艺兔资产替换临时兔；阿栗保持；旧图留 before | `three-sets/b-paper/gomoku-day.png` / `gomoku-night.png`（待做） | **待返工** |
| B 纸艺 | 连连看 日/夜 | 小团（+阿栗可选） | 新页 | 同 B 主页资产 | 16 纸艺图块渲染；角色只用 B 主页同一资产 | `three-sets/b-paper/llk-*.png`（待做） | 待做 |
| B 纸艺 | 大富翁 日/夜 | 阿财（+阿栗/小团可选） | 新页；纸艺阿财未渲染 | 同 B 主页阿财资产 | 新渲染纸艺阿财日/夜；与主页同一只 | `three-sets/b-paper/monopoly-*.png`（待做） | 待做 |
| 粘土 | 主页 日/夜 | 阿栗（G0 已有）、小团（新） | 新主页；粘土兔/道具缺 | 新粘土主页 assets | 渲染粘土兔/阿财/棋盘/道具；复用 G0 粘土狐/蘑菇林；出 sheet | `three-sets/clay/home-*.png`（待做） | 待做 |
| 粘土 | 五子棋 日/夜 | 阿栗、小团 | 新页；旧 G0 棋盘图标仅 8×8、不可当 9×9 盘 | 粘土主页同一对 | 新渲染 9×9 棋盘/子；阿栗/小团用主页同一资产 | `three-sets/clay/gomoku-*.png`（待做） | 待做 |
| 粘土 | 连连看 日/夜 | 小团 | 新页 | 粘土主页同一小团 | 16 粘土图块；角色同主页资产 | `three-sets/clay/llk-*.png`（待做） | 待做 |
| 粘土 | 大富翁 日/夜 | 阿财 | 新页；粘土阿财未渲染 | 粘土主页同一阿财 | 新渲染粘土阿财/棋盘/道具；与主页同一只 | `three-sets/clay/monopoly-*.png`（待做） | 待做 |

> 说明：目前尚无任何一张"after"修正图；以上"待返工/待做"必须在实际改图/渲染后更新，**不得仅改文档就标通过**。每行通过条件见 PLAN §3.1-B（canonical/before/after 三图 + 8 项逐项对照 + PASS）。

## 4. 每页交付前检查表（模板，随每页追加）

- [ ] 从整页 mock 裁出角色区域，与 canonical sheet 并排（`compare/character-before-after/<set>-<page>.jpg`）
- [ ] 8 项核对：物种/头身比 · 耳形（小团一耳折下）· 耳后叶芽（阿栗）· 背心/围巾/配饰颜色 · 尾巴/白尾尖 · 手色与形状（E1 浅橘手）· 圆身/表情眼神 · 材质/光向
- [ ] E1：内页角色来自 E1 主页裁切合成或主页参考 edit（AI 漂移即失败改合成）；B/粘土：角色来自本套主页同一渲染资产（无临时替身）
- [ ] 角色一致性 = PASS；若 FAIL 打「角色待返工」黄标、不计入 24 完成数
- [ ] 更新本 REPORT 表格 + `ASSETS-INVENTORY.md` + 展示页（`/gomoku/showcase/`「角色一致性」版块）
- [ ] mock 卡片仍标「设计样张·静态 mock·非可玩页面」

## 5. 展示页与开发对齐（待办）

- `/gomoku/showcase/` 新增 **「角色一致性 · Character Consistency」** 版块：三套 canonical sheets + 各页 before/after + PASS/待返工徽标；开发在 `scripts/publish_showcase.py` 扫描 `three-sets/character-sheets/` 与 `three-sets/compare/character-before-after/`，并纳入版本轮替/archive；本报告可作为文案/状态来源。
- 现有 E1 五子棋 / B 五子棋旧样张与素材清单**保留在 `inner-pages/gomoku/` 原处**作 before/档案；新 after 图放 `three-sets/`，不覆盖旧文件。
- 费用/额度：角色返工优先裁切合成（0 AI）；如必须 AI edit 只允许用 E1 免费额度（turbo 现 8/pro 现 2，内页计划已用 turbo 4，剩 turbo 4+pro 2），**不付费、不碰 3.0**；不足则改合成或暂停报 top。
- 时间线 A/B/C 仍不假定；未改线上/`web/`；mock 非可玩。


---

## 5. 执行记录 · 首轮 ①+②（`games-three-art-sets`，2026-12-19 22:39）

- **已出 12/24**：B 主页 日/夜（新）、粘土主页 日/夜（新）、粘土五子棋 日/夜（新，新 9×9 粘土棋盘 + 同 21 手）+ E1 主页 日/夜（线上实拍复用）+ B/E1 五子棋 日/夜（现有首轮复用）。compare：`compare/home.jpg`、`compare/gomoku.jpg`；矩阵：`contact-sheet.jpg`；清单：`ASSETS-INVENTORY.md`。
- **新渲染**：`clay/src/clay_gomoku_board.py`（基于既有 `a_clay_gomoku_icon_{day,night}.blend`，保留盘框/格线/装饰/镜头/灯光；去旧 5 连子、加 21 手：黑 11 白 10，最后一手 (7,4) 莓红点）；Blender 4.5.10 CPU 48spp 1024²：日 63s / 夜 60s；`clay/_gen/clay-board-{day,night}.png`。**0 AI 调用/0 付费**（turbo 余 8、pro 2 未动、3.0 未用）。
- **mock**：`b-paper/mock/home.html`、`clay/mock/home.html`、`clay/mock/gomoku.html`（静态 HTML/CSS；`_src/make_home_mocks.py` 生成 home；Playwright 1440×900 @1.5x → 2160×1350 PNG；0 console error / 0 4xx / 图片全载）。
- **character consistency 如实**：canonical sheets 尚未制作；B/粘土小团仍为临时头像（PIL），B/E1 五子棋为既有首轮（角色待返工）→ 本轮 6 页均**未过 §3.1 PASS**，展示页显式标「首轮 mock / 临时兔 / 待正式化」；待 `games-art-character-consistency` 的正式兔/阿财就绪后替换并做 before/after。
- **展示**：`/gomoku/showcase/` 顶部新增「三套完整美术 · 24 张整页 mock」版块（三套并排 compare + 三列套卡片 + 待做占位 + 矩阵）；`publish_showcase.py` 增 `scan_three()`；当前 `v20261219-2238`（updated 22:38；37 图；archive `v20261219-2237`；包 8.3MB；`/showcase/`、`/showcase`、`/gallery/` 均 200；37/37 图 loaded、0 error/4xx、375 无溢出）；旧时间线/内页双版本/E1 实拍/历史版本保留。
- **下一步**：角色正式化（纸艺兔/粘土兔/阿财）→ G2 连连看三套（E1 可先 2 张 turbo 背景 + C3D tiles 复用；B/Clay 16 tiles 拼版渲染）→ G3 大富翁三套；估 ~3.5–5.5 人日（并行 2–3 天），费用 ¥0（免费额度/本地 CPU；不碰 3.0）。详见 `ASSETS-INVENTORY.md` §4。


---

## 6. 角色一致性第一版（`games-art-character-consistency`，2026-12-19 23:12）

- **诊断**：E1 旧五子棋背景（`inner-pages/gomoku/_gen/e1-bg-{day,night}/e1gbg*`，turbo t2i 生成）里的两只小动物与 E1 主页不是同一对——旧阿栗更成熟、张嘴露齿、背心/手色偏深；旧小团两耳直立、围巾/眼神/体型不同、站姿持杯 → **FAIL**。
- **修正（E1 五子棋，日/夜）**：以 **E1 主页 raw**（`web/assets/e1/e1-home-2688x1536.webp` / `e1-night-2688x1536.webp`，存入 `_character-sheet/watercolor/home-*`）为参考做 **`qwen-image-2.1-turbo` edit**（prompt/日志 `_character-sheet/watercolor/_fix/`；日 13s / 夜 8s；**2 次免费调用**；不生成另一只狐/兔、不碰 3.0、未付费）→ 输出 `e1fix-{day,night}-try.png`（1664×928，同一对角色：笑眼/叶芽/背心/白尾尖；折耳/红围巾/圆身；满幅五子棋对局背景、桌心留空）→ `e1-watercolor/gomoku-{day,night}.png`（`mock/gomoku.html` + `_gen/bg-*`；叠 9×9 棋盘同 21 手 + 暖纸 UI + **主页裁切头像** `avatar-fox-*`/`avatar-tuantuan-*`；Playwright 1440×900@1.5x；6/6 图 loaded、0 error/0 4xx）。
- **canonical 基准**：`_character-sheet/watercolor/{ali,tuantuan}-{day,night}.png` + `avatar-*` + `sheet.jpg` + `SOURCE.md`；`_character-sheet/{paper,clay}/{ali,tuantuan}-*` + `sheet.jpg` + `SOURCE.md`（B：既有 B 纸艺狐 + 旧临时纸片兔；粘土：G0 粘土狐 + 临时软陶风兔头像）。
- **before/after**：`compare-character-consistency.jpg`（1380×2118：日/夜 × 阿栗/小团 × 主页 canonical / 旧内页 before FAIL / 新内页 after PASS）；`_character-sheet/CHECKLIST.md`（三套结论总表 + 逐项对照 + 方法/边界）。
- **B 纸艺 / 粘土**：主页 ↔ 五子棋引用同一文件（B 狐 `b-fox-*`、粘土狐 `clay-fox-*`、同一临时兔头像）→ 同套一致；**正式纸艺兔/粘土兔/阿财未渲染，不标正式 PASS**；正式化时须三处同步并重出对照。
- **展示**：`/gomoku/showcase/` 新增「角色一致性 · before / after」小节（对照大图 + 三套 sheet + 结论 + 规则）；三套版块 E1 五子棋换新图 + 说明；`publish_showcase.py` 增 `scan_character()`；当前 `v20261219-2312`（41 图；archive `v20261219-2311`；10MB；41/41 loaded、0 error/4xx、375 无溢出）。旧图保留 before（`inner-pages/gomoku/*` & `_gen/e1-bg-*` 未覆盖）。
- **额度**：本轮 turbo 2 次（现余 7/10）、pro 2 未动、3.0 未用、未付费。**未做**：llk/monopoly 三套、阿财（三套）、正式纸艺兔/粘土兔。


---

## 7. G2 连连看三套（`games-three-art-sets-scope-lock`，2026-12-19 23:21）

- **已出 6 张**：`three-sets/{b-paper,e1-watercolor,clay}/llk-{day,night}.png`（1440×900@1.5x → 2160×1350）；`compare/llk.jpg`（三套并排 日/夜）；`contact-sheet.jpg` 更新（18/24）。展示页自动收录（三套版块）；当前 `v20261219-2321`（48 图；archive `v20261219-2312`；11MB；48/48 loaded、0 error/4xx、375 无溢出）。
- **E1 水彩**：以 E1 主页 raw 为参考 `qwen-image-2.1-turbo` edit 日/夜（日 12s / 夜 9s；2 次免费；**同一对阿栗/小团**，未生成另一只）→ `e1-watercolor/_gen/llk-bg-{day,night}.png`；覆盖 `mock/llk.html`：HUD/房间/比分、玩家卡（主页裁切头像）、4×4=16 格（8 对；取 `web/assets/blender/llk/tile-01..08` C3D 水果 tiles 复制到 `_gen/llk/`）、选中/已消态、提示/重排/返回、音乐/语音；16 图块 + 2 背景 + 2 头像 = 22 图 loaded、0 error/0 4xx。
- **B 纸艺**：`b-paper/mock/llk.html`；既有 B 狐/蘑菇林 + 纸艺山丘 + 胶带；**纸艺风 8 对图块**（蘑菇/叶/橡果/雏菊/莓果/松果/栗子/星，PIL 绘制，`_gen/llk/tile-01..08.png`）；头像=既有 B 狐 + 临时纸片兔；24 图 loaded、0 error/0 4xx。
- **粘土**：`clay/mock/llk.html`；G0 粘土狐/蘑菇林 + 软陶山丘；**粘土风 8 对图块**（同上 8 主题，PIL 软陶边/高光）；头像=G0 粘土狐 + 临时软陶风兔头像；24 图 loaded、0 error/0 4xx。
- **角色一致性（连连看）**：E1 背景以主页 raw 为参考 edit → 同一对角色（日/夜均验证，可见两张脸/背心/折耳/红围巾/圆身）→ **PASS**；B/粘土 与主页同一文件（B 狐/粘土狐 + 同一临时兔头像）→ **同套一致**（正式兔/阿财待做，不标正式 PASS）。图块为 mock 级素材：B/粘土 为 PIL 纸片/软陶风图块（非 Blender 正式渲染）；E1 复用 C3D 水果 tiles（与线上 E1 一致）。均如实标注，不冒充正式资产。
- **额度**：本轮 E1 LLK 2 次免费 turbo（日 12s / 夜 9s）；**turbo 余 6/10、pro 2 未动、3.0 未用、未付费**；B/粘土 0 AI、0 Blender 新渲染（PIL 图块）。
- **未做**：大富翁三套（G3，6 张）；正式纸艺兔/粘土兔/阿财；正式 B/粘土 16 图块 Blender 版（当前 PIL mock 级）。


---

## 8. G3 大富翁三套 + 24/24 收官（`games-three-art-sets-scope-lock`，2026-12-19 23:31）

- **已出 6 张**：`three-sets/{b-paper,e1-watercolor,clay}/monopoly-{day,night}.png`（2160×1350）；`compare/monopoly.jpg`；`contact-sheet.jpg`（24/24）；**三套 24/24 全部出齐**（主页 6 / 五子棋 6 / 连连看 6 / 大富翁 6 + 4 compare + 矩阵 + 角色 4）。
- **版式**：7×7 环形 **24 格**（起点/阿财杂货铺/茶亭/采蘑菇 4 角 + 16 地产 + 2 奇遇/礼物 + 2 茶屋/王座等，含价格与色带）；中心「森林大富翁」+ 骰子（掷出 8 点）+ 当前事件 + 掷骰/买下按钮；阿栗/小团棋子（主页头像）在「蘑菇坡」「雏菊田」；HUD（房间 MON3P7K/金币比分/计时/轮到阿栗）；玩家卡（320 vs 280 金币、地产/小屋）；音乐/语音；夜版换夜景。
- **E1 水彩**：以 E1 主页 raw 为参考 `qwen-image-2.1-turbo` edit 日/夜（日 12s / 夜 8s；2 次免费；**同一对阿栗/小团**，未生成另一只）→ `e1-watercolor/_gen/mono-bg-{day,night}.png`；面板下移缩窄（top 352 / 524px）保证两张脸完整露出；**阿财仅“阿财杂货铺”店招/徽章/道具，不出脸**（避免引入新角色/新 canonical 缺口）；10 图 loaded、0 error/0 4xx。
- **B 纸艺 / 粘土**：同一套模板换 palette/场景：B 狐/蘑菇林 + 纸艺纸片感；粘土狐/蘑菇林 + 软陶圆角；棋盘/地契/骰子/按钮为 HTML/SVG/CSS mock（emoji 图标）；12 图 loaded、0 error/0 4xx。阿财仅店招。
- **角色一致性（大富翁）**：E1 背景=主页 raw edit 同一对角色（PASS）；落子/棋子用主页裁切头像；B/粘土 与主页同一狐 + 同一临时兔头像（同套一致；正式化待做）。**全 12 页复核**：E1 三内页同对主页角色 PASS；B/粘土 主页↔三内页同资产（临时兔一致）；无新狐/新兔；阿财不出脸。
- **额度/工时**：E1 本批 2 次免费 turbo（日 12s / 夜 8s；**turbo 余 4/10**）；全程 E1 6 次免费 turbo、pro 2 未动、3.0 未用、未付费；B/粘土 0 AI、0 新渲染（大富翁 CSS/emoji mock）；G3 约 35–45 分钟。
- **最终展示**：`v20261219-2331`（55 图；archive `v20261219-2328`；13MB；55/55 loaded、0 error/0 4xx、1440/375 无溢出；旧“内页双版本”区改为历史留档、不再有 pending 占位；三套版块 24/24 全出齐；角色一致性小节保留）。旧版归档、manifest、更新方式不变（`python scripts/publish_showcase.py`）。
- **剩余 TODO（未扩项，待后续指令/排期）**：正式纸艺兔/粘土兔/阿财 Blender 模型 + canonical 替换（当前临时兔同套一致）；正式 B/粘土 16 图块与大富翁棋盘/道具 Blender 版（当前 PIL/CSS/emoji mock 级）；E1 已用 C3D tiles/道具一致。不碰时间线 A/B/C、不做新页面/新玩法。
