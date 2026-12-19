# 游戏平台 · C 水彩手绘 3D 全量收尾清单（100%）

> taskId：`games-c-batch3-integration-2`（来源 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> 结项时间：2026-12-18 15:12（Asia/Shanghai）  
> 结论：**G2 Batch1（门面）+ Batch2（玩法元件）+ Batch3（氛围与细节）已全部集成、上线、回归与截图；C 风格全量 100% 收尾。** 玩法/规则/协议/SSE/WebRTC/语音/音乐/服务端逻辑全程未动；主题保持严格自动（无按钮、无 `?theme=`、无手动入口、无 localStorage 覆盖）。

## 1. 线上入口（15:12 复核全部 200）

| 入口 | URL | 状态 |
|---|---|---|
| 游戏主站（C 全量） | <https://wkeeli.cn/gomoku/> | 200，标题「联机小游戏」，service active、health ok（rooms 正常） |
| G2 Batch3 全量收官预览 | <https://wkeeli.cn/gomoku/blender-preview/g2-batch3/> | 200（3 sheets + 21 卡；手机可看、免登录、noindex） |
| G2 Batch2 预览 | <https://wkeeli.cn/gomoku/blender-preview/g2-batch2/> | 200（4 sheets + 43 卡） |
| G2 Batch1 预览 | <https://wkeeli.cn/gomoku/blender-preview/g2-batch1/> | 200（14 资产，2 sheets） |
| 总 gallery（三批入口） | <https://wkeeli.cn/gomoku/blender-preview/> | 200 |
| B3 联系表 | `.../g2-batch3/batch3/contact-sheet-{backgrounds,characters,ui}.png` | 均 200 image/png |

> 预览链接请带尾斜杠；无尾斜杠 `.../g2-batch3` 目前 404（server.py 只对 `/blender-preview/` 根补斜杠，未对子目录做；无斜杠 302 可列下次维护窗口，避免在线房间时重启 gomoku）。

## 2. 本次 Batch3 交付与集成（E1–E4 全做，dev2 21 资产）

- **E1 背景 8**：`backgrounds/bg_{home,gomoku,llk,monopoly}_{day,night}.png` 1600×1000 → WebP **69–137KB/张（≤150KB）**；按 `body[data-view]` 日/夜；**只加载当前页当前主题 1 张**（逐页断言，不载其它页）；首页 3D 增量 **+408KB ≤550KB**，线上整页桌面 **3106KB** / 手机 **3049KB**（<3.4MB）；无 JS 回退旧 `wash-day.svg`；中央低对比，不遮内容（四页线上实拍确认）。
- **E2 头像 5**：`avatar_{fox,deer,squirrel,bird,bear}.webp` 192（12–13KB，≤20KB）；**deer→首页页脚**（替换 char-deer.svg）、**squirrel→音乐条左上**、**bird→语音浮窗右上**（旧 SVG 保留）；`avatar_fox` / `avatar_bear` 备用（分享/标题/空态/细节，不强行塞入）。
- **E3 char_fox**：`characters/fox-{day,night}.webp` 384×336 **31.7 / 30.9KB**（≤55KB）；日版作 `og:image` 分享图（含 og:title/description），不替换 Batch1 C hero；夜版备用/空态。
- **E4 favicon + UI**：`favicon_fox` → `favicon-32.png` 1.0KB + `favicon-180.png` 23.5KB（**PNG 合计 24.5KB ≤30KB**）+ `favicon-192.webp` 10.0KB + `favicon-512.webp` 31.0KB；`index.html` 用 32/192/180 + alternate 旧 svg；`web/favicon.svg` 保留。UI 5 件全部启用：`ui_deco_title`→首页标题月牙（仅首页，避免叠对局页背景灯笼/果树）、`ui_music_note`→音乐条标题左侧音符、`ui_voice_mic`→语音主按钮话筒（文字/aria/状态/静音按钮 SVG/语音逻辑保留）、`ui_loading_mushroom`→LLK/大富翁空容器加载态、`ui_panel_paper`→大富翁地产详情日间纸牌面板（夜间保持深色卡保证对比）。**只换图/背景，JS 功能/文案/id/逻辑未改**。
- **Batch3 候选落地**：
  - `property-card`（地契卡）**已启用**：大富翁购买面板背景（日/夜；夜间标题/价格/备注改暖白，UI/E2E/截图通过）。
  - `board-blank` **回退已启用**：完整网格盘加载失败时自动用 blank 盘 + Canvas 网格/外框/星位；`tests/test_board_fallback.py` 线上注入 **7 PASS**；正常路径仍用完整 C 棋盘。
  - Batch2 微调（night board 云纹降档 / `mono_house` 简化 / `token-black` 小狐）**未交付**，按要求保持上线版不变。
