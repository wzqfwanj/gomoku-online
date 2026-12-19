# 统一公网展示页 SHOWCASE（当前唯一入口；内部文档 · taskId `games-showcase-unified`）

> **唯一发给 top 的入口 URL：`https://wkeeli.cn/gomoku/showcase/`**
> （带斜杠 **200**；**不带斜杠也 200 直接返回**（2026-12-19 22:22 起，不再 308；配合 `<base href="/gomoku/showcase/">` 相对资源正确）；静态、公开免登录；HTML `Cache-Control: no-store`。**兼容 alias：`/gomoku/gallery/` 与 `/gomoku/gallery` 也直接 200 同一页（22:26 起，不再 308；Caddy 同一 backend；`/gomoku/gallery/manifest.json` 亦 200 同 manifest），但对外只发 `/gomoku/showcase/`。**旧 `/gomoku/gallery/` 现也直接 200 同一页（兼容 alias，对外不宣传；主入口仍只发 `/gomoku/showcase/`）；旧 `/gomoku/blender-preview/showcase/` 作为「全部美术版本」历史页保留（页面内已链 `?v=6`，仍 200）。
> 长期规则：**所有待看/待选游戏美术素材都发到同一个 `/gomoku/showcase/`，只保留这一个入口 URL；每次发布生成新版本，旧版自动归档，当前图覆盖稳定路径；重跑同一脚本、同一 URL 自动更新。**

## 1. 当前版（页面顶部/`manifest.json` 为准）
- **当前版本**：`v20261219-2312`（updated `2026-12-19 23:12` CST；新增「**角色一致性 · before / after**」版块 + E1 水彩五子棋角色修正 v2）；**41 图**（时间线 9 + 内页双版本 6 + E1 实拍 4 + G0 3 + 三套美术 15 + 角色一致性 4[对照 1 + 三套 sheet 3]）；包 ~10MB（含 archive 1 份 `v20261219-2311`；更早版本已从 archive 精简保 ≤10MB，git 历史/发布包仍在）。
- **历史版本**：`v20261219-2311`（41 图；`archive/v20261219-2311/`）；更早版本已从 archive 精简以保 ≤10MB，均在 git 历史/发布包。`archive/index.html` 可回访；当前版页面导航/顶部/页脚均有「历史版本」入口。**已实测轮替**：… → `v20261219-2238`（三套美术）→ `v20261219-2311/2312`（角色一致性修正）；当前 `v20261219-2312`、archive `[v20261219-2311]`；archive 列表/快照 200。
- 内容（与上一版 gallery 相同）：
  1. **E1 时间线 · 待你选 A/B/C**（待选·未接入）：contact-sheet 大图 + 8 picks（桌面 6 段：清晨/上午/午后/黄昏/夜晚/深夜，段名+时间+主句+说明；手机清晨/深夜 2 张）；A/B/C 方案（A 原稿直接全量接入 ~1–1.5 天；B 先小修再全量 ~2–3 天（建议）；C 先保留日/夜两态 0 工时）；明确「**首页目前仍是日/夜 2 态，时间线尚未接入**；选定前不接、不假定选择」。
  2. **内页双版本 · 进行中**：五子棋 样张已出·待审（compare + contact-sheet + B 日/夜 + E1 日/夜 = 6 图）；连连看/大富翁 虚线圈占位；自动扫描 `inner-pages/`。
  0b. **角色一致性 · before / after（硬门槛）**：E1 旧内页 before FAIL → 新内页 after PASS 对照大图（日/夜 × 阿栗/小团 × 主页 canonical/旧内页/新内页）+ 三套 `_character-sheet` sheet + 结论 + 规则；`scan_character()`。
  0. **三套完整美术 · 24 张整页 mock（首轮 12/24）**：三套并排 compare（主页/五子棋）+ 三列套卡片（B 纸艺 / E1 水彩 / 粘土 × 主页/五子棋/连连看/大富翁，日/夜缩略或占位）+ 24 矩阵 + 口径/角色一致性声明；自动扫描 `three-sets/{b-paper,e1-watercolor,clay}/<page>-{day,night}.png`；本轮新出 B 主页、粘土主页、粘土五子棋（新 9×9 粘土棋盘）。
  3. **E1 新首页 · ✅ 已上线**：线上实拍 4 张（桌面日/夜、手机日/夜）+ 打开线上游戏 / `?legacy=1` 旧 C 回退按钮。
  4. **全部美术版本（1–3 代）**：G0 三风格联系表 + 按钮 → `https://wkeeli.cn/gomoku/blender-preview/showcase/?v=6`（历史总览页，保留）。
  5. **线上游戏**：`https://wkeeli.cn/gomoku/`；footer 含 AI 生成说明、当前版本、历史版本入口。
