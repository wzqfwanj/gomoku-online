# G2 Batch 1 交付报告 — C 水彩手绘 3D · 门面（hero + 2 新角色 + 3 游戏图标）

> 任务：`blender-g2-c-batch1`（top 已定 C 水彩手绘 3D 主风格；dev2 重新开机 2026-12-18 08:25:26）
> 交付时间：2026-12-18 08:38–08:44（Asia/Shanghai）｜设备：dev2 无影灵构（32 vCPU / 62 GiB / RTX 5880 Ada 16Q 16GB vGPU）｜**Cycles CPU（threads 6–8；GPU 0%，未占 W1）**
> 范围：按 `/root/game-art/PLATFORM-MANIFEST.md`（仓库 `docs/BLENDER-ASSET-SPEC.md`）**Batch 1 门面**；**未批量做 Batch 2/3**，**未改游戏代码/线上素材**。
> 报告与清单：[G2-BATCH1-manifest.json](G2-BATCH1-manifest.json) ｜ [G2-BATCH1-manifest.sha256](G2-BATCH1-manifest.sha256) ｜ contact sheet：[contact-sheet-day.png](contact-sheet-day.png) / [contact-sheet-night.png](contact-sheet-night.png)


> ⚠️ **本机同步说明（2026-12-18 08:40–08:45）**：dev2 SSH 于 **08:40:20 起再次超时**（ping 通、TCP 52899 不通，同前次关机形态；此前 08:25:26 开机、08:26–08:40 可用）。因超时发生在打包完成（08:38）后的全量同步中途，**10 个新 .blend（hero×2、owl×2、bunny×2、llk×2、monopoly×2）仍在 dev2 /root/game-art/out/blend/ 持久化磁盘**，未拉回本机；本机已齐：**14 张原图 + 26 张下采样 + 2 张 contact sheet + 4 个脚本 + 2 个 gomoku .blend + manifest + 本报告**（ssets-src/blender/ 与 docs/design/blender-samples/g2-batch1/）。SSH 恢复后运行 scripts/sync_g2_batch1.ps1 即可补拉 10 个 .blend（并刷新远端 manifest）；G2-BATCH1-manifest.json 已标注 lends_pending_remote。
## 0. 结论（TL;DR）

- **14 个资产已交付**：`hero_home`（日/夜，1040×1200 不透明）＋ `char_owl`、`char_bunny`（日/夜，1024×896 透明底）＋ `avatar_owl`、`avatar_bunny`（512×512 共用）＋ `icon_gomoku`（复用 G0 C 版）、`icon_llk`、`icon_monopoly`（日/夜，1024×1024 透明底）。
- 另出 **512 / 256 下采样**（hero 520×600 & 260×300）、**12 个 `.blend`**、**4 个可复现脚本**、**2 张 contact sheet（浅底/深底）**、manifest（含逐图 alpha/留边/sha256/耗时）与 `manifest.sha256`。
- 纯 CPU 渲染+后处理合计约 **176 s（≈2.9 分钟）**（12 个新渲染；`icon_gomoku` 复用 G0 计 0）；任务窗口 08:25–08:44 约 19 分钟（含预览/迭代/打包/同步）。
- 风格延续 G0 C：水彩 3D 洗色 + 纸纹 + 手绘 wobble + 品牌色板；日/夜同机位同姿态；透明底无文字水印；`icon_gomoku` 沿用已验收 G0 版（未重渲）。
- 已知小偏差：`char_owl` 上/下留边 7.5%（略低于 8%）；`char_bunny` 因 8:7 竖构图左右留白 14.5%、上下 9.0%；头像为圆形徽章（`avatar_bunny` 3.7%、`avatar_owl` 6.4–7.0%）；`char_bunny_night` 夜间偏暖/脸部高光略亮；`hero_home` 为不透明满幅（按 manifest）。

## 1. 交付物与路径

