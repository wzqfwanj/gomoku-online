#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_a_clay.py -- Style A "Handmade Clay / Felt Toy" sample set for the
"联机小游戏 · 水彩森林手账风" art-direction review (dev2, 2026-12-18).

3 subjects (fox / mushroom_forest / gomoku_icon) x 2 lighting moods (day / night)
= 6 transparent-background 1024x1024 RGBA Cycles CPU renders + 6 .blend files.

Usage (from /root/game-art):
  /opt/blender-4.5.17/blender -b --factory-startup --python blender/style_a_clay.py
  ... -- --subjects fox --times day --samples 72 --res 1024
  ... -- --preview              # quick 448px / 24spp preview into work/a_clay/preview

Everything is procedural (no external textures / downloads), geometry is baked in
world coordinates from fixed seeds, so runs are deterministic. Cycles CPU only.
"""
import bpy
import bmesh
import math
import os
import sys
import json
import time
import time as _time
import random
import argparse
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion, noise

# ----------------------------------------------------------------------------
# paths / CLI
# ----------------------------------------------------------------------------
ROOT = "/root/game-art"
OUT_RAW = os.path.join(ROOT, "out", "raw", "a_clay")
OUT_BLEND = os.path.join(ROOT, "out", "blend")
WORK = os.path.join(ROOT, "work", "a_clay")
SUBJECTS = ["fox", "mushroom_forest", "gomoku_icon"]
TIMES = ["day", "night"]
DEFAULT_SAMPLES = 72
DEFAULT_RES = 1024
DEFAULT_THREADS = 10


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser(description="Style A clay/felt renders")
    ap.add_argument("--subjects", default="all", help="all | comma list of fox,mushroom_forest,gomoku_icon")
    ap.add_argument("--times", default="all", help="all | day,night")
    ap.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    ap.add_argument("--res", type=int, default=DEFAULT_RES)
    ap.add_argument("--threads", type=int, default=DEFAULT_THREADS)
    ap.add_argument("--fill", type=float, default=0.83, help="fraction of frame occupied by subject bbox (0.83 -> ~8.5%% margins)")
    ap.add_argument("--out-dir", default=OUT_RAW)
    ap.add_argument("--blend-dir", default=OUT_BLEND)
    ap.add_argument("--work-dir", default=WORK)
    ap.add_argument("--preview", action="store_true", help="448px / 24spp preview to work/a_clay/preview, no blend/timings")
    ap.add_argument("--no-blend", action="store_true")
    ap.add_argument("--tag", default="", help="suffix for preview filenames")
    a = ap.parse_args(argv)
    if a.preview:
        a.res = 448
        a.samples = 24
        a.out_dir = os.path.join(WORK, "preview")
        a.no_blend = True
    a.subjects = SUBJECTS if a.subjects == "all" else [s.strip() for s in a.subjects.split(",") if s.strip()]
    a.times = TIMES if a.times == "all" else [s.strip() for s in a.times.split(",") if s.strip()]
    return a


# ----------------------------------------------------------------------------
# small utilities
# ----------------------------------------------------------------------------
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hx(h, mul=1.0):
    """sRGB hex -> linear RGB tuple."""
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (min(1.0, srgb_to_lin(r) * mul), min(1.0, srgb_to_lin(g) * mul), min(1.0, srgb_to_lin(b) * mul))


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a, b):
    return max(a, min(b, x))


def ease(t):
    return t * t * (3.0 - 2.0 * t)


# ----------------------------------------------------------------------------
# materials: matte hand-made clay + felt
# ----------------------------------------------------------------------------
def make_mat(name, hexcol, rough=0.62, sss=0.16, sss_scale=0.10,
             sss_radius=(1.0, 0.36, 0.22), sheen=0.06, sheen_rough=0.55,
             sheen_tint=(1.0, 0.86, 0.72), bump=0.24, bump_freq=2.2,
             grain_freq=30.0, grain=0.10, spec=0.34, coat=0.0, coat_rough=0.08,
             metallic=0.0, emission=None, emission_strength=0.0, alpha=1.0,
             felt=False, rough_var=0.0):
    """Principled clay: noisy hand-pressed colour mottling + two-scale bump
    (broad thumb dents + fine clay grain / felt fuzz)."""
    if felt:
        rough = 0.93 if rough == 0.62 else rough
        sheen = max(sheen, 0.9)
        sheen_rough = 0.65
        bump = max(bump, 0.42)
        grain_freq = 55.0
        grain = max(grain, 0.16)
        spec = min(spec, 0.18)
        sss = min(sss, 0.06)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    out = nodes.get("Material Output")
    base = hx(hexcol)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1100, 0)

    # --- broad colour mottling: clay hand-kneaded tone variation
    n_col = nodes.new("ShaderNodeTexNoise")
    n_col.location = (-850, 220)
    n_col.noise_dimensions = "3D"
    n_col.inputs["Scale"].default_value = 2.6
    n_col.inputs["Detail"].default_value = 3.0
    n_col.inputs["Roughness"].default_value = 0.55
    n_col.inputs["Distortion"].default_value = 0.45
    links.new(tc.outputs["Object"], n_col.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-600, 220)
    ramp.color_ramp.interpolation = "EASE"
    dk = tuple(clamp(c * (1.0 - grain), 0.0, 1.0) for c in base)
    lt = tuple(clamp(c * (1.0 + grain * 1.15) + grain * 0.035, 0.0, 1.0) for c in base)
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = (*dk, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*lt, 1.0)
    links.new(n_col.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # --- broad thumb dents / pressed clay
    n_big = nodes.new("ShaderNodeTexNoise")
    n_big.location = (-850, -140)
    n_big.noise_dimensions = "3D"
    n_big.inputs["Scale"].default_value = bump_freq
    n_big.inputs["Detail"].default_value = 3.0
    n_big.inputs["Roughness"].default_value = 0.58
    n_big.inputs["Distortion"].default_value = 0.7
    links.new(tc.outputs["Object"], n_big.inputs["Vector"])

    b1 = nodes.new("ShaderNodeBump")
    b1.location = (-560, -140)
    b1.inputs["Strength"].default_value = bump
    b1.inputs["Distance"].default_value = 0.09
    links.new(n_big.outputs["Fac"], b1.inputs["Height"])

    # --- fine clay grain / felt fibres
    n_fine = nodes.new("ShaderNodeTexNoise")
    n_fine.location = (-850, -480)
    n_fine.noise_dimensions = "3D"
    n_fine.inputs["Scale"].default_value = grain_freq
    n_fine.inputs["Detail"].default_value = 5.0 if felt else 4.0
    n_fine.inputs["Roughness"].default_value = 0.7
    n_fine.inputs["Distortion"].default_value = 1.1 if felt else 0.5
    links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    b2 = nodes.new("ShaderNodeBump")
    b2.location = (-300, -300)
    b2.inputs["Strength"].default_value = bump * (0.95 if felt else 0.55)
    b2.inputs["Distance"].default_value = 0.035
    links.new(n_fine.outputs["Fac"], b2.inputs["Height"])
    links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    # --- principled params
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    bsdf.inputs["Alpha"].default_value = alpha
    if sss > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = sss_radius
        bsdf.inputs["Subsurface Scale"].default_value = sss_scale
    if sheen > 0.0:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = sheen_rough
        bsdf.inputs["Sheen Tint"].default_value = (*hx("#FFE9D2"), 1.0)
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*hx(emission), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    # slight roughness break-up so highlights feel like matte hand-worked clay
    if rough_var > 0.0:
        n_r = nodes.new("ShaderNodeTexNoise")
        n_r.location = (-850, 520)
        n_r.inputs["Scale"].default_value = 7.0
        n_r.inputs["Detail"].default_value = 2.0
        links.new(tc.outputs["Object"], n_r.inputs["Vector"])
        mr = nodes.new("ShaderNodeMapRange")
        mr.location = (-600, 520)
        mr.inputs["From Min"].default_value = 0.3
        mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = rough - rough_var
        mr.inputs["To Max"].default_value = rough + rough_var
        links.new(n_r.outputs["Fac"], mr.inputs["Value"])
        links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


# ----------------------------------------------------------------------------
# object registry + geometry primitives (geometry baked in world space)
# ----------------------------------------------------------------------------
ALL_OBJS = []
_MAT_CACHE = {}


def clear_scene_state():
    global ALL_OBJS
    ALL_OBJS = []
    _MAT_CACHE = {}


def _finish(name, bm, mat, smooth=True, sharp_angle=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        if sharp_angle is not None and hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(sharp_angle))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ALL_OBJS.append(ob)
    return ob


def _lump_bm(bm, amp, freq, seed=0.0):
    """Organic hand-pressed lumps: displace along normals with 2-octave Perlin."""
    off = Vector((seed * 3.731 % 17.0 + 1.3, seed * 5.123 % 13.0 + 2.7, seed * 7.77 % 11.0 + 4.1))
    bm.normal_update()
    for v in bm.verts:
        p = v.co
        n1 = noise.noise(p * freq + off)
        n2 = noise.noise(p * (freq * 2.6) + off + Vector((4.2, 1.3, 7.1)))
        v.co = p + v.normal * ((n1 + 0.38 * n2) * amp)
    bm.normal_update()


def _xf(parent, loc, rot, scale=None):
    M = Matrix.Identity(4) if parent is None else parent.copy()
    M = M @ Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    if scale is not None:
        M = M @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    return M


def ellipsoid(name, loc, radii, mat, rot=(0, 0, 0), parent=None, seg=30, rings=18,
              lump=None, sharp_angle=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    M = _xf(parent, loc, rot, radii)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    if lump:
        _lump_bm(bm, *lump)
    return _finish(name, bm, mat, sharp_angle=sharp_angle)


def dome(name, loc, radii, mat, rot=(0, 0, 0), parent=None, seg=40, rings=20, lump=None):
    """Upper half of an ellipsoid (mushroom caps, etc.)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    kill = [v for v in bm.verts if v.co.z < -1e-5]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    M = _xf(parent, loc, rot, radii)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    if lump:
        _lump_bm(bm, *lump)
    return _finish(name, bm, mat)


