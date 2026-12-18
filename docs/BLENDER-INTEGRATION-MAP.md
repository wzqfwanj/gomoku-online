# C 水彩手绘 3D · 集成接入映射与实施清单（BLENDER-INTEGRATION-MAP）

> **2026-12-18 13:50 最新状态**：**Batch1 主站与 G2 Batch1 预览均已上线**（`https://wkeeli.cn/gomoku/`、`https://wkeeli.cn/gomoku/blender-preview/g2-batch1/`）。此前 08:34–13:31 的欠费断网记录为历史；13:31 自动发布曾误覆盖首页，已于 13:38 修复并加固脚本，详见 **§12** 与 FAIRYTALE §9.8。

> 任务：`games-c-style-integration-1`（来源会话 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）；前置：`games-blender-art-1/2`、`publish-blender-samples-link-1`  
> **G1 已定：C 水彩手绘 3D 为主风格**（top；可先 hero + 五子棋图标小范围验证；若小图标可读性不行再单换 B）。  
> 全量规格：[BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md) · G0 正式样例：[design/blender-samples/](design/blender-samples/README-PLATFORM.md) · 公网 gallery：<https://wkeeli.cn/gomoku/blender-preview/>  
> 本文档 = **哪个资产 → 哪个文件 / HTML / CSS / Canvas / JS 引用、怎么替换、怎么测试、怎么回滚**；素材一到按此执行。

## 0. 当前状态（2026-12-18 08:35）

| 项 | 状态 |
|---|---|
| G0 正式样例（C 狐狸/蘑菇林/五子棋图标 日/夜） | ✅ 已入仓/公网 gallery 可用；C 样例可直接用于 staging |
| 主题严格自动（无按钮/无手动入口） | ✅ 已上线并回执（`23fa168`，线上实测通过） |
| **G0 C 小范围 staging（hero + 五子棋图标）** | ✅ 已完成：本地 `http://127.0.0.1:18087/`（staging 副本 `C:\Users\26876\Desktop\游戏平台-staging-c`，**不影响主仓库/线上**）；截图在 [docs/blender/integration-preview/](blender/integration-preview/README.md)，公网预览页：<https://wkeeli.cn/gomoku/blender-preview/c-staging/> |
| 主仓库集成（C） | ⏳ 等 dev2 **G2 Batch 1**（dedicated hero、猫头鹰/小兔、3 图标）到位后按本映射整合；当前主仓库/线上仍是 2D 水彩版（严格自动主题） |
| 回滚包 | ✅ 集成前备份已建：`backup-before-c-integration-20261218-082854.tar.gz`（sha256 `6913a0968df26bcc6fde5b4315965d20096afa7a642151f0157a9eeb6957f815`）；tag `pre-c-integration-20261218` → `7bec341`；旧 2D 备份 `backup-forest-2d-before-strict-auto-20261218-074942.tar.gz`（`87d748a3…`） |
| 素材批次 | G2 Batch 1 已向 dev2 派单：`hero_home` day/night、`char_owl`、`char_bunny`（可加 `char_raccoon`）、`icon_gomoku/llk/monopoly` day/night；随后 Batch 2（LLK 16 图案、五子棋盘+棋子、大富翁图标/骰子/token/房屋旅馆）与 Batch 3（背景/头像/装饰/favicon）。 |

## 1. G0 C staging 实测结果（先给 lead 看效果）

- **staging 做法**：复制当前 `web/` + `server.py` 到独立目录（不碰主仓库）；生成 WebP：
  - `hero-fox-day.webp` / `hero-fox-night.webp`：C fox 1024 RGBA → 1024×1024 WebP q84，**92KB / 89KB**（≤220KB）；
  - `gomoku-icon-day.webp` / `gomoku-icon-night.webp`：C gomoku 1024 → 192×192 WebP q88，**12.0KB / 10.6KB**（≤22KB）；
  - 另备 B 纸艺 gomoku 图标 192 WebP **11.7KB / 12.3KB** 作可读性 fallback（未启用）。
- **hero**：`<img class="fh-art fh-art--day fh-art--c" src="assets/blender/hero-fox-day.webp">` 叠在原有拱形 `.fh-art-frame` 水彩渐变纸上；`object-fit:cover`（520×600 框内 600×600 裁切，C 内容安全边足够）；日夜仍由现有 `.fh-art--day/.fh-art--night` 规则切换；C fox 自带蝴蝶/书/蘑菇/草坡/夜色月亮萤火；页面高度保持 1440×900、手机 375×1133 无横向溢出。
- **五子棋图标**：直接原图放 66px 奶油圆底上时，C 水彩木牌偏浅、网格/五连在 66px（手机 52px）**不够清晰**；改为：
  - 去掉奶油圆底与旧 wobble 环，隐藏旧 inline SVG；
  - `filter: contrast(1.16) saturate(1.12) drop-shadow(...)`（夜 `contrast(1.08)`），`::after` inset -4px 放大到 74px（手机 60px）显示；
  - 实测 **66px/52px 下五子棋木牌、网格、5 连清晰可辨**；**暂不需要换 B**（B 已做对照，若 lead/top 更偏好 B 可一键切：`c-g0-icon-compare.png`）。
- **截图/对比**（[docs/blender/integration-preview/](blender/integration-preview/README.md)）：
  - `c-g0-before-after-day.png` / `c-g0-before-after-night.png`：左=现线上 2D SVG，右=C staging 首屏；
  - `c-g0-home-{day,night}-{desktop,mobile}.png`：C staging 1440×900 / 375×1133；
  - `c-g0-icon-compare.png`：C 原始 / B 纸艺 / C 增强（决定依据）。
- **预算**：G0 staging 增量仅 hero 2 张（~181KB，日夜两张都会加载）+ 当前主题图标（~11KB）≈ **192KB**，远低于 550KB 上限；首页总资源约 2.84MB（<3.4MB）。G2 新 hero/bg 到位后按第 4 节预算继续控制。
- **CSP/主题**：staging 全程 `style-src 'self'` 严格 meta CSP 下工作（无 inline style/data:）；主题自动/跨阈值/刷新/无按钮逻辑不受影响；无 console error / 失败请求；手机 375 无横向溢出。

> 说明：C 原始 gomoku 图标在 66px 直接放在奶油圆底时不够清晰是本次 staging 唯一需要调整的点；通过「去圆底 + 对比/放大」解决，不更换风格。G2 新 icon 若可读性更好则直接沿用同一 CSS；如仍不够清晰，再仅五子棋图标切 B 纸艺渲染（素材已备，大小 192×192）。

## 2. 文件落盘与加载架构

### 2.1 运行时目录（集成后）

```
web/assets/blender/
  hero/          hero-home-{day,night}.webp（或沿用 staging 名 hero-fox-{day,night}.webp；最终以 G2 交付为准）
  backgrounds/   bg-{home,gomoku,llk,monopoly}-{day,night}.webp（Batch 3）
  characters/    owl|bunny|raccoon-{day,night}.webp
  icons/         gomoku|llk|monopoly-{day,night}.webp
  llk/           tile-01..16.webp（Batch 2）
  gomoku/        board-{day,night}.webp、stone-{black,white}-{day,night}.webp（Batch 2）
  monopoly/      icon-*.webp、dice-{day,night}.webp、token-*.webp、house.webp、hotel.webp、board-{day,night}.webp、property-card-{day,night}.webp（Batch 2/3）
  avatars/       fox|deer|squirrel|bird|bear.webp（Batch 3）
  ui/            decor/icons/favicon（Batch 3）
  blender.css    或 web/blender.css：C 皮肤覆盖层（本 staging 的 blender-c.css 正式化）
```

> 正式集成建议把本 staging 的 `blender-c.css` 整理为 **`web/assets/blender/blender.css`**（放在已白名单的 `/assets/` 下，无需改 server.py 静态路由；index 在 `forest.css` 之后引用）；若最终需要独立 `web/blender.css`，则在 `server.py` `STATIC_FILES` 加一行即可。G0 staging 的 CSS 在 `staging/web/assets/blender/blender-c.css`（源临时目录），正式合入时清理文件名/注释并并入版本库。

### 2.2 HTML / CSS / JS 触点总表

