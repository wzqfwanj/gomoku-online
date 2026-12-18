#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch2 C gomoku post: board plate postprocess + exact grid overlay + verify + stones post + sizes."""
import os, sys, json, time, math, hashlib
sys.path.insert(0, '/root/game-art/blender')
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import style_c_watercolor as C

ROOT = '/root/game-art'; WORK = ROOT + '/work/g2_gomoku'; FINAL = ROOT + '/out/final/c_watercolor/gomoku'; SIZES = ROOT + '/out/final/c_watercolor/sizes/gomoku'
os.makedirs(FINAL, exist_ok=True); os.makedirs(SIZES, exist_ok=True)
TIMES = ['day', 'night']; COLORS = ['black', 'white']
M = 0.065 * 1024.0            # 66.56 px
STEP = (1024.0 - 2 * M) / 14.0  # 63.6342857 px
LINE_W = 2.6
STARS = [(4, 4), (4, 12), (12, 4), (12, 12), (7, 7)]

def grid_xy(i, j):
    return M + i * STEP, M + j * STEP

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    return h.hexdigest()

def make_overlay(night):
    """Return RGBA overlay at 1024 (drawn at 4x supersampling)."""
    S = 4
    W = 1024 * S
    layer = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ink = (110, 69, 43) if not night else (244, 212, 142)
    alpha = 222 if not night else 238
    # soft glow layer for night
    if night:
        glow = Image.new('RGBA', (W, W), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        for i in range(15):
            x = (M + i * STEP) * S; y = (M + i * STEP) * S
            gd.line([(x, M * S), (x, (1024 - M) * S)], fill=(255, 214, 140, 46), width=int(7.0 * S))
            gd.line([(M * S, y), ((1024 - M) * S, y)], fill=(255, 214, 140, 46), width=int(7.0 * S))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=2.2 * S))
        layer = Image.alpha_composite(layer, glow); d = ImageDraw.Draw(layer)
    # wobbly grid lines: 15 vertical + 15 horizontal, endpoints exactly at outer intersections
    rng = np.random.default_rng(20261218 + (5 if night else 3))
    for i in range(15):
        x0 = M + i * STEP; y0 = M + i * STEP
        pts = []
        for y in np.linspace(M, 1024 - M, 90):
            t = (y - M) / (1024 - 2 * M)
            wob = 0.30 * math.sin(i * 1.37 + t * 5.2 + 0.4) + 0.15 * math.sin(i * 2.3 + t * 11.0 + 1.1)
            pts.append(((x0 + wob) * S, y * S))
        d.line(pts, fill=ink + (alpha,), width=max(1, int(round(LINE_W * S))), joint='curve')
        pts = []
        for x in np.linspace(M, 1024 - M, 90):
            t = (x - M) / (1024 - 2 * M)
            wob = 0.30 * math.sin(i * 1.91 + t * 5.0 + 2.0) + 0.15 * math.sin(i * 2.7 + t * 10.4 + 0.3)
            pts.append((x * S, (y0 + wob) * S))
        d.line(pts, fill=ink + (alpha,), width=max(1, int(round(LINE_W * S))), joint='curve')
    # 5 star points
    for (i, j) in STARS:
        cx, cy = grid_xy(i, j)
        r = 5.6 * S
        d.ellipse([cx * S - r, cy * S - r, cx * S + r, cy * S + r], fill=ink + (252,))
        if night:
            r2 = 8.5 * S
            d.ellipse([cx * S - r2, cy * S - r2, cx * S + r2, cy * S + r2], outline=(255, 222, 150, 90), width=int(1.2 * S))
    # decorative frame border at inset 34px, radius 26px (well outside grid at 66.56px)
    ins = 34 * S; rad = 26 * S; bw = int(round(2.0 * S))
    col = ink + ((150 if not night else 175),)
    d.rounded_rectangle([ins, ins, W - ins, W - ins], radius=rad, outline=col, width=bw)
    ins2 = 40 * S; rad2 = 21 * S
    d.rounded_rectangle([ins2, ins2, W - ins2, W - ins2], radius=rad2, outline=ink + ((70 if not night else 90),), width=max(1, int(1.0 * S)))
    # tiny corner dots at frame corners
    for (cx, cy) in [(48, 48), (48, 976), (976, 48), (976, 976)]:
        rr = 3.4 * S
        d.ellipse([cx * S - rr, cy * S - rr, cx * S + rr, cy * S + rr], fill=ink + ((190 if not night else 230),))
    out = layer.resize((1024, 1024), Image.LANCZOS)
    return out

