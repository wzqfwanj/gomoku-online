#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_g2_llk_a.py -- G2 Batch 2 . LLK tile set B (01-08): Style C hand-painted watercolor 3D fruit charms.

  01 apple   02 mandarin   03 lemon   04 grapes   05 watermelon   06 strawberry   07 cherry   08 kiwi

Shared warm-neutral daylight rig (key soft upper-LEFT, fill right, mild warm rim), same camera orbit,
single centred subject, 512x512 RGBA transparent PNG.  Reuses G0 style_c_watercolor.py helpers
(wc_mat / ellipsoid / lathe / tube / ribbon / curve_obj / configure_render / area_light / postprocess).
Cycles CPU threads=8 only, deterministic seeds.  Only writes under
/root/game-art/{blender,work/g2_llk_a,out/final/c_watercolor/llk,out/final/c_watercolor/sizes/llk,out/blend}.

Usage:
  # preview (fits framing cached in frames.json)
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_llk_a.py -- \
      --only 01,02,03,04,05,06,07,08 --preview --res 256 --samples 24 --tag _v1
  # final 512 / 60 spp + blends + timings
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_llk_a.py -- \
      --only all --res 512 --samples 60
  # self-check + 160 downsamples + 48px contact sheets (venv python; no bpy)
  /home/ai_infra/venv/bin/python /root/game-art/blender/style_c_g2_llk_a.py --selfcheck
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
WORK = os.path.join(ROOT, "work/g2_llk_a")
PREVIEW = os.path.join(WORK, "preview")
RAW_DIR = os.path.join(WORK, "raw")
CHECK_DIR = os.path.join(WORK, "check")
FINAL_DIR = os.path.join(ROOT, "out/final/c_watercolor/llk")
SIZES_DIR = os.path.join(ROOT, "out/final/c_watercolor/sizes/llk")
BLEND_DIR = os.path.join(ROOT, "out/blend")
THREADS = 8
SEED = 20261218
TARGET_SPAN = 0.775        # raw visible extent incl. soft contact shadow; post bleed adds ~0.3-0.6%
POST_SUBJECT = "fox"       # C.postprocess(raw, out, 'fox', 'day') per G2 Batch2 spec
FRAMES_JSON = os.path.join(WORK, "frames.json")
PI = math.pi

sys.path.insert(0, os.path.join(ROOT, "blender"))
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector, Quaternion
    HAS_BPY = True
except Exception:
    HAS_BPY = False

TILES = [
    ("01", "apple", "apple"),
    ("02", "mandarin", "mandarin"),
    ("03", "lemon", "lemon"),
    ("04", "grapes", "grapes"),
    ("05", "watermelon", "watermelon"),
    ("06", "strawberry", "strawberry"),
    ("07", "cherry", "cherry"),
    ("08", "kiwi", "kiwi"),
]
TILE_NUM = {t[0]: t[0] for t in TILES}
TILE_NAME = {t[0]: t[1] for t in TILES}
TILE_KEY = {t[0]: "llk_tile_%s" % t[0] for t in TILES}

# One shared camera orbit for the whole set: slightly right of centre, ~31 deg elevation, orthographic.
FRAME_BASE = dict(target=(0.0, 0.0, 0.64), offset=(0.16, -1.0, 0.60), ortho=2.62, dist=14.0)


def log(*a):
    print(*a, flush=True)


# ============================================================================
#  Materials
# ============================================================================
def wcm(name, pal, **kw):
    base, dark, light, edge = pal
    d = dict(emission=0.24, mottle_scale=3.4, mottle_detail=3.2, warp=0.62, grain=0.24, grain_scale=8.0,
             edge_fac=0.42, edge_blend=0.42, bump=0.12, bump_scale=42.0, bump_dist=0.010,
             rough=0.82, spec=0.15, point_fac=0.0)
    d.update(kw)
    return C.wc_mat("llk_" + name, base, dark, light, edge, **d)


def common_mats():
    m = {}
    m["glint"] = wcm("glint", ("#FFF6E4", "#F6DDBC", "#FFFFFF", "#EFCBA4"), emission=0.72, rough=0.55, spec=0.28,
                     bump=0.02, bump_scale=50.0, edge_fac=0.16, edge_blend=0.3, grain=0.07, grain_scale=10.0,
                     mottle_scale=2.2, mottle_detail=2.5)
    m["leaf"] = wcm("leaf", ("#50A856", "#2E7C44", "#98DA78", "#206034"), emission=0.25, mottle_scale=4.6,
                    mottle_detail=3.4, warp=0.72, edge_fac=0.44, edge_blend=0.40, bump=0.07, bump_scale=44.0,
                    grain=0.22, rough=0.82, spec=0.14)
    m["leaf_hi"] = wcm("leaf_hi", ("#7ECB68", "#4E9B50", "#C2EE99", "#397A3E"), emission=0.27, mottle_scale=4.4,
                       mottle_detail=3.4, warp=0.72, edge_fac=0.42, edge_blend=0.40, bump=0.07, bump_scale=44.0,
                       grain=0.22, rough=0.82, spec=0.14)
    m["leaf_dark"] = wcm("leaf_dark", ("#3C8E4C", "#256A3A", "#6DBD6A", "#1A502C"), emission=0.23, mottle_scale=4.8,
                         mottle_detail=3.4, warp=0.70, edge_fac=0.46, edge_blend=0.42, bump=0.07, bump_scale=44.0,
                         grain=0.22, rough=0.84, spec=0.12)
    m["vein"] = wcm("vein", ("#CFE99C", "#A9CF74", "#EDFAC9", "#8AB85C"), emission=0.34, rough=0.84, spec=0.10,
                    edge_fac=0.25, bump=0.03, grain=0.12, mottle_scale=5.0)
    m["stem"] = wcm("stem", ("#93603A", "#633E22", "#C08B55", "#482B17"), emission=0.20, mottle_scale=5.2,
                    edge_fac=0.46, edge_blend=0.42, bump=0.09, bump_scale=46.0, grain=0.26, rough=0.86, spec=0.12)
    m["stem_green"] = wcm("stem_green", ("#6E9C46", "#476B28", "#A6CF6F", "#324B1A"), emission=0.23,
                          mottle_scale=5.0, edge_fac=0.44, bump=0.08, grain=0.24, rough=0.84, spec=0.13)
    m["seed"] = wcm("seed", ("#2B1F26", "#150E14", "#4D3B45", "#0E090E"), emission=0.05, rough=0.42, spec=0.42,
                    bump=0.03, edge_fac=0.30, grain=0.10, mottle_scale=6.0)
    m["seed_cream"] = wcm("seed_cream", ("#FFE9A8", "#E3BC5E", "#FFF9DC", "#C69E46"), emission=0.38, rough=0.60,
                          spec=0.20, bump=0.05, edge_fac=0.30, grain=0.16, mottle_scale=5.0)
    m["cream"] = wcm("cream", ("#FFF0C4", "#E8CD90", "#FFFBEA", "#CFB173"), emission=0.34, mottle_scale=3.4,
                     edge_fac=0.36, bump=0.08, grain=0.18, rough=0.74, spec=0.18)
    m["blossom"] = wcm("blossom", ("#FFF7E8", "#F0DCBE", "#FFFFFF", "#DFC29E"), emission=0.34, mottle_scale=3.0,
                       edge_fac=0.34, bump=0.05, grain=0.14, rough=0.78, spec=0.16)
    m["gold"] = wcm("gold", ("#F7C74C", "#DA9B26", "#FFE68E", "#B47A18"), emission=0.34, mottle_scale=4.0,
                    edge_fac=0.38, bump=0.06, grain=0.18, rough=0.62, spec=0.28)
    return m