- 构建：`tests/build_blender_assets.py` **77 文件 / missing 0 / failed 0**（Batch1+2+3）；`tests/build_favicon.py` 生成 favicon；Batch3 报告/联系表/manifest/sha（137/137）/下采样/脚本已入仓（1600 原图与 blends 本机+远端留档，gitignored）。

## 3. 回归结果（全绿）

| 检查 | 结果 | 说明 |
|---|---|---|
| 线上 `test_forest_ui.py --base` | **316 PASS** | 原 228 + 84 Batch3 断言；桌面+手机、日/夜、背景只载当前页/主题、头像/装饰/favicon/话筒、property-card、blank fallback、CSP、375 |
| 线上 `test_e2e.py --base` | **66 PASS** | 三游戏全流程/悔棋/五连/提示消除/掷骰买地/轮次/刷新座位/移动端/无 console error；本次音乐亦成功缓冲 |
| 线上 `test_board_fallback.py --base` | **7 PASS** | 拦截完整盘 → blank + Canvas 网格；无其它错误 |
| `test_theme.py`（本地） | **47 PASS** | 严格自动主题/无按钮/无 `?theme=`/无 localStorage/跨阈值/刷新/无 JS 仍旧 wash-day |
| `test_g2_preview.py` | **35 PASS** | G2 Batch1 预览 |
| `test_blender_preview.py` | **34 PASS** | gallery 76 引用 / 70 PNG（三批入口） |
| `test_g2_batch2_preview.py` | **57 PASS** | G2 Batch2 预览 |
| `test_g2_batch3_preview.py` | **53 PASS** | G2 Batch3 预览（42 引用全 200；桌面/手机 24/24 图；无溢出/错误/外链） |
| API / 大富翁单元 | 130 / 63（早前基线） | 本轮未改服务端/规则逻辑 |

- 首页性能（线上 UI 实测）：桌面 52 资源 / **3106KB** / DCL 646ms / load 3477ms；手机 52 资源 / **3049KB** / DCL 2095ms / load 3181ms；均 <3.4MB；2D 基线 2698KB → 3D 增量桌面 **+408KB ≤550KB**；首页只加载 home 当前主题背景（不载 gomoku/llk/monopoly 背景）。
- 部署安全（见 §4）：未重启 gomoku；`web/index.html` 线上 sha `e689ceeb…` 与本地一致；game/g2-batch1/g2-batch2 预览 sha 前后不变；无根路径误落。

## 4. 部署 / 回滚 / 提交

