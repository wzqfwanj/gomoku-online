# AI 试稿 · 停止生成 / Arrearage 状态总表（taskId `art-v2-ai-stop-arrears`）

> 2026-12-19 · 当前状态：**已停止所有 AI 调用；等 top 决定（充值继续 B1/B2 图像级修整 / 用现有 E 或 D / 转约稿）；未定前不再产生任何 AI 费用。**  
> 未部署、未动 `web/`/线上/dev2、未删旧 A/B/C/D/E/F/B1；未联系画师/未采购。

## 0. 一句话状态
- **AI 生成累计成功 38 张 / 13 请求**；**欠费后 0 张成功**；共有 **2 次失败尝试**（B1 R1、D R1；均 `HTTP 400 / api_code Arrearage`，各 2s 返回，0 张），**均未重试**，之后未再调用。**费用以百炼账单为准**（Console 未登录查不到；此前预算意向 ≤¥10–15，38 张无法确认是否超）。
- **合规提醒**：AI 图未过盲测/合规/条款核验前**不部署**；上线前核对百炼/qwen-image-3.0 条款与输出权利、AI 标识披露，保留 prompt/模型/时间/编辑记录，不冒充真人手绘，不用第三方参考图/画师图。

## 1. 候选现状（不删任何旧版）
| 候选 | 文件 | 状态/定位 |
|---|---|---|
| **D**（短 prompt 竖版 + 补子 edit） | `hero-v03-AI-D-1440.png`（WebP 125.0KB）+ `hero-v03-AI-D-mobile-750x1688.png`（138.1KB）；`round2.html` | **lead/top 评估「目前最强」**：严格 46:54、9×9 有子、手机 4:5、无可见水印；**4 张卡→应为3、白子略小、狐爪偏手套待修**（D-fix 因 Arrearage 未执行） |
| **B1**（B 原图 + UI/纸面修正 + 复核微调） | `b-fix/hero-v03-AI-B1-1440.png`（WebP **154.8KB**）；`b-fix/index.html`；`b-fix/REPORT.md` | **咨询复核（9ea2400）：桌面主候选成立**：纸面接缝/暖褐书脊/UI 上移/音乐条统一基本到位；约 **52:48（UI 内容 x≈782≈54:46）**；**图像级未改**；**B 手机 4:5 仍缺**（`mobile-fallback.html` 为旧过渡，以 E1 为准） |
| **E1**（E 场景 + B1 口径 UI/纸面） | `e1/hero-v03-AI-E1-1440.png`（155.8KB）+ `e1/hero-v03-AI-E1-mobile-750x1688.png`（113.7KB）；`e1/index.html`；`e1/REPORT.md` | **全端兜底备选**（桌面+手机同场景；手机为 E 独立 4:5 edit）；0 新生成；棋盘非9×9、约52:48；E1 盲测 `e1/blind-test/` |
| **A-fix E**（A 底图两轮 edit） | `round2/hero-v03-AI-E-1440.png`（154.6KB）+ `round2/hero-v03-AI-mobile-750x1688.png`（113.8KB）；`round2/index.html` | A 备选；圆白子/浅橘手/折耳/三卡/水彩更丰富；棋盘仍非 9×9、约 51:49；**手机 4:5 为 E 自己场景（独立 edit）**，可作手机整页候选 |
| **B 原 / A 原 / C** | `hero-v03-AI-{A,B,C}-1440.png` 等 | 保留；C 不推荐（仅质感参考）；A 原白子像水滴/深棕手套 |
| v0.2.1 | `hero/v02/hero-v02-1440.png` | 内部原创基线，不再当 hero 主推 |

