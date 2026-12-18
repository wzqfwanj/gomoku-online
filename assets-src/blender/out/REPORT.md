# REPORT — 游戏平台 Blender 风格样例（dev2-blender-samples-1）

> 生成时间：2026-12-18 08:12（Asia/Shanghai）｜设备：dev2 无影灵构（32 vCPU / 62 GiB / RTX 5880 Ada 16Q 16GB vGPU）｜Blender 4.5.17 LTS + Cycles CPU
> 任务：游戏平台全部素材改用 Blender 建模，先出 3 套风格样例（每套：小狐狸阿栗 + 蘑菇林小场景 + 五子棋图标，日/夜两版，1024/512/256 透明底 PNG）。
> 约束：**未改任何游戏代码/样式**（集成与主题按钮移除由「游戏平台/开发」负责）；未下载外部素材；所有模型、材质、灯光、纹理均由脚本程序化生成。

## 0. 结论（TL;DR）

- **3 套风格 × 3 资产 × 日/夜 = 18 张 1024×1024 透明底 PNG**（另出 512/256，共 54 张）已完成；每张附 `.blend`（18 个）、可复现脚本（3 个）、对比图/总览/gallery/manifest。
- **推荐：C（水彩手绘 3D）为主风格，B（纸艺低多边形）为图标/小尺寸备选，A（黏土毛毡）适合吉祥物/周边。** 详见 §4 与 `preview/index.html`。
- 渲染全部用 **Cycles CPU**（给 ai_infra W1 的 GPU 任务让路）；18 张纯渲染合计 **518.7 s（约 8.6 分钟）**：A 284.2s、B 145.9s、C 88.6s（三路并行执行，实际墙钟约 8 分钟）。

## 1. 环境与渲染基准（实测）

| 项 | 实测 |
|---|---|
| Blender | **4.5.17 LTS**（`/opt/blender-4.5.17/blender`，本批使用）；另有 5.3.0（`/usr/local/bin/blender` 默认）。**无需重装**（4.5.17 LTS 已预装） |
| 渲染引擎 | Cycles CPU（OIDN 降噪、`film_transparent=True`、1024×1024 RGBA）；A 72 spp / B 80 spp / C 80–96 spp + 水彩后处理；线程 8–10 |
| GPU | RTX 5880 Ada 16Q（16 GiB vGPU，driver 570.172.18，CUDA 12.8，compute 8.9，110 SM） |
| Cycles 设备 | `OPTIX` / `CUDA`: RTX5880-Ada-16Q 可用；`CPU`: AMD EPYC 9T24 32 vCPU。基准（1024/48spp 默认场景）CPU 2.34s、OptiX 3.09s；EEVEE headless 可用。**本批未用 GPU** |
| 系统 | Ubuntu 24.04.4，kernel 6.8.0-90-generic；`/` 99G、`/home` 40G 数据盘（余量充足） |
| 分析工具 | Nsight Compute 2025.2.1 已装但 vGPU 无 Performance Counters 权限；torch.profiler CUPTI 初始化失败 → 与 Blender 无关；详见 `docs/ssh-probe-log.md` |
| 其它环境 | ai_infra venv（torch 2.11.0+cu128 / triton 3.6.0 / numpy 2.5.5 / Pillow 13.0.0）用于后处理与缩放；未改系统 Python；未 `apt upgrade` |

## 2. 交付物与路径

### 2.1 远端（dev2）
- 脚本：`/root/game-art/blender/style_a_clay.py`、`style_b_paper.py`、`style_c_watercolor.py`；后处理/打包：`/root/game-art/package.py`；共享规范：`/root/game-art/BRIEF.md`
- 1024 原图：`/root/game-art/out/raw/{a_clay,b_paper,c_watercolor}/{style}_{subject}_{time}.png`
- 三尺寸 PNG：`/root/game-art/out/png/{style}/{style}_{subject}_{time}_{1024|512|256}.png`
- `.blend`：`/root/game-art/out/blend/{style}_{subject}_{time}.blend`（18 个，约 103 MB）
- 对比图：`/root/game-art/out/sheets/`（`overview_day_night.png`、`{style}_sheet.png` ×3、`compare_{subject}.png` ×3）
- 预览页：`/root/game-art/out/preview/index.html`；清单：`/root/game-art/out/manifest.json`；报告：`/root/game-art/out/REPORT.md`
- 工作记录：`/root/game-art/work/{a_clay,b_paper,c_watercolor}/`（timings、qa、notes、预览迭代；非交付）

