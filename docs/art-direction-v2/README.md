# 美术方向 v2 重置 · 工作目录

> **taskId**：`art-direction-v2-engineering`（工程/素材源） × 咨询 moodboard（`游戏平台 / 咨询`，session-9ed65f79…）  
> **状态（2026-12-18 20:40）**：首批工程结论已交付；咨询 moodboard 进行中（`references/_candidates/`、`boards/`）。**不动线上/未改 `web/`/未开 dev2/未开 Batch4**；只写文档与内部参考。  
> **线上**：当前 C 3D 版保持不动（暂不回退；等 v2 方向 + 1 张 hero 过闸后整体替换）。

## 给 lead 的 30 秒结论

- **别在 C 3D 上继续加**：问题是审美系统（低模造型+水彩滤镜+对称舞台+粉彩低对比+奶油卡片 UI），不是素材数量。  
- **推荐 Route C · 手绘主导混合**：3D（CC0/Blender）仅做构图/透视/光影/景深/底材的预演；**成片必须手绘/重绘统一，不直接上 3D/低模/素材拼贴**；UI/图标/角色全部重做；keep 字体（WenKai）/纸纹/功能语义/SFX/音乐。  
- **素材源**：Poly Haven / Kenney / ambientCG = CC0 底材/预演；Quaternius 逐包 CC0 vs QAL；Sketchfab 逐模型；OGA/itch 逐条（免费≠可商用）；公版绘本参考为主；**没有可直接下载的顶级角色包 → 角色/hero 原创/约稿**。  
- **成本**：hero 1 张 **8–14h 内部（2–3 天）或约稿 1.5–2.5 人日**；最小全套 **10–15 人日/2–3 周**；**不用 dev2**。  
- **先做 1 张 hero**：3 缩略→选 1→色稿/角色设定→成片→**≥5 人盲测 ≥4/5 选新、0 人「像素材/AI/模板/低模」**→才铺开；不过闸就停/改约稿。  
- **等 lead 拍板**：① 批准 C？② 内部先做缩略+色稿→约稿 hero/4 角色（推荐）还是内部全套？③ hero 试点只做日间+允许新版式？④ 线上保持 C 不动到 v2 过闸？

## 文件索引

| 文件 | 内容 |
|---|---|
| **[ENGINEERING-FEASIBILITY.md](ENGINEERING-FEASIBILITY.md)** | **主报告（给 lead）**：结论/推荐/源要点/资产盘点摘要/验收/成本/决策/咨询同步 |
| [SOURCES.md](SOURCES.md) | 素材源清单：Kenney / Quaternius / Poly Haven / Sketchfab / OpenGameArt / itch / 公版绘本·馆藏 / 现有字体；逐源许可/下载/格式/Web-Blender/风险 + 实测证据 + License Ledger 流程 |
| [ASSET-AUDIT.md](ASSET-AUDIT.md) | 现有资产盘点（82 位图/2.51MB、旧 SVG、字体、UI 皮肤）；**留/重做**逐项；为什么当前丑的 10 个根因 |
| [ROUTE-EVALUATION.md](ROUTE-EVALUATION.md) | A 自绘 2D / B CC0 3D+Blender / C 手绘主导混合：质量、人/机时、首屏体积、许可、可复现性、综合评分、推荐 C、约稿加速器 |
| [ACCEPTANCE-CRITERIA.md](ACCEPTANCE-CRITERIA.md) | **Art Quality Gate**：配色/明度（hex/60-30-10）、构图/安全区、角色比例/眼睛/剪影、光影/材质、细节密度、UI/版式、技术预算、盲测/分阶段闸门、红线速查 |
| [HERO-PILOT-PLAN.md](HERO-PILOT-PLAN.md) | **先做 1 张 hero**：3 缩略→色稿→成片→盲测；规格（2880×1800、桌面≤350KB、手机≤180KB）、步骤/成本、交付目录、STOP 条件 |
| `references/_candidates/`（**本地/内部，gitignored**） | 咨询收集的参考候选：Cozy Grove、Spiritfarer、A Short Hike、Tiny Glade、绘本（Potter/Klassen/Jeffers/Ellis 等）；Steam 截图/扫描仅内部参考，不入公开 repo、不进游戏 |
| `research/`、`boards/`（**本地/内部，gitignored**） | 咨询研究 JSON/联系表/moodboard（进行中）；最终 `MOODBOARD.md` 由咨询产出后在此索引 |
| `hero/`（待批准后创建） | 1 张 hero 试点产物（缩略/母版/导出/对照/评审记录）；**过闸前不进 `web/`** |

## 咨询同步

- 已对齐：咨询做参考研究/moodboard；我做素材源 & 工程可行性；20:33、20:40 两次同步（方向/交付/公开 repo 不可放参考图/最终板路径）。
- 咨询当前候选（文件名推断）：`cozy-grove`、`spiritfarer`、`tiny-glade`、`books/{potter-*, klassen-*, jeffers-*, ellis-*}`、`research/_steam-{a-short-hike,cozy-grove,dorfromantik,gris,little-witch,ori-wotw,spiritfarer,stardew-valley,tiny-glade}.json` → **方向信号：手绘童书/治愈系（Cozy Grove/Spiritfarer 式角色+场景）+ 经典绘本**，与工程推荐 C 一致；最终以咨询 `MOODBOARD.md`/`boards/` 为准。
- 参考图/Steam 截图/绘本扫描**不入公开 repo**：`.gitignore` 已忽略 `references/`、`research/`、`boards/`；只提交文字 md。  
- 若咨询最终方向改为极简编辑插画/立体绘本：工程结论仍为 **C 手绘主导**，仅调整 3D 预演比例/验收阈值；盲测与 hero 闸门不取消。

## 本轮不做什么（硬约束）

- ❌ 不开 Batch4、不往 C 3D 加图/滤镜/贴纸、不部署任何 C 新图。  
- ❌ 不动线上（`web/`/`server.py`/Caddy/预览），不重启 gomoku。  
- ❌ 不开 dev2、不下载/购买/批量抓取素材；不把第三方 raw/Steam 截图/绘本扫描入 git 或进游戏。  
- ❌ 不在方向未定/hero 未过闸前铺开全套、不换 `web/assets/`、不改测试/文案/规则。
