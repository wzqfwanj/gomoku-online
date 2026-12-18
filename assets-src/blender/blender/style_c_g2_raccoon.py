#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch2 - Style C watercolor 3D - 浣熊掌柜阿财 char_raccoon + avatar_raccoon
Usage (Blender 4.5.17 LTS, Cycles CPU only, threads=8):
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_raccoon.py -- \
      --mode final --which day,night,avatar --res 1024 --res-y 896 --samples 72
  ... --mode preview --which day,night,avatar --res 512 --res-y 448 --samples 24 --tag t1
  ... --mode final --which day --reframe        (force re-frame)
  /home/ai_infra/venv/bin/python style_c_g2_raccoon.py --verify        (self-check + contact sheets)
  /home/ai_infra/venv/bin/python style_c_g2_raccoon.py --compose-avatar <post.png> <out.png>
Outputs:
  out/final/c_watercolor/characters/char_raccoon_{day,night}.png (1024x896 RGBA transparent)
  out/final/c_watercolor/characters/avatar_raccoon.png (512x512 RGBA, cream watercolor disc + honey ring)
  out/blend/g2_char_raccoon_{day,night}.blend (packed), out/blend/g2_avatar_raccoon.blend
  work/g2_raccoon/{raw_*,timings.json,timings_detail.json,verify.json,check/*,preview/*}
Fixed seed 20261218; day/night share camera & geometry, only lights/palette/night accents differ.
"""
import os
import sys
import math
import json
import time
import random
import argparse
import subprocess

ROOT = '/root/game-art'
WORK = os.path.join(ROOT, 'work/g2_raccoon')
PREVIEW_DIR = os.path.join(WORK, 'preview')
CHECK_DIR = os.path.join(WORK, 'check')
FINAL_DIR = os.path.join(ROOT, 'out/final/c_watercolor/characters')
BLEND_DIR = os.path.join(ROOT, 'out/blend')
VENV_PY = '/home/ai_infra/venv/bin/python'
SCRIPT = os.path.join(ROOT, 'blender/style_c_g2_raccoon.py')
SEED = 20261218
THREADS = 8

sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector, Matrix, Quaternion, Euler
    from mathutils import noise as mnoise
    HAS_BPY = True
except Exception:
    HAS_BPY = False

# ---------------------------------------------------------------------------
#  Palette (day / night)  -- brand C palette, raccoon shopkeeper 阿财
# ---------------------------------------------------------------------------
PAL_DAY = {
    'fur': '#A89482', 'fur_dark': '#79675B', 'fur_light': '#CDBCA8',
    'mask': '#4E3E3A', 'mask_dark': '#362A28', 'mask_light': '#6B5650',
    'cream': '#FFF1D8', 'cream_soft': '#F6E2C0',
    'blush': '#EE9296',
    'honey': '#E9AD45', 'honey_light': '#F6C77A', 'honey_dark': '#B77C26',
    'berry': '#C04455', 'berry_deep': '#8E2A3D', 'berry_light': '#DE6E78',
    'ink': '#3A2A20', 'ink_soft': '#5A4234',
    'moss': '#7FA36B', 'moss_deep': '#4F7F63', 'moss_light': '#A6C28A',
    'wood': '#9A7352', 'wood_dark': '#7A5638',
    'grass': '#8FBE84', 'grass_dark': '#5F9C6E',
    'leaf': '#5F9C6E', 'leaf_dark': '#3F7E5C', 'leaf_light': '#8FBE84',
    'mush_red': '#C9483F', 'mush_stem': '#FFF1D8', 'mush_spot': '#FFFAF0',
    'petal': '#FFF9EC', 'petal_center': '#F3C56B',
    'gold': '#F0B94E', 'gold_light': '#FFE08A', 'gold_dark': '#C0862C',
    'bear': '#C98F55', 'bear_light': '#E6B67E', 'bear_dark': '#9A6A3E',
    'bear_belly': '#F3D9B4', 'bear_muzzle': '#FBEBCF',
    'moon': '#FFE5A8', 'star': '#FFE08A', 'firefly': '#FFE08A',
    'butterfly_a': '#F3C56B', 'butterfly_b': '#EFA5AC', 'butterfly_body': '#4A362A',
    'iris': '#C98A3C', 'iris_light': '#F3C87A', 'iris_dark': '#8A5A22',
    'page': '#FFF8EA', 'page_line': '#6A4A32',
}
PAL_NIGHT = {
    'fur': '#A99A94', 'fur_dark': '#77676A', 'fur_light': '#CDC0B8',
    'mask': '#463B44', 'mask_dark': '#2F2732', 'mask_light': '#63545C',
    'cream': '#F6E9D8', 'cream_soft': '#EAD6C2',
    'blush': '#E58A90',
    'honey': '#EFB866', 'honey_light': '#F6C77A', 'honey_dark': '#B98A4A',
    'berry': '#D9616F', 'berry_deep': '#A84459', 'berry_light': '#E88A92',
    'ink': '#2A1C22', 'ink_soft': '#4A3640',
    'moss': '#5E9486', 'moss_deep': '#3E6C76', 'moss_light': '#8FBE9E',
    'wood': '#6E5058', 'wood_dark': '#4E3848',
    'grass': '#6BA28C', 'grass_dark': '#4C8377',
    'leaf': '#4C8A82', 'leaf_dark': '#2F6068', 'leaf_light': '#7FB8A2',
    'mush_red': '#D9616F', 'mush_stem': '#F0DFCC', 'mush_spot': '#FFE9B8',
    'petal': '#F7E8D0', 'petal_center': '#F6C77A',
    'gold': '#F6C25E', 'gold_light': '#FFE08A', 'gold_dark': '#C0903C',
    'bear': '#C68E60', 'bear_light': '#E4B47E', 'bear_dark': '#966A4E',
    'bear_belly': '#F0D6BC', 'bear_muzzle': '#F8E4CC',
    'moon': '#FFE5A8', 'star': '#FFE08A', 'firefly': '#FFE08A',
    'butterfly_a': '#F3C56B', 'butterfly_b': '#E2707C', 'butterfly_body': '#2E2630',
    'iris': '#E0A650', 'iris_light': '#FFE0A0', 'iris_dark': '#9A6A2A',
    'page': '#F3E3CC', 'page_line': '#5A4038',
}
TRI_OVERRIDE = {
    'cream': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
    'cream_soft': dict(dk=0.80, ltv=0.32, sat_l=0.74, sat_d=1.22),
    'bear_belly': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.22),
    'bear_muzzle': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.22),
    'page': dict(dk=0.80, ltv=0.32, sat_l=0.75, sat_d=1.20),
    'mush_stem': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
    'petal': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
    'gold_light': dict(dk=0.80, ltv=0.30, sat_l=0.74, sat_d=1.20),
    'honey_light': dict(dk=0.80, ltv=0.34, sat_l=0.76, sat_d=1.18),
}


def wmat(name, key, **kw):
    pal = PAL_NIGHT if C.NIGHT else PAL_DAY
    tri = C.auto_tri(pal[key], **TRI_OVERRIDE.get(key, {}))
    return C.wc_mat(name, tri[0], tri[1], tri[2], tri[3], **kw)


# ---------------------------------------------------------------------------
#  Camera
# ---------------------------------------------------------------------------
TARGET_C = (-0.04, 0.0, 1.42)
OFFSET_C = (0.10, -1.0, 0.20)
ORTHO0_C = 3.75
DIST_C = 13.0
TARGET_A = (-0.19, 0.0, 1.94)
OFFSET_A = (0.045, -1.0, 0.075)
ORTHO_A = 2.85
DIST_A = 12.0
SPAN_C = 0.798
EXPOSURE_DAY = -0.30
EXPOSURE_NIGHT = -0.60


def make_fr(target, offset, ortho, dist):
    off = Vector(offset).normalized()
    target = Vector(target)
    loc = target + off * dist
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=ortho, dist=dist,
                target=list(target), offset=list(offset))


def default_fr_c():
    return make_fr(TARGET_C, OFFSET_C, ORTHO0_C, DIST_C)


def avatar_fr():
    return make_fr(TARGET_A, OFFSET_A, ORTHO_A, DIST_A)


# ---------------------------------------------------------------------------
#  Lights
# ---------------------------------------------------------------------------
def raccoon_lights(fr, night):
    tgt = Vector((-0.12, 0.0, 1.42))
    if not night:
        C.set_world('#FFF4E6', 0.46)
        C.area_light('key_sun', (4.9, -5.4, 6.8), tgt, 470, '#FFF1DE', size=7.5)
        C.area_light('fill_soft', (-5.6, -4.8, 3.0), tgt, 175, '#FFF8EE', size=8.0)
        C.area_light('rim_warm', (-1.6, 5.2, 6.0), tgt, 240, '#FFE8C4', size=6.5)
        C.area_light('top_air', (0.4, -0.8, 8.8), (0.0, 0.0, 1.1), 95, '#FFF4E8', size=7.0)
    else:
        C.set_world('#403C80', 0.84)
        C.area_light('key_moon', (-5.0, -5.2, 6.8), tgt, 840, '#BCCBFF', size=7.5)
        C.area_light('fill_dusk', (5.2, -4.6, 3.0), tgt, 400, '#B5A0FF', size=8.0)
        C.area_light('rim_gold', (1.8, 5.2, 5.8), tgt, 450, '#F6C77A', size=6.5)
        C.area_light('top_air', (0.0, -1.2, 8.8), (0.0, 0.0, 1.1), 135, '#A0ACFF', size=7.0)
        C.point_light('coin_warm', (0.46, -1.30, 1.36), 9, '#FFE0A0', radius=0.30)
        C.point_light('ledger_warm', (-0.74, -1.35, 1.02), 7, '#FFE0A0', radius=0.30)
        C.point_light('bear_warm', (1.06, -1.25, 1.00), 6, '#FFE0A0', radius=0.28)


# ---------------------------------------------------------------------------
#  Geometry builders
# ---------------------------------------------------------------------------
def grass_cluster(rng, tag, base, n, h, spread, mats_):
    for k in range(n):
        bx = base[0] + rng.uniform(-spread, spread)
        by = base[1] + rng.uniform(-spread * 0.6, spread * 0.6)
        H = h * rng.uniform(0.68, 1.22)
        lx = rng.uniform(-0.60, 0.60) * H
        ly = rng.uniform(-0.25, 0.25) * H
        pts = []
        for i in range(7):
            t = i / 6.0
            pts.append((bx + lx * t ** 1.7, by + ly * t ** 1.7, base[2] + H * t - 0.025 * math.sin(math.pi * t)))
        ws = [0.042, 0.066, 0.074, 0.066, 0.050, 0.030, 0.006]
        C.ribbon('blade_%s_%d' % (tag, k), pts, [w * rng.uniform(0.82, 1.20) for w in ws], rng.choice(mats_))


def leaf_sprig(rng, tag, base, tip, mat, lift=0.10, width=0.11):
    pts = C.leaf_pts(base, tip, lift=lift, n=7)
    ws = [width * 0.26, width * 0.62, width * 0.88, width, width * 0.84, width * 0.52, width * 0.24, 0.008]
    C.ribbon('leaf_' + tag, pts, ws, mat)


def star4(name, pos, r, mat, depth=0.028, thin=0.24):
    a = C.ellipsoid(name + '_h', pos, (r, depth, r * thin), mat, segs=14, rings=8)
    b = C.ellipsoid(name + '_v', pos, (r * thin, depth, r), mat, segs=14, rings=8)
    for o in (a, b):
        o.visible_shadow = False
        o.visible_diffuse = False
        o.visible_glossy = False
    return a


def cuff_ring(name, center, tangent, radius, tube_r, mat):
    t = Vector(tangent).normalized()
    ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    u = t.cross(ref).normalized()
    v = t.cross(u).normalized()
    c = Vector(center)
    pts = []
    for i in range(30):
        a = 2.0 * math.pi * i / 30
        pts.append(tuple(c + u * (radius * math.cos(a)) + v * (radius * math.sin(a))))
    return C.curve_obj(name, pts, tube_r, mat, cyclic=True, resolution=3)


def coin_front(name, pos, r, mm, rot_z=0.0, tilt=-0.10, mark='star', seed=0.0):
    """Upright coin facing the camera (-Y); root empty at pos, children local."""
    root = C.add_empty('coin_root_' + name, pos, (tilt, 0.0, rot_z))
    C.ellipsoid('coin_disc_' + name, (0.0, 0.0, 0.0), (r, r * 0.20, r), mm['gold'],
                wobble=0.045, seed=seed, subsurf=1, segs=34, rings=20, parent=root)
    pts = []
    for i in range(36):
        a = 2.0 * math.pi * i / 36
        rr = r * 0.80 + 0.004 * math.sin(3.0 * a + 0.5)
        pts.append((rr * math.cos(a), -r * 0.168, rr * math.sin(a)))
    C.curve_obj('coin_ring_' + name, pts, r * 0.070, mm['gold_light'], cyclic=True, resolution=3, parent=root)
    if mark == 'star':
        for j, (ax, az) in enumerate(((1.0, 0.0), (0.0, 1.0))):
            C.ellipsoid('coin_mark_%s_%d' % (name, j), (0.0, -r * 0.205, 0.0),
                        (r * (0.36 if j == 0 else 0.145), r * 0.060, r * (0.145 if j == 0 else 0.36)),
                        mm['gold_light'], segs=20, rings=10, wobble=0.06, seed=seed + 0.7 * j, parent=root)
    else:
        C.ellipsoid('coin_hole_' + name, (0.0, -r * 0.205, 0.0), (r * 0.31, r * 0.055, r * 0.31),
                    mm['gold_dark'], segs=24, rings=12, parent=root)
        C.ellipsoid('coin_hole_in_' + name, (0.0, -r * 0.245, 0.0), (r * 0.17, r * 0.035, r * 0.17),
                    mm['ink'], segs=20, rings=10, parent=root)
    return root


def coin_stack(name, base, r, n, mm, rng, seed=0.0):
    """Stack of flat-lying gold coins; top face gets ring + honey dot."""
    for k in range(n):
        dx = rng.uniform(-0.016, 0.016)
        dy = rng.uniform(-0.012, 0.012)
        C.ellipsoid('%s_%d' % (name, k), (base[0] + dx, base[1] + dy, base[2] + k * 0.076),
                    (r, r * 0.95, 0.052), mm['gold'], rot=(0.0, 0.0, rng.uniform(-0.25, 0.25)),
                    wobble=0.04, seed=seed + k * 1.3, subsurf=1, segs=30, rings=16)
    zt = base[2] + (n - 1) * 0.076 + 0.051
    pts = []
    for i in range(28):
        a = 2.0 * math.pi * i / 28
        pts.append((base[0] + r * 0.68 * math.cos(a), base[1] + r * 0.66 * math.sin(a), zt + 0.004))
    C.curve_obj(name + '_ring', pts, r * 0.055, mm['gold_light'], cyclic=True, resolution=2)
    C.ellipsoid(name + '_dot', (base[0], base[1], zt + 0.010), (r * 0.20, r * 0.19, r * 0.06),
                mm['gold_light'], segs=18, rings=10)


def build_raccoon(fr, avatar=False):
    night = C.NIGHT
    rng = random.Random(SEED + 177)
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    raccoon_lights(fr, night)

    # ---------------- materials ------------------------------------------
    em = 0.18 if not night else 0.21
    m_fur = wmat('rc_fur_m', 'fur', emission=em, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.60, edge_blend=0.40, point_fac=0.30, bump=0.09, bump_scale=34.0, grain=0.24)
    m_fur_d = wmat('rc_fur_d_m', 'fur_dark', emission=em - 0.02, mottle_scale=2.2, mottle_detail=4.0, edge_fac=0.58, point_fac=0.30, bump=0.09, bump_scale=34.0, grain=0.24)
    m_fur_l = wmat('rc_fur_l_m', 'fur_light', emission=em + 0.03, mottle_scale=2.6, edge_fac=0.52, bump=0.07, grain=0.16)
    m_mask = wmat('rc_mask_m', 'mask', emission=0.10 if not night else 0.13, mottle_scale=2.6, mottle_detail=4.0, edge_fac=0.45, edge_blend=0.36, bump=0.07, grain=0.20)
    m_mask_d = wmat('rc_mask_d_m', 'mask_dark', emission=0.08 if not night else 0.11, mottle_scale=2.6, mottle_detail=4.0, edge_fac=0.42, bump=0.07, grain=0.20)
    m_cream = wmat('rc_cream_m', 'cream', emission=em + 0.02, mottle_scale=2.4, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.36, point_fac=0.20, bump=0.07, bump_scale=36.0, grain=0.16)
    m_cream_s = wmat('rc_cream_s_m', 'cream_soft', emission=em + 0.01, mottle_scale=2.6, edge_fac=0.48, edge_blend=0.34, bump=0.06, grain=0.16)
    m_blush = wmat('rc_blush_m', 'blush', emission=0.46 if not night else 0.38, mottle_scale=3.4, edge_fac=0.36, edge_blend=0.30, bump=0.03, grain=0.08, rough=0.85)
    m_ink = wmat('rc_ink_m', 'ink', emission=0.08 if not night else 0.10, mottle_scale=5.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.55, spec=0.30)
    m_moss = wmat('rc_moss_m', 'moss', emission=em, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.38, point_fac=0.32, bump=0.09, bump_scale=34.0, grain=0.24)
    m_moss_d = wmat('rc_moss_d_m', 'moss_deep', emission=em - 0.02, mottle_scale=2.2, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.38, point_fac=0.32, bump=0.09, bump_scale=34.0, grain=0.24)
    m_moss_l = wmat('rc_moss_l_m', 'moss_light', emission=em + 0.05, mottle_scale=2.6, edge_fac=0.50, bump=0.07, grain=0.16)
    m_honey = wmat('rc_honey_m', 'honey', emission=0.40 if not night else 0.46, mottle_scale=3.0, edge_fac=0.45, point_fac=0.25, bump=0.06, grain=0.18)
    m_honey_l = wmat('rc_honey_l_m', 'honey_light', emission=0.50 if not night else 0.62, mottle_scale=3.5, edge_fac=0.40, bump=0.05, grain=0.14)
    m_honey_d = wmat('rc_honey_d_m', 'honey_dark', emission=0.24 if not night else 0.34, mottle_scale=3.0, edge_fac=0.48, bump=0.06, grain=0.18)
    m_berry = wmat('rc_berry_m', 'berry', emission=0.20 if not night else 0.24, mottle_scale=2.6, edge_fac=0.55, point_fac=0.3, bump=0.09, grain=0.24)
    m_berry_d = wmat('rc_berry_d_m', 'berry_deep', emission=0.18 if not night else 0.22, mottle_scale=2.6, edge_fac=0.52, bump=0.08, grain=0.24)
    m_gold = wmat('rc_gold_m', 'gold', emission=0.42 if not night else 0.58, mottle_scale=3.2, edge_fac=0.46, point_fac=0.22, bump=0.05, grain=0.14, rough=0.55, spec=0.30)
    m_gold_l = wmat('rc_gold_l_m', 'gold_light', emission=0.52 if not night else 0.72, mottle_scale=3.6, edge_fac=0.40, bump=0.04, grain=0.12, rough=0.50, spec=0.32)
    m_gold_d = wmat('rc_gold_d_m', 'gold_dark', emission=0.26 if not night else 0.38, mottle_scale=3.2, edge_fac=0.48, bump=0.05, grain=0.16, rough=0.60, spec=0.26)
    m_bear = wmat('rc_bear_m', 'bear', emission=0.24 if not night else 0.30, mottle_scale=2.2, mottle_detail=4.0, edge_fac=0.56, point_fac=0.28, bump=0.08, bump_scale=34.0, grain=0.22)
    m_bear_l = wmat('rc_bear_l_m', 'bear_light', emission=0.28 if not night else 0.34, mottle_scale=2.8, edge_fac=0.48, bump=0.07, grain=0.16)
    m_bear_d = wmat('rc_bear_d_m', 'bear_dark', emission=0.20 if not night else 0.26, mottle_scale=2.4, edge_fac=0.56, point_fac=0.26, bump=0.08, grain=0.22)
    m_bear_belly = wmat('rc_bear_belly_m', 'bear_belly', emission=0.28 if not night else 0.34, mottle_scale=3.0, edge_fac=0.44, edge_blend=0.32, bump=0.05, grain=0.14)
    m_bear_muz = wmat('rc_bear_muz_m', 'bear_muzzle', emission=0.30 if not night else 0.36, mottle_scale=3.2, edge_fac=0.42, edge_blend=0.32, bump=0.05, grain=0.14)
    m_wood = wmat('rc_wood_m', 'wood', emission=0.15 if not night else 0.20, mottle_scale=1.8, mottle_detail=4.5, edge_fac=0.60, edge_blend=0.38, point_fac=0.32, bump=0.12, bump_scale=30.0, grain=0.26)
    m_wood_d = wmat('rc_wood_d_m', 'wood_dark', emission=0.14 if not night else 0.19, mottle_scale=2.2, mottle_detail=4.5, edge_fac=0.58, point_fac=0.32, bump=0.12, bump_scale=30.0, grain=0.26)
    m_grass = wmat('rc_grass_m', 'grass', emission=0.17 if not night else 0.20, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.44, edge_blend=0.34, bump=0.09, bump_scale=28.0)
    m_grass_d = wmat('rc_grass_d_m', 'grass_dark', emission=0.15 if not night else 0.20, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.44, edge_blend=0.34, bump=0.09, bump_scale=28.0)
    m_leaf = wmat('rc_leaf_m', 'leaf', emission=0.16 if not night else 0.18, mottle_scale=3.0, edge_fac=0.44, bump=0.05, grain=0.16)
    m_leaf_d = wmat('rc_leaf_d_m', 'leaf_dark', emission=0.14 if not night else 0.17, mottle_scale=3.0, edge_fac=0.44, bump=0.05, grain=0.16)
    m_leaf_l = wmat('rc_leaf_l_m', 'leaf_light', emission=0.18 if not night else 0.20, mottle_scale=3.0, edge_fac=0.44, bump=0.05, grain=0.16)
    m_petal = wmat('rc_petal_m', 'petal', emission=0.24 if not night else 0.20, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9)
    m_petal_c = wmat('rc_petal_c_m', 'petal_center', emission=0.36 if not night else 0.78, mottle_scale=5.0, bump=0.05)
    m_mush_stem = wmat('rc_mush_stem_m', 'mush_stem', emission=0.22 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.12)
    m_mush_cap = wmat('rc_mush_cap_m', 'mush_red', emission=0.18 if not night else 0.22, mottle_scale=2.0, edge_fac=0.60, point_fac=0.30, bump=0.14)
    m_mush_spot = wmat('rc_mush_spot_m', 'mush_spot', emission=0.26 if not night else 0.88, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.12)
    m_bfly_a = wmat('rc_bfly_a_m', 'butterfly_a', emission=0.34, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15)
    m_bfly_b = wmat('rc_bfly_b_m', 'butterfly_b', emission=0.34, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15)
    m_bfly_dot = wmat('rc_bfly_dot_m', 'cream', emission=0.36, mottle_scale=5.0, edge_fac=0.35, bump=0.02, grain=0.10)
    m_bfly_body = wmat('rc_bfly_body_m', 'butterfly_body', emission=0.10, mottle_scale=6.0, bump=0.02, grain=0.10)
    m_page = wmat('rc_page_m', 'page', emission=0.30 if not night else 0.14, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.38, point_fac=0.25, bump=0.09, bump_scale=40.0, grain=0.22)
    m_book_ink = wmat('rc_book_ink_m', 'page_line', emission=0.10 if not night else 0.14, mottle_scale=5.0, edge_fac=0.20, bump=0.0, grain=0.10, rough=0.7, spec=0.15)
    m_doodle = wmat('rc_doodle_m', 'gold', emission=0.55 if not night else 1.15, mottle_scale=5.0, edge_fac=0.20, bump=0.0, grain=0.10, rough=0.7)
    eye_m = C.eye_mat('rc_eye_m', '#2B1B16', night=night)
    iris_m = C.wc_mat('rc_iris_m', PAL_NIGHT['iris'] if night else PAL_DAY['iris'],
                      PAL_NIGHT['iris_dark'] if night else PAL_DAY['iris_dark'],
                      PAL_NIGHT['iris_light'] if night else PAL_DAY['iris_light'],
                      '#5A3A18', rough=0.28, spec=0.40, mottle_scale=5.0, mottle_detail=2.0,
                      grain=0.08, bump=0.0, edge_fac=0.30, edge_blend=0.25,
                      emission=0.38 if not night else 0.52, emit_from='final')
    glint_hi = C.emission_mat('rc_glint_hi', '#FFF9EC', 5.0)
    glint_lo = C.emission_mat('rc_glint_lo', '#FFE9C0', 2.6)
    mm_gold = dict(gold=m_gold, gold_light=m_gold_l, gold_dark=m_gold_d, ink=m_ink)
    mm_mush = dict(stem=m_mush_stem, cap=m_mush_cap, spot=m_mush_spot)
    mm_flower = dict(petal=m_petal, center=m_petal_c, stem=m_leaf_d, leaf=m_leaf)
    mm_bfly = dict(wing_a=m_bfly_a, wing_b=m_bfly_b, dot=m_bfly_dot, body=m_bfly_body)
    mm_bfly2 = dict(wing_a=m_bfly_b, wing_b=m_bfly_a, dot=m_bfly_dot, body=m_bfly_body)

    # ======================================================================
    #  Base mossy slope + props (not in avatar close-up)
    # ======================================================================
    if not avatar:
        C.ellipsoid('base_moss_L', (-0.88, 0.02, 0.30), (0.70, 0.56, 0.22), m_grass, wobble=0.075, seed=1.2, subsurf=1, segs=40, rings=22)
        C.ellipsoid('base_moss_C', (-0.06, 0.00, 0.27), (0.90, 0.64, 0.24), m_grass_d, wobble=0.070, seed=2.4, subsurf=1, segs=40, rings=22)
        C.ellipsoid('base_moss_R', (0.90, 0.02, 0.30), (0.68, 0.56, 0.21), m_grass, wobble=0.065, seed=3.6, subsurf=1, segs=40, rings=22)
        C.ellipsoid('base_moss_top', (-0.45, -0.34, 0.35), (0.52, 0.32, 0.10), m_grass_d, wobble=0.10, seed=4.4, segs=28, rings=14)
        C.ellipsoid('base_moss_top2', (0.44, -0.32, 0.35), (0.48, 0.32, 0.095), m_grass, wobble=0.10, seed=5.1, segs=28, rings=14)
        C.ellipsoid('base_moss_top3', (1.04, -0.28, 0.36), (0.38, 0.28, 0.08), m_grass_d, wobble=0.10, seed=5.7, segs=24, rings=12)

        # mushrooms / flowers / leaves / coin stacks
        C.make_mushroom('rc_big', (-1.26, -0.28, 0.365), 0.38, 0.29, mm_mush, rng,
                        tilt=(0.04, 0.10, 0.0), n_spots=8, cap_tilt=(-0.05, 0.08), spot_size=(0.12, 0.19))
        for i, (fx, fy, fz, fh, fs) in enumerate(((-1.00, -0.50, 0.375, 0.25, 0.74), (0.42, -0.58, 0.395, 0.23, 0.70),
                                                  (1.34, -0.42, 0.395, 0.21, 0.62), (-0.68, -0.62, 0.40, 0.19, 0.58))):
            C.make_flower('rc_%d' % i, (fx, fy, fz), fh, fs, mm_flower, rng, petals=5)
        grass_cluster(rng, 'L', (-1.36, -0.36, 0.35), 4, 0.18, 0.05, [m_leaf, m_leaf_l, m_grass])
        grass_cluster(rng, 'R', (1.35, -0.34, 0.36), 4, 0.18, 0.05, [m_leaf, m_leaf_d, m_grass])
        grass_cluster(rng, 'FL', (-0.86, -0.47, 0.37), 3, 0.19, 0.06, [m_leaf_l, m_grass])
        grass_cluster(rng, 'FR', (0.86, -0.48, 0.395), 3, 0.18, 0.05, [m_leaf, m_grass])
        leaf_sprig(rng, 'L1', (-1.34, -0.22, 0.43), (-1.52, -0.28, 0.70), m_leaf, lift=0.06, width=0.11)
        leaf_sprig(rng, 'L2', (-1.44, -0.34, 0.40), (-1.54, -0.42, 0.60), m_leaf_l, lift=0.05, width=0.095)
        leaf_sprig(rng, 'R1', (1.32, -0.20, 0.43), (1.53, -0.26, 0.72), m_leaf, lift=0.06, width=0.11)
        leaf_sprig(rng, 'R2', (0.86, -0.42, 0.43), (1.04, -0.50, 0.66), m_leaf_l, lift=0.05, width=0.095)
        coin_stack('coins_L', (-0.62, -0.60, 0.415), 0.112, 3, mm_gold, rng, seed=70.0)
        coin_stack('coins_R', (0.66, -0.55, 0.42), 0.100, 3, mm_gold, rng, seed=74.0)

    # ======================================================================
    #  Raccoon shopkeeper 阿财
    # ======================================================================
    BX = -0.24
    HC = Vector((BX, -0.02, 1.93))
    HR = Vector((0.80, 0.66, 0.60))

    # ---------------- feet ------------------------------------------------
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('rc_foot_' + tag, (BX + sgn * 0.30, -0.35, 0.49), (0.20, 0.25, 0.115), m_fur_d,
                    rot=(0.10, 0.0, sgn * 0.14), wobble=0.05, seed=45.0 + sgn, segs=28, rings=16)
        for k, dx in enumerate((-0.095, 0.0, 0.095)):
            C.ellipsoid('rc_toe_%s_%d' % (tag, k), (BX + sgn * 0.30 + dx, -0.565, 0.455), (0.056, 0.078, 0.050),
                        m_fur_l, rot=(0.15, 0.0, 0.0), wobble=0.06, seed=46.0 + k, segs=18, rings=10)

    # ---------------- body: moss waistcoat over cream shirt --------------
    C.ellipsoid('rc_body', (BX, 0.06, 1.00), (0.60, 0.50, 0.66), m_moss, wobble=0.03, seed=11.0, subsurf=1, segs=42, rings=24)
    C.ellipsoid('rc_body_low', (BX, 0.04, 0.80), (0.56, 0.48, 0.42), m_moss_d, wobble=0.035, seed=11.3, subsurf=1, segs=36, rings=20)
    C.ellipsoid('rc_shirt', (BX, -0.375, 1.02), (0.245, 0.195, 0.52), m_cream_s, wobble=0.035, seed=11.6, subsurf=1, segs=36, rings=20)
    # vest lapels framing the shirt (V neckline)
    def body_y(x, z):
        ys = []
        q = 1.0 - ((x - BX) / 0.60) ** 2 - ((z - 1.00) / 0.66) ** 2
        if q > 0.0:
            ys.append(0.06 - 0.50 * math.sqrt(q))
        q = 1.0 - ((x - BX) / 0.56) ** 2 - ((z - 0.80) / 0.42) ** 2
        if q > 0.0:
            ys.append(0.04 - 0.48 * math.sqrt(q))
        return min(ys) if ys else 0.0

    def shirt_y(x, z):
        q = 1.0 - ((x - BX) / 0.245) ** 2 - ((z - 1.02) / 0.52) ** 2
        return -0.375 - 0.195 * math.sqrt(max(0.0, q))

    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('rc_lapel_' + tag, (BX + sgn * 0.255, -0.395, 1.315), (0.115, 0.105, 0.27), m_moss_l,
                    rot=(0.0, sgn * 0.34, sgn * 0.05), wobble=0.06, seed=12.0 + sgn, segs=24, rings=14)
        # honey piping down the vest edge
        pp = []
        for i in range(9):
            t = i / 8.0
            zz = 1.44 - 0.80 * t
            xx = BX + sgn * (0.245 + 0.030 * math.sin(math.pi * (0.10 + 0.8 * t)))
            yy = body_y(xx, zz) - 0.020
            pp.append((xx, yy, zz))
        C.curve_obj('rc_pipe_' + tag, pp, 0.022, m_honey, resolution=2)
    # shirt placket + gold buttons
    pl = []
    for i in range(8):
        t = i / 7.0
        zz = 1.34 - 0.62 * t
        pl.append((BX + 0.008 * math.sin(t * 5.0), shirt_y(BX, zz) - 0.012, zz))
    C.curve_obj('rc_placket', pl, 0.016, m_cream, resolution=2)
    for k, (bz, by) in enumerate(((1.23, -0.584), (1.06, -0.594), (0.89, -0.580))):
        C.ellipsoid('rc_button_%d' % k, (BX, by, bz), (0.055, 0.032, 0.055), m_gold, wobble=0.05, seed=13.0 + k, segs=20, rings=12)
        C.ellipsoid('rc_button_dot_%d' % k, (BX, by - 0.026, bz), (0.020, 0.012, 0.020), m_gold_l, segs=14, rings=8)
    # little gold coin pin on the left chest
    coin_front('pin', (BX - 0.335, -0.478, 1.275), 0.075, mm_gold, rot_z=0.15, tilt=-0.06, mark='square', seed=15.0)

    # ---------------- arms ------------------------------------------------
    # left arm reaches to the ledger
    C.tube('rc_arm_L', [(BX - 0.56, 0.02, 1.30), (-1.06, -0.22, 1.16), (-1.02, -0.56, 0.99), (-0.965, -0.80, 0.925)],
           [0.235, 0.215, 0.18, 0.155, 0.13], m_fur, segs=22, steps=6, wobble=0.03, rng=rng, subsurf=1)
    C.ellipsoid('rc_shoulder_L', (BX - 0.58, 0.03, 1.31), (0.26, 0.34, 0.34), m_moss, rot=(0.05, -0.26, 0.0),
                wobble=0.045, seed=42.0, subsurf=1, segs=34, rings=20)
    cuff_ring('rc_cuff_L', (-0.975, -0.785, 0.930), (0.21, -0.93, -0.25), 0.150, 0.025, m_honey)
    # right arm raised, holding a big gold coin
    C.tube('rc_arm_R', [(BX + 0.56, 0.02, 1.29), (BX + 0.82, -0.20, 1.15), (BX + 0.78, -0.58, 1.20), (BX + 0.69, -0.84, 1.24)],
           [0.235, 0.215, 0.18, 0.155, 0.13], m_fur, segs=22, steps=6, wobble=0.03, rng=rng, subsurf=1)
    C.ellipsoid('rc_shoulder_R', (BX + 0.58, 0.03, 1.31), (0.26, 0.34, 0.34), m_moss, rot=(0.05, 0.26, 0.0),
                wobble=0.045, seed=42.0, subsurf=1, segs=34, rings=20)
    cuff_ring('rc_cuff_R', (0.470, -0.820, 1.245), (-0.28, -0.95, 0.10), 0.148, 0.025, m_honey)

    # ---------------- head -------------------------------------------------
    C.ellipsoid('rc_head', tuple(HC), tuple(HR), m_fur, wobble=0.028, seed=13.0, subsurf=1, segs=46, rings=28)

    # small round ears tucked under the cap
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex = BX + sgn * 0.68
        C.ellipsoid('rc_ear_' + tag, (ex, 0.02, 2.38), (0.235, 0.130, 0.235), m_fur, wobble=0.03, seed=14.0 + sgn, subsurf=1, segs=32, rings=18)
        n = Vector((sgn * 0.30, -0.90, 0.25)).normalized()
        C.ellipsoid('rc_ear_in_' + tag, (ex + n.x * 0.018, 0.02 - 0.075 + n.y * 0.020, 2.375 + n.z * 0.012), (0.145, 0.065, 0.150),
                    m_honey_l, rot=(0.10, 0.0, sgn * 0.18), wobble=0.04, seed=14.5 + sgn, segs=28, rings=16)

    # cream lower face, fluffy cheeks, muzzle
    C.ellipsoid('rc_face_low', (BX, -0.44, 1.77), (0.60, 0.36, 0.36), m_cream, wobble=0.035, seed=15.0, subsurf=1, segs=40, rings=22)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('rc_cheek_' + tag, (BX + sgn * 0.56, -0.335, 1.75), (0.30, 0.24, 0.26), m_cream,
                    rot=(0.0, 0.0, sgn * 0.16), wobble=0.04, seed=15.6 + sgn, subsurf=1, segs=36, rings=20)
    C.ellipsoid('rc_muzzle', (BX, -0.72, 1.80), (0.30, 0.21, 0.205), m_cream, wobble=0.035, seed=16.0, subsurf=1, segs=32, rings=18)

    # cream brow patches
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('rc_browpatch_' + tag, (BX + sgn * 0.32, -0.44, 2.18), (0.30, 0.19, 0.155), m_cream,
                    rot=(0.0, sgn * 0.22, sgn * 0.10), wobble=0.035, seed=16.8 + sgn, subsurf=1, segs=32, rings=18)

    # dark bandit mask: eye patches + outer tails sweeping down the cheeks
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('rc_mask_' + tag, (BX + sgn * 0.335, -0.555, 1.975), (0.36, 0.20, 0.21), m_mask,
                    rot=(0.0, sgn * 0.20, sgn * 0.06), wobble=0.035, seed=17.0 + sgn, subsurf=1, segs=36, rings=20)
        C.ellipsoid('rc_mask_tail_' + tag, (BX + sgn * 0.58, -0.43, 1.875), (0.21, 0.15, 0.14), m_mask,
                    rot=(0.0, sgn * 0.55, sgn * 0.10), wobble=0.04, seed=17.5 + sgn, subsurf=1, segs=28, rings=16)

    # big round eyes: cream rim + dark eye + amber iris + pupil + twin glints
    EZ = 1.985
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex = BX + sgn * 0.32
        C.ellipsoid('rc_eyerim_' + tag, (ex, -0.735, EZ), (0.158, 0.075, 0.170), m_cream, segs=32, rings=18)
        C.ellipsoid('rc_eye_' + tag, (ex, -0.775, EZ), (0.112, 0.075, 0.126), eye_m, segs=32, rings=20)
        C.ellipsoid('rc_iris_' + tag, (ex, -0.815, EZ - 0.004), (0.086, 0.038, 0.098), iris_m, segs=30, rings=18)
        C.ellipsoid('rc_pupil_' + tag, (ex, -0.846, EZ - 0.004), (0.055, 0.032, 0.064), eye_m, segs=26, rings=16)
        C.ellipsoid('rc_glint1_' + tag, (ex - 0.032, -0.878, EZ + 0.042), (0.032, 0.013, 0.036), glint_hi, rot=(0.0, 0.0, 0.25), segs=18, rings=10)
        C.ellipsoid('rc_glint2_' + tag, (ex + 0.038, -0.874, EZ - 0.042), (0.015, 0.009, 0.017), glint_lo, segs=14, rings=8)

    # shrewd-but-kind brows
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('rc_brow_' + tag, (BX + sgn * 0.32, -0.628, 2.275), (0.115, 0.032, 0.036), m_fur_d,
                    rot=(0.0, -sgn * 0.25, 0.0), wobble=0.06, seed=18.0 + sgn, segs=22, rings=12)

    # blush
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        bx = BX + sgn * 0.60
        bz = 1.765
        n = Vector((sgn * 0.42, -0.88, 0.10)).normalized()
        qb = n.to_track_quat('Y', 'Z')
        C.ellipsoid('rc_blush_' + tag, (bx + n.x * 0.012, -0.585 + n.y * 0.012, bz + n.z * 0.010), (0.105, 0.030, 0.064),
                    m_blush, quat=qb, wobble=0.08, seed=20.0 + sgn, segs=24, rings=12)

    # nose + smile
    C.ellipsoid('rc_nose', (BX, -0.925, 1.815), (0.105, 0.075, 0.080), m_mask, wobble=0.04, seed=21.0, segs=28, rings=16)
    C.ellipsoid('rc_nose_hl', (BX - 0.030, -0.988, 1.842), (0.030, 0.012, 0.022), m_cream, rot=(0.2, 0.25, 0.0), segs=16, rings=10)
    C.curve_obj('rc_philtrum', [(BX, -0.930, 1.748), (BX, -0.930, 1.722)], 0.011, m_ink, resolution=2)
    mouth_pts = [(BX - 0.105, -0.905, 1.730), (BX - 0.070, -0.930, 1.700), (BX - 0.028, -0.938, 1.697),
                 (BX, -0.932, 1.714), (BX + 0.028, -0.938, 1.697), (BX + 0.070, -0.930, 1.700), (BX + 0.105, -0.905, 1.730)]
    C.curve_obj('rc_smile', C.catmull_rom(mouth_pts, 5), 0.0125, m_ink, resolution=2)

    # ---------------- shopkeeper cap: berry dome + honey band + brim + coin --
    C.ellipsoid('rc_cap_dome', (BX, -0.02, 2.535), (0.47, 0.44, 0.245), m_berry, wobble=0.035, seed=31.0, subsurf=1, segs=40, rings=22)
    band = []
    for i in range(44):
        a = 2.0 * math.pi * i / 44
        band.append((BX + 0.468 * math.cos(a), -0.02 + 0.440 * math.sin(a), 2.472 + 0.010 * math.sin(2 * a + 0.6)))
    C.curve_obj('rc_cap_band', band, 0.038, m_honey, cyclic=True, resolution=3)
    # honey piping over the crown seam (front-to-back arc)
    seam = []
    for i in range(17):
        a = math.pi * (0.10 + 0.80 * i / 16.0)
        seam.append((BX + 0.004 * math.sin(i * 1.7), -0.02 - 0.450 * math.cos(a), 2.535 + 0.252 * math.sin(a)))
    C.curve_obj('rc_cap_seam', seam, 0.020, m_honey_d, resolution=2)
    C.ellipsoid('rc_cap_brim', (BX, -0.525, 2.425), (0.44, 0.225, 0.060), m_berry_d, rot=(0.14, 0.0, 0.0),
                wobble=0.045, seed=31.5, subsurf=1, segs=36, rings=16)
    # gold coin medallion with square hole on the front of the cap
    coin_front('cap', (BX, -0.470, 2.600), 0.098, mm_gold, rot_z=0.0, tilt=-0.30, mark='square', seed=32.0)
    # gold knob on top
    C.ellipsoid('rc_cap_button', (BX, -0.02, 2.790), (0.070, 0.070, 0.046), m_gold, wobble=0.06, seed=32.5, segs=22, rings=12)
    C.ellipsoid('rc_cap_button_hl', (BX - 0.020, -0.055, 2.825), (0.022, 0.020, 0.014), m_gold_l, segs=14, rings=8)

    # ---------------- ledger held in the left paw ---------------------------
    HW, HH = 0.335, 0.245
    book_loc = Vector((-0.655, -0.815, 1.045))
    book_R = Euler((math.radians(64.0), 0.0, math.radians(-6.0)), 'XYZ').to_matrix()
    book_M = Matrix.Translation(book_loc) @ book_R.to_4x4()
    book_root = C.add_empty('ledger_root', tuple(book_loc), (math.radians(64.0), 0.0, math.radians(-6.0)))

    def page_pt(side, x_signed, y, z_extra=0.0):
        ang = 0.255 * (-side)
        R = Matrix.Rotation(ang, 3, 'Y')
        return book_M @ (R @ Vector((x_signed, y, z_extra)))

    def page_curl(x_signed):
        t = abs(x_signed) / HW
        return 0.056 * math.sin(math.pi * t) + 0.012 * t

    C.make_slab('ledger_cover', 0.78, 0.625, 0.066, 0.075, m_berry_d, m_berry,
                loc=(0.0, 0.0, -0.048), parent=book_root, bevel=0.026, bevel_segs=3, n=7)
    for k, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        p = book_M @ Vector((sx * 0.345, sy * 0.262, -0.018))
        C.ellipsoid('ledger_rivet_%d' % k, tuple(p), (0.027, 0.027, 0.022), m_gold, segs=16, rings=8)
    for side, tag in ((-1, 'L'), (1, 'R')):
        nt_, nv = 12, 7
        verts = []
        for i in range(nt_ + 1):
            t = i / nt_
            x = side * HW * t
            zc = page_curl(x)
            for j in range(nv + 1):
                y = -HH + 2.0 * HH * j / nv
                verts.append(tuple(page_pt(side, x, y, zc)))
        faces = []
        for i in range(nt_):
            for j in range(nv):
                a = i * (nv + 1) + j
                b = (i + 1) * (nv + 1) + j
                if side > 0:
                    faces.append((a, b, b + 1, a + 1))
                else:
                    faces.append((a, a + 1, b + 1, b))
        C.mesh_obj('ledger_page_' + tag, verts, faces, m_page, smooth=True, solidify=0.032, subsurf=1)

    def ink_line(tag, side, x0, x1, y, rad=0.0092, mat=None, extra_z=0.0, wamp=0.006):
        n = 12
        pts = []
        for i in range(n + 1):
            u = i / n
            x = x0 + (x1 - x0) * u
            yy = y + wamp * math.sin(u * 9.0 + y * 40.0) + 0.004 * mnoise.noise(Vector((u * 3.1, y * 12.0, 0.7)))
            pts.append(tuple(page_pt(side, x, yy, page_curl(x) + 0.032 + extra_z)))
        return C.curve_obj(tag, pts, rad, mat or m_book_ink, resolution=2)

    def coin_doodle(tag, side, cx, cy, r, rad=0.0102, mat=None, extra=0.0):
        pts = []
        for i in range(26):
            a = 2.0 * math.pi * i / 26
            rr = r * (1.0 + 0.05 * math.sin(3 * a + 0.4))
            x = cx + rr * math.cos(a)
            yy = cy + rr * math.sin(a)
            pts.append(tuple(page_pt(side, x, yy, page_curl(x) + 0.041 + extra)))
        C.curve_obj(tag + '_ring', pts, rad, mat or m_doodle, cyclic=True, resolution=2)
        for j, (ax, ay) in enumerate(((1.0, 0.0), (0.0, 1.0))):
            q = []
            for i in range(5):
                t = -1.0 + 2.0 * i / 4.0
                x = cx + ax * r * 0.30 * t
                yy = cy + ay * r * 0.30 * t
                q.append(tuple(page_pt(side, x, yy, page_curl(x) + 0.041 + extra)))
            C.curve_obj(tag + '_sq%d' % j, q, rad * 0.95, mat or m_doodle, resolution=2)

    # ledger rows (wobbly hand-written entries, no real text)
    for i, (y, xa, xb) in enumerate(((0.172, -0.285, -0.085), (0.118, -0.270, -0.075), (0.064, -0.285, -0.095), (0.010, -0.265, -0.070))):
        ink_line('ledger_ln_L%d' % i, -1, xa, xb, y, rad=0.0090)
    for i, (y, xa, xb) in enumerate(((0.172, 0.080, 0.280), (0.118, 0.070, 0.250), (0.064, 0.085, 0.275), (0.010, 0.075, 0.235))):
        ink_line('ledger_ln_R%d' % i, 1, xa, xb, y, rad=0.0090)
    # sum underline on the right page
    ink_line('ledger_sum', 1, 0.090, 0.270, -0.035, rad=0.0110, mat=m_doodle)
    # gold coin doodles stamped on the pages
    coin_doodle('ledger_coin_L', -1, -0.195, -0.140, 0.066, rad=0.0108, mat=m_doodle)
    coin_doodle('ledger_coin_R', 1, 0.200, -0.130, 0.066, rad=0.0108, mat=m_doodle)
    for k, (dx, dy) in enumerate(((0.300, 0.100), (0.290, -0.150))):
        p = page_pt(1, dx, dy, page_curl(dx) + 0.046)
        C.ellipsoid('ledger_dot_%d' % k, tuple(p), (0.019, 0.011, 0.019), m_doodle, segs=14, rings=8)

    # honey ribbon bookmark
    bm0 = book_M @ Vector((0.015, -0.255, -0.004))
    bm_pts = [tuple(bm0), tuple(bm0 + Vector((0.010, -0.012, -0.068))), tuple(bm0 + Vector((0.040, -0.034, -0.140))), tuple(bm0 + Vector((0.026, -0.028, -0.208)))]
    C.ribbon('ledger_mark', bm_pts, [0.062, 0.068, 0.062, 0.040], m_honey, side_hint=(0.0, -1.0, 0.0))

    # left paw gripping the ledger's lower-left corner
    C.ellipsoid('rc_paw_L', (-0.930, -0.985, 0.895), (0.150, 0.125, 0.145), m_fur, rot=(0.10, 0.08, 0.20),
                wobble=0.05, seed=40.0, subsurf=1, segs=28, rings=16)
    for k, (dx, dz) in enumerate(((-0.062, 0.052), (0.012, 0.062), (0.080, 0.040))):
        C.ellipsoid('rc_paw_L_f%d' % k, (-0.930 + dx, -1.070, 0.895 + dz), (0.048, 0.042, 0.066), m_fur_l,
                    rot=(0.25, 0.0, 0.15), wobble=0.06, seed=40.5 + k, segs=18, rings=10)

    # ---------------- big gold coin held up in the right paw ----------------
    C.ellipsoid('rc_paw_R', (0.445, -0.968, 1.240), (0.145, 0.110, 0.130), m_fur, rot=(0.15, 0.0, 0.10),
                wobble=0.05, seed=41.0, subsurf=1, segs=28, rings=16)
    for k, dx in enumerate((-0.080, 0.0, 0.080)):
        C.ellipsoid('rc_paw_R_f%d' % k, (0.445 + dx, -1.055, 1.285 + 0.010 * (k == 1)), (0.046, 0.040, 0.070), m_fur_l,
                    rot=(0.15, 0.0, dx * 0.9), wobble=0.06, seed=41.5 + k, segs=18, rings=10)
    coin_front('held', (0.455, -0.90, 1.395), 0.185, mm_gold, rot_z=0.10, tilt=-0.08, mark='star', seed=80.0)

    # ======================================================================
    #  Little honey-brown bear buddy 小熊阿蜜 (holds a gold coin)
    # ======================================================================
    if not avatar:
        BX2 = 1.08
        # feet
        for sgn, tag in ((-1, 'L'), (1, 'R')):
            C.ellipsoid('bear_foot_' + tag, (BX2 + sgn * 0.175, -0.245, 0.50), (0.118, 0.155, 0.082), m_bear_d,
                        rot=(0.08, 0.0, sgn * 0.12), wobble=0.05, seed=50.0 + sgn, segs=24, rings=14)
            for k, dx in enumerate((-0.058, 0.0, 0.058)):
                C.ellipsoid('bear_toe_%s_%d' % (tag, k), (BX2 + sgn * 0.175 + dx, -0.385, 0.478), (0.036, 0.048, 0.036),
                            m_bear_l, rot=(0.12, 0.0, 0.0), wobble=0.06, seed=51.0 + k, segs=16, rings=10)
        # body + belly
        C.ellipsoid('bear_body', (BX2, 0.00, 0.87), (0.345, 0.30, 0.395), m_bear, wobble=0.035, seed=60.0, subsurf=1, segs=36, rings=22)
        C.ellipsoid('bear_belly', (BX2, -0.245, 0.87), (0.235, 0.13, 0.27), m_bear_belly, wobble=0.04, seed=60.3, subsurf=1, segs=30, rings=18)
        # head + ears
        C.ellipsoid('bear_head', (BX2, -0.05, 1.39), (0.365, 0.325, 0.315), m_bear, wobble=0.03, seed=61.0, subsurf=1, segs=40, rings=24)
        for sgn, tag in ((-1, 'L'), (1, 'R')):
            ex = BX2 + sgn * 0.265
            C.ellipsoid('bear_ear_' + tag, (ex, 0.03, 1.605), (0.135, 0.090, 0.135), m_bear, wobble=0.035, seed=61.5 + sgn, subsurf=1, segs=28, rings=16)
            C.ellipsoid('bear_ear_in_' + tag, (ex, -0.045, 1.600), (0.078, 0.052, 0.080), m_bear_belly, wobble=0.04, seed=61.8 + sgn, segs=24, rings=14)
        # muzzle, nose, smile
        C.ellipsoid('bear_muzzle', (BX2, -0.335, 1.325), (0.170, 0.120, 0.128), m_bear_muz, wobble=0.04, seed=62.0, subsurf=1, segs=30, rings=18)
        C.ellipsoid('bear_nose', (BX2, -0.452, 1.368), (0.054, 0.042, 0.044), m_mask, wobble=0.05, seed=62.3, segs=22, rings=12)
        C.ellipsoid('bear_nose_hl', (BX2 - 0.016, -0.488, 1.384), (0.017, 0.009, 0.012), m_cream, segs=14, rings=8)
        bm = [(BX2 - 0.058, -0.447, 1.325), (BX2 - 0.032, -0.464, 1.302), (BX2, -0.468, 1.296),
              (BX2 + 0.032, -0.464, 1.302), (BX2 + 0.058, -0.447, 1.325)]
        C.curve_obj('bear_smile', C.catmull_rom(bm, 5), 0.0100, m_ink, resolution=2)
        # shiny eyes + glints
        for sgn, tag in ((-1, 'L'), (1, 'R')):
            ex = BX2 + sgn * 0.135
            C.ellipsoid('bear_eye_' + tag, (ex, -0.343, 1.455), (0.052, 0.034, 0.058), eye_m, segs=26, rings=16)
            C.ellipsoid('bear_glint1_' + tag, (ex - 0.016, -0.376, 1.476), (0.017, 0.008, 0.019), glint_hi, segs=14, rings=8)
            C.ellipsoid('bear_glint2_' + tag, (ex + 0.016, -0.374, 1.436), (0.008, 0.005, 0.009), glint_lo, segs=12, rings=8)
        # blush
        for sgn, tag in ((-1, 'L'), (1, 'R')):
            n = Vector((sgn * 0.60, -0.78, -0.10)).normalized()
            C.ellipsoid('bear_blush_' + tag, (BX2 + sgn * 0.225 + n.x * 0.012, -0.322 + n.y * 0.012, 1.345 + n.z * 0.010),
                        (0.062, 0.020, 0.040), m_blush, quat=n.to_track_quat('Y', 'Z'), wobble=0.07, seed=63.0 + sgn, segs=20, rings=10)
        # coin hugged at the chest
        coin_front('bear', (BX2, -0.392, 0.985), 0.150, mm_gold, rot_z=0.12, tilt=-0.06, mark='star', seed=82.0)
        # arms wrapping the coin
        for sgn, tag in ((-1, 'L'), (1, 'R')):
            C.tube('bear_arm_' + tag, [(BX2 + sgn * 0.26, -0.08, 1.045), (BX2 + sgn * 0.26, -0.30, 0.995), (BX2 + sgn * 0.135, -0.405, 0.995)],
                   [0.105, 0.098, 0.088, 0.075], m_bear, segs=18, steps=6, wobble=0.04, rng=rng, subsurf=1)
            C.ellipsoid('bear_paw_' + tag, (BX2 + sgn * 0.128, -0.452, 0.998), (0.074, 0.062, 0.084), m_bear_l,
                        rot=(0.10, 0.0, sgn * 0.20), wobble=0.06, seed=64.0 + sgn, subsurf=1, segs=24, rings=14)
            for k, dz in enumerate((0.030, -0.028)):
                C.ellipsoid('bear_paw_line_%s_%d' % (tag, k), (BX2 + sgn * 0.135, -0.508, 0.998 + dz), (0.030, 0.014, 0.010), m_bear_d, segs=14, rings=8)

    # ======================================================================
    #  Night accents (moon / stars / fireflies) & day butterflies
    # ======================================================================
    if not avatar:
        if night:
            em_moon = C.emission_mat('rc_moon_m', PAL_NIGHT['moon'], 2.0)
            em_star = C.emission_mat('rc_star_m', PAL_NIGHT['star'], 3.0)
            em_star2 = C.emission_mat('rc_star2_m', '#FFF3D0', 3.8)
            em_ff = C.emission_mat('rc_firefly_m', PAL_NIGHT['firefly'], 4.2)
            C.make_crescent('rc_moon', (-1.32, -0.42, 2.40), 0.190, em_moon, spin=0.45, thickness=0.05, r_ratio=0.87, d_ratio=0.42)
            star4('rc_star_a', (1.14, -0.45, 2.52), 0.085, em_star2)
            star4('rc_star_b', (1.42, -0.45, 2.24), 0.052, em_star)
            star4('rc_star_c', (-1.50, -0.45, 2.12), 0.048, em_star)
            star4('rc_star_d', (1.36, -0.47, 1.92), 0.038, em_star)
            for i, (x, y, z, r) in enumerate(((0.86, -0.52, 2.05, 0.030), (-1.00, -0.52, 2.02, 0.028),
                                             (-1.44, -0.62, 1.28, 0.040), (1.45, -0.62, 1.16, 0.042),
                                             (1.41, -0.72, 0.92, 0.034), (-1.00, -0.80, 0.90, 0.032),
                                             (0.22, -0.56, 2.38, 0.026), (-0.86, -0.68, 0.66, 0.026))):
                C.make_firefly('ff_%d' % i, (x, y, z), r, em_ff)
        else:
            C.make_butterfly('rc_bf1', (-1.34, -0.44, 2.40), 0.60, mm_bfly, rng, rot_z=0.28)
            C.make_butterfly('rc_bf2', (1.20, -0.46, 2.46), 0.58, mm_bfly2, rng, rot_z=-0.30)


# ---------------------------------------------------------------------------
#  Render / orchestration
# ---------------------------------------------------------------------------
def build_scene(fr, res, samples, res_y=None, avatar=False):
    C.purge_scene()
    C.configure_render(res, samples)
    sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.resolution_x = res
    sc.render.resolution_y = res_y or res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = EXPOSURE_NIGHT if C.NIGHT else EXPOSURE_DAY
    C.apply_camera(fr)
    build_raccoon(fr, avatar=avatar)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    sc.render.resolution_x = res
    sc.render.resolution_y = res_y or res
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


def compute_framing(force=False):
    os.makedirs(WORK, exist_ok=True)
    fp = os.path.join(WORK, 'framing.json')
    if os.path.exists(fp) and not force:
        try:
            d = json.load(open(fp))
            if d.get('version') == 3:
                return d['frame']
        except Exception:
            pass
    C.NIGHT = False
    C.TIME = 'day'
    fr = default_fr_c()
    W, H = 256, 224
    for it in range(4):
        build_scene(fr, W, 10, H)
        p = os.path.join(WORK, '_frame_raccoon.png')
        render_to(p, W, H, 10)
        bb = C.measure_bbox(p, 0.03)
        if bb is None:
            raise RuntimeError('framing render empty')
        x0, y0, x1, y1 = bb
        print('FRAMING it=%d bbox=(%d,%d)-(%d,%d)' % (it, x0, y0, x1, y1), flush=True)
        fr = C.refine_framing(fr, bb, W, H, SPAN_C)
    build_scene(fr, W, 10, H)
    p = os.path.join(WORK, '_frame_raccoon.png')
    render_to(p, W, H, 10)
    bb = C.measure_bbox(p, 0.03)
    x0, y0, x1, y1 = bb
    print('FRAMING_OK bbox=(%d,%d)-(%d,%d) margins L=%.3f R=%.3f B=%.3f T=%.3f ortho=%.3f' % (
        x0, y0, x1, y1, x0 / W, (W - x1) / W, y0 / H, (H - y1) / H, fr['ortho']), flush=True)
    json.dump({'version': 3, 'frame': fr}, open(fp, 'w'), indent=1)
    return fr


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
    key = 'char_raccoon_%s' % tm
    C.NIGHT = (tm == 'night')
    C.TIME = tm
    build_scene(fr, res, samples, res_y)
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
    if blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    t0 = time.time()
    render_to(raw, res, res_y, samples)
    render_s = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)
    t1 = time.time()
    stats, log = C.run_post(raw, out, 'fox', tm)
    post_s = time.time() - t1
    if stats is None:
        print('POST_LOG_TAIL', log[-1200:])
    else:
        print('POST_STATS ' + json.dumps(stats, ensure_ascii=False), flush=True)
    total = render_s + post_s
    print('DONE %s render=%.2fs post=%.2fs total=%.2fs -> %s' % (key, render_s, post_s, total, out), flush=True)
    det = {'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2), 'total_seconds': round(total, 2),
           'resolution': [res, res_y], 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
           'view_transform': 'Standard', 'denoiser': 'OPENIMAGEDENOISE', 'raw': raw, 'output': out, 'blend': blend, 'stats': stats}
    return key, total, det


def run_avatar(mode, res, samples, tag=''):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    key = 'avatar_raccoon'
    fr = avatar_fr()
    C.NIGHT = False
    C.TIME = 'day'
    build_scene(fr, res, samples, res, avatar=True)
    if mode == 'preview':
        raw = os.path.join(PREVIEW_DIR, '_raw_%s%s.png' % (key, tag))
        post = os.path.join(PREVIEW_DIR, '_post_%s%s.png' % (key, tag))
        out = os.path.join(PREVIEW_DIR, '%s%s.png' % (key, tag))
        blend = None
    else:
        raw = os.path.join(WORK, 'raw_avatar.png')
        post = os.path.join(WORK, 'avatar_post.png')
        out = os.path.join(FINAL_DIR, 'avatar_raccoon.png')
        blend = os.path.join(BLEND_DIR, 'g2_avatar_raccoon.blend')
        os.makedirs(FINAL_DIR, exist_ok=True)
        os.makedirs(BLEND_DIR, exist_ok=True)
    if blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    t0 = time.time()
    render_to(raw, res, res, samples)
    render_s = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)
    t1 = time.time()
    stats, log = C.run_post(raw, post, 'fox', 'day')
    t2 = time.time()
    r = subprocess.run([VENV_PY, SCRIPT, '--compose-avatar', post, out], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('compose failed: %s %s' % (r.stdout[-800:], r.stderr[-1600:]))
    print(r.stdout.strip(), flush=True)
    post_s = time.time() - t1
    total = time.time() - t0
    print('DONE %s render=%.2fs post+compose=%.2fs total=%.2fs -> %s' % (key, render_s, post_s, total, out), flush=True)
    det = {'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2), 'total_seconds': round(total, 2),
           'resolution': [res, res], 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
           'raw': raw, 'post': post, 'output': out, 'blend': blend, 'stats': stats}
    return key, total, det


# ---------------------------------------------------------------------------
#  venv-python side: avatar compose + verify
# ---------------------------------------------------------------------------
def compose_avatar(post_path, out_path):
    import numpy as np
    from PIL import Image
    arr = C._load_rgba(post_path)
    H0, W0 = arr.shape[:2]
    S = 512
    if (H0, W0) != (S, S):
        im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype('uint8'), 'RGBA').resize((S, S), Image.LANCZOS)
        arr = np.asarray(im).astype(np.float32) / 255.0
    H, W = S, S
    rng = np.random.default_rng(SEED + 901)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    dx = xx - cx
    dy = yy - cy
    half = S / 2.0
    r = np.sqrt(dx * dx + dy * dy)
    big = C._noise_field(46.0, rng, H, W)
    med = C._noise_field(11.0, rng, H, W)
    fine = C._noise_field(0.9, rng, H, W)
    Rd = 0.842 * half
    Rr = 0.908 * half
    Rm = 0.875 * half
    # ---- cream disc: radial warm wash + mottling + pooled rim -------------
    c_in = np.array([0.992, 0.955, 0.882], dtype=np.float32)
    c_out = np.array([0.945, 0.850, 0.700], dtype=np.float32)
    t = np.clip(r / Rd, 0.0, 1.0) ** 1.7
    disc = c_in[None, None, :] * (1 - t[..., None]) + c_out[None, None, :] * t[..., None]
    disc = disc * (1.0 + 0.034 * big + 0.020 * med + 0.012 * fine)[..., None]
    wash = C._noise_field(24.0, rng, H, W)
    disc[..., 0] *= 1.0 + 0.018 * wash
    disc[..., 2] *= 1.0 - 0.022 * wash
    rim = np.exp(-((r - (Rd - 5.0)) / 3.8) ** 2)
    rim_tint = np.array([0.91, 0.70, 0.44], dtype=np.float32)
    disc = disc * (1.0 - 0.30 * rim[..., None] * (1.0 - rim_tint))
    ring_i = np.exp(-((r - (Rd - 15.5)) / 1.35) ** 2)
    ring_mod = 0.45 + 0.30 * np.clip(0.5 + 0.5 * med, 0.0, 1.0)
    ring_tint = np.array([0.88, 0.66, 0.36], dtype=np.float32)
    disc = disc * (1.0 - (0.62 * ring_i * ring_mod)[..., None] * (1.0 - ring_tint))
    # ---- honey ring with beaded stitches -----------------------------------
    ring = np.zeros((H, W, 3), dtype=np.float32)
    ring[:] = np.array([0.905, 0.715, 0.448], dtype=np.float32)
    ring *= (1.0 + 0.060 * big + 0.040 * med + 0.020 * fine)[..., None]
    rim_o = np.exp(-((r - Rr) / 2.3) ** 2)
    rim_in = np.exp(-((r - Rd) / 2.1) ** 2)
    ring = ring * (1.0 - 0.34 * rim_o[..., None] - 0.22 * rim_in[..., None])
    dot_a = np.zeros((H, W), dtype=np.float32)
    nd = 30
    for k in range(nd):
        th = 2 * math.pi * k / nd + 0.10 + 0.03 * math.sin(k * 1.7)
        px = cx + Rm * math.cos(th)
        py = cy + Rm * math.sin(th)
        dd = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
        dot_a = np.maximum(dot_a, np.clip((2.25 - dd) / 1.05 + 0.5, 0.0, 1.0))
    dot_col = np.array([1.0, 0.955, 0.865], dtype=np.float32)
    ring = ring * (1 - dot_a[..., None]) + dot_col[None, None, :] * dot_a[..., None]
    bg = np.where((r < Rd + 1.0)[..., None], disc, ring)
    # tiny honey dots in the cream field
    for k in range(12):
        th = 2 * math.pi * k / 12 + 0.38
        px = cx + 0.80 * Rd * math.cos(th)
        py = cy + 0.80 * Rd * math.sin(th)
        dd = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
        da = np.clip((3.0 - dd) / 1.2 + 0.5, 0.0, 1.0) * 0.85
        dc = np.array([0.94, 0.76, 0.46], dtype=np.float32) if k % 2 == 0 else np.array([0.98, 0.90, 0.76], dtype=np.float32)
        bg = bg * (1 - da[..., None]) + dc[None, None, :] * da[..., None]
    # hand-painted sparkles (upper-left / upper-right)
    for (sx, sy, sr, st) in ((-0.58, -0.60, 6.0, 0.55), (0.64, -0.54, 4.8, 0.48), (-0.70, 0.16, 4.0, 0.42), (0.72, 0.26, 4.4, 0.42)):
        px = cx + sx * Rd
        py = cy + sy * Rd
        gx = np.exp(-((xx - px) / (sr * 2.2)) ** 2) * np.exp(-((yy - py) / (sr * 0.62)) ** 2)
        gy = np.exp(-((xx - px) / (sr * 0.62)) ** 2) * np.exp(-((yy - py) / (sr * 2.2)) ** 2)
        sp = np.clip(gx + gy, 0.0, 1.0) * st
        c = np.array([0.93, 0.74, 0.40], dtype=np.float32)
        bg = bg * (1 - sp[..., None]) + c[None, None, :] * sp[..., None]
    bg = np.clip(bg, 0.0, 1.0)
    # ---- composite: foreground inside the cream disc ----------------------
    a = np.clip(arr[..., 3:4], 0.0, 1.0)
    fg = np.clip(arr[..., :3], 0.0, 1.0)
    # keep the honey ring clean: the foreground is softly clipped at the inner disc edge
    mask_d = np.clip((Rd - 1.5 - r) / 1.8 + 0.5, 0.0, 1.0)
    mask_d = mask_d * mask_d * (3.0 - 2.0 * mask_d)
    a_eff = a * mask_d[..., None]
    comp = fg * a_eff + bg * (1.0 - a_eff)
    comp = np.clip(comp, 0.0, 1.0)
    # ovoid outer alpha: slightly wobbly hand-painted edge of the honey ring
    r_eff = r + 1.1 * big
    alpha = np.clip((Rr - r_eff) / 1.6 + 0.5, 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[..., :3] = comp
    out[..., 3] = alpha
    out[out[..., 3] <= 0.0] = 0.0
    C._save_rgba(out, out_path)
    ys, xs = np.where(alpha > 0.02)
    print('AVATAR_COMPOSED %s ring_R=%.1f bbox=%d,%d-%d,%d margin=%.3f' % (
        out_path, Rr, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, xs.min() / float(W)))


def compose_on(rgb, alpha, bg_rgb):
    import numpy as np
    bg = np.array(bg_rgb, dtype=np.float32) / 255.0
    comp = rgb * alpha[..., None] + bg[None, None, :] * (1.0 - alpha[..., None])
    from PIL import Image
    return Image.fromarray((np.clip(comp, 0, 1) * 255 + 0.5).astype('uint8'), 'RGB')


def verify():
    import numpy as np
    from PIL import Image
    os.makedirs(CHECK_DIR, exist_ok=True)
    files = {
        'char_raccoon_day': os.path.join(FINAL_DIR, 'char_raccoon_day.png'),
        'char_raccoon_night': os.path.join(FINAL_DIR, 'char_raccoon_night.png'),
        'avatar_raccoon': os.path.join(FINAL_DIR, 'avatar_raccoon.png'),
    }
    out = {}
    imgs = {}
    for key, p in files.items():
        im = Image.open(p)
        arr = np.asarray(im.convert('RGBA')).astype(np.float32) / 255.0
        H, W = arr.shape[:2]
        a = arr[..., 3]
        ys, xs = np.where(a > 0.02)
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        corners = [float(a[0, 0]), float(a[0, W - 1]), float(a[H - 1, 0]), float(a[H - 1, W - 1])]
        st = {
            'file': p, 'size': [W, H], 'mode': im.mode,
            'rgba': (im.mode == 'RGBA'), 'alpha_min': round(float(a.min()), 4), 'alpha_max': round(float(a.max()), 4),
            'corner_alpha': [round(c, 4) for c in corners],
            'bbox': [x0, y0, x1 + 1, y1 + 1],
            'margin_left': round(x0 / W, 4), 'margin_right': round((W - 1 - x1) / W, 4),
            'margin_top': round(y0 / H, 4), 'margin_bottom': round((H - 1 - y1) / H, 4),
            'subject_width_frac': round((x1 - x0 + 1) / W, 4), 'subject_height_frac': round((y1 - y0 + 1) / H, 4),
            'subject_width_px': x1 - x0 + 1, 'subject_height_px': y1 - y0 + 1,
            'transparent_frac': round(float((a < 0.02).mean()), 4),
            'opaque_frac': round(float((a > 0.98).mean()), 4),
            'center_x': round(((x0 + x1 + 1) / 2.0) / W, 4), 'center_y': round(((y0 + y1 + 1) / 2.0) / H, 4),
        }
        inside = a > 0.5
        rgb = arr[..., :3]
        lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        st['mean_lum_inside'] = round(float(lum[inside].mean()), 3)
        st['p05_lum_inside'] = round(float(np.percentile(lum[inside], 5)), 3)
        st['p95_lum_inside'] = round(float(np.percentile(lum[inside], 95)), 3)
        st['mean_rgb_inside'] = [round(float(v), 3) for v in rgb[inside].mean(axis=0)]
        st['clipped_hi_frac'] = round(float((lum[inside] > 0.985).mean()), 4)
        out[key] = st
        imgs[key] = (rgb, a, W, H)

    # ---- pass/fail checks --------------------------------------------------
    checks = {}
    for key in ('char_raccoon_day', 'char_raccoon_night'):
        s = out[key]
        checks[key] = {
            'size_1024x896': s['size'] == [1024, 896],
            'rgba': s['rgba'],
            'corners_alpha0': all(v <= 0.001 for v in s['corner_alpha']),
            'margins_LR_6_11pct': 0.06 <= s['margin_left'] <= 0.11 and 0.06 <= s['margin_right'] <= 0.11,
            'margins_TB_7_12pct': 0.07 <= s['margin_top'] <= 0.12 and 0.07 <= s['margin_bottom'] <= 0.12,
            'subject_height_78_88pct': 0.78 <= s['subject_height_frac'] <= 0.88,
            'subject_width_78_88pct': 0.78 <= s['subject_width_frac'] <= 0.88,
            'lighting_not_black_not_blown': 0.28 <= s['mean_lum_inside'] <= 0.88 and s['p05_lum_inside'] >= 0.07 and s['p95_lum_inside'] <= 0.999 and s['clipped_hi_frac'] <= 0.05,
            'transparent_bg': s['transparent_frac'] >= 0.25,
        }
        checks[key]['all_pass'] = all(checks[key].values())
    s = out['avatar_raccoon']
    checks['avatar_raccoon'] = {
        'size_512x512': s['size'] == [512, 512],
        'rgba': s['rgba'],
        'corners_alpha0': all(v <= 0.001 for v in s['corner_alpha']),
        'round_badge_cover_60_70pct': 0.60 <= 1.0 - s['transparent_frac'] <= 0.70,
        'centered': abs(s['center_x'] - 0.5) <= 0.02 and abs(s['center_y'] - 0.5) <= 0.02,
        'margins_3_8pct': 0.03 <= s['margin_left'] <= 0.08 and 0.03 <= s['margin_right'] <= 0.08,
        'lighting_not_black_not_blown': 0.55 <= s['mean_lum_inside'] <= 0.96 and s['p95_lum_inside'] <= 0.999 and s['clipped_hi_frac'] <= 0.08,
    }
    checks['avatar_raccoon']['all_pass'] = all(checks['avatar_raccoon'].values())

    # ---- composites + readability thumbs -----------------------------------
    CREAM = (253, 246, 228)
    NAVY = (27, 23, 54)
    for key, (rgb, a, W, H) in imgs.items():
        for nm, bgc in (('cream', CREAM), ('navy', NAVY)):
            compose_on(rgb, a, bgc).save(os.path.join(CHECK_DIR, '%s_on_%s.png' % (key, nm)), optimize=True)
    for key, (rgb, a, W, H) in imgs.items():
        for tw in (256, 128, 92):
            th = int(round(tw * H / float(W)))
            compose_on(rgb, a, CREAM).resize((tw, th), Image.LANCZOS).save(os.path.join(CHECK_DIR, '%s_%d_on_cream.png' % (key, tw)), optimize=True)
            compose_on(rgb, a, NAVY).resize((tw, th), Image.LANCZOS).save(os.path.join(CHECK_DIR, '%s_%d_on_navy.png' % (key, tw)), optimize=True)
    for nm, bgc in (('cream', CREAM), ('navy', NAVY)):
        tiles = []
        for key in ('char_raccoon_day', 'char_raccoon_night', 'avatar_raccoon'):
            rgb, a, W, H = imgs[key]
            tiles.append(compose_on(rgb, a, bgc).resize((320, int(round(320 * H / float(W)))), Image.LANCZOS))
        gap = 18
        wsum = sum(t.width for t in tiles) + gap * (len(tiles) + 1)
        hmax = max(t.height for t in tiles) + gap * 2
        sheet = Image.new('RGB', (wsum, hmax), bgc)
        x = gap
        for t in tiles:
            sheet.paste(t, (x, gap + (hmax - 2 * gap - t.height) // 2))
            x += t.width + gap
        sheet.save(os.path.join(CHECK_DIR, 'contact_320_on_%s.png' % nm), optimize=True)
    strip_tiles = []
    for key in ('char_raccoon_day', 'char_raccoon_night', 'avatar_raccoon'):
        rgb, a, W, H = imgs[key]
        strip_tiles.append(compose_on(rgb, a, CREAM).resize((92, int(round(92 * H / float(W)))), Image.LANCZOS))
    gap = 14
    sw = sum(t.width for t in strip_tiles) + gap * (len(strip_tiles) + 1)
    sh = max(t.height for t in strip_tiles) + gap * 2
    strip = Image.new('RGB', (sw, sh), CREAM)
    x = gap
    for t in strip_tiles:
        strip.paste(t, (x, gap))
        x += t.width + gap
    strip.save(os.path.join(CHECK_DIR, 'strip_92_on_cream.png'), optimize=True)
    all_pass = all(v.get('all_pass', True) for v in checks.values())
    report = {'assets': out, 'checks': checks, 'all_pass': all_pass, 'time': time.strftime('%Y-%m-%d %H:%M:%S')}
    json.dump(report, open(os.path.join(WORK, 'verify.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(report, indent=1, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='final')
    ap.add_argument('--which', default='day,night,avatar')
    ap.add_argument('--res', type=int, default=1024)
    ap.add_argument('--res-y', type=int, default=896)
    ap.add_argument('--samples', type=int, default=72)
    ap.add_argument('--tag', default='')
    ap.add_argument('--reframe', action='store_true')
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--compose-avatar', nargs=2, default=None)
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)
    if args.compose_avatar:
        compose_avatar(args.compose_avatar[0], args.compose_avatar[1])
        return
    if args.verify:
        verify()
        return
    if not HAS_BPY:
        raise SystemExit('bpy required for render modes')
    for d in (WORK, PREVIEW_DIR, CHECK_DIR):
        os.makedirs(d, exist_ok=True)
    which = [w.strip() for w in args.which.split(',') if w.strip()]
    print('G2_RACCOON_START mode=%s which=%s res=%s samples=%d seed=%d' % (args.mode, which, args.res, args.samples, SEED), flush=True)
    timings, details = {}, {}
    fr = None
    if any(w in ('day', 'night') for w in which):
        fr = compute_framing(force=args.reframe)
    for w in which:
        if w in ('day', 'night'):
            key, total, det = run_char(w, fr, args.mode, args.res, args.res_y, args.samples, args.tag)
        elif w == 'avatar':
            key, total, det = run_avatar(args.mode, 512 if args.mode == 'final' else 384, args.samples, args.tag)
        else:
            continue
        timings[key] = round(total, 1)
        details[key] = det
        if args.mode == 'final':
            merge_json(os.path.join(WORK, 'timings.json'), {key: round(total, 1)})
            merge_json(os.path.join(WORK, 'timings_detail.json'), {key: det})
    print('G2_RACCOON_ALL_DONE', flush=True)


if __name__ == '__main__':
    main()
