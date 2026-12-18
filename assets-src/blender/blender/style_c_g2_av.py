"""G2 Batch3 - Style C watercolor 3D - 5 avatars:
    avatar_deer (小鹿点点) / avatar_squirrel (松鼠栗栗) / avatar_bird (小鸟啾啾)
    avatar_fox (小狐狸阿栗) / avatar_bear (小熊伙伴)
  Shared cream watercolor badge + honey/gold ring with beads + sparkles.

Usage (Blender):
  /opt/blender-4.5.17/blender -b --factory-startup --python style_c_g2_av.py -- \
      --mode final --which fox,deer,squirrel,bird,bear --res 512 --samples 64
  ... --mode preview --which fox --res 512 --samples 28 --tag t1
Outputs:
  out/final/c_watercolor/characters/avatar_{name}.png  (512x512 RGBA, transparent corners)
  sizes/characters/avatar_{name}_256.png
  out/blend/g2_avatar_{name}.blend
  work/g2_b3_av/{timings.json,timings_detail.json,check/,preview/,raw/}
"""
import os
import sys
import json
import math
import time
import random
import subprocess
import argparse

ROOT = '/root/game-art'
WORK = os.path.join(ROOT, 'work/g2_b3_av')
PREVIEW_DIR = os.path.join(WORK, 'preview')
CHECK_DIR = os.path.join(WORK, 'check')
RAW_DIR = os.path.join(WORK, 'raw')
FINAL_DIR = os.path.join(ROOT, 'out/final/c_watercolor/characters')
BLEND_DIR = os.path.join(ROOT, 'out/blend')
SIZES_DIR = os.path.join(ROOT, 'sizes/characters')
VENV_PY = '/home/ai_infra/venv/bin/python'
SCRIPT = os.path.join(ROOT, 'blender/style_c_g2_av.py')
SEED = 20261218
THREADS = 8
EXPOSURE = -0.30
NAMES = ['fox', 'deer', 'squirrel', 'bird', 'bear']

sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector, Matrix, Quaternion
    HAS_BPY = True
except Exception:
    HAS_BPY = False


# ---------------------------------------------------------------------------
#  Palette
# ---------------------------------------------------------------------------
PAL_DAY = {
    'cream': '#FFF1D8', 'cream_soft': '#F6E2C0',
    'blush': '#EE9296',
    'honey': '#E9AD45', 'honey_light': '#F6C77A', 'honey_dark': '#B77C26',
    'berry': '#C04455', 'berry_deep': '#8E2A3D', 'berry_light': '#DE6E78',
    'ink': '#3A2A20', 'ink_soft': '#5A4234',
    'leaf': '#5F9C6E', 'leaf_dark': '#3F7E5C', 'leaf_light': '#8FBE84',
    'gold': '#F0B94E', 'gold_light': '#FFE08A', 'gold_dark': '#C0862C',
    'page': '#FFF8EA', 'page_line': '#6A4A32',
    'nose': '#4E3E3A', 'nose_dark': '#362A28', 'ear_dark': '#5E3A2C',
    'antler': '#E3B77E', 'antler_l': '#F3D3A0',
    'chestnut': '#9A5A32', 'chestnut_l': '#C4824A',
    'beak': '#F0A04A', 'beak_d': '#D9843A',
    'note': '#5A3A2E',
}
THEMES = {
    'deer':     {'fur': '#D9A066', 'fur_dark': '#B57E48', 'fur_light': '#F2CD9C'},
    'squirrel': {'fur': '#CF8346', 'fur_dark': '#A45C2E', 'fur_light': '#EDA867'},
    'bird':     {'fur': '#F6CC66', 'fur_dark': '#DBA33F', 'fur_light': '#FFE59A'},
    'fox':      {'fur': '#DD8145', 'fur_dark': '#B85F2E', 'fur_light': '#F2A566'},
    'bear':     {'fur': '#CD9558', 'fur_dark': '#A06E3E', 'fur_light': '#E9BC86'},
}
TRI_OVERRIDE = {
    'cream': dict(dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25),
    'cream_soft': dict(dk=0.80, ltv=0.32, sat_l=0.74, sat_d=1.22),
    'page': dict(dk=0.80, ltv=0.32, sat_l=0.75, sat_d=1.20),
    'gold_light': dict(dk=0.80, ltv=0.30, sat_l=0.74, sat_d=1.20),
    'honey_light': dict(dk=0.80, ltv=0.34, sat_l=0.76, sat_d=1.18),
    'antler_l': dict(dk=0.82, ltv=0.32, sat_l=0.74, sat_d=1.16),
    'beak': dict(dk=0.86, ltv=0.38, sat_l=0.82, sat_d=1.12),
    'beak_d': dict(dk=0.84, ltv=0.36, sat_l=0.82, sat_d=1.12),
    'nose': dict(dk=0.86, ltv=0.38, sat_l=0.86, sat_d=1.10),
    'ear_dark': dict(dk=0.86, ltv=0.38, sat_l=0.86, sat_d=1.10),
}
PAL = dict(PAL_DAY)
M = {}


def build_materials(theme):
    global PAL, M
    PAL = dict(PAL_DAY)
    PAL.update(THEMES[theme])
    M = {}

    def w(key, **kw):
        tri = C.auto_tri(PAL[key], **TRI_OVERRIDE.get(key, {}))
        return C.wc_mat('av_%s_m' % key, tri[0], tri[1], tri[2], tri[3], **kw)

    M['fur'] = w('fur', emission=0.18, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.60, edge_blend=0.40, point_fac=0.30, bump=0.09, bump_scale=34.0, grain=0.24)
    M['fur_d'] = w('fur_dark', emission=0.16, mottle_scale=2.2, mottle_detail=4.0, edge_fac=0.58, edge_blend=0.40, point_fac=0.30, bump=0.09, bump_scale=34.0, grain=0.24)
    M['fur_l'] = w('fur_light', emission=0.22, mottle_scale=2.6, edge_fac=0.52, bump=0.07, grain=0.16)
    M['cream'] = w('cream', emission=0.20, mottle_scale=2.4, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.36, point_fac=0.20, bump=0.07, bump_scale=36.0, grain=0.16)
    M['cream_s'] = w('cream_soft', emission=0.19, mottle_scale=2.6, edge_fac=0.48, edge_blend=0.34, bump=0.06, grain=0.16)
    M['blush'] = w('blush', emission=0.44, mottle_scale=3.4, edge_fac=0.36, edge_blend=0.30, bump=0.03, grain=0.08, rough=0.85)
    M['ink'] = w('ink', emission=0.08, mottle_scale=5.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.55, spec=0.30)
    M['ink_s'] = w('ink_soft', emission=0.08, mottle_scale=5.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.60, spec=0.25)
    M['nose'] = w('nose', emission=0.10, mottle_scale=4.0, edge_fac=0.44, edge_blend=0.34, bump=0.04, grain=0.16, rough=0.62, spec=0.38)
    M['nose_d'] = w('nose_dark', emission=0.08, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.16, rough=0.62, spec=0.38)
    M['honey'] = w('honey', emission=0.38, mottle_scale=3.0, edge_fac=0.45, point_fac=0.25, bump=0.06, grain=0.18)
    M['honey_l'] = w('honey_light', emission=0.46, mottle_scale=3.5, edge_fac=0.40, bump=0.05, grain=0.14)
    M['honey_d'] = w('honey_dark', emission=0.24, mottle_scale=3.0, edge_fac=0.48, bump=0.06, grain=0.18)
    M['leaf'] = w('leaf', emission=0.20, mottle_scale=3.0, edge_fac=0.46, edge_blend=0.34, point_fac=0.25, bump=0.06, grain=0.18)
    M['leaf_d'] = w('leaf_dark', emission=0.17, mottle_scale=3.0, edge_fac=0.46, bump=0.06, grain=0.18)
    M['leaf_l'] = w('leaf_light', emission=0.22, mottle_scale=3.2, edge_fac=0.44, bump=0.05, grain=0.14)
    M['berry'] = w('berry', emission=0.22, mottle_scale=2.6, edge_fac=0.55, point_fac=0.30, bump=0.09, grain=0.24)
    M['berry_d'] = w('berry_deep', emission=0.18, mottle_scale=2.6, edge_fac=0.52, bump=0.08, grain=0.24)
    M['gold'] = w('gold', emission=0.42, mottle_scale=3.2, edge_fac=0.46, point_fac=0.22, bump=0.05, grain=0.14, rough=0.55, spec=0.30)
    M['gold_l'] = w('gold_light', emission=0.52, mottle_scale=3.6, edge_fac=0.40, bump=0.04, grain=0.12, rough=0.50, spec=0.32)
    M['gold_d'] = w('gold_dark', emission=0.26, mottle_scale=3.2, edge_fac=0.48, bump=0.05, grain=0.16, rough=0.60, spec=0.26)
    M['antler'] = w('antler', emission=0.24, mottle_scale=2.4, mottle_detail=4.0, edge_fac=0.56, edge_blend=0.38, point_fac=0.28, bump=0.08, bump_scale=34.0, grain=0.22)
    M['antler_l'] = w('antler_l', emission=0.30, mottle_scale=2.8, edge_fac=0.48, bump=0.06, grain=0.16)
    M['chestnut'] = w('chestnut', emission=0.22, mottle_scale=2.4, edge_fac=0.56, edge_blend=0.38, point_fac=0.30, bump=0.09, bump_scale=34.0, grain=0.24)
    M['chestnut_l'] = w('chestnut_l', emission=0.30, mottle_scale=2.8, edge_fac=0.46, bump=0.06, grain=0.16)
    M['page'] = w('page', emission=0.30, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.38, point_fac=0.25, bump=0.09, bump_scale=40.0, grain=0.22)
    M['page_line'] = w('page_line', emission=0.10, mottle_scale=5.0, edge_fac=0.20, bump=0.0, grain=0.10, rough=0.7, spec=0.15)
    M['beak'] = w('beak', emission=0.30, mottle_scale=3.2, edge_fac=0.46, edge_blend=0.34, point_fac=0.25, bump=0.06, grain=0.16)
    M['beak_d'] = w('beak_d', emission=0.24, mottle_scale=3.2, edge_fac=0.46, bump=0.06, grain=0.16)
    M['ear_dark'] = w('ear_dark', emission=0.12, mottle_scale=2.8, edge_fac=0.54, edge_blend=0.38, point_fac=0.28, bump=0.08, grain=0.22)
    M['note'] = w('note', emission=0.28, mottle_scale=4.0, edge_fac=0.42, edge_blend=0.32, bump=0.04, grain=0.12, rough=0.72)
    M['eye'] = C.eye_mat('av_eye_m', '#2B1B16')
    M['iris'] = C.wc_mat('av_iris_m', PAL_DAY['honey'], '#8A5A22', '#F6D48A', '#5A3A18', rough=0.28, spec=0.40,
                         mottle_scale=5.0, mottle_detail=2.0, grain=0.08, bump=0.0, edge_fac=0.30, edge_blend=0.25,
                         emission=0.40, emit_from='final')
    M['glint_hi'] = C.emission_mat('av_glint_hi', '#FFF9EC', 5.0)
    M['glint_lo'] = C.emission_mat('av_glint_lo', '#FFE9C0', 2.6)
    M['spark'] = C.emission_mat('av_spark_m', '#FFE08A', 1.9)


