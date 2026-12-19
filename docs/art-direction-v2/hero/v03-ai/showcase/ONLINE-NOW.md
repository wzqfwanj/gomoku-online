# 美术版本总览 · 线上部署记录（taskId `games-showcase-online-now`）

> 2026-12-19 18:3x · top 催「美术合集（所有版本）在线链接」；按 lead 指令：把 `docs/游戏美术版本总览.html`（52 图：1代2D→G0→C3D Batch1/2/3→v2 v0.1/v0.2→AI A/B/C/D/E/F/B1/E1→E1精修→歌单/音效）立刻做成线上页。

## URL
- **主**：**https://wkeeli.cn/gomoku/blender-preview/showcase/?v=4**（推荐发 top，带 cache-buster）
- **备用（新路径，绕旧缓存）**：**https://wkeeli.cn/gomoku/blender-preview/art/**
- `https://wkeeli.cn/gomoku/blender-preview/showcase/` 也 200；无斜杠 `.../showcase`、`.../art` 均 308→带斜杠 200。
- 说明：本机与 aliyun 本机多次 curl 均 200（15,994 B HTML）；top 之前 404 无法在服务端复现 → 最可能客户端/旧缓存；`?v=4` 或 `/art/` 可绕开。

## 做法（只做这一件；主站未动）
1. `docs/游戏美术版本总览.html` → `web/blender-preview/showcase/index.html`（原样内容；title「联机小游戏 · 美术版本总览（1–3 代）」）。
2. 52 张引用图按相对路径镜像 → 为加载速度压为 JPEG q83（最长边 1280、progressive）并改写 `src/href` 为 `opt/...jpg`；HTML 内不再引用 docs/外部路径；52 图全部 lazy。
3. 包 53 文件 / 7.5MB（原始 65–66MB 优化到 7.2MB 图 + HTML）；部署 dev `/opt/gomoku/web/blender-preview/showcase/` + 同包 `/opt/gomoku/web/blender-preview/art/`；旧 showcase 备份 `/tmp/showcase-prev-backup`（dev）。**未动主站**（`/opt/gomoku/web/index.html` sha256 前缀 `9316c1a3…` 未变）、Caddy/app/服务端未动。
4. 验证：`showcase/` 200（15,994B）、`?v=4` 200、`/art/` 200、`hero-v2/` 200、主站 200；**52/52 图 HTTP 200（并发全量，7.22MB，0 失败）**；无头 Edge 1440×1000 & 375×844：**52/52 loaded、0 broken、0 pageerror、0 console error、0 4xx/失败请求**；`scrollWidth=1440/375` 无横向溢出；页高约 11,230 / 18,246px（长滚动）。本机 + aliyun 各自 curl 均 200。
5. 截图：`online-now-shots/art-desktop-fold.png`、`art-desktop.png`（全页）、`art-mobile-fold.png`、`art-mobile.png`（全页）。
6. 备注：页面中的 52 张图已优化为 `opt/...jpg`，故内容与本地同源（仅体积/格式优化）；原 52 张 PNG 仍在 docs 原路径；`web/blender-preview` 被 gitignore，部署包本地在 `web/blender-preview/showcase/`（不随 git）；本文件为部署/验证记录。


## 2026-12-19 18:50 后续：E1 已上线主站
- showcase 已把 E1 从「预览」改为「✅ 已上线主站 https://wkeeli.cn/gomoku/」；加状态表 banner（第1代❌/第2代✅/第3代E1首页✅、内页仍C 3D）；旧 staging hero-v2 保留；`?legacy=1` 旧 C 回退；AI 说明见页脚/README。