- **Batch3 主站包**：`gomoku-c-batch3-20261218-145248.tar.gz`（2.6MB；sha256 `4974b16407aaca36238fc22d577905bac61e8f9278e9cef5b9e8febdaef5edd8`；96 条目全部 `web/` 前缀；含 index/app.js/assets，不含 preview/server.py）。
- **Batch3 预览包**：`g2-batch3-preview-20261218-150103.tar.gz`（9.83MB；sha256 `939cb39daf520ecc1690a308ea2e77f3f503e7aa1ab2faaa716a5a24af8ee358`；48 条目全部 `blender-preview/` 前缀）；staging 解压、只拷 preview、`GAME_INDEX_UNCHANGED` / `PREV_PREVIEWS_UNCHANGED`；旧 gallery 备份 `/opt/gomoku/blender-preview-index.bak-before-g2b3-20261218-150103`。
- **回滚链**：`/opt/gomoku/backup-web-before-batch3-20261218-145248.tar.gz`（→ Batch2 C 静态）→ `backup-web-before-batch2-20261218-1401.tar.gz`（→ Batch1 C）→ `backup-before-c-integration-20261218-082854.tar.gz`（sha `6913a096…`，→ 2D 全量）；tags `c-style-batch1-20261218`、`pre-c-integration-20261218`；旧 SVG/wash/favicon 均保留可回退。
- **提交（全部已 push，工作区干净）**：`115068f`（Batch3 全量收尾上线）、`1443894`（prep：board-blank/property-card/预案）、`b6e1b86`（测试/映射）、`6a2ff06` / `315d244` / `c605971` / `fdc1c3d` / `b5e4462`（Batch2 与预览）、`400accc` / `58c37e9` / `d49c698` / `8657c5f`（Batch1 与预览）。
- **截图**：`docs/screenshots/c-3d/batch1/`、`batch2/`、`batch3/`（各 16 张线上实拍：4 页×日/夜×1440×900/375 整页）；`docs/screenshots/live-20261218/`（gallery、G2 预览 mobile/desktop/cards）；旧 2D `docs/screenshots/forest/`；prep 实拍 `batch3-prep/`（blank 回退、property-card 试验）。
- **文档**：`BLENDER-INTEGRATION-MAP.md`（§9 Batch1、§10 预览、§11 预案、§12 事故、§13 Batch2、§14 Batch2 预览、§15 Batch3+收尾）、`FAIRYTALE-IMPLEMENTATION.md` §9.6–9.12、`BLENDER-BATCH3-PLAN.md`、`BLENDER-ASSET-SPEC.md`、`README`、`docs/design/blender-samples/README-PLATFORM.md`、三批预览页与总 gallery、Batch 报告/清单。

## 5. 剩余已知弱点（不阻断；按报告记录，不再改）

**Batch3（E）**
- `bg_home` 蝴蝶略小；`bg_gomoku` 纸灯造型偏蛋形、较朴素；日版纸面水彩颗粒/云纹可见（作为纸感）；llk/monopoly 中央完全留空、四角装饰丰富但不抢。
- 头像：鹿角偏细；松鼠尾尖略被右耳遮；鸟胸前留白略多。
- `char_fox` 左右留边 7.8–8.1%（贴近 8% 下限，略紧）；蝴蝶略大；夜版为备用。
- `deco_title` 叶枝左半被月牙遮、上下留白 26%；`panel_paper` 24px 细边丢失；其余 64px 清晰。
- `avatar_fox`/`avatar_bear` 当前备用；`char_fox` 日版作 OG 分享图、不替换 C hero（hero 自带场景更完整）；夜版备用。
- `ui_leaf_sprig/flower/mushroom/butterfly/raccoon_peek` 预案旧命名未渲染，已按实际交付 5 件映射启用；无需补。

**Batch2（已上线，保留现状）**
- 浣熊夜偏亮月色、内耳偏金；LLK 苹果/橘/柠檬高光块偏大、西瓜偏扁、桃似苹果、栗偏水滴；五子棋日盘斑块略明显；token 黑白均为兔脸徽；`mono_house` 32px 细节略密。
- `property-card` 已启用；`board-blank` 已启用回退；微调（night board 云纹降档、mono_house 简化、token-black 改小狐狸）**未做**，默认保持 Batch2 上线版。

**Batch1（已上线）**
- owl 上下留边 7.5%（略低于 8%）；bunny 夜版偏暖/高光略亮；`avatar_owl/bunny/raccoon` 备用（页头用立绘）。

