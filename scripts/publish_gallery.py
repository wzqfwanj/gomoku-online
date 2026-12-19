#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
publish_gallery.py — 统一公网展示页生成 + 发布（taskId games-unified-gallery）

用法（在仓库根目录执行；本机 Python + Pillow + scp/ssh）：
  python scripts/publish_gallery.py                # 扫描 → 生成 web/gallery → 上传 dev /opt/gomoku/web/gallery/
  python scripts/publish_gallery.py --skip-upload  # 只生成本地，不上传（预览/调试）
  python scripts/publish_gallery.py --no-optimize  # 跳过图片优化（调试用；正式发布不要用）

数据源（只读；不修改这些文件）：
  timeline : docs/art-direction-v2/hero/v03-ai/e1-timeline/{contact-sheet.jpg,picks/*}
  e1 live  : docs/screenshots/e1-live/home-{day,night}-{desktop-1440,mobile-375}.png
  inner    : docs/art-direction-v2/inner-pages/{gomoku,llk,monopoly}/...
             - compare*/contact-sheet*（顶层，总览图）
             - b-paper/** 或顶层 b-*.{png,jpg,jpeg,webp}   → B 纸艺版
             - e1-watercolor/** 或顶层 e1-*.{png,jpg,jpeg,webp} → E1 水彩版
             （忽略 _gen/, mock/, previews/, src/, online-now-shots/）
  g0       : docs/design/blender-samples/sheets/{a_clay_sheet,b_paper_sheet,c_watercolor_sheet}.png

产物：web/gallery/{index.html, manifest.json, assets/**}；上传到 dev /opt/gomoku/web/gallery/。
每次新增内容（时间线 picks/contact-sheet、inner-pages 的 llk/monopoly 图、E1 live 新截图等）只需重跑本脚本；
同一 URL https://wkeeli.cn/gomoku/gallery/ 自动更新（资源带内容 hash，缓存自动失效；页面顶部 updated 时间更新）。
"""
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from PIL import Image
except Exception as e:  # pragma: no cover
    print("需要 Pillow：", e); sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
CST = timezone(timedelta(hours=8))
OUT = ROOT / "web" / "gallery"
ASSETS = OUT / "assets"
URL = "https://wkeeli.cn/gomoku/gallery/"
SHOWCASE = "https://wkeeli.cn/gomoku/blender-preview/showcase/?v=6"
MAIN = "https://wkeeli.cn/gomoku/"
DEV = "dev"

GAMES = [("gomoku", "五子棋"), ("llk", "连连看"), ("monopoly", "大富翁")]
GAME_ORDER = {"gomoku": 0, "llk": 1, "monopoly": 2}
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}
SKIP_PARTS = {"_gen", "mock", "previews", "src", "online-now-shots", "online-now"}

TIMELINE_PICKS = [
    ("desktop-01-dawn.webp", "desktop", "① 清晨", "06–09", "早，来一盘？", "阿栗精神奕奕摆好棋子；小团端来冒热气的茶；晨雾、露珠、暖金晨光。"),
    ("desktop-02-morning.webp", "desktop", "② 上午", "09–12", "上午有空吗？来下一盘。", "阳光明亮，两人专注对弈；棋盘落子多。"),
    ("desktop-03-noon.webp", "desktop", "③ 午后", "12–15", "午后有空吗？来下一盘慢慢的小游戏。", "暖光最足、茶点齐全；两人笑得最开心。"),
    ("desktop-04-dusk.webp", "desktop", "④ 黄昏", "15–18", "黄昏了，再来一局？", "橙暖斜阳、提灯初亮；开始打哈欠/揉眼但仍笑着。"),
    ("desktop-05-night.webp", "desktop", "⑤ 夜晚", "18–22", "夜深了，再下一盘？", "满月/提灯/星点；眼皮打架、手还伸向棋子。"),
    ("desktop-06-late.webp", "desktop", "⑥ 深夜", "22–06", "睡着了……明天再玩。", "两人趴桌快睡着：小团枕胳膊、阿栗仍攥白子；茶凉了、围巾当被子。"),
    ("mobile-mob-dawn.webp", "mobile", "手机 · 清晨", "06–09", "早，来一盘？", "手机 4:5 · 阿栗摆棋、小团端热茶、露珠晨雾（小团折耳保留）。"),
    ("mobile-mob-late.webp", "mobile", "手机 · 深夜", "22–06", "睡着了……明天再玩。", "手机 4:5 · 小团枕胳膊盖围巾、阿栗闭眼攥白子；满月、提灯、萤火。"),
]

E1_LIVE = [
    ("home-day-desktop-1440.png", "桌面 · 日间", "1440×900 · 已上线实拍（E1 晨露绘本 · 桌面日 9×9）"),
    ("home-night-desktop-1440.png", "桌面 · 夜间", "1440×900 · 已上线实拍（月光/提灯/萤火 · 桌面夜 9×9）"),
    ("home-day-mobile-375.png", "手机 · 日间", "375×844 实拍（@2x 750×1688 · 4:5 暖金晨光）"),
    ("home-night-mobile-375.png", "手机 · 夜间", "375×844 实拍（@2x 750×1688 · 手机独立 AI 夜版）"),
]

G0 = [
    ("a_clay_sheet.png", "A · 黏土毛毡", "G0 三风格试验 · 未选"),
    ("b_paper_sheet.png", "B · 低多边形纸艺", "G0 三风格试验 · 未选（B 纸艺内页由此延续）"),
    ("c_watercolor_sheet.png", "C · 水彩手绘 3D", "G0 三风格试验 · 选中 → 第 2 代 C 3D"),
]


def eprint(*a):
    print(*a, flush=True)


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT)).replace("\\", "/")
    except Exception:
        return str(p)


def safe_text(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def optimize(src: Path, name: str, max_w: int = 1280, q: int = 86) -> dict:
    """Copy/convert any image to WebP under assets/, content-hash filename -> auto cache-busting."""
    raw = src.read_bytes()
    h = hashlib.sha1(raw).hexdigest()[:8]
    dst_name = f"{name}-{h}.webp"
    dst = ASSETS / dst_name
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(io.BytesIO(raw))
    w, h0 = im.size
    if w > max_w:
        nh = round(h0 * max_w / w)
        im = im.resize((max_w, nh), Image.LANCZOS)
        w, h0 = max_w, nh
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
    else:
        im = im.convert("RGB")
    if not args.no_optimize:
        im.save(dst, "WEBP", quality=q, method=6)
    else:
        im.save(dst, "WEBP", quality=92, method=4)
    return {"src": f"assets/{dst_name}", "w": w, "h": h0, "bytes": dst.stat().st_size, "source": rel(src)}


def find_images(base: Path):
    if not base.exists():
        return []
    out = []
    for p in sorted(base.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in IMG_EXT:
            continue
        parts = set(p.relative_to(base).parts)
        if parts & SKIP_PARTS:
            continue
        out.append(p)
    return out


def theme_of(stem: str) -> str:
    s = stem.lower()
    if "night" in s or "late" in s or "dusk" in s:
        return "夜间"
    if "day" in s or "dawn" in s or "morning" in s or "noon" in s:
        return "日间"
    return ""


def scan_inner():
    base = ROOT / "docs" / "art-direction-v2" / "inner-pages"
    games = {}
    for gid, gname in GAMES:
        gd = base / gid
        entry = {"id": gid, "name": gname, "compares": [], "b": [], "e1": [], "other": []}
        if gd.exists():
            imgs = find_images(gd)
            for p in imgs:
                rp = p.relative_to(gd)
                top = len(rp.parts) == 1
                stem = p.stem.lower()
                is_b = ("b-paper" in [x.lower() for x in rp.parts]) or (top and (stem.startswith("b-") or stem.startswith("b_") or "paper" in stem))
                is_e1 = ("e1-watercolor" in [x.lower() for x in rp.parts]) or (top and (stem.startswith("e1-") or stem.startswith("e1_") or "watercolor" in stem))
                if "compare" in stem:
                    label = "并排对比"
                    if "contact" in stem:
                        label = "contact sheet"
                    entry["compares"].append((p, label))
                elif "contact" in stem:
                    entry["compares"].append((p, "contact sheet"))
                elif is_b:
                    entry["b"].append(p)
                elif is_e1:
                    entry["e1"].append(p)
                else:
                    entry["other"].append(p)
        # sort: day before night
        for key in ("b", "e1", "other"):
            entry[key] = sorted(entry[key], key=lambda p: (0 if theme_of(p.stem) == "日间" else 1, p.name))
        entry["ready"] = bool(entry["compares"] or entry["b"] or entry["e1"] or entry["other"])
        games[gid] = entry
    return games


def build(args):
    now = datetime.now(CST)
    updated = now.strftime("%Y-%m-%d %H:%M")
    build_id = now.strftime("%Y%m%d-%H%M%S")
    if OUT.exists():
        shutil.rmtree(OUT)
    ASSETS.mkdir(parents=True, exist_ok=True)

    manifest = {"gallery": "游戏美术 · 展示", "url": URL, "updated_at": now.isoformat(timespec="seconds"),
                "updated_at_cst": updated, "build": build_id, "counts": {}, "sections": {}}

    # ---------------- timeline ----------------
    tl_dir = ROOT / "docs" / "art-direction-v2" / "hero" / "v03-ai" / "e1-timeline"
    tl = {"contact": None, "picks": [], "desktop": [], "mobile": []}
    cs = tl_dir / "contact-sheet.jpg"
    if cs.exists():
        tl["contact"] = optimize(cs, "timeline/contact-sheet", max_w=1280, q=88)
    for fn, kind, label, tm, quote, desc in TIMELINE_PICKS:
        p = tl_dir / "picks" / fn
        if not p.exists():
            eprint("  [warn] missing timeline pick:", rel(p)); continue
        a = optimize(p, "timeline/" + p.stem, max_w=(760 if kind == "mobile" else 1280), q=86)
        item = {"kind": kind, "label": label, "time": tm, "quote": quote, "desc": desc, **a}
        tl["picks"].append(item); tl["desktop" if kind == "desktop" else "mobile"].append(item)
    manifest["sections"]["timeline"] = tl
    manifest["counts"]["timeline"] = {"contact": 1 if tl["contact"] else 0, "picks": len(tl["picks"]),
                                      "desktop": len(tl["desktop"]), "mobile": len(tl["mobile"])}

    # ---------------- inner pages ----------------
    games = scan_inner()
    inner = {"games": {}}
    for gid, gname in GAMES:
        g = games[gid]
        gd = ROOT / "docs" / "art-direction-v2" / "inner-pages" / gid
        item = {"id": gid, "name": gname, "ready": g["ready"], "compares": [], "b": [], "e1": [], "other": []}
        for p, label in g["compares"]:
            a = optimize(p, f"inner/{gid}/compare-{p.stem}", max_w=1280, q=86)
            item["compares"].append({"label": label, **a})
        for key, ver in (("b", "B 纸艺版"), ("e1", "E1 水彩版"), ("other", "其他")):
            for p in g[key]:
                th = theme_of(p.stem)
                title = f"{gname}页 · {ver}" + (f" · {th}" if th else "")
                a = optimize(p, f"inner/{gid}/{key}-{p.stem}", max_w=1280, q=86)
                item[key].append({"title": title, "theme": th, **a})
        inner["games"][gid] = item
        manifest["counts"][f"inner_{gid}"] = {"compares": len(item["compares"]), "b": len(item["b"]), "e1": len(item["e1"]), "other": len(item["other"])}
    manifest["sections"]["inner"] = inner

    # ---------------- E1 live ----------------
    live = []
    for fn, label, desc in E1_LIVE:
        p = ROOT / "docs" / "screenshots" / "e1-live" / fn
        if not p.exists():
            eprint("  [warn] missing e1 live shot:", rel(p)); continue
        a = optimize(p, "live/" + p.stem, max_w=(760 if "mobile" in fn else 1280), q=86)
        live.append({"label": label, "desc": desc, **a})
    manifest["sections"]["e1_live"] = live
    manifest["counts"]["e1_live"] = len(live)

    # ---------------- G0 ----------------
    g0 = []
    for fn, label, desc in G0:
        p = ROOT / "docs" / "design" / "blender-samples" / "sheets" / fn
        if not p.exists():
            eprint("  [warn] missing g0:", rel(p)); continue
        a = optimize(p, "g0/" + p.stem, max_w=900, q=86)
        g0.append({"label": label, "desc": desc, **a})
    manifest["sections"]["g0"] = g0
    manifest["counts"]["g0"] = len(g0)
    total = (manifest["counts"]["timeline"]["contact"] + manifest["counts"]["timeline"]["picks"] + manifest["counts"]["e1_live"] + manifest["counts"]["g0"]
             + sum(v["compares"] + v["b"] + v["e1"] + v["other"] for k, v in manifest["counts"].items() if k.startswith("inner_")))
    manifest["counts"]["total_images"] = total

    # ---------------- HTML ----------------
    def img_tag(a, alt, cls="", eager=False):
        return (f'<img src="{safe_text(a["src"])}" width="{a["w"]}" height="{a["h"]}" alt="{safe_text(alt)}" '
                f'loading="{"eager" if eager else "lazy"}" decoding="async" class="{cls}">')

    parts = []
    parts.append(f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<base href="/gomoku/gallery/">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>游戏美术 · 展示｜联机小游戏</title>
<meta name="description" content="联机小游戏美术展示：E1 时间线候选（待选 A/B/C）、内页双版本（B 纸艺 / E1 水彩）、E1 新首页已上线实拍、全部美术版本。">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/gomoku/assets/fonts/lxgw/lxgwwenkai-regular.css">
<link rel="stylesheet" href="/gomoku/assets/fonts/lxgw/lxgwwenkai-bold.css">
<style>
@font-face{{font-family:'Noto Serif SC';src:url('/gomoku/assets/e1/NotoSerifSC-Bold-subset.woff2') format('woff2');font-weight:700 900;font-display:swap}}
@font-face{{font-family:'Noto Serif SC';src:url('/gomoku/assets/e1/NotoSerifSC-SemiBold-subset.woff2') format('woff2');font-weight:500 600;font-display:swap}}
:root{{--paper:#F7F0E2;--paper2:#F2E8D5;--cream:#FFF9EE;--ink:#2E2A26;--muted:#6F5B4A;--soft:#91806B;--line:#DCC9A8;--line2:#C7AD82;--accent:#C9523C;--accent2:#9F3A2B;--forest:#4F6B4A;--forest2:#3B5438;--honey:#D9A24B;--honey2:#B88330;--rose:#B93B52;--tag:#E8D9BD}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--paper);color:var(--ink);font-family:'LXGW WenKai','Microsoft YaHei','PingFang SC',sans-serif;font-size:16px;line-height:1.75;-webkit-font-smoothing:antialiased}}
body::before{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background:
  radial-gradient(1100px 500px at 8% -5%,rgba(226,169,59,.14),transparent 60%),
  radial-gradient(900px 520px at 96% 4%,rgba(79,107,74,.12),transparent 62%)}}
body::after{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background:url('/gomoku/assets/e1/paper-grain.webp');background-size:380px;opacity:.20;mix-blend-mode:multiply}}
.wrap{{max-width:1180px;margin:0 auto;padding:0 28px;position:relative;z-index:1}}
.serif{{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-weight:700}}
a{{color:var(--accent);text-decoration:none}}
a:hover{{text-decoration:underline;text-underline-offset:3px}}

/* top */
.topbar{{position:sticky;top:0;z-index:50;background:rgba(250,244,232,.93);backdrop-filter:blur(10px);border-bottom:1px solid rgba(199,173,130,.55)}}
.topbar-in{{max-width:1180px;margin:0 auto;padding:11px 28px;display:flex;align-items:center;gap:16px}}
.brand{{display:flex;align-items:center;gap:9px;font-family:'Noto Serif SC','Songti SC',serif;font-weight:700;font-size:19px;color:var(--ink);white-space:nowrap}}
.brand .mark{{width:30px;height:30px;border-radius:50%;background:var(--accent);display:grid;place-items:center;flex:0 0 30px}}
.nav{{display:flex;align-items:center;gap:16px;margin-left:auto;font-size:13.5px;color:var(--muted);white-space:nowrap;overflow-x:auto;scrollbar-width:none}}
.nav::-webkit-scrollbar{{display:none}}
.nav a{{color:var(--muted);text-decoration:none}}
.nav a:hover{{color:var(--accent)}}
.updated{{display:inline-flex;align-items:center;gap:6px;background:var(--cream);border:1px solid var(--line);border-radius:999px;padding:4px 11px;font-size:12px;color:var(--muted);white-space:nowrap;flex:0 0 auto}}
.updated i{{width:6px;height:6px;border-radius:50%;background:#6C9A62;display:inline-block}}

/* hero */
.hero{{padding:44px 0 26px}}
.kicker{{font-family:'Noto Serif SC','Songti SC',serif;font-size:12px;letter-spacing:3px;color:var(--accent);margin:0 0 10px;font-weight:600}}
h1{{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-weight:700;font-size:52px;line-height:1.18;letter-spacing:1px;margin:0 0 12px}}
.hero .lead{{font-size:16.5px;color:var(--muted);max-width:820px;margin:0 0 16px}}
.hero .lead b{{color:var(--ink)}}
.pills{{display:flex;flex-wrap:wrap;gap:8px}}
.pill{{display:inline-flex;align-items:center;gap:6px;background:var(--cream);border:1px solid var(--line);border-radius:999px;padding:5px 13px;font-size:12.5px;color:var(--muted);white-space:nowrap}}
.pill b{{color:var(--ink)}}
.pill.live{{border-color:#A9C79B;background:#F2F7E9;color:#3F5D37}}
.pill.wait{{border-color:#E4C48C;background:#FBF2DD;color:#7A5A20}}
.pill.dev{{border-color:#D8C0B6;background:#FBF1EC;color:#8A4D3C}}

/* sections */
.sec{{padding:34px 0 8px;scroll-margin-top:70px}}
.sec-head{{display:flex;align-items:flex-end;gap:14px;flex-wrap:wrap;border-bottom:1px dashed var(--line2);padding-bottom:12px;margin-bottom:18px}}
.sec-num{{font-family:'Noto Serif SC',serif;font-size:11.5px;letter-spacing:2.5px;color:var(--accent);font-weight:600;display:block;margin-bottom:4px}}
.sec-head h2{{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-weight:700;font-size:31px;line-height:1.28;margin:0;letter-spacing:.4px}}
.sec-head .side{{margin-left:auto;font-size:12.5px;color:var(--soft);text-align:right;line-height:1.6;max-width:420px}}
.badge{{display:inline-flex;align-items:center;gap:5px;border-radius:999px;padding:3px 10px;font-size:12px;font-weight:700;font-family:'LXGW WenKai','Microsoft YaHei';white-space:nowrap;vertical-align:3px;margin-left:6px;letter-spacing:.2px}}
.badge.wait{{background:#FBF2DD;color:#7A5A20;border:1px solid #E4C48C}}
.badge.live{{background:#EEF6E4;color:#3F5D37;border:1px solid #A9C79B}}
.badge.dev{{background:#FBF1EC;color:#8A4D3C;border:1px solid #D8C0B6}}
.badge.rose{{background:#FBECEE;color:#9A2F43;border:1px solid #E7BFC6}}
.leadline{{font-size:14.5px;color:var(--muted);margin:0 0 14px}}
.notice{{background:linear-gradient(180deg,#FFF9EC,#FBF2DF);border:1px solid var(--line2);border-left:4px solid var(--honey);border-radius:12px;padding:11px 15px;font-size:13.5px;color:#5E4A32;margin:0 0 16px;line-height:1.7}}
.notice b{{color:var(--ink)}}
.notice.rose{{border-left-color:var(--accent);background:#FDF4EE}}

/* cards & figures */
figure{{margin:0}}
.card{{background:var(--cream);border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:0 10px 26px -22px rgba(70,48,24,.55);display:flex;flex-direction:column}}
.card .img{{display:block;background:#EDE2CC;overflow:hidden;position:relative}}
.card .img img{{display:block;width:100%;height:auto;transition:transform .25s ease,opacity .2s}}
.card .img:hover img{{transform:scale(1.012)}}
.card figcaption{{padding:9px 12px 11px;font-size:12.5px;line-height:1.65;color:var(--muted)}}
.card figcaption b{{font-family:'Noto Serif SC','Songti SC',serif;font-weight:700;color:var(--ink);font-size:14.5px;display:block;line-height:1.45}}
.card figcaption .quote{{color:var(--accent);font-family:'Noto Serif SC','Songti SC',serif;font-weight:600;font-size:13.5px;display:block;margin:2px 0 3px}}
.card figcaption .tm{{color:var(--soft);font-size:11.5px;letter-spacing:.4px}}
.card figcaption .zoom{{font-size:11px;color:var(--soft);margin-top:4px;display:inline-block}}

.contact{{margin:0 0 18px}}
.contact .img{{max-width:100%}}
.contact figcaption{{padding:10px 14px 12px;font-size:13px;color:var(--muted)}}
.contact figcaption b{{font-family:'Noto Serif SC',serif;font-size:16px;color:var(--ink)}}

.tl-desktop{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.tl-mobile{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;max-width:660px;margin:14px auto 0}}
.tl-mobile .card .img{{background:#F4EAD7}}
.tl-mobile .card .img img{{max-height:520px;width:auto;max-width:100%;margin:0 auto}}
.tl-sub{{font-family:'Noto Serif SC',serif;font-weight:700;font-size:16px;margin:16px 0 8px;color:var(--ink);display:flex;align-items:center;gap:8px}}
.tl-sub span{{font-weight:400;font-size:11.5px;color:var(--soft);font-family:'LXGW WenKai'}}

/* options */
.options{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:20px 0 6px}}
.opt{{background:var(--cream);border:1px solid var(--line);border-radius:14px;padding:14px 16px 13px;position:relative}}
.opt.reco{{border:1.6px solid #C79A55;box-shadow:0 0 0 3px rgba(217,162,75,.16)}}
.opt .letter{{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:50%;background:var(--paper2);border:1px solid var(--line2);font-family:'Noto Serif SC',serif;font-weight:700;font-size:17px;color:var(--ink);margin-right:8px;vertical-align:-7px}}
.opt.reco .letter{{background:var(--honey);border-color:var(--honey2);color:#3A2A20}}
.opt h3{{font-family:'Noto Serif SC',serif;font-size:18px;margin:0 0 6px;display:inline;line-height:1.4}}
.opt .reco-tag{{display:inline-block;margin-left:7px;font-size:10.5px;background:#F4E4C7;color:#7A5A20;border:1px solid #DCBE8A;border-radius:999px;padding:1px 7px;vertical-align:2px;letter-spacing:.5px;font-weight:700}}
.opt p{{font-size:12.8px;color:var(--muted);line-height:1.7;margin:7px 0 0}}
.opt ul{{margin:6px 0 0;padding-left:16px;font-size:12.3px;color:var(--muted);line-height:1.7}}
.opt .eta{{display:inline-block;margin-top:8px;font-size:11.5px;color:var(--accent);border-top:1px dashed var(--line);padding-top:6px;width:100%}}
.opt-foot{{font-size:12px;color:var(--soft);margin:8px 0 0}}

/* inner */
.game-block{{margin:0 0 24px;border:1px solid var(--line);border-radius:16px;background:rgba(255,250,240,.55);padding:16px 16px 14px}}
.game-head{{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-bottom:10px}}
.game-head h3{{font-family:'Noto Serif SC',serif;font-weight:700;font-size:22px;margin:0;line-height:1.3}}
.game-head .sub{{font-size:12px;color:var(--soft)}}
.game-compares{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:12px}}
.game-compares.single{{grid-template-columns:1fr}}
.game-shots{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px}}
.placeholder{{border:1.6px dashed var(--line2);border-radius:14px;background:repeating-linear-gradient(135deg,rgba(255,249,236,.65) 0 12px,rgba(246,238,223,.65) 12px 24px);padding:20px 16px;text-align:center;color:var(--soft);font-size:13px;line-height:1.8}}
.placeholder b{{display:block;font-family:'Noto Serif SC',serif;color:var(--muted);font-size:17px;margin-bottom:2px}}
.placeholder code{{font-size:11.5px;background:rgba(255,250,240,.7);border:1px solid var(--line);border-radius:5px;padding:1px 5px;color:var(--muted)}}
.paths{{font-size:11.5px;color:var(--soft);margin:6px 0 0}}

/* live */
.live-grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.live-grid .card.live-row{{grid-column:span 1}}
.live-row{{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);align-items:stretch}}
.live-row .img{{height:100%;background:#EDE2CC}}
.live-row .img img{{height:100%;width:100%;object-fit:cover}}
.live-row .cap{{padding:12px 14px;display:flex;flex-direction:column;justify-content:center}}
.live-row .cap b{{font-family:'Noto Serif SC',serif;font-size:17px;color:var(--ink);display:block;margin-bottom:4px}}
.live-row .cap span{{font-size:12.5px;color:var(--muted);line-height:1.7}}
.live-row .cap .tag{{display:inline-block;align-self:flex-start;margin-bottom:6px;font-size:10.5px;letter-spacing:.5px;background:#EEF6E4;color:#3F5D37;border:1px solid #A9C79B;border-radius:999px;padding:1px 8px;font-weight:700}}
.cta-row{{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 2px}}
.btn{{display:inline-flex;align-items:center;gap:7px;border-radius:999px;padding:10px 19px;font-family:'Noto Serif SC','Songti SC',serif;font-weight:700;font-size:14.5px;letter-spacing:.3px;border:1.5px solid transparent;text-decoration:none;white-space:nowrap}}
.btn.primary{{background:var(--accent);color:#FFF9EC;border-color:var(--accent2);box-shadow:0 4px 0 -1px rgba(120,45,28,.35)}}
.btn.primary:hover{{text-decoration:none;filter:brightness(1.04)}}
.btn.second{{background:var(--cream);color:var(--ink);border-color:var(--line2)}}
.btn.second:hover{{text-decoration:none;border-color:var(--honey2)}}

/* g0 */
.g0-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}
.showcase-link{{background:var(--cream);border:1px solid var(--line);border-radius:14px;padding:14px 16px;display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:14px 0 0}}
.showcase-link .txt{{flex:1;min-width:240px;font-size:13px;color:var(--muted);line-height:1.7}}
.showcase-link .txt b{{font-family:'Noto Serif SC',serif;color:var(--ink);font-size:16px;display:block;margin-bottom:2px}}

/* footer */
.foot{{margin-top:38px;padding:24px 0 30px;border-top:1px dashed var(--line2);font-size:12px;color:var(--soft);line-height:1.8}}
.foot b{{color:var(--muted);font-family:'Noto Serif SC',serif}}
.foot .row{{display:flex;gap:18px;flex-wrap:wrap;justify-content:space-between}}
.foot a{{color:var(--muted);text-decoration:underline;text-underline-offset:2px}}

@media (max-width:980px){{
  h1{{font-size:40px}}
  .tl-desktop{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  .options{{grid-template-columns:1fr}}
  .game-shots{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  .game-compares{{grid-template-columns:1fr}}
  .live-grid{{grid-template-columns:1fr}}
  .g0-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}
}}
@media (max-width:640px){{
  .wrap,.topbar-in{{padding-left:16px;padding-right:16px}}
  .topbar-in{{gap:8px;flex-wrap:wrap;padding-top:9px;padding-bottom:9px}}
  .brand{{font-size:16.5px}}
  .nav{{order:3;flex:0 0 100%;margin-left:0;gap:4px 13px;font-size:12.5px;padding-bottom:1px;flex-wrap:wrap;overflow:visible;white-space:normal}}
  .updated{{margin-left:auto;font-size:10.5px;padding:3px 8px}}
  .hero{{padding:26px 0 14px}}
  h1{{font-size:31px;letter-spacing:.5px}}
  .hero .lead{{font-size:14.2px}}
  .sec{{padding:26px 0 4px}}
  .sec-head h2{{font-size:24px}}
  .sec-head .side{{margin-left:0;text-align:left;max-width:none}}
  .tl-desktop{{grid-template-columns:1fr;gap:11px}}
  .tl-mobile{{max-width:100%;gap:11px}}
  .tl-mobile .card .img img{{max-height:none}}
  .game-shots{{grid-template-columns:1fr 1fr;gap:9px}}
  .game-block{{padding:12px 11px 11px}}
  .g0-grid{{grid-template-columns:1fr}}
  .live-row{{grid-template-columns:1fr}}
  .live-row .img img{{max-height:none}}
  .card figcaption{{padding:8px 10px 10px;font-size:11.8px}}
  .card figcaption b{{font-size:13.5px}}
  .foot{{padding-bottom:24px}}
}}
</style>
</head>
<body>
<header class="topbar"><div class="topbar-in">
  <span class="brand"><span class="mark"><svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C7 5 4 9 4 14c0 4 3 7 8 8 5-1 8-4 8-8 0-5-3-9-8-12Z" fill="#FFF9EC"/><path d="M12 4v15" stroke="#E2A93B" stroke-width="1.5"/></svg></span>游戏美术 · 展示</span>
  <nav class="nav" aria-label="页面导航">
    <a href="#timeline">时间线候选</a><a href="#inner">内页双版本</a><a href="#e1-live">E1 首页已上线</a><a href="#versions">全部版本</a><a href="#online">线上游戏</a>
  </nav>
  <span class="updated"><i></i>最后更新 {updated}</span>
</div></header>

<main>
<div class="hero"><div class="wrap">
  <p class="kicker">GAME ART SHOWCASE · ONE LINK FOR EVERYTHING</p>
  <h1>游戏美术 · 展示</h1>
  <p class="lead">给 top 的<b>统一展示页</b>：E1 时间线候选、内页双版本样张、E1 新首页线上实拍与全部美术版本，都只在这一个链接。之后新内容落地，我重跑发布脚本，<b>还是这个 URL 自动更新</b>。</p>
  <div class="pills">
    <span class="pill wait"><b>时间线</b> 待你选 A/B/C</span>
    <span class="pill dev"><b>内页双版本</b> 进行中（五子棋样张已出）</span>
    <span class="pill live"><b>E1 新首页</b> ✅ 已上线</span>
    <span class="pill">最后更新 <b>{updated}</b>（北京时间）</span>
    <span class="pill">自动发布 v<b>{build_id}</b></span>
    <span class="pill"><b>{total}</b> 张图 · 本页懒加载</span>
  </div>
</div></div>

<!-- ================= TIMELINE ================= -->
<section class="sec" id="timeline"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">01 / E1 TIMELINE · CANDIDATES</span><h2>E1 时间线 · 待你选 A/B/C <span class="badge wait">待选 · 未接入</span></h2></div>
    <div class="side">小狐狸和小兔子从早玩到晚：清晨精神奕奕 → 上午专注 → 午后最开心 → 黄昏打哈欠 → 夜晚眼皮打架还伸手摸棋 → 深夜趴桌快睡着。8 张候选稿已出，等 top 看完再定。</div>
  </div>
  <div class="notice rose"><b>重要状态：</b>首页目前仍是 <b>日/夜 2 态</b>（已上线 E1），<b>时间线尚未接入</b>——下面 8 张是候选稿，不是线上效果。待 top 选 A / B / C 后我再动；选定前不接、不假定选择。</div>
''')

    # timeline contact + picks
    if tl["contact"]:
        a = tl["contact"]
        parts.append(f'''  <figure class="card contact"><a class="img" href="{safe_text(a["src"])}" target="_blank" rel="noopener">{img_tag(a, "E1 时间线 contact sheet：桌面 6 段 + 手机清晨/深夜 2 张", eager=True)}</a>
    <figcaption><b>E1 时间线 · 总览 contact sheet</b>　桌面 6 段（16:9，1664×928）+ 手机关键态 2 张（4:5，1280×1600）· qwen-image-2.1-pro edit 免费额度 · 8 张生成 · 点击看大图</figcaption></figure>
''')
    parts.append('  <div class="tl-desktop">\n')
    for it in tl["desktop"]:
        parts.append(f'''    <figure class="card"><a class="img" href="{safe_text(it["src"])}" target="_blank" rel="noopener">{img_tag(it, it["label"]+"："+it["quote"])}</a>
      <figcaption><span class="tm">{it["label"]} · {it["time"]}</span><b>{safe_text(it["label"].split(" ",1)[1] if " " in it["label"] else it["label"])}</b><span class="quote">「{safe_text(it["quote"])}」</span>{safe_text(it["desc"])}<br><a class="zoom" href="{safe_text(it["src"])}" target="_blank" rel="noopener">看大图 ↗</a></figcaption></figure>
''')
    parts.append('  </div>\n  <div class="tl-sub">手机关键态 <span>4:5 · 清晨 / 深夜 · 手机版其余 4 段待定（接入时补或沿用现网日/夜）</span></div>\n  <div class="tl-mobile">\n')
    for it in tl["mobile"]:
        parts.append(f'''    <figure class="card"><a class="img" href="{safe_text(it["src"])}" target="_blank" rel="noopener">{img_tag(it, it["label"]+"："+it["quote"])}</a>
      <figcaption><span class="tm">{it["label"]} · {it["time"]}</span><b>{safe_text(it["label"].split("·")[-1].strip())}</b><span class="quote">「{safe_text(it["quote"])}」</span>{safe_text(it["desc"])}<br><a class="zoom" href="{safe_text(it["src"])}" target="_blank" rel="noopener">看大图 ↗</a></figcaption></figure>
''')
    parts.append('''  </div>

  <div class="options">
    <div class="opt"><span class="letter">A</span><h3>原稿直接全量接入</h3><p>8 张按现状接入：桌面 6 段按本地时间自动切换 + 文案随段变；手机用清晨/深夜 2 态，其余手机段沿用现网日/夜。</p><ul><li>约 1–1.5 天接入 + 边界测试/回归</li><li>已知细节：桌面 6 段小团折耳变直立、阿栗爪偏深棕、各段留白 38–47% 不一（接入须调 UI）、棋盘约 10×10（非矢量 9×9）</li><li>适合：想尽快看到「从早玩到晚」效果，接受细节后续再修</li></ul><span class="eta">入线时间：约 1–1.5 天 · 费用：¥0</span></div>
    <div class="opt reco"><span class="letter">B</span><h3>先小修再全量接入</h3><span class="reco-tag">我的建议</span><p>先做定向小修（折耳、浅橘手/爪、各段留白/UI 对齐；可选补手机其余段/全端 9×9），再 6 段全量接入。</p><ul><li>约 2–3 天（修图 + 接入 + 全端回归）</li><li>优先用剩余免费额度；不够再报你批（不擅动付费 3.0）</li><li>适合：希望上线即接近成品、细节更统一</li></ul><span class="eta">入线时间：约 2–3 天 · 费用：优先免费额度，超出另报</span></div>
    <div class="opt"><span class="letter">C</span><h3>先保留日/夜两态</h3><p>时间线暂不接入，仅作为候选稿留档；首页继续现在已上线的 E1 日/夜 2 态。</p><ul><li>0 工时；无风险</li><li>后续想接可随时回到 A / B</li><li>适合：先不动首页，优先做内页双版本</li></ul><span class="eta">入线时间：暂不接 · 费用：¥0</span></div>
  </div>
  <p class="opt-foot">以上 A/B/C 为基于现有 8 张稿的可选落地方案；<b>未选定前不动时间线</b>。也可只选其中部分（如「先接桌面 6 段，手机保持日/夜」）。</p>
</div></section>
''')

    # ---------------- inner pages ----------------
    parts.append('''<!-- ================= INNER PAGES ================= -->
<section class="sec" id="inner"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">02 / INNER PAGES · DUAL VERSIONS</span><h2>内页双版本 · 进行中 <span class="badge dev">进行中</span></h2></div>
    <div class="side">top 决策：内页不做单选，<b>B 纸艺版 + E1 水彩版都做</b>；三页（五子棋 / 连连看 / 大富翁）均按双版本推进。先五子棋样张，其余两页制作中——新图放到 <code>inner-pages/</code> 后重跑脚本自动收录。</div>
  </div>
  <div class="notice"><b>自动收录规则：</b>把新图放到 <code>docs/art-direction-v2/inner-pages/&lt;gomoku|llk|monopoly&gt;/</code> 下：<code>b-paper/…</code>（B 纸艺）、<code>e1-watercolor/…</code>（E1 水彩）、<code>compare*.jpg</code>（总览）→ 重跑 <code>scripts/publish_gallery.py</code>，本页自动出现，无需改 HTML。当前已有：<b>五子棋双版本样张</b>；连连看/大富翁待补。</div>
''')
    for gid, gname in GAMES:
        g = inner["games"][gid]
        status = "样张已出 · 进行中" if g["ready"] else "样张制作中"
        badge = '<span class="badge dev">制作中</span>' if not g["ready"] else '<span class="badge wait">样张已出 · 待审</span>'
        parts.append(f'''  <div class="game-block">
    <div class="game-head"><h3>{gname}</h3>{badge}<span class="sub">B 纸艺版 × E1 水彩版 · 双版本</span></div>
''')
        if not g["ready"]:
            parts.append(f'''    <div class="placeholder"><b>{gname} · 双版本样张制作中</b>待补：B 纸艺版 + E1 水彩版整页样张（日/夜）+ compare 对比图。<br><span class="paths">约定路径：<code>inner-pages/{gid}/b-paper/…</code> · <code>inner-pages/{gid}/e1-watercolor/…</code> · <code>inner-pages/{gid}/compare.jpg</code></span></div>
''')
        else:
            comps = g["compares"]
            cls = "game-compares single" if len(comps) == 1 else "game-compares"
            parts.append(f'    <div class="{cls}">\n')
            for c in comps:
                parts.append(f'''      <figure class="card"><a class="img" href="{safe_text(c["src"])}" target="_blank" rel="noopener">{img_tag(c, gname+" · "+c["label"])}</a><figcaption><b>{gname}页 · {safe_text(c["label"])}</b>{safe_text(("B 纸艺版 vs E1 水彩版 · 并排对比（日/夜）" if "compare" in c["label"] else "素材 / 成本 / 备注"))}　<a class="zoom" href="{safe_text(c["src"])}" target="_blank" rel="noopener">看大图 ↗</a></figcaption></figure>
''')
            parts.append('    </div>\n')
            shots = []
            for it in g["b"]:
                shots.append((it, "B 纸艺版"))
            for it in g["e1"]:
                shots.append((it, "E1 水彩版"))
            for it in g["other"]:
                shots.append((it, "其他"))
            if shots:
                parts.append('    <div class="game-shots">\n')
                for it, ver in shots:
                    parts.append(f'''      <figure class="card"><a class="img" href="{safe_text(it["src"])}" target="_blank" rel="noopener">{img_tag(it, it["title"])}</a><figcaption><b>{safe_text(it["title"])}</b><a class="zoom" href="{safe_text(it["src"])}" target="_blank" rel="noopener">看大图 ↗</a></figcaption></figure>
''')
                parts.append('    </div>\n')
            parts.append('''    <p class="paths">样张为 1440×900 整页设计 mockup（非真实可玩页面）；B=Blender 本地 CPU 渲染 + CSS 纸艺 UI；E1=qwen-image-2.1-turbo 免费额度 2 背景 + 矢量 9×9 + 暖纸 UI。下一张新图放进对应目录后重跑脚本即可自动加到本页。</p>
''')
        parts.append('  </div>\n')
    parts.append('</div></section>\n')

    # ---------------- E1 live ----------------
    parts.append(f'''<!-- ================= E1 LIVE ================= -->
<section class="sec" id="e1-live"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">03 / E1 HOMEPAGE · LIVE</span><h2>E1 新首页 · 已上线 <span class="badge live">✅ 已上线</span></h2></div>
    <div class="side">2026-12-19 18:50–18:53 上线主站：桌面日/夜 9×9 + 手机 4:5 精修 + 独立 AI 夜版；旧 C 回退 <code>?legacy=1</code>；正常访问无预览牌；AI 生成说明在桌面页脚/README。</div>
  </div>
  <div class="live-grid">
''')
    for it in live:
        is_mobile = "手机" in it["label"]
        parts.append(f'''    <figure class="card live-row"><a class="img" href="{safe_text(it["src"])}" target="_blank" rel="noopener">{img_tag(it, "E1 新首页线上实拍 · "+it["label"])}</a>
      <figcaption class="cap"><span class="tag">✅ 线上实拍 · E1</span><b>{safe_text(it["label"])}</b><span>{safe_text(it["desc"])}</span><span style="margin-top:6px"><a class="zoom" href="{safe_text(it["src"])}" target="_blank" rel="noopener">看大图 ↗</a></span></figcaption></figure>
''')
    parts.append(f'''  </div>
  <div class="cta-row"><a class="btn primary" href="{MAIN}" target="_blank" rel="noopener">打开线上游戏（E1 新首页）→</a><a class="btn second" href="{MAIN}?legacy=1" target="_blank" rel="noopener">旧 C 回退（?legacy=1）</a></div>
  <p class="leadline" style="margin-top:8px">当前首页实际状态：<b>日/夜 2 态</b>（按本地时间自动切换）；E1 时间线候选尚未接入。三款游戏、入房、音乐/音效/语音、自动日/夜、旧 C 回退均保留。</p>
</div></section>

<!-- ================= VERSIONS / G0 ================= -->
<section class="sec" id="versions"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">04 / ALL ART VERSIONS</span><h2>全部美术版本（第 1–3 代） <span class="badge">沿革</span></h2></div>
    <div class="side">第 1 代 2D 水彩森系（已弃用）→ G0 三风格试验（选 C）→ 第 2 代 C 3D（已上线）→ 第 3 代 晨露绘本（E1 精修 / AI 候选 / 内部稿）。完整 52 图总览在旧总览页。</div>
  </div>
  <div class="g0-grid">
''')
    for it in g0:
        parts.append(f'''    <figure class="card"><a class="img" href="{safe_text(it["src"])}" target="_blank" rel="noopener">{img_tag(it, it["label"])}</a><figcaption><b>{safe_text(it["label"])}</b>{safe_text(it["desc"])}</figcaption></figure>
''')
    parts.append(f'''  </div>
  <div class="showcase-link">
    <div class="txt"><b>全部美术版本 · 52 图总览（第 1–3 代）</b>包含第 1 代 2D、G0 三风格、C 3D Batch1/2/3、内部 v0.1/v0.2/v0.2.1、AI 候选 A/B/C/D/E/F/B1/E1、E1 精修与歌单/音效。</div>
    <a class="btn primary" href="{SHOWCASE}" target="_blank" rel="noopener">打开全版本总览 →</a>
  </div>
</div></section>

<!-- ================= ONLINE ================= -->
<section class="sec" id="online"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">05 / PLAY ONLINE</span><h2>线上游戏</h2></div>
    <div class="side">三款完整可玩的联机游戏：五子棋（15×15）· 连连看（8×8 双人）· 大富翁（双人完整版）；房间/邀请/观战/重连/语音/自动日·夜/音乐/音效。</div>
  </div>
  <div class="showcase-link" style="margin-top:0">
    <div class="txt"><b>联机小游戏 · 线上主站（E1 新首页已上线）</b>当前首页 = 第 3 代 E1「晨露绘本」日/夜 2 态；内页仍为第 2 代 C 3D 全套；旧 C 回退 <code>?legacy=1</code>。</div>
    <a class="btn primary" href="{MAIN}" target="_blank" rel="noopener">进入线上游戏 →</a>
    <a class="btn second" href="{SHOWCASE}" target="_blank" rel="noopener">看全部版本</a>
  </div>
</div></section>
</main>

<footer class="foot"><div class="wrap">
  <div class="row">
    <div><b>游戏美术 · 展示</b> · 统一公网展示页 · 自动发布 <code>scripts/publish_gallery.py</code> · v{build_id} · 最后更新 {updated}（CST）<br>本页只读静态展示；不改主站/玩法/服务端。线上游戏以 <a href="{MAIN}" target="_blank" rel="noopener">/gomoku/</a> 为准。</div>
    <div style="text-align:right">时间线候选为 AI 生成并经我方后期/程序修饰（非真人手绘）；E1 内页背景为 AI 生成 + 矢量/CSS UI；B 纸艺为 Blender 程序化渲染；均不冒充手绘。<br>未放参考图/boards/内部评审/KEY。内容详见 <a href="manifest.json" target="_blank" rel="noopener">manifest.json</a>。</div>
  </div>
</div></footer>
</body>
</html>
''')

    (OUT / "index.html").write_text("".join(parts), encoding="utf-8")
    (OUT / "assets" / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#F7F0E2"/><path d="M16 4C10 8 7 12 7 18c0 5 4 8 9 10 5-2 9-5 9-10 0-6-3-10-9-14Z" fill="#C9523C"/><path d="M16 7v18" stroke="#E2A93B" stroke-width="2"/></svg>', encoding="utf-8")
    manifest["assets_total_bytes"] = sum(p.stat().st_size for p in ASSETS.rglob("*") if p.is_file())
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    eprint(f"[build] updated={updated} build={build_id} images={total} assets={len(list(ASSETS.rglob('*')))} size={manifest['assets_total_bytes']/1024/1024:.2f}MB")
    eprint("[counts]", json.dumps(manifest["counts"], ensure_ascii=False))
    return manifest


def deploy(build_id: str):
    eprint("[deploy] uploading to dev /opt/gomoku/web/gallery/ ...")
    # 1) clean remote staging dir & copy
    subprocess.run(["ssh", DEV, "rm -rf /tmp/gallery-publish && mkdir -p /tmp/gallery-publish"], check=True)
    subprocess.run(["scp", "-r", str(OUT), f"{DEV}:/tmp/gallery-publish/"], check=True)
    # 2) backup previous gallery (if any), swap, also keep release tarball for rollback
    # 注意：dev 的 gomoku server 只服务 STATIC_FILES + /blender-preview/* + /assets/*；
    # 因此把同一份 gallery 同时镜像到 web/blender-preview/gallery/（真实可服务目录），由 Caddy 将公网
    # /gomoku/gallery/* 映射到后端 /blender-preview/gallery/*。web/gallery/ 仍保留为规范产物 & 备份对象。
    remote = (
        "set -e; cd /opt/gomoku; TS=$(date +%Y%m%d-%H%M%S); "
        "if [ -d web/gallery ]; then tar czf backup-gallery-before-$TS.tar.gz -C web gallery; echo BACKUP=backup-gallery-before-$TS.tar.gz; fi; "
        "if [ -d web/blender-preview/gallery ]; then tar czf backup-gallery-mirror-before-$TS.tar.gz -C web/blender-preview gallery; fi; "
        "rm -rf web/gallery web/blender-preview/gallery && cp -a /tmp/gallery-publish/gallery web/gallery && cp -a /tmp/gallery-publish/gallery web/blender-preview/gallery; "
        "mkdir -p gallery-releases && tar czf gallery-releases/gallery-$TS.tar.gz -C web gallery; "
        "echo DEPLOYED; du -sh web/gallery web/blender-preview/gallery; "
        "echo mirror_sha=$(find web/blender-preview/gallery -type f | wc -l)files; ls web/gallery | tr ' ' ' '; echo"
    )
    r = subprocess.run(["ssh", DEV, remote], capture_output=True, text=True)
    eprint(r.stdout.strip()); 
    if r.returncode != 0:
        eprint(r.stderr.strip()); raise SystemExit("deploy failed")
    return r.stdout


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-upload", action="store_true", help="只生成本地 web/gallery/，不上传")
    ap.add_argument("--no-optimize", action="store_true", help="调试：图片不压缩")
    args = ap.parse_args()
    m = build(args)
    if not args.skip_upload:
        deploy(m["build"])
        eprint(f"[done] {URL}  (updated {m['updated_at_cst']}, {m['counts']['total_images']} images)")
    else:
        eprint(f"[done-local] {OUT} (updated {m['updated_at_cst']}, {m['counts']['total_images']} images)  [--skip-upload]")
