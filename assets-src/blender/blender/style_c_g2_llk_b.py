#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_g2_llk_b.py -- G2 Batch 2 B: LLK tiles 09-16 (Style C watercolor 3D fruit-toys).

Tiles (strict order):
  09 peach      10 pineapple   11 coconut    12 banana
  13 chestnut   14 mushroom    15 little fish 16 butterfly

One shared camera / light rig for all 8 (soft key upper-left, fill right, warm rim back-right,
day-neutral world), one shared post config (C.postprocess(..., 'fox', 'day')). 512x512 RGBA
transparent PNG + 160px downsample + g2_llk_tile_NN.blend + timings/selfcheck.

Usage (Blender, Cycles CPU):
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_llk_b.py -- \
      --only 09-16 --preview --res 256 --samples 20 --tag _v1 --refit
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_llk_b.py -- \
      --only 09-16 --res 512 --samples 60
  /home/ai_infra/venv/bin/python /root/game-art/blender/style_c_g2_llk_b.py --selfcheck
Only writes under /root/game-art/{blender,out/final/c_watercolor/llk,out/final/c_watercolor/sizes/llk,
out/blend,work/g2_llk_b}.
"""
import sys
import os
import json
import math
import time
import random
import argparse
import shutil
import subprocess

ROOT = "/root/game-art"
WORK = os.path.join(ROOT, "work/g2_llk_b")
PREVIEW_DIR = os.path.join(WORK, "preview")
RAW_DIR = os.path.join(WORK, "raw")
CHECK_DIR = os.path.join(WORK, "check")
FINAL_DIR = os.path.join(ROOT, "out/final/c_watercolor/llk")
SIZES_DIR = os.path.join(ROOT, "out/final/c_watercolor/sizes/llk")
BLEND_DIR = os.path.join(ROOT, "out/blend")
FRAMES_JSON = os.path.join(WORK, "frames.json")
THREADS = 8
SEED = 20261218
TARGET_SPAN = 0.766       # raw subject max span; post fringe adds ~0.4-0.8% -> final 0.77-0.78
POST_SUBJECT = "fox"
POST_TIME = "day"

sys.path.insert(0, os.path.join(ROOT, "blender"))
try:
    import style_c_watercolor as C
except Exception:
    import style_c as C

try:
    import bpy
    from mathutils import Vector, Quaternion, Euler, Matrix
    from mathutils import noise as mnoise
    HAS_BPY = True
except Exception:
    HAS_BPY = False

PI = math.pi
TILES = [9, 10, 11, 12, 13, 14, 15, 16]
TILE_NAME = {n: "llk_tile_%02d" % n for n in TILES}
BUILDERS = {}
TITLES = {9: "peach", 10: "pineapple", 11: "coconut", 12: "banana",
          13: "chestnut", 14: "mushroom", 15: "fish", 16: "butterfly"}


def log(*a):
    print(*a, flush=True)


def reg(num):
    def deco(fn):
        BUILDERS[num] = fn
        return fn
    return deco


# ============================================================================
#  Shared material + geometry helpers
# ============================================================================
def W(name, base, dark, light, edge, **kw):
    """wc_mat with tile-friendly defaults (slightly saturated, soft emission lift)."""
    d = dict(rough=0.60, spec=0.20, mottle_scale=2.8, mottle_detail=3.8, warp=0.70,
             grain=0.24, grain_scale=7.0, edge_fac=0.58, edge_blend=0.44, edge_lo=0.44, edge_hi=0.96,
             bump=0.09, bump_scale=32.0, bump_dist=0.011, emission=0.20)
    d.update(kw)
    return C.wc_mat(name, base, dark, light, edge, **d)


def shadow_mat(name):
    return W(name, "#9A7B5C", "#7C6046", "#B89A78", "#6A5038", rough=0.96, spec=0.03,
             mottle_scale=3.4, mottle_detail=2.2, edge_fac=0.30, bump=0.0, grain=0.14, emission=0.10)


def flat_quat(zdir, normal=(0.0, -1.0, 0.42)):
    """Local Z -> zdir, local Y -> camera-ish normal, local X -> in-plane width."""
    z = Vector(zdir).normalized()
    n = Vector(normal).normalized()
    y = n - z * n.dot(z)
    if y.length < 1e-5:
        n = Vector((1.0, 0.0, 0.0))
        y = n - z * n.dot(z)
    y.normalize()
    x = y.cross(z)
    M = Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))
    return M.to_quaternion()


def oriented(name, loc, scale, mat, zdir, normal=(0.0, -1.0, 0.42), parent=None,
             wobble=0.07, seed=0.0, segs=24, rings=14, subsurf=1):
    """Ellipsoid with local Z along zdir and local Y along `normal`; scale=(width, thick, half_len)."""
    return C.ellipsoid(name, loc, scale, mat, quat=flat_quat(zdir, normal), parent=parent,
                       wobble=wobble, seed=seed, segs=segs, rings=rings, subsurf=subsurf)


def decal(name, loc, long_dir, outward, w, h, mat, thick=0.030, parent=None, wobble=0.035, seed=0.0,
          segs=22, rings=12):
    """Painted patch / glint / dot hugging a surface: local Z=long_dir, Y=outward; scale=(w, thick, h)."""
    return C.ellipsoid(name, loc, (w, thick, h), mat, quat=flat_quat(long_dir, outward), parent=parent,
                       wobble=wobble, seed=seed, segs=segs, rings=rings)


def leaf_blade(name, base, tip, width, mat, thick=0.045, parent=None, normal=(0.0, -1.0, 0.48),
               wobble=0.09, seed=0.0, segs=24, rings=12, subsurf=1):
    b = Vector(base)
    t = Vector(tip)
    d = t - b
    mid = (b + t) * 0.5
    return C.ellipsoid(name, tuple(mid), (width, thick, d.length * 0.52), mat,
                       quat=flat_quat(d, normal), parent=parent, wobble=wobble, seed=seed,
                       segs=segs, rings=rings, subsurf=subsurf)


def shadow_disc(name, x, y, rx, ry, mat, z=0.02, rz=0.0, seed=1.0, parent=None):
    return C.ellipsoid(name, (x, y, z), (rx, ry, 0.024), mat, rot=(0.0, 0.0, rz), parent=parent,
                       wobble=0.10, seed=seed, segs=40, rings=12, subsurf=1)


def tangent_basis(n):
    n = Vector(n).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(n).normalized()
    v = n.cross(u).normalized()
    return u, v


def lerp_list(vals, t):
    x = t * (len(vals) - 1)
    i = min(int(x), len(vals) - 2)
    f = x - i
    return vals[i] * (1.0 - f) + vals[i + 1] * f


# ============================================================================
#  Shared camera + light rig  (key upper-left, fill right, warm rim back-right)
# ============================================================================
CAM0 = dict(target=(0.0, 0.0, 1.05), offset=(0.035, -1.0, 0.44), ortho=3.10, dist=12.0)


def make_frame():
    sp = CAM0
    off = Vector(sp["offset"]).normalized()
    target = Vector(sp["target"])
    loc = target + off * sp["dist"]
    q = (-off).to_track_quat("-Z", "Y")
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=sp["ortho"], dist=sp["dist"],
                target=list(target), offset=list(sp["offset"]))


def tile_lights():
    C.set_world("#FFF4E6", 0.46)
    C.area_light("key_sun", (-4.6, -5.4, 7.6), (0.0, 0.0, 1.0), 440, "#FFF1DE", size=7.5)
    C.area_light("fill_soft", (5.4, -4.8, 4.2), (0.0, 0.0, 1.0), 155, "#FFF8EE", size=8.0)
    C.area_light("rim_warm", (2.2, 5.4, 6.4), (0.0, 0.0, 1.2), 205, "#FFE8C4", size=6.5)
    C.area_light("top_air", (0.2, -0.8, 9.2), (0.0, 0.0, 0.9), 88, "#FFF4E8", size=7.5)


# ============================================================================
#  09  PEACH  -- pink-orange / cream peach with cleft, seam, leaves + blossom
# ============================================================================
@reg(9)
def build_peach():
    rng = random.Random(SEED + 109)
    root = C.add_empty("peach_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    body = W("peach_body", "#F79B74", "#E16658", "#FFD2AC", "#BC4C42", rough=0.56, spec=0.22,
             mottle_scale=2.2, mottle_detail=3.6, edge_fac=0.62, edge_blend=0.42, edge_lo=0.42,
             edge_hi=0.95, point_fac=0.14, bump=0.07, grain=0.18, emission=0.23)
    blush = W("peach_blush", "#F47C7C", "#DD5866", "#FBA9A0", "#B8404E", rough=0.58, spec=0.20,
              mottle_scale=3.0, edge_fac=0.50, bump=0.06, grain=0.16, emission=0.25)
    seam = W("peach_seam", "#D2605A", "#AE4246", "#EE8A7C", "#8C3336", rough=0.70, spec=0.12,
             mottle_scale=4.0, edge_fac=0.40, bump=0.04, grain=0.12, emission=0.18)
    leaf = W("peach_leaf", "#5CA35E", "#3A7E4A", "#9ACC72", "#2C663C", rough=0.60, spec=0.22,
             mottle_scale=3.6, edge_fac=0.52, bump=0.07, grain=0.18, emission=0.21)
    leaf_hi = W("peach_leaf_hi", "#82BC68", "#559654", "#C2DE8A", "#3E7A42", rough=0.60, spec=0.22,
                mottle_scale=3.6, edge_fac=0.50, bump=0.07, grain=0.16, emission=0.22)
    stem_m = W("peach_stem", "#8C5C36", "#6A4024", "#B4804E", "#4E2E18", rough=0.66, spec=0.16,
               mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.14, emission=0.18)
    petal = W("peach_petal", "#FFD3DA", "#F4A6B6", "#FFF2F3", "#E08A9C", rough=0.62, spec=0.18,
              emission=0.30, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.12)
    honey = W("peach_honey", "#F8C552", "#E0A034", "#FFE494", "#BE7E22", rough=0.56, spec=0.22,
              emission=0.30, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10)
    glint_m = C.emission_mat("peach_glint", "#FFF3DE", 1.10)

    # two rounded lobes + soft filler -> heart-ish top notch / front cleft
    for tag, cx in (("L", -0.30), ("R", 0.30)):
        C.ellipsoid("peach_lobe_" + tag, (cx, 0.02, 1.03), (0.90, 0.92, 0.98), body, wobble=0.030,
                    seed=rng.uniform(0, 20), subsurf=1, segs=38, rings=22, parent=root)
    C.ellipsoid("peach_core", (0.0, 0.14, 0.99), (0.84, 0.84, 0.93), body, wobble=0.025,
                seed=rng.uniform(0, 20), subsurf=1, segs=34, rings=20, parent=root)

    # rosy blush: soft bump-cap intersecting the left shoulder (hugs the surface, no floating plate)
    out = Vector((-0.45, -0.80, 0.40)).normalized()
    p = Vector((-0.30, 0.02, 1.03)) + out * 0.34
    C.ellipsoid("peach_blush", tuple(p), (0.63, 0.63, 0.60), blush, wobble=0.045, seed=3.2, subsurf=1,
                segs=34, rings=20, parent=root)
    # second small blush bump near lower-right
    out2 = Vector((0.48, -0.78, -0.24)).normalized()
    p2 = Vector((0.30, 0.02, 1.03)) + out2 * 0.46
    C.ellipsoid("peach_blush2", tuple(p2), (0.50, 0.50, 0.48), blush, wobble=0.045, seed=8.4, subsurf=1,
                segs=28, rings=16, parent=root)

    # painted cleft seam running down the front between the lobes
    seam_pts = [(0.0, -0.27, 1.955), (0.012, -0.33, 1.90), (0.02, -0.56, 1.74), (0.03, -0.745, 1.50),
                (0.036, -0.84, 1.25), (0.04, -0.868, 1.00), (0.042, -0.828, 0.75), (0.046, -0.71, 0.50),
                (0.05, -0.49, 0.27), (0.05, -0.34, 0.18)]
    C.curve_obj("peach_seam", C.catmull_rom(seam_pts, 5), 0.040, seam, parent=root, resolution=2)

    # stem
    C.tube("peach_stem", [(0.0, 0.04, 1.93), (0.03, 0.08, 2.11), (0.10, 0.12, 2.25), (0.17, 0.14, 2.29)],
           [0.105, 0.085, 0.066, 0.052], stem_m, segs=12, steps=6, parent=root, wobble=0.04, rng=rng)

    # leaves: one long right leaf, one left-up leaf, one small back leaf
    leaf_blade("peach_leaf_a", (0.10, 0.12, 2.17), (1.28, 0.20, 2.44), 0.225, leaf, thick=0.050,
               parent=root, normal=(0.0, -1.0, 0.52), wobble=0.09, seed=rng.uniform(0, 20))
    C.curve_obj("peach_vein_a", C.catmull_rom([(0.16, 0.07, 2.215), (0.66, 0.08, 2.335), (1.22, 0.13, 2.41)], 6),
                0.020, leaf_hi, parent=root, resolution=2)
    leaf_blade("peach_leaf_b", (0.02, 0.12, 2.15), (-0.66, 0.14, 2.50), 0.185, leaf_hi, thick=0.045,
               parent=root, normal=(0.0, -1.0, 0.52), wobble=0.09, seed=rng.uniform(0, 20))
    C.curve_obj("peach_vein_b", C.catmull_rom([(-0.02, 0.075, 2.18), (-0.32, 0.085, 2.33), (-0.62, 0.10, 2.46)], 6),
                0.017, leaf, parent=root, resolution=2)
    leaf_blade("peach_leaf_c", (0.14, 0.22, 2.14), (0.60, 0.34, 2.48), 0.165, leaf, thick=0.042,
               parent=root, normal=(0.0, -1.0, 0.45), wobble=0.09, seed=rng.uniform(0, 20))

    # little peach blossom sitting on the right shoulder
    bn = Vector((0.34, -0.50, 0.80)).normalized()
    bc = Vector((0.30, 0.02, 1.03)) + Vector((bn.x * 0.90, bn.y * 0.92, bn.z * 0.98)) + bn * 0.035
    u, v = tangent_basis(bn)
    for k in range(5):
        a = 2 * PI * k / 5 + 0.25
        d = (u * math.cos(a) + v * math.sin(a)).normalized()
        C.ellipsoid("peach_bl_petal_%d" % k, tuple(bc + d * 0.125 + bn * 0.012), (0.080, 0.030, 0.125), petal,
                    quat=flat_quat(d, bn), wobble=0.06, seed=rng.uniform(0, 20), segs=18, rings=10, parent=root)
    C.ellipsoid("peach_bl_center", tuple(bc + bn * 0.055), (0.070, 0.070, 0.050), honey,
                quat=bn.to_track_quat("Z", "Y"), wobble=0.06, seed=1.7, segs=16, rings=10, parent=root)

    # painted glints (upper-left key side)
    gl = Vector((-0.32, -0.72, 0.61)).normalized()
    gp = Vector((-0.30, 0.02, 1.03)) + Vector((gl.x * 0.90, gl.y * 0.92, gl.z * 0.98)) + gl * 0.016
    decal("peach_glint_a", tuple(gp), (0.55, 0.16, 0.82), tuple(gl), 0.070, 0.215, glint_m, thick=0.030,
          parent=root, wobble=0.05, seed=1.3)
    gl2 = Vector((-0.46, -0.74, 0.44)).normalized()
    gp2 = Vector((-0.30, 0.02, 1.03)) + Vector((gl2.x * 0.90, gl2.y * 0.92, gl2.z * 0.98)) + gl2 * 0.016
    decal("peach_glint_b", tuple(gp2), (0.55, 0.16, 0.82), tuple(gl2), 0.042, 0.070, glint_m, thick=0.026,
          parent=root, wobble=0.05, seed=2.6)

    # soft contact shadow (falls slightly front-right of the key light)
    shadow_disc("peach_shadow", 0.07, 0.02, 0.88, 0.40, shadow_mat("peach_shadow_m"), z=0.02, seed=2.2)


# ============================================================================
#  10  PINEAPPLE -- golden oval with diamond hatch + green crown
# ============================================================================
@reg(10)
def build_pineapple():
    rng = random.Random(SEED + 210)
    root = C.add_empty("pine_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    a, b, c, zc = 1.05, 0.98, 0.93, 0.96
    body = W("pine_body", "#F5BE4C", "#DE952E", "#FFE38C", "#B87820", rough=0.50, spec=0.26,
             mottle_scale=2.4, mottle_detail=3.8, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
             edge_hi=0.95, point_fac=0.12, bump=0.08, bump_scale=30.0, grain=0.20, emission=0.24)
    groove = W("pine_groove", "#C67F2A", "#A25F1C", "#E7A94C", "#7E4A14", rough=0.62, spec=0.16,
               mottle_scale=4.0, edge_fac=0.44, bump=0.04, grain=0.14, emission=0.18)
    leaf_d = W("pine_leaf_d", "#4C9A56", "#347A48", "#82BE68", "#276240", rough=0.58, spec=0.24,
               mottle_scale=3.4, edge_fac=0.54, bump=0.07, grain=0.18, emission=0.21)
    leaf_l = W("pine_leaf_l", "#74B65E", "#4F9150", "#B4D97C", "#3A763C", rough=0.58, spec=0.24,
               mottle_scale=3.4, edge_fac=0.52, bump=0.07, grain=0.16, emission=0.22)
    leaf_h = W("pine_leaf_h", "#A4CE6E", "#73AD58", "#D6EB9E", "#538A3E", rough=0.58, spec=0.22,
               mottle_scale=3.6, edge_fac=0.48, bump=0.06, grain=0.14, emission=0.24)
    glint_m = C.emission_mat("pine_glint", "#FFF5DA", 1.10)

    C.ellipsoid("pine_body", (0.0, 0.0, zc), (a, b, c), body, wobble=0.022, seed=rng.uniform(0, 20),
                subsurf=1, segs=44, rings=28, parent=root)

    # crosshatch engraving: two diagonal families of wobbly grooves hugging the spheroid
    def surf(u, v, k=1.007):
        return (a * k * math.cos(v) * math.sin(u), -b * k * math.cos(v) * math.cos(u), zc + c * k * math.sin(v))

    def visible(u, v):
        return abs(u) <= 1.50 and -1.04 <= v <= 1.10

    for fam, sgn in (("a", 1.0), ("b", -1.0)):
        u0 = -2.52
        li = 0
        while u0 <= 2.52:
            pts = []
            for j in range(33):
                v = -1.04 + 2.14 * j / 32.0
                u = u0 + sgn * 0.94 * v
                if visible(u, v):
                    pts.append(surf(u, v))
            if len(pts) >= 4:
                C.curve_obj("pine_hatch_%s_%02d" % (fam, li), pts, 0.026, groove, parent=root, resolution=2)
                li += 1
            u0 += 0.475
    # little raised "eyes" at a few diamond centres (front face)
    for i, (u, v) in enumerate(((-0.23, -0.52), (0.24, -0.52), (0.0, 0.02), (-0.48, 0.02), (0.48, 0.02),
                                (-0.23, 0.56), (0.24, 0.56), (0.0, -0.98), (0.0, 1.02))):
        p = surf(u, v, 1.012)
        out = Vector((p[0] / (a * a), p[1] / (b * b), (p[2] - zc) / (c * c))).normalized()
        C.ellipsoid("pine_stud_%d" % i, tuple(Vector(p) + out * 0.012), (0.070, 0.060, 0.036), groove,
                    quat=out.to_track_quat("Z", "Y"), wobble=0.08, seed=rng.uniform(0, 20), segs=16, rings=8,
                    parent=root)

    # crown base + leaves
    C.ellipsoid("pine_crownbase", (0.0, 0.0, 1.90), (0.46, 0.43, 0.15), leaf_d, wobble=0.05,
                seed=rng.uniform(0, 20), subsurf=1, segs=26, rings=12, parent=root)
    crown = [
        # (az_deg, tilt, length, mat, base_r)
        (270, 0.46, 0.58, leaf_d, 0.10), (243, 0.62, 0.56, leaf_l, 0.13), (297, 0.62, 0.56, leaf_l, 0.13),
        (216, 0.84, 0.54, leaf_d, 0.14), (324, 0.84, 0.54, leaf_d, 0.14), (192, 1.00, 0.50, leaf_l, 0.15),
        (348, 1.00, 0.50, leaf_l, 0.15), (90, 0.30, 0.58, leaf_l, 0.10), (62, 0.60, 0.56, leaf_d, 0.13),
        (118, 0.60, 0.56, leaf_d, 0.13), (34, 0.86, 0.52, leaf_l, 0.14), (146, 0.86, 0.52, leaf_l, 0.14),
        (270, 0.18, 0.64, leaf_h, 0.05), (90, 0.12, 0.60, leaf_h, 0.05),
    ]
    for k, (azd, tilt, L, mat, br) in enumerate(crown):
        az = math.radians(azd)
        dx = math.sin(tilt) * math.cos(az)
        dy = math.sin(tilt) * math.sin(az)
        dz = math.cos(tilt)
        base = Vector((br * math.cos(az), br * math.sin(az), 1.90 + 0.06 * (k % 3)))
        d = Vector((dx, dy, dz)).normalized()
        cen = base + d * (L * 0.52)
        oriented("pine_crown_%02d" % k, tuple(cen), (0.155, 0.062, L * 0.58), mat, d,
                 normal=(0.0, -1.0, 0.45), parent=root, wobble=0.07, seed=rng.uniform(0, 20), segs=20, rings=12)
    # a couple of bright vein strokes on the front leaves
    for k, (azd, tilt, L) in enumerate(((270, 0.46, 0.82), (243, 0.62, 0.78), (297, 0.62, 0.78))):
        az = math.radians(azd)
        d = Vector((math.sin(tilt) * math.cos(az), math.sin(tilt) * math.sin(az), math.cos(tilt))).normalized()
        base = Vector((0.11 * math.cos(az), 0.11 * math.sin(az) - 0.055, 1.96))
        C.curve_obj("pine_vein_%d" % k, [tuple(base + d * 0.10), tuple(base + d * 0.34), tuple(base + d * L * 0.86)],
                    0.018, leaf_h, parent=root, resolution=1)

    # glints on upper-left shoulder
    for tag, (u, v, w, h) in (("a", (-0.55, 0.62, 0.075, 0.24)), ("b", (-0.34, 0.42, 0.042, 0.075))):
        p = Vector(surf(u, v, 1.010))
        out = Vector((p.x / (a * a), p.y / (b * b), (p.z - zc) / (c * c))).normalized()
        decal("pine_glint_" + tag, tuple(p + out * 0.014), (-0.20, 0.30, 0.93), tuple(out), w, h, glint_m,
              thick=0.030, parent=root, wobble=0.05, seed=rng.uniform(0, 10))

    shadow_disc("pine_shadow", 0.07, 0.02, 0.84, 0.37, shadow_mat("pine_shadow_m"), z=0.02, seed=3.4)


# ============================================================================
#  11  COCONUT -- whole brown nut + halved coconut with white flesh + striped straw + leaf
# ============================================================================
@reg(11)
def build_coconut():
    rng = random.Random(SEED + 311)
    root = C.add_empty("coco_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    shell = W("coco_shell", "#A8643C", "#744226", "#D09260", "#542E1A", rough=0.52, spec=0.24,
              mottle_scale=2.8, mottle_detail=4.0, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
              edge_hi=0.95, point_fac=0.12, bump=0.14, bump_scale=34.0, grain=0.40, emission=0.20)
    shell_l = W("coco_shell_l", "#BE7A4C", "#8A522E", "#E2AA74", "#663A20", rough=0.52, spec=0.24,
                mottle_scale=2.8, mottle_detail=4.0, edge_fac=0.60, edge_blend=0.44, edge_lo=0.42,
                edge_hi=0.95, point_fac=0.10, bump=0.14, bump_scale=34.0, grain=0.40, emission=0.22)
    eye_m = W("coco_eye", "#5E3520", "#3C1F12", "#8A5634", "#2E170C", rough=0.6, spec=0.18,
              emission=0.12, mottle_scale=4.0, edge_fac=0.4, bump=0.05, grain=0.12)
    flesh = W("coco_flesh", "#FCF4E2", "#EAD9B8", "#FFFEF8", "#CDB48C", rough=0.52, spec=0.26,
              mottle_scale=2.6, mottle_detail=3.4, edge_fac=0.46, edge_blend=0.42, edge_lo=0.46,
              edge_hi=0.97, bump=0.06, bump_scale=30.0, grain=0.12, emission=0.26)
    cream = W("coco_cream", "#F8E8C8", "#E8D2A6", "#FFF8E6", "#C8AA78", rough=0.56, spec=0.22,
              mottle_scale=3.0, edge_fac=0.46, bump=0.06, grain=0.12, emission=0.26)
    straw = W("coco_straw", "#F06F62", "#D24C4C", "#FFA08C", "#B03A3E", rough=0.42, spec=0.32,
              mottle_scale=3.4, edge_fac=0.54, edge_blend=0.44, bump=0.05, grain=0.12, emission=0.26)
    band = W("coco_band", "#FFF4E0", "#EFD9B6", "#FFFDF6", "#CFB386", rough=0.46, spec=0.28,
             mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.08, emission=0.30)
    leaf = W("coco_leaf", "#5BA35F", "#3A7E4C", "#9ACC74", "#2C663E", rough=0.60, spec=0.22,
             mottle_scale=3.6, edge_fac=0.52, bump=0.07, grain=0.18, emission=0.21)
    leaf_hi = W("coco_leaf_hi", "#82BC68", "#559654", "#C2DE8A", "#3E7A42", rough=0.60, spec=0.22,
                mottle_scale=3.6, edge_fac=0.50, bump=0.07, grain=0.16, emission=0.22)
    glint_m = C.emission_mat("coco_glint", "#FFF9EA", 1.15)
    sh_m = shadow_mat("coco_shadow_m")

    # ---- whole brown coconut at back-left --------------------------------
    wc = Vector((-0.72, 0.42, 0.60))
    wr = (0.62, 0.58, 0.60)
    C.ellipsoid("coco_whole", tuple(wc), wr, shell_l, wobble=0.040, seed=rng.uniform(0, 20), subsurf=1,
                segs=36, rings=22, parent=root)
    for k, d in enumerate(((-0.56, -0.62, 0.55), (-0.16, -0.68, 0.72), (-0.78, -0.42, 0.46))):
        dv = Vector(d).normalized()
        pp = wc + Vector((dv.x * wr[0], dv.y * wr[1], dv.z * wr[2])) * 0.985
        C.ellipsoid("coco_eye_%d" % k, tuple(pp), (0.082, 0.090, 0.034), eye_m, quat=dv.to_track_quat("Z", "Y"),
                    wobble=0.08, seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
    # fibrous streaks on the whole coconut
    for k, (azd, off) in enumerate(((-112.0, 0.0), (-96.0, 0.0), (-128.0, 0.0))):
        az = math.radians(azd)
        pts = []
        for j in range(9):
            el = -0.85 + 1.75 * j / 8.0
            dx = math.cos(el) * math.cos(az + 0.10 * math.sin(j * 1.1 + k))
            dy = math.cos(el) * math.sin(az + 0.10 * math.sin(j * 1.1 + k))
            dz = math.sin(el)
            pts.append(tuple(wc + Vector((dx * wr[0], dy * wr[1], dz * wr[2])) * 1.008))
        C.curve_obj("coco_fiber_%d" % k, pts, 0.026, shell, parent=root, resolution=2)

    # ---- leaves behind the whole nut ------------------------------------
    leaf_blade("coco_leaf_a", (-0.82, 0.44, 1.04), (-1.38, 0.34, 1.78), 0.170, leaf, thick=0.048,
               parent=root, normal=(0.0, -1.0, 0.46), wobble=0.09, seed=rng.uniform(0, 20))
    C.curve_obj("coco_vein_a", C.catmull_rom([(-0.86, 0.395, 1.08), (-1.10, 0.385, 1.40), (-1.34, 0.35, 1.74)], 6),
                0.018, leaf_hi, parent=root, resolution=2)
    leaf_blade("coco_leaf_b", (-0.78, 0.40, 1.04), (-1.08, 0.30, 2.02), 0.150, leaf_hi, thick=0.044,
               parent=root, normal=(0.0, -1.0, 0.42), wobble=0.09, seed=rng.uniform(0, 20))

    # ---- halved coconut facing camera-up (white flesh disc + brown rim) --
    half_pos = Vector((0.26, -0.10, 0.90))
    n = Vector((0.20, -0.87, 0.45)).normalized()
    q = n.to_track_quat("Z", "Y")
    half = C.add_empty("coco_half", tuple(half_pos), (0.0, 0.0, 0.0))
    half.rotation_mode = "QUATERNION"
    half.rotation_quaternion = q
    shell_prof = [(0.0, -0.68), (0.30, -0.67), (0.56, -0.60), (0.77, -0.47), (0.90, -0.30), (0.955, -0.13),
                  (0.968, 0.0), (0.955, 0.035), (0.90, 0.050), (0.86, 0.030), (0.84, 0.010)]
    C.lathe("coco_half_shell", shell_prof, shell, segs=48, parent=half, wobble=0.028, seed=rng.uniform(0, 20),
            subsurf=1)
    # white flesh: outer white ring, creamy mid ring, white heart
    C.ellipsoid("coco_flesh_a", (0.0, 0.0, 0.040), (0.845, 0.845, 0.062), flesh, wobble=0.020,
                seed=rng.uniform(0, 20), subsurf=1, segs=40, rings=18, parent=half)
    C.ellipsoid("coco_flesh_b", (0.0, 0.0, 0.086), (0.700, 0.700, 0.034), cream, wobble=0.025,
                seed=rng.uniform(0, 20), subsurf=1, segs=36, rings=14, parent=half)
    C.ellipsoid("coco_flesh_c", (0.0, -0.01, 0.084), (0.545, 0.545, 0.090), flesh, wobble=0.030,
                seed=rng.uniform(0, 20), subsurf=1, segs=36, rings=18, parent=half)
    # glossy glints on the white face (local coords)
    decal("coco_glint_a", (-0.32, 0.28, 0.148), (-0.55, -0.60, 0.0), (-0.25, 0.20, 0.95), 0.065, 0.155,
          glint_m, thick=0.028, parent=half, wobble=0.05, seed=1.2)
    decal("coco_glint_b", (0.27, 0.40, 0.128), (0.70, -0.30, 0.0), (0.20, 0.30, 0.93), 0.036, 0.060,
          glint_m, thick=0.024, parent=half, wobble=0.05, seed=2.4)
    # brown lip glint on the shell rim
    decal("coco_rim_glint", tuple((q @ Vector((-0.81, 0.39, 0.055))) + half_pos),
          tuple(q @ Vector((-0.72, 0.46, 0.24))), tuple(q @ Vector((-0.58, 0.32, 0.75))), 0.040, 0.105,
          glint_m, thick=0.028, parent=None, wobble=0.05, seed=3.3)

    # straw emerging from the white heart, leaning up-right
    p0 = half_pos + q @ Vector((0.24, -0.10, 0.07))
    spts = [tuple(p0 + Vector((0.0, 0.0, -0.06))), tuple(p0), tuple(p0 + Vector((0.03, -0.02, 0.46))),
            tuple(p0 + Vector((0.15, -0.04, 0.98))), tuple(p0 + Vector((0.38, -0.05, 1.46)))]
    C.tube("coco_straw", spts, [0.076, 0.086, 0.088, 0.086, 0.082], straw, segs=18, steps=6, parent=root,
           end_round=0.35, wobble=0.012, rng=rng)
    spath = C.catmull_rom(spts, 6)
    for bi, frac in enumerate((0.26, 0.43, 0.60, 0.77)):
        k = int(frac * (len(spath) - 1))
        c = spath[k]
        tg = (spath[min(k + 2, len(spath) - 1)] - spath[max(k - 2, 0)]).normalized()
        bp = [tuple(c - tg * 0.048), tuple(c), tuple(c + tg * 0.048)]
        C.tube("coco_band_%d" % bi, bp, [0.094, 0.100, 0.094], band, segs=18, steps=3, parent=root,
               end_round=0.10)

    # shadows
    shadow_disc("coco_shadow_half", 0.30, -0.06, 0.88, 0.40, sh_m, z=0.02, seed=5.1)
    shadow_disc("coco_shadow_whole", -0.72, 0.34, 0.60, 0.33, sh_m, z=0.021, seed=6.2)


# ============================================================================
#  12  BANANA -- two bright yellow chubby crescents with brown tips + tiny leaf
# ============================================================================
@reg(12)
def build_banana():
    rng = random.Random(SEED + 412)
    root = C.add_empty("ban_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    m_front = W("ban_front_m", "#FFD24A", "#F0A62E", "#FFF1A2", "#D98920", rough=0.46, spec=0.28,
                mottle_scale=2.4, mottle_detail=3.8, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
                edge_hi=0.95, point_fac=0.14, bump=0.07, bump_scale=28.0, grain=0.16, emission=0.25)
    m_back = W("ban_back_m", "#F9C440", "#E2962A", "#FFE58C", "#C87C1E", rough=0.48, spec=0.26,
               mottle_scale=2.6, mottle_detail=3.8, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
               edge_hi=0.95, point_fac=0.14, bump=0.07, bump_scale=28.0, grain=0.16, emission=0.23)
    stripe = W("ban_stripe", "#DE922C", "#B97620", "#F4B64E", "#98601A", rough=0.60, spec=0.16,
               mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.12, emission=0.16)
    freckle = W("ban_freckle", "#C98636", "#A66824", "#E6AC58", "#8A521A", rough=0.62, spec=0.16,
                mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10, emission=0.16)
    stem_m = W("ban_stem", "#8A6A36", "#654A22", "#B39258", "#483216", rough=0.62, spec=0.18,
               mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.14, emission=0.18)
    leaf = W("ban_leaf", "#5CA35E", "#3A7E4A", "#9ACC72", "#2C663C", rough=0.60, spec=0.22,
             mottle_scale=3.6, edge_fac=0.52, bump=0.07, grain=0.18, emission=0.21)
    leaf_hi = W("ban_leaf_hi", "#84BD68", "#559654", "#C6E08C", "#3E7A42", rough=0.60, spec=0.22,
                mottle_scale=3.6, edge_fac=0.50, bump=0.07, grain=0.16, emission=0.22)
    glint_m = C.emission_mat("ban_glint", "#FFF6D8", 1.10)

    R = 1.06
    T = 1.12
    RADII = [0.075, 0.130, 0.200, 0.260, 0.310, 0.345, 0.360, 0.360, 0.350, 0.330,
             0.300, 0.260, 0.210, 0.145, 0.090]
    TAU = [0.30, 0.45, 0.60, 0.72, 0.83, 0.90, 0.95, 0.97, 0.93, 0.86, 0.77, 0.65, 0.52, 0.40, 0.28]

    def rad_at(t):
        u = (t + T) / (2.0 * T)
        return lerp_list(RADII, max(0.0, min(1.0, u)))

    def add_banana(parent, tag, body_m, main=True):
        n = 15
        ts = [-T + 2.0 * T * i / (n - 1) for i in range(n)]
        pts = [(R * math.sin(t), 0.0, -R * math.cos(t)) for t in ts]
        C.tube("ban_%s_body" % tag, pts, RADII, body_m, segs=22, steps=6, parent=parent, wobble=0.012,
               rng=rng, end_round=0.56)
        # painted ridge lines along the peel
        for ri, phi in enumerate((0.70, -0.60)):
            rp = []
            for j in range(15):
                t = -0.96 + 1.92 * j / 14.0
                r = rad_at(t)
                c = Vector((R * math.sin(t), 0.0, -R * math.cos(t)))
                N = Vector((0.0, -1.0, 0.0))
                B = Vector((math.sin(t), 0.0, -math.cos(t)))
                rp.append(tuple(c + (N * math.cos(phi) + B * math.sin(phi)) * (r * 1.004)))
            C.curve_obj("ban_%s_ridge_%d" % (tag, ri), rp, 0.021, stripe, parent=parent, resolution=2)
        # freckles on the front peel
        if main:
            for fi, t in enumerate((-0.74, -0.42, -0.12, 0.22, 0.52, 0.80)):
                r = rad_at(t)
                c = Vector((R * math.sin(t), 0.0, -R * math.cos(t)))
                N = Vector((0.0, -1.0, 0.0))
                B = Vector((math.sin(t), 0.0, -math.cos(t)))
                phi = 0.18 + 0.22 * math.sin(fi * 2.1)
                pp = c + (N * math.cos(phi) + B * math.sin(phi)) * (r * 0.995)
                C.ellipsoid("ban_freckle_%d" % fi, tuple(pp), (0.046, 0.028, 0.052), freckle,
                            rot=(0.0, 0.0, fi * 0.7), wobble=0.10, seed=rng.uniform(0, 20), segs=14, rings=8,
                            parent=parent)
        # stem nub (t=-T end) and blossom tip (t=+T end)
        c0 = Vector((R * math.sin(-T), 0.0, -R * math.cos(-T)))
        tg0 = Vector((math.cos(-T), 0.0, math.sin(-T)))
        oriented("ban_%s_stem" % tag, tuple(c0 - tg0 * 0.12), (0.085, 0.085, 0.16), stem_m, -tg0,
                 normal=(0.0, -1.0, 0.3), parent=parent, wobble=0.06, seed=rng.uniform(0, 20), segs=16, rings=10)
        c1 = Vector((R * math.sin(T), 0.0, -R * math.cos(T)))
        tg1 = Vector((math.cos(T), 0.0, math.sin(T)))
        oriented("ban_%s_tip" % tag, tuple(c1 + tg1 * 0.06), (0.058, 0.058, 0.11), stem_m, tg1,
                 normal=(0.0, -1.0, 0.3), parent=parent, wobble=0.06, seed=rng.uniform(0, 20), segs=14, rings=8)
        # glint on the upper-left belly of the peel
        if main:
            tg_p = -0.35
            r = rad_at(tg_p)
            c = Vector((R * math.sin(tg_p), 0.0, -R * math.cos(tg_p)))
            N = Vector((0.0, -1.0, 0.0))
            B = Vector((math.sin(tg_p), 0.0, -math.cos(tg_p)))
            for gi, (phi, w, h) in enumerate(((0.55, 0.060, 0.205), (0.95, 0.038, 0.075))):
                nrm = (N * math.cos(phi) + B * math.sin(phi)).normalized()
                pp = c + nrm * (r + 0.012)
                decal("ban_glint_%d" % gi, tuple(pp), tuple((math.cos(tg_p), 0.0, math.sin(tg_p))),
                      tuple(nrm), w, h, glint_m, thick=0.028, parent=parent, wobble=0.04, seed=gi + 1.0)

    # front hero banana: tilted crescent (right tip up, belly low)
    b1 = C.add_empty("ban_front", (-0.40, -0.02, 1.85), (0.0, -0.55, 0.0))
    add_banana(b1, "a", m_front, main=True)
    # second banana behind, slightly smaller, deeper gold, extra tilt and shift
    b2 = C.add_empty("ban_back", (-0.28, 0.38, 2.04), (0.0, -0.42, 0.0))
    b2.scale = (0.95, 0.95, 0.95)
    add_banana(b2, "b", m_back, main=False)

    # tiny green leaves at the stem end (lower-left)
    leaf_blade("ban_leaf_a", (-1.07, 0.02, 1.02), (-1.42, 0.06, 1.52), 0.150, leaf, thick=0.045,
               parent=root, normal=(0.0, -1.0, 0.42), wobble=0.09, seed=rng.uniform(0, 20))
    C.curve_obj("ban_vein_a", C.catmull_rom([(-1.11, 0.0, 1.06), (-1.30, 0.01, 1.31), (-1.39, 0.03, 1.48)], 6),
                0.016, leaf_hi, parent=root, resolution=2)
    leaf_blade("ban_leaf_b", (-1.06, 0.04, 1.04), (-1.00, 0.06, 1.56), 0.115, leaf_hi, thick=0.040,
               parent=root, normal=(0.0, -1.0, 0.36), wobble=0.09, seed=rng.uniform(0, 20))

    shadow_disc("ban_shadow", 0.10, -0.02, 0.94, 0.40, shadow_mat("ban_shadow_m"), z=0.02, seed=4.8)


# ============================================================================
#  13  CHESTNUT -- deep brown plump nut + tan base + cream wavy line + leaf + burr
# ============================================================================
@reg(13)
def build_chestnut():
    rng = random.Random(SEED + 513)
    root = C.add_empty("cnt_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    brown = W("cnt_brown", "#9E5436", "#6E3420", "#CE7E50", "#522414", rough=0.46, spec=0.30,
              mottle_scale=2.4, mottle_detail=3.8, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
              edge_hi=0.95, point_fac=0.14, bump=0.08, bump_scale=30.0, grain=0.22, emission=0.24)
    tan = W("cnt_tan", "#E4B57C", "#C6925A", "#FBE0B2", "#A67442", rough=0.56, spec=0.22,
            mottle_scale=2.8, mottle_detail=3.6, edge_fac=0.58, edge_blend=0.44, edge_lo=0.44,
            edge_hi=0.96, bump=0.08, bump_scale=30.0, grain=0.20, emission=0.25)
    cream = W("cnt_cream", "#F8E3B8", "#E4C68C", "#FFF8DE", "#C6A06A", rough=0.56, spec=0.20,
              mottle_scale=4.0, edge_fac=0.44, bump=0.04, grain=0.12, emission=0.28)
    stem_m = W("cnt_stem", "#7E5432", "#5A3820", "#AA7A4A", "#422614", rough=0.62, spec=0.16,
               mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.14, emission=0.18)
    leaf = W("cnt_leaf", "#5CA35E", "#3A7E4A", "#9ACC72", "#2C663C", rough=0.60, spec=0.22,
             mottle_scale=3.6, edge_fac=0.52, bump=0.07, grain=0.18, emission=0.21)
    leaf_hi = W("cnt_leaf_hi", "#84BD68", "#559654", "#C6E08C", "#3E7A42", rough=0.60, spec=0.22,
                mottle_scale=3.6, edge_fac=0.50, bump=0.07, grain=0.16, emission=0.22)
    burr = W("cnt_burr", "#A9AE56", "#7C8440", "#D4D07C", "#5E6830", rough=0.58, spec=0.22,
             mottle_scale=3.0, edge_fac=0.58, bump=0.08, grain=0.18, emission=0.22)
    spike = W("cnt_spike", "#DCC77E", "#B8A05A", "#F4E6B2", "#94803E", rough=0.56, spec=0.22,
              mottle_scale=4.0, edge_fac=0.50, bump=0.05, grain=0.12, emission=0.24)
    glint_m = C.emission_mat("cnt_glint", "#FFF0D8", 1.05)
    sh_m = shadow_mat("cnt_shadow_m")

    inner = C.add_empty("cnt_inner", (0.03, 0.03, 0.02), (0.0, 0.0, 0.0))
    bend = (0.13, 0.02)
    prof = [(0.0, 0.0), (0.42, 0.005), (0.72, 0.060), (0.92, 0.180), (1.02, 0.380), (1.03, 0.620),
            (0.98, 0.880), (0.87, 1.140), (0.70, 1.400), (0.48, 1.640), (0.26, 1.840), (0.10, 1.980),
            (0.0, 2.06)]
    C.lathe("cnt_body", prof, brown, segs=48, parent=inner, wobble=0.022, seed=rng.uniform(0, 20),
            bend=bend, subsurf=1)
    tprof = [(0.0, 0.0), (0.43, 0.006), (0.735, 0.062), (0.935, 0.185), (1.045, 0.390), (1.068, 0.550),
             (1.058, 0.640), (0.960, 0.685), (0.870, 0.670), (0.805, 0.610), (0.400, 0.520), (0.0, 0.500)]
    C.lathe("cnt_base", tprof, tan, segs=48, parent=inner, wobble=0.030, seed=rng.uniform(0, 20),
            bend=(0.004, 0.0), subsurf=1)

    def cnt_surf(theta, z, k=1.0):
        rr = 0.0
        for i in range(len(prof) - 1):
            r0, z0 = prof[i]
            r1, z1 = prof[i + 1]
            if z0 <= z <= z1 and z1 > z0:
                rr = r0 + (r1 - r0) * (z - z0) / (z1 - z0)
                break
        rr *= k
        bx = bend[0] * (z / 2.06) ** 2
        return Vector((bx + rr * math.cos(theta), rr * math.sin(theta) * 0.955, z))

    def cnt_out(theta, z):
        return Vector((math.cos(theta), math.sin(theta) * 1.05, 0.22 + 0.55 * max(0.0, z - 0.85))).normalized()

    # wavy cream line hugging the brown just above the tan cup
    cpts = []
    for j in range(31):
        a = -1.95 + 3.90 * j / 30.0
        th = -PI / 2.0 + a
        z = 0.715 + 0.042 * math.sin(2.6 * a + 0.4) + 0.014 * math.sin(5.2 * a)
        cpts.append(tuple(cnt_surf(th, z, 1.012)))
    C.curve_obj("cnt_cream_line", cpts, 0.036, cream, parent=inner, resolution=2)
    # a short second cream curl on the upper-left flank
    curl = []
    for j in range(13):
        a = -0.9 + 0.9 * j / 12.0
        curl.append(tuple(cnt_surf(-PI / 2.0 - 0.62 - 0.22 * math.sin(a * 2.2), 1.30 + 0.15 * a, 1.010)))
    C.curve_obj("cnt_cream_curl", curl, 0.030, cream, parent=inner, resolution=2)

    # little cream "sparkle" dots on the front-left
    for k, (th, z, s) in enumerate(((-2.62, 1.02, 0.048), (-2.36, 1.18, 0.034), (-2.84, 0.90, 0.032))):
        out = cnt_out(th, z)
        decal("cnt_dot_%d" % k, tuple(cnt_surf(th, z, 1.0) + out * 0.010), (0.30, 0.20, 0.93), tuple(out),
              s, s * 1.05, cream, thick=0.030, parent=inner, wobble=0.06, seed=k + 2.0)

    # stem
    C.tube("cnt_stem", [(0.13, 0.01, 2.02), (0.16, 0.02, 2.16), (0.24, 0.03, 2.27), (0.34, 0.04, 2.31)],
           [0.100, 0.084, 0.070, 0.054], stem_m, segs=14, steps=6, parent=inner, wobble=0.04, rng=rng)
    # leaves
    leaf_blade("cnt_leaf_a", (0.26, 0.07, 2.21), (1.14, 0.14, 2.42), 0.205, leaf, thick=0.050,
               parent=inner, normal=(0.0, -1.0, 0.48), wobble=0.09, seed=rng.uniform(0, 20))
    C.curve_obj("cnt_vein_a", C.catmull_rom([(0.31, 0.02, 2.245), (0.72, 0.04, 2.34), (1.08, 0.09, 2.40)], 6),
                0.019, leaf_hi, parent=inner, resolution=2)
    leaf_blade("cnt_leaf_b", (0.10, 0.07, 2.20), (-0.54, 0.12, 2.48), 0.170, leaf_hi, thick=0.046,
               parent=inner, normal=(0.0, -1.0, 0.46), wobble=0.09, seed=rng.uniform(0, 20))
    C.curve_obj("cnt_vein_b", C.catmull_rom([(0.07, 0.02, 2.23), (-0.24, 0.04, 2.36), (-0.50, 0.08, 2.45)], 6),
                0.017, leaf, parent=inner, resolution=2)

    # glossy highlight on upper-left shoulder of the nut
    og = cnt_out(-2.08, 1.32)
    decal("cnt_glint_a", tuple(cnt_surf(-2.08, 1.32, 1.0) + og * 0.012), (0.42, 0.20, 0.88), tuple(og),
          0.076, 0.205, glint_m, thick=0.030, parent=inner, wobble=0.05, seed=1.4)
    og2 = cnt_out(-2.32, 1.18)
    decal("cnt_glint_b", tuple(cnt_surf(-2.32, 1.18, 1.0) + og2 * 0.012), (0.42, 0.20, 0.88), tuple(og2),
          0.040, 0.070, glint_m, thick=0.026, parent=inner, wobble=0.05, seed=2.7)

    # small golden-green spiky burr peeking behind the right side
    bc = Vector((0.98, 0.30, 0.68))
    C.ellipsoid("cnt_burr", tuple(bc), (0.38, 0.37, 0.38), burr, wobble=0.06, seed=rng.uniform(0, 20),
                subsurf=1, segs=30, rings=18, parent=root)
    for k in range(18):
        phi = 0.42 + 1.05 * ((k * 5) % 18) / 17.0
        az = -1.65 + 3.30 * ((k * 7) % 18) / 17.0
        d = Vector((math.sin(phi) * math.cos(az), math.sin(phi) * math.sin(az), math.cos(phi))).normalized()
        sp_c = bc + d * (0.38 + 0.125)
        oriented("cnt_spike_%02d" % k, tuple(sp_c), (0.075, 0.075, 0.195), spike, d,
                 normal=(0.0, -1.0, 0.42), parent=root, wobble=0.07, seed=rng.uniform(0, 20), segs=14, rings=10,
                 subsurf=1)

    shadow_disc("cnt_shadow", 0.08, 0.02, 0.90, 0.40, sh_m, z=0.02, seed=3.9)
    shadow_disc("cnt_shadow_burr", 1.02, 0.26, 0.44, 0.30, sh_m, z=0.022, seed=4.7)


# ============================================================================
#  14  MUSHROOM -- red caps with cream spots, cream stems; little grove of three
# ============================================================================
@reg(14)
def build_mushroom():
    rng = random.Random(SEED + 614)
    cap = W("mush_cap", "#EC574A", "#C63838", "#FA836A", "#A2282A", rough=0.48, spec=0.28,
            mottle_scale=2.4, mottle_detail=3.8, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
            edge_hi=0.95, point_fac=0.10, bump=0.08, bump_scale=30.0, grain=0.18, emission=0.25)
    stem = W("mush_stem", "#FFF0D2", "#E6C99E", "#FFFCF4", "#C9A876", rough=0.60, spec=0.18,
             mottle_scale=2.8, mottle_detail=3.6, edge_fac=0.52, edge_blend=0.44, edge_lo=0.46,
             edge_hi=0.96, bump=0.07, grain=0.14, emission=0.25)
    spot = W("mush_spot", "#FFF4D4", "#F0DCB0", "#FFFEF4", "#D8BE88", rough=0.54, spec=0.20,
             mottle_scale=4.0, edge_fac=0.44, bump=0.05, grain=0.12, emission=0.31)
    leaf = W("mush_leaf", "#5CA35E", "#3A7E4A", "#9ACC72", "#2C663C", rough=0.60, spec=0.22,
             mottle_scale=3.6, edge_fac=0.52, bump=0.07, grain=0.18, emission=0.21)
    leaf_hi = W("mush_leaf_hi", "#8AC16A", "#5A9854", "#CBE390", "#407C42", rough=0.60, spec=0.22,
                mottle_scale=3.6, edge_fac=0.50, bump=0.07, grain=0.16, emission=0.22)
    petal = W("mush_petal", "#FFF6E0", "#F0DDB8", "#FFFEF6", "#D6BC8C", rough=0.58, spec=0.20,
              emission=0.30, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10)
    honey = W("mush_honey", "#F8C552", "#E0A034", "#FFE494", "#BE7E22", rough=0.56, spec=0.22,
              emission=0.30, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10)
    sh_m = shadow_mat("mush_shadow_m")
    mm = dict(stem=stem, cap=cap, spot=spot)

    # hero (centre, tall) + two small companions tucked left/right slightly behind
    C.make_mushroom("hero", (0.0, 0.10, 0.02), 1.28, 1.04, mm, rng, tilt=(-0.02, 0.035), n_spots=9,
                    stem_ratio=0.35, cap_tilt=(0.02, -0.03), spot_size=(0.16, 0.28), skirt=True, stem_lean=0.035)
    C.make_mushroom("left", (-0.68, 0.28, 0.02), 0.62, 0.54, mm, rng, tilt=(-0.13, 0.20), n_spots=5,
                    stem_ratio=0.37, cap_tilt=(-0.04, 0.16), spot_size=(0.17, 0.29), skirt=True, stem_lean=-0.18)
    C.make_mushroom("right", (0.74, 0.22, 0.02), 0.72, 0.58, mm, rng, tilt=(0.08, -0.18), n_spots=6,
                    stem_ratio=0.37, cap_tilt=(0.04, -0.12), spot_size=(0.17, 0.29), skirt=True, stem_lean=0.18)

    # grass blades around the base
    grass = [((-0.46, -0.20, 0.03), (-0.72, -0.24, 0.40), 0.060, leaf),
             ((-0.34, -0.26, 0.03), (-0.40, -0.30, 0.46), 0.055, leaf_hi),
             ((0.40, -0.24, 0.03), (0.56, -0.30, 0.42), 0.060, leaf),
             ((0.50, -0.16, 0.03), (0.80, -0.18, 0.36), 0.056, leaf_hi),
             ((0.14, -0.42, 0.03), (0.22, -0.46, 0.34), 0.050, leaf),
             ((-0.10, -0.44, 0.03), (-0.20, -0.48, 0.32), 0.050, leaf_hi),
             ((0.88, 0.02, 0.03), (1.14, 0.04, 0.40), 0.060, leaf),
             ((-0.88, 0.06, 0.03), (-1.12, 0.08, 0.38), 0.058, leaf_hi)]
    for k, (b, t, w, m) in enumerate(grass):
        leaf_blade("mush_grass_%d" % k, b, t, w, m, thick=0.030, parent=None, normal=(0.0, -1.0, 0.35),
                   wobble=0.08, seed=rng.uniform(0, 20), segs=16, rings=10)

    # one tiny cream blossom at the front-left of the hero stem
    fmm = dict(petal=petal, center=honey, stem=leaf, leaf=leaf_hi)
    C.make_flower("mush_bloom", (-0.38, -0.20, 0.02), 0.54, 1.00, fmm, rng, tilt_x=0.04, tilt_y=0.10,
                  petals=5, leaf=True, head_dir=(0.14, -0.88, 0.46))

    # painted glints on the hero cap (upper-left)
    glint_m = C.emission_mat("mush_glint", "#FFF3E0", 1.05)
    decal("mush_glint_a", (-0.60, -0.555, 1.745), (0.55, 0.28, 0.79), (-0.42, -0.42, 0.80), 0.066, 0.185,
          glint_m, thick=0.030, parent=None, wobble=0.05, seed=1.1)
    decal("mush_glint_b", (-0.855, -0.345, 1.585), (0.55, 0.28, 0.79), (-0.68, -0.28, 0.68), 0.038, 0.062,
          glint_m, thick=0.026, parent=None, wobble=0.05, seed=2.3)

    # contact shadows
    shadow_disc("mush_sh_hero", 0.02, -0.02, 0.88, 0.44, sh_m, z=0.025, seed=5.5)
    shadow_disc("mush_sh_left", -0.68, 0.04, 0.54, 0.33, sh_m, z=0.026, seed=6.1)
    shadow_disc("mush_sh_right", 0.76, 0.0, 0.56, 0.33, sh_m, z=0.026, seed=7.3)


# ============================================================================
#  15  LITTLE FISH -- chubby coral-orange fish, teal fins/tail, big eye, scales, bubbles
# ============================================================================
@reg(15)
def build_fish():
    rng = random.Random(SEED + 715)
    root = C.add_empty("fish_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    body = W("fish_body", "#F7874C", "#DF5E33", "#FFBD8A", "#B8422A", rough=0.46, spec=0.28,
             mottle_scale=2.4, mottle_detail=3.8, edge_fac=0.64, edge_blend=0.44, edge_lo=0.42,
             edge_hi=0.95, point_fac=0.12, bump=0.07, bump_scale=30.0, grain=0.16, emission=0.25)
    back = W("fish_back", "#EA6A3E", "#C94A2C", "#FB9C6A", "#A23820", rough=0.50, spec=0.26,
             mottle_scale=2.8, edge_fac=0.58, edge_blend=0.44, edge_lo=0.44, edge_hi=0.95,
             bump=0.07, grain=0.16, emission=0.24)
    belly = W("fish_belly", "#FFE2B2", "#F1C280", "#FFF7DE", "#D9A566", rough=0.54, spec=0.22,
              mottle_scale=2.8, edge_fac=0.50, edge_blend=0.44, edge_lo=0.46, edge_hi=0.96,
              bump=0.06, grain=0.14, emission=0.27)
    fin = W("fish_fin", "#44A7B8", "#2A7E96", "#90DADC", "#1E6278", rough=0.48, spec=0.28,
            mottle_scale=3.0, mottle_detail=3.6, edge_fac=0.60, edge_blend=0.44, edge_lo=0.42,
            edge_hi=0.95, point_fac=0.12, bump=0.06, grain=0.14, emission=0.27)
    fin2 = W("fish_fin_hi", "#6EC6CE", "#42A0AE", "#B8ECE6", "#2E8090", rough=0.48, spec=0.28,
             mottle_scale=3.4, edge_fac=0.52, bump=0.05, grain=0.12, emission=0.28)
    scale_m = W("fish_scale", "#D8622F", "#B94626", "#F59458", "#98361C", rough=0.58, spec=0.18,
                mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10, emission=0.16)
    eye_w = W("fish_eye_w", "#FFFBF0", "#F0E2CA", "#FFFFFF", "#D8C4A2", rough=0.26, spec=0.46,
              emission=0.36, grain=0.04, bump=0.02, mottle_scale=4.0, edge_fac=0.26)
    pupil = W("fish_pupil", "#3B2B2E", "#22161A", "#5E464A", "#160E10", rough=0.24, spec=0.50,
              emission=0.10, grain=0.04, bump=0.02, mottle_scale=4.0, edge_fac=0.26)
    blush = W("fish_blush", "#F5777D", "#E05568", "#FBA7A4", "#C24458", rough=0.58, spec=0.18,
              emission=0.27, mottle_scale=4.0, edge_fac=0.40, bump=0.04, grain=0.10)
    mouth_m = W("fish_mouth", "#A4503A", "#7E3628", "#C77458", "#62261C", rough=0.60, spec=0.16,
                emission=0.14, mottle_scale=4.0, edge_fac=0.40, bump=0.04, grain=0.10)
    bubble = W("fish_bubble", "#DDF6F4", "#B4E3E6", "#FFFFFF", "#8CCBD4", rough=0.22, spec=0.52,
               emission=0.44, mottle_scale=4.0, edge_fac=0.46, bump=0.02, grain=0.04)
    glint_m = C.emission_mat("fish_glint", "#FFF9EC", 1.55)
    glint2 = C.emission_mat("fish_glint2", "#FFF4DE", 1.10)
    sh_m = shadow_mat("fish_shadow_m")

    zc = 0.92
    a, b, c = 0.96, 0.58, 0.86

    # ---- tail + fins (behind body) ---------------------------------------
    oriented("fish_tail_up", (1.11, 0.05, 1.21), (0.245, 0.095, 0.375), fin, (0.68, 0.0, 0.73),
             normal=(0.0, -1.0, 0.30), parent=root, wobble=0.08, seed=rng.uniform(0, 20), segs=26, rings=14)
    oriented("fish_tail_lo", (1.08, 0.05, 0.65), (0.225, 0.090, 0.355), fin, (0.70, 0.0, -0.71),
             normal=(0.0, -1.0, 0.30), parent=root, wobble=0.08, seed=rng.uniform(0, 20), segs=26, rings=14)
    C.ellipsoid("fish_tail_root", (0.93, 0.04, 0.92), (0.25, 0.14, 0.27), fin, wobble=0.06,
                seed=rng.uniform(0, 20), subsurf=1, segs=24, rings=14, parent=root)
    for k, (p1, p2, p3) in enumerate((((0.97, 0.0, 1.00), (1.20, 0.0, 1.34), (1.37, 0.0, 1.43)),
                                      ((0.98, 0.0, 0.96), (1.27, 0.0, 1.13), (1.39, 0.0, 1.21)),
                                      ((0.98, 0.0, 0.90), (1.25, 0.0, 0.82), (1.36, 0.0, 0.72)))):
        C.curve_obj("fish_tail_ray_%d" % k, C.catmull_rom([p1, p2, p3], 5), 0.022, fin2, parent=root, resolution=2)
    # dorsal fin
    oriented("fish_dorsal_a", (-0.02, 0.10, 1.69), (0.205, 0.085, 0.36), fin, (0.35, 0.10, 0.93),
             normal=(0.0, -1.0, 0.30), parent=root, wobble=0.08, seed=rng.uniform(0, 20), segs=26, rings=14)
    oriented("fish_dorsal_b", (0.31, 0.12, 1.60), (0.160, 0.075, 0.27), fin2, (0.58, 0.12, 0.81),
             normal=(0.0, -1.0, 0.30), parent=root, wobble=0.08, seed=rng.uniform(0, 20), segs=24, rings=12)
    for k, (p1, p2, p3) in enumerate((((-0.22, 0.02, 1.58), (-0.10, 0.02, 1.82), (0.02, 0.02, 1.98)),
                                      ((0.20, 0.04, 1.56), (0.32, 0.04, 1.76), (0.40, 0.04, 1.84)))):
        C.curve_obj("fish_dorsal_ray_%d" % k, C.catmull_rom([p1, p2, p3], 5), 0.020, fin2, parent=root, resolution=2)

    # ---- body --------------------------------------------------------------
    C.ellipsoid("fish_body", (0.0, 0.0, zc), (a, b, c), body, wobble=0.020, seed=rng.uniform(0, 20),
                subsurf=1, segs=44, rings=28, parent=root)

    def front_y(x, z, k=1.0):
        q = 1.0 - (x / a) ** 2 - ((z - zc) / c) ** 2
        return -b * math.sqrt(max(0.0, q)) * k

    # cream chin/belly oval hugging the lower front
    yb = front_y(0.10, 0.60)
    decal("fish_belly_oval", (0.10, yb + 0.008, 0.60), (1.0, 0.0, 0.06), (0.06, -0.86, -0.50), 0.115, 0.235,
          belly, thick=0.034, parent=root, wobble=0.07, seed=5.2)

    # scales: staggered U-shaped arcs on the flank
    for ri, zz in enumerate((0.72, 0.94, 1.16, 1.38)):
        xs = (0.02, 0.24, 0.46) if ri % 2 == 0 else (0.12, 0.34, 0.56)
        for ci, xx in enumerate(xs):
            y0 = front_y(xx, zz)
            if y0 > -0.12:
                continue
            pts = []
            for j in range(9):
                ang = 0.12 * PI + 0.76 * PI * j / 8.0
                dx = 0.105 * math.cos(ang)
                dz = -0.088 * math.sin(ang) + 0.028
                zz2 = zz + dz
                pts.append((xx + dx, front_y(xx + dx, zz2) + 0.008, zz2))
            C.curve_obj("fish_scale_%d_%d" % (ri, ci), pts, 0.023, scale_m, parent=root, resolution=2)

    # ---- face --------------------------------------------------------------
    eye_x, eye_z = -0.50, 1.12
    C.ellipsoid("fish_eye_w", (eye_x, -0.450, eye_z), (0.185, 0.112, 0.198), eye_w, wobble=0.02,
                seed=1.5, subsurf=1, segs=28, rings=18, parent=root)
    C.ellipsoid("fish_pupil", (eye_x - 0.032, -0.548, eye_z - 0.018), (0.104, 0.052, 0.116), pupil,
                wobble=0.02, seed=2.5, segs=24, rings=14, parent=root)
    C.ellipsoid("fish_eye_glint", (eye_x - 0.070, -0.596, eye_z + 0.036), (0.044, 0.022, 0.048), glint_m,
                segs=16, rings=10, parent=root)
    C.ellipsoid("fish_eye_glint2", (eye_x + 0.028, -0.598, eye_z - 0.048), (0.022, 0.014, 0.024), glint_m,
                segs=12, rings=8, parent=root)

    # rosy cheek
    decal("fish_cheek", (-0.165, -0.560, 0.800), (1.0, 0.0, -0.14), (-0.10, -0.98, -0.10), 0.108, 0.155, blush,
          thick=0.030, parent=root, wobble=0.06, seed=3.3)
    # smile
    smile = [(-0.948, -0.085, 0.880), (-0.910, -0.205, 0.822), (-0.838, -0.305, 0.796), (-0.748, -0.382, 0.826),
             (-0.700, -0.415, 0.856)]
    C.tube("fish_smile", smile, [0.020, 0.028, 0.030, 0.027, 0.018], mouth_m, segs=12, steps=6, parent=root,
           end_round=0.7)
    # tiny lower lip dot
    C.ellipsoid("fish_lip", (-0.915, -0.215, 0.792), (0.060, 0.036, 0.040), mouth_m, segs=16, rings=10,
                parent=root)

    # ---- pectoral fin (in front of belly) ---------------------------------
    oriented("fish_pect", (-0.12, -0.566, 0.790), (0.150, 0.052, 0.250), fin2, (-0.48, -0.08, -0.87),
             normal=(0.0, -1.0, 0.22), parent=root, wobble=0.08, seed=rng.uniform(0, 20), segs=24, rings=12)

    # painted highlights (upper-left)
    for tag, (x, z, w, h) in (("a", (-0.30, 1.46, 0.055, 0.165)), ("b", (-0.46, 1.34, 0.032, 0.058))):
        y = front_y(x, z) - 0.010
        decal("fish_glint_" + tag, (x, y, z), (0.50, 0.10, 0.86), (-0.22, -0.86, 0.46), w, h, glint2,
              thick=0.028, parent=root, wobble=0.04, seed=1.7 if tag == "a" else 2.9)

    # ---- bubbles -----------------------------------------------------------
    for k, (bx, by, bz, br) in enumerate(((-0.86, -0.24, 1.98, 0.108), (-1.10, -0.22, 2.18, 0.068),
                                          (-0.64, -0.26, 2.16, 0.048))):
        C.ellipsoid("fish_bubble_%d" % k, (bx, by, bz), (br, br * 0.92, br), bubble, wobble=0.03,
                    seed=k + 1.1, segs=22, rings=14, parent=root)
        C.ellipsoid("fish_bubble_g_%d" % k, (bx - br * 0.32, by - br * 0.80, bz + br * 0.32),
                    (br * 0.30, br * 0.14, br * 0.32), glint_m, segs=12, rings=8, parent=root)
    # a tiny water sparkle dot above the bubbles
    C.ellipsoid("fish_spark", (-1.24, -0.20, 2.08), (0.036, 0.036, 0.036), glint2, segs=12, rings=8, parent=root)

    shadow_disc("fish_shadow", 0.12, -0.04, 0.86, 0.38, sh_m, z=0.02, seed=6.4)


# ============================================================================
#  16  BUTTERFLY -- pink forewings + honey hindwings, dark body, antennae, wing dots
# ============================================================================
@reg(16)
def build_butterfly():
    rng = random.Random(SEED + 816)
    root = C.add_empty("bf_root", (0.0, 0.08, 1.08), (0.0, 0.0, 0.0))
    root.rotation_euler = (-0.24, -0.15, -0.14)
    pink = W("bf_pink", "#F58AA3", "#DD5D80", "#FFC4CC", "#BC486C", rough=0.50, spec=0.26,
             mottle_scale=2.6, mottle_detail=3.6, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
             edge_hi=0.95, point_fac=0.10, bump=0.07, bump_scale=30.0, grain=0.16, emission=0.27)
    pink_d = W("bf_pink_d", "#D8587C", "#B63C62", "#F38AA2", "#922C4E", rough=0.58, spec=0.16,
               emission=0.16, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10)
    honey = W("bf_honey", "#F9C75C", "#E3A038", "#FFE8A4", "#C4842A", rough=0.50, spec=0.26,
              mottle_scale=2.8, mottle_detail=3.6, edge_fac=0.62, edge_blend=0.44, edge_lo=0.42,
              edge_hi=0.95, point_fac=0.10, bump=0.07, bump_scale=30.0, grain=0.16, emission=0.27)
    honey_d = W("bf_honey_d", "#D9952E", "#B8781E", "#F4BC58", "#966016", rough=0.58, spec=0.16,
                emission=0.16, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10)
    dot = W("bf_dot", "#FFF5DC", "#F2DFB6", "#FFFEF8", "#D8BE8C", rough=0.52, spec=0.22,
            mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.10, emission=0.36)
    body = W("bf_body", "#5C3F33", "#3A2620", "#866250", "#2C1C18", rough=0.56, spec=0.24,
             mottle_scale=3.0, mottle_detail=3.6, edge_fac=0.54, edge_blend=0.44, edge_lo=0.44,
             edge_hi=0.95, point_fac=0.10, bump=0.06, bump_scale=30.0, grain=0.12, emission=0.15)
    gold = W("bf_gold", "#F4C05A", "#D89A36", "#FFE298", "#B07A24", rough=0.5, spec=0.26,
             mottle_scale=4.0, edge_fac=0.44, bump=0.04, grain=0.10, emission=0.30)
    glint_m = C.emission_mat("bf_glint", "#FFF7E6", 1.25)
    sh_m = shadow_mat("bf_shadow_m")

    # ---- wings (underlay rim + main lobes) --------------------------------
    for sgn in (-1.0, 1.0):
        tag = "R" if sgn > 0 else "L"
        yw = -0.03 * sgn
        # honey underlay peeks as a golden rim around the pink forewing
        C.ellipsoid("bf_fore_rim_" + tag, (sgn * 0.61, yw + 0.030, 0.41), (0.560, 0.090, 0.525), honey,
                    rot=(0.0, -sgn * 0.34, 0.0), wobble=0.07, seed=rng.uniform(0, 20), subsurf=1, segs=34,
                    rings=20, parent=root)
        C.ellipsoid("bf_fore_" + tag, (sgn * 0.56, yw, 0.37), (0.540, 0.105, 0.500), pink,
                    rot=(0.0, -sgn * 0.34, 0.0), wobble=0.07, seed=rng.uniform(0, 20), subsurf=1, segs=36,
                    rings=22, parent=root)
        C.ellipsoid("bf_fore_tip_" + tag, (sgn * 0.93, yw + 0.015, 0.60), (0.360, 0.090, 0.330), pink,
                    rot=(0.0, -sgn * 0.42, 0.0), wobble=0.08, seed=rng.uniform(0, 20), subsurf=1, segs=30,
                    rings=16, parent=root)
        # rose underlay behind the honey hindwing
        C.ellipsoid("bf_hind_rim_" + tag, (sgn * 0.50, yw + 0.035, -0.37), (0.455, 0.085, 0.435), pink,
                    rot=(0.0, sgn * 0.28, 0.0), wobble=0.07, seed=rng.uniform(0, 20), subsurf=1, segs=32,
                    rings=18, parent=root)
        C.ellipsoid("bf_hind_" + tag, (sgn * 0.49, yw + 0.005, -0.36), (0.440, 0.095, 0.420), honey,
                    rot=(0.0, sgn * 0.28, 0.0), wobble=0.07, seed=rng.uniform(0, 20), subsurf=1, segs=34,
                    rings=20, parent=root)
        C.ellipsoid("bf_hind_tip_" + tag, (sgn * 0.80, yw + 0.012, -0.58), (0.280, 0.085, 0.250), honey,
                    rot=(0.0, sgn * 0.35, 0.0), wobble=0.08, seed=rng.uniform(0, 20), subsurf=1, segs=28,
                    rings=14, parent=root)

    # ---- painted veins / dots / glints; each hugs the measured wing front (y per point) ------
    # right-wing local (x, y_front, z); left wing is +0.06 in y (3/4 pose) and mirrored in x.
    VEIN_F = [
        [(0.20, -0.107, 0.32), (0.46, -0.118, 0.62), (0.70, -0.041, 0.86)],
        [(0.20, -0.108, 0.34), (0.68, -0.119, 0.62), (1.04, -0.087, 0.78)],
        [(0.18, -0.103, 0.30), (0.66, -0.133, 0.40), (1.10, -0.079, 0.44)],
        [(0.16, -0.096, 0.24), (0.48, -0.128, 0.20), (0.86, -0.101, 0.14)],
    ]
    VEIN_H = [
        [(0.20, -0.078, -0.14), (0.42, -0.107, -0.56), (0.70, -0.056, -0.78)],
        [(0.22, -0.086, -0.16), (0.70, -0.106, -0.46), (0.98, -0.078, -0.52)],
        [(0.20, -0.087, -0.20), (0.60, -0.069, -0.72), (0.84, -0.060, -0.80)],
    ]
    DOTS_F = [
        (0.86, -0.100, 0.68, 0.115, 0.125, dot, (0.45, 0.0, 0.89)),
        (0.58, -0.127, 0.56, 0.085, 0.095, dot, (0.40, 0.0, 0.92)),
        (0.52, -0.076, 0.82, 0.058, 0.066, dot, (0.25, 0.0, 0.97)),
        (0.98, -0.095, 0.42, 0.052, 0.058, honey_d, (0.70, 0.0, 0.71)),
        (0.84, -0.082, 0.80, 0.040, 0.046, dot, (0.45, 0.0, 0.89)),
    ]
    DOTS_H = [
        (0.52, -0.120, -0.34, 0.112, 0.125, pink, (0.10, 0.0, 0.99)),
        (0.84, -0.102, -0.58, 0.070, 0.078, dot, (0.55, 0.0, -0.83)),
        (0.38, -0.091, -0.64, 0.060, 0.068, dot, (-0.15, 0.0, 0.99)),
        (0.62, -0.067, -0.72, 0.046, 0.052, pink_d, (0.30, 0.0, -0.95)),
    ]
    GLINTS = [(0.50, -0.083, 0.80, 0.038, 0.105), (0.63, -0.061, 0.85, 0.024, 0.042)]
    for sgn in (-1.0, 1.0):
        tag = "R" if sgn > 0 else "L"
        dy = 0.06 if sgn < 0 else 0.0
        for k, path in enumerate(VEIN_F):
            pts = [(sgn * x, y - 0.004 + dy, z) for (x, y, z) in path]
            C.curve_obj("bf_vein_f_%s_%d" % (tag, k), C.catmull_rom(pts, 5), 0.021, pink_d,
                        parent=root, resolution=2)
        for k, path in enumerate(VEIN_H):
            pts = [(sgn * x, y - 0.004 + dy, z) for (x, y, z) in path]
            C.curve_obj("bf_vein_h_%s_%d" % (tag, k), C.catmull_rom(pts, 5), 0.020, honey_d,
                        parent=root, resolution=2)
        for k, (x, y, z, w, h, m, ld) in enumerate(DOTS_F):
            decal("bf_dot_f_%s_%d" % (tag, k), (sgn * x, y - 0.010 + dy, z), (sgn * ld[0], ld[1], ld[2]),
                  (sgn * 0.08, -0.95, 0.30), w, h, m, thick=0.030, parent=root, wobble=0.05,
                  seed=rng.uniform(0, 20))
        for k, (x, y, z, w, h, m, ld) in enumerate(DOTS_H):
            decal("bf_dot_h_%s_%d" % (tag, k), (sgn * x, y - 0.010 + dy, z), (sgn * ld[0], ld[1], ld[2]),
                  (sgn * 0.08, -0.95, 0.30), w, h, m, thick=0.030, parent=root, wobble=0.05,
                  seed=rng.uniform(0, 20))
        for k, (x, y, z, w, h) in enumerate(GLINTS):
            decal("bf_glint_%s_%d" % (tag, k), (sgn * x, y - 0.014 + dy, z), (sgn * 0.34, 0.0, 0.94),
                  (sgn * 0.12, -0.96, 0.24), w, h, glint_m, thick=0.026, parent=root, wobble=0.04,
                  seed=k + 2.0)

    # ---- body (thorax, segmented abdomen, head, eyes) ----------------------
    C.ellipsoid("bf_thorax", (0.0, -0.09, 0.10), (0.150, 0.145, 0.300), body, wobble=0.04, seed=1.9,
                subsurf=1, segs=26, rings=16, parent=root)
    for k, (z, rx, rz) in enumerate(((-0.20, 0.132, 0.250), (-0.46, 0.108, 0.210), (-0.68, 0.084, 0.180),
                                     (-0.86, 0.060, 0.120))):
        C.ellipsoid("bf_abd_%d" % k, (0.0, -0.055, z), (rx, rx * 0.92, rz), body, wobble=0.04,
                    seed=2.0 + k, subsurf=1, segs=24, rings=14, parent=root)
    # warm gold bands on the abdomen
    for k, (z, rx) in enumerate(((-0.33, 0.122), (-0.58, 0.098), (-0.78, 0.070))):
        C.ellipsoid("bf_band_%d" % k, (0.0, -0.045, z), (rx, rx * 0.92, 0.034), gold, wobble=0.04,
                    seed=3.1 + k, segs=22, rings=10, parent=root)
    C.ellipsoid("bf_head", (0.0, -0.105, 0.42), (0.172, 0.158, 0.158), body, wobble=0.04, seed=4.4,
                subsurf=1, segs=26, rings=16, parent=root)
    # little cream-gold eyes
    for sgn in (-1.0, 1.0):
        C.ellipsoid("bf_eye_%s" % ("R" if sgn > 0 else "L"), (sgn * 0.085, -0.240, 0.440),
                    (0.042, 0.026, 0.048), glint_m, segs=16, rings=10, parent=root)
    # antennae: dark stalks curling outward with honey tips
    for sgn in (-1.0, 1.0):
        tag = "R" if sgn > 0 else "L"
        ap = [(sgn * 0.060, -0.10, 0.50), (sgn * 0.085, -0.12, 0.82), (sgn * 0.140, -0.14, 1.10),
              (sgn * 0.260, -0.16, 1.32), (sgn * 0.420, -0.17, 1.40), (sgn * 0.540, -0.17, 1.34)]
        C.curve_obj("bf_ant_" + tag, C.catmull_rom(ap, 6), 0.032, body, parent=root, resolution=2)
        C.ellipsoid("bf_ant_tip_" + tag, (sgn * 0.555, -0.17, 1.325), (0.068, 0.058, 0.068), gold, wobble=0.05,
                    seed=5.5, segs=18, rings=12, parent=root)

    # soft contact shadow on the ground (world space, not tilted with the butterfly)
    shadow_disc("bf_shadow", 0.06, -0.02, 0.78, 0.33, sh_m, z=0.02, rz=-0.14, seed=8.1)


# ============================================================================
#  Scene build / autofit / render / post
# ============================================================================
def build_scene(num, fr, res, samples):
    C.purge_scene()
    C.TIME = "day"
    C.NIGHT = False
    C.MATS = {}
    C.RNG = None
    C.configure_render(res=res, samples=samples, threads=THREADS)
    C.apply_camera(fr)
    tile_lights()
    BUILDERS[num]()
    bpy.context.view_layer.update()


def load_frames():
    if os.path.exists(FRAMES_JSON):
        try:
            return json.load(open(FRAMES_JSON))
        except Exception:
            return {}
    return {}


def save_frames(frames):
    os.makedirs(WORK, exist_ok=True)
    json.dump(frames, open(FRAMES_JSON, "w"), indent=1)


def autofit(num, cam, res=288, samples=8, iters=2):
    name = TILE_NAME[num]
    for it in range(iters):
        build_scene(num, cam, res, samples)
        p = os.path.join(PREVIEW_DIR, "_fit_%s.png" % name)
        bpy.context.scene.render.filepath = p
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        bb = C.measure_bbox(p, 0.03)
        if bb is None:
            raise RuntimeError("autofit: empty bbox for %s" % name)
        cam = C.refine_framing(cam, bb, res, res, TARGET_SPAN)
        cam["fit_bbox"] = list(bb)
        log("AUTOFIT %s it=%d bbox=%s ortho=%.4f loc=%s (%.1fs)" % (
            name, it, bb, cam["ortho"], [round(x, 3) for x in cam["loc"]], time.time() - t0))
    # converge report: iter-1 bbox was measured on previous frame; do one final measure pass
    return cam


def merge_json(path, update):
    data = {}
    if os.path.exists(path):
        try:
            data = json.load(open(path))
        except Exception:
            data = {}
    data.update(update)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)
    return data


def run_post(raw, out):
    cmd = [C.VENV_PY, os.path.abspath(__file__), "--post-only", "--in", raw, "--out", out,
           "--subject", POST_SUBJECT, "--time", POST_TIME]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("postprocess failed (%s):\n%s\n%s" % (r.returncode, r.stdout[-1500:], r.stderr[-2500:]))
    stats = None
    for line in r.stdout.splitlines():
        if line.startswith("POST_STATS "):
            stats = json.loads(line[len("POST_STATS "):])
    return stats


def run_one(num, fr, args, timings, details):
    name = TILE_NAME[num]
    if args.preview:
        raw = os.path.join(PREVIEW_DIR, "_raw_%s%s.png" % (name, args.tag))
        out = os.path.join(PREVIEW_DIR, "%s%s.png" % (name, args.tag))
        blend = None
    else:
        raw = os.path.join(RAW_DIR, "raw_%s.png" % name)
        out = os.path.join(FINAL_DIR, "%s.png" % name)
        blend = os.path.join(BLEND_DIR, "g2_%s.blend" % name)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if blend:
        os.makedirs(os.path.dirname(blend), exist_ok=True)

    t_build = time.time()
    build_scene(num, fr, args.res, args.samples)
    build_s = time.time() - t_build
    sc = bpy.context.scene
    sc.render.filepath = raw
    if blend and not args.no_blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        log("BLEND_SAVED " + blend)
        sc = bpy.context.scene
        sc.render.filepath = raw
        sc.cycles.samples = args.samples
        sc.render.threads_mode = "FIXED"
        sc.render.threads = THREADS
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t0
    log("RENDER_SECONDS %s %.2f" % (name, render_s))
    post_s = 0.0
    stats = None
    if args.no_post:
        shutil.copyfile(raw, out)
    else:
        t1 = time.time()
        try:
            stats = run_post(raw, out)
        except Exception as e:
            log("POST_FAILED %s: %r -> fallback raw copy" % (name, e))
            shutil.copyfile(raw, out)
            stats = {"post_error": str(e)[:300]}
        post_s = time.time() - t1
        log("POST_SECONDS %s %.2f" % (name, post_s))
        if stats:
            log("WC_STATS " + json.dumps(stats, ensure_ascii=False))
    total = render_s + post_s
    if args.preview:
        log("PREVIEW_READY %s total=%.1fs res=%d samples=%d" % (out, total, args.res, args.samples))
        return
    timings[name] = round(total, 1)
    details[name] = {
        "title": TITLES[num], "render_seconds": round(render_s, 2), "post_seconds": round(post_s, 2),
        "build_seconds": round(build_s, 2), "total_seconds": round(total, 2), "resolution": args.res,
        "samples": args.samples, "engine": "CYCLES", "device": "CPU", "threads": THREADS,
        "seed": SEED, "raw": raw, "output": out, "blend": blend, "stats": stats,
    }
    merge_json(os.path.join(WORK, "timings.json"), {name: round(total, 1)})
    merge_json(os.path.join(WORK, "timings_detail.json"), {name: details[name]})
    log("WC_DONE %s render=%.2fs post=%.2fs total=%.2fs" % (name, render_s, post_s, total))


# ============================================================================
#  CLI (blender side)
# ============================================================================
def parse_only(spec):
    spec = (spec or "all").strip().lower()
    if spec in ("all", "09-16", "9-16", ""):
        return list(TILES)
    nums = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            for n in range(int(a), int(b) + 1):
                if n in TILES and n not in nums:
                    nums.append(n)
        else:
            n = int(part)
            if n in TILES and n not in nums:
                nums.append(n)
    return nums


def parse_args(argv):
    ap = argparse.ArgumentParser(prog="style_c_g2_llk_b.py")
    ap.add_argument("--only", default="all")
    ap.add_argument("--res", type=int, default=512)
    ap.add_argument("--samples", type=int, default=60)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--no-blend", action="store_true")
    ap.add_argument("--no-post", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--threads", type=int, default=THREADS)
    return ap.parse_args(argv)


def post_only(argv):
    d = {}
    i = 0
    while i < len(argv):
        if argv[i] == "--post-only":
            i += 1
            continue
        if argv[i].startswith("--"):
            d[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    st = C.postprocess(d["in"], d["out"], d.get("subject", POST_SUBJECT), d.get("time", POST_TIME),
                       seed=SEED, check_dir=None)
    print("POST_STATS " + json.dumps(st, ensure_ascii=False), flush=True)


def blender_main():
    global THREADS
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parse_args(argv)
    THREADS = args.threads
    for d in (WORK, PREVIEW_DIR, RAW_DIR, CHECK_DIR, FINAL_DIR, SIZES_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    nums = parse_only(args.only)
    log("G2LLK_B_START tiles=%s res=%d samples=%d preview=%s refit=%s seed=%d threads=%d" % (
        [TILE_NAME[n] for n in nums], args.res, args.samples, args.preview, args.refit, SEED, THREADS))
    frames = load_frames()
    timings, details = {}, {}
    failed = []
    for num in nums:
        name = TILE_NAME[num]
        try:
            if args.refit or name not in frames:
                cam = frames.get(name, make_frame())
                log("FIT_BEGIN %s" % name)
                cam = autofit(num, cam)
                frames[name] = cam
                save_frames(frames)
            fr = frames[name]
            run_one(num, fr, args, timings, details)
        except Exception as e:
            import traceback
            failed.append(name)
            log("TILE_FAILED %s: %r" % (name, e))
            traceback.print_exc()
    log("G2LLK_B_ALL_DONE failed=%s" % failed)


# ============================================================================
#  Self-check (venv python; Pillow + numpy): validate, 160px sizes, contact sheets
# ============================================================================
def _premul_resize(im, size):
    """Alpha-correct downsample (premultiplied LANCZOS) -> RGBA Image."""
    import numpy as np
    from PIL import Image
    arr = np.asarray(im.convert("RGBA")).astype(np.float32)
    a = arr[..., 3:4] / 255.0
    pm = np.clip(arr[..., :3] * a + 0.5, 0, 255).astype(np.uint8)
    pm_im = Image.fromarray(np.concatenate([pm, arr[..., 3:4].astype(np.uint8)], axis=2), "RGBA")
    sm = pm_im.resize((size, size), Image.LANCZOS)
    sa = np.asarray(sm).astype(np.float32)
    al = sa[..., 3:4]
    rgb = np.where(al > 0.5, sa[..., :3] * 255.0 / np.maximum(al, 1.0), 0.0)
    out = np.concatenate([np.clip(rgb + 0.5, 0, 255).astype(np.uint8), np.clip(al + 0.5, 0, 255).astype(np.uint8)],
                         axis=2)
    return Image.fromarray(out, "RGBA")


def selfcheck(preview_tag=None):
    import numpy as np
    from PIL import Image, ImageDraw
    names = [TILE_NAME[n] for n in TILES]
    pastel = [(255, 246, 228), (255, 232, 235), (232, 247, 236), (231, 242, 253),
              (247, 238, 255), (255, 243, 224), (238, 248, 242), (255, 249, 232)]
    src_dir = PREVIEW_DIR if preview_tag else FINAL_DIR
    out_dir = PREVIEW_DIR if preview_tag else CHECK_DIR
    prefix = "preview_" if preview_tag else ""
    report = {"ok": True, "tiles": {}, "contacts": {}}
    small_cache = {}
    for idx, name in enumerate(names):
        p = os.path.join(src_dir, name + (preview_tag or "") + ".png")
        d = {"file": p, "exists": os.path.exists(p)}
        if not d["exists"]:
            d["ERROR"] = "missing"; report["ok"] = False; report["tiles"][name] = d; continue
        im = Image.open(p)
        if preview_tag:
            d.update({"preview": True, "size": list(im.size), "mode": im.mode, "bytes": os.path.getsize(p)})
            report["tiles"][name] = d
            small_cache[name] = {s: _premul_resize(im, s) for s in (48, 96, 160, 256)}
            continue
        arr = np.asarray(im.convert("RGBA"))
        al = arr[..., 3]
        H, W = arr.shape[:2]
        corners = [int(al[0, 0]), int(al[0, W - 1]), int(al[H - 1, 0]), int(al[H - 1, W - 1])]
        ys, xs = np.where(al > 5)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        ml = float(xs.min()) / W
        mr = float(W - 1 - xs.max()) / W
        mt = float(ys.min()) / H
        mb = float(H - 1 - ys.max()) / H
        sw = float(xs.max() - xs.min() + 1) / W
        sh = float(ys.max() - ys.min() + 1) / H
        span = max(sw, sh)
        inside = al > 128
        rgb = arr[..., :3].astype(np.float32) / 255.0
        lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        mx = rgb.max(axis=2); mn = rgb.min(axis=2)
        sat = np.where(mx > 1e-5, (mx - mn) / np.maximum(mx, 1e-5), 0.0)
        d.update({
            "size": [W, H], "mode": im.mode, "bytes": os.path.getsize(p),
            "corner_alpha_TL_TR_BL_BR": corners,
            "alpha_min": int(al.min()), "alpha_max": int(al.max()),
            "transparent_frac": round(float((al == 0).mean()), 4),
            "opaque_frac": round(float((al == 255).mean()), 4),
            "bbox_alpha_gt5": bbox,
            "margin_left": round(ml, 4), "margin_right": round(mr, 4),
            "margin_top": round(mt, 4), "margin_bottom": round(mb, 4),
            "subject_span_w": round(sw, 4), "subject_span_h": round(sh, 4), "subject_span_max": round(span, 4),
            "mean_lum_inside": round(float(lum[inside].mean()), 3) if inside.any() else None,
            "p05_lum_inside": round(float(np.percentile(lum[inside], 5)), 3) if inside.any() else None,
            "p95_lum_inside": round(float(np.percentile(lum[inside], 95)), 3) if inside.any() else None,
            "mean_sat_inside": round(float(sat[inside].mean()), 3) if inside.any() else None,
        })
        errs = []
        if (W, H) != (512, 512):
            errs.append("size!=512x512")
        if im.mode != "RGBA":
            errs.append("mode!=RGBA")
        if any(c != 0 for c in corners):
            errs.append("corner alpha != 0")
        if not (0.72 <= span <= 0.80):
            errs.append("span_out_of_72_80")
        if min(ml, mr, mt, mb) < 0.095:
            errs.append("margin_lt_9.5pct")
        if errs:
            d["ERRORS"] = errs
            report["ok"] = False
        report["tiles"][name] = d

        # 160x160 downsample
        os.makedirs(SIZES_DIR, exist_ok=True)
        s160 = _premul_resize(im, 160)
        s160.save(os.path.join(SIZES_DIR, name + "_160.png"))
        small_cache[name] = {s: _premul_resize(im, s) for s in (48, 96, 160, 256)}

    # ---- contact sheets ------------------------------------------------------
    os.makedirs(out_dir, exist_ok=True)

    def composite(tile, s, bg):
        base = Image.new("RGBA", (s, s), tuple(bg) + (255,))
        return Image.alpha_composite(base, tile).convert("RGB")

    # 48px on pastel (native size, no labels) 4x2
    cell = 64
    sheet = Image.new("RGB", (cell * 4, cell * 2), (250, 246, 238))
    for i, name in enumerate(names):
        if name not in small_cache:
            continue
        comp = composite(small_cache[name][48], 48, pastel[i])
        sheet.paste(comp, ((i % 4) * cell + (cell - 48) // 2, (i // 4) * cell + (cell - 48) // 2))
    cp = os.path.join(out_dir, prefix + "contact_48_on_pastel.png")
    sheet.save(cp); report["contacts"]["48"] = cp

    # 96px on pastel with labels 4x2
    cell_w, cell_h = 118, 126
    sheet = Image.new("RGB", (cell_w * 4, cell_h * 2), (250, 246, 238))
    dr = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        if name not in small_cache:
            continue
        comp = composite(small_cache[name][96], 96, pastel[i])
        ox, oy = (i % 4) * cell_w, (i // 4) * cell_h
        sheet.paste(comp, (ox + 11, oy + 8))
        dr.text((ox + 12, oy + 109), "%s  %s" % (name[-2:], TITLES[int(name[-2:])]), fill=(96, 78, 62))
    cp = os.path.join(out_dir, prefix + "contact_96_on_pastel.png")
    sheet.save(cp); report["contacts"]["96"] = cp

    # 160px on pastel with labels 4x2
    cell_w, cell_h = 184, 200
    sheet = Image.new("RGB", (cell_w * 4, cell_h * 2), (250, 246, 238))
    dr = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        if name not in small_cache:
            continue
        comp = composite(small_cache[name][160], 160, pastel[i])
        ox, oy = (i % 4) * cell_w, (i // 4) * cell_h
        sheet.paste(comp, (ox + 12, oy + 10))
        dr.text((ox + 14, oy + 178), "%s  %s" % (name[-2:], TITLES[int(name[-2:])]), fill=(96, 78, 62))
    cp = os.path.join(out_dir, prefix + "contact_160_on_pastel.png")
    sheet.save(cp); report["contacts"]["160"] = cp

    # 256px on cream 4x2
    cell = 268
    sheet = Image.new("RGB", (cell * 4, cell * 2), (253, 246, 228))
    for i, name in enumerate(names):
        if name not in small_cache:
            continue
        tile = small_cache[name][256]
        base = Image.new("RGBA", (256, 256), (253, 246, 228, 255))
        comp = Image.alpha_composite(base, tile).convert("RGB")
        sheet.paste(comp, ((i % 4) * cell + 6, (i // 4) * cell + 6))
    cp = os.path.join(out_dir, prefix + "contact_256_on_cream.png")
    sheet.save(cp); report["contacts"]["256"] = cp

    if not preview_tag:
        # 160 files list + checks
        sizes = {}
        for name in names:
            sp = os.path.join(SIZES_DIR, name + "_160.png")
            if os.path.exists(sp):
                sim = Image.open(sp)
                sizes[name] = {"file": sp, "size": list(sim.size), "mode": sim.mode, "bytes": os.path.getsize(sp)}
            else:
                sizes[name] = {"file": sp, "missing": True}
                report["ok"] = False
        report["sizes_160"] = sizes
    json.dump(report, open(os.path.join(out_dir if preview_tag else WORK,
                                       "selfcheck_preview.json" if preview_tag else "selfcheck.json"), "w"),
              indent=1, ensure_ascii=False)
    summary = {k: {"span": v.get("subject_span_max"), "margins": [v.get("margin_left"), v.get("margin_right"),
                  v.get("margin_top"), v.get("margin_bottom")], "lum": v.get("mean_lum_inside"),
                  "sat": v.get("mean_sat_inside"), "errs": v.get("ERRORS", [])}
               for k, v in report["tiles"].items()}
    log("SELFCHECK " + json.dumps({"ok": report["ok"], "summary": summary}, ensure_ascii=False))
    return report["ok"]


if __name__ == "__main__":
    if "--post-only" in sys.argv:
        post_only(sys.argv[sys.argv.index("--post-only") + 1:])
    elif "--selfcheck" in sys.argv:
        ptag = None
        if "--preview-tag" in sys.argv:
            ptag = sys.argv[sys.argv.index("--preview-tag") + 1]
        ok = selfcheck(ptag)
        print("SELFCHECK_OK" if ok else "SELFCHECK_FAIL", flush=True)
    elif HAS_BPY:
        blender_main()
    else:
        print("This script needs Blender (bpy) for rendering, or --post-only / --selfcheck with venv python.")
