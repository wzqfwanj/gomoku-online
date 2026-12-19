# AI 试稿 · 停止生成 / Arrearage 状态总表（taskId `art-v2-ai-stop-arrears`）

> 2026-12-19 · 当前状态：**已停止所有 AI 调用；等 top 决定（充值继续 B1/B2 图像级修整 / 用现有 E 或 D / 转约稿）；未定前不再产生任何 AI 费用。**  
> 未部署、未动 `web/`/线上/dev2、未删旧 A/B/C/D/E/F/B1；未联系画师/未采购。

## 0. 一句话状态
- **AI 生成累计成功 38 张 / 13 请求**；**欠费后 0 张成功**；共有 **2 次失败尝试**（B1 R1、D R1；均 `HTTP 400 / api_code Arrearage`，各 2s 返回，0 张），**均未重试**，之后未再调用。**费用以百炼账单为准**（Console 未登录查不到；此前预算意向 ≤¥10–15，38 张无法确认是否超）。
- **合规提醒**：AI 图未过盲测/合规/条款核验前**不部署**；上线前核对百炼/qwen-image-3.0 条款与输出权利、AI 标识披露，保留 prompt/模型/时间/编辑记录，不冒充真人手绘，不用第三方参考图/画师图。

## 1. 候选现状（不删任何旧版）
| 候选 | 文件 | 状态/定位 |
|---|---|---|
| **D**（短 prompt 竖版 + 补子 edit） | `hero-v03-AI-D-1440.png`（WebP 125.0KB）+ `hero-v03-AI-D-mobile-750x1688.png`（138.1KB）；`round2.html` | **lead/top 评估「目前最强」**：严格 46:54、9×9 有子、手机 4:5、无可见水印；**4 张卡→应为3、白子略小、狐爪偏手套待修**（D-fix 因 Arrearage 未执行） |
| **B1**（B 原图 + UI/纸面修正 + 复核微调） | `b-fix/hero-v03-AI-B1-1440.png`（WebP **154.8KB**）；`b-fix/index.html`；`b-fix/REPORT.md` | **咨询复核（9ea2400）：桌面主候选成立**：纸面接缝/暖褐书脊/UI 上移/音乐条统一基本到位；约 **52:48（UI 内容 x≈782≈54:46）**；**图像级未改**；**B 手机 4:5 仍缺**（`mobile-fallback.html` 为旧过渡，以 E1 为准） |
| **E1**（E 场景 + B1 口径 UI/纸面） | `e1/hero-v03-AI-E1-1440.png`（155.8KB）+ `e1/hero-v03-AI-E1-mobile-750x1688.png`（113.7KB）；`e1/index.html`；`e1/REPORT.md` | **全端兜底备选**（桌面+手机同场景；手机为 E 独立 4:5 edit）；0 新生成；棋盘非9×9、约52:48；E1 盲测 `e1/blind-test/` |
| **A-fix E**（A 底图两轮 edit） | `round2/hero-v03-AI-E-1440.png`（154.6KB）+ `round2/hero-v03-AI-mobile-750x1688.png`（113.8KB）；`round2/index.html` | A 备选；圆白子/浅橘手/折耳/三卡/水彩更丰富；棋盘仍非 9×9、约 51:49；**手机 4:5 为 E 自己场景（独立 edit）**，可作手机整页候选 |
| **B 原 / A 原 / C** | `hero-v03-AI-{A,B,C}-1440.png` 等 | 保留；C 不推荐（仅质感参考）；A 原白子像水滴/深棕手套 |
| v0.2.1 | `hero/v02/hero-v02-1440.png` | 内部原创基线，不再当 hero 主推 |

## 2. 本轮（stop-arrears）做了什么（全部 0 生成）
- **B1-UI 核对/落文档**（已在 `b-fix/`）：采样 B 奶白纸色 `#FBF7EA`、去右页色温接缝、26px 极淡书脊、UI 上移约 10px、统一浅色音乐条、接受 **约 54:46**；`compare-v021-vs-AI-B1.png`、`compare-B-vs-B1.png`、`b-fix/REPORT.md`、`b-fix/index.html`、`index.html`、`AI-TRIAL-REPORT.md §10`、`README.md` 均已就位。
- **手机 4:5 过渡版**：`b-fix/mobile-fallback.html` — 暂用现有 **E 场景**手机整页（`round2/hero-v03-AI-mobile-750x1688.png`），**页面显著标注「非 B/B1 独立生成；仅版式过渡预览；不要当 B1 手机盲测图或上线图」**；`b-fix/blind-test/` 仍仅桌面（A=线上 C，B=B1）；**不用 E 手机图冒充 B1**。
- **D 现状**：`round3-D-fix/REPORT.md`、`preview/`（D 桌面/手机真实首页预览）、`blind-test-D/`（A=线上C，B=D 当前未修版；桌面+手机；Q1–Q4；KEY 隐藏）均已交付；未改 D 图；**未做任何需要 AI/人工修图的 9×9 棋盘/3卡/狐爪**。
- **不做的**：不再生成/不重试；不做 9×9 叠线/3卡/狐爪/蓝鸟等图像级修改（待 top 决定充值或约稿或选现有 E/D）；不部署。
- **更新**：`round2.html`、`index.html`、`AI-TRIAL-REPORT.md §9/§10/§11`、`README.md`、`b-fix/REPORT.md`、`b-fix/mobile-fallback.html`、本文件。