# ---------------------------------------------------------------------------
#  Camera / lights
# ---------------------------------------------------------------------------
TARGET_A = (0.0, 0.0, 1.78)
OFFSET_A = (0.045, -1.0, 0.075)
ORTHO_A = 2.88
DIST_A = 12.0


def make_fr(target, offset, ortho, dist):
    off = Vector(offset).normalized()
    target = Vector(target)
    loc = target + off * dist
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=ortho, dist=dist,
                target=list(target), offset=list(offset))


def avatar_fr():
    return make_fr(TARGET_A, OFFSET_A, ORTHO_A, DIST_A)


def warm_lights():
    tgt = Vector((0.0, 0.0, 1.78))
    C.set_world('#FFF4E6', 0.46)
    C.area_light('key_sun', (4.9, -5.4, 6.8), tgt, 470, '#FFF1DE', size=7.5)
    C.area_light('fill_soft', (-5.6, -4.8, 3.0), tgt, 175, '#FFF8EE', size=8.0)
    C.area_light('rim_warm', (-1.6, 5.2, 6.0), tgt, 240, '#FFE8C4', size=6.5)
    C.area_light('top_air', (0.4, -0.8, 8.8), (0.0, 0.0, 1.6), 95, '#FFF4E8', size=7.0)


# ---------------------------------------------------------------------------
#  Geometry helpers
# ---------------------------------------------------------------------------
def e(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), wobble=0.03, seed=0.0, subsurf=1, segs=36, rings=20, **kw):
    return C.ellipsoid(name, tuple(loc), tuple(scale), mat, rot=tuple(rot), wobble=wobble, seed=seed,
                       subsurf=subsurf, segs=segs, rings=rings, **kw)


def small(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), wobble=0.05, seed=0.0, **kw):
    return C.ellipsoid(name, tuple(loc), tuple(scale), mat, rot=tuple(rot), wobble=wobble, seed=seed,
                       subsurf=0, segs=20, rings=12, **kw)


def surface_patch(name, x, z, sx, sz, mat, HC, HR, thick=0.026, lift=0.010, wobble=0.06, seed=1.0, segs=26, rings=14):
    q = 1.0 - ((x - HC[0]) / HR[0]) ** 2 - ((z - HC[2]) / HR[2]) ** 2
    q = max(q, 0.0)
    y = HC[1] - HR[1] * math.sqrt(q)
    n = Vector(((x - HC[0]) / (HR[0] ** 2), (y - HC[1]) / (HR[1] ** 2), (z - HC[2]) / (HR[2] ** 2)))
    n.normalize()
    quat = n.to_track_quat('Y', 'Z')
    p = Vector((x, y, z)) + n * lift
    return C.ellipsoid(name, tuple(p), (sx, thick, sz), mat, quat=quat, wobble=wobble, seed=seed,
                       segs=segs, rings=rings, subsurf=1)


def leaf(name, base, tip, width, mat, lift=0.08):
    pts = C.leaf_pts(base, tip, lift=lift, n=7)
    ws = [width * 0.22, width * 0.58, width * 0.86, width, width * 0.84, width * 0.52, width * 0.24, 0.008]
    return C.ribbon(name, pts, ws, mat, side_hint=(0.0, -1.0, 0.0))


def ear_cone(name, base, tip, r0, mat, inner_mat=None, tip_mat=None, thick=0.62, rng=None):
    b = Vector(base)
    t = Vector(tip)
    d = t - b
    pts = [(b.x + d.x * u, b.y + d.y * u, b.z + d.z * u) for u in (0.0, 0.18, 0.40, 0.62, 0.84, 1.0)]
    radii = [r0 * w for w in (1.0, 0.96, 0.80, 0.58, 0.34, 0.10)]
    C.tube(name + '_outer', pts, radii, mat, segs=20, steps=5, scale=(1.0, thick, 1.0), wobble=0.02, rng=rng, subsurf=1, end_round=0.8)
    if inner_mat is not None:
        ib = b + d * 0.16
        it = b + d * 0.82
        ipts = [(ib.x, ib.y - 0.120, ib.z),
                (ib.x + (it.x - ib.x) * 0.35, ib.y - 0.130, ib.z + (it.z - ib.z) * 0.35),
                (ib.x + (it.x - ib.x) * 0.72, ib.y - 0.105, ib.z + (it.z - ib.z) * 0.72),
                (it.x, it.y - 0.060, it.z)]
        C.tube(name + '_inner', ipts, [r0 * 0.68, r0 * 0.58, r0 * 0.36, r0 * 0.07], inner_mat, segs=18, steps=5,
               scale=(1.0, thick * 0.80, 1.0), wobble=0.02, rng=rng, subsurf=1, end_round=0.7)
    if tip_mat is not None:
        tb = b + d * 0.66
        tt = b + d * 1.03
        C.tube(name + '_tip', [(tb.x, tb.y, tb.z), (tb.x + (tt.x - tb.x) * 0.45, tb.y, tb.z + (tt.z - tb.z) * 0.45), (tt.x, tt.y, tt.z)],
               [r0 * 0.62, r0 * 0.44, 0.012], tip_mat, segs=18, steps=5, scale=(1.0, thick * 1.10, 1.0), wobble=0.02, rng=rng, subsurf=1, end_round=0.9)