### 2.2 本机（同步后）
- 源资产：`C:\Users\26876\Desktop\游戏平台\assets-src\blender\`（脚本、`.blend`、`png/`、`sheets/`、`manifest.json`、`REPORT.md`、`README.md`、`BRIEF.md`、`package.py`）
- 预览：`C:\Users\26876\Desktop\游戏平台\docs\design\blender-samples\`（`index.html`、`png/`、`sheets/`、`REPORT.md`）
- 同步脚本（dev2 工作区）：`scripts/sync_blender_samples.ps1`

## 3. 命名与规格

- 命名：`{style}_{subject}_{time}_{size}.png`；style=`a_clay|b_paper|c_watercolor`；subject=`fox|mushroom_forest|gomoku_icon`；time=`day|night`；size=`1024|512|256`。
- 画幅：1024×1024 原始，1:1；正交相机（`ORTHO`），日/夜**同机位同姿态**，仅灯光/色板/夜间点缀不同；透明底（外部 alpha=0，无矩形背景/无文字水印）；主体占画幅约 76–85%，留边约 7.3–11.9%。
- 色板：严格落「C 柔化版 v2」品牌色系（奶油纸 `#FDF6E4/#FFFBF0`、墨棕 `#3A2A20`、浆果 `#B93B52`、森林 `#2F6B4F`、蜂蜜 `#E2A93B`、草甸 `#BBD79E/#8FBE84/#5F9C6E`、菇红 `#C9483F`、橘陶 `#D97D3C/#C96F36`；夜：靛蓝 `#1B1736/#2A2445/#332C55`、月光金 `#F6C77A/#F3C56B`、浆果粉 `#F194A6`、薄荷 `#8FD3B0`、菇粉 `#E2707C`）。
- 资产：`fox` = 小狐狸阿栗捧书 + 蘑菇/白花/草坡；`mushroom_forest` = 蘑菇林小岛（3–5 红伞奶油点蘑菇 + 树/小屋/蕨/白花/石子）；`gomoku_icon` = 1:1 圆角棋盘牌，9×9 网格 + 横排 5 连子（末手浆果红点），日夜配色区分。

## 4. 三套风格对比与推荐

| 维度 | A 手作黏土/毛毡 | B 低多边形绘本/纸艺 | C 水彩手绘 3D |
|---|---|---|---|
| 核心语言 | 圆润黏土 + 毛毡绒感、SSS/哑光、珠眼/缝线/指纹、柔光棚拍 | 低面数折面 + 纸艺层叠 + 干净色块 + 纸纹/奶油纸边 | 圆润造型 + 水彩洗色/颜料沉积 + 纸颗粒 + 手绘 wobble |
| 日/夜区分 | 中（冷调+萤火，但整体仍偏粉柔） | 强（奶油暖调 ↔ 深靛蓝纸+金线+暖萤火/暖窗） | 强（暖阳奶油 ↔ 靛蓝月光+萤火+月牙+书/蘑菇暖光） |
| 小尺寸（256px） | 网格/棋子可读，但柔光纹理易糊；图标偏粉 | **最清晰**（色块/金线/5 连子对比强） | 可读（水彩肌理略重，但 9×9+5 子清楚） |
| 品牌贴合 | 中（偏糖果粉，需刻意压色） | 高（色块与 UI 纸卡、插画方向高度协调） | **最高**（最接近原 C 柔化版手绘水彩调性） |
| 手作/去 AI 味 | 强（黏土/缝线/指纹） | 强（折纸/纸边/胶带/错位） | 强（水彩沉积/纸纹/手绘 wobble） |
| 纯渲染耗时/6 张 | 284.2s（均 47.4s/张，含并发争用） | 145.9s（均 24.3s/张） | 88.6s（均 14.8s/张，含后处理） |
| 最适合 | 吉祥物/周边/活动限定 | 全站 UI 素材库、图标与小尺寸、批量扩展 | 首页 hero、剧情/场景插画、全站主风格 |

**推荐：C（水彩手绘 3D 渲染）作为全站主风格；B（纸艺低多边形）作为图标/小尺寸的稳妥备选；A（黏土毛毡）适合吉祥物/周边/活动限定。**

