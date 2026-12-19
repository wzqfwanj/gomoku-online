# E1 真实首页接入 · 预览部署 + 日/夜 + 盲测包 + 报告（taskId `art-v2-e1-home-integration`）

> 2026-12-19 · 按 lead：对外已说「不回就默认按 E1 开始收尾上线」→ 按 **E1** 推进（top 若回 B1/D 再切换）。  
> **范围：本地源 + staging 预览路径；未动主站 `/gomoku/`、未改玩法/协议/服务端、未重启服务、未部署主站（等 lead 把关）。**  
> **0 次 AI 调用、0 张新图**（百炼 Arrearage 停用中；成功累计仍 38 张 / 13 请求；费用以百炼账单为准）。

## 0. 预览 URL 与截图（先看）

- **预览 URL（必须带尾斜杠）**：**<https://wkeeli.cn/gomoku/blender-preview/hero-v2/>**
  - 真实首页（真实 `app.js` / `voice.js` / `sfx.js` / `music` / 弹窗 / 自动日/夜）；staging 仅覆盖首页视觉。
  - 左下预览牌「E1 HERO · 预览 ｜ 切回旧 C 版」→ 一键对照旧 C（仅本预览页显示切换；**不是主题开关**；不改线上）。
  - `?clean=1` 隐藏预览牌（盲测/截图用）；`?legacy=1` 直接以旧 C 版开始；`?room=CODE` 仍可入房（见 §2）。
  - 直接用本地 Edge/无头访问；**未用 top 的 Edge**（独立 Playwright/msedge headless profile）。
- **测试截图（repo `docs/art-direction-v2/hero/v03-ai/integration/shots/`，无头 Edge 实拍；Playwright Clock 固定 10:00 / 21:00；`?clean=1`）**：
  - 日：`e1-day-desktop.png`（1440×900）、`e1-day-mobile.png`（750×1688 = 375×844@2x）
  - 夜：`e1-night-desktop.png`、`e1-night-mobile.png`
  - 旧 C 回退对照（同一 staging 切回旧 C 实拍）：`oldc-day-desktop.png`、`oldc-day-mobile.png`、`oldc-night-desktop.png`、`oldc-night-mobile.png`
  - 对比：`day-compare-desktop.png`、`night-compare-desktop.png`、`day-compare-mobile.png`
  - 带预览牌：`preview-with-chrome-desktop.png`、`preview-with-chrome-mobile.png`；宽屏 1280：`e1-day-1280x800.png`
  - 真实对局测试：`staging-game-view-test.png`（点「五子棋 创建房间」后实拍）；9×9 评估：`board-crop-e1.jpg`
- 本地源：`web/blender-preview/hero-v2/`（`index.html`、`hero-e1.css`、`hero-e1.js`、`assets/`；`web/blender-preview` 在 .gitignore 中，故同一份源已镜像到 **`docs/art-direction-v2/hero/v03-ai/integration/staging-src/`** 并提交；部署位置 dev `/opt/gomoku/web/blender-preview/hero-v2/`，本地/远端 7 个关键文件 sha 已核对一致）。

## 1. 部署与安全校验（未动主站）

- 上传方式：`scp -r web/blender-preview/hero-v2 dev:/tmp/hero-v2-stage/` → 远端只复制到 `/opt/gomoku/web/blender-preview/hero-v2/`（**仅预览目录**；未碰 `/opt/gomoku/web/index.html`、`style.css`、`app.js`、`server.py` 等）。
- **主站 index 校验**：部署前后远端 `/opt/gomoku/web/index.html` sha256 均为 `9316c1a31f7e0386101c6bf137999a87e25aad2487e352c4e7240052a4c1122e`；`<title>联机小游戏` 未变。**未重启 gomoku/caddy，未改服务端/协议/玩法/语音/音乐代码。**
- 公网校验：`https://wkeeli.cn/gomoku/blender-preview/hero-v2/` → **200 text/html**，`<title>联机小游戏`，`noindex,nofollow`；`hero-e1.css` → 200；`assets/e1-home-2688x1536.webp` → 200 image/webp（322,830 B）；主站 `https://wkeeli.cn/gomoku/` → 200，title 未变。
- 说明：`/gomoku/blender-preview/hero-v2`（不带尾斜杠）沿用现有 server 行为可能 404；**请使用带尾斜杠链接**。
- 主站替换：**未做**。等 lead 把关后另开窗口：先备份 `web/index.html`、记录 sha、验证标题「联机小游戏」，再合入 E1 首页覆盖（或仅把 `hero-e1.css/js/index` 迁到主站并保留旧 C 备份）；不改玩法/协议/服务端。