## 2. 本轮（stop-arrears）做了什么（全部 0 生成）
- **B1-UI 核对/落文档**（已在 `b-fix/`）：采样 B 奶白纸色 `#FBF7EA`、去右页色温接缝、26px 极淡书脊、UI 上移约 10px、统一浅色音乐条、接受 **约 54:46**；`compare-v021-vs-AI-B1.png`、`compare-B-vs-B1.png`、`b-fix/REPORT.md`、`b-fix/index.html`、`index.html`、`AI-TRIAL-REPORT.md §10`、`README.md` 均已就位。
- **手机 4:5 过渡版**：`b-fix/mobile-fallback.html` — 暂用现有 **E 场景**手机整页（`round2/hero-v03-AI-mobile-750x1688.png`），**页面显著标注「非 B/B1 独立生成；仅版式过渡预览；不要当 B1 手机盲测图或上线图」**；`b-fix/blind-test/` 仍仅桌面（A=线上 C，B=B1）；**不用 E 手机图冒充 B1**。
- **D 现状**：`round3-D-fix/REPORT.md`、`preview/`（D 桌面/手机真实首页预览）、`blind-test-D/`（A=线上C，B=D 当前未修版；桌面+手机；Q1–Q4；KEY 隐藏）均已交付；未改 D 图；**未做任何需要 AI/人工修图的 9×9 棋盘/3卡/狐爪**。
- **不做的**：不再生成/不重试；不做 9×9 叠线/3卡/狐爪/蓝鸟等图像级修改（待 top 决定充值或约稿或选现有 E/D）；不部署。
- **更新**：`round2.html`、`index.html`、`AI-TRIAL-REPORT.md §9/§10/§11`、`README.md`、`b-fix/REPORT.md`、`b-fix/mobile-fallback.html`、本文件。

## 3. 调用/费用台账（如实）
| 阶段 | 请求 | 成功图 | 备注 |
|---|---|---|---|
| round1（P1/P3/edit） | 5 | 14 | 16:9 2688×1536；无可见水印 |
| short轮（edit-left、short、补子、short2、1664 像素测试） | 5 | 13 | 3:4 1728×2368；1664×928；无水印 |
| A-fix（R1 4 + R2 4 + 手机 3） | 3 | 11 | 16:9 / 1536×1920（4:5） |
| **合计成功** | **13** | **38** | **全部成功，无报错/无额度拦截（此前）** |
| 欠费后 B1 R1（失败） | 1 次失败 | 0 | `Arrearage`, HTTP 400, 2s, request `f79ac9fc-4072-98e3-937f-6ea572033f96`；未重试 |
| 欠费后 D R1（失败） | 1 次失败 | 0 | `Arrearage`, HTTP 400, 2s, request `fb0d6f90-6bbf-9631-93ec-54f98c3e95eb`；未重试 |
| 之后 | 0 | 0 | **不再调用，等 top** |

- 确切费用：`bl usage summary` → Console 未登录（exit 3）；API JSON 无 usage/cost；**以百炼账单为准**；38 张可能接近/超出「≤¥10–15」意向，无法确认。
- `bl` 本机 2.24.0（npm 2.25.0 未升级）；`--size` / `--watermark false` 在此前成功调用中生效（16:9→2688×1536、3:4→1728×2368、1536*1920→4:5、1664*928→1664×928；raw 底右无水印）。只上传我方自己的图（A/B 原图、v0.2.1 裁剪、自生成图）；**未上传第三方参考图/画师图**。

## 3.1 咨询 B1 复核（`9ea2400`）后更新（0 新生成）
- 咨询：**B1 纸面/书脊/UI上移基本到位，同意作为桌面主候选**；但仅 UI 层、B 手机缺 → 「桌面候选」非「全端可上线」；建议把 B1 口径套到 E 得 **E1（桌面+手机）** 作全端兜底，给 top「B1 桌面主候选 + E1 全端兜底备选」。
- 已做：B1 微调（纸面渐变提前到 x≈715–725 起、覆盖到 x≈805–810；x≈700–812 带叠纸纹；书脊改暖褐 #7A6448、24px、5–6%）；`b-fix/hero-v03-AI-B1-1440.png`（WebP 154.8KB）；版式口径统一为 **约52:48（UI 内容起点约54:46）**，lead/咨询两口径均接受；B1 图像级仍未改。
- **E1**：`e1/hero-v03-AI-E1-1440.png`（155.8KB）+ `e1/hero-v03-AI-E1-mobile-750x1688.png`（113.7KB；E 场景独立 4:5，非桌面裁切）；`e1/index.html`、`e1/REPORT.md`、`e1/blind-test/`（A=线上C，B=E1；桌面+手机；Q1–Q4）、`compare-B1-vs-E1.png`、`compare-v021-vs-E1.png`。**0 次 AI 调用、0 新图**。
- 定位：**B1 = 桌面主候选**；**E1 = 全端兜底备选**（桌面+手机同场景齐全）；D = lead/top 评估最强（46:54、9×9有子、手机4:5；四卡/白子/狐爪待修）；A/B/C 旧图保留。三者均**不建议原图直接上线**；欠费/等 top 期间不调用 AI。

