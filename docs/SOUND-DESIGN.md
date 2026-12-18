# 游戏音效系统设计（SFX · 水彩童话森林 / 八音盒 / 手作木质）

> taskId：`games-sfx-system`（2026-12-18 16:01–16:20）  
> 范围：给「联机小游戏」补齐 **Web Audio API 实时合成游戏音效**（保留既有背景音乐 + 语音聊天）；不改玩法/规则/状态机/协议/文案/按钮 id；不改既有音乐 `<audio>` 与语音 WebRTC 逻辑。  
> 结论：**已上线** `https://wkeeli.cn/gomoku/`；`#sfx-toggle` 在音乐条内，默认开、可持久关闭、与音乐静音独立；全部音效为运行时合成，**0 音频文件、无外链、无版权/许可问题**。

## 1. 设计目标与原则

- **气质统一**：与 C 水彩手绘 3D / 手账绘本 / 森林童话一致——八音盒（sine+triangle 高音）、木质短敲（triangle 低音 + 快速下滑）、轻风铃（高音 sine）、纸片/轻点（极短 triangle）。
- **不吵**：`master gain = 0.28`（低，0.2–0.35 区间）；单音峰值 ≤ 0.34；单音/单次 30–340ms 级别；同音效 **60ms 节流**；不在页面加载/重连/纯刷新时响；只在语义事件发生时响。
- **零素材**：`web/sfx.js` 纯 Web Audio API 合成，无 mp3/wav/ogg、无下载、无 fetch、无 `new Audio`、无外链；离线可用；与 BGM 外链音乐互不依赖。
- **用户手势解锁**：首次 `pointerdown` / `keydown` / `click` 才创建 `AudioContext` 并 `resume()`（处理 suspended）；手势前 `GameSFX.play()` 静默 no-op（不触发浏览器 autoplay 警告）。
- **与 BGM/语音独立**：不触碰 `<audio id="music-audio">`、`window.VOICE`、WebRTC；两者可在同一时间发声；音效开关不改变音乐静音/音量，音乐静音也不改变音效开关。
- **可降级**：无 `AudioContext`（旧浏览器/被策略禁用）、隐私模式 localStorage 不可用、合成抛错——全部静默失败/默认开，不阻塞游戏、不产生 console 错误。

## 2. 文件与加载

| 文件 | 作用 |
|---|---|
| `web/sfx.js` | **源文件**（约 15KB）：音色库、ADSR/滑音合成、节流、手势解锁、全局事件委托、`#sfx-toggle` 维护、`window.GameSFX` API |
| `web/assets/sfx.js` | 与 `web/sfx.js` **字节一致的部署副本**（`server.py` 的 `/assets/` 白名单可读，立即生效，无需重启 gomoku；`/sfx.js` 不在当前进程白名单，故页面从 `/assets/sfx.js` 加载；见 §8） |
| `web/index.html` | `assets/sfx.js` defer（在 llk/monopoly/app 之前）；音乐条内新增 `#sfx-toggle`（喇叭 icon + 「音效」；`aria-pressed="true"`、`aria-label="关闭音效"`、`title`、`data-sfx-skip`） |
| `web/forest.css` | `.music-btn--sfx` 样式（胶囊按钮/开/关 icon 切换/移动端缩窄/焦点沿用 `.music-btn:focus-visible`） |
| `web/app.js` | 只加 `sfx()` 调用：错误 toast、`onServerState` 的轮到/落子/五连/胜负/悔棋、`updateUndoBanner` 开合 |
| `web/llk.js` | 只加 `sfx()` 调用：选牌/取消/配对成功/失败/提示/连击/清盘/胜负 |
| `web/monopoly.js` | 只加 `sfx()` 调用：骰子/移动落格/买地/租金/过起点/建房/旅馆/监狱/出狱/破产/胜负/买地与详情弹窗开合（由新日志与状态差异映射） |
| `tests/test_sfx.py` | AudioContext stub 自测（66 项；见 §6） |
| `docs/screenshots/sfx/` | 线上/本地实拍（音乐条 on/off、日/夜、375 游戏页、真实 AudioContext 实拍） |