## 2. 真实首页接入（做了什么）

**做法**：staging `index.html` 是主站 `web/index.html` 的副本，加 `<base href="/gomoku/">` + `noindex` + `<body class="e1-home">` + `hero-e1.css/js`；因此 **CSS/JS/字体/图标/音乐/语音/弹窗/API 全部加载现有主站真实资源**；仅 `body.e1-home` 作用域内的 `hero-e1.css` 改写首页外觀（其余页面/弹窗/玩法样式不动）。图片/字体/纸纹为 staging 本地资源（约 0.8MB）。
- **布局**：桌面 1440×900 左 E1 水彩场景（E1 raw `gen-fix-r2/fixr2_001`，WebP 315KB）铺满左/全幅；右纸面板 `left:51.4%`（x=740，约 52:48；UI 内容 x≈808；与 E1/B1 纸面口径一致：采样 `#FBF6EA` 渐变 + 暖褐书脊 + 纸纹 + 阴影）；标题 88px Noto Serif SC（自托管子集），正文 LXGW WenKai（主站）；三行章节、入房、脚注、音乐条排布按 E1 版式。
- **手机 375×844**：顶部 4:5 E1 手机图（`fixmob_002`，750×938 WebP；独立 4:5 edit，非桌面裁切）→ 下面紧凑纸面 UI（标题 45px、章节 41px、入房 44px、按钮 98×44、自动 2x 截图）；`scrollWidth=375`、`scrollHeight=844` 一屏无滚动；旧 C 手机为 375×1133。
- **三游戏 → 现有玩法入口**：沿用现有 `#create-gomoku / #create-llk / #create-monopoly` 按钮（`app.js` 未改）；点击走真实 `/gomoku/api/room` 建房 → 进入现有对局视图 → 地址栏/邀请链接为 **`/gomoku/?room=CODE`**（现有玩法入口；`?room=` 入房）；实测「五子棋 创建房间」成功：room `G5Z94B`、`等待对手加入房间…`、对局视图渲染、`leave-btn` 返回大厅正常（测试房为临时房间；未改数据/服务端）。
- **入房 → `?room=`**：现有 `#join-form` + `/gomoku/api/join`；实测无效房号 `ZZZZZZ` → 现有 toast「房间不存在或已失效」，无崩溃；有效房号会进入现有对局（与线上同一 `?room=` 机制）。注：因 `<base href="/gomoku/">`，create/join 后地址栏进入主站 `/gomoku/?room=…`（现有玩法承接）；刷新会进主站对应房间/首页；staging 首页仅用于预览/首页视觉。
- **音乐条 / 音效 / 语音 / 弹窗**：原样保留（`#music-bar` 全部控件、`#sfx-toggle`、音量、credit；`#voice-root`、voice.js；模态/ toast）。实测：音乐可点播（`Morning`，`audio` 正在播放 `is-playing`，MP3 来自 Incompetech）；音效开关 `aria-pressed` true→false 正常；无效房号触发原 toast；**语音通话需双端+麦克风，单端未实拨**（代码/元素未改）；弹窗代码未改。
- **自动日/夜（无手动按钮）**：继续由主站 `theme-init.js` 控制（`html[data-theme="light|dark"]`，约 06:00–18:00 晨光，其余星夜；刷新/跨日落自动换装；页面无主题按钮/无覆盖入口）。staging 仅新增 `?clean`/`?legacy` 预览参数，不是主题开关。
- **旧 C 回退保留**：预览牌「切回旧 C 版」= 移除 `body.e1-home` → 原始 C 首页（日/夜都恢复；原 C 的 `.fh-art--day/night`、C 版式、C 图、原音乐条等全部回来）；再点切回 E1。实测日/夜/桌面/手机切换正常；回退即原 C 实拍 `oldc-*.png`。主站本身仍是旧 C，无需回滚操作。
- **无外部依赖/无新 CDN**：新增只有 staging 自身资源（WebP/Noto 子集/纸纹）；其余走主站同源资源。