def rounded_box(name, loc, dims, mat, rot=(0, 0, 0), parent=None, bevel=0.08,
                bevel_seg=4, lump=None, sharp_angle=46.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    bv = min(bevel, min(dims) * 0.46)
    if bv > 1e-4:
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=bv,
                        offset_type="OFFSET", segments=bevel_seg, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    M = _xf(parent, loc, rot)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    if lump:
        _lump_bm(bm, *lump)
    return _finish(name, bm, mat, smooth=smooth, sharp_angle=sharp_angle)


def cone(name, loc, radii, mat, rot=(0, 0, 0), parent=None, r_top=0.12,
         seg=36, lump=None):
    """Cone with rounded-ish top; spans local z -radii[2] .. +radii[2]."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=seg,
                          radius1=1.0, radius2=r_top, depth=2.0)
    M = _xf(parent, loc, rot, radii)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    if lump:
        _lump_bm(bm, *lump)
    return _finish(name, bm, mat)


def _frames(pts, closed=False):
    n = len(pts)
    tangents = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        tangents.append(t.normalized())
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.88 else Vector((0, 1, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    normals = [nrm]
    for i in range(1, n):
        t = tangents[i]
        v = normals[-1] - t * normals[-1].dot(t)
        if v.length < 1e-6:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.88 else Vector((0, 1, 0))
            v = ref - t * ref.dot(t)
        normals.append(v.normalized())
    return tangents, normals


def tube(name, pts, radii, mat, parent=None, seg=10, closed=False, caps=True,
         lump=None, squash=None, smooth=True):
    """Swept round tube through pts with (optionally varying) radius.
    squash=(nx, ny) can flatten the cross-section in the local frame."""
    P = [Vector(p) for p in pts]
    if parent is not None:
        P = [parent @ p for p in P]
    n = len(P)
    if isinstance(radii, (int, float)):
        radii = [float(radii)] * n
    elif len(radii) != n:
        radii = [radii[min(len(radii) - 1, int(i * len(radii) / n))] for i in range(n)]
    tangents, normals = _frames(P, closed=closed)
    bm = bmesh.new()
    rings = []
    sq = squash or (1.0, 1.0)
    for i in range(n):
        t = tangents[i]
        nn = normals[i]
        bb = t.cross(nn).normalized()
        r = max(radii[i], 1e-4)
        ring = []
        for j in range(seg):
            a = 2.0 * math.pi * j / seg
            off = nn * (math.cos(a) * r * sq[0]) + bb * (math.sin(a) * r * sq[1])
            ring.append(bm.verts.new(P[i] + off))
        rings.append(ring)
    m = n if closed else n - 1
    for i in range(m):
        a = rings[i]
        b = rings[(i + 1) % n]
        for j in range(seg):
            j2 = (j + 1) % seg
            try:
                bm.faces.new((a[j], a[j2], b[j2], b[j]))
            except ValueError:
                pass
    if caps and not closed:
        c0 = bm.verts.new(P[0] - tangents[0] * radii[0] * 0.35)
        c1 = bm.verts.new(P[-1] + tangents[-1] * radii[-1] * 0.35)
        for j in range(seg):
            j2 = (j + 1) % seg
            try:
                bm.faces.new((c0, rings[0][j2], rings[0][j]))
                bm.faces.new((c1, rings[-1][j], rings[-1][j2]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if lump:
        _lump_bm(bm, *lump)
    return _finish(name, bm, mat, smooth=smooth)


def catmull(ctrl, per_seg=8, closed=False):
    P = [Vector(c) for c in ctrl]
    if closed:
        ext = [P[-1]] + P + [P[0], P[1]]
        segs = len(P)
    else:
        ext = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
        segs = len(P) - 1
    out = []
    for i in range(segs):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-1])
    return out


def catmull_scalar(vals, per_seg=8, closed=False):
    P = list(vals)
    if closed:
        ext = [P[-1]] + P + [P[0], P[1]]
        segs = len(P)
    else:
        ext = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
        segs = len(P) - 1
    out = []
    for i in range(segs):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-1])
    return out


def arc_pts(center, radius, a0, a1, n, plane="XZ"):
    """Arc in a plane; angles in degrees."""
    cx, cy, cz = center
    out = []
    for i in range(n):
        a = math.radians(lerp(a0, a1, i / (n - 1)))
        c, s = math.cos(a) * radius, math.sin(a) * radius
        if plane == "XZ":
            out.append(Vector((cx + c, cy, cz + s)))
        elif plane == "XY":
            out.append(Vector((cx + c, cy + s, cz)))
        else:
            out.append(Vector((cx, cy + c, cz + s)))
    return out


def dab(name, p, r, mat, parent=None, rot=(0, 0, 0), seg=10, rings=6):
    """Tiny clay dab / crumb."""
    return ellipsoid(name, p, (r, r, r * 0.78), mat, rot=rot, parent=parent, seg=seg, rings=rings)


# ----------------------------------------------------------------------------
# shared decorative building blocks
# ----------------------------------------------------------------------------
def stitches(name, p0, p1, n, dash, gap, radius, mat, normal=(0, -1, 0), parent=None, jitter=0.006, seed=0):
    """Hand-sewn dashed stitches along a line (slightly wobbly, slightly uneven)."""
    rnd = random.Random(seed)
    P0, P1 = Vector(p0), Vector(p1)
    d = P1 - P0
    L = d.length
    dn = d.normalized()
    N = Vector(normal).normalized()
    side = dn.cross(N)
    if side.length < 1e-5:
        side = dn.cross(Vector((0, 0, 1)))
    side.normalize()
    total = n * dash + (n - 1) * gap
    start = (L - total) * 0.5
    obs = []
    for k in range(n):
        a = start + k * (dash + gap)
        b = a + dash
        off = side * rnd.uniform(-jitter, jitter) + N * rnd.uniform(0.0, 0.008)
        if parent is not None:
            pa = parent @ (P0 + dn * a + off)
            pb = parent @ (P0 + dn * b + off)
        else:
            pa = P0 + dn * a + off
            pb = P0 + dn * b + off
        mid = (pa + pb) * 0.5 + N * 0.004 + side * rnd.uniform(-0.004, 0.004)
        obs.append(tube("%s_%02d" % (name, k), [pa - dn * 0.02, pa, mid, pb, pb + dn * 0.02],
                        [radius * 0.55, radius, radius * 1.06, radius, radius * 0.55], mat, seg=7))
    return obs


def grass_tuft(name, base, n, height, mat, seed=0, spread=0.55, blade_r=0.036):
    rnd = random.Random(seed)
    bx, by, bz = base
    for k in range(n):
        ang = rnd.uniform(0, 2 * math.pi)
        lean = rnd.uniform(0.35, 1.0) * spread
        h = height * rnd.uniform(0.62, 1.12)
        dx, dy = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(6):
            t = i / 5.0
            pts.append(Vector((bx + dx * lean * h * t * t * 0.95 + rnd.uniform(-0.01, 0.01),
                               by + dy * lean * h * t * t * 0.95 + rnd.uniform(-0.01, 0.01),
                               bz + h * t - 0.03)))
        rr = [blade_r * rnd.uniform(0.8, 1.15) * (1.0 - 0.86 * (i / 5.0) ** 1.4) + 0.004 for i in range(6)]
        tube("%s_%02d" % (name, k), pts, rr, mat, seg=7, lump=(0.004, 18.0, seed + k))
    # a small soil/moss bump at the root
    ellipsoid(name + "_root", (bx, by, bz + 0.015), (0.09, 0.09, 0.05), mat, seg=14, rings=8)


def flower(name, base, s, petal_mat, center_mat, stem_mat, leaf_mat, seed=0, head_tilt=38.0, n_petals=5):
    rnd = random.Random(seed)
    bx, by, bz = base
    # stem
    stem_h = 0.42 * s
    sp = [Vector((bx, by, bz - 0.02)),
          Vector((bx + 0.02 * s, by - 0.01 * s, bz + stem_h * 0.4)),
          Vector((bx - 0.015 * s, by - 0.01 * s, bz + stem_h * 0.75)),
          Vector((bx + 0.01 * s, by - 0.03 * s, bz + stem_h))]
    tube(name + "_stem", sp, [0.036 * s, 0.03 * s, 0.027 * s, 0.026 * s], stem_mat, seg=8)
    # leaves
    for i, (a, ln) in enumerate([(-0.85, 0.18), (0.9, 0.15)]):
        ang = a + rnd.uniform(-0.2, 0.2)
        lp = Vector((bx + math.cos(ang) * 0.09 * s, by - 0.02 * s, bz + 0.12 * s + i * 0.03 * s))
        ellipsoid("%s_leaf%d" % (name, i), lp + Vector((math.cos(ang) * ln * s * 0.5, 0, 0.02 * s)),
                  (ln * s, 0.055 * s, 0.035 * s), leaf_mat, rot=(0.0, -ang * 0.35, 0.0), seg=14, rings=8)
    # head
    hp = Vector((bx + 0.01 * s, by - 0.035 * s, bz + stem_h + 0.045 * s))
    P = Matrix.Translation(hp) @ Euler((math.radians(head_tilt), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.3, 0.3)), "XYZ").to_matrix().to_4x4()
    pr = 0.092 * s
    for k in range(n_petals):
        ang = 2 * math.pi * k / n_petals + rnd.uniform(-0.05, 0.05)
        c = Vector((math.cos(ang) * pr * 1.05, math.sin(ang) * pr * 1.05, 0.0))
        ellipsoid("%s_petal%d" % (name, k), c, (pr * 1.08, pr * 0.84, pr * 0.34), petal_mat,
                  rot=(0, 0, ang), parent=P, seg=16, rings=10, lump=(0.004 * s, 14.0, seed + k))
    ellipsoid(name + "_center", (0, 0, 0.028 * s), (pr * 0.62, pr * 0.62, pr * 0.5), center_mat,
              parent=P, seg=16, rings=10, lump=(0.003 * s, 22.0, seed + 9))


def make_mushroom(name, base, s, cap_mat, dot_mat, stem_mat, gill_mat, rim_mat,
                  seed=0, tilt=(0.0, 0.0), n_dots=7, frame=True):
    """Clay/plush mushroom: cream stem, red half-dome cap, cream clay dots."""
    rnd = random.Random(seed)
    base = Vector(base)
    P = Matrix.Translation(base) @ Euler((rnd.uniform(-0.05, 0.05), tilt[0], tilt[1]), "XYZ").to_matrix().to_4x4()
    # stem (slightly bent, flared at top)
    sp = [Vector((0.07 * s, 0.01 * s, -0.10 * s)),
          Vector((0.045 * s, 0.01 * s, 0.10 * s)),
          Vector((0.01 * s, 0.0, 0.30 * s)),
          Vector((0.0, 0.0, 0.48 * s)),
          Vector((0.02 * s, 0.0, 0.66 * s)),
          Vector((0.015 * s, 0.0, 0.76 * s))]
    sr = [0.30 * s, 0.225 * s, 0.19 * s, 0.185 * s, 0.215 * s, 0.25 * s]
    tube(name + "_stem", sp, sr, stem_mat, parent=P, seg=18, lump=(0.018 * s, 5.0 / max(s, 0.4) * 0.5, seed))
    # gill / underside cushion
    ellipsoid(name + "_gill", (0.02 * s, 0.0, 0.705 * s), (0.47 * s, 0.47 * s, 0.095 * s), gill_mat, parent=P, seg=28, rings=12)
    # red cap dome
    dome(name + "_cap", (0.02 * s, 0.0, 0.70 * s), (0.56 * s, 0.56 * s, 0.45 * s), cap_mat, parent=P, seg=44, rings=24,
         lump=(0.016 * s, 3.6 / max(s, 0.5), seed + 2))
    # rolled clay lip around the cap edge
    lip = [Vector((0.02 * s + 0.535 * s * math.cos(a), 0.535 * s * math.sin(a), 0.705 * s)) for a in
           [2 * math.pi * k / 36 for k in range(36)]]
    tube(name + "_lip", lip, 0.062 * s, rim_mat, parent=P, seg=10, closed=True)
    # cream clay dots on the dome
    for k in range(n_dots):
        u = (k + 0.5) / n_dots
        phi = 0.26 + 0.96 * (u ** 0.88) + rnd.uniform(-0.05, 0.05)
        theta = k * 2.39996 + rnd.uniform(-0.28, 0.28)
        rx, ry, rz = 0.56 * s, 0.56 * s, 0.45 * s
        px, py, pz = rx * math.sin(phi) * math.cos(theta), ry * math.sin(phi) * math.sin(theta), rz * math.cos(phi)
        nrm = Vector((px / (rx * rx), py / (ry * ry), pz / (rz * rz))).normalized()
        rd = s * rnd.uniform(0.075, 0.112)
        q = Vector((0, 0, 1)).rotation_difference(nrm)
        Pd = P @ Matrix.Translation(Vector((0.02 * s + px, py, 0.70 * s + pz)) + nrm * (rd * 0.06)) @ q.to_matrix().to_4x4()
        ellipsoid("%s_dot%02d" % (name, k), (0, 0, 0), (rd, rd, rd * 0.36), dot_mat, parent=Pd, seg=16, rings=10,
                  lump=(rd * 0.10, 16.0, seed + k))


def pebble(name, loc, radii, mat, rot=(0, 0, 0), seed=0, parent=None):
    return ellipsoid(name, loc, radii, mat, rot=rot, parent=parent, seg=20, rings=12,
                     lump=(min(radii) * 0.22, 6.0, seed))


def fern(name, base, direction, length, mat_stem, mat_leaf, seed=0, scale=1.0, n_pairs=7):
    """Curved clay fern frond with paired leaflets."""
    rnd = random.Random(seed)
    bx, by, bz = base
    dx, dy = direction
    ln = math.hypot(dx, dy)
    dx, dy = dx / ln, dy / ln
    pts = []
    for i in range(14):
        t = i / 13.0
        out = length * (t ** 1.25)
        rise = 0.22 * scale * math.sin(t * math.pi * 0.82) + 0.10 * scale * t
        pts.append(Vector((bx + dx * out, by + dy * out - 0.10 * scale * t * t, bz + rise + 0.02)))
    tube(name + "_stem", pts, [0.036 * scale * (1 - 0.72 * (i / 13.0)) + 0.008 for i in range(14)], mat_stem, seg=8)
    for k in range(n_pairs):
        t = 0.14 + 0.80 * k / (n_pairs - 1)
        idx = int(t * 13)
        p = pts[idx]
        size = (1.0 - 0.62 * t) * 0.155 * scale
        tangent = (pts[min(idx + 1, 13)] - pts[max(idx - 1, 0)]).normalized()
        side = Vector((-tangent.y, tangent.x, 0)).normalized()
        for sgn in (-1, 1):
            ang = 0.92
            dirv = (side * sgn * math.cos(ang * 0.5) + tangent * 0.45).normalized()
            c = p + dirv * size * 0.95 + Vector((0, 0, 0.012))
            yaw = math.atan2(dirv.y, dirv.x) + rnd.uniform(-0.12, 0.12)
            ellipsoid("%s_leaf%02d_%d" % (name, k, sgn), c, (size, size * 0.44, size * 0.24), mat_leaf,
                      rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.35, 0.1), yaw), seg=14, rings=8,
                      lump=(size * 0.12, 16.0, seed + k * 2 + sgn))


def heart(name, parent, loc, s, mat, rot=(0, 0, 0)):
    """Tiny clay heart in the local XZ plane."""
    P = (parent.copy() if parent is not None else Matrix.Identity(4)) @ Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    ellipsoid(name + "_l", (-0.048 * s, 0, 0.045 * s), (0.062 * s, 0.024 * s, 0.062 * s), mat, parent=P, seg=16, rings=10)
    ellipsoid(name + "_r", (0.048 * s, 0, 0.045 * s), (0.062 * s, 0.024 * s, 0.062 * s), mat, parent=P, seg=16, rings=10)
    ellipsoid(name + "_b", (0, 0, -0.028 * s), (0.085 * s, 0.024 * s, 0.085 * s), mat, rot=(0, math.radians(45), 0),
              parent=P, seg=16, rings=10)


def tiny_star(name, parent, loc, r, mat, rot=(0, 0, 0), depth=0.36):
    """Soft 4-point clay sparkle (two crossed flattened ellipsoids)."""
    P = (parent.copy() if parent is not None else Matrix.Identity(4)) @ Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    ellipsoid(name + "_h", (0, 0, 0), (r, r * depth, r * 0.36), mat, parent=P, seg=16, rings=10)
    ellipsoid(name + "_v", (0, 0, 0), (r * 0.38, r * depth, r), mat, parent=P, seg=16, rings=10)


def crescent(name, center, r, mat, rot=(0, 0, 0), thick=0.26, depth=0.46, halo_mat=None, parent=None):
    """Clay crescent moon: thick tapered arc, flat-ish, facing camera."""
    P = (parent.copy() if parent is not None else Matrix.Identity(4)) @ Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    pts = []
    rr = []
    a0, a1 = math.radians(52), math.radians(308)
    n = 30
    for i in range(n):
        t = i / (n - 1)
        a = lerp(a0, a1, t)
        pts.append(Vector((math.cos(a) * r, 0.0, math.sin(a) * r)))
        rr.append((math.sin(t * math.pi) ** 0.72) * r * thick + 0.012)
    ob = tube(name, pts, rr, mat, parent=P, seg=14, squash=(1.0, depth), lump=(r * 0.045, 8.0, 3.0))
    # soft glow shell
    if halo_mat is not None:
        ellipsoid(name + "_halo", (0, 0.02, 0), (r * 1.30, r * 0.46, r * 1.30), halo_mat, parent=P, seg=24, rings=14)
    return ob


def glow_firefly(name, pos, r, m_core, m_mid, m_outer):
    """Bright warm firefly: tiny hot core + two nested translucent emission
    shells (soft orange halo instead of a hard cream bubble). Never framed."""
    obs = [ellipsoid(name, pos, (r, r, r), m_core, seg=16, rings=10),
           ellipsoid(name + "_g1", pos, (r * 1.75, r * 1.75, r * 1.75), m_mid, seg=22, rings=14),
           ellipsoid(name + "_g2", pos, (r * 5.0, r * 5.0, r * 5.0), m_outer, seg=24, rings=14)]
    for o in obs:
        o["no_frame"] = True
    return obs


# ============================================================================
# SUBJECT 1: fox  (阿栗 — clay fox sitting and holding a little storybook)
# ============================================================================
def _ear_fox(name, P_head, loc, tilt_y, tilt_x, m_out, m_in, seed=0):
    """Big triangular clay ear pointing up/outwards, with cream/pink inner ear."""
    P = P_head @ Matrix.Translation(Vector(loc)) @ Euler((tilt_x, tilt_y, 0.0), "XYZ").to_matrix().to_4x4()
    ellipsoid(name + "_base", (0, 0.0, 0.03), (0.31, 0.185, 0.20), m_out, parent=P, seg=26, rings=14,
              lump=(0.018, 5.0, seed + 1))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=40, radius1=1.0, radius2=0.13, depth=2.0)
    M = P @ Matrix.Translation((0, 0, 0.42)) @ Matrix.Diagonal((0.40, 0.175, 42.0 / 100.0, 1.0))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    _lump_bm(bm, 0.020, 4.6, seed + 2)
    _finish(name, bm, m_out)
    tip = P @ Vector((0, 0, 0.83))
    ellipsoid(name + "_tip", tip, (0.072, 0.068, 0.080), m_out, seg=18, rings=12)
    Pin = P @ Matrix.Translation((0, -0.058, 0.40))
    ellipsoid(name + "_inner", (0, 0, 0), (0.158, 0.078, 0.255), m_in, parent=Pin, seg=26, rings=16,
              lump=(0.010, 8.0, seed + 4))
    # three little honey stitches down the inside of the ear (hand-sewn plush cue)
    for k in range(3):
        zz = 0.30 + k * 0.105
        tube("%s_stitch%d" % (name, k), [(-0.03, -0.118 - k * 0.012, zz), (0.03, -0.118 - k * 0.012, zz + 0.012)],
             0.012, m_in, parent=P, seg=7)
    return P


def build_fox(time, cfg):
    night = (time == "night")
    rnd = random.Random(1101)

    # ---------------- materials: warm matte clay (lower SSS, stronger bump) + felt ----------------
    m_orange = make_mat("A_orange", "#D9792F", rough=0.65, sss=0.13, sss_scale=0.075,
                        sss_radius=(1.0, 0.30, 0.13), grain=0.13, bump=0.38, bump_freq=2.2, rough_var=0.07)
    m_orange_deep = make_mat("A_orange_deep", "#C66A2B", rough=0.67, sss=0.12, sss_scale=0.07,
                             sss_radius=(1.0, 0.28, 0.12), grain=0.13, bump=0.38, bump_freq=2.6, rough_var=0.07)
    m_cream = make_mat("A_cream", "#FFF0D6", rough=0.68, sss=0.15, sss_scale=0.07,
                       sss_radius=(1.0, 0.55, 0.35), grain=0.075, bump=0.32, bump_freq=2.4, rough_var=0.05)
    m_cream_felt = make_mat("A_cream_felt", "#FFF0D6", felt=True, rough=0.94, grain=0.19, bump=0.60, bump_freq=2.0)
    m_orange_felt = make_mat("A_orange_felt", "#D9792F", felt=True, rough=0.93, grain=0.20, bump=0.58, bump_freq=1.9)
    m_blush = make_mat("A_blush", "#E8848C", rough=0.72, sss=0.15, sss_scale=0.06, grain=0.09, bump=0.26)
    m_ear_in = make_mat("A_ear_inner", "#F0AC93", rough=0.72, sss=0.16, sss_scale=0.07, grain=0.09, bump=0.28)
    # bead eyes: satin clay beads (softer, less plastic)
    m_eye = make_mat("A_eye", "#2A1B14", rough=0.31, coat=0.18, coat_rough=0.26, sss=0.0, grain=0.05,
                     bump=0.08, spec=0.44)
    m_eye_hi = make_mat("A_eye_hi", "#FFF7E6", rough=0.40, sss=0.0, grain=0.0, bump=0.0,
                        emission="#FFF0D2", emission_strength=(1.9 if night else 1.05), spec=0.2)
    m_nose = make_mat("A_nose", "#3A2A20", rough=0.36, coat=0.22, coat_rough=0.14, sss=0.04, grain=0.06, bump=0.12)
    m_mouth = make_mat("A_mouth_stitch", "#4A3326", rough=0.74, sss=0.02, grain=0.07, bump=0.14)
    m_moss = make_mat("A_moss", "#82B072", rough=0.74, sss=0.09, sss_scale=0.06, grain=0.15, bump=0.44, bump_freq=2.5)
    m_moss_dark = make_mat("A_moss_dark", "#629560", rough=0.76, sss=0.08, grain=0.15, bump=0.44, bump_freq=2.8)
    m_soil = make_mat("A_soil", "#9C6C46", rough=0.76, sss=0.06, grain=0.16, bump=0.46, bump_freq=2.8)
    m_cap = make_mat("A_cap_red", "#C9483F", rough=0.57, sss=0.13, sss_scale=0.075, sss_radius=(1.0, 0.22, 0.12),
                     grain=0.12, bump=0.40, bump_freq=2.6, rough_var=0.06)
    m_cap_dot = make_mat("A_cap_dot", "#FFEFD0", rough=0.60, sss=0.15, sss_scale=0.07, grain=0.08, bump=0.30, bump_freq=4.0)
    m_stem = make_mat("A_stem", "#F3DFBE", rough=0.68, sss=0.16, sss_scale=0.08, grain=0.08, bump=0.30, bump_freq=4.0)
    m_gill = make_mat("A_gill", "#E6CBA0", rough=0.74, sss=0.10, grain=0.10, bump=0.34, bump_freq=5.0)
    m_leaf = make_mat("A_leaf", "#679A60", rough=0.68, sss=0.11, sss_scale=0.07, grain=0.12, bump=0.32, bump_freq=4.0)
    m_petal = make_mat("A_petal", "#FFF7E8", rough=0.67, sss=0.18, sss_scale=0.08, sss_radius=(1.0, 0.6, 0.45),
                       grain=0.06, bump=0.26, bump_freq=5.0)
    m_flower_c = make_mat("A_flower_c", "#E2A93B", rough=0.55, sss=0.12, sss_scale=0.07, grain=0.10, bump=0.32, bump_freq=6.0)
    m_berry = make_mat("A_berry", "#B93B52", rough=0.50, sss=0.13, sss_scale=0.06, grain=0.11, bump=0.32, bump_freq=4.0, rough_var=0.05)
    m_berry_deep = make_mat("A_berry_deep", "#8E2A3D", rough=0.62, sss=0.09, grain=0.11, bump=0.34, bump_freq=4.0)
    m_honey = make_mat("A_honey", "#E2A93B", rough=0.55, sss=0.12, sss_scale=0.07, grain=0.11, bump=0.32, bump_freq=4.0)
    m_honey_deep = make_mat("A_honey_deep", "#B57422", rough=0.62, sss=0.07, grain=0.11, bump=0.32, bump_freq=4.0)
    m_cover = make_mat("A_book_cover", "#B2334C", felt=True, rough=0.92, grain=0.19, bump=0.58, bump_freq=3.0)
    m_page = make_mat("A_book_page", "#FFF2D8", rough=0.78, sss=0.08, sss_scale=0.05, grain=0.055, bump=0.22, bump_freq=5.0,
                      emission=("#FFD08A" if night else None), emission_strength=(0.20 if night else 0.0))
    m_page_edge = make_mat("A_book_page_edge", "#EBCF9E", rough=0.80, sss=0.06, grain=0.07, bump=0.26, bump_freq=6.0)
    m_stone = make_mat("A_stone", "#B3A996", rough=0.68, sss=0.06, grain=0.13, bump=0.38, bump_freq=5.0)
    m_ink = make_mat("A_ink_brown", "#6E4526", rough=0.60, sss=0.04, grain=0.08, bump=0.22, bump_freq=6.0)
    m_thread = make_mat("A_thread", "#3E2A1E", rough=0.82, sss=0.02, grain=0.11, bump=0.24, bump_freq=8.0)
    m_hi_moon = make_mat("A_moon", "#F6C570", rough=0.58, sss=0.10, sss_scale=0.06, grain=0.07, bump=0.22, bump_freq=5.0,
                         emission="#FFC25A", emission_strength=2.0)
    m_halo = make_mat("A_glow_halo", "#FFC050", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                      emission="#FFC050", emission_strength=1.1, alpha=0.16)
    m_ff = make_mat("A_firefly", "#FFF2B8", rough=0.5, sss=0.0, grain=0.0, bump=0.0,
                    emission="#FFE38A", emission_strength=30.0)
    m_ff_mid = make_mat("A_firefly_mid", "#FFD070", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                        emission="#FFB63C", emission_strength=2.2, alpha=0.48)
    m_ff_out = make_mat("A_firefly_out", "#FFC050", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                        emission="#FFA428", emission_strength=1.6, alpha=0.20)

    # ---------------- base: mossy clay mound with soil crust (hand-pressed edge) ----------------
    ellipsoid("fox_soil", (0, 0.07, -0.03), (1.81, 1.385, 0.30), m_soil, seg=64, rings=32, lump=(0.075, 1.8, 3.0))
    ellipsoid("fox_moss", (0, 0.08, 0.14), (1.72, 1.325, 0.29), m_moss, seg=72, rings=38, lump=(0.055, 2.0, 7.0))

    def moss_z(x, y):
        q = 1.0 - (x / 1.72) ** 2 - ((y - 0.08) / 1.325) ** 2
        return 0.14 + 0.29 * math.sqrt(max(0.0, q)) - 0.028

    for i, (px, py, rr, mk) in enumerate([(-1.06, -0.68, 0.40, m_moss_dark), (1.06, -0.64, 0.38, m_moss_dark),
                                          (-1.46, 0.22, 0.31, m_moss_dark), (1.48, 0.22, 0.31, m_moss_dark),
                                          (0.34, 0.82, 0.38, m_moss_dark), (-0.42, 0.78, 0.32, m_moss_dark)]):
        ellipsoid("fox_mosspatch%d" % i, (px, py, moss_z(px, py) + 0.012), (rr, rr * 0.82, 0.085), mk,
                  rot=(0, 0, rnd.uniform(-0.5, 0.5)), seg=26, rings=12, lump=(0.016, 5.0, 40 + i))

    # ---------------- fox body ----------------
    ellipsoid("fox_hip", (0, 0.13, 0.72), (0.72, 0.62, 0.44), m_orange, seg=48, rings=28, lump=(0.032, 2.8, 13.0))
    ellipsoid("fox_body", (0, 0.10, 0.96), (0.635, 0.555, 0.74), m_orange, seg=48, rings=30, lump=(0.032, 2.8, 11.0))
    ellipsoid("fox_belly", (0, -0.385, 0.94), (0.43, 0.26, 0.535), m_cream_felt, seg=38, rings=26,
              lump=(0.016, 4.0, 17.0))
    for k in range(4):
        zz = 0.86 + k * 0.095
        xx = -0.285 - 0.035 * math.sin(k * 0.5)
        ellipsoid("fox_belly_stitch%d" % k, (xx, -0.614, zz), (0.044, 0.019, 0.022), m_ink,
                  rot=(0, 0, 0.35), seg=10, rings=6)

    # ---------------- feet (orange, cream toe beans) ----------------
    for sx, nm, rz in [(-1, "L", 0.16), (1, "R", -0.12)]:
        ellipsoid("fox_foot_" + nm, (sx * 0.40, -0.49, 0.47), (0.278, 0.372, 0.208), m_orange_deep,
                  rot=(0.06, 0.0, rz), seg=32, rings=20, lump=(0.016, 5.0, 21 + sx))
        for k, dx in enumerate([-0.135, 0.0, 0.135]):
            ellipsoid("fox_toe_%s%d" % (nm, k), (sx * 0.40 + dx * 0.96, -0.805 + abs(dx) * 0.22, 0.505),
                      (0.073, 0.065, 0.078), m_cream, seg=16, rings=10, lump=(0.006, 10.0, 50 + k))

    # ---------------- big fluffy felt tail sweeping to the right ----------------
    tail_ctrl = [(0.30, 0.46, 0.64), (0.74, 0.54, 0.52), (1.14, 0.38, 0.56), (1.48, 0.08, 0.88),
                 (1.63, -0.09, 1.28), (1.51, -0.16, 1.62), (1.24, -0.14, 1.79)]
    tail_r = [0.20, 0.27, 0.30, 0.31, 0.30, 0.265, 0.195]
    pts = catmull(tail_ctrl, 5)
    rr = catmull_scalar(tail_r, 5)
    tube("fox_tail_orange", pts[:22], rr[:22], m_orange_felt, seg=22, lump=(0.028, 4.4, 61.0))
    tube("fox_tail_tip", pts[18:], rr[18:], m_cream_felt, seg=22, lump=(0.028, 4.6, 67.0))
    for i, (p, rad, mk) in enumerate([((1.29, 0.13, 0.64), 0.185, m_orange_felt), ((1.655, -0.03, 1.08), 0.185, m_orange_felt),
                                      ((1.44, -0.20, 1.58), 0.155, m_cream_felt), ((1.26, -0.17, 1.80), 0.125, m_cream_felt)]):
        ellipsoid("fox_tail_tuft%d" % i, p, (rad, rad * 0.86, rad * 1.08), mk, seg=24, rings=16, lump=(0.020, 6.0, 70 + i))
    # visible hand stitches across the felt tail at the orange / cream seam
    for k in range(5):
        tt = k / 4.0
        sxp = 1.42 + 0.30 * tt
        syp = -0.245 + 0.075 * (tt ** 1.5)
        szp = 1.045 + 0.075 * tt
        tube("fox_tail_seam%d" % k, [(sxp - 0.026, syp - 0.012, szp - 0.010), (sxp, syp - 0.020, szp), (sxp + 0.026, syp - 0.012, szp + 0.012)],
             [0.012, 0.017, 0.012], m_thread, seg=8)

    # ---------------- storybook (held in front, tilted up toward camera) ----------------
    P_book = Matrix.Translation((0.0, -0.855, 1.06)) @ Euler((math.radians(-44), math.radians(1.0), math.radians(-3.0)), "XYZ").to_matrix().to_4x4()
    rounded_box("fox_book_spine", (0.0, 0.075, 0.0), (0.18, 0.16, 0.70), m_berry_deep, parent=P_book, bevel=0.06, bevel_seg=4)
    for sgn, nm in [(-1, "L"), (1, "R")]:
        P_pg = P_book @ Matrix.Rotation(math.radians(-sgn * 13.5), 4, "Z") @ Matrix.Translation((sgn * 0.232, 0.0, 0.0))
        rounded_box("fox_book_cover_" + nm, (0, 0.058, 0.0), (0.525, 0.085, 0.69), m_cover, parent=P_pg, bevel=0.06, bevel_seg=4)
        rounded_box("fox_book_stack_" + nm, (0, 0.0, 0.0), (0.488, 0.092, 0.638), m_page_edge, parent=P_pg, bevel=0.038, bevel_seg=3)
        rounded_box("fox_book_page_" + nm, (0, -0.032, 0.0), (0.462, 0.062, 0.598), m_page, parent=P_pg, bevel=0.032, bevel_seg=3)
        ellipsoid("fox_book_stud_" + nm, (sgn * 0.245, 0.02, -0.315), (0.036, 0.03, 0.036), m_honey, parent=P_pg, seg=12, rings=8)
        # faint stitched border on the berry cover edge (visible at the outer margin of the book)
        for k in range(4):
            zz = -0.23 + k * 0.15
            tube("fox_book_stitch_%s%d" % (nm, k), [(sgn * 0.238, 0.013, zz), (sgn * 0.238, 0.013, zz + 0.075)], 0.011, m_honey, parent=P_pg, seg=6)
    P_pgL = P_book @ Matrix.Rotation(math.radians(13.5), 4, "Z") @ Matrix.Translation((-0.232, 0.0, 0.0))
    P_pgR = P_book @ Matrix.Rotation(math.radians(-13.5), 4, "Z") @ Matrix.Translation((0.232, 0.0, 0.0))
    heart("fox_book_heart", P_pgL, (-0.012, -0.070, 0.115), 1.18, m_berry)
    for k, w in enumerate([0.235, 0.185]):
        zz = -0.060 - k * 0.082
        tube("fox_book_heart_ln%d" % k, [(-0.012 - w / 2, -0.070, zz + 0.004), (-0.012, -0.074, zz - 0.007), (-0.012 + w / 2, -0.070, zz + 0.003)],
             [0.013, 0.016, 0.013], m_honey_deep, seg=8)
    for k, (zc, w) in enumerate([(0.165, 0.30), (0.080, 0.255), (-0.005, 0.28), (-0.090, 0.215)]):
        tube("fox_book_line%d" % k, [(-w / 2, -0.070, zc + 0.005), (-w * 0.1, -0.074, zc - 0.007), (w / 2, -0.070, zc + 0.004)],
             [0.013, 0.017, 0.013], m_ink, seg=8)
    tiny_star("fox_book_star", P_pgR, (0.0, -0.070, -0.18), 0.062, m_honey, depth=0.30)
    # short ribbon bookmark hanging off the right page (not the centre)
    tube("fox_book_ribbon", [(0.095, -0.062, -0.34), (0.125, -0.090, -0.43), (0.155, -0.105, -0.52), (0.17, -0.092, -0.585)],
         [0.040, 0.050, 0.052, 0.042], m_honey, parent=P_book, seg=10, squash=(0.72, 1.0))
    ellipsoid("fox_book_ribbon_bead", (0.172, -0.10, -0.605), (0.056, 0.052, 0.060), m_berry, parent=P_book, seg=16, rings=10)

    # ---------------- arms hugging the book + cream paws on its edges ----------------
    for sx, nm in [(-1, "L"), (1, "R")]:
        arm_ctrl = [(sx * 0.50, -0.14, 1.38), (sx * 0.69, -0.35, 1.31), (sx * 0.75, -0.58, 1.20),
                    (sx * 0.675, -0.80, 1.095), (sx * 0.55, -0.925, 1.05)]
        arm_r = [0.21, 0.205, 0.19, 0.17, 0.145]
        ap = catmull(arm_ctrl, 5)
        ar = catmull_scalar(arm_r, 5)
        tube("fox_arm_" + nm, ap, ar, m_orange, seg=22, lump=(0.024, 4.0, 81 + sx))
        ellipsoid("fox_cuff_" + nm, (sx * 0.558, -0.905, 1.045), (0.118, 0.108, 0.118), m_cream_felt,
                  seg=22, rings=14, lump=(0.010, 8.0, 85 + sx))
        pp = P_book @ Vector((sx * 0.492, -0.078, -0.075))
        ellipsoid("fox_paw_" + nm, pp, (0.128, 0.118, 0.148), m_cream, rot=(0.2, 0.0, sx * 0.25),
                  parent=P_book, seg=28, rings=18, lump=(0.012, 5.0, 88 + sx))

    # ---------------- head (big, slightly cocked, hand-made asymmetry) ----------------
    P_head = Matrix.Translation((0.0, -0.045, 2.10)) @ Euler((math.radians(1.0), math.radians(1.6), math.radians(2.4)), "XYZ").to_matrix().to_4x4()
    ellipsoid("fox_head", (0, 0, 0), (0.88, 0.76, 0.74), m_orange, parent=P_head, seg=60, rings=34, lump=(0.030, 2.8, 101.0))

    ellipsoid("fox_cheek_L", (-0.50, -0.455, -0.13), (0.39, 0.32, 0.345), m_cream, parent=P_head, seg=38, rings=24,
              lump=(0.016, 3.8, 111.0))
    ellipsoid("fox_cheek_R", (0.505, -0.455, -0.125), (0.385, 0.32, 0.34), m_cream, parent=P_head, seg=38, rings=24,
              lump=(0.016, 3.8, 112.0))
    ellipsoid("fox_muzzle", (0.0, -0.62, -0.16), (0.375, 0.335, 0.295), m_cream, parent=P_head, seg=38, rings=24,
              lump=(0.015, 3.8, 113.0))
    for sx, nm in [(-1, "L"), (1, "R")]:
        for k, (dx, dz, rr) in enumerate([(-0.33, 0.06, 0.085), (-0.355, -0.035, 0.095), (-0.33, -0.13, 0.080)]):
            ellipsoid("fox_cheek_tuft_%s%d" % (nm, k), (sx * (0.50 + abs(dx) * 0.32), -0.50 + k * 0.012, -0.13 + dz),
                      (rr * 1.15, rr * 0.9, rr), m_cream, parent=P_head, seg=16, rings=10, lump=(0.008, 9.0, 120 + k))

    # bead eyes with small painted highlights (satin clay, not plastic)
    for sx, nm, er in [(-1, "L", (0.139, 0.119, 0.158)), (1, "R", (0.133, 0.113, 0.152))]:
        ex, ey, ez = sx * 0.355, -0.663, (0.118 if sx < 0 else 0.110)
        ellipsoid("fox_eye_" + nm, (ex, ey, ez), er, m_eye, parent=P_head, rot=(0, 0, -sx * 0.14), seg=30, rings=20)
        ellipsoid("fox_eye_hi_%s0" % nm, (ex - 0.043, ey - 0.099, ez + 0.054), (0.031, 0.022, 0.031), m_eye_hi,
                  parent=P_head, seg=16, rings=10)
        ellipsoid("fox_eye_hi_%s1" % nm, (ex + 0.048, ey - 0.094, ez - 0.050), (0.016, 0.012, 0.016), m_eye_hi,
                  parent=P_head, seg=12, rings=8)
        tube("fox_lid_" + nm, [(ex - 0.118, ey - 0.060, ez + 0.158), (ex, ey - 0.106, ez + 0.190), (ex + 0.112, ey - 0.062, ez + 0.158)],
             [0.016, 0.021, 0.016], m_orange_deep, parent=P_head, seg=8)

    ellipsoid("fox_nose", (0.0, -0.945, -0.050), (0.108, 0.080, 0.086), m_nose, parent=P_head, rot=(0.12, 0, 0), seg=26, rings=16,
              lump=(0.007, 9.0, 131.0))
    ellipsoid("fox_nose_hi", (-0.032, -1.012, -0.020), (0.024, 0.013, 0.016), m_eye_hi, parent=P_head, seg=12, rings=8)
    tube("fox_philtrum", [(0, -0.958, -0.115), (0, -0.970, -0.165), (0, -0.972, -0.215)], [0.021, 0.023, 0.021], m_mouth, parent=P_head, seg=8)
    tube("fox_smile", [(-0.122, -0.925, -0.172), (-0.078, -0.957, -0.218), (0.0, -0.973, -0.238), (0.078, -0.957, -0.218), (0.122, -0.925, -0.172)],
         [0.018, 0.023, 0.026, 0.023, 0.018], m_mouth, parent=P_head, seg=8)

    for sx, nm in [(-1, "L"), (1, "R")]:
        ellipsoid("fox_blush_" + nm, (sx * 0.605, -0.770, -0.102), (0.152, 0.050, 0.100), m_blush, parent=P_head,
                  rot=(0.16, 0.0, -sx * 0.24), seg=24, rings=14, lump=(0.008, 8.0, 140 + sx))

    def muzzle_y(x, z):
        q = 1.0 - (x / 0.375) ** 2 - ((z + 0.16) / 0.295) ** 2
        return -0.62 - 0.335 * math.sqrt(max(0.0, q))
    for sx, nm in [(-1, "L"), (1, "R")]:
        for k, (fx, fz, fr) in enumerate([(0.135, -0.012, 0.021), (0.212, -0.040, 0.019), (0.172, -0.078, 0.017)]):
            ellipsoid("fox_freckle_%s%d" % (nm, k), (sx * fx, muzzle_y(sx * fx, fz) - 0.004, fz), (fr, fr * 0.7, fr), m_honey_deep,
                      parent=P_head, seg=10, rings=6)

    _ear_fox("fox_ear_L", P_head, (-0.50, 0.025, 0.33), math.radians(-15.0), math.radians(-9.0), m_orange, m_ear_in, seed=151)
    _ear_fox("fox_ear_R", P_head, (0.505, 0.025, 0.325), math.radians(16.5), math.radians(-10.0), m_orange, m_ear_in, seed=157)
    for k, (fx, fy, fz, rx, ry, rz, tilt) in enumerate([(-0.12, -0.395, 0.635, 0.105, 0.085, 0.165, -0.42),
                                                        (0.01, -0.435, 0.675, 0.115, 0.09, 0.19, -0.32),
                                                        (0.14, -0.405, 0.625, 0.085, 0.075, 0.145, -0.46)]):
        ellipsoid("fox_tuft%d" % k, (fx, fy, fz), (rx, ry, rz), m_orange, parent=P_head, rot=(tilt, 0.0, -0.18 + k * 0.16),
                  seg=22, rings=14, lump=(0.012, 6.0, 160 + k))

    # ---------------- base dressing: 2 mushrooms, white flowers, grass, stones, button, patch, stitches, crumbs ----------------
    mk = dict(cap_mat=m_cap, dot_mat=m_cap_dot, stem_mat=m_stem, gill_mat=m_gill, rim_mat=m_cap)
    make_mushroom("fox_mush_big", (1.30, -0.48, moss_z(1.30, -0.48)), 0.69, seed=201, tilt=(0.16, -0.20), n_dots=6, **mk)
    make_mushroom("fox_mush_small", (-1.30, -0.46, moss_z(-1.30, -0.46)), 0.48, seed=207, tilt=(-0.13, 0.24), n_dots=5, **mk)

    for i, (fx, fy, fs, sd, tilt) in enumerate([(-0.86, -0.905, 0.86, 211, 34.0), (-1.50, -0.02, 0.72, 217, 42.0), (0.98, -0.885, 0.80, 223, 30.0)]):
        flower("fox_flower%d" % i, (fx, fy, moss_z(fx, fy)), fs, m_petal, m_flower_c, m_leaf, m_leaf, seed=sd, head_tilt=tilt)

    for i, (gx, gy, gn, gh, sd) in enumerate([(-1.62, -0.40, 6, 0.31, 231), (-1.09, -0.92, 5, 0.26, 233), (-0.46, -1.07, 6, 0.28, 235),
                                              (0.52, -1.07, 5, 0.25, 237), (1.62, -0.12, 6, 0.30, 239), (1.28, 0.42, 5, 0.29, 241),
                                              (-1.40, 0.46, 5, 0.27, 243), (0.34, 0.84, 5, 0.26, 245)]):
        grass_tuft("fox_grass%d" % i, (gx, gy, moss_z(gx, gy)), gn, gh, m_leaf, seed=sd, spread=0.62, blade_r=0.034)

    for i, (px, py, r, sd) in enumerate([(-0.30, -1.14, (0.15, 0.11, 0.078), 251), (0.63, -1.13, (0.12, 0.095, 0.065), 253),
                                         (-1.70, -0.14, (0.105, 0.088, 0.062), 255), (1.66, 0.10, (0.10, 0.083, 0.06), 257)]):
        pebble("fox_pebble%d" % i, (px, py, moss_z(px, py) + 0.035), r, m_stone, rot=(0, 0, rnd.uniform(-0.5, 0.5)), seed=sd)

    # hand-sewn seam across the front of the moss mound (left half + right half, slightly bowed like the rim)
    seam_z = 0.205
    x_from, x_to = -1.04, 1.04
    nst = 10
    for k in range(nst):
        t0 = k / nst + 0.018
        t1 = (k + 0.76) / nst
        xa = lerp(x_from, x_to, t0)
        xb = lerp(x_from, x_to, t1)
        def surf_y(x):
            q = 1.0 - (x / 1.72) ** 2 - ((seam_z - 0.14) / 0.29) ** 2
            return 0.08 - 1.325 * math.sqrt(max(0.0, q)) - 0.014
        tube("fox_seam%d" % k, [(xa, surf_y(xa), seam_z - 0.012), ((xa + xb) / 2, surf_y((xa + xb) / 2) - 0.010, seam_z),
                               (xb, surf_y(xb), seam_z + 0.012)], [0.015, 0.024, 0.015], m_thread, seg=8)

    # rose felt patch at the front with four cross stitches (bigger, clearly visible)
    pz = moss_z(0.03, -0.98) + 0.045
    P_patch = Matrix.Translation((0.03, -0.975, pz)) @ Euler((math.radians(24), math.radians(-3), math.radians(4)), "XYZ").to_matrix().to_4x4()
    m_patch = make_mat("A_patch_rose", "#E89AA1", felt=True, rough=0.94, grain=0.19, bump=0.60, bump_freq=4.0)
    rounded_box("fox_patch", (0, 0, 0), (0.43, 0.30, 0.045), m_patch, parent=P_patch, bevel=0.085, bevel_seg=3)
    for k, (dx, dz) in enumerate([(-0.135, 0.082), (0.135, 0.082), (-0.135, -0.082), (0.135, -0.082)]):
        for j, ang in enumerate([0.75, -0.75]):
            tube("fox_patch_st_%d_%d" % (k, j), [(-0.040 * math.cos(ang), -0.031, dz - 0.040 * math.sin(ang)),
                                                 (0.040 * math.cos(ang), -0.035, dz + 0.040 * math.sin(ang))],
                 [0.012, 0.013, 0.012], m_thread, parent=P_patch, seg=7)
    # tiny honey clay button on the patch
    P_patch_btn = P_patch @ Matrix.Translation((0.0, -0.018, 0.0))
    ellipsoid("fox_patch_btn", (0, -0.022, 0), (0.050, 0.034, 0.050), m_honey, parent=P_patch_btn, seg=20, rings=12)
    for k, (dx, dz) in enumerate([(-0.014, -0.014), (0.014, -0.014), (-0.014, 0.014), (0.014, 0.014)]):
        ellipsoid("fox_patch_btnhole%d" % k, (dx, -0.052, dz), (0.0075, 0.006, 0.0075), m_thread, parent=P_patch_btn, seg=8, rings=6)

    # honey-clay button on the moss (right side) with four holes and crossed thread
    bx, by = 1.08, -0.70
    bzz = moss_z(bx, by) + 0.048
    P_btn = Matrix.Translation((bx, by, bzz)) @ Euler((math.radians(30), math.radians(-8), math.radians(14)), "XYZ").to_matrix().to_4x4()
    ellipsoid("fox_button", (0, 0, 0), (0.100, 0.100, 0.042), m_honey, parent=P_btn, seg=26, rings=12, lump=(0.007, 12.0, 270.0))
    ellipsoid("fox_button_rim", (0, 0, -0.004), (0.080, 0.080, 0.047), m_honey_deep, parent=P_btn, seg=24, rings=12)
    for k, (dx, dy) in enumerate([(-0.028, -0.028), (0.028, -0.028), (-0.028, 0.028), (0.028, 0.028)]):
        ellipsoid("fox_button_hole%d" % k, (dx, dy, 0.042), (0.014, 0.014, 0.010), m_thread, parent=P_btn, seg=10, rings=6)
    tube("fox_button_thread1", [(-0.028, -0.028, 0.052), (0.028, 0.028, 0.052)], 0.011, m_thread, parent=P_btn, seg=7)
    tube("fox_button_thread2", [(-0.028, 0.028, 0.052), (0.028, -0.028, 0.052)], 0.011, m_thread, parent=P_btn, seg=7)

    crumb_mat = [(0.26, -1.205, 0.255, 0.040, m_orange), (-0.24, -1.19, 0.25, 0.032, m_cream), (1.00, -1.02, 0.255, 0.034, m_orange),
                 (1.52, -0.42, 0.325, 0.042, m_cap), (-1.52, -0.34, 0.27, 0.034, m_cream), (1.72, -0.22, 0.24, 0.030, m_cap)]
    for i, (cx, cy, cz, r, mm) in enumerate(crumb_mat):
        dab("fox_crumb%d" % i, (cx, cy, cz), r, mm, rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0), seg=12, rings=8)

    # ---------------- night-only magic: bigger crescent moon, bright fireflies with glow halos ----------------
    if night:
        crescent("fox_moon", (-1.35, 0.34, 2.77), 0.33, m_hi_moon, rot=(0.10, math.radians(-8), math.radians(-15)),
                 thick=0.30, depth=0.56, halo_mat=m_halo)
        for _ob in ALL_OBJS:
            if _ob.name.startswith("fox_moon"):
                _ob["no_frame"] = True
        ff = [(-1.56, -0.58, 2.02, 0.046), (-1.12, -0.82, 2.70, 0.038), (-1.36, -0.90, 1.22, 0.040),
              (1.62, -0.68, 1.58, 0.046), (1.76, -0.78, 0.92, 0.038), (1.36, -0.86, 2.62, 0.044),
              (1.02, -1.00, 0.50, 0.036), (-1.02, -1.04, 0.46, 0.036), (1.52, -0.42, 3.02, 0.038),
              (-1.06, -0.55, 3.10, 0.032)]
        for i, (fx, fy, fz, fr) in enumerate(ff):
            glow_firefly("fox_firefly%d" % i, (fx, fy, fz), fr, m_ff, m_ff_mid, m_ff_out)
        for i, (sx_, sy_, sz_, sr) in enumerate([(-1.70, 0.30, 3.06, 0.030), (-0.90, 0.30, 3.20, 0.022), (1.72, 0.20, 2.84, 0.028), (0.24, 0.35, 3.20, 0.022)]):
            ellipsoid("fox_star%d" % i, (sx_, sy_, sz_), (sr, sr, sr), m_ff, seg=12, rings=8)["no_frame"] = True
    return dict(az=7.0, el=13.0, exposure=(-0.36 if night else -0.38), subject="fox")


# ============================================================================
# SUBJECT 2: mushroom_forest  (self-contained little clay island)
# ============================================================================
def _butterfly(name, center, s, m_wing, m_wing2, m_body, rot=(0.0, 0.0, 0.0)):
    P = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    ellipsoid(name + "_body", (0, 0, 0), (0.036 * s, 0.036 * s, 0.145 * s), m_body, parent=P, seg=14, rings=10)
    ellipsoid(name + "_head", (0, 0, 0.15 * s), (0.052 * s, 0.05 * s, 0.052 * s), m_body, parent=P, seg=14, rings=10)
    for side in (-1, 1):
        ellipsoid("%s_uw%d" % (name, side), (side * 0.17 * s, 0.0, 0.075 * s), (0.17 * s, 0.030 * s, 0.145 * s), m_wing,
                  rot=(0.0, side * 0.38, side * 0.16), parent=P, seg=22, rings=12, lump=(0.01 * s, 8.0, 4 + side))
        ellipsoid("%s_lw%d" % (name, side), (side * 0.125 * s, 0.005 * s, -0.065 * s), (0.12 * s, 0.028 * s, 0.10 * s), m_wing2,
                  rot=(0.0, side * 0.24, -side * 0.28), parent=P, seg=20, rings=12, lump=(0.008 * s, 8.0, 6 + side))
        ellipsoid("%s_spot%d" % (name, side), (side * 0.185 * s, -0.028 * s, 0.085 * s), (0.05 * s, 0.012 * s, 0.042 * s), m_wing2,
                  parent=P, seg=16, rings=8)
        ellipsoid("%s_spot2%d" % (name, side), (side * 0.12 * s, -0.028 * s, -0.055 * s), (0.032 * s, 0.010 * s, 0.028 * s), m_wing,
                  parent=P, seg=14, rings=8)
        # antennae
        tube("%s_ant%d" % (name, side), [(side * 0.02 * s, 0, 0.18 * s), (side * 0.07 * s, -0.01 * s, 0.27 * s), (side * 0.12 * s, -0.01 * s, 0.31 * s)],
             [0.010 * s, 0.008 * s, 0.007 * s], m_body, parent=P, seg=6)


def build_forest(time, cfg):
    night = (time == "night")
    rnd = random.Random(2202)

    # ---------------- materials ----------------
    m_moss = make_mat("F_moss", "#7FAE70", rough=0.74, sss=0.09, sss_scale=0.06, grain=0.16, bump=0.44, bump_freq=2.4)
    m_moss_dark = make_mat("F_moss_dark", "#5F9163", rough=0.76, sss=0.08, grain=0.16, bump=0.44, bump_freq=2.8)
    m_moss_light = make_mat("F_moss_light", "#95C083", rough=0.74, sss=0.10, grain=0.15, bump=0.42, bump_freq=3.0)
    m_soil = make_mat("F_soil", "#9A6A46", rough=0.76, sss=0.06, grain=0.17, bump=0.46, bump_freq=2.6)
    m_soil_dark = make_mat("F_soil_dark", "#7E5436", rough=0.78, sss=0.05, grain=0.17, bump=0.48, bump_freq=3.2)
    m_sand = make_mat("F_path_stone", "#E8CE9C", rough=0.72, sss=0.09, grain=0.12, bump=0.36, bump_freq=4.0)
    m_cap = make_mat("F_cap_red", "#C9483F", rough=0.56, sss=0.13, sss_scale=0.075, sss_radius=(1.0, 0.22, 0.12),
                     grain=0.12, bump=0.40, bump_freq=2.6, rough_var=0.06)
    m_cap_dot = make_mat("F_cap_dot", "#FFEFD0", rough=0.60, sss=0.14, sss_scale=0.07, grain=0.08, bump=0.30, bump_freq=4.5)
    m_cap_dot_glow = make_mat("F_cap_dot_glow", "#FFF0D2", rough=0.60, sss=0.12, sss_scale=0.07, grain=0.07, bump=0.28, bump_freq=4.5,
                              emission="#FFD08A", emission_strength=1.35)
    m_stem = make_mat("F_stem", "#F3DFBE", rough=0.68, sss=0.16, sss_scale=0.08, grain=0.08, bump=0.30, bump_freq=4.0)
    m_gill = make_mat("F_gill", "#E6CBA0", rough=0.74, sss=0.10, grain=0.10, bump=0.34, bump_freq=5.0)
    m_leaf = make_mat("F_leaf", "#679A60", rough=0.68, sss=0.11, sss_scale=0.07, grain=0.12, bump=0.32, bump_freq=4.5)
    m_leaf_bright = make_mat("F_leaf_bright", "#7FB36C", rough=0.68, sss=0.12, sss_scale=0.07, grain=0.12, bump=0.32, bump_freq=4.5)
    m_leaf_dark = make_mat("F_leaf_dark", "#4A7F5E", rough=0.72, sss=0.08, grain=0.13, bump=0.36, bump_freq=4.0)
    m_petal = make_mat("F_petal", "#FFF7E8", rough=0.67, sss=0.18, sss_scale=0.08, sss_radius=(1.0, 0.6, 0.45),
                       grain=0.06, bump=0.26, bump_freq=5.5)
    m_flower_c = make_mat("F_flower_c", "#E2A93B", rough=0.55, sss=0.12, sss_scale=0.07, grain=0.10, bump=0.32, bump_freq=6.0)
    m_berry = make_mat("F_berry", "#B93B52", rough=0.50, sss=0.13, sss_scale=0.06, grain=0.11, bump=0.32, bump_freq=4.0, rough_var=0.05)
    m_honey = make_mat("F_honey", "#E2A93B", rough=0.55, sss=0.12, sss_scale=0.07, grain=0.11, bump=0.32, bump_freq=4.0)
    m_wood = make_mat("F_trunk", "#97673F", rough=0.74, sss=0.06, grain=0.16, bump=0.48, bump_freq=3.8)
    m_wood_dark = make_mat("F_trunk_dark", "#7E5536", rough=0.76, sss=0.05, grain=0.17, bump=0.50, bump_freq=4.6)
    m_canopy_a = make_mat("F_canopy_a", "#4F8665", felt=True, rough=0.94, grain=0.20, bump=0.62, bump_freq=2.3)
    m_canopy_b = make_mat("F_canopy_b", "#3F7457", felt=True, rough=0.94, grain=0.20, bump=0.62, bump_freq=2.5)
    m_canopy_c = make_mat("F_canopy_c", "#639B70", felt=True, rough=0.94, grain=0.19, bump=0.60, bump_freq=2.7)
    m_pine = make_mat("F_pine", "#3F7A5A", rough=0.68, sss=0.08, sss_scale=0.07, grain=0.16, bump=0.44, bump_freq=3.0)
    m_pine_light = make_mat("F_pine_light", "#4E8B68", rough=0.68, sss=0.08, sss_scale=0.07, grain=0.16, bump=0.44, bump_freq=3.2)
    m_stone = make_mat("F_stone", "#B3A996", rough=0.68, sss=0.06, grain=0.13, bump=0.38, bump_freq=5.0)
    m_water = make_mat("F_pond", "#84BBD8", rough=0.14, coat=0.55, coat_rough=0.04, sss=0.08, sss_scale=0.06, grain=0.03, bump=0.10,
                       emission=("#5FA4D8" if night else None), emission_strength=(0.35 if night else 0.0), spec=0.6)
    m_pad = make_mat("F_lilypad", "#639E68", rough=0.55, sss=0.16, sss_scale=0.07, grain=0.11, bump=0.28, bump_freq=4.0)
    m_lily = make_mat("F_lily_bud", "#F095A6", rough=0.6, sss=0.16, sss_scale=0.07, grain=0.08, bump=0.24)
    m_thread = make_mat("F_thread", "#3E2A1E", rough=0.82, sss=0.02, grain=0.11, bump=0.24, bump_freq=8.0)
    m_hi_moon = make_mat("F_moon", "#F6C570", rough=0.58, sss=0.10, sss_scale=0.06, grain=0.07, bump=0.22, bump_freq=5.0,
                         emission="#FFC25A", emission_strength=2.0)
    m_halo = make_mat("F_glow_halo", "#FFC050", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                      emission="#FFC050", emission_strength=1.1, alpha=0.16)
    m_ff = make_mat("F_firefly", "#FFF2B8", rough=0.5, sss=0.0, grain=0.0, bump=0.0, emission="#FFE38A", emission_strength=30.0)
    m_ff_mid = make_mat("F_firefly_mid", "#FFD070", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                        emission="#FFB63C", emission_strength=2.2, alpha=0.48)
    m_ff_out = make_mat("F_firefly_out", "#FFC050", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                        emission="#FFA428", emission_strength=1.6, alpha=0.20)
    m_wing = make_mat("F_wing", "#F3C76E", rough=0.6, sss=0.22, sss_scale=0.08, grain=0.08, bump=0.2)
    m_wing2 = make_mat("F_wing_rose", "#F194A6", rough=0.6, sss=0.22, sss_scale=0.08, grain=0.08, bump=0.2)
    m_bf_body = make_mat("F_bf_body", "#4A3326", rough=0.68, sss=0.04, grain=0.08, bump=0.16)

    # ---------------- island base: chunky soil + moss cap ----------------
    ellipsoid("forest_soil", (0, 0.0, 0.14), (1.98, 1.58, 0.52), m_soil, seg=64, rings=32, lump=(0.085, 1.7, 301.0))
    ellipsoid("forest_soil2", (0, 0.0, 0.0), (1.84, 1.48, 0.44), m_soil_dark, seg=56, rings=28, lump=(0.075, 1.9, 303.0))
    ellipsoid("forest_moss", (0, 0.0, 0.50), (1.88, 1.48, 0.43), m_moss, seg=72, rings=38, lump=(0.058, 2.0, 307.0))

    def moss_z(x, y):
        q = 1.0 - (x / 1.88) ** 2 - (y / 1.48) ** 2
        return 0.50 + 0.43 * math.sqrt(max(0.0, q)) - 0.048

    # mossy bumps / patches
    for i, (px, py, rr, mk) in enumerate([(-1.05, -0.62, 0.40, m_moss_dark), (1.08, -0.50, 0.38, m_moss_dark),
                                          (0.25, 0.55, 0.52, m_moss_light), (-1.25, 0.42, 0.42, m_moss_dark),
                                          (1.38, 0.22, 0.38, m_moss_dark), (0.52, -0.72, 0.36, m_moss_light)]):
        ellipsoid("forest_mosspatch%d" % i, (px, py, moss_z(px, py) + 0.01), (rr, rr * 0.84, 0.075), mk,
                  rot=(0, 0, rnd.uniform(-0.6, 0.6)), seg=26, rings=12, lump=(0.014, 4.5, 310 + i))

    # soil crumb clusters peeking out from under the moss rim
    for i, (px, py) in enumerate([(-1.72, -0.62), (1.55, -0.78), (0.68, -1.34), (-0.82, -1.22), (1.80, 0.18)]):
        ellipsoid("forest_soilrum%d" % i, (px, py, 0.33), (0.20 + 0.04 * (i % 2), 0.17, 0.16), m_soil_dark,
                  rot=(0, 0, rnd.uniform(-0.5, 0.5)), seg=20, rings=12, lump=(0.035, 5.0, 320 + i))

    # ---------------- small clay pond (front-left) ----------------
    px0, py0 = -0.98, -0.68
    pz0 = moss_z(px0, py0)
    ellipsoid("forest_pond_rim", (px0, py0, pz0 + 0.022), (0.56, 0.39, 0.05), m_sand, seg=36, rings=14, lump=(0.012, 5.0, 331.0))
    ellipsoid("forest_pond", (px0, py0, pz0 + 0.052), (0.48, 0.32, 0.036), m_water, seg=40, rings=14, lump=(0.004, 6.0, 333.0))
    # lily pads + bud
    ellipsoid("forest_lilypad1", (px0 - 0.13, py0 - 0.02, pz0 + 0.082), (0.135, 0.105, 0.022), m_pad, rot=(0, 0, 0.4), seg=22, rings=10)
    ellipsoid("forest_lilypad2", (px0 + 0.17, py0 + 0.07, pz0 + 0.080), (0.095, 0.078, 0.020), m_pad, rot=(0, 0, -0.5), seg=20, rings=10)
    ellipsoid("forest_lilybud", (px0 - 0.14, py0 - 0.015, pz0 + 0.115), (0.040, 0.040, 0.048), m_lily, seg=16, rings=10)
    ellipsoid("forest_lilybud_hi", (px0 - 0.15, py0 - 0.03, pz0 + 0.14), (0.026, 0.026, 0.022), m_petal, seg=14, rings=8)

    # ---------------- stepping-stone path from the front edge to the big mushroom ----------------
    for i, (sx, sy, rr, ang) in enumerate([(0.13, -1.17, (0.20, 0.155, 0.052), 0.2), (-0.03, -0.90, (0.19, 0.15, 0.052), -0.3),
                                           (0.10, -0.665, (0.175, 0.14, 0.05), 0.15), (0.26, -0.44, (0.165, 0.135, 0.05), -0.2)]):
        pebble("forest_pathstone%d" % i, (sx, sy, moss_z(sx, sy) + 0.035), rr, m_sand, rot=(0.06 * rnd.uniform(-1, 1), 0.05 * rnd.uniform(-1, 1), ang),
               seed=340 + i)

    # ---------------- the mushroom family (5 red-capped mushrooms, one big hero) ----------------
    mkm = dict(cap_mat=m_cap, stem_mat=m_stem, gill_mat=m_gill, rim_mat=m_cap)
    make_mushroom("forest_mush_big", (0.44, 0.14, moss_z(0.44, 0.14) - 0.02), 1.36, seed=401, tilt=(0.10, -0.07), n_dots=9,
                  dot_mat=(m_cap_dot_glow if night else m_cap_dot), **mkm)
    make_mushroom("forest_mush_med", (-0.68, 0.26, moss_z(-0.68, 0.26) - 0.02), 1.00, seed=407, tilt=(-0.19, 0.17), n_dots=7,
                  dot_mat=m_cap_dot, **mkm)
    make_mushroom("forest_mush_small", (-0.27, -0.58, moss_z(-0.27, -0.58) - 0.02), 0.68, seed=411, tilt=(0.10, 0.16), n_dots=5,
                  dot_mat=m_cap_dot, **mkm)
    make_mushroom("forest_mush_right", (1.15, -0.44, moss_z(1.15, -0.44) - 0.02), 0.58, seed=415, tilt=(0.16, -0.20), n_dots=5,
                  dot_mat=m_cap_dot, **mkm)
    make_mushroom("forest_mush_tiny", (1.36, 0.36, moss_z(1.36, 0.36) - 0.02), 0.41, seed=419, tilt=(0.12, -0.24), n_dots=4,
                  dot_mat=m_cap_dot, **mkm)

    # ---------------- tree A (back-left): plush round canopy on a bent clay trunk ----------------
    tx, ty = -1.17, 0.56
    tz = moss_z(tx, ty) - 0.02
    tube("forest_treeA_trunk", [(tx, ty, tz - 0.06), (tx + 0.02, ty + 0.02, tz + 0.48), (tx + 0.06, ty + 0.04, tz + 1.02), (tx + 0.03, ty + 0.04, tz + 1.40)],
         [0.225, 0.175, 0.145, 0.125], m_wood, seg=18, lump=(0.026, 4.0, 431.0))
    ellipsoid("forest_treeA_root", (tx, ty, tz + 0.04), (0.26, 0.24, 0.15), m_wood_dark, seg=24, rings=12, lump=(0.02, 4.0, 433.0))
    ellipsoid("forest_treeA_root2", (tx + 0.22, ty - 0.10, tz + 0.03), (0.16, 0.14, 0.10), m_wood_dark, seg=20, rings=10, lump=(0.015, 5.0, 435.0))
    canA = [((tx - 0.02, ty + 0.02, 2.66), (0.59, 0.56, 0.54), m_canopy_a, 440),
            ((tx + 0.36, ty + 0.05, 2.49), (0.42, 0.40, 0.39), m_canopy_c, 441),
            ((tx - 0.34, ty + 0.04, 2.44), (0.40, 0.38, 0.38), m_canopy_b, 442),
            ((tx + 0.08, ty + 0.02, 3.03), (0.37, 0.35, 0.35), m_canopy_c, 443),
            ((tx - 0.28, ty + 0.02, 2.82), (0.32, 0.31, 0.30), m_canopy_a, 444),
            ((tx + 0.34, ty + 0.04, 2.84), (0.30, 0.29, 0.29), m_canopy_a, 445)]
    for i, (p, r, mk, sd) in enumerate(canA):
        ellipsoid("forest_treeA_canopy%d" % i, p, r, mk, seg=36, rings=22, lump=(0.045, 4.2, sd + 0.0))
    # tiny pom-pom berries + a little honey star on the canopy
    for i, (p, r, mk) in enumerate([((tx + 0.44, ty - 0.32, 2.54), 0.062, m_berry), ((tx - 0.36, ty - 0.31, 2.38), 0.056, m_honey),
                                    ((tx + 0.06, ty - 0.46, 3.09), 0.054, m_berry), ((tx - 0.64, ty - 0.12, 2.52), 0.048, m_berry)]):
        ellipsoid("forest_treeA_pom%d" % i, p, (r, r, r), mk, seg=16, rings=10, lump=(0.005, 12.0, 450 + i))
    # a tiny honey star charm hanging at the canopy front
    tiny_star("forest_treeA_starcharm", None, (tx + 0.63, ty - 0.22, 2.76), 0.080, m_honey, rot=(0.1, 0.15, 0.25), depth=0.38)
    tube("forest_treeA_starstring", [(tx + 0.61, ty - 0.16, 2.90), (tx + 0.635, ty - 0.19, 2.83)], 0.011, m_thread, seg=6)

    # ---------------- tree B (back-right): layered pine-like clay tree ----------------
    bx, by = 1.00, 0.60
    bz = moss_z(bx, by) - 0.02
    tube("forest_treeB_trunk", [(bx, by, bz - 0.06), (bx - 0.03, by + 0.01, bz + 0.46), (bx - 0.01, by + 0.02, bz + 0.96), (bx - 0.02, by + 0.02, bz + 1.20)],
         [0.19, 0.155, 0.135, 0.12], m_wood, seg=18, lump=(0.022, 4.4, 461.0))
    ellipsoid("forest_treeB_root", (bx, by, bz + 0.04), (0.24, 0.22, 0.14), m_wood_dark, seg=22, rings=12, lump=(0.02, 4.5, 463.0))
    layers = [((bx - 0.02, by + 0.01, 2.10), (0.63, 0.59, 0.39), m_pine, 465),
              ((bx - 0.03, by + 0.02, 2.51), (0.52, 0.49, 0.35), m_pine_light, 467),
              ((bx - 0.02, by + 0.02, 2.89), (0.40, 0.38, 0.33), m_pine, 469)]
    for i, (p, r, mk, sd) in enumerate(layers):
        cone("forest_treeB_tier%d" % i, p, r, mk, r_top=0.16, seg=44, lump=(0.034, 3.8, sd + 0.0))
        # rounded cap knob so the tiers are not pointy
        ellipsoid("forest_treeB_knob%d" % i, (p[0], p[1], p[2] + r[2] * 0.94), (r[0] * 0.19, r[0] * 0.18, r[2] * 0.26), mk, seg=20, rings=12,
                  lump=(0.008, 8.0, sd + 1))
    ellipsoid("forest_treeB_top", (bx - 0.02, by + 0.02, 3.265), (0.080, 0.076, 0.090), m_berry, seg=18, rings=12, lump=(0.006, 10.0, 471.0))
    for i, (p, r, mk) in enumerate([((bx + 0.38, by - 0.29, 2.19), 0.055, m_honey), ((bx - 0.30, by - 0.34, 2.39), 0.050, m_berry)]):
        ellipsoid("forest_treeB_pom%d" % i, p, (r, r, r), mk, seg=16, rings=10, lump=(0.004, 12.0, 475 + i))

    # ---------------- bushes ----------------
    bush_defs = [((-1.58, -0.30, 0.92), 0.34, m_canopy_b), ((-1.80, -0.10, 0.86), 0.26, m_canopy_a), ((-1.38, -0.12, 0.90), 0.27, m_canopy_c),
                 ((-1.62, -0.12, 1.14), 0.25, m_canopy_a),
                 ((0.22, 0.78, 0.95), 0.30, m_canopy_b), ((0.50, 0.77, 0.90), 0.25, m_canopy_a), ((0.02, 0.72, 0.89), 0.23, m_canopy_c)]
    for i, (p, r, mk) in enumerate(bush_defs):
        ellipsoid("forest_bush%d" % i, p, (r, r * 0.92, r * 0.86), mk, seg=28, rings=16, lump=(0.024, 6.0, 480 + i))
    for i, (p, r, mk) in enumerate([((-1.74, -0.46, 0.98), 0.052, m_berry), ((-1.44, -0.44, 0.96), 0.046, m_berry),
                                    ((-1.56, -0.30, 1.36), 0.045, m_honey), ((0.26, 0.62, 1.17), 0.044, m_petal)]):
        ellipsoid("forest_bushdot%d" % i, p, (r, r, r), mk, seg=16, rings=10)

    # ---------------- ferns ----------------
    for i, (fx, fy, dx, dy, ln, sc, sd) in enumerate([(-1.60, 0.06, -0.72, -0.52, 0.86, 1.05, 501), (1.48, 0.12, 0.78, -0.32, 0.72, 0.92, 505),
                                                       (-0.46, -0.36, -0.58, -0.70, 0.56, 0.78, 509), (0.74, 0.68, 0.50, 0.62, 0.62, 0.86, 513)]):
        fern("forest_fern%d" % i, (fx, fy, moss_z(fx, fy) - 0.015), (dx, dy), ln, m_leaf_dark, m_leaf_bright, seed=sd, scale=sc, n_pairs=7)

    # ---------------- white flowers ----------------
    for i, (fx, fy, fs, sd, tilt) in enumerate([(-1.44, -0.32, 0.80, 521, 40.0), (-0.56, -0.99, 0.74, 525, 34.0), (0.66, -0.98, 0.82, 529, 38.0),
                                                 (1.57, -0.28, 0.68, 533, 44.0), (0.14, -1.30, 0.62, 537, 36.0), (-1.74, 0.30, 0.66, 541, 42.0)]):
        flower("forest_flower%d" % i, (fx, fy, moss_z(fx, fy)), fs, m_petal, m_flower_c, m_leaf, m_leaf, seed=sd, head_tilt=tilt)

    # ---------------- grass tufts ----------------
    gd = [(-1.64, -0.14, 6, 0.30), (-1.16, -0.74, 5, 0.25), (-0.40, -1.14, 5, 0.24), (0.50, -1.13, 6, 0.26), (1.35, -0.68, 5, 0.27),
          (1.66, 0.22, 6, 0.28), (-0.62, 0.74, 5, 0.26), (0.86, 0.82, 5, 0.27), (-1.86, 0.02, 4, 0.22), (1.60, -0.50, 4, 0.22)]
    for i, (gx, gy, gn, gh) in enumerate(gd):
        grass_tuft("forest_grass%d" % i, (gx, gy, moss_z(gx, gy) - 0.01), gn, gh, m_leaf, seed=550 + i, spread=0.62, blade_r=0.033)

    # ---------------- pebbles + clay crumbs ----------------
    for i, (px, py, r, sd) in enumerate([(-1.34, -0.86, (0.15, 0.115, 0.078), 561), (1.30, -0.82, (0.14, 0.11, 0.075), 563),
                                         (1.70, -0.16, (0.11, 0.09, 0.062), 565), (0.96, 0.10, (0.10, 0.085, 0.058), 567),
                                         (-0.62, -1.30, (0.12, 0.095, 0.065), 569)]):
        pebble("forest_pebble%d" % i, (px, py, moss_z(px, py) + 0.035), r, m_stone, rot=(0, 0, rnd.uniform(-0.6, 0.6)), seed=sd)
    for i, (cx, cy, cz, r, mm) in enumerate([(0.36, -1.24, 0.30, 0.036, m_cap), (-0.24, -1.26, 0.28, 0.030, m_cream if False else m_sand),
                                              (1.56, -0.48, 0.34, 0.040, m_cap), (-1.45, -0.62, 0.28, 0.030, m_sand), (1.12, 0.46, 0.35, 0.032, m_cap)]):
        dab("forest_crumb%d" % i, (cx, cy, cz), r, mm, rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0), seg=12, rings=8)

    # ---------------- day butterfly / night moon + fireflies ----------------
    if not night:
        _butterfly("forest_butterfly", (-1.58, -0.58, 2.52), 1.0, m_wing, m_wing2, m_bf_body, rot=(0.12, 0.22, 0.32))
        bf = bpy.data.objects.get("forest_butterfly_body")
        # mark all butterfly pieces as no_frame so framing is identical day/night
        for ob in ALL_OBJS:
            if ob.name.startswith("forest_butterfly"):
                ob["no_frame"] = True
    else:
        ob = crescent("forest_moon", (-1.58, -0.04, 2.86), 0.32, m_hi_moon, rot=(0.10, math.radians(-8), math.radians(-15)),
                      thick=0.30, depth=0.56, halo_mat=m_halo)
        for ob in ALL_OBJS:
            if ob.name.startswith("forest_moon"):
                ob["no_frame"] = True
        ff = [(-1.76, -0.50, 1.72, 0.044), (-1.32, -0.84, 2.46, 0.040), (-0.66, -0.94, 2.06, 0.042),
              (0.26, -1.02, 2.38, 0.043), (1.28, -0.84, 2.14, 0.046), (1.66, -0.58, 1.48, 0.042),
              (1.48, -0.24, 2.92, 0.038), (0.76, -1.02, 1.14, 0.038), (-1.58, -0.68, 1.10, 0.038),
              (-0.14, -0.64, 3.20, 0.035), (0.72, -0.70, 3.14, 0.034)]
        for i, (fx, fy, fz, fr) in enumerate(ff):
            glow_firefly("forest_firefly%d" % i, (fx, fy, fz), fr, m_ff, m_ff_mid, m_ff_out)
        for i, (sx_, sy_, sz_, sr) in enumerate([(-1.86, 0.30, 3.02, 0.028), (1.78, 0.25, 3.04, 0.028), (0.42, 0.30, 3.44, 0.025), (-0.95, 0.42, 3.30, 0.022)]):
            st = ellipsoid("forest_star%d" % i, (sx_, sy_, sz_), (sr, sr, sr), m_ff, seg=12, rings=8)
            st["no_frame"] = True
    return dict(az=-9.0, el=17.0, exposure=(-0.36 if night else -0.38), subject="mushroom_forest")


# ============================================================================
# SUBJECT 3: gomoku_icon  (chunky rounded clay board tile, 9x9 grid, 5-in-a-row)
# ============================================================================
def _rounded_square_pts(half, rad, nc=8, y=0.0):
    pts = []
    cs = [(half - rad, half - rad, 0.0, 90.0), (-(half - rad), half - rad, 90.0, 180.0),
          (-(half - rad), -(half - rad), 180.0, 270.0), (half - rad, -(half - rad), 270.0, 360.0)]
    for cx, cz, a0, a1 in cs:
        for k in range(nc + 1):
            a = math.radians(lerp(a0, a1, k / nc))
            pts.append(Vector((cx + rad * math.cos(a), y, cz + rad * math.sin(a))))
    return pts


def _flat_flower(name, P, x, z, s, petal_mat, center_mat, y=-0.270):
    Pp = P @ Matrix.Translation((x, y, z))
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        c = Vector((math.cos(a) * 0.062 * s, 0.0, math.sin(a) * 0.062 * s))
        ellipsoid("%s_p%d" % (name, k), c, (0.072 * s, 0.024 * s, 0.050 * s), petal_mat, rot=(0, -a, 0), parent=Pp,
                  seg=18, rings=10, lump=(0.004 * s, 14.0, k + 1))
    ellipsoid(name + "_c", (0, -0.018 * s, 0), (0.043 * s, 0.030 * s, 0.043 * s), center_mat, parent=Pp, seg=18, rings=10)


def build_gomoku(time, cfg):
    night = (time == "night")
    rnd = random.Random(3303)

    # ---------------- palette ----------------
    if night:
        c_rim, c_face = "#231C46", "#342C5A"
        m_rim = make_mat("G_rim", "#1B1736", rough=0.68, sss=0.04, grain=0.14, bump=0.44, bump_freq=3.0, rough_var=0.06)
        m_face = make_mat("G_face", "#2C254E", rough=0.70, sss=0.045, grain=0.14, bump=0.42, bump_freq=2.6, rough_var=0.05)
        m_line = make_mat("G_gold_line", "#F6B84E", rough=0.36, metallic=0.10, coat=0.22, coat_rough=0.1, sss=0.0,
                          grain=0.08, bump=0.16, bump_freq=7.0, emission="#FFB43C", emission_strength=0.72)
        m_line_dot = make_mat("G_gold_dot", "#FFDC92", rough=0.34, metallic=0.10, sss=0.0, grain=0.06, bump=0.12,
                              emission="#FFCC70", emission_strength=1.7)
        m_frame = make_mat("G_gold_frame", "#F2B854", rough=0.40, metallic=0.10, coat=0.2, sss=0.0, grain=0.08, bump=0.18,
                           bump_freq=6.0, emission="#FFB840", emission_strength=0.60)
        m_black = make_mat("G_obsidian", "#15122A", rough=0.18, coat=0.78, coat_rough=0.04, sss=0.0, grain=0.06, bump=0.08,
                           spec=0.68)
        m_white = make_mat("G_moonstone", "#F5F0FF", rough=0.20, coat=0.55, coat_rough=0.05, sss=0.28, sss_scale=0.12,
                           sss_radius=(1.0, 0.82, 1.0), grain=0.045, bump=0.10, spec=0.6,
                           emission="#DCD4FF", emission_strength=0.22)
        m_berry = make_mat("G_lastmove", "#F194A6", rough=0.34, coat=0.40, sss=0.18, sss_scale=0.08, grain=0.07, bump=0.14,
                           emission="#F194A6", emission_strength=1.25)
        m_hi = make_mat("G_highlight", "#FFF9EE", rough=0.32, sss=0.0, grain=0.0, bump=0.0, emission="#FFF3DC", emission_strength=1.9)
        m_thread = make_mat("G_thread", "#F3C56B", rough=0.55, sss=0.0, grain=0.10, bump=0.2, emission="#F3C56B", emission_strength=0.35)
        m_leaf = make_mat("G_leaf", "#4F8F6C", rough=0.62, sss=0.12, sss_scale=0.07, grain=0.12, bump=0.34, bump_freq=4.0)
        m_leaf2 = make_mat("G_leaf2", "#7CC29C", rough=0.62, sss=0.13, sss_scale=0.07, grain=0.11, bump=0.34, bump_freq=4.0)
        m_petal = make_mat("G_petal", "#FFDC94", rough=0.52, sss=0.13, sss_scale=0.07, grain=0.07, bump=0.22, bump_freq=6.0,
                           emission="#FFDC94", emission_strength=0.35)
        m_center = make_mat("G_center", "#F194A6", rough=0.40, sss=0.18, sss_scale=0.08, grain=0.07, bump=0.16,
                            emission="#F194A6", emission_strength=0.6)
        m_moon = make_mat("G_moon", "#FFE9B8", rough=0.55, sss=0.16, sss_scale=0.07, grain=0.06, bump=0.14,
                          emission="#FFDE9E", emission_strength=1.6)
        m_star = make_mat("G_star", "#FFE5A8", rough=0.42, sss=0.0, grain=0.0, bump=0.0, emission="#FFE08A", emission_strength=3.2)
        m_glitter = make_mat("G_glitter", "#FFF3D0", rough=0.3, sss=0.0, grain=0.0, bump=0.0, emission="#FFE9B0", emission_strength=7.0)
        m_halo = make_mat("G_halo", "#FFD98A", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0, emission="#FFD27A", emission_strength=2.6, alpha=0.075)
    else:
        m_rim = make_mat("G_rim", "#B27A3E", rough=0.66, sss=0.09, sss_scale=0.07, grain=0.15, bump=0.46, bump_freq=2.6, rough_var=0.06)
        m_face = make_mat("G_face", "#F2D69C", rough=0.66, sss=0.11, sss_scale=0.08, sss_radius=(1.0, 0.55, 0.30),
                          grain=0.105, bump=0.38, bump_freq=2.4, rough_var=0.05)
        m_line = make_mat("G_brown_line", "#6E4627", rough=0.48, sss=0.07, sss_scale=0.06, grain=0.09, bump=0.22, bump_freq=7.0, coat=0.12)
        m_line_dot = make_mat("G_brown_dot", "#5E3A1F", rough=0.46, sss=0.07, sss_scale=0.06, grain=0.08, bump=0.20, coat=0.14)
        m_frame = make_mat("G_honey_frame", "#CF9A44", rough=0.54, sss=0.10, sss_scale=0.07, grain=0.11, bump=0.28, bump_freq=5.0)
        m_black = make_mat("G_ink_stone", "#2B2420", rough=0.30, coat=0.55, coat_rough=0.06, sss=0.03, grain=0.06, bump=0.10, spec=0.56)
        m_white = make_mat("G_pearl_stone", "#FFF5E2", rough=0.33, coat=0.38, coat_rough=0.07, sss=0.18, sss_scale=0.09,
                           sss_radius=(1.0, 0.7, 0.5), grain=0.05, bump=0.11, spec=0.52)
        m_berry = make_mat("G_berry_dot", "#B93B52", rough=0.42, coat=0.38, coat_rough=0.07, sss=0.16, sss_scale=0.08, grain=0.08,
                           bump=0.15, spec=0.5)
        m_hi = make_mat("G_highlight", "#FFF9EE", rough=0.30, sss=0.0, grain=0.0, bump=0.0, emission="#FFF3DC", emission_strength=1.0)
        m_thread = make_mat("G_thread", "#6E4528", rough=0.78, sss=0.02, grain=0.10, bump=0.20, bump_freq=8.0)
        m_leaf = make_mat("G_leaf", "#5F9C6E", rough=0.64, sss=0.13, sss_scale=0.07, grain=0.12, bump=0.34, bump_freq=4.0)
        m_leaf2 = make_mat("G_leaf2", "#8FBE84", rough=0.64, sss=0.13, sss_scale=0.07, grain=0.12, bump=0.34, bump_freq=4.0)
        m_petal = make_mat("G_petal", "#FFF7E8", rough=0.62, sss=0.16, sss_scale=0.07, grain=0.06, bump=0.24, bump_freq=6.0)
        m_center = make_mat("G_center", "#E2A93B", rough=0.55, sss=0.16, sss_scale=0.08, grain=0.08, bump=0.22, bump_freq=6.0)
        m_moon = make_mat("G_moon", "#FFE9B8", rough=0.55, sss=0.16, sss_scale=0.07, grain=0.06, bump=0.14, emission="#FFDE9E", emission_strength=1.2)
        m_star = make_mat("G_star", "#E2A93B", rough=0.55, sss=0.14, sss_scale=0.07, grain=0.08, bump=0.2)
        m_glitter = make_mat("G_glitter", "#FFF3D0", rough=0.3, sss=0.0, grain=0.0, bump=0.0, emission="#FFF3DC", emission_strength=1.2)
        m_halo = make_mat("G_halo", "#FFD98A", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0, emission="#FFD27A", emission_strength=2.6, alpha=0.075)

    m_ff = make_mat("G_ff", "#FFF2B8", rough=0.5, sss=0.0, grain=0.0, bump=0.0, emission="#FFE38A", emission_strength=30.0)
    m_ff_mid = make_mat("G_ff_mid", "#FFD070", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                        emission="#FFB63C", emission_strength=2.2, alpha=0.48)
    m_ff_out = make_mat("G_ff_out", "#FFC050", rough=1.0, sss=0.0, grain=0.0, bump=0.0, spec=0.0,
                        emission="#FFA428", emission_strength=1.6, alpha=0.20)

    # ---------------- board tile (lying in local XZ plane, facing -Y) ----------------
    P_board = Matrix.Translation((0.0, 0.0, 1.16)) @ Euler((math.radians(-6.0), math.radians(1.5), math.radians(-2.2)), "XYZ").to_matrix().to_4x4()

    rounded_box("gomoku_rim", (0, 0.02, 0), (2.62, 0.38, 2.62), m_rim, parent=P_board, bevel=0.33, bevel_seg=6)
    rounded_box("gomoku_face", (0, -0.175, 0), (2.42, 0.16, 2.42), m_face, parent=P_board, bevel=0.27, bevel_seg=5)
    # tiny pressed "clay cookie" edge dents on the rim (hand-made irregularities)
    for i, (dx, dz, rr) in enumerate([(-0.86, 1.30, 0.085), (0.45, 1.305, 0.06), (1.30, 0.62, 0.075), (1.30, -0.78, 0.065),
                                      (-1.30, -0.35, 0.07), (0.15, -1.305, 0.065), (-1.30, 0.82, 0.06)]):
        ellipsoid("gomoku_rimdent%d" % i, (dx, 0.055, dz), (rr, 0.035, rr * 0.85), m_rim, parent=P_board, seg=18, rings=10)

    # ---------------- piped frame line around the grid ----------------
    fp = _rounded_square_pts(1.085, 0.155, nc=9, y=-0.268)
    wob = [fp[k] + Vector((rnd.uniform(-0.006, 0.006), 0.0, rnd.uniform(-0.006, 0.006))) for k in range(len(fp))]
    tube("gomoku_frame", wob, 0.026, m_frame, parent=P_board, seg=12, closed=True, lump=(0.004, 9.0, 3.0))

    # ---------------- 9x9 grid, hand-piped wavy clay lines ----------------
    S = 0.94
    step = 2 * S / 8.0
    for i in range(9):
        pos = -S + i * step
        for horiz in (False, True):
            pts = []
            wav = rnd.uniform(0, 6.28)
            ph = rnd.uniform(0, 6.28)
            amp = rnd.uniform(0.004, 0.008)
            for k in range(15):
                t = k / 14.0
                along = lerp(-S - 0.036, S + 0.036, t)
                off = amp * math.sin(t * math.pi * 2.0 + wav) + amp * 0.5 * math.sin(t * math.pi * 4.0 + ph)
                if horiz:
                    pts.append(Vector((along, -0.281 + rnd.uniform(-0.002, 0.002), pos + off)))
                else:
                    pts.append(Vector((pos + off, -0.281 + rnd.uniform(-0.002, 0.002), along)))
            tube("gomoku_line_%s%d" % ("h" if horiz else "v", i), pts, 0.0285, m_line, parent=P_board, seg=10, lump=(0.0025, 16.0, i + (20 if horiz else 0)))
    # star points (hoshi) at the four corner intersections
    for i, (ci, cj) in enumerate([(2, 2), (6, 2), (2, 6), (6, 6)]):
        px = -S + ci * step
        pz = -S + cj * step
        ellipsoid("gomoku_hoshi%d" % i, (px, -0.276, pz), (0.060, 0.032, 0.060), m_line_dot, parent=P_board, seg=20, rings=10)

    # ---------------- 5 stones in a row across the middle line, last move = berry-red dot ----------------
    xs = [-S + ci * step for ci in (2, 3, 4, 5, 6)]
    kinds = ["black", "white", "black", "white", "black"]
    stone_y = -0.306
    stone_r = (0.108, 0.105, 0.108)
    for i, (sx, kind) in enumerate(zip(xs, kinds)):
        mat = m_black if kind == "black" else m_white
        ellipsoid("gomoku_stone%d_%s" % (i, kind), (sx, stone_y, 0.0), stone_r, mat, parent=P_board, seg=36, rings=22,
                  lump=(0.0045, 15.0, 600 + i))
        # painted highlight (upper-left of each bead)
        hx, hz = sx - 0.036, 0.047
        hy = stone_y - stone_r[1] * math.sqrt(max(0.0, 1.0 - (0.036 / stone_r[0]) ** 2 - (0.047 / stone_r[2]) ** 2))
        ellipsoid("gomoku_hi%d" % i, (hx, hy - 0.002, hz), (0.020, 0.011, 0.020), m_hi, parent=P_board, seg=14, rings=8)
        if kind == "black":
            # handmade tiny specks / glints so the ink-black beads read as clay-and-glaze, not flat icons
            for j, (dx, dz, rr) in enumerate([(0.030, -0.038, 0.012), (-0.008, -0.066, 0.009), (0.052, 0.006, 0.008)]):
                gy = stone_y - stone_r[1] * math.sqrt(max(0.0, 1.0 - (dx / stone_r[0]) ** 2 - (dz / stone_r[2]) ** 2))
                ellipsoid("gomoku_speck_%d_%d" % (i, j), (sx + dx, gy - 0.001, dz), (rr, rr * 0.6, rr), m_glitter if night else m_hi,
                          parent=P_board, seg=10, rings=6)
    # berry-red last-move dot + embroidered ring on the rightmost (black) stone
    lx = xs[-1] + 0.010
    lz = 0.040
    ly = stone_y - stone_r[1] * math.sqrt(max(0.0, 1.0 - (0.010 / stone_r[0]) ** 2 - (0.040 / stone_r[2]) ** 2))
    ellipsoid("gomoku_lastmove", (lx, ly - 0.006, lz), (0.056, 0.040, 0.056), m_berry, parent=P_board, seg=26, rings=16,
              lump=(0.004, 14.0, 620.0))
    ellipsoid("gomoku_lastmove_hi", (lx - 0.018, ly - 0.043, lz + 0.020), (0.017, 0.010, 0.017), m_hi, parent=P_board, seg=12, rings=8)
    ring = [Vector((lx + 0.074 * math.cos(a), ly - 0.020, lz + 0.074 * math.sin(a))) for a in [2 * math.pi * k / 28 for k in range(28)]]
    tube("gomoku_lastmove_ring", ring, 0.0115, m_frame, parent=P_board, seg=8, closed=True)
    # little sparkle above the last move
    for j, (dx, dz, r) in enumerate([(0.09, 0.135, 0.032), (0.135, 0.085, 0.020)]):
        tiny_star("gomoku_last_star%d" % j, P_board, (xs[-1] + dx, -0.300, dz), r, m_star, rot=(0, 0.2 * j, 0.3 * j), depth=0.34)

    # ---------------- corner hand-made ornaments (same layout day/night, re-coloured) ----------------
    yc = -0.272
    if night:
        # top-left: little gold crescent + stars (parented to the board so it sits on the tile corner)
        crescent("gomoku_corner_crescent", (-1.048, yc - 0.010, 1.048), 0.072, m_moon, rot=(0, 0, math.radians(-22)), thick=0.30, depth=0.46,
                 parent=P_board)
        for j, (dx, dz, r) in enumerate([(0.06, 0.085, 0.022), (0.095, 0.03, 0.015)]):
            tiny_star("gomoku_corner_tl_star%d" % j, P_board, (-1.045 + dx, yc - 0.005, 1.045 + dz), r, m_star, depth=0.34)
        # top-right: three small stars
        for j, (dx, dz, r) in enumerate([(0.0, 0.0, 0.032), (-0.085, 0.012, 0.020), (0.045, 0.072, 0.018), (0.01, -0.075, 0.017)]):
            tiny_star("gomoku_corner_tr_star%d" % j, P_board, (1.045 + dx, yc - 0.005, 1.045 + dz), r, m_star, depth=0.34)
        # bottom-left: two stars + a little berry dot
        for j, (dx, dz, r) in enumerate([(-0.03, 0.02, 0.032), (0.065, 0.065, 0.018), (-0.07, -0.06, 0.018)]):
            tiny_star("gomoku_corner_bl_star%d" % j, P_board, (-1.045 + dx, yc - 0.005, -1.045 + dz), r, m_star, depth=0.34)
        ellipsoid("gomoku_corner_bl_berry", (-1.045 - 0.065, yc - 0.012, -1.045 - 0.005), (0.044, 0.032, 0.044), m_berry, parent=P_board, seg=18, rings=10)
    else:
        # top-left: honey clay flower with berry centre
        _flat_flower("gomoku_corner_flower", P_board, -1.045, 1.045, 1.0, m_petal, m_center, y=yc)
        for j, (dx, dz, r) in enumerate([(-0.09, 0.075, 0.020), (-0.035, 0.10, 0.014)]):
            tiny_star("gomoku_corner_tl_star%d" % j, P_board, (-1.045 + dx, yc - 0.004, 1.045 + dz), r, m_star, depth=0.34)
        # top-right: three small honey stars
        for j, (dx, dz, r) in enumerate([(0.0, 0.0, 0.032), (-0.085, 0.012, 0.020), (0.045, 0.072, 0.018), (0.01, -0.075, 0.017)]):
            tiny_star("gomoku_corner_tr_star%d" % j, P_board, (1.045 + dx, yc - 0.004, 1.045 + dz), r, m_star, depth=0.34)
        # bottom-left: two stars + a little berry dot
        for j, (dx, dz, r) in enumerate([(-0.03, 0.02, 0.032), (0.065, 0.065, 0.018), (-0.07, -0.06, 0.018)]):
            tiny_star("gomoku_corner_bl_star%d" % j, P_board, (-1.045 + dx, yc - 0.004, -1.045 + dz), r, m_star, depth=0.34)
        ellipsoid("gomoku_corner_bl_berry", (-1.045 - 0.065, yc - 0.014, -1.045 - 0.005), (0.044, 0.032, 0.044), m_berry, parent=P_board, seg=18, rings=10)
    # bottom-right: berry + two mint leaves (both moods)
    P_corner = P_board @ Matrix.Translation((1.045, yc - 0.004, -1.045)) @ Euler((0.0, 0.0, 0.35), "XYZ").to_matrix().to_4x4()
    ellipsoid("gomoku_corner_berry", (-0.018, 0.0, 0.005), (0.062, 0.044, 0.062), m_berry, parent=P_corner, seg=22, rings=14, lump=(0.005, 13.0, 640.0))
    ellipsoid("gomoku_corner_berry_hi", (-0.040, -0.038, 0.030), (0.018, 0.010, 0.018), m_hi, parent=P_corner, seg=12, rings=8)
    ellipsoid("gomoku_corner_leaf1", (0.060, 0.004, 0.058), (0.078, 0.022, 0.040), m_leaf, rot=(0, -0.65, 0), parent=P_corner, seg=18, rings=10)
    ellipsoid("gomoku_corner_leaf2", (0.028, 0.012, 0.092), (0.064, 0.020, 0.034), m_leaf2, rot=(0, -0.28, 0), parent=P_corner, seg=18, rings=10)

    # tiny stitch dashes beside the bottom-left corner (a hand-sewn tag)
    for k in range(3):
        px = -0.96 + k * 0.075
        tube("gomoku_tag_stitch%d" % k, [(px, yc - 0.006, -1.165), (px + 0.042, yc - 0.006, -1.160)], 0.011, m_thread, parent=P_board, seg=7)

    # little clay studs along the four margins (day: honey clay nails, night: golden stars)
    for j, (sxp, szp) in enumerate([(-0.46, 1.155), (0.0, 1.155), (0.46, 1.155), (-0.46, -1.155), (0.0, -1.155),
                                    (-1.155, 0.46), (-1.155, -0.46), (1.155, 0.46), (1.155, -0.46)]):
        if night:
            ellipsoid("gomoku_stud%d" % j, (sxp, yc - 0.006, szp), (0.021, 0.020, 0.021), m_star, parent=P_board, seg=14, rings=8)
        else:
            ellipsoid("gomoku_stud%d" % j, (sxp, yc - 0.006, szp), (0.024, 0.020, 0.024), m_center, parent=P_board, seg=14, rings=8)
    # tiny clay crumbs on the face
    for i, (cx, cz, r, mm) in enumerate([(0.74, 1.10, 0.024, m_star if night else m_center), (-1.10, -0.14, 0.020, m_star if night else m_center),
                                         (0.14, -1.10, 0.018, m_star if night else m_center)]):
        ellipsoid("gomoku_dotcrumb%d" % i, (cx, yc - 0.014, cz), (r, r * 0.8, r), mm, parent=P_board, seg=12, rings=8)

    # ---------------- night-only: small fireflies hovering over the RIM corners only (never over the 5-in-a-row) ----------------
    if night:
        ff = [(-1.07, -0.60, 0.10, 0.034), (1.07, -0.60, 0.06, 0.033), (-0.62, -0.60, 1.25, 0.030), (0.62, -0.60, 1.25, 0.030),
              (-0.62, -0.60, -1.01, 0.028), (0.62, -0.60, -1.01, 0.028)]
        for i, (fx, fy, fz, fr) in enumerate(ff):
            glow_firefly("gomoku_firefly%d" % i, P_board @ Vector((fx, fy, fz)), fr, m_ff, m_ff_mid, m_ff_out)
    return dict(az=9.0, el=15.0, exposure=(-0.10 if night else -0.38), subject="gomoku_icon")


# ============================================================================
# lighting, camera framing, rendering, saving
# ============================================================================
def _core_points():
    chunks = []
    for ob in ALL_OBJS:
        if ob.get("no_frame") or ob.type != "MESH":
            continue
        me = ob.data
        n = len(me.vertices)
        if n == 0:
            continue
        arr = np.empty(n * 3, dtype=np.float32)
        me.vertices.foreach_get("co", arr)
        arr = arr.reshape(n, 3)
        M = np.array(ob.matrix_world, dtype=np.float32)
        chunks.append(arr @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(chunks, axis=0)


def frame_camera(cam, az_deg, el_deg, fill):
    """Orthographic auto-framing: project every core vertex and fit the subject
    to `fill` of the square frame, so margins are identical for day & night."""
    az, el = math.radians(az_deg), math.radians(el_deg)
    to_cam = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    forward = -to_cam
    right = forward.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(forward).normalized()
    pts = _core_points()
    Rv = np.array(right, dtype=np.float32)
    Uv = np.array(up, dtype=np.float32)
    r = pts @ Rv
    u = pts @ Uv
    rmin, rmax = float(r.min()), float(r.max())
    umin, umax = float(u.min()), float(u.max())
    w, h = rmax - rmin, umax - umin
    cr, cu = (rmin + rmax) * 0.5, (umin + umax) * 0.5
    size = max(w, h) / fill
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size
    cam.data.clip_start = 0.1
    cam.data.clip_end = 120.0
    center = right * cr + up * cu
    cam.location = center + to_cam * 18.0
    cam.rotation_euler = (-to_cam).to_track_quat("-Z", "Y").to_euler()
    bmin = pts.min(axis=0)
    bmax = pts.max(axis=0)
    C = Vector(((bmin[0] + bmax[0]) * 0.5, (bmin[1] + bmax[1]) * 0.5, (bmin[2] + bmax[2]) * 0.5))
    Rr = float(max(bmax - bmin)) * 0.5
    return dict(ortho_scale=size, margin_x=(1.0 - w / size) * 0.5, margin_y=(1.0 - h / size) * 0.5,
                center=C, radius=Rr, bbox_min=bmin.tolist(), bbox_max=bmax.tolist())


def setup_world(scene, time):
    w = bpy.data.worlds.new("A_world")
    w.use_nodes = True
    scene.world = w
    bg = w.node_tree.nodes.get("Background")
    if time == "night":
        bg.inputs[0].default_value = (*hx("#2E3FA8"), 1.0)
        bg.inputs[1].default_value = 0.20
    else:
        bg.inputs[0].default_value = (*hx("#FFE6C0"), 1.0)
        bg.inputs[1].default_value = 0.40


def add_area(name, loc, target, size, energy, color, shape="DISK"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape
    ld.size = size
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def add_light_rig(scene, time, C, R, subject):
    """Soft studio rig: big warm key (day) / cool moon key (night), broad fill,
    warm rim, plus warm fairy-light bounce for the night mood."""
    C = Vector(C)
    if time == "day":
        add_area("key_warm", C + Vector((1.75 * R, -2.35 * R, 2.60 * R)), C, 2.7 * R, 470.0 * R * R, (1.0, 0.835, 0.63))
        add_area("fill_soft", C + Vector((-2.55 * R, -2.15 * R, 0.95 * R)), C, 3.2 * R, 120.0 * R * R, (0.82, 0.88, 1.0))
        add_area("rim_warm", C + Vector((-1.35 * R, 2.45 * R, 2.35 * R)), C, 2.0 * R, 340.0 * R * R, (1.0, 0.75, 0.45))
        add_area("kicker_low", C + Vector((-0.90 * R, -2.70 * R, 0.05 * R)), C, 2.0 * R, 55.0 * R * R, (1.0, 0.90, 0.80))
    else:
        add_area("moon_key", C + Vector((-2.25 * R, -2.00 * R, 2.65 * R)), C, 2.4 * R, 520.0 * R * R, (0.36, 0.54, 1.0))
        add_area("fill_cool", C + Vector((2.50 * R, -2.25 * R, 1.15 * R)), C, 3.2 * R, 95.0 * R * R, (0.42, 0.60, 1.0))
        add_area("rim_warm", C + Vector((1.65 * R, 2.35 * R, 2.00 * R)), C, 1.9 * R, 215.0 * R * R, (1.0, 0.58, 0.28))
        add_area("firefly_bounce", C + Vector((0.30 * R, -2.85 * R, 0.20 * R)), C, 2.3 * R, 48.0 * R * R, (1.0, 0.72, 0.42))
        if subject == "fox":
            # soft warm glow from the storybook pages onto the tummy / muzzle
            add_area("book_glow", (0.0, -2.15, 1.42), (0.0, -0.95, 1.08), 1.0, 30.0, (1.0, 0.66, 0.34))
        elif subject == "mushroom_forest":
            # glimmer from the glowing spots on the big mushroom
            add_area("mush_glow", (0.55, -1.55, 1.95), (0.44, 0.14, 1.90), 1.3, 18.0, (1.0, 0.68, 0.36))


def setup_render(scene, res, samples, threads, exposure):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.adaptive_min_samples = max(8, int(samples) // 3)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_input_passes"):
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_prefilter"):
        scene.cycles.denoising_prefilter = "ACCURATE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.sample_clamp_direct = 0.0
    scene.render.threads_mode = "FIXED"
    scene.render.threads = int(threads)
    scene.render.film_transparent = True
    scene.render.resolution_x = int(res)
    scene.render.resolution_y = int(res)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 18
    scene.render.use_file_extension = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = float(exposure)
    scene.view_settings.gamma = 1.0
    scene.display_settings.display_device = "sRGB"


def _merge_timings(work_dir):
    parts_dir = os.path.join(work_dir, "parts")
    out = {}
    order = ["fox_day", "fox_night", "mushroom_forest_day", "mushroom_forest_night", "gomoku_icon_day", "gomoku_icon_night"]
    if os.path.isdir(parts_dir):
        for k in order:
            p = os.path.join(parts_dir, k + ".json")
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    out[k] = round(float(d["seconds"]), 2)
                except Exception:
                    pass
    if out:
        os.makedirs(work_dir, exist_ok=True)
        with open(os.path.join(work_dir, "timings.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
    return out


def render_one(subject, time, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    clear_scene_state()
    scene = bpy.context.scene
    scene.name = "a_clay_%s_%s" % (subject, time)

    cd = bpy.data.cameras.new("A_camera")
    cam = bpy.data.objects.new("A_camera", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    builder = {"fox": build_fox, "mushroom_forest": build_forest, "gomoku_icon": build_gomoku}[subject]
    info = builder(time, args)
    fr = frame_camera(cam, info["az"], info["el"], args.fill)
    setup_world(scene, time)
    add_light_rig(scene, time, fr["center"], fr["radius"], subject)
    setup_render(scene, args.res, args.samples, args.threads, info["exposure"])

    os.makedirs(args.out_dir, exist_ok=True)
    tag = args.tag
    out_path = os.path.join(args.out_dir, "a_clay_%s_%s%s.png" % (subject, time, tag))
    scene.render.filepath = out_path

    print("[A_CLAY] built %s_%s: %d objects, framing %s" % (subject, time, len(ALL_OBJS),
          json.dumps({k: round(v, 4) for k, v in fr.items() if k in ("ortho_scale", "margin_x", "margin_y", "radius")})), flush=True)
    t_r0 = _time.time()
    bpy.ops.render.render(write_still=True)
    render_secs = _time.time() - t_r0
    print("RENDER_SECONDS %s_%s %.2f" % (subject, time, render_secs), flush=True)

    if not args.preview:
        # per-render part file (parallel-safe), merged into timings.json afterwards
        part_path = os.path.join(args.work_dir, "parts", "%s_%s.json" % (subject, time))
        os.makedirs(os.path.dirname(part_path), exist_ok=True)
        with open(part_path, "w", encoding="utf-8") as f:
            json.dump(dict(subject=subject, time=time, seconds=round(render_secs, 2), samples=int(args.samples),
                           resolution=int(args.res), engine="CYCLES", device="CPU", threads=int(args.threads),
                           blend="a_clay_%s_%s.blend" % (subject, time), png=os.path.basename(out_path),
                           timestamp=_time.strftime("%Y-%m-%d %H:%M:%S")), f, indent=2)
    if not args.no_blend and not args.preview:
        os.makedirs(args.blend_dir, exist_ok=True)
        blend_path = os.path.join(args.blend_dir, "a_clay_%s_%s.blend" % (subject, time))
        try:
            bpy.ops.file.pack_all()
        except Exception as e:
            print("[A_CLAY] pack_all skipped:", e)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("[A_CLAY] saved blend", blend_path, flush=True)
    return out_path, fr, render_secs


def main():
    args = parse_args()
    os.makedirs(args.work_dir, exist_ok=True)
    for d in (args.out_dir, args.blend_dir if not args.no_blend else args.out_dir, os.path.join(args.work_dir, "parts")):
        os.makedirs(d, exist_ok=True)
    results = []
    for subject in args.subjects:
        for time_ in args.times:
            t0 = _time.time()
            out_path, fr, render_secs = render_one(subject, time_, args)
            wall = _time.time() - t0
            results.append((subject, time_, out_path, wall, fr, render_secs))
            print("[A_CLAY] DONE %s_%s -> %s (render %.2fs, total %.2fs)" % (subject, time_, out_path, render_secs, wall), flush=True)
    if not args.preview:
        merged = _merge_timings(args.work_dir)
        print("[A_CLAY] TIMINGS", json.dumps(merged), flush=True)
    print("[A_CLAY] ALL DONE: %d renders" % len(results), flush=True)


if __name__ == "__main__":
    main()
