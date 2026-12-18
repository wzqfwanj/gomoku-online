# wkeeli.cn 整站不可达 · 游戏平台侧排查回执（2026-12-18）

> taskId：`wkeeli-outage-games-1`（来源 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> 结论：**非游戏平台本轮改动导致**。游戏平台只改了 `/gomoku/` 的只读静态白名单（`server.py`）并重启过 `gomoku` 子服务；**没有改 Caddy、没有改 systemd unit、没有改防火墙、没有动 aliyun/hub/lst**；最后一批 dev 变更在约 08:20–08:32 完成并线上验证 200，之后 08:40–08:45 只做本地集成/GitHub push，**未触碰 dev/aliyun**。当前本机到 dev/aliyun/wkeeli 全部超时，无法读取服务状态或执行回滚（回滚命令已备，见 §4）。

> **09:05 根因已由 source/lead 查明（无需再排查代码/服务）**：**阿里云账号欠费**（费用与成本：账户可用额度 **¥-0.06**，已欠费，待还款 **¥60.53**）→ 欠费封公网 egress，wkeeli.cn / hub 全不可达。source 通过 ECS Workbench 已确认：**机器运行中、Caddy/gunicorn/sshd 正常、本机 127.0.0.1 有响应，但 ECS 出公网 100% 丢包**；**不是程序/Caddy/游戏平台部署问题**。已告知 top 交费；恢复后公有云出网即通。  
> taskId `wkeeli-outage-games-2`：**暂停手动部署重试**；不修改服务器网络/账号设置；已备好本地预览页/部署脚本/低频率自动守候（见 §6），一旦 `https://wkeeli.cn/gomoku/` 恢复 200 自动发布 G2 Batch1 预览并跑线上自测；Batch1 主站部署脚本另备（手动触发）。

## 1. 我方操作时间线（全部可核对）

| 时间（Asia/Shanghai） | 操作 | 目标 | 结果 |
|---|---|---|---|
| ~08:18–08:19 | 只读查看 `/etc/caddy/Caddyfile`（`ssh aliyun "grep ..."`） | aliyun（只读） | 未修改任何 Caddy 配置 |
| ~08:20:42 | 部署预览 gallery：scp `blender-preview-20261218-082042.tar.gz`、`server.py`（新增只读 `/blender-preview/` 白名单）→ dev `/opt/gomoku`；`systemctl restart gomoku` | **仅 dev `/opt/gomoku`、仅 gomoku 子服务** | `active`、`/api/health` ok；随后修复解包路径并恢复游戏 index；`/`、`/forest.css`、`/theme-init.js`、`/api/health` 200 |
| ~08:20–08:25 | 修复预览解包目录（预览文件归位 `web/blender-preview/`、恢复 `web/index.html`）；运行线上 E2E 66、UI 150、线上 Clock 主题验证、预览页测试 34 | 仅 dev `/opt/gomoku/web` 静态文件 | 全过；`https://wkeeli.cn/gomoku/`、`/blender-preview/` 正常 200 |
| ~08:28:54 | 在 dev 创建备份 `backup-before-c-integration-20261218-082854.tar.gz`（`server.py`+`web`，不含 `blender-preview`） | dev | 只读打包，无服务改动 |
| ~08:30:16–08:31 | 部署 `c-staging` 静态预览页；`server.py` 增补 preview 子目录 index 映射（`/blender-preview/c-staging/`）；备份 `server.py.bak-before-c-staging-dirindex-20261218`；`py_compile` → `systemctl restart gomoku` | **仅 dev `/opt/gomoku`、仅 gomoku 子服务** | `active`、`/api/health` ok；`staging-local=200`、`gallery-local=200`；线上 `https://wkeeli.cn/gomoku/blender-preview/c-staging/` 200、图片 200、gallery 200、游戏首页 200 |
| ~08:32–08:33 | 线上 Playwright 验证 c-staging 页面（桌面/手机 8/8 图加载、无溢出、无错误） | 只读线上 | 通过 |
| **约 08:34 起** | **本机到 dev:22 / aliyun:22 / wkeeli:80/443 全部超时**（curl 000、ping False；本机 Clash 代理也超时） | 观测 | 首次发现不可达；此后无法再 SSH 读取/写入 dev/aliyun |
| 08:34–08:45 | 仅在**本机**做 Batch1 压缩/集成/本地测试/截图、GitHub commit/push；**未对 dev/aliyun/wkeeli 做任何变更** | 本机 + GitHub | commit 400accc 等；dev/aliyun 零操作 |
| ~08:40:20 | dev2（另一实例）SSH 也超时（dev2 侧报告）；dev2 侧 08:44 复核 wkeeli 也不可达 | 观测 | 全域/机房级不可达迹象 |
| 08:45–09:00 | 尝试部署 Batch1 / 发布 G2 预览均因超时失败；仅准备本地页面/部署包；G2 预览包 08:57 才在本地生成，**从未上传到 dev** | 本机 | 无远端变更 |
| 09:00 | 复核：`wkeeli.cn` 根/`/gomoku/`/`/lst/`/preview 全 `curl 000`；`ssh dev`、`ssh aliyun` 超时；`web_fetch` 外部抓取 wkeeli 也 connect timeout；本机 Clash 代理 10s 超时 | 只读 | 仍不可达 |

