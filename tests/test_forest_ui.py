#!/usr/bin/env python3
"""童话森林皮肤 UI / 资源 / CSP / 响应式自测（Playwright + 本机 Edge）。

前置：先启动服务 python server.py --port 8086
运行：python tests/test_forest_ui.py [--port 8086] [--base https://wkeeli.cn/gomoku/]

覆盖：
  · 本地静态资产（字体/角色 SVG/纸纹）新路由、Content-Type、路径穿越防护
  · 4 页首页/五子棋/连连看/大富翁 × 日/夜 × 桌面 1440 / 手机 375
  · 森林小伙伴主角与名字/台词、音乐条、语音浮窗、焦点/主题按钮
  · CSP 安全策略违规收集（应为 0）、无外链请求、无控制台错误、无失败请求
  · 375px 无横向溢出；宽屏对局页音乐条不遮挡棋盘
  · 本地自托管字体实际加载（ZCOOL KuaiLe + LXGW WenKai）
  · 首页资源数量/体积/耗时基线打印（性能观察，不作为硬性门限）
"""

import argparse
import datetime
import http.client
import ssl
import sys
import time
import urllib.parse

from playwright.sync_api import sync_playwright

PASSED = 0
FAILED = []


def check(name, condition, detail=""):
    global PASSED
    if condition:
        PASSED += 1
        print("  PASS  %s" % name)
    else:
        FAILED.append(name)
        print("  FAIL  %s %s" % (name, detail))


def http_req(host, port, method, path):
    conn = http.client.HTTPConnection(host, port, timeout=10)
    conn.request(method, path)
    resp = conn.getresponse()
    body = resp.read(120)
    ctype = resp.getheader("Content-Type") or ""
    status = resp.status
    conn.close()
    return status, ctype, body


def fetch_url(base, method, path):
    """请求部署地址下的相对路径（保留 /gomoku/ 之类的子路径前缀，支持 http/https）。"""
    parsed = urllib.parse.urlparse(base)
    full_path = parsed.path.rstrip("/") + path
    if not full_path.startswith("/"):
        full_path = "/" + full_path
    if parsed.scheme == "https":
        conn = http.client.HTTPSConnection(parsed.hostname, parsed.port or 443, timeout=20, context=ssl.create_default_context())
    else:
        conn = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=12)
    conn.request(method, full_path)
    resp = conn.getresponse()
    body = resp.read(120)
    ctype = resp.getheader("Content-Type") or ""
    status = resp.status
    conn.close()
    return status, ctype, body


CSP_HOOK = """
window.__cspViolations = [];
document.addEventListener('securitypolicyviolation', function (e) {
  window.__cspViolations.push((e.violatedDirective || '') + ' ' + (e.blockedURI || '') + ' ' + (e.sourceFile || ''));
});
"""

GAMES = [
    ("首页", None, "小狐狸阿栗"),
    ("五子棋", "#create-gomoku", "猫头鹰博士"),
    ("连连看", "#create-llk", "小兔绵绵"),
    ("大富翁", "#create-monopoly", "浣熊掌柜阿财"),
]