def overlay_board(plate_path, out_path, night, blank_path):
    plate = Image.open(plate_path).convert('RGBA')
    plate.save(blank_path, 'PNG', optimize=True)
    ov = make_overlay(night)
    out = Image.alpha_composite(plate, ov).convert('RGBA')
    out.save(out_path, 'PNG', optimize=True)
    return out

def verify_grid(path, night, tag):
    im = Image.open(path).convert('RGB'); a = np.asarray(im, dtype=np.float32) / 255.0
    lum = a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    # local background along each line direction: use median over a horizontal/vertical window away from line
    devs_v, devs_h = [], []
    rows = np.arange(int(M + 45), int(1024 - M - 45))
    cols = np.arange(int(M + 45), int(1024 - M - 45))
    for i in range(15):
        ex = M + i * STEP
        xs = np.arange(int(ex - 8), int(ex + 9))
        sub = lum[np.ix_(rows, xs)]  # rows x cols
        bg = np.median(sub, axis=1, keepdims=True)
        strength = np.maximum(0.0, (bg - sub) if not night else (sub - bg))
        prof = strength.mean(axis=0)
        prof = prof - np.percentile(prof, 30)
        k = int(np.argmax(prof)); lo = max(0, k - 3); hi = min(len(prof), k + 4)
        w = np.clip(prof[lo:hi], 0, None); idx = xs[lo:hi]
        c = float((w * idx).sum() / max(w.sum(), 1e-6))
        devs_v.append(c - ex)
    for j in range(15):
        ey = M + j * STEP
        ys = np.arange(int(ey - 8), int(ey + 9))
        sub = lum[np.ix_(ys, cols)]
        bg = np.median(sub, axis=0, keepdims=True)
        strength = np.maximum(0.0, (bg - sub) if not night else (sub - bg))
        prof = strength.mean(axis=1)
        prof = prof - np.percentile(prof, 30)
        k = int(np.argmax(prof)); lo = max(0, k - 3); hi = min(len(prof), k + 4)
        w = np.clip(prof[lo:hi], 0, None); idx = ys[lo:hi]
        c = float((w * idx).sum() / max(w.sum(), 1e-6))
        devs_h.append(c - ey)
    res = {'tag': tag, 'size': [1024, 1024], 'margin_px': round(M, 4), 'step_px': round(STEP, 6),
           'line_width_px': LINE_W, 'expected_first_px': round(M, 3), 'expected_last_px': round(1024 - M, 3),
           'vline_centers': [round(M + i * STEP, 3) for i in range(15)],
           'max_abs_dev_px': round(max(max(abs(d) for d in devs_v), max(abs(d) for d in devs_h)), 3),
           'mean_abs_dev_px': round(float(np.mean(np.abs(devs_v + devs_h))), 3),
           'devs_v': [round(d, 3) for d in devs_v], 'devs_h': [round(d, 3) for d in devs_h]}
    return res

def stone_stats(path):
    im = Image.open(path).convert('RGBA'); arr = np.asarray(im); al = arr[..., 3]
    ys, xs = np.where(al > 16); w, h = im.size
    return {'size': [w, h], 'mode': Image.open(path).mode,
            'bbox_alpha16': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
            'diameter_pct_x': round((xs.max() - xs.min() + 1) / w * 100, 2), 'diameter_pct_y': round((ys.max() - ys.min() + 1) / h * 100, 2),
            'center_offset_px': [round((xs.min() + xs.max()) / 2 - w / 2, 2), round((ys.min() + ys.max()) / 2 - h / 2, 2)],
            'corner_alpha': [int(al[0, 0]), int(al[0, -1]), int(al[-1, 0]), int(al[-1, -1])],
            'transparent_frac': round(float((al < 8).mean()), 4)}

