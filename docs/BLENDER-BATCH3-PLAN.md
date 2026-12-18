# Batch3（E）集成预案 · 背景 / 头像 / char_fox / favicon·UI 装饰

> taskId：`games-c-batch3-integration`（来源 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> 状态：**已完成并全量上线（2026-12-18 15:05）**；本文件为到货前预案（保留作记录），实际交付/集成/部署/测试/收尾以 `docs/BLENDER-INTEGRATION-MAP.md` §15 与 `docs/FAIRYTALE-IMPLEMENTATION.md` §9.12 为准。实际 UI 命名与预案差异：交付 `ui_deco_title/ui_loading_mushroom/ui_music_note/ui_panel_paper/ui_voice_mic`（预案中的 leaf_sprig/flower/mushroom/butterfly/raccoon_peek 未渲染，已按实际映射）。  
> 相关：`docs/BLENDER-ASSET-SPEC.md` §2.1/§2.2/§2.7、`docs/BLENDER-INTEGRATION-MAP.md` §11/§13.6/§14.2、`docs/FAIRYTALE-IMPLEMENTATION.md` §9.11。

## 0. 到货清单（预期命名；以 dev2 manifest 为准，到货后核对）

| 批次 | 源（`out/final/c_watercolor/` 下） | 运行时 WebP | 预算 |
|---|---|---|---|
| E1 背景 4 页日/夜 | `backgrounds/bg_{home,gomoku,llk,monopoly}_{day,night}.png` 1600×1000 不透明 | `backgrounds/{home,gomoku,llk,monopoly}-{day,night}.webp` 1600×1000 RGB | **≤150KB/张**（4 页×2 张；当前只加载当前页当前主题 1 张） |
| E2 头像 5 | `characters/avatar_{deer,squirrel,bird,fox,bear}.png` 512（共用/可选夜版） | `avatars/{deer,squirrel,bird,fox,bear}.webp` 192×192 RGBA | ≤20KB/张 |
| E3 立绘 | `characters/char_fox_{day,night}.png` 1024×896 透明 | `characters/fox-{day,night}.webp` 384×336 RGBA | ≤55KB/张 |
| E4 favicon / UI 装饰 | `favicon/favicon_fox_*` + `ui/ui_{leaf_sprig,flower,mushroom,butterfly,...}.png` | `favicon/*`（32/180/192/512）+ `ui/{leaf-sprig,flower,mushroom,butterfly,...}.webp`（128/256） | favicon 总 ≤30KB；UI 小物 ≤12KB/张（raccoon_peek 类 ≤25KB） |
| 可选微调（Batch3 候选） | `gomoku/gomoku_board_*`（若重出降 mottle）、`monopoly/mono_house.png`、`monopoly/mono_token_black.png`（若换小狐） | 同名 WebP 重建 | 沿用 Batch2 预算 |

> 到货先核对 manifest/尺寸/透明底/文件命名；E1 背景建议 1600×1000（允许 q72–78 自动压低，必要时 1440×900 或 q≤70 以 ≤150KB）；所有运行时 WebP 不提交 1024 原图（原图本机/远端留档，preview 只放缩略/sheet）。

## 1. 改动点（到货即执行）

### 1.1 四页场景背景（`body[data-view]`；低对比、只载当前页当前主题）
- **钩子**：`web/index.html` 的 `<div class="forest-bg"><div class="forest-wash"></div>…`（`forest.css` L314）；`body[data-view]` 由 `app.js` 的 `showHome()`/`enterRoom()` 设置（初始 HTML 无 data-view，无 JS 仍回退旧 `wash-day.svg` → `test_theme` 无 JS 测试不变）。
- **CSS（`blender.css` 末尾追加）**：
  ```css
  body[data-view="home"] .forest-wash { background-image: url("backgrounds/home-day.webp"); }
  body[data-view="gomoku"] .forest-wash { background-image: url("backgrounds/gomoku-day.webp"); }
  body[data-view="lianliankan"] .forest-wash { background-image: url("backgrounds/llk-day.webp"); }
  body[data-view="monopoly"] .forest-wash { background-image: url("backgrounds/monopoly-day.webp"); }
  body[data-view] .forest-wash { mix-blend-mode: normal; opacity: .9; background-size: cover; background-position: center; }
  html[data-theme="dark"] body[data-view="home"] .forest-wash { background-image: url("backgrounds/home-night.webp"); }
  … gomoku/llk/monopoly night …
  ```
  - 保留 `.forest-grain`/`.forest-fiber` 纸纹叠层；若午后/夜间文字对比不足，降低 `.forest-wash` 透明度到 .7–.8 或叠加 `body[data-view] .forest-bg::after` 轻微奶油/墨绿蒙层（仅表现层）；**先截图检查首页标题/卡片/页脚、三对局页文字/棋盘/LLK/大富翁可读性再定**。
  - **首屏不加载多页背景**：CSS 选择器只匹配当前 `data-view`；需在 UI 测试/资源列表断言：首页只请求 `backgrounds/home-{day}.webp`（夜切后 `home-night`），不请求 gomoku/llk/monopoly；各游戏页只请求自己的 `-day`/`-night`。切日夜时支持 `html[data-theme]` 新图加载（已有 `theme-init` 首屏同步）。
  - 性能：首页为 50 资源/2930KB（Batch2 实测）→ +1 张背景 ≤150KB ≈ ≤3080KB（仍 <3400KB；3D 增量 ≤550KB 口径需复测：2D 基线 2698 + Batch1 230 + bg ≤150 = ≤378KB）；若首页 >3400KB 或增量 >550KB，降背景尺寸/质量或改用 1440×900。
