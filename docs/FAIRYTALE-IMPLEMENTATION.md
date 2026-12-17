# 童话森林全站实现记录（FAIRYTALE-IMPLEMENTATION）

> 任务：`games-fairytale-impl-2`（接续 `games-fairytale-impl-1`；来源会话 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> 实现：**C 水彩森系 · 柔化版 v2** 全站落地（首页 + 五子棋 + 连连看 + 大富翁）  
> 代码提交：`1d5fa21` `feat(forest): 全站水彩森林手账皮肤与本地时间自动主题`（已 push 到 `origin/main`）  
> 线上地址：<https://wkeeli.cn/gomoku/> · 部署时间：2026-12-18 00:08（Asia/Shanghai）  
> 设计依据：[DESIGN-FAIRYTALE.md](DESIGN-FAIRYTALE.md)（C 柔化版 v2 视觉稿与三轮反馈）；实现截图：[docs/screenshots/forest/](screenshots/forest/)

## 1. 结果速览

- **4 页统一**：奶油纸、水彩晕染、苔绿/干玫瑰/蜂蜜色、手绘 wobble 边、水彩洇边、多层暖影；棋盘/棋子/计分/房间号/头像牌/按钮/输入/弹窗/骰子/地块/语音浮窗/音乐条/Toast 全部换肤。桌面 1440×900 与手机 375×812 的截图见第 6 节。
- **玩法零改动**：五子棋/连连看/大富翁的规则、判定、房间协议、SSE、WebRTC 信令与语音逻辑未改；`llk.js`/`llk.css`、`voice.js`、`voice.css`、`monopoly.css`、`style.css` 未改；连连看视觉完全由后加载的 `web/forest.css` 覆盖。
- **主题跟随本地时间**：`theme-init.js` 在 `<head>` 同步执行、首屏样式前写入 `data-theme`，无闪屏；按本地时间和北纬 30° 的季节性日出/日落近似自动晨光/星夜（无外网、无定位、无外部接口）；手动按钮只作临时预览、不落盘；刷新或跨过日出/日落阈值回到自动；`?theme=day|night` 仅作测试/临时覆盖；无 JS 固定优雅日间。
- **森林小伙伴**：每页 1 位有名字/台词的主角 + 小配角/装饰；语音=小鸟啾啾、音乐=松鼠栗栗、主题提醒=小鹿点点；均为纯装饰。
- **CSP / 自托管**：严格页面 meta CSP 保留；无内联 `style`/脚本、无 `data:` 纹理、无外链 CDN；ZCOOL KuaiLe + LXGW WenKai 字体本地自托管（OFL-1.1）；线上实测 CSP 违规 0、无外链页面请求。
- **测试与上线**：本地 API 130 / E2E 64 / 大富翁单元 63 / 主题 39 / 森林 UI·资源·CSP 150 全部通过；**线上** E2E 65 / UI·资源·CSP 150 全部通过（含语音连接/静音/释放、音乐外链播放/切歌/音量、三游戏对战、大富翁买地、375px 无横向滚动）。

## 2. 改动文件

### 新增