def shadow_mat():
    m = bpy.data.materials.new("llk_soft_shadow")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = C._node(nt, "ShaderNodeOutputMaterial", (620, 0))
    bsdf = C._node(nt, "ShaderNodeBsdfPrincipled", (300, 0))
    tc = C._node(nt, "ShaderNodeTexCoord", (-720, 0))
    grad = C._node(nt, "ShaderNodeTexGradient", (-480, 0))
    grad.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    ramp = C._node(nt, "ShaderNodeValToRGB", (-230, 0))
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position = 0.0
    el[0].color = (0, 0, 0, 1)
    el[1].position = 0.60
    el[1].color = (1, 1, 1, 1)
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    mul = C._node(nt, "ShaderNodeMath", (20, 0))
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.42
    nt.links.new(ramp.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], bsdf.inputs["Alpha"])
    col = C.wc_lin("#5E3D28")
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Specular IOR Level"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = col
    bsdf.inputs["Emission Strength"].default_value = 0.52
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return m


def add_shadow(rx=0.58, ry=0.27, center=(0.055, 0.035), z=0.006):
    """Soft radial-gradient contact shadow on z=0 plane (no rectangular backdrop)."""
    n = 24
    verts = []
    for j in range(n + 1):
        for i in range(n + 1):
            verts.append((-1.0 + 2.0 * i / n, -1.0 + 2.0 * j / n, 0.0))
    faces = []
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    ob = C.mesh_obj("llk_shadow_plane", verts, faces, shadow_mat(), loc=(center[0], center[1], z),
                    scale=(rx, ry, 1.0), smooth=True)
    return ob


# ============================================================================
#  Geometry helpers
# ============================================================================
def add_glint(name, center, r, size, mat, normal=(-0.44, -0.76, 0.48), parent=None, dot=True, squash=0.94):
    """Painted watercolour highlight: one lofted pale lozenge + small secondary dot on a round surface."""
    n = Vector(normal).normalized()
    c = Vector(center)
    q = n.to_track_quat("Z", "Y")
    pos = c + n * (r * squash)
    C.ellipsoid("gl_" + name + "_hi", tuple(pos), (size[0], size[1], size[2]), mat, quat=q,
                segs=20, rings=10, parent=parent)
    if dot:
        xaxis = q @ Vector((1.0, 0.0, 0.0))
        yaxis = q @ Vector((0.0, 1.0, 0.0))
        target = pos + xaxis * (size[0] * 1.15) - yaxis * (size[1] * 1.95)
        c2 = c + (target - c).normalized() * (r * squash * 0.965)
        C.ellipsoid("gl_" + name + "_dot", tuple(c2), (size[0] * 0.34, size[1] * 0.40, size[2] * 0.85), mat,
                    quat=q, segs=14, rings=8, parent=parent)


def add_leaf(root, tag, base, tip, width, mat, vein_mat=None, hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.05),
             sway=0.0, n=11, vein_r=0.014, thick=0.028, parent=None, taper_tip=True):
    """Pointed watercolour leaf: ribbon with sinusoidal width profile + thin vein, bowed along `arc`."""
    b = Vector(base)
    t = Vector(tip)
    d = t - b
    hintv = Vector(hint).normalized()
    horiz = d.cross(hintv)
    if horiz.length < 1e-6:
        horiz = Vector((1, 0, 0))
    horiz.normalize()
    arcv = Vector(arc)
    pts = []
    widths = []
    for i in range(n):
        u = i / (float(n - 1))
        s = math.sin(PI * u)
        p = b + d * u + arcv * s + horiz * (sway * s)
        pts.append(tuple(p))
        w = width * (max(0.0, s) ** 0.70)
        if u < 0.18:
            w = max(w, width * 0.22 * (u / 0.18))
        widths.append(max(0.016, w))
    widths[0] = 0.022
    widths[-1] = 0.018
    ob = C.ribbon("leaf_" + tag, pts, widths, mat, side_hint=hint, parent=parent, smooth=True, subsurf=1)
    mod = ob.modifiers.new("leaf_solid", "SOLIDIFY")
    mod.thickness = thick
    mod.offset = 0.0
    if vein_mat is not None:
        path = C.catmull_rom(pts, 4)
        side = d.normalized().cross(hintv)
        if side.length < 1e-6:
            side = Vector((0, 0, 1))
        side.normalize()
        nrm = side.cross(d.normalized()).normalized()
        vp = [(p.x + nrm.x * 0.024, p.y + nrm.y * 0.024, p.z + nrm.z * 0.024) for p in path[:int(len(path) * 0.86)]]
        taper = [1.0 - 0.86 * (i / max(1, len(vp) - 1)) for i in range(len(vp))]
        C.curve_obj("vein_" + tag, vp, vein_r, vein_mat, parent=parent, resolution=1, taper=taper)
    return ob