**加载顺序**：`index.html` → `theme-init.js` → `assets/sfx.js`（defer）→ `llk.js` → `monopoly.js` → `voice.js` → `app.js`。`sfx.js` 在 `DOMContentLoaded`（或 defer 执行时）绑定开关与全局委托；业务模块只通过 `window.GameSFX.play(name, opts)` 调用，未加载/关闭/无 AudioContext 均 no-op。

## 3. 音色设计（ADSR / 合成基元）

- 每个音 = 1 个 `OscillatorNode`（`sine` 或 `triangle`）+ 1 个 `GainNode`，接到共享 `masterGain`（`0.28`）→ `destination`。
- 包络：`gain.setValueAtTime(0.0001, t)` → `linearRampToValueAtTime(vol, t+attack)` → `exponentialRampToValueAtTime(0.0001, t+attack+decay)`；attack 3–12ms，decay 覆盖余下时长；无爆音。
- 木质短敲：`triangle` 低音 + `exponentialRampToValueAtTime` 下滑（如 196→132Hz / 262→174Hz / 140→100Hz），叠加一个极短高次 sine 瞬态（520/700/560Hz）模拟木槌碰触。
- 八音盒：高频 `sine` 主音 + 低 8 度 `triangle` 泛音，短 attack、清脆 decay；上行两音（659→988Hz）用于配对成功；4 音上行用于胜利/清盘/买地/暖场。
- 轻风铃：高音 sine 2–4 音错开 50–90ms（1319/1568/1976/2637Hz），低音量；用于五连/提示/轮到/过起点。
- 纸片/轻点：极短 triangle（40–60ms）或低音 sine；用于按钮、选牌、禁用、错误。
- 全部音高/时长/音量在 `web/sfx.js` 的 `sounds` 表中；共 **38 个音色**；`GameSFX.names` 可列出。`ui-hint` 为通用提示预留（可 `GameSFX.play('ui-hint')`），当前 LLK 用 `llk-hint`。

## 4. 事件表（语义挂钩，不改规则）

> 挂钩点均为「状态更新 / 日志新增 / 用户操作完成」的只读旁路；不改变 state、协议、按钮、文案、id。音效异常全部 `try/catch` 忽略。

### 4.1 全局

| 事件 | 触发/挂钩 | 音效 | 音色 / 时长 |
|---|---|---|---|
| 按钮/卡片/页签（柔和） | `sfx.js` 全局 **click 捕获**（早于业务把按钮置 disabled）；`button, a.fh-card, .fh-card, [role=tab], .fh-btn`；排除 `#music-bar`、`#voice-root`、`.llk-tile`、`.mono-tile`、`#board`、`#sfx-toggle`、`[data-sfx-skip]` | `ui-click` | 660Hz triangle 55ms + 990Hz sine 45ms |
| 弹窗/条幅开 | 五子棋悔棋条幅出现；大富翁买地面板出现；地产详情打开 | `ui-pop` | 440→660Hz sine 110/140ms |
| 弹窗/条幅关 | 悔棋条幅消失；买地面板关闭；地产详情关闭 | `ui-close` | 660→440Hz sine 100/120ms |
| 轮到你了 | `app.onServerState`：`state.turn === app.color` 且 `previous.turn` 存在且不同（五子棋/大富翁；观战/首次进入/重连不响） | `ui-turn` | 784/988/1175Hz 三音风铃 220–240ms |
| 提示 | LLK 提示接口成功 `showHint()`（`llk-hint`）；通用 `ui-hint` 预留 | `llk-hint` | 880→1319Hz 风铃 160/200ms |
| 禁用 | 全局 `pointerdown` 命中 `button:disabled` / `[aria-disabled=true]` | `ui-disabled` | 150/110Hz 低轻点 60ms |
| 错误 | `app.toast(..., 'error')`（API 失败/非法操作等） | `ui-error` | 233→185Hz 下行 110/140ms |
| 音效开关 | 点 `#sfx-toggle` | `ui-toggle` | 720→960Hz 轻点 50ms |

### 4.2 五子棋

