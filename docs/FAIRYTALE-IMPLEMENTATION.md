# 童话森林全站实现记录（FAIRYTALE-IMPLEMENTATION）

> 任务：`games-fairytale-impl-2`（C 柔化版全站实施）→ `games-blender-art-1`（严格自动主题修正 + Blender 3D 素材改造）；来源会话 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`  
> 线上地址：<https://wkeeli.cn/gomoku/>  
> 视觉设计依据：[DESIGN-FAIRYTALE.md](DESIGN-FAIRYTALE.md)（C 柔化版 v2）；Blender 3D 清单/规格：[BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md)  
> 实现截图（2D 水彩版，严格自动主题，无手动按钮）：[docs/screenshots/forest/](screenshots/forest/)

## 0. 最新状态（2026-12-18 08:00 Asia/Shanghai）

- **已上线**：C 水彩森系 · 柔化版 v2 全站 4 页（首页/五子棋/连连看/大富翁），自托管字体 ZCOOL KuaiLe + LXGW WenKai；玩法/规则/协议/WebRTC/SSE/语音/音乐逻辑未改；Caddy 未改。
- **已按用户反馈修正主题（本轮）**：**移除右上角主题切换按钮、所有手动切换/覆盖 UI、`?theme=` 入口与手动 API**；主题严格按本地现实时间自动（北纬约 30° 日出/日落近似，约 06:00–18:00 晨光、其余星夜）；跨过日出/日落自动换装；刷新/重新打开保持自动；不写 localStorage；旧 `gomoku:theme` 与 `?theme=day|night` 均被忽略；无 JS 固定优雅日间。**已重新部署并线上验证通过**。
- **Blender 3D 素材改造进行中（G0 正式样例已完成）**：dev2 于 **2026-12-18 08:12** 交付 3 套风格 × 3 资产 × 日/夜 = 18 张 1024 透明底 PNG（+512/256 共 54 张）、18 个 `.blend`、3 个可复现脚本、7 张 contact sheet、gallery/REPORT/manifest；本地官方包在 `docs/design/blender-samples/`（先看 `sheets/overview_day_night.png` 或 `index.html`；评审说明 `README-PLATFORM.md`），源资产在 `assets-src/blender/`（`.blend`/原始 PNG 本机留档不入库）。dev2 推荐 **C 水彩手绘 3D 主风格、B 纸艺图标/小尺寸备选**。完整素材清单+规格在 [BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md)，已同步 dev2 `/root/game-art/PLATFORM-MANIFEST.md`。**等 top 看正式样例选风格后再批量生产/替换**；当前线上仍为 2D 水彩版（本记录第 1–8 节），Blender 阶段见第 9 节。dev2 实例 08:12 起再次超时，续用远端需在带 token 的会话 `linggou.ps1 status/start`；本地产物已齐全。
- 最新代码提交：`23fa168`（严格自动主题 + Blender 清单 + 新截图）；`415d6bb`/`bd6b295` 文档与早期预览；G0 正式样例包随后提交；均已 push，详见 `git log`。

## 1. 本轮主题修正（严格自动，无手动入口）

### 1.1 用户反馈与改法

用户指出线上右上角「回到白天/入夜」切换按钮不应存在：白天黑夜必须严格按现实世界时间自动，不要手动切换。已执行：

- 删除 `web/index.html` 中 `#theme-toggle` 按钮（含太阳/月亮图标与「入夜」文案）；页脚改为「**跟随本地时间自动切换** · 小鹿点点提醒：约 06:00–18:00 为晨光，其余为星夜；跨过日出/日落时刻，森林会自己换装。」
- `web/forest.css` 删除 `.theme-toggle` 相关样式（原按钮桌面/手机/无 JS 分支），避免残留死样式。
- `web/theme-init.js` 重写为严格自动：删除 `manual`、URL `?theme=` 读取、`setManual/clearManual/toggle/isManual/manualTheme`、按钮文案/aria 更新；只保留 `computeAuto/getSunTimes/nextBoundary/current/start/refresh/onChange/applyAuto/handleBoundary`。首屏同步写入 `data-theme` 与 `data-theme-mode="auto"`、`meta theme-color`；定时到下一阈值换装；`visibilitychange/focus/pageshow` 重新判定；不写 localStorage、不读旧偏好。
- `web/app.js` 删除 `ui.themeToggle` 引用、`toggleTheme()` 与按钮点击绑定；`initTheme()` 仅 `ft.start()` + `onChange` 清 Canvas 调色板并重绘；`currentTheme()` 仍从 `data-theme` 读取，五子棋配色随自动主题重绘。
- **`?theme=day|night` 不再作为用户入口**：`theme-init.js` 已不读取；带着参数访问仍按本地时间自动显示（保留内部测试方式改为 Playwright Clock 模拟浏览器时间，不用 URL 参数）。旧 `gomoku:theme` 存储同样被忽略。

### 1.2 自动规则

- `LAT_DEG=30`，按本地日期的太阳赤纬近似 + 本地时钟正午对称，算日出/日落（分钟）；`[sunrise, sunset)` 为 `light`（晨光），其余 `dark`（星夜）。约 06:00–18:00 为晨光，冬夏有约 1 小时自然偏移（如 2026-03-20 约 06:02–17:58；2026-06-21 更早/更晚；12-21 更晚/更早）。纯前端、无网络、无定位、无外部接口。
- 页面保持打开：`setTimeout(nextBoundary - now)` 在下一日出/日落触发 `handleBoundary()` 自动换装并排下一个定时器；`visibilitychange`（切回标签）、`focus`、`pageshow` 也会按当前时间刷新并重排定时器（防休眠/后台节流）。
- 刷新/重新打开：`theme-init.js` 在 `<head>` 同步执行、早于样式表，直接按 `new Date()` 设 `data-theme`，无闪屏；刷新后仍是自动结果（不持久化任何手动状态）。
- 无 JS：`html:not([data-theme])` 固定奶油纸/日间狐狸/日间水彩底；`forest.css` 压过旧 `prefers-color-scheme: dark` 分支与旧主题按钮样式。
- 测试/截图：`tests/test_theme.py`、`tests/test_forest_ui.py`、`tests/capture_forest_screenshots.py` 用 **Playwright Clock** 固定/推进浏览器时间（如 17:56:30 → 推 5 分钟过日落 → 自动星夜），不依赖真实时刻，也不使用任何 URL 覆盖。

### 1.3 主题修正验证（本地 + 线上）

| 场景 | 结果 |
|---|---|
| 2026-03-20 05:59:30 自动星夜 → `run_for` 4 分钟跨日出 → 晨光 / auto | PASS |
| 2026-03-20 17:56:30 自动晨光 → `run_for` 5 分钟跨日落 → 星夜 / auto / theme-color `#15211D` | PASS |
| 正午/夜间刷新、重新打开 → 仍自动晨光/星夜；`themeMode=auto`；不写 `gomoku:theme` | PASS |
| 正午带 `?theme=night` → 仍晨光；夜间带 `?theme=day` → 仍星夜；旧 `gomoku:theme=dark` 正午不劫持 | PASS |
| 页面/JS 中无 `#theme-toggle`、无 `.theme-toggle`、无「回到白天/入夜/可手动临时切换」、无 toggle/setManual 等 API | PASS |
| 线上（`https://wkeeli.cn/gomoku/`）Clock 实测：17:56 晨光/auto、0 个按钮 → 推过日落 → 星夜/auto、夜间狐狸场景显示 → reload 仍星夜/auto → 带 `?theme=day` 仍星夜 | PASS |
| 无 JS + 系统深色偏好 → 日间（奶油底/墨绿标题/日间水彩/日间狐狸/三卡/0 按钮） | PASS |

详细断言数见第 5 节（主题专项 47 项）。

## 2. 改动文件（2D 森林版 + 本轮主题修正）

### 新增

