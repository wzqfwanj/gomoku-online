#!/usr/bin/env python3
"""森林主题自动切换测试（Playwright Clock + 本机 Edge，无需等待真实时间）。

最终产品口径：主题严格按本地现实时间自动（晨光/星夜），不提供任何手动切换或 UI/URL 覆盖。

覆盖：
  · 本地时间自动昼夜（按北纬约 30° 的日出/日落近似）
  · 跨过日出/日落阈值自动切换；刷新/重新打开保持自动
  · 页面无主题按钮、无「回到白天/入夜/可手动临时切换」文案、无 ?theme= 覆盖入口
  · FairytaleTheme 不再暴露 toggle/setManual/clearManual/isManual 等手动 API
  · 旧 ?theme=day|night 参数被忽略；旧 gomoku:theme 存储被忽略；不写 localStorage
  · 无 JS 时固定优雅日间（即使系统偏好深色）
  · 首屏在样式表前同步加载 theme-init.js（避免闪屏）

运行：python tests/test_theme.py [--port 8086]
"""

import argparse
import datetime
import sys
import urllib.request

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


TZ = datetime.timezone(datetime.timedelta(hours=8))


def at(y, m, d, hh, mm, ss=0):
    return datetime.datetime(y, m, d, hh, mm, ss, tzinfo=TZ)


