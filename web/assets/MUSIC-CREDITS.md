# 背景音乐版权、选曲说明与实测记录（森林童话 · 手账绘本版）

> 适用页面：联机小游戏（`https://wkeeli.cn/gomoku/`），背景音乐清单：`web/playlist.json`。  
> 本轮（2026-12-18）把原先 7 首偏 upbeat / Pop / Electronica / Rock 的曲目，换成 **8 首贴合「童话森林 · 水彩手绘 3D · 手账绘本」** 的纯器乐曲；保留 2 首契合旧曲（The Forest and the Trees、Heartwarming），其余 5 首全部更换。  
> **所有曲目仍为 incompetech.com 外链播放**：不下载 mp3 入库、不转存、不改码；浏览器在用户点击播放后直接请求源站。**许可证保持 CC BY 4.0 不变**。
>
> **本文件公开副本**：<https://wkeeli.cn/gomoku/assets/MUSIC-CREDITS.md>（与 `web/MUSIC-CREDITS.md` 同源；主站根路径不暴露 `.md`，故同步一份到 `/assets/` 白名单下，便于公开查阅）。

## 1. 来源与许可证

- 曲库/作者：**Incompetech — Kevin MacLeod**，<https://incompetech.com>
- 许可证：**Creative Commons Attribution 4.0（CC BY 4.0）**，全文 <https://creativecommons.org/licenses/by/4.0/>
- 官方署名生成/许可说明：<https://incompetech.com/music/royalty-free/licenses/>
- 官方机器可读说明：<https://incompetech.com/llms.txt>

### 本次核对用到的源站数据（2026-12-18 15:20–15:32，Asia/Shanghai）

| 用途 | URL | 访问结果 |
| --- | --- | --- |
| 全量曲目数据（title / filename / length / instruments / genre / bpm / feel / description） | <https://incompetech.com/music/royalty-free/pieces.json> | **200**，881,512 字节，**1,443 首** |
| 流派 id → 名称映射（24 个流派） | <https://incompetech.com/music/royalty-free/genre.json> | **200**，855 字节 |
| 曲目页面（人工试听/检索） | <https://incompetech.com/music/royalty-free/music.html> | 200，由 `pieces.json` 驱动 |

直链规则：`https://incompetech.com/music/royalty-free/mp3-royaltyfree/` + `pieces.json` 的 `filename`（空格编码为 `%20`，大小写保持原样）。

### 官方署名格式

```text
"Track Title"
Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0
https://creativecommons.org/licenses/by/4.0/
```

## 2. 选曲方法与筛选条件

从 `pieces.json` 当前 **1,443 首**中按以下条件筛选（脚本读取真实 `title / filename / length / instruments / genre / bpm / feel / description`）：

1. **情绪**：`feel` 含 Calming / Relaxed / Bright / Mystical / Uplifting / Bouncy 等，优先 calm / warm / whimsical / peaceful / dreamy / relaxing；排除 Dark / Somber / Eerie / Suspense / Action / Aggressive / Epic / Driving / Intense / Horror / Grooving 等过丧、紧张、强律动标签。
2. **流派**：只从 **Contemporary / Soundtrack** 中选（对应 Piano / Harp / Music Box / Acoustic Guitar / Flute / Light Strings 等编制）；**排除 Electronica / Rock / Pop / Disco / Funk / Latin / Jazz / Urban / Horror** 等。
3. **编制**：逐首核对 `instruments`，**无 voice/vocal/singer/choir**；排除鼓组/打击乐/合成器/电吉他/管风琴/铜管主导/高 BPM（>100）的曲目。最终 8 首的乐器为古典吉他、竖琴、长笛、单簧管、钟琴、轻铜管、木吉他、弦乐、八音盒、钢琴、低音/大提琴、鲁特琴；BPM **60–89**。
4. **时长/可听性**：1:12–4:30，无超长冥想曲；旋律清晰、可循环、不抢对局；避免太吵/太丧/过于空灵。
5. **真实数据核对**：每首 `title / filename / length / instruments / genre / bpm / feel` 取自 `pieces.json`；每首 URL 做 **HEAD 200 + Content-Length** 核对；抽查 Range 206 + `ID3` 首字节；`sizeBytes` 用 HEAD 实际 `Content-Length`，`sizeMB` = 字节/1e6 保留两位。
6. **保留的旧曲**：`The Forest and the Trees`（源站描述就是 nature/quietude/woodland）、`Heartwarming`（温暖钢琴短曲）；其余 5 首旧曲 `Happy Alley`（Pop/Bouncy）、`Move Forward`（Electronica）、`Neon Laser Horizon`（Contemporary/Grooving 160 BPM）、`Surf Shimmy`（Rock 170 BPM）、`Open Those Bright Eyes`（Bouncy Bright）因风格不匹配全部换掉。

