# 游戏作品总览页 showcase（taskId `games-showcase-page`）

**URL**：**https://wkeeli.cn/gomoku/blender-preview/showcase/**（带尾斜杠；**不带斜杠也自动 308→200**，沿用已修复的 Caddy 通用预览子目录 308）
- 静态预览页，部署于 dev `/opt/gomoku/web/blender-preview/showcase/`（仅预览目录）；**未动主站 `/gomoku/`、未改 app/玩法/协议/服务端、未重启任何服务**；未新增/修改 Caddy 配置（通用 308 已覆盖）。
- 本地源：`web/blender-preview/showcase/`（`web/blender-preview` 被 gitignore → 同一份源+资产镜像已提交到 `docs/art-direction-v2/hero/v03-ai/showcase/src/`）；截图留档 `showcase/shots/`。
- 目的：top 问「目前做了什么东西出来，是只有主页吗？」→ 一页看完：线上完整 C 3D 全套、v2「晨露绘本」E1 新首页预览、A→E1 候选稿、8 首歌单/38 音效、✅/🟡/⏸ 状态表。

## 页面内容（单页，5 段 + 顶部导航）
1. **Hero**：标题「第 2 代 C 3D 全套已上线可玩；新画风 v2『晨露绘本』先做出了一张新首页。」+ 两个 CTA（先玩线上完整版 → `https://wkeeli.cn/gomoku/`；看 E1 新首页预览 → `/gomoku/blender-preview/hero-v2/`）+ 数据胶囊（4 页/日·夜·16 张线上实拍；3 款可玩；8 首歌单；38 音效；8 版 hero 候选；1 个新首页预览）。
2. **① 现在线上能玩的（✅ 已上线）**：C 3D 全套 4 张线上实拍（`live-home/gomoku/llk/monopoly.jpg`，来自 `docs/screenshots/c-3d/batch3/` 日间实拍）+ 说明「第 2 代 C 3D，完整可玩」+ 线上链接 + 能力列表（房间/邀请/观战/重连/语音/自动日·夜；歌单/音效）。
3. **② 新画风 v2「晨露绘本」· E1 新首页（🟡 预览）**：E1 日/夜桌面大图（`e1-day/night-desktop.jpg`）、手机日/夜（`e1-day/night-mobile.jpg`）、hero-v2 预览链接；状态说明（桌面日 9×9 矢量兜底、桌面夜 AI 夜版、手机日 4:5 精修、手机夜暮色过渡；仍存：夜/手机棋盘约10×10、金饰略多、狐脸偏写实、AI 味/无分层；未过盲测/合规不部署主站）；**旧 C vs E1 日/夜并排对比**（`compare-day.jpg`、`compare-night.jpg`）。
4. **③ 候选稿一览（A→E1，8 版）**：A（备选·初代）/B（备选·咨询桌面审美）/C（未采用）/D（备选·曾评最强，46:54）/E、F（A 修整备选）/B1（桌面审美首选·未接入）/E1（**主推·预览中**）；每张缩略图+来源+一句话状态；注明均为 AI 生成候选 + 我方 UI、未上线；当前仅 E1 接入 hero-v2，B1 未接入。**未放 references/boards/内部评审/评审文档**；未复制内部评审文件。
5. **④ 其他已做（✅ 已上线）**：8 首森林歌单（列曲目；Kevin MacLeod CC BY 4.0；默认关闭；链接线上 `assets/MUSIC-CREDITS.md`）+ 38 个自制音效（Web Audio 合成、0 音频文件、默认开、38 音色/0 素材版权；链接 GitHub `docs/SOUND-DESIGN.md`）。
6. **⑤ 状态表**：✅ 已上线 = 第 2 代 C 3D 全套（首页/五子棋/连连看/大富翁 + 日/夜） + 歌单 + 音效；🟡 预览 = E1 新首页 `hero-v2`（未上线；B1 桌面备选未接入；待补全端 9×9/手机夜、盲测、合规）；⏸ 未做 = v2 内页（五子棋/连连看/大富翁的棋盘/图块/背景/头像等仍 C 3D）。**一句话**：「线上已经完整好玩；新画风 v2 目前做出了一个新首页（E1 预览中），但只有主页——内页还是 C 3D。」+ 下一步（等 top 拍板 E1/B1/保持/约稿）。
7. Footer：静态总览（预览，不写主站）；线上以 `/gomoku/` 为准；截图来源；AI 候选/合规声明。