def star4(name, pos, r, mat, depth=0.03, thin=0.26):
    C.ellipsoid(name + '_h', tuple(pos), (r, depth, r * thin), mat, segs=14, rings=8)
    C.ellipsoid(name + '_v', tuple(pos), (r * thin, depth, r), mat, segs=14, rings=8)


def music_note(prefix, cx, cz, s, mat, y=-0.48, rng=None):
    rng = rng or random.Random(7)
    C.ellipsoid(prefix + '_head', (cx - 0.02 * s, y, cz), (0.105 * s, 0.042 * s, 0.078 * s), mat,
                rot=(0, 0, 0.35), segs=24, rings=14, wobble=0.05, seed=71.0, subsurf=1)
    C.tube(prefix + '_stem', [(cx + 0.068 * s, y, cz + 0.03 * s), (cx + 0.080 * s, y, cz + 0.20 * s), (cx + 0.10 * s, y, cz + 0.40 * s)],
           [0.028 * s, 0.026 * s, 0.024 * s], mat, segs=10, steps=4, wobble=0.03, rng=rng)
    C.tube(prefix + '_flag', [(cx + 0.10 * s, y, cz + 0.40 * s), (cx + 0.20 * s, y, cz + 0.37 * s), (cx + 0.27 * s, y, cz + 0.28 * s), (cx + 0.22 * s, y, cz + 0.17 * s)],
           [0.040 * s, 0.055 * s, 0.044 * s, 0.018 * s], mat, segs=10, steps=5, wobble=0.03, rng=rng)


def coin_front(name, pos, r, rot_z=0.0, tilt=-0.10, mark='star', seed=0.0):
    root = C.add_empty('coin_root_' + name, pos, (tilt, 0.0, rot_z))
    C.ellipsoid('coin_disc_' + name, (0.0, 0.0, 0.0), (r, r * 0.20, r), M['gold'],
                wobble=0.045, seed=seed, subsurf=1, segs=34, rings=20, parent=root)
    pts = []
    for i in range(36):
        a = 2.0 * math.pi * i / 36
        rr = r * 0.80 + 0.004 * math.sin(3.0 * a + 0.5)
        pts.append((rr * math.cos(a), -r * 0.168, rr * math.sin(a)))
    C.curve_obj('coin_ring_' + name, pts, r * 0.070, M['gold_l'], cyclic=True, resolution=3, parent=root)
    for j, (ax, az) in enumerate(((1.0, 0.0), (0.0, 1.0))):
        C.ellipsoid('coin_mark_%s_%d' % (name, j), (0.0, -r * 0.205, 0.0),
                    (r * (0.36 if j == 0 else 0.145), r * 0.060, r * (0.145 if j == 0 else 0.36)),
                    M['gold_l'], segs=20, rings=10, wobble=0.06, seed=seed + 0.7 * j, parent=root)
    return root


def face_eyes(EX, EZ, EY, s=1.0):
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex = sgn * EX
        C.ellipsoid('eye_' + tag, (ex, EY, EZ), (0.112 * s, 0.075 * s, 0.126 * s), M['eye'], segs=32, rings=20)
        C.ellipsoid('iris_' + tag, (ex, EY - 0.040 * s, EZ - 0.004 * s), (0.086 * s, 0.038 * s, 0.098 * s), M['iris'], segs=30, rings=18)
        C.ellipsoid('pupil_' + tag, (ex, EY - 0.071 * s, EZ - 0.004 * s), (0.055 * s, 0.032 * s, 0.064 * s), M['eye'], segs=26, rings=16)
        C.ellipsoid('glint1_' + tag, (ex - 0.032 * s, EY - 0.103 * s, EZ + 0.042 * s), (0.032 * s, 0.013 * s, 0.036 * s), M['glint_hi'],
                    rot=(0, 0, 0.25), segs=18, rings=10)
        C.ellipsoid('glint2_' + tag, (ex + 0.038 * s, EY - 0.099 * s, EZ - 0.042 * s), (0.015 * s, 0.009 * s, 0.017 * s), M['glint_lo'], segs=14, rings=8)


def face_brows(EX, BZ, HC, HR, w=0.095, h=0.036, mat=None, dz=0.0):
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        surface_patch('brow_' + tag, sgn * EX, BZ + dz, w, h, mat or M['fur_d'], HC, HR, thick=0.026, lift=0.012, wobble=0.06, seed=18.0 + sgn, segs=22, rings=12)


def face_blush(BX, BZ, HC, HR, sx=0.108, sz=0.064):
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        surface_patch('blush_' + tag, sgn * BX, BZ, sx, sz, M['blush'], HC, HR, thick=0.020, lift=0.014, wobble=0.08, seed=20.0 + sgn, segs=24, rings=12)


def nose_mouth(NY, NZ, MZ, mir=1.0, s=1.0, mouth_w=0.105):
    """Nose at (0,NY,NZ); muzzle/mouth smile around z=MZ."""
    e('nose', (0, NY, NZ), (0.092 * s, 0.066 * s, 0.072 * s), M['nose'], wobble=0.04, seed=21.0, segs=28, rings=16)
    small('nose_hl', (-0.030 * s, NY - 0.058 * s, NZ + 0.026 * s), (0.028 * s, 0.012 * s, 0.019 * s), M['cream'], rot=(0.2, 0.25, 0.0), wobble=0.04, seed=21.4)
    C.curve_obj('philtrum', [(0, NY - 0.035 * s, MZ + 0.030 * s), (0, NY - 0.040 * s, MZ + 0.004 * s)], 0.0105 * s, M['ink'], resolution=2)
    w = mouth_w
    pts = [(-w, NY - 0.018 * s, MZ + 0.000 * s), (-w * 0.66, NY - 0.052 * s, MZ - 0.030 * s), (-w * 0.26, NY - 0.062 * s, MZ - 0.032 * s),
           (0, NY - 0.058 * s, MZ - 0.014 * s), (w * 0.26, NY - 0.062 * s, MZ - 0.032 * s), (w * 0.66, NY - 0.052 * s, MZ - 0.030 * s),
           (w, NY - 0.018 * s, MZ + 0.000 * s)]
    C.curve_obj('smile', C.catmull_rom(pts, 5), 0.012 * s, M['ink'], resolution=2)


def sparkles(which='all'):
    for i, (x, z, r) in enumerate(((-0.88, 2.42, 0.058), (0.90, 2.30, 0.044), (-0.92, 1.38, 0.034))):
        star4('spark_%d' % i, (x, -0.46, z), r, M['spark'])


