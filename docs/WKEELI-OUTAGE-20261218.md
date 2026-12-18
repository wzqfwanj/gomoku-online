# wkeeli.cn 整站不可达 · 游戏平台侧排查回执（2026-12-18）

> taskId：`wkeeli-outage-games-1`（来源 `session-0dc8c30d-12c8-4b35-94b6-f9066c5b50f7`）  
> 结论：**非游戏平台本轮改动导致**。游戏平台只改了 `/gomoku/` 的只读静态白名单（`server.py`）并重启过 `gomoku` 子服务；**没有改 Caddy、没有改 systemd unit、没有改防火墙、没有动 aliyun/hub/lst**；最后一批 dev 变更在约 08:20–08:32 完成并线上验证 200，之后 08:40–08:45 只做本地集成/GitHub push，**未触碰 dev/aliyun**。当前本机到 dev/aliyun/wkeeli 全部超时，无法读取服务状态或执行回滚（回滚命令已备，见 §4）。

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