| 资产（C，G2/G3） | 源文件（dev2 `out/final/c_watercolor/...`） | 运行时文件（Web） | 落点/引用 | 改法（只表现层） | 回退 |
|---|---|---|---|---|---|
| 首页 hero | `hero_home_day/night.png`（1040×1200；或 G0 `c_watercolor_fox_*` 1024） | `assets/blender/hero/hero-home-{day,night}.webp`（G0 staging 用 `hero-fox-*.webp` 1024） | `web/index.html` `.fh-art-frame` 内两张 `.fh-art`；`assets/blender/blender.css` `.fh-art--c`；现有 `.fh-art--day/night` 主题切换 | 替换 `src`（webp）、更新 alt/width/height；CSS object-fit/框背景按 G2 图调整；保留 `.fh-tape`、`.fh-art-caption`；**不新增/删除 id** | 旧 `web/assets/forest/scene-fox-{day,night}.svg` 保留；回退时把 src 改回旧 SVG、撤 CSS 覆盖（或按备份 tar 回滚） |
| 五子棋首页图标 | `icon_gomoku_{day,night}.png`（可复用 G0 C 已定稿） | `assets/blender/icons/gomoku-{day,night}.webp` 192×192 | `index.html` `.fh-card--gomoku .fh-icon` 加 `fh-icon--c`；`blender.css` `.fh-icon--c::after` 背景图（day/night 切换）+ 对比/放大；隐藏旧 inline SVG | 隐藏旧 SVG（保留在 DOM 作 fallback/不动结构）；CSS 按主题切图；aria-hidden 保持（旁边有「五子棋」文字） | 移除 `fh-icon--c` class/规则 → 旧 SVG 立即回来；旧资源在 index.html 中保留未删除 |
| 连连看/大富翁首页图标 | `icon_llk_*`、`icon_monopoly_*` | `icons/llk-{day,night}.webp`、`icons/monopoly-{day,night}.webp` 192×192 | 同上 `.fh-card--llk/.fh-card--monopoly .fh-icon` 加 `fh-icon--c`；同类 CSS（各自独立类名/背景图） | 按同一规则加 class/CSS，复用 G0 staging 的增强参数；保留旧 SVG fallback | 同上 |
| 对局主角（猫头鹰/小兔/浣熊+小熊） | `char_owl_*`、`char_bunny_*`、`char_raccoon_*` 1024×896 | `characters/owl-{day,night}.webp` 等 384×336（≤55–60KB） | `index.html` 三个 `.game-buddy` 内 `<img class="buddy-art" src="assets/forest/char-*.svg">`；`blender.css` | 把 `<img>` 改为 `<span class="buddy-art buddy-art--c buddy-art--owl" role="img" aria-label="猫头鹰博士">`（或保留 `<img>` 用 JS 按 data-theme 切 src，不推荐）；CSS 背景 `contain` + day/night 规则；保留 `.buddy-line` 名字/台词；尺寸 118px/92px 占位 | 旧 SVG 文件保留；回退恢复 `<img>` 或移除 CSS 类；`buddy-art` 布局占位不变 |
| 4 页背景 | `bg_home/gomoku/llk/monopoly_{day,night}.png` 1600×1000 | `backgrounds/bg-*-{day,night}.webp`（≤150KB/张） | `blender.css`：`body[data-view="home"]` 等 + `.forest-wash`（或新增 `::before` 层）；可保留旧 wash 叠纸纹 | 用 data-view 选择每页背景；只加载当前主题图（CSS bg）；降对比/雾化；保持正文对比度；`html[data-theme=dark]` 对应夜图 | 删背景覆盖规则 → 旧 wash SVG 仍在；旧文件不删 |
| 小头像（小鹿/松鼠/小鸟/狐狸；小熊可选） | `avatar_deer/squirrel/bird/fox/bear.png` 512→192 | `avatars/deer.webp` 等 192×192（≤20KB） | `index.html` 页脚 `<img class="fh-deer" src="assets/forest/char-deer.svg">`；`forest.css` `.music-bar::before`、`.voice-widget::before` 背景 | 页脚 img 换 webp（或 CSS 背景）；音乐条/语音浮窗 `::before` URL 换 `avatars/squirrel.webp`、`bird.webp`；保留 title/aria/尺寸 | 旧 SVG 保留；改回 URL 即可 |
| 五子棋棋盘/棋子 | `gomoku_board_*` 1024；`stone_*` 256 | `gomoku/board-{day,night}.webp`（≤140KB）；`stone-{black,white}-{day,night}.webp` 128×128（≤12KB） | `web/app.js`：`drawBoardBase`（背景/网格）、`drawStone`（当前径向渐变）→ 有 sprite 时 `ctx.drawImage`，否则原绘制 fallback；`blender.css`/`.board-stage` 背景可选 | **仅表现层**：保留落子/悔棋/比分/坐标计算/点击区域/幽灵/最后落子/胜利连线；棋盘图 15×15 线需对齐 6.5% pad + 14 等距；若对齐风险大用 fallback 方案（Blender 只做外框/盘面材质，Canvas 仍画网格）；`--board-*` 变量兜底 | 新图加载失败/开关关闭 → 原 `drawBoardBase/drawStone` 渐变逻辑；旧 canvas 版即回退；不改规则 |
| 连连看 16 图案 | `llk_tile_01..16.png` 512 | `llk/tile-01..16.webp` 160×160（≤14KB/张） | `web/llk.js` 渲染 tile 处加 `data-kind`（1–16，纯表现属性）；`blender.css` `.llk-tile[data-kind="N"]` 背景图；可保留 emoji 为 fallback/aria 文本 | 隐藏 emoji 视觉（`font-size:0` 或子 span 透明），但保留 `aria-label`/title 供读屏与测试；保留 `is-empty/is-hint/is-selected/is-clearing/is-flash` 动画/焦点环；保留 64 格 DOM/点击/提示/匹配逻辑 | 移除 data-kind CSS/恢复 emoji 样式 → 原 emoji 版；llk.js 逻辑不改（仅加属性） |
| 大富翁图标/骰子/棋子/房屋/底板 | `mono_icon_*`、`mono_dice_{day,night}`、`mono_token_*`、`mono_house/hotel`、`mono_board_bg_*`、`mono_property_card_*` | `monopoly/*.webp`（见规格预算） | `monopoly.js` 仅加表现属性：骰子 `data-face`（已有 sum/点阵逻辑旁）、特殊格 class 已存在（`mono-tile--go` 等）；`blender.css`/`monopoly.css` 覆盖 `.mono-tile-icon`、`.mono-die`、`.mono-token--*`、`.mono-house`、`.mono-board` 背景 | 保留 `.mono-tile-icon` 文本节点但视觉隐藏（`font-size:0/color:transparent`）或背景图叠加；骰子用 sprite `background-position` 按 `data-face`（隐藏 dot）；保留 `is-rolling`/sum/日志/买地/盖房/抵押/回合全部逻辑；aria-label/可访问文本兜底 | 移除新 class/CSS → 旧字形/点阵/CSS 圆点/渐变仍在；monopoly.js 仅新增 data 属性，无逻辑改动 |
| 音乐/语音/弹窗/装饰/favicon | UI 素材（Batch 3） | `ui/*.webp`、`favicon` | `.music-bar::before`、`.voice-widget::before`、`.fh-title-sprig`/装饰、`favicon` link | 只替换图片/装饰；**不动 voice.js/music 播放逻辑/按钮文案/id**；favicon 可改为 PNG/WebP（link type） | 旧 SVG/旧 favicon 保留；移除 CSS/恢复 link |

> **总原则**：新资产尽量走 CSS 背景图（按 `html[data-theme]` 只加载当前主题），旧 SVG 文件不删除，必要时 CSS 一行切回；HTML 结构/id/文案/按钮/aria 不变；`app.js/llk.js/monopoly.js` 只加表现层属性或 sprite 绘制，不动规则/状态机/网络；任何「需要改玩法才能显示」的方案都拒绝。

## 3. G0 staging 具体改动（参考实现，未入主仓库）

staging 副本：`C:\Users\26876\Desktop\游戏平台-staging-c`（`web/` + `server.py`，端口 18087；忽略/未入 git）。

1. `web/assets/blender/`：`hero-fox-day.webp` 91.5KB、`hero-fox-night.webp` 88.8KB、`gomoku-icon-day.webp` 12.0KB、`gomoku-icon-night.webp` 10.6KB、`blender-c.css` ~2KB（另 B fallback 图标文件未引用）。
2. `web/index.html`：引入 `assets/blender/blender-c.css`；hero 两张 `<img>` 的 src 换 webp（加 `fh-art--c`、width/height 1024、alt 更新）；五子棋 `.fh-icon` 加 `fh-icon--c`；其余不动。
3. `web/assets/blender/blender-c.css`：hero 的 object-fit/框背景/投影（`:has(.fh-art--c)`）、手机 scale 1.045；图标去圆底 + `::after` 背景图 + 对比/放大 + hover + 夜版规则（详见 `docs/blender/integration-preview/README.md` 摘录）。
4. 验证：Playwright Clock 固定 17:56→过日落；1440×900 / 375×1133 日夜；无 console error/失败请求；无横向溢出；hero/图标 loaded；实际字节 91.5+88.8+12+10.6（当前主题只显示一个 hero；DOM 两张都会加载 ≈181KB）。主题自动不受影响；无 inline style/data:（CSP 严格）。**未部署主站**；截图仅在本机+预览目录 staging 页。

## 4. 性能预算与 G2 落盘策略

| 项目 | G0 staging 实测 | G2+ 上限 |
|---|---|---|
| hero day/night | 91.5KB / 88.8KB（1024 方图 WebP q84；两张同时加载 ≈181KB） | ≤220KB/张；若 G2 1040×1200 用 q80–84 控制 |
| 五子棋图标 day/night | 12.0KB / 10.6KB（192×192 q88） | ≤22KB/张（另两图标同） |
| 角色立绘 | — | ≤55–60KB/张（384×336 q82–86） |
| 背景 | — | ≤150KB/张（1600×1000 q72–78） |
| LLK 16 图案 | — | ≤14KB/张（160×160 q80–84；合计 ≤224KB） |
| 五子棋板/子 | — | 板 ≤140KB/张；子 ≤12KB/张 |
| 大富翁 | — | 图标 ≤14KB/张；骰子表 ≤35KB/张；token ≤14KB/张；房屋/旅馆 ≤6KB；底板 ≤100KB；地产卡 ≤40KB |
| 首页首屏 3D 增量 | ≈192KB（hero 双图 + 当前图标） | **≤550KB** |
| 单游戏页增量 | — | 五子棋 ≤450KB；连连看 ≤700KB；大富翁 ≤550KB |
| 整页首屏（含字体） | ≈2.84MB（本地未压缩基线） | **≤3.4MB**；请求 ≤64；LCP 目标 ≤2.5s；超标先优化/懒加载/字体子集化另开 |

- 只加载当前主题图：hero 目前两张 `<img>` 都会加载（旧同款）；如预算紧可后续用 JS/CSS 按主题切只加载一张；背景/角色/棋盘均用 CSS `html[data-theme]` 切图（不双载）。
- 大图（背景、棋盘等）按需：非首屏/隐藏视图 `loading="lazy"` / CSS 仅可见视图触发；不在首屏预加载全部日夜。
- 所有图 WebP `method=6`、按 2–3× 显示尺寸；单张上限硬门限，构建脚本会校验并低于阈值时降 q 重压。
- 保留旧字体/首屏预算；若 G2 背景/棋盘使总量逼近 3.4MB，优先调整背景 q/懒加载；字体子集化另开任务，不在本次偷偷删字体。

## 5. 测试项（每次集成/部署）