- 页面上显示：品牌「游戏美术 · 展示」、**当前版本**、最后更新时间、历史版本数、图片数、自动发布脚本名；导航含「历史版本」。

## 2. 版本化轮替规则（已实现）
- **版本号**：`vYYYYMMDD-HHMM`（若与上一版相同自动加秒）；每次 `publish_showcase.py` 运行 = 一个新版本。
- **当前稳定路径**：`/gomoku/showcase/assets/{timeline,inner/<game>,live,g0}/<稳定名>.webp` —— 新图**覆盖当前稳定路径**；HTML 给当前资源加 `?v=<version>` 破缓存。
- **归档旧版**：构建开始时，若本地 `web/showcase/manifest.json` 存在上一版（`prev.version != new`）：
  1. 旧 `assets/` → `archive/<旧版本>/assets/`；
  2. 旧 `index.html` → `archive/<旧版本>/index.html`（把「历史版本」链接改为 `../index.html`，其余相对资源指向归档自带 assets）；
  3. 旧 `manifest.json` → `archive/<旧版本>/manifest.json`；
  4. 更早的 `archive/<更旧>/` 原样继承（保留全历史）。
- **manifest.json 字段**：`version`, `updated_at`, `updated_at_cst`, `url`, `current[]`（每个当前条目：section/kind/title/src/source/w/h/bytes…）, `archive[]`（各历史版本：version/updated_at/path/index/manifest/items）, `archive_index`, `previous_version`, `counts`, `sections`, `assets_total_bytes`。
- **archive/index.html**：同入口下历史版本列表（当前版 + 各历史版；含缩略图、图数、时间、链接）；`archive/<ver>/index.html` 是**完整可回访快照**（自己的 assets + manifest）。旧图不抢当前展示。
- 归档目录示例：`/gomoku/showcase/archive/index.html`、`/gomoku/showcase/archive/v20261219-2209/index.html`、`.../assets/timeline/desktop-01-dawn.webp`。

## 3. 发布脚本 `scripts/publish_showcase.py`（替代旧 publish_gallery.py）
```powershell
# 正式发布（扫描 → 生成当前 + archive → 部署 dev /opt/gomoku/web/showcase/ + 镜像）
python scripts/publish_showcase.py
# 只本地构建（不部署；调试）
python scripts/publish_showcase.py --skip-upload
# 调试：不压缩（正式不要用）
python scripts/publish_showcase.py --no-optimize
```
**扫描源（只读，不动源文件）**
| 版块 | 源 |
|---|---|
| 时间线 | `docs/art-direction-v2/hero/v03-ai/e1-timeline/contact-sheet.jpg` + `picks/`（固定 8 名：`desktop-01-dawn…06-late.webp`、`mobile-mob-dawn.webp`、`mobile-mob-late.webp`） |
| E1 上线实拍 | `docs/screenshots/e1-live/home-{day,night}-{desktop-1440,mobile-375}.png` |
| 内页双版本 | `docs/art-direction-v2/inner-pages/{gomoku,llk,monopoly}/**`：`compare*`/`contact*`→ compares；`b-paper/**` 或顶层 `b-*`→B 纸艺；`e1-watercolor/**` 或顶层 `e1-*`→E1 水彩；其余→other；忽略 `_gen/ mock/ previews/ src/ online-now-shots/` |
| G0 | `docs/design/blender-samples/sheets/{a_clay_sheet,b_paper_sheet,c_watercolor_sheet}.png` |

