# E1 精修（AI 生图 + 9×9 矢量兜底 + AI 夜版 + 精修手机）· taskId `art-v2-e1-polish-ai`

> 2026-12-19 · 百炼恢复后按 lead：1 轮 edit（≤4）修 9×9 棋盘/狐爪指节/金饰降饱和；夜版 ≤4；余量处理 B1 可选；总计 ≤12 张 / 3 请求；完即停。**本轮 3 请求 / 12 张，全部成功（44s / 49s / 40s）；无 Arrearage；已停止调用。**  
> 成功后接入 staging `blender-preview/hero-v2`（已更新）；**主站仍不动，等 lead/top 绿灯**。

## 0. 结果一览（先看）
- **日间桌面（9×9）**：`picks/E1-polish-day-9x9.png`（2688×1536；= `gen-e1pol-r1/e1pol1_004.png` + 矢量 9×9 兜底）；用于首页 `e1-home-2688x1536.webp`。
- **夜版桌面（AI 真夜版）**：`picks/E1-polish-night-desktop.jpg`（`gen-e1pol-night/e1night_003.png`；月光/提灯/萤火/深蓝紫夜+暖光；角色/道具/三卡/蓝鸟/构图保留；右侧暖纸留白）；用于首页 `e1-night-2688x1536.webp`。
- **手机 4:5（日）**：`picks/E1-polish-mobile-day.jpg`（`gen-e1pol-mobile/e1mob_003.png`，1536×1920 → 750×938 WebP）；用于首页 `e1-mobile-750x938.webp`。
- **手机夜**：用精修手机日图 + CSS 暮色（filter）过渡（**非独立 AI 手机夜版**；本轮预算/请求已用满 12 张；见 §4 限制）。
- **预览**：https://wkeeli.cn/gomoku/blender-preview/hero-v2/ （已更新为 polish 版；`?clean=1` 无预览牌；`?legacy=1` 旧 C；主站未动 sha `9316c1a3…` 未变）。
- **新截图**：`integration/shots/polished-{day,night}-{desktop,mobile}.png`，并同步为 `e1-*.png`、盲测 B 图、对比图（旧图保留 `v1-e1-*.png`）。

## 1. 本轮生成台账（全部 edit；16:9 或 1536×1920）
| 请求 | 输入 | 参数 | 输出 | 结果 |
|---|---|---|---|---|
| R1：日间修整（n=4） | `gen-fix-r2/fixr2_001.png`（E1 原底图） | `prompts/E1-POLISH-r1.txt`：9×9 棋盘（9 横+9 竖）、圆白子、狐爪指节、金饰/暖色略降；`--size 16:9 --n 4 --watermark false --prompt-extend false` | `gen-e1pol-r1/e1pol1_00{1..4}.png`（2688×1536） | 4 张均成功；**e1pol1_004 最佳**：狐爪有拇指+食指+指节/指缝、白子正圆、三卡齐、蓝鸟/橡树/道具保留；**但棋盘仍是约 10×10/11×11**（4 张均数不对）→ 走矢量兜底 |
| R2：AI 夜版（n=4） | `gen-e1pol-r1/e1pol1_004.png` | `prompts/E1-POLISH-night.txt`：同场景夜晚，深蓝紫夜空+满月+月光+桌面提灯+萤火/星点，保留角色/道具/棋盘/构图；`--size 16:9 --n 4` | `gen-e1pol-night/e1night_00{1..4}.png` | **e1night_003 选用**：月亮+提灯+萤火、深蓝紫夜、红狐/白兔/三卡/小屋/骰子/茶壶/蓝鸟齐、右侧暖纸留白适合 UI；夜版棋盘仍约 10×10（未叠加） |
| R3：手机 4:5 日间（n=4） | `gen-e1pol-r1/e1pol1_004.png` | `prompts/E1-POLISH-mobile.txt`：重排 4:5 竖版 1536×1920，保持同场景/角色/三卡/道具/手部指节，全入中央安全区；`--size 1536*1920 --n 4` | `gen-e1pol-mobile/e1mob_00{1..4}.png` | **e1mob_003 选用**：4:5 竖版、角色大而完整、狐爪指节/圆白子/折耳/三卡/小屋/骰子/茶壶/蓝鸟全；**棋盘约 10×10（手机未叠 9×9）** |
| 余量（≤4） | — | lead 说可选 B1 4→3 卡 + B 手机 4:5 | — | **跳过**：本轮 12 张/3 请求已用满，优先 E1 日/夜/手机；B1 未改（B1 仍咨询桌面最爱，B 手机仍缺） |