1. **主题/自动**：`python tests/test_theme.py --port 18086`（47 项：严格自动、无按钮/无手动 API、跨阈值、刷新/无 JS）。
2. **预览页不回归**：`python tests/test_blender_preview.py`（34 项，线上；保持 `blender-preview/` 可用）。
3. **UI/资源/CSP/响应式**：`python tests/test_forest_ui.py --port 18086` / `--base https://wkeeli.cn/gomoku/`（150 项）；集成后新增断言：
   - C 资产 200、Content-Type image/webp、naturalWidth>0、实际字节 ≤ 预算；
   - hero 使用 C webp、五子棋图标 day/night 切换、角色/背景/LLK/大富翁新资源在对应主题加载；
   - 无外链、CSP 0 违规、无 console error/失败请求、无横向溢出（375×812 / 1440×900）；
   - 旧 SVG fallback 文件仍存在/可回退（静态检查）。
4. **E2E**：`python tests/test_e2e.py --port 18086` / `--base https://wkeeli.cn/gomoku/`（66 项：首页/音乐/语音连接静音释放/五子棋五连悔棋比分刷新/自动主题/连连看64格提示消除/大富翁掷骰买地/375/控制台）。集成后必须全绿。
5. **API/单元**：`python tests/test_api.py --port 18086`（130）、`python tests/test_monopoly.py`（63）。
6. **视觉**：Desktop 1440×900 + Mobile 375（首页 + 三游戏页 × 日/夜）截图，更新 `docs/screenshots/`（或新增 `docs/screenshots/c-3d/`，保留旧 2D 截图作对比）；hero/图标/角色/棋盘/骰子近景；before/after 对比。
7. **性能**：记录首屏资源数/传输 KB/DCL/load/LCP；对比 2D 基线（本地 49 资源/约 2.7MB；线上 DCL 0.5–1s/load 2.9–3.8s）；检查 3D 增量与请求数门限。
8. **可访问性**：hero alt 更新；角色立绘 role=img+aria-label；图标旁文字保留；旧按钮/标签/aria 不变；焦点环/触摸目标 44px；`prefers-reduced-motion` 仍冻结动画；对比度。
9. **回滚演练**：本地 `git checkout`/revert；dev 恢复 `backup-before-c-integration-*.tar.gz` + restart + 健康检查 + 首页 2D 确认。

## 6. 执行顺序（素材到位后）

1. 收到 dev2 Batch 1 → 校验原图（1024 RGBA、日/夜成对、命名、QA/透明边、bytes）→ 记录到 `assets-src/blender/out/final/c_watercolor/...`（本机 / dev2）。
2. 运行压缩脚本生成 `web/assets/blender/...`（hero/characters/icons），按预算调 q；**暂不改线上**。
3. 主仓库应用映射（`index.html` + `assets/blender/blender.css` + 角色/图标/hero），旧 SVG 保留；如 G2 hero 为不透明 1040×1200，则调整 `.fh-art-frame`/`.fh-art--c`（`object-fit:cover`；不再需要透明叠底渐变，可保留 `::after` 暗角/胶带）。
4. 本地 `18086` 回归（主题 47 / UI 150 / E2E 66 / API 130 / 单元 63）→ 修至全绿。
5. 截图（staging/本地）+ 更新 before/after；`present` 给 lead 过目；创建提交（`feat(c-style): ...`）与 tag `c-style-batch1-*`。
6. 部署（备份当前 dev → tar `web`+`server.py` → scp → restart → health）→ 线上 E2E/UI/预览页 34 → 截图/文档 → 回报。
7. 等 Batch 2/3 继续同样流程；每批独立可回滚；G2 Batch 1 先小范围（hero+图标+owl/bunny），其它页保持 2D 过渡（同一 C 风格在首页先行，不破坏其它页）。

## 7. 回滚包与步骤

- **集成前基线**：git tag `pre-c-integration-20261218` → `7bec341`；dev 备份 `/opt/gomoku/backup-before-c-integration-20261218-082854.tar.gz`（sha256 `6913a0968df26bcc6fde5b4315965d20096afa7a642151f0157a9eeb6957f815`，含 server.py + web（不含 blender-preview））。
- **回滚到 C 集成前（2D 水彩+严格自动+预览页）**：
  ```powershell
  ssh dev "cd /opt/gomoku && tar xzf backup-before-c-integration-20261218-082854.tar.gz && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"
  ```
  `/opt/gomoku/web/blender-preview/` 不在备份内（不会被覆盖）；预览链接保持可用；游戏回到 2D 版（严格自动、无按钮）。若只想撤某批 CSS：删除 `web/assets/blender/blender.css` 引用/恢复旧 `index.html` 即可回退到 2D fallback（旧 SVG 未删）。
- **代码回滚**：`git revert <batch commit>` 或 checkout tag `pre-c-integration-20261218`；重新部署对应 tar。
- **更早回滚**：`backup-forest-2d-before-strict-auto-20261218-074942.tar.gz`（会恢复旧手动按钮版，不推荐）；`backup-prefairytale-20261217-231819.tar.gz`（极简版）。
- **预览页独立回滚**：`server.py.bak-before-blender-preview-20261218-082042` + 删 `web/blender-preview/`（但会失去公网样例；非必要不动）。

## 8. 已知风险/决策点

- **hero 形态**：G0 C fox 是透明方图，叠现有拱形渐变纸效果好（staging）；若 G2 `hero_home` 为自带背景 1040×1200，则按「不透明整图 + cover」处理，可能不再需要渐变底；两者都用同一 `.fh-art--c` 类，需实测拱形裁切不切耳朵/尾巴/书。
- **图标可读性**：staging 证明 C gomoku 图标经「去圆底+对比+放大」在 66px/52px 可读；若 G2 新图标或 lead 认为仍不如 B，可仅五子棋用 B（`icon_gomoku` B G0 已备：192 WebP 11.7/12.3KB，或等 B 新渲染）；其余图标保持 C。
- **Canvas 对齐**（Batch 2）：五子棋棋盘网格与落子坐标必须像素对齐，否则保留「Canvas 画网格 + Blender 板材质/外框」fallback；是硬验收项。
- **LLK 无障碍**：隐藏 emoji 时保留 `aria-label`/title 与可聚焦按钮；E2E 仍以 `data-x/data-y` 点击与 `is-hint` 等类断言，不能影响。
- **大富翁骰子/状态**：`data-face` 必须与 sum/日志实际点数一致；`is-rolling` 动画保留；所有逻辑不动。
- **首屏预算**：G2 hero+背景可能让首页上涨；先按 3.4MB 总预算压图/懒加载；字体约 2MB 是最大项，如仍紧张另开字体子集化（不在本任务偷偷删字）。
- **dev2 实例稳定性**：08:12–08:24 曾超时，08:25 后恢复；批量前确认 Running；本机/远端镜像留档。
- **C 风格一致性**：Batch 1 只改首页 hero/图标与三游戏角色；其它页面仍是 2D 水彩，过渡期会有 C 与 2D 混搭；按批次逐步统一，最终全量后更新全部截图。

## 9. Batch 1 实际集成记录（2026-12-18 08:40）

> dev2 已交付：`hero_home` 日/夜（1040×1200）、`char_owl` 日/夜、`char_bunny` 日/夜、`avatar_owl/bunny`、`icon_gomoku/llk/monopoly` 日/夜。`char_raccoon` 尚未交付（大富翁页暂用旧 `char-raccoon.svg` 过渡；等下一批到货替换）。原始 PNG 在 `assets-src/blender/out/final/c_watercolor/`（本机，gitignored；dev2 `/root/game-art/out/final/c_watercolor/` 同款）。

### 9.1 运行时 WebP（`tests/build_blender_assets.py` 生成，实测）

| 文件 | 来源 → 尺寸/模式/质量 | 实测 | 上限 |
|---|---|---|---|
| `hero-home-day.webp` | hero_home_day 1040×1200 → 1040×1200 RGB q88（alpha 全 255） | **132.0KB** | 220KB |
| `hero-home-night.webp` | hero_home_night 1040×1200 → 1040×1200 RGB q88 | **98.1KB** | 220KB |
| `characters/owl-day.webp` | char_owl_day 1024×896 → 384×336 RGBA q88 | **33.2KB** | 55KB |
| `characters/owl-night.webp` | char_owl_night → 384×336 RGBA q88 | **35.4KB** | 55KB |
| `characters/bunny-day.webp` | char_bunny_day → 384×336 RGBA q88 | **23.9KB** | 55KB |
| `characters/bunny-night.webp` | char_bunny_night → 384×336 RGBA q88 | **26.2KB** | 55KB |
| `icons/gomoku-day/night.webp` | icon_gomoku_* → 192×192 RGBA q88 | **12.0 / 10.6KB** | 22KB |
| `icons/llk-day/night.webp` | icon_llk_* → 192×192 RGBA q88 | **11.7 / 11.7KB** | 22KB |
| `icons/monopoly-day/night.webp` | icon_monopoly_* → 192×192 RGBA q88 | **10.6 / 10.0KB** | 22KB |
| `avatars/owl.webp` / `bunny.webp` | avatar_owl/bunny 512→192 RGBA q88（已备，暂未引用） | 11.9 / 11.2KB | 20KB |

### 9.2 主仓库改动（本批）

- 新增 `web/assets/blender/`：上述 14 个 WebP + `blender.css` + `avatars/`（2 个备用）。
- `web/index.html`：
  - `forest.css` 之后引入 `assets/blender/blender.css`；
  - hero 两张 `<img>` → `hero-home-{day,night}.webp`（1040×1200，`fh-art--c`；alt 更新为 C 3D 场景；旧 `scene-fox-*.svg` 文件仍保留可回退）；
  - 三卡 `.fh-icon` 加 `fh-icon--c`（旧 inline SVG 仍在 DOM，仅 CSS 隐藏 → 可回退）；
  - 猫头鹰/小兔的 `<img class="buddy-art">` → `<span class="buddy-art buddy-art--c buddy-art--owl|--bunny" aria-hidden="true">`（CSS 背景按日夜切换；旧 `char-owl/bunny.svg` 保留；大富翁浣熊仍是旧 `<img>`，本批未动）。