1. **C 最贴原「C 水彩森系 · 柔化版 v2」**：水彩晕染、纸纹、手绘 wobble 与奶油纸/苔绿/干玫瑰/蜂蜜色板一致，fox/forest/gomoku 都读得出「手绘水彩」而非 3D 塑料感；渲染最快；夜景（冷月光+萤火+月牙+书/蘑菇暖光）与日景一眼可辨；gomoku 日/夜 9×9 + 5 连子在 256px 下可读。
2. **B 完成度与一致性最高**：低多边形折面 + 纸艺层叠 + 干净色块，day/night 对比最强；gomoku 图标在 256px 下最清晰，UI 小尺寸最稳；6 张共 145.9s。若更看重「一套可复用的 UI 素材库」而非「手绘原作感」，可直接全站选 B；也可「图标/小尺寸用 B、hero/场景用 C」混搭。
3. **A 手作黏土玩具很可爱、有辨识度**，但整体偏粉、对比偏低，夜景与白天区分度不如 B/C，色板偏离品牌橘陶/森林绿较多；更适合吉祥物、周边与活动图，不建议作为全站统一素材。

**落地建议**：先用 C 版替换首页 hero（fox）与五子棋页（gomoku icon）做小范围 A/B 验证；若 256px 小图标纹理影响可读性，仅图标改用 B 版。其余角色（owl/bunny/raccoon/bird/squirrel/deer）沿用同一 1024 正交 + 透明底 + 日/夜脚本扩展。

*注：以上基于 1024 预览与 256px 缩略图检查；最终集成效果以游戏平台实际页面为准。*

## 5. 各风格实现要点与自评

### A · 手作黏土/毛毡（`a_clay`）
- 实现：球/胶囊/曲线体 + Subdivision + 轻微 Displace/Bump 做手捏不完美；Principled 哑光 + 暖色 SSS + Sheen 绒感；珠眼/缝线/小补丁/底座泥土颗粒；黏土蘑菇/树/书/棋盘；暖主光+补光+轮廓光；夜=冷蓝主光+暖萤火+月牙（gomoku 萤火移至边缘避免遮挡棋子）。固定 seed；AgX Medium High Contrast。
- 自评：fox 的橘陶黏土质感/表情/缝线补丁/毛毡尾与手作线索最好；三张统一度高；`gomoku` 9×9 + 5 连子（3 深 2 浅 + 末手浆果点）日夜可读。弱项：夜版仍偏「暖夜童话」，冷月感不及 gomoku 强；白子与奶油盘面对比略低；fox 书本莓红封皮露出较少。

### B · 低多边形绘本/纸艺（`b_paper`）
- 实现：低面数 flat shading（ico/棱柱/锥/自定义折面）；纸材质微纹 + 奶油纸边；三层错位纸板底座；纸折狐狸（双耳折面、纸书含插画层）、纸艺蘑菇（含蘑菇小屋/暖窗）、剪纸树/蕨/白花/石子；gomoku 圆角纸牌 + 9×9 + 多子棋局（中间 5 连深子 + 末手浆果点）+ 和纸胶带/压叶枝；夜=深靛蓝纸+金线+萤火/暖窗。固定 seed；5 轮 preview→final 迭代。
- 自评：完成度/一致性最高，day/night 对比最强，256px 图标最清晰；小弱点：gomoku 日纸面偏亮、留白略多；fox_day 奶油/白花高光略截断（约 6% 像素），不影响观感。

### C · 水彩手绘 3D（`c_watercolor`）
- 实现：圆润造型+低对比柔光；材质噪波混合深浅水彩、边缘颜料沉积、纸纹 bump；手绘 wobble 网格/草叶/花茎；渲染后经 venv Python（Pillow/numpy）做水彩后处理（纸颗粒、轻微洗色/边晕，alpha 外保持透明）；夜=靛蓝洗色+月光+萤火+月牙+书/蘑菇暖光（已收敛发光避免过曝）。gomoku 重做为近正面正交（仰角 66°/方位 8°）、9×9 连续手绘格线、横排 5 子（墨/奶/墨/奶/墨，末手浆果红点），日=奶油纸+蜂蜜暖木+暖棕线，夜=深靛蓝 `#1E2B5E/#27356E` + 金线 `#E8C482/#DFB774`。
- 自评：最贴原 C 柔化风；fox/forest/gomoku 全部成立，gomoku 256px 可读；渲染耗时最低。小弱点：水彩肌理较重，极小尺寸不如 B 干净；gomoku 夜黑曜石靠蓝描边/高光辨识（136px 略吃眼）；fox 草坡底座偏简。

## 6. 逐图耗时与 QA 数据

> alpha/留边由 `package.py` 对最终 1024 PNG 实测；留边=主体 bbox 距画幅边缘百分比；耗时来自各风格 `work/<style>/timings.json`（CPU 渲染 wall time；C 含后处理，明细见 `work/c_watercolor/timings_detail.json`；A 的 fox 两版与 gomoku 夜为低负载重渲，gomoku 日含三路并发争用，故耗时有波动）。

### A · a_clay（合计 284.2s）