**其它**
- 预览 URL 需带尾斜杠（无斜杠子目录 404 为已知小项，未为它重启服务）；音频实际出声依赖第三方外链（E2E 条件跳过属网络问题）；G2 预览未登录公开、noindex；dev2 已由 source StopDesktop 停机（Batch3 为最后一轮）。

## 6. 100% 收尾核对表
- [x] Batch1 门面（hero/三卡图标/owl/bunny；tag/备份）
- [x] Batch2 玩法元件（raccoon/LLK16/五子棋盘棋子/大富翁全套/盘底/地契卡/blank）
- [x] Batch3 氛围与细节（4 页背景/5 头像/char_fox/favicon/UI 5 件）
- [x] property-card 启用、board-blank 回退启用（注入测试）
- [x] 严格自动主题/无按钮/无手动入口；玩法/协议/语音/音乐/服务端未动
- [x] 线上回归：UI 316 / E2E 66 / theme 47 / board-fallback 7 / 预览 35+34+57+53
- [x] 首屏预算：首页线上 3106KB（桌面）/3049KB（手机）；3D 增量 +408KB；只载当前页当前主题背景
- [x] 预览：G2 Batch1/2/3 + gallery 全 200；Batch3 预览同加固流程上线
- [x] 截图：3 批 ×16 张线上实拍 + 预览实拍
- [x] 文档/README/报告/清单/回滚/提交全部同步；工作区干净
- [x] dev2 已 Stopped；Batch3 为最后一轮，无 Batch4

**游戏平台 C 水彩手绘 3D：100% 收尾完成。**


## 7. 音乐播放列表更新（2026-12-18 15:43，taskId `games-music-playlist-curate`）

> 收尾后 top 新需求：原 7 首偏 upbeat/Pop/Electronica/Rock（Happy Alley、Move Forward、Neon Laser Horizon、Surf Shimmy、Open Those Bright Eyes 等）与森林童话/水彩手账氛围不搭 → 重选为 **8 首森林童话向纯器乐**。**C 画面/主题/玩法/协议/语音/服务端均未动**；只改播放清单、展示文案与文档。

### 7.1 新曲目单（保留 2 首旧曲 + 6 首新选；共 22:24 / 49.65MB）
| # | 曲目 | 来源流派 | 时长 | BPM | 编制/情绪 | 体积 | 定位 |
|---|---|---|---|---|---|---|---|
| 1 | **Morning** | Contemporary | 2:33 | 60 | Classical Guitar, Harp, Flutes / Bright, Calming, Relaxed | 3.07MB | 森林晨光开场（保留首曲最轻，3.07MB） |
| 2 | **The Forest and the Trees** | Contemporary | 1:34 | 89 | Clarinet, Trombones, Glockenspiel, Flute / Bright, Relaxed | 3.77MB | 保留；木管+轻铜管，源站 nature/quietude |
| 3 | **Windswept** | Contemporary | 3:28 | 79 | Guitar, Strings / Calming, Relaxed | 8.34MB | 草坡微风（木吉他+弦乐） |
| 4 | **Enchanted Journey** | Contemporary | 4:30 | 62 | Harp solo / Bright, Calming, Mystical, Uplifting | 10.78MB | 竖琴幻想旅程 |
| 5 | **Melodie Victoria** | Soundtrack | 4:01 | 89 | Music Box / Bright, Calming, Mystical | 9.64MB | 八音盒小童话 |
| 6 | **Water Lily** | Soundtrack | 2:24 | 62 | Piano, Basses, Cellos / Relaxed, Calming | 4.61MB | 睡莲池小憩 |
| 7 | **Midnight Tale** | Soundtrack | 2:42 | 73 | Guitar, Lute / Calming, Relaxed | 6.47MB | 炉边夜话（暮色故事） |
| 8 | **Heartwarming** | Contemporary | 1:12 | 82 | Piano / Bouncy, Bright, Uplifting | 2.97MB | 保留；暖光钢琴收尾 |

