#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch2 - Style C watercolor 3D - Monopoly P1: mono_board_bg + mono_property_card
Usage (Blender 4.5.17 LTS, Cycles CPU only, threads=8):
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_mono_p1.py -- \
      --mode final --which board,card --times day,night --res 1024 --samples 64
  ... --mode preview --which board,card --times day --res 512 --samples 24 --tag t1
Venrun (venv python) stages are called by the script itself:
  --paint-post <raw> <out> <board|card> <day|night> ; --downscale <out> <board|card> ; --verify
Outputs:
  out/final/c_watercolor/monopoly/mono_board_bg_{day,night}.png (1024x1024 opaque RGBA)
  out/final/c_watercolor/monopoly/mono_property_card_{day,night}.png (512x512 RGBA rounded card, corners transparent)
  out/final/c_watercolor/sizes/monopoly/mono_board_bg_{day,night}_768.png
  out/final/c_watercolor/sizes/monopoly/mono_property_card_{day,night}_256.png
  out/blend/g2_mono_board_bg_{day,night}.blend * g2_mono_property_card_{day,night}.blend (packed)
  work/g2_mono_p1/{raw_*,preview/,check/,timings.json,timings_detail.json,verify.json}
Day/night share camera & geometry (only palette / lights / night accents differ). Fixed seed 20261218.
"""
import os
import sys
import math
import json
import time
import random
import argparse
import subprocess

ROOT = os.environ.get('G2_MONO_ROOT', '/root/game-art')
WORK = os.path.join(ROOT, 'work/g2_mono_p1')
PREVIEW_DIR = os.path.join(WORK, 'preview')
CHECK_DIR = os.path.join(WORK, 'check')
FINAL_DIR = os.path.join(ROOT, 'out/final/c_watercolor/monopoly')
SIZES_DIR = os.path.join(ROOT, 'out/final/c_watercolor/sizes/monopoly')
BLEND_DIR = os.path.join(ROOT, 'out/blend')
VENV_PY = '/home/ai_infra/venv/bin/python'
SCRIPT = os.path.join(ROOT, 'blender/style_c_g2_mono_p1.py')
SEED = 20261218
THREADS = 8

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector
    HAS_BPY = True
except Exception:
    HAS_BPY = False

# ---------------------------------------------------------------------------
#  Palette
# ---------------------------------------------------------------------------
DAY = dict(
    frame='#D8AC76', frame_d='#B98752',
    paper='#FBF2DD', paper_d='#E8D4B2',
    leaf='#6F9C62', leaf_l='#9CBE7E', leaf_d='#4F7F63',
    berry='#B93B52',
    gold='#E9AD45', gold_l='#F6C77A', gold_d='#B77C26',
    mush_red='#C9483F', mush_stem='#FFF1D8', spot='#FFFAF0',
    moon='#F6C77A', star='#FFE08A',
)
NIGHT = dict(
    frame='#3D3768', frame_d='#2A2550',
    paper='#282354', paper_d='#1B173E',
    leaf='#4C8A82', leaf_l='#7FB8A2', leaf_d='#2F6068',
    berry='#D9616F',
    gold='#F6C77A', gold_l='#FFE5A8', gold_d='#B98A4A',
    mush_red='#D9616F', mush_stem='#F0DFCC', spot='#FFE9B8',
    moon='#FFE5A8', star='#FFE08A',
)
P = {'day': DAY, 'night': NIGHT}

WBOARD = 10.0     # world width = 10 units -> 1024 px
CAM_OFF = (0.0, -0.06, 1.0)
CAM_DIST = 15.0


def flat_fr():
    off = Vector(CAM_OFF).normalized()
    target = Vector((0.0, 0.0, 0.02))
    loc = target + off * CAM_DIST
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=WBOARD, dist=CAM_DIST,
                target=list(target), offset=list(off))


def flat_lights(night):
    if not night:
        C.set_world('#FFF4E6', 0.44)
        C.area_light('key_soft', (-5.2, 5.2, 8.5), (0, 0, 0), 430, '#FFF1DE', size=9.0)
        C.area_light('fill_soft', (5.2, -4.4, 6.0), (0, 0, 0), 165, '#FFF8EE', size=10.0)
        C.area_light('top_air', (0.0, 0.0, 10.0), (0, 0, 0), 90, '#FFF4E8', size=8.0)
    else:
        C.set_world('#3D3872', 0.62)
        C.area_light('key_moon', (-5.2, 5.2, 8.2), (0, 0, 0), 560, '#BCCBFF', size=9.0)
        C.area_light('fill_dusk', (5.2, -4.4, 6.0), (0, 0, 0), 270, '#B5A0FF', size=10.0)
        C.area_light('top_air', (0.0, 0.0, 10.0), (0, 0, 0), 70, '#A0ACFF', size=8.0)


def wc(name, base, tri=None, **kw):
    tri = C.auto_tri(base, **(tri or {}))
    return C.wc_mat(name, tri[0], tri[1], tri[2], tri[3], **kw)


# ---------------------------------------------------------------------------
#  Blender geometry helpers
# ---------------------------------------------------------------------------
def flat_leaf(tag, base, tip, width, mat, lift=0.05, n=7):
    pts = C.leaf_pts((base[0], base[1], base[2]), (tip[0], tip[1], tip[2]), lift=lift, n=n)
    ws = [width * 0.20, width * 0.62, width * 0.92, width, width * 0.86, width * 0.54, width * 0.24, 0.012]
    return C.ribbon('leaf_' + tag, pts, ws, mat, side_hint=(0.0, 0.0, 1.0))


def sprig(tag, rng, cx, cy, z, angs, lens, widths, mats, lift=0.05):
    for k, (a, L, w) in enumerate(zip(angs, lens, widths)):
        a = a + rng.uniform(-0.07, 0.07)
        L = L * rng.uniform(0.92, 1.06)
        bx = cx + 0.035 * math.cos(a)
        by = cy + 0.035 * math.sin(a)
        tx = cx + L * math.cos(a)
        ty = cy + L * math.sin(a)
        flat_leaf('%s_%d' % (tag, k), (bx, by, z), (tx, ty, z + 0.012), w * rng.uniform(0.9, 1.08),
                  mats[k % len(mats)], lift=lift)


def flat_star4(name, pos, r, mat, depth=0.028, thin=0.24):
    a = C.ellipsoid(name + '_h', pos, (r, r * thin, depth), mat, segs=16, rings=8)
    b = C.ellipsoid(name + '_v', pos, (r * thin, r, depth), mat, segs=16, rings=8)
    for o in (a, b):
        o.visible_shadow = False
    return a


def dots(names, rng, xs, y, z, r, mat):
    for i, x in enumerate(xs):
        C.ellipsoid('%s_%d' % (names, i), (x, y, z), (r, r, max(0.022, r * 0.7)), mat, wobble=0.08, seed=10 + i, segs=18, rings=10)


def coin(tag, x, y, z, r, m_gold, m_gold_l, m_gold_d):
    C.ellipsoid('coin_%s_base' % tag, (x, y, z), (r, r, r * 0.30), m_gold_d, wobble=0.05, seed=5 + r * 10, segs=26, rings=14)
    C.ellipsoid('coin_%s_top' % tag, (x + r * 0.04, y + r * 0.03, z + r * 0.26), (r * 0.86, r * 0.86, r * 0.24), m_gold, wobble=0.05, seed=6 + r * 10, segs=26, rings=14)
    C.ellipsoid('coin_%s_hl' % tag, (x - r * 0.22, y + r * 0.22, z + r * 0.47), (r * 0.34, r * 0.24, r * 0.10), m_gold_l, segs=18, rings=10)


def mushroom_look(tag, base, stem_h, cap_r, mm, rng, tilt=(0.0, 0.0), n_spots=7, spot_size=(0.18, 0.27)):
    C.make_mushroom(tag, base, stem_h, cap_r, mm, rng, tilt=tilt, n_spots=n_spots, cap_tilt=(0.05, 0.04),
                    spot_size=spot_size, stem_ratio=0.32, skirt=False)


def ornament_mats(night, p):
    em = 0.22 if not night else 0.32
    m = {}
    m['leaf'] = wc('orn_leaf', p['leaf'], dict(dk=0.74, ltv=0.40, sat_l=0.82), emission=em, mottle_scale=2.6, edge_fac=0.46, point_fac=0.25, bump=0.06, bump_scale=30.0, grain=0.18)
    m['leaf_l'] = wc('orn_leaf_l', p['leaf_l'], dict(dk=0.74, ltv=0.40, sat_l=0.82), emission=em + 0.04, mottle_scale=2.8, edge_fac=0.44, bump=0.06, grain=0.16)
    m['leaf_d'] = wc('orn_leaf_d', p['leaf_d'], dict(dk=0.74, ltv=0.40, sat_l=0.82), emission=em - 0.04, mottle_scale=2.8, edge_fac=0.44, bump=0.06, grain=0.18)
    m['berry'] = wc('orn_berry', p['berry'], None, emission=0.34 if not night else 0.52, mottle_scale=4.0, edge_fac=0.46, point_fac=0.3, bump=0.04, grain=0.12, rough=0.8)
    m['gold'] = wc('orn_gold', p['gold'], None, emission=0.50 if not night else 0.95, mottle_scale=3.4, edge_fac=0.46, point_fac=0.3, bump=0.05, grain=0.14, rough=0.6, spec=0.25)
    m['gold_l'] = wc('orn_gold_l', p['gold_l'], None, emission=0.66 if not night else 1.25, mottle_scale=3.6, edge_fac=0.40, bump=0.04, grain=0.12, rough=0.6, spec=0.25)
    m['gold_d'] = wc('orn_gold_d', p['gold_d'], None, emission=0.34 if not night else 0.70, mottle_scale=3.4, edge_fac=0.48, point_fac=0.3, bump=0.05, grain=0.16, rough=0.6, spec=0.25)
    m['mush_stem'] = wc('orn_mush_stem', p['mush_stem'], dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25), emission=0.24 if not night else 0.28, mottle_scale=3.4, edge_fac=0.46, bump=0.10, grain=0.14)
    m['mush_cap'] = wc('orn_mush_cap', p['mush_red'], None, emission=0.24 if not night else 0.40, mottle_scale=2.6, edge_fac=0.58, point_fac=0.32, bump=0.12, grain=0.22)
    m['mush_spot'] = wc('orn_mush_spot', p['spot'], dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.20), emission=0.34 if not night else 0.98, mottle_scale=4.0, edge_fac=0.30, bump=0.05, grain=0.10, rough=0.9)
    m['moon_em'] = C.emission_mat('orn_moon_em', p['moon'], 1.9 if night else 1.2)
    m['star_em'] = C.emission_mat('orn_star_em', p['star'], 2.9 if night else 1.5)
    m['ff'] = C.emission_mat('orn_firefly', p['star'], 4.2)
    m['mm_mush'] = dict(stem=m['mush_stem'], cap=m['mush_cap'], spot=m['mush_spot'])
    return m


def flat_crescent(name, pos, R, mat, spin=0.0, thickness=0.05):
    ob = C.make_crescent(name, pos, R, mat, spin=spin, thickness=thickness)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    return ob


# ---------------------------------------------------------------------------
#  BOARD 1024x1024 opaque flat-lay (7x7 empty board mat)
# ---------------------------------------------------------------------------
def build_board(night):
    p = P['night' if night else 'day']
    C.purge_scene()
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    rng = random.Random(SEED + 801)
    flat_lights(night)
    fr = flat_fr()
    C.apply_camera(fr)

    m_frame = wc('board_frame_m', p['frame'], dict(dk=0.80, ltv=0.36, sat_l=0.82), emission=0.24, mottle_scale=1.1, mottle_detail=4.5, edge_fac=0.46, edge_blend=0.38, point_fac=0.18, bump=0.11, bump_scale=22.0, grain=0.24)
    m_frame_d = wc('board_frame_d_m', p['frame_d'], dict(dk=0.80, ltv=0.36, sat_l=0.82), emission=0.22, mottle_scale=1.3, edge_fac=0.46, bump=0.10, bump_scale=22.0, grain=0.24)
    m_paper = wc('board_paper_m', p['paper'], dict(dk=0.955, ltv=0.28, sat_d=1.35, sat_l=0.55, edge_v=0.90, edge_s=1.20), emission=0.34 if not night else 0.42, rough=0.96, spec=0.05, mottle_scale=0.85, mottle_detail=4.0, warp=0.75, mottle_pos=(0.34, 0.50, 0.68), grain=0.15, grain_scale=11.0, edge_fac=0.14, edge_blend=0.38, bump=0.07, bump_scale=20.0, grain_pos=(0.46, 0.70))
    m_paper_d = wc('board_paper_d_m', p['paper_d'], dict(dk=0.86, ltv=0.30, sat_d=1.35, sat_l=0.62), emission=0.30 if not night else 0.36, mottle_scale=1.2, edge_fac=0.44, bump=0.08, grain=0.2)
    o = ornament_mats(night, p)

    # 1) full-bleed wooden / indigo frame slab (top at z=-0.20)
    C.make_slab('board_base', 12.0, 12.0, 0.30, 0.8, m_frame, m_frame_d, loc=(0.0, 0.0, -0.35), bevel=0.05, bevel_segs=2, n=10)
    # wood grain strokes on frame band (subtle)
    for k, (sx, sy, ex, ey) in enumerate(((-4.80, 3.0, -4.80, 2.2), (-4.72, -2.6, -4.72, -3.4), (4.78, 2.7, 4.78, 1.9), (4.72, -2.9, 4.72, -3.6),
                                          (-2.8, 4.80, -2.1, 4.80), (2.2, -4.80, 2.9, -4.80), (-2.6, -4.78, -3.3, -4.78), (2.4, 4.76, 3.0, 4.76))):
        C.curve_obj('frame_grain_%d' % k, C.wobble_line((sx, sy, -0.19), (ex, ey, -0.19), amp=0.018, n=14, seed=k * 2.3, rng=rng), 0.016, m_frame_d, resolution=1)
    # 2) rounded paper sheet (top at z=+0.01, spans +-4.45 -> px 56..968)
    C.make_slab('board_paper', 8.90, 8.90, 0.20, 0.52, m_paper, m_paper_d, loc=(0.0, 0.0, -0.09), bevel=0.035, bevel_segs=3, n=10, wobble=0.008, rng=rng)

    zb = -0.19   # band top surface
    zp = 0.012   # paper top surface

    # ---- corner ornaments on the frame band (world +-4.7) -----------------
    # TL: leaf sprig + two berries
    sprig('b_tl', rng, -4.80, 4.76, zb + 0.012, (-0.30, -0.82, -1.34), (0.27, 0.25, 0.21), (0.15, 0.145, 0.125), [o['leaf'], o['leaf_l'], o['leaf_d']], lift=0.055)
    C.ellipsoid('b_berry_tl0', (-4.62, 4.72, zb + 0.085), (0.066, 0.066, 0.056), o['berry'], wobble=0.06, seed=2.0, segs=22, rings=12)
    C.ellipsoid('b_berry_tl1', (-4.69, 4.62, zb + 0.070), (0.052, 0.052, 0.046), o['berry'], wobble=0.06, seed=2.5, segs=20, rings=10)
    # TR: little mushroom + two leaves
    mushroom_look('b_tr', (4.72, 4.67, zb), 0.115, 0.152, o['mm_mush'], rng, tilt=(0.07, 0.05), n_spots=7, spot_size=(0.17, 0.26))
    sprig('b_tr', rng, 4.86, 4.54, zb + 0.012, (2.60, 3.05), (0.19, 0.16), (0.11, 0.095), [o['leaf'], o['leaf_l']], lift=0.05)
    # BL: gold coins + leaf sprig
    coin('bl0', -4.76, -4.70, zb + 0.03, 0.088, o['gold'], o['gold_l'], o['gold_d'])
    coin('bl1', -4.60, -4.81, zb + 0.03, 0.070, o['gold'], o['gold_l'], o['gold_d'])
    coin('bl2', -4.64, -4.58, zb + 0.03, 0.060, o['gold'], o['gold_l'], o['gold_d'])
    sprig('b_bl', rng, -4.86, -4.56, zb + 0.012, (1.30, 0.82, 0.36), (0.22, 0.21, 0.19), (0.12, 0.12, 0.105), [o['leaf_d'], o['leaf'], o['leaf_l']], lift=0.05)
    # BR: day = honey star + dots; night = crescent + stars
    sprig('b_br', rng, 4.86, -4.56, zb + 0.012, (2.45, 2.92), (0.19, 0.17), (0.11, 0.10), [o['leaf'], o['leaf_l']], lift=0.05)
    if night:
        flat_crescent('b_moon', (4.71, -4.70, zb + 0.045), 0.175, o['moon_em'], spin=-0.40, thickness=0.045)
        flat_star4('b_star0', (4.57, -4.55, zb + 0.06), 0.058, o['star_em'])
        flat_star4('b_star1', (4.86, -4.84, zb + 0.06), 0.042, o['star_em'])
    else:
        flat_star4('b_star0', (4.71, -4.70, zb + 0.06), 0.135, o['gold_l'])
        dots('b_dot_br', rng, (4.57, 4.86), -4.56, zb + 0.06, 0.038, o['gold'])
        C.ellipsoid('b_dot_br_extra', (4.86, -4.84, zb + 0.06), (0.034, 0.034, 0.024), o['gold_l'], segs=18, rings=10)
    # ---- side-mid ornaments ------------------------------------------------
    dots('b_dot_top', rng, (-0.18, 0.0, 0.18), 4.74, zb + 0.06, 0.043, o['gold_l'])
    dots('b_dot_bot', rng, (-0.18, 0.0, 0.18), -4.74, zb + 0.06, 0.043, o['gold_l'])
    sprig('b_ml', rng, -4.86, -0.06, zb + 0.012, (0.26, 0.76), (0.23, 0.20), (0.125, 0.11), [o['leaf'], o['leaf_l']], lift=0.05)
    C.ellipsoid('b_berry_ml', (-4.62, -0.11, zb + 0.08), (0.050, 0.050, 0.044), o['berry'], wobble=0.06, seed=3.1, segs=20, rings=10)
    sprig('b_mr', rng, 4.86, 0.06, zb + 0.012, (2.42, 2.90), (0.23, 0.20), (0.125, 0.11), [o['leaf_l'], o['leaf']], lift=0.05)
    C.ellipsoid('b_dot_mr', (4.62, 0.11, zb + 0.06), (0.043, 0.043, 0.030), o['gold_l'], segs=18, rings=10)
    # ---- night fireflies on band / day tiny honey dots --------------------
    if night:
        for i, (x, y, r) in enumerate(((-4.72, 2.35, 0.042), (4.72, -2.30, 0.040), (2.30, 4.72, 0.038), (-2.30, -4.72, 0.036), (-4.72, -2.25, 0.032), (4.72, 2.25, 0.034))):
            e = C.make_firefly('b_ff_%d' % i, (x, y, zb + 0.10), r, o['ff'])
    else:
        for i, (x, y, r) in enumerate(((-4.72, 2.35, 0.038), (4.72, -2.30, 0.034), (2.30, 4.72, 0.034), (-2.30, -4.72, 0.032))):
            C.ellipsoid('b_hd_%d' % i, (x, y, zb + 0.05), (r, r, r * 0.6), o['gold'], wobble=0.08, seed=7 + i, segs=16, rings=8)


# ---------------------------------------------------------------------------
#  PROPERTY CARD 512x512 RGBA rounded watercolor card
# ---------------------------------------------------------------------------
def build_card(night):
    p = P['night' if night else 'day']
    C.purge_scene()
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    rng = random.Random(SEED + 902)
    flat_lights(night)
    fr = flat_fr()
    C.apply_camera(fr)

    m_card = wc('card_paper_m', p['paper'], dict(dk=0.95, ltv=0.28, sat_d=1.35, sat_l=0.58, edge_v=0.90, edge_s=1.20), emission=0.36 if not night else 0.44, rough=0.96, spec=0.05, mottle_scale=1.05, mottle_detail=4.0, warp=0.75, mottle_pos=(0.33, 0.50, 0.68), grain=0.15, grain_scale=9.0, edge_fac=0.16, edge_blend=0.38, bump=0.07, bump_scale=20.0, grain_pos=(0.46, 0.70))
    m_card_d = wc('card_paper_d_m', p['paper_d'], dict(dk=0.85, ltv=0.30, sat_d=1.35, sat_l=0.62), emission=0.30 if not night else 0.36, mottle_scale=1.4, edge_fac=0.48, bump=0.08, grain=0.2)
    o = ornament_mats(night, p)

    # rounded card slab: 9.0 x 9.0 world -> px 25.6..486.4, radius 0.70 world (35.8 px), top z=0
    C.make_slab('card_base', 9.0, 9.0, 0.34, 0.70, m_card, m_card_d, loc=(0.0, 0.0, -0.17), bevel=0.045, bevel_segs=3, n=12, wobble=0.008, rng=rng)
    zc = 0.006

    # ---- corner ornaments (inside border, around +-3.72 world = px 65/446) ----
    # TL: moss leaf sprig + berries + honey dot
    sprig('c_tl', rng, -3.80, 3.78, zc, (-0.25, -0.78, -1.30), (0.31, 0.29, 0.24), (0.185, 0.17, 0.15), [o['leaf'], o['leaf_l'], o['leaf_d']], lift=0.065)
    C.ellipsoid('c_berry_tl0', (-3.61, 3.66, zc + 0.072), (0.078, 0.078, 0.066), o['berry'], wobble=0.06, seed=12.0, segs=24, rings=14)
    C.ellipsoid('c_berry_tl1', (-3.68, 3.53, zc + 0.060), (0.060, 0.060, 0.052), o['berry'], wobble=0.06, seed=12.5, segs=22, rings=12)
    C.ellipsoid('c_dot_tl', (-3.86, 3.58, zc + 0.05), (0.048, 0.048, 0.034), o['gold_l'], segs=20, rings=10)
    # TR: day honey star + dots; night crescent + stars, with leaf sprig
    sprig('c_tr', rng, 3.86, 3.64, zc, (2.56, 2.98, 3.40), (0.28, 0.25, 0.20), (0.17, 0.155, 0.13), [o['leaf_l'], o['leaf'], o['leaf_d']], lift=0.065)
    if night:
        flat_crescent('c_moon', (3.64, 3.72, zc + 0.07), 0.255, o['moon_em'], spin=-0.45, thickness=0.052)
        flat_star4('c_star0', (3.88, 3.50, zc + 0.09), 0.078, o['star_em'])
        flat_star4('c_star1', (3.44, 3.90, zc + 0.09), 0.056, o['star_em'])
    else:
        flat_star4('c_star0', (3.67, 3.72, zc + 0.08), 0.165, o['gold_l'])
        dots('c_dot_tr', rng, (3.89, 3.44), 3.51, zc + 0.07, 0.040, o['gold'])
        C.ellipsoid('c_dot_tr_extra', (3.44, 3.90, zc + 0.07), (0.036, 0.036, 0.026), o['gold'], segs=18, rings=10)
    C.ellipsoid('c_berry_tr', (3.57, 3.49, zc + 0.06), (0.062, 0.062, 0.054), o['berry'], wobble=0.06, seed=13.5, segs=22, rings=12)
    # BL: gold coins + leaf sprig
    sprig('c_bl', rng, -3.86, -3.84, zc, (0.36, 0.82, 1.30), (0.29, 0.26, 0.22), (0.17, 0.16, 0.14), [o['leaf_d'], o['leaf'], o['leaf_l']], lift=0.065)
    coin('c_bl0', -3.80, -3.74, zc + 0.03, 0.160, o['gold'], o['gold_l'], o['gold_d'])
    coin('c_bl1', -3.57, -3.86, zc + 0.03, 0.122, o['gold'], o['gold_l'], o['gold_d'])
    coin('c_bl2', -3.88, -3.55, zc + 0.03, 0.096, o['gold'], o['gold_l'], o['gold_d'])
    # BR: little mushroom + leaves + berry
    sprig('c_br', rng, 3.88, -3.60, zc, (2.45, 2.86, 3.28), (0.27, 0.24, 0.20), (0.165, 0.15, 0.13), [o['leaf'], o['leaf_l'], o['leaf_d']], lift=0.065)
    mushroom_look('c_br', (3.70, -3.73, zc), 0.155, 0.220, o['mm_mush'], rng, tilt=(0.05, -0.05), n_spots=7, spot_size=(0.17, 0.26))
    C.ellipsoid('c_berry_br', (3.55, -3.56, zc + 0.062), (0.062, 0.062, 0.054), o['berry'], wobble=0.06, seed=14.5, segs=22, rings=12)
    # night fireflies
    if night:
        for i, (x, y, r, zz) in enumerate(((-3.05, 4.12, 0.042, 0.09), (3.02, -4.12, 0.038, 0.09), (-4.10, -1.02, 0.034, 0.09), (4.10, 1.18, 0.036, 0.09))):
            C.make_firefly('c_ff_%d' % i, (x, y, zc + zz), r, o['ff'])
    else:
        for i, (x, y, r) in enumerate(((3.05, 4.12, 0.036), (-3.05, -4.12, 0.034))):
            C.ellipsoid('c_hd_%d' % i, (x, y, zc + 0.05), (r, r, r * 0.6), o['gold'], wobble=0.08, seed=8 + i, segs=16, rings=8)


# ---------------------------------------------------------------------------
#  Rendering / orchestration (Blender side)
# ---------------------------------------------------------------------------
def build_scene(kind, tm, res, samples):
    # NOTE: builders purge the scene, so configure render AFTER building geometry.
    if kind == 'board':
        build_board(tm == 'night')
    else:
        build_card(tm == 'night')
    sc = bpy.context.scene
    C.configure_render(res, samples)
    sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = (kind == 'card')
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 20
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    bpy.context.view_layer.update()
    return sc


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


def run_asset(kind, tm, mode, res, samples, tag=''):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    base = 'mono_board_bg' if kind == 'board' else 'mono_property_card'
    key = '%s_%s' % (base, tm)
    if mode == 'preview':
        raw = os.path.join(PREVIEW_DIR, '_raw_%s%s.png' % (key, tag))
        out = os.path.join(PREVIEW_DIR, '%s%s.png' % (key, tag))
        blend = None
    else:
        raw = os.path.join(WORK, 'raw_%s.png' % key)
        out = os.path.join(FINAL_DIR, '%s.png' % key)
        blend = os.path.join(BLEND_DIR, 'g2_%s.blend' % key)
        os.makedirs(FINAL_DIR, exist_ok=True)
        os.makedirs(BLEND_DIR, exist_ok=True)
    sc = build_scene(kind, tm, res, samples)
    if blend:
        try:
            bpy.ops.file.pack_all()
        except Exception as e:
            print('PACK_WARN', e, flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    sc = bpy.context.scene
    sc.render.filepath = raw
    sc.cycles.samples = samples
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)
    t1 = time.time()
    r = subprocess.run([VENV_PY, SCRIPT, '--paint-post', raw, out, kind, tm], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('paint-post failed:\n%s\n%s' % (r.stdout[-1200:], r.stderr[-2400:]))
    print(r.stdout.strip(), flush=True)
    if mode == 'final':
        r2 = subprocess.run([VENV_PY, SCRIPT, '--downscale', out, kind], capture_output=True, text=True)
        if r2.returncode != 0:
            raise RuntimeError('downscale failed:\n%s\n%s' % (r2.stdout[-800:], r2.stderr[-1600:]))
        print(r2.stdout.strip(), flush=True)
    post_s = time.time() - t1
    total = render_s + post_s
    print('DONE %s render=%.2fs post=%.2fs total=%.2fs -> %s' % (key, render_s, post_s, total, out), flush=True)
    det = {'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2), 'total_seconds': round(total, 2),
           'resolution': [res, res], 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
           'view_transform': 'Standard', 'denoiser': 'OPENIMAGEDENOISE', 'transparent': (kind == 'card'),
           'raw': raw, 'output': out, 'blend': blend}
    return key, total, det


# ---------------------------------------------------------------------------
#  venv-python side: watercolor post + overlays
# ---------------------------------------------------------------------------
def _world_grid(W, H):
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x = (xx + 0.5) / W * WBOARD - WBOARD / 2.0
    y = WBOARD / 2.0 - (yy + 0.5) / H * WBOARD
    return xx, yy, x, y


def _to_px(x, y, W, H, S=1.0):
    return ((x + WBOARD / 2.0) / WBOARD * W * S, (WBOARD / 2.0 - y) / WBOARD * H * S)


def _rrect_mask(x, y, half, rad, soft=0.03):
    import numpy as np
    dx = np.abs(x) - (half - rad)
    dy = np.abs(y) - (half - rad)
    d = np.sqrt(np.maximum(dx, 0.0) ** 2 + np.maximum(dy, 0.0) ** 2) + np.minimum(np.maximum(dx, dy), 0.0) - rad
    return np.clip(0.5 - d / soft, 0.0, 1.0)


def _wobble_poly(pts, amp, seed, closed=False, step=0.16):
    P = list(pts)
    if closed:
        P = P + [P[0]]
    out = []
    for i in range(len(P) - 1):
        x0, y0 = P[i]
        x1, y1 = P[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L / step))
        nx = -(y1 - y0) / (L + 1e-9)
        ny = (x1 - x0) / (L + 1e-9)
        for k in range(n):
            t = k / n
            s = i * 1.31 + t
            off = amp * (0.52 * math.sin(s * 4.7 + seed) + 0.30 * math.sin(s * 10.9 + seed * 2.3) + 0.18 * math.sin(s * 21.3 + seed * 0.7))
            out.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
    out.append(P[-1])
    return out


def _draw_strokes(strokes, W, H, S=2):
    """strokes: list of (pts_world, (r,g,b), alpha, width_px, closed)."""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for st in strokes:
        if len(st) == 5:
            pts, col, alpha, width, closed = st
        else:
            pts, col, alpha, width = st
            closed = False
        P = [_to_px(x, y, W, H, S) for (x, y) in pts]
        if closed:
            P = P + [P[0]]
        w = max(1, int(round(width * S)))
        c = (int(col[0] * 255 + 0.5), int(col[1] * 255 + 0.5), int(col[2] * 255 + 0.5), int(alpha * 255 + 0.5))
        dr.line(P, fill=c, width=w, joint='curve')
        rr = w / 2.0
        for (px, py) in P:
            dr.ellipse((px - rr, py - rr, px + rr, py + rr), fill=c)
    return im.resize((W, H), Image.LANCZOS)


def _comp_overlay(rgb, ov_img, mod=None):
    import numpy as np
    ov = np.asarray(ov_img).astype(np.float32) / 255.0
    a = ov[..., 3]
    col = ov[..., :3]
    if mod is not None:
        a = a * mod
    a = np.clip(a, 0.0, 1.0)[..., None]
    return rgb * (1.0 - a) + col * a


def _rr_pts(half, rad, n=14):
    return [(x, y) for (x, y) in C.round_rect_outline(2 * half, 2 * half, rad, n)]


def _wash_tooth(rgb, rng, night, H, W, wash_k=1.0, tooth_k=1.0):
    import numpy as np
    big = C._noise_field(max(12.0, H / 14.0), rng, H, W)
    mid = C._noise_field(max(5.0, H / 62.0), rng, H, W)
    small = C._noise_field(max(1.5, H / 220.0), rng, H, W)
    dw = wash_k * (0.016 * big + 0.009 * mid + 0.004 * small)
    rgb[..., 0] = rgb[..., 0] * (1.0 + 0.86 * dw)
    rgb[..., 1] = rgb[..., 1] * (1.0 + 0.96 * dw)
    rgb[..., 2] = rgb[..., 2] * (1.0 + 1.26 * dw)
    hue = C._noise_field(max(10.0, H / 16.0), rng, H, W)
    rgb[..., 0] *= 1.0 + 0.016 * hue
    rgb[..., 2] *= 1.0 - 0.018 * hue
    fine = C._noise_field(0.70, rng, H, W)
    med = C._noise_field(2.2, rng, H, W)
    coarse = C._noise_field(6.0, rng, H, W)
    fib_h = C._noise_field(5.0, rng, H, W, sigma_y=0.68)
    fib_v = C._noise_field(0.68, rng, H, W, sigma_y=4.6)
    tooth = 0.50 * fine + 0.27 * med + 0.13 * coarse + 0.10 * (fib_h + fib_v) * 0.7
    tooth = (tooth - tooth.mean()) / (tooth.std() + 1e-6)
    ta = (0.036 if not night else 0.042) * tooth_k * (1.0 if not night else 0.85)
    rgb = rgb * (1.0 + ta * tooth)[..., None]
    paper_col = np.array([1.0, 0.97, 0.90] if not night else [0.80, 0.80, 0.96], dtype=np.float32)
    dry = np.clip(tooth * 0.85 - 0.64, 0.0, 1.6) * (0.008 if not night else 0.010) * tooth_k
    rgb = rgb + paper_col[None, None, :] * dry[..., None] * (0.55 + 0.45 * (1.0 - rgb))
    speck = np.clip(fine - 0.95, 0.0, 2.2) * np.clip(0.55 + 0.5 * med, 0.0, 1.4)
    rgb = rgb * (1.0 - (0.018 if not night else 0.014) * tooth_k * speck)[..., None]
    return rgb


def _bloom(rgb, night, strength=0.55, lo=0.74, hi=0.985):
    import numpy as np
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    if night:
        bright = C._smoothstep(lum, lo, hi)
        g1 = C._gblur(bright, 4.0)
        g2 = C._gblur(bright, 13.0)
        g3 = C._gblur(bright, 30.0)
        glow = np.clip(0.50 * g1 + 0.35 * g2 + 0.15 * g3, 0.0, None)
        gc = np.array([1.0, 0.80, 0.46], dtype=np.float32)
        rgb = rgb + gc[None, None, :] * (glow * strength)[..., None]
    else:
        bright = C._smoothstep(lum, 0.93, 1.0)
        glow = 0.55 * C._gblur(bright, 5.0) + 0.45 * C._gblur(bright, 14.0)
        gc = np.array([1.0, 0.93, 0.79], dtype=np.float32)
        rgb = rgb + gc[None, None, :] * (glow * 0.025)[..., None]
    return rgb


def paint_board(raw, out, tm):
    import numpy as np
    from PIL import Image
    night = (tm == 'night')
    arr = C._load_rgba(raw)
    H, W = arr.shape[:2]
    rgb = arr[..., :3].astype(np.float32).copy()
    rng = np.random.default_rng((SEED + (211 if night else 31)) & 0x7FFFFFFF)
    xx, yy, x, y = _world_grid(W, H)
    def dbg(nm, a):
        if os.environ.get('MONO_DEBUG'):
            Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype('uint8'), 'RGB').save(os.path.join(WORK, 'dbg_%s_%s.png' % (tm, nm)))
            print('DBG', nm, 'paper mean', a[300:700, 300:700].mean(axis=(0, 1)).round(3), 'std', a[300:700, 300:700].std(axis=(0, 1)).round(3), flush=True)

    # 1) watercolor wash + paper tooth
    rgb = _wash_tooth(rgb, rng, night, H, W, wash_k=0.17 if not night else 1.0, tooth_k=0.28 if not night else 0.88)
    dbg('1wash', rgb)

    # 2) gentle directional light + edge vignette (clean bright centre, deeper edges)
    g = 1.0 + (0.030 if not night else 0.050) * (-0.6 * x / 5.0 + 0.6 * y / 5.0)
    rgb = rgb * g[..., None]
    d = np.sqrt((x / 5.0) ** 2 + ((y - 0.05) / 5.0) ** 2) / 1.4142
    vig = np.clip((d - 0.30) / 0.70, 0.0, 1.0) ** 1.5
    if not night:
        vt = np.array([0.86, 0.78, 0.66], dtype=np.float32)
        rgb = rgb * (1.0 - 0.15 * vig[..., None] * (1.0 - vt))
    else:
        vt = np.array([0.50, 0.48, 0.78], dtype=np.float32)
        rgb = rgb * (1.0 - 0.24 * vig[..., None] * (1.0 - vt))

    dbg('2vig', rgb)

    # 3) faint checker tint on the 7x7 cells + soft grid
    GRID = 3.95
    CELL = 2.0 * GRID / 7.0
    tint_n = C._noise_field(max(8.0, H / 24.0), rng, H, W)
    ch_col = np.array([0.93, 0.80, 0.56] if not night else [0.56, 0.53, 0.90], dtype=np.float32)
    ch_a = 0.036 if not night else 0.050
    for i in range(7):
        for j in range(7):
            if (i + j) % 2 == 1:
                cx = -GRID + CELL * (i + 0.5)
                cy = -GRID + CELL * (j + 0.5)
                mask = _rrect_mask(x - cx, y - cy, CELL / 2.0 - 0.050, 0.14, soft=0.035)
                a = (ch_a * mask * np.clip(0.85 + 0.30 * tint_n, 0.4, 1.6))[..., None]
                rgb = rgb * (1.0 - a) + ch_col[None, None, :] * a

    dbg('3checker', rgb)

    # 4) hand-painted 7x7 grid lines (boundary slightly stronger, inner faint)
    mod_lines = np.clip(0.62 + 0.52 * np.clip(0.5 + 0.38 * C._noise_field(max(6.0, H / 80.0), rng, H, W), 0.0, 1.0), 0.45, 1.20)
    grid_col = (0.71, 0.55, 0.34) if not night else (0.95, 0.79, 0.52)
    border_col = (0.66, 0.49, 0.27) if not night else (0.97, 0.82, 0.54)
    inner_strokes = []
    outer_strokes = []
    for k in range(8):
        c = -GRID + k * CELL
        is_edge = (k == 0 or k == 7)
        vpts = _wobble_poly([(c, -GRID), (c, GRID)], 0.017, 1.7 + k * 3.1, step=0.17)
        hpts = _wobble_poly([(-GRID, c), (GRID, c)], 0.017, 8.4 + k * 2.7, step=0.17)
        if is_edge:
            outer_strokes += [(vpts, border_col, 0.30 if not night else 0.26, 2.2), (hpts, border_col, 0.30 if not night else 0.26, 2.2)]
        else:
            inner_strokes += [(vpts, grid_col, 0.19 if not night else 0.15, 1.55), (hpts, grid_col, 0.19 if not night else 0.15, 1.55)]
    if inner_strokes:
        ov = _draw_strokes(inner_strokes, W, H, S=2)
        rgb = _comp_overlay(rgb, ov, mod=mod_lines)
    ov = _draw_strokes(outer_strokes, W, H, S=2)
    rgb = _comp_overlay(rgb, ov, mod=np.clip(0.72 + 0.35 * mod_lines, 0.5, 1.2))

    dbg('4grid', rgb)

    # 5) painted rounded border (double line) on paper
    b1 = _wobble_poly(_rr_pts(4.145, 0.46, 14), 0.013, 4.2, closed=True, step=0.16)
    b2 = _wobble_poly(_rr_pts(4.055, 0.44, 14), 0.011, 9.6, closed=True, step=0.16)
    if not night:
        bs = [(b1, (0.71, 0.49, 0.24), 0.58, 3.0), (b2, (0.82, 0.62, 0.36), 0.42, 1.25)]
    else:
        bs = [(b1, (0.98, 0.80, 0.49), 0.64, 3.0), (b2, (1.0, 0.90, 0.66), 0.40, 1.25)]
    ovb = _draw_strokes(bs, W, H, S=2)
    rgb = _comp_overlay(rgb, ovb, mod=np.clip(0.80 + 0.28 * mod_lines, 0.6, 1.15))
    # small corner accents at grid corners (honey dots)
    dots = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            dots.append((sx * 3.95, sy * 3.95))
    # tiny painted "+" corner ticks inside border corners
    tick = 0.085
    tstrokes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 4.30, sy * 4.30
            tstrokes.append(([(cx - tick, cy), (cx + tick, cy)], (0.73, 0.52, 0.27) if not night else (0.98, 0.82, 0.52), 0.62, 2.3))
            tstrokes.append(([(cx, cy - tick), (cx, cy + tick)], (0.73, 0.52, 0.27) if not night else (0.98, 0.82, 0.52), 0.62, 2.3))
    ovt = _draw_strokes(tstrokes, W, H, S=2)
    rgb = _comp_overlay(rgb, ovt)

    dbg('5border', rgb)

    # 6) night bloom around gold / emissive accents
    rgb = _bloom(rgb, night, strength=0.58, lo=0.72, hi=0.985)

    # 7) tone polish
    lum = (rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32))[..., None]
    sat = 1.04 if not night else 1.10
    rgb = lum + (rgb - lum) * sat
    if not night:
        rgb = rgb * 0.985 + np.array([0.004, 0.003, 0.001], dtype=np.float32)
    else:
        low = np.clip(1.0 - lum, 0.0, 1.0)
        rgb = rgb + np.array([0.008, 0.008, 0.028], dtype=np.float32) * low * 0.9
    rgb = np.clip(rgb, 0.0, 1.0)
    out_arr = np.concatenate([rgb, np.ones((H, W, 1), dtype=np.float32)], axis=2)
    C._save_rgba(out_arr, out)
    yy2, xx2 = np.where(out_arr[..., 3] > 0.5)
    lumv = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    print('BOARD_PAINTED %s %dx%d mean_lum=%.3f p05=%.3f p95=%.3f mean_rgb=%s' % (
        out, W, H, float(lumv.mean()), float(np.percentile(lumv, 5)), float(np.percentile(lumv, 95)),
        [round(float(v), 3) for v in rgb.reshape(-1, 3).mean(axis=0)]))


def paint_card(raw, out, tm):
    import numpy as np
    from PIL import Image
    night = (tm == 'night')
    arr = C._load_rgba(raw)
    H, W = arr.shape[:2]
    rgb = arr[..., :3].astype(np.float32).copy()
    A = arr[..., 3].astype(np.float32).copy()
    rng = np.random.default_rng((SEED + (311 if night else 41)) & 0x7FFFFFFF)
    xx, yy, x, y = _world_grid(W, H)

    # 1) gentle paper wash + tooth (custom light post; keeps flat card clean for DOM text)
    rgb = _wash_tooth(rgb, rng, night, H, W, wash_k=0.55 if not night else 1.0, tooth_k=0.55 if not night else 0.85)

    # 2) warm light gradient inside the card
    g = 1.0 + (0.035 if not night else 0.055) * (-0.55 * x / 4.5 + 0.55 * y / 4.5)
    rgb = rgb * g[..., None]

    # 3) watercolor edge pooling at the card silhouette
    Ab1 = C._gblur(A, 2.5)
    Ab2 = C._gblur(A, 8.0)
    e = np.clip(0.70 * np.clip((A - Ab1) * 2.2, 0.0, 1.0) + 0.42 * np.clip((A - Ab2) * 1.9, 0.0, 1.0), 0.0, 1.0) * (A > 0.04)
    etint = np.array([0.84, 0.76, 0.66] if not night else [0.60, 0.62, 0.92], dtype=np.float32)
    rgb = rgb * (1.0 - 0.44 * e[..., None] * (1.0 - etint))
    # soft inner edge shading (keeps centre clean)
    edge_d = np.clip((np.maximum(np.abs(x), np.abs(y)) - 3.55) / 0.95, 0.0, 1.0) ** 1.8
    if not night:
        e2 = np.array([0.88, 0.80, 0.68], dtype=np.float32)
        rgb = rgb * (1.0 - 12.0 / 100.0 * edge_d[..., None] * (1.0 - e2))
    else:
        e2 = np.array([0.55, 0.53, 0.82], dtype=np.float32)
        rgb = rgb * (1.0 - 0.18 * edge_d[..., None] * (1.0 - e2))
    inner = (A > 0.02).astype(np.float32)

    # 4) painted double border (hand-wobbled rounded rect)
    mod = np.clip(0.74 + 0.42 * np.clip(0.5 + 0.40 * C._noise_field(max(5.0, H / 60.0), rng, H, W), 0.0, 1.0), 0.55, 1.18)
    b1 = _wobble_poly(_rr_pts(4.125, 0.50, 14), 0.012, 5.3, closed=True, step=0.15)
    b2 = _wobble_poly(_rr_pts(4.025, 0.47, 14), 0.010, 11.1, closed=True, step=0.15)
    if not night:
        bs = [(b1, (0.72, 0.50, 0.25), 0.64, 2.9), (b2, (0.83, 0.63, 0.38), 0.46, 1.25)]
    else:
        bs = [(b1, (0.98, 0.80, 0.49), 0.70, 2.9), (b2, (1.0, 0.90, 0.66), 0.44, 1.25)]
    ovb = _draw_strokes(bs, W, H, S=2)
    rgb = _comp_overlay(rgb, ovb, mod=mod * inner)

    # 5) small honey/gold dots top & bottom centre
    dot_col = np.array([0.80, 0.60, 0.30] if not night else [1.0, 0.86, 0.55], dtype=np.float32)
    for (dxp, dyp, dr, da) in ((-0.60, 4.08, 0.048, 0.74), (0.0, 4.08, 0.058, 0.82), (0.60, 4.08, 0.048, 0.74),
                               (-0.60, -4.08, 0.048, 0.74), (0.0, -4.08, 0.058, 0.82), (0.60, -4.08, 0.048, 0.74)):
        gd = np.exp(-(((x - dxp) ** 2 + (y - dyp) ** 2) / (dr * dr)))
        a = (np.clip(gd * 1.2, 0.0, 1.0) * da * inner)[..., None]
        rgb = rgb * (1.0 - a) + dot_col[None, None, :] * a

    # 6) tiny four-point sparkles (day: honey; night: luminous gold)
    def spark(cx, cy, size, strength, col):
        gx = np.exp(-((x - cx) / (size * 2.1)) ** 2) * np.exp(-((y - cy) / (size * 0.55)) ** 2)
        gy = np.exp(-((x - cx) / (size * 0.55)) ** 2) * np.exp(-((y - cy) / (size * 2.1)) ** 2)
        sp = np.clip(gx + gy, 0.0, 1.0) * strength
        return rgb * (1.0 - sp[..., None]) + np.array(col, dtype=np.float32)[None, None, :] * sp[..., None]

    if not night:
        rgb = spark(-3.42, 3.46, 0.11, 0.62, (0.86, 0.66, 0.33))
        rgb = spark(3.92, 3.92, 0.085, 0.58, (0.86, 0.66, 0.33))
        rgb = spark(3.92, -3.92, 0.08, 0.52, (0.86, 0.66, 0.33))
    else:
        rgb = spark(-3.86, 3.42, 0.12, 0.92, (1.0, 0.86, 0.55))
        rgb = spark(3.92, 3.92, 0.10, 0.90, (1.0, 0.86, 0.55))
        rgb = spark(3.92, -3.92, 0.09, 0.85, (1.0, 0.86, 0.55))
        rgb = spark(-3.92, -3.92, 0.08, 0.75, (1.0, 0.86, 0.55))

    # 7) bloom around gold / emissive ornaments
    rgb = _bloom(rgb, night, strength=0.60, lo=0.72, hi=0.985)

    # 8) tone polish
    lum = (rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32))[..., None]
    rgb = lum + (rgb - lum) * (1.05 if not night else 1.09)
    if not night:
        rgb = rgb * 0.995 + np.array([0.006, 0.004, 0.001], dtype=np.float32)
    rgb = np.clip(rgb, 0.0, 1.0)

    # 9) watercolor bleed fringe outside the silhouette + final alpha
    Ab3 = C._gblur(A, 2.0)
    pm = rgb * A[..., None]
    den = np.maximum(C._gblur(A, 2.4), 1e-3)
    near = C._gblur(pm, 2.4) / den[..., None]
    fr = np.clip((Ab3 - A) * 1.55, 0.0, 1.0) * np.clip(0.60 + 0.45 * C._noise_field(3.6, rng, H, W), 0.0, 1.35)
    fr_a = np.clip(fr * 0.34, 0.0, 0.82) * (A < 0.995)
    paper_light = np.array([1.0, 0.97, 0.90] if not night else [0.70, 0.72, 0.96], dtype=np.float32)
    fcol = np.clip(0.65 * near + 0.35 * paper_light[None, None, :], 0.0, 1.0)
    P = rgb * A[..., None] + fcol * (fr_a * (1.0 - A))[..., None]
    A_out = np.clip(A + fr_a * (1.0 - A), 0.0, 1.0)
    A_out[A_out < 0.004] = 0.0
    rgb_out = P / np.maximum(A_out, 1e-4)[..., None]
    rgb_out = np.clip(rgb_out, 0.0, 1.0)
    rgb_out[A_out <= 0.0] = 0.0
    out_arr = np.concatenate([rgb_out, A_out[..., None]], axis=2)
    C._save_rgba(out_arr, out)
    inside = A_out > 0.5
    lumv = rgb_out @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    ys, xs = np.where(A_out > 0.02)
    print('CARD_PAINTED %s %dx%d mean_lum=%.3f p05=%.3f p95=%.3f bbox=%d,%d-%d,%d corner_a=%.3f' % (
        out, W, H, float(lumv[inside].mean()), float(np.percentile(lumv[inside], 5)), float(np.percentile(lumv[inside], 95)),
        xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, float(A_out[0, 0])))


def downscale(out, kind):
    from PIL import Image
    os.makedirs(SIZES_DIR, exist_ok=True)
    name = os.path.basename(out)
    if kind == 'board':
        tw = 768
    else:
        tw = 256
    im = Image.open(out)
    if kind == 'card':
        im = im.convert('RGBA')
    else:
        im = im.convert('RGB') if im.mode == 'RGB' else im.convert('RGBA')
    im2 = im.resize((tw, tw), Image.LANCZOS)
    dst = os.path.join(SIZES_DIR, '%s_%d.png' % (os.path.splitext(name)[0], tw))
    im2.save(dst, optimize=True)
    print('DOWNSCALED %s -> %s (%dx%d, %s)' % (out, dst, tw, tw, im2.mode))


def verify():
    import numpy as np
    from PIL import Image
    os.makedirs(CHECK_DIR, exist_ok=True)
    files = {}
    for tm in ('day', 'night'):
        files['mono_board_bg_%s' % tm] = os.path.join(FINAL_DIR, 'mono_board_bg_%s.png' % tm)
        files['mono_property_card_%s' % tm] = os.path.join(FINAL_DIR, 'mono_property_card_%s.png' % tm)
    out = {}
    imgs = {}
    for key, p in files.items():
        im = Image.open(p)
        arr = np.asarray(im.convert('RGBA')).astype(np.float32) / 255.0
        H, W = arr.shape[:2]
        a = arr[..., 3]
        rgb = arr[..., :3]
        st = {'file': p, 'size': [W, H], 'mode': im.mode, 'bytes': os.path.getsize(p)}
        st['alpha_min'] = round(float(a.min()), 4)
        st['alpha_max'] = round(float(a.max()), 4)
        st['corner_alpha'] = [round(float(a[0, 0]), 4), round(float(a[0, W - 1]), 4), round(float(a[H - 1, 0]), 4), round(float(a[H - 1, W - 1]), 4)]
        st['opaque'] = bool(a.min() > 0.98)
        st['transparent_frac'] = round(float((a < 0.02).mean()), 4)
        if a.min() < 0.5:
            ys, xs = np.where(a > 0.02)
            st['bbox'] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
            st['margin_frac'] = [round(float(xs.min()) / W, 4), round(float(W - 1 - xs.max()) / W, 4), round(float(ys.min()) / H, 4), round(float(H - 1 - ys.max()) / H, 4)]
        msk = a > 0.5
        lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        st['mean_lum'] = round(float(lum[msk].mean()), 3)
        st['p05_lum'] = round(float(np.percentile(lum[msk], 5)), 3)
        st['p95_lum'] = round(float(np.percentile(lum[msk], 95)), 3)
        st['mean_rgb'] = [round(float(v), 3) for v in rgb[msk].mean(axis=0)]
        st['unique_colors'] = int(len(np.unique((arr * 255).astype('uint8').reshape(-1, 4), axis=0)))
        out[key] = st
        imgs[key] = (rgb, a, W, H)
    # check images
    CREAM = (253, 246, 228)
    for tm in ('day', 'night'):
        for key in ('mono_board_bg_%s' % tm, 'mono_property_card_%s' % tm):
            rgb, a, W, H = imgs[key]
            bg = np.array(CREAM, dtype=np.float32) / 255.0
            comp = rgb * a[..., None] + bg[None, None, :] * (1 - a[..., None])
            im = Image.fromarray((np.clip(comp, 0, 1) * 255 + 0.5).astype('uint8'), 'RGB')
            im.save(os.path.join(CHECK_DIR, '%s_on_cream.png' % key), optimize=True)
            for tw in (256, 128):
                im.resize((tw, tw), Image.LANCZOS).save(os.path.join(CHECK_DIR, '%s_%d_on_cream.png' % (key, tw)), optimize=True)
    # contact sheet: boards 512 + cards 256 side by side
    tiles = []
    for tm in ('day', 'night'):
        rgb, a, W, H = imgs['mono_board_bg_%s' % tm]
        tiles.append(Image.fromarray((np.clip(rgb * a[..., None] + (np.array(CREAM, dtype=np.float32) / 255.0)[None, None, :] * (1 - a[..., None]), 0, 1) * 255 + 0.5).astype('uint8'), 'RGB').resize((384, 384), Image.LANCZOS))
    sheet = Image.new('RGB', (384 * 2 + 16 * 3, 384 + 32), CREAM)
    for i, t in enumerate(tiles):
        sheet.paste(t, (16 + i * (384 + 16), 16))
    sheet.save(os.path.join(CHECK_DIR, 'contact_board_384.png'), optimize=True)
    tiles2 = []
    for tm in ('day', 'night'):
        rgb, a, W, H = imgs['mono_property_card_%s' % tm]
        tiles2.append(Image.fromarray((np.clip(rgb * a[..., None] + (np.array((27, 23, 54), dtype=np.float32) / 255.0)[None, None, :] * (1 - a[..., None]), 0, 1) * 255 + 0.5).astype('uint8'), 'RGB').resize((256, 256), Image.LANCZOS))
    sheet2 = Image.new('RGB', (256 * 2 + 16 * 3, 256 + 32), (27, 23, 54))
    for i, t in enumerate(tiles2):
        sheet2.paste(t, (16 + i * (256 + 16), 16))
    sheet2.save(os.path.join(CHECK_DIR, 'contact_card_256_on_navy.png'), optimize=True)
    json.dump(out, open(os.path.join(WORK, 'verify.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='final')
    ap.add_argument('--which', default='board,card')
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--res', type=int, default=1024)
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--tag', default='')
    ap.add_argument('--paint-post', nargs=4, default=None)
    ap.add_argument('--downscale', nargs=2, default=None)
    ap.add_argument('--verify', action='store_true')
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)
    if args.paint_post:
        raw, out, kind, tm = args.paint_post
        if kind == 'board':
            paint_board(raw, out, tm)
        else:
            paint_card(raw, out, tm)
        return
    if args.downscale:
        downscale(args.downscale[0], args.downscale[1])
        return
    if args.verify:
        verify()
        return
    if not HAS_BPY:
        raise SystemExit('bpy required for render modes')
    for d in (WORK, PREVIEW_DIR, CHECK_DIR):
        os.makedirs(d, exist_ok=True)
    which = [w.strip() for w in args.which.split(',') if w.strip()]
    times = [t.strip() for t in args.times.split(',') if t.strip()]
    print('G2_MONO_P1_START mode=%s which=%s times=%s res=%d samples=%d seed=%d' % (args.mode, which, times, args.res, args.samples, SEED), flush=True)
    for kind in which:
        for tm in times:
            res = args.res if kind == 'board' else (512 if args.mode == 'final' else args.res)
            key, total, det = run_asset(kind, tm, args.mode, res, args.samples, args.tag)
            if args.mode == 'final':
                merge_json(os.path.join(WORK, 'timings.json'), {key: round(total, 1)})
                merge_json(os.path.join(WORK, 'timings_detail.json'), {key: det})
    print('G2_MONO_P1_ALL_DONE', flush=True)


if __name__ == '__main__':
    main()