def prism_xz(name, poly, y0, y1, mat, bevel=0.035, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Extrude a CCW (as seen from -Y) polygon given in (x,z) along Y from y0 to y1; bevelled toy-like slab."""
    n = len(poly)
    verts = [(x, y0, z) for (x, z) in poly] + [(x, y1, z) for (x, z) in poly]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    return C.mesh_obj(name, verts, faces, mat, loc=loc, rot=rot, parent=parent, smooth=True,
                      bevel=bevel, bevel_segs=3, weighted=True)


def sector_poly(R, a0_deg, a1_deg, n=26):
    pts = [(0.0, 0.0)]
    for i in range(n + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / n)
        pts.append((R * math.cos(a), R * math.sin(a)))
    return pts


def disc_profile(R, z0, z1):
    return [(0.0, z0), (R, z0), (R, z1), (0.0, z1)]


def blend_tuple(tag, cx, cy, cz, rx, ry, rz, mat, rng, n=3, parent=None, sep=0.9, lift=0.85, jitter=0.03):
    """Tiny five-petal blossom (white petals + gold centre), lying on a surface facing upper-left/camera."""
    e = C.add_empty("bl_" + tag, (cx, cy, cz), parent=parent)
    for k in range(n):
        ang = 2 * PI * k / n + 0.25
        px = rx * sep * math.cos(ang)
        py = ry * sep * math.sin(ang)
        C.ellipsoid("bl_%s_p%d" % (tag, k), (px, py, 0.0), (rx * 0.62, ry * 0.52, rz * 0.55), mat,
                    rot=(0.0, 0.0, ang), wobble=0.06, seed=rng.uniform(0, 20), segs=16, rings=8, parent=e)
    return e


# ============================================================================
#  01 APPLE  -- red apple, brown stem, two green leaves, cream highlight
# ============================================================================
APPLE_PROF = [(0.0, -0.54), (0.13, -0.525), (0.29, -0.46), (0.43, -0.34), (0.53, -0.18), (0.575, 0.0),
              (0.575, 0.17), (0.535, 0.305), (0.46, 0.405), (0.36, 0.465), (0.24, 0.495), (0.12, 0.505),
              (0.0, 0.508)]


def build_apple(M):
    root = C.add_empty("apple_root", (0.0, 0.0, 0.58))
    add_shadow(0.58, 0.27, (0.055, 0.035))
    red = wcm("apple_red", ("#E2433B", "#A52630", "#FF7C64", "#7C1C25"), emission=0.27, mottle_scale=2.9,
              mottle_detail=3.8, warp=0.72, edge_fac=0.46, edge_blend=0.44, bump=0.14, bump_scale=34.0,
              grain=0.30, grain_scale=5.5, rough=0.72, spec=0.24)
    dimple = wcm("apple_dimple", ("#96292A", "#6A191C", "#BE453C", "#501114"), emission=0.20, edge_fac=0.40,
                 bump=0.10, rough=0.8)
    C.lathe("apple_body", APPLE_PROF, red, segs=46, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.028, seed=3.7,
            subsurf=1)
    C.ellipsoid("apple_dimple", (0.0, 0.0, 0.492), (0.155, 0.155, 0.06), dimple, wobble=0.05, seed=2.2,
                segs=22, rings=12, parent=root)
    # small warm blush bumps on the crown (subtle apple shoulders)
    for k, (ang, rr) in enumerate(((0.6, 0.25), (2.35, 0.24), (4.1, 0.23))):
        C.ellipsoid("apple_shoulder_%d" % k, (rr * math.cos(ang), rr * math.sin(ang) * 0.94, 0.478),
                    (0.155, 0.13, 0.07), red, rot=(0.0, 0.14, ang), wobble=0.06, seed=5.0 + k, segs=20, rings=10,
                    parent=root)
    # stem (curved, chunky toy-like)
    C.tube("apple_stem", [(0.0, 0.0, 0.46), (0.015, -0.005, 0.555), (0.04, -0.01, 0.635), (0.085, -0.02, 0.71)],
           [0.060, 0.050, 0.040, 0.032], M["stem"], segs=14, steps=7, parent=root, wobble=0.03, rng=random.Random(SEED + 1))
    # two leaves
    add_leaf(root, "apple_big", (0.04, -0.01, 0.57), (0.56, -0.07, 0.70), 0.285, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.10, 0.05), sway=0.03, parent=root)
    add_leaf(root, "apple_small", (0.02, -0.01, 0.55), (-0.34, -0.05, 0.675), 0.18, M["leaf_hi"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.04), sway=-0.02, parent=root, vein_r=0.011)
    # highlight (upper-left front)
    add_glint("apple", (0.0, 0.0, 0.0), 0.645, (0.150, 0.080, 0.026), M["glint"], parent=root)


# ============================================================================
#  02 MANDARIN  -- plump orange, pores, star calyx, two leaves, tiny blossom
# ============================================================================
def build_mandarin(M):
    root = C.add_empty("md_root", (0.0, 0.0, 0.50))
    add_shadow(0.60, 0.28, (0.055, 0.035))
    orange = wcm("md_orange", ("#F48A22", "#C45910", "#FFBE60", "#9A420B"), emission=0.28, mottle_scale=3.0,
                 mottle_detail=3.8, warp=0.88, edge_fac=0.46, edge_blend=0.44, bump=0.16, bump_scale=30.0,
                 grain=0.30, grain_scale=6.0, rough=0.70, spec=0.24)
    pore = wcm("md_pore", ("#DB7418", "#B5530D", "#F7A54A", "#8C3E08"), emission=0.22, edge_fac=0.34,
               bump=0.12, rough=0.78, mottle_scale=7.0)
    R = 0.54
    C.ellipsoid("md_body", (0.0, 0.0, 0.02), (R, R * 0.975, R * 0.915), orange, wobble=0.036, seed=5.2,
                subsurf=1, segs=46, rings=28, parent=root)
    rng = random.Random(SEED + 202)
    # peel pores across the camera-facing / top hemisphere
    for k in range(30):
        th = rng.uniform(-2.55, -0.60)
        ph = rng.uniform(0.14, 1.28)
        d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
        pp = (d.x * R * 0.998, d.y * R * 0.975 * 0.998, 0.02 + d.z * R * 0.915 * 0.998)
        C.ellipsoid("md_pore_%d" % k, pp, (rng.uniform(0.026, 0.040), rng.uniform(0.026, 0.040), 0.014), pore,
                    quat=d.to_track_quat("Z", "Y"), segs=10, rings=6, parent=root)
    topz = 0.02 + R * 0.915
    # dimple star + nub
    C.ellipsoid("md_dimple", (0.0, 0.0, topz - 0.004), (0.16, 0.16, 0.055), wcm(
        "md_dimple", ("#C85F14", "#96410B", "#EC8E3A", "#7A3207"), emission=0.22, edge_fac=0.4), segs=22, rings=10,
        parent=root)
    for k in range(6):
        ang = 2 * PI * k / 6 + 0.22
        C.ellipsoid("md_star_%d" % k, (0.135 * math.cos(ang), 0.135 * math.sin(ang), topz + 0.006),
                    (0.115, 0.050, 0.030), M["leaf_dark"], rot=(0.0, 0.26, ang), wobble=0.07,
                    seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
    C.ellipsoid("md_nub", (0.0, 0.0, topz + 0.025), (0.085, 0.085, 0.060), M["stem"], wobble=0.07,
                seed=4.2, segs=18, rings=10, parent=root)
    # leaves
    add_leaf(root, "md_big", (0.05, 0.02, topz + 0.02), (0.66, -0.06, topz + 0.225), 0.31, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.11, 0.06), sway=0.03, parent=root)
    add_leaf(root, "md_small", (0.02, 0.03, topz + 0.01), (-0.42, -0.02, topz + 0.165), 0.20, M["leaf_hi"],
             M["vein"], hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.045), sway=-0.02, parent=root, vein_r=0.011)
    # tiny white blossom sitting on the top-left shoulder
    bc = Vector((-0.20, -0.20, topz - 0.075))
    for k in range(5):
        ang = 2 * PI * k / 5 + 0.3
        C.ellipsoid("md_bl_p%d" % k, (bc.x + 0.078 * math.cos(ang), bc.y + 0.078 * math.sin(ang), bc.z + 0.012),
                    (0.074, 0.052, 0.024), M["blossom"], rot=(0.28, 0.0, ang), wobble=0.05,
                    seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
    C.ellipsoid("md_bl_c", (bc.x, bc.y, bc.z + 0.032), (0.046, 0.046, 0.030), M["gold"], segs=16, rings=8,
                parent=root)
    # highlight
    add_glint("md", (0.0, 0.0, 0.02), 0.520, (0.132, 0.070, 0.024), M["glint"], parent=root)


# ============================================================================
#  03 LEMON  -- bright yellow lemon with two pointed ends, tilted, leaf + blossom
# ============================================================================
LEMON_PROF = [(0.0, -0.70), (0.038, -0.665), (0.090, -0.60), (0.175, -0.49), (0.295, -0.32), (0.395, -0.12),
              (0.435, 0.04), (0.420, 0.19), (0.355, 0.34), (0.255, 0.46), (0.155, 0.555), (0.075, 0.64), (0.0, 0.70)]


def build_lemon(M):
    root = C.add_empty("lm_root", (0.0, 0.0, 0.655), (0.10, 0.42, -0.08))
    add_shadow(0.64, 0.28, (0.055, 0.035))
    yellow = wcm("lm_yellow", ("#FAD22C", "#DBA612", "#FFF27C", "#B18508"), emission=0.31, mottle_scale=3.1,
                 mottle_detail=3.8, warp=0.80, edge_fac=0.45, edge_blend=0.44, bump=0.15, bump_scale=34.0,
                 grain=0.28, grain_scale=6.0, rough=0.68, spec=0.25)
    pore = wcm("lm_pore", ("#EDBE1E", "#C9930C", "#FFE15C", "#A37308"), emission=0.26, edge_fac=0.34,
               bump=0.12, rough=0.74, mottle_scale=7.0)
    C.lathe("lm_body", LEMON_PROF, yellow, segs=44, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.024, seed=6.4,
            subsurf=1)
    rng = random.Random(SEED + 303)
    # peel pores on the camera-facing side
    for k in range(22):
        zz = rng.uniform(-0.46, 0.44)
        rr = _prof_r(LEMON_PROF, zz)
        th = rng.uniform(-2.45, -0.70)
        C.ellipsoid("lm_pore_%d" % k, (rr * 1.002 * math.cos(th), rr * 1.002 * math.sin(th), zz),
                    (0.030, 0.030, 0.014), pore,
                    quat=Vector((math.cos(th), math.sin(th), 0.15)).normalized().to_track_quat("Z", "Y"),
                    segs=10, rings=6, parent=root)
    # tiny stem + leaves at the top tip (local)
    C.tube("lm_stem", [(0.0, 0.0, 0.665), (0.02, -0.02, 0.73), (0.06, -0.035, 0.79)], [0.050, 0.042, 0.034],
           M["stem"], segs=12, steps=6, parent=root)
    add_leaf(root, "lm_big", (0.06, -0.03, 0.775), (0.56, -0.10, 0.885), 0.27, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.10, 0.06), sway=0.03, parent=root)
    add_leaf(root, "lm_small", (0.03, -0.03, 0.76), (-0.34, -0.06, 0.86), 0.175, M["leaf_hi"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.045), sway=-0.02, parent=root, vein_r=0.011)
    # small white blossom with gold heart near stem
    bc = Vector((0.15, -0.13, 0.80))
    for k in range(5):
        ang = 2 * PI * k / 5 + 0.2
        C.ellipsoid("lm_bl_p%d" % k, (bc.x + 0.082 * math.cos(ang), bc.y + 0.018 * math.sin(ang), bc.z + 0.078 * math.sin(ang)),
                    (0.078, 0.050, 0.026), M["blossom"], rot=(0.0, -0.5, ang), wobble=0.05,
                    seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
    C.ellipsoid("lm_bl_c", (bc.x, bc.y - 0.028, bc.z), (0.048, 0.032, 0.048), M["gold"], segs=16, rings=8,
                parent=root)
    # highlight on the upper-left belly (local frame, rotated with root)
    gq = Vector((-0.45, -0.74, 0.36)).normalized().to_track_quat("Z", "Y")
    C.ellipsoid("gl_lm_hi", (-0.255, -0.335, 0.115), (0.155, 0.062, 0.028), M["glint"], quat=gq, segs=20, rings=10,
                parent=root)
    C.ellipsoid("gl_lm_dot", (-0.105, -0.445, 0.02), (0.050, 0.030, 0.024), M["glint"], quat=gq, segs=14,
                rings=8, parent=root)


def _prof_r(prof, z):
    for i in range(len(prof) - 1):
        r0, z0 = prof[i]
        r1, z1 = prof[i + 1]
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return r0 + (r1 - r0) * t
    return 0.0


# ============================================================================
#  04 GRAPES  -- violet-purple bunch, 15 grapes, stem, big leaves + tendril
# ============================================================================
GRAPE_ROWS = [
    (0.52, [-0.42, -0.14, 0.14, 0.42], [0.10, 0.05, 0.06, 0.12]),
    (0.32, [-0.50, -0.22, 0.06, 0.34], [0.03, 0.14, 0.04, 0.10]),
    (0.12, [-0.36, -0.08, 0.20], [0.00, 0.12, 0.02]),
    (-0.08, [-0.22, 0.07], [0.07, 0.10]),
    (-0.28, [-0.085], [0.10]),
]


def build_grapes(M):
    root = C.add_empty("gr_root", (0.0, 0.0, 0.52))
    add_shadow(0.58, 0.27, (0.055, 0.04))
    gp = wcm("gr_purple", ("#7E4CC6", "#4C2A8E", "#BC8CF2", "#3A1F72"), emission=0.25, mottle_scale=6.5,
             mottle_detail=3.0, warp=0.55, edge_fac=0.48, edge_blend=0.46, bump=0.10, bump_scale=56.0,
             grain=0.22, grain_scale=10.0, rough=0.70, spec=0.26)
    gp2 = wcm("gr_violet", ("#A062DC", "#6C3AA8", "#D4A8FA", "#51298C"), emission=0.27, mottle_scale=6.5,
              mottle_detail=3.0, warp=0.55, edge_fac=0.46, edge_blend=0.46, bump=0.10, bump_scale=56.0,
              grain=0.22, grain_scale=10.0, rough=0.70, spec=0.26)
    gp3 = wcm("gr_indigo", ("#6A57CE", "#40308E", "#A594F0", "#2F216E"), emission=0.25, mottle_scale=6.5,
              mottle_detail=3.0, warp=0.55, edge_fac=0.48, edge_blend=0.46, bump=0.10, bump_scale=56.0,
              grain=0.22, grain_scale=10.0, rough=0.70, spec=0.26)
    mats = [gp, gp, gp, gp2, gp, gp, gp3, gp, gp, gp, gp2, gp, gp, gp, gp3]
    rng = random.Random(SEED + 404)
    idx = 0
    glint_idx = 0
    for (zz, xs, ys) in GRAPE_ROWS:
        for x, y in zip(xs, ys):
            r = rng.uniform(0.192, 0.214)
            mat = mats[idx % len(mats)]
            idx += 1
            C.ellipsoid("gr_berry_%d" % idx, (x, y, zz), (r, r * 0.965, r * 1.035), mat, wobble=0.035,
                        seed=rng.uniform(0, 20), segs=32, rings=20, subsurf=1, parent=root)
            if y < 0.075:
                add_glint("gr_%d" % glint_idx, (x, y, zz), r, (0.074, 0.040, 0.016), M["glint"], parent=root,
                          dot=(glint_idx % 3 == 0), squash=0.96)
                glint_idx += 1
    # woody stem + twig
    C.tube("gr_stem", [(0.0, 0.10, 0.56), (0.01, 0.10, 0.68), (0.04, 0.08, 0.80), (0.12, 0.06, 0.88)],
           [0.058, 0.048, 0.040, 0.032], M["stem"], segs=14, steps=7, parent=root, wobble=0.04, rng=rng)
    C.tube("gr_twig", [(0.02, 0.09, 0.72), (0.14, 0.08, 0.77), (0.26, 0.07, 0.79)], [0.030, 0.024, 0.016],
           M["stem"], segs=10, steps=5, parent=root)
    # two big leaves + one high leaf
    add_leaf(root, "gr_left", (0.02, 0.07, 0.78), (-0.60, 0.0, 0.86), 0.33, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.11, 0.065), sway=-0.03, parent=root)
    add_leaf(root, "gr_right", (0.08, 0.07, 0.80), (0.66, 0.01, 0.90), 0.33, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.11, 0.065), sway=0.03, parent=root)
    add_leaf(root, "gr_top", (0.06, 0.06, 0.84), (-0.30, 0.02, 0.99), 0.20, M["leaf_hi"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.055), sway=-0.02, parent=root, vein_r=0.011)
    # curly tendril (screen-facing spiral)
    cx, cz, cy = 0.52, 0.85, 0.04
    pts = [(0.06, 0.07, 0.80), (0.16, 0.06, 0.83), (0.28, 0.05, 0.85)]
    for i in range(22):
        a = -0.5 + i * 0.46
        rad = 0.145 * (1.0 - 0.035 * i)
        pts.append((cx + rad * math.cos(a) * 1.05 + 0.06, cy, cz + rad * math.sin(a)))
    C.curve_obj("gr_tendril", pts, 0.019, M["leaf_hi"], parent=root, resolution=2,
                taper=[1.0 - 0.65 * (i / (len(pts) - 1)) for i in range(len(pts))])


# ============================================================================
#  05 WATERMELON  -- triangular slice: green rind, white pith, red flesh, black seeds
# ============================================================================
def build_watermelon(M):
    root = C.add_empty("wm_root", (0.0, 0.0, 0.86), (0.24, 0.0, -0.05))
    add_shadow(0.60, 0.22, (0.055, 0.02), z=0.085)
    rind = wcm("wm_rind", ("#3F9E4E", "#246C3B", "#80CE66", "#184F2B"), emission=0.25, mottle_scale=4.2,
               mottle_detail=3.4, warp=0.72, edge_fac=0.46, edge_blend=0.42, bump=0.12, bump_scale=38.0,
               grain=0.26, rough=0.80, spec=0.16)
    pith = wcm("wm_pith", ("#F4F2D6", "#D8D6A8", "#FFFDEB", "#B9B988"), emission=0.28, mottle_scale=3.4,
               mottle_detail=3.2, edge_fac=0.40, bump=0.10, grain=0.22, rough=0.82, spec=0.14)
    flesh = wcm("wm_flesh", ("#F04C4B", "#BE2A38", "#FF8372", "#962031"), emission=0.30, mottle_scale=2.9,
                mottle_detail=3.8, warp=0.82, edge_fac=0.42, edge_blend=0.42, bump=0.12, bump_scale=36.0,
                grain=0.26, rough=0.72, spec=0.24)
    seed = wcm("wm_seed", ("#2A1D22", "#130C10", "#4A3942", "#0C070A"), emission=0.06, rough=0.38, spec=0.46,
               bump=0.04, edge_fac=0.30, grain=0.10, mottle_scale=6.0)
    a0, a1 = -132.0, -48.0
    # nested prisms: back (green) -> pith -> front (red flesh)
    prism_xz("wm_rind", sector_poly(0.885, a0, a1, 28), -0.10, 0.10, rind, bevel=0.040, parent=root)
    prism_xz("wm_pith", sector_poly(0.805, a0, a1, 28), -0.122, 0.122, pith, bevel=0.034, parent=root)
    prism_xz("wm_flesh", sector_poly(0.715, a0 - 0.6, a1 + 0.6, 28), -0.148, 0.148, flesh, bevel=0.040, parent=root)
    # black seeds dotted on the front flesh face
    seed_specs = [(-114, 0.40), (-101, 0.49), (-88, 0.40), (-74, 0.49), (-62, 0.39),
                  (-120, 0.56), (-107, 0.60), (-94, 0.545), (-81, 0.60), (-68, 0.55),
                  (-124, 0.47), (-56, 0.47)]
    for k, (adeg, rr) in enumerate(seed_specs):
        a = math.radians(adeg + (1.5 if k % 2 else -1.0))
        x = rr * math.cos(a)
        z = rr * math.sin(a)
        C.ellipsoid("wm_seed_%d" % k, (x, -0.152, z), (0.038, 0.020, 0.056), seed,
                    rot=(0.0, PI / 2 - a, 0.0), wobble=0.07, seed=float(k) + 1.3, segs=16, rings=10, parent=root)
    # painted juice highlight on the upper-left of the red face
    C.ellipsoid("gl_wm_hi", (-0.060, -0.152, -0.240), (0.048, 0.013, 0.105), M["glint"], rot=(0.0, 0.22, 0.0),
                segs=20, rings=10, parent=root)
    C.ellipsoid("gl_wm_dot", (0.085, -0.152, -0.375), (0.026, 0.011, 0.044), M["glint"], rot=(0.0, 0.24, 0.0),
                segs=16, rings=8, parent=root)
    # small fresh leaf tucked behind the apex (world coords, not in tilted frame)
    add_leaf(None, "wm_leaf", (0.03, 0.17, 0.92), (0.42, 0.20, 1.00), 0.17, M["leaf_hi"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.05), sway=0.02, vein_r=0.011)
    add_leaf(None, "wm_leaf2", (0.0, 0.19, 0.93), (-0.24, 0.18, 0.985), 0.12, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.05, 0.04), sway=-0.02, vein_r=0.009)


# ============================================================================
#  06 STRAWBERRY  -- plump red berry, cream seeds, leafy green calyx + stem
# ============================================================================
STRAW2_PROF = [(0.0, -0.62), (0.115, -0.595), (0.255, -0.52), (0.375, -0.40), (0.46, -0.24), (0.50, -0.06),
               (0.485, 0.10), (0.43, 0.24), (0.34, 0.35), (0.22, 0.42), (0.10, 0.458), (0.0, 0.468)]


def build_strawberry(M):
    root = C.add_empty("sb_root", (0.0, 0.0, 0.64))
    add_shadow(0.56, 0.26, (0.055, 0.035))
    red = wcm("sb_red", ("#ED3C46", "#B02035", "#FF8070", "#86172A"), emission=0.29, mottle_scale=2.8,
              mottle_detail=3.8, warp=0.78, edge_fac=0.46, edge_blend=0.44, bump=0.14, bump_scale=34.0,
              grain=0.28, grain_scale=6.0, rough=0.72, spec=0.24)
    C.lathe("sb_body", STRAW2_PROF, red, segs=44, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.030, seed=8.3,
            subsurf=1)
    rng = random.Random(SEED + 606)
    # cream seeds in staggered rings over the body
    for ri, zz in enumerate((-0.51, -0.40, -0.28, -0.16, -0.04, 0.08, 0.20, 0.31)):
        rr = _prof_r(STRAW2_PROF, zz)
        if rr <= 0.05:
            continue
        n = 8 if zz < 0.15 else 6
        for k in range(n):
            th = 2 * PI * (k + 0.5 * (ri % 2)) / n + ri * 0.33
            rad = Vector((math.cos(th), math.sin(th), 0.25)).normalized()
            pp = (rr * 1.006 * math.cos(th), rr * 1.006 * math.sin(th), zz)
            C.ellipsoid("sb_seed_%d_%d" % (ri, k), pp, (0.038, 0.028, 0.020), M["seed_cream"],
                        quat=rad.to_track_quat("Z", "Y"), segs=12, rings=8, parent=root)
    # leafy calyx: outer ring of 7, inner ring of 6
    for k in range(7):
        ang = 2 * PI * k / 7 + rng.uniform(-0.08, 0.08)
        C.ellipsoid("sb_cal_%d" % k, (0.225 * math.cos(ang), 0.225 * math.sin(ang), 0.462),
                    (0.295, 0.110, 0.044), M["leaf"], rot=(0.0, 0.38 + rng.uniform(-0.05, 0.05), ang),
                    wobble=0.08, seed=rng.uniform(0, 20), segs=22, rings=10, parent=root)
    for k in range(6):
        ang = 2 * PI * k / 6 + 0.4
        C.ellipsoid("sb_cal2_%d" % k, (0.118 * math.cos(ang), 0.118 * math.sin(ang), 0.502),
                    (0.175, 0.074, 0.036), M["leaf_hi"], rot=(0.0, 0.11, ang), wobble=0.07,
                    seed=rng.uniform(0, 20), segs=18, rings=8, parent=root)
    # little stem
    C.ellipsoid("sb_stem", (0.022, 0.012, 0.558), (0.058, 0.054, 0.130), M["stem"], rot=(0.28, 0.20, 0.0),
                wobble=0.05, seed=3.0, segs=18, rings=10, parent=root)
    # highlights on the camera-facing belly
    g1 = Vector((-0.36, -0.895, 0.26)).normalized()
    C.ellipsoid("gl_sb_hi", (-0.20, -0.465, 0.055), (0.120, 0.064, 0.026), M["glint"],
                quat=g1.to_track_quat("Z", "Y"), segs=20, rings=10, parent=root)
    g2 = Vector((0.30, -0.925, 0.10)).normalized()
    C.ellipsoid("gl_sb_dot", (0.175, -0.475, -0.14), (0.052, 0.034, 0.022), M["glint"],
                quat=g2.to_track_quat("Z", "Y"), segs=16, rings=8, parent=root)


# ============================================================================
#  07 CHERRY  -- three deep-red cherries, joined green stems, leaves
# ============================================================================
CHERRY_PROF = [(0.0, -0.365), (0.10, -0.35), (0.21, -0.30), (0.30, -0.22), (0.355, -0.10), (0.375, 0.03),
               (0.367, 0.15), (0.335, 0.25), (0.275, 0.32), (0.195, 0.36), (0.11, 0.378), (0.0, 0.385)]


def build_cherry(M):
    root = C.add_empty("ch_root", (0.0, 0.0, 0.0))
    add_shadow(0.62, 0.24, (0.05, 0.035), z=0.02)
    red = wcm("ch_red", ("#E02E47", "#A3152F", "#FF7070", "#7C0E24"), emission=0.28, mottle_scale=2.9,
              mottle_detail=3.8, warp=0.76, edge_fac=0.48, edge_blend=0.46, bump=0.10, bump_scale=38.0,
              grain=0.24, grain_scale=6.0, rough=0.64, spec=0.30)
    # three cherries: A front-left, B front-right, C smaller behind/top
    C.lathe("ch_a", CHERRY_PROF, red, segs=42, loc=(-0.34, 0.02, 0.42), scale=(1.08, 1.00, 1.05),
            wobble=0.030, seed=1.3, subsurf=1, parent=root)
    C.lathe("ch_b", CHERRY_PROF, red, segs=42, loc=(0.34, 0.04, 0.38), scale=(1.02, 0.98, 1.00),
            wobble=0.028, seed=4.7, subsurf=1, parent=root)
    C.lathe("ch_c", CHERRY_PROF, red, segs=38, loc=(0.03, 0.30, 0.64), scale=(0.78, 0.74, 0.78),
            wobble=0.028, seed=7.1, subsurf=1, parent=root)
    dimple = wcm("ch_dimple", ("#96213A", "#6A1226", "#BE3A50", "#4E0B1A"), emission=0.22, edge_fac=0.40,
                 bump=0.08, rough=0.74)
    C.ellipsoid("ch_dim_a", (-0.34, 0.02, 0.812), (0.085, 0.085, 0.042), dimple, segs=18, rings=10, parent=root)
    C.ellipsoid("ch_dim_b", (0.34, 0.04, 0.756), (0.080, 0.080, 0.040), dimple, segs=18, rings=10, parent=root)
    C.ellipsoid("ch_dim_c", (0.03, 0.30, 0.935), (0.060, 0.060, 0.032), dimple, segs=16, rings=8, parent=root)
    rng = random.Random(SEED + 707)
    sg = M["stem_green"]
    # stems converging at a knot
    C.tube("ch_stem_a", [(-0.34, 0.02, 0.79), (-0.33, 0.035, 0.88), (-0.21, 0.055, 1.02), (0.0, 0.07, 1.14)],
           [0.036, 0.031, 0.027, 0.025], sg, segs=12, steps=7, parent=root, wobble=0.04, rng=rng)
    C.tube("ch_stem_b", [(0.34, 0.04, 0.735), (0.32, 0.055, 0.84), (0.20, 0.065, 1.00), (0.0, 0.07, 1.14)],
           [0.036, 0.031, 0.027, 0.025], sg, segs=12, steps=7, parent=root, wobble=0.04, rng=rng)
    C.tube("ch_stem_c", [(0.03, 0.29, 0.915), (0.03, 0.23, 1.00), (0.02, 0.15, 1.09), (0.0, 0.07, 1.14)],
           [0.030, 0.027, 0.025, 0.024], sg, segs=12, steps=6, parent=root)
    C.tube("ch_stem_main", [(0.0, 0.07, 1.14), (0.05, 0.07, 1.24), (0.15, 0.06, 1.32), (0.27, 0.05, 1.37)],
           [0.031, 0.028, 0.024, 0.020], sg, segs=12, steps=6, parent=root)
    C.ellipsoid("ch_knot", (0.0, 0.07, 1.142), (0.062, 0.060, 0.050), sg, wobble=0.06, seed=2.0, segs=18,
                rings=10, parent=root)
    # leaves
    add_leaf(root, "ch_leaf_big", (0.07, 0.06, 1.215), (0.65, 0.02, 1.355), 0.29, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.10, 0.06), sway=0.03, parent=root)
    add_leaf(root, "ch_leaf_left", (0.02, 0.07, 1.19), (-0.44, 0.04, 1.335), 0.21, M["leaf_hi"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.05), sway=-0.02, parent=root, vein_r=0.011)
    add_leaf(root, "ch_leaf_small", (0.14, 0.06, 1.22), (0.44, 0.00, 1.13), 0.16, M["leaf_dark"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.07, 0.03), parent=root, vein_r=0.010)
    # highlights
    add_glint("ch_a", (-0.34, 0.02, 0.42), 0.385, (0.105, 0.060, 0.022), M["glint"], parent=root)
    add_glint("ch_b", (0.34, 0.04, 0.38), 0.366, (0.090, 0.052, 0.020), M["glint"], parent=root)
    add_glint("ch_c", (0.03, 0.30, 0.64), 0.286, (0.062, 0.038, 0.016), M["glint"], parent=root, dot=False)


# ============================================================================
#  08 KIWI  -- cut half: fuzzy brown skin ring, bright green flesh, pale core, black seed ring
# ============================================================================
def build_kiwi(M):
    add_shadow(0.62, 0.27, (0.055, 0.04))
    root = C.add_empty("kw_root", (0.0, 0.02, 0.645), (1.03, 0.0, -0.10))
    brown = wcm("kw_skin", ("#9C6C40", "#6C4424", "#CB9862", "#513016"), emission=0.22, mottle_scale=9.0,
                mottle_detail=4.0, warp=1.0, edge_fac=0.46, edge_blend=0.42, bump=0.30, bump_scale=24.0,
                grain=0.36, grain_scale=16.0, rough=0.90, spec=0.08)
    green = wcm("kw_green", ("#7FC041", "#4F9028", "#B8E66C", "#3A701C"), emission=0.21, mottle_scale=2.6,
                mottle_detail=3.8, warp=0.74, edge_fac=0.42, edge_blend=0.42, bump=0.11, bump_scale=38.0,
                grain=0.24, grain_scale=6.0, rough=0.74, spec=0.22)
    pale = wcm("kw_pale", ("#C6DF78", "#98B54A", "#E2F0A0", "#7B9636"), emission=0.15, mottle_scale=3.2,
               edge_fac=0.36, bump=0.09, grain=0.20, rough=0.78, spec=0.18)
    cream = wcm("kw_cream", ("#F5E7B4", "#D9C581", "#FFF5D2", "#BCA75E"), emission=0.12, mottle_scale=3.2,
                edge_fac=0.36, bump=0.08, grain=0.18, rough=0.76, spec=0.16)
    ray = wcm("kw_ray", ("#E3EEA6", "#C4D87E", "#F5F8C8", "#A8BE68"), emission=0.14, rough=0.82, spec=0.10,
              edge_fac=0.2, bump=0.03, grain=0.12, mottle_scale=5.0)
    kw_glint = wcm("kw_glint", ("#FFF4DC", "#F3D9B5", "#FFFDF4", "#E9C49C"), emission=0.42, rough=0.58, spec=0.24,
                   bump=0.02, bump_scale=50.0, edge_fac=0.16, edge_blend=0.3, grain=0.07, grain_scale=10.0,
                   mottle_scale=2.2, mottle_detail=2.5)
    seed = wcm("kw_seed", ("#2A2126", "#120D11", "#4B3E45", "#0B080A"), emission=0.05, rough=0.36, spec=0.46,
               bump=0.03, edge_fac=0.28, grain=0.08, mottle_scale=6.0)
    # 1) fuzzy brown body (local Z = face normal)
    skin_prof = [(0.0, -0.17), (0.56, -0.17), (0.68, -0.13), (0.725, -0.05), (0.725, 0.07), (0.69, 0.13),
                 (0.63, 0.155), (0.0, 0.16)]
    C.lathe("kw_skin_body", skin_prof, brown, segs=48, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.032, seed=9.2,
            subsurf=1)
    # 2) green cut face (slightly proud of the brown ring, soft rounded rim)
    green_prof = [(0.0, 0.10), (0.605, 0.10), (0.632, 0.128), (0.638, 0.155), (0.605, 0.185), (0.50, 0.197),
                  (0.0, 0.200)]
    C.lathe("kw_green_face", green_prof, green, segs=48, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.018,
            seed=2.6)
    # 3) pale inner zone
    C.lathe("kw_pale_zone", [(0.0, 0.192), (0.355, 0.192), (0.355, 0.210), (0.30, 0.214), (0.0, 0.215)], pale,
            segs=40, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.010, seed=1.4)
    # 4) pale radial rays
    n_rays = 24
    for k in range(n_rays):
        a = 2 * PI * k / n_rays + 0.07 * math.sin(k * 2.3)
        r0 = 0.172
        r1 = 0.545 + 0.022 * math.sin(k * 1.7)
        pts = []
        for i in range(6):
            u = i / 5.0
            rr = r0 + (r1 - r0) * u
            aa = a + 0.055 * math.sin(PI * u) * (1 if k % 2 else -1)
            pts.append((rr * math.cos(aa), rr * math.sin(aa), 0.217 + 0.004 * u))
        C.curve_obj("kw_ray_%02d" % k, pts, 0.0075 if k % 2 else 0.0060, ray, parent=root, resolution=1,
                    taper=[0.55 + 0.45 * math.sin(PI * i / 5.0) for i in range(6)])
    # 5) black seeds in a ring around the core (slight radial teardrops)
    rng = random.Random(SEED + 808)
    for k in range(20):
        a = 2 * PI * k / 20 + rng.uniform(-0.055, 0.055)
        rr = 0.255 + rng.uniform(-0.014, 0.018)
        C.ellipsoid("kw_seed_%02d" % k, (rr * math.cos(a), rr * math.sin(a), 0.220),
                    (0.052, 0.024, 0.019), seed, rot=(0.0, 0.0, a + rng.uniform(-0.12, 0.12)), wobble=0.07,
                    seed=float(k) + 0.5, segs=16, rings=10, parent=root)
    # 6) cream core
    C.lathe("kw_core", [(0.0, 0.205), (0.155, 0.205), (0.155, 0.225), (0.125, 0.231), (0.0, 0.233)], cream,
            segs=36, loc=(0.0, 0.0, 0.0), parent=root, wobble=0.035, seed=4.1)
    # 7) painted highlight on the upper-left of the cut face (local frame: -x, +y)
    C.ellipsoid("gl_kw_hi", (-0.365, 0.335, 0.201), (0.165, 0.060, 0.018), kw_glint, rot=(0.0, 0.0, 0.72),
                segs=20, rings=10, parent=root)
    C.ellipsoid("gl_kw_dot", (-0.500, 0.150, 0.193), (0.055, 0.028, 0.016), kw_glint, rot=(0.0, 0.0, 0.72),
                segs=14, rings=8, parent=root)
    # 8) little stem + two leaves at the top-right edge (world coords)
    C.tube("kw_stem", [(0.48, 0.25, 1.085), (0.55, 0.24, 1.13), (0.61, 0.23, 1.155)], [0.052, 0.044, 0.036],
           M["stem"], segs=12, steps=6)
    add_leaf(None, "kw_leaf_big", (0.59, 0.23, 1.14), (0.88, 0.18, 1.245), 0.225, M["leaf"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.09, 0.07), sway=0.03)
    add_leaf(None, "kw_leaf_small", (0.58, 0.23, 1.15), (0.40, 0.13, 1.38), 0.17, M["leaf_hi"], M["vein"],
             hint=(0.0, -1.0, 0.0), arc=(0.0, -0.06, 0.05), vein_r=0.011)


BUILDERS = {
    "01": build_apple, "02": build_mandarin, "03": build_lemon, "04": build_grapes,
    "05": build_watermelon, "06": build_strawberry, "07": build_cherry, "08": build_kiwi,
}


# ============================================================================
#  Camera / lights / scene
# ============================================================================
def make_frame():
    off = Vector(FRAME_BASE["offset"]).normalized()
    target = Vector(FRAME_BASE["target"])
    loc = target + off * FRAME_BASE["dist"]
    q = (-off).to_track_quat("-Z", "Y")
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=FRAME_BASE["ortho"], dist=FRAME_BASE["dist"],
                target=list(target), offset=list(FRAME_BASE["offset"]))


def llk_lights():
    """Unified warm-neutral daylight: soft key from upper-LEFT, fill from right, top air, mild warm rim."""
    C.set_world("#FFF4E6", 0.50)
    C.area_light("key_left_soft", (-4.9, -5.4, 8.0), (0.0, 0.0, 0.62), 460, "#FFF1DC", size=7.5)
    C.area_light("fill_right", (5.6, -4.6, 4.8), (0.0, 0.0, 0.55), 185, "#FFF8EE", size=8.5)
    C.area_light("top_air", (0.2, -1.2, 10.2), (0.0, 0.0, 0.55), 115, "#FFF4E8", size=8.0)
    C.area_light("rim_back_warm", (2.8, 5.4, 6.6), (0.0, 0.0, 0.65), 160, "#FFE8C2", size=7.0)


def build_scene(tile, fr, res, samples):
    C.purge_scene()
    C.TIME = "day"
    C.NIGHT = False
    C.MATS = {}
    C.RNG = None
    C.configure_render(res=res, samples=samples, threads=THREADS)
    C.apply_camera(fr)
    llk_lights()
    M = common_mats()
    BUILDERS[tile](M)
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


def autofit(tile, res=320, samples=10):
    cam = make_frame()
    build_scene(tile, cam, res, samples)
    # NOTE: the soft contact shadow is part of the visible tile, so it stays in the fitted bbox
    p = os.path.join(PREVIEW, "_fit_%s.png" % tile)
    bpy.context.scene.render.filepath = p
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    bb = C.measure_bbox(p, 0.03)
    if bb is None:
        raise RuntimeError("autofit: empty render for tile %s" % tile)
    fr2 = C.refine_framing(cam, bb, res, res, TARGET_SPAN)
    fr2["fit_bbox"] = list(bb)
    log("AUTOFIT %s bbox=%s ortho=%.4f loc=%s (%.1fs)" % (
        tile, bb, fr2["ortho"], [round(x, 3) for x in fr2["loc"]], time.time() - t0))
    return fr2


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
           "--time", "day", "--subject", POST_SUBJECT]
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
    st = C.postprocess(d["in"], d["out"], d.get("subject", POST_SUBJECT), d.get("time", "day"), seed=SEED)
    print("POST_STATS " + json.dumps(st, ensure_ascii=False), flush=True)


def run_one(tile, fr, args, timings, details, fit_s):
    key = TILE_KEY[tile]
    if args.preview:
        raw = os.path.join(PREVIEW, "_raw_%s%s.png" % (key, args.tag))
        out = os.path.join(PREVIEW, "%s%s.png" % (key, args.tag))
        blend = None
    else:
        raw = os.path.join(RAW_DIR, "raw_%s.png" % key)
        out = os.path.join(FINAL_DIR, "%s.png" % key)
        blend = os.path.join(BLEND_DIR, "g2_%s.blend" % key)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    os.makedirs(CHECK_DIR, exist_ok=True)
    if blend:
        os.makedirs(os.path.dirname(blend), exist_ok=True)
    t_build = time.time()
    build_scene(tile, fr, args.res, args.samples)
    build_s = time.time() - t_build
    sc = bpy.context.scene
    sc.render.filepath = raw
    blend_s = 0.0
    if blend and not args.no_blend:
        tb = time.time()
        try:
            bpy.ops.file.pack_all()
        except Exception as e:
            log("PACK_WARN %s" % e)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        blend_s = time.time() - tb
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
        stats, _plog = run_post(raw, out)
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
        "tile": tile, "name": TILE_NAME[tile], "render_seconds": round(render_s, 2),
        "post_seconds": round(post_s, 2), "build_seconds": round(build_s, 2),
        "blend_seconds": round(blend_s, 2), "fit_seconds": round(fit_s, 2), "total_seconds": round(total, 2),
        "resolution": args.res, "samples": args.samples, "engine": "CYCLES", "device": "CPU", "threads": THREADS,
        "raw": raw, "output": out, "blend": blend, "stats": stats,
    }
    merge_json(os.path.join(WORK, "timings.json"), {key: round(total, 1)})
    merge_json(os.path.join(WORK, "timings_detail.json"), {key: details[key]})
    log("WC_DONE %s render=%.2fs post=%.2fs total=%.2fs" % (key, render_s, post_s, total))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="style_c_g2_llk_a.py")
    ap.add_argument("--only", default="all")
    ap.add_argument("--samples", type=int, default=60)
    ap.add_argument("--res", type=int, default=512)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--no-blend", action="store_true")
    ap.add_argument("--no-post", action="store_true")
    ap.add_argument("--tag", default="")
    return ap.parse_args(argv)


def resolve_tiles(only):
    s = (only or "all").strip()
    if s in ("all", "*", ""):
        return [t[0] for t in TILES]
    out = []
    for tok in s.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if tok in TILE_NUM:
            out.append(tok)
        else:
            for num, name, _ in TILES:
                if tok == name:
                    out.append(num)
    return out


def blender_main():
    args = parse_args()
    for d in (WORK, PREVIEW, RAW_DIR, CHECK_DIR, FINAL_DIR, SIZES_DIR, BLEND_DIR):
        os.makedirs(d, exist_ok=True)
    tiles = resolve_tiles(args.only)
    log("G2LLKA_START tiles=%s res=%d samples=%d preview=%s seed=%d threads=%d" % (
        tiles, args.res, args.samples, args.preview, SEED, THREADS))
    timings, details = {}, {}
    frames = load_frames()
    for tile in tiles:
        fit_s = 0.0
        if args.refit or tile not in frames:
            t0 = time.time()
            frames[tile] = autofit(tile)
            fit_s = time.time() - t0
            save_frames(frames)
        run_one(tile, frames[tile], args, timings, details, fit_s)
    log("G2LLKA_ALL_DONE")


# ============================================================================
#  Self-check (venv python; no bpy) : PNG validation + 160/256 downsample + contact sheets
# ============================================================================
PASTELS = [(255, 240, 214), (225, 244, 224), (222, 240, 250), (240, 229, 250),
           (255, 232, 236), (255, 247, 214), (222, 247, 242), (250, 235, 224)]


def selfcheck():
    import numpy as np
    from PIL import Image
    os.makedirs(CHECK_DIR, exist_ok=True)
    os.makedirs(SIZES_DIR, exist_ok=True)
    names = [TILE_KEY[t[0]] for t in TILES]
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
        rgb = arr[..., :3].astype(np.float32) / 255.0
        inside = al > 128
        lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        mx = rgb.max(axis=-1)
        mn = rgb.min(axis=-1)
        sat = np.where(mx > 1e-5, (mx - mn) / np.maximum(mx, 1e-5), 0.0)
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
        d["subject_span_max"] = max(d["subject_span_w"], d["subject_span_h"])
        d["min_margin"] = min(d["margin_left"], d["margin_right"], d["margin_top"], d["margin_bottom"])
        if inside.any():
            d["mean_lum_inside"] = round(float(lum[inside].mean()), 3)
            d["p05_lum_inside"] = round(float(np.percentile(lum[inside], 5)), 3)
            d["p95_lum_inside"] = round(float(np.percentile(lum[inside], 95)), 3)
            d["mean_sat_inside"] = round(float(sat[inside].mean()), 3)
            d["clipped_hi_frac"] = round(float((lum[inside] > 0.96).mean()), 4)
            d["dark_frac"] = round(float((lum[inside] < 0.20).mean()), 4)
        errs = []
        if (W, H) != (512, 512):
            errs.append("size!=512")
        if im.mode != "RGBA":
            errs.append("mode!=RGBA")
        if any(c != 0 for c in corners):
            errs.append("corner alpha != 0")
        sp = d.get("subject_span_max", 0.0)
        if not (0.715 <= sp <= 0.825):
            errs.append("span out of 0.715-0.825: %.3f" % sp)
        if d.get("min_margin", 0.0) < 0.085:
            errs.append("min margin < 8.5%%: %.3f" % d.get("min_margin", 0.0))
        if d.get("mean_sat_inside", 1.0) < 0.28:
            errs.append("low saturation: %.3f" % d.get("mean_sat_inside", 0.0))
        if d.get("clipped_hi_frac", 0.0) > 0.08:
            errs.append("overexposed hi frac: %.3f" % d.get("clipped_hi_frac", 0.0))
        if d.get("mean_lum_inside", 0.0) < 0.36:
            errs.append("too dark: %.3f" % d.get("mean_lum_inside", 0.0))
        # 160 / 256 downsamples
        im2 = im.convert("RGBA")
        for sz in (160, 256):
            dp = os.path.join(SIZES_DIR, "%s_%d.png" % (n, sz))
            im2.resize((sz, sz), Image.LANCZOS).save(dp, optimize=True)
        d["size_160"] = os.path.join(SIZES_DIR, "%s_160.png" % n)
        d["size_160_ok"] = (Image.open(d["size_160"]).size == (160, 160))
        if not d["size_160_ok"]:
            errs.append("160 down sample bad")
        d["blend"] = os.path.join(BLEND_DIR, "g2_%s.blend" % n)
        d["blend_exists"] = os.path.exists(d["blend"])
        if not d["blend_exists"]:
            errs.append("blend missing")
        d["errors"] = errs
        if errs:
            ok = False
        out[n] = d

    # ---- contact sheets -----------------------------------------------------
    contacts = {}
    # 48px actual-size on 8 pastel cells (4 x 2, 64px cells), + 4x nearest for human review
    cw, ch, cell = 4, 2, 64
    sheet = Image.new("RGB", (cw * cell, ch * cell), (255, 250, 240))
    for i, n in enumerate(names):
        p = os.path.join(FINAL_DIR, n + ".png")
        if not os.path.exists(p):
            continue
        tile = Image.open(p).convert("RGBA").resize((48, 48), Image.LANCZOS)
        bg = PASTELS[i % len(PASTELS)]
        base = Image.new("RGBA", (48, 48), bg + (255,))
        comp = Image.alpha_composite(base, tile).convert("RGB")
        sheet.paste(comp, ((i % cw) * cell + 8, (i // cw) * cell + 8))
    sp = os.path.join(CHECK_DIR, "contact_48_on_pastel.png")
    sheet.save(sp)
    contacts["contact_48_on_pastel"] = sp
    sp4 = os.path.join(CHECK_DIR, "contact_48_on_pastel_4x.png")
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(sp4)
    contacts["contact_48_on_pastel_4x"] = sp4
    # 256px on cream and on pastel
    for label, bg in (("cream", (253, 246, 228)), ("pastel", None)):
        cs = 288
        sh = Image.new("RGB", (4 * cs, 2 * cs), (253, 246, 228) if bg else (255, 250, 240))
        for i, n in enumerate(names):
            p = os.path.join(FINAL_DIR, n + ".png")
            if not os.path.exists(p):
                continue
            tile = Image.open(p).convert("RGBA").resize((256, 256), Image.LANCZOS)
            b = (bg if bg else PASTELS[i % len(PASTELS)])
            base = Image.new("RGBA", (256, 256), b + (255,))
            comp = Image.alpha_composite(base, tile).convert("RGB")
            sh.paste(comp, ((i % 4) * cs + 16, (i // 4) * cs + 16))
        cp = os.path.join(CHECK_DIR, "contact_256_on_%s.png" % label)
        sh.save(cp)
        contacts["contact_256_on_" + label] = cp

    res = {"ok": ok, "checked": len(names), "files": out, "contacts": contacts}
    json.dump(res, open(os.path.join(WORK, "selfcheck.json"), "w"), indent=1, ensure_ascii=False)
    summary = {}
    for k, v in out.items():
        summary[k] = {kk: v.get(kk) for kk in ("size", "mode", "corner_alpha_TL_TR_BL_BR", "subject_span_w",
                                               "subject_span_h", "min_margin", "mean_lum_inside",
                                               "mean_sat_inside", "clipped_hi_frac", "errors")}
    log("SELFCHECK " + json.dumps({"ok": ok, "summary": summary}, ensure_ascii=False))
    return ok


if __name__ == "__main__":
    if "--post-only" in sys.argv:
        post_only()
    elif "--selfcheck" in sys.argv:
        selfcheck()
    elif HAS_BPY:
        blender_main()
