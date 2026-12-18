# dev2 Blender 样例产出 BRIEF（2026-12-18）

## 目标
为「联机小游戏 · 水彩森林手账风（C 柔化版 v2）」做 3 套 Blender 风格样例，每套含 3 个资产 × 日/夜 = 6 张 1024×1024 PNG（透明底），供选择方向、后续替换全站素材。

## 设备与引擎（已实测）
- Blender 4.5.17 LTS：`/opt/blender-4.5.17/blender`（推荐，LTS；默认 `blender` 指向 5.3.0）。Cycles CPU 1024/48spp ≈ 2-3s 基准（简单场景）；OptiX/CUDA 可用但 **ai_infra W1 GPU 任务优先 → 本任务一律用 Cycles CPU**（`scene.cycles.device='CPU'`，`render.engine='CYCLES'`）。
- 32 vCPU / 62 GiB / RTX 5880 Ada 16Q vGPU 16GB；透明底：`scene.render.film_transparent = True`，PNG RGBA，`resolution_x=y=1024`。
- 降噪：`scene.cycles.use_denoising = True`，`denoiser='OPENIMAGEDENOISE'`；samples 48–96（视噪点）。
- 后处理/接触表/缩放由 Lead 用 `/home/ai_infra/venv/bin/python`（Pillow 13 + numpy 2.5.5）统一完成；各风格脚本可只用 bpy + 标准库。
- 不要 apt install/upgrade；不要改系统；不要动 `/home/ai_infra`、`/root/scav*`、其他风格输出；不要 Stop/重启实例。

## 资产定义（三套风格通用）
1. `fox` —— 小狐狸阿栗：Q 版小狐狸坐着/捧着一本小书，正面 3/4 视角；大脑袋、橘陶色身体、奶油色口鼻/脸颊/胸腹/尾尖、深棕圆眼、腮红、大三角耳（内耳粉/奶油）；小型有机地面底座上配 1-2 个小蘑菇、白色小花/草簇。温暖、亲切、童话感；透明底，仅底座与主体。允许风格化简化，但要一眼认出是狐狸。
2. `mushroom_forest` —— 蘑菇林小场景：自成一体的立体底座/小岛（非透明矩形背景）：3–5 个红伞奶油点的蘑菇（大小错落，至少 1 个大蘑菇）、1–2 棵风格化树/灌木、蕨类/草簇、白色小花、小石子，可有小径/小水洼/小蝴蝶等点缀；不含狐狸。构图饱满、层次清楚。
3. `gomoku_icon` —— 五子棋图标：1:1 圆角方形棋盘/木牌/纸牌（带边框/厚度），棋盘网格 + 5 颗连成一线的棋子（或 3–4 颗的明确棋局，推荐 5 连：黑/白错落，最后一手有浆果红小点或高光）；日=奶油暖木/纸面 + 暖棕线 + 墨黑/珍珠白子；夜=深靛蓝盘面 + 金线 + 黑曜石/月光珍珠子（参考设计文档 C 夜棋盘）；256px 下仍要可读（网格可简化为 9×9 或 11×11，线足够粗）。

## 统一构图与规格
- 画幅 1024×1024（1:1），正交相机（`camera.data.type='ORTHO'`），统一 3/4 略俯视或正面（高约 15° 俯角），同一风格内 day/night 相机、姿态、几何完全一致（仅灯光/色板/夜间点缀不同：夜晚加萤火虫/小月牙/微光等，白天可保留蝴蝶或暖光斑，但不要改变主体位置）。
- 主体四周留 8–12% 透明边距；透明底（无背景平面/天空；底座是场景的一部分，其余 alpha=0）。
- 命名：`{style}_{subject}_{time}.png`（1024 原始）；style 取值 `a_clay`、`b_paper`、`c_watercolor`；subject `fox|mushroom_forest|gomoku_icon`；time `day|night`。例：`a_clay_fox_day.png`。输出到 `/root/game-art/out/raw/{style}/`；每个场景同时保存 `/root/game-art/out/blend/{style}_{subject}_{time}.blend`（保存前打包所有数据：`bpy.ops.wm.save_as_mainfile(filepath=...)`）。
- 日/夜光：日=晨光暖调（右上暖主光 + 柔和补光，暖白/蜂蜜色，阴影柔和）；夜=月光冷调（左上/背侧冷蓝主光 + 低强度补光）+ 暖色萤火/月牙，主体仍清晰可读，不要暗到看不清。
- 少 AI 味：固定色板、手作材质线索、轻微不完美（手工歪斜/指纹/纸边/水彩洇边）、避免过度对称与塑料高光；不要文字/水印/logo。

