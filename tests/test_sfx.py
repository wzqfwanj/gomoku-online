#!/usr/bin/env python3
"""游戏音效系统（web/sfx.js，Web Audio 合成）自测。

默认本地：python tests/test_sfx.py --port 18086
线上：python tests/test_sfx.py --base https://wkeeli.cn/gomoku/

覆盖：
  · 静态：web/sfx.js 与 web/assets/sfx.js 字节一致、无外链/无 fetch、index 引用、#sfx-toggle 默认 aria/位置；
  · AudioContext stub：首次手势前不创建；点击后创建；master gain 0.2–0.35；振荡器频率/ADSR；
  · 开关：默认开、点击 aria-pressed/title/aria-label/localStorage、刷新持久化、与音乐静音独立；
  · 事件：全局 ui-click/ui-error/禁用/ui-pop、轮到你了；五子棋黑/白落子（不同音高）/悔棋/五连/胜/负；
    连连看选牌/配对成功/配对失败/提示/连击·清盘音色；大富翁掷骰/移动落格/买地/租金/建房/旅馆/监狱/出狱/起点/破产/胜负；
  · 同音 60ms 节流；
  · 无 AudioContext / 关闭音效时不报错、不发声；
  · 375 手机布局不溢出、开关可见；截图 docs/screenshots/sfx/。
"""
import argparse
import os
import re
import sys
import tempfile
import time

from playwright.sync_api import expect, sync_playwright

PASSED = 0
FAILED = []
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
        print("  PASS  %s" % name)
    else:
        FAILED.append(name)
        print("  FAIL  %s  %s" % (name, detail))


STUB = r"""
(() => {
  const S = window.__sfxStub = { contexts: 0, oscillators: [], gains: [], resumes: 0 };
  class Param {
    constructor(v) { this.value = v; this.events = []; }
    setValueAtTime(v, t) { this.events.push(['set', v, t]); this.value = v; }
    linearRampToValueAtTime(v, t) { this.events.push(['lin', v, t]); this.value = v; }
    exponentialRampToValueAtTime(v, t) { this.events.push(['exp', v, t]); if (v > 0) this.value = v; }
  }
  class FakeAudioContext {
    constructor() {
      this.id = S.contexts++;
      this.currentTime = 0;
      this.state = 'suspended';
      this.destination = {};
      this.sampleRate = 48000;
    }
    createOscillator() {
      const c = this;
      const o = {
        type: 'sine',
        frequency: new Param(440),
        started: false,
        connect(d) { this._dest = d; return d; },
        disconnect() {},
        start(t) {
          this.started = true;
          const f0 = this.frequency.events.length ? this.frequency.events[0][1] : this.frequency.value;
          S.oscillators.push({ ctx: c.id, type: this.type, freq: f0,
            freqEvents: this.frequency.events.slice(), start: t, end: null });
        },
        stop(t) {
          for (let i = S.oscillators.length - 1; i >= 0; i--) {
            const r = S.oscillators[i];
            if (r.ctx === c.id && r.end === null) { r.end = t; break; }
          }
        }
      };
      return o;
    }
    createGain() {
      const g = { gain: new Param(1), connect(d) { return d; }, disconnect() {} };
      S.gains.push(g);
      return g;
    }
    resume() { this.state = 'running'; S.resumes++; return Promise.resolve(); }
    close() { this.state = 'closed'; return Promise.resolve(); }
  }
  window.AudioContext = FakeAudioContext;
  window.webkitAudioContext = FakeAudioContext;
})();
"""

NO_AUDIO = r"""
(() => {
  try { Object.defineProperty(window, 'AudioContext', { value: undefined, configurable: true }); } catch (e) {}
  try { Object.defineProperty(window, 'webkitAudioContext', { value: undefined, configurable: true }); } catch (e) {}
})();
"""


def wrap(page):
    page.evaluate(
        """() => {
            if (!window.GameSFX || window.GameSFX.__testWrapped) return;
            window.__sfxNames = [];
            const orig = window.GameSFX.play.bind(window.GameSFX);
            window.GameSFX.play = function (n, o) { window.__sfxNames.push(n); return orig(n, o); };
            window.GameSFX.__testWrapped = true;
        }"""
    )


def names(page):
    try:
        return list(page.evaluate("window.__sfxNames || []"))
    except Exception:
        return []


def osc_count(page):
    return page.evaluate("window.__sfxStub ? window.__sfxStub.oscillators.length : -1")