| 事件 | 触发/挂钩 | 音效 | 音色 / 时长 |
|---|---|---|---|
| 落黑子 | `app.onServerState` 的 `moves` 增量且 `lastMove` 出现；`moveColor===1`（从 `lastMove.color` 或棋盘推导）；双端都响 | `gomoku-stone-black` | triangle 196→132Hz 75ms（木质“嗒”）+ 520Hz 瞬态 30ms |
| 落白子 | 同上，`moveColor===2` | `gomoku-stone-white` | triangle **262→174Hz** 75ms（更高更亮）+ 700Hz 瞬态 30ms |
| 悔棋成功 | `onServerState` 中 `previous.undoRequest && !state.undoRequest && state.moves < previous.moves`（原「已悔棋」toast 旁） | `gomoku-undo` | 330→262Hz + 247Hz，纸片/木片两音 100/140ms |
| 五连 | winner 首次出现且 `winLine.length >= 5` | `gomoku-five` | 1319/1568/1976/2637Hz 四音上行风铃 200–240ms |
| 胜利 | winner 首次出现且（自己赢；观战视为 win） | `gomoku-win` | 523/659/784/1047Hz 四音八音盒上行 200–320ms（延迟 180ms 接在五连后） |
| 失败 | winner 首次出现且（自己输） | `gomoku-lose` | 392/330/262Hz 三音柔和下行 220–340ms（延迟 100ms） |
| 平局 | winner 首次出现且 `winner===3` | `gomoku-draw` | 440/392Hz 两音中性 200/240ms |

> 重连/刷新/新局重置不会误响落子或胜负（`previous` 必须存在且 moves/winner 有真实变化）。

### 4.3 连连看

| 事件 | 触发/挂钩 | 音效 | 音色 / 时长 |
|---|---|---|---|
| 选牌 | `onTileClick` 首次选中/重选 | `llk-select` | 520→440Hz triangle 45ms + 880Hz sine 35ms |
| 取消选中 | 再点同一张 | `llk-deselect` | 392Hz triangle 45ms |
| 配对成功 | `render` 中 `model.pending && pendingSucceeded(state)`（服务器确认） | `llk-match` | **八音盒上行两音**：659Hz sine 160ms → 988Hz sine 220ms（+triangle 泛音 200ms） |
| 配对失败 | 图案不同（info toast 旁）；或 `submitMatch` API 失败（error toast 旁） | `llk-fail` | 220→175Hz 下行 110/140ms |
| 提示 | `showHint()` | `llk-hint` | 880→1319Hz 两音风铃 160/200ms |
| 连击 | 我方 `cleared` 增加，且距上次自己消除 `< 2.2s` | `llk-combo` | 988/1175/1568Hz 3 音八音盒短花式 120/160ms |
| 清盘 | 我方 `cleared >= size*size/2`（32 对全清） | `llk-clear` | 659/784/988/1319Hz 4 音上行 180–280ms |
| 胜利/失败 | winner 首次出现（`previous` 存在）：自己先清空→win；对手→lose；观战→win | `llk-win` / `llk-lose` | 4 音上行 / 3 音下行 180–340ms |

### 4.4 大富翁

