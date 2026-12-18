#!/usr/bin/env python3
"""五子棋 C 棋盘回退自测：拦截完整网格盘（board-{day,night}.webp），验证自动改用
board-blank-{day,night}.webp + Canvas 网格/外框/星位，页面仍可正常建房间/无溢出。

用法：python tests/test_board_fallback.py [--base https://wkeeli.cn/gomoku/]
"""
import argparse
import re
import sys
import urllib.parse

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://wkeeli.cn/gomoku/")
    args = ap.parse_args()
    base = args.base if args.base.endswith("/") else args.base + "/"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page = ctx.new_page()
        reqs, errs, bad = [], [], []
        page.on("request", lambda r: reqs.append(r.url) if "/assets/blender/gomoku/" in r.url else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and "board-day" not in r.url and "board-night" not in r.url else None)
        page.route(re.compile(r"/assets/blender/gomoku/board-(?:day|night)\.webp$"), lambda route: route.abort())
        page.goto(base, wait_until="networkidle")
        page.wait_for_timeout(400)
        page.locator("#create-gomoku").click()
        page.wait_for_selector("#view-game:not([hidden])", timeout=12000)
        page.wait_for_timeout(1600)
        names = sorted(set(u.split("/assets/blender/gomoku/")[-1] for u in reqs))
        check("完整棋盘请求被拦截（模拟加载失败）", any(re.search(r"board-(day|night)\.webp$", n) for n in names), str(names))
        check("自动请求并加载 board-blank-day/night.webp", "board-blank-day.webp" in names and "board-blank-night.webp" in names, str(names))
        check("棋子资源仍加载（黑白日/夜）", all(x in names for x in ["stone-black-day.webp", "stone-black-night.webp", "stone-white-day.webp", "stone-white-night.webp"]), str(names))
        canvas = page.evaluate(
            "(()=>{const c=document.getElementById('board'); const ctx=c.getContext('2d'); const d=ctx.getImageData(0,0,c.width,c.height).data;"
            " let n=0; for(let i=0;i<d.length;i+=4*97){ if(d[i+3]>0) n++; } return {w:c.width,h:c.height,nonEmpty:n};})()"
        )
        check("Canvas 仍绘制（blank 底 + Canvas 网格/星位）", canvas["nonEmpty"] > 1000, str(canvas))
        check("无横向溢出", page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1, str(page.evaluate("document.documentElement.scrollWidth - window.innerWidth")))
        real_errs = [e for e in errs if "ERR_FAILED" not in e and "Failed to load resource" not in e]
        check("除被拦截的棋盘外无 JS/控制台错误", not real_errs, "; ".join(real_errs[:3]))
        check("无其它失败资源", not bad, str(bad[:3]))
        import os
        try:
            page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "gomoku-blank-fallback-live.png"))
        except Exception:
            pass
        ctx.close()
        browser.close()
    print()
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("五子棋 board-blank 回退自测全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