| 文件 | 说明 |
|---|---|
| `web/forest.css` | 约 97KB 水彩森林视觉层：变量、背景、首页 `.fh-*`、对局头卡/头像牌、五子棋棋盘/按钮、连连看 `.llk-*`、大富翁 `.mono-*`、语音 `.voice-*`、音乐条 `.music-*`、Toast、响应式与 `prefers-reduced-motion`；本轮删去主题按钮样式 |
| `web/theme-init.js` | 首屏同步主题初始化（约 5.6KB）：严格自动（无手动/无 URL/无存储），`LAT_DEG=30`、`computeAuto/getSunTimes/nextBoundary`、阈值定时器、可见性刷新、`onChange` |
| `web/assets/forest/` 13 个原创 SVG | 狐狸日/夜场景、猫头鹰/小兔/浣熊（含小熊）/小鸟/松鼠/小鹿、wash 日/夜、纸张纹理（当前线上 2D 素材；Blender 替换后保留作回退/历史） |
| `web/assets/fonts/` | `ZCOOLKuaiLe-Regular.woff2` + OFL；`lxgw/` LXGW WenKai Regular/Bold 官方分片 194 个 woff2 + OFL；`LICENSES.md`（自托管、OFL-1.1） |
| `web/favicon.svg` | 森林蘑菇屋图标（Blender 定稿后可替换为 3D favicon） |
| `tests/test_theme.py` | 47 项：严格自动昼夜/阈值/刷新/无手动入口/旧 URL 与存储忽略/无 JS/首屏脚本顺序（Playwright Clock） |
| `tests/test_forest_ui.py` | 150 项：静态资源/路径穿越/4 页×日夜×桌面/手机/字体/图片/CSP/无外链/无横向溢出/音乐条不遮棋盘/焦点/性能（Clock 驱动日夜） |
| `tests/capture_forest_screenshots.py` | 16 张截图生成脚本（Clock 驱动日夜；不含任何 URL 主题参数） |
| `docs/screenshots/forest/*.png` | 4 页 × 日/夜 × 桌面/手机 16 张（已按严格自动主题重拍，无按钮） |
| `docs/BLENDER-ASSET-SPEC.md` | Blender 3D 全量素材清单+规格+预算+批次+集成/回滚+给 top 的样例评审问题 |
| `docs/design/blender-samples/` | **G0 正式样例包（dev2，2026-12-18 08:12）**：18 张 1024 + 512/256 共 54 张透明 PNG、7 张 contact sheet、`index.html` gallery、`REPORT.md`、`manifest.json`、`README-PLATFORM.md`（给 top 的选择页） |
| `assets-src/blender/` | dev2 Blender 源资产：3 个可复现脚本、BRIEF/README、`out/REPORT.md`、`out/manifest.json`、`out/sheets/`；`.blend`（约 103MB）与原始 PNG（约 19MB）本机/远端留档不入 git（已 gitignore） |
| `docs/FAIRYTALE-IMPLEMENTATION.md` | 本文件 |

### 修改

| 文件 | 改动 |
|---|---|
| `web/index.html` | C 柔化版首页/对局结构重写；保留所有旧 id/class/文案、严格 CSP、`.aurora`、语音/音乐控件；**本轮删除主题按钮**、页脚改严格自动说明 |
| `web/app.js` | 主题段改由 `FairytaleTheme` 自动驱动；**本轮删除 `themeToggle`/`toggleTheme`/点击绑定**；`data-view` 仅用于停靠音乐条表现；玩法/网络/协议未改 |
| `web/monopoly.js` | 仅 `GROUP_COLORS` 四组柔化色；其余未动 |
| `server.py` | 仅静态路由：`/forest.css`、`/theme-init.js`、`/assets/` 白名单 + 真实路径校验；API/SSE/WebRTC 信令未改 |
| `tests/test_e2e.py` | 主题段改为“严格自动/无按钮/无文案/无手动 API/刷新保持自动”；其余断言保留 |
| `README.md` | 更新为水彩森林版+严格自动主题+Blender 阶段说明、16 张截图、测试计数、目录 |
| `docs/DESIGN-FAIRYTALE.md` | 状态更新为已实施/已部署；补充“后续已移除主题按钮，严格自动为准”说明 |
| `.gitattributes` | `*.woff2`、`*.woff`、`*.png` 标 binary |

### 明确未改

`web/llk.js`、`web/llk.css`、`web/voice.js`、`web/voice.css`、`web/monopoly.css`、`web/style.css`、`web/playlist.json`、`web/MUSIC-CREDITS.md`、`deploy/*`、`/etc/caddy/Caddyfile`、音频文件；以及全部五子棋/连连看/大富翁规则、判定、状态机、API、SSE、WebRTC 信令。

## 3. 森林伙伴与视觉（2D 水彩版）

| 页面 | 主角 | 台词（装饰） | 小配角/装饰 |
|---|---|---|---|
| 首页 | 小狐狸阿栗 | “今天，也要一起玩呀” | 日/夜狐狸场景（太阳/蝴蝶/蘑菇/花草 ↔ 月亮/萤火）；三卡小徽章；页脚小鹿点点 |
| 五子棋 | 猫头鹰博士 | “落子前，先数三颗星” | 小雏鸟；水彩棋盘/苔绿+奶油棋子；黑白头像牌；计分牌 |
| 连连看 | 小兔绵绵 | “慢慢找，每一对都会遇见” | 蝴蝶/花草；四色柔化格；提示/重排纸按钮；进度条 |
| 大富翁 | 浣熊掌柜阿财 | “每一枚金币，都有它的故事” | 小熊伙伴、账本/金币；柔化 24 格、水彩骰子、现金卡、购买/详情/日志 |
| 语音浮窗 | 小鸟啾啾 | `title="小鸟啾啾 · 语音小伙伴"`；小鸟停在右上角 | 玫瑰/苔绿柔光说话点、静音/连接柔光状态 |
| 音乐条 | 松鼠栗栗 | 桌面首页/手机可见「松鼠栗栗」；松鼠停在左上；宽屏对局页收成右下角小挂件 | 播放/下一首/静音/音量保留；封面/曲名/署名保留 |
| 主题提醒 | 小鹿点点 | 首页页脚：“跟随本地时间自动切换 · 小鹿点点提醒：约 06:00–18:00 为晨光，其余为星夜；跨过日出/日落时刻，森林会自己换装。” | 桌面/手机显示 |

纯装饰角色不参与玩法、不发请求；`aria-hidden`/alt 处理；音乐/语音交互零改动。

## 4. 测试结果（2026-12-18 本地 + 线上）

### 4.1 本地（`http://127.0.0.1:18086`，Edge 无头）

| 套件 | 命令 | 结果 |
|---|---|---|
| API 冒烟 | `python tests/test_api.py --port 18086` | **130 PASS / 0 FAIL** |
| 既有浏览器 E2E | `python tests/test_e2e.py --port 18086` | **66 PASS / 0 FAIL**（含首页/音乐/语音连接·静音·释放·观战/五子棋五连·悔棋·比分·刷新/主题严格自动/连连看/大富翁/375px/控制台） |
| 大富翁单元 | `python tests/test_monopoly.py` | **63 PASS / 0 FAIL** |
| 主题专项（严格自动） | `python tests/test_theme.py --port 18086` | **47 PASS / 0 FAIL** |
| 森林 UI/资源/CSP | `python tests/test_forest_ui.py --port 18086` | **150 PASS / 0 FAIL** |

### 4.2 线上（`https://wkeeli.cn/gomoku/`，严格自动主题部署后）

| 套件 | 命令 | 结果 |
|---|---|---|
| 线上 E2E | `python tests/test_e2e.py --base https://wkeeli.cn/gomoku/` | **66 PASS / 0 FAIL** |
| 线上森林 UI/资源/CSP | `python tests/test_forest_ui.py --base https://wkeeli.cn/gomoku/` | **150 PASS / 0 FAIL** |
| 线上主题 Clock 实测 | 17:56 晨光→推过日落→星夜→刷新仍星夜→`?theme=day` 仍星夜；0 按钮 | **PASS**（见 1.3） |

线上 E2E 实测覆盖：音乐控件/默认关闭/点击真实播放（currentTime>0）/下一首/音量/暂停；**A/B 语音已连接、双向远端音轨、观战无语音、静音同步、退出释放/关闭**；五子棋建房/加入/落子/悔棋/五连/比分/重开/刷新保座；主题自动初始/无按钮/刷新保持；连连看建房/64 格/双方进度/提示/消除；大富翁建房/24 格/掷骰/买地成功/日志/轮次；移动端首页三卡与无横向滚动；控制台无错误。

