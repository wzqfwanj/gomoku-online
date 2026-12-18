#!/usr/bin/env python3
"""Package dev2 Blender samples: resize, validate, contact sheets, gallery, manifest."""
import json, os, sys, time, glob, html
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

ROOT = Path('/root/game-art')
OUT = ROOT / 'out'
RAW = OUT / 'raw'
PNG = OUT / 'png'
SHEETS = OUT / 'sheets'
PREVIEW = OUT / 'preview'
STYLES = [
    ('a_clay', 'A', '手作黏土 / 毛毡玩具风', 'Clay & felt toy · 柔光棚拍、SSS/绒感、缝线与指纹等手作线索'),
    ('b_paper', 'B', '低多边形绘本 / 纸艺风', 'Low-poly papercraft · 折面纸艺、层叠纸片、干净色块'),
    ('c_watercolor', 'C', '水彩手绘 3D 渲染', 'Watercolor 3D · 水彩晕染 + 纸纹 + 手绘 wobble，最贴原 C 柔化风'),
]
SUBJECTS = [('fox', '小狐狸阿栗'), ('mushroom_forest', '蘑菇林小场景'), ('gomoku_icon', '五子棋图标')]
TIMES = [('day', '日间 · 晨光暖调'), ('night', '夜间 · 月光与萤火')]
SIZES = [1024, 512, 256]

CREAM = (253, 246, 228)
CREAM_CARD = (255, 251, 240)
INK = (58, 42, 32)
MUTED = (124, 102, 83)
NIGHT = (34, 28, 62)
NIGHT_INK = (248, 235, 210)
NIGHT_MUTED = (197, 180, 158)
BERRY = (185, 59, 82)
HONEY = (226, 169, 59)
FOREST = (47, 107, 79)

def find_font(bold=True, size=28):
    cands = []
    if bold:
        cands += ['/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
                  '/usr/share/fonts/truetype/noto/NotoSerifCJK-Bold.ttc', '/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc']
    cands += ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',
              '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc']
    for c in cands:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    # fallback: any CJK font found by fc-list
    for pat in ['/usr/share/fonts/**/*CJK*.ttc', '/usr/share/fonts/**/*CJK*.otf', '/usr/share/fonts/**/*CJK*.ttf']:
        for c in glob.glob(pat, recursive=True):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()

def load_timings(style):
    for p in [ROOT / 'work' / style / 'timings.json', OUT / 'timings' / f'{style}.json', OUT / f'{style}_timings.json']:
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding='utf-8'))
                out = {}
                for k, v in data.items():
                    if isinstance(v, (int, float)):
                        out[k] = float(v)
                    elif isinstance(v, dict) and 'seconds' in v:
                        out[k] = float(v['seconds'])
                return out
            except Exception as e:
                print('WARN timings parse', p, e)
    return {}

def alpha_stats(img):
    a = np.asarray(img.getchannel('A'), dtype=np.uint8)
    total = a.size
    trans = int((a < 8).sum())
    opaque = int((a > 247).sum())
    ys, xs = np.where(a > 16)
    if xs.size == 0:
        bbox = None; margins = None
    else:
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        w, h = img.size
        bbox = [x0, y0, x1, y1]
        margins = {'left': round(x0 / w * 100, 1), 'right': round((w - 1 - x1) / w * 100, 1),
                   'top': round(y0 / h * 100, 1), 'bottom': round((h - 1 - y1) / h * 100, 1)}
    return {'transparent_frac': round(trans / total, 4), 'opaque_frac': round(opaque / total, 4), 'bbox': bbox, 'margins_pct': margins}