- **回滚**：删/注释 `blender.css` 背景段即回到旧 SVG wash；不改 HTML/JS；背景资源可保留。

### 1.2 头像（deer/squirrel/bird/fox/bear）
- **deer**：`index.html` L209 `<img class="fh-deer" src="assets/forest/char-deer.svg" width="42" height="42" alt="" aria-hidden="true">` → `src="assets/blender/avatars/deer.webp"`（保留尺寸/alt/aria；旧 SVG 留档）。若 dev2 提供夜版则改用 CSS/`<picture>`；当前 spec 为共用。
- **squirrel**：`blender.css` 覆盖 `.music-bar::before { background-image: url("avatars/squirrel.webp"); }`（原 `forest.css` 用 `assets/forest/char-squirrel.svg`；保留尺寸/定位/`title`/`aria`；音乐逻辑不动）。
- **bird**：`blender.css` 覆盖 `.voice-widget::before { background-image: url("avatars/bird.webp"); }`（原 `char-bird.svg`；语音逻辑不动）。
- **fox**：favicon 备选；另可用于标题/页脚小点缀或 `share/空态`（若无合适槽位则构建备用并在文档说明，不强行塞入影响布局；可把 `.fh-art-caption` 前小装饰或 `head` 的 apple-touch-icon 用 `avatar-fox.webp`）。
- **bear**：大富翁页小跟班/装饰（P2）；可作 `.mono-buy` 或 `mono-cash` 旁小图（若无安全槽位则备用，不强行塞）。
- **校验**：`test_forest_ui` 新增 `.fh-deer`/`.music-bar::before`/`.voice-widget::before` 计算背景含 `avatars/{deer,squirrel,bird}.webp`；图片自然宽高>0；不改按钮/aria/音乐语音行为；E2E 音乐/语音部分仍过（外链音乐第三方跳过属正常）。

### 1.3 `char_fox` 立绘（日/夜）
- 构建 `characters/fox-{day,night}.webp`（384×336 ≤55KB）。
- 使用位（不抢 hero）：① 首页空态/分享备用（hero 已含 C 狐狸场景）；② 可作 `.fh-art-caption` 或页脚小点缀（若 dev2 无明确槽位）；③ 作为 `og:image`/备用 favicon 来源无需运行时。**不替换已上线 Batch1 C hero**（hero 1:1 场景更完整）。在文档写明：已构建、用于备用/空态；若选用 CSS 小图，测试其是否影响布局/性能。
- 校验：资源 200/尺寸、无横向溢出、不新增首屏大图请求（若未使用则不请求）。

### 1.4 favicon / UI 装饰
- **favicon**：把 `favicon_fox` 转 32×32 / 180×180 / 192×192 / 512×512 PNG（或 WebP 可用则 WebP；总 ≤30KB；32px 清晰）；`index.html` head 加：
  ```html
  <link rel="icon" href="assets/blender/favicon/favicon-32.png" type="image/png" sizes="32x32">
  <link rel="icon" href="assets/blender/favicon/favicon-192.png" type="image/png" sizes="192x192">
  <link rel="apple-touch-icon" href="assets/blender/favicon/favicon-180.png">
  ```
  可保留 `favicon.svg` 作旧预览/gallery 用；`web/favicon.svg` 保留回退；不删旧文件。校验：head 有 PNG 引用、文件 200、无 404/console error（E2E 忽略 favicon 错误的逻辑仍保留）。
- **UI 装饰**（按实际交付物；无则不硬造）：`ui_leaf_sprig`（替换 `.fh-title-sprig` 或 `.forest-branch` 旁小枝）、`ui_butterfly`（标题/hero caption 附近小点缀）、`ui_flower`/`ui_mushroom`（页脚/卡片角）；原则：**只加 aria-hidden 装饰，不遮字/按钮，不新增可聚焦元素，不改变布局尺寸/Tab 顺序；CSS 背景 128px 内清晰**。优先替换现有 SVG 装饰（`.forest-branch`/`.fh-title-sprig`）而非新增元素；若替换导致构图失衡/可读性下降，保留原 SVG 并在预览页展示 C 资源、文档标注「备用」。
- 校验：`.forest-branch`/`.fh-title-sprig` 屏占/位置不压标题；UI 测试无溢出/对比度/焦点；首屏资源不超预算。