## 3.2 咨询 §6 复核通过（`ba110ea`）· 最终定位（0 新生成）
- **B1 微调通过**：x≈750–790 浅灰白页沟带已消失（x=760→820 纸色 246,241,232→252,247,238 平滑）；暖褐书脊 `#7A6448`/24px/5–6% 不再冷灰绿；UI 上移/浅色音乐条/约52:48（UI内容 x≈782）确认；**不再追 100%**；B1 定位不变：**桌面第一眼主候选**；图像级未改、B 手机缺，欠费期间只作桌面候选。
- **E1 达到并超过「全端兜底」标准**：桌面纸面 #FBF6EA 与 E 插画奶白底融合、暖褐书脊/纸纹带/UI 上移/浅色音乐条与 B1 同口径；E 场景圆白子+浅橘爪、一耳折下+茶杯茶汽、三卡（蘑菇/雏菊/橡果）、小屋/两骰/茶壶/蓝鸟全，水彩层次比 B1 更丰富；手机 750×1688 是 E 场景独立 4:5（非裁切），角色/棋盘/三卡/小屋/骰子/茶壶/蓝鸟都在安全区，UI 紧凑无溢出。**E1 是当前唯一「桌面+手机同场景、主要图像级语义已修」的完整候选。**
- **给 top 一句话对比**：**B1 = 桌面审美首选**（最晨露绘本；图像级未修/无 B 手机/只桌面）；**E1 = 全端兜底/完整候选**（同场景独立 4:5；白子/浅橘手/三卡/折耳已修；水彩最丰富；棋盘约10×10非9×9/金饰暖橘偏多/狐脸写实/指节简化/AI味）；**D = lead/top 评估最强**（严格46:54、9×9有子、手机4:5；四卡/白子/狐爪未修；咨询本轮未复核）。**若看全端预览/临时上线候选 → E1 摩擦最小**（只需再修棋盘9×9/指节/降金，无需重生成手机）；**只桌面上线第一眼 → B1 仍审美首选**；**均别原图直接上线**。
- **同屏对比页**：`top3/index.html` —— B1 / E1 / D（统一纸面口径；D 重渲染为 `top3/hero-v03-AI-D-u-1440.png`，仅 CSS，原 D 保留；0 新生成）。对比含咨询一句话、短板、链接、欠费恢复后路线（E1→修棋盘9×9/指节/降金；B1→图像级+独立手机4:5 或作约稿 target）。
- 欠费未恢复：0 次 AI 调用、0 新图；成功累计仍 38 张/13 请求；等 top 前不再调用。未上线/未动 web。

## 3.3 E1 真实首页接入 · staging 预览上线（`art-v2-e1-home-integration`，0 新生成/未调用 AI）
- 预览：**https://wkeeli.cn/gomoku/blender-preview/hero-v2/**（带尾斜杠；`?clean=1` 隐预览牌；`?legacy=1` 旧 C 起；左下「切回旧 C 版」对照）。本地源 `web/blender-preview/hero-v2/`；部署仅 dev `/opt/gomoku/web/blender-preview/hero-v2/`；**主站 `/gomoku/` 未动**：远端 `web/index.html` sha 前后 `9316c1a3…`、title「联机小游戏」；未重启、未改玩法/协议/服务端。
- 真实首页接入：staging index = 主站 index 副本 + `<base href="/gomoku/">` + `body.e1-home` + `hero-e1.css/js`；真实 app.js/voice.js/sfx.js/music/API/弹窗/自动主题全部保留。三游戏→现有 `?room=` 玩法入口（实测五子棋建房 `G5Z94B`→`/gomoku/?room=G5Z94B`→对局→返回大厅）；无效房号 toast；音乐可播（Morning）、音效开关正常；旧 C 日/夜回退实拍；375×844 一屏、1440/1280/375 无横向溢出；0 pageerror/0 失败请求。
- 夜色：选 **E1 同场景暮色处理**（CSS 调暗/冷调 + 暗纸 UI + 星点；0 新图）→ 日/夜/手机自洽；旧 C 夜更精致但画风跳，对比 `integration/shots/night-compare-desktop.png`；如 top 爱旧 C 夜可改夜间作用域（无需 AI）。
- 9×9：E1 手绘棋盘约 10×10/11×11 线；矢量叠 9×9 会双线/破坏水彩 → **按 lead 授权接受 10×10 偏差、不硬改**（证据 `integration/shots/board-crop-e1.jpg`）。
- 交付：`integration/REPORT.md`、`integration/shots/`（E1 日/夜桌+手机、旧C 日/夜、对比、预览牌、1280、对局测试）、`integration/blind-test/`（A=线上 C、B=E1 新首页；桌面+手机+夜；Q1–Q4；KEY 隐藏；表单）；盲测未发卷/未声称通过；**主站替换等 lead 把关（未做）**；0 AI 调用/0 新图；成功累计仍 38 张/13 请求。