## 3. 最终曲目单（`web/playlist.json`，按播放顺序）

播放弧线：**晨光开场 → 林间漫步 → 草坡微风 → 竖琴幻想 → 八音盒小童话 → 睡莲池小憩 → 炉边夜话 → 暖光收尾**。

| # | 曲名 | 流派 | 时长 | BPM | 乐器 | 情绪（源站 feel） | 体积（HEAD） | 手账定位 / 为何合适 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Morning** | Contemporary | 2:33 | 60 | Classical Guitar, Harp, Flutes | Bright, Calming, Relaxed | 3.07 MB | **森林晨光**：木吉他+竖琴+长笛，源站“calm, beautiful, renewing mornings”；最轻（3.07MB）且 60 BPM，适合作为点击播放的第一首。 |
| 2 | **The Forest and the Trees** | Contemporary | 1:34 | 89 | Clarinet, Trombones, Glockenspiel, Flute | Bright, Relaxed | 3.77 MB | **保留**：单簧管/长笛/钟琴与轻铜管，源站“nature, acceptance, quietude”；最直白的森林主题。 |
| 3 | **Windswept** | Contemporary | 3:28 | 79 | Guitar, Strings | Calming, Relaxed | 8.34 MB | **草坡微风**：木吉他开场、弦乐缓起，源站“scenic outdoors / story denouement”；手账翻页般的开阔感。 |
| 4 | **Enchanted Journey** | Contemporary | 4:30 | 62 | Harp（竖琴独奏） | Bright, Calming, Mystical, Uplifting | 10.78 MB | **竖琴幻想**：62 BPM 竖琴独奏分节，亮而不躁；中段“走进魔法森林”的幻想核心。 |
| 5 | **Melodie Victoria** | Soundtrack | 4:01 | 89 | Music Box（八音盒） | Bright, Calming, Mystical | 9.64 MB | **八音盒小童话**：源站称 ragtime-like music box，带一点俏皮但不强节奏；童话/手账气质的点睛。 |
| 6 | **Water Lily** | Soundtrack | 2:24 | 62 | Piano, Basses, Cellos | Relaxed, Calming | 4.61 MB | **睡莲池小憩**：钢琴+低音/大提琴，源站“Simple and elegant”；给中后段降速，像小水洼/睡莲池。 |
| 7 | **Midnight Tale** | Soundtrack | 2:42 | 73 | Guitar, Lute | Calming, Relaxed | 6.47 MB | **炉边夜话**：吉他+鲁特琴，源站“Gather 'round the tavern's fire and I will share a tale”；暮色讲故事，温暖不阴森。 |
| 8 | **Heartwarming** | Contemporary | 1:12 | 82 | Piano | Bouncy, Bright, Uplifting | 2.97 MB | **保留·暖光收尾**：温暖钢琴短曲（1:12），旋律重复易记，像合上绘本前的暖光。 |

- **合计：8 首 / 22 分 24 秒 / 49,653,558 字节 ≈ 49.65 MB**（十进制；47.35 MiB）。
- 单曲 **2.97–10.78 MB**；首曲 3.07 MB。相比旧单 7 首 23.87 MB 更大（新增竖琴/八音盒等长曲），但仍是**点击后单曲按需请求**（`<audio preload="none">`、只设 `src`，不预加载），不会增加首屏流量。
- **全部为纯器乐**：上述 8 首 `instruments` 均无 voice/vocal/singer/choir；无鼓组/合成器/电吉他/电子/摇滚/强节奏。
- 注意：`Midnight Tale`（Soundtrack）与 `Melodie Victoria`/`Water Lily` 是源站 Soundtrack 分类，不是电子/影视大编制；`The Forest and the Trees` 含 Trombones，但源站描述为“soft brass chords”，实际听感轻柔。

### 完整直链（与 `playlist.json` 一致）

```text
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Morning.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Forest%20and%20the%20Trees.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Windswept.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Enchanted%20Journey.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Melodie%20Victoria.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Water%20Lily.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Midnight%20Tale.mp3
https://incompetech.com/music/royalty-free/mp3-royaltyfree/Heartwarming.mp3
```

## 4. 逐曲署名（页面/版权页可直接用）

1. Music: “Morning” — Kevin MacLeod (incompetech.com), CC BY 4.0
2. Music: “The Forest and the Trees” — Kevin MacLeod (incompetech.com), CC BY 4.0
3. Music: “Windswept” — Kevin MacLeod (incompetech.com), CC BY 4.0
4. Music: “Enchanted Journey” — Kevin MacLeod (incompetech.com), CC BY 4.0
5. Music: “Melodie Victoria” — Kevin MacLeod (incompetech.com), CC BY 4.0
6. Music: “Water Lily” — Kevin MacLeod (incompetech.com), CC BY 4.0
7. Music: “Midnight Tale” — Kevin MacLeod (incompetech.com), CC BY 4.0
8. Music: “Heartwarming” — Kevin MacLeod (incompetech.com), CC BY 4.0