- 全为纯器乐（无 voice/vocal/choir）；无鼓组/合成器/电吉他/电子/摇滚/强节奏；BPM 60–89；`genre` 仅 Contemporary / Soundtrack；筛选自 `pieces.json` 1,443 首（+ `genre.json` 24 流派映射）；详见 `web/MUSIC-CREDITS.md` §2–3。
- **真实数据核对**：`pieces.json` 200/881,512 字节；8 首 `title/filename/length/instruments/genre/bpm/feel` 精确匹配；**HEAD 全部 200**、Content-Length 与 `sizeBytes` 一致（3,068,475 / 3,772,033 / 8,335,980 / 10,784,428 / 9,642,235 / 4,612,305 / 6,466,790 / 2,971,312）；`Morning` Range 0-2047 → 206 + `49 44 33 02`（ID3v2），另 4 首 64KB Range 206；CC BY 4.0/署名/来源未变。
- 移除旧曲：Happy Alley（Pop/Bouncy）、Move Forward（Electronica）、Neon Laser Horizon（Grooving 160 BPM）、Surf Shimmy（Rock 170 BPM）、Open Those Bright Eyes（Bouncy Bright）；保留 Forest & Heartwarming。

### 7.2 代码/展示/文档改动（不改 music 逻辑/按钮/音效）
- `web/playlist.json`：8 首新单（字段结构不变，新增可选 `vibe`/`fit`；`sizeBytes` 为 HEAD 实际值，`sizeMB` 十进制两位）。
- `web/app.js`：仅展示层——`normalizeTrack` 额外保留 `length`；`updateMusicStatusLabel` 播放时第二行 `Kevin MacLeod · <mood> · <length>`；`updateTrackLabels` title 属性含 mood/length；`attemptPlay` 后立即刷新标签。**播放/暂停/下一首/音量/静音/看门狗/自动跳过/音效/按钮 id/aria/HTML 均未改**。
- `web/MUSIC-CREDITS.md` 全量重写（选曲方法/最终曲目/逐曲署名/HEAD 实测/风险/改动范围）；公开副本 `web/assets/MUSIC-CREDITS.md` → **https://wkeeli.cn/gomoku/assets/MUSIC-CREDITS.md**（200 text/markdown；根路径 `.md` 不在 server 白名单，故放 `/assets/`）。
- 测试：`tests/test_api.py` +4 项（8 首顺序/字段许可/情绪风格时长大小/保留 ≥5）；`tests/test_e2e.py` +2 项（首曲 Morning、音乐条显示作者·情绪·时长）；全部通过。
- 文档：`README.md` 音乐条目、本文件、`docs/FAIRYTALE-IMPLEMENTATION.md` §9.13、`docs/DESIGN-FAIRYTALE.md` §现音乐说明、`web/MUSIC-CREDITS.md`。