def new_page(browser, base, time_value, js=True, color_scheme="light", legacy_theme=None):
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 900},
        timezone_id="Asia/Shanghai",
        java_script_enabled=js,
        color_scheme=color_scheme,
    )
    if legacy_theme:
        ctx.add_init_script(
            "try { localStorage.setItem('gomoku:theme', %r); } catch (e) {}" % legacy_theme
        )
    page = ctx.new_page()
    if js:
        page.clock.install(time=time_value)
    page.goto(base, wait_until="domcontentloaded")
    if js:
        page.wait_for_timeout(250)
    return ctx, page


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8086)
    args = parser.parse_args()
    base = "http://127.0.0.1:%d/" % args.port

    print("[0] 静态检查：严格自动，无手动入口")
    html = urllib.request.urlopen(base, timeout=8).read().decode("utf-8", "replace")
    theme_js = urllib.request.urlopen(base + "theme-init.js", timeout=8).read().decode("utf-8", "replace")
    i_theme = html.find('src="theme-init.js"')
    i_any_css = html.find('rel="stylesheet"')
    check("theme-init.js 在样式表之前同步加载", 0 <= i_theme < i_any_css, (i_theme, i_any_css))
    check("默认无 data-theme 属性（交给 theme-init 首屏设置）", '<html lang="zh-CN">' in html)
    check("无内联 style 属性", 'style="' not in html)
    check("无 data: 图片/字体资源", "data:image" not in html and "data:font" not in html)
    check("引用本地 forest.css", 'href="forest.css"' in html)
    check("页面无主题按钮 DOM", 'theme-toggle' not in html and 'id="theme-toggle"' not in html)
    check("页面无「回到白天/入夜/可手动临时切换」文案", all(s not in html for s in ("回到白天", "入夜", "可手动临时切换", "手动切换")))
    check("首页说明为严格自动口吻", "跟随本地时间自动切换" in html and "跨过日出/日落时刻" in html)
    check("theme-init.js 无 URL ?theme 覆盖", "URLSearchParams" not in theme_js and "readOverrideFromUrl" not in theme_js)
    check("theme-init.js 无手动切换 API", all(s not in theme_js for s in ("setManual", "clearManual", "manualTheme", "isManual", "toggle")))
    check("theme-init.js 不写 localStorage", "localStorage" not in theme_js or "无 localStorage" in theme_js)
    check("theme-init.js 仍按本地时间自动", "computeAuto" in theme_js and "nextBoundary" in theme_js and "handleBoundary" in theme_js)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)

        print("[1] 本地日出/日落近似与自动判定")
        ctx, page = new_page(browser, base, at(2026, 6, 21, 12, 0))
        sun = page.evaluate(
            "(() => { const t = window.FairytaleTheme;"
            " const summer = t.getSunTimes(new Date(2026, 5, 21, 12));"
            " const winter = t.getSunTimes(new Date(2026, 11, 21, 12));"
            " const eq = t.getSunTimes(new Date(2026, 2, 20, 12));"
            " const auto = (h, m) => t.computeAuto(new Date(2026, 2, 20, h, m));"
            " return { summer, winter, eq,"
            "   day: auto(12, 0), night: auto(3, 0),"
            "   beforeRise: auto(6, 1), atRise: auto(6, 2), beforeSet: auto(17, 57), afterSet: auto(17, 59),"
            "   lat: t.LAT_DEG }; })()"
        )
        check("日间 12:00 为晨光", sun["day"] == "light", sun["day"])
        check("凌晨 03:00 为星夜", sun["night"] == "dark", sun["night"])
        check("日出前 1 分钟仍为星夜", sun["beforeRise"] == "dark", sun["beforeRise"])
        check("日出时刻切为晨光", sun["atRise"] == "light", sun["atRise"])
        check("日落前仍为晨光", sun["beforeSet"] == "light", sun["beforeSet"])
        check("日落后切为星夜", sun["afterSet"] == "dark", sun["afterSet"])
        check("夏至白昼长于冬至", sun["summer"]["sunrise"] < sun["winter"]["sunrise"] and sun["summer"]["sunset"] > sun["winter"]["sunset"], str(sun["summer"]))
        check("近似纬度可配置为 30°N", sun["lat"] == 30)
        check("当前（正午）自动主题为 light", page.evaluate("document.documentElement.dataset.theme") == "light")
        check("自动模式标记", page.evaluate("document.documentElement.dataset.themeMode") == "auto")
        check("无主题按钮", page.locator("#theme-toggle").count() == 0)
        check("页面文本无手动切换入口", all(s not in page.locator("body").inner_text() for s in ("回到白天", "入夜", "可手动临时切换")))
        api = page.evaluate("Object.keys(window.FairytaleTheme).sort()")
        check("FairytaleTheme 无手动 API（仅自动/监听/调度）", all(k not in api for k in ("toggle", "setManual", "clearManual", "isManual", "manualTheme")), str(api))
        meta = page.evaluate("document.querySelector('meta[name=theme-color]').getAttribute('content')")
        check("晨光 theme-color 同步为 #F8F3E7", meta == "#F8F3E7", str(meta))
        ctx.close()

        print("[2] 跨过日出阈值：自动从星夜切到晨光")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 5, 59, 30))
        before = page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]")
        page.clock.run_for(4 * 60 * 1000)
        page.wait_for_timeout(180)
        after = page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]")
        check("05:59 自动为星夜", before == ["dark", "auto"], str(before))
        check("跨过日出后自动为晨光（无需点击/刷新）", after == ["light", "auto"], str(after))
        check("跨阈值后不出现主题按钮", page.locator("#theme-toggle").count() == 0)
        ctx.close()

        print("[3] 跨过日落阈值：自动从晨光切到星夜")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 17, 56, 30))
        before = page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]")
        page.clock.run_for(5 * 60 * 1000)
        page.wait_for_timeout(180)
        after = page.evaluate(
            "({ theme: document.documentElement.dataset.theme, mode: document.documentElement.dataset.themeMode,"
            " meta: document.querySelector('meta[name=theme-color]').getAttribute('content') })"
        )
        check("日落前自动为晨光", before == ["light", "auto"], str(before))
        check("跨过日落自动为星夜", after["theme"] == "dark" and after["mode"] == "auto", str(after))
        check("星夜 theme-color 同步为 #15211D", after["meta"] == "#15211D", str(after["meta"]))
        ctx.close()

        print("[4] 刷新/重新打开保持自动，不依赖存储")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 12, 0, 0))
        check("正午自动为晨光", page.evaluate("document.documentElement.dataset.theme") == "light")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(300)
        check("刷新后仍自动晨光", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["light", "auto"])
        stored = page.evaluate("localStorage.getItem('gomoku:theme')")
        check("主题不写入 localStorage", stored is None, str(stored))
        ctx.close()
        ctx, page = new_page(browser, base, at(2026, 3, 20, 23, 0, 0))
        check("夜间自动为星夜", page.evaluate("document.documentElement.dataset.theme") == "dark")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(300)
        check("重新打开仍自动星夜", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["dark", "auto"])
        ctx.close()

        print("[5] 旧入口/旧偏好均被忽略：?theme= 与 gomoku:theme")
        ctx, page = new_page(browser, base + "?theme=night", at(2026, 3, 20, 12, 0, 0))
        check("正午 ?theme=night 被忽略（仍晨光）", page.evaluate("document.documentElement.dataset.theme") == "light")
        ctx.close()
        ctx, page = new_page(browser, base + "?theme=day", at(2026, 3, 20, 23, 0, 0))
        check("夜间 ?theme=day 被忽略（仍星夜）", page.evaluate("document.documentElement.dataset.theme") == "dark")
        ctx.close()
        ctx, page = new_page(browser, base, at(2026, 3, 20, 12, 0, 0), legacy_theme="dark")
        check("正午自动晨光，旧 gomoku:theme=dark 不劫持", page.evaluate("document.documentElement.dataset.theme") == "light")
        ctx.close()

        print("[6] 无 JS 时优雅显示日间（即使系统偏好深色）")
        ctx, page = new_page(browser, base, None, js=False, color_scheme="dark")
        check("无 JS 时 html 无 data-theme", page.evaluate("document.documentElement.getAttribute('data-theme')") is None)
        colors = page.evaluate(
            "({ body: getComputedStyle(document.body).backgroundColor,"
            " title: getComputedStyle(document.querySelector('.fh-title')).color,"
            " wash: getComputedStyle(document.querySelector('.forest-wash')).backgroundImage,"
            " dayArt: getComputedStyle(document.querySelector('.fh-art--day')).display,"
            " nightArt: getComputedStyle(document.querySelector('.fh-art--night')).display,"
            " cards: document.querySelectorAll('.fh-card').length,"
            " toggles: document.querySelectorAll('#theme-toggle,.theme-toggle').length })"
        )
        check("无 JS 背景为奶油纸日间色", colors["body"] == "rgb(248, 243, 231)", colors["body"])
        check("无 JS 标题为日间墨绿", colors["title"] == "rgb(46, 64, 52)", colors["title"])
        check("无 JS 使用日间水彩底纹", "wash-day.svg" in (colors["wash"] or ""), colors["wash"])
        check("无 JS 显示白天狐狸场景", colors["dayArt"] == "block" and colors["nightArt"] == "none", str(colors))
        check("无 JS 首页三卡仍可见", colors["cards"] == 3, str(colors["cards"]))
        check("无 JS 也无主题按钮", colors["toggles"] == 0, str(colors["toggles"]))
        ctx.close()

        browser.close()

    print()
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("主题测试全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