## 3. 夜间方案（对比后选 E1 暮色；说明为过渡）

- **选用：E1 同场景暮色处理**（CSS：`filter:brightness(.58) saturate(.82) contrast(1.04) hue-rotate(-8deg)` + 深蓝纸面 UI `#1D2638→#192233` + 奶油字/暖橘按钮/暗色音乐条 + 12 个 CSS 星点 + 暖/冷微光）。**0 新图、0 AI**；与日间同一场景/角色/UI 口径，跨日落不突变；自动主题不变。效果见 `e1-night-desktop.png` / `e1-night-mobile.png`。
- **备选：旧 C 夜**（原生星夜，更精致、有月亮/萤火，但画风从 E1 水彩跳回 C 3D；且 UI 版式会切回旧 C）。实拍 `oldc-night-desktop.png`；并排 `night-compare-desktop.png`。
- **判断**：E1 暮色是**过渡方案**（不是重绘夜景/无月亮/无独立夜景原画）；换来日/夜/手机自洽与「E1 一套」的完整性。若 top 更爱旧 C 夜：staging 已具备回退开关，可把夜间作用域切到旧 C 样式（无需 AI/新图；改 CSS/一小段 JS），但日夜会切换画风；等 top 定。
- 旧 C 夜与 E1 夜对比截图：`night-compare-desktop.png`（左旧C夜/右E1夜）；E1 夜仍保持：阿栗/小团/棋盘/三卡/小屋/骰子/茶壶/蓝鸟完整、UI 可读、对比度正常。

## 4. E1 9×9 棋盘叠线：评估后**接受 10×10 偏差（不硬改）**

- 放大 E1 手绘棋盘（`board-crop-e1.jpg`，源 `gen-fix-r2/fixr2_001.png`）：实际约 **10×10/11×11 线**（透视四边形、线条与石子已融合、带水彩晕染与淡红落点）；不是严格 9×9。
- best-effort 评估：矢量叠 9×9 线无法贴合原透视且会出现 **双线/覆盖石子/破坏水彩笔触**；局部重绘/去原线需图像 edit（欠费停用）或人工精修（超本轮范围，且 lead 指示「别硬改坏」）。→ **不做叠加，保留 E1 原图；记录接受 10×10 偏差**（与咨询复核一致：E1 短板含棋盘约10×10非9×9）。若 top 上线前必须 9×9：需人工/画师叠手绘感 9×9 网格或重生成；不假装已修。
- 其余 E1 已知短板（未改）：金饰/暖橘偏多、狐脸偏写实、指节简化、AI 味/无分层源文件；未做任何图像级修改、未调用 AI。

## 5. 无头自测结果（真实 staging；独立 msedge headless；未开 top Edge）

| 项 | 结果 |
|---|---|
| 加载/错误 | 1440/1280/375 无横向溢出；0 pageerror；0 失败请求；字体（E1 Serif/Noto 子集 + WenKai）加载正常 |
| 桌面 1440×900 | `home rect` 0,0,1440,900；`scrollWidth 1440`、`scrollHeight 900`；标题「联机小游戏」88px/color 正常；content 900/900 无滚动；音乐条 rect 892,828,526×56 可见 |
| 手机 375×844 | `scrollWidth 375`、`scrollHeight 844`；content 375/375 一屏；标题 45px；按钮/入房 44px；音乐条 262×50 底部可见、未压入房按钮/行 |
| 1280×800 | 无溢出；内容 800/800；标题 520×85 正常 |
| 日/夜 | Clock 10:00→`data-theme=light`、21:00→`dark`；E1 日/夜均截图；无需手动主题（无按钮） |
| 三游戏入口 | `#create-gomoku` 可点 → 真实建房成功（`G5Z94B`）、对局视图可见、`?room=G5Z94B`、`等待对手加入房间…`；`#leave-btn` 返回大厅正常；`#create-llk/#create-monopoly` 同原 app 未改（同机制） |
| 入房 | 无效房号 → `/gomoku/api/join` → 原 toast「房间不存在或已失效」；有效房号走同一 `?room=`（未额外占房测试） |
| 音乐 | `#music-play` enabled → 点击后 `is-playing`、`audioPaused=false`、`src=…/Morning.mp3`；无报错 |
| 音效 | `#sfx-toggle` 点击 `aria-pressed` true→false 正常 |
| 旧 C 回退 | 去掉 `body.e1-home` 后：原 C 日/夜 `.fh-art--day/night` 显示正确、原版式/音乐条恢复；再点切回 E1；日/夜/桌面/手机均实拍 |
| 语音/弹窗 | `voice-root` 存在、voice.js 未改（未双端实拨）；toast 实测；模态代码未改 |