## 品牌色板（来自游戏平台 DESIGN-FAIRYTALE C 柔化版 v2；sRGB）
日：纸 `#FDF6E4`/`#FFFBF0`；墨棕 `#3A2A20`；次文字 `#7C6653`；浆果 `#B93B52`/`#8E2A3D`；森林 `#2F6B4F`/`#234F3A`；蜂蜜 `#E2A93B`/`#8A5A10`；天空 `#FFF7E6→#FBE4C0`；草甸 `#BBD79E`/`#8FBE84`/`#5F9C6E`；菇红 `#C9483F`；狐橘 `#D97D3C`/`#C96F36`；奶油 `#FFF3DC`；玫瑰 `#E8A0A8`。
夜：夜空 `#1B1736→#2D2352`；卡片 `#2A2445`/`#332C55`；墨 `#F8EBD2`；次文字 `#C5B49E`；浆果粉 `#F194A6`；薄荷/森林 `#8FD3B0`；月光金 `#F6C77A`/`#F3C56B`/`#FFE5A8`；菇粉 `#E2707C`；萤火 `#FFE08A`。
（各风格可在品牌色系内调整饱和度/明度，但整体必须落在「奶油纸、苔绿/干玫瑰、蜂蜜、森林」的色系内。）

## 三套风格
### A 手作黏土/毛毡玩具风（`a_clay`）
关键词：clay/plush、柔光、SSS/粗糙材质、温暖童话、手作不完美。做法建议：圆润厚实造型（球体/胶囊/Catmull-Clark subsurf + 轻微 Displace 凹凸/指纹）、哑光黏土（Principled Roughness ~0.55–0.7、Subsurface Weight 0.1–0.25、暖色 Subsurface Radius）+ 毛毡绒感（高粗糙度、Sheen、细噪波 Bump；尾/耳可用毛毡质感）；珠/纽扣眼、缝线（小深色线段/虚线）、补丁、小黏土碎屑；蘑菇/底座/书均黏土玩具化。灯光柔和棚拍感（大面积 key + fill + rim），白天暖、夜晚冷月+萤火微光。
### B 低多边形绘本/纸艺风（`b_paper`）
关键词：low-poly/papercraft、干净色块、柔光、纸艺层次。做法建议：低面数 flat shading（ico/low-poly 球/锥/棱柱/自定义折面），纸材质（哑光、轻微纸纹 Bump、奶油纸边）；层叠纸片底座（2–3 层错位纸板/奶油边）、纸折狐狸/纸艺蘑菇（伞盖多面体 + 奶油圆点纸片）、剪纸蕨叶/树；可以有轻微胶点/错位/折痕；干净明快的色块、柔和日光与清晰投影；夜景深靛蓝纸 + 月光/暖灯点缀 + 萤火。
### C 水彩手绘 3D 渲染（`c_watercolor`）
关键词：toon/水彩 shader + 纸纹、最贴原 C 柔化风。做法建议：圆润造型 + 柔和低对比光照；材质用噪波混合深浅水彩色、边缘略深（Fresnel/Pointiness/层权重模拟颜料沉积）、粗糙哑光、少量暖色高光；手绘 wobble 细节（略抖的网格线/草叶/圆点用曲线或小 mesh）、纸纹（噪波 Bump + 后处理纸颗粒）；可在渲染后由脚本或 Lead 统一做水彩后处理（纸纹叠加、轻微颜料扩散/颗粒、alpha 保持透明）。日：奶油纸/苔绿/干玫瑰/蜂蜜/暖阳；夜：靛蓝月光 + 萤火 + 月牙，水彩洗色不过暗。
## 交付
- 脚本：`/root/game-art/blender/style_{a_clay|b_paper|c_watercolor}.py`（可复现、无外部下载、无绝对随机/固定 seed；用 `--factory-startup` 可跑）。
- 原始图：`/root/game-art/out/raw/{style}/{style}_{subject}_{time}.png`（6 张 1024×1024 RGBA）。
- .blend：`/root/game-art/out/blend/{style}_{subject}_{time}.blend`（6 个）。
- 自检：读回 PNG 确认 1024×1024、RGBA、alpha 有透明区且有主体（非全空/非全不透明）；记录每张渲染秒数（脚本打印 `RENDER_SECONDS` 或写 `/root/game-art/work/{style}/timings.json`）。
- 预览迭代：至少自己 scp 回本机看 2 张（日/夜）并用 read_image 检查，确保不糊、不黑、构图不裁切、风格成立；至少迭代 1 次。
- 回报：脚本/图片/blend 路径、每张耗时、设备/引擎、遇到的问题、你对该风格的自我评价（哪张最好/最弱）。