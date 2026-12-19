# 联机小游戏 · Online Games

一个**水彩森林手账风的双人联机小游戏平台**，浏览器打开即可与朋友对战。目前包含三款游戏：

- **五子棋**：15×15 棋盘，黑先，五连获胜；支持**悔棋**（请求对方同意，每人每局 3 次）与**房间内跨局比分**
- **连连看**：双人各自一块 8×8 棋盘竞速，先清空 32 对者胜；棋盘保证有解，支持提示与重排
- **大富翁**：双人完整版——掷骰移动、买地收租、盖房/旅馆、抵押赎回、监狱与出狱卡、机会卡、破产判负

- 在线地址：<https://wkeeli.cn/gomoku/>
- 通用功能：创建 / 加入房间（6 位房号）、邀请链接、观战、再来一局、断线重连、**严格跟随本地现实时间的日/夜主题**（晨光 / 星夜，自动切换，无手动开关）
- **语音聊天**：每局两位玩家都可点「加入语音」实时通话（WebRTC + TURN 穿透），支持静音、挂断、连接状态；观战者不可用，离开房间自动挂断
- 音乐：可选的免费版权背景音乐（外链 [Incompetech](https://incompetech.com) · Kevin MacLeod · CC BY 4.0），默认关闭、点按钮播放；**森林童话/手账向 8 首**（Morning / The Forest and the Trees / Windswept / Enchanted Journey / Melodie Victoria / Water Lily / Midnight Tale / Heartwarming；竖琴/钢琴/八音盒/木吉他/轻弦乐，BPM 60–89）；曲目清单见 `web/playlist.json`，选曲说明/署名/实测见 [web/MUSIC-CREDITS.md](web/MUSIC-CREDITS.md)（公开副本 <https://wkeeli.cn/gomoku/assets/MUSIC-CREDITS.md>）。
- 音效：**Web Audio API 实时合成的童话森林 / 八音盒 / 手作木质 SFX**（`web/sfx.js`，0 音频文件、无外链、离线可用；master 0.28、同音 60ms 节流、首次手势才解锁 AudioContext）；覆盖按钮/弹窗/轮到/禁用错误 + 五子棋落子（黑低白高）/悔棋/五连/胜负平 + 连连看选牌/配对上行两音/失败/提示/连击/清盘 + 大富翁掷骰/移动/买地/付租/过起点/建房/旅馆/监狱/出狱/破产/胜负；音乐条内「音效」开关默认开、`localStorage` 持久、与音乐静音独立；设计与事件表见 [docs/SOUND-DESIGN.md](docs/SOUND-DESIGN.md)。
- 视觉：**C 水彩森系 · 柔化版 v2** 全套皮肤——奶油纸、水彩晕染、苔绿/干玫瑰/蜂蜜色，手绘 wobble 边、水彩洇边与柔和暖影；桌面/手机统一，棋盘/棋子/计分/弹窗/按钮/头像/语音浮窗/音乐条全部融入风格
- 森林小伙伴（纯装饰，不加玩法）：首页=小狐狸阿栗；五子棋=猫头鹰博士（裁判/智者）；连连看=小兔绵绵；大富翁=浣熊掌柜阿财；语音浮窗=小鸟啾啾；音乐条=松鼠栗栗；页脚提醒=小鹿点点
- 字体：标题/按钮 **ZCOOL KuaiLe（站酷快乐体）**，正文 **LXGW WenKai（霞鹜文楷）**；全部本地自托管（OFL-1.1），无外链 CDN
- 主题：**严格按本地现实时间自动**（按北纬约 30° 的季节性日照近似日出/日落，约 06:00–18:00 为晨光、其余为星夜；纯前端无外网）；页面**没有主题切换按钮、没有手动覆盖/URL 覆盖入口**；跨过日出/日落自动换装，刷新/切回标签页自动按当前时间重新判定；无 JS 时固定优雅显示日间

## 界面

| 平台首页（日） | 五子棋（日） | 连连看（日） | 大富翁（日） |
| --- | --- | --- | --- |
| ![平台首页](docs/screenshots/forest/home-day-desktop.png) | ![五子棋](docs/screenshots/forest/gomoku-day-desktop.png) | ![连连看](docs/screenshots/forest/llk-day-desktop.png) | ![大富翁](docs/screenshots/forest/monopoly-day-desktop.png) |

| 平台首页（夜） | 五子棋（夜） | 连连看（夜） | 大富翁（夜） |
| --- | --- | --- | --- |
| ![首页夜](docs/screenshots/forest/home-night-desktop.png) | ![五子棋夜](docs/screenshots/forest/gomoku-night-desktop.png) | ![连连看夜](docs/screenshots/forest/llk-night-desktop.png) | ![大富翁夜](docs/screenshots/forest/monopoly-night-desktop.png) |

| 手机端首页（日） | 手机端五子棋（日） | 手机端连连看（日） | 手机端大富翁（日） |
| --- | --- | --- | --- |
| ![手机首页](docs/screenshots/forest/home-day-mobile.png) | ![手机五子棋](docs/screenshots/forest/gomoku-day-mobile.png) | ![手机连连看](docs/screenshots/forest/llk-day-mobile.png) | ![手机大富翁](docs/screenshots/forest/monopoly-day-mobile.png) |

> 完整的 4 页 × 日/夜 × 桌面/手机共 16 张截图在 `docs/screenshots/forest/`；旧的极简版见证截图保留在 `docs/screenshots/` 根目录。实现记录与部署/回滚说明见 [docs/FAIRYTALE-IMPLEMENTATION.md](docs/FAIRYTALE-IMPLEMENTATION.md)。

> **C 水彩手绘 3D 主风格 100% 收尾（Batch1 + Batch2 + Batch3，2026-12-18 15:12 全量上线）**：主站 <https://wkeeli.cn/gomoku/> —— 首页 C hero（日/夜）+ 三卡 C 图标 + 四页 C 场景背景（只载当前页/当前主题）；五子棋 C 棋盘/黑白石（含 blank 回退）；连连看 16 图案；大富翁浣熊掌柜 + 6 图标/骰子表/双色棋子/房屋旅馆/盘底/购买面板地契卡；C 头像（小鹿页脚/松鼠音乐条/小鸟语音浮窗）、标题月牙、音符、语音话筒、加载蘑菇、日间纸牌面板、C favicon；`char_fox` 作 OG 分享图/备用，`avatar_fox`/`avatar_bear` 备用；严格自动主题（无按钮/无手动入口）与玩法/协议/语音/音乐/服务端均未动。**音效**：另已上线 Web Audio 自制 SFX（`docs/SOUND-DESIGN.md`）：音乐条内喇叭「音效」开关、38 个合成音色、0 素材/无版权、与 BGM/语音独立。**预览**：G2 Batch3 全量收官 <https://wkeeli.cn/gomoku/blender-preview/g2-batch3/>；G2 Batch2 <https://wkeeli.cn/gomoku/blender-preview/g2-batch2/>；G2 Batch1 <https://wkeeli.cn/gomoku/blender-preview/g2-batch1/>；总 gallery：<https://wkeeli.cn/gomoku/blender-preview/>。截图：`docs/screenshots/c-3d/batch{1,2,3}/`（各 16 张线上实拍）、`live-20261218/`；旧 2D 在 `docs/screenshots/forest/`。**最终收尾清单（含已知弱点/回滚/核对表）**：[docs/FINAL-CLOSEOUT.md](docs/FINAL-CLOSEOUT.md)；集成/预算/回滚/事故记录：[docs/BLENDER-INTEGRATION-MAP.md](docs/BLENDER-INTEGRATION-MAP.md)（§9 Batch1、§10 预览、§11 预案、§12 事故修复、§13 Batch2、§14 Batch2 预览、§15 Batch3 与收尾）；Batch3 预案 [docs/BLENDER-BATCH3-PLAN.md](docs/BLENDER-BATCH3-PLAN.md)。

## 主题与森林小伙伴

- **自动主题**：`theme-init.js` 在 `<head>` 同步执行、在首屏样式渲染前写入 `data-theme`，避免闪屏；按本地时间与北纬约 30° 的季节性日照模型近似日出/日落（不依赖定位、不联网、不需要外部接口）。约 06:00–18:00 为「晨光」，其余为「星夜」；冬夏日出日落会有约 1 小时的自然偏移。
- **严格自动，无手动入口**：页面不渲染主题按钮，也没有「入夜/回到白天」或「可手动临时切换」文案；`?theme=day|night` 覆盖已移除（带着参数访问也会按本地时间自动显示）；旧的 `gomoku:theme` 本地偏好同样被忽略。页面保持打开时，跨过下一次日出/日落时刻自动换装；刷新、重新打开或切回标签页都会按当前时间重新判定并保持自动。主题状态不写 localStorage。
- **测试方式**：需要固定日/夜时，测试与截图脚本用 Playwright Clock 把浏览器时间设到日间/夜间或推过日落阈值；线上真实用户只受本地现实时间驱动。首页页脚说明：「跟随本地时间自动切换 · 约 06:00–18:00 为晨光，其余为星夜；跨过日出/日落时刻，森林会自己换装。」
- **无 JS 降级**：没有 JavaScript 时固定显示日间（奶油纸/晨光狐狸场景），不会因系统深色偏好而变成未配色状态。
- **森林小伙伴（纯装饰，不加玩法）**：首页=小狐狸阿栗（「今天，也要一起玩呀」）；五子棋=猫头鹰博士（「落子前，先数三颗星」）；连连看=小兔绵绵（「慢慢找，每一对都会遇见」）；大富翁=浣熊掌柜阿财（「每一枚金币，都有它的故事」）；语音浮窗=小鸟啾啾；音乐条=松鼠栗栗；主题提醒=小鹿点点。每个对局页头部有主角与 1–2 个小配角/装饰，宽屏音乐条停在右下角不遮棋盘；手机端保持同款角色与卡片纸感。
- **头像/房间/计分**：对局头部的黑/白水彩头像牌、房间号小票、ZCOOL/文楷数字的计分牌、语音条纹均为纯前端表现层；不新增账号、上传或协议字段。
- **字体与美术**：标题/按钮用 ZCOOL KuaiLe，正文用 LXGW WenKai；字体文件与 OFL 授权都在 `web/assets/fonts/`（详见 `LICENSES.md`）；角色/纸纹/水彩均为本项目原创 SVG，不使用 `data:` 纹理或外链 CDN。

## 语音聊天

- 仅房间内的黑白两位玩家可用；点左下角「加入语音」→ 浏览器申请麦克风权限；双方都加入后自动建立 WebRTC 通话。
- 支持静音 / 取消静音、远端说话指示灯、连接状态与失败重试；退出语音或离开房间会立即释放麦克风并挂断。
- 信令（offer/answer/ICE/静音状态）由同源 SSE 定向转发；媒体流优先 P2P，必要时经 dev 上自建 TURN（coturn）中转。
- 不需要账号，不录音、不落盘；语音只在双方之间传输。

## 游戏规则（大富翁）

- 24 格环形棋盘：起点、监狱（探监）、免费停车、进监狱 + 16 块地产（4 组 ×4）+ 2 张机会 + 2 格税。
- 初始现金 $1500；经过/落在起点领 $200；掷出双数可再掷一次，连续三次双数进监狱。
- 无主地产可购买或放弃；他人地产付租金（整组持有且无房时基础租金×2，房屋 1–4 栋与旅馆租金递增）；抵押中的地产免租。
- 拥有整组后可均匀盖房（最多 4 栋房屋 + 1 座旅馆）；地产可按 50% 抵押、按 110% 赎回。
- 监狱：缴纳 $50 保释或掷双数出狱；连续 3 次未掷出双数自动缴保释金出狱；出狱卡可免费使用。
- 机会卡：分红、缴税、回到起点、进监狱、出狱卡、房屋维修、彩票、罚单。
- 现金不足时自动卖房/抵押筹钱；仍不足则破产，对手获胜。

## 技术栈

| 层 | 实现 |
| --- | --- |
| 前端 | 原生 HTML / CSS / JavaScript，Canvas 绘制棋盘，WebRTC 语音，无构建、无第三方依赖；`forest.css` 作为最后的视觉覆盖层 + `theme-init.js` 首屏前定主题 + `assets/forest` 原创 SVG / `assets/fonts` 自托管字体（ZCOOL KuaiLe、LXGW WenKai） |
| 后端 | Python 3 标准库 `http.server`，SSE（Server-Sent Events）实时推送与语音信令转发，内存房间状态，零第三方依赖 |
| 语音 | WebRTC P2P + coturn（TURN/STUN）兜底，临时凭证由后端 HMAC 签发 |
| 部署 | systemd 托管 Python 服务，Caddy 子路径反向代理 |

服务端是唯一的裁判：房间、落子合法性、连连看路径判定、大富翁掷骰/交易/破产，胜负与比分全部在服务端完成，客户端只负责渲染。

## 本地运行

```bash
python server.py                 # 默认 0.0.0.0:8086
python server.py --port 9000     # 指定端口
```

打开 <http://127.0.0.1:8086/>，选择游戏创建房间；两个浏览器窗口分别创建 / 加入同一房间即可对战。

> 本地没有配置 TURN 时 `/api/ice` 只返回 STUN，同一局域网/本机双窗口通常仍可直连；公网部署时由 dev 上的 coturn 提供服务。

## 测试

```bash
python tests/test_api.py --port 8086    # 需先启动服务
python tests/test_e2e.py --port 8086    # 浏览器 E2E（Playwright + Edge，含假麦克风语音测试）
python tests/test_monopoly.py           # 大富翁核心逻辑单元测试（无需启动服务）
python tests/test_theme.py --port 8086  # 主题严格自动：昼夜/跨阈值/无手动入口/刷新/无 JS（Playwright Clock）
python tests/test_forest_ui.py --port 8086  # 4 页×日夜×桌面/手机 UI、资源、CSP、字体、无外链（150 项）
python tests/capture_forest_screenshots.py --port 8086  # 重新生成 docs/screenshots/forest/ 16 张截图
```

- API 冒烟：**130 项通过断言**（三款游戏建房/加入/观战；五子棋轮次、五连、悔棋、比分；连连看提示/配对/胜负；
  大富翁掷骰/买地/回合/接口隔离；语音 `/api/ice` 凭证与 `/api/rtc` 信令中转；错误码与旧客户端兼容等）
- 浏览器 E2E：**本地 66 项 / 线上复测同脚本（随对局掷骰有小幅条件变化）**（平台首页三卡、双人实时对战、悔棋、比分、刷新保座、主题严格自动/无手动入口、音乐、
  连连看双棋盘/提示/进度、大富翁掷骰/买地/日志、**语音连接/静音/释放/观战不可用**、移动端、控制台无报错）
- 大富翁单元测试：**63 项断言**（移动/过起点/租金/盖房/抵押/监狱/机会卡/破产/重开/state 序列化）
- 主题专项：**47 项断言**（季节日出/日落近似、跨日出/日落阈值自动切换、刷新/重新打开保持自动、无主题按钮/无手动文案/无手动 API、`?theme=` 与旧 `gomoku:theme` 被忽略、不写 localStorage、无 JS 固定日间）
- 森林 UI/资源/CSP：**150 项断言**（4 页×日夜×桌面 1440/手机 375、图片/字体加载、无横向溢出、宽屏音乐条不遮棋盘、CSP 违规 0、无外链、静态 `/assets/` 路由与路径穿越防护）
- 本地回归（2026-12-18 严格自动主题版）：API 130、E2E 66、大富翁单元 63、主题 47、森林 UI 150，全部通过；线上复测见实现文档。

## 目录结构

```
server.py              后端服务（HTTP API + SSE + 语音信令 + 静态文件，多游戏房间）
web/                   前端页面（index.html / style.css / forest.css / theme-init.js / app.js / llk.js / monopoly.js / voice.js / ...）
web/assets/forest/     原创水彩森林素材：狐狸日/夜场景、猫头鹰/小兔/浣熊/小鸟/松鼠/小鹿 SVG、纸张与水彩底纹
web/assets/fonts/      自托管字体（ZCOOL KuaiLe woff2；LXGW WenKai Regular/Bold 分片 + 授权）
web/playlist.json      背景音乐清单（外链）
web/MUSIC-CREDITS.md   背景音乐署名与许可证说明
web/sfx.js             Web Audio 实时合成音效源文件（0 素材；部署副本 web/assets/sfx.js 同字节）
tests/test_api.py      API 冒烟测试
tests/test_e2e.py      浏览器端到端测试
tests/test_monopoly.py 大富翁核心逻辑单元测试
tests/test_sfx.py      SFX 音效自测（AudioContext stub / 开关持久化 / 事件挂钩 / 无 AudioContext）
tests/test_theme.py    主题自动昼夜/阈值/临时覆盖/无 JS 测试
tests/test_forest_ui.py 森林 UI 资源 CSP 响应式自测
tests/capture_forest_screenshots.py 16 张实现截图生成脚本
deploy/                部署配置（systemd unit、Caddy 路由片段、部署说明）
docs/SOUND-DESIGN.md   音效音色设计 / 事件表 / 开关 / 验收 / 已知限制
docs/FAIRYTALE-IMPLEMENTATION.md  水彩森林全站实现记录（改动/测试/部署/回滚/已知问题）
docs/BLENDER-ASSET-SPEC.md        Blender 3D 素材清单与规格（样例/全量/预算/集成/回滚）
docs/BLENDER-INTEGRATION-MAP.md   C 主风格：资产→文件/HTML/CSS/Canvas 映射、测试项、回滚包
docs/design/blender-samples/      G0 正式样例：18 张 1024 (+512/256) PNG、7 张 contact sheet、gallery、REPORT、manifest
docs/blender/integration-preview/ C G0 小范围 staging（hero+五子棋图标）before/after 截图与说明
assets-src/blender/               dev2 Blender 源资产（3 个可复现脚本/BRIEF/README/REPORT/manifest；.blend 与原始 PNG 本机备份不入库）
docs/screenshots/forest/          4 页×日/夜×桌面/手机共 16 张实现截图
```

## HTTP / SSE 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/room` | 创建房间 `{game}`：`gomoku` / `lianliankan` / `monopoly`，返回房号与 token（执黑） |
| POST | `/api/join` | 加入房间 `{roomId, token?}`，返回颜色（1 黑 / 2 白 / 0 观战）与 `game` |
| POST | `/api/move` | 五子棋落子 `{roomId, token, x, y}` |
| POST | `/api/undo` | 五子棋悔棋 `{roomId, token, action}`：`request` / `accept` / `reject` / `cancel` |
| POST | `/api/match` | 连连看配对 `{roomId, token, x1, y1, x2, y2}` |
| POST | `/api/hint` | 连连看提示，返回一对可消坐标（无解时自动重排） |
| POST | `/api/shuffle` | 连连看重排剩余图案 |
| POST | `/api/roll` | 大富翁掷骰 `{roomId, token}`（含监狱判定） |
| POST | `/api/buy` | 大富翁买地/放弃 `{roomId, token, action:"buy"|"pass"}` |
| POST | `/api/jail` | 大富翁保释/出狱卡 `{roomId, token, action:"pay"|"card"}` |
| POST | `/api/build` | 大富翁盖房 `{roomId, token, tile}` |
| POST | `/api/mortgage` | 大富翁抵押/赎回 `{roomId, token, tile, action:"mortgage"|"unmortgage"}` |
| POST | `/api/endturn` | 大富翁结束回合 `{roomId, token}` |
| GET | `/api/ice` | 返回 STUN/TURN `iceServers` 与临时凭证（TTL 2 小时） |
| POST | `/api/rtc` | 语音信令 `{roomId, token, data}`，定向转发给对手（SSE `event: rtc`） |
| POST | `/api/restart` | 切换「再来一局」就绪状态，双方就绪后重开（五子棋比分保留） |
| GET | `/api/stream?room=&token=` | SSE 状态流，事件名 `state`（棋局状态）与 `rtc`（语音信令） |

部署在子路径（如 `/gomoku/`）时，前端一律使用相对路径，后端无需感知前缀。

## 部署

见 [deploy/README.md](deploy/README.md)。

## 已知限制

- 公开访问，无账号体系与限流；若被刷房间，可在应用层加房间/连接上限。
- 房间状态保存在内存中，服务重启即丢局；房间 2 小时无活动自动回收。
- 断线检测在约 1 秒内发现，再经 3 秒去抖后通知对手（约 4 秒）；SSE 另每 15 秒发一次心跳保活。
- SSE 的玩家 token 通过查询参数传递，会进入反向代理/服务访问日志（公开小游戏，风险可接受）。
- 语音聊天需要 HTTPS、麦克风权限与双方网络可达；极端 NAT/企业网络下依赖 TURN 中转，音质与延迟受网络影响。
- 五子棋悔棋需对方同意，每人每局 3 次，终局后不可悔棋；比分为房间内累计、离开房间即清空。
- 连连看棋盘在生成时保证有解；玩家自行消出死局时可点「重排」或「提示」自动重排剩余图案。
- 大富翁为双人简化完整版：无拍卖/玩家间交易/卖回银行；破产时按「先卖房再抵押、仍不足判负」自动清算。
- 五子棋采用自由规则：5 子及以上连珠即胜，无禁手。

## License

[MIT](LICENSE)


---

### 2026-12-19 · 首页 E1「晨露绘本」上线（第 3 代）

- 首页已切换为 E1 新视觉：桌面日/夜（9×9 棋盘 + AI 夜版）、手机 4:5 精修 + 独立 AI 夜版；三游戏/入房/语音/音乐/音效/自动日·夜/旧 C 回退（`?legacy=1`）保持。**仅首页换新；内页（五子棋/连连看/大富翁）仍为第 2 代 C 3D。**
- **AI 生成说明**：首页主视觉为 AI 生成，并经我方后期/程序修饰（非真人手绘）；桌面页脚有说明，移动端为不遮挡音乐条而隐藏（见本 README / `docs/art-direction-v2/hero/v03-ai/integration/E1-GO-LIVE.md`）。上线前备案/条款/AI 标识以负责人/法务确认为准。
- 上线：2026-12-19 18:50–18:53；备份 `backup-web-before-e1-20261219-185026.tar.gz`；新 `web/index.html` sha256 `60fc1cef22323f263db0aa77999624417c10c11e0afd98f2506fbd92dacdfb40`；未重启 gomoku；回归与截图 `docs/screenshots/e1-live/`、报告 `docs/art-direction-v2/hero/v03-ai/integration/E1-GO-LIVE.md`。
