# 游戏平台 · C 水彩手绘 3D 全量收尾清单（100%）

> taskId：`games-c-batch3-integration-2`（来源 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> 结项时间：2026-12-18 15:12（Asia/Shanghai）  
> 结论：**G2 Batch1（门面）+ Batch2（玩法元件）+ Batch3（氛围与细节）已全部集成、上线、回归与截图；C 风格全量 100% 收尾。** 玩法/规则/协议/SSE/WebRTC/语音/音乐/服务端逻辑全程未动；主题保持严格自动（无按钮、无 `?theme=`、无手动入口、无 localStorage 覆盖）。

## 1. 线上入口（15:12 复核全部 200）

| 入口 | URL | 状态 |
|---|---|---|
| 游戏主站（C 全量） | <https://wkeeli.cn/gomoku/> | 200，标题「联机小游戏」，service active、health ok（rooms 正常） |
| G2 Batch3 全量收官预览 | <https://wkeeli.cn/gomoku/blender-preview/g2-batch3/> | 200（3 sheets + 21 卡；手机可看、免登录、noindex） |
| G2 Batch2 预览 | <https://wkeeli.cn/gomoku/blender-preview/g2-batch2/> | 200（4 sheets + 43 卡） |
| G2 Batch1 预览 | <https://wkeeli.cn/gomoku/blender-preview/g2-batch1/> | 200（14 资产，2 sheets） |
| 总 gallery（三批入口） | <https://wkeeli.cn/gomoku/blender-preview/> | 200 |
| B3 联系表 | `.../g2-batch3/batch3/contact-sheet-{backgrounds,characters,ui}.png` | 均 200 image/png |

> 预览链接请带尾斜杠；无尾斜杠 `.../g2-batch3` 目前 404（server.py 只对 `/blender-preview/` 根补斜杠，未对子目录做；无斜杠 302 可列下次维护窗口，避免在线房间时重启 gomoku）。

## 2. 本次 Batch3 交付与集成（E1–E4 全做，dev2 21 资产）

- **E1 背景 8**：`backgrounds/bg_{home,gomoku,llk,monopoly}_{day,night}.png` 1600×1000 → WebP **69–137KB/张（≤150KB）**；按 `body[data-view]` 日/夜；**只加载当前页当前主题 1 张**（逐页断言，不载其它页）；首页 3D 增量 **+408KB ≤550KB**，线上整页桌面 **3106KB** / 手机 **3049KB**（<3.4MB）；无 JS 回退旧 `wash-day.svg`；中央低对比，不遮内容（四页线上实拍确认）。
- **E2 头像 5**：`avatar_{fox,deer,squirrel,bird,bear}.webp` 192（12–13KB，≤20KB）；**deer→首页页脚**（替换 char-deer.svg）、**squirrel→音乐条左上**、**bird→语音浮窗右上**（旧 SVG 保留）；`avatar_fox` / `avatar_bear` 备用（分享/标题/空态/细节，不强行塞入）。
- **E3 char_fox**：`characters/fox-{day,night}.webp` 384×336 **31.7 / 30.9KB**（≤55KB）；日版作 `og:image` 分享图（含 og:title/description），不替换 Batch1 C hero；夜版备用/空态。
- **E4 favicon + UI**：`favicon_fox` → `favicon-32.png` 1.0KB + `favicon-180.png` 23.5KB（**PNG 合计 24.5KB ≤30KB**）+ `favicon-192.webp` 10.0KB + `favicon-512.webp` 31.0KB；`index.html` 用 32/192/180 + alternate 旧 svg；`web/favicon.svg` 保留。UI 5 件全部启用：`ui_deco_title`→首页标题月牙（仅首页，避免叠对局页背景灯笼/果树）、`ui_music_note`→音乐条标题左侧音符、`ui_voice_mic`→语音主按钮话筒（文字/aria/状态/静音按钮 SVG/语音逻辑保留）、`ui_loading_mushroom`→LLK/大富翁空容器加载态、`ui_panel_paper`→大富翁地产详情日间纸牌面板（夜间保持深色卡保证对比）。**只换图/背景，JS 功能/文案/id/逻辑未改**。
- **Batch3 候选落地**：
  - `property-card`（地契卡）**已启用**：大富翁购买面板背景（日/夜；夜间标题/价格/备注改暖白，UI/E2E/截图通过）。
  - `board-blank` **回退已启用**：完整网格盘加载失败时自动用 blank 盘 + Canvas 网格/外框/星位；`tests/test_board_fallback.py` 线上注入 **7 PASS**；正常路径仍用完整 C 棋盘。
  - Batch2 微调（night board 云纹降档 / `mono_house` 简化 / `token-black` 小狐）**未交付**，按要求保持上线版不变。