## 2. 为什么判断「非游戏平台侧」

1. **游戏平台只占用 `/gomoku/*` 反向代理到 dev:8086 的一个 Python 子服务**。我们对 dev 的全部变更只有：`server.py` 新增只读静态白名单 `/blender-preview/`（白名单扩展名 + realpath 防穿越；不改 API/SSE/房间/语音）、`web/` 静态资源、预览目录；**没有改 Caddy、没有改 systemd unit、没有改防火墙/路由/网络**。
2. **整站同时不可达**：`wkeeli.cn/` 根、`/lst/`、hub（由别的会话管）、`/gomoku/` 一起挂；aliyun 的 SSH 22 也超时、dev 的 SSH 22 也超时。`/lst/`、hub、根站与游戏平台 `server.py` 无关；如果只是游戏 `server.py` 崩溃，最多 `/gomoku/` 受影响，Caddy 根站/`/lst/`/hub 与 aliyun SSH 仍应可访问。
3. **时间线**：我方最后一次 dev 变更/重启约在 08:30–08:31，之后立即验证 `/`、`/gomoku/blender-preview/`、`/gomoku/blender-preview/c-staging/` 及图片均 200。不可达最早在约 08:34 从本机观测到（user 报 08:47 外网整站/522；dev2 08:40:20 SSH 超时、08:44 wkeeli 不可达）——**08:40–08:45 我方没有任何 dev/aliyun 变更**；G2 Batch1 预览包 08:57 才在本地生成，从未上传。
4. **网络现象**：不是单端口/单路径：ping wkeeli/aliyun/dev 均 100% 丢包；80/443/22 全超时；从 dev2 网络与外部 reader 也不可达；本机 Clash 代理亦超时。更像 **aliyun 实例/机房网络或上游链路问题**（或整机/防火墙级变更），非 `/gomoku/` 应用层。
5. 我方新静态路由为只读、无网络/无子进程/无外部请求；`_serve_static` 读取文件后返回（与既有静态逻辑一致）；预览目录仅 `blender-preview/`（~26MB G0+c-staging），没有可影响整机的行为。G2 预览（19.6MB）尚未上传。
6. 我方没有执行：`caddy reload/restart`、编辑 `/etc/caddy/Caddyfile`、编辑 systemd unit、`iptables`/`ufw`/`nft`、重启 aliyun、操作 hub/lst、停 dev2/实例控制台。唯一服务操作是 `systemctl restart gomoku`（08:20、~08:31 各一次；均在 `/gomoku/` 验证 200 之后才发生后续全站不可达）。

## 3. 当前可做的检查（受限于不可达）

- 09:00 本机：`curl` wkeeli 根/`/gomoku/`/`/lst/`/preview → 全部 `000` 超时；`ping` wkeeli/aliyun/dev → False；`ssh dev`/`ssh aliyun` → 超时；本机 Clash 代理与 `web_fetch` → 超时。
- 无法在本会话执行 `systemctl status gomoku/caddy`、读取 journal、`caddy validate` 或回滚（SSH 不可达）。
- 建议由**可访问 aliyun 控制台/带 token 会话**检查：aliyun 实例是否 Running、公网 IP/带宽/安全组/云防火墙、Caddy 进程与端口 80/443、是否存在全站级变更；同时检查 dev(180.76.180.249) 实例与中转网络。若 aliyun 恢复但 `/gomoku/` 仍异常，再排查 dev 8086 / gomoku 服务即可（与根站/hub 不同主机）。