### 4.3 性能基线（非硬性 SLA）

- 本地首页（不带 Clock 的干净页面）：桌面 49 资源 / 约 2.70MB / DCL≈77ms / load≈258ms；手机 48 资源 / 约 2.64MB / DCL≈75ms / load≈266ms（多次波动）。
- 线上手机 375 首页：48–49 资源 / 约 2.64–2.70MB / DOMContentLoaded 464–545ms / load 2.89–2.98s。
- 当前主要重量为 LXGW WenKai 官方 unicode-range 分片（约 2.0MB、25 个 woff2）；JS 约 0.23MB、CSS 约 0.39MB。Blender 3D 图片集成时必须按 [BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md) 的预算控制增量（首页 3D 图 ≤550KB、整页首屏 ≤3.4MB），必要时做懒加载/只加载当前主题/字体子集化。

## 5. 截图（严格自动主题，无切换按钮）

`docs/screenshots/forest/` 共 16 张（2026-12-18 07:44 用 Clock 固定日间/推过日落重拍）：

| 页面 | 桌面 1440×900 日 / 夜 | 手机 375 整页 日 / 夜 |
|---|---|---|
| 首页 | [home-day-desktop](screenshots/forest/home-day-desktop.png) / [home-night-desktop](screenshots/forest/home-night-desktop.png) | [home-day-mobile](screenshots/forest/home-day-mobile.png) / [home-night-mobile](screenshots/forest/home-night-mobile.png) |
| 五子棋 | [gomoku-day-desktop](screenshots/forest/gomoku-day-desktop.png) / [gomoku-night-desktop](screenshots/forest/gomoku-night-desktop.png) | [gomoku-day-mobile](screenshots/forest/gomoku-day-mobile.png) / [gomoku-night-mobile](screenshots/forest/gomoku-night-mobile.png) |
| 连连看 | [llk-day-desktop](screenshots/forest/llk-day-desktop.png) / [llk-night-desktop](screenshots/forest/llk-night-desktop.png) | [llk-day-mobile](screenshots/forest/llk-day-mobile.png) / [llk-night-mobile](screenshots/forest/llk-night-mobile.png) |
| 大富翁 | [monopoly-day-desktop](screenshots/forest/monopoly-day-desktop.png) / [monopoly-night-desktop](screenshots/forest/monopoly-night-desktop.png) | [monopoly-day-mobile](screenshots/forest/monopoly-day-mobile.png) / [monopoly-night-mobile](screenshots/forest/monopoly-night-mobile.png) |

说明：桌面 1440×900 视口；手机宽 375、高度取页面自然高度（首页 1133、五子棋 812、连连看 888、大富翁 812；大富翁出现购买/详情面板时会变长）。脚本：`python tests/capture_forest_screenshots.py --port 18086`。

## 6. 部署、备份与回滚

### 6.1 当前线上版本

- 运行时代码：`23fa168`（严格自动主题 + 2D 水彩版；`docs/FAIRYTALE-IMPLEMENTATION.md` 后续文档提交不改变运行时）。
- 部署：2026-12-18 07:49，`server.py` + `web/` 打包 `/opt/gomoku/deploy-strict-auto-20261218-074942.tar.gz`（约 10.35MB）→ dev 解压 → `py_compile` → `systemctl restart gomoku`；`active`；`/api/health` `{"ok":true,...}`。
- Caddy 未改；页面严格 meta CSP 保留；静态 `/forest.css`、`/theme-init.js`、ZCOOL/LXGW、SVG 资源均 200，路径穿越 404。

### 6.2 备份清单

| 备份 | 位置 / sha256 | 用途 |
|---|---|---|
| 原始极简版（实施前） | dev `/opt/gomoku/backup-prefairytale-20261217-231819.tar.gz`；sha256 `44ee7b47be9d6b073226d804a159b3b575b76d9934f7017e397638d34caad452`；本地源码备份目录 `C:\Users\26876\Desktop\游戏平台-backup-prefairytale-20261217-231819`；tag `pre-fairytale-impl-20261217` → `11544de`（已 push） | 回滚到最初极简版 |
| **2D 水彩版（严格自动前、含手动按钮）** | dev `/opt/gomoku/backup-forest-2d-before-strict-auto-20261218-074942.tar.gz`（9.9MB）；sha256 `87d748a3a71ec13fec5a6d4107d94ac489f90d578d1183129a923a6dfcd310c2` | 回滚本轮主题修正（恢复上一版 2D 水彩+手动按钮） |
| 当前严格自动 2D 版 | git `23fa168`（tag `forest-2d-strict-auto-20261218` → `415d6bb`，已 push）；dev 部署包 `deploy-strict-auto-20261218-074942.tar.gz`；Blender 集成前将另建新备份 | 回滚 Blender 改造到当前线上状态 |

### 6.3 回滚步骤

```powershell
# 1) 回滚本轮主题修正：恢复「2D 水彩版（含旧手动按钮）」备份
ssh dev "cd /opt/gomoku && tar xzf backup-forest-2d-before-strict-auto-20261218-074942.tar.gz && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"

# 2) 回滚到最初极简版（实施前）
ssh dev "cd /opt/gomoku && tar xzf backup-prefairytale-20261217-231819.tar.gz && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"
```

- 解压对应 tar 即恢复当时的 `server.py` + `web/`；Caddy 未改无需动；回滚后强刷浏览器（若浏览器缓存旧 CSS/JS；本站 `Cache-Control: no-cache`）并访问 <https://wkeeli.cn/gomoku/> 确认。
- 代码侧：`git revert 23fa168`（或回退到 `eaebe16`/`1d5fa21`/`11544de`）后重新 push/按原方式部署；不要只回退 `web/` 不回退 `server.py`（`/assets/` 路由由 server.py 提供）。
- 本轮主题修正的**不可逆点**：若回滚到 `backup-forest-2d-before-strict-auto`，主题按钮会回来（用户已明确不要）；因此除非线上严重故障，一般不建议回滚此层。Blender 集成阶段将新增「pre-blender-art」备份与 tag。

## 7. 已知问题与边界（2D 当前线上）

1. **主题是近似日照**：按北纬 30° + 本地时钟计算，不读取地理坐标；不同纬度有十几到几十分钟偏差；不处理夏令时/极昼极夜；换取无外网/无定位。用户如要求「本地真实日出日落」，后续可接浏览器定位（需授权）或按城市表；当前按用户「按本地时间/日出日落自动」的近似实现。
2. **严格自动，无用户覆盖**：用户无法临时切日夜（按本轮要求刻意如此）；测试/截图用 Playwright Clock 固定时间。若在日出/日落瞬间刷新，会得到切换后的新主题；定时器 +4s 余量正常。
3. **`llk.js`/`llk.css` 保留旧版**：视觉由 `forest.css` 末层覆盖；未改连连看 DOM/逻辑，64 格/提示/配对/进度测试通过。
4. **页面高度**：1440×900 下首页/五子棋/连连看一屏（无滚动），大富翁在购买/详情面板出现时约 977px（需轻微滚动）；手机首页 1133、五子棋 812、连连看 888、大富翁 812+（面板展开变长）；均无横向溢出；宽屏对局页音乐条停靠右下不遮棋盘，手机底部有留白/滚动到底时按钮不被音乐条遮挡。
5. **字体首屏体积**：约 2.0MB 分片（LXGW 官方 unicode-range）；`font-display: swap` 有短暂系统字体回退；主题色/布局不闪。Blender 集成时需控制图片预算，或另开字体子集化任务。
6. **无 JS**：游戏/音乐/语音不可用（原站如此）；只保证首页日间、三卡、页脚优雅可见。
7. **浏览器**：自动化用 Edge（Chromium）；SVG 滤镜 `url(#wobbleEdge)`、`backdrop-filter`、`dvh` 在旧浏览器可能降级为直边/纯色/较小棋盘；未在 Safari/Firefox 真机逐项验证。
8. **音乐**：Kevin MacLeod/Incompetech 外链 CC BY 4.0，用户点击播放才请求；页面加载阶段无外链；`media-src` 白名单保留；Caddy 宽 CSP 头未改，页面 meta CSP 严格。Blender 改造不得动音频/播放逻辑。
9. **测试房间**：线上 E2E/UI 创建的房间为内存态，服务重启即清空；不写磁盘/数据库。验证后已重启清空（`/api/health rooms:0`）。
10. **Blender 3D 尚未上线**：当前线上仍是 2D 水彩版；待 top 选风格并完成全量素材/集成后替换（见第 9 节与 [BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md)）。

