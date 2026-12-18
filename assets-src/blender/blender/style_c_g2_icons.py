#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_g2_icons.py -- G2 Batch 1 . Style C (hand-painted watercolor 3D) icons.

  icon_llk       : rounded wooden tray + round woven mat + 2 strawberries + 2 mandarins + 1 butterfly
  icon_monopoly  : rounded wooden board + little market cottage on a mossy knoll + 2 dice + gold coins + deed card + golden-fruit tree
  icon_gomoku    : REUSED from G0 C version (copy raw -> final, blend -> g2_icon_gomoku_*.blend, timings 0.0)

Reuses style_c_watercolor.py helpers (wc_mat / make_slab / lathe / ellipsoid / tube / curve_obj / make_slab /
wobble_line / round_rect_outline / catmull_rom / configure_render / area_light / point_light / set_world /
apply_camera / measure_bbox / refine_framing / postprocess) and the same light rig as G0 gomoku for family unity.
Cycles CPU threads=8 only. Deterministic (fixed seeds). Transparent background.

Usage:
  # preview (first run with --refit auto-fits ortho framing from a low-res day render, cached in frames.json)
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_icons.py -- \
      --subjects llk,monopoly --times day,night --preview --res 512 --samples 16 --tag _v1 --refit
  # final
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_icons.py -- \
      --subjects gomoku,llk,monopoly --times day,night --res 1024 --samples 64
  # self-check + 256 contact sheets (venv python)
  /home/ai_infra/venv/bin/python /root/game-art/blender/style_c_g2_icons.py --selfcheck