**测试产生的副作用**：创建了临时测试房 `G5Z94B`（随后点「返回大厅」离开；未加入对手、未改服务端/数据库；房间应按现有机制过期/失效）。除此外未写线上业务数据。

## 6. 盲测包（E1 新首页 vs 线上 C；不显示 KEY）

- 目录：`docs/art-direction-v2/hero/v03-ai/integration/blind-test/`
  - `index.html`：桌面日间 A/B、手机日间 A/B、夜间对照（可选）；**不显示 KEY/不标新旧**；Q1–Q4 摘要；评审时不要告知哪张新。
  - `desktop-A/B.png`（1440×900 日）、`mobile-A/B.png`（375×844@2x 日）、`night-desktop-A/B.png`、`night-mobile-A/B.png`（夜，可选对照）。
  - `盲测表单.md`：Q1 第一眼 / Q2 带 UI / Q3 打分（含停留/点击意愿）/ Q4 开放；统计表→`integration/HERO-REVIEW-e1-home.md`。
  - `KEY.md`（**评审结束前不给评审看**）：**A = 当前线上 C 版首页**；**B = E1 新首页（staging 实拍；未上线）**；E1 夜=同场景暮色 CSS、旧C夜=原生星夜。
  - 读结果：≥5 人；**≥4/5 第一眼/喜好选 B**；**0 人**把 B 评「像素材/模板/低模」；0 P0；各维度 B 均分 ≥4.0 且无单项 <3.5；**「像 AI 插画/商业童书」单独统计**，与「方向不好看」分开；「像矢量/简单卡通/不够高级」归因质感；**未过盲测/合规不部署**。
- 尚未发卷/未收集结果（等 lead 安排评审）；本轮不声称已过盲测。

## 7. 诚实评估 / 已知限制 / 待办

**已达成**：E1 真实首页在 staging 跑起来（真实 app/API/音乐/音效/自动主题/旧C回退）；桌面 1440×900 + 手机 375×844；日/夜齐；三游戏/入房走现有玩法；截图/对比/盲测/报告齐；0 新生成；主站未动。
**仍存/限制**：
- **E1 图像级**：棋盘约 10×10 非 9×9（已记录接受）；金饰/暖橘偏多；狐脸偏写实；指节简化；AI 味/无分层源文件；E1 不是 B1 场景（B1 仍桌面审美首选；本预览按 lead 用 E1）。
- **夜**：E1 暮色为 CSS 过渡方案（非重绘夜景/无月亮）；与旧 C 星夜对比见 `night-compare-desktop.png`；可切旧 C 夜但会跳画风。
- **staging 依赖**：`<base href="/gomoku/">` 使 CSS/JS/API/字体/音乐走主站真实资源；主站后续改版可能影响 staging；预览不独立部署；`?room=`/入房后地址进入 `/gomoku/`（现有玩法承接）；刷新进主站。主站替换前需把 `hero-e1.css/js` 与首页改动正式合入 `web/`（保留旧 C 备份）并重测；**本轮未做**。
- **移动端**：为在 375×844 一屏，隐藏原 `.fh-hint`（创建后提示）与 `.fh-footnote`（自动主题说明）；音乐条仍为原组件底部固定（262×50）——会占底部空间；桌面保留脚注/提示。手机行内按钮「创建房间」文字保留（箭头在窄屏可能不显）；**无横向溢出**。
- **功能范围**：只实测 gomoku 创建/返回、无效 join、音乐/音效/主题/回退；llk/monopoly 按钮与原 app 同机制未逐一开局；语音未双端实拨；弹窗除 toast 外未逐一触发；**未改**玩法/协议/服务端/房间逻辑。
- **合规**：E1 为 AI 生成图（百炼 qwen-image-3.0）+ 我方 UI；上线前需核对百炼/qwen-image-3.0 条款/输出权利、AI 生成内容标识披露、保留 prompt/模型/时间/编辑记录、不冒充真人手绘、不用第三方参考图；盲测/合规未过 → **不部署主站**。
- **费用/AI**：本轮 **0 次 AI 调用、0 张新图**；成功累计 38 张/13 请求；欠费后 2 次失败尝试 0 张未重试、之后未调用；以百炼账单为准；等 top 决定前不再产生 AI 费用。

