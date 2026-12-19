# E1 上线主站 · Go-Live 报告（taskId `games-e1-go-live`）

> top：「按你的来 / 按照你的来吧，我相信你」→ lead 拍板 **E1 上线主站 `/gomoku/`**（不换 B1、不再约稿）。  
> **上线时间**：2026-12-19 18:50–18:53 CST（备份 18:50:26；首版部署 18:50；路径修正 18:50:53；preload/AI note 修正 18:52–18:53；最终 index sha 见下）。  
> **结论：E1 已上线 https://wkeeli.cn/gomoku/；回归通过；主站旧 C 回退可用；未重启 gomoku。**

## 1. 备份 / 版本 / 部署安全
- **备份（dev `/opt/gomoku/`）**：`backup-web-before-e1-20261219-185026.tar.gz`，100,365,734 B，sha256 `f246bcdb61eec86db527caa56da74f6806c066cb60d6cb2f2a5487d19d22ec58`（`tar czf ... web`，旧 C 全套 web）。
- **旧主站 index sha256**：`9316c1a31f7e0386101c6bf137999a87e25aad2487e352c4e7240052a4c1122e`（旧 title「联机小游戏」）。
- **新主站 index sha256（最终）**：`60fc1cef22323f263db0aa77999624417c10c11e0afd98f2506fbd92dacdfb40`（`web/index.html`；title「联机小游戏」）。
- 新 `assets/e1/hero-e1.css` sha256 `f3e7dd1b24eac5a20d46a32129b23b0ed541d8af0747da15ec14e2b22f0a1d1c`；`assets/e1/hero-e1.js` 1,470 B（主站版，无预览牌）。
- **部署包（web/ 前缀）**：`deploy/e1-live-20261219-185022.tar.gz`（1.09MB，sha256 `53a834173fdbac0f8e75b3e88b5177afb41d9008b728c80a19cde5fcff670eb5`；11 条目全 `web/`：index + hero-e1.css/js + assets/e1 7 文件）；修正包 `deploy/e1-live-fix-*.tar.gz`（把 CSS/JS 从 `web/` 根移到 `web/assets/e1/`，因 server.py 对主站根文件只白名单、`/gomoku/hero-e1.css` 会 404 JSON；已改由 assets 服务并复测 200）。
- **未重启 gomoku**：dev `gomoku` active、MainPID `56740`、NRestarts `0`（全程不变）；未改 server.py / 玩法 / 协议 / 服务端；Caddy 未改（无斜杠仍 308）。
- 旧 C 资源保留：`web/assets/blender/hero-home-day.webp` / `hero-home-night.webp` 等仍在（200），原 C CSS/HTML 结构保留；`?legacy=1` 回退验证通过。

## 2. 合入内容（主站 `web/`）
- `web/index.html`：来自 staging 首页，去掉 `<base href="/gomoku/">` 与 noindex；`hero-e1.css/js` 引用改为 `assets/e1/...`；保留 title、theme-init、全部原 app/玩法/音乐/语音脚本；
  - `<body class="e1-home">`；**正常访问不显示任何预览牌**；
  - **AI 生成说明**（不显眼）：`.e1-ai-note` 在桌面页脚：「首页主视觉为 AI 生成，并经我方后期/程序修饰（非真人手绘）；当前为第 3 代 E1 新首页，旧 C 版可回退对照。」+ 链接 `?legacy=1`；**手机端隐藏该行**（避免与固定音乐条重叠；AI 说明保留在桌面页脚 + 本报告/README）；`?legacy=1` 时该说明隐藏。
  - 移除 ZCOOL 字体 preload（E1 首页不渲染 ZCOOL；进对局/旧 C 时按需加载）；E1 桌面图 preload 加 `media="(min-width:901px)"`（手机不预载桌面图）。
- 新 `web/assets/e1/`：`e1-home-2688x1536.webp`（桌面日 9×9，302KB）、`e1-night-2688x1536.webp`（桌面夜 9×9，395KB）、`e1-mobile-750x938.webp`（手机日，100KB）、`e1-mobile-night-750x938.webp`（手机夜 AI 版，115KB）、Noto Serif SC 子集×2、paper-grain。
- `web/assets/e1/hero-e1.css`（20KB）：E1 布局/夜间/手机/旧 C 回退作用域（仅 `body.e1-home`）；`web/assets/e1/hero-e1.js`：正常→`e1-home`；`?legacy=1`→移除 class + 小回退牌「切回 E1 新版」；无预览牌。
- 旧 C 资源/旧主站 HTML 在备份包中；主站 `web/index.html` 为上述 E1 版（git 已记录）。

## 3. 可选补全（≤30min，能做的已带上去）
- ✅ **桌面夜版棋盘叠 9×9**：`e1night_003` 透视展开 → inpaint 旧线/旧子 → 9 横 9 竖 + 16 子重排 + 淡红落点 → 投回；`e1-polish/picks` 未含此新版，成品在 `gen-e1pol-night/../e1night_003-9x9.png`（本地）与 staging/main `e1-night-2688x1536.webp`；主站夜拍可见 9×9。
- ✅ **手机独立 AI 夜版（1 请求 / n=4，39s，全部成功；无 Arrearage）**：以 `e1mob_003` edit 得 `e1mobnight_001`（满月/提灯/萤火/深蓝紫夜；角色/三卡/道具完整）；替换手机夜 CSS 暮色为**真 AI 夜图**（无滤镜）；主站手机夜拍已换。
- ⏸ **手机日棋盘 9×9 未叠**：手机日仍用 `e1mob_003`（约 10×10）；手机夜 AI 图亦约 10×10；桌面日/夜已 9×9。按 lead「做不好就用现有 E1，不阻塞上线」保留并如实记录。
- 本轮可选补全新增 **1 请求 / 4 张**（全部成功）；成功累计（我方）**54 张 / 17 请求**；`bl usage summary` 之前显示 41（可能滞后/未即时计入）；以百炼账单为准；不再调用。
- 未换 B1、未约稿、未做其他 AI 调用。

