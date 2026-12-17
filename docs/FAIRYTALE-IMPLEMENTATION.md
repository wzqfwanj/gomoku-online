# 童话森林全站实现记录（FAIRYTALE-IMPLEMENTATION）

> 任务：`games-fairytale-impl-2`（C 柔化版全站实施）→ `games-blender-art-1`（严格自动主题修正 + Blender 3D 素材改造）；来源会话 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`  
> 线上地址：<https://wkeeli.cn/gomoku/>  
> 视觉设计依据：[DESIGN-FAIRYTALE.md](DESIGN-FAIRYTALE.md)（C 柔化版 v2）；Blender 3D 清单/规格：[BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md)  
> 实现截图（2D 水彩版，严格自动主题，无手动按钮）：[docs/screenshots/forest/](screenshots/forest/)

## 0. 最新状态（2026-12-18 08:00 Asia/Shanghai）

- **已上线**：C 水彩森系 · 柔化版 v2 全站 4 页（首页/五子棋/连连看/大富翁），自托管字体 ZCOOL KuaiLe + LXGW WenKai；玩法/规则/协议/WebRTC/SSE/语音/音乐逻辑未改；Caddy 未改。
- **已按用户反馈修正主题（本轮）**：**移除右上角主题切换按钮、所有手动切换/覆盖 UI、`?theme=` 入口与手动 API**；主题严格按本地现实时间自动（北纬约 30° 日出/日落近似，约 06:00–18:00 晨光、其余星夜）；跨过日出/日落自动换装；刷新/重新打开保持自动；不写 localStorage；旧 `gomoku:theme` 与 `?theme=day|night` 均被忽略；无 JS 固定优雅日间。**已重新部署并线上验证通过**。
- **Blender 3D 素材改造进行中**：dev2 的 3 套风格样例预览（手作黏土/毛毡、低多边形纸艺、水彩 3D，各 fox / mushroom_forest / gomoku_icon × 日/夜共 18 张）已全部拉回并制作对比联系表 `docs/blender/samples/contact-sheet-3styles.png`；完整素材清单+规格已写入 [BLENDER-ASSET-SPEC.md](BLENDER-ASSET-SPEC.md) 并同步到 dev2 `/root/game-art/PLATFORM-MANIFEST.md`。**等 top 看样例选风格后再批量生产/替换**；当前线上仍为 2D 水彩版（本记录第 1–8 节），Blender 阶段见第 9 节。
- 最新代码提交：`23fa168`（严格自动主题 + Blender 清单 + 新截图；已 push）；文档/截图如有后续微调见 `git log`。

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
| `docs/blender/samples/` | 从 dev2 拉回的 3 套风格预览（a_clay 6 张、b_paper 6 张、c_watercolor 6 张；各 3 资产 × 日/夜）+ 对比联系表与单风格大图（详见第 9 节） |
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
- 已从 dev2 拉回 3 套完整预览到 `docs/blender/samples/`：`a_clay` 6 张、`b_paper` 6 张、`c_watercolor` 6 张（各 fox / mushroom_forest / gomoku_icon × 日/夜）；已合成 `contact-sheet-3styles.png` 与三张单风格大图；详见 9.2 与 `docs/blender/samples/README.md`。

### 9.2 三套样例现状（截至 2026-12-18 08:00 左右）

| 风格 | 目录 | 当前可用 | 观感速记（供 top 选择参考，不替 top 决定） |
|---|---|---|---|
| A 手作黏土/毛毡玩具 `a_clay` | `docs/blender/samples/a_clay/` | fox 日/夜、mushroom_forest 日/夜、gomoku_icon 日/夜（预览 448×448；dev2 还在正式 1024 输出/打包） | 粉嫩马卡龙色黏土/软胶玩具感；圆润治愈、低攻击性；狐狸偏粉橘/奶油；蘑菇林像黏土摆件；五子棋图标厚实有童趣。可能偏甜/偏浅，需留意与现有奶油纸+苔绿品牌色的对比度。 |
| B 低多边形纸艺绘本 `b_paper` | `docs/blender/samples/b_paper/` | fox 日/夜、mushroom_forest 日/夜、gomoku_icon 日/夜（1024 RGBA 预览） | 折纸/低多边形，色块干净、立体层次强；狐狸橘色很正、书/蘑菇/花细节丰富；蘑菇林有纸艺小屋/小树，夜版氛围好；五子棋图标像立体纸艺棋盘（网格/棋子/胶带/叶枝），可读性与装饰性都不错。最「立体童书」。 |
| C 水彩手绘 3D `c_watercolor` | `docs/blender/samples/c_watercolor/` | fox、mushroom_forest、gomoku_icon × 日/夜 6 张（448×448 预览；正式输出/打包待 dev2） | 水彩晕染+纸纹 3D，最接近现线上 C 水彩色系；狐狸柔软有手绘笔触；蘑菇林像水彩立体小景（日间暖阳、夜间月亮/萤火）；五子棋图标是手绘木牌（日暖木/夜靛蓝）；若 top 想延续当前水彩气质又去「AI 扁平味」，C 是最平滑迁移、与现有 CSS/品牌色最贴。 |

> 说明：以上是从 dev2 工作目录拉回的**预览**，不是最终交付；正式 1024 PNG/.blend/contact sheet 以 dev2 `/root/game-art/out/` 打包为准（截至本记录写入时 out 仍为空，dev2 还在做正式输出/打包/迭代）。样例仅供 top 选风格；**未替换任何线上素材**。

### 9.3 后续步骤（G1→G4）

1. **top 选风格**（见 [BLENDER-ASSET-SPEC.md §7](BLENDER-ASSET-SPEC.md) 的 5 个问题）→ 我同步给 dev2；如对狐狸颜色/夜版亮度/构图有微调意见，先重渲关键样例确认。
2. **Batch 1–3 全量**（dev2 按 manifest 出 PNG+blend+contact sheet；我逐批验收透明边/清晰度/日夜一致/体积）。
3. **集成**（只动表现层）：WebP 压缩、hero/背景/角色 CSS 背景主题切换、LLK `data-kind` 图案、五子棋棋盘/棋子 sprite（Canvas 对齐与 fallback）、大富翁骰子/特殊图标/token/材质；保留所有文案/id/焦点/aria；CSP 0 违规；无外链。
4. **回归**：主题 47、UI 150（更新为新资源断言/预算）、E2E 66、API 130、大富翁单元 63；新增 4 页×日/夜×桌面/手机新截图；性能对比；本地→备份/tag→部署→线上 E2E/UI→文档→回报。
5. **回滚**：已打基线 tag `forest-2d-strict-auto-20261218`（`415d6bb`，已 push）；集成前再在 dev 建 `backup-forest-2d-strict-auto-*.tar.gz`；如 3D 集成异常，用备份 tar + `systemctl restart gomoku` 回滚到本记录当前 2D 线上版；旧 SVG 保留在 `web/assets/forest/` 历史中。