### 7.3 验证（15:39–15:44）
- **线上 playlist.json 200**（`?v=1539`）：8 首，首曲 `Morning`，mood 序列 calm, peaceful, relaxing, dreamy, whimsical, calm, warm, warm；**公开 credits 200 text/markdown**（11,656 字符）。
- **线上 UI 316 PASS**；**线上 E2E 68 PASS**（含「外链音频实际播放（currentTime > 0）」与「首曲 Morning / 音乐条显示 Kevin MacLeod · calm · 2:33」；本次源站恢复，未触发第三方跳过）；本地 API 全部通过（含新 4 项）；本地 E2E 67+1 跳过（15:25 源站慢，条件跳过）；theme 47；预览 G2 Batch1 35 / gallery 34 / G2 Batch2 57 / G2 Batch3 53 保持通过。
- **实际出声三态验证（线上 Playwright，15:42–15:43）**：桌面日间、桌面夜间（Clock 21:30）、手机 375 均点击播放成功：`readyState=4 / currentTime≈0.45–0.70s / paused=false`，title `Morning`，第二行 `Kevin MacLeod · calm · 2:33`；点下一首 title `The Forest and the Trees`；暂停 `paused=true`；无 console error。截图：`docs/screenshots/music-playlist/`（home-{desktop,night,mobile}-{idle,playing}.png + music-bar-{desktop,night,mobile}-{playing,next}.png）。
- **部署**：静态包 `gomoku-music-curate-20261218-153922.tar.gz`（sha256 `74895cb830b04acf494dfaf473fde53fed2a635d3d1e543f62c9db35acfcaabc`；`web/playlist.json`、`web/app.js`、`web/MUSIC-CREDITS.md`）+ credits/assets 副本；远端备份 `backup-music-before-curate-20261218-153922.tar.gz`；`GAME_INDEX_UNCHANGED` / `PREVIEW_UNCHANGED`；**未动 server.py、未重启 gomoku**；首页性能未变：桌面 52 资源/3108KB、手机 51/3050KB（mp3 不预加载，点击后才单曲请求）。
- **已知/第三方**：15:20–15:40 Incompetech 曾极慢（约 3–4KB/s，HEAD 10–20s），E2E 实际出声为条件断言；15:43 恢复后三态实播通过；de 源站慢时前端 watchdog 12s 自动跳过/静默降级，不阻塞棋局。8 首合计 49.65MB 比旧 23.87MB 大（竖琴/八音盒长曲），但 `preload="none"`、仅点击单曲请求、首屏不加载 mp3；若移动流量敏感可后续再选更短曲。`MUSIC-CREDITS.md` 根路径 404（server 显式白名单只暴露特定根文件，原已如此）；公开副本在 `/assets/MUSIC-CREDITS.md` 200。

**音乐更新完成；C 风格全量 100% 收尾状态不变。**


## 8. SFX 音效系统（2026-12-18 16:20，taskId `games-sfx-system`）

> top 新需求「游戏音效呢」：在既有背景音乐 + 语音聊天之外，新增一套与「水彩童话森林 / 八音盒 / 手作木质」一致的 **Web Audio API 实时合成 SFX**；**C 风格画面/主题/玩法/协议/语音/音乐/服务端** 均未动（仅展示层音效旁路 + 开关）。设计/事件表/验收/限制详见 [docs/SOUND-DESIGN.md](SOUND-DESIGN.md)。

### 8.1 实现
- `web/sfx.js`（约 15KB）：纯 Web Audio 合成（`sine`/`triangle` + ADSR / 频率滑落；木质短敲、八音盒、轻风铃、纸片轻点），**38 个音色**；`master gain 0.28`（0.2–0.35）；单音 30–340ms；同音效 **60ms 节流**；**首次 `pointerdown`/`keydown`/`click` 才创建/恢复 AudioContext**，处理 `suspended`；手势前 `play()` 静默 no-op；无 `AudioContext`/关闭/异常全部静默降级不报错；**0 音频文件、无外链、无 fetch、离线可用**。
- `web/assets/sfx.js`：与 `web/sfx.js` **字节一致的部署副本**（`server.py` 的 `/assets/` 白名单可读 → 无需重启 gomoku；`index.html` 引用 `assets/sfx.js`，在 llk/monopoly/app 之前 defer；`/sfx.js` 根路径当前 404 为 server 显式白名单原状，源文件仍是 `web/sfx.js`，两份 `cmp` 一致）。
- 开关：音乐条内静音按钮右侧 `#sfx-toggle`（喇叭 icon +「音效」；`aria-label="关闭音效"/"开启音效"`、`aria-pressed="true"/"false"`、title、`data-sfx-skip`）；默认开；`localStorage['gomoku:sfx:enabled']` = `'1'/'0'` 持久化；**与音乐静音（`gomoku:music:muted`）/音量/`<audio>`/语音完全独立**，可同时发声；桌面/对局页/375 不破版（`.music-btn--sfx` in `forest.css`）。
- 挂钩（只读语义旁路；不改规则/状态机/协议/文案/id）：
  * **全局**：`ui-click`（点击捕获，柔和按钮/卡片/页签；早于业务置 disabled）、`ui-pop`/`ui-close`（悔棋条幅/买地面板/地产详情）、`ui-turn`（轮到我了，五子棋/大富翁）、`llk-hint`/`ui-hint`（提示）、`ui-disabled`（禁用按钮 pointerdown）、`ui-error`（错误 toast）、`ui-toggle`。
  * **五子棋**：黑子 `gomoku-stone-black`（196→132Hz 木质“嗒”）/白子 `gomoku-stone-white`（262→174Hz，音高更高）——`onServerState` moves 增量；`gomoku-undo`；`gomoku-five`（winLine≥5）；`gomoku-win`/`gomoku-lose`/`gomoku-draw`（winner 首次出现）。
  * **连连看**：`llk-select`/`llk-deselect`；`llk-match`（**八音盒上行两音 659→988Hz**，服务器确认后）；`llk-fail`（异图案或 match API 失败）；`llk-hint`；`llk-combo`（2.2s 内连续消除）；`llk-clear`（全清 32 对）；`llk-win`/`llk-lose`。
  * **大富翁**：`mono-dice`（4 次滚动木敲 + 落定，由新日志 `掷出 d+d=d`）；`mono-move` + `mono-land`（位置变化）；`mono-buy`（购买）；`mono-rent`（租金/维修/税）；`mono-pass-go`（过起点）；`mono-build`/`mono-hotel`（建房/旅馆）；`mono-jail`/`mono-release`（监狱/出狱）；`mono-bankrupt`；`mono-win`/`mono-lose`；`mono-pass`（放弃购买）；买地/详情弹窗 `ui-pop`/`ui-close`。
