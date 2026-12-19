# 三套完整美术 · 素材清单 / 工时 / 费用（首轮 ①+② · taskId `games-three-art-sets`）

> 2026-12-19 · 交付口径：**日/夜整页设计 mock + 素材清单**（静态，非可玩页面；真接页面另估）；不碰线上/主站、不录屏/不碰桌面。统一公网展示：**https://wkeeli.cn/gomoku/showcase/**（轮替归档；当前 `v20261219-2238`）。
> 已有 E1/B 五子棋样张、E1 主页线上实拍、E1 时间线 8 张、G0 sheets 全部保留；新输出在 `three-sets/`，不覆盖旧图。

## 1. 本轮首轮已出：24 张矩阵 **12/24**（三套主页 + 三套五子棋齐）
| 套 | 主页 日/夜 | 五子棋 日/夜 | 连连看 日/夜 | 大富翁 日/夜 |
|---|---|---|---|---|
| **B 纸艺版** | **新做 2**（`b-paper/home-{day,night}.png`） | 现有首轮复用 2（`b-paper/gomoku-*` ← `inner-pages/gomoku/b-gomoku-*`） | 待做 G2 | 待做 G3 |
| **E1 水彩版** | **复用线上实拍 2**（`e1-watercolor/home-*` ← `docs/screenshots/e1-live/home-*-desktop-1440.png`） | 现有首轮复用 2（`e1-watercolor/gomoku-*` ← `inner-pages/gomoku/e1-gomoku-*`） | 待做 G2 | 待做 G3 |
| **粘土版** | **新做 2**（`clay/home-{day,night}.png`） | **新做 2**（`clay/gomoku-{day,night}.png`；新 9×9 棋盘） | 待做 G2 | 待做 G3 |
| 合计 | 6/6 | 6/6 | 0/6 | 0/6 |

- 整页 mock：1440×900 设计 @1.5x → **2160×1350 PNG**（展示页自动转 WebP ≤1280）；源码 `b-paper/mock/home.html`、`clay/mock/home.html`、`clay/mock/gomoku.html`；生成器 `_src/make_home_mocks.py`；粘土棋盘 `clay/src/clay_gomoku_board.py`。
- **compare**：`compare/home.jpg`、`compare/gomoku.jpg`（三套并排 日/夜，2084×1116）；`contact-sheet.jpg`（24 矩阵，首轮 12/24）。
- **展示页**：已在 `/gomoku/showcase/` 顶部新增「三套完整美术 · 24 张整页 mock（首轮 12/24）」版块：三套并排对比 + 三列套卡片（各 4 页，日/夜缩略/占位）+ 矩阵 + 角色一致性/口径声明；自动扫描 `three-sets/<b-paper|e1-watercolor|clay>/<page>-{day,night}.png`；旧功能（时间线、内页双版本、E1 实拍、历史版本）保留。