## 8. 复现命令

```powershell
# 本地
python server.py --host 127.0.0.1 --port 18086
python tests/test_api.py --port 18086
python tests/test_e2e.py --port 18086
python tests/test_monopoly.py
python tests/test_theme.py --port 18086
python tests/test_forest_ui.py --port 18086
python tests/capture_forest_screenshots.py --port 18086

# 线上只读/交互复测（会创建临时房间，内存态）
python tests/test_e2e.py --base https://wkeeli.cn/gomoku/
python tests/test_forest_ui.py --base https://wkeeli.cn/gomoku/
```

## 9. Blender 3D 素材改造阶段（`games-blender-art-1`）

### 9.1 用户决定与分工

- 用户认为 2D 仍有「AI 味儿」，决定**游戏全部素材改用 Blender 建模**；dev2 有 Blender 5.3 / 4.5 LTS 与 NVIDIA GPU，`LG_API_KEY` 已存；SSH `dev2` 可用，`~/game-art/` 工作目录。
- 分工：**dev2/开发**（session `session-dbb84da2-b3d4-4704-9cef-83642de8898a`）建模/渲染/打包；**我（lead）**：主题先改、出清单/规格、协调样例、后续 WebP 压缩+替换+无玩法改动集成+测试/截图/部署/回滚。
- 已做的事：
  - 阅读 dev2 `~/game-art/BRIEF.md`（3 套样例：`a_clay`/`b_paper`/`c_watercolor` × `fox`/`mushroom_forest`/`gomoku_icon` × 日/夜，1024 透明 PNG + .blend；Cycles CPU）。
  - 写全量清单/规格 [BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md)，覆盖：hero/4 页日夜背景、7 位角色立绘+头像、3 游戏图标、LLK 16 图案、五子棋盘+黑白棋子、大富翁 6 特殊格图标+骰子 6 面精灵+黑白棋子+房屋/旅馆+地产卡/机会卡/底板、音乐/语音/装饰/弹窗/favicon、P0/P1/P2 批次、Web 尺寸/体积上限、首屏预算、集成技术路线（Canvas 绘制替换/对齐、LLK data-kind、骰子 sprite、只加载当前主题图、无内联/无 data:/CSP）、验收清单、回滚与风险。
  - 已发消息给 dev2/开发（taskId `games-blender-art-1`）确认样例 ETA/预览目录、要求先样例后全量、按 manifest 命名与预算；manifest 已同步到 dev2 `/root/game-art/PLATFORM-MANIFEST.md`。
- G0 正式样例已完成并镜像到本机：dev2 于 08:12 交付 18 张 1024 透明底 PNG + 512/256 两档（共 54 张）、18 个 `.blend`、3 个脚本、7 张 contact sheet、gallery/REPORT/manifest。官方预览包在 `docs/design/blender-samples/`（`REPORT.md`、`sheets/overview_day_night.png`、`index.html`），源资产在 `assets-src/blender/`；已给 top 准备评审页 `docs/design/blender-samples/README-PLATFORM.md`。早期 `docs/blender/samples/` 448 预览已由正式包取代并移出工作树（历史保留在 git）。

### 9.2 G0 正式样例（2026-12-18 08:12 交付，已镜像本机）

- **交付**：3 风格 × 3 资产（`fox` / `mushroom_forest` / `gomoku_icon`）× 日/夜 = **18 张 1024×1024 透明底 RGBA PNG** + 512/256 两档（共 54 张）+ 18 `.blend` + 3 个可复现脚本；全部 **Cycles CPU**，18 张纯渲染 518.7s（A 284.2 / B 145.9 / C 88.6；三路并行墙钟约 8 分钟，GPU 0%）。日/夜同机位/同姿态，主体留边 7.3–11.9%，无文字水印（QA 见 `REPORT.md` §6）。
- **存放**：正式预览/图包本机 `docs/design/blender-samples/`（`png/{style}/*_{1024,512,256}.png`、`sheets/` 7 张 contact sheet、`index.html` gallery、`REPORT.md`、`manifest.json`）；源资产 `assets-src/blender/`（`blender/style_*.py`、`out/blend/` 18 个、`out/png/`、`out/sheets/`、`out/REPORT.md`、`out/manifest.json`、`BRIEF.md`、`README.md`、`package.py`）。远端 `/root/game-art/out/` 同款。
- **先看**：`docs/design/blender-samples/sheets/overview_day_night.png`（一张总览）或打开 `docs/design/blender-samples/index.html`；单风格 `sheets/{a_clay,b_paper,c_watercolor}_sheet.png`；按资产横评 `sheets/compare_{fox,mushroom_forest,gomoku_icon}.png`。

| 风格 | 观感/强项 | dev2 建议（REPORT §4） |
|---|---|---|
| **A 手作黏土/毛毡玩具** `a_clay` | 粉嫩马卡龙黏土/软胶摆件，圆润治愈；狐狸偏粉橘奶油，夜=冷蓝+萤火/月牙；偏甜偏浅，需留意和奶油纸/苔绿对比度 | 吉祥物/周边/活动限定 |
| **B 低多边形纸艺绘本** `b_paper` | 折面纸艺+层叠纸片，立体童书感最强；橘狐/蘑菇屋/纸艺棋盘细节丰富，夜版深靛+金线+萤火对比强；**256px 图标最清晰**，品牌色保留最好 | 图标/小尺寸素材、全站 UI 素材库/批量扩展备选 |
| **C 水彩手绘 3D** `c_watercolor` | 水彩洗色/颜料沉积+纸纹+3D 体积，**最接近现线上 C 柔化版**；狐狸柔软有笔触、蘑菇林像水彩立体小景、棋盘像手绘木牌（日暖木/夜靛蓝+月光/萤火）；渲染最快（14.8s/张），256px 五子棋可读 | **推荐主风格**（hero/场景/全站）；若小图标模糊可仅图标混用 B |

> dev2 落地建议：先用 C 版替换首页 hero（fox）与五子棋页（gomoku icon）小范围 A/B 验证；若 256px 小图标纹理影响可读性，仅图标改用 B 版；其余角色沿用同款 1024 正交+透明底+日/夜脚本扩展。**样例仅供 top 选风格；未替换任何线上素材；当前线上仍为 2D 水彩版。**
> 实例状态：dev2 SSH 07:40–08:11:29 可用，**08:12:11 起再次超时**（ping 通、TCP 52899 不通）；本机产物已全部落盘，不受影响；批量生产/续用远端需在带 token 的会话 `linggou.ps1 status/start`（本会话无 `LG_API_KEY`，未操作控制台）。

### 9.3 后续步骤（G1→G4）

1. **top 选风格**（见 `docs/design/blender-samples/README-PLATFORM.md` 与 [BLENDER-ASSET-SPEC.md §7](BLENDER-ASSET-SPEC.md)）→ 我同步给 dev2；如对狐狸颜色/夜版亮度/构图有微调意见，先重渲关键样例确认；若 dev2 实例仍超时，需先在带 token 的会话 `linggou.ps1 status/start` 拉起再批量。
2. **Batch 1–3 全量**（dev2 按 manifest 出 PNG+blend+contact sheet；我逐批验收透明边/清晰度/日夜一致/体积）。
3. **集成**（只动表现层）：WebP 压缩、hero/背景/角色 CSS 背景主题切换、LLK `data-kind` 图案、五子棋棋盘/棋子 sprite（Canvas 对齐与 fallback）、大富翁骰子/特殊图标/token/材质；保留所有文案/id/焦点/aria；CSP 0 违规；无外链。
4. **回归**：主题 47、UI 150（更新为新资源断言/预算）、E2E 66、API 130、大富翁单元 63；新增 4 页×日/夜×桌面/手机新截图；性能对比；本地→备份/tag→部署→线上 E2E/UI→文档→回报。
5. **回滚**：已打基线 tag `forest-2d-strict-auto-20261218`（`415d6bb`，已 push）；集成前再在 dev 建 `backup-forest-2d-strict-auto-*.tar.gz`；如 3D 集成异常，用备份 tar + `systemctl restart gomoku` 回滚到本记录当前 2D 线上版；旧 SVG 保留在 `web/assets/forest/` 历史中。