## 资产（全部本地静态；无外链图片/字体 CDN）
- `assets/`：18 张 JPEG（4 张 C 3D 线上实拍 1200×750；E1 日/夜桌面 1440×900；手机日/夜 750×1688；日/夜对比 1984×664；8 张候选 760×475）；Noto Serif SC 子集 2；纸纹；favicon。总 **2.68 MB**。
- 字体：Noto Serif SC 子集本地 `@font-face`；LXGW WenKai 走主站同源 `/gomoku/assets/fonts/lxgw/...css`（200 已验证）。
- 截图压缩：`live-*` 来自 batch3 原图缩到 1200×750 q84；E1 来自 `integration/shots/polished-*`；候选来自各版本 1440 合成图缩 760×475。原图未复制进 staging（避免臃肿）；未带任何参考图/boards/内部文档。
- 页面：`index.html`（约 25KB、纯 HTML + 外链 CSS `showcase.css`；**无 inline style/script**、无 JS；照片 `<a target=_blank>` 看大图；`loading=lazy`；responsive）。CSP 兼容（同源样式/图片/字体）。

## 验证（无头 Edge / 独立 profile；2026-12-19）
- `https://wkeeli.cn/gomoku/blender-preview/showcase/` → **200 text/html**（约 25KB），title「作品总览 · 联机小游戏（C 3D 全套 × v2 晨露绘本）」；`.../showcase`（无斜杠）→ **308** → 带斜杠；`showcase.css`/`live-home.jpg` → 200。
- Playwright 1440×1000 与 375×844 各跑：**18/18 图片 loaded、0 broken、0 pageerror、0 console error、0 失败请求/0 4xx**；`scrollWidth = 1440 / 375` 无横向溢出；9 个区块（live/v2/cands/more/status 等）与 4 live/8 候选卡片存在；h1 62px（桌面）/29px（手机）；body 字体 LXGW WenKai 已加载；页面高度桌面约 6268px、手机约 10683px（锚点导航 + sticky 顶部，一页可滚动看完；移动端 2 列候选/1 列直播卡）。
- 链接核对：线上 `/gomoku/` 200；`/gomoku/blender-preview/hero-v2/` 200；`assets/MUSIC-CREDITS.md` 200（16632 B）；GitHub `docs/SOUND-DESIGN.md` 200。
- 移动截图肉眼核对：标题/正文/卡片可读，手机图并排 2 列，对比图可放大；无横向溢出。
- 截图留档：`showcase/shots/showcase-desktop.png`（全页）、`showcase-desktop-fold.png`、`showcase-mobile.png`（全页）、`showcase-mobile-fold.png`、`qa-desktop-cands.png`、`qa-desktop-status.png`、`qa-mobile-v2.png`。

## 诚实备注 / 待办
- 一页较长（尤其手机约 5–6 屏滚动）；用顶部锚点导航；若 top 想更短可裁候选稿区，但当前保留全部 8 版供比较。
- 候选一句话为简化版；细节以 `e1-polish/REPORT.md`/`integration/REPORT.md` 为准；未把内部评审/参考图/boards 放进 staging。
- E1 夜版/手机棋盘仍约 10×10、手机夜为暮色（已在页面明示）；B1 无手机、图像级未改；均未上线。盲测/合规未核 → 不部署主站。
- 未动主站/Caddy/app/服务端；只有静态预览新增。Caddy 通用 308 是上一任务 `hero-v2-trailing-slash-fix` 已加，本次仅验证。
- 本轮 **0 次 AI 调用/0 新图**；成功累计仍 50 张/16 请求；费用以百炼账单为准；无 AI 费用产生。