许可证链接统一为 <https://creativecommons.org/licenses/by/4.0/>。

一次性完整署名块：

```text
"Morning", "The Forest and the Trees", "Windswept", "Enchanted Journey",
"Melodie Victoria", "Water Lily", "Midnight Tale", "Heartwarming"
Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0
https://creativecommons.org/licenses/by/4.0/
```

## 5. 源站真实数据与可访问性核对（2026-12-18 15:20–15:40）

### 5.1 数据来源核对

- `pieces.json` 当前 1,443 首；逐首按完整标题精确匹配 8 首，核对 `filename / length / instruments / genre / bpm / feel / description`。
- 流派 id→名称用 `genre.json` 映射：`5 → Contemporary`、`22 → Soundtrack`；其余 22 个流派未选。
- 时长统一由 `pieces.json` 的 `HH:MM:SS` 转为 `M:SS` 写入 `playlist.json`（如 `00:02:33 → 2:33`）。
- 曲名、URL、文件名大小写逐一核对一致；空格 `%20` 编码；无重名冲突。

### 5.2 HEAD 200 + 真实大小（全部 8 首）

| # | 曲名 | HEAD | Content-Type | Content-Length（= sizeBytes） | Accept-Ranges |
| --- | --- | --- | --- | --- | --- |
| 1 | Morning | **200** | application/octet-stream | 3,068,475 | bytes |
| 2 | The Forest and the Trees | **200** | application/octet-stream | 3,772,033 | bytes |
| 3 | Windswept | **200** | application/octet-stream | 8,335,980 | bytes |
| 4 | Enchanted Journey | **200** | application/octet-stream | 10,784,428 | bytes |
| 5 | Melodie Victoria | **200** | application/octet-stream | 9,642,235 | bytes |
| 6 | Water Lily | **200** | application/octet-stream | 4,612,305 | bytes |
| 7 | Midnight Tale | **200** | application/octet-stream | 6,466,790 | bytes |
| 8 | Heartwarming | **200** | application/octet-stream | 2,971,312 | bytes |

- HEAD 请求带 Chrome UA + `Referer: https://wkeeli.cn/gomoku/`（验证无防盗链拦截）；`Content-Type: application/octet-stream`（浏览器按 MP3 嗅探播放）；`Accept-Ranges: bytes`。
- Range 抽查：`Morning` `Range: bytes=0-2047` → **206**、2,048 字节、`Content-Range` 可用、首 4 字节 `49 44 33 02`（ID3v2 MP3）；另抽查 `Heartwarming / The Forest and the Trees / Water Lily / Melodie Victoria` 的 64KB Range 均 **206 application/octet-stream**。
- **第三方速度提示**：2026-12-18 15:20–15:40 期间 Incompetech 源站较慢（HEAD 约 10–20s、Range 实测约 3–4 KB/s；早前 15:00 前后曾正常缓冲）。外链音频实际出声依赖第三方网络；前端保留 12s watchdog，加载慢会自动跳到下一首/静默降级，不阻塞棋局。**已至少验证 206/ID3/浏览器请求；若线上首次试听因源站慢未出声，请稍后重试或换曲。**
- **线上实际播放验证（15:43，源站恢复后）**：线上 `test_e2e` **68 PASS**，包含「外链音频实际播放（currentTime > 0）」与「首曲 Morning / 音乐条显示 Kevin MacLeod · calm · 2:33」；另用 Playwright 在线上分别验证 **桌面日间、桌面夜间（Clock 21:30）、手机 375** 三态：点击播放后 `readyState=4 / currentTime≈0.45–0.70s / paused=false`，切下一首 `The Forest and the Trees` 正常、暂停 `paused=true`、无 console error；实拍见 `docs/screenshots/music-playlist/`。
- 源站历史响应观察：`Cache-Control: no-cache, no-store, must-revalidate`、`Content-Disposition: attachment`、无 `Access-Control-Allow-Origin`；浏览器 `<audio src>` 直接播放（不走 fetch），不加 `crossorigin`。

### 5.3 页面音乐条显示（只改展示，不改播放逻辑）