- **本轮 12 张 / 3 请求**；成功累计（我方）**50 张 / 16 请求**（此前 38 张/13 请求 + 本轮 12 张/3 请求）；另 lead 自测 1 张；`bl usage summary` 查询时显示 **Images 41**（可能未即时计入本轮/编辑类；以百炼账单为准）；本轮全部 exit 0、无 Arrearage、无报错拦截；**完成即停，未再调用**。
- 水印：本轮 raw 未见「AI 生成」水印（抽检同前）；图片真实编码 PNG（PIL）；未上传第三方图（输入全是自生成 E 图/本节链）。

## 2. 9×9 矢量兜底（只做在**日间桌面**）
- 原因：R1 4 张与之前多轮都仍画 ~10×10/11×11；按 lead「棋盘仍不对→矢量叠 9×9 兜底」。
- 方法（`_build` 脚本流程，纯本地图像处理，非 AI）：① 对 `e1pol1_004` 棋盘透视四边形做单应变换到 900×900 正视图；② 检测/定位 16 枚黑白子（14 自动 + 2 枚左下人工补）与淡红落点圈；③ 用 OpenCV inpaint 去掉旧网格/旧棋子位置，保留木纹底色与颗粒；④ 画 **9 条横线 + 9 条竖线**（手绘微抖、暖深棕 5px、水彩纸纹低对比），石子按最近空交叉点重排（**16 枚、黑白数量/外观保留**），淡红虚线落点圈放到最近空交叉点；⑤ 逆变换回原透视，羽化合成回场景（只改棋盘区域，其余像素未动）。
- 结果：**清晰 9×9（9 横 9 竖，可数）**、石子全部落在交叉点、有淡红落点；棋盘与手绘场景融合可接受（`shots/board-crop-e1-9x9.jpg` 可放大看）。`e1pol1_004-9x9.png`。
- 已知瑕疵（诚实）：① inpaint 使原石子位置的木纹略有柔化/极淡残影；② 石子位置为「就近对齐 9×9 交点」有轻微移动（数量/黑白/样式保留，棋局形状与原始略有差别）；③ 网格线比原手绘线更直/更深一点（仍是暖棕/微抖）；④ **只叠了桌面日间**；**夜版桌面与手机版棋盘仍是 AI 的手绘 ~10×10**（未叠；如要全端严格 9×9，需要同法再做夜/手机两张，约 10–15 分钟；本轮先交付）。若 top 要求严格全端 9×9 → 可继续补，或接受夜/手机小幅偏差。

## 3. 夜版（AI 真夜版）+ 首页自动日/夜
- 夜版桌面：`gen-e1pol-night/e1night_003.png` → `e1-night-2688x1536.webp`；月/提灯/萤火/星点；角色/道具/棋盘/三卡/蓝鸟/构图保留；右留白暖纸。
- 首页夜间策略（保持自动、无手动按钮）：日间 = 9×9 精修日图；夜间 = **AI 夜版图 + 同一暖纸 UI**（夜间版式右页左移到 57.5% 让提灯露出；标题/文案仍可读；lead 文案 18.5px 单行）；手机夜 = 精修手机日图 + CSS 暮色（非独立夜图）。
- **仍未做**：夜版棋盘 9×9 叠加（仍 ~10×10）；AI 夜版与日版并非逐像素同源（构图/角色气质一致，但细节略有重绘）；手机夜无月亮/提灯（仅暮色滤镜）→ 属过渡；如 top 必须全端严格统一夜版，可再补 1–2 张手机夜/夜棋盘叠线。
- 与旧 C 夜对比：`integration/shots/night-compare-desktop.png`（左旧 C 夜/右 E1 AI 夜）；选 E1 夜版（与 E1 日/手机同一世界观、暖纸 UI 连续），旧 C 仍可整体回退。