- 测试：新增 `tests/test_sfx.py` **66 项**（AudioContext stub 记录 contexts/oscillator 频率/滑音/ADSR/gain；`GameSFX.play` 名称包装；开关持久化/独立；无 AudioContext 不报错；真实语义事件：五子棋黑/白不同音高/悔棋/连击/胜负、LLK 提示/选牌/上行两音/失败、大富翁掷骰/移动/买地；375；console 无错）——**本地 66 PASS、线上 66 PASS**。
- 回归：**线上 UI 316 PASS**（本地 316 PASS；含 CSP/无外链/375/音乐条不遮棋盘/首页性能）；**本地 E2E 68 PASS**（含音乐实际播放与买地成功）；**线上 E2E**：16:13 一次 66 PASS + 2 条件项跳过（外链音乐慢 + 随机落点非可购）；16:22 重跑 **67 PASS + 1 条件项跳过**（仅外链音乐 18s 未缓冲，买地 PASS；第三方源站慢属已知条件项，15:43 曾 68 PASS、本地 68 PASS）；`test_theme` 47（本地）；预览 G2 Batch1 35 / gallery 34 / G2 Batch2 57 / G2 Batch3 53 全 PASS。
- 真实 AudioContext 线上点击（无 stub）：桌面日/夜、375 手机；点 `#sfx-toggle` 开关、建房、切回——无 JS/console error、无失败请求、无横向溢出、LS 持久化正常；实拍 `docs/screenshots/sfx/live-*.png`。
- 性能：首页 +1 个同源 JS（15KB）；线上 UI 基线 桌面 **53 资源/3130KB**、手机 **52/3071KB**（仍 <3.4MB）；无 mp3 新增，首屏不加载音频。

