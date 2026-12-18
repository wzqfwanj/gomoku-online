# C 水彩手绘 3D · 小范围集成 staging（G0 C 样例：hero + 五子棋图标）

> 任务：`games-c-style-integration-1` · top 已定 **C 水彩手绘 3D 主风格**（先 hero + 五子棋图标小范围验证）。  
> **本目录仅为 staging 效果图/说明，未部署到线上主站，主仓库代码/css 暂未改动**；主站仍是 2D 水彩版 + 严格自动主题。  
> 公网 staging 页：<https://wkeeli.cn/gomoku/blender-preview/c-staging/>（静态图，不触碰游戏；预览 gallery 原链接保持可用）。  
> 映射/清单/测试/回滚：[BLENDER-INTEGRATION-MAP.md](../BLENDER-INTEGRATION-MAP.md)。

> **更新（2026-12-18 08:40）**：dev2 G2 Batch 1 已到货并集成到主仓库（C hero 1040×1200 日夜、三卡 C 图标、猫头鹰/小兔 C 立绘；大富翁浣熊待下批）。Batch1 完整截图见 [docs/screenshots/c-3d/batch1/](../../screenshots/c-3d/batch1/home-day-desktop.png)，实测/回归/部署状态见 [BLENDER-INTEGRATION-MAP.md §9](../BLENDER-INTEGRATION-MAP.md) 与 [FAIRYTALE-IMPLEMENTATION.md §9.6](../../FAIRYTALE-IMPLEMENTATION.md)。本页下方 G0 staging 保留作早期 G0 记录。

## 先看这几张

| 对比（左=现线上 2D SVG；右=C 3D staging） | 日 | 夜 |
|---|---|---|
| 桌面 1440×900 | ![before-after-day](c-g0-before-after-day.png) | ![before-after-night](c-g0-before-after-night.png) |

- 桌面 C staging 原图：`c-g0-home-day-desktop.png` / `c-g0-home-night-desktop.png`
- 手机 375×1133 整页：`c-g0-home-day-mobile.png` / `c-g0-home-night-mobile.png`
- 图标可读性对照：`c-g0-icon-compare.png`（C 原始奶油圆底 / B 纸艺 / C 增强）
- 最终图标卡片近景：`c-g0-icon-c-final.png`

## staging 做法与文件（本地临时副本，未入主仓库）

- staging 副本：`C:\Users\26876\Desktop\游戏平台-staging-c`（复制当前 `web/` + `server.py`；本地服务 `http://127.0.0.1:18087/`，与线上/主仓库隔离）。
- 生成的 WebP（`staging/web/assets/blender/`）：

| 文件 | 来源（G0 C 1024） | Web 尺寸 | 质量 | 大小 | 预算 |
|---|---|---|---|---|---|
| `hero-fox-day.webp` | `c_watercolor_fox_day_1024.png` | 1024×1024 RGBA | q84 | **91.5KB** | ≤220KB |
| `hero-fox-night.webp` | `c_watercolor_fox_night_1024.png` | 1024×1024 RGBA | q84 | **88.8KB** | ≤220KB |
| `gomoku-icon-day.webp` | `c_watercolor_gomoku_icon_day_1024.png` | 192×192 RGBA | q88 | **12.0KB** | ≤22KB |
| `gomoku-icon-night.webp` | `c_watercolor_gomoku_icon_night_1024.png` | 192×192 RGBA | q88 | **10.6KB** | ≤22KB |
| B fallback（未引用） | `b_paper_gomoku_icon_*_1024.png` | 192×192 | q88 | 11.7KB / 12.3KB | 备用 |

- 页面改动（仅 staging）：
  1. `index.html` 引入 `assets/blender/blender-c.css`（在 forest.css 之后）；
  2. hero 两张 `<img>` → `assets/blender/hero-fox-{day,night}.webp`，加 `fh-art--c`，width/height=1024，alt 更新；
  3. 五子棋 `.fh-icon` 加 `fh-icon--c`（旧 inline SVG 保留在 DOM，仅 CSS 隐藏 → 可立即回退）。
- 关键 CSS（`blender-c.css` 摘要）：
  - Hero：`.fh-art--c{object-fit:cover;object-position:50% 50%;filter:drop-shadow(...)}`；`.fh-art-frame:has(.fh-art--c)` 改用更贴近 C 的暖阳/夜月渐变底；手机 `.fh-art--c{transform:scale(1.045);transform-origin:50% 60%}`。
  - 图标：`.fh-card--gomoku .fh-icon--c{background:transparent;box-shadow:none;filter:contrast(1.16) saturate(1.12) drop-shadow(...)}`；`::before` 与旧 `svg` 隐藏；`::after{inset:-4px;background:url("gomoku-icon-day.webp") center/contain no-repeat}`；`html[data-theme=dark]` 切 night 图与 `contrast(1.08)`；hover `rotate(-3deg) scale(1.04)`。
- 实测（Playwright + Clock 17:56→推过日落）：桌面 1440×900、手机 375×1133；日/夜自动切换正常；无 console error / 失败请求；无横向溢出；hero 1024 加载成功；两主题下 icon 资源仅当前主题 CSS 请求；严格 `style-src 'self'` CSP 下工作（无 inline style/data:）。
- 预算：3D 增量 ≈ hero 双图 180.3KB + 当前主题图标 ~11KB ≈ **191KB**（≤550KB）；首页总资源 ≈2.84MB（<3.4MB）。

## 关键判断：五子棋图标可读性

- **C 原始直接放在 66px 奶油圆底上**：水彩木牌偏浅、网格/5 连在 66px（手机 52px）不够清晰（见 `c-g0-icon-compare.png` 第一行）。
- 采用 **C 增强**：去掉奶油圆底与旧 wobble 环 + `contrast(1.16)/saturate(1.12)` + `::after` inset -4px（74px；手机 60px）→ 66px/52px 下木牌、网格、5 连清晰可辨（第三行）；**暂时不需要换 B**。
- B 纸艺图标已生成（192 WebP 11.7/12.3KB）作 fallback；如 lead/top 更偏好 B 的小图标清晰度，仅五子棋图标一键切 B（hero 与其它保持 C）。
- G2 新 `icon_*` 到位后沿用同一增强规则；如新图在 52px 仍不可读，再启用 B fallback。

## 待办（等 G2 Batch 1）

- dev2：`hero_home` 日/夜（1040×1200 或同等级）、`char_owl`/`char_bunny`（+ raccoon）、`icon_gomoku/llk/monopoly` 日/夜；到货后压缩 → 主仓库集成 → 回归 → 截图 → 部署。
- 主仓库集成前基线：tag `pre-c-integration-20261218`（`7bec341`）；dev 备份 `backup-before-c-integration-20261218-082854.tar.gz`（sha256 `6913a096…`）。
- 完整映射/测试项/回滚步骤见 [BLENDER-INTEGRATION-MAP.md](../BLENDER-INTEGRATION-MAP.md)。