| 文件 | 说明 |
|---|---|
| `web/forest.css` | 约 97KB / 3560 行，水彩森林视觉层：变量、背景、首页 `.fh-*`、对局头卡与 `.seat-chip` 头像牌、五子棋棋盘/按钮、连连看 `.llk-*`、大富翁 `.mono-*`、语音 `.voice-*`、音乐条 `.music-*`、Toast、响应式与 `prefers-reduced-motion`；所有动画/滤镜纯 CSS + 外置 SVG，无内联样式 |
| `web/theme-init.js` | 首屏同步主题初始化（约 7KB）：`LAT_DEG=30`、`computeAuto`、`getSunTimes`、`nextBoundary`、内存级 `manual`、阈值定时器、`visibilitychange/focus/pageshow` 刷新、`FairytaleTheme` API（`setManual/clearManual/toggle/handleBoundary/onChange` 等）；不写 localStorage |
| `web/assets/forest/` 13 个 SVG | 原创：`scene-fox-day/night.svg`（首页日/夜狐狸场景，520×600）、`char-owl.svg`、`char-bunny.svg`、`char-raccoon.svg`（含小熊伙伴）、`char-bird.svg`、`char-squirrel.svg`、`char-deer.svg`、`wash-day/night.svg`、`paper-grain.svg`、`paper-fiber.svg` |
| `web/assets/fonts/` | `ZCOOLKuaiLe-Regular.woff2`（约 852KB）+ `ZCOOLKuaiLe-OFL.txt`；`lxgw/lxgwwenkai-regular.css`、`lxgw/lxgwwenkai-bold.css`、`lxgw/files/` 194 个官方分片 woff2、`lxgw/OFL.txt`；`LICENSES.md` 记录来源/许可 |
| `web/favicon.svg` | 重绘为森林蘑菇屋小图标（保持同路径引用） |
| `tests/test_theme.py` | 主题自动/阈值/手动/刷新/URL 覆盖/无 JS/旧偏好忽略 39 项（Playwright Clock 时间旅行） |
| `tests/test_forest_ui.py` | 150 项：静态资源路由与穿越防护、4 页×日夜×桌面 1440/手机 375、字体/图片/角色、CSP 违规 0、无外链、无横向溢出、宽屏音乐条不遮棋盘、焦点柔环、性能基线；支持 `--base` 复测线上 |
| `tests/capture_forest_screenshots.py` | 可重复生成 16 张实现截图 |
| `docs/screenshots/forest/*.png` | 4 页 × 日/夜 × 桌面/手机，共 16 张（见第 6 节） |
| `docs/FAIRYTALE-IMPLEMENTATION.md` | 本文件 |

### 修改

| 文件 | 改动 |
|---|---|
| `web/index.html` | 按 C 柔化版重写首页结构（`.fh-*`、主题按钮、页脚说明、音乐条松鼠名）；对局页保留所有旧 `id`/`class`/按钮文案，新增 `.game-head-main`/`.game-buddy` 主角区与 `.seat-chips` 黑白头像牌；保留原严格 CSP、单 `theme-color`、所有脚本/样式入口、隐藏 `.aurora`（兼容旧 E2E）和语音/音乐全部控件 |
| `web/app.js` | 仅主题段改为由 `FairytaleTheme` 驱动（`initTheme/toggleTheme/currentTheme`；切换时清 Canvas 调色板并重绘）；新增极小表现层 `document.body.dataset.view`（home/gomoku/lianliankan/monopoly，用于宽屏停靠音乐条与留白）；无玩法/协议/网络逻辑改动 |
| `web/monopoly.js` | 仅 `GROUP_COLORS` 四组改柔化色（`#B58A6A` / `#7DA7A5` / `#D8A0A8` / `#D9B36A`）；规则/状态/协议未动 |
| `server.py` | 仅静态服务：新增 `/theme-init.js`、`/forest.css` 根路由与 `/assets/` 白名单（css/js/svg/png/jpg/webp/woff2/woff/ttf/txt/md/json），`resolve_static` 做真实路径与前缀校验；`do_HEAD`/`_serve_static` 复用；API/SSE/WebRTC 信令/房间逻辑未改 |
| `tests/test_e2e.py` | 主题段由“固定浅色→点击变深→点击变浅”迁移为“自动初始→点击临时切换→再点击切回→刷新回到自动”4 项；其余既有断言保留；兼容日夜任一时间运行；总断言 63→64（线上含条件买地成功为 65） |
| `README.md` | 更新为水彩森林版介绍、16 张新截图、主题/伙伴/字体说明、测试计数与目录、脚本命令 |
| `docs/DESIGN-FAIRYTALE.md` | 顶部状态更新为“已全站实施并部署”，链接本记录；视觉稿内容保留 |
| `.gitattributes` | `*.woff2`、`*.woff`、`*.png` 标记 binary |

### 明确未改

`web/llk.js`、`web/llk.css`、`web/voice.js`、`web/voice.css`、`web/monopoly.css`、`web/style.css`、`web/playlist.json`、`web/MUSIC-CREDITS.md`、`deploy/*`、`/etc/caddy/Caddyfile`、任何音频文件。

