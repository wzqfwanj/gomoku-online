#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_g2_bunny.py -- G2 Batch1 Style C (watercolor storybook 3D):
小兔绵绵 char_bunny (1024x896 RGBA transparent, day + night, same camera/pose)
+ avatar_bunny (512x512 round cream badge, shared, warm neutral day light).

Reuses /root/game-art/blender/style_c_watercolor.py (C.wc_mat / geometry helpers /
C.configure_render / lights / C.postprocess) so paper tooth, wash mottling and
edge pigment pooling stay identical to the G0 C samples.

Run:
  BL=/opt/blender-4.5.17/blender
  # 1) auto-fit camera to subject (fast 384x336 raw, writes work/g2_bunny/framing.json)
  $BL -b --factory-startup --python style_c_g2_bunny.py -- --mode fit
  # 2) fast preview (448x392, 24 spp, raw + post) -> work/g2_bunny/preview/
  $BL -b --factory-startup --python style_c_g2_bunny.py -- --mode preview
  # 3) final deliverables (day, night, avatar) -> out/final + out/blend + timings.json
  $BL -b --factory-startup --python style_c_g2_bunny.py -- --mode final
  # single targets: --mode day | night | avatar ; --samples 72

Fixed seed 20261218. Cycles CPU, threads=8, OIDN denoise, Standard view transform,
film_transparent, orthographic camera. Writes only under /root/game-art/:
  blender/style_c_g2_bunny.py (this file), out/final/c_watercolor/characters/*,
  out/blend/g2_char_bunny_{day,night}.blend, work/g2_bunny/* (raw, preview, check,
  framing.json, timings.json, timings_detail.json, avatar work).
"""
import sys
import os
import json
import math
import time
import random
import subprocess

sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C
import bpy
from mathutils import Vector, Quaternion, Euler

ROOT = '/root/game-art'
WORK = ROOT + '/work/g2_bunny'
PREVIEW = WORK + '/preview'
CHECK = WORK + '/check'
RAW_DIR = WORK + '/raw'
OUT_FINAL = ROOT + '/out/final/c_watercolor/characters'
OUT_BLEND = ROOT + '/out/blend'
VENV_PY = '/home/ai_infra/venv/bin/python'
SEED = 20261218
THREADS = 8
FRAMING_JSON = WORK + '/framing.json'
BADGE_PY = WORK + '/avatar_badge.py'

_M = {}


# ============================================================================
#  Camera frames
# ============================================================================
def make_frame(target, offset, dist, ortho):
    off = Vector(offset).normalized()
    loc = Vector(target) + off * dist
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=[loc.x, loc.y, loc.z], quat=[q.w, q.x, q.y, q.z], ortho=float(ortho),
                dist=float(dist), target=list(target), offset=list(offset))


def base_frame():
    return make_frame((0.0, 0.0, 1.42), (0.16, -1.0, 0.27), 13.0, 5.85)


def avatar_frame():
    return make_frame((0.0, -0.06, 2.46), (0.15, -1.0, 0.22), 11.0, 3.52)


def refit(fr, bbox, W, H, target_h=0.828, target_cx=0.5, target_cy=0.5):
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    wpp = fr['ortho'] / float(W)
    q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0))
    up = q @ Vector((0, 1, 0))
    loc = Vector(fr['loc'])
    loc += right * ((cx - target_cx * W) * wpp) + up * ((cy - target_cy * H) * wpp)
    span_h = (y1 - y0) / float(H)
    out = dict(fr)
    out['loc'] = list(loc)
    out['ortho'] = float(fr['ortho'] * span_h / target_h)
    return out


# ============================================================================
#  Palette (day / night; night only lights, palette and night accents differ)
# ============================================================================
DAY = {
    'fur': ('#F5D9AD', '#DFB987', '#FFF1D6', '#BB8C5E'),
    'fur_l': ('#FFF1D8', '#E8CFA9', '#FFFAF0', '#CFAF86'),
    'fur_d': ('#E9C594', '#CBA06C', '#FBDFB8', '#A7784A'),
    'ear_in': ('#F4B3B0', '#DD8D92', '#FFD8D0', '#BC7079'),
    'blush': ('#F29AA2', '#E27B89', '#FFC7C5', '#C96A7A'),
    'nose': ('#DA7F88', '#B85C6A', '#F8B5B3', '#8E4554'),
    'ink': ('#3A2A20', '#2A1D16', '#5A4434', '#1C130E'),
    'eye': ('#2B1B16', '#20130F', '#6A5148', '#120C0E'),
    'scarf': ('#D5606C', '#B23E52', '#F38F93', '#8E2B42'),
    'scarf_lt': ('#FFF2DA', '#F1D5AF', '#FFFAF0', '#D6B48C'),
    'honey': ('#E8A44A', '#C67F2E', '#F9CA80', '#A26225'),
    'honey_d': ('#C98C3E', '#A56A26', '#E4B065', '#85501C'),
    'basket': ('#CC8D56', '#A16536', '#EAB680', '#7C4A26'),
    'basket_lt': ('#E9B97E', '#C48F56', '#FAD8A8', '#9A6A3A'),
    'straw': ('#F0C88A', '#D7A768', '#FFE1B8', '#B5864C'),
    'berry': ('#D94854', '#B32F42', '#F5827E', '#8A2132'),
    'seed': ('#FFE9B0', '#F0CA84', '#FFF8DC', '#D6AA62'),
    'stone': ('#D8C9B2', '#B8A68C', '#F0E5D0', '#97866E'),
    'leaf': ('#72AA70', '#4E8658', '#9ECC8C', '#3A6646'),
    'leaf_l': ('#94C282', '#6FA46E', '#BCD99F', '#568258'),
    'leaf_d': ('#4F8A62', '#35694C', '#7FB280', '#2A5038'),
    'grass_b': ('#7DB27B', '#5C9266', '#A7CE96', '#487854'),
    'grass_m': ('#8DBE84', '#699F6F', '#B6D79E', '#54845A'),
    'grass_f': ('#9BC98A', '#76AA77', '#C2DFA8', '#5C8E60'),
    'grass_t': ('#AACD92', '#86B47E', '#CCE5B4', '#6A9A63'),
    'mush_red': ('#D15A4D', '#AF3B39', '#EF8C77', '#8A2A2C'),
    'mush_cream': ('#FFF1D8', '#E8D0AA', '#FFFAF0', '#CDB287'),
    'mush_spot': ('#FFF9EA', '#F2DFC2', '#FFFFFF', '#DDC29E'),
    'petal': ('#FFF8EA', '#F0DDBE', '#FFFFFF', '#DBC29E'),
    'petal2': ('#FBE1D2', '#EBC0AC', '#FFF4EA', '#D49F89'),
    'petal_center': ('#F3C56B', '#DCA546', '#FFE29A', '#C18A33'),
    'bfly_a': ('#F3C56B', '#DDA347', '#FFE49C', '#C1872F'),
    'bfly_b': ('#EFA5AC', '#D67E8E', '#FFD2CE', '#B86476'),
    'bfly_dot': ('#FFF6E0', '#F0D9B5', '#FFFFFF', '#DDBA8C'),
    'bfly_body': ('#5A4030', '#3D2A20', '#8A6A50', '#2A1C16'),
}

NIGHT_OVR = {
    'fur': ('#F3D5AE', '#D5AC86', '#FFEACB', '#AA825E'),
    'fur_l': ('#FAE8CF', '#E2C4A1', '#FFF5E4', '#C7A584'),
    'fur_d': ('#E8C596', '#C79C6D', '#FBDDB7', '#9D7349'),
    'ear_in': ('#E9A9AD', '#CC8A94', '#F9CECB', '#A76C79'),
    'blush': ('#E99AA5', '#D17D8D', '#F9BFC3', '#B16577'),
    'nose': ('#D88893', '#B36775', '#F3B6B6', '#8B4E5F'),
    'ink': ('#241C28', '#18131C', '#3E3444', '#0F0B14'),
    'eye': ('#1E141B', '#140D13', '#5A4A58', '#0C080D'),
    'scarf': ('#CA586D', '#9F3D56', '#E78B98', '#7B2B45'),
    'scarf_lt': ('#F7E9D3', '#E1C8AB', '#FFF7E9', '#C3A989'),
    'honey': ('#E9B566', '#C18B46', '#FAD38E', '#956630'),
    'honey_d': ('#C99A58', '#A4793C', '#E6BC7A', '#825C2A'),
    'basket': ('#BA8B69', '#906349', '#DBB18C', '#6A4533'),
    'basket_lt': ('#D9AF86', '#B38B67', '#F1D1AD', '#876347'),
    'straw': ('#E3BE8C', '#CDA26F', '#FAD9AE', '#A88052'),
    'berry': ('#DA6270', '#AA445A', '#F18F94', '#7F2D47'),
    'seed': ('#FFEAB9', '#ECCC96', '#FFF8DC', '#CEAA71'),
    'stone': ('#9B95B2', '#7B7696', '#BDB8D2', '#615D7C'),
    'leaf': ('#5F9F87', '#407B6C', '#8CC6A5', '#2F5D57'),
    'leaf_l': ('#7FB99C', '#5A9A84', '#A8D6B8', '#457468'),
    'leaf_d': ('#447D77', '#2E5B61', '#6FAF9D', '#23484F'),
    'grass_b': ('#5C968C', '#3F726F', '#87BAA5', '#305A5D'),
    'grass_m': ('#6CA38D', '#4D8478', '#9BC6AD', '#3B6963'),
    'grass_f': ('#80B298', '#5B9484', '#A9D3B7', '#45766D'),
    'grass_t': ('#86B89D', '#639B88', '#B0D9BD', '#4C7E71'),
    'mush_red': ('#DA6270', '#B34155', '#F38E97', '#873046'),
    'mush_cream': ('#F1E0CD', '#D5BBA1', '#FFF4E1', '#B89C83'),
    'mush_spot': ('#FFEAB9', '#ECCC96', '#FFF9E4', '#CEAA71'),
    'petal': ('#F7E9D1', '#E1C8A7', '#FFF8ED', '#C5A887'),
    'petal2': ('#F3D0C9', '#D7A8A7', '#FFEAE3', '#B38186'),
    'petal_center': ('#F6C77A', '#DAA353', '#FFE4A7', '#BA8339'),
    'bfly_a': ('#F6C77A', '#DAA353', '#FFE4A7', '#BA8339'),
    'bfly_b': ('#F194A6', '#D1738A', '#FFC7CD', '#A9556F'),
    'bfly_dot': ('#FFF6E0', '#E9D3B1', '#FFFFFF', '#D1B387'),
    'bfly_body': ('#3A2C3C', '#261C2A', '#6A5060', '#181220'),
}


def palette(night):
    p = dict(DAY)
    if night:
        p.update(NIGHT_OVR)
    return p


def mk(p, name, key=None, **kw):
    key = key or name
    cname = 'bn_' + name
    if cname in _M:
        return _M[cname]
    b, d, l, e = p[key]
    m = C.wc_mat(cname, b, d, l, e, **kw)
    _M[cname] = m
    return m


# ============================================================================
#  Ground, props, night accents
# ============================================================================
def mound_z(x, y):
    q = 1.0 - (x / 1.78) ** 2 - ((y - 0.10) / 1.20) ** 2
    return -0.36 + 0.60 * math.sqrt(q) if q > 0 else -0.9


def build_ground(rng, p, night):
    em = 0.17 if not night else 0.20
    gm_b = mk(p, 'grass_b', emission=0.14 if not night else 0.19, mottle_scale=1.5, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=30.0)
    gm_m = mk(p, 'grass_m', emission=0.16 if not night else 0.20, mottle_scale=1.6, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=30.0)
    gm_f = mk(p, 'grass_f', emission=0.17 if not night else 0.20, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.32, bump=0.10, bump_scale=30.0)
    gm_t = mk(p, 'grass_t', emission=0.18 if not night else 0.20, mottle_scale=1.6, mottle_detail=3.5, edge_fac=0.40, edge_blend=0.34, bump=0.10, bump_scale=28.0)

    # layered mossy mound
    C.ellipsoid('hill_back_l', (-1.16, 0.56, -0.22), (0.86, 0.64, 0.44), gm_b, wobble=0.075, seed=1.2, subsurf=1, segs=36, rings=20)
    C.ellipsoid('hill_back_r', (1.18, 0.60, -0.24), (0.90, 0.64, 0.42), gm_b, wobble=0.075, seed=1.9, subsurf=1, segs=36, rings=20)
    C.ellipsoid('hill_main', (0.0, 0.10, -0.36), (1.78, 1.20, 0.60), gm_m, wobble=0.07, seed=2.4, subsurf=1, segs=44, rings=24)
    C.ellipsoid('hill_front', (0.02, -0.36, -0.22), (1.58, 0.90, 0.38), gm_f, wobble=0.065, seed=3.6, subsurf=1, segs=40, rings=22)
    C.ellipsoid('moss_pad_l', (-1.28, -0.26, 0.015), (0.56, 0.44, 0.15), gm_t, wobble=0.10, seed=4.4, segs=28, rings=14)
    C.ellipsoid('moss_pad_r', (1.04, -0.32, 0.12), (0.62, 0.48, 0.16), gm_t, wobble=0.10, seed=5.1, segs=30, rings=14)
    C.ellipsoid('moss_pad_c', (0.22, -0.78, 0.02), (0.62, 0.33, 0.085), gm_t, wobble=0.10, seed=5.8, segs=28, rings=12)

    # ---------------- mushrooms -------------------------------------------------
    mm_mush = dict(
        stem=mk(p, 'mush_cream', emission=0.22 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.12),
        cap=mk(p, 'mush_red', emission=0.17 if not night else 0.19, mottle_scale=2.0, edge_fac=0.60, point_fac=0.32, bump=0.14),
        spot=mk(p, 'mush_spot', emission=0.26 if not night else 0.86, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.12),
    )
    C.make_mushroom('left', (-1.24, 0.06, 0.07), 0.42, 0.305, mm_mush, rng, tilt=(0.05, -0.10), n_spots=7, stem_ratio=0.34, cap_tilt=(0.08, -0.10), stem_lean=0.14)
    C.make_mushroom('right', (1.58, 0.16, -0.085), 0.28, 0.205, mm_mush, rng, tilt=(-0.06, 0.14), n_spots=5, stem_ratio=0.34, cap_tilt=(0.05, 0.12), stem_lean=-0.10)
    C.make_mushroom('tiny', (-1.64, -0.24, -0.185), 0.23, 0.17, mm_mush, rng, tilt=(0.10, -0.12), n_spots=4, stem_ratio=0.36, cap_tilt=(0.08, -0.12), stem_lean=0.10)

    # ---------------- flowers ---------------------------------------------------
    mm_f1 = dict(
        petal=mk(p, 'petal', emission=0.25 if not night else 0.18, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9),
        center=mk(p, 'petal_center', emission=0.34 if not night else 0.30, mottle_scale=5.0, bump=0.05),
        stem=mk(p, 'leaf_d', emission=0.13 if not night else 0.12, mottle_scale=3.4, bump=0.05),
        leaf=mk(p, 'leaf', emission=0.14 if not night else 0.12, mottle_scale=3.2, bump=0.05),
    )
    mm_f2 = dict(mm_f1)
    mm_f2['petal'] = mk(p, 'petal2', emission=0.25 if not night else 0.18, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9)
    C.make_flower('left_a', (-0.82, -0.46, 0.05), 0.42, 0.95, mm_f1, rng, tilt_x=0.05, tilt_y=-0.10, petals=5, head_dir=(0.16, -0.86, 0.48))
    C.make_flower('left_b', (-1.46, -0.18, -0.035), 0.32, 0.74, mm_f2, rng, tilt_x=-0.06, tilt_y=-0.12, petals=5, head_dir=(-0.08, -0.86, 0.50))
    C.make_flower('front_a', (0.50, -0.68, 0.025), 0.27, 0.62, mm_f2, rng, tilt_x=0.05, tilt_y=0.10, petals=5, head_dir=(0.05, -0.90, 0.42))
    C.make_flower('right_a', (-0.46, -0.70, 0.02), 0.24, 0.58, mm_f1, rng, tilt_x=-0.04, tilt_y=0.08, petals=5, head_dir=(-0.05, -0.90, 0.42))

    # ---------------- big soft leaves -----------------------------------------------
    def big_leaf(tag, base, tip, w, mat, lift=0.11):
        pts = C.leaf_pts(base, tip, lift=lift, curve=0.25, n=8)
        prof = [0.25, 0.55, 0.85, 1.0, 0.95, 0.78, 0.55, 0.32, 0.05]
        C.ribbon('leaf_' + tag, pts, [w * q for q in prof], mat, side_hint=(0.0, -1.0, 0.0))

    leaf_m = mk(p, 'leaf', emission=0.15 if not night else 0.13, mottle_scale=3.0, edge_fac=0.46, edge_blend=0.34, bump=0.05, grain=0.20)
    leaf_l = mk(p, 'leaf_l', emission=0.17 if not night else 0.13, mottle_scale=3.0, edge_fac=0.44, edge_blend=0.34, bump=0.05, grain=0.18)
    leaf_d = mk(p, 'leaf_d', emission=0.13 if not night else 0.12, mottle_scale=3.0, edge_fac=0.48, bump=0.05, grain=0.18)
    big_leaf('a', (-1.44, -0.34, 0.06), (-1.98, -0.36, 0.58), 0.24, leaf_m, lift=0.14)
    big_leaf('b', (-1.52, -0.18, 0.02), (-1.92, -0.10, 0.40), 0.19, leaf_l, lift=0.10)
    big_leaf('c', (1.58, -0.24, 0.01), (2.00, -0.26, 0.48), 0.22, leaf_l, lift=0.12)
    big_leaf('d', (1.46, 0.32, 0.08), (1.80, 0.36, 0.52), 0.22, leaf_m, lift=0.12)
    big_leaf('e', (-0.58, -0.62, 0.04), (-0.88, -0.76, 0.30), 0.16, leaf_d, lift=0.08)
    big_leaf('f', (0.34, -0.80, 0.02), (0.60, -0.88, 0.26), 0.15, leaf_l, lift=0.07)

    # ---------------- grass clusters -----------------------------------------------
    blade_mats = [
        mk(p, 'grass_b', emission=0.15 if not night else 0.15, mottle_scale=3.6, edge_fac=0.5, edge_blend=0.34, bump=0.05, grain=0.20),
        mk(p, 'grass_m', emission=0.16 if not night else 0.15, mottle_scale=3.6, edge_fac=0.5, edge_blend=0.34, bump=0.05, grain=0.20),
        mk(p, 'leaf_l', emission=0.17 if not night else 0.15, mottle_scale=3.6, edge_fac=0.48, edge_blend=0.34, bump=0.05, grain=0.18),
    ]

    def grass_cluster(tag, x, y, n, h, spread=0.12):
        z = mound_z(x, y) - 0.035
        for k in range(n):
            bx = x + rng.uniform(-spread, spread)
            by = y + rng.uniform(-spread * 0.7, spread * 0.7)
            H = h * rng.uniform(0.68, 1.22)
            lx = rng.uniform(-0.55, 0.55) * H
            ly = rng.uniform(-0.30, 0.35) * H
            sway = rng.uniform(-0.05, 0.05) * H
            pts = []
            for i in range(8):
                t = i / 7.0
                pts.append((bx + lx * t ** 1.75 + sway * math.sin(math.pi * t), by + ly * t ** 1.75, z + (H + 0.06) * (t - 0.06 * t * t)))
            prof = [0.58, 0.92, 1.0, 0.92, 0.75, 0.52, 0.28, 0.035]
            w0 = rng.uniform(0.058, 0.088)
            C.ribbon('grass_%s_%d' % (tag, k), pts, [w0 * q for q in prof], blade_mats[k % len(blade_mats)], side_hint=(0.0, -1.0, 0.0))

    gs = [(-1.56, -0.14, 5, 0.30), (-1.04, -0.56, 5, 0.25), (-0.58, -0.70, 5, 0.23), (0.20, -0.82, 4, 0.20),
          (0.68, -0.62, 4, 0.20), (1.54, -0.36, 5, 0.25), (1.52, 0.26, 5, 0.27), (-1.50, 0.30, 5, 0.26),
          (0.52, 0.34, 4, 0.24), (-0.36, 0.40, 4, 0.25), (1.22, -0.60, 3, 0.18), (-1.74, -0.02, 4, 0.24)]
    for i, (gx, gy, gn, gh) in enumerate(gs):
        grass_cluster('b_%d' % i, gx, gy, gn, gh)

    # ---------------- pebbles ------------------------------------------------------
    stone_m = mk(p, 'stone', emission=0.18 if not night else 0.22, mottle_scale=3.4, edge_fac=0.46, bump=0.08)
    for i, (sx, sy, ss) in enumerate(((-0.70, -0.70, 0.095), (0.12, -0.88, 0.075), (0.72, -0.76, 0.085), (1.46, -0.54, 0.075), (-0.34, -0.82, 0.06))):
        C.ellipsoid('pebble_%d' % i, (sx, sy, mound_z(sx, sy) + ss * 0.22), (ss * 1.32, ss, ss * 0.68), stone_m,
                    rot=(0.0, 0.0, rng.uniform(-0.5, 0.5)), wobble=0.14, seed=rng.uniform(0, 20), segs=20, rings=12)


def build_basket(rng, p, night):
    bm = mk(p, 'basket', emission=0.17 if not night else 0.20, mottle_scale=2.4, mottle_detail=4.0, edge_fac=0.56, edge_blend=0.38, point_fac=0.26, bump=0.10, bump_scale=38.0, grain=0.26)
    bm_l = mk(p, 'basket_lt', emission=0.19 if not night else 0.22, mottle_scale=2.8, edge_fac=0.46, edge_blend=0.34, point_fac=0.15, bump=0.08, bump_scale=38.0, grain=0.20)
    BX, BY, BZ = 1.04, -0.34, 0.17

    prof = [(0.0, 0.0), (0.205, 0.0), (0.228, 0.02), (0.268, 0.065), (0.305, 0.15), (0.330, 0.25), (0.338, 0.315),
            (0.314, 0.338), (0.286, 0.306), (0.256, 0.20), (0.232, 0.10), (0.0, 0.075)]
    C.lathe('basket_body', prof, bm, segs=36, loc=(BX, BY, BZ), wobble=0.042, seed=7.7, subsurf=1)

    # horizontal weave bands
    for k, (rr, zz) in enumerate(((0.248, 0.048), (0.302, 0.145), (0.334, 0.255), (0.326, 0.318))):
        pts = [(BX + rr * 1.0 * math.cos(2 * math.pi * i / 26), BY + rr * 1.0 * math.sin(2 * math.pi * i / 26), BZ + zz + 0.012 * math.cos(2 * math.pi * i / 26 + k)) for i in range(26)]
        C.tube('basket_band_%d' % k, pts, [0.020] * 26, bm_l, segs=10, steps=1, wobble=0.05, rng=rng)
    # vertical ribs (front half)
    for k in range(13):
        th = math.radians(198 + k * 12.0)
        rib = []
        for (rr, zz) in ((0.235, 0.012), (0.262, 0.05), (0.292, 0.115), (0.318, 0.20), (0.334, 0.275), (0.330, 0.325)):
            rib.append((BX + rr * math.cos(th), BY + rr * math.sin(th), BZ + zz))
        C.tube('basket_rib_%d' % k, rib, [0.020, 0.021, 0.022, 0.022, 0.021, 0.019], bm_l, segs=9, steps=3, wobble=0.04, rng=rng)
    # handle
    hpts = [(BX + 0.305 * math.cos(math.pi * i / 12), BY - 0.03, BZ + 0.305 + 0.50 * math.sin(math.pi * i / 12)) for i in range(13)]
    C.tube('basket_handle', hpts, [0.050, 0.044, 0.042, 0.041, 0.041, 0.041, 0.040, 0.041, 0.041, 0.041, 0.042, 0.044, 0.050], bm, segs=14, steps=2, wobble=0.0)
    # cream wraps on handle
    for k, tt in enumerate((0.26, 0.50, 0.74)):
        a = math.pi * tt
        C.ellipsoid('handle_wrap_%d' % k, (BX + 0.305 * math.cos(a), BY - 0.03, BZ + 0.305 + 0.50 * math.sin(a)),
                    (0.048, 0.048, 0.032), mk(p, 'scarf_lt', emission=0.24 if not night else 0.28, mottle_scale=4.0, edge_fac=0.4, bump=0.05, grain=0.12),
                    rot=(0.0, a - math.pi / 2, 0.0), segs=16, rings=10)

    # ---------------- strawberries ------------------------------------------------
    berry = mk(p, 'berry', emission=0.20 if not night else 0.25, mottle_scale=3.6, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.36, point_fac=0.36, bump=0.07, bump_scale=40.0, grain=0.18)
    seedm = mk(p, 'seed', emission=0.42 if not night else 0.64, mottle_scale=5.0, edge_fac=0.28, bump=0.02, grain=0.08)
    leafm = mk(p, 'leaf', emission=0.20 if not night else 0.20, mottle_scale=3.2, edge_fac=0.46, bump=0.06)
    leafd = mk(p, 'leaf_d', emission=0.16 if not night else 0.16, mottle_scale=3.2, edge_fac=0.48, bump=0.06)

    def strawberry(tag, base, rot, s, seed_off):
        root = C.add_empty('straw_' + tag, base, rot)
        prof = [(0.0, 0.0), (0.030, 0.008), (0.075, 0.035), (0.115, 0.075), (0.142, 0.125), (0.150, 0.175),
                (0.138, 0.222), (0.105, 0.262), (0.060, 0.288), (0.0, 0.300)]
        C.lathe('berry_' + tag, prof, berry, segs=30, wobble=0.04, seed=rng.uniform(0, 20), subsurf=1, parent=root, scale=(s, s, s))
        rows = [(0.100, 0.118, [-155, -112, -68, -25]), (0.158, 0.146, [-135, -90, -45]), (0.212, 0.140, [-168, -125, -84, -42, 0, 28]), (0.255, 0.110, [-140, -95, -50])]
        for ri, (zz, rr, azs) in enumerate(rows):
            for ai, az in enumerate(azs):
                a = math.radians(az + seed_off)
                px = rr * math.cos(a) * s
                py = rr * math.sin(a) * s
                pz = (zz + 0.006 * ((ai + ri) % 2)) * s
                C.ellipsoid('seed_%s_%d_%d' % (tag, ri, ai), (px, py, pz), (0.0125 * s, 0.0095 * s, 0.019 * s), seedm,
                            rot=(0.0, 0.0, 0.0), segs=12, rings=8, parent=root)
        for k in range(5):
            a = 2 * math.pi * k / 5 + 0.32
            C.ellipsoid('calyx_%s_%d' % (tag, k), (0.105 * s * math.cos(a), 0.105 * s * math.sin(a), 0.290 * s),
                        (0.080 * s, 0.048 * s, 0.020 * s), leafm if k % 2 == 0 else leafd,
                        rot=(0.24, 0.16, a), segs=16, rings=8, wobble=0.08, seed=rng.uniform(0, 20), parent=root)
        C.ellipsoid('calyx_core_' + tag, (0.0, 0.0, 0.300 * s), (0.046 * s, 0.046 * s, 0.036 * s), leafd, segs=16, rings=8, parent=root)

    strawberry('a', (0.930, -0.43, 0.445), (0.20, 0.02, 0.14), 1.20, 0.0)
    strawberry('b', (1.145, -0.38, 0.465), (0.10, -0.10, -0.22), 1.08, 22.0)

    # peeking leaves behind berries
    def pleaf(tag, base, tip, w, mat, lift=0.08):
        pts = C.leaf_pts(base, tip, lift=lift, curve=0.2, n=7)
        prof = [0.25, 0.58, 0.88, 1.0, 0.92, 0.68, 0.4, 0.05]
        C.ribbon('bleaf_' + tag, pts, [w * q for q in prof], mat, side_hint=(0.0, -1.0, 0.0))

    pleaf('a', (0.94, -0.26, 0.49), (0.80, -0.24, 0.87), 0.14, leafm, lift=0.07)
    pleaf('b', (1.06, -0.27, 0.49), (1.09, -0.26, 0.91), 0.15, leafd, lift=0.07)
    pleaf('c', (1.16, -0.27, 0.49), (1.31, -0.25, 0.85), 0.14, leafm, lift=0.07)

    # tiny flower tucked at basket rim
    mm_f1 = dict(
        petal=mk(p, 'petal', emission=0.25 if not night else 0.18, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9),
        center=mk(p, 'petal_center', emission=0.34 if not night else 0.30, mottle_scale=5.0, bump=0.05),
        stem=mk(p, 'leaf_d', emission=0.13 if not night else 0.12, mottle_scale=3.4, bump=0.05),
        leaf=mk(p, 'leaf', emission=0.14 if not night else 0.12, mottle_scale=3.2, bump=0.05),
    )
    C.make_flower('basket', (1.24, -0.46, 0.41), 0.27, 0.62, mm_f1, rng, tilt_x=0.06, tilt_y=0.14, petals=5, leaf=False, head_dir=(0.22, -0.86, 0.44))


def build_bunny(rng, p, night):
    n = night
    fur = mk(p, 'fur', emission=0.155 if not n else 0.135, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.54, edge_blend=0.40, point_fac=0.24, bump=0.085, bump_scale=34.0, grain=0.22)
    fur_l = mk(p, 'fur_l', emission=0.17 if not n else 0.15, mottle_scale=2.3, edge_fac=0.46, edge_blend=0.34, point_fac=0.16, bump=0.07, bump_scale=36.0, grain=0.16)
    fur_d = mk(p, 'fur_d', emission=0.15 if not n else 0.15, mottle_scale=2.2, edge_fac=0.56, point_fac=0.30, bump=0.09, bump_scale=34.0, grain=0.22)
    ear_in = mk(p, 'ear_in', emission=0.22 if not n else 0.26, mottle_scale=2.8, edge_fac=0.48, edge_blend=0.34, bump=0.06, bump_scale=36.0, grain=0.14)
    blush = mk(p, 'blush', emission=0.46 if not n else 0.42, mottle_scale=3.4, edge_fac=0.34, edge_blend=0.30, bump=0.03, grain=0.08, rough=0.85)
    nose = mk(p, 'nose', emission=0.24 if not n else 0.26, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10)
    ink = mk(p, 'ink', emission=0.08, mottle_scale=5.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.55, spec=0.30)
    eye_m = C.eye_mat('bn_eye', p['eye'][0], night=night)
    glint_hi = C.emission_mat('bn_glint_hi', '#FFF9EC', 5.0)
    glint_lo = C.emission_mat('bn_glint_lo', '#FFE9C0', 2.6)
    honey = mk(p, 'honey', emission=0.18 if not n else 0.21, mottle_scale=2.6, mottle_detail=4.0, edge_fac=0.54, edge_blend=0.38, point_fac=0.22, bump=0.09, bump_scale=36.0, grain=0.22)
    scarf = mk(p, 'scarf', emission=0.20 if not n else 0.26, mottle_scale=2.5, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.38, point_fac=0.20, bump=0.10, bump_scale=40.0, grain=0.26)
    scarf_lt = mk(p, 'scarf_lt', emission=0.24 if not n else 0.30, mottle_scale=3.0, edge_fac=0.42, edge_blend=0.32, bump=0.08, bump_scale=40.0, grain=0.16)

    # ---------------- body ------------------------------------------------------
    C.ellipsoid('body', (0.0, 0.0, 0.80), (0.64, 0.54, 0.68), fur, wobble=0.032, seed=11.0, subsurf=1, segs=36, rings=22)
    C.ellipsoid('belly', (0.0, -0.38, 0.80), (0.43, 0.25, 0.46), fur_l, wobble=0.032, seed=12.0, subsurf=1, segs=32, rings=18)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('foot_' + tag, (sgn * 0.335, -0.515, 0.265), (0.245, 0.33, 0.16), fur,
                    rot=(0.10, sgn * 0.10, sgn * -0.16), wobble=0.04, seed=13.0 + sgn, subsurf=1, segs=28, rings=16)
        # toe beans / toe lines
        for k in (-1, 0, 1):
            C.ellipsoid('toe_%s_%d' % (tag, k + 1), (sgn * 0.335 + k * 0.085 + sgn * 0.02, -0.825 + abs(k) * 0.02, 0.235),
                        (0.045, 0.036, 0.055), fur_d, rot=(0.12, 0.0, 0.0), segs=14, rings=8)

    # ---------------- head ------------------------------------------------------
    C.ellipsoid('head', (0.0, -0.10, 1.80), (0.82, 0.70, 0.67), fur, wobble=0.026, seed=14.0, subsurf=1, segs=44, rings=26)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.ellipsoid('cheek_' + tag, (sgn * 0.70, -0.375, 1.60), (0.235, 0.21, 0.205), fur_l,
                    rot=(0.0, sgn * 0.28, sgn * 0.10), wobble=0.05, seed=15.0 + sgn, segs=28, rings=16, subsurf=1)
    # forehead tufts
    for k, (tx, ty, tz, ry, sc) in enumerate(((-0.09, -0.32, 2.475, 0.42, 0.135), (0.015, -0.345, 2.505, 0.05, 0.16), (0.12, -0.31, 2.465, -0.34, 0.125))):
        C.ellipsoid('tuft_%d' % k, (tx, ty, tz), (sc * 0.62, sc * 0.55, sc * 1.30), fur_d if k != 1 else fur_l,
                    rot=(0.18, ry, 0.0), wobble=0.06, seed=30.0 + k, segs=20, rings=12)
    # muzzle
    C.ellipsoid('muzzle', (0.0, -0.74, 1.635), (0.27, 0.18, 0.19), fur_l, wobble=0.03, seed=16.0, subsurf=1, segs=32, rings=18)
    C.ellipsoid('nose', (0.0, -0.925, 1.705), (0.076, 0.056, 0.052), nose, wobble=0.03, seed=17.0, segs=28, rings=16)
    # tiny highlight on nose
    C.ellipsoid('nose_hi', (-0.022, -0.975, 1.722), (0.022, 0.010, 0.014), C.emission_mat('bn_nose_hi', '#FFE3D8', 2.2), segs=14, rings=8)
    # "w" mouth
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        pts = [(0.0, -0.922, 1.675), (0.0, -0.932, 1.638), (sgn * 0.036, -0.922, 1.606), (sgn * 0.085, -0.910, 1.593), (sgn * 0.130, -0.900, 1.607)]
        C.curve_obj('mouth_' + tag, C.catmull_rom(pts, 5), 0.0125, ink, resolution=2)
    # eyes + glints
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex, ey, ez = sgn * 0.31, -0.762, 1.885
        C.ellipsoid('eye_' + tag, (ex, ey, ez), (0.104, 0.068, 0.118), eye_m, segs=28, rings=18)
        C.ellipsoid('glint1_' + tag, (ex - 0.029, ey - 0.062, ez + 0.039), (0.031, 0.016, 0.035), glint_hi, rot=(0.0, 0.0, 0.25), segs=16, rings=10)
        C.ellipsoid('glint2_' + tag, (ex + 0.034, ey - 0.060, ez - 0.032), (0.014, 0.010, 0.016), glint_lo, segs=14, rings=8)
        # soft brow
        C.ellipsoid('brow_' + tag, (sgn * 0.365, -0.700, 2.048), (0.078, 0.028, 0.030), fur_d,
                    rot=(0.0, sgn * 0.24, sgn * 0.22), wobble=0.08, seed=18.0 + sgn, segs=20, rings=10)
        # blush
        C.ellipsoid('blush_' + tag, (sgn * 0.545, -0.598, 1.645), (0.146, 0.034, 0.086), blush,
                    rot=(0.0, sgn * 0.22, 0.0), wobble=0.05, seed=19.0 + sgn, segs=24, rings=12)
        # freckles
        for k, (fx, fy, fz) in enumerate(((sgn * 0.495, -0.622, 1.612), (sgn * 0.548, -0.634, 1.676), (sgn * 0.600, -0.596, 1.612))):
            C.ellipsoid('freckle_%s_%d' % (tag, k), (fx, fy, fz), (0.0135, 0.010, 0.0135), fur_d, segs=12, rings=8)

    # ---------------- ears ------------------------------------------------------
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ty = sgn * (0.245 if sgn < 0 else 0.275)
        tx = -0.055 if sgn < 0 else 0.02
        ex = sgn * 0.40
        ez = 2.985 if sgn < 0 else 2.95
        C.ellipsoid('ear_' + tag, (ex, -0.01, ez), (0.30, 0.145, 0.70), fur, rot=(tx, ty, 0.0), wobble=0.03, seed=21.0 + sgn, subsurf=1, segs=32, rings=20)
        C.ellipsoid('ear_tip_' + tag, (ex + sgn * 0.085, -0.012, ez + 0.44), (0.245, 0.132, 0.26), fur_d, rot=(tx, ty, 0.0), wobble=0.03, seed=35.0 + sgn, subsurf=1, segs=24, rings=14)
        C.ellipsoid('ear_in_' + tag, (ex + sgn * 0.008, -0.137, ez + 0.025), (0.186, 0.062, 0.492), ear_in, rot=(tx, ty, 0.0), wobble=0.025, seed=23.0 + sgn, subsurf=1, segs=28, rings=16)
        # inner ear soft highlight tuft at base
        C.ellipsoid('ear_fluff_' + tag, (ex - sgn * 0.155, -0.105, 2.415), (0.105, 0.085, 0.115), fur_l, rot=(0.1, sgn * 0.2, 0.0), wobble=0.07, seed=37.0 + sgn, segs=18, rings=10)

    # ---------------- scarf ring + knit stitches --------------------------------
    N = 32
    pts, radii = [], []
    for i in range(N):
        th = 2 * math.pi * i / N
        rx, ry = 0.615, 0.525
        pts.append((rx * math.cos(th), -0.04 + ry * math.sin(th), 1.345 + 0.030 * math.cos(2 * th)))
        radii.append(0.112 + 0.011 * math.sin(3 * th + 0.6))
    C.tube('scarf_ring', pts, radii, scarf, segs=16, steps=1, wobble=0.035, rng=rng)

    # knit cream dashes, two staggered rows across the front
    for row, (zoff, th0, th1, cnt) in enumerate(((0.0, 3.46, 5.98, 9), (0.068, 3.64, 5.80, 8))):
        for k in range(cnt):
            th = th0 + (th1 - th0) * k / (cnt - 1)
            ux, uy = 0.615 * math.cos(th), 0.525 * math.sin(th)
            nx, ny = ux / 0.615, uy / 0.525
            px = ux * 1.185
            py = -0.04 + uy * 1.185 - 0.02
            pz = 1.345 + zoff + 0.030 * math.cos(2 * th)
            C.ellipsoid('knit_%d_%d' % (row, k), (px, py, pz), (0.030, 0.024, 0.047), scarf_lt,
                        rot=(0.0, -0.55 * nx, 0.0), wobble=0.06, seed=50.0 + row * 10 + k, segs=14, rings=8)
    # knot
    C.ellipsoid('scarf_knot', (0.345, -0.575, 1.345), (0.125, 0.105, 0.105), scarf, wobble=0.07, seed=60.0, segs=22, rings=14, subsurf=1)

    # scarf tails (flat watercolor ribbons hanging on the chest)
    ta = [(0.330, -0.565, 1.365), (0.400, -0.618, 1.190), (0.447, -0.652, 1.010), (0.470, -0.662, 0.845)]
    C.ribbon('scarf_tail_a', ta, [0.170, 0.225, 0.255, 0.235], scarf, side_hint=(0.0, -1.0, 0.0))
    tb = [(0.252, -0.588, 1.355), (0.270, -0.638, 1.210), (0.290, -0.668, 1.075)]
    C.ribbon('scarf_tail_b', tb, [0.150, 0.190, 0.205], scarf, side_hint=(0.0, -1.0, 0.0))
    # cream stripes over tails
    for k, (zz, yy) in enumerate(((1.095, -0.641), (0.935, -0.670))):
        C.ribbon('tail_stripe_%d' % k, [(0.300, yy - 0.016, zz + 0.014), (0.405, yy - 0.020, zz - 0.002), (0.530, yy - 0.016, zz - 0.016)],
                 0.060, scarf_lt, side_hint=(0.0, -1.0, 0.0))
    C.ribbon('tail_stripe_b', [(0.200, -0.658, 1.150), (0.285, -0.662, 1.138), (0.360, -0.658, 1.128)], 0.052, scarf_lt, side_hint=(0.0, -1.0, 0.0))
    # fringe
    for k in range(4):
        bx = 0.365 + k * 0.048 + (0.01 if k % 2 else 0.0)
        p0 = (bx, -0.655 + 0.004 * k, 0.858)
        p1 = (bx + (k - 1.5) * 0.012, -0.668, 0.790)
        p2 = (bx + (k - 1.5) * 0.028, -0.674, 0.732 + 0.012 * abs(k - 1.5))
        C.tube('fringe_a_%d' % k, [p0, p1, p2], [0.026, 0.024, 0.016], scarf_lt, segs=9, steps=4, wobble=0.05, rng=rng)
    for k in range(3):
        bx = 0.235 + k * 0.052
        C.tube('fringe_b_%d' % k, [(bx, -0.655, 1.078), (bx + (k - 1) * 0.014, -0.668, 1.000), (bx + (k - 1) * 0.030, -0.672, 0.952)],
               [0.025, 0.023, 0.016], scarf_lt, segs=9, steps=4, wobble=0.05, rng=rng)

    # ---------------- little overalls straps + bib + buttons ---------------------
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        sp = [(sgn * 0.425, -0.405, 1.300), (sgn * 0.365, -0.540, 1.120), (sgn * 0.315, -0.598, 0.945), (sgn * 0.280, -0.612, 0.820)]
        C.ribbon('strap_' + tag, sp, [0.105, 0.112, 0.112, 0.112], honey, side_hint=(0.0, -1.0, 0.0))
    C.ellipsoid('bib', (0.0, -0.552, 0.600), (0.295, 0.086, 0.215), honey, wobble=0.04, seed=70.0, subsurf=1, segs=32, rings=18)
    # stitched pocket on bib
    C.ellipsoid('bib_pocket', (0.0, -0.625, 0.558), (0.165, 0.028, 0.100), honey, wobble=0.05, seed=71.0, segs=24, rings=14)
    for k, (px, pz) in enumerate(((-0.13, 0.675), (0.13, 0.675))):
        C.ellipsoid('button_%d' % k, (px, -0.640, pz), (0.045, 0.030, 0.045), scarf_lt, wobble=0.05, seed=72.0 + k, segs=18, rings=10)
        C.ellipsoid('button_hole_%d' % k, (px, -0.668, pz), (0.017, 0.008, 0.017), honey, segs=12, rings=8)
    # simple stitched dashes on pocket
    for k in range(3):
        C.ellipsoid('pocket_stitch_%d' % k, (-0.08 + k * 0.08, -0.657, 0.655), (0.028, 0.010, 0.010), scarf_lt, rot=(0.0, 0.0, 0.0), segs=12, rings=8)

    # ---------------- arms + paws ------------------------------------------------
    C.ellipsoid('arm_L', (-0.505, -0.40, 0.985), (0.185, 0.20, 0.315), fur, rot=(0.34, -0.42, 0.10), wobble=0.035, seed=80.0, subsurf=1, segs=28, rings=16)
    C.ellipsoid('arm_R', (0.545, -0.38, 0.985), (0.185, 0.20, 0.315), fur, rot=(0.40, 0.46, -0.10), wobble=0.035, seed=81.0, subsurf=1, segs=28, rings=16)
    C.ellipsoid('paw_L', (-0.370, -0.600, 0.745), (0.158, 0.165, 0.135), fur_l, rot=(0.30, 0.20, 0.0), wobble=0.04, seed=82.0, subsurf=1, segs=24, rings=14)
    C.ellipsoid('paw_R', (0.705, -0.565, 0.730), (0.158, 0.165, 0.135), fur_l, rot=(0.30, -0.20, 0.0), wobble=0.04, seed=83.0, subsurf=1, segs=24, rings=14)


def build_decor(rng, p, night):
    # ---------------- butterflies -------------------------------------------------
    em = 0.34 if not night else 0.40
    mm_bfly = dict(
        wing_a=mk(p, 'bfly_a', emission=em, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        wing_b=mk(p, 'bfly_b', emission=em, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        dot=mk(p, 'bfly_dot', emission=em + 0.04, mottle_scale=5.0, bump=0.02, grain=0.1),
        body=mk(p, 'bfly_body', emission=0.10, mottle_scale=6.0, bump=0.02, grain=0.1),
    )
    mm_bfly2 = dict(wing_a=mm_bfly['wing_b'], wing_b=mm_bfly['wing_a'], dot=mm_bfly['dot'], body=mm_bfly['body'])
    C.make_butterfly('a', (-1.92, -0.66, 2.74), 1.04, mm_bfly, rng, rot_z=0.24)
    C.make_butterfly('b', (1.98, -0.58, 3.08), 0.78, mm_bfly2, rng, rot_z=-0.30)


def build_night_decor(fr, rng, p):
    # crescent moon (upper-left, kept inside the subject's margin box)
    moon_m = C.wc_mat('bn_moon', *C.auto_tri('#F6C77A', dk=0.80, ltv=0.25, sat_l=0.7), rough=0.9, spec=0.05,
                      mottle_scale=3.2, edge_fac=0.5, bump=0.05, emission=0.95, emit_from='final', grain=0.15)
    C.make_crescent('moon', tuple(C.frame_point(fr, 0.312, 0.790, frac=-1.4)), fr['ortho'] * 0.044, moon_m, spin=0.42, thickness=0.055, r_ratio=0.84, d_ratio=0.34)
    star_m = C.emission_mat('bn_star', '#FFE5A8', 1.5)
    for i, (u, v, f) in enumerate(((0.345, 0.850, 0.8), (0.795, 0.846, 0.8), (0.165, 0.690, 0.7), (0.835, 0.640, 0.72),
                                   (0.165, 0.440, 0.68), (0.840, 0.320, 0.66))):
        C.make_firefly('star_%d' % i, tuple(C.frame_point(fr, u, v, frac=-1.0)), fr['ortho'] * 0.0044 * f, star_m)
    # fireflies: 4 small warm ones, kept inside the subject's margin box
    ff_core = C.emission_mat('bn_ff_core', '#FFE08A', 2.9)
    ff_halo = C.emission_mat('bn_ff_halo', '#FFD27A', 1.2)
    for i, (u, v, f) in enumerate(((0.822, 0.735, 1.05), (0.188, 0.575, 0.9),
                                   (0.815, 0.430, 0.9), (0.300, 0.160, 0.9))):
        pos = C.frame_point(fr, u, v, frac=-1.2)
        r = fr['ortho'] * 0.0076 * f
        C.make_firefly('ff_%d' % i, tuple(pos), r, ff_core)
        halo = C.ellipsoid('ff_halo_%d' % i, tuple(pos + Vector((0.0, 0.04, 0.0))), (r * 1.7, r * 1.7, r * 1.7), ff_halo, segs=14, rings=8)
        halo.visible_shadow = False
        halo.visible_diffuse = False
        halo.visible_glossy = False
    # warm glow lights near basket & face
    C.point_light('glow_basket', (1.08, -1.15, 0.98), 14, '#FFD98A', radius=0.45)
    C.point_light('glow_face', (0.55, -2.3, 1.55), 23, '#FFDCA8', radius=0.8)


# ============================================================================
#  Lights
# ============================================================================
def build_lights(fr, night, variant='char'):
    if not night:
        C.set_world('#FFF4E6', 0.44)
        C.area_light('key_sun', (4.8, -5.4, 6.4), (0.0, 0.0, 1.95), 425, '#FFF1DE', size=7.5)
        C.area_light('fill_soft', (-5.4, -4.6, 2.8), (0.0, 0.0, 1.70), 165, '#FFF8EE', size=8.0)
        C.area_light('rim_warm', (-1.4, 5.2, 5.8), (0.0, 0.2, 2.0), 235, '#FFE8C4', size=6.5)
        C.area_light('top_air', (0.5, -0.8, 8.6), (0.0, 0.0, 1.6), 82, '#FFF4E8', size=7.0)
        if variant == 'avatar':
            C.area_light('key_avatar', (-2.4, -5.8, 5.6), (0.0, 0.0, 2.45), 48, '#FFF4E4', size=4.0)
    else:
        C.set_world('#3B3778', 0.56)
        C.area_light('key_moon', (-4.9, -5.2, 6.6), (0.0, 0.0, 1.95), 425, '#C9D2FF', size=7.5)
        C.area_light('fill_dusk', (5.0, -4.6, 2.8), (0.0, 0.0, 1.70), 155, '#B9A6FF', size=8.0)
        C.area_light('rim_gold', (1.8, 5.2, 5.6), (0.0, 0.0, 2.0), 320, '#F8CD86', size=6.5)
        C.area_light('top_air', (0.0, -1.2, 8.6), (0.0, 0.0, 1.8), 70, '#A8B2FF', size=7.0)
        C.area_light('warm_front', (-1.6, -4.2, 2.1), (0.0, 0.0, 1.6), 95, '#FFDFB4', size=5.5)


# ============================================================================
#  Scene assembly / rendering
# ============================================================================
def build_scene(tm, fr, variant='char', res=(1024, 896), samples=72):
    night = (tm == 'night')
    global _M
    _M = {}
    C.purge_scene()
    C.TIME = tm
    C.NIGHT = night
    rng = random.Random(SEED + 101)
    p = palette(night)
    if variant == 'char':
        build_ground(rng, p, night)
        build_basket(rng, p, night)
    build_bunny(rng, p, night)
    if variant == 'char':
        build_decor(rng, p, night)
    build_lights(fr, night, variant)
    if variant == 'char' and night:
        build_night_decor(fr, rng, p)
    C.configure_render(res=max(res), samples=samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.render.resolution_percentage = 100
    sc.cycles.seed = 7
    C.apply_camera(fr)
    return sc


def render_to(path, res, samples):
    sc = bpy.context.scene
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t0


def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc = bpy.context.scene
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
        try:
            bpy.ops.file.pack_all()
        except Exception as e:
            print('PACK_WARN', e, flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    except Exception as e:
        print('BLEND_WARN', e, flush=True)
    print('BLEND_SAVED %s' % path, flush=True)


def _merge_json(path, update):
    cur = {}
    if os.path.exists(path):
        try:
            with open(path) as f:
                cur = json.load(f)
        except Exception:
            cur = {}
    cur.update(update)
    with open(path, 'w') as f:
        json.dump(cur, f, ensure_ascii=False, indent=1)
    return cur


def load_fr():
    if os.path.exists(FRAMING_JSON):
        with open(FRAMING_JSON) as f:
            d = json.load(f)
        fr = d.get('fr', d)
        return fr
    return base_frame()


# ---------------- modes ----------------------------------------------------------
def cmd_fit():
    fr = base_frame()
    W, H = 384, 336
    build_scene('day', fr, variant='char', res=(W, H), samples=10)
    raw = os.path.join(WORK, 'fit_raw.png')
    t = render_to(raw, (W, H), 10)
    bbox = C.measure_bbox(raw)
    print('FIT_RAW_BBOX', bbox, 'render_s=%.1f' % t, flush=True)
    fr2 = refit(fr, bbox, W, H, target_h=0.818)
    os.makedirs(WORK, exist_ok=True)
    with open(FRAMING_JSON, 'w') as f:
        json.dump({'fr': fr2, 'bbox_fit': bbox, 'fit_res': [W, H]}, f, indent=1)
    print('FIT_FR', json.dumps(fr2), flush=True)


def cmd_preview(args):
    fr = load_fr()
    times = ['day', 'night']
    for tm in times:
        build_scene(tm, fr, variant='char', res=(448, 392), samples=24)
        raw = os.path.join(PREVIEW, 'raw_char_bunny_%s.png' % tm)
        out = os.path.join(PREVIEW, 'char_bunny_%s.png' % tm)
        t0 = time.time()
        tr = render_to(raw, (448, 392), 24)
        stats, log = C.run_post(raw, out, 'fox', tm, check_dir=os.path.join(PREVIEW, 'check'))
        print('PREVIEW %s render=%.1fs total=%.1fs stats=%s' % (tm, tr, time.time() - t0, json.dumps(stats, ensure_ascii=False)), flush=True)
    if 'avatar' in args.modes or args.with_avatar:
        build_scene('day', avatar_frame(), variant='avatar', res=(384, 384), samples=24)
        raw = os.path.join(PREVIEW, 'raw_avatar_bunny.png')
        post = os.path.join(PREVIEW, 'post_avatar_bunny.png')
        out = os.path.join(PREVIEW, 'avatar_bunny.png')
        render_to(raw, (384, 384), 24)
        C.run_post(raw, post, 'fox', 'day', check_dir=None)
        r = subprocess.run([VENV_PY, BADGE_PY, '--in', post, '--out', out, '--check', os.path.join(PREVIEW, 'check')], capture_output=True, text=True)
        print(r.stdout[-800:], r.stderr[-1200:], flush=True)


def final_char(tm, fr, res=(1024, 896), samples=72):
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(OUT_FINAL, exist_ok=True)
    os.makedirs(OUT_BLEND, exist_ok=True)
    os.makedirs(CHECK, exist_ok=True)
    raw = os.path.join(RAW_DIR, 'raw_char_bunny_%s.png' % tm)
    out = os.path.join(OUT_FINAL, 'char_bunny_%s.png' % tm)
    blend = os.path.join(OUT_BLEND, 'g2_char_bunny_%s.blend' % tm)
    build_scene(tm, fr, variant='char', res=res, samples=samples)
    bpy.context.scene.render.filepath = raw
    save_blend(blend)
    tr = render_to(raw, res, samples)
    print('RENDER_SECONDS char_bunny_%s %.2f' % (tm, tr), flush=True)
    t1 = time.time()
    stats, log = C.run_post(raw, out, 'fox', tm, check_dir=CHECK)
    tp = time.time() - t1
    print('POST_SECONDS char_bunny_%s %.2f' % (tm, tp), flush=True)
    print('WC_STATS ' + json.dumps(stats, ensure_ascii=False), flush=True)
    total = tr + tp
    key = 'char_bunny_%s' % tm
    _merge_json(os.path.join(WORK, 'timings.json'), {key: round(total, 1)})
    _merge_json(os.path.join(WORK, 'timings_detail.json'), {key: {
        'render_seconds': round(tr, 2), 'post_seconds': round(tp, 2), 'total_seconds': round(total, 2),
        'resolution': list(res), 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
        'raw': raw, 'output': out, 'blend': blend, 'stats': stats}})
    print('WC_DONE %s total=%.2fs raw=%s out=%s blend=%s' % (key, total, raw, out, blend), flush=True)
    return total


def final_avatar(res=(512, 512), samples=72):
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(OUT_FINAL, exist_ok=True)
    os.makedirs(CHECK, exist_ok=True)
    fr = avatar_frame()
    raw = os.path.join(RAW_DIR, 'raw_avatar_bunny.png')
    post = os.path.join(RAW_DIR, 'post_avatar_bunny.png')
    out = os.path.join(OUT_FINAL, 'avatar_bunny.png')
    blend = os.path.join(WORK, 'avatar_bunny.blend')
    build_scene('day', fr, variant='avatar', res=res, samples=samples)
    bpy.context.scene.render.filepath = raw
    save_blend(blend)
    tr = render_to(raw, res, samples)
    print('RENDER_SECONDS avatar_bunny %.2f' % tr, flush=True)
    t1 = time.time()
    stats, log = C.run_post(raw, post, 'fox', 'day', check_dir=CHECK)
    r = subprocess.run([VENV_PY, BADGE_PY, '--in', post, '--out', out, '--check', CHECK], capture_output=True, text=True)
    print(r.stdout[-800:], r.stderr[-1200:], flush=True)
    if r.returncode != 0:
        raise RuntimeError('avatar badge failed')
    tp = time.time() - t1
    print('POST_SECONDS avatar_bunny %.2f' % tp, flush=True)
    print('WC_STATS_AVATAR_POST ' + json.dumps(stats, ensure_ascii=False), flush=True)
    total = tr + tp
    key = 'avatar_bunny'
    _merge_json(os.path.join(WORK, 'timings.json'), {key: round(total, 1)})
    _merge_json(os.path.join(WORK, 'timings_detail.json'), {key: {
        'render_seconds': round(tr, 2), 'post_seconds': round(tp, 2), 'total_seconds': round(total, 2),
        'resolution': list(res), 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
        'raw': raw, 'post': post, 'output': out, 'blend': blend, 'stats': stats}})
    print('WC_DONE %s total=%.2fs raw=%s out=%s blend=%s' % (key, total, raw, out, blend), flush=True)
    return total


class Args:
    mode = 'final'
    modes = []
    samples = 72
    res = (1024, 896)
    with_avatar = False


def parse_args():
    a = Args()
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    i = 0
    while i < len(argv):
        k = argv[i]
        if k == '--mode':
            a.mode = argv[i + 1]
            i += 2
        elif k == '--modes':
            a.modes = [s.strip() for s in argv[i + 1].split(',') if s.strip()]
            i += 2
        elif k == '--samples':
            a.samples = int(argv[i + 1])
            i += 2
        elif k == '--res':
            w, h = argv[i + 1].lower().split('x')
            a.res = (int(w), int(h))
            i += 2
        elif k == '--with-avatar':
            a.with_avatar = True
            i += 1
        else:
            i += 1
    return a


def main():
    args = parse_args()
    for d in (WORK, PREVIEW, CHECK, RAW_DIR, OUT_FINAL, OUT_BLEND):
        os.makedirs(d, exist_ok=True)
    print('BUNNY_START mode=%s seed=%d' % (args.mode, SEED), flush=True)
    if args.mode == 'fit':
        cmd_fit()
    elif args.mode == 'preview':
        cmd_preview(args)
    elif args.mode == 'final':
        fr = load_fr()
        final_char('day', fr, res=args.res, samples=args.samples)
        final_char('night', fr, res=args.res, samples=args.samples)
        final_avatar(res=(512, 512), samples=args.samples)
    elif args.mode == 'day':
        final_char('day', load_fr(), res=args.res, samples=args.samples)
    elif args.mode == 'night':
        final_char('night', load_fr(), res=args.res, samples=args.samples)
    elif args.mode == 'avatar':
        final_avatar(res=(512, 512), samples=args.samples)
    else:
        raise SystemExit('unknown mode ' + args.mode)
    print('BUNNY_ALL_DONE', flush=True)


if __name__ == '__main__':
    main()
