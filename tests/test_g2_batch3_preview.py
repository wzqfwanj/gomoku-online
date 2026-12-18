#!/usr/bin/env python3
"""G2 Batch3（E 批：4 页背景 / 5 头像 / char_fox / favicon·UI）公网预览页自测。

默认线上：https://wkeeli.cn/gomoku/blender-preview/g2-batch3/
本地：python tests/test_g2_batch3_preview.py --base http://127.0.0.1:18086/blender-preview/g2-batch3/
"""
import argparse
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
        print("  PASS  %s" % name)
    else:
        FAILED.append(name)
        print("  FAIL  %s  %s" % (name, detail))


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 g2-batch3-preview-test"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), b""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://wkeeli.cn/gomoku/blender-preview/g2-batch3/")
    args = ap.parse_args()
    base = args.base if args.base.endswith("/") else args.base + "/"
    gallery = base.rsplit("g2-batch3/", 1)[0]
    if "/gomoku/" in base:
        game_base = base.split("/gomoku/")[0] + "/gomoku/"
    elif "/blender-preview/" in base:
        game_base = base.split("/blender-preview/")[0] + "/"
    else:
        game_base = None

    print("[1] 页面免登录与入口")
    st, ct, body = fetch(base)
    html = body.decode("utf-8", "replace")
    check("G2 Batch3 预览页 200（免 Cookie）", st == 200, str(st))
    check("Content-Type text/html", "text/html" in ct, ct)
    check("标题含 G2 Batch3 / C 风格全量收官", "G2 Batch3" in html and "C 风格全量收官" in html)
    check("含 noindex", 'name="robots"' in html and "noindex" in html)
    check("不是 SSO/登录页", not any(x in html for x in ("登录", "forward_auth")))
    check("无外链 CDN/脚本", "https://cdn" not in html and "<script" not in html)
    st, ct, g = fetch(gallery)
    gh = g.decode("utf-8", "replace")
    check("父级 gallery 200 且含 Batch3 入口", st == 200 and 'href="g2-batch3/"' in gh and "G2 Batch3" in gh, str(st))
    check("父级 gallery 保留 Batch1/Batch2 入口", 'href="g2-batch1/"' in gh and 'href="g2-batch2/"' in gh)
    for ref in ["batch3/contact-sheet-backgrounds.png", "batch3/contact-sheet-characters.png", "batch3/contact-sheet-ui.png"]:
        st, ct, data = fetch(base + ref)
        check("contact sheet 200: " + ref.split("/")[-1], st == 200 and ct.startswith("image/png") and len(data) > 100000, "%s %s %s" % (st, ct, len(data)))
        check("gallery 有该 sheet 直链: " + ref.split("/")[-1], ref in gh)

    print("[2] 页面内全部相对引用")
    refs = sorted(set(re.findall(r'(?:href|src)="([^"]+)"', html)))
    refs = [r for r in refs if not r.startswith(("http://", "https://", "#", "mailto:"))]
    bad = []
    types = {}
    for ref in refs:
        st, ct, data = fetch(urllib.parse.urljoin(base, ref))
        mt = ct.split(";")[0]
        types[mt] = types.get(mt, 0) + 1
        if st != 200 or not data:
            bad.append((ref, st))
    check("相对引用共 42 个", len(refs) == 42, str(len(refs)))
    check("全部相对引用 200", not bad, str(bad[:5]))
    check("34 PNG + 4 HTML + 1 JSON + md/txt/svg", types.get("image/png") == 34 and types.get("text/html") == 4 and types.get("application/json") == 1 and types.get("text/markdown") == 1 and types.get("text/plain") == 1 and types.get("image/svg+xml") == 1, str(types))
    for ref in ["sizes/backgrounds/bg_home_day_400x250.png", "sizes/backgrounds/bg_home_day_800x500.png", "sizes/backgrounds/bg_monopoly_night_800x500.png",
                "sizes/characters/avatar_fox_256.png", "sizes/characters/avatar_deer_256.png", "sizes/characters/avatar_bear_256.png",
                "sizes/characters/char_fox_day_512x448.png", "sizes/characters/char_fox_night_512x448.png",
                "sizes/ui/ui_deco_title_128.png", "sizes/ui/ui_voice_mic_128.png", "sizes/ui/ui_panel_paper_128.png",
                "sizes/favicon/favicon_fox_256.png", "sizes/favicon/favicon_fox_64.png",
                "G2-BATCH3-REPORT.md", "batch3/G2-BATCH3-manifest.json", "batch3/G2-BATCH3-manifest.sha256.txt"]:
        st, ct, data = fetch(base + ref)
        check("关键资源 200: " + ref, st == 200 and len(data) > 20, "%s %s" % (st, ct))

    print("[3] 浏览器：桌面 1440 / 手机 375（全新无登录 context）")
    host = urllib.parse.urlparse(base).netloc
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        for label, vp, mobile in [("桌面", {"width": 1440, "height": 900}, False), ("手机", {"width": 375, "height": 812}, True)]:
            ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
            page = ctx.new_page()
            errs, badr, ext = [], [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: badr.append((r.status, r.url)) if r.status >= 400 else None)
            page.on("request", lambda r: ext.append(r.url) if urllib.parse.urlparse(r.url).netloc not in (host, "") and not r.url.startswith("data:") else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(500)
            check(label + " 标题含 G2 Batch3", "G2 Batch3" in page.title(), page.title())
            check(label + " 3 sheets + 21 张资产卡", page.locator("a.sheet").count() == 3 and page.locator("figure.card").count() == 21, "%d/%d" % (page.locator("a.sheet").count(), page.locator("figure.card").count()))
            for i in range(page.locator("img").count()):
                page.locator("img").nth(i).scroll_into_view_if_needed()
                page.wait_for_timeout(110)
            loaded = 0
            for _ in range(24):
                stats = page.eval_on_selector_all("img", "els => els.map(i => [i.complete, i.naturalWidth])")
                loaded = sum(1 for c, w in stats if c and w > 0)
                if loaded == 24:
                    break
                page.wait_for_timeout(500)
            check(label + " 全部图加载成功（3 sheets + 21 卡 = 24/24）", loaded == 24, "%d/24" % loaded)
            check(label + " 375/1440 无横向溢出", page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1, str(page.evaluate("document.documentElement.scrollWidth - window.innerWidth")))
            check(label + " 无 JS/控制台错误", not errs, "; ".join(errs[:3]))
            check(label + " 无失败资源", not badr, str(badr[:3]))
            check(label + " 无外部资源请求", not ext, str(ext[:3]))
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(300)
            try:
                import os
                page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "g2-batch3-local-%s.png" % ("mobile" if mobile else "desktop")))
            except Exception:
                pass
            ctx.close()
        browser.close()

    if game_base:
        print("[4] 主站/旧预览未受影响")
        st, ct, body = fetch(game_base + "blender-preview/")
        check("旧 gallery 200", st == 200, str(st))
        for gid, name in [("g2-batch1", "G2 Batch1"), ("g2-batch2", "G2 Batch2")]:
            st, ct, body = fetch(game_base + "blender-preview/" + gid + "/")
            check(name + " 预览仍 200", st == 200, str(st))
        st, ct, body = fetch(game_base)
        g = body.decode("utf-8", "replace")
        check("游戏首页 200 且仍为联机小游戏", st == 200 and "<title>联机小游戏</title>" in g, str(st))
        check("游戏首页仍无主题按钮", "theme-toggle" not in g)
        st, ct, body = fetch(game_base + "g2-batch3/")
        check("根路径 /gomoku/g2-batch3/ 未误落（404）", st == 404, str(st))

    print()
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("G2 Batch3 预览页部署自测全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