## 4. 回滚包/命令（若恢复访问后需要；非当前首选）

本机与 dev 均有备份；若需要撤掉我方最近静态路由（**仅影响 `/gomoku/blender-preview/` 预览，不会修复 aliyun 根站/hub**）：

```powershell
# 撤掉 preview 子目录 index 映射（回到 08:20 版 preview 路由）
ssh dev "cd /opt/gomoku && cp -a server.py.bak-before-c-staging-dirindex-20261218 server.py && python3 -m py_compile server.py && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"

# 彻底撤掉 preview 路由（回到预览部署前 server.py）
ssh dev "cd /opt/gomoku && cp -a server.py.bak-before-blender-preview-20261218-082042 server.py && python3 -m py_compile server.py && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"

# 回到 C 集成前 2D 版（server.py + web，不含 blender-preview）
ssh dev "cd /opt/gomoku && tar xzf backup-before-c-integration-20261218-082854.tar.gz && systemctl restart gomoku && systemctl is-active gomoku && curl -sS http://127.0.0.1:8086/api/health"
```

- 备份确认（08:28:54 本地 sha256）：`backup-before-c-integration-20261218-082854.tar.gz` = `6913a0968df26bcc6fde5b4315965d20096afa7a642151f0157a9eeb6957f815`。
- 若只需确认 gomoku 现状：`ssh dev "systemctl status gomoku --no-pager; journalctl -u gomoku -n 80 --no-pager; curl -sS -m 5 http://127.0.0.1:8086/api/health"`。
- 没有证据表明需要回滚；在无法连接 aliyun/dev 的情况下也无法执行；且根站/hub 与 `/gomoku/` 同挂说明问题不在 gomoku 子服务。**不建议在原因未明前动 Caddy/hub。**

## 5. G2 Batch1 预览 / Batch1 主站部署状态（均未上线）

- G2 Batch1 预览：本地页面/入口/测试 35/部署包 `g2-batch1-preview-20261218-085706.tar.gz`（19.5MB，sha256 `9f895a3c…`）已就绪；**未上传 wkeeli**（08:57 生成，网络自 08:34 不通）。
- 主站 Batch1：本地已集成/回归/提交（400accc 等、tag c-style-batch1-20261218、部署包 `gomoku-c-batch1-20261218-084645.tar.gz` sha256 `45f250bf…`）；**未部署**。
- 临时可看：GitHub raw / jsDelivr 两张 G2 Batch1 contact sheet（此前已验证 200）：
  - https://raw.githubusercontent.com/wzqfwanj/gomoku-online/main/docs/design/blender-samples/g2-batch1/contact-sheet-day.png
  - https://raw.githubusercontent.com/wzqfwanj/gomoku-online/main/docs/design/blender-samples/g2-batch1/contact-sheet-night.png
- 一旦 aliyun/dev 恢复：① 部署预览包（几秒/静态）→ 发 `https://wkeeli.cn/gomoku/blender-preview/g2-batch1/`；② 部署 Batch1 主站包 → 线上 E2E 66/UI 176/预览 34+35；③ 复核 `wkeeli.cn/`、`/lst/`、hub 由对应会话确认。

## 6. 欠费恢复后的自动发布准备（taskId wkeeli-outage-games-2）