| 资产 | 时段 | 1024 渲染耗时 | 主体留边（左/右/上/下 %） | 透明区占比 | 不透明占比 | 1024 文件大小 |
|---|---|---|---|---|---|---|
| 小狐狸阿栗 | 日间 | 28.0 s | 8.9/8.9/8.4/8.4 | 60% | 40% | 670 KB |
| 小狐狸阿栗 | 夜间 | 40.0 s | 8.0/8.9/8.4/8.4 | 54% | 41% | 803 KB |
| 蘑菇林小场景 | 日间 | 50.0 s | 8.5/8.5/11.9/11.9 | 62% | 37% | 665 KB |
| 蘑菇林小场景 | 夜间 | 55.6 s | 8.5/8.5/11.9/11.9 | 60% | 38% | 732 KB |
| 五子棋图标 | 日间 | 81.3 s | 9.5/9.5/8.4/8.4 | 41% | 59% | 846 KB |
| 五子棋图标 | 夜间 | 29.3 s | 9.5/9.5/8.4/8.4 | 41% | 59% | 912 KB |

### B · b_paper（合计 145.9s）

| 资产 | 时段 | 1024 渲染耗时 | 主体留边（左/右/上/下 %） | 透明区占比 | 不透明占比 | 1024 文件大小 |
|---|---|---|---|---|---|---|
| 小狐狸阿栗 | 日间 | 17.1 s | 8.8/8.8/8.0/7.9 | 62% | 37% | 617 KB |
| 小狐狸阿栗 | 夜间 | 20.8 s | 8.8/8.8/8.0/7.9 | 61% | 37% | 646 KB |
| 蘑菇林小场景 | 日间 | 20.4 s | 7.9/7.9/8.9/8.8 | 59% | 41% | 674 KB |
| 蘑菇林小场景 | 夜间 | 30.2 s | 7.9/7.9/8.9/8.8 | 58% | 40% | 698 KB |
| 五子棋图标 | 日间 | 28.4 s | 9.4/9.4/7.9/7.8 | 40% | 60% | 782 KB |
| 五子棋图标 | 夜间 | 29.0 s | 9.4/9.4/7.9/7.8 | 40% | 60% | 800 KB |

### C · c_watercolor（合计 88.6s）

| 资产 | 时段 | 1024 渲染+后处理耗时 | 主体留边（左/右/上/下 %） | 透明区占比 | 不透明占比 | 1024 文件大小 |
|---|---|---|---|---|---|---|
| 小狐狸阿栗 | 日间 | 11.4 s | 8.2/8.1/9.6/10.4 | 68% | 31% | 700 KB |
| 小狐狸阿栗 | 夜间 | 14.4 s | 8.2/8.2/9.8/9.8 | 67% | 30% | 680 KB |
| 蘑菇林小场景 | 日间 | 12.7 s | 8.7/8.7/8.5/8.9 | 63% | 35% | 828 KB |
| 蘑菇林小场景 | 夜间 | 16.8 s | 8.6/8.8/8.9/7.3 | 61% | 35% | 799 KB |
| 五子棋图标 | 日间 | 17.8 s | 8.3/7.8/10.6/10.6 | 35% | 64% | 1170 KB |
| 五子棋图标 | 夜间 | 15.5 s | 8.3/7.9/10.6/10.6 | 35% | 64% | 1018 KB |

**总计：18 张 / 518.7 s（约 8.6 分钟纯渲染）**；三路并行时墙钟约 8 分钟（07:59–08:05 写入最终原图）。全部 18 张 1024 RGBA、四角 alpha=0、主体留边 7.3–11.9%；原始校验数据见 `manifest.json` 与各 `work/*/qa*.json`、`verify_final.json`。

## 7. 复现方式

```bash
ssh dev2
# 单个风格全部 6 张（默认输出到 out/raw、out/blend、work/<style>/timings.json）
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_a_clay.py --
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_b_paper.py --
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_watercolor.py --
# 只重跑某组（示例）
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_b_paper.py -- --subjects fox --times day,night
# 打包：缩放到 512/256、校验 alpha、生成对比图/gallery/manifest
cd /root/game-art && /home/ai_infra/venv/bin/python package.py
# 同步回本机游戏平台工作区（在 dev2 工作区运行）
./scripts/sync_blender_samples.ps1
```
- 脚本固定随机种子、无外部下载/贴图；`.blend` 保存前打包（每张 1024 约 3–15 MB；18 个共约 103 MB）。
- 预览/迭代参数：A `--preview`（448px/24spp）；B/C 可用 `--samples/--threads/--outdir/--blenddir/--timings`、`--preview/--no-post/--reframe` 等（见各脚本头部说明）。
- 后处理依赖：Pillow 13 + numpy 2.5.5（`/home/ai_infra/venv`），仅 `package.py` 与 C 的水彩后处理使用；Blender 端只依赖 bpy。
- 完整产物目录树见 `/root/game-art/README.md`（已同步到 `assets-src/blender/README.md`）。