- 新增 `web/assets/blender/blender.css`：hero `object-fit:cover`（1040/1200 与拱形 520/600 同比例，无裁切）；三卡图标去奶油圆底 + `contrast(1.14)/saturate(1.1)` + `::after inset -4px` + 日夜图切换 + hover；角色 C 立绘 `aspect-ratio:1024/896` + `background contain` + 日夜 url + 投影。旧 `forest.css` 未改。
- `tests/build_blender_assets.py`：可复现压缩脚本（自动 q 调至预算内；本批全部 q88 即达标）。
- `tests/test_forest_ui.py`：新增 C 资产静态检查（webp/css 200+HEAD）、hero 1040×1200 与日/夜切换、三卡图标 C 日/夜计算样式、猫头鹰/小兔 C 立绘日/夜计算样式、浣熊过渡断言；**150 → 176 项**。
- `tests/capture_forest_screenshots.py` 加 `--out` 参数；Batch1 截图输出 `docs/screenshots/c-3d/batch1/`（4 页×日/夜×桌面/手机，16 张）；旧 2D 截图保留在 `docs/screenshots/forest/`。

### 9.3 Batch 1 本地回归结果

| 套件 | 结果 |
|---|---|
| 主题 | **47 PASS**（严格自动/无按钮/跨阈值/刷新/无 JS） |
| 森林 UI/资源/CSP | **176 PASS**（含上述 C 资产/日夜/角色/预算断言） |
| E2E | **66 PASS**（音乐/语音/五子棋/连连看/大富翁/375/控制台） |
| API | **130 PASS** |
| 大富翁单元 | **63 PASS** |
| 首页性能（本地干净页面，不带 Clock） | 桌面：51 资源 / **2928KB** / DCL 52ms / load 203ms；手机：50 资源 / **2869KB** / DCL 59ms / load 209ms。2D 基线约 2698KB → 增量约 **+230KB**（≤550KB），总 <3.4MB。 |
| 视觉效果 | `docs/screenshots/c-3d/batch1/`：C hero 自带场景（日暖阳/夜月亮萤火）、三卡 C 图标（木牌/果盘/小店）66/52px 清晰；猫头鹰/小兔立绘 C 化；大富翁页浣熊暂 2D 过渡。无横向溢出、无 console error/失败请求、CSP 0 违规。 |

### 9.4 本批部署 / 状态

- 桌面/手机页面：`http://127.0.0.1:18086/` 本地已集成并回归通过；主仓库待 commit/tag `c-style-batch1-20261218`。
- **线上部署**：等待本机到 `dev`/`wkeeli.cn` 线路恢复（08:34 起本机到 180.76.180.249:22 / 8.133.209.25:443 及 dev2→wkeeli 均超时；GitHub/dev2 可通）；部署步骤：备份已在 `backup-before-c-integration-20261218-082854.tar.gz` → 打包 `web`+`server.py` → scp dev → 解压 → `systemctl restart gomoku` → 线上 E2E/UI/预览 34 → 更新状态。**若网络持续不通，需由可访问 dev/aliyun 的会话协助执行部署包**；本地已验证完毕。
- 公网 `blender-preview/` 与 c-staging 静态页不受影响；Batch1 新截图待线路上线后同步到公网 staging 页（或另发）。

## 10. G2 Batch1 公网预览发布（publish-g2-batch1-preview）

- **目标 URL**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch1/>（免登录、手机可看、noindex）；联系表直链 `/blender-preview/g2-batch1/contact-sheet-day.png` 与 `contact-sheet-night.png`；`/blender-preview/` 首页已加绿色 G2 Batch1 入口。
- **本地准备**：`docs/design/blender-samples/g2-batch1/` 新增移动优先 `index.html`（2 contact sheets + 14 张资产卡 256/520 缩略 + 1024 链接 + REPORT/manifest；`G2-BATCH1-manifest.sha256.txt` 以便白名单 `.txt`）；同步至 `web/blender-preview/g2-batch1/`（本地部署副本，gitignored）；`web/blender-preview/index.html` 已恢复并加入口。新增 `tests/test_g2_preview.py`（默认测线上，可 `--base`），本地 **35 PASS**（200/42 引用全 200/16 图全加载/375 无溢出/无 console error/父 gallery 与游戏首页不受影响）。
- **部署包**：`C:\Users\26876\Desktop\游戏平台-deploy\g2-batch1-preview-20261218-085706.tar.gz`（19.5MB；sha256 `9f895a3cf0784700cdcd56b97a1311838940fec900fa7cf7ebb2fa6f09f1a2bf`；含 `blender-preview/index.html` + `blender-preview/g2-batch1/`）。解压到 `/opt/gomoku/web`（**不要 strip-components**；包内已是 `blender-preview/...`）即可；静态即时生效，无需重启。
- **验证（网络恢复后）**：`python tests/test_g2_preview.py`（线上 35 项）+ `python tests/test_blender_preview.py`（旧 gallery 34 项）+ 手机 375 截图；回报链接与状态。
- **阻塞**：08:34 起本机到 `dev`/`wkeeli.cn`/dev2 全超时（curl 000、SSH 22 超时；GitHub 可通），截至 08:58 仍不可达；**线上 g2-batch1 预览尚未上传/不可用**。若 lead/top 侧有可用线路，请直接 scp 上述预览包到 `dev:/opt/gomoku/` 并 `cd /opt/gomoku/web && tar xzf /opt/gomoku/g2-batch1-preview-20261218-085706.tar.gz`；否则网络恢复后我立即部署并回报。

## 11. Batch 2 接入准备（素材未到，先备好映射/改点）

> 根因：阿里云账号欠费 → dev2/wkeeli 公网被封；top 交费后 dev2 恢复即按 A→B→C→D→E 产出（dev2 已写离线脚本、`docs/G2-BATCH2-BRIEF.md`）。以下为到货即执行的改点；`tests/build_blender_assets.py` 已扩展好 Batch2 全部映射（当前 `--allow-missing` 会列出 36 个待产文件，到货后直接跑即生成 WebP）。

### 11.1 压缩脚本已支持的 Batch2 映射（`tests/build_blender_assets.py`）

| 源（`assets-src/blender/out/final/c_watercolor/…`） | 运行时 WebP | 规格/预算 |
|---|---|---|
| `llk/llk_tile_01..16.png`（单套共用，顺序 01 苹果…16 蝴蝶） | `llk/tile-01..16.webp` | 160×160 RGBA q≤88，≤14KB/张 |
| `gomoku/gomoku_board_{day,night}.png`（完整 15×15 网格） | `gomoku/board-{day,night}.webp` | 1024×1024 RGB（不透明），≤140KB |
| `gomoku/gomoku_stone_{black,white}_{day,night}.png` | `gomoku/stone-{black,white}-{day,night}.webp` | 128×128 RGBA，≤12KB |
| `monopoly/mono_icon_{go,jail,free,gotojail,chance,tax}.png` | `monopoly/icon-{name}.webp` | 160×160 RGBA，≤14KB |
| `monopoly/mono_dice_{day,night}.png`（768×512，3×2 行优先 1–6） | `monopoly/dice-{day,night}.webp` | 384×256 RGBA，≤35KB |
| `monopoly/mono_token_{black,white}.png` | `monopoly/token-{black,white}.webp` | 160×160 RGBA，≤14KB |
| `monopoly/mono_house.png` / `mono_hotel.png` | `monopoly/house.webp` / `hotel.webp` | 64×64 RGBA，≤6KB |
| 可选：`gomoku_board_blank_*`、`mono_board_bg_*`、`mono_property_card_*`、`avatar_raccoon.png` | `gomoku/board-blank-*`、`monopoly/board-bg-*`、`property-card-*`、`avatars/raccoon.webp` | 各自预算；缺则跳过 |
| `characters/char_raccoon_{day,night}.png` | `characters/raccoon-{day,night}.webp` 384×336 ≤60KB | 已在脚本（当前 missing）；到货后大富翁 `buddy-art` 用 `.buddy-art--raccoon` 替换旧 SVG |

### 11.2 LLK 16 图案（改点已定位）

- `web/llk.js`：
  - L532（`paintTile` 左右）`tile.textContent = EMOJIS[type - 1] || '?'` 后加 `tile.dataset.kind = String(type);`（`type` 已校验 1–16）。
  - L542 `paintEmpty`: `tile.textContent = ''` 处加 `delete tile.dataset.kind;`。
  - L553（消除动画旧类型）可保留 `data-kind=oldType` 直至清除动画结束；`aria-label` 已含中文图案名（如「第1行第1列，🍎图案」），保留可读；如愿意可把 emoji 换成中文名（苹果/橘子…）。
  - 其余 64 格 DOM、点击 `data-x/data-y`、`is-hint/is-selected/is-pending/is-clearing/is-flash`、匹配/提示/胜负逻辑**一律不动**。
- `web/assets/blender/blender.css` 追加：
  - `.llk-tile[data-kind="1"] { --blender-tile: url("llk/tile-01.webp"); }` …16 条；
  - `.llk-tile:not(.is-empty) { background-image: var(--blender-tile, none); background-position:center; background-size:76%; background-repeat:no-repeat; color:transparent; }`（或 `font-size:0`），并保留原 tint 背景色/柔光/选中/hint 动画；`is-empty` 恢复 emoji 隐藏与无图。
  - 若 emoji 仍占位影响尺寸，可 `font-size:0` + `line-height:0`；焦点环/触达尺寸不变。
- 验证：E2E 的 hint 点击/消除/进度必须仍过；`test_forest_ui.py` 增加 16 张 `llk/tile-*.webp` 200 与 tile `data-kind` 对应；手机 375 无溢出；`aria-label` 仍可读。

### 11.3 五子棋棋盘/棋子（对齐硬验收）