## 4. 上线后回归（真实访问 `https://wkeeli.cn/gomoku/`；无头 Edge 独立 profile；Playwright Clock 10:00/21:00）
| 项 | 结果 |
|---|---|
| 1440×900 日/夜 | title「联机小游戏」；`body.e1-home`；h1「联机小游戏」88px；`scrollWidth=1440`、`scrollHeight=900`；日图 `e1-home…` / 夜图 `e1-night…`；0 pageerror / 0 console error / 0 4xx / 0 失败请求 |
| 1280×800 日/夜 | 无横向溢出；`sh=800`；h1 78px；内容不滚（800/800）；0 error |
| 375×844 日/夜 | `scrollWidth=375`、`scrollHeight=844`；h1 45px；手机日图 / 手机 AI 夜图；无溢出；0 error；一屏 |
| 旧 C 回退 | `?legacy=1`：`body` 无 e1-home、`__E1_MODE__=legacy`、旧 C `.fh-art--day` 显示、旧版式（1260×840）恢复、回退小牌存在、AI 说明隐藏；0 error |
| 三游戏入口 | 五子棋/连连看/大富翁 依次点创建 → 对应 view 可见、真实房间 `FK5B2N` / `3GEJ8C` / `C2RTNT`、地址栏 `?room=…`；点返回大厅正常（回 E1 首页）；0 error |
| 入房 | 无效房号 `ZZZZZZ` → 原 toast「房间不存在或已失效」；**唯一 404 为 `/api/join` 对不存在房间的预期 404**（控制台 1 条 Failed to load resource 来自该负向测试；正常加载/创建/退房 0 error） |
| 音乐/音效/语音 | `#music-play` 点击 → `is-playing`、audio 播放中（Morning，incompetech）；`#sfx-toggle` true→false；`#voice-root` 存在（1；单端未实拨，voice.js 未改） |
| 首页首屏体积（≤3.4MB） | **日桌面 1440/1280：2,756 KB**；**夜桌面：3,087 KB**；**手机日 2,431 KB / 手机夜 2,382 KB**（均 ≤3,482KB）；含 HTML/CSS/JS/字体/首页图及旧 C 隐藏资源；已移除 ZCOOL 851KB 预载 + 移动端不预载桌面图 |
| 其他 | `?legacy=1` 200；`/api/health` `{"ok":true,"rooms":…}`；旧 C 资源 200；新 assets/e1 全 200；静态文件无需重启即生效 |

**测试创建的临时房间**：`FK5B2N`（五子棋）、`3GEJ8C`（连连看）、`C2RTNT`（大富翁）——测试后均点「返回大厅」离开；按现有机制过期；未改服务端/数据。

## 5. 截图（新主站实拍；`docs/screenshots/e1-live/`）
- `home-day-desktop-1440.png` / `home-night-desktop-1440.png`
- `home-day-desktop-1280.png` / `home-night-desktop-1280.png`
- `home-day-mobile-375.png`（750×1688 @2x）/ `home-night-mobile-375.png`
- `live-game-gomoku.png`（创建五子棋进入对局实拍）
- `home-legacy-c-day-1440.png`（旧 C 回退实拍）

## 6. 已知遗留 / 说明
- **手机日棋盘仍约 10×10**、手机夜 AI 图亦约 10×10；**桌面日/夜均 9×9**（矢量兜底/重排；非原生手绘 9×9；木纹略柔化、石子位置微移）。
- E1 图像级其它：金饰/暖色略多、狐脸偏写实、指节仍简化、AI 味/无分层源文件；手机夜为 AI 新图（已非暮色）；桌面夜为同场景 AI 夜版。
- **AI 说明**：桌面页脚可见；手机端隐藏（避免与音乐条重叠）——保留在桌面页脚 + 本报告 + README；如 top 要手机也显示可在页面底部另加一行/弹层，但会略增高度。
- 旧 C 回退：`https://wkeeli.cn/gomoku/?legacy=1`（页脚有「回退对照」链接；`?legacy=1` 时小牌可切回 E1）；主站正常无预览牌。
- 首屏预算采用 Playwright 记录的 response Content-Length 合计（未 gzip 口径；更保守）；若按线上压缩则更低。
- 回滚：`ssh dev 'cd /opt/gomoku && tar xzf backup-web-before-e1-20261219-185026.tar.gz'`（或先 `rm -rf web && tar xzf ...`；备份含完整旧 web）→ 旧 C 立即恢复（无需重启；本次未触发回滚）。若只需回退首页：恢复旧 `web/index.html` 即可（hero-e1 资源可留）。
- 未改 B1/约稿/其他页面；showcase 状态已更新为 E1 ✅ 已上线；旧 staging `/blender-preview/hero-v2/` 仍保留（含最新夜色/手机夜）；`/art/` 备用路径仍 200。
