# G0 正式样例 · 给 top 的风格选择页（游戏平台 lead 整理）

> **公网链接（手机/电脑均可直接打开，免登录，noindex）：<https://wkeeli.cn/gomoku/blender-preview/>**  
> 该页面由本目录部署而来：展示图用 512 档懒加载、点图/尺寸链接可看 1024 原图；`REPORT.md` 与 `manifest.json` 也可在预览目录下访问。需要直链总览图时可用 <https://wkeeli.cn/gomoku/blender-preview/sheets/overview_day_night.png>。
>
> **C 主风格已选定 · G0 C 小范围 staging（hero + 五子棋图标，未上线主站）**：<https://wkeeli.cn/gomoku/blender-preview/c-staging/>（before/after 对比、手机整页、图标可读性对照；本地截图在 `docs/blender/integration-preview/`）。等 dev2 G2 Batch 1 新素材到位后按 `docs/BLENDER-INTEGRATION-MAP.md` 集成并替换主站。
>
> **G2 Batch1「C 风格成片」预览（14 资产：hero 日/夜、猫头鹰/小兔立绘+头像、3 图标；contact sheets + 512/256 下采样 + 1024 链接）**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch1/> （**已上线，13:38 起**；手机可看；总览直链 `g2-batch1/contact-sheet-day.png` / `contact-sheet-night.png`；总 gallery 首页已加「G2 Batch1」入口）。本地：`docs/design/blender-samples/g2-batch1/`；发布/验证状态见 `docs/FAIRYTALE-IMPLEMENTATION.md` §9.8 与 `docs/BLENDER-INTEGRATION-MAP.md` §12（线上 G2 35 / gallery 34 / UI 176 / E2E 65+1skip 全过）。

> 任务：`games-blender-art-1` / `dev2-blender-samples-2` → `games-blender-art-2`（来源会话 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> dev2/开发（`session-dbb84da2-b3d4-4704-9cef-83642de8898a`）于 **2026-12-18 08:12** 完成 G0 正式样例；本目录即其正式交付的本地镜像。  
> **当前线上仍是 2D 水彩版**（主题严格自动，无手动按钮）；以下 3D 素材**尚未集成/替换**，等 top 选风格后批量生产再接入。  
> 全量清单/规格/预算/接入/回滚：[../../BLENDER-ASSET-SPEC.md](../../BLENDER-ASSET-SPEC.md)；实现记录：[../../FAIRYTALE-IMPLEMENTATION.md](../../FAIRYTALE-IMPLEMENTATION.md)

## 先看这两处

1. **总览联系表**：[`sheets/overview_day_night.png`](sheets/overview_day_night.png)（三风格 × 三资产 × 日/夜，一张看完）
2. **可点开 1024 大图的 gallery**：[`index.html`](index.html)（点图放大；带 1024/512/256 链接）

其它联系表：`sheets/a_clay_sheet.png`、`sheets/b_paper_sheet.png`、`sheets/c_watercolor_sheet.png`；按资产横评：`sheets/compare_fox.png`、`compare_mushroom_forest.png`、`compare_gomoku_icon.png`。

![G0 正式样例总览](sheets/overview_day_night.png)

## 正式交付内容（dev2 报告核实）

- **3 套风格 × 3 资产 × 日/夜 = 18 张 1024×1024 透明底 RGBA PNG**；另出 512/256（共 54 张）。
- 资产：`fox` 小狐狸阿栗（捧书+蘑菇/白花/草坡）、`mushroom_forest` 蘑菇林小岛（3–5 红伞菇+树/小屋/蕨/花/石/小水洼）、`gomoku_icon` 五子棋图标（圆角棋盘牌，9×9 网格+横排 5 连，末手浆果红点）。
- 每张附 `.blend`（18 个，约 103MB）+ 3 个可复现脚本（A 黏土/毛毡、B 纸艺低多边形、C 水彩 3D）；纯 **Cycles CPU**，18 张纯渲染 518.7s（A 284.2 / B 145.9 / C 88.6；三路并行墙钟约 8 分钟；GPU 0%）。
- **同风格日/夜同机位、同姿态、同画幅**；仅灯光/色板/夜间点缀不同；透明底、无文字水印；主体留边约 7.3–11.9%（QA 实测）。
- 逐图耗时/QA/推荐/批量估价：[`REPORT.md`](REPORT.md)；机器可读清单：[`manifest.json`](manifest.json)；源资产：`assets-src/blender/`（脚本、BRIEF、README、PNG、sheets、`.blend`；`.blend` 与原始 PNG 体积大，只做本机/远端留档，不入 git）。
- 远端：`/root/game-art/out/`（同款）；**dev2 实例 08:12:11 起再次超时（ping 通、TCP 52899 不通）**，但产物已全部落盘本机；后续批量生产/续用远端需在带 token 的会话 `linggou.ps1 status/start`。

