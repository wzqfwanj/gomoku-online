# G2 Batch 3 交付报告 — C 水彩手绘 3D · E 批（4 页背景 + 5 头像 + char_fox + favicon/UI）

> 任务：`blender-g2-c-batch3`（top 充值后 14:32:53 重新开机，14:33–14:50 生产交付）
> 范围：**E1 4 页日/夜背景 → E2 5 头像 → E3 char_fox 立绘 → E4 favicon + UI 小装饰**；**全部完成**（E1–E4，无遗漏）；Batch1/2 上线版未动；未改 `web/`/线上。
> 清单：[G2-BATCH3-manifest.json](out/final/c_watercolor/batch3/G2-BATCH3-manifest.json) ｜ [G2-BATCH3-manifest.sha256](out/final/c_watercolor/batch3/G2-BATCH3-manifest.sha256)（**137/137 校验通过**）｜ 联系表：`batch3/contact-sheet-{backgrounds,characters,ui}.png`

## 0. 结论（TL;DR）
- **21 资产交付**：E1 背景 8（`bg_{home,gomoku,llk,monopoly}_{day,night}.png`，1600×1000 不透明）；E2 头像 5（`avatar_{fox,deer,squirrel,bird,bear}.png`，512 奶油圆徽）；E3 `char_fox_{day,night}.png`（1024×896 RGBA 透明）；E4 `favicon_fox.png`（512 不透明圆底）+ UI 小装饰 5（`ui_music_note/voice_mic/deco_title/panel_paper/loading_mushroom.png`）。
- 另 **38 张下采样**、**21 个 Batch3 `.blend`**（本机 g2 blends 累计 **74 个**）、6 个脚本、3 张 contact sheet、manifest+sha256（137 文件：21 原图 + 38 下采样 + 3 联系表 + manifest + 74 g2 blend）。
- 纯 CPU 渲染+后处理 **235.7s（3.9min）**；窗口 14:33–14:50 ≈17min；GPU 0%。按 28.98/h ≈ ¥8 上限参考（以账单为准）。
- 所有背景 1600×1000 不透明满幅、日/夜同构图、中心低对比留白；头像同款奶油圆徽；char_fox 与 hero 同源；favicon 64/40/32px 可辨；UI 24–64px 可辨；无文字水印。