- 曲名：`#music-title` 随曲目显示（`Morning` → 点“下一首” `The Forest and the Trees` …），悬停 `title` 为 `曲名 · Kevin MacLeod · mood · 时长`。
- 第二行：播放时显示 **`Kevin MacLeod · <mood> · <length>`**（如 `Kevin MacLeod · calm · 2:33`）；暂停/未播放仍显示原有「点击播放 / 点击继续播放」提示。
- `normalizeTrack` 仅额外保留 `length`（`mood` 原已保留）；`updateMusicStatusLabel` 第二行拼接 mood/length；**播放/暂停/下一首/音量/静音/自动跳过/音效/按钮/短路逻辑均未改**；没有改 HTML 结构、按钮 id/aria、语音或服务端。
- 页面 `CC BY 4.0` 链接仍在音乐条上，点击到 <https://creativecommons.org/licenses/by/4.0/>；`title`/`aria-label` 带“音乐：Kevin MacLeod · CC BY 4.0”。

## 6. 风险与前端降级说明

1. **单点外部依赖**：仍只用 `incompetech.com`。源站不可用/被网络阻断/限速时，`<audio>` 触发 error/stalled，前端捕获后静默降级（failures 达曲目数后禁用音乐条），不阻塞棋局、不反复打满网络。
2. **缓存与流量**：源站 `Cache-Control: no-cache, no-store`，无法强缓存；本轮 8 首合计 49.65 MB、单曲 2.97–10.78 MB，较旧单更大；但 `preload="none"`、仅用户点击后按曲目单曲请求，**首屏不加载 mp3**；移动网络下若在乎流量，可后续再挑更短曲（不改变当前体验）。
3. **源站慢/不稳定**：2026-12-18 15:20–15:40 实测源站明显变慢（约 3–4 KB/s），E2E 的「实际出声」为条件断言，网络慢时跳过而非站点功能失败；`test_e2e` 仍校验控件、切歌、音量、暂停、无 console error。第三方的 Range/HEAD 均 200/206，URL 本身可用。
4. **响应头兼容性**：`application/octet-stream` + `Content-Disposition: attachment` 不影响 `<audio>` 播放（206 实测）；无 CORS，故不能用 fetch+WebAudio，必须 `<audio src>`。
5. **自动播放策略**：默认关闭，用户点击后播放；`play()` reject 已由原逻辑处理。
6. **URL 稳定性**：曲名/文件名取自当前 `pieces.json`；未来源站改名/404 时前端自动跳过坏曲，需重新校对 `playlist.json`；空格 `%20`、大小写保持。
7. **许可合规**：保留第 4 节署名；mp3 不进仓库、不转存；CC BY 4.0 不变；不得移除音乐条 `CC BY 4.0` 链接/署名。

## 7. 文件改动范围（本轮 `games-music-playlist-curate`）

- `web/playlist.json`：8 首新曲单（含 `vibe` / `fit` 可选字段，其余字段结构与旧单一致：title, artist, url, license, licenseUrl, source, mood, genre, length, sizeBytes, sizeMB）。
- `web/MUSIC-CREDITS.md`：本文件（全量重写）。
- `web/assets/MUSIC-CREDITS.md`：本文件的公开副本（同一内容；`/assets/` 白名单可读，线上 `/assets/MUSIC-CREDITS.md` 返回 200 text/markdown）。
- `web/app.js`：仅展示层——`normalizeTrack` 保留 `length`；`updateMusicStatusLabel` 播放时第二行显示 `作者 · 情绪 · 时长`；`updateTrackLabels` title 属性附带 mood/length；`attemptPlay` 后立即刷新标签。**未改播放/切歌/音量/静音/看门狗/音效/按钮/HTML/语音/服务端**。
- `tests/test_api.py`：新增 4 项播放列表断言（8 首顺序、字段/许可、情绪/风格/大小/时长、≥5 旧断言保留）。
- `tests/test_e2e.py`：新增 2 项（首曲 Morning、音乐条显示 作者·情绪·时长）；原音乐/切歌/音量/暂停断言保留。
- 文档：`docs/FINAL-CLOSEOUT.md`（追加音乐更新记录）、`README.md`、`docs/FAIRYTALE-IMPLEMENTATION.md` 相关说明。
- 部署：静态 `web/playlist.json`、`web/app.js`、`web/MUSIC-CREDITS.md`（与既有 `web/` 前缀安全包）；**未动 server.py、未重启 gomoku、未动预览页**；截图见 `docs/screenshots/music-playlist/`。
- 验证：线上 UI **316 PASS**（桌面 52 资源/3108KB、手机 51/3050KB）；线上 E2E **68 PASS**（含实际出声 / 新曲名 / 作者·情绪·时长显示；原 66 项 + 新 2 项）；本地 API 全部通过（原 130 项 + 新增 4 项播放列表断言）；theme **47 PASS**；预览 G2 Batch1 35 / gallery 34 / G2 Batch2 57 / G2 Batch3 53 均保持通过。截图 `docs/screenshots/music-playlist/`（日/夜/手机 home + 音乐条 playing/next 特写）。