| 事件 | 触发/挂钩 | 音效 | 音色 / 时长 |
|---|---|---|---|
| 掷骰（滚动+落定） | `renderLog` 新日志含 `掷出 d + d = d`（`monoLogSfx`） | `mono-dice` | 240/300/210/330Hz 木质滚动短敲（间隔 90/90/100ms，各 50–60ms）→ 440ms 时 150→105Hz 落定木敲 90ms + 420Hz 轻点 |
| 移动/落格 | `render` 中 `pos.black/white` 变化（非新局重置） | `mono-move` + `mono-land`(delay .18s) | 196→160Hz / 220→180Hz 木质脚步两敲 70ms；落格 180→120Hz 80ms + 480Hz 轻点 |
| 买地成功 | 新日志 `购买「`（排除「可购买」「放弃购买」） | `mono-buy` | 523/659/988/1319Hz 4 音上行（音乐盒/金币）140–240ms |
| 付租/付款 | 新日志 `支付…租金`（或房屋维修费/缴税） | `mono-rent` | 330→262Hz + 247→196Hz 下行两音 90/120ms |
| 经过/落在/回到起点 | 新日志 `经过起点|落在起点|回到起点` | `mono-pass-go` | 784/988/1319Hz 上行三音 150–240ms |
| 建房 | 新日志 `建造 N 栋房屋` | `mono-build` | 140→100Hz 木槌 75ms + 560Hz 瞬态 + 523/659Hz 两音 |
| 旅馆 | 新日志 `建造旅馆` | `mono-hotel` | 木槌 140→100Hz + 659/784/988/1319Hz 四音上行 |
| 进监狱 | 新日志 `被送进监狱|送进监狱|连续三次双数` | `mono-jail` | 220→165Hz + 175→130Hz 低柔下行 130/180ms（不吓人） |
| 出狱 | 新日志 `走出监狱|出狱|保释金出狱` | `mono-release` | 392/523/784Hz 上行三音 120–220ms |
| 破产 | 新日志 `破产` | `mono-bankrupt` | 330→262→196Hz 三音下行 160–320ms |
| 胜利/失败 | `render` 中 `state.winner` 首次变化（`previous` 存在）：自己赢→win，对手→lose | `mono-win` / `mono-lose` | 523/659/784/1047Hz 上行 / 440/349/262Hz 下行（延迟 160ms） |
| 放弃购买 | 新日志 `放弃购买` | `mono-pass` | 360/300Hz 纸片轻点 60/80ms |
| 买地面板开/合、地产详情开/合 | `renderBuyPanel` hidden 变化；`openDetail`/`closeDetail` | `ui-pop` / `ui-close` | 见全局 |
| 轮到你了 | `app.onServerState`（同上） | `ui-turn` | 见全局 |

> 大富翁音效由服务端**新日志语义** + 状态差异（位置/winner）驱动，不修改服务端日志/规则；同一状态更新内同类音效只响一次；改文案时需同步 `monoLogSfx` 关键词。`mono-land` 已使用；`mono-pass` 已使用。

## 5. 音效开关

- 位置：音乐条内、静音按钮右侧（`#sfx-toggle`，喇叭 icon + 文字「音效」）；桌面/对局页/375 手机均在音乐条内，不遮挡棋盘/不溢出（`test_sfx` 断言 rect 与视口/音乐条；UI 316 回归通过）。
- 状态：默认 **开**（无 localStorage 时 `aria-pressed="true"`、`aria-label="关闭音效"`、`title="音效：开（点击关闭）"`）。点击切换 `aria-pressed` (`true`/`false`)、`aria-label` (`关闭音效`/`开启音效`)、`.is-on`、图标（开：喇叭+声波；关：喇叭+斜线、变淡）。
- 持久化：`localStorage['gomoku:sfx:enabled']` = `'1'` / `'0'`；刷新/重开保持；隐私模式写失败时默认开、不报错。
- 独立：与音乐静音 `gomoku:music:muted`、音量、playlist、`<audio>`、`Voice` 完全独立；点音乐静音不改 SFX 状态/存储，反之亦然；音效与 BGM 可同时播放（`test_sfx` 断言）。
- 关闭后：不再创建/恢复 AudioContext（若尚未创建）；已有 context 不再产生新振荡器；开关点击本身也不响（关闭时）；重新开启的点击属于手势，创建/恢复 context 并发 `ui-toggle`。
- 注：`sfx.js` 未加载（禁用 JS）时按钮只是静态 HTML，不发声；无 JS 本身即无音效。

## 6. 测试与验收

### 6.1 自动测试（新增 `tests/test_sfx.py`，**66 PASS**，本地与线上均通过）