## 2. 本轮新做 / 复用 / 费用（**0 AI 调用、0 付费**）
| 项 | 内容 | 张数/耗时 | 费用 |
|---|---|---|---|
| 粘土 9×9 棋盘+黑白子（新） | 复用 `a_clay_gomoku_icon_{day,night}.blend`（保留粘土盘框/格线/花星/镜头/灯光）；移除旧 5 连子，加入 **21 手同一棋局**（与 B/E1 gomoku 同落点，最后一手黑 (7,4) 莓红点）；Blender 4.5.10 本机 CPU，48spp，1024² RGBA；日 63s / 夜 60s → `clay/_gen/clay-board-{day,night}.png`；脚本 `clay/src/clay_gomoku_board.py` | 2 渲染 ~2min | ¥0（本地 CPU） |
| 粘土 主页 2 张（新） | HTML/CSS mock（`clay/mock/home.html`）：粘土软陶棚拍底色 + 粘土狐（复用 G0 `a_clay_fox_*`）+ 粘土蘑菇林（复用 G0）+ 新粘土 9×9 棋盘（复用本轮棋盘，作主视觉/五子棋图标）+ 小团临时软陶风头像（PIL 合成）；三游戏/入房/音乐条/日·夜 | 2 张 → PNG | ¥0 |
| 粘土 五子棋页 2 张（新） | `clay/mock/gomoku.html`：粘土棋盘（新渲染）+ 粘土狐（复用 G0）+ 粘土蘑菇林（复用 G0）+ 粘土狐/临时兔头像 + 暖粘土 UI（HUD/玩家卡/悔棋认输返回/音乐/语音）；同 21 手棋局；日/夜 | 2 张 → PNG | ¥0 |
| B 纸艺 主页 2 张（新） | `b-paper/mock/home.html`：纸山丘/胶带/纸艺狐/纸艺蘑菇林/纸艺 9×9 棋盘（复用 `inner-pages/gomoku/_gen/b-board`）+ 纸艺五子棋图标（复用既有 512）+ 临时纸片兔头像 + 暖纸 UI；日/夜 | 2 张 → PNG | ¥0 |
| E1 水彩 主页 2 张（复用） | 直接复制 E1 线上实拍 `docs/screenshots/e1-live/home-{day,night}-desktop-1440.png` → `e1-watercolor/home-*`（唯一已上线实拍，标注） | 0 新做 | ¥0 |
| E1/B 五子棋 4 张（复用） | 现有 `inner-pages/gomoku/{b,e1}-gomoku-*` 复制到 `three-sets/{b-paper,e1-watercolor}/gomoku-*`（保留原件） | 0 新做 | ¥0 |
| 头像 | 粘土狐：G0 粘土狐裁切（复用）；B 狐：既有纸艺狐裁切（复用）；**B 兔：旧临时纸片兔（PIL）**；**粘土兔：临时软陶风头像（PIL 合成）** | 4 张头像 | ¥0 |
| 图标占位 | 主页里 连连看/大富翁 小图标为 emoji/CSS 占位（非正式资产） | — | — |

**AI 额度**：本轮 **0 次调用**；turbo 仍余 8 / pro 2（未动，3.0 未用）；无 Arrearage/无付费。Blender 本机 4.5.10（`桌面\tools\blender-4.5.10-windows-x64`）；本轮 CPU 渲染合计 ~123s（仅粘土棋盘 2 张）；其余为 HTML/CSS + Playwright 截图。

## 3. 与角色一致性硬门槛（PLAN §3.1）对齐 —— **如实：首轮未过，不冒充 PASS**
- **E1 水彩**：主页 2 张 = 线上 E1 实拍（canonical 来源）；五子棋 2 张 = 既有首轮样张（此前已标注角色与 E1 主页不一致，**待返工**）；canonical sheet 尚未裁切落盘（另一任务 `games-art-character-consistency` 负责）。
- **B 纸艺**：阿栗 = 既有 B 纸艺狐（canonical 候选）；小团 = **旧临时 PIL 纸片兔**（PLAN 明确“临时兔作废”，正式 B 纸艺兔尚未渲染）→ 主页 + 五子棋均**未过**。
- **粘土**：阿栗 = 既有 G0 粘土狐；小团 = **本轮临时软陶风 PIL 头像**（正式粘土兔 Blender 模型未做）→ 主页 + 五子棋均**未过**。
- 展示页已对 B/粘土注明「首轮 mock / 临时兔 / 角色一致性待正式化，不冒充 PASS」；待 `games-art-character-consistency` 的正式粘土兔/纸艺兔（+阿财）就绪后替换头像/主页/五子棋并做 before/after 对照。
- 首页游戏图标（LLK/大富翁）只是 emoji/纸片/CSS 占位；不是正式资产。