## 3. 视觉与森林伙伴

| 页面 | 主角 | 小台词（装饰） | 小配角 / 装饰 |
|---|---|---|---|
| 首页 | 小狐狸阿栗 | “今天，也要一起玩呀” | 日间太阳/蝴蝶/蘑菇/花草；夜间月亮/萤火；页脚小鹿点点提醒；三张纸卡各有小徽章（棋子/相扣图案/小屋金币）和蜜蜂/小鸟/叶枝点缀 |
| 五子棋 | 猫头鹰博士（裁判/智者） | “落子前，先数三颗星” | 小鸟同学；水彩棋盘 + 纸张叠边 + 苔绿/奶油棋子；头像牌“黑/白”；领奖台感计分牌 |
| 连连看 | 小兔绵绵 | “慢慢找，每一对都会遇见” | 蝴蝶与花草；4 色柔化棋盘格（葡萄/桃/薄荷/杏）+ emoji 图案；提示/重排纸按钮；进度条 |
| 大富翁 | 浣熊掌柜阿财 | “每一枚金币，都有它的故事” | 小熊伙伴、账本与金币；24 格柔化地块（奶油纸/淡紫机会/杏粉税/蜂蜜角格）、水彩骰子、现金纸卡、可购买面板、日志、详情/抵押弹窗、玩家点 |
| 语音浮窗 | 小鸟啾啾 | title“小鸟啾啾 · 语音小伙伴”；鱼形/纸感气泡 + 停在右上角的小鸟 | 玫瑰=本地说话、苔绿=远端说话的柔光点 |
| 音乐条 | 松鼠栗栗 | 桌面首页/手机音乐条可见“松鼠栗栗”名字；松鼠停在音乐条左上角 | 播放/下一首/静音/音量保留；宽屏对局页收成右下角小挂件，不遮居中棋盘 |
| 主题提醒 | 小鹿点点 | 首页页脚：“跟随本地时间 · 可手动临时切换 小鹿点点提醒：约 06:00–18:00 为晨光，其余为星夜；刷新或跨过日出/日落时刻回到自动。” | 桌面/手机均显示；首页页脚小鹿头像 |

所有角色为纯装饰 `aria-hidden`/带 `alt` 或 `title`，不参与判定、不发请求、不改状态。

## 4. 主题实现

- **入口顺序**：`index.html` 的 `<head>` 中 `theme-init.js`（同步、非 defer）位于所有样式表前；立即 `apply()` 设置 `html[data-theme="light|dark"]`、`data-theme-mode="auto|manual"`、`meta[name=theme-color]`、`#theme-toggle` 文案/标题/`aria-pressed`，因此首屏不会先亮后暗。
- **自动模型**：`LAT_DEG = 30`；用本地日期与年积日近似太阳赤纬，按正午对称计算日出/日落（分钟），`[sunrise, sunset)` 为 `light`，其余 `dark`。春夏秋冬会有自然偏移（例如 2026-03-20 春分约 06:02–17:58；夏至更早/更晚，冬至更晚/更早），不是精确天文台数据，也不要求定位或联网。
- **手动覆盖**：按钮/`setManual` 只存内存 `manual`；**不写 localStorage**（移除旧 `gomoku:theme` 写入；旧值也被忽略）；按钮显示“入夜 / 回到白天”与 `aria-label`/`title`（自动时说明“主题跟随本地时间…可手动临时切换”）。
- **回到自动的两种方式**：① 刷新/重新打开（无参数时重新 `computeAuto`）；② 页面开着，`nextBoundary` 定时器在下一日出/日落触发 `handleBoundary()` 清除 manual 并 `applyAuto`，再排下一个定时器；`visibilitychange`/`focus`/`pageshow`（非手动时）刷新自动状态，防止休眠误差。
- **URL 覆盖**：`?theme=day|night`（兼容 `light|dark`）等价于手动临时覆盖；不写存储；去掉参数刷新回自动。仅用于测试/临时预览，不在正常 UI 中自动追加。
- **无 JS**：`html:not([data-theme])` 固定日间变量与日间狐狸图；`forest.css` 压过旧 `prefers-color-scheme: dark` 分支；自动主题动画/过渡对 `prefers-reduced-motion` 冻结；`backdrop-filter` 有纯色回退。
- **Canvas**：五子棋棋盘/棋子/最后一手/胜利连线颜色由 `forest.css` 的 `--board-*`/`--stone-*`/`--win-*` 等变量提供，`redrawBoard()` 在主题切换后重读；深浅两套实测可读（线上 E2E 日夜切换、UI 测试无 CSP/错误）。