## 3.4 E1-polish（`art-v2-e1-polish-ai`，百炼恢复后：3 请求/12 张，全部成功，已停）
- 日间桌面 = `gen-e1pol-r1/e1pol1_004`（狐爪指节/圆白子/三卡/金饰略降）+ **矢量 9×9 兜底**（透视展开+inpaint+9横9竖+16子重排+落点；`e1-polish/picks/E1-polish-day-9x9.png`）→ staging `e1-home-2688x1536.webp`（302KB）。
- AI 夜版桌面 = `e1night_003`（月光/提灯/萤火/深蓝紫+暖纸 UI，右面板 57.5% 让提灯露出；`e1-polish/picks/E1-polish-night-desktop.jpg`）→ `e1-night-2688x1536.webp`（391KB）；手机日 = `e1mob_003` 4:5 精修（`E1-polish-mobile-day.jpg`；棋盘仍约10×10）→ `e1-mobile-750x938.webp`（100KB）；手机夜 = 精修手机日图+CSS 暮色（非独立夜图，过渡）。
- staging 已更新并实拍 `integration/shots/polished-{day,night}-{desktop,mobile}.png`；盲测 B 图已换 polish；旧图 `v1-e1-*` 保留；主站未动（sha `9316c1a3…`）。
- 遗留：夜版/手机棋盘仍 ~10×10（只桌面日间叠 9×9）；手机夜为暮色；B1 可选本轮跳过（额度用满，优先 E1）；金饰/狐脸/AI味；盲测/合规未做；**主站等 lead 绿灯**。
- 台账：本轮 12 张/3 请求（44s/49s/40s，无 Arrearage）；累计成功（我方）50 张/16 请求；`bl usage summary` 当时显示 Images 41（可能滞后）；以百炼账单为准；**已停止调用**。

## 3.5 作品总览页 showcase（`games-showcase-page`；0 新生成/未调用 AI）
- **URL**：https://wkeeli.cn/gomoku/blender-preview/showcase/ （无斜杠 308→200）；纯静态；仅 dev `/opt/gomoku/web/blender-preview/showcase/`；未动主站/app/Caddy/服务端。
- 一页：线上 C 3D 全套（4 页实拍+链接）→ v2 E1 新首页（日/夜桌+手机+旧C对比）→ A→E1 8 版候选稿（E1 主推/B1 桌面备选/C 未采用等）→ 8 首歌单+38 音效 → ✅/🟡/⏸ 状态表（**新画风目前只有主页；内页仍 C 3D**）；未放 references/boards/内部评审。
- QA：1440/375 图 18/18、0 error/失败/4xx、无横向溢出；截图 `showcase/shots/`；源+资产 `showcase/src/`；报告 `showcase/REPORT.md`。

## 3.6 全版本美术总览 showcase（urgent · 2026-12-19 18:2x）
- URL：https://wkeeli.cn/gomoku/blender-preview/showcase/ （200；无斜杠 308→200；如仍 404 用 `?v=3` 硬刷新）；dev `/opt/gomoku/web/blender-preview/showcase/`；源/资产镜像 `showcase/src/`（48 files/5.06MB）；主站/Caddy/app 未动。
- 已扩为**全版本**：① 第1代 2D 水彩森系（forest 旧截图 4 页；❌ 已弃用/偏 AI 味）→ ② G0 三风格 A 黏土/B 低纸/C 水彩（18 张=3 张各 6 图联系表；选 C）→ ③ 第2代 C 3D（Batch3 四页线上实拍 + Batch3 背景/角色/UI + Batch2 玩法件 4 表 + Batch1 日/夜门面；✅ 线上）→ ④ 第3代内部 v0.1（P1 3 缩略+色稿+4 角色）/v0.2/v0.2.1（对比/手机；内部基线未上线）→ ⑤ E1 新首页预览（日/夜桌+手机+旧C对比；🟡）→ ⑥ 8 版 AI 候选 A→E1 → ⑦ 8 歌曲+38 音效 → ⑧ 状态表（❌/✅/🟡，仅主页、内页仍 C 3D）。
- QA：1440 43/43 图、0 error/4xx/无溢出（~11,782px）；375 43/43、0 error、无溢出（~19,070px）；截图 `showcase/shots/`（showcase-{desktop,mobile}.png + qa-desktop-*）；报告 `showcase/REPORT.md`。未放 references/boards/内部评审/KEY；0 AI 调用。