### 9.4 公网样例 gallery（publish-blender-samples-link-1）

- **公网链接**：<https://wkeeli.cn/gomoku/blender-preview/>（手机/电脑免登录直接打开；noindex；走现有 `/gomoku/` Caddy 公开路由，无 SSO；`/gomoku/blender-preview` 无尾斜杠会 302 到带斜杠）。直链总览：<https://wkeeli.cn/gomoku/blender-preview/sheets/overview_day_night.png>。
- **内容**：`docs/design/blender-samples/` 全量部署到 dev `/opt/gomoku/web/blender-preview/`（66 个文件：index.html、favicon.svg、54 PNG、7 sheets、REPORT.md、manifest.json、README-PLATFORM.md）。展示图由 1024 改为 **512 档懒加载**（点击仍可看 1024 原图；54 张 1024/512/256 与 7 sheets 全部可访问）；加 `<meta name="robots" content="noindex, nofollow">` 与 favicon。
- **接入方式（最小静态路由）**：`server.py` 新增只读 `PREVIEW_PREFIX="/blender-preview/"` → `web/blender-preview/`（独立于游戏主文件；仅白名单扩展名 `.html/.css/.js/.png/.svg/.json/.md/.txt/...`；真实路径必须落在 `web/blender-preview/` 内，拒绝 `..`/编码穿越/目录列举）；`/blender-preview` 无尾斜杠 302（保留 `X-Forwarded-Prefix` 的 `/gomoku` 前缀）。未改 Caddy、游戏 HTML/JS/CSS/玩法/协议/语音/音乐。
- **部署**：`server.py` 备份 `/opt/gomoku/server.py.bak-before-blender-preview-20261218-082042`；新 `server.py` 上传 + `py_compile` + `systemctl restart gomoku`；预览目录 tar 解到 `/opt/gomoku/web/blender-preview/`。修复了首次解包路径 strip 错误（预览文件曾误落到 web 根，`web/index.html` 一度被覆盖；已立即从本地已知正确的游戏 index 恢复、把预览文件移入 `web/blender-preview/`、清理根目录残留，并回归验证主站正常；后续请勿用 `--strip-components=1` 解到 `web/`，正确做法是 `-C web/blender-preview` 解压或直接放在 `web/blender-preview/`）。
- **验证**：`tests/test_blender_preview.py`（新增，默认测线上）**34 PASS**：免登录 200、html、标题、noindex、非 SSO、无尾斜杠 302 `/gomoku/blender-preview/`、gallery 内 64 个相对引用全部 200（PNG 61 / SVG 1 / MD 1 / JSON 1）、54 PNG + 7 sheets 可访问、桌面 1440 / 手机 375 全新 context 下 18 卡片/11 sheet 链接、展示图 18/18 懒加载成功、无横向溢出、无控制台错误/失败资源、游戏主入口 `/gomoku/` 仍为联机小游戏+严格自动主题、`/api/health` 200。另回归线上 E2E 66、UI 150、API 本地 130/单元 63 均通过。
- **回滚**：恢复 `server.py.bak-before-blender-preview-20261218-082042` → `server.py`，`systemctl restart gomoku`，并删除 `/opt/gomoku/web/blender-preview/`；不影响游戏主文件。也可只保留预览路由不展示（删目录）。
- **当前线上主游戏未受影响**：仍是 2D 水彩版 + 严格自动主题；Blender 素材尚未替换。

### 9.5 C 主风格选定与 G0 staging（games-c-style-integration-1）

- **G1 决定**：top 选定 **C 水彩手绘 3D 为主风格**（先 hero + 五子棋图标小范围验证；若图标不可读再单换 B）。
- **G0 C staging 已完成（未上线主站）**：用 G0 C 样例在独立副本 `C:\Users\26876\Desktop\游戏平台-staging-c`（端口 18087）替换首页 hero → C 狐狸 WebP（1024×1024 q84，**91.5KB / 88.8KB**）；首页五子棋图标 → C 木牌 WebP（192×192 q88，**12.0KB / 10.6KB**）。
  - 图标：直接放 66px 奶油圆底偏浅、不可读；采用「去圆底 + 隐藏旧 inline SVG + `contrast(1.16)/saturate(1.12)` + `::after` inset -4px 放大」后 66px/52px 可读；B 纸艺图标（192 WebP 11.7/12.3KB）已备作 fallback，**暂不启用**。
  - 效果：before/after（左线上 2D、右 C 3D）、桌面 1440×900 与手机 375×1133 日夜截图在 [docs/blender/integration-preview/](blender/integration-preview/README.md)；公网 staging 页：<https://wkeeli.cn/gomoku/blender-preview/c-staging/>（静态图，不改游戏；预览 gallery 保持可用）。3D 增量约 **191KB**（hero 双图 + 图标；≤550KB），首页总资源约 2.84MB（<3.4MB）；严格 CSP 下无 console error/失败请求；375 无横向溢出；主题自动不受影响。
  - **未改主仓库/线上主站**；等 dev2 G2 Batch 1（dedicated hero、owl/bunny、3 图标）到货后按 [BLENDER-INTEGRATION-MAP.md](BLENDER-INTEGRATION-MAP.md) 整合。已向 dev2 派单 Batch 1（含 `hero_home` 1040×1200、`char_owl`/`char_bunny`、`icon_gomoku/llk/monopoly` 日/夜、`out/final/c_watercolor/{ID}/` + sha256/contact sheet/timings）。
- **已准备的集成材料**：[BLENDER-INTEGRATION-MAP.md](BLENDER-INTEGRATION-MAP.md)（资产→运行时文件/HTML/CSS/Canvas/JS 触点、回退、预算、测试项、执行顺序、风险）；G0 staging CSS/截图/说明在 `docs/blender/integration-preview/`。
- **回滚包**：dev `/opt/gomoku/backup-before-c-integration-20261218-082854.tar.gz`（sha256 `6913a0968df26bcc6fde5b4315965d20096afa7a642151f0157a9eeb6957f815`，server.py + web，不含 blender-preview）；tag `pre-c-integration-20261218` → `7bec341`（已 push）。回滚命令见映射文档 §7。
- **预览路由小增强**：`server.py` preview 路由支持子目录 index（`/blender-preview/c-staging/` → `.../index.html`）；备份 `server.py.bak-before-c-staging-dirindex-20261218`；原 `blender-preview/` gallery 34 项自测此前通过；c-staging 页 200、8 图加载/375 无溢出实测通过。（之后若本机到 `wkeeli.cn` 线路瞬断，重试即可；部署已完成。）

### 9.6 C 主风格 · G2 Batch 1 集成（2026-12-18 08:40）