- **根因**：阿里云账号欠费（可用额度 -¥0.06、待还款 ¥60.53）→ ECS 出公网 100% 丢包；ECS 本机服务（Caddy/gunicorn/sshd）均正常；**非代码/部署问题**，不再排查服务、不再手动重试部署、不改服务器网络/账号设置。
- **脚本（仓库 `scripts/`，PS 5.1 兼容 UTF-8 BOM；已用 `-CheckOnly` 验证：包发现/sha/未恢复检测正常）**：
  - `scripts/deploy_g2_preview.ps1`：检测 `/gomoku/` 200 → ssh dev → scp 预览包 → 解压 `/opt/gomoku/web`（含备份旧 index，不 strip-components）→ 验证本地/公网 200 → 跑 `test_g2_preview.py`（35）+ `test_blender_preview.py`（34）。只动 `web/blender-preview/`，不碰主文件/不重启。
  - `scripts/deploy_batch1_main.ps1`：主站 Batch1 部署（tar `gomoku-c-batch1-*.tar.gz` → py_compile → `systemctl restart gomoku` → health → 线上 UI 176/E2E 66）；**手动触发**（`-CheckOnly` 可探测是否就绪），默认不自动执行。
  - `scripts/watch_and_publish_g2.ps1`：低频率守候（每 30s 一次 `/gomoku/` 探测，最长 180min；不刷接口），一旦 200 自动调用 `deploy_g2_preview.ps1`，失败则 60s 后重试；日志 `C:\Users\26876\Desktop\游戏平台-deploy\auto-publish-g2.log`。
- **守候任务**：已启动后台 job `pwsh-0f10912eb6924006`（日志首行 09:05:26 watcher start；当前测试中 http=000/未恢复，等待中）。恢复后自动发布 G2 预览并写 SUCCESS；届时回报正式链接。
- **本地预览页/文件已就绪**：`docs/design/blender-samples/g2-batch1/index.html` + 45 文件；`web/blender-preview/g2-batch1/`（本地部署镜像）；部署包 `C:\Users\26876\Desktop\游戏平台-deploy\g2-batch1-preview-20261218-085706.tar.gz`（19.5MB，sha256 `9f895a3c…`）；本地自测 35 PASS。
- **备用手动命令**：`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy_g2_preview.ps1`；`... -CheckOnly` 仅探测。Batch1 主站：`... -File scripts/deploy_batch1_main.ps1`（建议预览发布后/确认后执行）。
- **恢复验证清单**：G2 预览 `https://wkeeli.cn/gomoku/blender-preview/g2-batch1/` 200、手机 375 无溢出、图片全 200；旧 gallery 34；主站 `/gomoku/` 200；若部署 Batch1 主站则 E2E 66 / UI 176；`/lst/`、hub 由对应会话确认。
- **12:05 更新**：首轮 180min 守候（09:05:26–12:05:28）到期，`last http=000`，**wkeeli 仍未恢复，未发布**；12:06 已重启低频率守候 job `pwsh-729ab969a36140e2`（每 60s 探一次、最长 360min，日志继续追加 `auto-publish-g2.log`）。dev2 仍不可达（09:21–09:25、12:05 复核 TCP 52899 超时）；Batch2 仍待 top 缴清欠费+拉起实例。新增同步 `assets-src/blender/blender/style_c_g2_raccoon.py`（dev2 离线脚本，已入仓）；其余 Batch2 脚本在 dev2 `docs/g2-batch2/`，恢复后同步。


## 7. 恢复与事故（13:31 后）

- **欠费缴清后公网恢复**：13:31:06 守候探到 `/gomoku/` 200。
- **13:31 自动发布事故**：旧预览包缺 `blender-preview/` 前缀，被守候脚本解压到 `/opt/gomoku/web`，覆盖了游戏 `web/index.html` 并把 g2 预览落到 `/gomoku/g2-batch1/`；守候因 404 重试了 2 次。**已立即停掉守候并修复**（13:34–13:50）：恢复 C Batch1 主站、重打带前缀预览包并安全 stage 部署、清理误落地目录、加固脚本（tar 结构校验/staging/游戏 index sha+标题保护/失败上限）。详见 [BLENDER-INTEGRATION-MAP.md §12](BLENDER-INTEGRATION-MAP.md) 与 [FAIRYTALE-IMPLEMENTATION.md §9.8](FAIRYTALE-IMPLEMENTATION.md)。
- **当前（13:50）**：`/gomoku/` 200「联机小游戏」（C Batch1）、`/gomoku/blender-preview/` 200（旧 gallery + G2 入口）、`/gomoku/blender-preview/g2-batch1/` 200；线上 G2 35 / gallery 34 / UI 176 / E2E 65+1skip 全过；无对局/数据损失。`deploy/bad/` 保留旧错误包；旧 gallery/首页备份保留。
- 本次事故与阿里云欠费是两起独立事件：欠费（08:34–13:31）为外部账号问题；13:31 误覆盖为我方预览包路径/脚本保护缺失，已修复并加固。
