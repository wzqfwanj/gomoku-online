# 预览链接尾斜杠修复（aliyun Caddy 精确 308 + 预览子目录通用 308）

> taskId `hero-v2-trailing-slash-fix` · 2026-12-19 18:10–18:20 · 对象：aliyun `8.133.209.25` `/etc/caddy/Caddyfile`（Caddy 2.11.4）  
> 问题：`https://wkeeli.cn/gomoku/blender-preview/hero-v2/`（尾斜杠）200；**不带斜杠 `/gomoku/blender-preview/hero-v2` = 404 JSON not_found**（聊天客户端/手机可能自动去掉尾斜杠）。原因：`server.py` 只对 `/blender-preview` 根做补斜杠，未对子目录做；本次按 lead 用 **aliyun Caddy 重定向**修（**不重启 gomoku**）。

## 改动（只改 Caddyfile；备份、validate、reload）
- **备份**：`/etc/caddy/Caddyfile.bak-hero-v2-20261219-1810`（md5 `3f08433a5a3018f7b54c78769cf8a856`，与改动前一致）；首次备份失败的残留 `/etc/caddy/Caddyfile.bak-hero-v2-` 亦为同内容（无害，可留/可删）。
- **Caddyfile**（现 md5 `851cc8a592614bb9a5fe8083debdc080`；sha256 前缀 `fb4a9565af27e59eb7a5925b`）在 `/gomoku` 段前新增（snippet 见 `deploy/caddy-hero-v2-trailing-slash.conf`）：
```
# ===== preview subdir trailing slash (added 2026-12-19 by hero-v2-trailing-slash-fix) =====
redir /gomoku/blender-preview /gomoku/blender-preview/ 308
redir /gomoku/blender-preview/hero-v2 /gomoku/blender-preview/hero-v2/ 308
@preview_subdir_noslash {
    path_regexp preview_subdir ^/gomoku/blender-preview/([^/.]+)$
}
redir @preview_subdir_noslash /gomoku/blender-preview/{re.preview_subdir.1}/ 308
```
- 说明：① **精确 308** 给 hero-v2；② **通用 308** 给 `/gomoku/blender-preview/<单段无点>` 子目录（g2-batch1/2/3、c-staging、resume-*、png、sheets 等）；`[^/.]+` 含点排除 → **文件（index.html、favicon.svg、*.png、*.webp、*.css）永不重定向**；③ `/gomoku/blender-preview` 根由原 302 改为 308（Gallery 根）；④ 既有 resume 精确 redir/handle 保留不动；⑤ 其它站/兜底路由/主站规则未动。
- `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` → **Valid configuration**；`systemctl reload caddy`（**reload，不是 restart**）。
- **未重启 gomoku**：dev `gomoku` 仍是 MainPID `56740`、NRestarts `0`、ActiveEnterTimestamp `Fri 2026-12-18 13:34:57 CST`（前后一致）；aliyun `caddy` MainPID `1770613`、NRestarts `0`（reload 未换进程）。

## 验证（公网 curl；2026-12-19 18:15–18:20）
| URL | 结果 |
|---|---|
| `https://wkeeli.cn/gomoku/blender-preview/hero-v2` | **308** → `https://wkeeli.cn/gomoku/blender-preview/hero-v2/`；`curl -L` **200**，最终 URL 带斜杠，title「联机小游戏」，25361 B |
| `.../hero-v2/` | **200**（25361 B，title「联机小游戏」） |
| `.../hero-v2`（真实无头 Edge 访问） | 自动跟随后 `final_url = .../hero-v2/`、status 200、h1「联机小游戏」、`body.e1-home`、预览牌存在、0 pageerror |
| `.../blender-preview/g2-batch1` | **308** → `.../g2-batch1/`；`-L` **200** |
| `.../blender-preview/g2-batch2` | **308** → `.../g2-batch2/`；`-L` **200** |
| `.../blender-preview/g2-batch3` | **308** → `.../g2-batch3/`；`-L` **200**（17181 B） |
| `.../blender-preview/c-staging` | **308** → `.../c-staging/`；`-L` **200** |
| `.../blender-preview`（Gallery 根） | **308** → `.../blender-preview/`；`-L` **200**（18891 B） |
| `.../blender-preview/hero-v2/hero-e1.css`（文件） | **200**（19844 B；未重定向） |
| `.../blender-preview/hero-v2/assets/e1-home-2688x1536.webp` | **200**（309328 B；未重定向） |
| `https://wkeeli.cn/gomoku/`（主站） | **200**（24643 B）；title「联机小游戏」 |
| `https://wkeeli.cn/gomoku` | **308** → `/gomoku/`（原有，未变） |
| `https://wkeeli.cn/gomoku/api/health` | **200** `{"ok":true,"rooms":2}`（服务正常） |
| `https://wkeeli.cn/gomoku/playlist.json` | **200**（5159 B；静态资源正常） |

- 备注：**不带斜杠且带 query（如 `?clean=1`）时 Caddy 重定向到带斜杠路径会丢弃 query**（`-w redirect_url` 不含 query；常见分享链接不带 query；`?room=` 在主站原有路由行为不变）。如需保留 query 可把 redir 目标写为 `{http.request.uri}` 形式，但本轮无需。
- 备份/回滚：恢复 `/etc/caddy/Caddyfile` 为备份文件 → `caddy validate` → `systemctl reload caddy` 即可；**未动 gomoku**。
- 结果：**top 的预览链接（不加尾斜杠）现在 308→200 可打开**；既有带斜杠链接/主站/API/静态资源/其它预览均正常；g2-batch1/2/3、c-staging、gallery 根的无斜杠也一并修复。