## 5. 测试结果

### 5.1 本地（`http://127.0.0.1:18086`，Edge 无头，2026-12-17/18）

| 套件 | 命令 | 结果 |
|---|---|---|
| API 冒烟 | `python tests/test_api.py --port 18086` | **130 PASS / 0 FAIL** |
| 既有浏览器 E2E | `python tests/test_e2e.py --port 18086` | **64 PASS / 0 FAIL**（含首页、音乐、语音连接/静音/释放/观战、五子棋五连/悔棋/比分/刷新、连连看、大富翁、375px、控制台） |
| 大富翁单元 | `python tests/test_monopoly.py` | **63 PASS / 0 FAIL** |
| 主题专项 | `python tests/test_theme.py --port 18086` | **39 PASS / 0 FAIL** |
| 森林 UI/资源/CSP | `python tests/test_forest_ui.py --port 18086` | **150 PASS / 0 FAIL** |

主题专项覆盖：`computeAuto` 日/夜/日出前/日出时刻/日落前/日落后、夏至白昼>冬至、`?theme=day|night`、05:59 星夜跨日出自动晨光、17:56 手动切星夜后跨日落回到自动（manual 清除）、正午手动切星夜不写 localStorage、刷新回晨光、旧 `gomoku:theme=dark` 不劫持、无 JS 固定日间（深色系统偏好也显示奶油纸/日间狐狸/三卡）、`theme-init.js` 早于样式表、无内联 style/无 data: 资源。

UI 专项覆盖：`/forest.css`、`/theme-init.js`、ZCOOL/LXGW 字体与 LICENSE、SVG、HEAD、404、路径穿越 `/assets/../server.py` 与 `%2e%2e`；4 页 × 日/夜 × 桌面 1440×900/手机 375×812；主角名字、图片全部加载、字体真实加载、宽屏音乐条与棋盘矩形不相交、无横向溢出、CSP 违规 0、无外链、无失败/4xx、无控制台错误、首 Tab 焦点柔环。

### 5.2 线上（`https://wkeeli.cn/gomoku/`）

| 套件 | 命令 | 结果 |
|---|---|---|
| 线上 E2E | `python tests/test_e2e.py --base https://wkeeli.cn/gomoku/` | **65 PASS / 0 FAIL** |
| 线上森林 UI/资源/CSP | `python tests/test_forest_ui.py --base https://wkeeli.cn/gomoku/` | **150 PASS / 0 FAIL** |

线上 E2E 实测通过：音乐控件/默认关闭/点击真实播放（currentTime>0）/下一首/音量/暂停；**A/B 语音已连接、双向远端音轨、观战无语音、静音同步、退出释放/关闭**；五子棋建房/加入/落子/悔棋/五连/比分/重开/刷新保座；主题自动初始、手动切换、刷新回自动；连连看建房/64 格/双方进度/提示/消除；大富翁建房/24 格/掷骰/买地成功/日志/轮次；移动端首页三卡与无横向滚动；控制台无错误。

线上静态检查：`/`、`/forest.css`、`/theme-init.js`、ZCOOL woff2、日/夜狐狸 SVG、`/favicon.svg`、`/api/health` 均 200 且 Content-Type 正确；路径穿越、未知资源与 `/assets/` 目录均 404；Caddy 配置未改，页面仍带严格 meta CSP（默认 Caddy 头保持原状）。

### 5.3 性能基线（非硬性 SLA）

