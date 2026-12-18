#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch3 E3 - Style C watercolor 3D - A-Li the little fox: char_fox_{day,night} + favicon_fox.

Reuses G0 `style_c_watercolor.build_fox` (fox on mossy slope with storybook, mushrooms, flowers,
ferns, butterflies/fireflies/moon/stars) with a tighter 1024x896 portrait framing; the two outer
ferns and outermost grass tufts are pulled inward so the subject fills the 8:7 frame at ~84% height
with ~8-10% margins. Day/night share the same camera & geometry (only palette/lights/accents differ).

Usage (Blender 4.5.17 LTS, Cycles CPU only):
  blender -b --factory-startup --python style_c_g2_fox.py -- --refit
  ... --mode preview --times day,night --res 512x448 --samples 24 --tag t1
  ... --mode final --times day,night --res 1024x896 --samples 72
  ... --avatar --samples 48                      (640x640 fox bust for favicon)
  /home/ai_infra/venv/bin/python style_c_g2_fox.py --favicon    (compose 512 opaque badge)
  /home/ai_infra/venv/bin/python style_c_g2_fox.py --sizes      (512x448/256x224 + favicon 256/192/64)
  /home/ai_infra/venv/bin/python style_c_g2_fox.py --verify     (QA stats + contact sheet)