## 3.7 E1 上线主站（`games-e1-go-live` · 2026-12-19 18:50–18:53）
- **E1 已上线 https://wkeeli.cn/gomoku/**（top「按你的来/相信你」→ lead 拍板 E1；不换 B1/不约稿）。
- 备份：dev `/opt/gomoku/backup-web-before-e1-20261219-185026.tar.gz`（100,365,734B，sha256 `f246bcdb…`）；旧 index sha `9316c1a3…`；**新 index sha `60fc1cef22323f263db0aa77999624417c10c11e0afd98f2506fbd92dacdfb40`**；title「联机小游戏」；未重启 gomoku（MainPID 56740/NRestarts 0）；未改 server/玩法/协议；Caddy 未改。
- 合入：`web/index.html` + `web/assets/e1/{hero-e1.css,hero-e1.js,e1-home,e1-night,e1-mobile,e1-mobile-night,fonts,paper-grain}`；CSS/JS 放 `assets/e1/`（主站根文件白名单限制，首版 /hero-e1.css 404 已即时修正）；正常无预览牌；旧 C 回退 `?legacy=1`（页脚链接 + 回退小牌）；AI 说明桌面页脚（手机隐藏防音乐条重叠）+ README；移除 ZCOOL preload、手机不预载桌面图。
- 可选补全：✅ 桌面夜 9×9 叠线；✅ 手机独立 AI 夜版（1 请求/4 张，e1mobnight_001，替换 CSS 暮色）；⏸ 手机日棋盘仍约 10×10。本轮 +4 张/1 请求；成功累计（我方）54 张/17 请求；已停调用。
- 回归：1440/1280/375 日/夜无溢出/0 error（正常加载）；三游戏创建→`?room=`→返回大厅 OK（临时房 FK5B2N/3GEJ8C/C2RTNT 已离开）；无效房号 toast（唯一 404 为 /api/join 预期负向）；音乐可播、音效切换、voice-root 存在；旧 C 回退 OK；首屏体积日 2756KB / 夜 3087KB / 手机日 2431KB / 手机夜 2382KB（≤3.4MB）。截图 `docs/screenshots/e1-live/`（9 张）；报告 `hero/v03-ai/integration/E1-GO-LIVE.md`。
- showcase 已更新：E1 ❌→✅ 已上线 / 状态表；旧 staging `/blender-preview/hero-v2/` 仍保留。

## 3.8 内页双版本启动：五子棋 B 纸艺 + E1 水彩样张（`games-inner-pages-dual` · 2026-12-19 晚）
- top 新决策：内页不做单选，B 纸艺版与 E1 水彩版**都做**；三页均双版本推进；**E1 时间线 A/B/C 等看完 8 张稿再定——未动/不假定**。
- 先只做五子棋：`docs/art-direction-v2/inner-pages/gomoku/`（`b-gomoku-{day,night}.png`、`e1-gomoku-{day,night}.png`、`compare.jpg`、`contact-sheet.jpg`、`ASSETS-INVENTORY.md`、`REPORT.md`、`mock/*.html`、`src/b_gomoku_board.py`）。
- B：本地装 **Blender 4.5.10 LTS**（清华镜像 zip；winget 卡住已弃）→ 打开既有 B .blend 成功（49s 测试）；新渲染纸艺 9×9 棋盘日/夜（47s/45s，1024²，21 手棋局）；复用 B 狐/蘑菇林；纸片兔头像为临时；CSS 纸艺 UI；**0 AI 费用**。
- E1：**turbo 免费 2 张**（日 t2i 6s / 夜 edit 14s；1664×928；阿栗左/小团右/空桌）；矢量 9×9 棋盘+21 手（与 B 同棋局）；头像从背景裁切；暖纸 UI；**pro 2/10 未动、turbo 8/10 余、未用 3.0、0 付费**。
- 验证：4 张 mock 1440×900 无溢出、0 console/pageerror/0 失败、图片全载；线上未动；时间线未动。
- ETA/estimate：样张阶段三页双版本约 2 天量级（再做连连看+大富翁 1–1.5 天）；可上线真实页面双版本三页约 12–15 人日（并行 6–7.5 工作日）；先五子棋双版本约 4–5 人日（并行 2–2.5 天）；详 `ASSETS-INVENTORY.md`。**等 lead/top 看样张。**