- 本地首页：49 个资源，传输约 2.70MB，DOMContentLoaded ≈149ms，load ≈382ms（多次运行有波动）。
- 线上手机 375 首页（客户端实测）：48 个资源，约 2.64MB，DOMContentLoaded 531–912ms，load 2.81–2.90s；字体（woff2 × 25 个左右）约 2.0MB、JS 约 0.23MB、CSS 约 0.39MB。
- 说明：LXGW WenKai 采用官方 unicode-range 分片，按页面实际用字按需加载；首次访问需要拉取多片字体。若后续对首屏体积有更高要求，可做“项目用字子集化 + 改名/保留许可声明”或减少字重，但本轮优先保证字形与可读性，未改动官方分片。

## 6. 截图

目录：`docs/screenshots/forest/`（共 16 张，均可点击查看）：

| 页面 | 桌面 1440×900 | | 手机 375（整页） | |
|---|---|---|---|---|
| | 日 | 夜 | 日 | 夜 |
| 首页 | [home-day-desktop](screenshots/forest/home-day-desktop.png) | [home-night-desktop](screenshots/forest/home-night-desktop.png) | [home-day-mobile](screenshots/forest/home-day-mobile.png) | [home-night-mobile](screenshots/forest/home-night-mobile.png) |
| 五子棋 | [gomoku-day-desktop](screenshots/forest/gomoku-day-desktop.png) | [gomoku-night-desktop](screenshots/forest/gomoku-night-desktop.png) | [gomoku-day-mobile](screenshots/forest/gomoku-day-mobile.png) | [gomoku-night-mobile](screenshots/forest/gomoku-night-mobile.png) |
| 连连看 | [llk-day-desktop](screenshots/forest/llk-day-desktop.png) | [llk-night-desktop](screenshots/forest/llk-night-desktop.png) | [llk-day-mobile](screenshots/forest/llk-day-mobile.png) | [llk-night-mobile](screenshots/forest/llk-night-mobile.png) |
| 大富翁 | [monopoly-day-desktop](screenshots/forest/monopoly-day-desktop.png) | [monopoly-night-desktop](screenshots/forest/monopoly-night-desktop.png) | [monopoly-day-mobile](screenshots/forest/monopoly-day-mobile.png) | [monopoly-night-mobile](screenshots/forest/monopoly-night-mobile.png) |

说明：桌面截图为 1440×900 视口；手机截图为 375px 宽、高度取页面自然高度（首页 1133、五子棋 812、连连看 888、大富翁 812；大富翁在出现购买/详情面板时页面自然高度会增加）。脚本：`python tests/capture_forest_screenshots.py --port 18086`。

## 7. 部署与验证

- 目标：`dev`（180.76.180.249，`/opt/gomoku`，`gomoku.service`，127.0.0.1:8086），由 Caddy `https://wkeeli.cn/gomoku/` 反代；Caddy 未改。
- 同步：本地打包 `server.py` + `web/` → `/opt/gomoku/deploy-forest-20261218-000829.tar.gz`（10,351,321 字节，gzip）→ `tar xzf` 覆盖 → `python3 -m py_compile server.py` → `systemctl restart gomoku`。
- 部署后：`systemctl is-active gomoku` = `active`；`/api/health` 返回 `{"ok":true,...}`；远端 `web` 共 226 个文件（`lxgw/files` 194 个分片 + 其他）。
- 线上：`https://wkeeli.cn/gomoku/` 首页/资源 200、内容含 `theme-init.js`、`forest.css`、`ZCOOLKuaiLe-Regular.woff2`、“跟随本地时间”、“小狐狸阿栗”；E2E 65 项、UI 150 项全过（见 5.2）。
- 备份：
  - 部署前现网 `/opt/gomoku/backup-prefairytale-20261217-231819.tar.gz`（97,311 字节，sha256 `44ee7b47be9d6b073226d804a159b3b575b76d9934f7017e397638d34caad452`）。
  - 本地源码备份目录：`C:\Users\26876\Desktop\游戏平台-backup-prefairytale-20261217-231819`；部署前本地现网 tar 同目录。
  - Git 标签 `pre-fairytale-impl-20261217` → `11544de`（已 push 到 origin）。
- 上线版本：`origin/main` 的 `1d5fa21`（本文档与测试微调在后续 docs commit；运行时代码以 `1d5fa21` 为准）。

