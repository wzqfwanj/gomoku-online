# 统一公网展示页 GALLERY（内部历史文档；已被 SHOWCASE 取代）

> **对外唯一入口（唯一发给 top 的 URL）：`https://wkeeli.cn/gomoku/showcase/`**
> **`/gomoku/gallery/` 与 `/gomoku/gallery` = 内部/兼容别名（alias）**：与 showcase 返回**同一页**（均 200，不再 308），**不再对外发送、不再作为独立入口**；内容/版本/轮替完全同一份。
> 当前规范发布脚本：**`scripts/publish_showcase.py`**；最新规则（版本化 `vYYYYMMDD-HHMM`、`archive/<旧版本>/`、`manifest.version/current[]/archive[]`、回滚）见 **`docs/SHOWCASE.md`**。
> 迁移记录：2026-12-19 22:10 起 `/gomoku/showcase/` 上线并成为唯一对外入口；22:26 起 gallery 改为直接 200 同页 alias（此前曾 308→showcase）；**URL 未改**。gallery 的旧发布脚本 `scripts/publish_gallery.py` 与旧 `/opt/gomoku/gallery-releases` 仅作历史/回滚保留，不再使用。
> 说明：下方为 gallery 时期（2026-12-19 22:00 及之前）的历史记录；凡与「唯一发 top = /gallery/」「gallery 为规范入口」相关表述均已失效，以本段为准。

## 1. 历史内容快照（2026-12-19 22:00 构建 v20261219-220025；**当前版/最新清单以 `/gomoku/showcase/` 与 `docs/SHOWCASE.md` 为准**）
- **顶部**：品牌「游戏美术 · 展示」+ 最后更新时间 + 自动发布版本号 + 锚点导航 + 图片总数。
- **① E1 时间线 · 待你选 A/B/C**（待选 · 未接入）：`contact-sheet` 大图 + 8 张 picks（桌面 6 段：清晨/上午/午后/黄昏/夜晚/深夜；手机清晨/深夜；每张带段名、时间、一句话、说明）+ **A/B/C 选项说明** + 明确状态「首页目前仍是日/夜 2 态，时间线尚未接入；选定前不接、不假定选择」。
  - 可选项（页面同款）：**A 原稿直接全量接入**（~1–1.5 天；保留已知细节：桌面折耳变直立/爪偏深棕/留白 38–47%/棋盘约 10×10）；**B 先小修再全量接入（建议）**（~2–3 天；优先免费额度，超出报批）；**C 先保留日/夜两态**（时间线留档，0 工时）。
- **② 内页双版本 · 进行中**：五子棋（**样张已出 · 待审**：`compare` + `contact-sheet` + B 日/夜 + E1 日/夜 = 6 图）；连连看 / 大富翁 = 「制作中」虚线占位，新图落地自动收录。
- **③ E1 新首页 · 已上线**：线上实拍 4 张（桌面日/夜、手机日/夜）+ 打开线上游戏 / `?legacy=1` 旧 C 回退按钮；注明当前仍日/夜 2 态、时间线未接入。
- **④ 全部美术版本（1–3 代）**：G0 三张联系表（A 黏土/B 纸艺/C 水彩）+ 按钮 → `https://wkeeli.cn/gomoku/blender-preview/showcase/?v=6`。
- **⑤ 线上游戏**：主站 `https://wkeeli.cn/gomoku/`；footer 含 AI 生成说明/自动发布信息。
- 当前共 **22 张图**（timeline 9 = contact 1 + picks 8；inner gomoku 6；E1 live 4；G0 3），资源 **~2.41MB**，全部 WebP（≤1280 宽）+ `loading="lazy"`（contact sheet/首屏主图按生成规则也 lazy；实测全载）；移动端 375 无横向溢出。

## 2. 自动发布脚本
**`scripts/publish_gallery.py`**（在仓库根目录执行；Python 3 + Pillow；需要本机 ssh/scp 可连 `dev`）：

```powershell
# 正式：扫描 → 生成 web/gallery → 上传 dev /opt/gomoku/web/gallery/（+镜像到可服务的 preview 目录）→ 公网同一 URL 更新
python scripts/publish_gallery.py

# 只生成本地（不部署；调试/预览）
python scripts/publish_gallery.py --skip-upload
# 调试：不压缩（正式发布不要用）
python scripts/publish_gallery.py --no-optimize
```

**脚本做的事**
1. 扫描本地源（只读，不动源文件）：
   | 版块 | 扫描源 |
   |---|---|
   | 时间线 | `docs/art-direction-v2/hero/v03-ai/e1-timeline/contact-sheet.jpg` + `picks/`（固定 8 个文件名：`desktop-01-dawn…06-late.webp`、`mobile-mob-dawn.webp`、`mobile-mob-late.webp`） |
   | E1 上线实拍 | `docs/screenshots/e1-live/home-{day,night}-{desktop-1440,mobile-375}.png`（4 张） |
   | 内页双版本 | `docs/art-direction-v2/inner-pages/{gomoku,llk,monopoly}/**`：`compare*`/`contact-sheet*`（总览）→ compares；`b-paper/**` 或顶层 `b-*` → B 纸艺；`e1-watercolor/**` 或顶层 `e1-*` → E1 水彩；其余顶层图 → other。忽略 `_gen/ mock/ previews/ src/ online-now-shots/` |
   | G0 | `docs/design/blender-samples/sheets/{a_clay_sheet,b_paper_sheet,c_watercolor_sheet}.png` |