"""
import os
import sys
import time
import json
import math
import random
import argparse

ROOT = '/root/game-art'
WORK = os.path.join(ROOT, 'work/g2_b3_fox')
PREVIEW_DIR = os.path.join(WORK, 'preview')
CHECK_DIR = os.path.join(WORK, 'check')
CHAR_DIR = os.path.join(ROOT, 'out/final/c_watercolor/characters')
FAV_DIR = os.path.join(ROOT, 'out/final/c_watercolor/favicon')
SIZES_CHAR = os.path.join(ROOT, 'out/final/c_watercolor/sizes/characters')
SIZES_FAV = os.path.join(ROOT, 'out/final/c_watercolor/sizes/favicon')
BLEND_DIR = os.path.join(ROOT, 'out/blend')
VENV_PY = '/home/ai_infra/venv/bin/python'
SCRIPT = os.path.join(ROOT, 'blender/style_c_g2_fox.py')
SEED = 20261218
THREADS = 8

sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C

HAS_BPY = False
try:
    import bpy
    from mathutils import Vector, Quaternion
    HAS_BPY = True
except Exception:
    pass

# ---------------------------------------------------------------------------
#  Framing
# ---------------------------------------------------------------------------
TARGET = (0.10, 0.0, 1.30)
OFFSET = (0.22, -1.0, 0.30)
DIST = 14.0
ORTHO0 = 5.2
TARGET_W = 0.845      # max bbox width / W
TARGET_H = 0.830      # target bbox height / H  (-> top/bottom margin ~8.5%)
FRAME_W, FRAME_H = 1024, 896


def base_fr(ortho=ORTHO0):
    off = Vector(OFFSET).normalized()
    t = Vector(TARGET)
    loc = t + off * DIST
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=float(ortho), dist=DIST,
                target=list(TARGET), offset=list(OFFSET))


def refine_framing(fr, bbs, W, H, tw=TARGET_W, th=TARGET_H):
    x0 = min(b[0] for b in bbs); y0 = min(b[1] for b in bbs)
    x1 = max(b[2] for b in bbs); y1 = max(b[3] for b in bbs)
    cx = (x0 + x1) / 2.0; cy = (y0 + y1) / 2.0
    wpp = fr['ortho'] / float(W)
    q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0)); up = q @ Vector((0, 1, 0))
    loc = Vector(fr['loc']) + right * ((cx - W / 2.0) * wpp) + up * ((cy - H / 2.0) * wpp)
    bw = (x1 - x0) / float(W); bh = (y1 - y0) / float(H)
    new_o = max(fr['ortho'] * bw / tw, fr['ortho'] * bh / th)
    out = dict(fr)
    out['loc'] = list(loc)
    out['ortho'] = float(new_o)
    return out


def framing_path():
    return os.path.join(WORK, 'framing.json')


def load_framing(force=False):
    os.makedirs(WORK, exist_ok=True)
    fp = framing_path()
    if os.path.exists(fp) and not force:
        try:
            d = json.load(open(fp))
            if d.get('version') == 2:
                return d['frame']
        except Exception:
            pass
    raise RuntimeError('framing.json missing - run with --refit first')


def compute_framing():
    """Iteratively fit the CORE (fox + base) alpha bbox to the 1024x896 frame.
    Frame-relative accents (butterflies / moon / stars / fireflies) are stripped for measuring
    and re-placed afterwards inside the core bbox, so margins are fully controlled by the core."""
    os.makedirs(WORK, exist_ok=True)
    fr = base_fr(ORTHO0)
    W, H = 320, 280
    log = []
    for it in range(4):
        build_scene(fr, W, H, 8, 'day', accents=False)
        p = os.path.join(WORK, '_frame_day.png')
        render_to(p, W, H, 8)
        bb = C.measure_bbox(p, 0.03)
        if bb is None:
            raise RuntimeError('framing render empty')
        fr2 = refine_framing(fr, [bb], W, H)
        log.append({'it': it, 'bbox': list(bb),
                    'w': round((bb[2] - bb[0]) / W, 4), 'h': round((bb[3] - bb[1]) / H, 4),
                    'ortho_in': round(fr['ortho'], 4), 'ortho_out': round(fr2['ortho'], 4)})
        print('FRAME it=%d core w=%.3f h=%.3f ortho %.3f->%.3f' % (
            it, (bb[2] - bb[0]) / W, (bb[3] - bb[1]) / H, fr['ortho'], fr2['ortho']), flush=True)
        fr = fr2
    # final measure at 512x448 for precision (day + night, no accents)
    W2, H2 = 512, 448
    for tm in ('day', 'night'):
        build_scene(fr, W2, H2, 10, tm, accents=False)
        p = os.path.join(WORK, '_frame_%s.png' % tm)
        render_to(p, W2, H2, 10)
        bb = C.measure_bbox(p, 0.03)
        log.append({'final_%s' % tm: list(bb), 'wfrac': round((bb[2] - bb[0]) / W2, 4),
                    'hfrac': round((bb[3] - bb[1]) / H2, 4)})
        print('FRAME_FINAL %s bbox=%s w=%.3f h=%.3f' % (tm, bb, (bb[2] - bb[0]) / W2, (bb[3] - bb[1]) / H2), flush=True)
    json.dump({'version': 2, 'frame': fr, 'log': log, 'target': [TARGET_W, TARGET_H]},
              open(framing_path(), 'w'), indent=1)
    return fr


def fworld(fr, u, vt, W, H, frac=0.0):
    """World position for a normalised frame coord: u from left, vt from TOP (pixel fractions of W/H)."""
    q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0)); up = q @ Vector((0, 1, 0)); fwd = q @ Vector((0, 0, -1))
    loc = Vector(fr['loc'])
    return loc + right * ((u - 0.5) * fr['ortho']) + up * ((0.5 - vt) * (float(H) / W) * fr['ortho']) + fwd * (fr['dist'] + frac)


def strip_default_accents(tm):
    """Remove the G0 square-frame-relative accents (re-placed by add_accents for our 8:7 frame)."""
    for ob in list(bpy.data.objects):
        nm = ob.name
        bad = False
        if tm == 'day':
            bad = nm.startswith('bfly_')
        else:
            bad = nm.startswith('firefly_') or nm == 'fx_moon' or nm.startswith('fx_warm_')
        if bad:
            bpy.data.objects.remove(ob, do_unlink=True)


def add_accents(fr, W, H, tm):
    """Day: two butterflies upper-left/upper-right. Night: crescent moon + stars + fireflies + warm lights.
    All centres are kept inside u 0.115..0.885 / vt 0.125..0.885 so they never widen the core bbox."""
    rng = random.Random(SEED + 33)
    if tm == 'day':
        mm_bfly = dict(wing_a=C.MATS['fx_bfly_a'], wing_b=C.MATS['fx_bfly_b'],
                       dot=C.MATS['fx_bfly_dot'], body=C.MATS['fx_bfly_body'])
        mm_bfly2 = dict(wing_a=C.MATS['fx_bfly2_a'], wing_b=C.MATS['fx_bfly2_b'],
                        dot=C.MATS['fx_bfly_dot'], body=C.MATS['fx_bfly_body'])
        C.make_butterfly('acc_a', tuple(fworld(fr, 0.195, 0.185, W, H, frac=-0.8)), 1.18, mm_bfly, rng, rot_z=0.28)
        C.make_butterfly('acc_b', tuple(fworld(fr, 0.815, 0.205, W, H, frac=-0.6)), 0.94, mm_bfly2, rng, rot_z=-0.34)
    else:
        moon_m = C.wc_mat('acc_moon', *C.auto_tri('#FFE5A8', dk=0.80, ltv=0.25, sat_l=0.7),
                          rough=0.9, spec=0.05, mottle_scale=3.2, edge_fac=0.5, bump=0.05,
                          emission=0.98, emit_from='final', grain=0.15)
        C.make_crescent('acc_moon', tuple(fworld(fr, 0.850, 0.158, W, H, frac=-1.3)), fr['ortho'] * 0.034, moon_m,
                        spin=0.36, thickness=0.055, r_ratio=0.84, d_ratio=0.34)
        star_m = C.emission_mat('acc_star', '#FFE5A8', 2.0)
        star_m2 = C.emission_mat('acc_star2', '#FFF0C8', 1.7)
        for i, (u, vt, f) in enumerate(((0.165, 0.135, 0.95), (0.30, 0.125, 0.78), (0.205, 0.315, 0.85),
                                        (0.735, 0.118, 0.90), (0.872, 0.300, 0.82), (0.675, 0.128, 0.72),
                                        (0.115, 0.205, 0.62), (0.895, 0.205, 0.60))):
            C.make_firefly('acc_star_%d' % i, tuple(fworld(fr, u, vt, W, H, frac=-1.0)), fr['ortho'] * 0.0058 * f,
                           star_m if i % 3 else star_m2)
        ff_core = C.emission_mat('acc_ff_core', '#FFE08A', 4.2)
        ff_core2 = C.emission_mat('acc_ff_core2', '#FFD078', 2.9)
        ff_specs = [(0.125, 0.375, 0.0088, 0), (0.155, 0.455, 0.0062, 1), (0.118, 0.555, 0.0090, 0), (0.150, 0.660, 0.0064, 1),
                    (0.135, 0.755, 0.0078, 0), (0.875, 0.385, 0.0084, 0), (0.845, 0.470, 0.0060, 1), (0.880, 0.570, 0.0088, 0),
                    (0.860, 0.680, 0.0064, 1), (0.875, 0.775, 0.0074, 0), (0.330, 0.860, 0.0062, 1), (0.680, 0.865, 0.0068, 0),
                    (0.520, 0.200, 0.0056, 1), (0.245, 0.700, 0.0060, 0), (0.765, 0.690, 0.0062, 1)]
        for i, (u, vt, rr, which) in enumerate(ff_specs):
            p = fworld(fr, u, vt, W, H, frac=(-1.15 if i % 2 == 0 else -0.85))
            C.make_firefly('acc_ff_%d' % i, tuple(p), fr['ortho'] * rr, ff_core if which == 0 else ff_core2)
        C.point_light('acc_warm_book', tuple(fworld(fr, 0.50, 0.66, W, H, frac=-0.95)), 1.15, '#FFD98A', radius=0.38)
        C.point_light('acc_warm_left', tuple(fworld(fr, 0.14, 0.55, W, H, frac=-1.4)), 0.95, '#FFD98A', radius=0.30)
        C.point_light('acc_warm_right', tuple(fworld(fr, 0.86, 0.50, W, H, frac=-1.4)), 0.90, '#FFD98A', radius=0.30)


# ---------------------------------------------------------------------------
#  Scene (reuse G0 fox; trim outer base elements)
# ---------------------------------------------------------------------------
def trim_scene():
    """Pull the two outer ferns and outermost grass tufts inward so the base is ~4.0 world wide."""
    for tag, dx, dy, sc in (('a', 0.34, 0.02, 0.84), ('b', -0.34, 0.02, 0.84)):
        root = bpy.data.objects.get('fern_fx_' + tag)
        if root is not None:
            root.location.x += dx
            root.location.y += dy
            root.scale = (root.scale[0] * sc, root.scale[1] * sc, root.scale[2] * sc)
    gdx = {0: 0.44, 1: 0.24, 5: -0.44, 10: 0.28, 12: 0.28, 13: -0.26, 14: -0.22}
    for ob in bpy.data.objects:
        nm = ob.name
        if nm.startswith('grass_fx_'):
            parts = nm.split('_')
            try:
                i = int(parts[2])
            except Exception:
                continue
            if i in gdx:
                ob.location.x += gdx[i]


def build_scene(fr, res, res_y, samples, tm, trim=True, accents=True):
    C.purge_scene()
    C.configure_render(res, samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.image_settings.color_mode = 'RGBA'
    C.NIGHT = (tm == 'night')
    C.TIME = tm
    C.apply_camera(fr)
    C.build_fox(fr)
    if trim:
        trim_scene()
    strip_default_accents(tm)
    if accents:
        add_accents(fr, res, res_y, tm)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    sc.render.resolution_x = res
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    return sc


def render_to(path, res, res_y, samples):
    sc = bpy.context.scene
    sc.render.resolution_x = res
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def proj(fr, P, W, H):
    q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0)); up = q @ Vector((0, 1, 0))
    d = Vector(P) - Vector(fr['loc'])
    return ((0.5 + d.dot(right) / fr['ortho']) * W, (0.5 - d.dot(up) / fr['ortho']) * H)


def merge_json(path, update):
    data = {}
    if os.path.exists(path):
        try:
            data = json.load(open(path))
        except Exception:
            data = {}
    data.update(update)
    json.dump(data, open(path, 'w'), indent=1, ensure_ascii=False)
    return data


def run_char(tm, fr, mode, res, res_y, samples, tag=''):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    key = 'char_fox_%s' % tm
    build_scene(fr, res, res_y, samples, tm, trim=True)
    if mode == 'preview':
        raw = os.path.join(PREVIEW_DIR, '_raw_%s%s.png' % (key, tag))
        out = os.path.join(PREVIEW_DIR, '%s%s.png' % (key, tag))
        blend = None
    else:
        raw = os.path.join(WORK, 'raw_%s.png' % key)
        out = os.path.join(CHAR_DIR, '%s.png' % key)
        blend = os.path.join(BLEND_DIR, 'g2_%s.blend' % key)
        os.makedirs(CHAR_DIR, exist_ok=True)
        os.makedirs(BLEND_DIR, exist_ok=True)
    if blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    t0 = time.time()
    render_to(raw, res, res_y, samples)
    render_s = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)
    t1 = time.time()
    stats, log = C.run_post(raw, out, 'fox', tm, check_dir=(CHECK_DIR if mode == 'final' else None))
    post_s = time.time() - t1
    if stats is None:
        print('POST_LOG_TAIL', log[-1200:])
    else:
        print('POST_STATS ' + json.dumps(stats, ensure_ascii=False), flush=True)
    total = render_s + post_s
    print('DONE %s render=%.2fs post=%.2fs total=%.2fs -> %s' % (key, render_s, post_s, total, out), flush=True)
    det = {'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2), 'total_seconds': round(total, 2),
           'resolution': [res, res_y], 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
           'view_transform': 'Standard', 'denoiser': 'OPENIMAGEDENOISE', 'raw': raw, 'output': out,
           'blend': blend, 'stats': stats, 'mode': mode}
    return key, total, det


# ---------------------------------------------------------------------------
#  Avatar bust render (for favicon_fox) - fox only on transparent, 640x640
# ---------------------------------------------------------------------------
AV_TARGET = (0.06, 0.0, 1.90)
AV_OFFSET = (0.05, -1.0, 0.085)
AV_ORTHO = 3.15
AV_DIST = 12.0
AV_RES = 640
KEEP_PREFIX = ('fox_', 'book_', 'ear_')


def avatar_fr():
    off = Vector(AV_OFFSET).normalized()
    t = Vector(AV_TARGET)
    loc = t + off * AV_DIST
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=AV_ORTHO, dist=AV_DIST,
                target=list(AV_TARGET), offset=list(AV_OFFSET))


def build_avatar_scene(fr, res, samples):
    C.purge_scene()
    C.configure_render(res, samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    C.NIGHT = False
    C.TIME = 'day'
    C.apply_camera(fr)
    old_fp = C.frame_point
    C.frame_point = lambda fr_, u, v, frac=0.0: (0.0, 80.0, -80.0)   # no butterflies for the bust
    try:
        C.build_fox(fr)
    finally:
        C.frame_point = old_fp
    # keep only the fox + book + ears (drop ground, mushrooms, flowers, grass, ferns, pebbles)
    for ob in list(bpy.data.objects):
        if ob.type in ('LIGHT', 'CAMERA'):
            continue
        if ob.name.startswith(KEEP_PREFIX):
            continue
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    return sc


def run_avatar(mode, res, samples):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    key = 'favicon'
    fr = avatar_fr()
    build_avatar_scene(fr, res, samples)
    raw = os.path.join(WORK, 'raw_favicon.png')
    post = os.path.join(WORK, 'favicon_post.png')
    blend = os.path.join(BLEND_DIR, 'g2_favicon_fox.blend')
    if mode == 'final':
        os.makedirs(BLEND_DIR, exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    t0 = time.time()
    render_to(raw, res, res, samples)
    render_s = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)
    t1 = time.time()
    stats, log = C.run_post(raw, post, 'fox', 'day')
    post_s = time.time() - t1
    print('POST_STATS ' + json.dumps(stats, ensure_ascii=False), flush=True)
    # project a few anchor points for the leaf sprout
    anchors = {}
    for nm, P in (('crown', (0.0, -0.25, 2.44)), ('crown_hi', (0.0, -0.25, 2.98)),
                  ('ear_tip_L', (-0.60, 0.0, 2.90)), ('ear_tip_R', (0.60, 0.0, 2.90)),
                  ('head_c', (0.0, -0.25, 1.90))):
        px, py = proj(fr, P, res, res)
        anchors[nm] = [round(px, 1), round(py, 1)]
    meta = {'fr': fr, 'res': res, 'anchors': anchors, 'raw': raw, 'post': post,
            'blend': (blend if mode == 'final' else None)}
    json.dump(meta, open(os.path.join(WORK, 'fav_meta.json'), 'w'), indent=1)
    total = render_s + post_s
    print('DONE %s render=%.2fs post=%.2fs total=%.2fs -> %s' % (key, render_s, post_s, total, post), flush=True)
    det = {'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2), 'total_seconds': round(total, 2),
           'resolution': [res, res], 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
           'view_transform': 'Standard', 'denoiser': 'OPENIMAGEDENOISE', 'raw': raw, 'output': post,
           'blend': (blend if mode == 'final' else None), 'stats': stats, 'mode': mode}
    return key, total, det


# ---------------------------------------------------------------------------
#  venv-python side: favicon compose / sizes / verify
# ---------------------------------------------------------------------------
def _smoothstep(x, a, b):
    import numpy as np
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _premul_resize(arr, size):
    """arr float HxWx4 in 0..1 -> premultiplied LANCZOS resize to (size, size)."""
    import numpy as np
    from PIL import Image
    H, W = arr.shape[:2]
    a = arr[..., 3].astype(np.float32)
    pm = arr[..., :3].astype(np.float32) * a[..., None]
    pm8 = (np.clip(pm, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    a8 = (np.clip(a, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    pmr = np.asarray(Image.fromarray(pm8, 'RGB').resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    ar = np.asarray(Image.fromarray(a8, 'L').resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    rgb = pmr / np.maximum(ar[..., None], 1e-4)
    return np.concatenate([np.clip(rgb, 0, 1), ar[..., None]], axis=2)


def _draw_sprout_and_stars(size=1024):
    """Vector accents drawn at 2x then downsampled: leaf sprout + sparkles. Returns float RGBA (size,size,4)."""
    import numpy as np
    from PIL import Image, ImageDraw
    S = 1024
    k = S / 512.0
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def P(x, y):
        return (x * k, y * k)

    def star(cx, cy, r, col, inner=0.30, rot=0.0):
        pts = []
        for i in range(8):
            ang = rot + i * math.pi / 4.0
            rr = r if i % 2 == 0 else r * inner
            pts.append(P(cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill=col)

    # ---- sparkles: cream stars on honey field, honey stars on cream field
    cream_s = (255, 246, 224, 235)
    honey_s = (226, 168, 86, 240)
    for (cx, cy, r, col, rot) in ((74, 108, 12.0, cream_s, 0.15), (444, 112, 10.0, cream_s, -0.12),
                                  (88, 322, 9.0, honey_s, 0.2), (444, 338, 9.5, honey_s, -0.18),
                                  (440, 210, 5.0, honey_s, 0.3), (74, 232, 5.0, honey_s, 0.1),
                                  (356, 52, 5.0, cream_s, 0.2), (160, 44, 4.0, cream_s, -0.2)):
        star(cx, cy, r, col, rot=rot)
    # ---- leaf sprout growing from the crown between the ears (anchors set in compose)
    return img, d, k


def compose_favicon_avatar(av_path, out_path=None):
    """favicon_fox.png = 512x512 fully OPAQUE honey/cream watercolor paper + g2-b3-av's avatar_fox medallion
    (fox face + book + leaf sprout + gold rim) + hand-drawn outer honey ring & corner sparkles."""
    import numpy as np
    from PIL import Image
    out_path = out_path or os.path.join(FAV_DIR, 'favicon_fox.png')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    W = H = 512
    rng = np.random.default_rng(SEED + 777)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = cy = 255.5
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    big = C._noise_field(46.0, rng, H, W)
    med = C._noise_field(11.0, rng, H, W)
    fine = C._noise_field(0.8, rng, H, W)
    honey = np.array([0.973, 0.827, 0.580], dtype=np.float32)      # #F8D394
    honey_d = np.array([0.878, 0.655, 0.345], dtype=np.float32)    # #E0A758
    cream = np.array([1.0, 0.972, 0.905], dtype=np.float32)
    wash = 1.0 + 0.050 * big + 0.022 * med + 0.010 * fine
    rad = np.clip(r / (0.72 * W), 0.0, 1.5)
    field = honey[None, None, :] * wash[..., None]
    field = field * (1.0 - 0.22 * rad[..., None]) + honey_d[None, None, :] * (0.22 * rad[..., None])
    band = np.sin((xx * 0.045 + yy * 0.065) + 2.2 * big) * 0.5 + 0.5
    field = field * (1.0 - 0.055 * band[..., None])
    tooth = 0.5 * fine + 0.3 * med + 0.2 * big
    tooth = (tooth - tooth.mean()) / (tooth.std() + 1e-6)
    field = field * (1.0 + 0.020 * tooth)[..., None]
    # soft drop shadow under the cream medallion (avatar disc radius ~232.5 at 512)
    Rd = 232.5
    sh = np.exp(-((r - (Rd + 5.5)) / 6.5) ** 2) * (r > Rd - 2.0)
    field = field * (1.0 - 0.22 * sh[..., None])
    canvas = np.clip(field, 0.0, 1.0)

    # ---------- g2-b3-av avatar_fox (512 RGBA, has its own gold rim/dots + leaf + book) ----------
    av = np.asarray(Image.open(av_path).convert('RGBA'), dtype=np.float32) / 255.0
    if av.shape[0] != H or av.shape[1] != W:
        av = _premul_resize(av, W)
    a = av[..., 3:4]
    canvas = canvas * (1.0 - a) + av[..., :3] * a

    # ---------- hand-drawn outer honey ring on the field (r ~ 243) ----------
    r_eff = 243.5 + 1.7 * big + 0.7 * med
    ring = np.exp(-((r - r_eff) / 2.0) ** 2)
    ring_mod = 0.55 + 0.38 * np.clip(0.5 + 0.5 * med, 0.0, 1.0)
    ring_col = np.array([0.84, 0.58, 0.28], dtype=np.float32)
    k_r = 0.82 * ring * ring_mod
    canvas = canvas * (1.0 - k_r[..., None] * (1.0 - ring_col))

    # ---------- cream 4-point sparkles on the honey field corners ----------
    for (sx, sy, sr, st) in ((42, 44, 7.2, 0.90), (470, 42, 6.2, 0.86), (40, 470, 6.0, 0.84), (472, 468, 7.0, 0.88),
                             (256, 15, 4.4, 0.70), (256, 497, 4.2, 0.68)):
        gx = np.exp(-((xx - sx) / (sr * 2.4)) ** 2) * np.exp(-((yy - sy) / (sr * 0.62)) ** 2)
        gy = np.exp(-((xx - sx) / (sr * 0.62)) ** 2) * np.exp(-((yy - sy) / (sr * 2.4)) ** 2)
        sp = np.clip(gx + gy, 0.0, 1.0) * st
        canvas = canvas * (1.0 - sp[..., None]) + cream[None, None, :] * sp[..., None]

    canvas = np.clip(canvas, 0.0, 1.0)
    out8 = (canvas * 255.0 + 0.5).astype('uint8')
    Image.fromarray(out8, 'RGB').save(out_path, optimize=True)
    print('FAVICON_SAVED %s 512x512 RGB opaque (base=avatar_fox.png + honey/cream paper + ring)' % out_path)


def compose_favicon(out_path=None):
    av_path = os.path.join(CHAR_DIR, 'avatar_fox.png')
    if os.path.exists(av_path) and not os.environ.get('FOX_FAV_OWN'):
        return compose_favicon_avatar(av_path, out_path)
    import numpy as np
    from PIL import Image, ImageDraw
    out_path = out_path or os.path.join(FAV_DIR, 'favicon_fox.png')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    meta = json.load(open(os.path.join(WORK, 'fav_meta.json')))
    anchors = meta['anchors']
    post = meta['post']
    W = H = 512
    rng = np.random.default_rng(SEED + 777)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = 255.5; cy = 251.5
    dx = xx - cx; dy = yy - cy
    r = np.sqrt(dx * dx + dy * dy)
    R = 228.0

    big = C._noise_field(46.0, rng, H, W)
    med = C._noise_field(11.0, rng, H, W)
    fine = C._noise_field(0.8, rng, H, W)

    # ---------- opaque honey field (whole square) ----------
    honey = np.array([0.973, 0.827, 0.580], dtype=np.float32)      # #F8D394
    honey_d = np.array([0.878, 0.655, 0.345], dtype=np.float32)    # #E0A758
    cream = np.array([0.996, 0.965, 0.890], dtype=np.float32)      # #FEF6E3
    wash = 1.0 + 0.050 * big + 0.022 * med + 0.010 * fine
    rad = np.clip(r / (0.72 * W), 0.0, 1.5)
    field = honey[None, None, :] * wash[..., None]
    field = field * (1.0 - 0.20 * rad[..., None]) + honey_d[None, None, :] * (0.20 * rad[..., None])
    # painted honey brush strokes on the field (diagonal bands)
    band = np.sin((xx * 0.045 + yy * 0.065) + 2.2 * big) * 0.5 + 0.5
    field = field * (1.0 - 0.045 * band[..., None])
    # soft shadow under the medallion
    sh = np.exp(-((r - (R + 7.0)) / 7.0) ** 2) * (r > R - 1.0)
    field = field * (1.0 - 0.16 * sh[..., None])

    # ---------- painted cream medallion ----------
    r_eff = R + 2.2 * big + 0.8 * med
    disc = _smoothstep(r_eff + 1.2, r, r_eff - 1.2)      # 1 inside, 0 outside (wobbly painted edge)
    glow = np.clip(1.0 - (r / R) ** 2, 0.0, 1.0)
    inside = cream[None, None, :] * wash[..., None] + np.array([0.016, 0.012, 0.002], dtype=np.float32) * glow[..., None]
    # honey pooling rim near edge
    rim = np.exp(-((r - (R - 6.5)) / 4.6) ** 2)
    rim_tint = np.array([0.925, 0.735, 0.470], dtype=np.float32)
    inside = inside * (1.0 - 0.46 * rim[..., None] * (1.0 - rim_tint))
    # hand-drawn inner ring
    ring = np.exp(-((r - (R - 16.0)) / 1.8) ** 2)
    ring_mod = 0.52 + 0.36 * np.clip(0.5 + 0.5 * med, 0.0, 1.0)
    ring_tint = np.array([0.84, 0.60, 0.30], dtype=np.float32)
    inside = inside * (1.0 - (0.74 * ring * ring_mod)[..., None] * (1.0 - ring_tint))
    # faint paper tooth
    tooth = 0.5 * fine + 0.3 * med + 0.2 * big
    tooth = (tooth - tooth.mean()) / (tooth.std() + 1e-6)
    inside = inside * (1.0 + 0.018 * tooth)[..., None]
    field = field * (1.0 + 0.022 * tooth)[..., None]

    bg = field * (1.0 - disc[..., None]) + inside * disc[..., None]
    bg = np.clip(bg, 0.0, 1.0)

    # ---------- fox bust (RGBA 640 -> 512, circle-masked) ----------
    av = np.asarray(Image.open(post).convert('RGBA'), dtype=np.float32) / 255.0
    av_r = _premul_resize(av, 512)
    # placement: avatar 640 centre -> medallion centre (256, 252) at 512 scale (0.8x)
    ox = int(round(cx - 0.5 * (W - 1)))
    oy = int(round(cy - 0.5 * (H - 1)))
    yy2, xx2 = np.mgrid[0:H, 0:W].astype(np.float32)
    r2 = np.sqrt((xx2 - cx) ** 2 + (yy2 - cy) ** 2)
    cmask = _smoothstep(r2, R - 2.0, R + 0.6)            # 1 inside the medallion
    a_av = av_r[..., 3] * cmask
    rgb_av = av_r[..., :3]
    canvas = bg * (1.0 - a_av[..., None]) + rgb_av * a_av[..., None]
    canvas = np.clip(canvas, 0.0, 1.0)

    # ---------- vector accents (2x supersampled): sparkles + leaf sprout ----------
    S = 1024
    k = S / 512.0
    acc = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(acc)

    def P(x, y):
        return (x * k, y * k)

    def star(sx, sy, rr, col, inner=0.30, rot=0.0):
        pts = []
        for i in range(8):
            ang = rot + i * math.pi / 4.0
            rrr = rr if i % 2 == 0 else rr * inner
            pts.append(P(sx + rrr * math.cos(ang), sy + rrr * math.sin(ang)))
        d.polygon(pts, fill=col)

    cream_s = (255, 247, 228, 240)
    honey_s = (222, 162, 78, 245)
    for (sx, sy, rr, col, rot) in ((74, 108, 12.0, cream_s, 0.15), (444, 112, 10.0, cream_s, -0.12),
                                   (86, 322, 9.0, honey_s, 0.2), (444, 338, 9.5, honey_s, -0.18),
                                   (444, 208, 5.0, honey_s, 0.3), (72, 234, 5.0, honey_s, 0.1),
                                   (356, 54, 5.0, cream_s, 0.2), (158, 44, 4.0, cream_s, -0.2)):
        star(sx, sy, rr, col, rot=rot)

    # sprout anchors: project world -> avatar px -> 512 placement
    ar = float(meta['res'])
    def av_to_512(p):
        return (p[0] / ar * 512.0 + ox, p[1] / ar * 512.0 + oy)
    crown = av_to_512(anchors['crown'])
    crown_hi = av_to_512(anchors['crown_hi'])
    bx, by = crown[0] + 2.0, crown[1] + 2.0
    tx, ty = crown_hi[0], crown_hi[1]
    ty += 6.0
    stem_pts = [(bx, by), (bx + 5.0, by - 0.35 * (by - ty)), (bx - 2.0, by - 0.68 * (by - ty)), (tx, ty + 16.0)]
    # stem
    d.line([P(*p) for p in stem_pts], fill=(86, 134, 88, 255), width=int(6.5 * k), joint='curve')
    for p in stem_pts:
        d.ellipse([p[0] * k - 3.2 * k, p[1] * k - 3.2 * k, p[0] * k + 3.2 * k, p[1] * k + 3.2 * k], fill=(86, 134, 88, 255))

    def leaf(base, tip, width, col, col_d, vein):
        """Teardrop leaf between base and tip, drawn as rotated ellipses along the axis."""
        mx, my = (base[0] + tip[0]) / 2.0, (base[1] + tip[1]) / 2.0
        ex, ey = tip[0] - base[0], tip[1] - base[1]
        L = math.hypot(ex, ey)
        ux, uy = ex / L, ey / L
        nx, ny = -uy, ux
        steps = 26
        for si in range(steps):
            t = (si + 0.5) / steps
            half = (width * 0.5) * (math.sin(math.pi * t) ** 0.78) * (0.55 + 0.45 * t)
            px = base[0] + ex * t
            py = base[1] + ey * t
            # outline / body
            for off, ww, cc in ((0.0, half, col_d), (0.0, max(0.6, half - 1.7), col)):
                qx, qy = px, py
                d.ellipse([(qx - nx * off - ww) * k, (qy - ny * off - ww) * k,
                           (qx - nx * off + ww) * k, (qy - ny * off + ww) * k], fill=cc)
        # vein
        d.line([P(base[0] + ex * 0.06, base[1] + ey * 0.06), P(base[0] + ex * 0.86, base[1] + ey * 0.86)],
               fill=vein, width=int(2.4 * k))

    # three leaves: left, right, top
    green_mid = (111, 168, 119, 255); green_dark = (66, 120, 86, 255); green_light = (150, 194, 138, 255)
    vein = (214, 234, 180, 220)
    leaf((bx + 1.0, by - 0.55 * (by - ty)), (bx - 36.0, by - 0.86 * (by - ty)), 24.0, green_mid, green_dark, vein)
    leaf((bx + 1.0, by - 0.44 * (by - ty)), (bx + 38.0, by - 0.74 * (by - ty)), 25.0, green_light, green_dark, vein)
    leaf((tx + 2.0, ty + 22.0), (tx - 5.0, ty - 14.0), 19.0, green_mid, green_dark, vein)

    acc_small = acc.resize((W, H), Image.LANCZOS)
    acc_arr = np.asarray(acc_small, dtype=np.float32) / 255.0
    # watercolor modulation on accents
    mod = 1.0 + 0.10 * C._noise_field(5.0, rng, H, W) + 0.06 * med
    rgb_acc = np.clip(acc_arr[..., :3] * mod[..., None], 0.0, 1.0)
    a_acc = acc_arr[..., 3:4]
    canvas = canvas * (1.0 - a_acc) + rgb_acc * a_acc
    canvas = np.clip(canvas, 0.0, 1.0)

    out8 = (canvas * 255.0 + 0.5).astype('uint8')
    im = Image.fromarray(out8, 'RGB')
    im.save(out_path, optimize=True)
    print('FAVICON_SAVED %s 512x512 RGB opaque' % out_path)


def resize_sizes():
    from PIL import Image
    os.makedirs(SIZES_CHAR, exist_ok=True)
    os.makedirs(SIZES_FAV, exist_ok=True)
    for tm in ('day', 'night'):
        src = os.path.join(CHAR_DIR, 'char_fox_%s.png' % tm)
        im = Image.open(src).convert('RGBA')
        for (w, h) in ((512, 448), (256, 224)):
            out = os.path.join(SIZES_CHAR, 'char_fox_%s_%dx%d.png' % (tm, w, h))
            im.resize((w, h), Image.LANCZOS).save(out, optimize=True)
            print('SIZE %s %dx%d %s' % (tm, w, h, out))
    src = os.path.join(FAV_DIR, 'favicon_fox.png')
    im = Image.open(src).convert('RGB')
    for s in (256, 192, 64):
        out = os.path.join(SIZES_FAV, 'favicon_fox_%d.png' % s)
        im.resize((s, s), Image.LANCZOS).save(out, optimize=True)
        print('SIZE favicon %d %s' % (s, out))


def verify():
    import numpy as np
    from PIL import Image, ImageDraw
    os.makedirs(CHECK_DIR, exist_ok=True)
    rep = {'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'files': {}}
    for tm in ('day', 'night'):
        p = os.path.join(CHAR_DIR, 'char_fox_%s.png' % tm)
        im = Image.open(p)
        a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255.0
        H, W = a.shape[:2]
        al = a[..., 3]
        ys, xs = np.where(al > 0.02)
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
        corners = [float(al[0, 0]), float(al[0, W - 1]), float(al[H - 1, 0]), float(al[H - 1, W - 1])]
        rgb = a[..., :3]
        lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        ins = al > 0.5
        # edge alpha ring count (transparent pixels adjacent to subject) - smoothness proxy
        solid = (al > 0.9).mean()
        rep['files']['char_fox_%s.png' % tm] = {
            'path': p, 'size': [W, H], 'mode': im.mode, 'bytes': os.path.getsize(p),
            'alpha_min': round(float(al.min()), 3), 'alpha_max': round(float(al.max()), 3),
            'corner_alpha': [round(c, 3) for c in corners],
            'bbox': [x0, y0, x1, y1],
            'margin_left': round(x0 / W, 4), 'margin_right': round((W - x1) / W, 4),
            'margin_top': round(y0 / H, 4), 'margin_bottom': round((H - y1) / H, 4),
            'subject_width_frac': round((x1 - x0) / W, 4), 'subject_height_frac': round((y1 - y0) / H, 4),
            'alpha_cover': round(float((al > 0.02).mean()), 4),
            'opaque_cover': round(float((al > 0.98).mean()), 4),
            'mean_rgb_inside': [round(float(v), 3) for v in rgb[ins].mean(axis=0)],
            'mean_lum_inside': round(float(lum[ins].mean()), 3),
            'p05_lum_inside': round(float(np.percentile(lum[ins], 5)), 3),
            'p95_lum_inside': round(float(np.percentile(lum[ins], 95)), 3),
        }
    # favicon
    fp = os.path.join(FAV_DIR, 'favicon_fox.png')
    fim = Image.open(fp)
    fa = np.asarray(fim.convert('RGB'), dtype=np.float32) / 255.0
    rep['files']['favicon_fox.png'] = {
        'path': fp, 'size': list(fim.size), 'mode': fim.mode, 'bytes': os.path.getsize(fp),
        'opaque': True if fim.mode == 'RGB' else bool((np.asarray(fim.convert('RGBA'))[..., 3] == 255).all()),
        'mean_rgb': [round(float(v), 3) for v in fa.reshape(-1, 3).mean(axis=0)],
    }
    for s in (256, 192, 64):
        q = os.path.join(SIZES_FAV, 'favicon_fox_%d.png' % s)
        if os.path.exists(q):
            qi = Image.open(q)
            rep['files']['favicon_fox_%d.png' % s] = {'path': q, 'size': list(qi.size), 'mode': qi.mode, 'bytes': os.path.getsize(q)}
    for tm in ('day', 'night'):
        for (w, h) in ((512, 448), (256, 224)):
            q = os.path.join(SIZES_CHAR, 'char_fox_%s_%dx%d.png' % (tm, w, h))
            if os.path.exists(q):
                qi = Image.open(q)
                rep['files']['char_fox_%s_%dx%d.png' % (tm, w, h)] = {'path': q, 'size': list(qi.size), 'mode': qi.mode, 'bytes': os.path.getsize(q)}

    # ---------- QA contact sheet ----------
    SW, SH = 1160, 1200
    sheet = Image.new('RGB', (SW, SH), (253, 246, 228))
    dr = ImageDraw.Draw(sheet)
    dr.rectangle([0, 700, SW, 1200], fill=(27, 23, 54))
    def put(im, x, y, label='', col=(60, 42, 28)):
        if im.mode == 'RGBA':
            bg = Image.new('RGBA', im.size, col + (255,))
            im = Image.alpha_composite(bg, im)
        sheet.paste(im.convert('RGB'), (x, y))
        if label:
            dr.text((x, y - 14), label, fill=(90, 64, 44) if col[0] > 100 else (235, 225, 205))
    day = Image.open(os.path.join(CHAR_DIR, 'char_fox_day.png')).convert('RGBA')
    night = Image.open(os.path.join(CHAR_DIR, 'char_fox_night.png')).convert('RGBA')
    # row 0: cream bg -> day, night at 480w
    put(day.resize((480, 420), Image.LANCZOS), 40, 34, 'day 1024x896 -> 480w on cream', (253, 246, 228))
    put(night.resize((480, 420), Image.LANCZOS), 600, 34, 'night 1024x896 -> 480w on cream', (253, 246, 228))
    # row 1: 256 and 92 thumbnails on cream
    put(day.resize((256, 224), Image.LANCZOS), 40, 480, 'day 256x224', (253, 246, 228))
    put(day.resize((92, 80), Image.LANCZOS), 330, 552, 'day 92px', (253, 246, 228))
    put(night.resize((256, 224), Image.LANCZOS), 470, 480, 'night 256x224', (253, 246, 228))
    put(night.resize((92, 80), Image.LANCZOS), 760, 552, 'night 92px', (253, 246, 228))
    # row 2: on navy
    put(Image.open(fp).convert('RGB').resize((256, 256), Image.LANCZOS), 40, 740, 'favicon 512 -> 256 on navy', (27, 23, 54))
    put(Image.open(fp).convert('RGB').resize((64, 64), Image.LANCZOS), 330, 762, '64px', (27, 23, 54))
    put(Image.open(fp).convert('RGB').resize((40, 40), Image.LANCZOS), 330, 852, '40px', (27, 23, 54))
    put(Image.open(fp).convert('RGB').resize((32, 32), Image.LANCZOS), 330, 924, '32px', (27, 23, 54))
    put(day.resize((256, 224), Image.LANCZOS), 480, 740, 'day 256 on navy', (27, 23, 54))
    put(night.resize((256, 224), Image.LANCZOS), 780, 740, 'night 256 on navy', (27, 23, 54))
    put(day.resize((92, 80), Image.LANCZOS), 520, 1020, 'day 92 on navy', (27, 23, 54))
    put(night.resize((92, 80), Image.LANCZOS), 820, 1020, 'night 92 on navy', (27, 23, 54))
    dr.text((40, 1010), 'QA sheet: day/night at 480/256/92 px on cream & navy; favicon at 256/64/40/32 px', fill=(235, 225, 205))
    sp = os.path.join(CHECK_DIR, 'qa_sheet.png')
    sheet.save(sp, optimize=True)
    rep['qa_sheet'] = sp
    json.dump(rep, open(os.path.join(WORK, 'verify.json'), 'w'), indent=1, ensure_ascii=False)
    print('VERIFY ' + json.dumps(rep, ensure_ascii=False))
    print('QA_SHEET %s' % sp)


# ---------------------------------------------------------------------------
#  main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--refit', action='store_true')
    ap.add_argument('--mode', default='preview', choices=['preview', 'final'])
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--res', default='512x448')
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--tag', default='')
    ap.add_argument('--avatar', action='store_true')
    ap.add_argument('--favicon', action='store_true')
    ap.add_argument('--sizes', action='store_true')
    ap.add_argument('--verify', action='store_true')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

    if not HAS_BPY:
        if args.favicon:
            compose_favicon()
        if args.sizes:
            resize_sizes()
        if args.verify:
            verify()
        return

    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(CHECK_DIR, exist_ok=True)
    os.makedirs(CHAR_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)

    if args.refit:
        fr = compute_framing()
    else:
        fr = load_framing(force=False)

    timings, details = {}, {}
    if args.avatar:
        k, total, det = run_avatar(args.mode, args.res if False else AV_RES, args.samples)
        timings[k] = round(total, 1)
        details[k] = det
    else:
        w, h = [int(x) for x in args.res.lower().split('x')]
        for tm in [x.strip() for x in args.times.split(',') if x.strip()]:
            k, total, det = run_char(tm, fr, args.mode, w, h, args.samples, args.tag)
            timings[k] = round(total, 1)
            details[k] = det
    merge_json(os.path.join(WORK, 'timings.json'), timings)
    merge_json(os.path.join(WORK, 'timings_detail.json'), details)
    print('ALL_DONE')


if __name__ == '__main__':
    main()