def process_images():
    records = []
    for style, _, _, _ in STYLES:
        timings = load_timings(style)
        (PNG / style).mkdir(parents=True, exist_ok=True)
        for subject, _ in SUBJECTS:
            for time_, _ in TIMES:
                key = f'{style}_{subject}_{time_}'
                raw = RAW / style / f'{key}.png'
                if not raw.exists():
                    print('MISSING RAW:', raw)
                    continue
                img = Image.open(raw).convert('RGBA')
                st = alpha_stats(img)
                files = {}
                for size in SIZES:
                    dst = PNG / style / f'{key}_{size}.png'
                    if size == 1024:
                        img.save(dst, 'PNG', optimize=True)
                    else:
                        img.resize((size, size), Image.LANCZOS).save(dst, 'PNG', optimize=True)
                    files[str(size)] = str(dst)
                rec = {'style': style, 'subject': subject, 'time': time_, 'key': key,
                       'raw': str(raw), 'png': files, 'width': img.width, 'height': img.height,
                       'alpha': st, 'render_seconds': timings.get(f'{subject}_{time_}', timings.get(key)),
                       'bytes_1024': os.path.getsize(PNG / style / f'{key}_1024.png')}
                records.append(rec)
                print('OK', key, 'alpha_trans=%.2f opaque=%.2f' % (st['transparent_frac'], st['opaque_frac']),
                      'margins=', st['margins_pct'], 'sec=', rec['render_seconds'])
    return records

def by_key(records):
    return {r['key']: r for r in records}

def paste_tile(sheet, img_path, size, xy, bg=None):
    img = Image.open(img_path).convert('RGBA').resize((size, size), Image.LANCZOS)
    if bg is not None:
        base = Image.new('RGBA', (size, size), bg + (255,))
        base.alpha_composite(img)
        sheet.paste(base.convert('RGB'), xy)
    else:
        sheet.paste(img, xy, img)

def draw_center(draw, text, font, cx, y, fill):
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((cx - (box[2] - box[0]) / 2, y), text, font=font, fill=fill)

def make_style_sheet(style, meta, records, recs):
    S = 480; M = 40; LABEL_W = 0; GAP = 26; TOP = 118; ROW_LABEL = 46; BOT = 34
    width = 2 * M + 3 * S + 2 * GAP
    height = TOP + 2 * (S + ROW_LABEL) + GAP + BOT + 18
    sheet = Image.new('RGB', (width, height), CREAM)
    d = ImageDraw.Draw(sheet)
    f_title = find_font(True, 44); f_sub = find_font(False, 21); f_lab = find_font(True, 25); f_small = find_font(False, 19)
    d.text((M, 30), f'风格 {meta[1]} · {meta[2]}', font=f_title, fill=INK)
    d.text((M, 86), 'dev2 Blender 样例 · Blender 4.5.17 LTS · Cycles CPU · 1024px 透明底（日/夜同机位）', font=f_sub, fill=MUTED)
    for row, (time_, tname) in enumerate(TIMES):
        bg = CREAM if time_ == 'day' else NIGHT
        ink = INK if time_ == 'day' else NIGHT_INK
        muted = MUTED if time_ == 'day' else NIGHT_MUTED
        y0 = TOP + row * (S + ROW_LABEL + GAP)
        d.rounded_rectangle([M - 8, y0 - 10, width - M + 8, y0 + S + ROW_LABEL + 8], radius=22, fill=bg)
        for col, (subject, sname) in enumerate(SUBJECTS):
            rec = recs.get(f'{style}_{subject}_{time_}')
            x = M + col * (S + GAP)
            if rec:
                paste_tile(sheet, rec['png']['512'], S, (x, y0 + 6))
                draw_center(d, sname, f_lab, x + S / 2, y0 + S + 14, ink)
            else:
                d.rectangle([x, y0 + 6, x + S, y0 + S + 6], outline=muted, width=2)
                draw_center(d, '(missing)', f_lab, x + S / 2, y0 + S / 2, muted)
        d.text((M + 12, y0 + 12), tname, font=f_lab, fill=ink)
    sheet.save(SHEETS / f'{style}_sheet.png', optimize=True)
    return str(SHEETS / f'{style}_sheet.png')