# ===========================================================================
#  1) FOX  小狐狸阿栗  — terracotta orange + cream muzzle, big triangle ears,
#     blush, holding a little open storybook + leaf sprout
# ===========================================================================
def build_fox(fr):
    rng = random.Random(SEED + 31)
    build_materials('fox')
    warm_lights()
    # ---- tail peeking at viewer-left ----
    C.tube('tail', [(-0.36, 0.36, 0.72), (-0.62, 0.34, 0.88), (-0.74, 0.30, 1.14), (-0.76, 0.26, 1.42), (-0.68, 0.22, 1.62)],
           [0.14, 0.22, 0.26, 0.24, 0.17], M['fur'], segs=22, steps=6, wobble=0.03, rng=rng, subsurf=1)
    e('tail_tip', (-0.69, 0.22, 1.67), (0.19, 0.20, 0.16), M['cream'], wobble=0.05, seed=41.0, segs=28, rings=16)
    # ---- body ----
    e('body', (0.0, 0.05, 0.96), (0.60, 0.50, 0.60), M['fur'], wobble=0.03, seed=11.0, segs=42, rings=24)
    e('bib', (0.0, -0.36, 1.10), (0.36, 0.26, 0.40), M['cream'], wobble=0.035, seed=12.0, segs=36, rings=20)
    # ---- head ----
    HC = (0.0, -0.02, 1.86)
    HR = (0.78, 0.66, 0.64)
    e('head', HC, HR, M['fur'], wobble=0.028, seed=13.0, segs=46, rings=28)
    # big triangular ears
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ear_cone('ear_' + tag, (sgn * 0.42, 0.0, 2.34), (sgn * 0.605, 0.0, 2.72), 0.265, M['fur'],
                 inner_mat=M['cream'], tip_mat=M['ear_dark'], thick=0.60, rng=rng)
    # cream cheek tufts + muzzle
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('cheek_' + tag, (sgn * 0.50, -0.42, 1.63), (0.32, 0.23, 0.24), M['cream'], rot=(0.0, sgn * 0.16, sgn * 0.10), wobble=0.04, seed=15.0 + sgn, segs=36, rings=20)
        ear_cone('cheekfluff_' + tag, (sgn * 0.68, -0.36, 1.62), (sgn * 0.87, -0.32, 1.56), 0.100, M['cream'], thick=0.62, rng=rng)
    e('muzzle', (0.0, -0.62, 1.69), (0.34, 0.20, 0.25), M['cream'], wobble=0.035, seed=16.0, segs=32, rings=18)
    # cream blaze up the forehead
    surface_patch('blaze', 0.0, 2.12, 0.070, 0.16, M['cream'], HC, HR, thick=0.024, lift=0.012, wobble=0.05, seed=17.0)
    face_eyes(0.31, 1.93, -0.665, s=1.10)
    face_brows(0.31, 2.175, HC, HR, w=0.100, h=0.036)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        surface_patch('blush_' + tag, sgn * 0.655, 1.730, 0.100, 0.060, M['blush'], (sgn * 0.50, -0.42, 1.63), (0.32, 0.23, 0.24),
                      thick=0.018, lift=0.010, wobble=0.08, seed=20.0 + sgn, segs=24, rings=12)
    nose_mouth(-0.79, 1.72, 1.632, s=1.0, mouth_w=0.105)
    # ---- open storybook held at chest ----
    root = C.add_empty('book_root', (0.03, -0.66, 0.94), (-0.14, 0.0, 0.0))
    C.make_slab('book_cover', 0.74, 0.48, 0.07, 0.055, M['berry'], M['berry_d'], loc=(0.0, 0.070, 0.0),
                rot=(math.pi / 2.0, 0.0, 0.0), parent=root, bevel=0.024, bevel_segs=3, n=7)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.make_slab('book_page_' + tag, 0.345, 0.44, 0.055, 0.030, M['page'], M['page'], loc=(sgn * 0.172, 0.0, 0.0),
                    rot=(math.pi / 2.0 - 0.06, 0.0, 0.0), parent=root, bevel=0.018, bevel_segs=2, n=6)
    e('book_spine', (0.0, 0.045, 0.0), (0.050, 0.055, 0.245), M['berry_d'], wobble=0.04, seed=30.0, segs=24, rings=14, parent=root)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        for k, (zz, half) in enumerate(((0.135, 0.100), (0.070, 0.090), (0.005, 0.102), (-0.060, 0.085))):
            e('book_ln_%s_%d' % (tag, k), (sgn * 0.172, -0.040, zz), (half, 0.014, 0.013), M['page_line'],
              wobble=0.05, seed=31.0 + k + sgn * 2.0, segs=16, rings=8, subsurf=0, parent=root)
    for j, (ax, az) in enumerate(((1.0, 0.0), (0.0, 1.0))):
        e('book_star_%d' % j, (0.172, -0.040, -0.128), (0.042 if j == 0 else 0.017, 0.012, 0.017 if j == 0 else 0.042),
          M['honey'], wobble=0.05, seed=33.0 + j, segs=14, rings=8, subsurf=0, parent=root)
    C.tube('book_mark', [(0.02, -0.020, -0.235), (0.035, -0.045, -0.290), (0.060, -0.062, -0.330)], [0.036, 0.034, 0.024], M['honey'], segs=10, steps=3, wobble=0.03, rng=rng, parent=root)
    # arms + paws holding the book edges
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.tube('arm_' + tag, [(sgn * 0.50, 0.0, 1.20), (sgn * 0.63, -0.28, 1.08), (sgn * 0.54, -0.58, 1.00), (sgn * 0.42, -0.68, 0.97)],
               [0.155, 0.145, 0.120, 0.100], M['fur'], segs=20, steps=6, wobble=0.03, rng=rng, subsurf=1)
        e('paw_' + tag, (sgn * 0.415, -0.70, 0.965), (0.145, 0.110, 0.140), M['fur_l'], rot=(0.10, 0.0, sgn * 0.22), wobble=0.05, seed=40.0 + sgn, segs=28, rings=16)
        for k, dz in enumerate((0.040, -0.030)):
            small('paw_ln_%s_%d' % (tag, k), (sgn * 0.40, -0.785, 0.965 + dz), (0.042, 0.016, 0.013), M['fur_d'], rot=(0.1, 0.0, sgn * 0.2), seed=42.0 + k)
    # ---- leaf sprout behind right shoulder ----
    C.tube('sprout_stem', [(0.56, 0.02, 1.28), (0.66, -0.06, 1.50), (0.74, -0.12, 1.70)], [0.040, 0.034, 0.026], M['leaf_d'], segs=12, steps=5, wobble=0.03, rng=rng, subsurf=1)
    leaf('sprout_leaf1', (0.74, -0.12, 1.70), (0.94, -0.14, 1.84), 0.165, M['leaf'], lift=0.07)
    leaf('sprout_leaf2', (0.72, -0.12, 1.66), (0.71, -0.14, 1.98), 0.130, M['leaf_l'], lift=0.06)
    sparkles()