## 1. 路径（本机已同步）
- 源资产：`游戏平台\assets-src\blender\out\final\c_watercolor\{backgrounds,characters,ui,favicon}\` + `sizes\{backgrounds,characters,ui,favicon}\` + `batch3\`；`out\blend\g2_*.blend`（74）；`blender\style_c_g2_{bg,bg2,av,fox,ui}.py` + `g2_bg_post.py`。
- 预览镜像：`游戏平台\docs\design\blender-samples\g2-batch3\`（64 文件；背景/头像/立绘/UI/favicon + sizes + `batch3\` 3 联系表 + manifest/sha + 报告）。
- 远端：`/root/game-art/out/final/c_watercolor/{backgrounds,characters,ui,favicon}`、`out/blend/g2_*.blend`、`blender/style_c_g2_*.py`、`work/g2_b3_*`、`G2-BATCH3-RUN.md`。

## 2. E1 · 4 页背景（1600×1000 RGBA 不透明，日/夜同机位）
| 文件 | 画面 | 耗时（render+post） |
|---|---|---|
| `bg_home_{day,night}` | 首页：两侧树+草坡+红伞蘑菇+白花+蝴蝶；日=奶油天空+暖阳；夜=靛蓝夜空+月牙/星+萤火 | 7.59 / 8.06s |
| `bg_gomoku_{day,night}` | 五子棋页：同上 + 左右纸灯笼（暖光）；中心留空低对比 | 6.55 / 8.03s |
| `bg_llk_{day,night}` | 连连看页：花园/果实小径（树挂橙/红果、雏菊/紫花/蘑菇/小水洼/蝴蝶）；中央大片淡奶油纸；夜=靛蓝+圆月+萤火 | 28.40 / 28.06s |
| `bg_monopoly_{day,night}` | 大富翁页：左侧红顶木屋+右侧集市摊（红白棚/金币/果罐/纸灯）+草坡/蘑菇/花；**中央留空**；夜=暖窗/摊灯+星空月 | 33.92 / 33.84s |
- 日间背景采用「透明渲染 + venv 合成暖奶油天空渐变（#FFF8F0→#FED6E0? 实际 #FFFAF0→#FEEED6→#FADEBC）+ 太阳柔光 + 轻纸纹」；夜间为不透明 3D 渲染+后处理；均 alpha=255 满幅。
- 自查/弱项：中心低对比（中央为淡奶油纸/草色），边缘装饰集中；日版纸面水彩颗粒/云纹可见（作为纸感）；home 蝴蝶略小；gomoku 纸灯造型偏蛋形、较朴素；llk/monopoly 中心完全留空，四角装饰丰富但不抢；均无文字/硬边。
- 脚本：`style_c_g2_bg.py`（home/gomoku）+ `g2_bg_post.py`；`style_c_g2_bg2.py`（llk/monopoly）；blend `g2_bg_{home,gomoku,llk,monopoly}_{day,night}.blend`；sizes 800×500 / 400×250。

## 3. E2 · 5 头像（512×512 RGBA，奶油水彩圆徽+珠点蜂蜜金环，共用暖光）
| 文件 | 设定 | 耗时 |
|---|---|---|
| `avatar_fox.png` | 阿栗：橘陶+黑耳尖+奶油口鼻/腮红+小书+叶芽 | 4.74s |
| `avatar_deer.png` | 小鹿点点：小鹿角+白斑+绿围巾+橡果 | 5.26s |
| `avatar_squirrel.png` | 松鼠栗栗：橘棕+大尾奶油尖+耳机+双音符+栗子 | 5.72s |
| `avatar_bird.png` | 小鸟啾啾：蜂蜜黄圆身+顶羽+橙喙+叼叶+音符 | 4.71s |
| `avatar_bear.png` | 小熊伙伴：蜂蜜棕+圆耳+浅口鼻+腮红+抱星金币 | 5.35s |
- QA：全 512×512 RGBA、四角 alpha=0、留边 4.1–4.7%、主体约 83%、前景过曝 0%；96px 可辨；与 avatar_owl/bunny/raccoon 同款圆徽；blend 5 个可开。
- 弱项：鹿角偏细、松鼠尾尖略被右耳遮、鸟胸前留白略多（不影响识别）。
- 脚本 `style_c_g2_av.py`；blend `g2_avatar_*.blend`；sizes 256。

## 4. E3 · `char_fox` 立绘（1024×896 RGBA 透明，日/夜）
- 坐姿阿栗捧书（橘陶+奶油口鼻/胸腹/尾尖+大三角耳+腮红+圆眼）+2 蘑菇+4 白花+蕨/草+2 蝴蝶；夜=冷蓝月光+月牙/星+萤火+书页暖光；与 hero 同源 fox 场景（去掉大树/天空，透明底、草坡小底座）。
- QA：1024×896 RGBA；alpha>16 留边 日 8.0/8.0/8.8/8.5%、夜 8.1/8.1/8.8/8.5%；主体 84.3%W×83.0%H（夜 84.1×82.9）；四角 alpha=0；256/92px 可辨；日/夜同机位同姿态。
- 耗时：日 14.7s（12.8+1.9）、夜 21.1s（19.0+2.1）；blend `g2_char_fox_{day,night}.blend`；script `style_c_g2_fox.py`；sizes 512×448 / 256×224。
- 弱项：左右留边 7.8–8.1% 略紧（贴近 8% 下限）；蝴蝶尺寸略大但可爱。

## 5. E4 · favicon + UI 小装饰
- `favicon/favicon_fox.png`：**512×512 RGB 不透明**（蜂蜜/奶油水彩纸底+手绘外环+四角星光，叠 avatar_fox 圆徽：狐面+小书+叶芽）；耗时 6.8s；`sizes/favicon/favicon_fox_{256,192,64}.png`；64/40/32px 狐面可辨；blend `g2_favicon_fox.blend`（自渲染 bust 备选在 `work/g2_b3_fox/`）。
- `ui/`（5 个，RGBA 透明）：
  - `ui_music_note.png` 512×512（水彩双音符+唱片弧纹+金星）2.2s
  - `ui_voice_mic.png` 512×512（红宝石色圆润话筒+声波+星）2.6s
  - `ui_deco_title.png` 512×512（月牙+叶枝+浆果+蝴蝶+星）2.0s
  - `ui_panel_paper.png` **512×384**（奶油/蜂蜜纸牌底+金框+四角叶/莓，无字，四角透明）3.3s
  - `ui_loading_mushroom.png` 512×512（红伞奶油点蘑菇+草/叶+金星+萤火）2.8s
- QA：水平填充 80.5–80.9%、L/R 留边 9.4–10%、四角 alpha=0；**64px 奶油/夜景双底 5 个全可辨**；32px 音符/话筒/月牙/蘑菇仍可辨；`sizes/ui/` 10 张（128/64；panel 128×96/64×48）；blend `g2_ui_*.blend` 5 个；script `style_c_g2_ui.py`。
- 弱项：deco_title 叶枝左半被月牙遮、上下留白 26%；panel_paper 24px 细边丢失；其余 64px 清晰。
- 备注：`C.make_crescent` 内外弧配对反向（渲染成圆盘），g2-b3-ui 在脚本内用修正版 `crescent_xz`，未改共享文件。

## 6. 耗时汇总（纯 CPU，含后处理；不含预览）
| 组 | 秒 |
|---|---|
| E1 bg_home + bg_gomoku（Lead） | 30.2（7.59+8.06+6.55+8.03） |
| E1 bg_llk + bg_monopoly（g2-b3-bg2） | 124.2（28.40+28.06+33.92+33.84） |
| E2 5 头像（g2-b3-av） | 25.8 |
| E3 char_fox 日/夜 + favicon（g2-b3-fox） | 42.6（14.7+21.1+6.8） |
| E4 5 UI（g2-b3-ui） | 12.9 |
| **合计** | **235.7s（3.9min）** |
- 任务窗口 14:33–14:50 ≈17min（含脚本/预览/小修/打包/同步）；GPU 0%；按 28.98/h ≈ ¥8（上限参考，以账单为准）。

## 7. 效果/建议
- 4 页背景均为「边缘装饰 + 中央低对比留白」，可直接作为 `body[data-view] .forest` 类背景（lead 压 WebP ≤150KB/张；注意 bg_llk/bg_monopoly 中心最干净，bg_home/bg_gomoku 中央是淡天空/纸底，若叠内容请用半透明奶油纸卡/遮罩）。
- 头像可接页脚/角色位/空态/seat chips（`avatar_fox` 同款可用于首页页脚/标题点缀）；favicon 可出 64/180/192/512 或 ICO。
- UI 小装饰建议：音乐条 `ui_music_note`、语音浮窗 `ui_voice_mic`、标题/页脚 `ui_deco_title`、弹窗/面板底 `ui_panel_paper`、加载 `ui_loading_mushroom`；CSS 24–64px，可 `background-size: contain`。
- `char_fox` 与 hero 同源，可作 hero 替代/分享图/空态。

## 8. 未做 / 限制
- Batch3 即本阶段最后一轮（E1–E4 已全做）；未做 Batch2 候选微调（night board 云纹 / mono_house / token-black 小狐 / property-card 启用 / blank 回退实拍）——默认不动已上线 Batch2 版。
- 未改 `web/`/线上；WebP 压缩、引用替换、回归、截图、部署由 lead 完成。
- 背景未出 512 以下小图（只 800×500 / 400×250）；favicon 需 lead 转 ICO/192/180（已有 256/192/64 PNG）。
- 所有小弱项见各节；无阻断。

*生成：2026-12-18 14:50 +08:00；taskId=blender-g2-c-batch3。*

---

## 9. 与 lead 预置映射的差异（2026-12-18 14:50 核对）
- **E1–E3 文件名/路径完全一致**：ackgrounds/bg_{home,gomoku,llk,monopoly}_{day,night}.png、characters/char_fox_{day,night}.png、characters/avatar_{deer,squirrel,bird,fox,bear}.png；另有 sizes/ 与 out/blend/g2_*.blend。
- **E4 UI 命名不同（需 lead 适配/映射）**：本批按原始 E4 任务（音乐条/语音浮窗/标题小装饰）交付 ui/ui_{music_note,voice_mic,deco_title,panel_paper,loading_mushroom}.png；lead docs/BLENDER-BATCH3-PLAN.md 预置的是 ui/ui_{leaf_sprig,flower,mushroom,butterfly,raccoon_peek}.png，**这批点名的 5 个未渲染**（实例 14:48 起已停机，无法补渲；如需可下次开机 1–2 分钟补出）。建议映射：ui_leaf_sprig → ui_deco_title（月牙+叶枝+蝴蝶+星）；ui_butterfly → ui_deco_title 或 ui_music_note 不适用（可仅作备选，不强行替换）；ui_flower/ui_mushroom → ui_loading_mushroom；ui_raccoon_peek → 无，可用 vatar_raccoon.png；ui_music_note/ui_voice_mic/ui_panel_paper 无现成预置槽位，可按 BLENDER-BATCH3-PLAN.md §1.4「按实际交付物；无则不硬造」选用。
- **favicon**：交付 avicon/favicon_fox.png（**512×512 RGB 不透明**，409,779 B）+ sizes/favicon/favicon_fox_{256,192,64}.png（RGB）；lead 可压 32/180/192（及 512→WebP/PNG；本图 512 PNG 410KB，若 512 计入 ≤30KB 总预算请用 WebP 或 256 档）。favicon 内容基于 vatar_fox 圆徽+蜂蜜纸底/外环/星光（自渲染 bust 备选 g2_favicon_fox.blend 在 work）。
- 实例：14:48:13 复核 TCP 52899=False（14:33–14:47 可用；Batch3 已全部落盘本机/远端）；未再渲染。
