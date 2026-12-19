## ✅ 最新结果（taskId `e1-timeline-free-trial-2` · 2026-12-19 19:14–19:26）：**免费试稿成功 8 张，质量可接受；未接首页，等 lead/top 看**
- 用 **qwen-image-2.1-pro edit**（免费额度）生成 **8 张 / 8 请求**：桌面 6 段各 1 张（n=1，1664×928）+ 手机清晨/深夜 2 张（n=1，1280×1600）；每张 ~18–21s。**0 次 3.0、0 次 turbo、0 次 Arrearage、0 付费**。额度：pro 10/10 → 4/10（显示口径）；turbo 10/10 未用；usage summary 抓取时仍 54（滞后）；以我方记录/百炼账单为准。手机清晨首次 `--size 4:5` 格式报错（5s、0 图、非 Arrearage），改 `1280*1600` 一次成功。
- 交付：**`e1-timeline/contact-sheet.jpg`**（6 桌面+2 手机总览带文案）、`e1-timeline/picks/desktop-0{1..6}-*.webp` + `mobile-mob-{dawn,late}.webp`、原始 PNG 在 `gen-tl2-*`、`META.json`、**`REPORT.md`**（质量/额度/耗时/细节）。
- 质量：场景/角色/风格保持好；清晨露珠晨雾暖金+摆棋端热茶；上午专注落子多；午后茶点+开怀大笑；黄昏斜阳+打哈欠；夜晚满月提灯+眼皮打架手摸棋；深夜两人趴桌睡着（小团枕胳膊/围巾当被、阿栗攥白子、茶凉）。可给 top 看。
- 已知细节（详见 REPORT）：桌面 6 段小团折耳变直立（手机清晨保留折耳）；阿栗前爪偏深棕（近早期 A 手套感）；各图右侧留白 38–47% 不一（接 UI 要按段调）；棋盘约 9×9 为 AI 重绘未校验；手机仅 2 态，其余 4 段待定。**等 lead 看后决定是否小修/如何接 v2.1；现在不改首页。**
- 给 lead 的 TL-1 单图：`picks/desktop-01-dawn.webp` / `gen-tl2-dawn/tldawn.png`；总览：`contact-sheet.jpg`。

# E1 时间线（6 段）· 状态 / 计划 / 预算（taskId `games-e1-timeline`）

> 2026-12-19 · top 新想法：小狐狸/小兔子从早玩到晚（清晨精神 → 上午专注 → 午后最开心 → 黄昏哈欠 → 夜晚眼皮打架还伸手摸棋 → 深夜趴桌快睡着）；首页从日/夜两态升级为 **6 段自动切换**（按本地时间，无手动按钮；文案随段变；crossfade 轻；保留旧 C 回退）。前置 `games-e1-go-live` 已完成（E1 已上线主站）。

