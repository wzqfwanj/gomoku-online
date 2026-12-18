# G2 Batch 2 交付报告 — C 水彩手绘 3D · 续批（浣熊 + LLK 16 + 五子棋 + 大富翁）

> 任务：`blender-g2-c-batch2`（阿里云欠费解除后 13:37:44 重新开机；14:00 前完成 P0）
> 交付时间：2026-12-18 13:41–13:47（Asia/Shanghai）｜设备：dev2（32 vCPU / 62 GiB / RTX 5880 Ada 16Q）｜**Cycles CPU（threads 6–8；GPU 0%）**
> 本批完成 **A 浣熊 → B LLK 16 → C 五子棋 → D 大富翁（P0 + P1）**：**43 资产 / 53 下采样 / 41 个 Batch2 `.blend`**；**E Batch3 未开始**。
> 清单：[G2-BATCH2-manifest.json](out/final/c_watercolor/batch2/G2-BATCH2-manifest.json) ｜ [G2-BATCH2-manifest.sha256](out/final/c_watercolor/batch2/G2-BATCH2-manifest.sha256) ｜ 联系表：`out/final/c_watercolor/batch2/contact-sheet-{raccoon,llk,gomoku,monopoly}.png` ｜ 网格：`G2-BATCH2-grid.json` / `G2-BATCH2-gomoku-verify.json`

## 0. 结论（TL;DR）

- **全部交付：43 个资产** = A 浣熊 3（立绘日/夜 + 头像）+ B LLK 16（01–16）+ C 五子棋 8（网格盘日/夜、空白盘日/夜、黑白子日/夜）+ D1 大富翁 12（6 徽章、骰子表日/夜、黑/白棋子、小屋/旅馆）+ **D2 大富翁 P1 4（空盘底日/夜、地契纸卡日/夜）**；另 **53 张下采样**、**41 个 Batch2 `.blend`**（Batch1 12 个已补拉，共 53）、6 个脚本、4 张 contact sheet、grid/verify/manifest/sha256。
- 纯 CPU 渲染+后处理合计 **239.5 s（4.0 分钟）**（A 52.1 + B 53.4 + C ≈36.4 + D1 55.9 + P1 41.6）；含预览/小修与打包/同步，窗口 13:37–13:49 ≈12 分钟。任务期间 GPU 0%。
- QA：43 资产 sha256 全部登记（`manifest.sha256` 共 154 文件：43 原图 + 53 下采样 + 4 contact sheet + grid/verify + manifest + 53 个 g2 blend）；14→…尺寸/模式/透明校验通过；LLK 48px 可辨；骰子点数自动计数 [1..6] 行优先通过；五子棋网格逐像素校验 **偏差 ≤0.53px**，留白 66.56px/末线 957.44px；棋子四张同 bbox、居中偏差 0.0px。
- 文件名/group 路径与 lead `tests/build_blender_assets.py` 约定一致：`characters/char_raccoon_{day,night}.png`、`characters/avatar_raccoon.png`；`llk/llk_tile_01..16.png`；`gomoku/gomoku_board_{day,night}.png`、`gomoku_board_blank_{day,night}.png`、`gomoku_stone_{black,white}_{day,night}.png`；`monopoly/mono_icon_{go,jail,free,gotojail,chance,tax}.png`、`mono_dice_{day,night}.png`、`mono_token_{black,white}.png`、`mono_house.png`、`mono_hotel.png`。

## 1. 文件与路径