def make_compare_sheets(records, recs):
    out = []
    S = 400; M = 44; TOP = 112; LBL = 44; GAP = 22
    SHORT = {'a_clay': '黏土毛毡', 'b_paper': '纸艺低多边形', 'c_watercolor': '水彩手绘'}
    width = 2 * M + 2 * S + GAP
    height = TOP + 3 * (S + LBL + GAP) + 24
    for subject, sname in SUBJECTS:
        sheet = Image.new('RGB', (width, height), CREAM)
        d = ImageDraw.Draw(sheet)
        f_title = find_font(True, 40); f_sub = find_font(False, 20); f_lab = find_font(True, 21)
        d.text((M, 28), f'{sname} · 三风格对比（日 / 夜）', font=f_title, fill=INK)
        d.text((M, 80), '左列：日间 · 晨光暖调（奶油底）；右列：夜间 · 月光与萤火（靛蓝底）', font=f_sub, fill=MUTED)
        for row, (style, letter, sname_cn, _) in enumerate(STYLES):
            y0 = TOP + row * (S + LBL + GAP)
            for col, (time_, tname) in enumerate(TIMES):
                bg = CREAM_CARD if time_ == 'day' else NIGHT
                x = M + col * (S + GAP)
                rec = recs.get(f'{style}_{subject}_{time_}')
                d.rounded_rectangle([x - 6, y0 - 6, x + S + 6, y0 + S + LBL + 4], radius=18, fill=bg)
                if rec:
                    paste_tile(sheet, rec['png']['512'], S, (x, y0), bg=None)
                    label = f'{letter} · {SHORT[style]} ｜ ' + ('日间' if time_ == 'day' else '夜间')
                    draw_center(d, label, f_lab, x + S / 2, y0 + S + 11, INK if time_ == 'day' else NIGHT_INK)
                else:
                    draw_center(d, '(missing)', f_lab, x + S / 2, y0 + S / 2, MUTED)
            d.text((M - 34, y0 + 6), letter, font=find_font(True, 40), fill=INK)
        p = SHEETS / f'compare_{subject}.png'
        sheet.save(p, optimize=True); out.append(str(p))
    return out

def make_overview(records, recs):
    S = 280; GAP = 18; M = 44; TOP = 108; LBL = 36; HEAD = 40; PANEL_GAP = 34; LEFT = 84
    panel_w = LEFT + 3 * S + 2 * GAP + 16
    width = 2 * M + 2 * panel_w + PANEL_GAP
    height = TOP + HEAD + 32 + 3 * (S + LBL + GAP) + 20
    sheet = Image.new('RGB', (width, height), (246, 238, 220))
    d = ImageDraw.Draw(sheet)
    f_title = find_font(True, 40); f_sub = find_font(False, 20); f_head = find_font(True, 26); f_cn = find_font(True, 21); f_short = find_font(True, 16)
    SHORT = {'a_clay': '黏土毛毡', 'b_paper': '纸艺绘本', 'c_watercolor': '水彩手绘'}
    d.text((M, 24), '三套风格 · 全部样例总览（3 风格 × 3 资产 × 日/夜）', font=f_title, fill=INK)
    d.text((M, 76), '每格为 1024px 透明底渲染缩略图；左：日间（奶油纸底）；右：夜间（靛蓝底）', font=f_sub, fill=MUTED)
    for pi, (time_, tname) in enumerate(TIMES):
        bg = CREAM if time_ == 'day' else NIGHT
        ink = INK if time_ == 'day' else NIGHT_INK
        px = M + pi * (panel_w + PANEL_GAP)
        py = TOP
        d.rounded_rectangle([px - 8, py - 8, px + panel_w + 8, height - 20], radius=24, fill=bg)
        d.text((px + 18, py + 6), tname, font=f_head, fill=ink)
        for ci, (subject, sname) in enumerate(SUBJECTS):
            x = px + LEFT + ci * (S + GAP)
            draw_center(d, sname, f_cn, x + S / 2, py + HEAD + 2, ink)
        for ri, (style, letter, sname_cn, _) in enumerate(STYLES):
            y0 = py + HEAD + 34 + ri * (S + LBL + GAP)
            d.text((px + 18, y0 + S / 2 - 40), letter, font=find_font(True, 34), fill=ink)
            d.text((px + 18, y0 + S / 2 + 2), SHORT[style], font=f_short, fill=ink)
            for ci, (subject, sname) in enumerate(SUBJECTS):
                rec = recs.get(f'{style}_{subject}_{time_}')
                x = px + LEFT + ci * (S + GAP)
                if rec:
                    paste_tile(sheet, rec['png']['512'], S, (x, y0))
                else:
                    d.rectangle([x, y0, x + S, y0 + S], outline=MUTED, width=2)
    p = SHEETS / 'overview_day_night.png'
    sheet.save(p, optimize=True)
    return str(p), width, height