- **到货**（dev2 `/root/game-art/out/final/c_watercolor/`，已镜像 `assets-src/blender/out/final/c_watercolor/`，原始 PNG 不入 git）：`hero_home_{day,night}.png` 1040×1200、`char_owl_{day,night}.png`、`char_bunny_{day,night}.png` 1024×896、`avatar_owl.png`/`avatar_bunny.png`、`icon_gomoku/llk/monopoly_{day,night}.png` 1024×1024。`char_raccoon` 尚未到货（大富翁页暂用旧 SVG 过渡）。
- **运行时 WebP（`tests/build_blender_assets.py`，全部 q88 即达标）**：`hero-home-{day,night}.webp` **132.0 / 98.1KB**（RGB，1040×1200）；`characters/owl-{day,night}.webp` **33.2 / 35.4KB**；`characters/bunny-{day,night}.webp` **23.9 / 26.2KB**（384×336，以最终源图重建为准）；`icons/{gomoku,llk,monopoly}-{day,night}.webp` **12.0/10.6、11.7/11.7、10.6/10.0KB**（192×192）；`avatars/owl.webp`/`bunny.webp` 11.9/11.2KB（备用）。全部低于单张上限。
- **集成（主仓库）**：新增 `web/assets/blender/`（14 WebP + `blender.css` + 备用头像）；`web/index.html` 加 `blender.css` 引用、hero 换 C 场景图（旧 SVG 保留回退）、三卡 `.fh-icon--c`（旧 inline SVG 保留仅隐藏）、猫头鹰/小兔 `<img>` → C 立绘 span（CSS 背景按 `html[data-theme]` 切日/夜，旧 SVG 保留）；`web/assets/blender/blender.css` 负责 hero cover、图标去圆底+对比/放大、角色 aspect/背景/投影；`web/forest.css`、`app.js`、`llk.js`、`monopoly.js`、`voice.js` 未动（玩法/协议/语音/音乐不动）。
- **图标可读性结论**：C 三图标（五子棋木牌 9×9+5 连、连连看水果果盘、大富翁森林小店+骰子金币）在 66px/52px 下均清晰可读（去掉奶油圆底 + contrast 1.14 + inset -4px 后）；**无需换 B**。旧 G0 C 图标/B 备选对照见 `docs/blender/integration-preview/c-g0-icon-compare.png`。
- **本地回归**：主题 **47 PASS**、UI/资源/CSP **176 PASS**（+26 项 C 资产/日夜/角色断言）、E2E **66 PASS**、API **130 PASS**、大富翁单元 **63 PASS**。首页性能：桌面 51 资源 / **2928KB** / DCL 52ms / load 203ms；手机 50 资源 / **2869KB** / DCL 59ms / load 209ms（2D 基线 2698KB → 3D 增量约 **+230KB** ≤550KB；总 <3.4MB）。无横向溢出、无 console error/失败请求、CSP 0 违规。
- **截图**：`docs/screenshots/c-3d/batch1/` 16 张（4 页×日/夜×桌面 1440×900/手机 375 整页；旧 2D 截图保留在 `docs/screenshots/forest/`）。首页 hero/三卡图标/猫头鹰/小兔已 C 化；大富翁页主角仍为 2D SVG（待 Batch 2 `char_raccoon`），棋盘/骰子等仍 2D（待 Batch 2）。
- **提交/标签**：`400accc`（集成）+ `58c37e9`（G2 报告/联系表/脚本入仓），已 push；tag `c-style-batch1-20261218` → `58c37e9`。G2 正式交付报告/联系表：`docs/design/blender-samples/g2-batch1/`（`G2-BATCH1-REPORT.md`、`contact-sheet-day/night.png`、`sizes/`）与 `assets-src/blender/G2-BATCH1-REPORT.md`；**dev2 于 08:40:20 再次超时**（10 个新 .blend 留远端，本机已有 14 原图+26 下采样+contact sheet+脚本+报告，不影响集成）。
- **部署状态**：本地已集成/回归通过、提交/tag 完成；**部署包已备好**：`C:\Users\26876\Desktop\游戏平台-deploy\gomoku-c-batch1-20261218-084645.tar.gz`（10.3MB；sha256 `45f250bfc1e548cf8308d818c780fc6f2f4e6ad7b84973d073aab8e0a0ee80eb`；含 server.py+web，排除 blender-preview）。部署：scp 到 `dev:/opt/gomoku/` → `cd /opt/gomoku && tar xzf gomoku-c-batch1-20261218-084645.tar.gz && systemctl restart gomoku` → 线上 E2E/UI/预览页 34。**注意：08:34 起本机与 dev2 到 `dev`(180.76.180.249) / `wkeeli.cn`(8.133.209.25) / dev1 的 SSH/HTTPS 均超时（GitHub 可达；本机 Clash 代理亦超时），疑似线路/机房暂时不可达；网络恢复即部署；若持续不通需由可访问 dev/aliyun 的会话协助执行部署包。** 公网预览页不改动。

### 9.7 G2 Batch1 公网预览页（publish-g2-batch1-preview）

- **目标链接**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch1/>（手机可看、免登录、noindex；总览直链 `.../g2-batch1/contact-sheet-day.png`、`.../contact-sheet-night.png`）；并在 `/blender-preview/` 首页加入绿色「NEW · G2 Batch1 C 风格成片」入口卡片（`g2-batch1/`）。
- **内容**：官方 G2 Batch1 包（`docs/design/blender-samples/g2-batch1/`：14 张原始 PNG + 26 张下采样 + 2 contact sheets + REPORT/manifest/sha256 + 4 脚本；约 20MB）→ 部署到 `web/blender-preview/g2-batch1/`，并新增移动优先 `index.html`（2 张 contact sheet 直接展示 + 14 张资产卡用 256/520 缩略，点图看 1024 原图；含 report/manifest 下载链接）。将 `G2-BATCH1-manifest.sha256` 复制为 `.sha256.txt` 以便复用白名单 `.txt` MIME（无需改 server.py）。
- **本地验证（`tests/test_g2_preview.py --base http://127.0.0.1:18086/blender-preview/g2-batch1/`）**：**35 PASS** — 200 text/html、标题/noindex/非 SSO/无外链 CDN、父 gallery 入口存在、2 张 contact sheet 200、40 个相对引用全部 200（34 PNG + 2 HTML + favicon + md/json/txt）、hero/characters/icons/512·256 下采样/REPORT/manifest 关键资源 200、桌面 1440/手机 375 均 14 卡+2 sheet、16/16 图加载、无横向溢出、无 console error/失败资源、旧 gallery/游戏首页仍正常。
- **部署包（待网络恢复执行）**：`C:\Users\26876\Desktop\游戏平台-deploy\g2-batch1-preview-20261218-085706.tar.gz`（19.5MB；sha256 `9f895a3cf0784700cdcd56b97a1311838940fec900fa7cf7ebb2fa6f09f1a2bf`；含 `blender-preview/index.html` + `blender-preview/g2-batch1/`）。部署：scp 到 `dev:/opt/gomoku/` → `cd /opt/gomoku/web && tar xzf /opt/gomoku/g2-batch1-preview-20261218-085706.tar.gz --no-same-owner`（**注意解压目录 `-C web` 且包内路径已含 `blender-preview/`，不要 strip-components**）→ 无需重启（静态文件即时生效）→ 线上跑 `tests/test_g2_preview.py` + `tests/test_blender_preview.py`。**不要**用 Batch1 主站部署包解压方式覆盖；预览包只动 `web/blender-preview/`。
- **状态（08:58）**：本地页面/测试/部署包已就绪并已 commit/push；**因 08:34 起本机到 `dev`/`wkeeli.cn`/dev2 线路仍全部超时（curl 000、SSH 22 超时；GitHub 可通），尚未能上传到 dev，线上 `g2-batch1/` 链接暂不可用**；网络恢复或由可访问 dev 的会话执行上述部署包后即生效。公网 gallery 旧首页/c-staging 仍为上一版（此前已上线），不受影响。


### 9.8 上线与 13:31 自动发布事故修复（13:50 最终）

- **上线**：欠费恢复后，13:31 守候自动发布；因旧预览包缺 `blender-preview/` 前缀误覆盖 `/opt/gomoku/web/index.html`（详情/修复/加固见 `docs/BLENDER-INTEGRATION-MAP.md` §12）。13:34 起停掉守候并修复，现 **C Batch1 主站**与 **G2 Batch1 预览**均已上线：
  - 主站：<https://wkeeli.cn/gomoku/> —— 标题「联机小游戏」；C hero（1040×1200 日/夜 WebP）+ 三卡 C 图标（五子棋/连连看/大富翁）+ 猫头鹰/小兔 C 立绘；大富翁浣熊暂留旧 SVG（待 Batch2）；严格自动主题/无按钮；`web/index.html` 与仓库一致。
  - 预览：<https://wkeeli.cn/gomoku/blender-preview/g2-batch1/>（免登录/手机/noindex；两张 contact sheet 直链；总 gallery 首页已加入口）；旧 gallery 保留且 34 项自测通过。
  - 旧错误预览包隔离至 `deploy/bad/`；正确预览包 `g2-batch1-preview-fixed-20261218-135020.tar.gz`（sha `7de6597a…`，57 条目全在 `blender-preview/` 下）；部署脚本已加 tar 前缀校验、staging 提取、游戏 index 前后 sha + 标题硬校验（旧前缀包将被拒绝）。