## 8. 批量产出估价（替换全站素材）

**当前样例实测**：18 张 1024 渲染 = 518.7s（8.6 分钟）纯 CPU；加上预览迭代、验证、打包、文档，约 35 分钟机时（07:38 开机 → 08:12 完成，含环境探查与 ai_infra 验证）。

**全站替换预算（估算，按现有资产规模）**：
- 范围：7 个角色（狐/猫头鹰/兔/浣熊/鸟/松鼠/鹿）+ 3 个游戏图标 + 首页 hero + 2–3 个场景/装饰，约 **24–30 张 1024（日/夜）**。
- 纯渲染：C ≈ 14.8s/张 → **6–8 分钟**；B ≈ 24.3s/张 → **10–12 分钟**；A ≈ 47.4s/张 → **19–24 分钟**。含 1–2 轮返工/微调 ×1.5 → C/B 约 **10–18 分钟**，A 约 **30–36 分钟**。
- 建模/迭代：新资产需要写/改场景脚本并审图，按每资产 20–40 分钟（agent+人工审阅）计，10–12 个新资产 ≈ **4–8 小时**，建议按 **2–4 个工作日** 分批交付（先 hero+图标验证，再角色）。
- 机时成本：按量约 ¥2.1–2.4/h（以控制台为准）。全程 2–4 天、每天开机 2–3h → **约 ¥11–24**；若集中一次性做完（5–10h 连续）→ 约 ¥11–24；渲染本身只占很小一部分，主要成本是迭代机时。远低于 ai_infra 方案中 ≤¥200 的预算上限。
- 降本建议：日/夜同一场景只改灯光与少量点缀（本管线已如此），一次建模出两版；先做小尺寸验证（256px）再出 1024；用 CPU 渲染不占 GPU；做完即 `stop`（断连不计关机）。

## 9. 限制与未做事项

- **未改游戏代码/样式/主题按钮**：`游戏平台` 的 `web/`、`server.py`、`tests/` 等未改动；仅新增 `assets-src/blender/` 与 `docs/design/blender-samples/`（未提交 git；工作区已有他人未提交改动）。
- **只交付 3 个资产 × 3 风格**：其余角色（owl/bunny/raccoon/bird/squirrel/deer）未建模；可按同一脚本模式扩展。动画/GLB 导出未做（当前是透明 PNG + .blend 源）。
- 未做真实页面替换后的 A/B 效果验证（需「游戏平台/开发」集成后看实际 UI）。
- 性能分析工具限制（与 Blender 无关）：vGPU 无 GPU Performance Counters（ncu 不可用）、CUPTI 不可用（torch.profiler 无 CUDA 事件）→ 影响 ai_infra W1 归因方案（已记录在 `docs/ssh-probe-log.md`）。
- 渲染为 CPU（非 GPU）；同场景若改 GPU/OptiX 渲染结果可能有细微差异（未用于本批）。A 部分耗时受三路并发影响，单独运行会更快。
- `.blend` 合计约 103 MB；若 `游戏平台` 后续 `git commit`，建议只提交 PNG/脚本/清单，`.blend` 走 Git LFS 或单独归档。

## 10. 变更记录

| 时间（+08:00） | 事项 |
|---|---|
| 2026-12-18 07:38–07:50 | 再次开机；探查 Blender 4.5.17 LTS/5.3.0、Cycles CPU/OptiX/EEVEE 基准；确认 ai_infra venv 持久化与 torch/Triton 可用 |
| 07:42–08:05 | 三路并行构建与迭代：A 黏土毛毡、B 纸艺低多边形、C 水彩手绘；各 3 资产 × 日/夜 × 1024 + .blend + timings |
| 08:02–08:16 | 打包：512/256 下采样、alpha/留边校验、对比图/总览、gallery、manifest、REPORT；同步回本机游戏平台工作区 |

> 备注：游戏平台侧另在 /root/game-art/PLATFORM-MANIFEST.md 放了 G0–G4 全量资产清单与 Web 集成规格（hero/角色/图标/背景、WebP 尺寸上限、CSP 要求等）；本批即 G0 风格样例，G2 全量生产按该清单的 out/final/{style}/... 目录交付。