- 新资产：优先用 `gomoku/board-{day,night}.webp`（完整 15×15 网格：留白 66.56/1024、14 等距、线宽 ~2.6px、5 星位）；dev2 同时提供 `board-blank-*` 备选与 `grid.json` 校验数据。
- 方案 A（完整板）：`web/app.js` `drawBoardBase`（L1279）优先 `ctx.drawImage(boardImg, 0, 0, size, size)` 并跳过渐变/网格/外框/星位绘制（保留 `clearRect` 与其余逻辑）；`drawStone`（L1232）用 `drawImage(stoneSprite, cx-radius, cy-radius, 2*radius, 2*radius)` 替换径向渐变（保留最后一手/幽灵预览 alpha 逻辑、sprite 失败回退旧渐变）；`redrawBoard` 在自动主题 `onChange` 已清 palette 重绘，需同步切 `boardImg`/stone theme 资源。`--board-*` 颜色保留兜底。
- 方案 B（备选，若对齐偏差 >1px）：`board-blank-*` 作为 Canvas 底图，仍由 Canvas 画网格/星位/外框；只换盘面材质，风险最低。
- 对齐验收：`grid.json` 理论线位置与 Canvas 当前 `pad=size*0.065`、`step=(size-pad*2)/14` 对比；用 E2E 点击 (7,7)/(8,8) 等验证命中，并截图叠加检查棋子中心在交叉点；不改变落子坐标/命中区域/悔棋/比分/SSE。
- 资源大小：board 1024→≤140KB（RGB）；stone 128→≤12KB×4（RGBA）。棋盘 4 张图只在五子棋页按当前主题加载（CSS 背景或 Image），隐藏视图不预载全部。

### 11.4 大富翁图标/骰子/棋子/房旅

- 特殊格：`mono-tile--go/jail/free/gotojail/chance/tax` 已有类；`.mono-tile-icon` 文本保留可访问、视觉隐藏（`font-size:0;color:transparent`），用 `::after` 背景图（`monopoly/icon-{go,jail,free,gotojail,chance,tax}.webp`）替换；现有 `SPECIAL_ICONS`/DOM 不动。
- 骰子：`monopoly.js` 渲染 dot 处（`FACE_DOTS`）增加 `data-face` 到 `.mono-die`；`.mono-die-dot{display:none}`；`.mono-die[data-face="1"]{background-position:0 0}` …6 面（3×2 精灵表 `dice-{day,night}.webp`，行优先）；保留 `.mono-dice`/`is-rolling`/`dice-sum`/动画与 `aria` 文本；主题切换切表。
- token：`.mono-token--black/.mono-token--white` 背景图 `token-{black,white}.webp`（160 显示 14–18px；去掉旧圆点渐变）；保留 `is-mine`/`is-hopping`；若 14–18px 辨识不足，可把 token 背景放大/提高对比或保留圆点底色。
- house/hotel：`.mono-house` / `.is-hotel` 背景 `house.webp`/`hotel.webp`（64px 源）；替换 CSS 方块；保留数量/颜色。
- P1：`.mono-board` 背景 `board-bg-{day,night}.webp`（1024，低对比、不遮文字/格子）；`.mono-buy`/`.mono-detail` 可叠 `property-card-*.webp`（低对比纸卡底）；先测文字对比度/375 布局。
- 验证：E2E 掷骰/日志/买地/轮次仍过；`test_forest_ui.py` 加新资源 200/加载/主题切换；375 无溢出；`mono-tile` 图标不遮名字/价格。

### 11.5 到货后顺序

1. 收 A（raccoon+avatar）→ `build_blender_assets.py --allow-missing` → 加 `.buddy-art--raccoon` 使用（CSS 已备）→ UI 测试把「浣熊过渡」断言改为 C 立绘 → 截图/回归。
2. 收 B（16 llk 图案）→ 改 `llk.js` 两行（data-kind）+ CSS → E2E 连连看/UI/截图。
3. 收 C（棋盘/棋子/grid.json）→ 先校验对齐 → 改 app.js 表现层（或走 blank 备选）→ 点击/五连/悔棋 E2E + 对齐检查。
4. 收 D（大富翁）→ 改 monopoly.js 表现属性 + CSS → E2E 大富翁/UI。
5. 收 E（背景/头像/装饰）→ CSS 覆盖 + 逐页对比度/性能检查；全量后更新 16 张截图与 README。
6. 每批：本地全回归（主题 47 / UI / E2E 66 / API 130 / 单元 63）→ 备份/tag → commit/push → 部署（等网络）→ 线上验证；`server.py` 无需再改（新资源都在 `/assets/blender/` 白名单内；`blender.css` 已在其下）。


## 12. 13:31 自动发布误覆盖游戏首页事故与修复（fix-g2-preview-deploy-1）

### 12.1 事故

- 12:06 重启的守候在 **13:31:06** 探测到 wkeeli 恢复 200，自动执行 `deploy_g2_preview.ps1`。当时部署包 `g2-batch1-preview-20261218-085706.tar.gz` 是在本地 `web/blender-preview/` 目录内直接打的，tar 条目为 `index.html` + `g2-batch1/...`，**缺少 `blender-preview/` 前缀**；脚本直接 `tar xzf` 到 `/opt/gomoku/web`。
- 后果：`/opt/gomoku/web/index.html` 被 gallery 首页覆盖（`/gomoku/` 标题变成「Blender 材质样例」）；g2 预览落到 `/gomoku/g2-batch1/`，目标 `/gomoku/blender-preview/g2-batch1/` 404；`web/blender-preview/index.html` 仍是旧 gallery（无 G2 入口）；watcher 因公网 404 在 13:31:51 / 13:32:52 / 13:33:38 重试同一错误解压（重复覆盖）。
- 根因：**打包路径错误 + 部署脚本缺少 tar 结构/游戏首页保护**；非 wkeeli 欠费残留、非游戏代码/服务配置问题。

### 12.2 修复（13:34–13:50）

1. **停止循环**：立即终止守候 job `pwsh-729ab969a36140e2`，检查并确认无残留 `watch_and_publish_g2|deploy_g2_preview` 进程；守候不再重启（预览已上线）。
2. **恢复/升级主站**：把 `gomoku-c-batch1-20261218-084645.tar.gz`（sha `45f250bf…`；`server.py`+`web/` C Batch1，不含 preview）部署到 dev → `py_compile` → `systemctl restart gomoku` → active、`/api/health` ok；`web/index.html` 恢复为「联机小游戏」的 C 集成版（C hero、三卡 C 图标、猫头鹰/小兔；大富翁浣熊仍 2D 过渡），与仓库 `web/index.html` 一致；故障 gallery index 留档 `/opt/gomoku/index.html.faulty-gallery-20261218`。部署前 `rooms=0`，无对局数据损失。
3. **重打正确预览包**：按 `blender-preview/index.html` + `blender-preview/g2-batch1/...` 打包（`g2-batch1-preview-fixed-20261218-133508.tar.gz`，57 条目全部 `blender-preview/` 前缀；13:50 更新页面文案为 `...-135020.tar.gz`，sha `7de6597af23335007760cb3baa43d112cd7b21b0698c40a4571a6ed0de8ffbf0`）；旧错误包移入 `deploy/bad/` 隔离，避免再次被自动选中。
4. **安全部署**：上传 → 远端再次校验 tar 结构 → 解压到 `/opt/gomoku/web/.preview-stage-*` → 只把 `blender-preview/index.html` 与 `blender-preview/g2-batch1/` 拷入 `web/blender-preview/` → 对比 `web/index.html` 前后 sha256 不变 → 删除 stage 与误落地的 `web/g2-batch1` → 校验标题「联机小游戏」。
5. **脚本加固**：
   - `scripts/deploy_g2_preview.ps1`：本地/远端强制 tar 全部在 `blender-preview/` 下且含 `blender-preview/index.html`、`blender-preview/g2-batch1/index.html`；旧格式直接拒绝；staging 提取、仅拷 preview；`web/index.html` 前后 sha + 标题硬校验；公网 game/g2 双 200 后才跑测试。
   - `scripts/deploy_batch1_main.ps1`：tar 结构校验（`server.py`+`web/`、无 preview）、备份 index/preview-index、解压后标题校验失败自动恢复备份、再重启。
   - `scripts/watch_and_publish_g2.ps1`：先探目标 URL（已 200 直接退出）、失败最多 3 次后停止；不再无限重试。
   - 两个脚本 `-CheckOnly` 已实测 READY（走正确包）；当前无守候/部署进程运行。

### 12.3 修复后线上验证（13:37–13:50）

- `https://wkeeli.cn/gomoku/` **200**，标题「联机小游戏」，含 `hero-home-day.webp`、非 gallery；`web/index.html` 线上 sha `6dfe6874…` 与修复后一致。
- `https://wkeeli.cn/gomoku/blender-preview/` **200**，旧 gallery 保留 + G2 入口（`g2-batch1/`）。
- `https://wkeeli.cn/gomoku/blender-preview/g2-batch1/` **200**；日/夜 contact sheet 均 **200 image/png**；旧误落 `/gomoku/g2-batch1/` → **404**（已清理）。
- 线上测试：**`test_g2_preview.py` 35 PASS**；**`test_blender_preview.py` 34 PASS**；**`test_forest_ui.py` 176 PASS**；**`test_e2e.py` 65 PASS + 1 条件跳过**（外链音乐 18s 未缓冲，第三方网络；总 66 项、0 失败）；无 console error/失败请求。
- 线上截图：`docs/screenshots/live-20261218/`（`home-desktop.png`、`home-mobile.png`、`g2-mobile.png`、`gallery-desktop.png`）；375/1440 无横向溢出、无错误。
- 后台服务：`gomoku.service` active、`/api/health` `{"ok":true,"rooms":0}`。

### 12.4 当前状态