## 3. 调用/费用台账（如实）
| 阶段 | 请求 | 成功图 | 备注 |
|---|---|---|---|
| round1（P1/P3/edit） | 5 | 14 | 16:9 2688×1536；无可见水印 |
| short轮（edit-left、short、补子、short2、1664 像素测试） | 5 | 13 | 3:4 1728×2368；1664×928；无水印 |
| A-fix（R1 4 + R2 4 + 手机 3） | 3 | 11 | 16:9 / 1536×1920（4:5） |
| **合计成功** | **13** | **38** | **全部成功，无报错/无额度拦截（此前）** |
| 欠费后 B1 R1（失败） | 1 次失败 | 0 | `Arrearage`, HTTP 400, 2s, request `f79ac9fc-4072-98e3-937f-6ea572033f96`；未重试 |
| 欠费后 D R1（失败） | 1 次失败 | 0 | `Arrearage`, HTTP 400, 2s, request `fb0d6f90-6bbf-9631-93ec-54f98c3e95eb`；未重试 |
| 之后 | 0 | 0 | **不再调用，等 top** |

- 确切费用：`bl usage summary` → Console 未登录（exit 3）；API JSON 无 usage/cost；**以百炼账单为准**；38 张可能接近/超出「≤¥10–15」意向，无法确认。
- `bl` 本机 2.24.0（npm 2.25.0 未升级）；`--size` / `--watermark false` 在此前成功调用中生效（16:9→2688×1536、3:4→1728×2368、1536*1920→4:5、1664*928→1664×928；raw 底右无水印）。只上传我方自己的图（A/B 原图、v0.2.1 裁剪、自生成图）；**未上传第三方参考图/画师图**。

## 3.1 咨询 B1 复核（`9ea2400`）后更新（0 新生成）
- 咨询：**B1 纸面/书脊/UI上移基本到位，同意作为桌面主候选**；但仅 UI 层、B 手机缺 → 「桌面候选」非「全端可上线」；建议把 B1 口径套到 E 得 **E1（桌面+手机）** 作全端兜底，给 top「B1 桌面主候选 + E1 全端兜底备选」。
- 已做：B1 微调（纸面渐变提前到 x≈715–725 起、覆盖到 x≈805–810；x≈700–812 带叠纸纹；书脊改暖褐 #7A6448、24px、5–6%）；`b-fix/hero-v03-AI-B1-1440.png`（WebP 154.8KB）；版式口径统一为 **约52:48（UI 内容起点约54:46）**，lead/咨询两口径均接受；B1 图像级仍未改。
- **E1**：`e1/hero-v03-AI-E1-1440.png`（155.8KB）+ `e1/hero-v03-AI-E1-mobile-750x1688.png`（113.7KB；E 场景独立 4:5，非桌面裁切）；`e1/index.html`、`e1/REPORT.md`、`e1/blind-test/`（A=线上C，B=E1；桌面+手机；Q1–Q4）、`compare-B1-vs-E1.png`、`compare-v021-vs-E1.png`。**0 次 AI 调用、0 新图**。
- 定位：**B1 = 桌面主候选**；**E1 = 全端兜底备选**（桌面+手机同场景齐全）；D = lead/top 评估最强（46:54、9×9有子、手机4:5；四卡/白子/狐爪待修）；A/B/C 旧图保留。三者均**不建议原图直接上线**；欠费/等 top 期间不调用 AI。

## 4. 等 top 决定（未定前不产生任何 AI 费用）
1. **充值 → 继续 B1/B2 图像级修整**（`prompts/FIX-B-r1.txt`：棋盘9×9/3卡/金杯→1–2/折耳65–75%/灰蓝鸟/降金/蓝影；每轮 ≤4 张、≤2 轮）+ B 同场景手机 4:5（3–4 张）；修后换盲测 B 图重测。或同样方式修 D（`prompts/FIX-D-r1.txt`：4卡→3卡/白子/狐爪；≤4 张/轮）。
2. **不充值 / 用现有**：D 当前版（最强；四卡/白子/狐爪待修；手机 D 已有）或 E（手机一致；棋盘非9×9、约51:49）或 B1（约54:46；手机用 E 过渡并标注非 B）；三者均**不建议原图直接上线**。
3. **转约稿**：`commission/` 已备（brief/sourcing/zip 5.5MB；未联系/未付款）；D/B1 可作 target 参考；**top 说转约稿 → 立即停 AI**。
4. **盲测**：`blind-test-D/`（C vs D，桌面+手机）与 `b-fix/blind-test/`（C vs B1，仅桌面）已备；v0.2.1 旧盲测暂缓；**未过盲测/合规不部署**；读结果把「像 AI 插画/商业童书」与「方向不好看」分开统计。

## 5. 关键路径
- 总览：`index.html`；D 画廊：`round2.html`；B1：`b-fix/index.html`；A-fix：`round2/index.html`；预览：`preview/index.html`、`preview/mobile.html`；盲测：`blind-test-D/index.html`、`b-fix/blind-test/index.html`；报告：`AI-TRIAL-REPORT.md`、`round3-D-fix/REPORT.md`、`b-fix/REPORT.md`、`AI-TRIAL-REVIEW-consult.md`；图像：`hero-v03-AI-{A,B,C,D,E,F,B1}*`、`round2/`、`b-fix/`；约稿：`commission/`。
- 原始未提交：`gen-*/`、`*-log.json` 本地保留（gitignored）；欠费日志含临时签名 URL 未提交。