## 8. 回滚方案

### 8.1 线上回滚（推荐，约 10 秒）

```powershell
ssh dev "cd /opt/gomoku && tar xzf backup-prefairytale-20261217-231819.tar.gz && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"
```

该备份是部署前现网 `server.py` + `web/`，解压即恢复极简版；Caddy 未改，无需动。回滚后访问 <https://wkeeli.cn/gomoku/> 应为旧版；旧版前端不认识 `/assets/` 与 `/forest.css`，但不再引用，不影响。

### 8.2 代码回滚

- 本地：`git checkout pre-fairytale-impl-20261217`，或 `git revert 1d5fa21` 后再 push。
- 需重新部署时：按旧版 `web/` + `server.py` 重新打包 scp → 解压 → `systemctl restart gomoku`；或直接用 8.1 的现网备份。
- 注意：不要用旧版覆盖后保留新版 Caddy 以外的其它改动（本次未改 Caddy / systemd / 反向代理）。

### 8.3 单点应急

- 仅主题异常：可临时用 `?theme=day` 或 `?theme=night` 访问验证；回滚代码/恢复备份。
- 静态新路由异常：`server.py` 的 API 逻辑未动；可回退 `server.py` 到 `11544de` 并重启（但新版页面依赖 `/assets/` 与新增根文件，必须同时回退 `web/`，即使用 8.1）。

## 9. 已知问题与边界

1. **主题是近似日照**：按北纬 30° 与本地时钟计算，不读取真实地理坐标；用户在中国不同纬度会有十几到几十分钟偏差，且不处理夏令时/极昼极夜；无外网/无定位依赖是有意取舍。
2. **`llk.js`/`llk.css` 保留旧版**：连连看的全部换肤由 `forest.css` 末层覆盖完成；没有改它的逻辑或 DOM 结构，旧测试 64 格/提示/配对/进度均通过。若后续单独改动 `llk.css` 的优先级需留意 `forest.css` 覆盖顺序。
3. **大富翁桌面在小屏高或有购买/详情弹层时仍会纵向滚动**：1440×900 下通常一屏可见（含购买决策面板）；有底部游戏按钮需要滚一点（实测约 977px 页面高）。手机端 LLK 自然高 888，大富翁在弹层出现时也会更长；所有页面均无横向溢出，滚动到底部时底部按钮不被音乐条遮住（music bar 在宽屏对局页停靠右下；`>=1000px` 生效）。
4. **字体首屏体积**：约 2.0MB 字体分片（总计约 2.6–2.7MB 首页传输）；`font-display: swap` 会有短暂系统字体回退，主题色/场景/布局不闪。未来可做子集化优化。
5. **手动预览的边界**：页面开着时跨过日出/日落会自动清手动；若浏览器休眠/时钟被手动修改，依赖 `visibilitychange/focus` 与定时器追平；刷新一定回到自动。`?theme=` 在刷新且参数还在时仍覆盖（测试/强制覆盖语义）。
6. **无 JS**：主题按钮、游戏、音乐不可用（原站即如此）；仅保证页面/三卡/日间主题优雅可见，不会卡在星夜未配色状态。
7. **浏览器**：自动化用 Edge（Chromium）验证；SVG 滤镜 `url(#wobbleEdge)`、`backdrop-filter`、`dvh` 等现代特性在旧浏览器可能降级为直边/纯色/较小棋盘，布局与玩法仍可用；未在 Safari/Firefox 真机逐项验证。
8. **背景音乐**：仍为 Kevin MacLeod / Incompetech 外链 CC BY 4.0（用户点击播放才请求）；页面加载阶段无外链请求；`media-src` 白名单保留，music-credit link 保留。Caddy 的宽 CSP 头保持原样（未扩大页面 meta CSP）。
9. **测试房间**：线上 E2E/UI 会创建临时房间（内存态，服务重启即清空，不写数据库/磁盘）；测试后无持久化数据残留。

## 10. 复现命令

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

（`tests/test_forest_ui.py` 的 `--base` 会保留 base path 前缀，并自动切换 https；需要本机 Playwright + Edge 通道。）
