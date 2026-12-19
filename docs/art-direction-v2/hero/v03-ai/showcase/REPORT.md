# 美术版本总览页 showcase（**全版本** · taskId `games-showcase-page` / urgent）

**URL**：**https://wkeeli.cn/gomoku/blender-preview/showcase/** （带尾斜杠 200；**不带斜杠 308→200**）
- **实测 200**：2026-12-19 18:2x 多次 curl 200（36,824 B）+ 无头 Edge 正常；无斜杠 308→带斜杠 200。如 top 仍看到 404：多为旧缓存/早于部署的页面，请用 **`?v=3`** 或硬刷新：`https://wkeeli.cn/gomoku/blender-preview/showcase/?v=3`（同一页；`?v` 无副作用）。**无斜杠 `.../showcase?v=3` 也可**（308→带斜杠；query 可能被 redir 丢弃，仍到同一页）。
- 部署：dev `/opt/gomoku/web/blender-preview/showcase/`（仅预览目录）；**未动主站 `/gomoku/`、app/玩法/协议/服务端/Caddy**；主站 index sha `9316c1a3…` 未变。Caddy 通用 308（上一任务）已覆盖无斜杠。静态页、无 inline style/script、无外链图片/字体 CDN。
- 源+资产镜像：`docs/art-direction-v2/hero/v03-ai/showcase/src/`（48 files / 5.06 MB；`web/blender-preview` 被 gitignore）；QA 截图：`showcase/shots/`。

## 页面内容（按时间全版本，一页长滚动；顶部 6 个锚点）
1. **Hero**：「第 1 代 2D 水彩 · G0 三风格 · 第 2 代 C 3D 上线；再到第 3 代『晨露绘本』——所有版本的美术，一页看完。」+ CTA（先玩线上第 2 代 C 3D / 看第 3 代 E1 新首页预览）+ 数据胶囊（4 代；G0 3 风格×3 资产×日/夜=18 张；3 批 C 3D；v0.1/v0.2/v0.2.1；8 版 AI 候选；1 个新首页预览）。
2. **① 第 1 代 · 2D 水彩森系 ❌ 已弃用（偏 AI 味）**：`forest/` 旧截图 4 页（首页/五子棋/连连看/大富翁，日间）→ `assets/gen1-*.jpg`；说明已下线、被 C 3D 替代、只作演进记录。
3. **② G0 三风格试验 → 选 C**：A 黏土 / B 低纸 / C 水彩；每风格 1 张联系表（含 3 资产：首页狐狸/五子棋图标/蘑菇林场景 × 日/夜 = 6 张），**3 张共 18 张**（`g0-A-clay / g0-B-paper / g0-C-watercolor`；来源 `web/blender-preview/sheets/*`）；标注 C 选中、A/B 未选；附总 gallery 链接。
4. **③ 第 2 代 · C 3D ✅ 线上完整可玩**：
   - **Batch3 四页线上实拍**（当前线上）：`live-home/gomoku/llk/monopoly.jpg`（batch3 日间实拍）+ 线上链接 `https://wkeeli.cn/gomoku/` + 能力列表；
   - **Batch3 联系表**：背景/角色头像/UI（`c-b3-*.jpg`）；
   - **Batch2 玩法件**：五子棋棋盘/黑白石、连连看 16 图案、大富翁骰子/房屋/地契、浣熊/图标（`c-b2-*.jpg`）；
   - **Batch1 门面**：日/夜联系表（首页狐狸/角色/图标，`c-b1-day/night.jpg`）。
5. **④ 第 3 代 · 晨露绘本 · 内部原创 v0.1 → v0.2 → v0.2.1（内部基线，未上线）**：
   - v0.1（P1）：3 缩略（A/B/C）+ 色稿（`v01-color`）+ 4 角色设定（`v01-characters`）+ 色稿/角色；
   - v0.2 / v0.2.1：`v02-1440.jpg`（v0.2.1 首页 1440×900）+ `v02-mobile.jpg`（手机 4:5）+ `v01-vs-v02.jpg`（v0.1→v0.2.x 对比）+ `oldc-vs-v02.jpg`（旧 C vs v0.2.1）；说明内部稿偏矢量/平涂、未上线、只作基线。