### 远端（dev2）
```
/root/game-art/out/final/c_watercolor/
├─ characters/char_raccoon_{day,night}.png   1024×896 RGBA 透明
├─ characters/avatar_raccoon.png             512×512 RGBA 奶油圆徽
├─ llk/llk_tile_01..16.png                   512×512 RGBA 透明（单套共用）
├─ gomoku/gomoku_board_{day,night}.png       1024×1024 RGBA 不透明（15×15 精确网格）
├─ gomoku/gomoku_board_blank_{day,night}.png 1024×1024 RGBA 不透明（空白盘，Canvas 备选）
├─ gomoku/gomoku_stone_{black,white}_{day,night}.png 256×256 RGBA 透明
├─ monopoly/mono_icon_{go,jail,free,gotojail,chance,tax}.png 512×512 RGBA 透明
├─ monopoly/mono_dice_{day,night}.png        768×512 RGBA 透明（3×2，行优先 1–6 点）
├─ monopoly/mono_token_{black,white}.png     512×512 RGBA 透明
├─ monopoly/mono_house.png / mono_hotel.png  256×256 RGBA 透明\n├─ monopoly/mono_board_bg_{day,night}.png    1024×1024 RGBA 不透明（P1，7×7 空盘底、无字）\n├─ monopoly/mono_property_card_{day,night}.png 512×512 RGBA 圆角纸卡（P1，无字、四角透明）
├─ sizes/{characters,llk,gomoku,monopoly}/   下采样（见 §2）
└─ batch2/  contact-sheet-*.png / G2-BATCH2-manifest.json|.sha256 / G2-BATCH2-grid.json / G2-BATCH2-gomoku-verify.json / 本报告
/root/game-art/out/blend/g2_*.blend           Batch2 41 个（raccoon 3、llk 16、gomoku 6、mono P0 12、mono P1 4）+ Batch1 12 个（已补拉，共 53）
/root/game-art/blender/style_c_g2_{raccoon,llk_a,llk_b,gomoku,mono_d1,mono_p1}.py + g2_gomoku_post.py
```
### 本机（已同步）
- 源资产：`游戏平台\assets-src\blender\out\final\c_watercolor\{characters,llk,gomoku,monopoly,sizes,batch2}\`；`out\blend\g2_*.blend`（53 个）；`blender\style_c_g2_*.py`；`G2-BATCH2-REPORT.md`。
- 预览镜像：`游戏平台\docs\design\blender-samples\g2-batch2\`（同款原图+下采样+batch2 联系表/manifest/grid/verify/报告）。
- Batch1 补拉：10 个缺失 `.blend` 已从远端拉回并校验 **12/12 sha256 与远端 manifest 一致**；本机 Batch1 manifest 已更新为远端 55 文件完整版，报告同步更新。

## 2. 逐批清单与 QA

### A) 浣熊掌柜阿财 `char_raccoon` + `avatar_raccoon`
- 文件：`characters/char_raccoon_{day,night}.png`（1024×896 RGBA 透明，日/夜）；`characters/avatar_raccoon.png`（512×512 奶油圆徽+蜂蜜珠点环，共用）。
- 画面：灰棕/奶油脸浣熊+深色眼罩纹+圆耳/腮红/圆眼；莓红方孔金币帽（蜂蜜帽箍/帽檐）+苔绿金边马甲；左手账本（波浪账目+金币涂鸦）、右手星纹大金币；**右侧蜂蜜棕小熊抱金币**；草坡+红伞蘑菇/白花/金币堆/蝴蝶；夜=冷月+星+萤火+金币/账本暖光。
- 留边（alpha>16）：日 L10.4/R10.4/T9.7/B9.8%；夜 L10.1/R10.4/T9.6/B9.9%；主体高 80.8/80.7%；四角 alpha=0；头像圆徽留边 4.3–4.7%。
- 耗时：日 18.5s（render 18.5 含 post? 总 18.5）、夜 26.4s、头像 7.2s → **52.1s**；92px 下帽/眼罩/账本/小熊/金币可辨。
- 自评：强=辨识度与三件套完整、日夜同机位；弱=内耳偏金、蘑菇被账本半遮、夜为明亮月色。
- 脚本：`style_c_g2_raccoon.py`；blend：`g2_char_raccoon_{day,night}.blend`、`g2_avatar_raccoon.blend`。

### B) LLK 16 图案（单套共用 · 暖光中性 · 512×512 RGBA 透明）
01 苹果、02 橘子、03 柠檬、04 葡萄、05 西瓜（三角切片）、06 草莓、07 樱桃（3 颗）、08 猕猴桃（切面）、09 桃子、10 菠萝、11 椰子、12 香蕉、13 栗子、14 蘑菇、15 小鱼、16 蝴蝶。
- 文件：`llk/llk_tile_01..16.png`（512×512 RGBA 透明）；`sizes/llk/llk_tile_NN_160.png`（160×160；另有 256 检查版 `_256.png` 仍保留于 sizes，可供检视）；`out/blend/g2_llk_tile_01..16.blend`（16）。
- 统一：同一相机轨道+左上暖主光/右侧补光/暖轮廓；`C.wc_mat`+`C.postprocess('fox','day')` 水彩纸纹；每张单一主体居中，留边 10.7–12.3%（span 0.676–0.783），色彩稍饱满（mean sat 0.52–0.73），透明四角 alpha=0；**48px 柔彩表全部可辨**（见 `contact-sheet-llk.png` 每格含 48/96px 小图）。
- 耗时：01–08 = 3.3/3.5/2.9/3.8/2.9/3.2/3.3/3.8s → 26.7s；09–16 = 3.4/3.8/3.3/2.5/3.5/4.1/2.6/3.5s → 26.7s；合计 **53.4s**。
- 自评：强=色彩饱满/造型差异大/水彩统一；弱=苹果/橘/柠檬高光块偏大偏白、西瓜偏横扁、桃略似圆苹果、栗偏水滴形、蘑菇伞裙略双层（48px 仍可辨）。
- 脚本：`style_c_g2_llk_a.py`（01–08，`--only`）、`style_c_g2_llk_b.py`（09–16）；selfcheck 均 ok=true。

### C) 五子棋（硬对齐）
- `gomoku/gomoku_board_{day,night}.png`：**1024×1024 RGBA 不透明**（alpha=255 满幅）；正交俯视 **15×15 网格**、无棋子/无文字/无星子；日=奶油纸+暖棕线+蜂蜜木外框+四角叶/浆果；夜=深靛蓝+金线+金星位+金/莓点装饰。
- `gomoku/gomoku_board_blank_{day,night}.png`：同款空白盘（无网格；供 Canvas 按 `grid.json` 画格备选）。
- 网格数据（`G2-BATCH2-grid.json`）：**留白 66.56px（6.5%）**、步距 **63.634286px**、末线 **957.44px**、线宽 **2.6px**、星位 0 基 (4,4)/(4,12)/(12,4)/(12,12)/(7,7)（像素 321.10/893.81/…、中心 512）。覆盖层在 venv 用 4× 超采样绘制（手绘 wobble ≤±0.46px、墨色略透纸纹），未用 Blender 线几何以保证像素对齐。
- 逐像素校验（`G2-BATCH2-gomoku-verify.json`）：线中心 vs 理想位置 **day 最大偏差 0.53px / mean 0.38px；night 0.50px / mean 0.38px**；15 竖 + 15 横全部 ≤0.53px。
- `gomoku/gomoku_stone_{black,white}_{day,night}.png`：**256×256 RGBA 透明**；圆形直径约 86%（R=0.43）+ 软接触影；**alpha>16 bbox 四张完全一致：89.45% × 90.23%，中心偏差 0.0px，四角 alpha=0**；黑=苔绿/墨玉（夜=靛青墨玉+金细边）、白=奶油/月光珍珠（日暖金边、夜冷金细边+淡紫月影）；柔光左上、接触影居中；`sizes/gomoku/gomoku_stone_*_{128,64}.png`。
- 耗时：板 day 14.8+post 3.43s、night 9.85+2.99s；子 day black 1.15+0.09 / white 1.17+0.13，night black 1.14+0.11 / white 1.41+0.11；合计 **≈36.4s**（另有石头第一次尺寸/过曝修正重渲 ~5s）。
- 下采样：board/blank ×{512,256}、stone ×{128,64}（16 张）。
- 自评：强=网格像素级对齐、盘面水彩质感与装饰完整、黑白子对比清晰/夜版金边精致；弱=日盘纸面洗色斑块略明显（不影响读格）、白子夜版偏亮（已修一版，现带珠光/月影）；空白盘可直接给 Canvas 用。
- 脚本：`style_c_g2_gomoku.py`（Blender：板+子渲染/blend）、`g2_gomoku_post.py`（venv：后处理+网格 overlay+校验+下采样）；blend：`g2_gomoku_board_{day,night}.blend`、`g2_gomoku_stone_{black,white}_{day,night}.blend`。

### D1) 大富翁 P0（全部共用/日/夜按表）
- `mono_icon_{go,jail,free,gotojail,chance,tax}.png`：**512×512 RGBA 透明**、共用、圆润水彩小徽章（圆角方底托）：go=绿丘+浆果红旗；jail=蓝色木栏牢门（不吓人）；free=奶油茶摊/草坡；gotojail=红警灯+金底座；chance=紫水晶球+蜂蜜云；tax=金/蜂蜜钱袋+金币；无文字；留边 侧 11.9–12.3%/上下 6.8–13.7%；**24–40px 可辨**。
- `mono_dice_{day,night}.png`：**768×512 RGBA 透明**（3×2，每格 256，**行优先 1,2,3 / 4,5,6**）；圆角手绘骰：日=奶油蜂蜜木/陶骰+浆果红点，夜=靛蓝紫骰+月光金点；无数字；点数自动计数 day/night 均 [1,2,3,4,5,6]；留边 4.3–6.4%。
- `mono_token_{black,white}.png`：**512×512 RGBA 透明**、共用；黑=深苔绿圆棋+奶油兔脸徽（明度低）、白=奶油/玫瑰兔脸圆徽（明亮），明度差 0.368，**16–18px 可辨**；圆徽留边 7.4–9.2%。
- `mono_house.png` / `mono_hotel.png`：**256×256 RGBA 透明**；红顶暖窗小木屋/小旅馆+草坡；留边 7.4–12.1%；**32–64px 可辨**。
- 下采样：`sizes/monopoly/`：icons 128 与 160（package 补 160 供 lead 压 160 WebP）、dice 384×256、tokens 160、house/hotel 64。
- 耗时（含 post+blend+下采样）：icons 4.2/4.1/4.9/4.6/4.5/4.5；dice 5.8/6.1；tokens 3.5/3.5；house 5.2/hotel 5.0 → **55.9s**（另 2 轮 16spp 预览约 70s）。
- 自评：强=六徽章语义清楚、骰子点数/方向无误、房/旅馆可爱、token 远看对比明显；弱=mono_token 黑白均为兔脸徽（黑为深绿底），若希望黑=小狐狸可后续另做；`house` 在 32px 下细节略密。
- 脚本：`style_c_g2_mono_d1.py`；blend：`g2_mono_*.blend` 12 个；selfcheck ok=true。

## 3. 耗时与机时
- 渲染+后处理：A 52.1 + B 53.4 + C ≈36.4 + D1 55.9 + P1 41.6 = **239.5s（4.0min）**；预览/小修/打包/同步约 7–8 分钟；13:37:44 开机 → 13:49 交付全部（≈12 分钟机时，按 28.98/h ≈ ¥5.8）。
- Batch1 补拉 blend：12 个（~70MB）已在本机；校验 12/12。

## 4. 限制与未做
- **D2 P1 已完成**（`mono_board_bg_{day,night}.png`、`mono_property_card_{day,night}.png`，见 §7）；`mono_group_badge`/机会卡/中心徽章（P2）未做。
- **E Batch3 未开始**：4 页背景、其余头像（deer/squirrel/bird/fox/bear）、UI 装饰/favicon、hero 微调。
- 未改 `web/`、线上素材或游戏代码；WebP 压缩/集成/回归/部署由 lead 完成。
- LLK 仅出共用单套（暖光中性），未出夜版（按 lead 指示）。
- 已知小偏差见各批「弱项」；无阻断项。

## 5. 复现命令（远端）
```bash
cd /root/game-art
# A
/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_raccoon.py -- --mode final --which day,night,avatar --res 1024 --samples 72
# B (01-08 / 09-16)
/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_llk_a.py -- --only 01-08 --res 512 --samples 60
/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_llk_b.py -- --only 09-16 --res 512 --samples 60
# C
/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_gomoku.py -- --what board,stones --times day,night
/home/ai_infra/venv/bin/python blender/g2_gomoku_post.py
# D1
/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_mono_d1.py -- --assets all --samples 60
# D2 (P1, g2-owl)
/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_mono_p1.py -- --mode final --res 1024 --samples 64
```
本机打包：`python g2_batch2_package.py`（校验/下采样/联系表/manifest+sha256）；规格：`docs/G2-BATCH2-BRIEF.md`；离线脚本：`docs/g2-batch2/`。

## 6. 验收建议（lead）
1. `contact-sheet-raccoon.png` / `contact-sheet-llk.png` / `contact-sheet-gomoku.png` / `contact-sheet-monopoly.png` 先看总览。
2. 压 WebP 后核对预算：raccoon 384×336 ≤55KB、LLK 160 ≤14KB、board ≤140KB、stone 128 ≤12KB、mono_icon/token 160 ≤14KB、dice 384×256 ≤35KB、house/hotel 64 ≤6KB、P1 board bg ≤100KB、card ≤40KB。
3. 五子棋：若用带网格版，Canvas 按 `G2-BATCH2-grid.json` 的 `margin_px=66.56`、`spacing_px=63.634286` 落子（line i center = 66.56 + i*63.634286）；若用 blank 版，用同一公式画线；两版坐标一致。落子半径/位置请按 Canvas 现有逻辑对齐。
4. 骰子表 `mono_dice_{day,night}.png` 为 3×2 行优先 1–6（每格 256；CSS `background-position` 对应 data-face 1..6）。
5. LLK `llk.js` data-kind 1–16 与 `llk/llk_tile_01..16.png` 一一对应（01 苹果 … 16 蝴蝶）。

*生成：2026-12-18 13:49（最终版，含 P1）。*

## 7. D2）大富翁 P1（空盘底 + 地契纸卡）— 已完成

- 文件（monopoly/）：
  - mono_board_bg_{day,night}.png：**1024×1024 RGBA 不透明满幅**（alpha=255）；7×7 大富翁空盘底（低对比淡格线、中心干净）、纸/木水彩盘面+手绘双线金/棕边框+边角装饰（浆果/叶/金币/小蘑菇/星/月牙）；日=奶油纸+蜂蜜木框，夜=深靛蓝+金边+暖光点/星月；**无文字、无骰子/棋子**，不抢 DOM 格子。留白按满幅；sizes/monopoly/mono_board_bg_{day,night}_768.png（768）。
  - mono_property_card_{day,night}.png：**512×512 RGBA 圆角纸卡**（四角透明；alpha>16 留边 4.5/4.5/4.5/4.3%）；无文字/无数字、中间留白供 DOM；日=奶油纸+暖棕双线+角饰（浆果/蜂蜜金币/小蘑菇），夜=靛蓝+金线+月牙/星光/果点。sizes/monopoly/mono_property_card_{day,night}_256.png。
- .blend：g2_mono_board_bg_{day,night}.blend、g2_mono_property_card_{day,night}.blend（4 个；均为 1024 或 512 场景，已 pack）；脚本 style_c_g2_mono_p1.py（固定 seed 20261218、Cycles CPU threads=8、日/夜同机位同几何）。
- 耗时（含后处理+下采样+blend）：board_bg day 17.65s（render 11.13 + post 6.52）、night 16.69s（11.10 + 5.59）；property_card day 3.78s（2.47+1.31）、night 3.48s（2.31+1.17）→ **41.6s**。
- 自评：强=盘底干净/低对比、纸木水彩质感与 Batch1/icon_monopoly 统一、四角装饰可爱但不抢；夜版金线/星月氛围足；纸卡圆角+双线+角饰可直接作为 DOM 卡背景。弱=board_bg 日版淡淡格线与纸面色差很小（适合叠 DOM 格）；卡面完全留白需 DOM 提供内容（按设计）。
- 下采样 4 张（board 768 ×2、card 256 ×2）；P1 已并入 G2-BATCH2-manifest.json/.sha256 与 contact-sheet-monopoly.png。

*P1 记录时间：2026-12-18 13:49 +08:00。*