# ===========================================================================
#  2) DEER  小鹿点点 — cream-apricot fawn, little antlers, white spots,
#     green leaf scarf + acorn
# ===========================================================================
def build_deer(fr):
    rng = random.Random(SEED + 41)
    build_materials('deer')
    warm_lights()
    e('body', (0.0, 0.05, 0.98), (0.58, 0.48, 0.58), M['fur'], wobble=0.03, seed=11.0, segs=42, rings=24)
    e('belly', (0.0, -0.33, 0.98), (0.36, 0.20, 0.40), M['cream_s'], wobble=0.035, seed=12.0, segs=36, rings=20)
    HC = (0.0, -0.02, 1.86)
    HR = (0.78, 0.66, 0.64)
    e('head', HC, HR, M['fur'], wobble=0.028, seed=13.0, segs=46, rings=28)
    # ears: leaf-shaped, flaring out
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ear_cone('ear_' + tag, (sgn * 0.66, -0.05, 2.25), (sgn * 0.99, -0.03, 2.43), 0.205, M['fur'],
                 inner_mat=M['cream'], thick=0.58, rng=rng)
    # antlers (honey wood) with two little branches each
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.tube('antler_main_' + tag, [(sgn * 0.27, 0.02, 2.43), (sgn * 0.34, 0.02, 2.56), (sgn * 0.43, 0.02, 2.66), (sgn * 0.50, 0.02, 2.72)],
               [0.052, 0.046, 0.038, 0.030, 0.020], M['antler'], segs=14, steps=6, wobble=0.03, rng=rng, subsurf=1, end_round=0.8)
        C.tube('antler_b1_' + tag, [(sgn * 0.36, 0.02, 2.58), (sgn * 0.52, 0.02, 2.60), (sgn * 0.63, 0.02, 2.56), (sgn * 0.72, 0.02, 2.50)],
               [0.034, 0.030, 0.024, 0.018, 0.012], M['antler'], segs=12, steps=5, wobble=0.03, rng=rng, subsurf=1, end_round=0.8)
        C.tube('antler_b2_' + tag, [(sgn * 0.41, 0.02, 2.65), (sgn * 0.38, 0.02, 2.72), (sgn * 0.35, 0.02, 2.79)],
               [0.032, 0.026, 0.018, 0.011], M['antler'], segs=12, steps=5, wobble=0.03, rng=rng, subsurf=1, end_round=0.8)
        small('antler_tip_' + tag, (sgn * 0.50, 0.02, 2.725), (0.030, 0.030, 0.030), M['antler_l'], seed=14.0 + sgn)
    # little leaf tucked by the left antler
    C.tube('tuck_stem', [(-0.32, -0.02, 2.42), (-0.42, -0.06, 2.50), (-0.50, -0.08, 2.57)], [0.024, 0.020, 0.014], M['leaf_d'], segs=10, steps=4, wobble=0.03, rng=rng)
    leaf('tuck_leaf1', (-0.50, -0.08, 2.56), (-0.66, -0.10, 2.66), 0.125, M['leaf'], lift=0.05)
    leaf('tuck_leaf2', (-0.48, -0.08, 2.54), (-0.40, -0.10, 2.72), 0.100, M['leaf_l'], lift=0.04)
    # muzzle + cheeks
    e('muzzle', (0.0, -0.62, 1.69), (0.34, 0.20, 0.25), M['cream'], wobble=0.035, seed=16.0, segs=32, rings=18)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('cheek_' + tag, (sgn * 0.48, -0.44, 1.66), (0.26, 0.19, 0.22), M['cream'], rot=(0.0, 0.0, sgn * 0.12), wobble=0.04, seed=15.6 + sgn, segs=32, rings=18)
    # white fawn spots on forehead
    for i, (sx, sz, sr) in enumerate(((-0.13, 2.30, 0.062), (0.16, 2.25, 0.075), (-0.40, 2.21, 0.058), (0.41, 2.15, 0.055), (0.02, 2.12, 0.048))):
        surface_patch('spot_%d' % i, sx, sz, sr, sr, M['cream'], HC, HR, thick=0.020, lift=0.014, wobble=0.07, seed=50.0 + i, segs=20, rings=12)
    face_eyes(0.31, 1.93, -0.665, s=1.10)
    face_brows(0.31, 2.165, HC, HR, w=0.098, h=0.035)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        surface_patch('blush_' + tag, sgn * 0.595, 1.725, 0.098, 0.058, M['blush'], (sgn * 0.48, -0.44, 1.66), (0.26, 0.19, 0.22),
                      thick=0.018, lift=0.010, wobble=0.08, seed=20.0 + sgn, segs=24, rings=12)
    nose_mouth(-0.79, 1.72, 1.632, s=1.0, mouth_w=0.105)
    # ---- leaf-green scarf ----
    ring = []
    for i in range(48):
        a = 2.0 * math.pi * i / 48
        ring.append((0.545 * math.cos(a), -0.02 + 0.475 * math.sin(a), 1.335 + 0.028 * math.cos(2.0 * a + 0.4)))
    C.curve_obj('scarf_ring', ring, 0.092, M['leaf'], cyclic=True, resolution=3)
    ring2 = []
    for i in range(48):
        a = 2.0 * math.pi * i / 48
        ring2.append((0.565 * math.cos(a), -0.02 + 0.495 * math.sin(a), 1.300 + 0.024 * math.cos(2.0 * a + 0.4)))
    C.curve_obj('scarf_pipe', ring2, 0.026, M['honey_l'], cyclic=True, resolution=2)
    # knot + hanging scarf tail on viewer-right
    e('scarf_knot', (0.40, -0.50, 1.31), (0.125, 0.095, 0.110), M['leaf_l'], wobble=0.05, seed=28.0, segs=26, rings=14)
    C.tube('scarf_tail', [(0.42, -0.50, 1.28), (0.48, -0.54, 1.16), (0.50, -0.55, 1.04), (0.47, -0.56, 0.94)],
           [0.100, 0.098, 0.092, 0.082], M['leaf'], segs=18, steps=6, scale=(1.0, 0.48, 1.0), wobble=0.03, rng=rng, subsurf=1, end_round=0.5)
    for k, dx in enumerate((-0.055, 0.0, 0.055)):
        C.tube('scarf_fringe_%d' % k, [(0.47 + dx, -0.555, 0.935), (0.47 + dx * 1.15, -0.555, 0.895)], [0.026, 0.020], M['honey_l'], segs=10, steps=3, wobble=0.03, rng=rng)
    C.tube('scarf_stripe', [(0.43, -0.545, 1.19), (0.49, -0.560, 1.09), (0.505, -0.565, 1.00)], [0.030, 0.028, 0.022], M['honey_l'], segs=10, steps=5, wobble=0.03, rng=rng, subsurf=1)
    # ---- arms + paws holding a little acorn ----
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.tube('arm_' + tag, [(sgn * 0.48, -0.06, 1.18), (sgn * 0.50, -0.34, 1.08), (sgn * 0.36, -0.52, 1.00), (sgn * 0.24, -0.58, 0.98)],
               [0.155, 0.145, 0.120, 0.100], M['fur'], segs=20, steps=6, wobble=0.03, rng=rng, subsurf=1)
        e('paw_' + tag, (sgn * 0.242, -0.600, 0.985), (0.128, 0.100, 0.118), M['fur_l'], rot=(0.10, 0.0, sgn * 0.22), wobble=0.05, seed=40.0 + sgn, segs=26, rings=16)
    e('acorn', (0.0, -0.635, 1.00), (0.128, 0.105, 0.150), M['chestnut_l'], wobble=0.045, seed=44.0, segs=28, rings=16)
    e('acorn_tip', (0.0, -0.635, 1.155), (0.055, 0.050, 0.062), M['chestnut'], wobble=0.05, seed=44.4, segs=20, rings=12)
    e('acorn_cap', (0.0, -0.640, 0.872), (0.132, 0.110, 0.068), M['honey_d'], wobble=0.06, seed=44.8, segs=26, rings=14)
    sparkles()


