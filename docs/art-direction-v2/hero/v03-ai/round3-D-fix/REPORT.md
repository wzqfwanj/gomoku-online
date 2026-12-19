# D 定点修整（round3）· 被百炼 Arrearage 阻断报告 + 已交付预览/盲测

> taskId `art-v2-ai-round3-D-fix` · 2026-12-19 · 依据 lead：D（短 prompt 竖版，`hero-v03-ai/hero-v03-AI-D-1440.png`；46:54、9×9 有子、手机 4:5、无水印、125KB）为目前最强；要求优先修 **四卡→三卡、白子更圆、狐爪指节**（可选狐脸/降金），其余不动；每轮 ≤4 张；完成后做本地预览 `hero/v03-ai/preview/` + 盲测包（D 修后 vs 线上 C）；费用未知→就此停止继续生成，除非 top 说再修；若 top 转约稿/A/B，按他。

## 0. 结论：D 修整未能执行（百炼欠费），已停止生成
尝试第 1 轮 D 定点 edit **`bl image edit`**（输入 `gen-r2-short-edit/r2shortedit_001.png`；prompt `prompts/FIX-D-r1.txt`：四卡→三卡、圆形白子+墨线+蜜光、拇指+食指指节、狐脸微调/降金；`--size 3:4 --n 4 --watermark false --prompt-extend false`）→ **2 秒失败**：
`http_status=400, api_code=Arrearage, request_id=fb0d6f90-6bbf-9631-93ec-54f98c3e95eb`，message「Access denied… overdue payment」。
**已立即停止所有 AI 调用、不再重试**。本轮 **0 张生成**（1 次失败请求）；**D 原图/合成/手机/四卡/白子/狐爪均未改动**；不冒充修好。  
累计成功生成仍 **13 请求 / 38 张**（此前 A-fix 3/11、short轮 5/13、round1 5/14）；费用仍无法查（Console 未登录）→ **请以百炼账单为准并处理充值/账户状态**；在此之前不再生成。

## 1. 已做（不用生成的部分）
### 1.1 本地预览 `hero/v03-ai/preview/`（真实首页模拟；未动线上/web）
- `preview/index.html`（桌面 1440×900；1280 以下自动等比缩放）：使用 **D 当前版**（左 46% 插画/右 54% UI）；三游戏章节行 → **现有线上游戏 `https://wkeeli.cn/gomoku/`**（新窗口；现有 SPA 无独立游戏深链，进入后点「创建房间」）；入房表单：输入 6 位房号 → 新窗口打开 `https://wkeeli.cn/gomoku/?room=CODE`（现有 `?room=` 自动入房）；**「切到旧 C 版对比」** → 显示线上 batch3 旧 C 首页截图 + 回退说明；本地静态、不含真实创建房间接口；不部署。`desktop-preview-1440.png` 留档。
- `preview/mobile.html`（375×844 @2x 截图 `mobile-preview-375x844.png`）：D 手机版 4:5 + 紧凑 UI；三行→线上游戏，入房→`?room=`；切旧 C 手机截图；顶部/底部说明；无横向溢出。
- 预览使用 D 当前版；**四卡/白子/狐爪仍为未修状态**；预览顶部/底部已注明「AI 底图 + 我方 UI；四卡/白子/狐爪待修」。
- 未改 `web/`、未部署、未动线上；旧 C 回退仅为本地展示（真回退需旧 C 备份/切回，现有线上仍旧 C）。

### 1.2 盲测包 `hero/v03-ai/blind-test-D/`（桌面 + 手机；不显示 KEY）
- `index.html`（桌面 A/B + 手机 A/B；不显示 KEY）；`desktop-A.png` = 当前线上 C；`desktop-B.png` = **D 当前未修版**；`mobile-A.png` = 线上旧手机截图；`mobile-B.png` = D 手机预览；`盲测表单.md`（Q1–Q4 + lead 统计表）；`KEY.md`（评审结束前不看；注明 B 为 D 当前未修版、四卡/白子/狐爪待修；如充值修整应换图重测）；`README.md`。
- **注意口径**：这是「D 当前版 vs 线上 C」的方向验证；因 D 未修（4 卡/白子/狐爪），若开放题出现「像 AI/素材/模板/低模」按 0 人门槛判不通过；若只出现「像矢量/简单卡通/不够高级」归因质感；**未过盲测/合规不部署**。若 top 先充值再修 D，建议修后换 B 图重测（或报告注明修整前）。
- 建议评审 ≥5 人（lead/咨询/独立/目标用户）；统计→`HERO-REVIEW-v03-D.md`。

