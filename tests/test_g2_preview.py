#!/usr/bin/env python3
"""G2 Batch1（C 水彩手绘 3D 成片）公网预览页自测。

默认线上：https://wkeeli.cn/gomoku/blender-preview/g2-batch1/
本地：python tests/test_g2_preview.py --base http://127.0.0.1:18086/blender-preview/g2-batch1/

覆盖：免登录 200、标题/noindex、gallery 首页入口、42 个相对引用全部 200（34 PNG + 2 HTML + favicon + md/json/txt）、
contact sheet / 1024 原图 / 512/256 下采样可访问、桌面 1440 与手机 375 无横向溢出、16 图全部加载、
无控制台错误/失败资源、不是 SSO/登录页、主游戏入口不受影响。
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


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 g2-preview-test"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), b""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://wkeeli.cn/gomoku/blender-preview/g2-batch1/")
    args = ap.parse_args()
    base = args.base if args.base.endswith("/") else args.base + "/"
    gallery = base.rsplit("g2-batch1/", 1)[0]
    game_base = base.split("/gomoku/")[0] + "/gomoku/" if "/gomoku/" in base else None
    if "/blender-preview/" in base:
        game_base = base.split("/blender-preview/")[0] + "/"

    print("[1] 页面免登录与入口")
    st, ct, body = fetch(base)
    html = body.decode("utf-8", "replace")
    check("G2 Batch1 页 200（免 Cookie）", st == 200, str(st))
    check("Content-Type text/html", "text/html" in ct, ct)
    check("标题含 G2 Batch1 / C 风格成片", "G2 Batch1" in html and "C 风格成片" in html)
    check("含 noindex", 'name="robots"' in html and "noindex" in html)
    check("不是 SSO/登录页", not any(x in html for x in ("登录", "forward_auth")))
    check("不引用外链 CDN", "http://" not in html.replace("http://www.w3.org", "") and "https://cdn" not in html)
    st, ct, g = fetch(gallery)
    gh = g.decode("utf-8", "replace")
    check("父级 gallery 200 且含 G2 Batch1 入口链接", st == 200 and 'href="g2-batch1/"' in gh and "G2 Batch1" in gh, str(st))
    # 直接 contact sheet 地址（手机可单独打开）
    for ref in ["contact-sheet-day.png", "contact-sheet-night.png"]:
        st, ct, data = fetch(base + ref)
        check("contact sheet 200: " + ref, st == 200 and ct.startswith("image/png") and len(data) > 100000, "%s %s %s" % (st, ct, len(data)))

    print("[2] 页面内全部相对引用")
    refs = sorted(set(re.findall(r'(?:href|src)="([^"]+)"', html)))
    refs = [r for r in refs if not r.startswith(("http://", "https://", "#", "mailto:"))]
    bad = []
    types = {}
    for ref in refs:
        target = urllib.parse.urljoin(base, ref)
        st, ct, data = fetch(target)
        mt = ct.split(";")[0]
        types[mt] = types.get(mt, 0) + 1
        if st != 200 or not data:
            bad.append((ref, st))
    check("相对引用共 40 个（去重后；38 本地+../父级）", len(refs) == 40, str(len(refs)))
    check("全部引用 200", not bad, str(bad[:5]))
    check("34 张 PNG（2 contact + 2 hero + 6 角色/头像 + 6 图标 + 18 下采样/链接去重）", types.get("image/png") == 34, str(types))
    for ref in ["hero/hero_home_day.png", "characters/char_owl_night.png", "icons/icon_monopoly_day.png",
                "sizes/hero/hero_home_day_520x600.png", "sizes/icons/icon_llk_day_256x256.png",
                "G2-BATCH1-REPORT.md", "G2-BATCH1-manifest.json", "G2-BATCH1-manifest.sha256.txt"]:
        st, ct, data = fetch(base + ref)
        check("关键资源 200: " + ref, st == 200 and len(data) > 50, "%s %s" % (st, ct))

    print("[3] 浏览器：桌面 1440 / 手机 375（全新无登录 context）")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        for label, vp, mobile in [("桌面", {"width": 1440, "height": 900}, False), ("手机", {"width": 375, "height": 812}, True)]:
            ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
            page = ctx.new_page()
            errs, badr = [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: badr.append((r.status, r.url)) if r.status >= 400 else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(500)
            check(label + " 标题含 G2 Batch1", "G2 Batch1" in page.title(), page.title())
            check(label + " 14 张资产卡 + 2 contact sheet", page.locator("figure.card").count() == 14 and page.locator('a.sheet').count() == 2, "%d/%d" % (page.locator("figure.card").count(), page.locator("a.sheet").count()))
            for i in range(page.locator("img").count()):
                page.locator("img").nth(i).scroll_into_view_if_needed()
                page.wait_for_timeout(120)
            page.wait_for_timeout(1000)
            stats = page.eval_on_selector_all("img", "els => els.map(i => [i.complete, i.naturalWidth])")
            loaded = sum(1 for c, w in stats if c and w > 0)
            check(label + " 全部图加载成功（16/16）", loaded == 16, "%d/16" % loaded)
            check(label + " 375/1440 无横向溢出", page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1, str(page.evaluate("document.documentElement.scrollWidth - window.innerWidth")))
            check(label + " 无 JS/控制台错误", not errs, "; ".join(errs[:3]))
            check(label + " 无失败资源", not badr, str(badr[:3]))
            ctx.close()
        browser.close()

    if game_base:
        print("[4] 主站/旧预览未受影响")
        st, ct, body = fetch(game_base + "blender-preview/")
        check("旧 gallery 200", st == 200, str(st))
        st, ct, body = fetch(game_base)
        g = body.decode("utf-8", "replace")
        check("游戏首页 200 且仍为联机小游戏", st == 200 and "<title>联机小游戏</title>" in g, str(st))
        check("游戏首页仍无主题按钮", "theme-toggle" not in g)

    print()
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("G2 Batch1 预览页部署自测全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