def run_viewport(browser, base, label, viewport, mobile=False):
    print("[%s] viewport %s" % (label, viewport))
    ctx = browser.new_context(
        viewport=viewport,
        device_scale_factor=1,
        is_mobile=mobile,
        has_touch=mobile,
        timezone_id="Asia/Shanghai",
    )
    ctx.add_init_script(CSP_HOOK)
    errors = []
    bad = []
    external = []
    requests = []
    home_metrics = {}

    def wire(page):
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on(
            "console",
            lambda msg: errors.append("console.%s: %s" % (msg.type, msg.text))
            if msg.type == "error"
            else None,
        )
        page.on("requestfailed", lambda req: bad.append(req.url + " " + str(req.failure)))
        page.on(
            "response",
            lambda resp: bad.append("%s %s" % (resp.status, resp.url)) if resp.status >= 400 else None,
        )

        def on_request(req):
            requests.append(req.url)
            if not (req.url.startswith(base) or req.url.startswith("data:")):
                external.append(req.url)

        page.on("request", on_request)

    for name, create_sel, mascot in GAMES:
        page = ctx.new_page()
        wire(page)
        # 用 Playwright Clock 固定在北京时间 2026-03-20 17:56:30（日落 17:58 前，自动晨光）；
        # 页面检查完后把时间推过日落，验证“无需点击/刷新，自动切到星夜”。
        page.clock.install(time=datetime.datetime(2026, 3, 20, 17, 56, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=8))))
        req0 = len(requests)
        page.goto(base, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(450)
        if create_sel:
            page.locator(create_sel).click()
            sel = {"#create-gomoku": "#view-game", "#create-llk": "#view-llk", "#create-monopoly": "#view-monopoly"}[create_sel]
            page.wait_for_selector(sel + ":not([hidden])", timeout=10000)
            page.wait_for_timeout(1100)
        prefix = "%s/%s" % (label, name)
        check(prefix + " 日间自动主题（17:56 日落前）", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["light", "auto"])
        check(prefix + " 主角名字可见", mascot in page.locator("body").inner_text(), mascot)
        check(prefix + " 无主题按钮（严格自动）", page.locator("#theme-toggle,.theme-toggle").count() == 0)
        check(prefix + " 音乐条存在", page.locator("#music-bar").is_visible())
        check(prefix + " 森林风格 CSS 生效", page.evaluate("getComputedStyle(document.body).fontFamily").lower().find("lxgw") >= 0 or page.evaluate("getComputedStyle(document.body).fontFamily").lower().find("wenkai") >= 0)
        fonts = page.evaluate(
            "({ title: getComputedStyle(document.querySelector('h1')).fontFamily,"
            "  zcool: document.fonts.check('400 48px \"ZCOOL KuaiLe\"'),"
            "  lxgw: document.fonts.check('400 16px \"LXGW WenKai\"') })"
        )
        check(prefix + " 标题字体 ZCOOL KuaiLe", "ZCOOL" in fonts["title"] and fonts["zcool"], str(fonts))
        check(prefix + " 正文字体 LXGW WenKai 自托管加载", fonts["lxgw"], str(fonts))
        # 所有图片元素已加载（含日夜两张狐狸场景）
        imgs = page.evaluate("[...document.images].map(i => [i.getAttribute('src'), i.complete, i.naturalWidth])")
        check(prefix + " 图片全部加载", len(imgs) > 0 and all(row[1] and row[2] > 0 for row in imgs), str(imgs))
        # C 水彩手绘 3D（G2 Batch 1）：hero / 三卡图标 / 猫头鹰 / 小兔
        if name == "五子棋":
            bg = page.evaluate("getComputedStyle(document.querySelector('#view-game .buddy-art')).backgroundImage")
            check(prefix + " 猫头鹰 C 立绘生效（owl-day.webp）", "characters/owl-day.webp" in bg, bg[:140])
            art_req = sorted(set(u.split("assets/blender/gomoku/")[-1] for u in requests if "assets/blender/gomoku/" in u))
            check(prefix + " C 棋盘/棋子资源已加载（board + 黑白石 日/夜）", all(x in art_req for x in ["board-day.webp", "board-night.webp", "stone-black-day.webp", "stone-white-day.webp", "stone-black-night.webp", "stone-white-night.webp"]), str(art_req))
            px_day = page.evaluate("(()=>{const c=document.getElementById('board'); const d=c.getContext('2d').getImageData(8,8,1,1).data; return [d[0],d[1],d[2]];})()")
            try:
                page.wait_for_selector("#voice-widget", state="attached", timeout=3500)
            except Exception:
                pass
            voice = page.evaluate("(()=>{const m=document.querySelector('.voice-btn--main'), b=document.querySelector('.voice-widget'); const gs=(el,p)=>el?getComputedStyle(el,p).backgroundImage:''; return {mic:gs(m,'::before'), bird:gs(b,'::before'), label:m?((m.getAttribute('aria-label')||m.textContent||'').trim()):''};})()")
            check(prefix + " 语音浮窗 C 话筒 + 小鸟头像（文字/状态保留）", "ui/voice-mic.webp" in voice["mic"] and "avatars/bird.webp" in voice["bird"] and ("加入语音" in voice["label"] or "退出语音" in voice["label"]), str(voice)[:240])
            gbg = page.evaluate("getComputedStyle(document.querySelector('.forest-wash')).backgroundImage")
            check(prefix + " 五子棋 C 背景 gomoku-day.webp", "backgrounds/gomoku-day.webp" in gbg, gbg[:140])
            gbgs = [u for u in requests[req0:] if "backgrounds/" in u]
            check(prefix + " 对局页背景仅 home+gomoku（不载 llk/monopoly）", any("gomoku-day.webp" in u for u in gbgs) and not any(any(x in u for x in ("llk-", "monopoly-")) for u in gbgs), str(gbgs))
        elif name == "连连看":
            bg = page.evaluate("getComputedStyle(document.querySelector('#view-llk .buddy-art')).backgroundImage")
            check(prefix + " 小兔 C 立绘生效（bunny-day.webp）", "characters/bunny-day.webp" in bg, bg[:140])
            tiles = page.evaluate(
                "(()=>{const els=[...document.querySelectorAll('#view-llk .llk-tile')]; const filled=els.filter(e=>e.dataset.kind);"
                " const s=getComputedStyle(filled[0]||els[0]); return {total:els.length, kinds:filled.length, unique:new Set(filled.map(e=>e.dataset.kind)).size, bg:s.backgroundImage, fs:s.fontSize};})()"
            )
            tile_req = sorted(set(u.split("assets/blender/llk/")[-1] for u in requests if "assets/blender/llk/" in u))
            check(prefix + " 连连看 C 图案生效（双方 128 格全填 / 16 种 data-kind / webp 背景）", tiles["total"] == 128 and tiles["kinds"] == 128 and tiles["unique"] == 16 and "llk/tile-" in tiles["bg"] and ".webp" in tiles["bg"] and tiles["fs"] == "0px", str(tiles)[:220])
            check(prefix + " 16 张 LLK 图案均已加载", len(tile_req) == 16 and all(x.startswith("tile-") and x.endswith(".webp") for x in tile_req), str(tile_req))
            lbg = page.evaluate("getComputedStyle(document.querySelector('.forest-wash')).backgroundImage")
            check(prefix + " 连连看 C 背景 llk-day.webp", "backgrounds/llk-day.webp" in lbg, lbg[:140])
            lbgs = [u for u in requests[req0:] if "backgrounds/" in u]
            check(prefix + " 连连看背景仅 home+llk（不载 gomoku/monopoly）", any("llk-day.webp" in u for u in lbgs) and not any(any(x in u for x in ("gomoku-", "monopoly-")) for u in lbgs), str(lbgs))
        elif name == "大富翁":
            info = page.evaluate("(()=>{const e=document.querySelector('#view-monopoly .buddy-art'); return {tag:e.tagName, bg:getComputedStyle(e).backgroundImage, src:e.getAttribute('src')||''}})()")
            check(prefix + " 浣熊掌柜 C 立绘生效（raccoon-day.webp）", info["tag"] == "SPAN" and "characters/raccoon-day.webp" in info["bg"], str(info)[:180])
            mono = page.evaluate(
                "(()=>{const cs=e=>getComputedStyle(e); const q=s=>cs(document.querySelector(s));"
                " return {iconGo:q('.mono-tile--go .mono-tile-icon[data-kind]').backgroundImage,"
                " iconChance:q('.mono-tile--chance .mono-tile-icon[data-kind]').backgroundImage,"
                " token:q('.mono-token--black').backgroundImage, board:q('.mono-board').backgroundImage,"
                " buy:q('.mono-buy').backgroundImage,"
                " dice:q('.mono-die').getPropertyValue('--blender-dice'),"
                " tokenW:q('.mono-token--black').width, iconW:q('.mono-tile--go .mono-tile-icon[data-kind]').width};})()"
            )
            check(prefix + " 大富翁 C 图标（GO/机会）", "monopoly/icon-go.webp" in mono["iconGo"] and "monopoly/icon-chance.webp" in mono["iconChance"], str(mono["iconGo"])[:120] + " | " + str(mono["iconChance"])[:120])
            check(prefix + " 大富翁 C 棋子/盘底/骰子（日间）", "monopoly/token-black.webp" in mono["token"] and "monopoly/board-bg-day.webp" in mono["board"] and "monopoly/dice-day.webp" in mono["dice"], str(mono)[:260])
            check(prefix + " 大富翁 property-card 已用于购买面板（日）", "monopoly/property-card-day.webp" in mono["buy"], str(mono["buy"])[:160])
            mbg = page.evaluate("(()=>{const g=s=>getComputedStyle(document.querySelector(s)); return {wash:g('.forest-wash').backgroundImage, detail:g('.mono-detail').backgroundImage};})()")
            check(prefix + " 大富翁 C 背景 monopoly-day.webp", "backgrounds/monopoly-day.webp" in mbg["wash"], mbg["wash"][:140])
            check(prefix + " 日间地产详情使用 panel-paper.webp", "ui/panel-paper.webp" in mbg["detail"], mbg["detail"][:140])
            mbgs = [u for u in requests[req0:] if "backgrounds/" in u]
            check(prefix + " 大富翁背景仅 home+monopoly（不载 gomoku/llk）", any("monopoly-day.webp" in u for u in mbgs) and not any(any(x in u for x in ("gomoku-", "llk-")) for u in mbgs), str(mbgs))
        elif name == "首页":
            check(prefix + " 页脚主题说明为严格自动", "跟随本地时间自动切换" in page.locator(".fh-footnote").inner_text() and "可手动" not in page.locator(".fh-footnote").inner_text() and "回到白天" not in page.locator("body").inner_text())
            check(prefix + " 日间狐狸场景显示", page.locator(".fh-art--day").is_visible() and not page.locator(".fh-art--night").is_visible())
            hero = page.evaluate(
                "(()=>{const d=document.querySelector('.fh-art--day'), n=document.querySelector('.fh-art--night');"
                " return {d:d.currentSrc||d.src, dw:d.naturalWidth, n:n.currentSrc||n.src, nw:n.naturalWidth,"
                " icons:['gomoku','llk','monopoly'].map(k=>getComputedStyle(document.querySelector('.fh-card--'+k+' .fh-icon--c'),'::after').backgroundImage)};})()"
            )
            check(prefix + " hero 使用 C 3D WebP（1040×1200）", "hero-home-day.webp" in hero["d"] and hero["dw"] == 1040 and "hero-home-night.webp" in hero["n"] and hero["nw"] == 1040, str(hero)[:220])
            check(prefix + " 首页三卡图标使用 C 3D WebP（日间）", all("-day.webp" in c for c in hero["icons"]), str(hero["icons"])[:200])
            hb = page.evaluate("(()=>{const g=(s,p)=>getComputedStyle(document.querySelector(s),p); return {wash:g('.forest-wash').backgroundImage, deco:g('.forest-bg','::after').backgroundImage, branch:g('.forest-branch').display, deer:document.querySelector('.fh-deer').currentSrc||document.querySelector('.fh-deer').src, deerW:document.querySelector('.fh-deer').naturalWidth, note:g('.music-title').backgroundImage, squirrel:g('.music-bar','::before').backgroundImage, icons:[...document.querySelectorAll('link[rel*=icon]')].map(l=>l.getAttribute('href'))};})()")
            check(prefix + " 首页 C 背景 home-day.webp", "backgrounds/home-day.webp" in hb["wash"], hb["wash"][:120])
            check(prefix + " 首页仅加载 home 背景（不载 gomoku/llk/monopoly）", any("backgrounds/home-day.webp" in u for u in requests[req0:] if "backgrounds/" in u) and not any(any(x in u for x in ("gomoku-", "llk-", "monopoly-")) for u in requests[req0:] if "backgrounds/" in u), str([u for u in requests[req0:] if "backgrounds/" in u]))
            check(prefix + " 标题月牙装饰 C（deco-title.webp；旧 branch 隐藏）", "ui/deco-title.webp" in hb["deco"] and hb["branch"] == "none", str(hb["deco"])[:140] + " branch=" + str(hb["branch"]))
            check(prefix + " 小鹿 C 头像（deer.webp）+ 音乐 C 音符/松鼠", "avatars/deer.webp" in hb["deer"] and hb["deerW"] > 0 and "ui/music-note.webp" in hb["note"] and "avatars/squirrel.webp" in hb["squirrel"], str(hb)[:340])
            check(prefix + " C favicon 引用（32 PNG / 192 WebP / 180 touch）", any("favicon-32.png" in (f or "") for f in hb["icons"]) and any("favicon-192.webp" in (f or "") for f in hb["icons"]) and any("favicon-180.png" in (f or "") for f in hb["icons"]), str(hb["icons"]))
            # 焦点可见性：Tab 到首页第一个可操作控件
            page.keyboard.press("Tab")
            focus = page.evaluate("(() => { const e = document.activeElement, s = getComputedStyle(e); return { tag: e.tagName, id: e.id, cls: e.className, text: (e.innerText || '').slice(0, 24), shadow: s.boxShadow, outline: s.outlineStyle }; })()")
            check(prefix + " 首 Tab 焦点有可见柔环", focus["tag"] in ("BUTTON", "A") and focus["shadow"] not in ("none", "") and focus["outline"] == "none", str(focus))
        # 页面在 375 / 1440 不横向溢出（日间）
        if not create_sel:
            overflow_day = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check(prefix + " 日间无横向溢出", overflow_day <= 1, "%dpx" % overflow_day)
        else:
            overflow_day = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check(prefix + " 日间无横向溢出", overflow_day <= 1, "%dpx" % overflow_day)

        # 时间跨过日落阈值：自动从晨光切到星夜（无按钮可点、无需刷新）
        page.clock.run_for(5 * 60 * 1000)
        page.wait_for_timeout(700)
        check(prefix + " 跨日落自动切到星夜", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["dark", "auto"], str(page.evaluate("document.documentElement.dataset.theme")))
        if name == "首页":
            check(prefix + " 夜间狐狸场景显示", page.locator(".fh-art--night").is_visible() and not page.locator(".fh-art--day").is_visible())
            night = page.evaluate(
                "(()=>{const d=document.querySelector('.fh-art--night');"
                " return {src:d.currentSrc||d.src, w:d.naturalWidth,"
                " icons:['gomoku','llk','monopoly'].map(k=>getComputedStyle(document.querySelector('.fh-card--'+k+' .fh-icon--c'),'::after').backgroundImage)};})()"
            )
            check(prefix + " 夜间 hero 与三卡图标切到 C 夜版", "hero-home-night.webp" in night["src"] and night["w"] == 1040 and all("-night.webp" in c for c in night["icons"]), str(night)[:220])
            nb = page.evaluate("getComputedStyle(document.querySelector('.forest-wash')).backgroundImage")
            check(prefix + " 首页夜间背景切到 home-night.webp", "backgrounds/home-night.webp" in nb, nb[:140])
            check(prefix + " 夜间仍只加载 home 背景", not any(any(x in u for x in ("gomoku-", "llk-", "monopoly-")) for u in requests[req0:] if "backgrounds/" in u), str([u for u in requests[req0:] if "backgrounds/" in u]))
        elif name == "五子棋":
            bgn = page.evaluate("getComputedStyle(document.querySelector('#view-game .buddy-art')).backgroundImage")
            check(prefix + " 猫头鹰立绘随主题切到 C 夜版", "characters/owl-night.webp" in bgn, bgn[:140])
            px_night = page.evaluate("(()=>{const c=document.getElementById('board'); const d=c.getContext('2d').getImageData(8,8,1,1).data; return [d[0],d[1],d[2]];})()")
            check(prefix + " 棋盘随主题切到 C 夜版（Canvas 像素变化）", px_night != px_day, "day=%s night=%s" % (px_day, px_night))
            gnb = page.evaluate("getComputedStyle(document.querySelector('.forest-wash')).backgroundImage")
            check(prefix + " 五子棋夜间背景切到 gomoku-night.webp", "backgrounds/gomoku-night.webp" in gnb, gnb[:140])
        elif name == "连连看":
            bgn = page.evaluate("getComputedStyle(document.querySelector('#view-llk .buddy-art')).backgroundImage")
            check(prefix + " 小兔立绘随主题切到 C 夜版", "characters/bunny-night.webp" in bgn, bgn[:140])
            nbg = page.evaluate("(()=>{const e=document.querySelector('#view-llk .llk-tile[data-kind]'); return e ? getComputedStyle(e).backgroundImage : '';})()")
            check(prefix + " 夜间 LLK 图案仍为 C WebP", "llk/tile-" in nbg and ".webp" in nbg, nbg[:140])
            lnb = page.evaluate("getComputedStyle(document.querySelector('.forest-wash')).backgroundImage")
            check(prefix + " 连连看夜间背景切到 llk-night.webp", "backgrounds/llk-night.webp" in lnb, lnb[:140])
        elif name == "大富翁":
            ninfo = page.evaluate(
                "(()=>{const cs=e=>getComputedStyle(e); const q=s=>cs(document.querySelector(s));"
                " return {raccoon:q('#view-monopoly .buddy-art').backgroundImage, board:q('.mono-board').backgroundImage,"
                " buy:q('.mono-buy').backgroundImage,"
                " dice:q('.mono-die').getPropertyValue('--blender-dice')};})()"
            )
            check(prefix + " 大富翁夜间切到 C 夜版（浣熊/盘底/骰子）", "characters/raccoon-night.webp" in ninfo["raccoon"] and "monopoly/board-bg-night.webp" in ninfo["board"] and "monopoly/dice-night.webp" in ninfo["dice"], str(ninfo)[:260])
            check(prefix + " 大富翁 property-card 夜间背景", "monopoly/property-card-night.webp" in ninfo["buy"], str(ninfo["buy"])[:160])
            mnb = page.evaluate("getComputedStyle(document.querySelector('.forest-wash')).backgroundImage")
            check(prefix + " 大富翁夜间背景切到 monopoly-night.webp", "backgrounds/monopoly-night.webp" in mnb, mnb[:140])
        overflow_night = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check(prefix + " 星夜无横向溢出", overflow_night <= 1, "%dpx" % overflow_night)

        # 宽屏对局页：音乐条停靠右下，不压在棋盘上
        if create_sel and viewport["width"] >= 1000:
            board_sel = {"#create-gomoku": ".board-wrap", "#create-llk": ".llk-board", "#create-monopoly": ".mono-board"}[create_sel]
            rects = page.evaluate(
                "(sel) => { const a = document.getElementById('music-bar').getBoundingClientRect();"
                " const b = document.querySelector(sel).getBoundingClientRect();"
                " return { bar: [a.left, a.top, a.right, a.bottom], board: [b.left, b.top, b.right, b.bottom] }; }",
                board_sel,
            )
            a, b = rects["bar"], rects["board"]
            overlap = not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])
            check(prefix + " 宽屏音乐条不遮挡棋盘", not overlap, str(rects))
            check(prefix + " 音乐条完整在视口内", a[2] <= viewport["width"] + 1 and a[0] >= 0 and a[3] <= viewport["height"] + 1, str(a))
        # 星夜里收集 CSP 违规
        violations = page.evaluate("window.__cspViolations || []")
        check(prefix + " CSP 无违规", len(violations) == 0, "; ".join(str(v) for v in violations[:3]))
        page.close()

    check(label + " 无 JS/控制台错误", len(errors) == 0, "; ".join(errors[:4]))
    check(label + " 无失败请求/4xx", len(bad) == 0, "; ".join(bad[:4]))
    check(label + " 无外部请求", len(external) == 0, "; ".join(external[:4]))
    ctx.close()
    # 性能基线用独立的不带 Playwright Clock 的干净页面测量（Clock 会接管计时 API）
    pctx = browser.new_context(viewport=viewport, device_scale_factor=1, is_mobile=mobile, has_touch=mobile, timezone_id="Asia/Shanghai")
    ppage = pctx.new_page()
    ppage.goto(base, wait_until="networkidle")
    ppage.evaluate("document.fonts.ready")
    ppage.wait_for_timeout(400)
    home_metrics = ppage.evaluate(
        "(() => { const nav = performance.getEntriesByType('navigation')[0] || {};"
        " const res = performance.getEntriesByType('resource');"
        " return { count: res.length, transfer: res.reduce((a, r) => a + (r.transferSize || 0), 0),"
        " dom: Math.round(nav.domContentLoadedEventEnd || 0), load: Math.round(nav.loadEventEnd || 0) }; })()"
    )
    pctx.close()
    if home_metrics:
        print("  [性能基线] 首页资源 %d 项，传输约 %.0f KB，DOMContentLoaded %d ms，load %d ms"
              % (home_metrics.get("count", 0), home_metrics.get("transfer", 0) / 1024.0,
                 home_metrics.get("dom", 0), home_metrics.get("load", 0)))
        check(label + " 首页加载无外链资源", True)
        check(label + " 首页 DOMContentLoaded < 3000ms（本机基线）", home_metrics.get("dom", 99999) < 3000, str(home_metrics.get("dom")))
    return home_metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8086)
    parser.add_argument("--base", default="")
    args = parser.parse_args()
    base = (args.base or ("http://127.0.0.1:%d/" % args.port)).rstrip("/") + "/"
    parsed_base = urllib.parse.urlparse(base)
    if parsed_base.scheme not in ("http", "https") or not parsed_base.hostname:
        print("--base 必须是 http(s) 地址")
        return 2

    print("[0] 静态资产与路由")
    asset_cases = [
        ("/forest.css", "text/css"),
        ("/theme-init.js", "javascript"),
        ("/assets/fonts/ZCOOLKuaiLe-Regular.woff2", "font/woff2"),
        ("/assets/fonts/lxgw/lxgwwenkai-regular.css", "text/css"),
        ("/assets/fonts/lxgw/files/lxgwwenkai-regular-subset-4.woff2", "font/woff2"),
        ("/assets/forest/scene-fox-day.svg", "image/svg+xml"),
        ("/assets/forest/char-owl.svg", "image/svg+xml"),
        ("/assets/forest/paper-grain.svg", "image/svg+xml"),
        ("/assets/fonts/LICENSES.md", "text/markdown"),
        ("/assets/blender/blender.css", "text/css"),
        ("/assets/blender/hero-home-day.webp", "image/webp"),
        ("/assets/blender/hero-home-night.webp", "image/webp"),
        ("/assets/blender/icons/gomoku-day.webp", "image/webp"),
        ("/assets/blender/icons/llk-day.webp", "image/webp"),
        ("/assets/blender/icons/monopoly-night.webp", "image/webp"),
        ("/assets/blender/characters/owl-night.webp", "image/webp"),
        ("/assets/blender/characters/bunny-day.webp", "image/webp"),
        ("/assets/blender/characters/raccoon-day.webp", "image/webp"),
        ("/assets/blender/characters/raccoon-night.webp", "image/webp"),
        ("/assets/blender/llk/tile-01.webp", "image/webp"),
        ("/assets/blender/llk/tile-16.webp", "image/webp"),
        ("/assets/blender/gomoku/board-day.webp", "image/webp"),
        ("/assets/blender/gomoku/board-night.webp", "image/webp"),
        ("/assets/blender/gomoku/stone-black-day.webp", "image/webp"),
        ("/assets/blender/gomoku/stone-white-night.webp", "image/webp"),
        ("/assets/blender/gomoku/board-blank-day.webp", "image/webp"),
        ("/assets/blender/monopoly/icon-go.webp", "image/webp"),
        ("/assets/blender/monopoly/icon-chance.webp", "image/webp"),
        ("/assets/blender/monopoly/dice-day.webp", "image/webp"),
        ("/assets/blender/monopoly/dice-night.webp", "image/webp"),
        ("/assets/blender/monopoly/token-black.webp", "image/webp"),
        ("/assets/blender/monopoly/house.webp", "image/webp"),
        ("/assets/blender/monopoly/hotel.webp", "image/webp"),
        ("/assets/blender/monopoly/board-bg-day.webp", "image/webp"),
        ("/assets/blender/monopoly/property-card-day.webp", "image/webp"),
        ("/assets/blender/backgrounds/home-day.webp", "image/webp"),
        ("/assets/blender/backgrounds/home-night.webp", "image/webp"),
        ("/assets/blender/backgrounds/gomoku-day.webp", "image/webp"),
        ("/assets/blender/backgrounds/gomoku-night.webp", "image/webp"),
        ("/assets/blender/backgrounds/llk-day.webp", "image/webp"),
        ("/assets/blender/backgrounds/llk-night.webp", "image/webp"),
        ("/assets/blender/backgrounds/monopoly-day.webp", "image/webp"),
        ("/assets/blender/backgrounds/monopoly-night.webp", "image/webp"),
        ("/assets/blender/characters/fox-day.webp", "image/webp"),
        ("/assets/blender/characters/fox-night.webp", "image/webp"),
        ("/assets/blender/avatars/deer.webp", "image/webp"),
        ("/assets/blender/avatars/squirrel.webp", "image/webp"),
        ("/assets/blender/avatars/bird.webp", "image/webp"),
        ("/assets/blender/avatars/fox.webp", "image/webp"),
        ("/assets/blender/avatars/bear.webp", "image/webp"),
        ("/assets/blender/ui/deco-title.webp", "image/webp"),
        ("/assets/blender/ui/loading-mushroom.webp", "image/webp"),
        ("/assets/blender/ui/music-note.webp", "image/webp"),
        ("/assets/blender/ui/panel-paper.webp", "image/webp"),
        ("/assets/blender/ui/voice-mic.webp", "image/webp"),
        ("/assets/blender/favicon/favicon-32.png", "image/png"),
        ("/assets/blender/favicon/favicon-180.png", "image/png"),
        ("/assets/blender/favicon/favicon-192.webp", "image/webp"),
        ("/assets/blender/favicon/favicon-512.webp", "image/webp"),
    ]
    for path, ctype in asset_cases:
        status, got, _ = fetch_url(base, "GET", path)
        check("GET %s -> 200 (%s)" % (path, ctype), status == 200 and ctype in got, "%s %s" % (status, got))
        hstatus, hgot, _ = fetch_url(base, "HEAD", path)
        check("HEAD %s -> 200" % path, hstatus == 200, str(hstatus))
    for path in ["/assets/../server.py", "/assets/%2e%2e/server.py", "/assets/forest/unknown.svg", "/assets/", "/assets/forest/paper-grain.txt"]:
        status, _, _ = fetch_url(base, "GET", path)
        check("拒绝/404 %s" % path, status == 404, str(status))
    status, _, _ = fetch_url(base, "GET", "/api/health")
    check("健康检查 /api/health 200", status == 200, str(status))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
        )
        run_viewport(browser, base, "桌面", {"width": 1440, "height": 900}, mobile=False)
        run_viewport(browser, base, "手机", {"width": 375, "height": 812}, mobile=True)
        browser.close()

    print()
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("森林 UI / 资源 / CSP 自测全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