2. 图片优化：Pillow 转 WebP q86（contact sheet q88），桌面 ≤1280 宽、手机 ≤760 宽、G0 ≤900；内容 hash 命名（`name-<sha1前8>.webp`）→ 更新自动缓存失效；写 `web/gallery/assets/**`。
3. 生成 `web/gallery/index.html`（全静态 HTML+CSS，无 JS、无外网字体/图片；`<base href="/gomoku/gallery/">` 使 slash/no-slash 都可加载相对资源）与 `web/gallery/manifest.json`（`updated_at`、`build`、counts、每项结构/源路径/宽高/bytes）。
4. 部署（`deploy()`）：
   - `ssh dev` 清空 `/tmp/gallery-publish` → `scp -r web/gallery` → dev 备份旧目录（若存在）→ 替换 `/opt/gomoku/web/gallery/` + 镜像到 `/opt/gomoku/web/blender-preview/gallery/` → 存 `/opt/gomoku/gallery-releases/gallery-<ts>.tar.gz`（可回滚）→ 输出 `DEPLOYED` / 大小。
   - **为什么有镜像**：dev 的 `server.py` 静态白名单只服务 `STATIC_FILES` + `/blender-preview/*` + `/assets/*`，不服务 `/gallery/*`；**未改 server.py**，把同一份 gallery 镜像进 `/blender-preview/gallery/`，由 Caddy 把公网 `/gomoku/gallery*` 精确映射到后端 `/blender-preview/gallery/...`。
5. 脚本结束打印 `[done] https://wkeeli.cn/gomoku/gallery/ (updated …, N images)`。

**以后加内容只需**：把图放进对应源目录（见下表）→ `python scripts/publish_gallery.py` → 打开同一 URL；页面顶部时间/版本/数量自动更新，`manifest.json` 同步更新。**不要改 HTML、不要换 URL**。
| 想加什么 | 放到哪（本地；不动源文件的其他变动） | 页面呈现 |
|---|---|---|
| 连连看双版本样张 | `docs/art-direction-v2/inner-pages/llk/compare.jpg`（或 contact）+ `llk/b-paper/*.{jpg,png,webp}` + `llk/e1-watercolor/*` | 连连看占位自动替换为对比图 + B/E1 图网格（按文件名 day/night 标日/夜） |
| 大富翁双版本样张 | `docs/art-direction-v2/inner-pages/monopoly/...`（同上） | 同上 |
| 五子棋新/改图 | `inner-pages/gomoku/b-paper/…` / `e1-watercolor/…` / `compare*.jpg`（现顶层 `b-gomoku-*`/`e1-gomoku-*` 也识别） | 自动收录/替换（内容 hash 变→URL 变→缓存失效） |
| 时间线 A/B/C 定稿/新 picks | 替换 `e1-timeline/contact-sheet.jpg` 与 `e1-timeline/picks/` 同名 8 文件（脚本按固定 8 名） | 时间线区更新（A/B/C 文案在脚本 `TIMELINE_PICKS`/模板中，按新方案改脚本再发布） |
| E1 线上新实拍 | 覆盖 `docs/screenshots/e1-live/home-{day,night}-{desktop-1440,mobile-375}.png` | E1 已上线区更新 |
| G0/全版本 | G0 sheets 覆盖；全版本用外链 showcase | 更新 |

## 3. 部署 / Caddy / 备份 / 回滚
- **产物位置**：本地 `web/gallery/`（生成物，随仓库提交，便于复现/回滚）；dev `/opt/gomoku/web/gallery/`（规范副本）+ `/opt/gomoku/web/blender-preview/gallery/`（server 可服务镜像，25 文件）；`web/blender-preview/` 被 gitignore（镜像只在服务器）。
- **Caddy（aliyun `/etc/caddy/Caddyfile`）**：2026-12-19 22:00 新增精确两条（仅 `/gomoku/gallery` 与 `/gomoku/gallery/*`，位于 `redir /gomoku /gomoku/ 308` 前）：
  - `handle /gomoku/gallery { rewrite * /blender-preview/gallery/index.html; reverse_proxy http://180.76.180.249:8086 { header_up X-Forwarded-Prefix /gomoku; flush_interval -1 } }` → **无斜杠直接 200**（非 308）
  - `handle_path /gomoku/gallery/* { rewrite * /blender-preview/gallery{uri}; reverse_proxy … }`
  - 备份：`/etc/caddy/Caddyfile.bak-before-gallery-20261219-2200`；`caddy validate` → Valid；`systemctl reload caddy`（未重启 gomoku；未动主站/其他路由）。
  - 注：`gallery` 字符串只在新增注释里出现 1 次，其他 `/gomoku/*` 路由不变；`/gomoku/`、`/gomoku/blender-preview/showcase/`、`hero-v2/` 均复测 200。
