#!/usr/bin/env python3
"""森林主题自动切换测试（Playwright Clock + 本机 Edge，无需等待真实时间）。

覆盖：
  · 本地时间自动昼夜（日出/日落实测近似）
  · 跨过日出/日落阈值自动切换，并在阈值处清除手动预览
  · 手动切换仅临时有效、不写 localStorage，刷新后回到自动
  · ?theme=day|night 作为测试/临时覆盖
  · 无 JS 时固定优雅日间（即使系统偏好深色）
  · 旧版 gomoku:theme 存储值不会劫持新的自动主题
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

    print("[0] 静态检查：首屏主题脚本顺序")
    html = urllib.request.urlopen(base, timeout=8).read().decode("utf-8", "replace")
    i_theme = html.find('src="theme-init.js"')
    i_any_css = html.find('rel="stylesheet"')
    check("theme-init.js 在样式表之前同步加载", 0 <= i_theme < i_any_css, (i_theme, i_any_css))
    check("默认无 data-theme 属性（交给 theme-init 首屏设置）", '<html lang="zh-CN">' in html)
    check("无内联 style 属性", 'style="' not in html)
    check("无 data: 图片/字体资源", "data:image" not in html and "data:font" not in html)
    check("引用本地 forest.css", 'href="forest.css"' in html)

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
        check("主题按钮显示下一步动作「入夜」", page.locator(".theme-toggle-text").inner_text().strip() == "入夜")
        ctx.close()

        print("[2] 跨过日出阈值：自动从星夜切到晨光")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 5, 59, 30))
        before = page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]")
        page.clock.run_for(4 * 60 * 1000)
        page.wait_for_timeout(150)
        after = page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]")
        check("05:59 自动为星夜", before == ["dark", "auto"], str(before))
        check("跨过日出后自动为晨光", after == ["light", "auto"], str(after))
        ctx.close()

        print("[3] 手动预览在跨越阈值后回到自动")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 17, 56, 30))
        check("日落前自动为晨光", page.evaluate("document.documentElement.dataset.theme") == "light")
        page.locator("#theme-toggle").click()
        page.wait_for_timeout(200)
        check("点击后进入手动预览（星夜）", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["dark", "manual"])
        page.clock.run_for(5 * 60 * 1000)
        page.wait_for_timeout(200)
        state = page.evaluate(
            "({ theme: document.documentElement.dataset.theme, mode: document.documentElement.dataset.themeMode,"
            " manual: window.FairytaleTheme.isManual(),"
            " title: document.getElementById('theme-toggle').getAttribute('title') })"
        )
        check("跨过日落阈值后手动预览被清除", state["mode"] == "auto" and state["manual"] is False, str(state))
        check("跨过日落阈值后自动为星夜", state["theme"] == "dark", str(state))
        check("跨阈值后主题按钮标题回到自动说明", "主题跟随本地时间" in (state["title"] or ""), state["title"] or "")
        ctx.close()

        print("[4] 手动切换只作临时预览：不写存储、刷新回到自动")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 12, 0, 0))
        check("正午自动为晨光", page.evaluate("document.documentElement.dataset.theme") == "light")
        page.locator("#theme-toggle").click()
        page.wait_for_timeout(200)
        check("手动切到星夜", page.evaluate("document.documentElement.dataset.theme") == "dark")
        check("手动模式标记", page.evaluate("document.documentElement.dataset.themeMode") == "manual")
        stored = page.evaluate("localStorage.getItem('gomoku:theme')")
        check("手动切换不写入 gomoku:theme", stored is None, str(stored))
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(300)
        check(
            "刷新后回到自动晨光",
            page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["light", "auto"],
        )
        ctx.close()

        print("[5] URL 测试/覆盖参数 ?theme=day|night")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 23, 0, 0))
        check("夜间默认自动为星夜", page.evaluate("document.documentElement.dataset.theme") == "dark")
        page.goto(base + "?theme=day", wait_until="domcontentloaded")
        page.wait_for_timeout(250)
        check("?theme=day 覆盖为晨光（手动）", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["light", "manual"])
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(250)
        check("去掉参数后回到自动星夜", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["dark", "auto"])
        ctx.close()
        ctx, page = new_page(browser, base + "?theme=night", at(2026, 3, 20, 12, 0, 0))
        check("?theme=night 覆盖为星夜（手动）", page.evaluate("[document.documentElement.dataset.theme, document.documentElement.dataset.themeMode]") == ["dark", "manual"])
        ctx.close()

        print("[6] 忽略旧版持久化偏好 gomoku:theme")
        ctx, page = new_page(browser, base, at(2026, 3, 20, 12, 0, 0), legacy_theme="dark")
        check("正午自动晨光，不被旧 dark 偏好劫持", page.evaluate("document.documentElement.dataset.theme") == "light")
        ctx.close()

        print("[7] 无 JS 时优雅显示日间（即使系统偏好深色）")
        ctx, page = new_page(browser, base, None, js=False, color_scheme="dark")
        check("无 JS 时 html 无 data-theme", page.evaluate("document.documentElement.getAttribute('data-theme')") is None)
        colors = page.evaluate(
            "({ body: getComputedStyle(document.body).backgroundColor,"
            " title: getComputedStyle(document.querySelector('.fh-title')).color,"
            " wash: getComputedStyle(document.querySelector('.forest-wash')).backgroundImage,"
            " dayArt: getComputedStyle(document.querySelector('.fh-art--day')).display,"
            " nightArt: getComputedStyle(document.querySelector('.fh-art--night')).display,"
            " cards: document.querySelectorAll('.fh-card').length })"
        )
        check("无 JS 背景为奶油纸日间色", colors["body"] == "rgb(248, 243, 231)", colors["body"])
        check("无 JS 标题为日间墨绿", colors["title"] == "rgb(46, 64, 52)", colors["title"])
        check("无 JS 使用日间水彩底纹", "wash-day.svg" in (colors["wash"] or ""), colors["wash"])
        check("无 JS 显示白天狐狸场景", colors["dayArt"] == "block" and colors["nightArt"] == "none", str(colors))
        check("无 JS 首页三卡仍可见", colors["cards"] == 3, str(colors["cards"]))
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