Writes only under /root/game-art/{blender,out/final/c_watercolor/icons,out/blend,work/g2_icons}.
"""
import sys
import os
import json
import math
import random
import time
import argparse
import shutil
import subprocess

ROOT = "/root/game-art"
WORK = os.path.join(ROOT, "work/g2_icons")
PREVIEW = os.path.join(WORK, "preview")
RAW_DIR = os.path.join(WORK, "raw")
CHECK_DIR = os.path.join(WORK, "check")
FINAL_DIR = os.path.join(ROOT, "out/final/c_watercolor/icons")
BLEND_DIR = os.path.join(ROOT, "out/blend")
G0_RAW = os.path.join(ROOT, "out/raw/c_watercolor")
THREADS = 8
SEED = 20261218
TARGET_SPAN = 0.836
POST_SUBJECT = "gomoku_icon"   # G0 low-texture icon post config (keeps icons crisp)

sys.path.insert(0, os.path.join(ROOT, "blender"))
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector, Quaternion
    from mathutils import noise as mnoise
    HAS_BPY = True
except Exception:
    HAS_BPY = False

PI = math.pi
SUBJECTS = ("llk", "monopoly")
ASSET = {"llk": "icon_llk", "monopoly": "icon_monopoly", "gomoku": "icon_gomoku"}

# camera: same orbit azimuth as G0 gomoku (offset x=0.14, root rot z=0.14 -> tray axes align with image axes);
# slightly lower elevation than gomoku (2.10 vs 2.30) so the tray contents read in 3D while staying "front rounded plaque".
CAM = {
    "llk": dict(target=(0.0, 0.0, 0.34), offset=(0.14, -1.0, 2.12), ortho=6.42, dist=14.0),
    "monopoly": dict(target=(0.0, 0.0, 0.40), offset=(0.14, -1.0, 2.12), ortho=6.55, dist=14.0),
}
FRAMES_JSON = os.path.join(WORK, "frames.json")


def log(*a):
    print(*a, flush=True)


def make_frame(subject):
    sp = CAM[subject]
    off = Vector(sp["offset"]).normalized()
    target = Vector(sp["target"])
    loc = target + off * sp["dist"]
    q = (-off).to_track_quat("-Z", "Y")
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=sp["ortho"], dist=sp["dist"],
                target=list(target), offset=list(sp["offset"]))


# ============================================================================
#  Shared palette / material helpers
# ============================================================================
MP_EM = {"monopoly": 1.0, "glass": 1.0}
MP_EXCL = ("mp_tray", "mp_tray_d", "mp_board", "mp_board_d", "mp_frame", "mp_leaf", "mp_leaf_hi", "mp_berry", "mp_gold",
           "mp_honey", "mp_shadow", "mp_spark")


def W(name, base, dark, light, edge, **kw):
    # global emission trim for the monopoly icon (tray/board/sprigs stay identical to G0 gomoku values)
    if "emission" in kw and name.startswith("mp_") and name not in MP_EXCL:
        kw["emission"] = kw["emission"] * (MP_EM["glass"] if "glass" in name else MP_EM["monopoly"])
    return C.wc_mat(name, base, dark, light, edge, **kw)


def subtree_mats(night, prefix):
    """Tray + board + shared decoration materials (day warm wood / night indigo + gold)."""
    if not night:
        P = dict(
            wood=("#D99B5C", "#B9763F", "#EDB879", "#96582E"),
            wood_d=("#B9763F", "#96582E", "#D99B5C", "#7A4524"),
            board=("#F5E5C2", "#E3CD9F", "#FCF2DC", "#C9AB76"),
            board_d=("#E3CD9F", "#C9AB76", "#F5E5C2", "#B08E5C"),
            frame=("#84552C", "#63391C", "#A06E3E", "#4E2C14"),
            leaf=("#5F9C6E", "#3F7E5C", "#8FBE84", "#2F6B4F"),
            leaf_hi=("#6FAA74", "#4A8A62", "#A6D094", "#37704F"),
            berry=("#C9483F", "#A6373C", "#F29089", "#82272B"),
            gold=("#E2A93B", "#C08A2E", "#F6D07A", "#9A6E24"),
            honey=("#E9AD45", "#C58A32", "#F8D48A", "#A66E24"),
            shadow=("#8A6A48", "#6E5236", "#A88A66", "#5A4028"),
            spark=("#FFE5A8", "#F6C77A", "#FFF3D0", "#D9A44E"),
        )
    else:
        P = dict(
            wood=("#27356E", "#131C46", "#3B4B8C", "#0E1638"),
            wood_d=("#1B2756", "#0E1638", "#2C3B79", "#080C24"),
            board=("#1E2B5E", "#111A42", "#2C3B79", "#0B1234"),
            board_d=("#16214E", "#0B1234", "#26346E", "#070B22"),
            frame=("#DFB774", "#B88D4C", "#F6D79C", "#8E6A34"),
            leaf=("#8FD3B0", "#5FA98A", "#C2EFD6", "#3E7E6C"),
            leaf_hi=("#A4E0C2", "#74BD9E", "#D4F5E4", "#4C8E7A"),
            berry=("#F194A6", "#D9657F", "#FFD0D6", "#B64962"),
            gold=("#F6C77A", "#D9A44E", "#FFE8B4", "#A9793C"),
            honey=("#F3C56B", "#D9A44E", "#FFE5A8", "#A9793C"),
            shadow=("#0B0F2A", "#060921", "#182046", "#040612"),
            spark=("#FFE5A8", "#F6C77A", "#FFF8DC", "#D9A44E"),
        )
    m = {}
    m["tray"] = W(prefix + "_tray", *P["wood"], emission=0.16 if not night else 0.13, mottle_scale=1.7, mottle_detail=4.0,
                  edge_fac=0.52, edge_blend=0.38, point_fac=0.30, bump=0.12, bump_scale=30.0, grain=0.24)
    m["tray_d"] = W(prefix + "_tray_d", *P["wood_d"], emission=0.14 if not night else 0.12, mottle_scale=2.0,
                    edge_fac=0.52, bump=0.12, bump_scale=30.0, grain=0.26)
    m["board"] = W(prefix + "_board", *P["board"], emission=0.22 if not night else 0.17, mottle_scale=1.5, mottle_detail=4.0,
                   edge_fac=0.44, edge_blend=0.38, point_fac=0.0, bump=0.09, bump_scale=38.0, grain=0.16)
    m["board_d"] = W(prefix + "_board_d", *P["board_d"], emission=0.20 if not night else 0.16, mottle_scale=2.0,
                     edge_fac=0.46, bump=0.09, bump_scale=38.0, grain=0.16)
    m["frame"] = W(prefix + "_frame", *P["frame"], emission=0.20 if not night else 0.62, mottle_scale=4.5, edge_fac=0.38,
                   edge_blend=0.30, bump=0.04, grain=0.16, rough=0.74, spec=0.18)
    m["leaf"] = W(prefix + "_leaf", *P["leaf"], emission=0.20 if not night else 0.34, mottle_scale=4.0, edge_fac=0.48,
                  bump=0.05, grain=0.16)
    m["leaf_hi"] = W(prefix + "_leaf_hi", *P["leaf_hi"], emission=0.22 if not night else 0.36, mottle_scale=4.0,
                     edge_fac=0.46, bump=0.05, grain=0.16)
    m["berry"] = W(prefix + "_berry", *P["berry"], emission=0.22 if not night else 0.58, mottle_scale=4.0, edge_fac=0.46,
                   bump=0.05, grain=0.14)
    m["gold"] = W(prefix + "_gold", *P["gold"], emission=0.30 if not night else 0.85, mottle_scale=4.0, edge_fac=0.42,
                  bump=0.05, grain=0.16, rough=0.62, spec=0.30)
    m["honey"] = W(prefix + "_honey", *P["honey"], emission=0.28 if not night else 0.75, mottle_scale=4.0, edge_fac=0.44,
                   bump=0.05, grain=0.14, rough=0.7, spec=0.2)
    m["shadow"] = W(prefix + "_shadow", *P["shadow"], rough=0.96, spec=0.03, mottle_scale=4.0, mottle_detail=2.0,
                    edge_fac=0.3, bump=0.0, grain=0.10, emission=0.10 if not night else 0.07)
    m["spark"] = C.emission_mat(prefix + "_spark", "#FFE5A8" if night else "#F3C56B", 1.9 if night else 0.9)
    return m


def sprig(tag, root, sx, sy, z, m_leaf, m_berry, m_stem, rng, base=1.80, reach=2.04):
    """Small hand-painted leaf+berry corner sprig (echoes G0 gomoku corners)."""
    d = Vector((sx, sy)).normalized()
    p = Vector((-d.y, d.x))
    pts = []
    for rr, dz in ((base, 0.018), (base + 0.10 * 0.5, 0.026), (reach, 0.022)):
        pts.append((sx * rr, sy * rr, z + dz))
    C.curve_obj(tag + "_stem", C.catmull_rom(pts, 5), 0.016, m_stem, parent=root, resolution=1)
    for lk, (rr, off, ang, ll) in enumerate(((base + 0.10, 0.085, 0.95, 0.20), (base + 0.10, -0.085, -0.95, 0.20),
                                             (reach + 0.015, 0.0, 0.0, 0.16))):
        base2 = Vector((sx * rr, sy * rr))
        ldir = (d * math.cos(ang) + p * math.sin(ang)).normalized()
        cen = base2 + p * off + ldir * (ll * 0.5)
        az = math.atan2(ldir.y, ldir.x)
        C.ellipsoid("%s_leaf_%d" % (tag, lk), (cen.x, cen.y, z + 0.030), (ll * 0.68, 0.060, 0.028), m_leaf,
                    rot=(0.0, 0.0, az), wobble=0.08, seed=rng.uniform(0, 20), segs=18, rings=10, parent=root)
    C.ellipsoid(tag + "_berry", (sx * (reach + 0.035), sy * (reach + 0.035), z + 0.052), (0.060, 0.060, 0.050), m_berry,
                wobble=0.07, seed=rng.uniform(0, 20), segs=18, rings=10, parent=root)


# ============================================================================
#  ICON_LLK  --  paired fruit tray
# ============================================================================
def _prof_r(prof, z):
    for i in range(len(prof) - 1):
        r0, z0 = prof[i]
        r1, z1 = prof[i + 1]
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return r0 + (r1 - r0) * t
    return 0.0


STRAW_PROF = [(0.0, -0.60), (0.09, -0.56), (0.21, -0.47), (0.33, -0.35), (0.41, -0.20), (0.44, -0.05),
              (0.43, 0.09), (0.39, 0.22), (0.31, 0.33), (0.20, 0.42), (0.10, 0.47), (0.0, 0.48)]


def add_strawberry(root, tag, pos, rot, mats, rng, night):
    body_m, seed_m, leaf_m, leaf_hi, stem_m, glint_m = mats
    e = C.add_empty("sb_" + tag, pos, rot, parent=root)
    C.lathe("sb_body_" + tag, STRAW_PROF, body_m, segs=36, loc=(0, 0, 0), parent=e, wobble=0.030,
            seed=rng.uniform(0, 20))
    # seeds: staggered rings on the body
    for ri, zz in enumerate((-0.42, -0.29, -0.15, -0.01, 0.13, 0.27, 0.36)):
        rr = _prof_r(STRAW_PROF, zz)
        if rr <= 0.05:
            continue
        n = 6
        for k in range(n):
            th = 2 * PI * (k + 0.5 * (ri % 2)) / n + ri * 0.31
            rad = Vector((math.cos(th), math.sin(th), 0.22)).normalized()
            pp = (rr * math.cos(th) * 1.005, rr * math.sin(th) * 1.005, zz)
            C.ellipsoid("sb_seed_%s_%d_%d" % (tag, ri, k), pp, (0.033, 0.028, 0.016), seed_m,
                        quat=rad.to_track_quat("Z", "Y"), segs=10, rings=6, parent=e)
    # calyx leaves (two rings, drooping)
    for k in range(6):
        ang = 2 * PI * k / 6 + rng.uniform(-0.10, 0.10)
        C.ellipsoid("sb_cal_%s_%d" % (tag, k), (0.21 * math.cos(ang), 0.21 * math.sin(ang), 0.452),
                    (0.265, 0.100, 0.034), leaf_m, rot=(0.0, 0.34 + rng.uniform(-0.06, 0.06), ang),
                    wobble=0.08, seed=rng.uniform(0, 20), segs=20, rings=10, parent=e)
    for k in range(5):
        ang = 2 * PI * k / 5 + 0.4
        C.ellipsoid("sb_cal2_%s_%d" % (tag, k), (0.11 * math.cos(ang), 0.11 * math.sin(ang), 0.492),
                    (0.155, 0.068, 0.030), leaf_hi, rot=(0.0, 0.10, ang), wobble=0.07, seed=rng.uniform(0, 20),
                    segs=16, rings=8, parent=e)
    # little stem
    C.ellipsoid("sb_stem_" + tag, (0.02, 0.01, 0.545), (0.052, 0.050, 0.115), stem_m, rot=(0.28, 0.20, 0.0),
                wobble=0.05, seed=3.0, segs=16, rings=10, parent=e)
    # painted watercolour glints on the camera-facing belly
    g1 = Vector((-0.34, -0.90, 0.28)).normalized()
    C.ellipsoid("sb_glint_" + tag, (-0.165, -0.395, 0.075), (0.115, 0.062, 0.024), glint_m,
                quat=g1.to_track_quat("Z", "Y"), segs=18, rings=10, parent=e)
    g2 = Vector((0.30, -0.92, 0.10)).normalized()
    C.ellipsoid("sb_glint2_" + tag, (0.145, -0.400, -0.115), (0.048, 0.032, 0.020), glint_m,
                quat=g2.to_track_quat("Z", "Y"), segs=14, rings=8, parent=e)
    return e


def add_mandarin(root, tag, pos, mats, rng, night, leaf_side=1.0, blossom=True):
    body_m, pore_m, leaf_m, leaf_hi, stem_m, glint_m, petal_m, center_m = mats
    e = C.add_empty("md_" + tag, pos, (0.0, 0.0, rng.uniform(-0.3, 0.3)), parent=root)
    R = 0.505
    C.ellipsoid("md_body_" + tag, (0.0, 0.0, 0.02), (R, R * 0.975, R * 0.92), body_m, wobble=0.030,
                seed=rng.uniform(0, 20), subsurf=1, segs=40, rings=24, parent=e)
    # peel pores (upper hemisphere only)
    for k in range(18):
        th = rng.uniform(0, 2 * PI)
        ph = rng.uniform(0.12, 1.15)
        d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
        pp = (d.x * R * 0.998, d.y * R * 0.975 * 0.998, 0.02 + d.z * R * 0.92 * 0.998)
        C.ellipsoid("md_pore_%s_%d" % (tag, k), pp, (0.030, 0.030, 0.012), pore_m,
                    quat=d.to_track_quat("Z", "Y"), segs=10, rings=6, parent=e)
    # dimple star + tiny stem on top
    C.ellipsoid("md_nub_" + tag, (0.0, 0.0, 0.02 + R * 0.92 + 0.015), (0.075, 0.075, 0.050), stem_m,
                wobble=0.08, seed=rng.uniform(0, 20), segs=16, rings=10, parent=e)
    for k in range(5):
        ang = 2 * PI * k / 5 + 0.2
        C.ellipsoid("md_star_%s_%d" % (tag, k), (0.115 * math.cos(ang), 0.115 * math.sin(ang), 0.02 + R * 0.92 + 0.008),
                    (0.095, 0.046, 0.024), leaf_m, rot=(0.0, 0.22, ang), wobble=0.06, seed=rng.uniform(0, 20),
                    segs=14, rings=8, parent=e)
    # leaf (one big, one small) attached near the top, sweeping sideways
    for lk, (ox, oy, oz, sx, sy, sz, rx, ry, rz, lm) in enumerate((
            (0.24 * leaf_side, 0.06, 0.02 + R * 0.92 + 0.015, 0.37, 0.155, 0.050, 0.30, 0.26 * leaf_side, 0.55 * leaf_side, leaf_m),
            (0.14 * leaf_side, 0.17, 0.02 + R * 0.92 + 0.020, 0.24, 0.110, 0.042, 0.38, 0.10 * leaf_side, 0.95 * leaf_side, leaf_hi))):
        C.ellipsoid("md_leaf_%s_%d" % (tag, lk), (ox, oy, oz), (sx, sy, sz), lm, rot=(rx, ry, rz),
                    wobble=0.10, seed=rng.uniform(0, 20), segs=22, rings=10, parent=e)
    # little blossom
    if blossom:
        bc = Vector((0.14, -0.16, 0.02 + R * 0.92 * 0.985))
        for k in range(5):
            ang = 2 * PI * k / 5
            C.ellipsoid("md_bl_%s_%d" % (tag, k), (bc.x + 0.070 * math.cos(ang), bc.y + 0.070 * math.sin(ang), bc.z + 0.012),
                        (0.066, 0.046, 0.022), petal_m, rot=(0.15, 0.0, ang), wobble=0.06, seed=rng.uniform(0, 20),
                        segs=14, rings=8, parent=e)
        C.ellipsoid("md_blc_" + tag, (bc.x, bc.y, bc.z + 0.030), (0.042, 0.042, 0.028), center_m, segs=14, rings=8, parent=e)
    # painted glint
    gd = Vector((-0.30, -0.52, 0.80)).normalized()
    C.ellipsoid("md_glint_" + tag, (gd.x * R * 1.0, gd.y * R * 0.97, 0.02 + gd.z * R * 0.955),
                (0.125, 0.070, 0.026), glint_m, quat=gd.to_track_quat("Z", "Y"), segs=18, rings=10, parent=e)
    return e


def add_butterfly_flat(root, tag, pos, wing_a, wing_b, dot, glint, body, rng):
    e = C.add_empty("bf_" + tag, pos, (0.10, -0.08, 0.20), parent=root)
    e.scale = (1.30, 1.30, 1.15)
    for sgn, ry in ((-1.0, 0.42), (1.0, -0.42)):
        C.ellipsoid("bf_uw_%s_%d" % (tag, int(sgn)), (sgn * 0.250, 0.110, 0.0), (0.305, 0.240, 0.046), wing_a,
                    rot=(0.0, 0.0, ry), wobble=0.09, seed=rng.uniform(0, 20), segs=24, rings=12, parent=e)
        C.ellipsoid("bf_lw_%s_%d" % (tag, int(sgn)), (sgn * 0.170, -0.160, 0.008), (0.205, 0.175, 0.040), wing_b,
                    rot=(0.0, 0.0, sgn * 0.30), wobble=0.09, seed=rng.uniform(0, 20), segs=22, rings=12, parent=e)
        C.ellipsoid("bf_dot_%s_%d" % (tag, int(sgn)), (sgn * 0.325, 0.175, 0.040), (0.082, 0.070, 0.022), dot,
                    rot=(0.0, 0.0, ry), segs=16, rings=8, parent=e)
        C.ellipsoid("bf_dot2_%s_%d" % (tag, int(sgn)), (sgn * 0.185, -0.175, 0.042), (0.054, 0.047, 0.018), dot,
                    rot=(0.0, 0.0, sgn * 0.30), segs=14, rings=8, parent=e)
        C.ellipsoid("bf_gl_%s_%d" % (tag, int(sgn)), (sgn * 0.300, 0.205, 0.047), (0.048, 0.034, 0.016), glint,
                    rot=(0.0, 0.0, ry), segs=12, rings=8, parent=e)
        pts = [(sgn * 0.035, 0.225, 0.035), (sgn * 0.090, 0.330, 0.060), (sgn * 0.155, 0.405, 0.072)]
        C.curve_obj("bf_ant_%s_%d" % (tag, int(sgn)), C.catmull_rom(pts, 5), 0.016, body, parent=e, resolution=1)
    C.ellipsoid("bf_thorax_" + tag, (0.0, 0.0, 0.030), (0.050, 0.165, 0.050), body, wobble=0.06, seed=2.0, segs=18, rings=10, parent=e)
    C.ellipsoid("bf_head_" + tag, (0.0, 0.190, 0.036), (0.052, 0.050, 0.046), body, segs=16, rings=10, parent=e)
    return e


def build_llk_icon(fr):
    rng = random.Random(SEED + 211)
    night = C.NIGHT
    root = C.add_empty("llk_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.14))
    tm = subtree_mats(night, "llk")
    ZT = 0.21
    # ---- rounded thick wooden tray (same slab grammar as G0 gomoku) --------
    C.make_slab("llk_tray", 5.25, 5.25, 0.42, 0.64, tm["tray"], tm["tray_d"], loc=(0, 0, 0), parent=root,
                bevel=0.065, bevel_segs=4, n=10, wobble=0.009, rng=rng)
    # hand-painted wobbly border line on the wooden rim
    frame_pts = C.round_rect_outline(4.96, 4.96, 0.56, n=10)
    frame_w = []
    for (x, y) in frame_pts:
        wx = 0.011 * mnoise.noise(Vector((x * 1.1 + 3.1, y * 1.1 + 0.7, 2.2)))
        wy = 0.011 * mnoise.noise(Vector((x * 1.1 + 8.3, y * 1.1 + 4.9, 5.6)))
        frame_w.append((x + wx, y + wy, ZT + 0.016))
    C.curve_obj("llk_rim_line", frame_w, 0.028, tm["frame"], parent=root, resolution=2, cyclic=True)
    # ---- round woven mat --------------------------------------------------
    if not night:
        mat_c = ("#F6E7C4", "#E7CFA2", "#FCF3DD", "#CFAF7C")
        ring_c = ("#D9B77E", "#C6A268", "#EFD7A8", "#B08A54")
    else:
        mat_c = ("#232F63", "#141C46", "#34437F", "#0C1336")
        ring_c = ("#E8C482", "#C79B56", "#FFE2A6", "#A67A3A")
    mat_m = W("llk_mat", *mat_c, emission=0.22 if not night else 0.17, mottle_scale=1.5, mottle_detail=4.0,
              edge_fac=0.44, edge_blend=0.38, bump=0.10, bump_scale=34.0, grain=0.16)
    C.lathe("llk_mat", [(0.0, 0.0), (2.10, 0.0), (2.19, 0.03), (2.19, 0.07), (2.10, 0.10), (1.2, 0.105), (0.0, 0.105)],
            mat_m, segs=64, loc=(0, 0, ZT), wobble=0.010, seed=3.7, parent=root)
    ring_m = W("llk_ring", *ring_c, emission=0.14 if not night else 0.55, mottle_scale=4.5, edge_fac=0.38, bump=0.04,
               grain=0.14, rough=0.8, spec=0.12)
    for ri, rr in enumerate((0.60, 1.05, 1.50, 1.94)):
        pts = []
        for k in range(60):
            th = 2 * PI * k / 60
            w = 0.020 * math.sin(th * 3 + ri * 1.3) + 0.012 * math.sin(th * 7 + ri * 0.7)
            pts.append(((rr + w) * math.cos(th), (rr + w) * math.sin(th), ZT + 0.112))
        C.curve_obj("llk_ring_%d" % ri, pts, 0.019, ring_m, parent=root, resolution=2, cyclic=True)
    for k in range(28):
        th = 2 * PI * k / 28
        w0 = 0.018 * math.sin(th * 3 + 0.4)
        p0 = ((1.995 + w0) * math.cos(th), (1.995 + w0) * math.sin(th), ZT + 0.112)
        p1 = ((2.105 + w0) * math.cos(th), (2.105 + w0) * math.sin(th), ZT + 0.110)
        C.curve_obj("llk_stitch_%d" % k, [p0, p1], 0.016, ring_m, parent=root, resolution=1)

    # corner sprigs on the wooden rim
    for ci, (sx, sy) in enumerate(((-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0))):
        sprig("llk_sprig_%d" % ci, root, sx, sy, ZT + 0.010, tm["leaf"], tm["berry"], tm["leaf"], rng, base=1.84, reach=2.06)

    # ---- fruit materials ---------------------------------------------------
    if not night:
        berry_m = W("llk_berry", "#C66360", "#A44D4D", "#EA9A90", "#7E3C3C", rough=0.52, spec=0.24, mottle_scale=2.4,
                    mottle_detail=3.5, edge_fac=0.66, edge_blend=0.42, edge_lo=0.42, edge_hi=0.94, point_fac=0.18, bump=0.07,
                    bump_scale=30.0, grain=0.16, emission=0.20)
        seed_m = W("llk_seed", "#F7DC9E", "#E8C57A", "#FFF0C8", "#C9A05A", rough=0.6, spec=0.2, mottle_scale=5.0,
                   edge_fac=0.35, bump=0.03, grain=0.10, emission=0.32)
        leaf_m = tm["leaf"]
        leaf_hi = tm["leaf_hi"]
        stem_m = W("llk_stem", "#7A5A3C", "#5E4229", "#9C7A55", "#47301C", emission=0.16, mottle_scale=4.0, edge_fac=0.45,
                   bump=0.05, grain=0.14)
        glint_m = C.emission_mat("llk_glint_sb", "#FFE7DA", 1.35)
        orange_m = W("llk_orange", "#E3A658", "#C48644", "#F3CE92", "#A66D38", rough=0.54, spec=0.22, mottle_scale=2.6,
                     mottle_detail=3.6, edge_fac=0.66, edge_blend=0.42, edge_lo=0.42, edge_hi=0.94, point_fac=0.16, bump=0.09,
                     bump_scale=28.0, grain=0.18, emission=0.22)
        pore_m = W("llk_pore", "#CC9148", "#B37B3C", "#E8B96C", "#956032", rough=0.6, spec=0.18, mottle_scale=5.0,
                   edge_fac=0.35, bump=0.03, grain=0.10, emission=0.20)
        petal_m = W("llk_petal", "#FFF6E4", "#EAD9BC", "#FFFEFA", "#CDB58C", emission=0.34, mottle_scale=4.0, edge_fac=0.4,
                    bump=0.03, grain=0.10)
        center_m = tm["honey"]
        glint_o = C.emission_mat("llk_glint_or", "#FFF0CC", 1.25)
        bf_a = W("llk_bf_a", "#F3C56B", "#D9A44E", "#FBE2A4", "#B9823C", emission=0.28, mottle_scale=4.0, edge_fac=0.5,
                 bump=0.05, grain=0.12)
        bf_b = W("llk_bf_b", "#EFA5AC", "#D98490", "#FCD4D4", "#B96470", emission=0.28, mottle_scale=4.0, edge_fac=0.5,
                 bump=0.05, grain=0.12)
        bf_dot = W("llk_bf_dot", "#FFF3D6", "#EAD7B2", "#FFFDF4", "#CDB58C", emission=0.55, mottle_scale=4.0, edge_fac=0.36,
                   bump=0.03, grain=0.1)
        bf_glint = C.emission_mat("llk_bf_glint", "#FFF8E6", 1.5)
        bf_body = W("llk_bf_body", "#5A4030", "#3E2C20", "#7A5A42", "#2E1F16", emission=0.16, rough=0.7, spec=0.16,
                    mottle_scale=4.0, edge_fac=0.46, bump=0.04, grain=0.12)
    else:
        berry_m = W("llk_berry", "#D26470", "#A84456", "#F59CA8", "#6E2A3E", rough=0.50, spec=0.26, mottle_scale=2.4,
                    mottle_detail=3.5, edge_fac=0.66, edge_blend=0.42, edge_lo=0.42, edge_hi=0.94, point_fac=0.18, bump=0.07,
                    bump_scale=30.0, grain=0.16, emission=0.34)
        seed_m = W("llk_seed", "#F6D9A0", "#D9B47A", "#FFEFC8", "#B58A52", rough=0.6, spec=0.2, mottle_scale=5.0,
                   edge_fac=0.35, bump=0.03, grain=0.10, emission=0.55)
        leaf_m = tm["leaf"]
        leaf_hi = tm["leaf_hi"]
        stem_m = W("llk_stem", "#C99C68", "#A37A4C", "#EAC590", "#7E5A34", emission=0.38, mottle_scale=4.0, edge_fac=0.45,
                   bump=0.05, grain=0.14)
        glint_m = C.emission_mat("llk_glint_sb", "#FFE2E8", 1.6)
        orange_m = W("llk_orange", "#E9B465", "#C58A3F", "#F9D390", "#9C642C", rough=0.52, spec=0.24, mottle_scale=2.6,
                     mottle_detail=3.6, edge_fac=0.66, edge_blend=0.42, edge_lo=0.42, edge_hi=0.94, point_fac=0.16, bump=0.09,
                     bump_scale=28.0, grain=0.18, emission=0.34)
        pore_m = W("llk_pore", "#D6A052", "#B07A36", "#EFC478", "#8C5A26", rough=0.6, spec=0.18, mottle_scale=5.0,
                   edge_fac=0.35, bump=0.03, grain=0.10, emission=0.34)
        petal_m = W("llk_petal", "#FFF1DE", "#E3D3C4", "#FFF9EE", "#BFB2C4", emission=0.42, mottle_scale=4.0, edge_fac=0.4,
                    bump=0.03, grain=0.10)
        center_m = tm["honey"]
        glint_o = C.emission_mat("llk_glint_or", "#FFF3D6", 1.7)
        bf_a = W("llk_bf_a", "#E9B45A", "#C9913F", "#F8D48A", "#A9793C", emission=0.36, mottle_scale=4.0, edge_fac=0.5,
                 bump=0.05, grain=0.12)
        bf_b = W("llk_bf_b", "#E27E92", "#BF5C74", "#F6B0BC", "#9E445C", emission=0.40, mottle_scale=4.0, edge_fac=0.5,
                 bump=0.05, grain=0.12)
        bf_dot = W("llk_bf_dot", "#FFEBC2", "#E6CE9E", "#FFF7E0", "#CDB58C", emission=0.80, mottle_scale=4.0, edge_fac=0.36,
                   bump=0.03, grain=0.1)
        bf_glint = C.emission_mat("llk_bf_glint", "#FFF8E6", 1.45)
        bf_body = W("llk_bf_body", "#3A3352", "#262240", "#5A527A", "#1A1830", emission=0.22, rough=0.7, spec=0.16,
                    mottle_scale=4.0, edge_fac=0.46, bump=0.04, grain=0.12)

    # ---- placement: 2 strawberries (left column) + 2 mandarins (right column) ----
    sb_mats = (berry_m, seed_m, leaf_m, leaf_hi, stem_m, glint_m)
    md_mats = (orange_m, pore_m, leaf_m, leaf_hi, stem_m, glint_o, petal_m, center_m)
    sb_pos = [(-1.27, 0.80, ZT + 0.73, (-1.00, 0.10, 0.24)), (-1.30, -0.82, ZT + 0.73, (-1.04, -0.08, -0.20))]
    md_pos = [(1.13, 0.76, ZT + 0.44, -1.0, True), (1.16, -0.80, ZT + 0.44, 1.0, False)]
    # painted contact shadows (soft wash under each fruit)
    for i, (x, y, z, r) in enumerate(sb_pos):
        C.ellipsoid("llk_sh_sb_%d" % i, (x - 0.06, y + 0.07, ZT + 0.116), (0.46, 0.44, 0.014), tm["shadow"],
                    rot=(0, 0, 0.2), wobble=0.08, seed=rng.uniform(0, 20), segs=26, rings=12, parent=root)
    for i, (x, y, z, ls, bl) in enumerate(md_pos):
        C.ellipsoid("llk_sh_md_%d" % i, (x - 0.07, y + 0.08, ZT + 0.116), (0.52, 0.50, 0.014), tm["shadow"],
                    rot=(0, 0, 0.0), wobble=0.08, seed=rng.uniform(0, 20), segs=26, rings=12, parent=root)
    for i, (x, y, z, rot) in enumerate(sb_pos):
        add_strawberry(root, "a" if i == 0 else "b", (x, y, z), rot, sb_mats, rng, night)
    for i, (x, y, z, ls, bl) in enumerate(md_pos):
        add_mandarin(root, "a" if i == 0 else "b", (x, y, z), md_mats, rng, night, leaf_side=ls, blossom=bl)

    # ---- butterfly hovering at the centre, above the tray ---------------------
    C.ellipsoid("llk_sh_bf", (0.00, 0.10, ZT + 0.116), (0.40, 0.34, 0.012), tm["shadow"], rot=(0, 0, 0.3),
                wobble=0.10, seed=6.0, segs=26, rings=12, parent=root)
    add_butterfly_flat(root, "c", (0.02, 0.10, ZT + 0.105 + 0.70), bf_a, bf_b, bf_dot, bf_glint, bf_body, rng)

    # ---- honey-dot / sparkle trail from the butterfly toward the front --------
    trail = [(0.10, -0.28, 0.052), (0.32, -0.66, 0.046), (0.16, -1.02, 0.042), (0.40, -1.38, 0.036),
             (0.20, -1.70, 0.030), (0.36, -1.98, 0.024)]
    for i, (x, y, s) in enumerate(trail):
        C.ellipsoid("llk_trail_%d" % i, (x, y, ZT + 0.122), (s, s, 0.020), tm["spark"], segs=16, rings=8, parent=root)

    # night: a few fireflies hovering around the tray corners / butterfly
    if night:
        fire_m = C.emission_mat("llk_fire", "#FFE08A", 2.6)
        for i, (x, y, z, r) in enumerate(((1.86, 1.42, ZT + 0.88, 0.050), (-1.62, 1.78, ZT + 0.62, 0.042),
                                           (-0.62, -1.78, ZT + 0.55, 0.040), (1.92, -1.62, ZT + 0.50, 0.036),
                                           (-1.96, -1.55, ZT + 0.72, 0.044))):
            f = C.ellipsoid("llk_fire_%d" % i, (x, y, z), (r, r, r), fire_m, segs=14, rings=8, parent=root)
            f.visible_shadow = False
            f.visible_diffuse = False
            f.visible_glossy = False


# ============================================================================
#  ICON_MONOPOLY  --  market cottage + dice + coins + deed
# ============================================================================
def _mound_z(x, y, mc=(0.18, 0.52, 0.31), ms=(1.47, 1.22, 0.60)):
    u = (x - mc[0]) / ms[0]
    v = (y - mc[1]) / ms[1]
    q = 1.0 - u * u - v * v
    if q <= 0:
        return mc[2]
    return mc[2] + ms[2] * math.sqrt(q)


def add_die(root, tag, pos, rot_z, L, m_body, m_pip, top, front, rng):
    e = C.add_empty("die_" + tag, pos, (0.0, 0.0, rot_z), parent=root)
    h = L / 2.0
    verts = [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    C.mesh_obj("die_body_" + tag, verts, faces, m_body, loc=(0, 0, 0), parent=e, bevel=L * 0.105, bevel_segs=4,
               smooth=True, weighted=True)
    a = 0.315 * L
    pr = 0.092 * L
    th = 0.44 * pr
    pat = {
        1: [(0.0, 0.0)],
        2: [(-a, a), (a, -a)],
        3: [(-a, a), (0.0, 0.0), (a, -a)],
        4: [(-a, -a), (a, -a), (-a, a), (a, a)],
        5: [(-a, -a), (a, -a), (0.0, 0.0), (-a, a), (a, a)],
        6: [(-a, -a), (a, -a), (-a, 0.0), (a, 0.0), (-a, a), (a, a)],
    }
    for k, (px, py) in enumerate(pat[top]):
        C.ellipsoid("die_%s_t%d" % (tag, k), (px, py, h - 0.006), (pr, pr, th), m_pip, segs=20, rings=10, parent=e)
    for k, (px, pz) in enumerate(pat[front]):
        C.ellipsoid("die_%s_f%d" % (tag, k), (px, -(h - 0.006), pz), (pr, pr, th), m_pip, rot=(PI / 2.0, 0.0, 0.0),
                    segs=20, rings=10, parent=e)
    return e


def add_coin(root, tag, pos, radius, rot_z, m_gold, m_rim, m_emb, m_glint, rng):
    e = C.add_empty("coin_" + tag, pos, (0.0, 0.0, rot_z), parent=root)
    R = radius
    prof = [(0.0, 0.0), (R * 0.93, 0.0), (R, 0.020), (R, 0.060), (R * 0.94, 0.084), (R * 0.80, 0.094), (0.0, 0.096)]
    C.lathe("coin_body_" + tag, prof, m_gold, segs=40, loc=(0, 0, 0), parent=e, wobble=0.016, seed=rng.uniform(0, 20))
    pts = []
    for k in range(40):
        th = 2 * PI * k / 40
        rr = R * 0.80
        pts.append((rr * math.cos(th), rr * math.sin(th), 0.104))
    C.curve_obj("coin_rim_" + tag, pts, 0.026, m_rim, parent=e, resolution=2, cyclic=True)
    for k, rz in enumerate((0.0, PI / 2.0)):
        C.ellipsoid("coin_emb_%s_%d" % (tag, k), (0.0, 0.0, 0.102), (R * 0.40, R * 0.125, 0.026), m_emb,
                    rot=(0.0, 0.0, rz), segs=18, rings=8, parent=e)
    C.ellipsoid("coin_dot_" + tag, (0.0, 0.0, 0.108), (R * 0.14, R * 0.14, 0.030), m_emb, segs=16, rings=8, parent=e)
    C.ellipsoid("coin_gl_" + tag, (-R * 0.36, R * 0.42, 0.112), (0.075, 0.042, 0.022), m_glint,
                rot=(0.0, 0.0, 0.7), segs=16, rings=8, parent=e)
    return e


def add_tree(root, pos, mats, rng, night, zt=0.273):
    trunk_m, fol_m, fol_hi_m, fruit_m, leaf_m, glint_tree = mats
    x0, y0 = pos
    C.tube("mp_tree_trunk", [(x0, y0, zt - 0.02), (x0 + 0.02, y0 + 0.01, zt + 0.24), (x0, y0, zt + 0.48)],
           [0.115, 0.090, 0.070], trunk_m, segs=12, steps=5, parent=root)
    lobes = ((0.00, 0.02, 0.72, 0.450, 0.430, 0.430, 0.0), (-0.27, 0.15, 0.55, 0.290, 0.275, 0.270, 1.0),
             (0.24, -0.20, 0.53, 0.300, 0.290, 0.285, 2.0), (0.03, -0.02, 1.02, 0.270, 0.260, 0.245, 3.0))
    for k, (dx, dy, dz, sx, sy, sz, sd) in enumerate(lobes):
        C.ellipsoid("mp_tree_fol_%d" % k, (x0 + dx, y0 + dy, zt + dz), (sx, sy, sz), fol_m if k != 3 else fol_hi_m,
                    wobble=0.06, seed=10.0 + sd * 3.1, segs=30, rings=18, subsurf=1, parent=root)
    # golden fruits on the crown
    for k, (dx, dy, dz, r) in enumerate(((-0.15, 0.32, 1.05, 0.094), (0.22, 0.26, 1.11, 0.086), (-0.33, -0.14, 0.87, 0.090),
                                          (0.37, 0.10, 0.85, 0.080), (0.02, 0.45, 0.81, 0.084), (-0.16, 0.28, 0.57, 0.080))):
        C.ellipsoid("mp_tree_fruit_%d" % k, (x0 + dx, y0 + dy, zt + dz), (r, r, r * 0.95), fruit_m,
                    wobble=0.07, seed=rng.uniform(0, 20), segs=18, rings=10, parent=root)
        C.ellipsoid("mp_tree_fgl_%d" % k, (x0 + dx - r * 0.32, y0 + dy + r * 0.30, zt + dz + r * 0.62),
                    (r * 0.34, r * 0.26, r * 0.16), glint_tree, segs=12, rings=6, parent=root)
    for k, (dx, dy, dz, rz) in enumerate(((-0.12, 0.05, 1.26, 0.5), (0.16, -0.06, 1.22, -0.6), (0.34, 0.16, 1.04, -1.0))):
        C.ellipsoid("mp_tree_leaf_%d" % k, (x0 + dx, y0 + dy, zt + dz), (0.190, 0.080, 0.036), leaf_m,
                    rot=(0.25, 0.0, rz), wobble=0.08, seed=rng.uniform(0, 20), segs=18, rings=8, parent=root)


def build_monopoly_icon(fr):
    rng = random.Random(SEED + 307)
    night = C.NIGHT
    MP_EM["monopoly"], MP_EM["glass"] = (0.70, 0.55) if not night else (0.56, 0.62)
    root = C.add_empty("mp_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.14))
    tm = subtree_mats(night, "mp")
    ZT = 0.21
    # ---- rounded tray + inset board ----------------------------------------
    C.make_slab("mp_tray", 5.25, 5.25, 0.42, 0.64, tm["tray"], tm["tray_d"], loc=(0, 0, 0), parent=root,
                bevel=0.065, bevel_segs=4, n=10, wobble=0.009, rng=rng)
    C.make_slab("mp_board", 4.86, 4.86, 0.086, 0.46, tm["board"], tm["board_d"], loc=(0, 0, 0.23), parent=root,
                bevel=0.034, bevel_segs=3, n=10, wobble=0.007, rng=rng)
    ZB = 0.23 + 0.043
    frame_pts = C.round_rect_outline(4.42, 4.42, 0.36, n=10)
    frame_w = []
    for (x, y) in frame_pts:
        wx = 0.011 * mnoise.noise(Vector((x * 1.1 + 3.1, y * 1.1 + 0.7, 2.2)))
        wy = 0.011 * mnoise.noise(Vector((x * 1.1 + 8.3, y * 1.1 + 4.9, 5.6)))
        frame_w.append((x + wx, y + wy, ZB + 0.020))
    C.curve_obj("mp_frame", frame_w, 0.038, tm["frame"], parent=root, resolution=2, cyclic=True)
    for ci, (sx, sy) in enumerate(((-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0))):
        sprig("mp_sprig_%d" % ci, root, sx, sy, ZB + 0.008, tm["leaf"], tm["berry"], tm["leaf"], rng, base=1.82, reach=2.04)

    # ---- colour set ---------------------------------------------------------
    if not night:
        wall_c = ("#F8EACF", "#E3CCA4", "#FEF7E8", "#C7A878")
        roof_c = ("#CC7440", "#A6532C", "#EBA06A", "#7E3A20")
        roofline_c = ("#A8582E", "#8E4624", "#C97A4C", "#71351C")
        trim_c = ("#D99B5C", "#B9763F", "#EDB879", "#96582E")
        door_c = ("#C97F45", "#A45F2E", "#E5A46A", "#7E4420")
        glass_c = ("#F8D27E", "#E3AE52", "#FFF0C4", "#C88C3C")
        chim_c = ("#C77A46", "#A45B32", "#E2A06E", "#7E4224")
        smoke_c = ("#FFF6E4", "#E8DCC8", "#FFFFFF", "#D0C0A8")
        mound_c = ("#7FAE72", "#5A8F62", "#A9CF98", "#3E6E4E")
        aw_h = ("#E9A94F", "#C9863A", "#F8CE86", "#A2662A")
        aw_c = ("#E89890", "#CC7572", "#F8C2B8", "#A6545A")
        die_c = ("#FFF9EA", "#E9D8B8", "#FFFEF6", "#C4A67C")
        pip_c = ("#5A3A2A", "#3E261B", "#7A5238", "#2E1B12")
        coin_c = ("#E9B24E", "#C98A32", "#F9D98A", "#A56A24")
        coin_rim_c = ("#F6CF7E", "#DBA94E", "#FFE9B4", "#B9823A")
        deed_c = ("#FAEFD6", "#EAD8B4", "#FFFAEC", "#CDB183")
        seal_c = ("#C9483F", "#A6373C", "#F29089", "#82272B")
        glyph_c = ("#D9924E", "#B57034", "#F2B878", "#8E5226")
        glyph_roof_c = ("#C95B55", "#A63F3F", "#EE8A7E", "#7C2C34")
        stone_c = ("#EFE2C6", "#D6C4A0", "#FBF3E0", "#BBA47C")
        trunk_c = ("#9A6B48", "#7A4F33", "#BD8E66", "#5E3B24")
        fol_c = ("#6FA672", "#4C8560", "#A4CF96", "#356B4C")
        fol_hi_c = ("#86B97C", "#5F9C6E", "#B8DBA4", "#427A56")
        fruit_c = ("#E9B24E", "#C98A32", "#F9D98A", "#A56A24")
        path_c = ("#D9A45C", "#BD8642", "#F0C684", "#986832")
        glint_glass = C.emission_mat("mp_glint_glass", "#FFF8E0", 1.25)
        glint_gold = C.emission_mat("mp_glint_gold", "#FFF3CC", 1.10)
        glass_em = 0.72
        gold_em = 0.32
        frame_em = 0.30
    else:
        wall_c = ("#EAD8BF", "#C2B4C8", "#FFF2DC", "#9389B0")
        roof_c = ("#5C4478", "#3B2C56", "#8F77B0", "#281C40")
        roofline_c = ("#E8C482", "#C79B56", "#FFE2A6", "#A67A3A")
        trim_c = ("#D9A968", "#B0824A", "#F3CD94", "#855E30")
        door_c = ("#B0704E", "#8A5238", "#D8956C", "#6A3A26")
        glass_c = ("#FFE08A", "#F6B94E", "#FFF6D0", "#D99432")
        chim_c = ("#A86466", "#7E484E", "#C98C88", "#5E333A")
        smoke_c = ("#D9D0E8", "#A8A2C8", "#EEF0F6", "#8E86B0")
        mound_c = ("#3E7C74", "#285A5E", "#73B29C", "#1B4348")
        aw_h = ("#E9B465", "#C68C42", "#FAD792", "#9C6C32")
        aw_c = ("#D98A96", "#B26070", "#F3B4BA", "#8A4054")
        die_c = ("#EFE6D6", "#B4ADC9", "#FFF6E8", "#8780A8")
        pip_c = ("#2E2A5A", "#1B1840", "#4A4680", "#121030")
        coin_c = ("#E9B45A", "#B97F2E", "#FFD98A", "#8E5E22")
        coin_rim_c = ("#F6D086", "#CE9A4A", "#FFE9B0", "#A67534")
        deed_c = ("#E3D2B4", "#ACA2B8", "#F6E8CE", "#7E769E")
        seal_c = ("#D9616F", "#B54559", "#F59CA6", "#7E2A40")
        glyph_c = ("#E9B465", "#C68C42", "#FAD792", "#9C6C32")
        glyph_roof_c = ("#E2707C", "#B94F60", "#F9A6AE", "#8A3448")
        stone_c = ("#CFC8DE", "#A8A2C0", "#EDE8F6", "#8680A8")
        trunk_c = ("#8A6478", "#684858", "#AD8898", "#4A3040")
        fol_c = ("#3F7C76", "#28585E", "#7FB8A0", "#1B444C")
        fol_hi_c = ("#549890", "#3A706E", "#93CBB2", "#255258")
        fruit_c = ("#F6C77A", "#D9A44E", "#FFE8B4", "#A9793C")
        path_c = ("#F0C67E", "#D9A44E", "#FFE8B4", "#A9793C")
        glint_glass = C.emission_mat("mp_glint_glass", "#FFF8E0", 1.55)
        glint_gold = C.emission_mat("mp_glint_gold", "#FFF3CC", 1.50)
        glass_em = 3.8
        gold_em = 0.85
        frame_em = 0.62

    wall_m = W("mp_wall", *wall_c, emission=0.22 if not night else 0.34, mottle_scale=1.8, mottle_detail=4.0,
               edge_fac=0.52, edge_blend=0.40, point_fac=0.10, bump=0.10, bump_scale=34.0, grain=0.18)
    roof_m = W("mp_roof", *roof_c, emission=0.18 if not night else 0.30, mottle_scale=2.2, mottle_detail=3.6,
               edge_fac=0.56, edge_blend=0.42, point_fac=0.16, bump=0.11, bump_scale=28.0, grain=0.24, rough=0.86, spec=0.10)
    roof_side_m = W("mp_roof_d", *(roof_c[1], roof_c[3], roof_c[0], roof_c[3]), emission=0.16 if not night else 0.26,
                    mottle_scale=2.4, edge_fac=0.52, bump=0.10, bump_scale=28.0, grain=0.24, rough=0.86, spec=0.10)
    roof_line_m = W("mp_roofline", *roofline_c, emission=0.28 if not night else 0.60, mottle_scale=4.0, edge_fac=0.40,
                    bump=0.04, grain=0.14, rough=0.78, spec=0.16)
    trim_m = W("mp_trim", *trim_c, emission=0.20 if not night else 0.44, mottle_scale=2.6, edge_fac=0.52, edge_blend=0.40,
               point_fac=0.20, bump=0.10, bump_scale=30.0, grain=0.22, rough=0.82, spec=0.12)
    trim_d = W("mp_trim_d", trim_c[1], trim_c[1], trim_c[0], trim_c[3], emission=0.18 if not night else 0.38,
               mottle_scale=2.8, edge_fac=0.5, bump=0.10, bump_scale=30.0, grain=0.22)
    bone_m = W("mp_bone", *trim_c[:2], *trim_c[2:3], *trim_c[3:4], emission=0.26 if not night else 0.55, mottle_scale=3.6,
               edge_fac=0.44, bump=0.06, grain=0.16, rough=0.76, spec=0.16)
    door_m = W("mp_door", *door_c, emission=0.18 if not night else 0.40, mottle_scale=2.8, edge_fac=0.56, edge_blend=0.42,
               point_fac=0.18, bump=0.10, bump_scale=30.0, grain=0.22, rough=0.80, spec=0.14)
    glass_m = W("mp_glass", *glass_c, emission=glass_em, mottle_scale=2.4, mottle_detail=2.6, edge_fac=0.62, edge_blend=0.42,
                edge_lo=0.40, edge_hi=0.92, point_fac=0.0, bump=0.04, grain=0.10, rough=0.42, spec=0.26, emit_from="final")
    mull_m = W("mp_mull", *trim_c, emission=frame_em, mottle_scale=4.0, edge_fac=0.42, bump=0.04, grain=0.14, rough=0.74, spec=0.18)
    chim_m = W("mp_chim", *chim_c, emission=0.18 if not night else 0.34, mottle_scale=2.6, edge_fac=0.54, edge_blend=0.42,
               point_fac=0.16, bump=0.11, bump_scale=30.0, grain=0.24, rough=0.84, spec=0.10)
    smoke_m = W("mp_smoke", *smoke_c, emission=0.42 if not night else 0.46, mottle_scale=2.0, edge_fac=0.38, bump=0.04,
                grain=0.08, rough=0.98, spec=0.02)
    mound_m = W("mp_mound", *mound_c, emission=0.16 if not night else 0.20, mottle_scale=1.9, mottle_detail=4.0,
                edge_fac=0.55, edge_blend=0.42, point_fac=0.20, bump=0.12, bump_scale=26.0, grain=0.22)
    aw_h_m = W("mp_aw_h", *aw_h, emission=0.24 if not night else 0.48, mottle_scale=3.0, edge_fac=0.50, bump=0.06, grain=0.16,
               rough=0.8, spec=0.12)
    aw_c_m = W("mp_aw_c", *aw_c, emission=0.26 if not night else 0.48, mottle_scale=3.0, edge_fac=0.50, bump=0.06, grain=0.16,
               rough=0.8, spec=0.12)
    gold_m = W("mp_gold", *coin_c, emission=gold_em, mottle_scale=4.0, edge_fac=0.44, edge_blend=0.40, edge_lo=0.42, edge_hi=0.95,
               point_fac=0.10, bump=0.05, grain=0.14, rough=0.58, spec=0.32)
    gold_rim_m = W("mp_gold_rim", *coin_rim_c, emission=gold_em + 0.06, mottle_scale=4.5, edge_fac=0.42, bump=0.04, grain=0.12,
                   rough=0.56, spec=0.34)
    emb_m = W("mp_emb", *coin_rim_c[1:2], *coin_rim_c[1:2], *coin_c[2:3], *coin_c[3:4], emission=gold_em + 0.05, mottle_scale=4.5, edge_fac=0.4,
              bump=0.04, grain=0.12, rough=0.58, spec=0.30)
    die_m = W("mp_die", *die_c, emission=0.24 if not night else 0.36, mottle_scale=2.2, mottle_detail=3.4, edge_fac=0.56,
              edge_blend=0.42, point_fac=0.12, bump=0.07, bump_scale=34.0, grain=0.14, rough=0.52, spec=0.24)
    pip_m = W("mp_pip", *pip_c, emission=0.18 if not night else 0.20, mottle_scale=4.5, edge_fac=0.42, bump=0.04, grain=0.10,
              rough=0.46, spec=0.30)
    deed_m = W("mp_deed", *deed_c, emission=0.24 if not night else 0.36, mottle_scale=1.8, mottle_detail=3.8, edge_fac=0.50,
               edge_blend=0.40, point_fac=0.0, bump=0.07, bump_scale=36.0, grain=0.14, rough=0.86, spec=0.10)
    seal_m = W("mp_seal", *seal_c, emission=0.28 if not night else 0.65, mottle_scale=4.0, edge_fac=0.52, edge_blend=0.40,
               point_fac=0.2, bump=0.07, bump_scale=36.0, grain=0.14, rough=0.6, spec=0.24)
    glyph_m = W("mp_glyph", *glyph_c, emission=0.26 if not night else 0.62, mottle_scale=3.6, edge_fac=0.48, bump=0.06,
                grain=0.14, rough=0.72, spec=0.16)
    glyph_roof_m = W("mp_glyph_roof", *glyph_roof_c, emission=0.26 if not night else 0.62, mottle_scale=3.6, edge_fac=0.48,
                     bump=0.06, grain=0.14, rough=0.72, spec=0.16)
    stone_m = W("mp_stone", *stone_c, emission=0.22 if not night else 0.36, mottle_scale=2.6, edge_fac=0.50, bump=0.08,
                bump_scale=34.0, grain=0.16, rough=0.8, spec=0.12)
    trunk_m = W("mp_trunk", *trunk_c, emission=0.16 if not night else 0.26, mottle_scale=3.0, edge_fac=0.5, bump=0.08, grain=0.2,
                rough=0.86, spec=0.1)
    fol_m = W("mp_fol", *fol_c, emission=0.18 if not night else 0.28, mottle_scale=2.2, mottle_detail=4.0, edge_fac=0.54,
              edge_blend=0.42, point_fac=0.14, bump=0.10, bump_scale=28.0, grain=0.22)
    fol_hi_m = W("mp_fol_hi", *fol_hi_c, emission=0.20 if not night else 0.34, mottle_scale=2.4, edge_fac=0.52, bump=0.10,
                 bump_scale=28.0, grain=0.22)
    fruit_m = W("mp_fruit", *fruit_c, emission=0.34 if not night else 1.25, mottle_scale=4.0, edge_fac=0.46, edge_blend=0.40,
                point_fac=0.1, bump=0.05, grain=0.12, rough=0.56, spec=0.30)
    path_m = W("mp_path", *path_c, emission=0.30 if not night else 0.88, mottle_scale=4.5, edge_fac=0.42, bump=0.04,
               grain=0.12, rough=0.7, spec=0.18)

    # ---- mossy knoll (hides the leaning house base) -------------------------
    C.ellipsoid("mp_mound", (0.18, 0.52, 0.31), (1.47, 1.22, 0.60), mound_m, wobble=0.030, seed=4.2, subsurf=1,
                segs=44, rings=26, parent=root)

    # ---- house root: leans back 20 deg so the gable facade reads from above ----
    hr = C.add_empty("mp_house", (0.18, 0.60, 0.51), (-0.35, 0.0, 0.0), parent=root)
    C.make_slab("mp_plinth", 2.45, 1.58, 0.16, 0.16, trim_m, trim_d, loc=(0, 0, 0.08), parent=hr, bevel=0.04,
                bevel_segs=3, n=8, wobble=0.006, rng=rng)
    # walls: pentagon prism (front gable facade at y=-0.625)
    W2, D2 = 1.05, 0.625
    prof = [(-W2, 0.12), (W2, 0.12), (W2, 1.14), (0.0, 1.86), (-W2, 1.14)]
    yf, yb = -D2, D2
    verts = [(x, yf, z) for x, z in prof] + [(x, yb, z) for x, z in prof]
    n = len(prof)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    C.mesh_obj("mp_wall", verts, faces, wall_m, parent=hr, smooth=True, bevel=0.060, bevel_segs=3, weighted=True)
    # roof: two thick pitched slabs flanking the gable (so the cream gable wall stays visible between them)
    RX, RYF, RYB = 1.30, -0.64, 0.86
    for side in (-1.0, 1.0):
        if side > 0:
            rprof = [(0.0, 1.78), (RX, 0.86), (RX, 1.02), (0.0, 1.94)]
        else:
            rprof = [(-RX, 0.86), (0.0, 1.78), (0.0, 1.94), (-RX, 1.02)]
        nn = len(rprof)
        rv = [(x, RYF, z) for x, z in rprof] + [(x, RYB, z) for x, z in rprof]
        rfaces = [tuple(range(nn)), tuple(reversed(range(nn, 2 * nn)))]
        for i in range(nn):
            j = (i + 1) % nn
            rfaces.append((i, nn + i, nn + j, j))
        C.mesh_obj("mp_roof_%s" % ("L" if side < 0 else "R"), rv, rfaces, roof_m, parent=hr, smooth=True,
                   bevel=0.052, bevel_segs=3, weighted=True)
    # ridge cap (gold line)
    C.tube("mp_ridge", [(-1.33, 0.11, 1.90), (-0.80, 0.11, 1.945), (0.0, 0.11, 1.955), (0.80, 0.11, 1.945),
                        (1.33, 0.11, 1.90)], [0.045, 0.078, 0.084, 0.078, 0.045], gold_m, segs=12, steps=4, parent=hr)
    # hand-painted tile rows on both roof slopes
    for side in (-1.0, 1.0):
        for ti, t in enumerate((0.32, 0.58, 0.84)):
            xc = side * (t * 1.30 + 0.016)
            zc = 1.94 - 0.92 * t + 0.026
            pts = []
            for s in range(15):
                u = s / 14.0
                y = -0.58 + 1.38 * u
                pts.append((xc + 0.012 * math.sin(u * 7.0 + ti * 1.3 + side), y,
                            zc + 0.010 * math.sin(u * 6.0 + ti * 0.9 + side * 0.7)))
            C.curve_obj("mp_tile_%s_%d" % ("L" if side < 0 else "R", ti), pts, 0.025, roof_line_m, parent=hr, resolution=2)
    # chimney + cap + smoke puffs
    C.make_slab("mp_chimney", 0.32, 0.30, 0.72, 0.070, chim_m, chim_m, loc=(0.66, 0.20, 1.78), parent=hr, bevel=0.035,
                bevel_segs=3, n=6, wobble=0.006, rng=rng)
    C.make_slab("mp_chimcap", 0.42, 0.40, 0.105, 0.070, trim_m, trim_d, loc=(0.66, 0.20, 2.16), parent=hr, bevel=0.032,
                bevel_segs=3, n=8, wobble=0.004, rng=rng)
    for k, (sx, sy, sz, px, py, pz) in enumerate(((0.135, 0.125, 0.105, 0.72, 0.20, 2.270),
                                                   (0.170, 0.155, 0.130, 0.855, 0.215, 2.455),
                                                   (0.205, 0.185, 0.150, 1.010, 0.230, 2.640))):
        C.ellipsoid("mp_smoke_%d" % k, (px, py, pz), (sx, sy, sz), smoke_m, wobble=0.10, seed=5.0 + k * 2.3,
                    subsurf=1, segs=26, rings=16, parent=hr)

    # ---- timber framing on the facade (posts, beam, gable bargeboards) --------
    YF = -0.655
    for sx in (-0.985, 0.985):
        C.tube("mp_post_%s" % ("L" if sx < 0 else "R"), [(sx, YF, 0.13), (sx + 0.006, YF, 0.60), (sx, YF, 1.13)],
               [0.052, 0.058, 0.052], trim_m, segs=10, steps=4, parent=hr)
    C.tube("mp_beam", [(-1.01, YF, 1.135), (-0.5, YF, 1.128), (0.0, YF, 1.135), (0.5, YF, 1.128), (1.01, YF, 1.135)],
           [0.050, 0.054, 0.056, 0.054, 0.050], trim_m, segs=10, steps=4, parent=hr)
    C.tube("mp_barge", [(-1.07, YF, 1.12), (-0.56, YF, 1.48), (0.0, YF, 1.845), (0.56, YF, 1.48), (1.07, YF, 1.12)],
           [0.046, 0.052, 0.056, 0.052, 0.046], trim_m, segs=10, steps=4, parent=hr)

    # ---- shop valance (striped scalloped trim under the eave) -----------------
    for k in range(8):
        xc = -0.91875 + 0.2625 * k
        m = aw_h_m if k % 2 == 0 else aw_c_m
        C.make_slab("mp_valance_%d" % k, 0.268, 0.185, 0.055, 0.052, m, m, loc=(xc, -0.672, 1.070), rot=(PI / 2.0, 0, 0),
                    parent=hr, bevel=0.020, bevel_segs=2, n=6, wobble=0.003, rng=rng)
        C.ellipsoid("mp_valbump_%d" % k, (xc, -0.704, 0.978), (0.130, 0.052, 0.092), m, segs=18, rings=10, parent=hr)

    # ---- door (left) ----------------------------------------------------------
    DF = PI / 2.0
    C.make_slab("mp_door_frame", 0.60, 0.86, 0.07, 0.20, trim_d, trim_d, loc=(-0.40, -0.646, 0.55), rot=(DF, 0, 0), parent=hr,
                bevel=0.026, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    C.make_slab("mp_door", 0.45, 0.74, 0.08, 0.165, door_m, door_m, loc=(-0.40, -0.668, 0.53), rot=(DF, 0, 0), parent=hr,
                bevel=0.026, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    C.ellipsoid("mp_porthole", (-0.40, -0.704, 0.705), (0.085, 0.032, 0.085), glass_m, segs=20, rings=10, parent=hr)
    C.ellipsoid("mp_knob", (-0.255, -0.712, 0.49), (0.042, 0.042, 0.042), gold_m, segs=16, rings=10, parent=hr)

    # ---- big glowing shop window (right) ---------------------------------------
    C.make_slab("mp_win_frame", 0.92, 0.82, 0.10, 0.17, trim_d, trim_d, loc=(0.45, -0.640, 0.60), rot=(DF, 0, 0), parent=hr,
                bevel=0.030, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    C.make_slab("mp_win_glass", 0.72, 0.62, 0.07, 0.115, glass_m, glass_m, loc=(0.45, -0.686, 0.60), rot=(DF, 0, 0), parent=hr,
                bevel=0.024, bevel_segs=3, n=8, wobble=0.003, rng=rng)
    for k, (ax, az, bx, bz) in enumerate(((0.45, 0.315, 0.45, 0.885), (0.115, 0.60, 0.785, 0.60))):
        pts = C.wobble_line((ax, -0.722, az), (bx, -0.722, bz), amp=0.008, n=10, seed=20.0 + k)
        C.curve_obj("mp_mull_%d" % k, pts, 0.028, mull_m, parent=hr, resolution=2)
    # glass reflection streaks
    C.ellipsoid("mp_glint1", (0.335, -0.728, 0.80), (0.105, 0.012, 0.038), glint_glass, rot=(0.0, 0.62, 0.0), segs=16, rings=8, parent=hr)
    C.ellipsoid("mp_glint2", (0.275, -0.728, 0.735), (0.060, 0.012, 0.022), glint_glass, rot=(0.0, 0.62, 0.0), segs=16, rings=8, parent=hr)
    # window flower box + tiny blossoms
    C.make_slab("mp_flowerbox", 0.86, 0.20, 0.155, 0.060, trim_m, trim_d, loc=(0.45, -0.735, 0.200), parent=hr,
                bevel=0.030, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    for k, (dx, col) in enumerate(((-0.28, 1), (-0.11, 0), (0.07, 1), (0.25, 0))):
        C.ellipsoid("mp_fb_leaf_%d" % k, (0.45 + dx, -0.745, 0.295), (0.095, 0.070, 0.050), tm["leaf"],
                    rot=(0.2, 0.1, 0.4 * (1 if k % 2 else -1)), segs=16, rings=8, parent=hr)
        fm = tm["berry"] if col else tm["honey"]
        C.ellipsoid("mp_fb_flower_%d" % k, (0.45 + dx + 0.02, -0.762, 0.345), (0.062, 0.058, 0.050), fm,
                    wobble=0.08, seed=rng.uniform(0, 20), segs=16, rings=8, parent=hr)
    # attic round window in the gable
    C.ellipsoid("mp_attic_frame", (0.0, -0.642, 1.46), (0.175, 0.050, 0.175), trim_m, segs=24, rings=12, parent=hr)
    C.ellipsoid("mp_attic_glass", (0.0, -0.672, 1.46), (0.122, 0.040, 0.122), glass_m, segs=24, rings=12, parent=hr)
    for k, rz in enumerate((0.0, PI / 2.0)):
        C.ellipsoid("mp_attic_mull_%d" % k, (0.0, -0.714, 1.46), (0.118, 0.018, 0.022), mull_m, rot=(0.0, 0.0, rz), segs=14, rings=8, parent=hr)

    # ---- door step stone on the mound + dotted path on the board ---------------
    C.make_slab("mp_step", 0.56, 0.32, 0.075, 0.085, stone_m, stone_m, loc=(-0.24, -0.28, 0.735), rot=(-0.42, 0.0, 0.04), parent=root,
                bevel=0.026, bevel_segs=3, n=8, wobble=0.006, rng=rng)
    for k, (x, y, r) in enumerate(((-0.60, -1.14, 0.072), (-0.47, -0.99, 0.064), (-0.36, -0.86, 0.056))):
        C.ellipsoid("mp_path_%d" % k, (x, y, ZB + 0.020), (r, r * 0.92, 0.020), path_m, wobble=0.06, seed=rng.uniform(0, 20),
                    segs=16, rings=8, parent=root)

    # ---- grass tufts + tiny blossoms on the mound -----------------------------
    for k, (gx, gy, sc) in enumerate(((1.02, 0.05, 1.0), (-0.82, 0.10, 0.9), (1.28, 0.62, 0.85), (0.52, -0.42, 0.8),
                                       (-1.02, 0.62, 0.9))):
        zz = _mound_z(gx, gy)
        for j, (ang, ll, tx) in enumerate(((-0.35, 0.26, 0.0), (0.05, 0.32, 0.0), (0.40, 0.24, 0.0))):
            C.ellipsoid("mp_tuft_%d_%d" % (k, j), (gx + 0.10 * math.sin(ang) * sc, gy + 0.04 * j, zz + ll * 0.36),
                        (0.075 * sc, 0.048 * sc, ll * 0.62 * sc), tm["leaf"], rot=(0.0, ang * 0.7, ang * 0.8),
                        wobble=0.10, seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
    for k, (gx, gy, em) in enumerate(((1.16, 0.30, 0), (-0.90, 0.36, 1), (0.72, -0.50, 1), (-0.62, 0.60, 0))):
        zz = _mound_z(gx, gy)
        fm = tm["berry"] if em else tm["honey"]
        C.ellipsoid("mp_moundflower_%d" % k, (gx, gy, zz + 0.075), (0.062, 0.060, 0.050), fm, wobble=0.08,
                    seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
        C.ellipsoid("mp_moundflower_c_%d" % k, (gx, gy, zz + 0.112), (0.030, 0.030, 0.026), tm["spark"],
                    segs=12, rings=8, parent=root)

    # ---- golden-fruit tree (right back) ----------------------------------------
    glint_tree = C.emission_mat("mp_tree_glint", "#FFF3CC", 1.5 if night else 0.9)
    add_tree(root, (1.98, 0.68), (trunk_m, fol_m, fol_hi_m, fruit_m, tm["leaf"], glint_tree), rng, night, zt=ZB)

    # ---- deed card (front-left) -------------------------------------------------
    dr = C.add_empty("mp_deed", (-1.82, -0.42, ZB + 0.045), (0.0, 0.0, 0.13), parent=root)
    C.make_slab("mp_deed_card", 1.08, 1.34, 0.07, 0.14, deed_m, deed_m, loc=(0, 0, 0), parent=dr, bevel=0.028, bevel_segs=3,
                n=8, wobble=0.004, rng=rng)
    border_pts = C.round_rect_outline(0.90, 1.16, 0.10, n=8)
    bw = []
    for k, (x, y) in enumerate(border_pts):
        bw.append((x + 0.008 * math.sin(k * 1.9 + 0.4), y + 0.008 * math.cos(k * 1.3), 0.043))
    C.curve_obj("mp_deed_border", bw, 0.021, tm["frame"], parent=dr, resolution=2, cyclic=True)
    # little house glyph
    C.make_slab("mp_glyph_body", 0.30, 0.27, 0.040, 0.045, glyph_m, glyph_m, loc=(0.0, 0.10, 0.052), parent=dr,
                bevel=0.014, bevel_segs=2, n=6, wobble=0.003, rng=rng)
    tv = [(-0.235, 0.0), (0.235, 0.0), (0.0, 0.20)]
    gv = [(x, 0.235 + y, 0.040) for x, y in tv] + [(x, 0.235 + y, 0.082) for x, y in tv]
    gf = [(3, 4, 5), (0, 2, 1), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]
    C.mesh_obj("mp_glyph_roof", gv, gf, glyph_roof_m, parent=dr, bevel=0.012, bevel_segs=2, smooth=True, weighted=True)
    C.ellipsoid("mp_glyph_door", (0.0, 0.085, 0.074), (0.048, 0.062, 0.016), deed_m, segs=16, rings=8, parent=dr)
    # deed "text" lines (abstract, no letters)
    for k, (yy, xx) in enumerate(((-0.085, -0.31), (-0.175, -0.31), (-0.265, -0.31))):
        ln = 0.60 if k < 2 else 0.38
        pts = C.wobble_line((xx, yy, 0.046), (xx + ln, yy - 0.012, 0.046), amp=0.008, n=10, seed=30.0 + k)
        C.curve_obj("mp_deed_line_%d" % k, pts, 0.018, tm["frame"], parent=dr, resolution=2)
    # wax seal + embossed star
    C.ellipsoid("mp_seal", (0.275, -0.435, 0.060), (0.135, 0.135, 0.048), seal_m, wobble=0.07, seed=8.2, segs=24, rings=12, parent=dr)
    for k, rz in enumerate((0.0, PI / 2.0)):
        C.ellipsoid("mp_seal_star_%d" % k, (0.275, -0.435, 0.104), (0.062, 0.022, 0.016), glint_gold, rot=(0.0, 0.0, rz),
                    segs=14, rings=8, parent=dr)

    # ---- gold coins (front centre) ----------------------------------------------
    C.ellipsoid("mp_coin_sh0", (-0.50, -1.32, ZB + 0.014), (0.40, 0.36, 0.012), tm["shadow"], rot=(0, 0, 0.2), segs=24, rings=12, parent=root)
    for k, (x, y, z, R, rz) in enumerate(((-0.62, -1.40, ZB + 0.006, 0.285, 0.20), (-0.60, -1.39, ZB + 0.100, 0.282, 0.75),
                                           (-0.64, -1.40, ZB + 0.192, 0.280, -0.35), (-0.15, -1.76, ZB + 0.006, 0.262, 0.55),
                                           (0.03, -1.22, ZB + 0.006, 0.250, -0.25))):
        add_coin(root, "c%d" % k, (x, y, z), R, rz, gold_m, gold_rim_m, emb_m, glint_gold, rng)

    # ---- two dice (front right) ---------------------------------------------------
    C.ellipsoid("mp_die_sh", (1.28, -1.02, ZB + 0.014), (0.56, 0.50, 0.013), tm["shadow"], rot=(0, 0, 0.15), segs=24, rings=12, parent=root)
    add_die(root, "A", (1.40, -1.12, ZB + 0.47), -0.20, 0.86, die_m, pip_m, 5, 3, rng)
    add_die(root, "B", (0.64, -1.60, ZB + 0.34), 0.14, 0.64, die_m, pip_m, 3, 2, rng)

    # ---- night: warm window spill light + fireflies + board sparkles --------------
    if night:
        C.point_light("mp_win_glow", (0.55, -1.45, 1.35), 24.0, "#FFD08A", radius=0.45)
        fire_m = C.emission_mat("mp_fire", "#FFE08A", 2.7)
        for i, (x, y, z, r) in enumerate(((1.72, 1.52, 2.02, 0.050), (-0.95, 1.88, 1.62, 0.044),
                                           (-2.02, 0.95, 1.32, 0.046), (2.12, -0.12, 1.18, 0.040),
                                           (-1.70, -1.62, 1.02, 0.042), (0.02, 1.92, 1.20, 0.038))):
            f = C.ellipsoid("mp_fire_%d" % i, (x, y, z), (r, r, r), fire_m, segs=14, rings=8, parent=root)
            f.visible_shadow = False
            f.visible_diffuse = False
            f.visible_glossy = False
        for i, (x, y, s) in enumerate(((1.74, 1.86, 0.034), (1.98, 1.72, 0.028), (-0.28, 1.86, 0.030), (-0.52, 1.80, 0.024),
                                         (1.02, 1.98, 0.026))):
            C.ellipsoid("mp_star_%d" % i, (x, y, ZT + 0.026), (s, s, 0.018), tm["spark"], segs=16, rings=8, parent=root)
    else:
        for i, (x, y, s) in enumerate(((1.86, 1.62, 0.036), (2.06, 1.44, 0.028), (-0.34, 1.98, 0.030), (-0.62, 1.90, 0.024),
                                         (0.96, 2.10, 0.026), (-2.06, -0.36, 0.028))):
            C.ellipsoid("mp_honey_%d" % i, (x, y, ZB + 0.024), (s, s, 0.018), tm["honey"], segs=16, rings=8, parent=root)


BUILDERS = {"llk": build_llk_icon, "monopoly": build_monopoly_icon}


# ============================================================================
#  Lighting: same rig as G0 gomoku icon (family consistency: key from upper-right day / cool moon + warm rim night)
# ============================================================================
LIGHT_SCALE = {"llk": {"day": 1.0, "night": 1.0}, "monopoly": {"day": 0.86, "night": 0.78}}


def icon_lights(fr, night, k=1.0):
    if not night:
        C.set_world("#FFF4E6", 0.48)
        C.area_light("key_sun", (4.4, -5.0, 8.4), (0.0, 0.0, 0.2), 470 * k, "#FFF1DE", size=7.5)
        C.area_light("fill_soft", (-5.6, -4.8, 5.5), (0.0, 0.0, 0.2), 175 * k, "#FFF8EE", size=8.5)
        C.area_light("top_air", (0.2, -1.2, 10.2), (0.0, 0.0, 0.1), 120 * k, "#FFF4E8", size=8.0)
        C.area_light("rim_back", (-1.6, 5.2, 6.8), (0.0, 0.2, 0.4), 170 * k, "#FFE8C4", size=7.0)
    else:
        C.set_world("#39366F", 0.70)
        C.area_light("key_moon", (-4.6, -4.8, 8.4), (0.0, 0.0, 0.2), 820 * k, "#B8C8FF", size=7.5)
        C.area_light("fill_dusk", (5.2, -4.6, 5.4), (0.0, 0.0, 0.2), 245 * k, "#A79BFF", size=8.5)
        C.area_light("rim_gold", (1.6, 5.2, 6.8), (0.0, 0.2, 0.4), 390 * k, "#F6C77A", size=7.0)
        C.area_light("top_air", (0.0, -1.2, 10.2), (0.0, 0.0, 0.1), 115 * k, "#A0ACFF", size=8.0)


def build_scene(subject, tm, fr, res, samples):
    C.purge_scene()
    C.TIME = tm
    C.NIGHT = (tm == "night")
    C.MATS = {}
    C.RNG = None
    C.configure_render(res=res, samples=samples, threads=THREADS)
    C.apply_camera(fr)
    icon_lights(fr, C.NIGHT, LIGHT_SCALE[subject][tm])
    BUILDERS[subject](fr)
    bpy.context.view_layer.update()


# ============================================================================
#  Autofit + run + verify
# ============================================================================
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


def autofit(subject, cam, res=320, samples=10):
    C.purge_scene()
    C.TIME = "day"
    C.NIGHT = False
    C.MATS = {}
    C.configure_render(res=res, samples=samples, threads=THREADS)
    C.apply_camera(cam)
    icon_lights(cam, False, LIGHT_SCALE[subject]["day"])
    BUILDERS[subject](cam)
    bpy.context.view_layer.update()
    p = os.path.join(PREVIEW, "_fit_%s.png" % subject)
    bpy.context.scene.render.filepath = p
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    bb = C.measure_bbox(p, 0.03)
    fr2 = C.refine_framing(cam, bb, res, res, TARGET_SPAN)
    fr2["fit_bbox"] = list(bb)
    log("AUTOFIT %s bbox=%s ortho=%.3f loc=%s (%.1fs)" % (subject, bb, fr2["ortho"], [round(x, 3) for x in fr2["loc"]], time.time() - t0))
    return fr2


def run_one(subject, tm, fr, args, timings, details):
    key = "%s_%s" % (ASSET[subject], tm)
    if args.preview:
        raw = os.path.join(PREVIEW, "_raw_%s%s.png" % (key, args.tag))
        out = os.path.join(PREVIEW, "%s%s.png" % (key, args.tag))
        blend = None
        chk = None
    else:
        raw = os.path.join(RAW_DIR, "raw_%s.png" % key)
        out = os.path.join(FINAL_DIR, "%s.png" % key)
        blend = os.path.join(BLEND_DIR, "g2_%s.blend" % key)
        chk = CHECK_DIR
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if blend:
        os.makedirs(os.path.dirname(blend), exist_ok=True)
    t_build = time.time()
    build_scene(subject, tm, fr, args.res, args.samples)
    build_s = time.time() - t_build
    sc = bpy.context.scene
    sc.render.filepath = raw
    if blend and not args.no_blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        log("BLEND_SAVED %s" % blend)
        sc = bpy.context.scene
        sc.render.filepath = raw
        sc.cycles.samples = args.samples
        sc.render.threads_mode = "FIXED"
        sc.render.threads = THREADS
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t0
    log("RENDER_SECONDS %s %.2f" % (key, render_s))
    post_s = 0.0
    stats = None
    if args.no_post:
        shutil.copyfile(raw, out)
    else:
        t1 = time.time()
        stats, _plog = run_post(raw, out, tm, check_dir=chk)
        post_s = time.time() - t1
        log("POST_SECONDS %s %.2f" % (key, post_s))
        if stats:
            log("WC_STATS " + json.dumps(stats, ensure_ascii=False))
    total = render_s + post_s
    if args.preview:
        log("PREVIEW_READY %s total=%.1fs res=%d" % (out, total, args.res))
        return
    timings[key] = round(total, 1)
    details[key] = {
        "render_seconds": round(render_s, 2), "post_seconds": round(post_s, 2), "build_seconds": round(build_s, 2),
        "total_seconds": round(total, 2), "resolution": args.res, "samples": args.samples, "engine": "CYCLES",
        "device": "CPU", "threads": THREADS, "raw": raw, "output": out, "blend": blend, "stats": stats,
    }
    merge_json(os.path.join(WORK, "timings.json"), {key: round(total, 1)})
    merge_json(os.path.join(WORK, "timings_detail.json"), {key: details[key]})
    log("WC_DONE %s render=%.2fs post=%.2fs total=%.2fs" % (key, render_s, post_s, total))


def merge_json(path, update):
    data = {}
    if os.path.exists(path):
        try:
            data = json.load(open(path))
        except Exception:
            data = {}
    data.update(update)
    json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)
    return data


def run_post(raw, out, tm, check_dir=None):
    """Run C.postprocess in the venv python child (Blender's bundled python has no PIL/numpy)."""
    cmd = [C.VENV_PY, os.path.abspath(__file__), "--post-only", "--in", raw, "--out", out, "--time", tm,
           "--subject", POST_SUBJECT]
    if check_dir:
        cmd += ["--check-dir", check_dir]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("postprocess failed (%s):\n%s\n%s" % (r.returncode, r.stdout[-1500:], r.stderr[-2500:]))
    stats = None
    for line in r.stdout.splitlines():
        if line.startswith("POST_STATS "):
            stats = json.loads(line[len("POST_STATS "):])
    return stats, r.stdout


def post_only():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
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
    st = C.postprocess(d["in"], d["out"], d.get("subject", POST_SUBJECT), d.get("time", "day"), seed=SEED,
                       check_dir=d.get("check-dir"))
    print("POST_STATS " + json.dumps(st, ensure_ascii=False), flush=True)


def reuse_gomoku():
    """Copy G0 C gomoku icon PNGs + blends into G2 final locations and record 0s reuse timings."""
    os.makedirs(FINAL_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    out = {}
    for tm in ("day", "night"):
        src = os.path.join(G0_RAW, "c_watercolor_gomoku_icon_%s.png" % tm)
        dst = os.path.join(FINAL_DIR, "icon_gomoku_%s.png" % tm)
        shutil.copyfile(src, dst)
        bsrc = os.path.join(BLEND_DIR, "c_watercolor_gomoku_icon_%s.blend" % tm)
        bdst = os.path.join(BLEND_DIR, "g2_icon_gomoku_%s.blend" % tm)
        if os.path.exists(bsrc):
            shutil.copyfile(bsrc, bdst)
        out["icon_gomoku_%s" % tm] = 0.0
        log("REUSE_GOMOKU %s -> %s" % (src, dst))
    merge_json(os.path.join(WORK, "timings.json"), out)
    merge_json(os.path.join(WORK, "timings_detail.json"), {
        k: {"reused": True, "source": "G0 C out/raw/c_watercolor/c_watercolor_gomoku_icon_*.png", "seconds": 0.0,
            "note": "icon_gomoku reused from G0 C; copied verbatim; blend copied from c_watercolor_gomoku_icon_*.blend"}
        for k in out})
    return out


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="style_c_g2_icons.py")
    ap.add_argument("--subjects", default="llk,monopoly")
    ap.add_argument("--times", default="day,night")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--no-blend", action="store_true")
    ap.add_argument("--no-post", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--selfcheck", action="store_true")
    return ap.parse_args(argv)


def blender_main():
    args = parse_args()
    for d in (WORK, PREVIEW, RAW_DIR, CHECK_DIR, FINAL_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    subjects = [s.strip() for s in args.subjects.split(",") if s.strip()]
    times = [t.strip() for t in args.times.split(",") if t.strip()]
    log("G2ICONS_START subjects=%s times=%s res=%d samples=%d preview=%s seed=%d threads=%d" % (
        subjects, times, args.res, args.samples, args.preview, SEED, THREADS))
    timings, details = {}, {}
    if "gomoku" in subjects:
        reuse_gomoku()
        subjects = [s for s in subjects if s != "gomoku"]
    frames = load_frames()
    for subject in subjects:
        if args.refit or subject not in frames:
            cam = frames.get(subject, make_frame(subject))
            cam = autofit(subject, cam)
            frames[subject] = cam
            save_frames(frames)
        fr = frames[subject]
        for tm in times:
            run_one(subject, tm, fr, args, timings, details)
    log("G2ICONS_ALL_DONE")


# ============================================================================
#  Self-check (venv python; no bpy needed) : PNG validation + 256 contact sheets
# ============================================================================
def selfcheck():
    import numpy as np
    from PIL import Image
    names = ["icon_gomoku_day", "icon_gomoku_night", "icon_llk_day", "icon_llk_night", "icon_monopoly_day", "icon_monopoly_night"]
    out = {}
    ok = True
    for n in names:
        p = os.path.join(FINAL_DIR, n + ".png")
        if not os.path.exists(p):
            out[n] = {"exists": False}
            ok = False
            continue
        im = Image.open(p)
        arr = np.asarray(im.convert("RGBA"))
        al = arr[..., 3]
        ys, xs = np.where(al > 5)
        H, W = arr.shape[:2]
        corners = [int(al[0, 0]), int(al[0, W - 1]), int(al[H - 1, 0]), int(al[H - 1, W - 1])]
        d = {
            "exists": True, "file": p, "size": [W, H], "mode": im.mode, "bytes": os.path.getsize(p),
            "alpha_min": int(al.min()), "alpha_max": int(al.max()),
            "corner_alpha_TL_TR_BL_BR": corners,
            "transparent_frac": round(float((al == 0).mean()), 4),
            "opaque_frac": round(float((al == 255).mean()), 4),
            "bbox_alpha_gt5": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
            "margin_left": round(float(xs.min() / W), 4), "margin_right": round(float((W - 1 - xs.max()) / W), 4),
            "margin_top": round(float(ys.min() / H), 4), "margin_bottom": round(float((H - 1 - ys.max()) / H), 4),
            "subject_span_w": round(float((xs.max() - xs.min() + 1) / W), 4),
            "subject_span_h": round(float((ys.max() - ys.min() + 1) / H), 4),
        }
        if im.size != (1024, 1024) or im.mode != "RGBA" or any(c != 0 for c in corners):
            ok = False
            d["ERROR"] = "bad size/mode/corner alpha"
        inside = al > 128
        if inside.any():
            lum = (arr[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)) / 255.0
            d["mean_lum_inside"] = round(float(lum[inside].mean()), 3)
            d["p05_lum_inside"] = round(float(np.percentile(lum[inside], 5)), 3)
            d["p95_lum_inside"] = round(float(np.percentile(lum[inside], 95)), 3)
        out[n] = d
    # contact sheets: 256px on cream + navy, 2 cols x 3 rows (gomoku day/night, llk day/night, monopoly day/night)
    os.makedirs(PREVIEW, exist_ok=True)
    for label, bg in (("cream", (253, 246, 228)), ("navy", (27, 23, 54))):
        cell = 300
        sheet = Image.new("RGB", (cell * 3, cell * 2), bg)
        for i, n in enumerate(names):
            p = os.path.join(FINAL_DIR, n + ".png")
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert("RGBA").resize((256, 256), Image.LANCZOS)
            base = Image.new("RGBA", (256, 256), bg + (255,))
            comp = Image.alpha_composite(base, im).convert("RGB")
            sheet.paste(comp, ((i % 3) * cell + 22, (i // 3) * cell + 22))
        sp = os.path.join(PREVIEW, "contact_256_on_%s.png" % label)
        sheet.save(sp)
        out["_contact_" + label] = sp
    res = {"ok": ok, "files": {k: v for k, v in out.items() if not k.startswith("_")}, "contacts": {k: v for k, v in out.items() if k.startswith("_")}}
    json.dump(res, open(os.path.join(WORK, "selfcheck.json"), "w"), indent=1, ensure_ascii=False)
    log("SELFCHECK " + json.dumps({"ok": ok, "summary": {k: {kk: vv for kk, vv in v.items() if kk in ("size", "mode", "corner_alpha_TL_TR_BL_BR", "margin_left", "margin_right", "margin_top", "margin_bottom", "subject_span_w", "subject_span_h", "mean_lum_inside")} for k, v in out.items() if not k.startswith("_")}}, ensure_ascii=False))
    return ok


if __name__ == "__main__":
    if "--post-only" in sys.argv:
        post_only()
    elif "--selfcheck" in sys.argv:
        selfcheck()
    elif HAS_BPY:
        blender_main()