## 3.9 统一公网展示页 gallery（`games-unified-gallery` · 2026-12-19 22:00）
- **唯一发 top 的 URL：https://wkeeli.cn/gomoku/gallery/**（带/不带斜杠都 200；静态、公开、无登录；新路径避旧缓存）。之后所有待看内容只发这一个链接。
- 内容：① E1 时间线「待你选 A/B/C」contact sheet + 8 picks（桌 6 + 手机 2，段名/文案）+ A/B/C 方案说明（A 原稿直接全量 / B 先小修再全量（建议）/ C 先保留日/夜两态）+ 明确「首页仍日/夜 2 态、时间线未接入」；② 内页双版本进行中：五子棋样张（compare/contact + B/E1 日/夜 6 图），连连看/大富翁占位（自动扫描 `inner-pages/`）；③ E1 新首页已上线实拍 4 张 + 链接；④ 全部版本入口/G0 三风格；⑤ 线上游戏。
- 自动发布：`scripts/publish_gallery.py`（扫描本地源 → 优化 WebP ≤1280/hash → `web/gallery/{index.html,manifest.json,assets}` → 部署 dev `/opt/gomoku/web/gallery` + 镜像 `/opt/gomoku/web/blender-preview/gallery`；Caddy 精确 `handle /gomoku/gallery` + `handle_path /gomoku/gallery/*` 映射；因 server 静态白名单不含 /gallery；未改 server.py）；用法/加内容/回滚见 `docs/GALLERY.md`。
- 部署：备份 `Caddyfile.bak-before-gallery-20261219-2200`；validate/reload Caddy；release tars `/opt/gomoku/gallery-releases/gallery-*.tar.gz` + `backup-gallery-before-*`；**主站 index sha 仍 `60fc1cef…` 未动；gomoku 未重启（PID 56740/NRestarts 0）**。
- QA：`gallery/` 200、无斜杠 200；22 图 + favicon 全 200；1440/375 无横向溢出、22/22 loaded、0 error/4xx/failed；截图 `docs/screenshots/gallery/`；构建 v20261219-220025 / updated 22:00。
- 时间线未接/未假定；内页样张仅五子棋；详见 `docs/GALLERY.md`。

## 3.10 统一入口迁移 + 版本化轮替 showcase（`games-showcase-unified` · 2026-12-19 22:10）
- **对外唯一入口：https://wkeeli.cn/gomoku/showcase/**（`/gomoku/gallery/` = 内部/兼容 alias，同页 200；不对外发送；`docs/GALLERY.md` 已按此改写）（带斜杠 200；**无斜杠也直接 200**（22:22 起；`<base href="/gomoku/showcase/">`、Caddy `handle /gomoku/showcase`、HTML no-store）；**`/gomoku/gallery/`/`/gallery` 亦 200 同一页（22:26 起兼容 alias，不再 308；manifest 同 22 图；备份 `Caddyfile.bak-before-gallery-alias-20261219-2226`）**；旧 `/gomoku/gallery*` → 308 到 showcase；旧 `/gomoku/blender-preview/showcase/?v=6` 保留为全版本历史页 200）。
- **版本化轮替已实现并实测**：当前 `v20261219-2221`（含素材清单/费用摘要；22 图；包 8MB）；archive 2 份 `v20261219-2214`、`v20261219-220949`（含 index/manifest/assets）；`manifest.json` 含 `version/updated_at/current[]/archive[]`；`archive/index.html` 历史版本页 200，当前页导航/顶部/页脚有「历史版本」入口。当前稳定路径 `assets/timeline/…`、`assets/inner/gomoku/…` 等；HTML `?v=<version>` 破缓存。
- 发布：**`python scripts/publish_showcase.py`**（替代 gallery 脚本；扫描源→优化 WebP→当前+archive→部署 dev `/opt/gomoku/web/showcase/` + 镜像 `/opt/gomoku/web/blender-preview/showcase-unified/`→release tar `/opt/gomoku/showcase-releases/showcase-<ver>.tar.gz`）；规则/加图/回滚见 `docs/SHOWCASE.md`（`docs/GALLERY.md` 标 superseded）。
- Caddy：`redir /gomoku/showcase /gomoku/showcase/ 308` + `handle_path /gomoku/showcase/*` → backend `/blender-preview/showcase-unified{uri}`；`/gomoku/gallery` & `/*` → 308 `/gomoku/showcase/`；备份 `Caddyfile.bak-before-showcase-noslash-20261219-2222`（最新）/`…-final-20261219-2212`；替换了之前 alias 块；validate/reload，未重启 gomoku；未改 server.py。
- 验证：showcase/ 200（39,246B）、showcase 308→200、manifest/archive/归档 snapshot/assets 全 200、gallery 308→showcase、旧 showcase 200、主站 200 & sha 未变（`60fc1cef…`）；1440 页高 7674/375 页高 12285，22/22 图 loaded、0 error/4xx/失败、无横向溢出；截图 `docs/screenshots/showcase/`；当前与 archive 均 22 图。
- 内容不变：时间线待选 A/B/C（未接入/首页仍日/夜2态）、内页双版本五子棋样张+占位自动扫描、E1 已上线 4 实拍、G0/全版本入口、线上游戏。