## 三套方向速记

| 风格 | 核心语言 | 观感/强项 | dev2 建议 |
|---|---|---|---|
| **A 手作黏土/毛毡玩具** `a_clay` | 圆润黏土+毛毡绒感、SSS/哑光、珠眼/缝线/指纹、柔光棚拍、粉嫩马卡龙 | 最软萌治愈、像桌面黏土摆件；狐狸偏粉橘奶油；夜=冷蓝+萤火/月牙；偏甜、偏浅，需留意与苔绿/奶油纸对比度 | 适合吉祥物/周边/活动限定 |
| **B 低多边形纸艺绘本** `b_paper` | 折面低多边形+层叠纸片、干净色块、纸纹/奶油纸边/胶带 | 立体童书感最强；橘色狐狸很正、蘑菇屋/树/纸艺棋盘细节丰富；日/夜对比强；**256px 图标最清晰**；品牌色保留最好 | 图标/小尺寸素材、全站素材库备选 |
| **C 水彩手绘 3D** `c_watercolor` | 圆润造型+水彩洗色/颜料沉积+纸颗粒+手绘 wobble；水彩后处理 | **最接近现线上 C 柔化版水彩色系**，同时有 3D 体积/手作笔触；狐狸柔软、蘑菇林像水彩立体小景、棋盘像手绘木牌；夜=靛蓝洗色+月光/萤火/书与菇暖光；渲染最快（14.8s/张）；256px 五子棋可读 | **推荐主风格**（hero/场景/全站） |

> dev2 落地建议：先用 C 版替换首页 hero（fox）与五子棋页（gomoku icon）做小范围 A/B 验证；若 256px 小图标纹理影响可读性，仅图标改用 B 版；其余角色（owl/bunny/raccoon/bird/squirrel/deer）沿用同款 1024 正交+透明底+日/夜脚本扩展。

## 请 top 选（回复即可）

1. **全站主风格选 A / B / C 哪套？**（可加调整意见：狐狸颜色、夜版亮度、构图等）
2. 是否接受 dev2 建议：**C 为主，图标/小尺寸混用 B**？还是全站只用同一套？
3. 小配角是否保留（雏鸟、蝴蝶、小熊伙伴等）？
4. 首屏约 3.0–3.4MB（含现有约 2MB 字体）可接受，还是另开任务做字体子集化？

选定后：我立即通知 dev2 按 `PLATFORM-MANIFEST.md` 的 ID/尺寸/P0/P1 分批出全量（`out/final/{style}/{ID}/` + `manifest.sha256` + contact sheet + timings），同时我按 [BLENDER-ASSET-SPEC.md](../../BLENDER-ASSET-SPEC.md) 做 WebP 压缩/替换/Canvas 对齐/回归/部署/回滚。**未选定前不会提前批量、不会替换线上素材。**


> **G2 Batch2 全量成片预览已上线（2026-12-18 14:17）**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch2/>（手机可看、免登录、noindex；4 张 contact sheet：浣熊/头像、LLK 16、五子棋棋盘/备选/黑白石、大富翁 P0+P1；43 张缩略卡 512/256/160/128 档；原图 1024 在 `docs/design/blender-samples/g2-batch2/` 留档）。总 gallery 首页已加入口（Batch1 入口保留）。**保留项**：`mono_property_card`（地契卡）已压好/预览展示但主站暂未启用；`gomoku_board_blank` 备选已压好/预览展示但主站未启用；`char_fox` 头像及 deer/squirrel/bird/bear、4 页背景、UI 装饰/favicon **留待 Batch3**。验证见 [FAIRYTALE-IMPLEMENTATION.md](../../FAIRYTALE-IMPLEMENTATION.md) §9.10、[BLENDER-INTEGRATION-MAP.md](../../BLENDER-INTEGRATION-MAP.md) §14。


> **G2 Batch3（E）全量收官预览已上线（2026-12-18 15:01）**：<https://wkeeli.cn/gomoku/blender-preview/g2-batch3/>（3 contact sheet：四页背景/头像+char_fox/UI+favicon；21 张缩略卡；手机可看、免登录、noindex）。总 gallery 首页已加入口（Batch1/Batch2 保留）。主站已全量上线 Batch3：四页 C 背景、C 头像、标题月牙、音符、语音话筒、加载蘑菇、日间纸牌面板、C favicon；`property-card` 与 `board-blank` 回退已启用。验证/收尾见 [FAIRYTALE-IMPLEMENTATION.md](../../FAIRYTALE-IMPLEMENTATION.md) §9.12、[BLENDER-INTEGRATION-MAP.md](../../BLENDER-INTEGRATION-MAP.md) §15。