# ===========================================================================
#  3) SQUIRREL  松鼠栗栗 — orange-brown, huge curled tail with cream tip,
#     little headphones + floating music notes, hugging a chestnut
# ===========================================================================
def build_squirrel(fr):
    rng = random.Random(SEED + 51)
    build_materials('squirrel')
    warm_lights()
    # ---- big bushy tail behind right shoulder ----
    C.tube('tail', [(0.46, 0.42, 0.70), (0.76, 0.40, 0.90), (0.90, 0.36, 1.25), (0.90, 0.32, 1.66), (0.88, 0.28, 1.98), (0.84, 0.25, 2.20), (0.78, 0.23, 2.34)],
           [0.14, 0.25, 0.31, 0.33, 0.30, 0.24, 0.14], M['fur'], segs=24, steps=7, wobble=0.035, rng=rng, subsurf=1)
    C.tube('tail_stripe', [(0.50, 0.29, 0.80), (0.72, 0.27, 1.00), (0.82, 0.24, 1.30), (0.82, 0.21, 1.66), (0.80, 0.18, 1.94), (0.76, 0.16, 2.12)],
           [0.07, 0.13, 0.17, 0.18, 0.16, 0.10], M['fur_l'], segs=18, steps=7, wobble=0.04, rng=rng, subsurf=1)
    e('tail_tip', (0.79, 0.22, 2.33), (0.215, 0.205, 0.200), M['cream'], wobble=0.045, seed=41.0, segs=30, rings=18)
    # ---- body ----
    e('body', (0.0, 0.04, 0.97), (0.58, 0.49, 0.58), M['fur'], wobble=0.03, seed=11.0, segs=42, rings=24)
    e('belly', (0.0, -0.34, 0.98), (0.36, 0.20, 0.40), M['cream_s'], wobble=0.035, seed=12.0, segs=36, rings=20)
    HC = (0.0, -0.02, 1.86)
    HR = (0.78, 0.66, 0.64)
    e('head', HC, HR, M['fur'], wobble=0.028, seed=13.0, segs=46, rings=28)
    # rounded ears with tufts
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('ear_' + tag, (sgn * 0.66, 0.04, 2.40), (0.225, 0.135, 0.235), M['fur'], rot=(0.0, sgn * 0.18, 0.0), wobble=0.035, seed=14.0 + sgn, segs=32, rings=18)
        e('ear_in_' + tag, (sgn * 0.665, -0.075, 2.395), (0.150, 0.070, 0.155), M['cream'], rot=(0.05, sgn * 0.18, 0.0), wobble=0.04, seed=14.6 + sgn, segs=28, rings=16)
        C.tube('ear_tuft_' + tag, [(sgn * 0.68, 0.02, 2.56), (sgn * 0.73, 0.0, 2.66), (sgn * 0.80, -0.02, 2.72)], [0.075, 0.055, 0.022, 0.008], M['fur'], segs=12, steps=4, wobble=0.03, rng=rng, subsurf=1)
    # face
    e('muzzle', (0.0, -0.62, 1.69), (0.36, 0.20, 0.25), M['cream'], wobble=0.035, seed=16.0, segs=32, rings=18)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('cheek_' + tag, (sgn * 0.48, -0.44, 1.66), (0.27, 0.19, 0.22), M['cream'], rot=(0.0, 0.0, sgn * 0.12), wobble=0.04, seed=15.6 + sgn, segs=32, rings=18)
    face_eyes(0.31, 1.93, -0.665, s=1.08)
    face_brows(0.31, 2.16, HC, HR, w=0.100, h=0.036)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        surface_patch('blush_' + tag, sgn * 0.600, 1.725, 0.100, 0.060, M['blush'], (sgn * 0.48, -0.44, 1.66), (0.27, 0.19, 0.22),
                      thick=0.018, lift=0.010, wobble=0.08, seed=20.0 + sgn, segs=24, rings=12)
    nose_mouth(-0.79, 1.72, 1.632, s=1.0, mouth_w=0.108)
    # ---- little headphones: honey band + cups with cream pad + gold button ----
    band = [(-0.77, -0.14, 2.07), (-0.72, -0.10, 2.26), (-0.54, -0.05, 2.45), (-0.28, -0.02, 2.57), (0.0, 0.0, 2.60),
            (0.28, -0.02, 2.57), (0.54, -0.05, 2.45), (0.72, -0.10, 2.26), (0.77, -0.14, 2.07)]
    C.tube('hp_band', band, [0.060] * 9, M['honey'], segs=16, steps=6, wobble=0.02, rng=rng, subsurf=1)
    C.tube('hp_band_hi', [(-0.55, -0.08, 2.50), (-0.28, -0.055, 2.615), (0.0, -0.04, 2.645), (0.28, -0.055, 2.615), (0.55, -0.08, 2.50)],
           [0.018, 0.020, 0.020, 0.020, 0.018], M['honey_l'], segs=10, steps=5, wobble=0.02, rng=rng)
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('hp_cup_' + tag, (sgn * 0.77, -0.14, 2.07), (0.165, 0.195, 0.225), M['honey'], rot=(0.0, sgn * 0.20, 0.0), wobble=0.035, seed=24.0 + sgn, segs=32, rings=18)
        e('hp_pad_' + tag, (sgn * 0.835, -0.235, 2.07), (0.115, 0.085, 0.155), M['cream'], rot=(0.0, sgn * 0.20, 0.0), wobble=0.04, seed=24.5 + sgn, segs=26, rings=14)
        e('hp_dot_' + tag, (sgn * 0.855, -0.305, 2.07), (0.050, 0.028, 0.050), M['berry'], rot=(0.0, sgn * 0.2, 0.0), wobble=0.05, seed=25.0 + sgn, segs=20, rings=12)
    # ---- arms + paws hugging a chestnut ----
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.tube('arm_' + tag, [(sgn * 0.48, -0.06, 1.17), (sgn * 0.50, -0.34, 1.08), (sgn * 0.36, -0.52, 1.01), (sgn * 0.235, -0.58, 0.99)],
               [0.155, 0.145, 0.120, 0.100], M['fur'], segs=20, steps=6, wobble=0.03, rng=rng, subsurf=1)
        e('paw_' + tag, (sgn * 0.205, -0.615, 0.99), (0.130, 0.100, 0.120), M['fur_l'], rot=(0.10, 0.0, sgn * 0.22), wobble=0.05, seed=40.0 + sgn, segs=26, rings=16)
    e('chestnut', (0.0, -0.61, 1.01), (0.190, 0.155, 0.195), M['chestnut_l'], wobble=0.045, seed=45.0, segs=30, rings=18)
    e('chestnut_top', (0.0, -0.61, 1.125), (0.140, 0.122, 0.105), M['chestnut'], wobble=0.05, seed=45.4, segs=26, rings=14)
    e('chestnut_nub', (0.0, -0.61, 1.240), (0.054, 0.052, 0.066), M['chestnut'], wobble=0.05, seed=45.8, segs=20, rings=12)
    e('chestnut_base', (0.0, -0.605, 0.845), (0.125, 0.112, 0.062), M['cream'], wobble=0.05, seed=46.2, segs=24, rings=12)
    # ---- floating music notes (viewer-left) ----
    music_note('note_a', -0.82, 2.20, 0.95, M['note'], y=-0.46, rng=rng)
    music_note('note_b', -1.00, 1.96, 0.60, M['note'], y=-0.46, rng=rng)
    sparkles()


# ===========================================================================
#  4) BIRD  小鸟啾啾 — round honey-yellow bird, orange beak, blush, top tuft,
#     leaf sprig held in front + singing notes
# ===========================================================================
def build_bird(fr):
    rng = random.Random(SEED + 61)
    build_materials('bird')
    warm_lights()
    HC = (0.0, -0.02, 1.90)
    HR = (0.84, 0.74, 0.74)
    e('body', (0.0, 0.06, 1.02), (0.66, 0.56, 0.62), M['fur'], wobble=0.03, seed=11.0, segs=42, rings=24)
    e('belly', (0.0, -0.42, 1.10), (0.37, 0.21, 0.36), M['cream'], wobble=0.035, seed=12.0, segs=36, rings=20)
    e('head', HC, HR, M['fur'], wobble=0.028, seed=13.0, segs=46, rings=28)
    # top feather tuft
    C.tube('tuft_1', [(-0.02, -0.02, 2.54), (0.0, -0.04, 2.66), (0.05, -0.05, 2.76), (0.11, -0.05, 2.80)], [0.100, 0.082, 0.052, 0.030, 0.010], M['fur_d'], segs=16, steps=5, wobble=0.03, rng=rng, subsurf=1)
    C.tube('tuft_2', [(-0.12, -0.02, 2.52), (-0.19, -0.04, 2.63), (-0.25, -0.05, 2.70)], [0.078, 0.062, 0.036, 0.010], M['fur_d'], segs=16, steps=5, wobble=0.03, rng=rng, subsurf=1)
    C.tube('tuft_3', [(0.09, -0.02, 2.52), (0.17, -0.04, 2.62), (0.24, -0.05, 2.68)], [0.072, 0.056, 0.032, 0.009], M['fur_d'], segs=16, steps=5, wobble=0.03, rng=rng, subsurf=1)
    # wings at sides
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('wing_' + tag, (sgn * 0.70, -0.16, 1.22), (0.225, 0.285, 0.380), M['honey'], rot=(0.12, sgn * 0.44, sgn * 0.16), wobble=0.04, seed=14.0 + sgn, segs=34, rings=20)
        for k, (dz, dx) in enumerate(((-0.11, 0.015), (0.02, 0.0))):
            small('wing_ln_%s_%d' % (tag, k), (sgn * (0.865 + dx), -0.375, 1.10 + dz), (0.036, 0.028, 0.100), M['honey_d'], rot=(0.1, sgn * 0.44, 0.0), wobble=0.05, seed=14.6 + k + sgn)
    # big glossy eyes
    face_eyes(0.33, 1.98, -0.735, s=1.15)
    face_blush(0.60, 1.76, HC, HR, sx=0.115, sz=0.068)
    # orange beak (upper + lower)
    e('beak_up', (0.0, -0.83, 1.815), (0.145, 0.180, 0.105), M['beak'], rot=(0.10, 0.0, 0.0), wobble=0.04, seed=21.0, segs=30, rings=16)
    e('beak_low', (0.0, -0.80, 1.740), (0.098, 0.135, 0.058), M['beak_d'], rot=(0.05, 0.0, 0.0), wobble=0.04, seed=21.5, segs=26, rings=14)
    small('beak_hl', (-0.048, -0.985, 1.852), (0.036, 0.030, 0.022), M['cream'], rot=(0.2, 0.3, 0.0), wobble=0.05, seed=21.8)
    # ---- leaf sprig held in front of chest ----
    C.tube('sprig_stem', [(0.16, -0.70, 1.04), (0.26, -0.76, 1.24), (0.36, -0.80, 1.42), (0.42, -0.82, 1.54)], [0.040, 0.035, 0.028, 0.020], M['leaf_d'], segs=12, steps=6, wobble=0.03, rng=rng, subsurf=1)
    leaf('sprig_leaf1', (0.42, -0.82, 1.53), (0.70, -0.82, 1.62), 0.160, M['leaf'], lift=0.07)
    leaf('sprig_leaf2', (0.38, -0.82, 1.46), (0.22, -0.83, 1.66), 0.130, M['leaf_l'], lift=0.06)
    leaf('sprig_leaf3', (0.34, -0.82, 1.38), (0.54, -0.83, 1.38), 0.110, M['leaf'], lift=0.04)
    # little golden feet peeking? (hidden by bottom) — skip
    music_note('note_a', -0.80, 2.20, 0.95, M['note'], y=-0.46, rng=rng)
    music_note('note_b', -1.00, 1.96, 0.60, M['note'], y=-0.46, rng=rng)
    sparkles()