## 3.11 三套完整美术首轮 ①+②（`games-three-art-sets` · 2026-12-19 22:39）
- `/gomoku/showcase/` 顶部新增「三套完整美术 · 24 张整页 mock」版块（当前 `v20261219-2238`；37 图；archive `v20261219-2237`；包 8.3MB；showcase/gallery/无斜杠均 200；37/37 loaded、0 error/4xx、375 无溢出）。
- 首轮已出 **12/24**：三套主页 6/6（B 主页新 2、E1 主页复用线上实拍 2、粘土主页新 2）+ 三套五子棋 6/6（粘土新 2、B/E1 现有 4 复用）；连连看/大富翁 0/6 待 G2/G3。
- 新渲染：粘土 9×9 棋盘（21 手同 B/E1；基于 a_clay blend + clay_gomoku_board.py；Blender 4.5.10 CPU 48spp 1024²；日 63s/夜 60s；2 张）；B/粘土主页 + 粘土五子棋 HTML mock（Playwright 2160×1350 PNG）。
- **0 AI 调用/0 付费**（turbo 余 8、pro 2 未动、3.0 未用）；**角色一致性如实未过**：B/粘土小团为临时头像，正式纸艺兔/粘土兔/阿财待渲染；E1/B 五子棋现有首轮待返工 → 展示页标注「首轮 mock / 临时兔 / 待正式化」，不冒充 PASS。
- 交付/清单/估：`three-sets/ASSETS-INVENTORY.md`、`PLAN.md`（执行状态）、`REPORT.md`（§5）；`three-sets/compare/{home,gomoku}.jpg`、`contact-sheet.jpg`；剩 12 张 + 角色正式化 ~3.5–5.5 人日（并行 2–3 天），¥0 优先免费/本地 CPU。

## 3.12 角色一致性第一版（`games-art-character-consistency` · 2026-12-19 23:12）
- **E1 水彩五子棋已修正 → PASS**：旧内页两只≠主页（FAIL）；以 E1 主页 raw 为参考 `qwen-image-2.1-turbo` edit 2 次免费（日 13s/夜 8s；turbo 余 7/10、pro 2 未动、3.0 未用）→ 同一对阿栗/小团；叠 9×9 棋盘 21 手 + UI + 主页裁切头像；`e1-watercolor/gomoku-{day,night}.png`。
- **canonical**：`three-sets/_character-sheet/{watercolor,paper,clay}/`（ali/tuantuan/avatar/sheet.jpg/SOURCE.md）；`compare-character-consistency.jpg`（before/after 日/夜 × 阿栗/小团）；`_character-sheet/CHECKLIST.md`（结论/逐项对照/方法）。
- **B/粘土**：主页↔五子棋同一文件（B 狐/粘土狐 + 同一临时兔头像）→ 同套一致；正式纸艺兔/粘土兔/阿财待渲染 → 不标正式 PASS。
- **展示**：`/gomoku/showcase/` 新增「角色一致性 · before / after」小节（对照大图 + 3 sheets + 结论/规则）；当前 `v20261219-2312`（41 图；archive `v20261219-2311`；10MB；41/41 loaded、0 error/4xx、375 无溢出）；旧 E1 图留档 before；PLAN §3.1/REPORT §6 已更新。**未做**：llk/monopoly 三套、阿财、正式兔。