## 🧪 免费额度试水（taskId `e1-timeline-free-trial` · 2026-12-19 19:1x）→ **免费额度也被账户 Arrearage 拒绝；0 张；已停**
top 拍板「按你的来」：先用 **qwen-image-2.1-pro / turbo 免费额度**（各 10 张，共 20 张）试 TL-1 清晨；不碰付费 3.0；失败即停。执行：
1. 先查额度（调用前）：`bl usage free --model qwen-image-2.1-pro` → **Remaining 10 / Total 10**；`...-turbo` → **10 / 10**（均 100%，Auto-Stop OFF）。
2. **edit 优先**：`bl image edit --model qwen-image-2.1-pro --image gen-e1pol-r1/e1pol1_004.png --prompt prompts/TL-1-dawn.txt --size 16:9 --n 1 ...` → **2 秒失败**：`HTTP 400 / api_code Arrearage / overdue payment`；`request_id=97d7322c-1239-9863-ad81-6a035213a36b`；0 图。
3. **改走 text-to-image**（按 lead：不支持 edit 则 t2i 看能不能用）：`bl image generate --model qwen-image-2.1-pro --prompt prompts/TL-1-dawn-t2i.txt --size 16:9 --n 1 ...` → **2 秒失败**：`HTTP 400 / api_code Arrearage`；`request_id=b5e785e5-b186-9cd9-b75a-c903529e554b`；0 图。
4. **失败即停**：未再试 turbo、未重试、未调用 qwen-image-3.0（付费）或任何其它模型；**0 张生成**；未动线上/主站。
5. 证据（调用后复查）：`bl usage free` pro **10/10**、turbo **10/10**（免费额度**未被消耗**）；`bl usage summary` → **Images 54 / Successful Calls 137**（与试水前一致；即免费额度虽在，但账户级欠费使 API 在服务端直接拒绝，与模型/额度无关）；本轮失败请求 2 次（edit + t2i，均 pro；另外此前 19:1x 默认模型 3 次 Arrearage 失败未计入成功张数）。
6. 结论：**不是模型不支持 edit，也不是免费额度用完，而是百炼账户仍处 Arrearage/overdue 状态 → 免费额度当前不可用**；需 lead/top 恢复账户状态（结清/解除欠费）后再试免费额度。**在此之前不再调用**；也没有可发的 contact sheet（0 张，不拿旧图冒充）。
7. 恢复后免费额度方案（≤20 张，仍不碰 3.0）：① TL-1 清晨先 1 张验证质量（pro edit；不行再 t2i / turbo edit；若仍不支持再定）；② 可接受 → 6 段桌面各 1 张（6 张）+ 手机清晨/深夜 2 张 + 预留 ≤2 张 retry，合计 ≤10（全用 pro 10 张内；turbo 可作备份额度）；每段 n=1、失败即停；③ 出 `e1-timeline/contact-sheet.jpg` + 单图 + 标注（模型/耗时/张数/证据）→ 发 lead/top；**先不接首页**，等确认 v2.1。

## ⚠ 当前状态：百炼再次 Arrearage（欠费），本轮 0 张新图，已停止调用
- 2026-12-19 19:1x 连续 3 次 `bl image edit`（清晨/上午/午后，各 `--n 2`）**全部 2–3 秒失败**：
  `HTTP 400 / api_code Arrearage / overdue payment`；request_id：`e63aead6-941f-96a4-b51c-69e8bf066b77`（清晨）、`73fe5dfa-8563-91cf-b39a-3278ae9875a4`（上午）、`5a2e6782-2f92-9c86-b1b5-15420aa3815f`（午后）。
- **已立即停止所有 AI 调用、未重试**；本轮 **0 张生成**（3 失败请求）。此前 18:55 左右手机夜版（1 请求 n=4）成功；`bl usage summary` 现显示 **Images 54 / Successful Calls 137**（与我方台账 54 张一致）；成功累计（我方）**54 张 / 17 请求**。
- **未动主站/E1 线上**（现网仍是已上线 E1 日/夜两态 + 旧 C 回退）；主站运行正常；`e1-timeline/` 尚无成品图/contact sheet（不拿旧图冒充新状态）。
- **需要**：lead/top 处理百炼充值/账户状态；恢复后跑 `run-timeline.ps1`（或手动按下方命令）即可继续。**恢复前不再调用**。

## 预算 / 执行计划（恢复后 ~15–20 分钟）
- 桌面 6 段：各 `n=2` = **12 张**（6 次 edit；16:9，2688×1536）；优先每段从 2 张挑 1；仍不对的段最多再 1 次（+≤4 张）；总 ≤16–18 张。
- 手机关键态：**清晨**（edit `e1mob_003`）+ **深夜**（edit `e1mobnight_001`）各 n=2 = **4 张**（1536×1920 → 750×938）；可选加黄昏 2 张 → 共 ≤6。
- 合计 ≤18–24 张（与 lead 预算一致）；**每段 1–2 张挑 1，不无限抽**；再遇 Arrearage 立即停并报。
- 底图：清晨/上午/午后/黄昏 ← `gen-e1pol-r1/e1pol1_004.png`（E1 日间主视觉）；夜晚/深夜 ← `gen-e1pol-night/e1night_003.png`（E1 AI 夜版）；手机 ← `e1mob_003` / `e1mobnight_001`。prompts 已写好：`prompts/TL-1-dawn.txt` … `TL-6-late.txt`、`TL-M1-dawn.txt`、`TL-M2-late.txt`；脚本 `e1-timeline/run-timeline.ps1`（失败即停、不自动重试）。
- 选图后：`e1-timeline/picks/` + `contact-sheet.jpg`（6 段主图 + 可选 2 手机）→ 发 lead/top 看 → 确认后接首页 v2.1。