- **线上验证**：`test_g2_preview.py` **35 PASS**、`test_blender_preview.py` **34 PASS**、`test_forest_ui.py` **176 PASS**、`test_e2e.py` **65 PASS + 1 外链音乐条件跳过（总 66、0 失败）**；`/gomoku/g2-batch1/` 已 404 清理；线上截图 `docs/screenshots/live-20261218/`（home desktop/mobile、g2 mobile、gallery desktop）；`gomoku.service` active、health ok。
- **回滚**：主站回 C 集成前 2D：dev `/opt/gomoku/backup-before-c-integration-20261218-082854.tar.gz`（sha `6913a096…`）或 tag `pre-c-integration-20261218`；故障 gallery index 留档 `/opt/gomoku/index.html.faulty-gallery-20261218`；主站部署前备份 `/opt/gomoku/index.html.bak-before-batch1-*`。回滚后需 `systemctl restart gomoku`。


### 9.9 G2 Batch2 集成上线（14:00–14:10）

- **上线内容**：浣熊掌柜 C 立绘替换大富翁页旧 SVG；LLK 16 图案（160px WebP，`data-kind` 1–16）替换 Emoji（文本保留供读屏）；五子棋 C 水彩棋盘（含精确 15×15 网格）+ 黑白日/夜棋子（Canvas 回退保留）；大富翁 6 个特殊格图标、3×2 骰子精灵表（日/夜）、双色棋子、房屋/旅馆、P1 盘面背景；P1 地契卡 WebP 已备未启用。
- **资源**：Batch2 共压 43 张新 WebP（build 57 total；raccoon 33/33KB、LLK 6.4–9.1KB、board 132/104KB、stones 5–6KB、mono icons 7–8KB、dice 30/27KB、token 7–8KB、house/hotel 2.5KB、board-bg 56/67KB、property-card 28/31KB、blank 108/76KB），全部在预算内；`tests/build_blender_assets.py` 已修复 P1 可选 `{t}`。
- **测试**：UI **228 PASS**（+52 Batch2 断言）、E2E **65 PASS + 1 外链音乐条件跳过（总 66、0 失败）**、G2 预览 **35 PASS**、gallery **34 PASS**、主题 **47 PASS**；线上资产 200；首页性能 50 资源/2930KB（桌面）、49/2871KB（手机）；无 console error/失败请求/375 溢出。
- **部署**：`gomoku-c-batch2-20261218-140148.tar.gz`（1.4MB，sha `310252f8…`；69 条目全 `web/` 前缀、无 preview）安全解压；备份 `backup-web-before-batch2-20261218-1401.tar.gz`；不重启 gomoku；`web/index.html` 线上 sha `3fc681a2…` 与本地一致，标题「联机小游戏」；`blender-preview/index.html` 与 g2 页 sha 前后不变；`gomoku.service` active、health ok。
- **截图**：`docs/screenshots/c-3d/batch2/`（16 张线上实拍，日/夜×桌面/手机×4 页）；此前 Batch1 截图保留 `docs/screenshots/c-3d/batch1/`；线上 G2 预览与首页另见 `docs/screenshots/live-20261218/`。
- **回滚**：`/opt/gomoku/backup-web-before-batch2-20261218-1401.tar.gz`（回 Batch1 C 静态）；2D 全量仍为 `backup-before-c-integration-20261218-082854.tar.gz`。
- **未做/后续**：Batch3 背景/其余头像/UI 装饰/favicon；`property-card` 视觉启用待评估；`board-blank` 备选未启用；五子棋星位/网格数据见 `docs/design/blender-samples/g2-batch2/batch2/G2-BATCH2-grid.json`。


### 9.10 G2 Batch2 公网预览上线（14:17–14:20）

- **链接**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch2/>（手机可看、免登录、noindex）；4 张联系表直链 `.../g2-batch2/batch2/contact-sheet-{raccoon,llk,gomoku,monopoly}.png`；总 gallery 首页新增 **G2 Batch2「C 风格全量成片」**入口（Batch1 入口保留）。
- **内容**：4 张 sheet + 43 张缩略卡（512/256/160/128 档）+ 报告/manifest/sha256.txt/grid/verify；公开目录 8.0MB/52 文件，不含 1024 原图（原图在仓库 `docs/design/blender-samples/g2-batch2/` 留档）。
- **安全部署**：`g2-batch2-preview-20261218-141705.tar.gz`（7.97MB，sha `459d452e…`，63 条目全 `blender-preview/` 前缀）；远端 staging 解压、只拷 preview、校验 `web/index.html` 与 `g2-batch1/index.html` sha 前后不变、无根路径误落；**未重启 gomoku**；主站未动。
- **验证**：`test_g2_batch2_preview.py` **57 PASS**（56 引用全 200；桌面/手机 47/47 图；无溢出/无 console error/失败资源/外链请求；旧 gallery 34、Batch1 35、游戏首页 200、根路径 g2-batch2 404）；`test_blender_preview.py` **34 PASS**（更新 72 引用/67 PNG）；`test_g2_preview.py` **35 PASS**。线上实拍 `docs/screenshots/live-20261218/g2-batch2-{mobile,desktop,mobile-cards}.png`、`gallery-desktop.png`。
- **保留/未启用（已写入文档）**：`property-card`（地契卡）已压好/预览展示但主站暂未启用；`board-blank` 备选已压好/预览展示但主站未启用；`char_fox` 头像及其余头像（deer/squirrel/bird/bear）、4 页背景、UI 装饰/favicon **留待 Batch3**（等 top 充灵豆后再开）。`avatar_raccoon` 已压 12.9KB 备用。

### 9.11 收尾复核与 Batch3 候选（14:14–14:23）

- **G2 Batch2 预览复核**：`https://wkeeli.cn/gomoku/blender-preview/g2-batch2/` 带尾斜杠 **200**（HEAD/`?v=1422` 亦 200；43 卡/4 sheets，标题正确）；4 张 sheet 200 image/png；gallery 200（Batch1/Batch2 入口）；g2-batch1 200；主站 200。**无尾斜杠 `.../g2-batch2` 目前 404**（server.py 仅对 `/blender-preview/` 根补斜杠，子目录未做）；链接请带 `/`；无斜杠 302 可列入下次维护窗口（避免在线房间时重启 gomoku）。
- **dev2 实例**：source 14:14 确认已 StopDesktop **Stopped**（13:37–14:14 ≈37min，source 确认 ≈¥6；按 28.98/h 估算 ¥17.4，以账单为准）；**Batch3 暂不启动**，dev2 待命、不开机；等 top 充值/发话。
- **Batch3 候选**：4 页背景、5 头像（deer/squirrel/bird/fox/bear）、`char_fox` 立绘、favicon/UI 装饰；以及 Batch2 保留/微调项：`mono_property_card` 视觉启用、`gomoku_board_blank` 回退实拍、night board 云纹降档、`mono_house` 简化、`token-black` 小狐狸。默认不动现有上线版；获批后按 E1→E4 推进。


### 9.12 G2 Batch3（E）全量收尾（14:35–15:05）