**待办（等 lead/top）**：
1. 让 top/评审看预览 + 截图（或直接看 live URL）；如需旧 C 夜→改夜间作用域；如需 B1/D→按 top 切换（不在本轮）。
2. 盲测发卷 → 统计 → 方向/合规门槛。
3. 若 top 认可 E1 并决定上线主站：**先备份 + 记录主站 index sha + 标题校验 + 只新增/合入首页覆盖（不动玩法/协议/服务端）+ 主站回归**；**未过盲测/合规不部署**。
4. 9×9：若上线前必须，安排人工/画师叠手绘感网格；否则接受 10×10 并披露；图像级（金饰/狐脸/指节）不再生成（欠费），可选人工修整。

## 8. 回滚 / 清理

- **预览回滚**：删除 dev `/opt/gomoku/web/blender-preview/hero-v2/`（或替换 `index.html` 为说明页）即可；不影响主站；无需重启。
- **预览内旧 C 回退**：左下预览牌一键切换（仅本地 DOM，无服务端）；`?legacy=1`。
- **主站未动**：无需回滚；主站 sha 已记录 `9316c1a3…`。
- 本地源/截图/报告/盲测已随仓库提交；原始 E1 图与旧 A/B/C/D/B1 保留未删。


---

## 9. E1-polish 更新（最新；覆盖前文相应描述）· taskId `art-v2-e1-polish-ai`

> 百炼恢复后（lead 实测成功；使用摘要当时显示 Images 41，可能滞后）按 lead 做 3 请求 / 12 张（R1 日间修 4、R2 AI 夜 4、R3 手机 4；全部成功、无 Arrearage、已停止调用；B1 可选跳过——本轮额度用满、优先 E1 日/夜/手机）。详报 `../e1-polish/REPORT.md`。

- **日间桌面**：`picks/E1-polish-day-9x9.png` = `gen-e1pol-r1/e1pol1_004.png`（狐爪拇指+食指+指节、圆白子、三卡、金饰略降；**AI 棋盘仍 ~10×10**）+ **矢量 9×9 兜底**：透视展开→inpaint 去旧线/旧子→画 9 横 9 竖手绘暖棕线→16 枚原石子就近重排到交点、淡红落点→投回场景；**清晰可数 9×9**。瑕疵：木纹略柔化/极淡残影、石子位置微移、线比原手绘直；**只叠了桌面日间**。
- **夜版桌面**：`picks/E1-polish-night-desktop.jpg`（`e1night_003`）——月光+满月+桌面提灯+萤火/星点+深蓝紫夜；角色/道具/三卡/蓝鸟/构图保留；右暖纸留白；**AI 夜版**（不再是 CSS 暮色）；夜版棋盘仍约 10×10（未叠 9×9）。
- **手机 4:5 日**：`picks/E1-polish-mobile-day.jpg`（`e1mob_003`，1536×1920→750×938）——角色更大更完整、狐爪指节/圆白子/折耳/三卡/小屋/骰子/茶壶/蓝鸟齐；棋盘仍约 10×10（**手机未叠 9×9**）。
- **手机夜**：精修手机日图 + CSS 暮色（filter）；**非独立 AI 手机夜版/无月亮提灯** — 过渡，如实标注。
- **首页 staging 已更新**：`e1-home-2688x1536.webp`（9×9 日，302KB）、`e1-night-2688x1536.webp`（AI 夜，391KB）、`e1-mobile-750x938.webp`（精修手机，100KB）；CSS：日间面板 51.4%（x=740）；**夜间桌面用 AI 夜图 + 暖纸 UI，面板右移至 57.5%（x=828）让提灯完整可见**，标题/文案自 x=880；手机夜暮色滤镜；旧 C 回退/自动主题/真实 app/API/音乐/音效/语音/入房保持；主站仍未动（sha `9316c1a3…`）。
- **新截图（`shots/`）**：`polished-{day,night}-{desktop,mobile}.png`；已同步 `e1-{day,night}-{desktop,mobile}.png`、`v1-e1-*`（旧版保留）、`day/night-compare-*.png`、盲测 B 图；`board-crop-e1-9x9.jpg`（9×9 证据）。
- **仍存/待办**：夜版 & 手机棋盘仍 ~10×10（如需全端 9×9 再补 2 张叠线，约 10–15 分钟）；手机夜为暮色过渡；金饰/暖色仍略多、狐脸偏写实、AI 味/无分层；B1 本轮未改（4→3 卡/B 手机仍缺；咨询桌面最爱）；盲测未发卷/合规未核；**主站替换等 lead 把关（未做）**；本轮 12 张/3 请求，累计成功（我方）50 张/16 请求；`bl usage summary` 查询显示 Images 41（可能滞后）；以百炼账单为准；**已停调用**。