- 纸纹兜底：构建时把 `web/assets/e1/paper-grain.webp` 复制到当前与各归档 `assets/e1/paper-grain.webp`；**CSS 改用相对 `url('assets/e1/paper-grain.webp')`**（配合 `<base href="/gomoku/showcase/">`；归档 base 重写 → 各自 archive 资产）→ `/gomoku/showcase/assets/e1/paper-grain.webp`、`/gomoku/gallery/assets/e1/paper-grain.webp`、`/gomoku/assets/e1/paper-grain.webp` 三路径均 200；浏览器实测请求 `/gomoku/showcase/assets/e1/paper-grain.webp` 200（当前/归档都加载 1 次成功）。
- 优化：Pillow → WebP q86（contact q88）；桌面 ≤1280、手机 ≤760、G0 ≤900；稳定名（`assets/timeline/desktop-01-dawn.webp`、`assets/inner/gomoku/compare.webp`、`b-gomoku-day.webp`、`e1-gomoku-day.webp` 等；未来 `b-paper/day.png` → `assets/inner/llk/b-day.webp`）。
- 部署：`web/showcase` → `scp -r` dev `/tmp/showcase-publish/` → 替换 `/opt/gomoku/web/showcase/`（规范副本）并镜像 `/opt/gomoku/web/blender-preview/showcase-unified/`（server 实际可服务目录）→ 存 `/opt/gomoku/showcase-releases/showcase-<version>.tar.gz`；若旧版存在先备份 `backup-showcase-before-<version>.tar.gz` / `backup-showcase-mirror-before-<version>.tar.gz`。
- **以后加内容**：把图放入对应源目录 → 运行 `python scripts/publish_showcase.py` → 同一 URL 出现新版本、上一版自动进 archive；无需改 HTML/URL。
  - 连连看/大富翁：`inner-pages/llk/{b-paper,e1-watercolor}/…` + `compare.jpg`；`inner-pages/monopoly/…`；
  - 五子棋现顶层 `b-gomoku-*`/`e1-gomoku-*`/`compare.jpg`/`contact-sheet.jpg` 也识别；
  - 时间线定稿/新稿：替换 `e1-timeline/contact-sheet.jpg` 与 `picks/` 同名 8 文件（A/B/C 文案在脚本 `TIMELINE_PICKS`/模板中；方案变更改脚本）；
  - E1 新实拍：覆盖 `docs/screenshots/e1-live/` 对应 4 文件；G0 覆盖 sheets。
- `--skip-upload` 本地构建也会轮替本地 `web/showcase`（本地为版本历史源，**不要删 `web/showcase`**，否则本地历史断档；远端 releases 可兜底）。

## 4. Caddy / 部署路径 / 回滚
- **dev**：`/opt/gomoku/web/showcase/`（规范，51 文件，~5MB，含 archive）＋镜像 `/opt/gomoku/web/blender-preview/showcase-unified/`（同 51 文件）。**未改 server.py；未重启 gomoku**（MainPID 56740 / NRestarts 0）；主站 index sha 仍 `60fc1cef22323f263db0aa77999624417c10c11e0afd98f2506fbd92dacdfb40`。
- **aliyun Caddy**（`/etc/caddy/Caddyfile`；备份 `Caddyfile.bak-before-showcase-noslash-20261219-2222`（最新），另有 `…-final-20261219-2212`、`…-unified-20261219-2210`）：
  - `handle /gomoku/showcase { header Cache-Control "no-store, max-age=0"; rewrite * /blender-preview/showcase-unified/index.html; reverse_proxy … }` → **无斜杠直接 200**（22:22 起，替代原 308）；
  - `handle_path /gomoku/showcase/*` 内加 `header Cache-Control "no-store, max-age=0"`；当前页 `<base href="/gomoku/showcase/">`；归档页 base 重写为 `/gomoku/showcase/archive/<ver>/`；
  - `handle_path /gomoku/showcase/* { rewrite * /blender-preview/showcase-unified{uri}; reverse_proxy http://180.76.180.249:8086 { header_up X-Forwarded-Prefix /gomoku; flush_interval -1 } }`；
  - `/gomoku/gallery` 与 `/gomoku/gallery/*` → **直接 200 同一 showcase 页**（22:26 起，不再是 308；`handle`/`handle_path` rewrite 到 `/blender-preview/showcase-unified{uri}`；仅作兼容 alias，对外只发 `/gomoku/showcase/`；备份 `Caddyfile.bak-before-gallery-alias-20261219-2226`）；
  - 旧 `/gomoku/blender-preview/showcase/` 历史总览页未动（200）；其他 `/gomoku/*` 路由未动；`caddy validate` Valid、`reload`（未重启 gomoku）。
  - 注：Caddy 里另有之前 `games-showcase-alias-caddy` 加的 alias 块，已一并替换；现在 `showcase-unified` 出现 3 次（注释/rewrite/备份名无关）。