## 4. 剩余 12 张 + 角色资产：待做 & 估
| 批次 | 内容 | 估新增输出 | 人日（样张级） | 费用 |
|---|---|---|---|---|
| **G2 连连看 ×3 套** | E1：turbo 2 张无角色背景（免费）+ 小团用 E1 主页裁切合成 + 复用 C3D 16 水果 tiles/图标；B：16 纸艺图块（日/夜拼版渲染→切片）+ 纸艺 UI；粘土：16 粘土图块（日/夜拼版渲染→切片）+ 粘土 UI | E1 2 AI + B 2 渲染 + Clay 2 渲染 + 6 页 mock | ~1.25–2 人日 | E1 ¥0（免费 turbo 内）；B/Clay ¥0 CPU |
| **G3 大富翁 ×3 套** | E1：turbo 2 背景（免费）+ 复用 C3D dice/house/token/6 icons + 阿财（水彩 canonical 需先定）；B：纸艺阿财（新）+ 棋盘底/地契/骰子/房屋等拼版渲染；粘土：粘土阿财（新）+ 棋盘/道具拼版渲染 | E1 2 AI + B/Clay 各 2–4 渲染 + 6 页 mock | ~1.75–2.5 人日 | E1 ¥0（免费内）；B/Clay ¥0 CPU |
| **角色正式化（跨批前置）** | 正式纸艺兔、粘土兔（+阿财）Blender 渲染；canonical sheets/before-after；替换临时头像并重截 B/clay home+gomoku；E1/B 五子棋角色返工 | 约 6–12 渲染/裁切 + 对照 | ~0.5–1 人日 | ¥0 |
| 合计剩余 | 12 张 mock + 角色正式化 | ~18–24 渲染/AI 素材 | **~3.5–5.5 人日**（2 线并行约 2–3 天） | **¥0–0**（全部免费额度/本地 CPU；不碰 3.0/不付费） |

- 顺序：先角色正式化（纸艺兔/粘土兔 + 阿财）→ G2 连连看三套 → G3 大富翁三套；每批 ≤ 完成即更新 showcase（自动轮替 + 归档）。
- 若 top 要求“先看更多风格”可先出 G2 的 E1 连连看（仅需免费 turbo 2 背景 + 复用 C3D 16 tiles）；B/Clay 图块需本机渲染（每套 2 张拼版 ~45–90s/张 + 切片工时）。

## 5. 文件
- 输出：`three-sets/b-paper/{home,gomoku}-{day,night}.png`；`three-sets/e1-watercolor/{home,gomoku}-{day,night}.png`；`three-sets/clay/{home,gomoku}-{day,night}.png`；`three-sets/compare/{home,gomoku}.jpg`；`three-sets/contact-sheet.jpg`。
- 源：`three-sets/_src/make_home_mocks.py`、`three-sets/b-paper/mock/home.html`、`three-sets/clay/mock/{home,gomoku}.html`、`three-sets/clay/src/clay_gomoku_board.py`、`three-sets/clay/_gen/clay-board-*.png`、`three-sets/clay/_gen/assets/*`、`three-sets/b-paper/_gen/assets/*`。
- 展示：`web/showcase/`（v20261219-2238；37 图；archive `v20261219-2237`）；`scripts/publish_showcase.py` 新增三套扫描；`docs/SHOWCASE.md`。
- 原 `PLAN.md`（`games-three-sets-design`/`games-art-character-consistency`）与本清单/`REPORT.md` 一起为准；旧文件/旧图未覆盖。


---

## 6. 角色一致性修正（`games-art-character-consistency`，2026-12-19 23:12）

- **E1 水彩五子棋（日/夜）重做**：以 E1 主页 raw 为参考的 **qwen-image-2.1-turbo edit 2 次**（日 13s / 夜 8s；免费；未付费；**turbo 余 7/10、pro 2 未动、3.0 未用**）→ 背景 1664×928 保留同一对主页角色 → HTML 叠 9×9 棋盘（同 21 手）+ 暖纸 UI + 主页裁切头像 → `e1-watercolor/gomoku-{day,night}.png`（2160×1350）；旧图留档 before。
- **canonical**：`_character-sheet/{watercolor,paper,clay}/`（`ali-*`、`tuantuan-*`、`avatar-*`（watercolor）、`sheet.jpg`、`SOURCE.md`）；`compare-character-consistency.jpg`；`_character-sheet/CHECKLIST.md`。工作源/raw/prompts/logs：`watercolor/_fix/`（prompt+log 进 git；raw/输出大图按 `.gitignore` 本地保留）。
- **B 纸艺 / 粘土**：主页↔五子棋同一文件（同 B 狐/粘土狐 + 同一临时兔头像）→ 同套一致；正式兔/阿财仍待做（不计正式 PASS）。**未新增渲染**。
- **展示**：当前 `v20261219-2312`（41 图；+角色对照 1 + 三套 sheet 3；archive `v20261219-2311`；包 10MB）；状态/清单/费用已同步 `REPORT.md §6`、`PLAN.md` 执行状态、`_character-sheet/CHECKLIST.md`。


---

## 7. G2 连连看三套（2026-12-19 23:21）