- **C Batch1 主站已上线**（欠费期间积压的 `games-c-style-integration-1` 部署一并完成）：C hero、三卡 C 图标、猫头鹰/小兔 C 立绘；严格自动主题/无按钮；大富翁浣熊等 Batch2；旧 2D 备份/tag 保留可回滚；玩法/协议/语音/音乐未动。
- **G2 Batch1 预览已上线**，可发给 top：<https://wkeeli.cn/gomoku/blender-preview/g2-batch1/>（手机可看、免登录、noindex）；直链 `.../contact-sheet-day.png` / `contact-sheet-night.png`；总 gallery 入口已加。
- 事故只影响 `/gomoku/` 静态首页，13:31 误覆盖、约 13:37 恢复主站、13:38 恢复 G2 预览；无对局/数据损失；后续任何预览部署必须走加固后的脚本，禁止再用无前缀包。


## 13. G2 Batch2 集成记录（2026-12-18 14:00–14:10）

> dev2 在欠费恢复后产出并同步：**A 浣熊+头像、B LLK 16 图案、C 五子棋盘（完整+blank）/黑白石、D 大富翁 6 图标/骰子表/双色棋子/房屋旅馆、D2(P1) 盘面底/地契卡**；报告/联系表/脚本/下采样见 `docs/design/blender-samples/g2-batch2/`（`G2-BATCH2-REPORT.md`、`batch2/contact-sheet-*.png`、`batch2/G2-BATCH2-{manifest,grid,gomoku-verify}.json`）；原图留档 `assets-src/blender/out/final/c_watercolor/`（gitignored）与 dev2。

### 13.1 运行时 WebP（`tests/build_blender_assets.py`，`built 57; missing 0; failed 0`）
- **raccoon**：`characters/raccoon-{day,night}.webp` **33.2 / 33.4KB**（384×336 RGBA，≤60KB）；`avatars/raccoon.webp` 12.9KB（备用）。
- **LLK 16**：`llk/tile-01..16.webp` 160×160 RGBA **6.4–9.1KB**（≤14KB），01 苹果…16 蝴蝶。
- **五子棋**：`gomoku/board-{day,night}.webp` **131.9 / 103.9KB**（1024 RGB，≤140KB，含 15×15 网格）；备选 `board-blank-{day,night}.webp` 108.4/75.9KB（未启用）；`stone-{black,white}-{day,night}.webp` 5.1–5.8KB（128 RGBA，≤12KB）。
- **大富翁 P0**：`icon-{go,jail,free,gotojail,chance,tax}.webp` 6.9–7.5KB（160，≤14KB）；`dice-{day,night}.webp` **29.7 / 26.7KB**（384×256，≤35KB，3×2 行优先 1–6）；`token-{black,white}.webp` 7.7/6.7KB；`house.webp` 2.6KB、`hotel.webp` 2.5KB。
- **大富翁 P1**：`board-bg-{day,night}.webp` 55.6/67.1KB（1024 RGB，≤100KB）**已接入 `.mono-board` 背景**；`property-card-{day,night}.webp` 28.1/31.0KB（512 RGBA，≤40KB）**已压好、暂未启用**（避免文字对比度风险，留待下轮细化）。

### 13.2 代码/表现层改动（未动玩法/协议/语音/音乐/服务端）
- `web/index.html`：大富翁页浣熊 `<img class="buddy-art" src="assets/forest/char-raccoon.svg">` → `<span class="buddy-art buddy-art--c buddy-art--raccoon" aria-hidden="true">`（C 立绘日/夜，旧 SVG 保留回退）。
- `web/llk.js`：`paintTile` 设 `tile.dataset.kind = String(type)`；`paintEmpty` `delete tile.dataset.kind`；`paintClearing` 保留 `oldType` 的 data-kind 至动画结束；Emoji 文本/aria-label/消除/提示/胜负逻辑不变。
- `web/assets/blender/blender.css`：LLK 16 条 `--blender-llk: url("llk/tile-XX.webp")`；`.llk-tile[data-kind]` 隐藏 Emoji（`font-size:0;color:transparent`）、背景图 82% contain + 原柔光/选中/hint/消除动画；`.mono-tile-icon[data-kind=...]` 6 图标背景（容器 18–32px）；骰子 `data-face` 1–6 对应 `--blender-dice` 3×2 精灵表；`.mono-token` 13–19px 图像；`.mono-house` / `.is-hotel` 图像（6–9 / 11–16px）；`.mono-board` P1 盘底（日/夜）。
- `web/monopoly.js`：`updateTile` 对非地产特殊格写 `refs.icon.dataset.kind = type`，地产删除；现有 `data-face`、`.mono-token--black/white`、`.mono-house` 类复用；买地/租金/建房/抵押/回合逻辑未动。
- `web/app.js`：新增 `boardArt`/`loadBoardArt()`/`boardArtForTheme()`；进入五子棋房间时懒加载棋盘/棋子日/夜（`enterRoom` 内 `if (isGomoku) loadBoardArt()`；首页不加载）；`drawBoardBase` 有完整棋盘图时 `drawImage` 铺满（否则旧 Canvas 渐变/网格/星位回退）；`drawStone` 有棋子精灵时按其 86–90% 直径适配视觉半径（否则旧径向渐变回退）；落点/命中/悔棋/五连/比分/SSE/FX 层逻辑未动；Canvas 回退星位同步为 `(4,4)(4,12)(7,7)(12,4)(12,12)` 与源图一致。
- 对齐：`G2-BATCH2-grid.json` 留白 66.56px、步距 63.634286px（1024 基准）；Canvas `BOARD_PAD_RATIO=0.065` → pad 66.56、step=(1024−2×66.56)/14=63.634286，精确一致；dev2 校验源图线中心偏差 ≤0.53px；E2E 五连/点击/悔棋通过。
- `tests/build_blender_assets.py`：修复可选 `{t}` 项（P1/blank）展开；现构建 57 文件。
- `tests/test_forest_ui.py`：新增 Batch2 断言 **+52 项 → 228**（静态 webp 200/HEAD；浣熊 C 立绘；LLK 128 格全填/16 kinds/16 张加载/emoji 隐藏；五子棋棋盘+4 石加载+Canvas 像素随主题切换；大富翁图标/骰子/棋子/盘底日/夜）；`tests/capture_forest_screenshots.py` 增加 `--base` 支持线上实拍。

### 13.3 部署（安全包，不重启）
- 包：`C:\Users\26876\Desktop\游戏平台-deploy\gomoku-c-batch2-20261218-140148.tar.gz`（1.4MB，sha256 `310252f8bae2fc47301503a76ef933602ac4ee0168ab9c4afa81b9deecef160e`；69 条目**全部 `web/` 前缀**；含 new `web/index.html/app.js/llk.js/monopoly.js/assets/blender`，**不含 `server.py`/`blender-preview`**）。
- 部署：远端校验 `bad_non_web=0` + 必需资源存在 → 备份 `backup-web-before-batch2-20261218-1401.tar.gz`（旧 Batch1 静态）→ `tar xzf` 到 `/opt/gomoku` → 校验 `web/index.html` 标题「联机小游戏」/含 raccoon class/非 gallery → 核对 `web/blender-preview/index.html` 与 `g2-batch1/index.html` sha 前后不变（`PREVIEW_UNCHANGED`）→ **不重启 gomoku**（静态即时生效）；`web/index.html` 线上 sha `3fc681a2…` 与本地一致；`gomoku.service` active、health ok、rooms 正常。
- 回滚：`/opt/gomoku/backup-web-before-batch2-20261218-1401.tar.gz`（Batch1 C 静态）或 `/opt/gomoku/backup-before-c-integration-20261218-082854.tar.gz`（2D 全量）。

### 13.4 回归与线上验证（14:00–14:10）
| 检查 | 结果 |
|---|---|
| `test_forest_ui.py --base`（扩展后） | **228 PASS**（桌面/手机；含全部 Batch2 资产/日夜/像素/主题自动/CSP/375） |
| `test_e2e.py --base` | **65 PASS + 1 外链音乐条件跳过**（18s 未缓冲，第三方网络；总 66、0 失败；五子棋五连/悔棋/连连看提示消除/大富翁掷骰买地全过） |
| `test_g2_preview.py` | **35 PASS**（G2 预览未受影响） |
| `test_blender_preview.py` | **34 PASS**（旧 gallery 未受影响） |
| 本地 `test_theme.py` | **47 PASS** |
| 线上 Batch2 资产 | raccoon/llk tile-01/board-day/stone-white-night/icon-go/dice-day/token-black/board-bg-day 等均 **200 image/webp** |
| 首页性能（本地干净页） | 桌面 50 资源 / 2930KB / DCL 60ms；手机 49 资源 / 2871KB / DCL 60ms（首页不加载五子棋/LLK/大富翁新图；3D 增量仍在预算内） |
| 视觉截图 | `docs/screenshots/c-3d/batch2/` 16 张（4 页×日/夜×桌面/手机，**线上实拍**：C 棋盘墨玉/月光石、LLK 16 图案、大富翁浣熊+图标/骰子/棋子/盘底 P1；无横向溢出/console error/失败请求） |

### 13.5 备注
- 浣熊页/LLK/五子棋/大富翁 P0 已全 C 化；P1 盘底已启用，地契卡与 blank 备选资源已入库待后续；三页白天/夜晚截图已更新。
- 未做：Batch3（4 页背景、其余头像、UI 装饰/favicon）；`char_fox` 等其它头像；五子棋棋盘空白回退路径的实拍（仅数学验证 + 保留代码）。

### 13.6 dev2 最终交付计数（13:47 打包 / 13:49 同步）
- **43 资产** = 浣熊 3 + LLK 16 + 五子棋 8 + 大富翁 P0 12 + P1 4；**53 下采样**；**41 个 Batch2 `.blend`**（+Batch1 12 = 53）；4 张 contact sheet；manifest/sha **154/154 校验通过**；`G2-BATCH2-grid.json`/`gomoku-verify.json`；6 个脚本；报告 `G2-BATCH2-REPORT.md`（含 P1 §7）。
- 纯 CPU 渲染+后处理 **239.5s（4.0min）**（A 52.1 + B 53.4 + C 36.4 + D1 55.9 + P1 41.6）；窗口 13:37:44 开机→13:49 ≈12min，GPU 0%。
- 报告列出的弱项（不阻断，可后补）：浣熊夜偏亮/内耳偏金；LLK 苹果/橘/柠檬高光块偏大、西瓜偏扁、桃似苹果；五子棋日盘斑块略明显；token 黑白均为兔脸徽；mono_house 32px 细节略密。本机 175 文件 34.9MB 镜像与 `assets-src/blender/out/final/` 源资产均已留档；Batch2 全部已压 WebP 并上线。
- Batch3（E）未开始，等 top/lead 确认余额与开工；dev2 实例 13:37:44 起 Running，若不再继续需由含 token 会话 `linggou.ps1 status/stop`（本会话无 token，已转告 source）。