- **回滚**：
  - gallery/旧展示：旧 `/opt/gomoku/gallery-releases/gallery-*.tar.gz` + `backup-gallery-*` 仍保留；若需回到旧 gallery 页面：把 Caddy 的 showcase/gallery 段恢复到 `Caddyfile.bak-before-showcase-final-20261219-2212`/`…-gallery-…` 并 reload（注意 Caddy 后续其他变更）；旧文件在 `/opt/gomoku/web/gallery` 与 `/opt/gomoku/web/blender-preview/gallery`。
  - showcase 回滚到某版本：`ssh dev 'rm -rf /opt/gomoku/web/showcase /opt/gomoku/web/blender-preview/showcase-unified && tar xzf /opt/gomoku/showcase-releases/showcase-<ver>.tar.gz -C /opt/gomoku/web && mkdir -p /opt/gomoku/web/blender-preview && tar xzf /opt/gomoku/showcase-releases/showcase-<ver>.tar.gz -C /opt/gomoku/web/blender-preview'`（tar 内为 `showcase/`；当前 release：`showcase-v20261219-220949.tar.gz`；旧版本也在 archive 内）。
  - 主站回滚仍用既有 `backup-web-before-e1-20261219-185026.tar.gz`（未动）。
- **备份现状**：本轮首次部署 showcase 无旧 `web/showcase`（故无 `backup-showcase-before-*`）；release tar 已存 `/opt/gomoku/showcase-releases/showcase-v20261219-220949.tar.gz`（5.08MB，含当前+archive）；下次发布将自动生成 `backup-showcase-before-<newver>.tar.gz` 与 mirror 备份。旧 gallery 备份保留。

## 5. 验证（2026-12-19 22:10 CST；无头 Edge 独立 profile）
- 公网：`/gomoku/showcase/` **200**（40,857 B）；**`/gomoku/showcase` 无斜杠也直接 200**（同 HTML；不再 308）；**`/gomoku/gallery/`、`/gomoku/gallery`、`/gomoku/gallery/manifest.json` 也 200 同一页/同 manifest**（兼容 alias；无头 Edge 三入口 22/22 loaded、0 error）；`manifest.json` 200（21,709 B）；`/archive/index.html` 200；`archive/v20261219-2209/index.html` + 其 assets + manifest 200；`/gomoku/gallery/` & `/gomoku/gallery` → **308 → `/gomoku/showcase/`**；旧 `/gomoku/blender-preview/showcase/?v=6` 200；`/gomoku/` 200。
- 1440×1000（带斜杠/无斜杠都测）：`scrollWidth=1440`；**22/22 图片 loaded、0 broken、0 pageerror、0 console error、0 4xx/失败**；字体 loaded；内容检查（当前版本 v20261219-220949、待你选 A/B/C、时间线尚未接入、日/夜 2 态、内页双版本、样张已出、制作中占位、E1 新首页已上线、全部美术版本、历史版本入口）全通过；archive 页 8 缩略图全载。
- 375×844：`scrollWidth=375`；**22/22 loaded、0 error/0 4xx/0 失败**；顶栏导航换行不截、卡片单列/2 列、无溢出；截图核对。
- 资源全量：22 图 + favicon + paper-grain = **24 个资源全 200**（当前资源 2.41MB；当前 `v20261219-2229` updated 22:29，archive `[v20261219-2226, v20261219-2221]`）；**paper-grain 现为相对引用 `assets/e1/paper-grain.webp`**；实测 showcase/、showcase 无斜杠、gallery/ 三入口浏览器请求 paper-grain 均 200（`/gomoku/showcase/assets/e1/paper-grain.webp`）、22/22 loaded、0 4xx；归档 v2226 22/22 loaded 且 paper-grain 走各自归档资产 200；`?v=...&x=1` 任意 query 200。
- 主站：`/gomoku/` 200；`/api/health` `{"ok":true,...}`；主站 index sha 未变；gomoku active/PID 56740/NRestarts 0；Caddy active。
- 截图：`docs/screenshots/showcase/showcase-desktop-fold.png`、`showcase-desktop-full.webp`、`showcase-mobile-fold.png`、`showcase-mobile-full.jpg`、`showcase-archive.png`。

## 6. 备注 / 局限
- 时间线 A/B/C 为基于现有 8 张稿给出的三种落地方案（A 原稿直接全量 / B 先小修再全量 / C 先保留日/夜两态）；**首页仍日/夜 2 态、时间线未接入**；等 top 选。
- 内页双版本：仅五子棋样张已出（静态整页设计 mockup，非真实可玩页面）；连连看/大富翁占位；自动扫描规则见 §3。
- 唯一入口 = `/gomoku/showcase/`；`/gomoku/gallery/` 已 308 到它；旧 `/gomoku/blender-preview/showcase/` 只作历史全版本页保留（本页链 `?v=6`）。不再发 C 盘路径。
- 旧 `docs/GALLERY.md` 已标注 superseded；以本文件为准。旧 `scripts/publish_gallery.py` 保留仅作历史（不再使用）。