- **输出**：`three-sets/{b-paper,e1-watercolor,clay}/llk-{day,night}.png`（6 张，2160×1350）；`compare/llk.jpg`；`contact-sheet.jpg`（18/24）；展示 `v20261219-2321`（48 图；archive `v20261219-2312`；11MB）。
- **E1**：2 次 `qwen-image-2.1-turbo` edit（以 E1 主页 raw 日/夜为参考；同一对角色；日 12s / 夜 9s；免费）→ `e1-watercolor/_gen/llk-bg-{day,night}.png`；复用 `web/assets/blender/llk/tile-01..08.webp` → `_gen/llk/tile-*.png`（8 对，16 格）；`mock/llk.html`；头像=主页 `avatar-fox-*`/`avatar-tuantuan-*`；**22 图 loaded、0 error/0 4xx**。
- **B 纸艺**：`b-paper/mock/llk.html`；既有 B 狐/蘑菇林；**纸艺风 8 对图块**（PIL，`_gen/llk/tile-01..08.png`；非 Blender 正式资产）；临时纸片兔头像；**24 图 loaded**。
- **粘土**：`clay/mock/llk.html`；G0 粘土狐/蘑菇林；**粘土风 8 对图块**（PIL，`_gen/llk/tile-01..08.png`）；临时软陶风兔头像；**24 图 loaded**。
- **角色一致性**：E1 连连看=主页 raw edit 同对角色（PASS）；B/粘土=同套同一狐/兔（临时兔；正式化待做）；见 `_character-sheet/CHECKLIST.md §5`。
- **费用/工时**：E1 2 次免费 turbo（turbo 余 6/10；pro 2 未动；3.0 未用；¥0）；B/粘土 0 AI、0 CPU 渲染（PIL 图块）；本轮约 30–40 分钟。
- **待做**：大富翁三套 6 张（G3）；正式兔/阿财；正式图块 Blender 版（当前 mock 级）；详见 §4 更新（剩余 6 张 + 正式化 ~2–3 人日）。


---

## 8. G3 大富翁三套 + 24/24 收官（2026-12-19 23:31）

- **输出**：`three-sets/{b-paper,e1-watercolor,clay}/monopoly-{day,night}.png`（6 张，2160×1350）；`compare/monopoly.jpg`；`contact-sheet.jpg`（24/24）；展示 `v20261219-2331`（55 图；archive `v20261219-2328`；13MB）。
- **E1**：2 次 `qwen-image-2.1-turbo` edit（以 E1 主页 raw 日/夜为参考；同一对角色；日 12s / 夜 8s；免费）→ `e1-watercolor/_gen/mono-bg-{day,night}.png`；`mock/monopoly.html`；7×7 环形 24 格（4 角 + 16 地产 + 4 特殊）；阿财仅店招/徽章不出脸；**10 图 loaded、0 error/0 4xx**。
- **B 纸艺 / 粘土**：`mock/monopoly.html`；既有狐/蘑菇林 + CSS/emoji 棋盘（24 格）+ 软陶/纸艺 palette；**12 图 loaded、0 error/0 4xx**；0 AI、0 新渲染（mock 级，非 Blender 正式棋盘）。
- **费用**：E1 本批 2 次免费 turbo → **余 4/10**；全程 6 次免费（五子棋 2 + 连连看 2 + 大富翁 2）、pro 2 未动、3.0 未用、未付费；B/粘土 0 AI（PIL/CSS 图块与棋盘）。
- **角色**：E1 大富翁=主页 raw edit 同一对（PASS）；B/粘土=同套同一狐/临时兔（一致；正式化待做）；阿财不出脸 → 无新角色。CHECKLIST §6。
- **24/24 完成核对**：`three-sets/{b-paper,e1-watercolor,clay}/{home,gomoku,llk,monopoly}-{day,night}.png` 各齐（12 页 ×2=24）；compare 4 张；contact 1；character 4；manifest `three.pages_ready=12/12`、`three.images=29`、`total=55`。
- **待做（正式化/后续）**：正式纸艺兔/粘土兔/阿财 Blender 模型与替换；正式 B/粘土 图块/棋盘 Blender 版（当前 mock 级）；预估 ~1.5–2.5 人日（¥0 本地 CPU；不含新玩法/页面）。不碰时间线 A/B/C。