- 构建：`tests/build_blender_assets.py` **77 文件 / missing 0 / failed 0**（Batch1+2+3）；`tests/build_favicon.py` 生成 favicon；Batch3 报告/联系表/manifest/sha（137/137）/下采样/脚本已入仓（1600 原图与 blends 本机+远端留档，gitignored）。

## 3. 回归结果（全绿）

| 检查 | 结果 | 说明 |
|---|---|---|
| 线上 `test_forest_ui.py --base` | **316 PASS** | 原 228 + 84 Batch3 断言；桌面+手机、日/夜、背景只载当前页/主题、头像/装饰/favicon/话筒、property-card、blank fallback、CSP、375 |
| 线上 `test_e2e.py --base` | **66 PASS** | 三游戏全流程/悔棋/五连/提示消除/掷骰买地/轮次/刷新座位/移动端/无 console error；本次音乐亦成功缓冲 |
| 线上 `test_board_fallback.py --base` | **7 PASS** | 拦截完整盘 → blank + Canvas 网格；无其它错误 |
| `test_theme.py`（本地） | **47 PASS** | 严格自动主题/无按钮/无 `?theme=`/无 localStorage/跨阈值/刷新/无 JS 仍旧 wash-day |
| `test_g2_preview.py` | **35 PASS** | G2 Batch1 预览 |
| `test_blender_preview.py` | **34 PASS** | gallery 76 引用 / 70 PNG（三批入口） |
| `test_g2_batch2_preview.py` | **57 PASS** | G2 Batch2 预览 |
| `test_g2_batch3_preview.py` | **53 PASS** | G2 Batch3 预览（42 引用全 200；桌面/手机 24/24 图；无溢出/错误/外链） |
| API / 大富翁单元 | 130 / 63（早前基线） | 本轮未改服务端/规则逻辑 |

- 首页性能（线上 UI 实测）：桌面 52 资源 / **3106KB** / DCL 646ms / load 3477ms；手机 52 资源 / **3049KB** / DCL 2095ms / load 3181ms；均 <3.4MB；2D 基线 2698KB → 3D 增量桌面 **+408KB ≤550KB**；首页只加载 home 当前主题背景（不载 gomoku/llk/monopoly 背景）。
- 部署安全（见 §4）：未重启 gomoku；`web/index.html` 线上 sha `e689ceeb…` 与本地一致；game/g2-batch1/g2-batch2 预览 sha 前后不变；无根路径误落。

## 4. 部署 / 回滚 / 提交

- **Batch3 主站包**：`gomoku-c-batch3-20261218-145248.tar.gz`（2.6MB；sha256 `4974b16407aaca36238fc22d577905bac61e8f9278e9cef5b9e8febdaef5edd8`；96 条目全部 `web/` 前缀；含 index/app.js/assets，不含 preview/server.py）。
- **Batch3 预览包**：`g2-batch3-preview-20261218-150103.tar.gz`（9.83MB；sha256 `939cb39daf520ecc1690a308ea2e77f3f503e7aa1ab2faaa716a5a24af8ee358`；48 条目全部 `blender-preview/` 前缀）；staging 解压、只拷 preview、`GAME_INDEX_UNCHANGED` / `PREV_PREVIEWS_UNCHANGED`；旧 gallery 备份 `/opt/gomoku/blender-preview-index.bak-before-g2b3-20261218-150103`。
- **回滚链**：`/opt/gomoku/backup-web-before-batch3-20261218-145248.tar.gz`（→ Batch2 C 静态）→ `backup-web-before-batch2-20261218-1401.tar.gz`（→ Batch1 C）→ `backup-before-c-integration-20261218-082854.tar.gz`（sha `6913a096…`，→ 2D 全量）；tags `c-style-batch1-20261218`、`pre-c-integration-20261218`；旧 SVG/wash/favicon 均保留可回退。
- **提交（全部已 push，工作区干净）**：`115068f`（Batch3 全量收尾上线）、`1443894`（prep：board-blank/property-card/预案）、`b6e1b86`（测试/映射）、`6a2ff06` / `315d244` / `c605971` / `fdc1c3d` / `b5e4462`（Batch2 与预览）、`400accc` / `58c37e9` / `d49c698` / `8657c5f`（Batch1 与预览）。
- **截图**：`docs/screenshots/c-3d/batch1/`、`batch2/`、`batch3/`（各 16 张线上实拍：4 页×日/夜×1440×900/375 整页）；`docs/screenshots/live-20261218/`（gallery、G2 预览 mobile/desktop/cards）；旧 2D `docs/screenshots/forest/`；prep 实拍 `batch3-prep/`（blank 回退、property-card 试验）。
- **文档**：`BLENDER-INTEGRATION-MAP.md`（§9 Batch1、§10 预览、§11 预案、§12 事故、§13 Batch2、§14 Batch2 预览、§15 Batch3+收尾）、`FAIRYTALE-IMPLEMENTATION.md` §9.6–9.12、`BLENDER-BATCH3-PLAN.md`、`BLENDER-ASSET-SPEC.md`、`README`、`docs/design/blender-samples/README-PLATFORM.md`、三批预览页与总 gallery、Batch 报告/清单。