- **AudioContext stub**：注入假 `AudioContext`（记录 `contexts/oscillators/gains/resumes`、振荡器 type/频率/滑音事件、gain 包络事件）；`wrap()` 记录 `GameSFX.play` 名称。
- 覆盖：静态（源/副本一致、无外链/fetch/mp3、master 0.28、60ms 节流、index 引用、按钮默认属性）；手势前不创建 context / 直接 play 返回 false；首次手势后创建；master gain 0.2–0.35；开关 aria/LS/刷新持久化/与音乐静音独立；关闭后事件静默；`ui-click`/`ui-error`（注入一次 `/api/join` 500 触发真实错误 toast）/禁用 pointerdown → `ui-disabled`/节流；五子棋黑 196Hz vs 白 262Hz（triangle 滑音 ADSR）、轮到、悔棋（弹条 `ui-pop`、`gomoku-undo`、`ui-close`）、五连/胜/负（A win/B lose，523/659/784/1047、1319/2637Hz）；LLK 提示/选牌/上行两音 659→988/异图案失败/连击清盘音色可播；大富翁掷骰（240/150Hz、mono-dice）、移动落格、买地面板 `ui-pop`、买地 `mono-buy`、其余音色注册与合成可播；375 手机布局/开关/持久化/点击创建 AudioContext 与合成音；**无 AudioContext** 时 `play` 返回 false、开关仍切换、页面/房间正常、无报错；全程无 JS/console 错误（仅允许注入 500 的预期资源错误）。
- 运行：
  ```powershell
  python tests/test_sfx.py --port 18086                       # 本地
  python tests/test_sfx.py --base https://wkeeli.cn/gomoku/  # 线上
  ```

### 6.2 回归结果（2026-12-18 16:10–16:20）

| 检查 | 结果 |
|---|---|
| `test_sfx.py` 本地 | **66 PASS** |
| `test_sfx.py` 线上 | **66 PASS**（真实线上页面 + AudioContext stub；`docs/screenshots/sfx/` 由线上实拍） |
| `test_forest_ui.py` 本地/线上 | **316 PASS / 316 PASS**（CSP、无外部请求、375、音乐条不遮棋盘、首页性能） |
| `test_e2e.py` 本地 | **68 PASS**（含音乐实际播放、买地成功） |
| `test_e2e.py` 线上 | 见 §7 实测记录（16:13 一次：66 PASS + 2 条件项跳过：外链音乐慢、随机落点非可购；另一次 68 PASS） |
| `test_theme.py` | **47 PASS**（本地） |
| 预览回归 | G2 Batch1 **35** / gallery **34** / G2 Batch2 **57** / G2 Batch3 **53** 全 PASS |
| 真实 AudioContext 线上点击 | 无 stub；日间/夜间/375；点 `#sfx-toggle` 开关、创建五子棋房间、切回；无 JS/console error、无失败请求、无横向溢出；LS 持久化正常 |
| 性能 | 首页资源 +1 个 JS（`assets/sfx.js` 15KB，缓存后更小）；线上 UI 桌面 53 资源/3130KB、手机 52/3071KB（仍 <3.4MB）；无 mp3 新增、首屏无音频请求 |

## 7. 上线记录与验收方式

- **部署（静态，零重启）**：`gomoku-sfx-20261218-161218.tar.gz`（74,856B；sha256 `51c7da99f87cf73af2b7a6cbff63d9fe40392199b5264a0a9e215f5e100c9ed4`；7 条目全部 `web/` 前缀：`web/index.html`、`web/app.js`、`web/llk.js`、`web/monopoly.js`、`web/forest.css`、`web/sfx.js`、`web/assets/sfx.js`）。
- 远端备份：`backup-before-sfx-20261218-161218.tar.gz`（旧 index/app/llk/monopoly/forest/playlist）；解压后校验 `PREVIEW_UNCHANGED`、`TITLE_OK`、`INDEX_SFX_OK`、`SFX_COPIES_IDENTICAL`；`web/index.html` 线上 sha **`9316c1a31f7e0386101c6bf137999a87e25aad2487e352c4e7240052a4c1122e`** 与本地一致；`systemctl is-active gomoku` active、health ok（rooms 正常）；**未改 server.py、未重启 gomoku**。
- 线上：`https://wkeeli.cn/gomoku/` 200，含 `#sfx-toggle` 与 `assets/sfx.js`；`/assets/sfx.js` → **200 text/javascript**；`/sfx.js` → 404（当前进程静态白名单不含根 `.js`，页面不引用它；`web/sfx.js` 与部署副本字节一致；若以后重启可在 `server.py STATIC_FILES` 增 `/sfx.js`，非必需）。
- 手动验收：
  1. 打开主站：音乐条出现「音效」喇叭按钮；点任意按钮/卡片有柔和轻点；切到「音效」关（斜线、变淡），刷新后仍关；再开恢复；点音乐静音不影响音效。
  2. 五子棋：建房/对方加入后落子——黑子低、白子高木质“嗒”；请求悔棋/同意有声；五连+胜负有声（可参考 E2E 走法 7,7→11,7）。
  3. 连连看：提示风铃；选两张正确→八音盒上行两音；选两张不同→轻失败音；连续快速配对/清盘有花式。
  4. 大富翁：掷骰滚动+落定；移动/落格；买地面板开合、购买成功；付租/过起点/建房/旅馆/监狱/出狱/破产/胜负均有独立音色（由真实对局日志驱动）。
  5. 375 手机：音乐条内开关可见、点击可切、无横向滚动；控制台无错。