- **未动**：主站 `web/index.html`（sha256 仍 `60fc1cef22323f263db0aa77999624417c10c11e0afd98f2506fbd92dacdfb40`）、玩法/API/服务端 `server.py`（未改未重启；gomoku active MainPID `56740` NRestarts `0`）、时间线（未接）、内页样张源文件。
- **备份/回滚**：
  - dev `/opt/gomoku/gallery-releases/gallery-<ts>.tar.gz`：每次发布留一份（当前 21:58/21:59/22:00 三份）；回滚到某版：`ssh dev 'rm -rf /opt/gomoku/web/gallery /opt/gomoku/web/blender-preview/gallery && tar xzf /opt/gomoku/gallery-releases/gallery-<ts>.tar.gz -C /opt/gomoku/web && mkdir -p /opt/gomoku/web/blender-preview && tar xzf /opt/gomoku/gallery-releases/gallery-<ts>.tar.gz -C /opt/gomoku/web/blender-preview'`（注意 tar 内是 `gallery/`）。
  - 每次覆盖前旧目录：`/opt/gomoku/backup-gallery-before-<ts>.tar.gz`、`/opt/gomoku/backup-gallery-mirror-before-<ts>.tar.gz`（同内容）。
  - Caddy 回滚：如无更晚 Caddy 改动，`cp /etc/caddy/Caddyfile.bak-before-gallery-20261219-2200 /etc/caddy/Caddyfile` → validate → reload；或只删 `games-unified-gallery` 那段。**回滚 gallery 不影响主站**（主站未动）。
  - 回滚后如需恢复页面：`python scripts/publish_gallery.py` 或从 git 检出 `web/gallery` 再上传。
- **新路径避免旧缓存**：`/gomoku/gallery/` 是新路径（此前 404），图片带 hash 文件名，HTML `Cache-Control: no-cache`；每次构建 `build/updated` 更新。

## 4. 验证（2026-12-19 22:00 CST；无头 Edge 独立 profile）
- 公网：`https://wkeeli.cn/gomoku/gallery/` **200**（38,233 B）；**无斜杠 `.../gallery` 也 200**（非 308）；`manifest.json` 200；favicon 200；**23 个资源引用（22 图 + favicon）全 200**（并发实测 2.41MB，0 失败）。
- 1440×1000：`scrollWidth=1440` 无横向溢出；页高约 7622；**22/22 图片 loaded、0 broken、0 pageerror、0 console error、0 4xx/失败请求**；字体 loaded；内容检查（待选 A/B/C、时间线尚未接入、日/夜 2 态、内页双版本、样张已出、连连看/大富翁占位、E1 已上线、全部版本）全通过。
- 375×844：`scrollWidth=375` 无横向溢出；页高约 12157；**22/22 loaded、0 error/0 4xx/0 失败**；顶栏导航换行不截断；卡片单列/2 列、无溢出；截图核对。
- 回归：主站 `/gomoku/` 200；`/api/health` 200；showcase `?v=6` 200；hero-v2 200；主站 index sha 未变；gomoku 未重启（PID 56740 / NRestarts 0）；Caddy active。
- 截图：`docs/screenshots/gallery/gallery-desktop-fold.png`、`gallery-desktop-full.webp`、`gallery-mobile-fold.png`、`gallery-mobile-full.jpg`、`qa-mobile-inner.jpg`、`qa-mobile-timeline.jpg`（超长移动整页另存 JPEG/WebP 以适配格式限制）。

## 5. 已知说明 / 局限
- 时间线 A/B/C 是**我方基于现有 8 张稿给出的三种落地方案**（A 原稿直接全量 / B 先小修再全量 / C 先保留日/夜两态）；**等 top 选，未接线上**；页面已明确写「首页目前仍是日/夜 2 态，时间线尚未接入」。
- 内页双版本：目前**只有五子棋整页样张**（B 纸艺 + E1 水彩，日/夜）；连连看/大富翁为虚线占位（制作中）；样张为静态设计拼贴，非真实可玩页面。页面文案/估价/局限与 `inner-pages/gomoku/ASSETS-INVENTORY.md` 一致。
- 全版本总览仍指向既有 `showcase/?v=6`（52 图）；本页 G0 仅展示三风格联系表作沿革入口。
- 页面 `noindex,nofollow`（预览展示性质，非 SEO 页）；公开可看无登录；未放 references/boards/内部评审/KEY；AI 生成说明在 footer/各节。
- 移动整页极长（~12,000 CSS px，图多），已 lazy；如需更短可后续拆锚点/折叠（不影响当前）。
- 发布脚本首次部署时已用 `backup-web-before-e1…` 等历史备份；本轮新增 gallery 自己的 releases/backup；Caddy 备份名见 §3。