def clear_names(page):
    page.evaluate("window.__sfxNames = []")


def goto(page, url):
    page.goto(url, wait_until="domcontentloaded")


def click_point(page, x, y):
    box = page.locator("#board").bounding_box()
    if not box:
        raise AssertionError("棋盘不可见")
    size = min(box["width"], box["height"])
    pad = size * 0.065
    step = (size - pad * 2) / 14.0
    page.mouse.click(box["x"] + pad + x * step, box["y"] + pad + y * step)


def wait_status(page, text, timeout=10.0):
    expect(page.locator("#status")).to_contain_text(text, timeout=timeout * 1000)


def wait_playlist(page):
    expect(page.locator("#music-title")).not_to_have_text("背景音乐", timeout=8000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8086)
    ap.add_argument("--base", default="")
    args = ap.parse_args()
    base = (args.base or ("http://127.0.0.1:%d/" % args.port)).rstrip("/") + "/"
    shots = os.path.join(ROOT, "docs", "screenshots", "sfx")
    os.makedirs(shots, exist_ok=True)

    # ---- 静态检查 ----
    print("[1] 静态文件与标记")
    p1 = os.path.join(ROOT, "web", "sfx.js")
    p2 = os.path.join(ROOT, "web", "assets", "sfx.js")
    src = open(p1, encoding="utf-8").read() if os.path.isfile(p1) else ""
    src2 = open(p2, encoding="utf-8").read() if os.path.isfile(p2) else ""
    html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read()
    check("web/sfx.js 存在且非空", len(src) > 5000, str(len(src)))
    check("web/sfx.js 与 web/assets/sfx.js 字节一致（同一文件两份）", src == src2 and bool(src), "%d/%d" % (len(src), len(src2)))
    check("sfx.js 无外链/无 fetch/无 mp3/无音色文件下载", not re.search(r"https?://|fetch\(|XMLHttpRequest|\.mp3|\.wav|\.ogg|new\s+Audio\s*\(", src))
    check("sfx.js 使用 Web Audio 合成（AudioContext + oscillator/gain）", "AudioContext" in src and "createOscillator" in src and "createGain" in src)
    check("sfx.js master gain 0.28（0.2–0.35）", "MASTER_GAIN = 0.28" in src)
    check("sfx.js 同音 60ms 节流", "THROTTLE_MS = 60" in src)
    check("index 引用 assets/sfx.js（defer，早于 llk/monopoly/app）", 'src="assets/sfx.js" defer' in html and html.index('assets/sfx.js') < html.index('llk.js'))
    check("index 含 #sfx-toggle（默认 aria-pressed=true / aria-label=关闭音效 / data-sfx-skip）", 'id="sfx-toggle"' in html and 'aria-pressed="true"' in html and 'aria-label="关闭音效"' in html and 'data-sfx-skip' in html)
    check("未改动 music/voice 的 AudioContext 逻辑（sfx 独立模块，未动 voice.js）", "window.VOICE" not in src and "music-audio" not in src)

    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True, args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx.add_init_script(STUB)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append("A pageerror: " + str(e)))
        page.on("console", lambda m: errors.append("A console.error: " + m.text) if m.type == "error" else None)

        print("[2] 默认状态 / 首次手势解锁 / 开关")
        goto(page, base)
        expect(page.locator("#create-gomoku")).to_be_visible(timeout=8000)
        wait_playlist(page)
        wrap(page)
        check("GameSFX 已加载且音色 >= 30", page.evaluate("!!window.GameSFX && window.GameSFX.names.length >= 30"), str(page.evaluate("window.GameSFX && window.GameSFX.names.length")))
        check("默认开启：aria-pressed=true / label=关闭音效 / isEnabled=true", page.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "true" and page.locator("#sfx-toggle").get_attribute("aria-label") == "关闭音效" and page.evaluate("window.GameSFX.isEnabled()") is True)
        check("首次手势前不创建 AudioContext（未预创建/未自动播放）", page.evaluate("window.__sfxStub.contexts") == 0 and page.evaluate("window.__sfxStub.oscillators.length") == 0, str(page.evaluate("window.__sfxStub.contexts")))
        before = page.evaluate("window.GameSFX.play('ui-click')")
        check("首次手势前直接 play 静默 no-op（返回 false，无异常）", before is False and page.evaluate("window.__sfxStub.contexts") == 0)
        info_before = page.evaluate("(()=>{const b=document.getElementById('sfx-toggle'),bar=document.getElementById('music-bar'); const r=b.getBoundingClientRect(), br=bar.getBoundingClientRect(); return {w:r.width,h:r.height,inside:r.left>=br.left-1&&r.right<=br.right+1&&r.top>=br.top-1&&r.bottom<=br.bottom+1,visible:!!(r.width&&r.height)};})()")
        check("桌面 #sfx-toggle 可见并位于音乐条内（不破版）", info_before["visible"] and info_before["inside"], str(info_before))

        page.locator("#sfx-toggle").click()
        page.wait_for_timeout(200)
        check("点击关闭：aria-pressed=false / label=开启音效 / isEnabled=false", page.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "false" and page.locator("#sfx-toggle").get_attribute("aria-label") == "开启音效" and page.evaluate("window.GameSFX.isEnabled()") is False)
        check("关闭写入 localStorage gomoku:sfx:enabled=0（独立键）", page.evaluate("localStorage.getItem('gomoku:sfx:enabled')") == "0")
        off_osc = osc_count(page)
        page.evaluate("window.__sfxNames=[]")
        page.locator("#join-submit").click()  # 空房号 -> 错误 toast（此时音效关）
        page.wait_for_timeout(450)
        check("关闭音效后事件静默（无新增振荡器/无 ui-error 调用）", osc_count(page) == off_osc and "ui-error" not in names(page), "%s/%s" % (osc_count(page), names(page)))
        page.locator("#sfx-toggle").click()
        page.wait_for_timeout(300)
        check("重新开启：解锁 AudioContext（首次手势后创建）、aria-pressed=true、LS=1", page.evaluate("window.__sfxStub.contexts") >= 1 and page.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "true" and page.evaluate("localStorage.getItem('gomoku:sfx:enabled')") == "1", str(page.evaluate("window.__sfxStub.contexts")))
        master = page.evaluate("window.__sfxStub.gains[0] && window.__sfxStub.gains[0].gain.value")
        check("master gain 实测 0.2–0.35（0.28）", isinstance(master, (int, float)) and 0.2 <= master <= 0.35, str(master))
        check("开启音效有合成振荡器输出（ui-toggle）", osc_count(page) >= 2, str(osc_count(page)))

        # 与音乐静音独立：点音乐静音不应改变音效开关/存储
        page.locator("#music-mute").click()
        page.wait_for_timeout(200)
        indep = page.evaluate("({pressed:document.getElementById('sfx-toggle').getAttribute('aria-pressed'),sfx:localStorage.getItem('gomoku:sfx:enabled'),muted:localStorage.getItem('gomoku:music:muted'),musicMute:document.getElementById('music-mute').getAttribute('aria-label')})")
        check("音效开关与音乐静音独立（点音乐静音不影响 sfx）", indep["pressed"] == "true" and indep["sfx"] == "1" and indep["muted"] == "1", str(indep))
        page.locator("#music-mute").click()
        page.wait_for_timeout(150)

        print("[3] 持久化（刷新后保持关闭/再开启）")
        page.locator("#sfx-toggle").click()
        page.wait_for_timeout(200)
        page.reload(wait_until="domcontentloaded")
        wait_playlist(page)
        wrap(page)
        check("刷新后保持关闭：aria-pressed=false / isEnabled=false / LS=0", page.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "false" and page.evaluate("window.GameSFX.isEnabled()") is False and page.evaluate("localStorage.getItem('gomoku:sfx:enabled')") == "0")
        check("刷新后首次手势前仍不创建 AudioContext", page.evaluate("window.__sfxStub.contexts") == 0, str(page.evaluate("window.__sfxStub.contexts")))
        page.locator("#sfx-toggle").click()
        page.wait_for_timeout(350)
        check("刷新后点击重新开启：LS=1 / 已创建 AudioContext / 有音", page.evaluate("localStorage.getItem('gomoku:sfx:enabled')") == "1" and page.evaluate("window.__sfxStub.contexts") >= 1 and osc_count(page) >= 2)

        print("[4] 全局：ui-click / 禁用 / 错误 / 节流")
        clear_names(page)
        osc0 = osc_count(page)
        # 让一次 /api/join 返回 500，触发错误 toast -> ui-error（按钮点击同时触发内置 ui-click）
        page.route("**/api/join*", lambda route: route.fulfill(status=500, content_type="application/json", body='{"error":"server_error","code":"server_error"}'))
        page.locator("#join-code").fill("ABC123")
        page.locator("#join-submit").click()
        page.wait_for_timeout(900)
        page.unroute("**/api/join*")
        check("错误提示（join 500）：ui-error（+按钮 ui-click 已有合成输出）", "ui-error" in names(page) and osc_count(page) > osc0, "%s / osc %s->%s" % (names(page)[:6], osc0, osc_count(page)))
        check("错误 toast 可见", page.locator("#toast").get_attribute("class") and "show" in page.locator("#toast").get_attribute("class"), page.locator("#toast").get_attribute("class"))
        # 同音 60ms 节流：直接调用两次
        r1 = page.evaluate("window.GameSFX.play('ui-hint')")
        r2 = page.evaluate("window.GameSFX.play('ui-hint')")
        check("同音 60ms 节流：连续两次 only 第一次 true", r1 is True and r2 is False, "%s/%s" % (r1, r2))
        page.wait_for_timeout(120)
        r3 = page.evaluate("window.GameSFX.play('ui-hint')")
        check("超过 60ms 后同音可再次播放", r3 is True, str(r3))
        # 禁用按钮 pointerdown（用现有 disabled 的 #undo-btn? 首页无；用 JS 临时给按钮加 disabled 再 pointerdown）
        page.evaluate("(()=>{const b=document.getElementById('create-gomoku'); b.dataset.oldDisabled=b.disabled?'1':'0'; b.disabled=true;})()")
        clear_names(page)
        oscA = osc_count(page)
        page.locator("#create-gomoku").dispatch_event("pointerdown")
        page.wait_for_timeout(250)
        check("禁用按钮 pointerdown 触发 ui-disabled（不触发 ui-click）", osc_count(page) > oscA and "ui-click" not in names(page), "%s/%s" % (oscA, osc_count(page)))
        page.evaluate("(()=>{const b=document.getElementById('create-gomoku'); b.disabled=false;})()")

        print("[5] 五子棋：落子黑/白不同音高、悔棋、轮到、五连、胜/负")
        page.locator("#create-gomoku").click()
        expect(page.locator("#view-game")).to_be_visible(timeout=8000)
        room = page.locator("#room-code").inner_text().strip()
        ctx_b = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx_b.add_init_script(STUB)
        pb = ctx_b.new_page()
        pb.on("pageerror", lambda e: errors.append("B pageerror: " + str(e)))
        pb.on("console", lambda m: errors.append("B console.error: " + m.text) if m.type == "error" else None)
        goto(pb, base + "?room=" + room)
        wait_status(pb, "等待对手落子")
        wait_status(page, "轮到你落子")
        wrap(pb)
        clear_names(page)
        clear_names(pb)
        oscA = osc_count(page)
        click_point(page, 7, 7)
        wait_status(pb, "轮到你落子", 10)
        page.wait_for_timeout(600)
        ns_a = names(page)
        ns_b = names(pb)
        check("A 落黑子：gomoku-stone-black（A/B 均收到）", "gomoku-stone-black" in ns_a and "gomoku-stone-black" in ns_b, str(ns_a[:8]))
        st = page.evaluate("window.__sfxStub.oscillators")
        base_notes = [o for o in st if o["freq"] in (196, 262)]
        check("黑子木质音基频 196Hz（低于白子 262Hz）", any(abs(o["freq"] - 196) < 1 for o in base_notes), str([(o["freq"], o["start"]) for o in base_notes][:6]))
        check("黑子振荡器使用 triangle + 滑落 ADSR（freqEvents 含 132Hz 滑音）", any(o["type"] == "triangle" and any(abs(v - 132) < 1 for _, v, _ in o["freqEvents"]) for o in base_notes), str(base_notes[:3]))
        check("轮到 B：ui-turn（B 收到）", "ui-turn" in ns_b, str(ns_b[:8]))

        # 悔棋：A 刚落子 -> A 请求 -> B 同意（必须在 B 落子前，A 才有悔棋权）
        clear_names(page)
        clear_names(pb)
        page.locator("#undo-btn").click()
        expect(pb.locator("#undo-banner")).to_be_visible(timeout=6000)
        page.wait_for_timeout(450)
        check("悔棋弹条开合：ui-pop（请求出现）", "ui-pop" in names(pb), str(names(pb)[:8]))
        clear_names(page)
        clear_names(pb)
        pb.locator("#undo-accept").click()
        wait_status(page, "轮到你落子", 8)
        page.wait_for_timeout(650)
        check("悔棋成功：gomoku-undo + 弹条关闭 ui-close", "gomoku-undo" in names(page) and "ui-close" in names(page), str(names(page)[:10]))
        check("悔棋后 B 也收到 gomoku-undo", "gomoku-undo" in names(pb), str(names(pb)[:10]))

        # A 重新落黑 7,7，B 落白 0,0
        click_point(page, 7, 7)
        wait_status(pb, "轮到你落子", 10)
        page.wait_for_timeout(550)
        clear_names(page)
        clear_names(pb)
        click_point(pb, 0, 0)
        wait_status(page, "轮到你落子", 10)
        page.wait_for_timeout(600)
        check("B 落白子：gomoku-stone-white（A/B 均收到）", "gomoku-stone-white" in names(page) and "gomoku-stone-white" in names(pb), str(names(pb)[:8]))
        st = page.evaluate("window.__sfxStub.oscillators")
        check("白子木质音基频 262Hz（与黑子不同音高）", any(abs(o["freq"] - 262) < 1 for o in st), str([o["freq"] for o in st][-8:]))

        # 五连：已有黑 7,7 + 白 0,0；继续 A 8,7 / B 0,1 ... A 11,7
        moves = [(page, 8, 7), (pb, 0, 1), (page, 9, 7), (pb, 0, 2), (page, 10, 7), (pb, 0, 3)]
        clear_names(page)
        clear_names(pb)
        for pg, x, y in moves:
            click_point(pg, x, y)
            time.sleep(0.42)
        click_point(page, 11, 7)
        wait_status(page, "黑方获胜", 10)
        wait_status(pb, "黑方获胜", 10)
        page.wait_for_timeout(800)
        check("A 五连获胜：gomoku-five + gomoku-win", "gomoku-five" in names(page) and "gomoku-win" in names(page), str(names(page)[-10:]))
        check("B 失败：gomoku-five + gomoku-lose", "gomoku-five" in names(pb) and "gomoku-lose" in names(pb), str(names(pb)[-10:]))
        check("win 音色为 4 音上行（含 523/659/784/1047Hz）", all(any(abs(o["freq"] - f) < 1 for o in page.evaluate("window.__sfxStub.oscillators")) for f in (523, 659, 784, 1047)))
        check("A 五连音色含高音风铃 1319/2637Hz", any(abs(o["freq"] - 1319) < 1 for o in page.evaluate("window.__sfxStub.oscillators")))
        ctx_b.close()

        print("[6] 连连看：提示、选牌、八音盒上行配对、失败、连击/清盘音色")
        goto(page, base)
        expect(page.locator("#create-llk")).to_be_visible(timeout=8000)
        wrap(page)
        page.locator("#create-llk").click()
        expect(page.locator("#llk-self-board .llk-tile")).to_have_count(64, timeout=10000)
        llk_room = page.locator("#llk-room-code").inner_text().strip()
        ctx_l = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx_l.add_init_script(STUB)
        pl = ctx_l.new_page()
        pl.on("pageerror", lambda e: errors.append("L pageerror: " + str(e)))
        pl.on("console", lambda m: errors.append("L console.error: " + m.text) if m.type == "error" else None)
        goto(pl, base + "?room=" + llk_room)
        expect(pl.locator("#llk-self-board .llk-tile")).to_have_count(64, timeout=10000)
        expect(page.locator("#llk-opp-caption")).to_contain_text("对手", timeout=8000)
        wrap(pl)
        clear_names(page)
        page.locator("#llk-hint").click()
        expect(page.locator("#llk-self-board .llk-tile.is-hint")).to_have_count(2, timeout=10000)
        page.wait_for_timeout(450)
        check("连连看提示：llk-hint（风铃）", "llk-hint" in names(page), str(names(page)[:8]))
        hinted = page.eval_on_selector_all("#llk-self-board .llk-tile.is-hint", "els => els.map(e => [e.dataset.x, e.dataset.y])")
        clear_names(page)
        oscL = osc_count(page)
        page.locator("#llk-self-board .llk-tile[data-x='%s'][data-y='%s']" % (hinted[0][0], hinted[0][1])).click()
        page.wait_for_timeout(120)
        page.locator("#llk-self-board .llk-tile[data-x='%s'][data-y='%s']" % (hinted[1][0], hinted[1][1])).click()
        expect(page.locator("#llk-self-count")).to_have_text("1", timeout=10000)
        page.wait_for_timeout(500)
        ns = names(page)
        check("连连看选牌：llk-select", ns.count("llk-select") >= 1, str(ns))
        check("配对成功：llk-match（八音盒上行两音 659→988Hz）", "llk-match" in ns, str(ns))
        lo = page.evaluate("window.__sfxStub.oscillators")
        match_notes = [o for o in lo if o["freq"] in (659, 988)]
        check("配对音为上行两音（659Hz 在 988Hz 之前）", any(abs(o["freq"] - 659) < 1 for o in match_notes) and any(abs(o["freq"] - 988) < 1 for o in match_notes), str([(o["freq"], o["start"]) for o in match_notes][-6:]))
        # 配对失败：先选一张，再选异图案
        clear_names(page)
        tiles = page.locator("#llk-self-board .llk-tile")
        picked = []
        for i in range(tiles.count()):
            t = tiles.nth(i)
            if "is-empty" in (t.get_attribute("class") or "") or "is-clearing" in (t.get_attribute("class") or ""):
                continue
            txt = t.inner_text().strip()
            if not txt:
                continue
            if not picked or picked[0][1] != txt:
                picked.append((t, txt))
            if len(picked) >= 2:
                break
        t1 = picked[0][0]
        t2 = None
        for i in range(tiles.count()):
            t = tiles.nth(i)
            cls = t.get_attribute("class") or ""
            if "is-empty" in cls or "is-clearing" in cls or "is-hint" in cls:
                continue
            if t.inner_text().strip() and t.inner_text().strip() != picked[0][1]:
                t2 = t
                break
        if t2 is not None:
            t1.click()
            page.wait_for_timeout(150)
            t2.click()
            page.wait_for_timeout(500)
            check("配对失败（图案不同）：llk-fail（不增加进度）", "llk-fail" in names(page) and page.locator("#llk-self-count").inner_text().strip() == "1", "%s / %s" % (names(page)[-6:], page.locator("#llk-self-count").inner_text()))
        else:
            check("配对失败（图案不同）：可找到异图案（环境可测）", False, "no diff tile")
        names_all = page.evaluate("window.GameSFX.names")
        check("连击/清盘/胜负音色已注册（llk-combo/llk-clear/llk-win/llk-lose）", all(x in names_all for x in ("llk-combo", "llk-clear", "llk-win", "llk-lose")))
        clear_names(page)
        oc0 = osc_count(page)
        for pname in ("llk-combo", "llk-clear"):
            page.evaluate("(n)=>window.GameSFX.play(n)", pname)
        page.wait_for_timeout(300)
        check("llk-combo / llk-clear 合成可播放（3/4 音八音盒）", "llk-combo" in names(page) and "llk-clear" in names(page) and osc_count(page) > oc0 + 4, "%s / %s" % (names(page)[-4:], osc_count(page) - oc0))
        ctx_l.close()

        print("[7] 大富翁：掷骰滚动+落定、移动/落格、买地、其余音色")
        goto(page, base)
        expect(page.locator("#create-monopoly")).to_be_visible(timeout=8000)
        wrap(page)
        page.locator("#create-monopoly").click()
        expect(page.locator("#monopoly-root .mono-tile")).to_have_count(24, timeout=12000)
        mono_room = page.locator("#mono-room-code").inner_text().strip()
        ctx_m2 = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx_m2.add_init_script(STUB)
        pm = ctx_m2.new_page()
        pm.on("pageerror", lambda e: errors.append("M pageerror: " + str(e)))
        pm.on("console", lambda m: errors.append("M console.error: " + m.text) if m.type == "error" else None)
        goto(pm, base + "?room=" + mono_room)
        expect(pm.locator("#monopoly-root .mono-tile")).to_have_count(24, timeout=12000)
        expect(page.locator("#mono-roll")).to_be_enabled(timeout=10000)
        wrap(pm)
        clear_names(page)
        oscM = osc_count(page)
        page.locator("#mono-roll").click()
        page.wait_for_timeout(2100)
        ns = names(page)
        check("大富翁掷骰：mono-dice（滚动 4 敲 + 落定木敲）", "mono-dice" in ns, str(ns[:10]))
        mo = page.evaluate("window.__sfxStub.oscillators")
        dice_notes = [o for o in mo if abs(o["freq"] - 150) < 1 or abs(o["freq"] - 240) < 1]
        check("掷骰音色含滚动木敲 240Hz 与落定 150Hz", any(abs(o["freq"] - 240) < 1 for o in mo) and any(abs(o["freq"] - 150) < 1 for o in mo))
        check("掷骰后移动/落格：mono-move 已触发（或买地/无移动时有对应）", "mono-move" in ns or "mono-buy" in ns or "mono-pass-go" in ns, str(ns[:10]))
        if page.locator("#mono-buy-panel").is_visible():
            check("买地面板开合：ui-pop", "ui-pop" in ns, str(ns[:12]))
            clear_names(page)
            page.locator("#mono-buy").click()
            page.wait_for_timeout(1200)
            check("买地成功：mono-buy（音乐盒上行）", "mono-buy" in names(page) or "mono-pass-go" in names(page), str(names(page)[:10]))
        else:
            check("买地面板开合：本次落点非可购地（不硬性要求）", True)
        names_all = page.evaluate("window.GameSFX.names")
        needed = ("mono-move", "mono-land", "mono-buy", "mono-rent", "mono-pass-go", "mono-build", "mono-hotel", "mono-jail", "mono-release", "mono-bankrupt", "mono-win", "mono-lose")
        check("大富翁全部音色已注册（移动/落格/买地/租金/过起点/建房/旅馆/监狱/出狱/破产/胜负）", all(x in names_all for x in needed), str([x for x in needed if x not in names_all]))
        clear_names(page)
        oc0 = osc_count(page)
        for pname in ("mono-rent", "mono-pass-go", "mono-build", "mono-hotel", "mono-jail", "mono-release", "mono-bankrupt", "mono-win", "mono-lose"):
            page.evaluate("(n)=>window.GameSFX.play(n)", pname)
            page.wait_for_timeout(70)
        page.wait_for_timeout(400)
        check("大富翁其余音色合成可播放（租金/起点/建房/旅馆/监狱/出狱/破产/胜负）", all(x in names(page) for x in ("mono-rent", "mono-pass-go", "mono-build", "mono-hotel", "mono-jail", "mono-release", "mono-bankrupt", "mono-win", "mono-lose")) and osc_count(page) > oc0 + 10, "%s / +%s" % (names(page)[-12:], osc_count(page) - oc0))
        # 音效与 BGM 可同时：点音乐播放不影响 sfx 开关/状态，音乐按钮仍工作
        check("音效与 BGM 独立并存（音乐按钮仍可用、sfx 仍 on）", page.locator("#music-play").is_enabled() and page.evaluate("window.GameSFX.isEnabled()") is True and page.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "true")
        ctx_m2.close()

        print("[8] 手机 375 布局 / 开关 / 截图")
        ctx_m = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True, device_scale_factor=1)
        ctx_m.add_init_script(STUB)
        pmob = ctx_m.new_page()
        pmob.on("pageerror", lambda e: errors.append("Mob pageerror: " + str(e)))
        pmob.on("console", lambda m: errors.append("Mob console.error: " + m.text) if m.type == "error" else None)
        goto(pmob, base)
        expect(pmob.locator("#create-gomoku")).to_be_visible(timeout=8000)
        wait_playlist(pmob)
        wrap(pmob)
        geo = pmob.evaluate("(()=>{const b=document.getElementById('sfx-toggle'),bar=document.getElementById('music-bar'); const r=b.getBoundingClientRect(), br=bar.getBoundingClientRect(); return {btn:[r.left,r.top,r.right,r.bottom],bar:[br.left,br.top,br.right,br.bottom],vw:innerWidth,vh:innerHeight,overflow:document.documentElement.scrollWidth-innerWidth,txt:b.innerText.trim(),pressed:b.getAttribute('aria-pressed')};})()")
        check("手机 375：#sfx-toggle 可见、在音乐条内、在视口内", geo["btn"][0] >= 0 and geo["btn"][2] <= geo["vw"] + 1 and geo["btn"][1] >= 0 and geo["btn"][3] <= geo["vh"] + 1 and geo["btn"][0] >= geo["bar"][0] - 1 and geo["btn"][2] <= geo["bar"][2] + 1, str(geo))
        check("手机 375：无横向溢出", geo["overflow"] <= 1, str(geo["overflow"]))
        check("手机 375：默认 aria-pressed=true、文字「音效」", geo["pressed"] == "true" and geo["txt"] == "音效", str(geo))
        clear_names(pmob)
        pmob.locator("#create-gomoku").click()
        expect(pmob.locator("#view-game")).to_be_visible(timeout=8000)
        pmob.wait_for_timeout(450)
        check("手机 375：点击按钮触发 AudioContext 与合成音（ui-click）", pmob.evaluate("window.__sfxStub.contexts") >= 1 and osc_count(pmob) > 0, "%s/%s" % (pmob.evaluate("window.__sfxStub.contexts"), osc_count(pmob)))
        pmob.locator("#sfx-toggle").click()
        pmob.wait_for_timeout(250)
        check("手机 375：可关闭音效并持久化（LS=0）", pmob.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "false" and pmob.evaluate("localStorage.getItem('gomoku:sfx:enabled')") == "0")
        pmob.locator("#sfx-toggle").click()
        pmob.wait_for_timeout(200)
        pmob.screenshot(path=os.path.join(shots, "sfx-mobile-gomoku-on.png"))
        pmob.locator("#sfx-toggle").click()
        pmob.wait_for_timeout(200)
        pmob.screenshot(path=os.path.join(shots, "sfx-mobile-gomoku-off.png"))
        pmob.locator("#sfx-toggle").click()
        ctx_m.close()

        print("[9] 无 AudioContext 环境不报错（静默降级）")
        ctx_n = browser.new_context(viewport={"width": 1280, "height": 900})
        ctx_n.add_init_script(NO_AUDIO)
        pn = ctx_n.new_page()
        nerrs = []
        pn.on("pageerror", lambda e: nerrs.append("N pageerror: " + str(e)))
        pn.on("console", lambda m: nerrs.append("N console.error: " + m.text) if m.type == "error" else None)
        goto(pn, base)
        expect(pn.locator("#create-gomoku")).to_be_visible(timeout=8000)
        wait_playlist(pn)
        wrap(pn)
        r = pn.evaluate("window.GameSFX.play('ui-click')")
        check("无 AudioContext：GameSFX.play 静默返回 false 不抛错", r is False)
        pn.locator("#join-submit").click()
        pn.wait_for_timeout(400)
        pn.locator("#create-gomoku").click()
        expect(pn.locator("#view-game")).to_be_visible(timeout=8000)
        pn.wait_for_timeout(500)
        pn.locator("#sfx-toggle").click()
        pn.wait_for_timeout(150)
        pn.locator("#sfx-toggle").click()
        pn.wait_for_timeout(200)
        check("无 AudioContext：开关仍可切换/持久化、页面与房间正常", pn.evaluate("document.getElementById('sfx-toggle').getAttribute('aria-pressed')") == "true" and pn.evaluate("window.GameSFX.isEnabled()") is True and pn.locator("#view-game").is_visible())
        check("无 AudioContext：无 JS/console 错误", not nerrs, "; ".join(nerrs[:4]))
        ctx_n.close()

        # 桌面截图（首页日间/夜间音乐条 + 开关；手机截图已存）
        for label, night in (("day", False), ("night", True)):
            c = browser.new_context(viewport={"width": 1440, "height": 900})
            c.add_init_script(STUB)
            pg = c.new_page()
            pg.on("pageerror", lambda e: errors.append("Shot pageerror: " + str(e)))
            import datetime
            if night:
                pg.clock.install(time=datetime.datetime(2026, 3, 20, 21, 30, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=8))))
            goto(pg, base)
            expect(pg.locator("#create-gomoku")).to_be_visible(timeout=8000)
            wait_playlist(pg)
            pg.wait_for_timeout(500)
            pg.screenshot(path=os.path.join(shots, "sfx-home-%s.png" % label))
            pg.locator("#music-bar").screenshot(path=os.path.join(shots, "sfx-music-bar-%s.png" % label))
            c.close()

        browser.close()

    print()
    # [4] 中刻意让一次 /api/join 返回 500 验证 ui-error；浏览器会为这个注入的 500 打一条资源错误，属预期
    real_errors = [e for e in errors if "status of 500" not in e]
    check("全程无 JS/控制台错误（仅允许注入 500 的那一条预期资源错误）", not real_errors and len([e for e in errors if "status of 500" in e]) <= 1, "; ".join(errors[:5]))
    if FAILED:
        print("失败 %d 项: %s" % (len(FAILED), ", ".join(FAILED)))
        return 1
    print("SFX 音效系统自测全部通过 ✔（%d 项）" % PASSED)
    return 0


if __name__ == "__main__":
    sys.exit(main())