### 1.5 Batch3 候选：`property-card` 启用 / `board-blank` 回退 / 微调
- **`board-blank` 回退（做）**：`app.js` `boardArt` 增加 `blank` 日/夜（`gomoku/board-blank-*.webp`）；`loadBoardArt` 预载；`drawBoardBase`：完整板就绪 → 画完整板；否则 blank 就绪 → 画 blank **并继续用 Canvas 画网格/外框/星位**；否则旧渐变底。落点/命中/棋子逻辑不变。用 Playwright 拦截 `board-day/night.webp` 制造失败验证 blank 回退（请求 blank 200、Canvas 像素/截图有网格；不阻塞正常版）。回滚：删 blank 分支即回完整板/旧梯度。
- **`property-card` 启用（试验后定）**：优先试 `.mono-buy`（购买面板）背景：`background-image:url("monopoly/property-card-{day,night}.webp"); background-size:100% 100%; background-color:transparent;` 保留现有边框/阴影/backdrop 或按视觉微调；检查日/夜/手机 375：标题/价格/说明/按钮对比度、字不压角饰、不溢出、购买流程 E2E 过；若不达标 → 不启用并记录（保持现状，列为后续）。可同时评估 `.mono-detail`；**只有视觉通过才上线**。
- **微调**：若 dev2 Batch3 附新 `gomoku_board_*`（降 mottle）/`mono_house`/`mono_token_black`，用同名源重建 WebP、覆盖资源、跑回归（UI/E2E/截图），无代码改动；若未附，保持现状并在文档注明。

## 2. 测试计划（到货后执行）
- **本地**：`tests/build_blender_assets.py`（新增 Batch3 映射；0 missing/failed）；`node --check`；UI（原 228 + 新增 Batch3 断言 → 约 250–270）；E2E（目标 66 全过；音乐外链偶发跳过）；主题 47（无 JS 仍旧 wash-day，因为无 data-view）；API/单元不变；截图。
- **评审断言**：背景当前页/主题/不载其它页；deer/squirrel/bird C 头像；fox/bear 资源 200/备用；favicon PNG head/200；UI 装饰不遮字/不溢出；board blank 回退；property card（若启用）对比/布局；首页性能（资源数/传输 ≤3400KB；3D 增量 ≤550KB）。
- **部署**：仅 `web/` 静态（不改 server.py；无需重启 gomoku）→ 用全 `web/` 前缀包 + 远端校验 + 备份 `backup-web-before-batch3-*.tar.gz` + 标题「联机小游戏」/非 gallery 断言 + `web/blender-preview/**`（gallery、g2-batch1、g2-batch2）sha 前后不变 + 无根路径误落；上线后跑线上 UI（新计数）、E2E、主题、G2 预览 35、gallery 34、G2 Batch2 预览 57（更新入口后计数）。
- **预览**：发布 `/gomoku/blender-preview/g2-batch3/`（背景 4 页日/夜、头像 5、char_fox、favicon/UI 装饰 contact sheets + 缩略卡；沿用 `blender-preview/` 前缀 + staging + 游戏 index 保护）；更新总 gallery 加入口；`test_g2_batch3_preview.py` + gallery 计数更新。
- **截图/文档**：`docs/screenshots/c-3d/batch3/`（4 页×日/夜×桌面/手机 = 16 张线上实拍）、`live-20261218/` 更新；`BLENDER-INTEGRATION-MAP.md` §15、`FAIRYTALE-IMPLEMENTATION.md` §9.12、README/README-PLATFORM、Batch3 报告/清单/缩略入库；回滚备份 sha。
- **回滚**：Batch3 前备份 `backup-web-before-batch3-*.tar.gz`（web 静态）；上一版 Batch2 备份 `backup-web-before-batch2-20261218-1401.tar.gz`；2D 全量 `backup-before-c-integration-20261218-082854.tar.gz`；静态回滚 + 无需重启；预览改动可单独删 `blender-preview/g2-batch3` + 恢复 gallery index。

## 3. 待办清单
- [ ] 到货核对 & 构建 Batch3 WebP（预算校验）
- [ ] 背景 CSS + 首屏不载多页断言 + 可读性调参
- [ ] 头像 deer/squirrel/bird（+fox/bear 备用）+ 测试
- [ ] char_fox 构建/使用位 + 测试
- [ ] favicon 32/180/192/512 + head 引用 + 测试
- [ ] UI 装饰（按交付）替换/点缀 + 布局/可读性检查
- [ ] board-blank 回退（+失败注入测试）
- [ ] property-card 试验（通过才启用）
- [ ] 本地 UI/E2E/主题/预览/性能 → 提交 → 安全部署（备份+前缀+校验）→ 线上回归/截图
- [ ] G2 Batch3 预览页 + gallery 入口 + 自测 → 上线
- [ ] 文档/README/截图/回滚 → 宣告 100% 收尾