def main():
    C.POST_CFG['board'] = dict(edge=0.28, tooth=0.034, wash=0.026, fringe=0.0, bloom=0.86, sat=1.08, edge_tint_d=(0.84, 0.78, 0.72), edge_tint_n=(0.64, 0.67, 0.91))
    C.POST_CFG['stone'] = dict(edge=0.40, tooth=0.034, wash=0.026, fringe=0.04, bloom=0.25, sat=1.06, edge_tint_d=(0.84, 0.78, 0.72), edge_tint_n=(0.64, 0.67, 0.91))
    timings = {}; verify = {'grid': [], 'stones': {}, 'boards': {}}
    for tm in TIMES:
        night = (tm == 'night')
        # --- board ---
        raw = f'{WORK}/board_{tm}_raw.png'
        pp = f'{WORK}/board_{tm}_pp.png'
        t0 = time.time(); st = C.postprocess(raw, pp, 'board', tm, verbose=False); ps = time.time() - t0
        board = f'{FINAL}/gomoku_board_{tm}.png'; blank = f'{FINAL}/gomoku_board_blank_{tm}.png'
        out = overlay_board(pp, board, night, blank)
        gv = verify_grid(board, night, f'gomoku_board_{tm}')
        verify['grid'].append(gv)
        arr = np.asarray(out); verify['boards'][f'gomoku_board_{tm}'] = {'size': list(out.size), 'mode': 'RGBA', 'alpha_min': int(arr[..., 3].min()), 'alpha_max': int(arr[..., 3].max()), 'bytes': os.path.getsize(board), 'sha256': sha(board)}
        verify['boards'][f'gomoku_board_blank_{tm}'] = {'size': list(Image.open(blank).size), 'mode': Image.open(blank).mode, 'bytes': os.path.getsize(blank), 'sha256': sha(blank)}
        for s in (512, 256):
            out.resize((s, s), Image.LANCZOS).save(f'{SIZES}/gomoku_board_{tm}_{s}.png', 'PNG', optimize=True)
            Image.open(blank).convert('RGBA').resize((s, s), Image.LANCZOS).save(f'{SIZES}/gomoku_board_blank_{tm}_{s}.png', 'PNG', optimize=True)
        timings[f'gomoku_board_{tm}'] = {'post_seconds': round(ps, 2)}
        print('BOARD', tm, 'post %.2fs' % ps, 'dev max %.2fpx' % gv['max_abs_dev_px'], 'mean %.2fpx' % gv['mean_abs_dev_px'])
        # --- stones ---
        for color in COLORS:
            raw = f'{WORK}/stone_{color}_{tm}_raw.png'; out = f'{FINAL}/gomoku_stone_{color}_{tm}.png'
            t0 = time.time(); C.postprocess(raw, out, 'stone', tm, verbose=False); ps = time.time() - t0
            stt = stone_stats(out); verify['stones'][f'gomoku_stone_{color}_{tm}'] = stt
            timings[f'gomoku_stone_{color}_{tm}'] = {'post_seconds': round(ps, 2)}
            for s in (128, 64):
                Image.open(out).convert('RGBA').resize((s, s), Image.LANCZOS).save(f'{SIZES}/gomoku_stone_{color}_{tm}_{s}.png', 'PNG', optimize=True)
            print('STONE', color, tm, 'post %.2fs' % ps, stt)
    grid = {'margin_px': round(M, 4), 'spacing_px': round(STEP, 6), 'line_width_px': LINE_W, 'stars_idx_0based': STARS,
            'formula': 'x_i = 66.56 + i * 63.6342857, i=0..14 (y same); 1024 = 2*66.56 + 14*63.6342857',
            'stars_px': [{'i': i, 'j': j, 'x': round(M + i * STEP, 3), 'y': round(M + j * STEP, 3)} for (i, j) in STARS],
            'note': 'grid lines/star points drawn in venv overlay at exact pixel coords (wobble <=0.6px); blank plates also delivered for CSS Canvas grid fallback.'}
    json.dump(grid, open(f'{WORK}/grid.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(verify, open(f'{WORK}/verify.json', 'w'), ensure_ascii=False, indent=1)
    # merge timings with render timings if present
    tp = f'{WORK}/render_times.json'
    if os.path.exists(tp):
        rt = json.load(open(tp))
        for k, v in rt.items():
            timings.setdefault(k, {}).update(v if isinstance(v, dict) else {'render_seconds': v})
    json.dump(timings, open(f'{WORK}/timings.json', 'w'), ensure_ascii=False, indent=1)
    print('GG_POST_DONE', json.dumps(verify['grid'], ensure_ascii=False))

if __name__ == '__main__':
    main()