### 1.1 远端（dev2）
```
/root/game-art/out/final/c_watercolor/
├─ hero/hero_home_{day,night}.png        1040×1200 RGBA（不透明 alpha=255）
├─ characters/char_owl_{day,night}.png   1024×896 RGBA 透明底
├─ characters/char_bunny_{day,night}.png 1024×896 RGBA 透明底
├─ characters/avatar_owl.png             512×512 RGBA（奶油圆徽）
├─ characters/avatar_bunny.png           512×512 RGBA（奶油圆徽+蜂蜜圈）
├─ icons/icon_gomoku_{day,night}.png     1024×1024 RGBA（复用 G0 C 版）
├─ icons/icon_llk_{day,night}.png        1024×1024 RGBA
├─ icons/icon_monopoly_{day,night}.png   1024×1024 RGBA
├─ sizes/{hero,characters,icons}/...     下采样：hero 520×600/260×300；角色 512×448/256×224；图标 512/256；头像 256
├─ contact-sheet-day.png / contact-sheet-night.png  (1620×1000；浅底/深底各一张)
├─ G2-BATCH1-manifest.json / G2-BATCH1-manifest.sha256
└─ G2-BATCH1-REPORT.md
/root/game-art/out/blend/g2_*.blend       12 个（hero 2、owl 2、bunny 2、llk 2、monopoly 2、gomoku 2 复用）
/root/game-art/blender/style_c_g2_{hero,owl,bunny,icons}.py   4 个可复现脚本
/root/game-art/out/manifest.json         已追加 g2_batch1 索引
```
- 同步到本机（见 `scripts/sync_g2_batch1.ps1`）：
  - 源资产：`C:\Users\26876\Desktop\游戏平台\assets-src\blender\`（`out/final/c_watercolor/`、`out/blend/g2_*.blend`、`blender/style_c_g2_*.py`、`G2-BATCH1-REPORT.md`、`G2-BATCH1-C-BRIEF.md`）
  - 预览：`C:\Users\26876\Desktop\游戏平台\docs\design\blender-samples\g2-batch1\`（原图+下采样+contact sheets+manifest+报告）

## 2. 资产与 QA（实测）

| ID | 文件 | 尺寸/模式 | 底 | 留边 L/R/T/B（%） | 透明区 | 耗时（含后处理） |
|---|---|---|---|---|---|---|
| `hero_home` | hero/hero_home_day.png | 1040×1200 RGBA | 不透明满幅（拱形安全区） | 0/0/0/0（满幅） | 0% | 6.7 s（render 3.8 + post 2.9） |
| `hero_home` | hero/hero_home_night.png | 1040×1200 RGBA | 不透明满幅 | 0/0/0/0 | 0% | 6.9 s（render 3.0 + post 3.9） |
| `char_owl` | characters/char_owl_day.png | 1024×896 RGBA | 透明 | 8.3/8.5/7.5/7.5 | 56% | 17.6 s |
| `char_owl` | characters/char_owl_night.png | 1024×896 RGBA | 透明 | 8.3/8.5/7.5/7.5 | 54% | 22.4 s |
| `avatar_owl` | characters/avatar_owl.png | 512×512 RGBA | 奶油圆徽 | 6.4/6.6/7.0/7.0 | 41% | 7.6 s |
| `char_bunny` | characters/char_bunny_day.png | 1024×896 RGBA | 透明 | 14.6/14.6/9.2/8.9 | 72% | 11.1 s |
| `char_bunny` | characters/char_bunny_night.png | 1024×896 RGBA | 透明 | 14.4/14.6/9.0/8.9 | 70% | 17.0 s |
| `avatar_bunny` | characters/avatar_bunny.png | 512×512 RGBA | 奶油圆徽+蜂蜜圈 | 3.7/3.7/3.7/3.7 | 32% | 4.7 s |
| `icon_gomoku` | icons/icon_gomoku_day.png | 1024×1024 RGBA | 透明（盘体不透明） | 8.3/7.8/10.6/10.6 | 35% | 复用 G0（17.8s） |
| `icon_gomoku` | icons/icon_gomoku_night.png | 1024×1024 RGBA | 透明 | 8.3/7.9/10.6/10.6 | 35% | 复用 G0（15.5s） |
| `icon_llk` | icons/icon_llk_day.png | 1024×1024 RGBA | 透明 | 8.2/8.2/11.2/11.2 | 36% | 21.0 s |
| `icon_llk` | icons/icon_llk_night.png | 1024×1024 RGBA | 透明 | 8.2/8.2/11.2/11.2 | 36% | 18.5 s |
| `icon_monopoly` | icons/icon_monopoly_day.png | 1024×1024 RGBA | 透明 | 9.4/9.6/8.2/8.4 | 39% | 20.4 s |
| `icon_monopoly` | icons/icon_monopoly_night.png | 1024×1024 RGBA | 透明 | 9.4/9.6/7.7/8.4 | 39% | 22.1 s |

- **新增渲染+后处理合计 ≈ 176 s**（12 个资产；`icon_gomoku` 复用 G0）；三路并行 + 1 路 Lead，CPU 32 核；全程 GPU 0%（仅 gnome-shell 531 MiB）。
- 全部 14 个原图尺寸/模式与表中一致；透明资产四角 alpha=0、主体非空；`hero_home` alpha=255 满幅。
- 下采样：`sizes/` 共 26 张（hero 2×2=4 + 角色立绘 4×2=8 + 头像 2 + 图标 6×2=12）；均 PNG RGBA。
- 远端 `manifest.sha256` 覆盖 55 个文件：14 原图 + 26 下采样 + 2 contact sheet + manifest + 12 `.blend`（复用 G0 的 gomoku blend 也在内）。

## 3. 各资产要点与自评

### hero_home（Lead）
- 首页 13:15 竖幅不透明场景：小狐狸阿栗在蘑菇林草坡捧书；两侧大树/树冠形成拱形框景，顶部留暖阳/云与天空（拱形裁切安全：耳朵/尾巴/书均在中央安全区）；前景草坡铺满底部；红伞蘑菇×5、白花、蕨、小水洼、2 只蝴蝶；夜=靛蓝天空+月牙+月晕+萤火+冷青树/草+暖光狐狸。
- 自评：强=构图完整、水彩纸纹/洗色统一、日夜同机位、拱形安全；弱=白天太阳偏柔（光晕较淡）、夜空右侧月牙被树冠遮一部分（风格化可接受）；画幅 1040×1200 按 manifest。
- 复现：`/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_hero.py -- --times day,night --res 1040x1200 --samples 64` + venv 后处理：`C.POST_CFG['hero']=dict(edge=0.36,tooth=0.020,wash=0.016,fringe=0.26,bloom=0.85,sat=1.12,edge_tint_d=(0.84,0.78,0.72),edge_tint_n=(0.64,0.67,0.91)); C.postprocess(raw, out, 'hero', tm)`。

### char_owl + avatar_owl（g2-owl）
- 猫头鹰博士：奶油脸盘、苔绿/棕羽、金框圆眼镜、苔绿博士帽（金色流苏）、莓红领结、翅膀捧书、肩头小雏鸟、树枝/草坡底座+红伞蘑菇+白花+2 蝴蝶；夜=冷蓝青羽+金眼镜+月牙/星/萤火。
- 自评：最强=眼镜/博士帽/书/雏鸟一眼可辨，水彩质感佳；弱=上下留边 7.5%（略低于 8%，为保主体 85%）；头像圆徽清晰。
- 复现：`/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_owl.py -- --mode final --which day,night,avatar --res 1024 --samples 72`。

### char_bunny + avatar_bunny（g2-bunny）
- 小兔绵绵：奶油/浅杏兔、长耳粉内耳、粉腮红、圆眼、莓红针织围巾、草编小篮（2 颗草莓）、白花、红伞蘑菇、2 蝴蝶、草坡；夜=冷月+暖前光+4 萤火+6 小星+月牙；头像=奶油圆徽+蜂蜜圈。
- 自评：强=日版水彩质感/构图完整、256/92px 可辨；弱=夜版偏暖、脸部高光略亮；8:7 竖构图两侧留白 14.5%（上下 9%）。
- 复现：`/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_bunny.py -- --mode final --samples 72`（详见脚本头部）。

### icon_gomoku / icon_llk / icon_monopoly（g2-icons）
- `icon_gomoku`：**复用 G0 C 版**（正面正交 9×9 + 5 连、日暖木/夜靛蓝金线；md5 与 G0 raw 一致；blend 由 G0 复制为 `g2_icon_gomoku_*.blend`），不重复渲染。
- `icon_llk`：圆角蜂蜜暖木盘 + 编织圈：2 颗草莓 + 2 个橘子 + 中央小蝴蝶（一眼配对）；夜=深靛蓝盘 + 金环金线 + 莓粉/金橙果实 + 发光蝴蝶；与 gomoku 同厚度/圆角/留边。
- `icon_monopoly`：圆角木盘 + 绿色草丘上的小木屋集市（暖窗+遮阳棚+屋顶硬币）+ 2 颗骰子 + 金币堆 + 地契卡 + 小树；夜=深靛蓝盘 + 暖光小屋/金币 + 骰子/地契冷光。
- 自评：三图标构图/厚度/光向统一；llk 配对语义最清晰；monopoly 元素较多但 256px 仍可辨小屋/骰子/金币；夜版已收一档发光避免过曝。
- 复现：`/opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_icons.py -- --subjects llk,monopoly --times day,night --res 1024 --samples 64`（详见脚本头部）。

## 4. 耗时与批量估价更新

- 本批实测：12 个新资产 **≈176 s（2.9 min）** 纯 CPU；含预览/迭代/打包/同步，任务窗口 **08:25–08:44（≈19 min）**；按量约 ¥2.1–2.4/h → 本批机时 ≈ **¥0.7–0.8**（灵豆余额消耗小，尽快回报）。
- 后续 Batch 2（LLK 16 图案 + 棋盘/棋子 + 大富翁 6 徽章/骰子表/棋子/房旅 + 等，约 40+ 资产）：按 C 当前速度（图标 18–22 s、角色 11–22 s）估计纯渲染 **15–25 分钟**；建模/迭代仍是主要成本（约 4–8 小时，分 2–3 天）；建议每批 15–25 分钟机时，做完即回报/可关机。
- 日期：2026-12-18 08:44 完成打包；等 lead 集成验收 & top 反馈。

## 5. 限制与未做

- 未做 Batch 2/3（LLK 16、棋盘/棋子、大富翁元素、背景、其余角色/头像、UI、favicon）；未改 `web/`、线上素材或游戏代码；未做 WebP 压缩/集成（lead 侧）。
- `icon_gomoku` 复用 G0 版，未重渲；若需与其他两图标再对齐厚度/色温可后续微调。
- hero 为不透明满幅（按 manifest）；顶部天空/两侧树冠留作拱形裁切，CSS 拱形安全区已按 8% 预留（fox 耳朵 x≈36–65%、尾巴尖 x≈85% 在安全区）。
- 头像为 512 圆徽（共用暖光中性），未出夜版（manifest 为共用）；如需夜版可后续补。
- 留边小偏差见 §0/§2；不视为阻断。

*生成：2026-12-18 08:44；taskId=blender-g2-c-batch1。*