---

## 10. 尾斜杠修复（`hero-v2-trailing-slash-fix`；aliyun Caddy 308）
- 问题：`/gomoku/blender-preview/hero-v2` 无尾斜杠 = 404（聊天客户端/手机可能去斜杠）；带斜杠 = 200。
- 修复：aliyun `/etc/caddy/Caddyfile` 新增 **精确 308** `/gomoku/blender-preview/hero-v2` → `/hero-v2/` + 通用 308（`^/gomoku/blender-preview/([^/.]+)$`，覆盖 g2-batch1/2/3、c-staging、resume-*、png、sheets 等；文件不重定向）+ 根 `/gomoku/blender-preview` 308；备份 `Caddyfile.bak-hero-v2-20261219-1810`；`caddy validate` 通过；`systemctl reload caddy`；**未重启 gomoku**（dev MainPID 56740/NRestarts 0 前后不变；caddy MainPID 1770613/NRestarts 0 不变）。
- 验证：hero-v2 无斜杠 308→200、带斜杠 200；g2-batch1/2/3 与 c-staging、gallery 根无斜杠 308→200；CSS/WebP 文件 200 未重定向；主站 `/gomoku/` 200 title「联机小游戏」；`/gomoku/api/health` 200 `{"ok":true,"rooms":2}`；无头 Edge 访问无斜杠自动跟随到 `/hero-v2/` 200、h1 正常、0 pageerror。
- 详见 `TRAILING-SLASH-FIX.md`；snippet `deploy/caddy-hero-v2-trailing-slash.conf`。备注：无斜杠且带 query 时 redir 会丢 query（不影响不带 query 的分享链接）；主站/玩法/协议/服务端未动。


---

## 11. 游戏作品总览页 showcase（`games-showcase-page`）
- **URL**：https://wkeeli.cn/gomoku/blender-preview/showcase/ （无斜杠 308→200；沿用 Caddy 通用 308）；静态；部署 dev `/opt/gomoku/web/blender-preview/showcase/`；**未动主站/app/Caddy/服务端**；0 新生成/0 AI 调用。
- 内容：① 线上 C 3D 全套 4 页实拍 + 线上链接；② v2 E1 新首页预览（日/夜桌面、手机、旧C vs E1 对比）；③ A→E1 8 版候选稿（含 B1/E1 状态）；④ 8 首歌单 + 38 音效；⑤ ✅/🟡/⏸ 状态表（新画风目前只有主页；内页仍 C 3D）。**未放 references/boards/内部评审**。
- QA：1440/375 均 18/18 图加载、0 console/pageerror/失败请求/4xx、无横向溢出；title/链接/字体正常；截图 `showcase/shots/`；源+资产镜像 `showcase/src/`；详报 `showcase/REPORT.md`。