def write_manifest(records, sheets):
    data = {
        'generated_at': time.strftime('%Y-%m-%d %H:%M:%S %z'),
        'task': 'dev2-blender-samples-1',
        'blender': '4.5.17 LTS (/opt/blender-4.5.17/blender)',
        'engine': 'CYCLES CPU, OIDN denoise, film_transparent, 1024x1024 RGBA',
        'styles': {k: {'letter': l, 'name': n, 'desc': ds} for k, l, n, ds in STYLES},
        'subjects': {k: n for k, n in SUBJECTS},
        'times': {k: n for k, n in TIMES},
        'naming': '{style}_{subject}_{time}_{size}.png',
        'images': records,
        'sheets': sheets,
        'totals': {'images': len(records), 'render_seconds_sum': round(sum(r['render_seconds'] or 0 for r in records), 1)},
    }
    (OUT / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    return data

def write_html(records, sheets, overview):
    recs = by_key(records)
    reco = ''
    rp = OUT / 'reco.txt'
    if rp.exists():
        reco = rp.read_text(encoding='utf-8').strip()
    style_desc = {s[0]: s[3] for s in STYLES}
    style_title = {s[0]: f'风格 {s[1]} · {s[2]}' for s in STYLES}
    cards = []
    for style, letter, sname_cn, _ in STYLES:
        items = []
        for subject, subj_cn in SUBJECTS:
            for time_, tname in TIMES:
                rec = recs.get(f'{style}_{subject}_{time_}')
                if not rec:
                    continue
                cls = 'day' if time_ == 'day' else 'night'
                items.append(f'''<figure class="card {cls}">
  <a href="png/{style}/{rec['key']}_1024.png" target="_blank"><img src="png/{style}/{rec['key']}_1024.png" alt="{html.escape(subj_cn)} · {html.escape(tname)}" loading="lazy"></a>
  <figcaption><b>{html.escape(subj_cn)}</b><span>{html.escape(tname)}</span>
  <span class="sizes"><a href="png/{style}/{rec['key']}_1024.png">1024</a> · <a href="png/{style}/{rec['key']}_512.png">512</a> · <a href="png/{style}/{rec['key']}_256.png">256</a></span></figcaption>
</figure>''')
        cards.append(f'<section class="style"><h2>{html.escape(style_title[style])}</h2><p class="desc">{html.escape(style_desc[style])}</p><div class="grid">{"".join(items)}</div><p class="sheetlink">对比图：<a href="sheets/{style}_sheet.png">风格 {letter} 总览</a></p></section>')
    compare_links = ' · '.join(f'<a href="sheets/compare_{s}.png">{html.escape(cn)}对比</a>' for s, cn in SUBJECTS)
    reco_html = ''
    if reco:
        paras = [p.strip() for p in reco.split('\n\n') if p.strip()]
        reco_html = '<section class="reco"><h2>推荐与结论</h2>' + ''.join(f'<p>{html.escape(p).replace(chr(10), "<br>")}</p>' for p in paras) + '</section>'
    doc = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>游戏平台 · Blender 材质样例（A/B/C × 3 资产 × 日/夜）</title>
<style>
:root{{--paper:#FDF6E4;--card:#FFFBF0;--ink:#3A2A20;--muted:#7C6653;--berry:#B93B52;--forest:#2F6B4F;--honey:#E2A93B;--night:#221C3E;--nightcard:#2E2850;--nightink:#F8EBD2}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--paper);color:var(--ink);font-family:"Noto Serif SC","Songti SC",Georgia,"Microsoft YaHei",serif;line-height:1.65}}
.wrap{{max-width:1180px;margin:0 auto;padding:36px 24px 80px}}
header.top{{padding:30px 0 18px;border-bottom:2px dashed rgba(124,102,83,.35)}}
h1{{font-size:34px;margin:0 0 8px;letter-spacing:.5px}} .sub{{color:var(--muted);font-size:15px}}
.reco{{background:var(--card);border:1.5px solid rgba(124,102,83,.25);border-radius:18px;padding:20px 26px;margin:26px 0;box-shadow:0 6px 20px rgba(90,60,30,.08)}}
.reco h2{{margin:0 0 8px;font-size:23px;color:var(--forest)}} .reco p{{margin:8px 0;font-size:15.5px}}
section.style{{margin:38px 0 10px}} h2{{font-size:25px;margin:0 0 4px}} .desc{{color:var(--muted);margin:0 0 14px;font-size:14.5px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}}
.card{{margin:0;border-radius:16px;padding:12px 12px 10px;border:1.5px solid rgba(124,102,83,.22);box-shadow:0 4px 14px rgba(90,60,30,.07)}}
.card.day{{background:var(--card)}} .card.night{{background:var(--night);color:var(--nightink);border-color:rgba(248,235,210,.18)}}
.card img{{width:100%;height:auto;display:block;border-radius:10px}}
.card figcaption{{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;margin-top:8px;font-size:13.5px}}
.card figcaption b{{font-size:15px}} .card .sizes{{margin-left:auto;font-size:12.5px;opacity:.8}} .card a{{color:inherit}}
.card.night a{{color:#F3C56B}} .card.day a{{color:var(--forest)}}
.sheetlink{{font-size:14px;margin:10px 0 0}} .sheetlink a{{color:var(--berry)}}
.compare{{margin-top:40px}} .compare ul{{padding-left:18px}} .compare a{{color:var(--forest)}}
footer{{margin-top:50px;color:var(--muted);font-size:13px;border-top:1px dashed rgba(124,102,83,.35);padding-top:14px}}
@media (max-width:760px){{h1{{font-size:26px}}.wrap{{padding:20px 14px 60px}}}}
</style></head><body><div class="wrap">
<header class="top"><h1>游戏平台 · Blender 材质样例</h1>
<div class="sub">3 套风格（A 黏土/毛毡 · B 纸艺低多边形 · C 水彩手绘 3D）× 3 资产（小狐狸阿栗 · 蘑菇林 · 五子棋图标）× 日/夜 · Blender 4.5.17 LTS · Cycles CPU · 1024px 透明底（512/256 下采样）</div></header>
{reco_html}
{''.join(cards)}
<section class="compare"><h2>横向对比与总览</h2>
<p><a href="sheets/overview_day_night.png">全部样例总览（日/夜两块）</a> · {compare_links}</p>
<ul><li><a href="sheets/overview_day_night.png">overview_day_night.png</a></li>
<li><a href="sheets/a_clay_sheet.png">a_clay_sheet.png</a> · <a href="sheets/b_paper_sheet.png">b_paper_sheet.png</a> · <a href="sheets/c_watercolor_sheet.png">c_watercolor_sheet.png</a></li>
<li><a href="../manifest.json">manifest.json</a> · <a href="../REPORT.md">REPORT.md</a></li></ul></section>
<footer>dev2 · 无影灵构工作站 · Blender 4.5.17 LTS / Cycles CPU · 素材为程序化建模渲染，可直接复现（脚本见 assets-src/blender/）· 仅样例，未改游戏代码。</footer>
</div></body></html>'''
    PREVIEW.mkdir(parents=True, exist_ok=True)
    (PREVIEW / 'index.html').write_text(doc, encoding='utf-8')
    return str(PREVIEW / 'index.html')

def main():
    for d in [PNG, SHEETS, PREVIEW]:
        d.mkdir(parents=True, exist_ok=True)
    records = process_images()
    recs = by_key(records)
    sheets = []
    for style, letter, name, desc in STYLES:
        if any(r['style'] == style for r in records):
            sheets.append(make_style_sheet(style, (style, letter, name, desc), records, recs))
    sheets += make_compare_sheets(records, recs)
    overview, ow, oh = make_overview(records, recs)
    sheets.append(overview)
    manifest = write_manifest(records, sheets)
    index = write_html(records, sheets, overview)
    print('PACKAGED', len(records), 'images; sheets=', len(sheets), 'overview=', ow, 'x', oh)
    print('INDEX', index)
    print('MANIFEST', OUT / 'manifest.json')
    miss = [f'{s}_{sub}_{t}' for s, _, _, _ in STYLES for sub, _ in SUBJECTS for t, _ in TIMES if f'{s}_{sub}_{t}' not in recs]
    print('MISSING', miss)

if __name__ == '__main__':
    main()