## 14. G2 Batch2 公网预览发布（publish-g2-batch2-preview，2026-12-18 14:17）

- **正式链接**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch2/>（手机可看、免登录、noindex）；4 张联系表直链：`.../g2-batch2/batch2/contact-sheet-{raccoon,llk,gomoku,monopoly}.png`；总 gallery 首页已新增 **NEW · G2 Batch2「C 风格全量成片」** 入口（含 4 张 sheet 直链），G2 Batch1 入口保留。
- **页面内容**：4 张 contact sheet（浣熊/头像、LLK 16、五子棋棋盘/备选/棋子、大富翁 P0+P1）+ **43 张缩略卡**（浣熊与头像 3、LLK 16、五子棋 8、大富翁 16），点击看同档 512/256/160/128 图；报告/manifest/sha256(.txt)/grid/verify 链接；移动优先 2 列（LLK 4 列）/桌面多列；`loading=lazy`；noindex + favicon。**只放缩略与 4 张 sheet（公开预览目录 8.0MB，52 文件），不含 1024 原图**（原图仍在仓库 `docs/design/blender-samples/g2-batch2/` 本机/远端留档）。
- **保留/未启用项（按 top 要求写入文档）**：
  - 大富翁 **`mono_property_card_{day,night}`（地契卡）**：已渲染/已压 WebP（28.1/31.0KB）并已随本页预览展示，但 **主站暂未启用**（避免文字对比风险，留待后续视觉评估）。
  - 五子棋 **`gomoku_board_blank_{day,night}`（空白盘备选）**：已压 WebP（108.4/75.9KB）并随本页预览展示；**主站未启用**（完整网格盘已使用；blank 为 Canvas 画线回退方案，留档）。
  - **`char_fox` 头像**：尚未制作/未接入；与其余头像（deer/squirrel/bird/bear）及 4 页背景、UI 装饰/favicon 一起 **留待 Batch3**（等 top 充灵豆后再开）。
  - `char_raccoon` 头像 `avatar_raccoon.png` 已压 12.9KB 备用（当前页头用立绘）；`char_fox` 不属于 Batch2 已交付范围。
- **部署包**：`C:\Users\26876\Desktop\游戏平台-deploy\g2-batch2-preview-20261218-141705.tar.gz`（7.97MB；sha256 `459d452e91157aeee4e68fafc4c80f468df01fc77a46eba93796635659ddf65e`；63 条目**全部 `blender-preview/` 前缀**：`blender-preview/index.html` + `blender-preview/g2-batch2/` 52 文件；不含游戏 index/server.py/g2-batch1 文件）。
- **安全发布流程（沿用加固）**：上传 → 远端校验 tar 全前缀 + 含两个 index + 4 sheet → 解压到 `/opt/gomoku/web/.preview-stage-g2b2` → 只拷 `blender-preview/index.html` 与 `g2-batch2/` → 校验 `web/index.html` sha 前后不变（`GAME_INDEX_UNCHANGED`）、`g2-batch1/index.html` sha 前后不变（`G2_BATCH1_UNCHANGED`）、无根路径 `web/g2-batch2` 误落 → 删除 stage → 标题「联机小游戏」仍为游戏首页；**未重启 gomoku**。
- **上线验证（14:18–14:20）**：
  - `https://wkeeli.cn/gomoku/blender-preview/g2-batch2/` **200 text/html**；4 张 contact sheet **200 image/png**；旧 gallery **200**（含 G2 Batch2 + Batch1 入口）；G2 Batch1 预览 **200**；游戏首页 **200「联机小游戏」**；`/gomoku/g2-batch2/` **404**（未误落）。
  - 新增 `tests/test_g2_batch2_preview.py`：**57 PASS**（免登录/标题/noindex/56 引用全 200：47 PNG + 3 HTML + 3 JSON + md/txt/svg；桌面 1440 与手机 375：4 sheets + 43 卡 = 47/47 图加载、无溢出、无 console error/失败资源/外链请求；旧 gallery/Batch1/游戏首页不受影响；根路径 404）。
  - `test_blender_preview.py`（更新计数：72 引用 / 67 PNG）**34 PASS**；`test_g2_preview.py` **35 PASS**；游戏主文件未动（UI 228 仍适用）。
  - 线上实拍：`docs/screenshots/live-20261218/g2-batch2-{mobile,desktop,mobile-cards}.png` 与更新后的 `gallery-desktop.png`（375 无溢出、无错误）。
- **回滚/影响**：本次只新增 `web/blender-preview/g2-batch2/` 并更新 `web/blender-preview/index.html`；主站/游戏/旧预览文件未改；如需撤回，恢复 `web/blender-preview/index.html` 为上一版并删 `g2-batch2/` 即可（有 deploy/bad 及备份可查）；预览无服务重启、无数据影响。

### 14.1 复核与访问注意（14:22–14:23）

- **带尾斜杠** `https://wkeeli.cn/gomoku/blender-preview/g2-batch2/` → **200 text/html**（HEAD 亦 200；`?v=1422` 200；标题「G2 Batch2 · C 水彩手绘 3D 全量成片」，43 卡 / 4 sheets）；4 张 sheet 均 200 image/png；总 gallery 200 含 Batch1/Batch2 入口；g2-batch1 200；主站 200。
- **不带尾斜杠** `.../blender-preview/g2-batch2` → **404**：现有 `server.py` 只对 `/blender-preview/` 根做补斜杠 302，未对子目录做；请始终使用带 `/` 的链接（如需无斜杠 302，可在下次维护窗口改 server.py preview 子目录重定向并重启 gomoku，避免在有在线房间时重启）。
- source 曾报 404，疑似探测时机早于 14:17 部署或少了尾斜杠；14:22 起已复核 200，页面/gallery 入口正常。

### 14.2 dev2 实例与 Batch3 候选（source 14:14 确认）

- **实例已 StopDesktop 关机（Stopped）**：13:37–14:14 约 37min（source 确认 ≈¥6；dev2 按 28.98/h 估算 ¥17.4，实际以阿里云账单为准）；Batch3 暂不启动、dev2 保持待命、**不开机/不渲染**，等 top 充值/发话。
- **Batch3 候选清单**（待 top 批准后按优先级）：E1 4 页背景（1600×1000 日/夜）→ E2 头像 deer/squirrel/bird/fox/bear → E3 `char_fox` 立绘 → E4 favicon/UI 小装饰；另含 Batch2 保留/微调项：`mono_property_card` 视觉启用（压好未启用）、`gomoku_board_blank` 回退实拍（备选未启用）、night board 云纹降一档、`mono_house` 简化、`token-black` 改小狐狸。**默认均不动现有上线版**。


## 15. G2 Batch3（E）集成与全量收尾（2026-12-18 14:35–15:05）

### 15.1 交付与构建（dev2 21 资产；137/137 sha；235.7s；实例 14:33–14:47 后停机）
- **E1 背景 8**：`backgrounds/bg_{home,gomoku,llk,monopoly}_{day,night}.png` 1600×1000 不透明；WebP（1600×1000 RGB）：home 131.7/69.0、gomoku 131.1/68.8、llk 131.5/125.0、monopoly 136.6/123.8KB（全部 ≤150KB）。
- **E2 头像 5**：`characters/avatar_{fox,deer,squirrel,bird,bear}.png` 512 → `avatars/*.webp` 192：fox 12.4、deer 12.3、squirrel 12.7、bird 12.3、bear 12.3KB（≤20KB）。
- **E3 char_fox**：`characters/char_fox_{day,night}.png` 1024×896 → `characters/fox-{day,night}.webp` 384×336 **31.7 / 30.9KB**（≤55KB）。
- **E4 favicon + UI 5**：`favicon/favicon_fox.png` 512 RGB → `web/assets/blender/favicon/`：`favicon-32.png` 1.0KB、`favicon-180.png` 23.5KB（PNG 合计 **24.5KB ≤30KB**）、`favicon-192.webp` 10.0KB、`favicon-512.webp` 31.0KB（`tests/build_favicon.py`，160 色量化/优化）。UI：`ui_deco_title` 10.8KB(256)、`ui_loading_mushroom` 8.6KB(192)、`ui_music_note` 7.0KB(128)、`ui_panel_paper` 29.6KB(512×384)、`ui_voice_mic` 10.0KB(160)。
- `tests/build_blender_assets.py` 现构建 **77 文件 / missing 0 / failed 0**（Batch1+Batch2+Batch3；Batch3 UI 实际命名 5 个与早期计划 leaf/flower/... 不同，已按实际映射）；`G2-BATCH3` 报告/联系表/manifest/下采样/脚本已入仓（原图/38 下采样/74 blends 本机+远端留档）。