## 6 段映射 / 文案（按 lead，可微调每段一行主句；按本地时间自动，无手动按钮）
| 段 | 时间 | 主句（建议） | 画面（待生成） | 底图 | 状态 |
|---|---|---|---|---|---|
| ① 清晨 | 06–09 | 早，来一盘？ | 晨雾/露珠/暖金晨光；阿栗精神奕奕摆好棋子、小团端冒热气的茶 | day | ⏸ 待充值（Arrearage） |
| ② 上午 | 09–12 | 上午有空吗？来下一盘。 | 阳光明亮、两人专注对弈、落子多 | day | ⏸ |
| ③ 午后 | 12–15 | 午后有空吗？来下一盘慢慢的小游戏。 | 暖光最足、茶点齐全、笑得最开心 | day（现有 polished day 可作临时占位，但非新画面） | ⏸ |
| ④ 黄昏 | 15–18 | 黄昏了，再来一局？ | 橙暖斜阳、开始哈欠/揉眼但仍笑 | day | ⏸ |
| ⑤ 夜晚 | 18–22 | 夜深了，再下一盘？ | 月亮/提灯/星点；眼皮打架、手还伸向棋子 | night（现有 AI 夜可作临时占位，但非困倦态） | ⏸ |
| ⑥ 深夜 | 22–06 | 睡着了……明天再玩。 | 两人趴桌快睡着：小团枕胳膊、阿栗仍攥白子、茶凉/围巾当被子 | night（**必须新生成**；现有图无睡姿） | ⏸ |

> 说明：现有 E1 仅能真实对应「午后（日间图）」「夜晚（AI 夜图）」两个时间氛围，**没有**清晨/上午/黄昏的角色状态，也没有**睡姿**；用调色/改文案冒充 top 的故事不诚实 → 本轮不产出假 contact sheet。若 top 急需先看：可先发**现有 E1 日/夜两张 + 6 段文案/时间映射稿**（明确标注 2/6 为现有占位、4/6 待生成），但不建议当作时间线成品；确认后我再补。

## 接入设计（v2.1，等图确认后做；本次未改线上）
- 新 `web/assets/e1/timeline/{dawn,morning,noon,dusk,night,late}-*.webp`（桌面 16:9 2688×1536→WebP；手机 750×938 关键态）；默认日/夜旧图保留作回退/缺图 fallback。
- `timeline.js`（无手动按钮；`new Date()` 本地小时）：`[6,9)→dawn, [9,12)→morning, [12,15)→noon, [15,18)→dusk, [18,22)→night, [22,24)∪[0,6)→late`；每分钟/`visibilitychange`/跨段检查；切换图片+caption（opacity 0.35s 轻 crossfade；`prefers-reduced-motion` 直接切）；手机：清晨/深夜用 4:5 图，其它段可先用桌面图 `background-position` 裁切或沿用现有手机日/夜（待确认）。
- 文案：每段一行主句（写在 `.fh-lead`，可加小副标）；其余 UI/按钮/标题/入房不变；**无时间选择器/无 URL 覆盖**；`?legacy=1` 旧 C 回退保留；AI 说明保留。
- 9×9 注意：现有日/夜桌面为 9×9（矢量/重建）；新生成时间线图若棋盘约 10×10，接线时需再叠 9×9（或把 ①–⑥ 中可复用现有日/夜 9×9 的段替换）；会在 v2.1 前处理并如实说明。
- 验证：Clock 固定各段边界（05:59/06:00/08:59/09:00/11:59/12:00/14:59/15:00/17:59/18:00/21:59/22:00）检查图片/文案/无溢出/无 error；首屏体积 ≤3.4MB；old C 回退；截图桌/手机 × 6 段；showcase/README/STATUS 更新。

## 文件
- `prompts/TL-{1-dawn,2-morning,3-noon,4-dusk,5-night,6-late}.txt`、`prompts/TL-M1-dawn.txt`、`prompts/TL-M2-late.txt`
- `e1-timeline/run-timeline.ps1`（恢复后一键跑；失败即停）、`e1-timeline/STATUS.md`（本文件）
- 失败日志（本地）：`gen-tl-dawn-log.json`、`gen-tl-morning-log.json`、`gen-tl-noon-log.json`（含 request_id）；无生成图。