6. **⑤ 第 3 代当前主推 · AI 试稿 E1（🟡 预览）**：E1 日/夜桌面、手机日/夜、hero-v2 预览链接 `/gomoku/blender-preview/hero-v2/`；**旧 C vs E1 日/夜并排对比**（`compare-day/night.jpg`）；状态/短板/未上线说明；**仅主页，内页仍 C 3D**。
7. **⑥ 第 3 代 AI 候选 A→E1（8 版）**：A（备选初代）/B（备选，B1 前身）/C（未采用）/D（备选·曾评最强）/E、F（A 修整备选）/B1（桌面审美首选，未接入）/E1（**主推·预览中**）；缩略图 + 来源 + 一句话；注明 AI 候选 + 我方 UI、未上线；**未放 references/boards/内部评审/KEY**。
8. **⑦ 其他已做（✅ 已上线）**：8 首森林歌单（列名；CC BY 4.0；默认关；线上 MUSIC-CREDITS 链接）+ 38 个自制音效（Web Audio、0 音频文件、默认开；GitHub SOUND-DESIGN 链接）。
9. **⑧ 状态表**：第 1 代 ❌ 已弃用；第 2 代 ✅ 线上完整可玩（C 3D 全套 + 歌单 + 音效）；第 3 代 🟡 预览（仅 E1 主页 hero-v2；**内页仍 C 3D/未做**）；一句话 + 下一步。

## 验证（2026-12-19；无头 Edge / 独立 profile）
- `showcase/` **200**（36,824 B / 约 36KB；title「美术版本总览 · 联机小游戏（第1代2D → G0三风格 → 第2代C 3D → 第3代晨露绘本）」）；无斜杠 **308→200**；`showcase.css`、`gen1-home.jpg`、`g0-C-watercolor.jpg`、`v01-color.jpg` 等 200。
- **1440×1000**：43/43 图片 loaded、0 broken、0 pageerror、0 console error、0 4xx/失败请求；`scrollWidth=1440`；43 张图（4 forest + 3 G0 + 4 线上 + 3 B3 + 4 B2 + 2 B1 + 5 v0.1 + 4 v0.2 + 4 E1 + 2 对比 + 8 候选）；21 个 sheet/说明卡、8 候选、4 个 gen1；h1 56px 换行正常；页面高约 11,782px。
- **375×844**：43/43 加载、0 error/4xx、`scrollWidth=375` 无横向溢出；h1 27px；长滚动约 19,070px（内容多；建议用顶部锚点跳转）；图片/文字可读。
- 链接核对：线上 `/gomoku/` 200；hero-v2 200；MUSIC-CREDITS 200；SOUND-DESIGN GitHub 200；旧 C 回退等未动。
- 截图：`showcase/shots/showcase-desktop.png`（全页）、`showcase-desktop-fold.png`、`showcase-mobile.png`、`showcase-mobile-fold.png`、`qa-desktop-gen1/g0/c3d/gen3/status.png`（分节）。
- 说明：首次交付时确实已部署 200；如 lead 查询仍 404，可能是查询早于部署/缓存/CDN 旧响应；本轮重新部署并多次验证 200，**建议发 `.../showcase/?v=3`**。

## 诚实备注 / 限制
- 一页很长（桌面约 12k px、手机约 19k px）——因为要放下 1→3 代全部美术；顶部锚点 + sticky 导航；若 top 要更短可以折叠 G0/C 3D 联系表，但当前按「必须包含所有版本」全展开。
- 候选/内部稿均未上线；AI 候选是 AI 生成 + 我方 UI；第 3 代只有 E1 首页预览（夜/手机棋盘仍约 10×10、手机夜为暮色）；内页未做仍 C 3D；盲测/合规未核 → 不部署主站。
- 未放 references/boards/内部评审/KEY；只放公开实拍/联系表/AI 候选缩略图/内部原创稿缩略图（都是要展示给 top 的美术产物）。
- 未动主站、Caddy、app/服务端；本轮 **0 AI 调用/0 新图**；费用以百炼账单为准。