## 5. 剩余已知弱点（不阻断；按报告记录，不再改）

**Batch3（E）**
- `bg_home` 蝴蝶略小；`bg_gomoku` 纸灯造型偏蛋形、较朴素；日版纸面水彩颗粒/云纹可见（作为纸感）；llk/monopoly 中央完全留空、四角装饰丰富但不抢。
- 头像：鹿角偏细；松鼠尾尖略被右耳遮；鸟胸前留白略多。
- `char_fox` 左右留边 7.8–8.1%（贴近 8% 下限，略紧）；蝴蝶略大；夜版为备用。
- `deco_title` 叶枝左半被月牙遮、上下留白 26%；`panel_paper` 24px 细边丢失；其余 64px 清晰。
- `avatar_fox`/`avatar_bear` 当前备用；`char_fox` 日版作 OG 分享图、不替换 C hero（hero 自带场景更完整）；夜版备用。
- `ui_leaf_sprig/flower/mushroom/butterfly/raccoon_peek` 预案旧命名未渲染，已按实际交付 5 件映射启用；无需补。

**Batch2（已上线，保留现状）**
- 浣熊夜偏亮月色、内耳偏金；LLK 苹果/橘/柠檬高光块偏大、西瓜偏扁、桃似苹果、栗偏水滴；五子棋日盘斑块略明显；token 黑白均为兔脸徽；`mono_house` 32px 细节略密。
- `property-card` 已启用；`board-blank` 已启用回退；微调（night board 云纹降档、mono_house 简化、token-black 改小狐狸）**未做**，默认保持 Batch2 上线版。

**Batch1（已上线）**
- owl 上下留边 7.5%（略低于 8%）；bunny 夜版偏暖/高光略亮；`avatar_owl/bunny/raccoon` 备用（页头用立绘）。

**其它**
- 预览 URL 需带尾斜杠（无斜杠子目录 404 为已知小项，未为它重启服务）；音频实际出声依赖第三方外链（E2E 条件跳过属网络问题）；G2 预览未登录公开、noindex；dev2 已由 source StopDesktop 停机（Batch3 为最后一轮）。

## 6. 100% 收尾核对表
- [x] Batch1 门面（hero/三卡图标/owl/bunny；tag/备份）
- [x] Batch2 玩法元件（raccoon/LLK16/五子棋盘棋子/大富翁全套/盘底/地契卡/blank）
- [x] Batch3 氛围与细节（4 页背景/5 头像/char_fox/favicon/UI 5 件）
- [x] property-card 启用、board-blank 回退启用（注入测试）
- [x] 严格自动主题/无按钮/无手动入口；玩法/协议/语音/音乐/服务端未动
- [x] 线上回归：UI 316 / E2E 66 / theme 47 / board-fallback 7 / 预览 35+34+57+53
- [x] 首屏预算：首页线上 3106KB（桌面）/3049KB（手机）；3D 增量 +408KB；只载当前页当前主题背景
- [x] 预览：G2 Batch1/2/3 + gallery 全 200；Batch3 预览同加固流程上线
- [x] 截图：3 批 ×16 张线上实拍 + 预览实拍
- [x] 文档/README/报告/清单/回滚/提交全部同步；工作区干净
- [x] dev2 已 Stopped；Batch3 为最后一轮，无 Batch4

**游戏平台 C 水彩手绘 3D：100% 收尾完成。**
