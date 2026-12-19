#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
publish_showcase.py — 统一公网展示页（版本化轮替）生成 + 发布（taskId games-showcase-unified）

用法（在仓库根目录执行；本机 Python + Pillow + scp/ssh）：
  python scripts/publish_showcase.py               # 扫描 → 生成 web/showcase（当前+archive）→ 上传 dev /opt/gomoku/web/showcase/ + 镜像
  python scripts/publish_showcase.py --skip-upload # 只生成本地，不上传（预览/调试）
  python scripts/publish_showcase.py --no-optimize # 跳过图片优化（调试用；正式发布不要用）

数据源（只读；不修改这些文件）：
  timeline : docs/art-direction-v2/hero/v03-ai/e1-timeline/{contact-sheet.jpg,picks/*}
  e1 live  : docs/screenshots/e1-live/home-{day,night}-{desktop-1440,mobile-375}.png
  inner    : docs/art-direction-v2/inner-pages/{gomoku,llk,monopoly}/...
             - compare*/contact-sheet*（顶层，总览图）
             - b-paper/** 或顶层 b-*.{png,jpg,jpeg,webp}   → B 纸艺版
             - e1-watercolor/** 或顶层 e1-*.{png,jpg,jpeg,webp} → E1 水彩版
             （忽略 _gen/, mock/, previews/, src/, online-now-shots/）
  g0       : docs/design/blender-samples/sheets/{a_clay_sheet,b_paper_sheet,c_watercolor_sheet}.png

产物：web/showcase/{index.html, manifest.json, assets/**, archive/<旧版本>/**, archive/index.html}；上传到 dev /opt/gomoku/web/showcase/（+镜像 /opt/gomoku/web/blender-preview/showcase-unified/，由 Caddy 精确映射）。
每次新增内容只需重跑本脚本：生成新 version（vYYYYMMDD-HHMM），上一版当前图/页面/清单先归档到 archive/<旧版本>/，新图覆盖 assets/ 当前稳定路径；manifest 记 version/updated_at/current[]/archive[]；同一 URL https://wkeeli.cn/gomoku/showcase/。
"""
import argparse
import hashlib
import re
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
OUT = ROOT / "web" / "showcase"
TMP = ROOT / "web" / ".showcase-build"
ASSETS = OUT / "assets"  # rebound to TMP/assets inside build()
URL = "https://wkeeli.cn/gomoku/showcase/"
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
    dst_name = f"{name}.webp"          # 当前稳定路径：每次发布覆盖；旧图已归入 archive/<旧版本>/assets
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


def _slug(x):
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", x.lower()).strip("-") or "img"


def _inner_name(gid, prefix, p, used):
    stem = _slug(p.stem)
    if prefix == "compare":
        nm = "compare" if "compare" in stem else ("contact-sheet" if "contact" in stem else stem)
    elif prefix == "b":
        nm = stem if stem.startswith(("b-", "b_")) else "b-" + stem
    elif prefix == "e1":
        nm = stem if stem.startswith(("e1-", "e1_")) else "e1-" + stem
    else:
        nm = stem
    base = f"inner/{gid}/{nm}"
    out = base; k = 2
    while out in used:
        out = f"{base}-{k}"; k += 1
    used.add(out)
    return out


THREE_SETS = [
    ("paper", "b-paper", "B 纸艺版", "PAPERCRAFT · 低多边形纸艺", "纸艺", "B 纸艺 = 卡纸切边/叠层投影；阿栗=既有 B 狐狸、小团=临时纸片兔（正式纸艺兔待渲染）；连连看 8 对纸艺风图块（PIL 纸片）；大富翁纸艺风 24 格棋盘（CSS mock）"),
    ("watercolor", "e1-watercolor", "E1 水彩版", "WATERCOLOR · 晨露绘本", "水彩", "E1 水彩：主页=线上实拍；五子棋/连连看/大富翁=以主页 raw 为参考 edit（同一对阿栗/小团；旧图留档 before）；连连看图块复用 C3D 水果 tiles；大富翁 7×7 环形 24 格；阿财仅店招不出脸"),
    ("clay", "clay", "粘土版", "HANDMADE CLAY · 软陶/毛毡", "粘土", "粘土 = 手捏黏土/毛毡；阿栗=既有 G0 粘土狐、小团=临时软陶风头像（正式粘土兔/阿财待渲染）；连连看 8 对粘土风图块（PIL）；大富翁粘土风 24 格棋盘（CSS mock）"),
]
THREE_PAGES = [("home", "主页"), ("gomoku", "五子棋"), ("llk", "连连看"), ("monopoly", "大富翁")]


def scan_three():
    base = ROOT / "docs" / "art-direction-v2" / "three-sets"
    sets = []
    for sid, folder, name, tag, typ, note in THREE_SETS:
        d = base / folder if (base / folder).exists() else base / sid
        item = {"id": sid, "name": name, "tagline": tag, "type": typ, "note": note, "pages": {}}
        for pid, pname in THREE_PAGES:
            imgs = {}
            for t in ("day", "night"):
                cands = [d / f"{pid}-{t}.png", d / f"{pid}-{t}.jpg", d / f"{pid}-{t}.webp",
                         d / pid / f"{pid}-{t}.png", d / pid / f"{pid}-{t}.jpg"]
                for c in cands:
                    if c.exists():
                        imgs[t] = c; break
            item["pages"][pid] = {"name": pname, "day": imgs.get("day"), "night": imgs.get("night"),
                                  "ready": bool(imgs.get("day") and imgs.get("night"))}
        item["ready"] = sum(1 for v in item["pages"].values() if v["ready"])
        sets.append(item)
    compares = []
    for pid, pname in THREE_PAGES:
        for ext in ("jpg", "png", "webp"):
            c = base / "compare" / f"{pid}.{ext}"
            if c.exists():
                compares.append((pid, pname, c)); break
    cs = base / "contact-sheet.jpg"
    return {"sets": sets, "compares": compares, "contact": cs if cs.exists() else None}


def scan_character():
    base = ROOT / "docs" / "art-direction-v2" / "three-sets"
    cs = base / "_character-sheet"
    out = {"compare": None, "sheets": [], "checklist": None}
    for ext in ("jpg", "png", "webp"):
        c = base / f"compare-character-consistency.{ext}"
        if c.exists():
            out["compare"] = c; break
    for sid, name, sub in [("watercolor", "E1 水彩", "canonical = E1 主页线上实拍；五子棋 v2 已按主页角色修正"),
                           ("paper", "B 纸艺", "canonical = 既有 B 纸艺狐 + 旧临时纸片兔（正式兔待渲染）"),
                           ("clay", "粘土", "canonical = 既有 G0 粘土狐 + 临时软陶风兔头像（正式兔待渲染）")]:
        sh = cs / sid / "sheet.jpg"
        out["sheets"].append({"id": sid, "name": name, "sub": sub, "sheet": sh if sh.exists() else None})
    ck = cs / "CHECKLIST.md"
    if ck.exists():
        out["checklist"] = ck
    return out


def build(args):
    global ASSETS
    now = datetime.now(CST)
    updated = now.strftime("%Y-%m-%d %H:%M")
    version = "v" + now.strftime("%Y%m%d-%H%M")
    build_id = version

    # 读取上一版 manifest（本地 web/showcase 为版本历史源；不要删）
    prev = None
    prev_manifest_path = OUT / "manifest.json"
    if prev_manifest_path.exists():
        try:
            prev = json.loads(prev_manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            eprint("[warn] previous manifest unreadable:", e); prev = None
    if prev and prev.get("version") and version <= str(prev.get("version")):
        version = "v" + now.strftime("%Y%m%d-%H%M%S")
        build_id = version

    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    ASSETS = TMP / "assets"
    ASSETS.mkdir(parents=True, exist_ok=True)

    # 1) 继承更早的 archive；把上一版「当前图/页面/清单」归档到 archive/<旧版本>/
    archive_entries = []
    if OUT.exists() and prev and prev.get("version") and prev["version"] != version:
        oldver = prev["version"]
        old_archive = OUT / "archive"
        if old_archive.exists():
            for d in old_archive.iterdir():
                if d.is_dir() and d.name != oldver:
                    shutil.copytree(d, TMP / "archive" / d.name)
        adir = TMP / "archive" / oldver
        adir.mkdir(parents=True, exist_ok=True)
        if (OUT / "assets").exists():
            shutil.copytree(OUT / "assets", adir / "assets")
        if (OUT / "index.html").exists():
            oldhtml = (OUT / "index.html").read_text(encoding="utf-8")
            oldhtml = oldhtml.replace('<base href="/gomoku/showcase/">', f'<base href="/gomoku/showcase/archive/{oldver}/">')
            oldhtml = oldhtml.replace('href="archive/index.html"', 'href="../index.html"')
            (adir / "index.html").write_text(oldhtml, encoding="utf-8")
        if prev_manifest_path.exists():
            shutil.copyfile(prev_manifest_path, adir / "manifest.json")
        eprint(f"[archive] previous version {oldver} -> archive/{oldver}/")
    if (TMP / "archive").exists():
        for d in sorted((TMP / "archive").iterdir()):
            if not d.is_dir():
                continue
            try:
                am = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            except Exception:
                continue
            cnt = len(am.get("current", [])) or am.get("counts", {}).get("total_images", 0) or 0
            archive_entries.append({"version": d.name, "updated_at": am.get("updated_at_cst") or am.get("updated_at", ""),
                                    "path": f"archive/{d.name}/", "index": f"archive/{d.name}/index.html",
                                    "manifest": f"archive/{d.name}/manifest.json", "items": cnt})
    archive_entries = sorted(archive_entries, key=lambda x: x["version"], reverse=True)
    archive_count = len(archive_entries)

    manifest = {"gallery": "游戏美术 · 展示", "version": version, "url": URL, "updated_at": now.isoformat(timespec="seconds"),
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
        used = set()
        for p, label in g["compares"]:
            a = optimize(p, _inner_name(gid, "compare", p, used), max_w=1280, q=86)
            item["compares"].append({"label": label, **a})
        for key, ver in (("b", "B 纸艺版"), ("e1", "E1 水彩版"), ("other", "其他")):
            for p in g[key]:
                th = theme_of(p.stem)
                title = f"{gname}页 · {ver}" + (f" · {th}" if th else "")
                a = optimize(p, _inner_name(gid, key, p, used), max_w=1280, q=86)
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

    # ---------------- three complete art sets (paper / watercolor / clay x home+gomoku+llk+monopoly x day/night) ----------------
    tr = scan_three()
    three_sets_out = []
    three_count = 0
    for st in tr["sets"]:
        so = {"id": st["id"], "name": st["name"], "tagline": st["tagline"], "type": st["type"], "note": st["note"], "pages": {}, "ready": st["ready"]}
        for pid, pname in THREE_PAGES:
            pg = st["pages"][pid]
            po = {"name": pname, "ready": pg["ready"], "day": None, "night": None}
            for t in ("day", "night"):
                if pg[t]:
                    a = optimize(pg[t], f"three/{st['id']}/{pid}-{t}", max_w=1280, q=86)
                    po[t] = a; three_count += 1
            so["pages"][pid] = po
        three_sets_out.append(so)
    three_compares = {}
    for pid, pname, c in tr["compares"]:
        three_compares[pid] = {"name": pname, **optimize(c, f"three/compare/{pid}", max_w=1280, q=88)}
    three_contact = optimize(tr["contact"], "three/contact-sheet", max_w=1280, q=88) if tr["contact"] else None
    manifest["sections"]["three"] = {"sets": three_sets_out, "compares": three_compares, "contact": three_contact}
    manifest["counts"]["three"] = {"images": three_count + len(three_compares) + (1 if three_contact else 0), "page_images": three_count, "pages_ready": sum(x["ready"] for x in three_sets_out),
                                   "pages_total": len(three_sets_out) * len(THREE_PAGES),
                                   "compares": len(three_compares)}

    # ---------------- character consistency (canonical sheets + before/after) ----------------
    ch = scan_character()
    char_sheets = []
    for x in ch["sheets"]:
        item = {"id": x["id"], "name": x["name"], "sub": x["sub"], "sheet": None}
        if x["sheet"]:
            item["sheet"] = optimize(x["sheet"], f"character/sheet-{x['id']}", max_w=1280, q=88)
        char_sheets.append(item)
    char_compare = optimize(ch["compare"], "character/compare-character-consistency", max_w=1200, q=90) if ch["compare"] else None
    manifest["sections"]["character"] = {"compare": char_compare, "sheets": char_sheets}
    manifest["counts"]["character"] = {"compare": 1 if char_compare else 0, "sheets": sum(1 for x in char_sheets if x["sheet"])}
    total = (manifest["counts"]["timeline"]["contact"] + manifest["counts"]["timeline"]["picks"] + manifest["counts"]["e1_live"] + manifest["counts"]["g0"]
             + three_count + len(three_compares) + (1 if three_contact else 0)
             + manifest["counts"]["character"]["compare"] + manifest["counts"]["character"]["sheets"]
             + sum(v["compares"] + v["b"] + v["e1"] + v["other"] for k, v in manifest["counts"].items() if k.startswith("inner_")))
    manifest["counts"]["total_images"] = total

    # ---------------- HTML ----------------
    def img_tag(a, alt, cls="", eager=False):
        return (f'<img src="{safe_text(a["src"])}" width="{a["w"]}" height="{a["h"]}" alt="{safe_text(alt)}" '
                f'loading="{"eager" if eager else "lazy"}" decoding="async" class="{cls}">')

    # ---------------- three-sets HTML ----------------
    tr = manifest["sections"]["three"]
    th = []
    th.append('''<!-- ================= THREE ART SETS ================= -->
<section class="sec" id="three"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">00 / THREE ART SETS · 4 PAGES × DAY/NIGHT</span><h2>三套完整美术 · 24 张整页 mock <span class="badge dev">24/24 已出齐</span></h2></div>
    <div class="side">top 新需求：<b>B 纸艺 / E1 水彩 / 粘土</b> 三套完整美术，每套「主页 + 五子棋 + 连连看 + 大富翁」× 日/夜 = 24 张。本轮先出：<b>B 主页、粘土主页、粘土五子棋</b>（E1 主页复用线上实拍、B/E1 五子棋现有）→ 主页 / 五子棋 / 连连看 / 大富翁 全部出齐（24/24）。</div>
  </div>
  <div class="notice rose"><b>口径：</b>全部为 <b>1440×900 整页设计 mock（静态，非可玩页面）</b>；唯一已上线实拍是 E1 主页。粘土 9×9 棋盘为本地 Blender 4.5.10 新渲染（与 B/E1 同一 21 手棋局）；本轮 <b>0 AI 调用 / 0 付费</b>（粘土/纸艺均本地 CPU 渲染，E1 复用现有）。<b>诚实标注：</b>E1 五子棋/连连看/大富翁已按主页角色修正（同一对，PASS）；B/粘土「小团」为临时兔头像（正式 Blender 兔/阿财待做）→ 同套一致但正式化待做，不冒充正式资产；图块/大富翁棋盘部分为 mock 级（PIL/CSS/emoji），见 CHECKLIST。</div>
''')
    if tr["compares"]:
        th.append('  <div class="three-compares">\n')
        for pid, pname in THREE_PAGES:
            if pid in tr["compares"]:
                c = tr["compares"][pid]
                th.append(f'''    <figure class="card"><a class="img" href="{safe_text(c["src"])}" target="_blank" rel="noopener">{img_tag(c, "三套"+pname+"并排对比（B 纸艺 / E1 水彩 / 粘土）")}</a><figcaption><b>三套{pname} · 并排对比（日/夜）</b>　<a class="zoom" href="{safe_text(c["src"])}" target="_blank" rel="noopener">看大图 ↗</a></figcaption></figure>
''')
        th.append('  </div>\n')
    th.append('  <div class="three-intro">\n')
    for st in tr["sets"]:
        th.append(f'''    <div class="tset {st["id"]}"><div class="tset-head"><span class="tset-dot"></span><h3>{safe_text(st["name"])}</h3><span class="tset-sub">{safe_text(st["tagline"])}</span><span class="tset-count">已出 {st["ready"]}/4 页</span></div>
''')
        for pid, pname in THREE_PAGES:
            pg = st["pages"][pid]
            if pg["ready"]:
                th.append(f'''      <div class="tpage"><div class="tpage-head"><b>{pname}</b><span class="ok">日/夜已出</span></div><div class="tpage-imgs">
        <figure class="card"><a class="img" href="{safe_text(pg["day"]["src"])}" target="_blank" rel="noopener">{img_tag(pg["day"], st["name"]+" · "+pname+" 日间")}</a><figcaption>日间</figcaption></figure>
        <figure class="card"><a class="img" href="{safe_text(pg["night"]["src"])}" target="_blank" rel="noopener">{img_tag(pg["night"], st["name"]+" · "+pname+" 夜间")}</a><figcaption>夜间</figcaption></figure>
      </div></div>
''')
            else:
                eta = "G2 连连看" if pid == "llk" else ("G3 大富翁" if pid == "monopoly" else "待做")
                th.append(f'''      <div class="tpage"><div class="tpage-head"><b>{pname}</b><span class="wait">待做 · {eta}</span></div><div class="tph">样张制作中 · 待补日/夜整页 mock</div></div>
''')
        th.append(f'''      <p class="tset-note">{safe_text(st["note"])}</p></div>
''')
    th.append('  </div>\n')
    if tr["contact"]:
        c = tr["contact"]
        th.append(f'''  <figure class="card contact" style="margin-top:14px"><a class="img" href="{safe_text(c["src"])}" target="_blank" rel="noopener">{img_tag(c, "三套美术 · 24 张整页 mock 矩阵（24/24）")}</a><figcaption><b>三套美术 · 24 张 mock 矩阵</b>　行=主页/五子棋/连连看/大富翁；列=B 纸艺/E1 水彩/粘土；24/24 已出齐。</figcaption></figure>
''')
    th.append('''</div></section>

''')
    three_html = "".join(th)

    # ---------------- character consistency HTML ----------------
    chs = manifest["sections"]["character"]
    chh = []
    chh.append('''<!-- ================= CHARACTER CONSISTENCY ================= -->
<section class="sec" id="character"><div class="wrap">
  <div class="sec-head">
    <div><span class="sec-num">00b / CHARACTER CONSISTENCY · HARD GATE</span><h2>角色一致性 · before / after <span class="badge ok">E1 已修正</span></h2></div>
    <div class="side">硬门槛：每套每页 mock 交付前，必须与同套 canonical <b>character-sheet</b> 逐项对照；<b>不得用新生成的“另一只狐/兔”代替主页角色</b>。阿栗 = 红狐/暖橘毛/深棕耳尖/耳后叶芽/苔绿针织背心/浅橘手爪/白尾尖/2.5 头身；小团 = 白兔/一耳折下/红围巾/圆身/黑亮圆眼/粉颊。</div>
  </div>
  <div class="char-verdict">
    <div class="char-v fail"><b>E1 水彩 · 旧内页 before — FAIL</b>旧五子棋背景里的两只小动物是另生成的一对：阿栗更成熟、张嘴露齿、背心/手色偏深；小团两耳直立、围巾/眼神/体型不同、站姿持杯 → 与主页不是同一对。</div>
    <div class="char-v pass"><b>E1 水彩 · 新内页 after — PASS</b>以 E1 主页 raw（日/夜）为参考做 qwen-image-2.1-turbo edit，<b>直接保留主页同一对阿栗/小团</b>（笑眼/叶芽/背心/白尾尖；折耳/红围巾/圆身），再叠 9×9 棋盘（同 21 手）+ UI；日/夜均一致。</div>
    <div class="char-v warn"><b>B 纸艺 / 粘土 — 同套一致（临时兔；正式化待做）</b>主页 ↔ 五子棋引用<b>同一文件</b>：B 狐 + 同一临时纸片兔 / 粘土狐 + 同一临时软陶风兔头像 → 同套一致；<b>正式纸艺兔/粘土兔/阿财 Blender 模型尚未渲染</b>，不冒充正式 PASS。</div>
  </div>
''')
    if chs["compare"]:
        c = chs["compare"]
        chh.append(f'''  <figure class="card contact"><a class="img" href="{safe_text(c["src"])}" target="_blank" rel="noopener">{img_tag(c, "E1 水彩 角色一致性 before/after：主页 canonical vs 旧内页 vs 新内页（日/夜，阿栗/小团）")}</a><figcaption><b>E1 水彩 · 角色一致性 before / after 对照</b>　主页 crop（canonical）｜旧内页 crop（before，FAIL）｜新内页 crop（after，PASS）· 日/夜 × 阿栗/小团 · 点击看大图　<a class="zoom" href="{safe_text(c["src"])}" target="_blank" rel="noopener">看大图 ↗</a></figcaption></figure>
''')
    if chs["sheets"]:
        chh.append('  <div class="char-grid">\n')
        for sh in chs["sheets"]:
            if sh["sheet"]:
                chh.append(f'''    <figure class="char-card"><a class="img" href="{safe_text(sh["sheet"]["src"])}" target="_blank" rel="noopener">{img_tag(sh["sheet"], sh["name"]+" character-sheet（canonical 角色基准）")}</a><figcaption><b>{safe_text(sh["name"])} · character-sheet</b>　{safe_text(sh["sub"])}</figcaption></figure>
''')
        chh.append('  </div>\n')
    chh.append('''  <p class="char-note"><b>验收规则（已写入 PLAN §3.1 / REPORT / _character-sheet/CHECKLIST.md）：</b>三套每页 mock 交付前须过 character-sheet 对照；不一致不计完成、标 before 返工。E1 修正方法：以主页 raw 为参考的 qwen-image-2.1-turbo edit（仅 2 次免费调用；日 13s / 夜 8s；未生成“另一只狐/兔”、不碰 3.0、未付费）；B/粘土临时兔同文件跨页一致，正式兔/阿财待渲染。旧 E1 五子棋图留档 before（`inner-pages/gomoku/_gen/e1-bg-*`）。</p>
</div></section>

''')
    char_html = "".join(chh)
    parts = []
    parts.append(f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<base href="/gomoku/showcase/">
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
body::after{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background:url('assets/e1/paper-grain.webp');background-size:380px;opacity:.20;mix-blend-mode:multiply}}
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

.matbox{{background:var(--cream);border:1px solid var(--line);border-radius:12px;padding:11px 13px;margin:11px 0 2px;font-size:12.3px;line-height:1.7;color:var(--muted)}}
.matbox>b{{display:block;font-family:'Noto Serif SC',serif;font-size:15px;color:var(--ink);margin-bottom:5px}}
.matgrid{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.matgrid h4{{margin:0 0 3px;font-family:'Noto Serif SC',serif;font-size:13.5px;color:var(--accent)}}
.matgrid ul{{margin:0;padding-left:16px}}
.matnote{{margin:6px 0 0;font-size:11.5px;color:var(--soft)}}
@media(max-width:640px){{.matgrid{{grid-template-columns:1fr;gap:6px}}}}
/* ---- three sets ---- */
.three-intro{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:14px 0 14px}}
.tset{{background:var(--cream);border:1px solid var(--line);border-radius:16px;padding:13px 13px 12px;box-shadow:0 10px 26px -22px rgba(70,48,24,.55)}}
.tset-head{{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;border-bottom:1px dashed var(--line2);padding-bottom:8px;margin-bottom:9px}}
.tset-head h3{{font-family:'Noto Serif SC',serif;font-size:21px;margin:0;line-height:1.3;color:var(--ink)}}
.tset-head .tset-sub{{font-size:10.5px;letter-spacing:.6px;color:var(--soft)}}
.tset-head .tset-count{{margin-left:auto;font-size:11px;color:var(--accent);font-weight:700;white-space:nowrap}}
.tset-head .tset-dot{{width:9px;height:9px;border-radius:50%;display:inline-block;flex:0 0 9px}}
.tset.b-paper .tset-dot{{background:#B93B52}}.tset.e1-watercolor .tset-dot{{background:#4F6B4A}}.tset.clay .tset-dot{{background:#C8683F}}
.tpage{{margin:0 0 10px}}
.tpage:last-child{{margin-bottom:0}}
.tpage-head{{display:flex;align-items:center;gap:7px;margin-bottom:5px;font-size:13px}}
.tpage-head b{{font-family:'Noto Serif SC',serif;font-size:15px;color:var(--ink)}}
.tpage-head .ok{{font-size:10px;color:#3F5D37;background:#EEF6E4;border:1px solid #A9C79B;border-radius:999px;padding:0 7px;font-weight:700}}
.tpage-head .wait{{font-size:10px;color:#7A5A20;background:#FBF2DD;border:1px solid #E4C48C;border-radius:999px;padding:0 7px;font-weight:700}}
.tpage-imgs{{display:grid;grid-template-columns:1fr 1fr;gap:7px}}
.tpage-imgs .card{{border-radius:10px;box-shadow:none}}
.tpage-imgs .card figcaption{{padding:4px 6px 5px;font-size:10px;color:var(--soft)}}
.tph{{border:1.4px dashed var(--line2);border-radius:10px;background:repeating-linear-gradient(135deg,rgba(255,249,236,.65) 0 10px,rgba(246,238,223,.65) 10px 20px);padding:13px 8px;text-align:center;color:var(--soft);font-size:11px;line-height:1.6}}
.tset-note{{font-size:10.5px;color:var(--soft);line-height:1.65;margin:8px 0 0;border-top:1px dotted var(--line);padding-top:6px}}
.three-compares{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:0 0 16px}}
@media(max-width:980px){{.three-intro{{grid-template-columns:1fr}}.three-compares{{grid-template-columns:1fr}}}}
@media(max-width:640px){{.tset-head h3{{font-size:19px}}.tpage-imgs{{gap:6px}}}}
/* ---- character consistency ---- */
.char-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:14px 0 12px}}
.char-card{{background:var(--cream);border:1px solid var(--line);border-radius:14px;padding:8px 8px 7px;box-shadow:0 10px 24px -22px rgba(70,48,24,.5)}}
.char-card a.img{{display:block;border-radius:9px;overflow:hidden;background:#f6eddd}}
.char-card img{{width:100%;height:auto;display:block}}
.char-card figcaption{{padding:5px 4px 2px;font-size:11px;color:var(--soft);line-height:1.55}}
.char-card b{{font-family:'Noto Serif SC',serif;color:var(--ink);font-size:13px}}
.char-verdict{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0 12px}}
.char-v{{border-radius:12px;padding:10px 12px;font-size:12px;line-height:1.65;border:1px solid var(--line);background:var(--cream)}}
.char-v b{{display:block;font-family:'Noto Serif SC',serif;font-size:14px;margin-bottom:2px;color:var(--ink)}}
.char-v.pass{{border-color:#A9C79B;background:#F3F8EA}}.char-v.pass b{{color:#3F5D37}}
.char-v.warn{{border-color:#E4C48C;background:#FBF4E2}}.char-v.warn b{{color:#7A5A20}}
.char-v.fail{{border-color:#E0B0A6;background:#FBF0EC}}.char-v.fail b{{color:#8A3B2B}}
.char-note{{font-size:11.5px;color:var(--soft);line-height:1.8;margin:8px 0 0}}
@media(max-width:980px){{.char-grid,.char-verdict{{grid-template-columns:1fr}}}}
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
    <a href="#timeline">时间线候选</a><a href="#inner">内页双版本（留档）</a><a href="#e1-live">E1 首页已上线</a><a href="#versions">全部版本</a><a href="#online">线上游戏</a><a href="archive/index.html">历史版本</a>
  </nav>
  <span class="updated"><i></i>更新 {updated} · {version}</span>
</div></header>

<main>
<div class="hero"><div class="wrap">
  <p class="kicker">GAME ART SHOWCASE · ONE LINK FOR EVERYTHING</p>
  <h1>游戏美术 · 展示</h1>
  <p class="lead">给 top 的<b>统一展示页</b>：E1 时间线候选、内页双版本样张、E1 新首页线上实拍与全部美术版本，都只在这一个链接。每次发布生成新版本、旧版自动归档到「历史版本」；新内容落地我重跑发布脚本，<b>还是这个 URL 自动轮替更新</b>。</p>
  <div class="pills">
    <span class="pill wait"><b>时间线</b> 待你选 A/B/C</span>
    <span class="pill"><b>内页双版本</b> 留档（五子棋旧样张）</span>
    <span class="pill live"><b>E1 新首页</b> ✅ 已上线</span>
    <span class="pill">当前版本 <b>{version}</b></span>
    <span class="pill">最后更新 <b>{updated}</b>（北京时间）</span>
    <span class="pill"><b>{total}</b> 张图 · 本页懒加载</span>
    <span class="pill">历史版本 <b>{archive_count}</b> 份 · <a href="archive/index.html">查看</a></span>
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

    parts.append(three_html)
    parts.append(char_html)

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
    <div><span class="sec-num">02 / INNER PAGES · DUAL VERSIONS · ARCHIVE</span><h2>内页双版本 · 留档（五子棋样张） <span class="badge wait">历史留档</span></h2></div>
    <div class="side">本区保留早期 <b>B 纸艺 / E1 水彩「双版本」五子棋样张与素材清单</b>作历史留档；三套完整美术（纸艺/水彩/粘土 × 四页）已在上方「三套完整美术」出齐（24/24），连连看/大富翁由三套版块覆盖，本区不再单独制作双版本。</div>
  </div>
  <div class="notice"><b>自动收录规则：</b>把新图放到 <code>docs/art-direction-v2/inner-pages/&lt;gomoku|llk|monopoly&gt;/</code> 下：<code>b-paper/…</code>（B 纸艺）、<code>e1-watercolor/…</code>（E1 水彩）、<code>compare*.jpg</code>（总览）→ 重跑 <code>scripts/publish_showcase.py</code>，本页自动出现，无需改 HTML；同时旧版自动归档、当前图覆盖稳定路径。当前留档：<b>五子棋双版本样张</b> + 素材清单（B/E1）；连连看/大富翁已由上方三套美术版块出齐（B 纸艺/E1 水彩/粘土 日/夜）。</div>
''')
    for gid, gname in GAMES:
        g = inner["games"][gid]
        status = "样张已出" if g["ready"] else "已由三套美术覆盖"
        badge = '<span class="badge ok">已由三套美术覆盖</span>' if not g["ready"] else '<span class="badge wait">旧样张 · 留档</span>'
        parts.append(f'''  <div class="game-block">
    <div class="game-head"><h3>{gname}</h3>{badge}<span class="sub">B 纸艺版 × E1 水彩版 · 双版本</span></div>
''')
        if not g["ready"]:
            parts.append(f'''    <div class="placeholder"><b>{gname} · 已由「三套完整美术」覆盖</b>见上方三套版块：B 纸艺 / E1 水彩 / 粘土 的 {gname} 页（日/夜 + compare）；本区保留早期双版本五子棋样张与清单留档，不再单独制作双版本。<br><span class="paths">三套输出：<code>three-sets/&lt;b-paper|e1-watercolor|clay&gt;/{gid}-{{day,night}}.png</code></span></div>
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
            parts.append('''    <div class="matbox"><b>五子棋双版本 · 素材清单 / 费用摘要</b><div class="matgrid"><div><h4>B 纸艺版</h4><ul><li>复用：既有 B 纸艺狐 / 蘑菇林 / 图标 / 调色板 / style_b_paper.py；Blender 4.5.10 本机已装</li><li>新增：本地 Blender CPU 新渲染纸艺 9×9 棋盘日/夜 2 张（1024²，47s/45s，21 手棋局）；纸片兔头像为临时件；CSS 纸艺 UI/背景</li><li>费用：<b>¥0</b>（无 AI 调用；仅本机 CPU）</li></ul></div><div><h4>E1 水彩版</h4><ul><li>新增：qwen-image-2.1-turbo 免费额度背景 2 张（日 t2i 6s / 夜 edit 14s，1664×928）；矢量 9×9 棋盘 + 同 21 手；E1 头像裁切 4 张；暖纸 UI</li><li>费用：<b>¥0</b>（turbo 10→8、pro 2 未动；未用 3.0、未付费）</li></ul></div></div><p class="matnote">到可上线真实页面：五子棋双版本约 4–5 人日（并行 2–2.5 天）；三页双版本样张约 2 天量级、可上线真实页约 12–15 人日。完整清单/待做/estimate 见仓库 docs/art-direction-v2/inner-pages/gomoku/ASSETS-INVENTORY.md。</p></div>
    <p class="paths">样张为 1440×900 整页设计 mockup（非真实可玩页面）；B=Blender 本地 CPU 渲染 + CSS 纸艺 UI；E1=qwen-image-2.1-turbo 免费额度 2 背景 + 矢量 9×9 + 暖纸 UI。下一张新图放进对应目录后重跑脚本即可自动加到本页。</p>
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
    <div><b>游戏美术 · 展示</b> · 统一公网展示页 · 自动发布 <code>scripts/publish_showcase.py</code> · 当前版本 <b>{version}</b> · 最后更新 {updated}（CST）<br>本页只读静态展示；不改主站/玩法/服务端。线上游戏以 <a href="{MAIN}" target="_blank" rel="noopener">/gomoku/</a> 为准。旧版归档：<a href="archive/index.html">历史版本（{archive_count}）</a>。</div>
    <div style="text-align:right">时间线候选为 AI 生成并经我方后期/程序修饰（非真人手绘）；E1 内页背景为 AI 生成 + 矢量/CSS UI；B 纸艺为 Blender 程序化渲染；均不冒充手绘。<br>未放参考图/boards/内部评审/KEY。内容详见 <a href="manifest.json" target="_blank" rel="noopener">manifest.json</a>（含 version / current[] / archive[]）。</div>
  </div>
</div></footer>
</body>
</html>
''')

    # ---- 当前版条目列表（manifest.current[]）----
    current = []
    if tl["contact"]:
        current.append({"section": "timeline", "kind": "contact", "title": "E1 时间线 · contact sheet", **tl["contact"]})
    for it in tl["picks"]:
        current.append({"section": "timeline", "kind": "pick", "title": f'{it["label"]} · {it["quote"]}', "label": it["label"], **{k: it[k] for k in ("src", "w", "h", "bytes", "source")}})
    for gid, gname in GAMES:
        gi = inner["games"][gid]
        for c in gi["compares"]:
            current.append({"section": "inner", "game": gid, "kind": "compare", "title": f'{gname}页 · {c["label"]}', **{k: c[k] for k in ("src", "w", "h", "bytes", "source")}})
        for key in ("b", "e1", "other"):
            for it in gi[key]:
                current.append({"section": "inner", "game": gid, "kind": key, "title": it["title"], **{k: it[k] for k in ("src", "w", "h", "bytes", "source")}})
    for it in live:
        current.append({"section": "e1_live", "title": "E1 新首页 · " + it["label"], **{k: it[k] for k in ("src", "w", "h", "bytes", "source")}})
    for it in g0:
        current.append({"section": "g0", "title": it["label"], **{k: it[k] for k in ("src", "w", "h", "bytes", "source")}})
    # three-sets current items
    for st in tr["sets"]:
        for pid, pname in THREE_PAGES:
            pg = st["pages"][pid]
            for t in ("day", "night"):
                if pg[t]:
                    a = pg[t]
                    current.append({"section": "three", "set": st["id"], "page": pid, "kind": t,
                                    "title": f'{st["name"]} · {pname} · {"日间" if t == "day" else "夜间"}',
                                    **{k: a[k] for k in ("src", "w", "h", "bytes", "source")}})
    for pid, c in tr["compares"].items():
        current.append({"section": "three", "kind": "compare", "title": f'三套 · {c["name"]} 并排对比', **{k: c[k] for k in ("src", "w", "h", "bytes", "source")}})
    if tr["contact"]:
        c = tr["contact"]
        current.append({"section": "three", "kind": "contact", "title": "三套美术 · 24 张 mock 矩阵", **{k: c[k] for k in ("src", "w", "h", "bytes", "source")}})
    # character consistency current items
    if chs["compare"]:
        c = chs["compare"]
        current.append({"section": "character", "kind": "compare", "title": "E1 水彩 · 角色一致性 before/after", **{k: c[k] for k in ("src", "w", "h", "bytes", "source")}})
    for sh in chs["sheets"]:
        if sh["sheet"]:
            c = sh["sheet"]
            current.append({"section": "character", "kind": "sheet", "title": f'{sh["name"]} · character-sheet', **{k: c[k] for k in ("src", "w", "h", "bytes", "source")}})
    manifest["current"] = current
    manifest["archive"] = archive_entries
    manifest["archive_index"] = "archive/index.html"
    manifest["previous_version"] = archive_entries[0]["version"] if archive_entries else None
    archive_count = len(archive_entries)

    # ---- 纸纹兜底：把 /gomoku/assets/e1/paper-grain.webp 也复制到当前 & 各归档 assets/e1/（有些静态检查器会相对 base 解析；补齐后两种路径都 200）----
    grain = ROOT / "web" / "assets" / "e1" / "paper-grain.webp"
    if grain.exists():
        targets = [TMP / "assets"] + [d / "assets" for d in sorted((TMP / "archive").glob("*")) if d.is_dir() and d.name != "index.html"]
        for ta in targets:
            (ta / "e1").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(grain, ta / "e1" / "paper-grain.webp")
        eprint("[assets] paper-grain.webp copied to current + archive assets/e1/")

    # ---- 写当前页面（assets/ 与 manifest 加 ?v=<version> 破缓存；历史链接保持相对）----
    html = "".join(parts)
    html = re.sub(r'(src|href)="(assets/[^"?#]+\.(?:webp|svg))"', lambda m: f'{m.group(1)}="{m.group(2)}?v={version}"', html)
    html = html.replace('href="manifest.json"', f'href="manifest.json?v={version}"')
    (TMP / "index.html").write_text(html, encoding="utf-8")
    (TMP / "assets" / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#F7F0E2"/><path d="M16 4C10 8 7 12 7 18c0 5 4 8 9 10 5-2 9-5 9-10 0-6-3-10-9-14Z" fill="#C9523C"/><path d="M16 7v18" stroke="#E2A93B" stroke-width="2"/></svg>', encoding="utf-8")

    # ---- 历史版本列表页 archive/index.html（同一 /gomoku/showcase/ 下）----
    def _thumbs(prefix, items, n=4):
        out = []
        for it in items[:n]:
            if not it.get("src"):
                continue
            out.append(f'<a href="{prefix}{it["src"]}" target="_blank" rel="noopener"><img loading="lazy" src="{prefix}{it["src"]}" alt=""></a>')
        return "".join(out)
    rows = []
    rows.append(f'<div class="ver cur"><div class="vh"><span class="vtag">当前版本</span><b>{version}</b><span class="tm">{updated}（CST）</span><span class="cnt">{total} 图</span><a class="go" href="../index.html">打开当前版 →</a></div><div class="thumbs">{_thumbs("../", current)}</div></div>')
    for e in archive_entries:
        try:
            am = json.loads((TMP / "archive" / e["version"] / "manifest.json").read_text(encoding="utf-8"))
            items = am.get("current", [])
        except Exception:
            items = []
        rows.append(f'<div class="ver"><div class="vh"><span class="vtag old">历史版本</span><b>{e["version"]}</b><span class="tm">{e["updated_at"]}（CST）</span><span class="cnt">{e["items"]} 图</span><a class="go" href="{e["version"]}/index.html">查看该版本 →</a></div><div class="thumbs">{_thumbs(e["version"] + "/", items, 4)}</div></div>')
    arch_html = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>历史版本 · 游戏美术 · 展示</title>
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/gomoku/assets/fonts/lxgw/lxgwwenkai-regular.css">
<style>
body{margin:0;background:#F7F0E2;color:#2E2A26;font-family:'LXGW WenKai','Microsoft YaHei',sans-serif;line-height:1.75}a{color:#C9523C;text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:980px;margin:0 auto;padding:28px 24px 40px}h1{font-family:'Noto Serif SC','Songti SC','SimSun',serif;font-size:34px;margin:0 0 6px}p.sub{color:#6F5B4A;font-size:14px;margin:0 0 20px}.back{display:inline-block;margin-bottom:16px;font-size:14px}
.ver{background:#FFF9EE;border:1px solid #DCC9A8;border-radius:14px;padding:13px 14px;margin:0 0 12px}.ver.cur{border-color:#C7A15E;box-shadow:0 0 0 3px rgba(217,162,75,.15)}
.vh{display:flex;align-items:center;gap:9px;flex-wrap:wrap;font-size:13px}.vh b{font-family:'Noto Serif SC',serif;font-size:18px;color:#2E2A26}.vtag{font-size:11px;font-weight:700;border-radius:999px;padding:1px 8px;background:#EEF6E4;color:#3F5D37;border:1px solid #A9C79B}.vtag.old{background:#F4E8D2;color:#7A5A20;border-color:#DCBE8A}.tm,.cnt{color:#91806B;font-size:12px}.go{margin-left:auto;font-family:'Noto Serif SC',serif;font-weight:700}
.thumbs{display:flex;gap:8px;margin-top:9px;flex-wrap:wrap}.thumbs img{width:118px;height:74px;object-fit:cover;border-radius:8px;border:1px solid #E2D2B8;display:block;background:#EDE2CC}
@media(max-width:620px){.wrap{padding:20px 16px 32px}h1{font-size:27px}.thumbs img{width:calc(50% - 4px);height:82px}.go{margin-left:0;width:100%}}
</style></head><body><div class="wrap"><a class="back" href="../index.html">← 回到当前版</a><h1>历史版本</h1><p class="sub">同一入口 /gomoku/showcase/ 下保留每版快照；当前展示永远是最新一版（""" + version + " · " + updated + """）。每次重跑 <code>scripts/publish_showcase.py</code>，上一版自动归档到这里。</p>""" + "".join(rows) + """<p class="sub" style="margin-top:18px">历史快照含当时页面与图片（<code>archive/&lt;版本&gt;/index.html</code>、<code>manifest.json</code>、<code>assets/</code>）；仅供回访，不参与当前展示。</p></div></body></html>"""
    (TMP / "archive").mkdir(exist_ok=True)
    (TMP / "archive" / "index.html").write_text(arch_html, encoding="utf-8")

    # ---- 用 TMP 原子替换 OUT ----
    if OUT.exists():
        shutil.rmtree(OUT)
    TMP.rename(OUT)
    manifest["assets_total_bytes"] = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    eprint(f"[build] version={version} updated={updated} images={total} archive={archive_count} size={manifest['assets_total_bytes']/1024/1024:.2f}MB")
    eprint("[counts]", json.dumps(manifest["counts"], ensure_ascii=False))
    return manifest


def deploy(version: str):
    eprint(f"[deploy] uploading showcase {version} to dev /opt/gomoku/web/showcase/ (+ mirror /blender-preview/showcase-unified/) ...")
    subprocess.run(["ssh", DEV, "rm -rf /tmp/showcase-publish && mkdir -p /tmp/showcase-publish"], check=True)
    subprocess.run(["scp", "-r", str(OUT), f"{DEV}:/tmp/showcase-publish/"], check=True)
    # backup previous showcase & mirror, swap, keep release tarball. Server allowlist only serves /blender-preview/* & /assets/*.
    remote = (
        "set -e; cd /opt/gomoku; "
        "if [ -d web/showcase ]; then tar czf backup-showcase-before-" + version + ".tar.gz -C web showcase; echo BACKUP=backup-showcase-before-" + version + ".tar.gz; fi; "
        "if [ -d web/blender-preview/showcase-unified ]; then tar czf backup-showcase-mirror-before-" + version + ".tar.gz -C web/blender-preview showcase-unified; fi; "
        "rm -rf web/showcase web/blender-preview/showcase-unified && cp -a /tmp/showcase-publish/showcase web/showcase && cp -a /tmp/showcase-publish/showcase web/blender-preview/showcase-unified; "
        "mkdir -p showcase-releases && tar czf showcase-releases/showcase-" + version + ".tar.gz -C web showcase; "
        "echo DEPLOYED; du -sh web/showcase web/blender-preview/showcase-unified; "
        "echo mirror_files=$(find web/blender-preview/showcase-unified -type f | wc -l); ls web/showcase | tr ' ' ' '; echo"
    )
    r = subprocess.run(["ssh", DEV, remote], capture_output=True, text=True)
    eprint(r.stdout.strip())
    if r.returncode != 0:
        eprint(r.stderr.strip()); raise SystemExit("deploy failed")
    return r.stdout


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-upload", action="store_true", help="只生成本地 web/showcase/，不上传")
    ap.add_argument("--no-optimize", action="store_true", help="调试：图片不压缩")
    args = ap.parse_args()
    m = build(args)
    if not args.skip_upload:
        deploy(m["version"])
        eprint(f"[done] {URL}  (version {m['version']}, updated {m['updated_at_cst']}, {m['counts']['total_images']} images, archive {len(m['archive'])})")
    else:
        eprint(f"[done-local] {OUT} (version {m['version']}, updated {m['updated_at_cst']}, {m['counts']['total_images']} images, archive {len(m['archive'])})  [--skip-upload]")
