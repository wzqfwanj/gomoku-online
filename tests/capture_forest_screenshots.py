#!/usr/bin/env python3
"""生成水彩森林皮肤的实现截图：4 页 × 日/夜 × 桌面/手机。

前置：先启动服务 python server.py --port 8086
运行：python tests/capture_forest_screenshots.py [--port 8086]
输出：docs/screenshots/forest/{home,gomoku,llk,monopoly}-{day,night}-{desktop,mobile}.png

桌面：1440×900 视口；手机：375px 宽，高度取页面自然高度（整页），
避免 fixed 音乐条在 full_page 截图里被合成到页面中部。
"""

import argparse
import datetime
import pathlib

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8086)
    parser.add_argument("--base", default="", help="线上地址（如 https://wkeeli.cn/gomoku/）；默认 http://127.0.0.1:<port>/")
    parser.add_argument("--out", default="", help="输出目录（默认 docs/screenshots/forest；C 3D 可用 docs/screenshots/c-3d/batch1）")
    args = parser.parse_args()
    base = (args.base.rstrip("/") + "/") if args.base else ("http://127.0.0.1:%d/" % args.port)
    repo = pathlib.Path(__file__).resolve().parent.parent
    out = pathlib.Path(args.out) if args.out else (repo / "docs" / "screenshots" / "forest")
    if not out.is_absolute():
        out = repo / out
    out.mkdir(parents=True, exist_ok=True)

    def join_url(room):
        return base + "?room=" + room

    def install_day_clock(page):
        # 固定在北京时间 17:56:30（日落 17:58 前，自动晨光）；截图前推过日落即自动星夜。
        page.clock.install(time=datetime.datetime(2026, 3, 20, 17, 56, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=8))))

    def cross_sunset_to_night(page):
        page.clock.run_for(5 * 60 * 1000)
        page.wait_for_timeout(1000)

    def click_board(pg, x, y):
        box = pg.locator("#board").bounding_box()
        size = min(box["width"], box["height"])
        pad = size * 0.065
        step = (size - pad * 2) / 14
        pg.mouse.click(box["x"] + pad + x * step, box["y"] + pad + y * step)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
        )
        for mode, vp, mobile in [
            ("desktop", {"width": 1440, "height": 900}, False),
            ("mobile", {"width": 375, "height": 812}, True),
        ]:
            common = dict(device_scale_factor=1, is_mobile=mobile, has_touch=mobile, timezone_id="Asia/Shanghai")
            # ---------- 首页 ----------
            ctx = browser.new_context(viewport=vp, **common)
            pg = ctx.new_page()
            install_day_clock(pg)
            pg.goto(base, wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(650)
            if mobile:
                pg.set_viewport_size({"width": 375, "height": pg.evaluate("document.documentElement.scrollHeight")})
                pg.wait_for_timeout(350)
            pg.screenshot(path=str(out / ("home-day-%s.png" % mode)))
            cross_sunset_to_night(pg)
            pg.screenshot(path=str(out / ("home-night-%s.png" % mode)))
            ctx.close()

            # ---------- 五子棋 ----------
            ctx_a = browser.new_context(viewport=vp, **common)
            ctx_b = browser.new_context(viewport={"width": 1280, "height": 900}, timezone_id="Asia/Shanghai")
            a, b = ctx_a.new_page(), ctx_b.new_page()
            install_day_clock(a)
            a.goto(base, wait_until="networkidle")
            a.evaluate("document.fonts.ready")
            a.wait_for_timeout(500)
            a.locator("#create-gomoku").click()
            a.wait_for_selector("#view-game:not([hidden])")
            a.wait_for_timeout(500)
            room = a.locator("#room-code").inner_text().strip()
            b.goto(join_url(room), wait_until="domcontentloaded")
            b.wait_for_timeout(1100)
            for pg, x, y in [(a, 7, 7), (b, 7, 8), (a, 8, 8), (b, 6, 8), (a, 9, 9)]:
                click_board(pg, x, y)
                a.wait_for_timeout(380)
            a.wait_for_timeout(700)
            if mobile:
                a.set_viewport_size({"width": 375, "height": a.evaluate("document.documentElement.scrollHeight")})
                a.wait_for_timeout(350)
            a.screenshot(path=str(out / ("gomoku-day-%s.png" % mode)))
            cross_sunset_to_night(a)
            a.screenshot(path=str(out / ("gomoku-night-%s.png" % mode)))
            ctx_a.close()
            ctx_b.close()

            # ---------- 连连看 ----------
            ctx_a = browser.new_context(viewport=vp, **common)
            ctx_b = browser.new_context(viewport={"width": 1280, "height": 900}, timezone_id="Asia/Shanghai")
            a, b = ctx_a.new_page(), ctx_b.new_page()
            install_day_clock(a)
            a.goto(base, wait_until="networkidle")
            a.evaluate("document.fonts.ready")
            a.wait_for_timeout(500)
            a.locator("#create-llk").click()
            a.wait_for_selector("#view-llk:not([hidden])")
            a.wait_for_timeout(900)
            room = a.locator("#llk-room-code").inner_text().strip()
            b.goto(join_url(room), wait_until="domcontentloaded")
            b.wait_for_timeout(1000)
            a.locator("#llk-hint").click()
            a.wait_for_timeout(500)
            hinted = a.eval_on_selector_all(
                "#llk-self-board .llk-tile.is-hint", "els => els.map(e => [e.dataset.x, e.dataset.y])"
            )
            if len(hinted) == 2:
                for xx, yy in hinted:
                    a.locator("#llk-self-board .llk-tile[data-x='%s'][data-y='%s']" % (xx, yy)).click()
                    a.wait_for_timeout(220)
            a.wait_for_timeout(500)
            try:
                a.locator("#llk-hint").click()
                a.wait_for_timeout(450)
            except Exception:
                pass
            if mobile:
                a.set_viewport_size({"width": 375, "height": a.evaluate("document.documentElement.scrollHeight")})
                a.wait_for_timeout(350)
            a.screenshot(path=str(out / ("llk-day-%s.png" % mode)))
            cross_sunset_to_night(a)
            a.screenshot(path=str(out / ("llk-night-%s.png" % mode)))
            ctx_a.close()
            ctx_b.close()

            # ---------- 大富翁 ----------
            ctx_a = browser.new_context(viewport=vp, **common)
            ctx_b = browser.new_context(viewport={"width": 1280, "height": 900}, timezone_id="Asia/Shanghai")
            a, b = ctx_a.new_page(), ctx_b.new_page()
            install_day_clock(a)
            a.goto(base, wait_until="networkidle")
            a.evaluate("document.fonts.ready")
            a.wait_for_timeout(500)
            a.locator("#create-monopoly").click()
            a.wait_for_selector("#view-monopoly:not([hidden])")
            a.wait_for_timeout(1100)
            room = a.locator("#mono-room-code").inner_text().strip()
            b.goto(join_url(room), wait_until="domcontentloaded")
            b.wait_for_timeout(1300)
            a.locator("#mono-roll").click()
            a.wait_for_timeout(1700)
            if mobile:
                a.set_viewport_size({"width": 375, "height": a.evaluate("document.documentElement.scrollHeight")})
                a.wait_for_timeout(350)
            a.screenshot(path=str(out / ("monopoly-day-%s.png" % mode)))
            cross_sunset_to_night(a)
            a.screenshot(path=str(out / ("monopoly-night-%s.png" % mode)))
            ctx_a.close()
            ctx_b.close()
        browser.close()
    print("saved 16 screenshots to", out)


if __name__ == "__main__":
    main()