## 4. 首页接入更新（staging）
- 资产替换：`web/blender-preview/hero-v2/assets/`：`e1-home-2688x1536.webp`（9×9 日，302KB）、`e1-night-2688x1536.webp`（AI 夜，391KB）、`e1-mobile-750x938.webp`（精修手机，100KB）；CSS 更新：夜间背景切 AI 夜图 + 夜间纸面板 57.5%、手机夜保持暮色滤镜；其余（真实 app/API/音乐/音效/语音/旧C回退/自动主题/三游戏/入房）不变。
- 已重测/重拍：`polished-*` 截图（1440×900 日/夜、750×1688 日/夜）；无溢出、0 pageerror；`e1-*` 替换、`v1-e1-*` 保留旧版；盲测 B 图已换 polish 版（A 仍线上 C）。
- **主站仍未动**（sha `9316c1a3…` 未变）；`?clean=1`/`?legacy=1`/预览牌/旧 C 回退保留；`app.js`/`voice.js`/`sfx.js`/`server.py` 均未改；测试房等旧记录不影响。

## 5. 诚实评估 / 目前短板 / 待办
- **本轮改善**：日间桌面清晰 9×9（矢量兜底）+ 狐爪指节/圆白子（AI）；金饰略降但茶壶仍偏金；三卡齐；夜版从 CSS 暮色升级为 **AI 夜版（月光+提灯+萤火）**；手机 4:5 换精修大图（狐爪/白子更好、三卡齐、安全区全）；UI/接入未回退。
- **仍存**：桌面日间棋盘为矢量重建（非原生手绘 9×9；轻微柔化/石子位置微移）；**夜版桌面、手机日棋盘仍 ~10×10**；手机夜为暮色滤镜（无独立夜图/月亮）；金/暖色仍偏多；狐脸仍偏写实；AI 味/无分层；B1 未改（4 卡→3、B 手机 4:5 缺；仍咨询桌面最爱）；盲测未发卷/合规未核；**未部署主站**。
- **建议下一步**：① 若 top 只看整体：staging 预览 + polished 截图 + 盲测包；② 若 top 要求全端严格 9×9：再补 夜版 + 手机 两张叠线（或接受偏差）；③ 若要手机独立夜版：再 1 请求（≤4 张）生成 4:5 夜版；④ 若转 B1：需做 B1 4→3 卡 + B 手机（另计 ≤4–8 张）；⑤ 主站替换等 lead 把关（备份+sha+标题+只换首页覆盖）；⑥ 合规/AI 标识/条款核验；未过盲测/合规不部署；费用以百炼账单为准，等 top 前不再调用。
- **费用/张数**：本轮 12 张/3 请求；累计成功（我方）50 张/16 请求；`bl usage summary` 当时显示 Images 41（可能滞后/编辑类不计）；以账单为准；无 Arrearage；**已停止调用**。

## 6. 文件
```
hero/v03-ai/e1-polish/
  REPORT.md
  picks/ E1-polish-day-raw.{png,jpg}, E1-polish-day-9x9.{png,jpg}, E1-polish-night-desktop.jpg, E1-polish-mobile-day.jpg
  contact-sheet-day-r1.jpg, contact-sheet-night.jpg, contact-sheet-mobile.jpg
hero/v03-ai/gen-e1pol-r1/（4）, gen-e1pol-night/（4）, gen-e1pol-mobile/（4）  # 本地 raw，gitignored
hero/v03-ai/prompts/E1-POLISH-r1.txt, E1-POLISH-night.txt, E1-POLISH-mobile.txt
hero/v03-ai/integration/shots/ polished-{day,night}-{desktop,mobile}.png, e1-*, v1-e1-*, board-crop-e1*.jpg, day/night-compare-*.png
hero/v03-ai/integration/blind-test/ 更新 B 图（A=线上C）
hero/v03-ai/integration/REPORT.md §9（本轮更新）+ staging-src/（镜像更新）
web/blender-preview/hero-v2/（staging 源；远端已同步）
```
