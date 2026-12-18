#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch1 - Style C watercolor 3D - 猫头鹰博士 char_owl + avatar_owl
Usage (Blender 4.5.17 LTS, Cycles CPU only):
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_owl.py -- \
      --mode final --which day,night,avatar --res 1024 --samples 72
  ... --mode preview --which day,night,avatar --res 512 --samples 24 --tag t1
  ... --mode final --which day --reframe        (force re-frame)
  /home/ai_infra/venv/bin/python style_c_g2_owl.py --verify        (self-check + contact sheets)
  /home/ai_infra/venv/bin/python style_c_g2_owl.py --compose-avatar <post.png> <out.png>
Outputs:
  out/final/c_watercolor/characters/char_owl_{day,night}.png (1024x896 RGBA transparent)
  out/final/c_watercolor/characters/avatar_owl.png (512x512 RGBA, cream watercolor disc)
  out/blend/g2_char_owl_{day,night}.blend (packed)
  work/g2_owl/{raw_*,timings.json,timings_detail.json,verify.json,check/*}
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
WORK = os.path.join(ROOT, 'work/g2_owl')
PREVIEW_DIR = os.path.join(WORK, 'preview')
CHECK_DIR = os.path.join(WORK, 'check')
FINAL_DIR = os.path.join(ROOT, 'out/final/c_watercolor/characters')
BLEND_DIR = os.path.join(ROOT, 'out/blend')
VENV_PY = '/home/ai_infra/venv/bin/python'
SCRIPT = os.path.join(ROOT, 'blender/style_c_g2_owl.py')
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
#  Palette (day / night)  -- brand C palette from G2 brief
# ---------------------------------------------------------------------------
PAL_DAY = {
    'brown': '#B87B4E', 'brown_dark': '#8A5838', 'brown_light': '#D29A64',
    'moss': '#7FA36B', 'moss_deep': '#4F7F63', 'moss_light': '#A6C28A',
    'cream': '#FFF1D8', 'cream_soft': '#F6E2C0',
    'blush': '#EE9296',
    'honey': '#E9AD45', 'honey_light': '#F6C77A', 'honey_dark': '#B77C26',
    'berry': '#B93B52', 'berry_deep': '#8E2A3D',
    'ink': '#3A2A20', 'frame': '#6B4226',
    'beak': '#E8A23F', 'beak_dark': '#C9782F',
    'chick': '#F8CC5E', 'chick_belly': '#FFF0C0', 'chick_beak': '#E8903A', 'chick_wing': '#EDB64A',
    'wood': '#9A7352', 'wood_dark': '#7A5638',
    'grass': '#8FBE84', 'grass_dark': '#5F9C6E',
    'leaf': '#5F9C6E', 'leaf_dark': '#3F7E5C', 'leaf_light': '#8FBE84',
    'mush_red': '#C9483F', 'mush_stem': '#FFF1D8', 'mush_spot': '#FFFAF0',
    'petal': '#FFF9EC', 'petal_center': '#F3C56B',
    'book_page': '#FFF8EA', 'bookmark': '#F0B24A',
    'moon': '#FFE5A8', 'star': '#FFE08A', 'firefly': '#FFE08A',
    'butterfly_a': '#F3C56B', 'butterfly_b': '#EFA5AC', 'butterfly_body': '#4A362A',
    'iris': '#C98A3C', 'iris_light': '#F3C87A', 'iris_dark': '#8A5A22',
}
PAL_NIGHT = {
    'brown': '#BC7E58', 'brown_dark': '#8A5A52', 'brown_light': '#D6A070',
    'moss': '#5E9486', 'moss_deep': '#3E6C76', 'moss_light': '#8FBE9E',
    'cream': '#F6E9D8', 'cream_soft': '#EAD6C2',
    'blush': '#E58A90',
    'honey': '#EFB866', 'honey_light': '#F6C77A', 'honey_dark': '#B98A4A',
    'berry': '#D9616F', 'berry_deep': '#A84459',
    'ink': '#2A1C22', 'frame': '#E0AC62',
    'beak': '#EFB05A', 'beak_dark': '#C98A4E',
    'chick': '#F6CC6E', 'chick_belly': '#F8E7C4', 'chick_beak': '#F0A04A', 'chick_wing': '#E8B452',
    'wood': '#6E5058', 'wood_dark': '#4E3848',
    'grass': '#6BA28C', 'grass_dark': '#4C8377',
    'leaf': '#4C8A82', 'leaf_dark': '#2F6068', 'leaf_light': '#7FB8A2',
    'mush_red': '#D9616F', 'mush_stem': '#F0DFCC', 'mush_spot': '#FFE9B8',
    'petal': '#F7E8D0', 'petal_center': '#F6C77A',
    'book_page': '#F3E3CC', 'bookmark': '#FFD98A',
    'moon': '#FFE5A8', 'star': '#FFE08A', 'firefly': '#FFE08A',
    'butterfly_a': '#F3C56B', 'butterfly_b': '#E2707C', 'butterfly_body': '#2E2630',
    'iris': '#E0A650', 'iris_light': '#FFE0A0', 'iris_dark': '#9A6A2A',
}
TRI_OVERRIDE = {
    'cream': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
    'cream_soft': dict(dk=0.80, ltv=0.32, sat_l=0.74, sat_d=1.22),
    'chick_belly': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.22),
    'book_page': dict(dk=0.80, ltv=0.32, sat_l=0.75, sat_d=1.20),
    'mush_stem': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
    'petal': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
}


def wmat(name, key, **kw):
    pal = PAL_NIGHT if C.NIGHT else PAL_DAY
    tri = C.auto_tri(pal[key], **TRI_OVERRIDE.get(key, {}))
    return C.wc_mat(name, tri[0], tri[1], tri[2], tri[3], **kw)


# ---------------------------------------------------------------------------
#  Camera
# ---------------------------------------------------------------------------
TARGET_C = (-0.04, 0.0, 1.39)
OFFSET_C = (0.10, -1.0, 0.20)
ORTHO0_C = 3.75
DIST_C = 13.0
TARGET_A = (0.08, 0.0, 2.02)
OFFSET_A = (0.035, -1.0, 0.075)
ORTHO_A = 2.62
DIST_A = 12.0
SPAN_C = 0.835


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
def owl_lights(fr, night):
    tgt = Vector((-0.02, 0.0, 1.45))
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
        C.point_light('book_warm', (0.0, -1.35, 1.00), 10, '#FFE0A0', radius=0.30)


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


def build_owl(fr):
    night = C.NIGHT
    rng = random.Random(SEED + 77)
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    owl_lights(fr, night)

    # ---------------- materials ------------------------------------------
    em = 0.18 if not night else 0.21
    m_body = wmat('owl_body_m', 'brown', emission=em, mottle_scale=1.9, mottle_detail=4.0, edge_fac=0.62, edge_blend=0.40, point_fac=0.35, bump=0.09, bump_scale=34.0, grain=0.24)
    m_body_d = wmat('owl_body_d_m', 'brown_dark', emission=em - 0.01, mottle_scale=2.2, edge_fac=0.58, point_fac=0.35, bump=0.09, bump_scale=34.0, grain=0.24)
    m_body_l = wmat('owl_body_l_m', 'brown_light', emission=em + 0.04, mottle_scale=2.6, edge_fac=0.5, edge_blend=0.36, bump=0.07, grain=0.16)
    m_moss = wmat('owl_moss_m', 'moss', emission=em, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.38, point_fac=0.32, bump=0.09, bump_scale=34.0, grain=0.24)
    m_moss_d = wmat('owl_moss_d_m', 'moss_deep', emission=em - 0.02, mottle_scale=2.2, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.38, point_fac=0.32, bump=0.09, bump_scale=34.0, grain=0.24)
    m_moss_l = wmat('owl_moss_l_m', 'moss_light', emission=em + 0.05, mottle_scale=2.6, edge_fac=0.5, bump=0.07, grain=0.16)
    m_cream = wmat('owl_cream_m', 'cream', emission=em + 0.02, mottle_scale=2.4, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.36, point_fac=0.20, bump=0.07, bump_scale=36.0, grain=0.16)
    m_cream_s = wmat('owl_cream_s_m', 'cream_soft', emission=em + 0.01, mottle_scale=2.6, edge_fac=0.48, edge_blend=0.34, bump=0.06, grain=0.16)
    m_blush = wmat('owl_blush_m', 'blush', emission=0.46 if not night else 0.38, mottle_scale=3.4, edge_fac=0.36, edge_blend=0.30, bump=0.03, grain=0.08, rough=0.85)
    m_ink = wmat('owl_ink_m', 'ink', emission=0.08 if not night else 0.10, mottle_scale=5.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.55, spec=0.30)
    m_frame = wmat('owl_frame_m', 'frame', emission=0.26 if not night else 0.42, mottle_scale=3.0, edge_fac=0.40, edge_blend=0.35, point_fac=0.15, bump=0.05, grain=0.15, rough=0.55, spec=0.25)
    m_glint = C.emission_mat('owl_ring_glint', '#FFF0C8' if not night else '#FFE9B8', 1.9 if not night else 2.6)
    m_honey = wmat('owl_honey_m', 'honey', emission=0.40 if not night else 0.46, mottle_scale=3.0, edge_fac=0.45, point_fac=0.25, bump=0.06, grain=0.18)
    m_honey_l = wmat('owl_honey_l_m', 'honey_light', emission=0.50 if not night else 0.62, mottle_scale=3.5, edge_fac=0.40, bump=0.05, grain=0.14)
    m_honey_d = wmat('owl_honey_d_m', 'honey_dark', emission=0.24 if not night else 0.34, mottle_scale=3.0, edge_fac=0.48, bump=0.06, grain=0.18)
    m_beak = wmat('owl_beak_m', 'beak', emission=0.38 if not night else 0.46, mottle_scale=4.0, edge_fac=0.48, bump=0.05, grain=0.14)
    m_beak_d = wmat('owl_beak_d_m', 'beak_dark', emission=0.28 if not night else 0.36, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.12)
    m_berry = wmat('owl_berry_m', 'berry', emission=0.18 if not night else 0.22, mottle_scale=2.6, edge_fac=0.55, point_fac=0.3, bump=0.09, grain=0.24)
    m_berry_d = wmat('owl_berry_d_m', 'berry_deep', emission=0.16 if not night else 0.20, mottle_scale=2.6, edge_fac=0.52, bump=0.08, grain=0.24)
    m_page = wmat('owl_page_m', 'book_page', emission=0.30 if not night else 0.12, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.52, edge_blend=0.38, point_fac=0.25, bump=0.09, bump_scale=40.0, grain=0.22)
    m_book_ink = wmat('owl_book_ink_m', 'ink', emission=0.12 if not night else 0.16, mottle_scale=5.0, edge_fac=0.2, bump=0.0, grain=0.1, rough=0.7, spec=0.15)
    m_doodle = wmat('owl_doodle_m', 'honey', emission=0.55 if not night else 1.25, mottle_scale=5.0, edge_fac=0.2, bump=0.0, grain=0.1, rough=0.7)
    m_chick = wmat('owl_chick_m', 'chick', emission=0.30 if not night else 0.44, mottle_scale=3.0, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.36, point_fac=0.28, bump=0.06, bump_scale=36.0, grain=0.16)
    m_chick_belly = wmat('owl_chick_belly_m', 'chick_belly', emission=0.32 if not night else 0.42, mottle_scale=3.2, edge_fac=0.42, edge_blend=0.32, bump=0.05, grain=0.14)
    m_chick_wing = wmat('owl_chick_wing_m', 'chick_wing', emission=0.28 if not night else 0.42, mottle_scale=3.0, edge_fac=0.48, bump=0.05, grain=0.16)
    m_chick_beak = wmat('owl_chick_beak_m', 'chick_beak', emission=0.42 if not night else 0.54, mottle_scale=4.5, edge_fac=0.42, bump=0.04, grain=0.10)
    m_wood = wmat('owl_wood_m', 'wood', emission=0.15 if not night else 0.20, mottle_scale=1.8, mottle_detail=4.5, edge_fac=0.60, edge_blend=0.38, point_fac=0.32, bump=0.12, bump_scale=30.0, grain=0.26)
    m_wood_d = wmat('owl_wood_d_m', 'wood_dark', emission=0.14 if not night else 0.19, mottle_scale=2.2, mottle_detail=4.5, edge_fac=0.58, point_fac=0.32, bump=0.12, bump_scale=30.0, grain=0.26)
    m_grass = wmat('owl_grass_m', 'grass', emission=0.17 if not night else 0.20, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.44, edge_blend=0.34, bump=0.09, bump_scale=28.0)
    m_grass_d = wmat('owl_grass_d_m', 'grass_dark', emission=0.15 if not night else 0.20, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.44, edge_blend=0.34, bump=0.09, bump_scale=28.0)
    m_leaf = wmat('owl_leaf_m', 'leaf', emission=0.16 if not night else 0.18, mottle_scale=3.0, edge_fac=0.44, bump=0.05, grain=0.16)
    m_leaf_d = wmat('owl_leaf_d_m', 'leaf_dark', emission=0.14 if not night else 0.17, mottle_scale=3.0, edge_fac=0.44, bump=0.05, grain=0.16)
    m_leaf_l = wmat('owl_leaf_l_m', 'leaf_light', emission=0.18 if not night else 0.20, mottle_scale=3.0, edge_fac=0.44, bump=0.05, grain=0.16)
    m_petal = wmat('owl_petal_m', 'petal', emission=0.24 if not night else 0.20, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9)
    m_petal_c = wmat('owl_petal_c_m', 'petal_center', emission=0.36 if not night else 0.78, mottle_scale=5.0, bump=0.05)
    m_mush_stem = wmat('owl_mush_stem_m', 'mush_stem', emission=0.22 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.12)
    m_mush_cap = wmat('owl_mush_cap_m', 'mush_red', emission=0.18 if not night else 0.22, mottle_scale=2.0, edge_fac=0.60, point_fac=0.30, bump=0.14)
    m_mush_spot = wmat('owl_mush_spot_m', 'mush_spot', emission=0.26 if not night else 0.88, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.12)
    m_bfly_a = wmat('owl_bfly_a_m', 'butterfly_a', emission=0.34, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15)
    m_bfly_b = wmat('owl_bfly_b_m', 'butterfly_b', emission=0.34, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15)
    m_bfly_dot = wmat('owl_bfly_dot_m', 'cream', emission=0.36, mottle_scale=5.0, edge_fac=0.35, bump=0.02, grain=0.10)
    m_bfly_body = wmat('owl_bfly_body_m', 'butterfly_body', emission=0.10, mottle_scale=6.0, bump=0.02, grain=0.10)
    eye_m = C.eye_mat('owl_eye_m', '#2B1B16', night=night)
    iris_m = C.wc_mat('owl_iris_m', PAL_NIGHT['iris'] if night else PAL_DAY['iris'],
                      PAL_NIGHT['iris_dark'] if night else PAL_DAY['iris_dark'],
                      PAL_NIGHT['iris_light'] if night else PAL_DAY['iris_light'],
                      '#5A3A18', rough=0.28, spec=0.40, mottle_scale=5.0, mottle_detail=2.0,
                      grain=0.08, bump=0.0, edge_fac=0.30, edge_blend=0.25,
                      emission=0.38 if not night else 0.52, emit_from='final')
    glint_hi = C.emission_mat('owl_glint_hi', '#FFF9EC', 5.0)
    glint_lo = C.emission_mat('owl_glint_lo', '#FFE9C0', 2.6)
    mm_mush = dict(stem=m_mush_stem, cap=m_mush_cap, spot=m_mush_spot)
    mm_flower = dict(petal=m_petal, center=m_petal_c, stem=m_leaf_d, leaf=m_leaf)
    mm_bfly = dict(wing_a=m_bfly_a, wing_b=m_bfly_b, dot=m_bfly_dot, body=m_bfly_body)
    mm_bfly2 = dict(wing_a=m_bfly_b, wing_b=m_bfly_a, dot=m_bfly_dot, body=m_bfly_body)

    # ---------------- mossy branch base -----------------------------------
    C.ellipsoid('base_moss_L', (-0.80, 0.04, 0.28), (0.62, 0.46, 0.20), m_grass, wobble=0.075, seed=1.2, subsurf=1, segs=40, rings=22)
    C.ellipsoid('base_moss_C', (0.02, 0.02, 0.25), (0.78, 0.52, 0.21), m_grass_d, wobble=0.070, seed=2.4, subsurf=1, segs=40, rings=22)
    C.ellipsoid('base_moss_R', (0.82, 0.05, 0.29), (0.56, 0.44, 0.19), m_grass, wobble=0.065, seed=3.6, subsurf=1, segs=40, rings=22)
    C.ellipsoid('base_moss_top', (-0.30, -0.26, 0.34), (0.50, 0.32, 0.10), m_grass_d, wobble=0.10, seed=4.4, segs=28, rings=14)
    C.ellipsoid('base_moss_top2', (0.40, -0.28, 0.34), (0.42, 0.28, 0.09), m_grass, wobble=0.10, seed=5.1, segs=28, rings=14)
    # branch across the front
    br_pts = [(-1.52, -0.10, 0.42), (-1.24, -0.27, 0.32), (-0.78, -0.39, 0.26), (-0.18, -0.43, 0.24),
              (0.42, -0.42, 0.25), (0.92, -0.36, 0.29), (1.30, -0.24, 0.35), (1.52, -0.10, 0.43)]
    br_r = [0.060, 0.115, 0.150, 0.165, 0.160, 0.145, 0.110, 0.060, 0.030]
    C.tube('branch_main', br_pts, br_r, m_wood, segs=20, steps=7, wobble=0.04, rng=rng, subsurf=1)
    # bark strokes on branch
    for k, (bx, bz) in enumerate(((-0.92, 0.30), (-0.48, 0.27), (0.10, 0.25), (0.62, 0.26), (1.08, 0.30))):
        C.curve_obj('bark_%d' % k, C.wobble_line((bx - 0.12, -0.576, bz), (bx + 0.13, -0.578, bz + 0.015), amp=0.008, n=10, seed=k * 3.1, rng=rng), 0.010, m_wood_d, resolution=1)
    # twig left (up to the left)
    C.tube('twig_L', [(-1.44, -0.10, 0.40), (-1.52, -0.08, 0.50), (-1.58, -0.07, 0.60)], [0.060, 0.042, 0.020, 0.008], m_wood, segs=12, steps=5, wobble=0.04, rng=rng)
    leaf_sprig(rng, 'twig_L1', (-1.52, -0.08, 0.50), (-1.68 + 0.12, -0.09, 0.74), m_leaf, lift=0.03, width=0.115)
    leaf_sprig(rng, 'twig_L2', (-1.48, -0.09, 0.46), (-1.30, -0.10, 0.66), m_leaf_l, lift=0.03, width=0.10)
    # twig right
    C.tube('twig_R', [(1.44, -0.10, 0.41), (1.53, -0.08, 0.51), (1.58, -0.07, 0.62)], [0.060, 0.042, 0.020, 0.008], m_wood, segs=12, steps=5, wobble=0.04, rng=rng)
    leaf_sprig(rng, 'twig_R1', (1.53, -0.08, 0.51), (1.66 - 0.12, -0.09, 0.78), m_leaf, lift=0.03, width=0.115)
    leaf_sprig(rng, 'twig_R2', (1.50, -0.09, 0.47), (1.34, -0.10, 0.68), m_leaf_l, lift=0.03, width=0.10)

    # ---------------- owl 博士 --------------------------------------------
    # body + moss mantle/shoulders + cream belly rim
    C.ellipsoid('owl_body', (0.0, 0.03, 0.98), (0.72, 0.60, 0.74), m_body, wobble=0.03, seed=11.0, subsurf=1, segs=42, rings=24)
    C.ellipsoid('owl_mantle', (0.0, 0.14, 1.16), (0.76, 0.52, 0.64), m_moss, wobble=0.04, seed=11.6, subsurf=1, segs=40, rings=22)
    C.ellipsoid('owl_belly', (0.0, -0.42, 0.98), (0.53, 0.26, 0.56), m_cream, wobble=0.035, seed=12.0, subsurf=1, segs=36, rings=20)
    # head
    HC = Vector((-0.03, 0.0, 1.86))
    HR = Vector((0.82, 0.68, 0.60))
    C.ellipsoid('owl_head', tuple(HC), tuple(HR), m_body, wobble=0.028, seed=13.0, subsurf=1, segs=46, rings=28)

    # feather spots on body sides (hand-painted)
    for sgn in (-1, 1):
        for k, (fx, fz, rr) in enumerate(((0.47, 1.18, 0.082), (0.59, 0.98, 0.072), (0.42, 0.82, 0.062))):
            q = 1.0 - (fx / 0.72) ** 2 - ((fz - 0.98) / 0.74) ** 2
            fy = 0.03 - 0.60 * math.sqrt(max(0.0, q))
            n = Vector((fx / 0.72 ** 2, (fy - 0.03) / 0.60 ** 2, (fz - 0.98) / 0.74 ** 2)).normalized()
            qb = n.to_track_quat('Z', 'Y')
            C.ellipsoid('owl_spot_%d_%d' % (sgn, k), (sgn * (fx + n.x * 0.012), fy + n.y * 0.012, fz + n.z * 0.012),
                        (rr, rr * 0.62, 0.030), m_honey_l if k != 1 else m_cream_s, quat=qb, segs=20, rings=10, wobble=0.08, seed=30 + k + sgn)

    # facial disc (two cream lobes + chin)
    lobes = [(-0.33, -0.49, 1.90, 0.46, 0.26, 0.44), (0.27, -0.49, 1.90, 0.46, 0.26, 0.44), (-0.03, -0.52, 1.72, 0.34, 0.25, 0.30)]

    def face_y(x, z):
        best = 1.0
        for (cx, cy, cz, rx, ry, rz) in lobes:
            q = 1.0 - ((x - cx) / rx) ** 2 - ((z - cz) / rz) ** 2
            if q > 0:
                best = min(best, cy - ry * math.sqrt(q))
        return best

    def head_y(x, z):
        q = 1.0 - ((x - HC.x) / HR.x) ** 2 - ((z - HC.z) / HR.z) ** 2
        return HC.y - HR.y * math.sqrt(max(0.0, q))

    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('owl_face_' + tag, (sgn * 0.30 - 0.03, -0.49, 1.90), (0.46, 0.26, 0.44), m_cream,
                    rot=(0.0, 0.0, sgn * 0.10), wobble=0.035, seed=15.0 + sgn, subsurf=1, segs=40, rings=22)
    C.ellipsoid('owl_face_chin', (-0.03, -0.52, 1.72), (0.34, 0.25, 0.30), m_cream, wobble=0.030, seed=16.0, subsurf=1, segs=36, rings=20)

    # eyes (amber iris + dark pupil + twin glints)
    EZ = 1.995
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex = -0.03 + sgn * 0.30
        ey = face_y(ex, EZ) + 0.018
        C.ellipsoid('owl_eye_' + tag, (ex, ey, EZ), (0.118, 0.085, 0.128), eye_m, rot=(0.0, 0.0, sgn * 0.05), segs=30, rings=20)
        C.ellipsoid('owl_iris_' + tag, (ex, ey - 0.057, EZ), (0.092, 0.042, 0.100), iris_m, segs=30, rings=18)
        C.ellipsoid('owl_pupil_' + tag, (ex, ey - 0.090, EZ), (0.055, 0.036, 0.064), eye_m, segs=26, rings=16)
        C.ellipsoid('owl_glint1_' + tag, (ex - 0.032, ey - 0.126, EZ + 0.042), (0.030, 0.013, 0.034), glint_hi, rot=(0.0, 0.0, 0.25), segs=18, rings=10)
        C.ellipsoid('owl_glint2_' + tag, (ex + 0.036, ey - 0.122, EZ - 0.040), (0.014, 0.009, 0.016), glint_lo, segs=14, rings=8)

    # round glasses: two rings + bridge + temple arms + glints
    GR = 0.248
    GY = -0.882
    GR_Z = 1.995
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex = -0.03 + sgn * 0.30
        pts = []
        n = 44
        for i in range(n):
            a = 2.0 * math.pi * i / n
            rr = GR + 0.004 * math.sin(3.0 * a + 0.7 + sgn)
            pts.append((ex + rr * math.cos(a), GY + 0.004 * math.sin(2.0 * a + 0.3), GR_Z + rr * math.sin(a)))
        C.curve_obj('glasses_ring_' + tag, pts, 0.034, m_frame, cyclic=True, resolution=4)
        # hinge knob on outer side
        C.ellipsoid('glasses_hinge_' + tag, (ex + sgn * GR, GY + 0.01, GR_Z + 0.02), (0.044, 0.044, 0.044), m_frame, segs=18, rings=10)
        # temple arm running back to the head
        arm = [(ex + sgn * GR, GY + 0.02, GR_Z + 0.02), (ex + sgn * (GR + 0.10), GY + 0.20, GR_Z + 0.03),
               (ex + sgn * (GR + 0.13), GY + 0.40, GR_Z + 0.03), (ex + sgn * (GR + 0.11), GY + 0.52, GR_Z + 0.02)]
        C.tube('glasses_arm_' + tag, arm, [0.030, 0.028, 0.024, 0.020, 0.016], m_frame, segs=12, steps=6, wobble=0.02, rng=rng)
        # warm highlight arc on upper-left of each ring
        hl = []
        for i in range(9):
            a = 1.95 + 0.62 * i / 8.0
            hl.append((ex + (GR + 0.006) * math.cos(a), GY - 0.034, GR_Z + (GR + 0.006) * math.sin(a)))
        C.curve_obj('glasses_hl_' + tag, hl, 0.0105, m_glint, resolution=2)
        # tiny lens shine arc inside upper-left
        ln = []
        for i in range(6):
            a = 2.02 + 0.42 * i / 5.0
            ln.append((ex + 0.135 * math.cos(a), GY - 0.020, GR_Z + 0.135 * math.sin(a)))
        C.curve_obj('glasses_lens_' + tag, ln, 0.0085, m_glint, resolution=2)
    # bridge (arch over the beak)
    bridge = [(-0.115, GY + 0.006, 2.005), (-0.082, GY - 0.010, 2.040), (-0.045, GY - 0.018, 2.060),
              (0.000, GY - 0.020, 2.066), (0.045, GY - 0.018, 2.058), (0.080, GY - 0.010, 2.036), (0.108, GY + 0.006, 2.002)]
    C.tube('glasses_bridge', C.catmull_rom(bridge, 6), [0.026, 0.030, 0.030, 0.028, 0.026], m_frame, segs=14, steps=6)

    # brows: little honey feather tufts above the rings
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        bx = -0.03 + sgn * 0.37
        bz = 2.375
        by = head_y(bx, bz) - 0.030
        C.ellipsoid('owl_brow_' + tag, (bx, by, bz), (0.130, 0.042, 0.052), m_honey_l,
                    rot=(0.0, sgn * 0.34, sgn * 0.16), wobble=0.08, seed=18.0 + sgn, segs=22, rings=12)

    # beak
    by0 = min(face_y(0.0, 1.80), face_y(0.0, 1.84))
    C.ellipsoid('owl_beak', (-0.03, by0 - 0.060, 1.815), (0.100, 0.108, 0.128), m_beak, rot=(0.20, 0.0, 0.0), wobble=0.04, seed=19.0, subsurf=1, segs=28, rings=16)
    C.ellipsoid('owl_beak_tip', (-0.03, by0 - 0.118, 1.748), (0.060, 0.062, 0.072), m_beak_d, rot=(0.30, 0.0, 0.0), wobble=0.04, seed=19.5, segs=24, rings=14)
    C.ellipsoid('owl_beak_hl', (-0.066, by0 - 0.148, 1.848), (0.026, 0.014, 0.034), m_honey_l, rot=(0.25, 0.2, 0.0), segs=16, rings=10)

    # blush on cheeks
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        bx = -0.03 + sgn * 0.535
        bz = 1.800
        by = face_y(bx, bz)
        n = Vector((sgn * 0.46, -0.86, 0.14)).normalized()
        qb = n.to_track_quat('Y', 'Z')
        C.ellipsoid('owl_blush_' + tag, (bx + n.x * 0.014, by + n.y * 0.014, bz + n.z * 0.014), (0.108, 0.030, 0.068),
                    m_blush, quat=qb, wobble=0.08, seed=20.0 + sgn, segs=24, rings=12)
        for k, (fx, fz) in enumerate(((0.405, 1.845), (0.445, 1.795))):
            fy = face_y(sgn * fx - 0.03, fz)
            C.ellipsoid('owl_freckle_%s_%d' % (tag, k), (sgn * fx - 0.03, fy - 0.010, fz), (0.022, 0.012, 0.022), m_honey_d, segs=14, rings=8)

    # ear tufts
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        root = C.add_empty('ear_root_' + tag, (sgn * 0.60 - 0.03, -0.02, 2.26), (0.02, sgn * 0.22, 0.0))
        pts = [(0.0, 0.0, 0.0), (sgn * 0.050, 0.0, 0.15), (sgn * 0.130, 0.0, 0.29), (sgn * 0.230, 0.0, 0.39)]
        C.tube('ear_outer_' + tag, pts, [0.155, 0.138, 0.095, 0.048, 0.012], m_body_d, segs=22, steps=7,
               scale=(1.0, 0.60, 1.0), parent=root, wobble=0.03, rng=rng)
        pts_i = [(sgn * 0.020, 0.0, 0.05), (sgn * 0.070, 0.0, 0.17), (sgn * 0.140, 0.0, 0.29), (sgn * 0.215, 0.0, 0.37)]
        C.tube('ear_inner_' + tag, pts_i, [0.085, 0.070, 0.045, 0.020, 0.006], m_honey_l, segs=18, steps=7,
               loc=(0.0, -0.046, 0.0), scale=(1.0, 0.42, 1.0), parent=root, wobble=0.04, rng=rng)

    # ---------------- doctoral mortarboard cap ----------------------------
    C.ellipsoid('cap_dome', (-0.03, -0.02, 2.42), (0.46, 0.43, 0.22), m_moss_d, wobble=0.035, seed=31.0, subsurf=1, segs=38, rings=20)
    C.make_slab('cap_board', 1.10, 1.10, 0.075, 0.15, m_moss, m_moss_d,
                loc=(-0.03, -0.045, 2.635), rot=(math.radians(9.0), math.radians(-6.0), math.radians(20.0)),
                bevel=0.028, bevel_segs=3, n=8, wobble=0.012, rng=rng)
    # honey band around the dome base
    band = []
    for i in range(40):
        a = 2.0 * math.pi * i / 40
        band.append((-0.03 + 0.462 * math.cos(a), -0.02 + 0.435 * math.sin(a), 2.455 + 0.010 * math.sin(2 * a + 0.6)))
    C.curve_obj('cap_band', band, 0.028, m_honey, cyclic=True, resolution=3)
    # golden button + star pin on cap front
    C.ellipsoid('cap_button', (-0.03, -0.05, 2.705), (0.072, 0.072, 0.052), m_honey, wobble=0.06, seed=32.0, segs=22, rings=12)
    C.ellipsoid('cap_pin', (-0.30, -0.235, 2.505), (0.052, 0.036, 0.052), m_honey_l, rot=(0.15, 0.0, 0.0), segs=18, rings=10)
    # gold tassel hanging on the viewer-left side
    tas = [(-0.02, -0.09, 2.712), (-0.14, -0.11, 2.715), (-0.33, -0.16, 2.690), (-0.52, -0.24, 2.625),
           (-0.66, -0.36, 2.520), (-0.735, -0.46, 2.400), (-0.745, -0.52, 2.290)]
    C.tube('cap_tassel_cord', tas, [0.028, 0.030, 0.030, 0.028, 0.026, 0.024, 0.023], m_honey_d, segs=14, steps=7, wobble=0.03, rng=rng)
    C.ellipsoid('cap_tassel_knot', (-0.748, -0.535, 2.262), (0.060, 0.054, 0.052), m_berry, wobble=0.05, seed=33.0, segs=22, rings=12)
    for k, (dx, dz, ln) in enumerate(((-0.055, -0.005, 0.20), (-0.018, 0.004, 0.23), (0.022, 0.002, 0.225), (0.058, -0.008, 0.19))):
        x0 = -0.748 + dx * 0.55
        C.tube('cap_tassel_%d' % k, [(x0, -0.545, 2.228), (x0 + dx * 0.45, -0.560, 2.228 - ln * 0.55), (x0 + dx, -0.565, 2.228 - ln)],
               [0.040, 0.032, 0.016, 0.006], m_honey_l, segs=12, steps=5, wobble=0.04, rng=rng)

    # ---------------- storybook (star atlas) held by wings ----------------
    HW, HH = 0.44, 0.285
    book_loc = Vector((0.0, -0.865, 0.965))
    book_R = Euler((math.radians(66.0), 0.0, math.radians(-2.0)), 'XYZ').to_matrix()
    book_M = Matrix.Translation(book_loc) @ book_R.to_4x4()
    book_root = C.add_empty('book_root', tuple(book_loc), book_R.to_euler())

    def page_pt(side, x_signed, y, z_extra=0.0):
        ang = 0.255 * (-side)
        R = Matrix.Rotation(ang, 3, 'Y')
        return book_M @ (R @ Vector((x_signed, y, z_extra)))

    def page_curl(x_signed):
        t = abs(x_signed) / HW
        return 0.060 * math.sin(math.pi * t) + 0.014 * t

    C.make_slab('book_cover_slab', 1.00, 0.72, 0.066, 0.085, m_berry_d, m_berry,
                loc=(0.0, 0.0, -0.048), parent=book_root, bevel=0.026, bevel_segs=3, n=7)
    # gold rivets on cover corners
    for k, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        p = book_M @ Vector((sx * 0.462, sy * 0.318, -0.018))
        C.ellipsoid('book_rivet_%d' % k, tuple(p), (0.030, 0.030, 0.024), m_honey, segs=16, rings=8)
    for side, tag in ((-1, 'L'), (1, 'R')):
        nt_, nv = 14, 7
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
        C.mesh_obj('book_page_' + tag, verts, faces, m_page, smooth=True, solidify=0.034, subsurf=1)

    def ink_line(tag, side, x0, x1, y, rad=0.0092, mat=None, extra_z=0.0, wamp=0.006):
        n = 12
        pts = []
        for i in range(n + 1):
            u = i / n
            x = x0 + (x1 - x0) * u
            yy = y + wamp * math.sin(u * 9.0 + y * 40.0) + 0.004 * mnoise.noise(Vector((u * 3.1, y * 12.0, 0.7)))
            pts.append(tuple(page_pt(side, x, yy, page_curl(x) + 0.032 + extra_z)))
        return C.curve_obj(tag, pts, rad, mat or m_book_ink, resolution=2)

    for i, (y, xa, xb) in enumerate(((0.180, -0.105, -0.360), (0.115, -0.085, -0.350), (0.050, -0.105, -0.330), (-0.015, -0.090, -0.300))):
        ink_line('book_line_L%d' % i, -1, xa, xb, y, rad=0.0090)
    for i, (y, xa, xb) in enumerate(((0.185, 0.085, 0.350), (0.120, 0.070, 0.300), (0.055, 0.085, 0.330))):
        ink_line('book_line_R%d' % i, 1, xa, xb, y, rad=0.0090)

    def page_dot(tag, side, x, y, r=0.020, mat=None, extra=0.0):
        p = page_pt(side, x, y, page_curl(x) + 0.044 + extra)
        C.ellipsoid(tag, tuple(p), (r, r * 0.55, r), mat or m_doodle, rot=(0.0, 0.0, 0.3), segs=14, rings=8)

    def star_doodle(tag, side, cx, cy, r, rad=0.0115, mat=None, extra=0.0):
        for j, (ax, ay) in enumerate(((1.0, 0.0), (0.0, 1.0))):
            pts = []
            for i in range(7):
                t = -1.0 + 2.0 * i / 6.0
                x = cx + ax * r * t
                yy = cy + ay * r * t
                pts.append(tuple(page_pt(side, x, yy, page_curl(x) + 0.044 + extra)))
            C.curve_obj(tag + '_%d' % j, pts, rad, mat or m_doodle, resolution=2)

    # left page: little moon + star doodle, right page: constellation map
    star_doodle('book_star_moon', -1, -0.205, -0.145, 0.060, rad=0.0115)
    for k, (dx, dy) in enumerate(((-0.29, -0.10), (-0.13, -0.06), (-0.115, -0.215))):
        page_dot('book_dot_L%d' % k, -1, dx, dy, r=0.017)
    cons = [(0.105, -0.155), (0.180, -0.095), (0.265, -0.135), (0.330, -0.065), (0.385, -0.140)]
    star_doodle('book_star_R0', 1, 0.180, -0.095, 0.040, rad=0.0105)
    for k in (0, 2, 3, 4):
        page_dot('book_dot_R%d' % k, 1, cons[k][0], cons[k][1], r=0.017)
    for k in range(len(cons) - 1):
        a = cons[k]
        b = cons[k + 1]
        pts = []
        for i in range(9):
            t = i / 8.0
            x = a[0] + (b[0] - a[0]) * t
            yy = a[1] + (b[1] - a[1]) * t + 0.004 * math.sin(t * 8.0 + k)
            pts.append(tuple(page_pt(1, x, yy, page_curl(x) + 0.041)))
        C.curve_obj('book_cons_%d' % k, pts, 0.0078, m_doodle, resolution=2)

    # bookmark ribbon
    bm0 = book_M @ Vector((0.018, -0.292, -0.004))
    bm_pts = [tuple(bm0), tuple(bm0 + Vector((0.010, -0.012, -0.075))), tuple(bm0 + Vector((0.042, -0.036, -0.155))), tuple(bm0 + Vector((0.026, -0.030, -0.230)))]
    C.ribbon('book_mark', bm_pts, [0.074, 0.080, 0.074, 0.048], m_honey, side_hint=(0.0, -1.0, 0.0))

    # wings hugging the book (moss arms + feather mitts)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        paw = page_pt(sgn, sgn * 0.425, -0.195, 0.062) + Vector((-sgn * 0.010, -0.040, 0.0))
        C.ellipsoid('owl_mitt_' + tag, tuple(paw), (0.160, 0.142, 0.150), m_moss, rot=(0.12, 0.0, sgn * 0.22),
                    wobble=0.05, seed=40.0 + sgn, subsurf=1, segs=28, rings=16)
        for k, dx in enumerate((-0.058, 0.045)):
            q0 = paw + Vector((dx, -0.138, 0.042))
            q1 = q0 + Vector((dx * 0.20, -0.006, -0.060))
            C.curve_obj('owl_toe_line_%s_%d' % (tag, k), C.catmull_rom([tuple(q0), tuple((q0 + q1) * 0.5 + Vector((sgn * 0.006, -0.012, 0.0))), tuple(q1)], 4), 0.0100, m_moss_d, resolution=1)
        # feather tip highlights on the mitt
        C.ellipsoid('owl_mitt_tip_' + tag, tuple(paw + Vector((sgn * 0.060, -0.095, -0.055))), (0.070, 0.050, 0.060), m_moss_l,
                    rot=(0.2, 0.0, sgn * 0.3), wobble=0.07, seed=41.0 + sgn, segs=20, rings=12)
        sh = Vector((sgn * 0.60, -0.06, 1.26))
        el = Vector((sgn * 0.90, -0.46, 1.08))
        wr = paw + Vector((sgn * 0.075, 0.125, 0.080))
        C.tube('owl_wing_' + tag, [tuple(sh), tuple((sh + el) * 0.5 + Vector((sgn * 0.09, -0.02, 0.02))), tuple(el), tuple(wr)],
               [0.260, 0.245, 0.205, 0.165, 0.120], m_moss, segs=22, steps=6, wobble=0.03, rng=rng, subsurf=1)
        # shoulder pad
        C.ellipsoid('owl_wingpad_' + tag, (sgn * 0.66, 0.04, 1.26), (0.27, 0.40, 0.46), m_moss, rot=(0.05, sgn * 0.26, 0.0),
                    wobble=0.045, seed=42.0 + sgn, subsurf=1, segs=34, rings=20)
        # feather strokes on shoulder pad
        for k, (fx, fz) in enumerate(((0.60, 1.18), (0.72, 1.06), (0.62, 0.94))):
            C.ellipsoid('owl_wing_spot_%s_%d' % (tag, k), (sgn * (fx + 0.10), -0.30, fz), (0.050, 0.030, 0.080), m_moss_l,
                        rot=(0.0, sgn * 0.35, sgn * 0.25), wobble=0.08, seed=50 + k, segs=18, rings=10)

    # feet gripping the branch
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('owl_foot_' + tag, (sgn * 0.40, -0.60, 0.47), (0.165, 0.19, 0.095), m_honey_d, rot=(0.10, 0.0, sgn * 0.15), wobble=0.05, seed=45.0 + sgn, segs=24, rings=14)
        for k, dx in enumerate((-0.085, 0.0, 0.085)):
            C.ellipsoid('owl_toe_%s_%d' % (tag, k), (sgn * 0.40 + dx, -0.73, 0.425), (0.050, 0.085, 0.048), m_honey, rot=(0.15, 0.0, 0.0), wobble=0.06, seed=46.0 + k, segs=18, rings=10)

    # ---------------- bow tie at the neck ----------------------------------
    C.ellipsoid('bow_knot', (0.0, -0.695, 1.395), (0.078, 0.068, 0.086), m_berry_d, wobble=0.05, seed=47.0, segs=24, rings=14)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('bow_wing_' + tag, (sgn * 0.185, -0.672, 1.390), (0.175, 0.075, 0.120), m_berry, rot=(0.0, sgn * 0.16, sgn * 0.20),
                    wobble=0.06, seed=48.0 + sgn, subsurf=1, segs=28, rings=16)
        C.ellipsoid('bow_fold_' + tag, (sgn * 0.150, -0.735, 1.392), (0.050, 0.020, 0.030), m_berry_d, rot=(0.0, 0.0, sgn * 0.3), segs=16, rings=8)
    C.ellipsoid('bow_pin', (0.0, -0.760, 1.398), (0.034, 0.022, 0.034), m_honey_l, segs=16, rings=10)

    # ---------------- little chick 小雏鸟 on right shoulder --------------
    CX, CY, CZ = 0.845, -0.345, 1.705
    C.ellipsoid('chick_body', (CX, CY, CZ), (0.228, 0.205, 0.240), m_chick, wobble=0.04, seed=60.0, subsurf=1, segs=36, rings=22)
    C.ellipsoid('chick_belly', (CX - 0.010, CY - 0.118, CZ - 0.025), (0.155, 0.110, 0.170), m_chick_belly, wobble=0.04, seed=60.5, subsurf=1, segs=30, rings=18)
    # tiny wings
    C.ellipsoid('chick_wing_L', (CX - 0.205, CY - 0.040, CZ + 0.000), (0.058, 0.088, 0.105), m_chick_wing, rot=(0.10, -0.35, 0.15), wobble=0.06, seed=61.0, segs=22, rings=12)
    C.ellipsoid('chick_wing_R', (CX + 0.200, CY - 0.030, CZ + 0.005), (0.055, 0.085, 0.100), m_chick_wing, rot=(0.10, 0.35, -0.15), wobble=0.06, seed=61.5, segs=22, rings=12)
    # head
    CH = Vector((CX - 0.015, CY - 0.030, 1.895))
    C.ellipsoid('chick_head', tuple(CH), (0.182, 0.165, 0.172), m_chick, wobble=0.04, seed=62.0, subsurf=1, segs=36, rings=22)
    # tuft
    C.ellipsoid('chick_tuft_a', (CH.x - 0.022, CH.y + 0.005, CH.z + 0.175), (0.026, 0.032, 0.062), m_chick_wing, rot=(0.0, -0.28, 0.0), wobble=0.08, seed=62.5, segs=18, rings=10)
    C.ellipsoid('chick_tuft_b', (CH.x + 0.022, CH.y + 0.010, CH.z + 0.168), (0.023, 0.028, 0.052), m_chick_wing, rot=(0.0, 0.34, 0.0), wobble=0.08, seed=62.8, segs=18, rings=10)
    # eyes
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex = CH.x + sgn * 0.070
        ez = CH.z + 0.025
        ey = CH.y - 0.150
        C.ellipsoid('chick_eye_' + tag, (ex, ey, ez), (0.031, 0.023, 0.037), eye_m, segs=24, rings=14)
        C.ellipsoid('chick_glint_' + tag, (ex - 0.010, ey - 0.022, ez + 0.012), (0.012, 0.007, 0.014), glint_hi, segs=14, rings=8)
        # cheek
        n = Vector((sgn * 0.48, -0.86, -0.12)).normalized()
        C.ellipsoid('chick_blush_' + tag, (CH.x + sgn * 0.112 + n.x * 0.018, CH.y - 0.105 + n.y * 0.020, CH.z - 0.032 + n.z * 0.01),
                    (0.046, 0.018, 0.030), m_blush, quat=n.to_track_quat('Y', 'Z'), wobble=0.06, seed=63.0 + sgn, segs=18, rings=10)
    # beak
    C.ellipsoid('chick_beak', (CH.x, CH.y - 0.172, CH.z - 0.035), (0.045, 0.052, 0.040), m_chick_beak, rot=(0.15, 0.0, 0.0), wobble=0.05, seed=64.0, segs=22, rings=12)
    C.ellipsoid('chick_beak_tip', (CH.x, CH.y - 0.194, CH.z - 0.062), (0.026, 0.030, 0.026), m_beak_d, segs=18, rings=10)
    # feet on shoulder
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('chick_foot_' + tag, (CX - 0.02 + sgn * 0.075, CY - 0.115, CZ - 0.225), (0.046, 0.070, 0.036), m_chick_beak, rot=(0.15, 0.0, 0.0), wobble=0.06, seed=65.0 + sgn, segs=18, rings=10)

    # ---------------- mushrooms, flowers, grass on the base --------------
    C.make_mushroom('owl_big', (-1.16, -0.30, 0.335), 0.365, 0.255, mm_mush, rng,
                    tilt=(0.04, 0.10, 0.0), n_spots=8, cap_tilt=(-0.05, 0.08), spot_size=(0.125, 0.20))
    C.make_mushroom('owl_small', (1.15, -0.26, 0.350), 0.255, 0.168, mm_mush, rng,
                    tilt=(-0.05, -0.13, 0.0), n_spots=6, cap_tilt=(0.05, -0.08), spot_size=(0.17, 0.25))
    for i, (fx, fy, fz, fh, fs) in enumerate(((-0.70, -0.64, 0.215, 0.250, 0.74), (0.62, -0.62, 0.215, 0.270, 0.80), (1.20, -0.52, 0.265, 0.215, 0.62), (-1.34, -0.50, 0.300, 0.200, 0.58))):
        C.make_flower('owl_%d' % i, (fx, fy, fz), fh, fs, mm_flower, rng, petals=5)
    grass_cluster(rng, 'L', (-1.42, -0.32, 0.37), 5, 0.25, 0.11, [m_leaf, m_leaf_l, m_grass])
    grass_cluster(rng, 'R', (1.38, -0.25, 0.38), 5, 0.26, 0.10, [m_leaf, m_leaf_d, m_grass])
    grass_cluster(rng, 'F', (0.95, -0.50, 0.285), 3, 0.20, 0.09, [m_leaf_l, m_grass])
    grass_cluster(rng, 'FL', (-0.98, -0.50, 0.29), 3, 0.19, 0.08, [m_leaf, m_grass])

    # ---------------- accents ---------------------------------------------
    if night:
        em_moon = C.emission_mat('owl_moon_m', PAL_NIGHT['moon'], 2.0)
        em_star = C.emission_mat('owl_star_m', PAL_NIGHT['star'], 3.0)
        em_star2 = C.emission_mat('owl_star2_m', '#FFF3D0', 3.8)
        em_ff = C.emission_mat('owl_firefly_m', PAL_NIGHT['firefly'], 4.2)
        C.make_crescent('owl_moon', (-1.16, -0.42, 2.48), 0.205, em_moon, spin=0.45, thickness=0.05, r_ratio=0.87, d_ratio=0.42)
        star4('owl_star_a', (1.08, -0.45, 2.56), 0.080, em_star2)
        star4('owl_star_b', (1.36, -0.45, 2.27), 0.048, em_star)
        star4('owl_star_c', (-1.42, -0.45, 2.17), 0.050, em_star)
        star4('owl_star_d', (1.36, -0.48, 1.86), 0.038, em_star)
        for i, (x, y, z, r) in enumerate(((0.98, -0.50, 2.35, 0.030), (-1.02, -0.50, 2.34, 0.028), (-1.38, -0.62, 1.16, 0.040),
                                         (1.38, -0.62, 1.07, 0.042), (1.24, -0.72, 0.92, 0.034), (-0.98, -0.80, 0.88, 0.032),
                                         (1.27, -0.52, 2.56, 0.026), (-0.64, -0.66, 0.60, 0.026))):
            C.make_firefly('ff_%d' % i, (x, y, z), r, em_ff)
    else:
        C.make_butterfly('owl_bf1', (0.88, -0.44, 2.47), 0.64, mm_bfly, rng, rot_z=0.28)
        C.make_butterfly('owl_bf2', (-1.30, -0.44, 2.38), 0.68, mm_bfly2, rng, rot_z=-0.30)


# ---------------------------------------------------------------------------
#  Render / orchestration
# ---------------------------------------------------------------------------
def build_scene(fr, res, samples, res_y=None):
    C.purge_scene()
    C.configure_render(res, samples, threads=THREADS) if False else C.configure_render(res, samples)
    sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.resolution_x = res
    sc.render.resolution_y = res_y or res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    C.apply_camera(fr)
    build_owl(fr)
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
    fr = default_fr_c()
    W, H = 256, 224
    for it in range(4):
        build_scene(fr, W, 10, H)
        p = os.path.join(WORK, '_frame_owl.png')
        render_to(p, W, H, 10)
        bb = C.measure_bbox(p, 0.03)
        if bb is None:
            raise RuntimeError('framing render empty')
        x0, y0, x1, y1 = bb
        print('FRAMING it=%d bbox=(%d,%d)-(%d,%d)' % (it, x0, y0, x1, y1), flush=True)
        fr = C.refine_framing(fr, bb, W, H, SPAN_C)
    build_scene(fr, W, 10, H)
    p = os.path.join(WORK, '_frame_owl.png')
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
    key = 'char_owl_%s' % tm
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
    key = 'avatar_owl'
    fr = avatar_fr()
    C.NIGHT = False
    C.TIME = 'day'
    build_scene(fr, res, samples, res)
    if mode == 'preview':
        raw = os.path.join(PREVIEW_DIR, '_raw_%s%s.png' % (key, tag))
        post = os.path.join(PREVIEW_DIR, '_post_%s%s.png' % (key, tag))
        out = os.path.join(PREVIEW_DIR, '%s%s.png' % (key, tag))
        blend = None
    else:
        raw = os.path.join(WORK, 'raw_avatar.png')
        post = os.path.join(WORK, 'avatar_post.png')
        out = os.path.join(FINAL_DIR, 'avatar_owl.png')
        blend = os.path.join(WORK, 'avatar_owl.blend')
        os.makedirs(FINAL_DIR, exist_ok=True)
    if blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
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
    H, W = arr.shape[:2]
    assert H == W
    rng = np.random.default_rng(SEED + 901)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    R = W * 0.432
    dx = xx - cx
    dy = yy - cy
    r = np.sqrt(dx * dx + dy * dy)
    big = C._noise_field(46.0, rng, H, W)
    med = C._noise_field(11.0, rng, H, W)
    fine = C._noise_field(0.75, rng, H, W)
    # slightly wobbly painted disc edge
    r_eff = R + 1.5 * big
    disc = np.clip((r_eff - r) / 1.6 + 0.5, 0.0, 1.0)
    disc = disc * disc * (3.0 - 2.0 * disc)
    # cream paper base with wash, warm centre glow and honey rim pooling
    cream = np.array([0.988, 0.953, 0.878], dtype=np.float32)
    wash = 1.0 + 0.042 * big + 0.020 * med + 0.012 * fine
    bg = cream[None, None, :] * wash[..., None]
    glow = np.clip(1.0 - (r / R) ** 2, 0.0, 1.0)
    bg = bg + np.array([0.020, 0.014, 0.002], dtype=np.float32) * glow[..., None]
    # outer pooled rim: warm honey-terracotta tide mark
    rim = np.exp(-((r - (R - 5.0)) / 3.6) ** 2)
    rim_tint = np.array([0.91, 0.70, 0.44], dtype=np.float32)
    bg = bg * (1.0 - 0.34 * rim[..., None] * (1.0 - rim_tint))
    # inner thin hand-drawn ring
    ring = np.exp(-((r - (R - 15.0)) / 1.45) ** 2)
    ring_mod = 0.45 + 0.30 * np.clip(0.5 + 0.5 * med, 0.0, 1.0)
    ring_tint = np.array([0.88, 0.66, 0.36], dtype=np.float32)
    bg = bg * (1.0 - (0.72 * ring * ring_mod)[..., None] * (1.0 - ring_tint))
    # little painted sparkles in the cream field (upper-left / upper-right)
    for (sx, sy, sr, st) in ((-0.61, -0.56, 7.0, 0.55), (0.66, -0.52, 5.2, 0.48), (-0.72, 0.10, 4.2, 0.40), (0.72, 0.24, 4.6, 0.42)):
        px = cx + sx * R
        py = cy + sy * R
        gx = np.exp(-((xx - px) / (sr * 2.2)) ** 2) * np.exp(-((yy - py) / (sr * 0.62)) ** 2)
        gy = np.exp(-((xx - px) / (sr * 0.62)) ** 2) * np.exp(-((yy - py) / (sr * 2.2)) ** 2)
        sp = np.clip(gx + gy, 0.0, 1.0) * st
        c = np.array([0.93, 0.74, 0.40], dtype=np.float32)
        bg = bg * (1.0 - sp[..., None]) + c[None, None, :] * sp[..., None]
    bg = np.clip(bg, 0.0, 1.0)
    a = arr[..., 3][..., None]
    fg = arr[..., :3]
    comp = fg * a + bg * (1.0 - a)
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[..., :3] = comp
    out[..., 3] = disc
    out[out[..., 3] <= 0.0] = 0.0
    C._save_rgba(out, out_path)
    ys, xs = np.where(disc > 0.02)
    print('AVATAR_COMPOSED %s circle_r=%.1f bbox=%d,%d-%d,%d margin=%.3f' % (
        out_path, R, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, xs.min() / float(W)))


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
        'char_owl_day': os.path.join(FINAL_DIR, 'char_owl_day.png'),
        'char_owl_night': os.path.join(FINAL_DIR, 'char_owl_night.png'),
        'avatar_owl': os.path.join(FINAL_DIR, 'avatar_owl.png'),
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
            'transparent_frac': round(float((a < 0.02).mean()), 4),
            'opaque_frac': round(float((a > 0.98).mean()), 4),
        }
        inside = a > 0.5
        rgb = arr[..., :3]
        lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        st['mean_lum_inside'] = round(float(lum[inside].mean()), 3)
        st['p05_lum_inside'] = round(float(np.percentile(lum[inside], 5)), 3)
        st['p95_lum_inside'] = round(float(np.percentile(lum[inside], 95)), 3)
        st['mean_rgb_inside'] = [round(float(v), 3) for v in rgb[inside].mean(axis=0)]
        out[key] = st
        imgs[key] = (rgb, a, W, H)

    # composites on cream / navy
    CREAM = (253, 246, 228)
    NAVY = (27, 23, 54)
    for key, (rgb, a, W, H) in imgs.items():
        for nm, bgc in (('cream', CREAM), ('navy', NAVY)):
            compose_on(rgb, a, bgc).save(os.path.join(CHECK_DIR, '%s_on_%s.png' % (key, nm)), optimize=True)
    # readability thumbs 256 / 92 wide on cream & navy
    for key, (rgb, a, W, H) in imgs.items():
        for tw in (256, 92):
            th = int(round(tw * H / float(W)))
            comp = compose_on(rgb, a, CREAM).resize((tw, th), Image.LANCZOS)
            comp.save(os.path.join(CHECK_DIR, '%s_%d_on_cream.png' % (key, tw)), optimize=True)
            comp2 = compose_on(rgb, a, NAVY).resize((tw, th), Image.LANCZOS)
            comp2.save(os.path.join(CHECK_DIR, '%s_%d_on_navy.png' % (key, tw)), optimize=True)
    # contact sheets: 3 assets at 256 wide on cream / navy
    for nm, bgc in (('cream', CREAM), ('navy', NAVY)):
        tiles = []
        for key in ('char_owl_day', 'char_owl_night', 'avatar_owl'):
            rgb, a, W, H = imgs[key]
            tiles.append(compose_on(rgb, a, bgc).resize((256, int(round(256 * H / float(W)))), Image.LANCZOS))
        gap = 16
        wsum = sum(t.width for t in tiles) + gap * (len(tiles) + 1)
        hmax = max(t.height for t in tiles) + gap * 2
        sheet = Image.new('RGB', (wsum, hmax), bgc)
        x = gap
        for t in tiles:
            sheet.paste(t, (x, gap + (hmax - 2 * gap - t.height) // 2))
            x += t.width + gap
        sheet.save(os.path.join(CHECK_DIR, 'contact_256_on_%s.png' % nm), optimize=True)
    # 92px strip on cream
    strip_tiles = []
    for key in ('char_owl_day', 'char_owl_night', 'avatar_owl'):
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
    json.dump(out, open(os.path.join(WORK, 'verify.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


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
    print('G2_OWL_START mode=%s which=%s res=%s samples=%d seed=%d' % (args.mode, which, args.res, args.samples, SEED), flush=True)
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
    print('G2_OWL_ALL_DONE', flush=True)


if __name__ == '__main__':
    main()
