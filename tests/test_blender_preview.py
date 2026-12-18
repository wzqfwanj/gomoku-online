#!/usr/bin/env python3
"""Blender G0 风格样例公网 gallery 自测。

默认测线上：https://wkeeli.cn/gomoku/blender-preview/
本地：python tests/test_blender_preview.py --base http://127.0.0.1:18086/blender-preview/

覆盖：免登录 200、标题/noindex、无尾斜杠 302、gallery 中全部相对引用（54 PNG/7 sheet/REPORT/manifest/favicon）
可访问且 MIME 正确、375px 无横向溢出、18 张展示图（512 档）懒加载后全部成功、控制台/请求无错误、
游戏主入口 /gomoku/ 仍为联机小游戏且严格自动主题（未受影响）。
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


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, follow=True, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 blender-preview-test"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        resp = opener.open(req, timeout=timeout)
        return resp.status, resp.headers.get("Content-Type", ""), resp.headers.get("Location", ""), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.headers.get("Location", ""), b""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://wkeeli.cn/gomoku/blender-preview/")
    args = ap.parse_args()
    base = args.base if args.base.endswith("/") else args.base + "/"
    origin = "%s://%s" % (urllib.parse.urlparse(base).scheme, urllib.parse.urlparse(base).netloc)
    game_base = base[: -len("blender-preview/")]

    print("[1] 免登录与入口")
    st, ct, _, body = fetch(base)
    html = body.decode("utf-8", "replace")
    check("gallery 根路径 200（无 cookie 直接访问）", st == 200, str(st))
    check("Content-Type 为 text/html", "text/html" in ct, ct)
    check("标题为 Blender 材质样例", "游戏平台 · Blender 材质样例" in html, html[:80])
    check("含 noindex 元信息", 'name="robots"' in html and "noindex" in html)
    check("不是 SSO/登录页", not any(x in html for x in ("登录", "forward_auth", "SSO")))
    st2, _, loc, _ = fetch(base.rstrip("/"), follow=False)
    check("无尾斜杠 → 302 补斜杠", st2 in (301, 302, 307, 308), str(st2))
    check("302 Location 指向 /gomoku/blender-preview/", loc.endswith("/blender-preview/") and ("/gomoku/blender-preview/" in loc), loc)

    print("[2] gallery 内全部相对引用")
    refs = sorted(set(re.findall(r'(?:href|src)="([^"]+)"', html)))
    refs = [r for r in refs if not r.startswith(("http://", "https://", "#", "mailto:"))]
    check("引用数量 76（G0 64 + Batch1 3 + Batch2 5 + Batch3 4：页 + 3 sheets）", len(refs) == 76, str(len(refs)))
    bad = []
    ctypes = {}
    for ref in refs:
        st, ct, _, data = fetch(urllib.parse.urljoin(base, ref))
        mt = ct.split(";")[0]
        ctypes[mt] = ctypes.get(mt, 0) + 1
        if st != 200 or not data:
            bad.append((ref, st))
    check("全部相对引用 200 且有内容", not bad, str(bad[:5]))
    check("图片资源 MIME 为 image/png（70 = G0 61 + Batch1 2 + Batch2 4 + Batch3 3 sheets）", ctypes.get("image/png") == 70, str(ctypes))
    check("SVG favicon 1 / markdown 1 / json 1", ctypes.get("image/svg+xml") == 1 and ctypes.get("text/markdown") == 1 and ctypes.get("application/json") == 1, str(ctypes))
    for ref in ["png/c_watercolor/c_watercolor_gomoku_icon_night_1024.png", "png/b_paper/b_paper_fox_day_256.png", "sheets/overview_day_night.png", "REPORT.md", "manifest.json"]:
        st, ct, _, data = fetch(base + ref)
        check("关键资源 200: %s" % ref, st == 200 and len(data) > 100, "%s %s" % (st, ct))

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
            check(label + " 标题正确", "Blender 材质样例" in page.title(), page.title())
            check(label + " 18 张卡片 / 11 个 sheet 链接", page.locator("figure.card").count() == 18 and page.locator('a[href^="sheets/"]').count() == 11)
            check(label + " 展示图使用 512 档", all("_512.png" in (s or "") for s in page.eval_on_selector_all("figure.card img", "els => els.map(e => e.currentSrc || e.src)")))
            # 逐张滚动触发懒加载
            for i in range(page.locator("figure.card img").count()):
                page.locator("figure.card img").nth(i).scroll_into_view_if_needed()
                page.wait_for_timeout(150)
            # 手机网络下 512 图可能稍慢：轮询等待至多 ~10s，避免固定 1.2s 造成的误报
            loaded = 0
            for _ in range(20):
                stats = page.eval_on_selector_all("figure.card img", "els => els.map(i => [i.complete, i.naturalWidth])")
                loaded = sum(1 for c, w in stats if c and w > 0)
                if loaded == 18:
                    break
                page.wait_for_timeout(500)
            check(label + " 展示图懒加载全部成功（18/18）", loaded == 18, "%d/18" % loaded)
            ov = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check(label + " 无横向溢出", ov <= 1, "%dpx" % ov)
            check(label + " 无 JS/控制台错误", not errs, "; ".join(errs[:3]))
            check(label + " 无失败资源", not badr, str(badr[:3]))
            ctx.close()
        # 游戏主入口回归（只用 HTTP 快速检查）
        browser.close()

    print("[4] 游戏主入口未被预览影响")
    st, ct, _, body = fetch(game_base)
    g = body.decode("utf-8", "replace")
    check("GET /gomoku/ 200", st == 200, str(st))
    check("游戏首页标题仍为「联机小游戏」", "<title>联机小游戏</title>" in g)
    check("游戏首页仍加载 theme-init.js 且无主题按钮", "theme-init.js" in g and "theme-toggle" not in g)
    check("游戏 API health 200", fetch(game_base + "api/health")[0] == 200)

    print()
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("Blender 预览页部署自测全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
