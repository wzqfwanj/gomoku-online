#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch3 E1 (Lead): postprocess bg_home/bg_gomoku + downscales + verify."""
import os, sys, json, time
sys.path.insert(0, '/root/game-art/blender')
from PIL import Image
import numpy as np

def make_day_sky(w, h):
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    c0 = np.array([255, 250, 240], dtype=np.float32) / 255.0
    c1 = np.array([254, 240, 214], dtype=np.float32) / 255.0
    c2 = np.array([250, 222, 184], dtype=np.float32) / 255.0
    t1 = np.clip(yy / 0.55, 0, 1); t2 = np.clip((yy - 0.55) / 0.45, 0, 1)
    col = c0 * (1 - t1) + c1 * t1; col = col * (1 - t2) + c2 * t2
    col = np.broadcast_to(col, (h, w, 3)).copy()
    xs = np.arange(w, dtype=np.float32)[None, :]; ys = np.arange(h, dtype=np.float32)[:, None]
    cx, cy = 0.715 * w, 0.165 * h; rr = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / (0.40 * h)
    glow = np.exp(-(rr ** 2) * 2.2)[..., None] * np.array([0.10, 0.085, 0.035], dtype=np.float32)
    col = np.clip(col + glow, 0, 1)
    rng = np.random.default_rng(20261218)
    grain = rng.normal(0, 1, (h, w, 1)).astype(np.float32)
    col = np.clip(col * (1.0 + 0.018 * grain), 0, 1)
    return col

def composite_day(raw_path, out_path):
    im = Image.open(raw_path).convert('RGBA'); arr = np.asarray(im, dtype=np.float32) / 255.0
    h, w = arr.shape[:2]; sky = make_day_sky(w, h); a = arr[..., 3:4]
    rgb = arr[..., :3] * a + sky * (1 - a)
    out = np.concatenate([np.clip(rgb, 0, 1), np.ones((h, w, 1), dtype=np.float32)], axis=2)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA').save(out_path, 'PNG', optimize=True)

import style_c_watercolor as C

ROOT = '/root/game-art'; WORK = ROOT + '/work/g2_b3_bg'
FINAL = ROOT + '/out/final/c_watercolor/backgrounds'; SIZES = ROOT + '/out/final/c_watercolor/sizes/backgrounds'
os.makedirs(FINAL, exist_ok=True); os.makedirs(SIZES, exist_ok=True)

def main():
    C.POST_CFG['bg'] = dict(edge=0.0, tooth=0.020, wash=0.014, fringe=0.0, bloom=0.68, sat=1.08, edge_tint_d=(0.84, 0.78, 0.72), edge_tint_n=(0.64, 0.67, 0.91))
    timings = {}; verify = {}
    for which in ('home', 'gomoku'):
        for tm in ('day', 'night'):
            raw = f'{WORK}/bg_{which}_{tm}_raw.png'; out = f'{FINAL}/bg_{which}_{tm}.png'
            t0 = time.time()
            if tm == 'day':
                tmp = f'{WORK}/bg_{which}_day_pp.png'; C.postprocess(raw, tmp, 'bg', 'day', verbose=False); composite_day(tmp, out)
            else:
                C.postprocess(raw, out, 'bg', tm, verbose=False)
            ps = time.time() - t0
            im = Image.open(out); arr = np.asarray(im)
            verify[f'bg_{which}_{tm}'] = {'size': list(im.size), 'mode': im.mode, 'alpha_min': int(arr[..., 3].min()), 'alpha_max': int(arr[..., 3].max()),
                                           'mean_lum': round(float((arr[..., :3].astype(np.float32) / 255.0 @ np.array([0.299, 0.587, 0.114], dtype=np.float32)).mean()), 3),
                                           'bytes': os.path.getsize(out)}
            for (sw, sh) in ((800, 500), (400, 250)):
                im.resize((sw, sh), Image.LANCZOS).save(f'{SIZES}/bg_{which}_{tm}_{sw}x{sh}.png', 'PNG', optimize=True)
            timings[f'bg_{which}_{tm}'] = {'post_seconds': round(ps, 2)}
            print('POST bg', which, tm, '%.2fs' % ps, im.size, im.mode, 'alpha', int(arr[..., 3].min()), int(arr[..., 3].max()))
    rp = f'{WORK}/render_times.json'
    if os.path.exists(rp):
        rt = json.load(open(rp))
        for k, v in rt.items():
            timings.setdefault(k, {}).update(v if isinstance(v, dict) else {'render_seconds': v})
            if isinstance(v, (int, float)):
                timings[k]['total_seconds'] = round(v + timings[k].get('post_seconds', 0), 2)
    json.dump(timings, open(f'{WORK}/timings.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(verify, open(f'{WORK}/verify.json', 'w'), ensure_ascii=False, indent=1)
    print('BG_POST_DONE', json.dumps(verify, ensure_ascii=False))

if __name__ == '__main__':
    main()