# ===========================================================================
#  5) BEAR  小熊伙伴 — honey brown, round ears, light muzzle, hugging a gold coin
# ===========================================================================
def build_bear(fr):
    rng = random.Random(SEED + 71)
    build_materials('bear')
    warm_lights()
    e('body', (0.0, 0.05, 0.96), (0.62, 0.52, 0.60), M['fur'], wobble=0.03, seed=11.0, segs=42, rings=24)
    e('belly', (0.0, -0.36, 0.98), (0.40, 0.22, 0.42), M['cream_s'], wobble=0.035, seed=12.0, segs=36, rings=20)
    HC = (0.0, -0.02, 1.84)
    HR = (0.82, 0.68, 0.66)
    e('head', HC, HR, M['fur'], wobble=0.028, seed=13.0, segs=46, rings=28)
    # round ears
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        e('ear_' + tag, (sgn * 0.62, 0.03, 2.44), (0.270, 0.160, 0.260), M['fur'], rot=(0.0, sgn * 0.20, 0.0), wobble=0.035, seed=14.0 + sgn, segs=34, rings=18)
        e('ear_in_' + tag, (sgn * 0.625, -0.085, 2.43), (0.158, 0.075, 0.152), M['cream_s'], rot=(0.05, sgn * 0.20, 0.0), wobble=0.04, seed=14.6 + sgn, segs=28, rings=16)
    # little swirl tuft on top
    C.tube('tuft', [(0.0, -0.02, 2.49), (0.05, -0.04, 2.59), (0.13, -0.05, 2.61), (0.18, -0.05, 2.55)], [0.062, 0.050, 0.038, 0.012], M['fur_l'], segs=14, steps=5, wobble=0.03, rng=rng, subsurf=1)
    # muzzle
    e('muzzle', (0.0, -0.62, 1.66), (0.42, 0.22, 0.30), M['cream'], wobble=0.035, seed=16.0, segs=34, rings=20)
    face_eyes(0.32, 1.92, -0.685, s=1.12)
    face_brows(0.32, 2.175, HC, HR, w=0.090, h=0.032)
    face_blush(0.585, 1.715, HC, HR, sx=0.112, sz=0.066)
    nose_mouth(-0.845, 1.72, 1.610, s=1.16, mouth_w=0.105)
    # ---- arms + paws hugging a gold star coin ----
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        C.tube('arm_' + tag, [(sgn * 0.54, -0.02, 1.18), (sgn * 0.60, -0.30, 1.09), (sgn * 0.48, -0.56, 1.03), (sgn * 0.29, -0.66, 1.00)],
               [0.170, 0.160, 0.135, 0.112], M['fur'], segs=20, steps=6, wobble=0.03, rng=rng, subsurf=1)
        e('paw_' + tag, (sgn * 0.262, -0.735, 1.00), (0.132, 0.108, 0.142), M['fur_l'], rot=(0.10, 0.0, sgn * 0.22), wobble=0.05, seed=40.0 + sgn, segs=28, rings=16)
        for k, dz in enumerate((0.040, -0.032)):
            small('paw_ln_%s_%d' % (tag, k), (sgn * 0.250, -0.845, 1.00 + dz), (0.044, 0.016, 0.013), M['fur_d'], rot=(0.1, 0.0, sgn * 0.2), seed=42.0 + k)
    coin_front('held', (0.0, -0.70, 1.035), 0.295, rot_z=0.06, tilt=-0.07, mark='star', seed=80.0)
    sparkles()


BUILDERS = {
    'fox': build_fox,
    'deer': build_deer,
    'squirrel': build_squirrel,
    'bird': build_bird,
    'bear': build_bear,
}


# ---------------------------------------------------------------------------
#  Blender side: scene / render / orchestration
# ---------------------------------------------------------------------------
def build_scene(fr, res, samples, name):
    C.purge_scene()
    C.configure_render(res, samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = EXPOSURE
    C.NIGHT = False
    C.TIME = 'day'
    C.apply_camera(fr)
    BUILDERS[name](fr)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    return sc


def render_to(path, res, samples):
    sc = bpy.context.scene
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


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


def run_avatar(name, mode, res, samples, tag=''):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    fr = avatar_fr()
    key = 'avatar_' + name
    if mode == 'preview':
        raw = os.path.join(PREVIEW_DIR, '_raw_%s%s.png' % (key, tag))
        post = os.path.join(PREVIEW_DIR, '_post_%s%s.png' % (key, tag))
        out = os.path.join(PREVIEW_DIR, '%s%s.png' % (key, tag))
        blend = None
    else:
        os.makedirs(RAW_DIR, exist_ok=True)
        os.makedirs(FINAL_DIR, exist_ok=True)
        os.makedirs(BLEND_DIR, exist_ok=True)
        os.makedirs(SIZES_DIR, exist_ok=True)
        raw = os.path.join(RAW_DIR, 'raw_%s.png' % key)
        post = os.path.join(RAW_DIR, 'post_%s.png' % key)
        out = os.path.join(FINAL_DIR, '%s.png' % key)
        blend = os.path.join(BLEND_DIR, 'g2_%s.blend' % key)
    t0 = time.time()
    build_scene(fr, res, samples, name)
    build_s = time.time() - t0
    if blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    t1 = time.time()
    render_to(raw, res, samples)
    render_s = time.time() - t1
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)
    t2 = time.time()
    stats, log = C.run_post(raw, post, 'fox', 'day')
    post_s = time.time() - t2
    if stats is None:
        print('POST_LOG_TAIL', log[-1200:])
    else:
        print('POST_STATS ' + json.dumps(stats, ensure_ascii=False), flush=True)
    t3 = time.time()
    cmd = [VENV_PY, SCRIPT, '--compose-avatar', post, out]
    if mode == 'final':
        cmd.append(os.path.join(SIZES_DIR, 'avatar_%s_256.png' % name))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('compose failed: %s %s' % (r.stdout[-1500:], r.stderr[-2500:]))
    print(r.stdout.strip(), flush=True)
    comp_s = time.time() - t3
    total = build_s + render_s + post_s + comp_s
    det = {'name': name, 'mode': mode, 'resolution': [res, res], 'samples': samples, 'engine': 'CYCLES', 'device': 'CPU',
           'threads': THREADS, 'view_transform': 'Standard', 'exposure': EXPOSURE, 'denoiser': 'OPENIMAGEDENOISE',
           'build_seconds': round(build_s, 2), 'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2),
           'compose_seconds': round(comp_s, 2), 'total_seconds': round(total, 2), 'raw': raw, 'post': post,
           'output': out, 'blend': blend, 'stats': stats}
    if mode == 'final':
        merge_json(os.path.join(WORK, 'timings.json'), {key: det})
        merge_json(os.path.join(WORK, 'timings_detail.json'), {key: det})
    print('DONE %s build=%.2fs render=%.2fs post=%.2fs compose=%.2fs total=%.2fs -> %s' % (key, build_s, render_s, post_s, comp_s, total, out), flush=True)
    return key, total, det


# ---------------------------------------------------------------------------
#  venv-python side: avatar badge compose + verify + sheet
# ---------------------------------------------------------------------------
def compose_avatar(post_path, out_path, sizes_path=None):
    if not HAS_BPY:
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
    mask_d = np.clip((Rd - 1.5 - r) / 1.8 + 0.5, 0.0, 1.0)
    mask_d = mask_d * mask_d * (3.0 - 2.0 * mask_d)
    a_eff = a * mask_d[..., None]
    comp = fg * a_eff + bg * (1.0 - a_eff)
    comp = np.clip(comp, 0.0, 1.0)
    r_eff = r + 1.1 * big
    alpha = np.clip((Rr - r_eff) / 1.6 + 0.5, 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[..., :3] = comp
    out[..., 3] = alpha
    out[out[..., 3] <= 0.0] = 0.0
    C._save_rgba(out, out_path)
    if sizes_path:
        im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype('uint8'), 'RGBA').resize((256, 256), Image.LANCZOS)
        im.save(sizes_path)
    ys, xs = np.where(alpha > 0.02)
    print('AVATAR_COMPOSED %s ring_R=%.1f bbox=%d,%d-%d,%d margin=%.3f' % (
        out_path, Rr, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, xs.min() / float(W)))