### 8.2 部署/回滚
- 静态包 `gomoku-sfx-20261218-161218.tar.gz`（74,856B；sha256 `51c7da99f87cf73af2b7a6cbff63d9fe40392199b5264a0a9e215f5e100c9ed4`；7 条目全 `web/` 前缀：index/app.js/llk.js/monopoly.js/forest.css/sfx.js/assets/sfx.js）。
- 备份 `/opt/gomoku/backup-before-sfx-20261218-161218.tar.gz`（旧 6 文件）；解压校验 `PREVIEW_UNCHANGED`、`TITLE_OK`、`INDEX_SFX_OK`、`SFX_COPIES_IDENTICAL`；**未改 server.py、未重启 gomoku**；`web/index.html` 线上 sha **`9316c1a31f7e0386101c6bf137999a87e25aad2487e352c4e7240052a4c1122e`** 与本地一致；`/assets/sfx.js` 200 text/javascript；service active、health ok。
- 回滚：解 `backup-before-sfx-20261218-161218.tar.gz` 覆盖旧 6 文件即可；或移除 index 的 sfx 引用/按钮停用（独立模块，无数据迁移）；`web/sfx.js` 源文件保留。
- 文档/截图：`docs/SOUND-DESIGN.md`（音色/事件表/开关/许可=自制合成无版权/验收/限制）、`README` 音效条目与文件表、`FAIRYTALE-IMPLEMENTATION.md` §9.14、本文件 §8；`docs/screenshots/sfx/`（`sfx-home-day/night`、`sfx-music-bar-day/night`、`sfx-mobile-gomoku-on/off`、`live-home-day-sfx-on/off`、`live-home-mobile-sfx-on/off`、`live-gomoku-sfx-on`、`live-music-bar-sfx-on`，共 12 张）。
- 提交：`feat(sfx): Web Audio 自制童话森林音效系统 + 音乐条音效开关（38 音色/0 素材/60ms 节流/手势解锁）；test_sfx 66 PASS；UI 316 / E2E 68（本地）`；工作区干净，已 push。

### 8.3 已知限制（不阻断，详见 SOUND-DESIGN §8）
- 首次手势前不创建 AudioContext、不响；固定 master 0.28 无独立音效音量滑块（跟随系统音量）；无 Web Audio 环境静默降级；iOS 静音键/系统音量遵循系统；大富翁部分音效由中文日志关键词驱动（改文案需同步 `monoLogSfx`）；观战公共事件会响、`ui-turn` 仅自己回合；同一状态多事件可能低音量叠响（可关开关/同类 60ms 节流）；`/sfx.js` 根路径 404（页面用 `/assets/sfx.js`，无重启）；`ui-hint` 为预留通用提示；无音频素材故无版权/许可问题，BGM CC BY 4.0/语音未变。

**SFX 系统上线完成；C 风格全量 100% 收尾 + 音乐重选 + SFX 均已完成。**


---

## E1 上线主站（2026-12-19 18:50–18:53 · `games-e1-go-live`）

- **E1 新首页已上线 https://wkeeli.cn/gomoku/**（第 3 代晨露绘本；桌面日/夜 9×9、手机 4:5 精修 + 独立 AI 夜版；旧 C 回退 `?legacy=1`；正常无预览牌）。
- 备份 `backup-web-before-e1-20261219-185026.tar.gz`（dev `/opt/gomoku/`，100,365,734B，sha256 `f246bcdb…`）；旧 index sha `9316c1a3…` → **新 index sha `60fc1cef22323f263db0aa77999624417c10c11e0afd98f2506fbd92dacdfb40`**；title「联机小游戏」；gomoku MainPID 56740 / NRestarts 0（未重启）；未改 server/玩法/协议/Caddy。
- 新增 `web/assets/e1/`（hero-e1.css/js + 首页图/夜图/手机日/手机夜 + Noto 子集 + 纸纹）；HTML 加 AI 说明（桌面页脚；手机隐藏防音乐条重叠）与 `?legacy=1` 回退。
- 可选补全：桌面夜 9×9 叠线 ✅；手机独立 AI 夜版 ✅（1 请求/4 张）；手机日棋盘 9×9 未做（仍约 10×10，已知遗留）。
- 回归：1440/1280/375 日/夜 0 error/无溢出；三游戏创建→`?room=`→返回大厅、无效房号 toast、音乐/音效/语音节点、旧 C 回退全部通过；首屏 日 2756KB / 夜 3087KB / 手机 2431/2382KB（≤3.4MB）。截图 `docs/screenshots/e1-live/`；详报 `docs/art-direction-v2/hero/v03-ai/integration/E1-GO-LIVE.md`。