- **交付/构建**：dev2 21 资产（E1 背景 8：1600×1000 → WebP 69–137KB；E2 头像 5：12–13KB；E3 char_fox 日/夜 31.7/30.9KB；E4 favicon + UI 5）→ build **77 文件/0 missing**；favicon 32/180 PNG 合计 24.5KB + 192/512 WebP；`tests/build_favicon.py` 新增；原图/下采样/blends/报告/联系表已入仓（原图/Blends 本机+远端留档）。
- **上线**：四页背景（`body[data-view]` 日/夜，仅载当前页/主题；3D 增量 +408KB ≤550KB；无 JS 仍旧 wash）；C 头像（deer 页脚、squirrel 音乐条、bird 语音浮窗；fox/bear 备用）；`char_fox` OG 分享+备用；C favicon（32/180/192/512）；UI 5 件全部启用（首页月牙、音符、语音话筒、加载蘑菇、日间纸牌面板）；`property-card` 已用于购买面板（夜对比调优）；`board-blank` 回退已启用并注入测试；Batch2 微调未交付保持现状。
- **测试**：线上 UI **316 PASS**、E2E **66 PASS**（音乐也成功）、theme 47（本地）、board-fallback 7（线上）、G2 Batch1 35、gallery 34（76/70）、G2 Batch2 57、G2 Batch3 53 全 PASS；首页性能线上桌面 52 资源/3106KB、手机 52/3049KB，均 <3.4MB；`web/index.html` sha `e689ceeb…` 与本地一致；预览未动；未重启 gomoku。
- **部署**：主站 `gomoku-c-batch3-20261218-145248.tar.gz`（sha `4974b164…`，96 条目全 `web/` 前缀）；备份 `backup-web-before-batch3-20261218-145248.tar.gz`；预览 `g2-batch3-preview-20261218-150103.tar.gz`（sha `939cb39d…`，48 条目全前缀）。
- **预览**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch3/>（3 sheets + 21 卡；gallery 新增 Batch3 入口，Batch1/2 保留）；实拍 `docs/screenshots/live-20261218/g2-batch3-*.png`。
- **截图**：`docs/screenshots/c-3d/batch3/` 16 张线上实拍（4 页×日/夜×桌面/手机）；`live-20261218/` 预览实拍。
- **收尾**：C 风格 Batch1–3 **100%** 上线；严格自动主题保留；玩法/协议/语音/音乐/服务端未动；文档/README/截图/回滚/提交全部同步；Batch3 为最后一轮，dev2 实例已停机（14:48 后）。


### 9.13 音乐播放列表森林童话版（2026-12-18 15:43，taskId `games-music-playlist-curate`）

- top 新需求：旧 7 首偏 upbeat/Pop/Electronica/Rock 不搭 → 用 Incompetech `pieces.json`（1,443 首）按 feel/genre/编制重选 **8 首纯器乐**：Morning / The Forest and the Trees（保留）/ Windswept / Enchanted Journey / Melodie Victoria / Water Lily / Midnight Tale / Heartwarming（保留）；BPM 60–89，竖琴/钢琴/八音盒/木吉他/长笛/轻弦乐/鲁特琴，无 vocals/强节奏/电子/摇滚；22:24 / 49.65MB，首曲 3.07MB、`preload=none` 不预加载。
- 核对：`pieces.json` 200（881,512B）+ `genre.json` 200（855B，24 流派）；8 首真实 title/filename/length/instruments/genre/bpm/feel 精确匹配；**HEAD 全部 200**，Content-Length 与 `sizeBytes` 一致；Morning Range 206 + ID3v2；CC BY 4.0/署名/来源不变；详 `web/MUSIC-CREDITS.md` 与公开副本 <https://wkeeli.cn/gomoku/assets/MUSIC-CREDITS.md>。
- 展示：仅 `app.js` 展示层新增保留 `length`、播放时第二行 `Kevin MacLeod · <mood> · <length>`、title 属性含 mood/length、attemptPlay 后即时刷新；**播放/切歌/音量/静音/看门狗/音效/按钮/HTML/语音/服务端未改**；`web/playlist.json` 新单（字段结构不变 + vibe/fit），`web/MUSIC-CREDITS.md` 重写。
- 验证：线上 playlist 200（8 首首曲 Morning）；线上 UI **316 PASS**；线上 E2E **68 PASS**（+2：首曲 Morning、音乐条显示作者·情绪·时长；含外链音频实际播放 currentTime>0）；本地 API 全部通过（+4 playlist 断言）；本地 E2E 67+1 跳过（15:25 源站慢）；theme 47；预览 35/34/57/53 保持。线上三态实播（桌面日/夜、手机）均 readyState=4/currentTime>0，暂停/下一首正常；截图 `docs/screenshots/music-playlist/`。
- 部署：静态 `gomoku-music-curate-20261218-153922.tar.gz`（sha `74895cb8…`）+ credits/assets；备份 `backup-music-before-curate-20261218-153922.tar.gz`；未动 server.py、未重启、预览未动。
- 已知：Incompetech 15:20–15:40 曾慢（约3–4KB/s；E2E 条件跳过），15:43 恢复实播通过；8 首合计 49.65MB 较旧大但按需单曲；根路径 MUSIC-CREDITS.md 不在 server 白名单（原状），公开副本 `/assets/MUSIC-CREDITS.md` 200；C 收尾状态不变。


### 9.14 SFX 音效系统（2026-12-18 16:20，taskId `games-sfx-system`）

- top 新需求「游戏音效呢」：新增 `web/sfx.js`（约 15KB；部署副本 `web/assets/sfx.js` 字节一致，经 `/assets/` 白名单立即上线、**未重启 gomoku**）；纯 Web Audio API 运行时合成（sine/triangle + ADSR/下滑滑音），0 音频文件、无外链/无 fetch/离线可用；38 个音色；master gain **0.28**；同音 **60ms** 节流；首次 `pointerdown`/`keydown`/`click` 才创建/恢复 AudioContext；无 AudioContext/关闭时静默 no-op 不报错。
- 覆盖：全局按钮/卡片（click 捕获，早于业务置 disabled）/弹窗开合/轮到你了/禁用/错误；五子棋落子黑 196→132Hz、白 262→174Hz 木质“嗒”（两者音高不同）、悔棋、五连、胜/负/平；连连看选牌/取消/配对成功八音盒上行 659→988Hz/配对失败/提示/连击/清盘/胜负；大富翁掷骰（4 滚动木敲+落定）、移动落格、买地、付租、过起点、建房/旅馆、进监狱/出狱、破产/胜负（由新日志语义+状态差异映射，不改规则/文案）。详见 `docs/SOUND-DESIGN.md` 事件表。
- 开关：音乐条内 `#sfx-toggle`（喇叭 icon +「音效」；`aria-label="关闭音效|开启音效"`、`aria-pressed="true|false"`、title；默认开；`localStorage['gomoku:sfx:enabled']`；独立于音乐静音；`data-sfx-skip`）；桌面/对局/375 手机不破版；与 BGM/语音独立并可同时。
- 测试：新增 `tests/test_sfx.py` **66 PASS**（AudioContext stub 断言振荡器/频率/滑音/ADSR/master gain、开关持久化、无 AudioContext 不报错、真实语义事件：五子棋黑/白/悔棋/五连/胜负、LLK 提示/选牌/上行两音/失败、大富翁掷骰/移动/买地；手机 375；console 无错）；回归 UI **316 PASS**（本地+线上）、E2E **68 PASS**（本地；线上见 `FINAL-CLOSEOUT` §8）、theme 47、预览 35/34/57/53 全过；真实 AudioContext 线上点击无错误/无失败请求/375 无溢出。
- 上线：`gomoku-sfx-20261218-161218.tar.gz`（sha `51c7da99…`，7 条目全 `web/` 前缀）+ 备份 `backup-before-sfx-20261218-161218.tar.gz`；`web/index.html` 线上 sha `9316c1a3…`；预览未动；`/assets/sfx.js` 200；`/sfx.js` 404 为当前进程白名单原状（页面引用 assets 副本；源文件 `web/sfx.js` 一致）；未改 `server.py`、未重启。
- 截图：`docs/screenshots/sfx/`（sfx-home-day/night、sfx-music-bar-day/night、sfx-mobile-gomoku-on/off、live-home-day-sfx-on/off、live-home-mobile-sfx-on/off、live-gomoku-sfx-on 等 12+ 张）；文档：`docs/SOUND-DESIGN.md` 新建、README/`FINAL-CLOSEOUT` §8 更新。