- 回滚：`/opt/gomoku/backup-before-sfx-20261218-161218.tar.gz` 解开覆盖对应 6 文件即可回到加 SFX 前（不会影响 preview）；`sfx.js` 独立文件，移除引用即可停用。

## 8. 已知限制 / 设计取舍

1. **必须用户手势**：首次点击前不创建 AudioContext、不响（浏览器自动播放策略）；直接 `GameSFX.play()` 在手势前返回 false（测试已断言）。
2. **无独立音效音量滑块**：固定 master 0.28；桌面/系统音量统一控制；后续如需可在 `sfx.js` 增加 gain 设置而不改业务。
3. **静默降级**：浏览器不支持/禁用 Web Audio、AudioContext 创建失败、合成异常——静音，不报错、不阻塞；`test_sfx` 无 AudioContext 用例通过。
4. **日志文案耦合**：大富翁的买地/租金/过起点/建房/旅馆/监狱/出狱/破产/放弃等由 `monoLogSfx` 匹配服务端中文日志；若未来改日志文案，需同步关键词（核心掷骰/移动/胜负仍由结构数据驱动）。
5. **游客/观战**：观战者也能听到落子/掷骰等公共事件；五子棋/LLK 观战用 `win` 音而非 `lose`；`ui-turn` 仅在自己颜色成为当前 turn 时响（观战不响）。
6. **同一状态多次事件**：大富翁一次状态更新可能同时有掷骰+过起点+买地等，多音会以极小延迟叠加；master 0.28、音量低，若嫌吵可关「音效」；同类 60ms 节流；后续可调 `monoLogSfx` 的延迟/合并。
7. **iOS 静音键/系统音量**：遵循系统/浏览器音频策略；Web Audio 仍受静音开关影响。
8. **`ui-hint` 预留**、`mono-pass`/`mono-land` 已使用；`llk-combo`/`llk-clear` 依赖连续消除/全清，普通对局不常触发（测试直接调用验证合成可播）；`gomoku-five` 仅五连时响（`winLine>=5`）。
9. **`/sfx.js` 根路径 404**：见 §7；线上页面使用 `/assets/sfx.js`，功能正常；无重启。
10. **无音频文件许可风险**：本系统没有素材/采样/下载，全部为代码运行时正弦/三角波合成；无第三方版权/许可，无需署名；不改变背景音乐 CC BY 4.0/署名；语音 WebRTC 未动。

## 9. 文件改动清单（本轮 `games-sfx-system`）

- 新增：`web/sfx.js`、`web/assets/sfx.js`（同字节副本）、`tests/test_sfx.py`、`docs/SOUND-DESIGN.md`、`docs/screenshots/sfx/*`。
- 修改：`web/index.html`（脚本+按钮）、`web/forest.css`（开关样式）、`web/app.js`（全局/五子棋钩子）、`web/llk.js`（LLK 钩子）、`web/monopoly.js`（大富翁钩子）、`README.md`、`docs/FINAL-CLOSEOUT.md`、`docs/FAIRYTALE-IMPLEMENTATION.md`。
- 未改：`server.py`、`voice.js`、`voice.css`、`playlist.json`、`MUSIC-CREDITS.md`、`music`/`voice` 逻辑、规则/协议/状态机/文案/id。