### 15.2 集成改动（只动表现层；玩法/协议/语音/音乐/服务端未动）
- **背景**：`blender.css` 末尾按 `body[data-view="home|gomoku|lianliankan|monopoly"] .forest-wash` 日/夜 8 条规则；`mix-blend-mode:normal; opacity .86(day)/.9(night); cover`；保留 paper grain/fiber 叠层；**只匹配当前页当前主题**（UI 测试逐页断言仅 home+当前页背景请求，不载其它页；首页 3D 增量 408KB ≤550KB）。无 JS（无 data-view）仍回退旧 `wash-day.svg` → 主题测试 47 全过。
- **标题装饰**：隐藏旧 `.forest-branch` SVG；`.forest-bg::after` 用 `ui/deco-title.webp`（仅 `body[data-view="home"]` 显示，避免与三对局页背景灯笼/果树重叠）；无 JS 不显示。
- **头像**：`index.html` `.fh-deer` `<img>` → `assets/blender/avatars/deer.webp`（42px 原尺寸）；`blender.css` 覆盖 `.music-bar::before` → `avatars/squirrel.webp`、`.voice-widget::before` → `avatars/bird.webp`；`avatar_fox` 备用（分享/标题/空态），`avatar_bear` 备用（大富翁细节/空态，未强塞）；旧 `char-*.svg` 保留。
- **char_fox**：构建 `fox-{day,night}.webp`；`index.html` 增加 `og:title/description/image`（`characters/fox-day.webp` 为分享图）；不替换 Batch1 C hero（hero 自带场景更完整）；夜版备用。
- **favicon**：`index.html` 改为 `favicon-32.png` + `favicon-192.webp` + `apple-touch-icon 180` + `alternate favicon.svg`（旧 svg 保留）；`web/favicon.svg` 未删；favicon 文件均在 `/assets/blender/favicon/` 同源白名单内。
- **UI 装饰**：`ui_music_note` → `.music-title` 左侧 17px 音符；`ui_voice_mic` → `.voice-btn--main::before` 26px 图标（隐藏原 join/leave SVG；文字/aria/状态/静音按钮 SVG 保留，语音逻辑未动）；`ui_deco_title` → 首页月牙；`ui_loading_mushroom` → `.llk-root:empty::before` / `.monopoly-root:empty::before` 72px 背景（原文案保留）；`ui_panel_paper` → 大富翁 `.mono-detail` 日间纸牌面板（夜间保持深色卡保证文字对比；隐藏原 rose 细框避免双框）。全部装饰 aria-hidden/不新增焦点；E2E 语音/音乐/对局全过。
- **Batch3 候选落地**：`property-card` **已启用**为大富翁购买面板背景（日/夜对比调优：夜间标题/价格/备注改暖白文字；日间纸牌可读；UI/截图/E2E 通过）；`board-blank` **回退已启用**（`app.js` `boardArt.blank` 预载；完整网格盘失败时用 blank 盘 + Canvas 网格/外框/星位；`tests/test_board_fallback.py` 7 PASS，含线上拦截注入）；**微调未交付**（night board 云纹 / mono_house / token-black 小狐），按要求默认保持 Batch2 版不变。
- **测试更新**：`tests/test_forest_ui.py` **232 → 316**（+84 Batch3 断言：背景日/夜/仅当前页请求、首页装饰/头像/音符/favicon、语音话筒+小鸟、monopoly 面板/纸牌、静态 Batch3 资源 24 项等）；`tests/build_favicon.py` 新增；`tests/test_g2_batch3_preview.py` 新增 53；`tests/test_blender_preview.py` 计数更新为 76 引用/70 PNG。
- **保留/使用说明**：`char_fox`（OG 分享+备用）、`avatar_fox`（备用）、`avatar_bear`（备用）；`property-card`/`board-blank` 已启用；`ui` 5 件全部启用；旧 SVG/旧 wash/旧 favicon 保留回退。

### 15.3 部署（主站，安全包，不重启）
- 包：`C:\Users\26876\Desktop\游戏平台-deploy\gomoku-c-batch3-20261218-145248.tar.gz`（2.6MB；sha256 `4974b16407aaca36238fc22d577905bac61e8f9278e9cef5b9e8febdaef5edd8`；96 条目**全部 `web/` 前缀**、无 preview/server.py）。
- 远端：校验 tar → 备份 `backup-web-before-batch3-20261218-145248.tar.gz`（Batch2 静态）→ 解压到 `/opt/gomoku` → 校验标题「联机小游戏」/非 gallery/背景/favicon 存在 → 核对 `blender-preview/index.html`、`g2-batch1/index.html`、`g2-batch2/index.html` sha 前后不变（`PREVIEW_UNCHANGED`）→ **未重启 gomoku**；`web/index.html` 线上 sha `e689ceeb…` 与本地一致；`gomoku.service` active、`/api/health` ok（rooms 正常）。
- 回滚：`/opt/gomoku/backup-web-before-batch3-20261218-145248.tar.gz`（回 Batch2 C 静态）；再往前 `backup-web-before-batch2-20261218-1401.tar.gz`（Batch1 C）；`backup-before-c-integration-20261218-082854.tar.gz`（2D 全量）。

### 15.4 回归与线上验证（14:52–15:04）
| 检查 | 结果 |
|---|---|
| 线上 `test_forest_ui.py --base` | **316 PASS**（桌面+手机；C 背景仅当前页/主题、头像/装饰/favicon/语音话筒、property-card/blank fallback、主题自动/CSP/375 全过） |
| 线上 `test_e2e.py --base` | **66 PASS**（五子棋五连/悔棋/刷新、连连看提示配对进度、大富翁掷骰买地轮次、移动端、无 console error；本次音乐也缓冲成功） |
| `test_theme.py`（本地） | **47 PASS**（无 JS 仍 wash-day.svg；自动主题/无按钮/跨阈值/刷新） |
| `test_board_fallback.py`（线上） | **7 PASS**（拦截 board-day/night → blank 加载 + Canvas 网格；无其它错误） |
| 预览 | `test_g2_preview` **35**、`test_blender_preview` **34**（76/70 计数）、`test_g2_batch2_preview` **57**、`test_g2_batch3_preview` **53** 全 PASS；`/gomoku/g2-batch3/` 404 无根路径误落 |
| 线上 Batch3 资源 | home/monopoly-night 背景、deer、fox、deco-title、favicon-32/180 均 200；`/gomoku/` 200「联机小游戏」、favicon/og 引用存在 |
| 首页性能（线上 UI 实测） | 桌面：52 资源 / **3106KB** / DCL 646ms / load 3477ms；手机：52 资源 / **3049KB** / DCL 2095ms / load 3181ms；均 <3.4MB；2D 基线 2698KB → 3D 增量桌面 **+408KB ≤550KB**；仅加载 1 张当前页当前主题背景 |
| 线上实拍 | `docs/screenshots/c-3d/batch3/` 16 张（4 页×日/夜×桌面/手机）；`docs/screenshots/live-20261218/g2-batch3-{mobile,desktop,mobile-cards}.png`、更新 `gallery-desktop.png`；无溢出/无 console error/失败请求 |

### 15.5 G2 Batch3 预览（发布）
- **链接**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch3/>（200、手机可看、免登录、noindex）；3 张 sheet 直链 `.../g2-batch3/batch3/contact-sheet-{backgrounds,characters,ui}.png`；总 gallery 首页新增 **NEW · G2 Batch3「C 风格全量收官」**入口（Batch1/Batch2 入口保留）。
- 内容：3 sheets + 21 张缩略卡（背景 400→点开 800、头像 256、立绘 512、UI 128、favicon 256/64/192）；报告/manifest/sha256.txt；公开目录 **9.88MB / 38 文件**，不含 1600/1024 原图；`test_g2_batch3_preview.py` **53 PASS**（42 相对引用全 200：34 PNG + 4 HTML + JSON/md/txt/svg；桌面 1440/手机 375：3 sheets + 21 卡 = 24/24 图、无溢出/无 console error/失败资源/外链请求；旧 gallery/Batch1/Batch2/游戏首页不受影响；根路径 404）。
- 安全部署：`g2-batch3-preview-20261218-150103.tar.gz`（9.83MB；sha256 `939cb39daf520ecc1690a308ea2e77f3f503e7aa1ab2faaa716a5a24af8ee358`；48 条目全 `blender-preview/` 前缀）；远端 staging 解压 → 只拷 preview → 校验 game index、g2-batch1、g2-batch2 sha 前后不变（`GAME_INDEX_UNCHANGED` / `PREV_PREVIEWS_UNCHANGED`）→ 无根路径误落 → 未重启；旧 gallery 备份 `/opt/gomoku/blender-preview-index.bak-before-g2b3-20261218-150103`。

### 15.6 全量收尾宣告（C 风格 Batch1–3 = 100%）
- **主站 C 全量**：hero 场景 + 三卡图标 + 三游戏主角（猫头鹰/小兔/浣熊）C 立绘 + LLK 16 图案 + 五子棋 C 棋盘/棋子（含 blank 回退）+ 大富翁 6 图标/骰子表/双色棋子/房屋旅馆/盘底/购买面板地契卡 + 四页日/夜背景 + 标题月牙/音符/语音话筒/加载蘑菇/日间纸牌面板 + 5 头像（deer/squirrel/bird 上线，fox/bear 备用）+ char_fox（OG 分享/备用）+ C favicon；**严格自动主题（无按钮/无手动入口）**保留；**玩法/协议/语音/音乐/服务端未动**。
- **预览**：G0 gallery、G0 c-staging、G2 Batch1/Batch2/Batch3 全部在线；总 gallery 含三批入口。
- **截图**：`docs/screenshots/c-3d/batch1/`、`batch2/`、`batch3/`（各 16 张线上实拍）、`live-20261218/`（预览实拍）、旧 2D `forest/`。
- **提交/回滚**：全部 commit/push；tag `c-style-batch1-20261218`、`pre-c-integration-20261218`；备份链见 §15.3；工作区干净。
- **未做/备注**：Batch2 微调（night board mottle/mono_house/token-black 小狐）未交付，保持现状；`avatar_fox`/`avatar_bear` 备用；`char_fox` 夜版备用；无 Batch4/后续计划；dev2 实例 14:48 后已停机（Batch3 为最后一轮）。
- **最终收尾清单（taskId `games-c-batch3-integration-2`，15:12）**：[docs/FINAL-CLOSEOUT.md](FINAL-CLOSEOUT.md) —— 线上入口/交付清单/回归结果/部署与回滚/截图文档/剩余已知弱点/100% 核对表；15:12 复核 `/gomoku/`、gallery、G2 Batch1/2/3 预览与 3 张 Batch3 sheet、核心资源全 200；service active、health ok；工作区干净。
