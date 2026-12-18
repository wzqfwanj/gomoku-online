# dev2 Blender 素材管线（游戏平台样例）

本目录（远端 `/root/game-art/`）是 3 套风格 × 3 资产 × 日/夜 Blender 样例的源文件与产物说明。
完整结论、推荐、逐图耗时与批量估价见 [out/REPORT.md](out/REPORT.md)；可视化预览见 [out/preview/index.html](out/preview/index.html)（本机 `游戏平台/docs/design/blender-samples/index.html`）。

## 快速事实

- 环境：Blender **4.5.17 LTS**（`/opt/blender-4.5.17/blender`；默认 `blender` 指向 5.3.0，也预装）；Cycles **CPU**（OIDN，1024×1024 RGBA 透明底）；本批 18 张纯渲染合计 **518.7s**（A 284.2s / B 145.9s / C 88.6s；三路并行墙钟约 8 分钟）。
- 资产：`fox`（小狐狸阿栗捧书 + 蘑菇/白花）、`mushroom_forest`（蘑菇林小岛）、`gomoku_icon`（9×9 棋盘 + 横排 5 连子）；每套日/夜两版，1024/512/256 三尺寸，共 54 张 PNG。
- 风格：A 黏土毛毡 / B 纸艺低多边形 / C 水彩手绘 3D；**推荐 C 为主、B 为图标/小尺寸备选、A 为吉祥物/周边**（详见 REPORT §4）。
- 约束：未改游戏代码；全部程序化建模/材质，无外部素材/贴图；未用 GPU（给 ai_infra W1 让路）；未 `apt upgrade`；未动 `/root/scav*` 旧资产。

## 目录

```
/root/game-art/
├─ BRIEF.md                  共享规范（色板/资产/命名/引擎）
├─ README.md                 本文件
├─ package.py                下采样/校验/对比图/gallery/manifest（venv Python）
├─ blender/
│  ├─ style_a_clay.py        A 手作黏土/毛毡（--preview / --subjects / --times / --out-dir ...）
│  ├─ style_b_paper.py       B 低多边形纸艺（--subjects / --times / --outdir / --blenddir / --timings）
│  └─ style_c_watercolor.py  C 水彩手绘（--preview / --no-post / --post-child ...；含后处理）
├─ out/
│  ├─ raw/{style}/{style}_{subject}_{time}.png       1024 原始
│  ├─ png/{style}/{style}_{subject}_{time}_{1024|512|256}.png
│  ├─ blend/{style}_{subject}_{time}.blend           18 个（约 103 MB）
│  ├─ sheets/               {style}_sheet ×3、compare_* ×3、overview_day_night
│  ├─ preview/index.html    gallery（含推荐）
│  ├─ manifest.json         逐图 alpha/留边/大小/耗时
│  ├─ REPORT.md             完整报告
│  └─ reco.txt              推荐文案（HTML 引用）
└─ work/{style}/            预览迭代、timings.json、qa/notes（非交付）
```

## 复现

```bash
# 单风格全部 6 张（默认输出到 out/raw、out/blend、work/<style>/timings.json）
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_a_clay.py --
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_b_paper.py --
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_watercolor.py --
# 只重跑某组（示例）
/opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_b_paper.py -- --subjects fox --times day,night
# 打包（512/256、校验、sheets、gallery、manifest）
cd /root/game-art && /home/ai_infra/venv/bin/python package.py
# 同步回本机（在 dev2 工作区执行）
./scripts/sync_blender_samples.ps1
```

说明：A 默认 `--subjects all --times all --samples 72 --res 1024 --fill 0.83`；B 默认 `--samples 80 --threads 10`；C 默认 `--samples 96 --res 1024`（含后处理，经 venv Python 子进程）。脚本固定 seed、无网络依赖；C 的后处理需要 `/home/ai_infra/venv` 的 Pillow/numpy。

## 同步到游戏平台（本机）

- 源资产（脚本 / `.blend` / `png/` / `sheets/` / `manifest.json` / `REPORT.md` / `README.md` / `BRIEF.md` / `package.py`）：`C:\Users\26876\Desktop\游戏平台\assets-src\blender\`
- 预览（`index.html` + `png/` + `sheets/` + `REPORT.md`）：`C:\Users\26876\Desktop\游戏平台\docs\design\blender-samples\`
- **不包含** 游戏 `web/` 代码改动；集成与主题按钮移除由「游戏平台/开发」负责。

*生成：2026-12-18；详见 out/REPORT.md。*