def verify_one(name, path=None):
    import numpy as np
    from PIL import Image
    os.makedirs(CHECK_DIR, exist_ok=True)
    p = path or os.path.join(FINAL_DIR, 'avatar_%s.png' % name)
    im = Image.open(p)
    arr = np.asarray(im.convert('RGBA')).astype(np.float32) / 255.0
    H, W = arr.shape[:2]
    a = arr[..., 3]
    rgb = arr[..., :3]
    ys, xs = np.where(a > 0.02)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    corners = [float(a[0, 0]), float(a[0, W - 1]), float(a[H - 1, 0]), float(a[H - 1, W - 1])]
    inside = a > 0.5
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    # foreground (non-cream/gold) detection: warm saturated or dark pixels in central region
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt((xx - (W - 1) / 2.0) ** 2 + (yy - (H - 1) / 2.0) ** 2)
    region = (rr < 0.84 * (W / 2.0)) & inside
    fgmask = region & ((sat > 0.34) | (lum < 0.52))
    fys, fxs = np.where(fgmask)
    fg_over_frac = float(((lum > 0.97) & fgmask).sum() / max(1, int(fgmask.sum())))
    over_099_frac = float((lum[inside] > 0.99).mean())
    disc_mask = region & ~fgmask
    bg_over_frac = float(((lum > 0.97) & disc_mask).sum() / max(1, int(disc_mask.sum())))
    st = {
        'file': p, 'size': [W, H], 'mode': im.mode, 'rgba': (im.mode == 'RGBA'),
        'alpha_min': round(float(a.min()), 4), 'alpha_max': round(float(a.max()), 4),
        'corner_alpha': [round(c, 4) for c in corners],
        'bbox': [x0, y0, x1 + 1, y1 + 1],
        'margin_left': round(x0 / W, 4), 'margin_right': round((W - 1 - x1) / W, 4),
        'margin_top': round(y0 / H, 4), 'margin_bottom': round((H - 1 - y1) / H, 4),
        'transparent_frac': round(float((a < 0.02).mean()), 4),
        'opaque_frac': round(float((a > 0.98).mean()), 4),
        'mean_lum_inside': round(float(lum[inside].mean()), 3),
        'p05_lum_inside': round(float(np.percentile(lum[inside], 5)), 3),
        'p95_lum_inside': round(float(np.percentile(lum[inside], 95)), 3),
        'max_lum_inside': round(float(lum[inside].max()), 3),
        'overexposed_frac_lum_gt_0_97': round(float((lum[inside] > 0.97).mean()), 4),
        'fg_overexposed_frac_gt_0_97': round(fg_over_frac, 4),
        'over_0_99_frac_inside': round(over_099_frac, 4),
        'cream_bg_over_0_97_frac': round(bg_over_frac, 4),
        'fg_bbox': [int(fxs.min()), int(fys.min()), int(fxs.max()) + 1, int(fys.max()) + 1] if len(fxs) else None,
        'fg_height_frac': round(float((fys.max() - fys.min() + 1) / H), 4) if len(fys) else 0.0,
        'fg_width_frac': round(float((fxs.max() - fxs.min() + 1) / W), 4) if len(fxs) else 0.0,
        'fg_cover_frac_of_disc': round(float(fgmask.sum() / max(1, region.sum())), 4),
    }
    s256 = os.path.join(SIZES_DIR, 'avatar_%s_256.png' % name)
    if os.path.exists(s256):
        im2 = Image.open(s256)
        st['size_256'] = list(im2.size)
        st['size_256_mode'] = im2.mode
        a2 = np.asarray(im2.convert('RGBA'))[..., 3]
        st['size_256_corner_alpha'] = [int(a2[0, 0]), int(a2[0, -1]), int(a2[-1, 0]), int(a2[-1, -1])]
    st['checks'] = {
        'size_512': (W == 512 and H == 512),
        'rgba': im.mode == 'RGBA',
        'corners_transparent': all(c < 0.02 for c in corners),
        'margin_4_to_7pct': (0.038 <= x0 / W <= 0.075 and 0.038 <= (W - 1 - x1) / W <= 0.075),
        'not_overexposed': (fg_over_frac < 0.04 and over_099_frac < 0.02),
        'subject_readable': st['fg_height_frac'] >= 0.45 and st['fg_width_frac'] >= 0.45,
        'size_256_ok': (st.get('size_256') == [256, 256] and st.get('size_256_mode') == 'RGBA'),
    }
    st['all_pass'] = all(st['checks'].values())
    fp = os.path.join(CHECK_DIR, 'avatar_%s_raw.json' % name)
    json.dump(st, open(fp, 'w'), indent=1, ensure_ascii=False)
    return st


def verify_all():
    res = {}
    for n in NAMES:
        p = os.path.join(FINAL_DIR, 'avatar_%s.png' % n)
        if os.path.exists(p):
            st = verify_one(n, p)
            res[n] = st
            print('VERIFY %s all_pass=%s checks=%s fg_h=%.3f fg_w=%.3f max_lum=%.3f fg_over=%.4f over99=%.4f bg_over=%.4f' % (
                n, st['all_pass'], st['checks'], st['fg_height_frac'], st['fg_width_frac'], st['max_lum_inside'],
                st['fg_overexposed_frac_gt_0_97'], st['over_0_99_frac_inside'], st['cream_bg_over_0_97_frac']), flush=True)
    json.dump(res, open(os.path.join(WORK, 'verify.json'), 'w'), indent=1, ensure_ascii=False)
    ok = all(v['all_pass'] for v in res.values())
    print('VERIFY_ALL n=%d all_pass=%s' % (len(res), ok), flush=True)
    return res


def make_sheet():
    from PIL import Image, ImageDraw
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    cell = 300
    pad = 16
    cols = 5
    W = cols * cell + (cols + 1) * pad
    HH = cell + 2 * pad + 26
    sheet = Image.new('RGB', (W, HH), (248, 239, 224))
    dr = ImageDraw.Draw(sheet)
    for i, n in enumerate(NAMES):
        p = os.path.join(FINAL_DIR, 'avatar_%s.png' % n)
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGBA').resize((cell, cell), Image.LANCZOS)
        x = pad + i * (cell + pad)
        y = pad + 22
        sheet.paste(im, (x, y), im)
        dr.text((x + 8, 6), 'avatar_%s' % n, fill=(90, 62, 38))
    outp = os.path.join(PREVIEW_DIR, 'contact_sheet.png')
    sheet.save(outp)
    print('SHEET ' + outp)
    # small-row readability sheet: 96 and 64 px
    row = Image.new('RGB', (cols * (96 + 14) + 14, 96 + 28), (248, 239, 224))
    for i, n in enumerate(NAMES):
        p = os.path.join(FINAL_DIR, 'avatar_%s.png' % n)
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGBA').resize((96, 96), Image.LANCZOS)
        row.paste(im, (14 + i * 110, 14), im)
    row.save(os.path.join(PREVIEW_DIR, 'contact_sheet_96.png'))
    print('SHEET_SMALL ' + os.path.join(PREVIEW_DIR, 'contact_sheet_96.png'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='final', choices=['preview', 'final'])
    ap.add_argument('--which', default='all')
    ap.add_argument('--res', type=int, default=512)
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--tag', default='')
    ap.add_argument('--compose-avatar', nargs='+', default=None)
    ap.add_argument('--verify-all', action='store_true')
    ap.add_argument('--verify-one', default=None)
    ap.add_argument('--sheet', action='store_true')
    if '--' in sys.argv:
        args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    else:
        args = ap.parse_args()
    if args.compose_avatar:
        compose_avatar(*args.compose_avatar)
        return
    if args.verify_all:
        verify_all()
        return
    if args.verify_one:
        st = verify_one(args.verify_one)
        print(json.dumps(st, ensure_ascii=False))
        return
    if args.sheet:
        make_sheet()
        return
    if not HAS_BPY:
        raise SystemExit('blender python required for render')
    which = NAMES if args.which in ('all', '') else [w.strip() for w in args.which.split(',') if w.strip()]
    for w in which:
        if w not in BUILDERS:
            raise SystemExit('unknown avatar %r' % w)
    for w in which:
        run_avatar(w, args.mode, args.res, args.samples, args.tag)
    if args.mode == 'final':
        try:
            subprocess.run([VENV_PY, SCRIPT, '--verify-all'], check=False)
            subprocess.run([VENV_PY, SCRIPT, '--sheet'], check=False)
        except Exception as ex:
            print('POST_VERIFY_NOTE', ex)


if __name__ == '__main__':
    main()