### 1.3 文档/索引更新
- `round2.html`（D 画廊）顶部加：当前 lead/top 评估 D 最强；**D 定点修整因 Arrearage 未执行**；链接 preview / blind-test-D / round3-D-fix/REPORT；B1/A-fix E 仍为备选（咨询推荐 B1）。
- `index.html` 顶部加 D 当前主推 + round3/preview/blind 链接（B/B1、A/E 保留）。
- `AI-TRIAL-REPORT.md §9` 末尾补：D 修整 round3 阻断说明；`round2.html`/`index.html` 更新；`preview/`、`blind-test-D/`、`round3-D-fix/REPORT.md`。
- `prompts/FIX-D-r1.txt` 已保存（可直接复用：充值后 1 轮 ≤4 张；若修复不理想再 ≤4 张；**不再无限抽**）。

## 2. 修了什么 / 哪些没动（如实）
| 修点 | 状态 |
|---|---|
| 四张卡→三张（去重复蘑菇；蘑菇/雏菊/橡果；扇开不挡棋盘） | **未修**（Arrearage；D 仍 4 张） |
| 白子更圆、墨线+微高光（别像水滴/小圆石） | **未修**（D 原样：圆但略小、有轻微不规则；已有蜜金高光） |
| 狐爪加指节/自然捏子（减手套感） | **未修**（D 原样：浅橘手+深棕指尖/拇指食指形；略简） |
| （可选）狐狸脸别太迪士尼、金/暖色收敛 | **未修**（D 原样；狐狸脸偏写实/迪士尼、金器偏金） |
| 构图/角色/棋盘/道具/手机 4:5/无可见水印/125KB | **保持不动**（D 原始/合成/手机/WebP 未改） |
| 本地预览 / 盲测包 / 报告 / 索引 | **已做**（见 §1） |

## 3. 待办 / 选择
1. **充值恢复后**：跑 `FIX-D-r1.txt` 1 轮（≤4 张）→ 若 OK 再 1 轮细修（≤4 张）；然后 B/D 手机同步（现有 D 手机可用；修后需重出或 edit 4:5）；重跑盲测（换 B 图）。预计新增 ≤8 张 + 可能手机 3 张；费用先确认。
2. **不充值/时间优先**：可用 D 当前版作方向验证候选（四卡/白子/狐爪为已知偏差）；或选 B1（`b-fix/`，咨询推荐；同样图像级未修、手机缺） / A-fix E（`round2/`，手机全；但棋盘非9×9、约51:49、A 风格）。**三者均不建议原图直接上线**。
3. **转约稿**：`commission/` 已备；D/B1 可作 target 参考；若 top 说转约稿 → 立即停 AI。
4. **合规**：AI 生成图商用需核百炼/qwen-image-3.0 条款/输出权利、AI 标识披露、保留 prompt/模型/时间/记录；不冒充真手绘；不用第三方参考图；未过盲测/合规不部署。

## 4. 文件索引
```
hero/v03-ai/
  preview/ index.html, mobile.html, oldC-desktop.png, oldC-mobile.png,
           desktop-preview-1440.png, mobile-preview-375x844.png
  blind-test-D/ index.html, desktop-A/B.png, mobile-A/B.png, 盲测表单.md, KEY.md, README.md
  round3-D-fix/ REPORT.md
  prompts/FIX-D-r1.txt
  hero-v03-AI-D-1440.png|webp|html + hero-v03-AI-D-mobile-750x1688.png|webp|html（D 当前版，未改）
  round2.html / index.html / AI-TRIAL-REPORT.md（已更新）
```