## 3.13 G2 连连看三套（`games-three-art-sets-scope-lock` · 2026-12-19 23:21）
- 三套连连看 日/夜 6 张已出（`three-sets/{b-paper,e1-watercolor,clay}/llk-{day,night}.png`）；`compare/llk.jpg`；三套版块 18/24（主页/五子棋/连连看齐，大富翁待 G3）。
- E1：2 次免费 turbo edit（以 E1 主页 raw 为参考；同一对阿栗/小团；日 12s/夜 9s；turbo 余 6/10）+ C3D 水果 tiles 复用；B/粘土：既有狐/林 + 纸艺/粘土风 PIL 8 对图块 + 同套临时兔头像。
- 角色：E1 连连看 PASS（主页同对）；B/粘土 同套一致（临时兔，正式待做）。展示 `v20261219-2321`（48 图；archive `v20261219-2312`；11MB；48/48 loaded、0 error/4xx、375 无溢出）。0 付费/0 3.0；未扩项。**待做**：大富翁三套（G3）。

## 3.14 G3 大富翁三套 + 24/24 收官（`games-three-art-sets-scope-lock` · 2026-12-19 23:31）
- 三套大富翁 日/夜 6 张已出（`three-sets/{b-paper,e1-watercolor,clay}/monopoly-{day,night}.png`）；7×7 环形 24 格 + 中心骰子/事件/按钮 + 玩家卡/棋子；E1 以主页 raw 为参考 edit 2 次免费（同一对阿栗/小团；日 12s/夜 8s）；B/粘土 既有狐/林 + CSS/emoji 棋盘；阿财仅店招不出脸。
- **24/24 全出齐**：三套 × 主页/五子棋/连连看/大富翁 × 日/夜 + 4 compare + 矩阵 + 角色 4；展示 `v20261219-2331`（55 图；archive `v20261219-2328`；13MB；55/55 loaded、0 error/0 4xx、1440/375 无溢出；无 pending 占位）。
- **角色**：E1 三内页均主页同对角色 PASS；B/粘土 主页↔三内页同资产（临时兔一致）；正式兔/阿财/正式图块与棋盘 Blender 版待做（不冒充正式资产）。
- 额度：全程 E1 6 次免费 turbo（余 4/10）、pro 2 未动、3.0 未用、未付费；B/粘土 0 AI（粘土棋盘 2 渲染 ~123s；其余 PIL/CSS mock 级）。**未扩项**（不碰时间线/别的页面/新玩法）。**待做**：正式纸艺兔/粘土兔/阿财 + 正式图块/棋盘 Blender 版（~1.5–2.5 人日，¥0 本地 CPU）。

## 4. 等 top 决定（未定前不产生任何 AI 费用）
1. **充值 → 继续 B1/B2 图像级修整**（`prompts/FIX-B-r1.txt`：棋盘9×9/3卡/金杯→1–2/折耳65–75%/灰蓝鸟/降金/蓝影；每轮 ≤4 张、≤2 轮）+ B 同场景手机 4:5（3–4 张）；修后换盲测 B 图重测。或同样方式修 D（`prompts/FIX-D-r1.txt`：4卡→3卡/白子/狐爪；≤4 张/轮）。
2. **不充值 / 用现有**：D 当前版（最强；四卡/白子/狐爪待修；手机 D 已有）或 E（手机一致；棋盘非9×9、约51:49）或 B1（约54:46；手机用 E 过渡并标注非 B）；三者均**不建议原图直接上线**。
3. **转约稿**：`commission/` 已备（brief/sourcing/zip 5.5MB；未联系/未付款）；D/B1 可作 target 参考；**top 说转约稿 → 立即停 AI**。
4. **盲测**：`blind-test-D/`（C vs D，桌面+手机）与 `b-fix/blind-test/`（C vs B1，仅桌面）已备；v0.2.1 旧盲测暂缓；**未过盲测/合规不部署**；读结果把「像 AI 插画/商业童书」与「方向不好看」分开统计。

## 5. 关键路径
- 总览：`index.html`；D 画廊：`round2.html`；B1：`b-fix/index.html`；A-fix：`round2/index.html`；预览：`preview/index.html`、`preview/mobile.html`；盲测：`blind-test-D/index.html`、`b-fix/blind-test/index.html`；报告：`AI-TRIAL-REPORT.md`、`round3-D-fix/REPORT.md`、`b-fix/REPORT.md`、`AI-TRIAL-REVIEW-consult.md`；图像：`hero-v03-AI-{A,B,C,D,E,F,B1}*`、`round2/`、`b-fix/`；约稿：`commission/`。
- 原始未提交：`gen-*/`、`*-log.json` 本地保留（gitignored）；欠费日志含临时签名 URL 未提交。
