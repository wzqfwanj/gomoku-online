#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_g2_ui.py -- G2 Batch3 E4 "UI small decorations" (Style C: hand-painted watercolor 3D).

  5 transparent RGBA UI assets, warm daylight, no text:
    ui_music_note       beamed coral+honey eighth-note pair + gold sparkles + teal record-groove arcs
    ui_voice_mic        plump coral capsule mic + cream grille bars + honey cradle/base + teal sound waves + gold star
    ui_deco_title       golden crescent moon + gold 4-point stars + green leaf sprig with berries + small butterfly
    ui_panel_paper      blank cream rounded paper card (512x384) with golden edge, layered sheet, thin gold border + corner sprigs
    ui_loading_mushroom red-capped spotted mushroom + grass + gold stars / fireflies

Reuses style_c_watercolor.py helpers (wc_mat / ellipsoid / tube / curve_obj / make_slab / make_crescent /
make_butterfly / make_mushroom / configure_render / area_light / point_light / set_world / apply_camera /
measure_bbox / postprocess) and the same warm day light rig as the G2 icons.
Cycles CPU only, threads=6, deterministic seeds. 512x512 (panel 512x384) 56spp.

Usage (remote /root/game-art):
  # preview one
  /opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_ui.py -- \
      --subjects music_note --preview --samples 40
  # final batch (5) + downsamples + contact sheets
  /opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_ui.py -- \
      --subjects music_note,voice_mic,deco_title,panel_paper,loading_mushroom --samples 56
  /home/ai_infra/venv/bin/python blender/style_c_g2_ui.py --selfcheck

Writes only under /root/game-art/{blender,out/final/c_watercolor/ui,out/final/c_watercolor/sizes/ui,out/blend,work/g2_b3_ui}.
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
WORK = os.path.join(ROOT, "work/g2_b3_ui")
PREVIEW = os.path.join(WORK, "preview")
RAW_DIR = os.path.join(WORK, "raw")
CHECK_DIR = os.path.join(WORK, "check")
FINAL_DIR = os.path.join(ROOT, "out/final/c_watercolor/ui")
SIZES_DIR = os.path.join(ROOT, "out/final/c_watercolor/sizes/ui")
BLEND_DIR = os.path.join(ROOT, "out/blend")
THREADS = 6
SEED = 20261218
POST_SUBJECT = "gomoku_icon"          # G0 low-texture icon post config (keeps icons crisp)
FRAMES_JSON = os.path.join(WORK, "frames.json")

sys.path.insert(0, os.path.join(ROOT, "blender"))
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector, Quaternion
    HAS_BPY = True
except Exception:
    HAS_BPY = False

PI = math.pi
SUBJECTS = ("music_note", "voice_mic", "deco_title", "panel_paper", "loading_mushroom")
ASSET = {
    "music_note": "ui_music_note",
    "voice_mic": "ui_voice_mic",
    "deco_title": "ui_deco_title",
    "panel_paper": "ui_panel_paper",
    "loading_mushroom": "ui_loading_mushroom",
}
# per-subject canvas + autofit target fill (fraction of canvas width / height)
CANVAS = {
    "music_note": (512, 512),
    "voice_mic": (512, 512),
    "deco_title": (512, 512),
    "panel_paper": (512, 384),
    "loading_mushroom": (512, 512),
}
TARGET = {
    "music_note": (0.800, 0.800),
    "voice_mic": (0.800, 0.800),
    "deco_title": (0.800, 0.800),
    "panel_paper": (0.800, 0.740),
    "loading_mushroom": (0.800, 0.800),
}
# near-front orthographic camera with a little elevation => 3D volume while staying UI-readable
CAM = {
    "music_note": dict(target=(0.0, 0.0, 0.0), offset=(0.10, -1.0, 0.34), ortho=4.2, dist=14.0),
    "voice_mic": dict(target=(0.0, 0.0, 0.0), offset=(0.10, -1.0, 0.34), ortho=4.2, dist=14.0),
    "deco_title": dict(target=(0.0, 0.0, 0.0), offset=(0.10, -1.0, 0.38), ortho=4.2, dist=14.0),
    "panel_paper": dict(target=(0.0, 0.0, 0.0), offset=(0.06, -1.0, 0.30), ortho=5.8, dist=14.0),
    "loading_mushroom": dict(target=(0.0, 0.0, 0.0), offset=(0.10, -1.0, 0.34), ortho=4.2, dist=14.0),
}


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
#  Small building blocks
# ============================================================================
def wm(name, base, dark=None, light=None, edge=None, **kw):
    """Watercolor material from a base hex (+ optional explicit dark/light/edge)."""
    if dark is None:
        _, dark, light, edge = C.auto_tri(base)
    kw.setdefault("emission", 0.20)
    return C.wc_mat(name, base, dark, light, edge, **kw)


def leaf_xz(name, base, ang, L, W, mat, rng, y=0.0, wobble=0.07):
    """Flat plump leaf in the XZ plane (facing camera): base point (bx,bz) + angle in XZ."""
    bx, bz = base
    cx = bx + 0.52 * L * math.cos(ang)
    cz = bz + 0.52 * L * math.sin(ang)
    return C.ellipsoid(name, (cx, y, cz), (L * 0.5, W * 0.34, W * 0.5), mat,
                       rot=(0.0, -ang, 0.0), wobble=wobble, seed=rng.uniform(0, 30), segs=20, rings=12)


def star4(name, pos, R, mat, rot=0.0, inner=0.36, thick=None):
    """Puffy 4-point sparkle star in the XZ plane (faces the camera), extruded by solidify."""
    n = 8
    verts = [(0.0, 0.0, 0.0)]
    for k in range(n):
        a = PI / 2 + rot + k * PI / 4
        r = R if k % 2 == 0 else R * inner
        verts.append((r * math.cos(a), 0.0, r * math.sin(a)))
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    t = thick if thick is not None else max(0.05, R * 0.55)
    return C.mesh_obj(name, verts, faces, mat, loc=pos, smooth=False, solidify=t,
                      bevel=max(0.012, R * 0.085), bevel_segs=2)


def arc_pts(cx, cz, r, a0, a1, y=0.0, n=26):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / float(n))
        pts.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    return pts


def arc_tube(name, cx, cz, r, a0, a1, rad, mat, y=0.0, n=26):
    return C.tube(name, arc_pts(cx, cz, r, a0, a1, y=y, n=n), [rad * 0.72, rad, rad * 0.72],
                  mat, segs=12, steps=4)


def crescent_xz(name, pos, R, mat, spin=0.0, thickness=0.24, n=48, r_ratio=0.82, d_ratio=0.24):
    """Puffy golden crescent in the XZ plane facing the camera (opening rotated by `spin`)."""
    cx, cy, cz = pos
    rr, d = r_ratio, d_ratio
    xi = (1.0 - rr * rr + d * d) / (2.0 * d)
    yi = math.sqrt(max(0.0, 1.0 - xi * xi))
    th0 = math.atan2(yi, xi)
    al0 = math.atan2(yi, xi - d)
    cs, sn = math.cos(spin), math.sin(spin)

    def rot2(x, y):
        return (x * cs - y * sn, x * sn + y * cs)

    def wp(x, y, yw):
        rxx, rzz = rot2(x, y)
        return (cx + rxx * R, cy + yw, cz + rzz * R)

    outer, inner = [], []
    for k in range(n + 1):
        th = th0 + (2.0 * PI - 2.0 * th0) * k / float(n)
        outer.append(wp(math.cos(th), math.sin(th), -thickness * 0.5))
    for k in range(n + 1):
        al = (2.0 * PI - al0) - (2.0 * PI - 2.0 * al0) * k / float(n)
        inner.append(wp(d + rr * math.cos(al), rr * math.sin(al), -thickness * 0.5))
    verts = outer + inner
    faces = []
    for k in range(n):
        a, b = k, k + 1
        c, d = (n + 1) + (n - 1 - k), (n + 1) + (n - k)
        if k == 0:
            faces.append((a, b, c))
        elif k == n - 1:
            faces.append((a, b, d))
        else:
            faces.append((a, b, c, d))
    return C.mesh_obj(name, verts, faces, mat, loc=(0.0, 0.0, 0.0), smooth=False,
                      solidify=thickness, bevel=0.055, bevel_segs=3)


# ============================================================================
#  UI asset builders
# ============================================================================
def build_music_note(fr):
    rng = random.Random(SEED + 11)
    m_head = wm("ui_note_head", "#D9564C", dark="#AE3838", light="#F58C74", edge="#7E2229",
                emission=0.22, mottle_scale=2.6, edge_fac=0.52, bump=0.10, grain=0.20)
    m_honey = wm("ui_note_stem", "#E69B33", dark="#BF7622", light="#F8C66E", edge="#96541A",
                 emission=0.23, mottle_scale=3.2, edge_fac=0.48, bump=0.10, grain=0.20)
    m_teal = wm("ui_note_arc", "#4F9E99", dark="#33787A", light="#86C7BC", edge="#235358",
                emission=0.20, mottle_scale=4.0, edge_fac=0.46, bump=0.08, grain=0.20)
    m_star = wm("ui_note_star", "#F7C74F", dark="#E0952A", light="#FFE9A2", edge="#B8741F",
                emission=0.55, mottle_scale=4.0, edge_fac=0.42, rough=0.55, spec=0.22, bump=0.06, grain=0.16)
    # ---- record-groove arcs (behind, upper-left) ----
    for i, (r, rad) in enumerate(((1.46, 0.070), (1.72, 0.058), (1.98, 0.046))):
        arc_tube("ui_note_groove_%d" % i, 0.55, -0.55, r, 96, 178, rad, m_teal, y=0.42)
    # ---- note heads (coral, plump, slanted up-right) ----
    C.ellipsoid("ui_note_head_a", (-0.62, -0.06, -0.80), (0.50, 0.25, 0.38), m_head,
                rot=(0.0, -0.36, 0.0), wobble=0.035, seed=3.7, segs=36, rings=20)
    C.ellipsoid("ui_note_head_b", (0.64, -0.09, -0.96), (0.50, 0.25, 0.38), m_head,
                rot=(0.0, -0.36, 0.0), wobble=0.035, seed=8.1, segs=36, rings=20)
    # ---- stems (honey) ----
    C.tube("ui_note_stem_a", [(-0.19, -0.04, -0.68), (-0.17, -0.02, 0.06), (-0.16, 0.00, 0.86)],
           [0.105, 0.086, 0.076], m_honey, segs=16, steps=8)
    C.tube("ui_note_stem_b", [(1.07, -0.06, -0.82), (1.09, -0.03, -0.08), (1.10, 0.00, 0.64)],
           [0.105, 0.086, 0.076], m_honey, segs=16, steps=8)
    # ---- fat rounded beam ----
    C.tube("ui_note_beam", [(-0.22, -0.03, 0.865), (0.44, -0.03, 0.765), (1.16, -0.03, 0.64)],
           [0.150, 0.185, 0.150], m_honey, segs=20, steps=10)
    # ---- gold sparkles ----
    star4("ui_note_star_a", (1.50, -0.10, 0.74), 0.27, m_star, rot=0.12)
    star4("ui_note_star_b", (-1.32, -0.10, -1.12), 0.21, m_star, rot=-0.15)
    star4("ui_note_star_c", (1.52, -0.10, -0.62), 0.15, m_star, rot=0.25)


def build_voice_mic(fr):
    rng = random.Random(SEED + 23)
    m_cap = wm("ui_mic_cap", "#D9554C", dark="#AD3737", light="#F48A72", edge="#7A2128",
               emission=0.23, mottle_scale=2.4, edge_fac=0.52, bump=0.10, grain=0.20)
    m_grille = wm("ui_mic_grille", "#FFF3D9", dark="#E6CFA6", light="#FFFBF0", edge="#C79E62",
                  emission=0.36, mottle_scale=3.4, edge_fac=0.42, bump=0.06, grain=0.18)
    m_gold = wm("ui_mic_gold", "#E8A23C", dark="#C17A26", light="#F9CE7C", edge="#98581B",
                emission=0.24, mottle_scale=2.8, edge_fac=0.48, bump=0.10, grain=0.20)
    m_teal = wm("ui_mic_wave", "#4F9E99", dark="#33787A", light="#86C7BC", edge="#235358",
                emission=0.20, mottle_scale=4.0, edge_fac=0.46, bump=0.08, grain=0.20)
    m_star = wm("ui_mic_star", "#F7C74F", dark="#E0952A", light="#FFE9A2", edge="#B8741F",
                emission=0.55, mottle_scale=4.0, edge_fac=0.42, rough=0.55, spec=0.22, bump=0.06, grain=0.16)
    # ---- teal sound waves on both sides ----
    for sgn, tag in ((-1, "L"), (1, "R")):
        for i, (r, rad) in enumerate(((0.66, 0.064), (0.92, 0.050))):
            a0, a1 = ((132, 228) if sgn < 0 else (-48, 48))
            arc_tube("ui_mic_wave_%s_%d" % (tag, i), sgn * 0.50, 0.52, r, a0, a1, rad, m_teal, y=0.34)
    # ---- plump capsule (coral) ----
    C.ellipsoid("ui_mic_capsule", (0.0, -0.02, 0.45), (0.60, 0.38, 0.84), m_cap,
                wobble=0.030, seed=5.2, segs=44, rings=26)
    # ---- cream grille bars hugging the front of the capsule ----
    for bi, z in enumerate((0.20, 0.43, 0.66, 0.89)):
        pts = []
        for x in (-0.41, -0.22, 0.0, 0.22, 0.41):
            q = 1.0 - (x / 0.60) ** 2 - ((z - 0.45) / 0.84) ** 2
            yy = -0.02 - 0.38 * math.sqrt(max(0.06, q)) - 0.018
            pts.append((x, yy, z))
        C.tube("ui_mic_bar_%d" % bi, pts, [0.034, 0.044, 0.050, 0.044, 0.034], m_grille, segs=10, steps=4)
    # ---- honey U cradle + stem + round base ----
    C.tube("ui_mic_cradle", [(-0.84, 0.06, 0.16), (-0.88, 0.06, -0.26), (-0.64, 0.06, -0.64),
                             (0.0, 0.06, -0.82), (0.64, 0.06, -0.64), (0.88, 0.06, -0.26),
                             (0.84, 0.06, 0.16)],
           [0.082, 0.090, 0.098, 0.100, 0.098, 0.090, 0.082], m_gold, segs=18, steps=8)
    C.tube("ui_mic_stem", [(0.0, 0.04, -0.80), (0.0, 0.04, -0.94), (0.0, 0.04, -1.08)],
           [0.13, 0.11, 0.13], m_gold, segs=18, steps=5)
    C.ellipsoid("ui_mic_base", (0.0, 0.02, -1.12), (0.64, 0.42, 0.19), m_gold,
                wobble=0.035, seed=2.4, segs=36, rings=18)
    # ---- sparkles ----
    star4("ui_mic_star_a", (1.14, -0.10, 1.24), 0.25, m_star, rot=0.14)
    star4("ui_mic_star_b", (-1.16, -0.10, -0.86), 0.16, m_star, rot=-0.2)


def build_deco_title(fr):
    rng = random.Random(SEED + 37)
    m_moon = wm("ui_title_moon", "#F3B03A", dark="#D6841F", light="#FFD374", edge="#A45C16",
                emission=0.26, mottle_scale=2.2, edge_fac=0.48, rough=0.60, spec=0.22, bump=0.08, grain=0.18)
    m_star = wm("ui_title_star", "#F8C74F", dark="#E0952A", light="#FFE9A2", edge="#B8741F",
                emission=0.58, mottle_scale=4.0, edge_fac=0.42, rough=0.55, spec=0.22, bump=0.06, grain=0.16)
    m_leaf = wm("ui_title_leaf", "#62A46F", dark="#3F8058", light="#96CA88", edge="#2C5A42",
                emission=0.21, mottle_scale=3.2, edge_fac=0.48, bump=0.08, grain=0.18)
    m_leaf2 = wm("ui_title_leaf2", "#90C286", dark="#64A06A", light="#BFDFA4", edge="#3F7350",
                 emission=0.22, mottle_scale=3.2, edge_fac=0.46, bump=0.08, grain=0.18)
    m_stem = wm("ui_title_stem", "#4E7F58", dark="#35604A", light="#78A87A", edge="#264A38",
                emission=0.16, mottle_scale=3.4, edge_fac=0.44, bump=0.06, grain=0.18)
    m_berry = wm("ui_title_berry", "#D9564C", dark="#AE3838", light="#F58C74", edge="#7E2229",
                 emission=0.26, mottle_scale=3.4, edge_fac=0.48, bump=0.06, grain=0.16)
    m_wing_a = wm("ui_title_wing_a", "#F3C56B", dark="#DD9C3B", light="#FFE3A0", edge="#B97A28",
                  emission=0.34, mottle_scale=3.4, edge_fac=0.46, bump=0.05, grain=0.16)
    m_wing_b = wm("ui_title_wing_b", "#EFA5AC", dark="#D57D8C", light="#FFD3D0", edge="#B35E6D",
                  emission=0.32, mottle_scale=3.4, edge_fac=0.46, bump=0.05, grain=0.16)
    m_body = wm("ui_title_body", "#4A362A", dark="#2E211B", light="#6E5544", edge="#1E1511",
                emission=0.08, mottle_scale=4.0, edge_fac=0.36, bump=0.04, grain=0.14)
    m_dot = wm("ui_title_dot", "#FFF3D9", dark="#F0DDB8", light="#FFFFFF", edge="#D9B77A",
               emission=0.42, mottle_scale=3.6, edge_fac=0.32, bump=0.04, grain=0.16)
    # ---- leaf sprig sweeping under the moon (behind) ----
    C.tube("ui_title_branch", [(-1.62, 0.20, -0.44), (-1.16, 0.20, -0.78), (-0.56, 0.20, -0.90),
                               (0.10, 0.20, -0.82), (0.56, 0.20, -0.60)],
           [0.052, 0.052, 0.048, 0.042, 0.030], m_stem, segs=12, steps=6)
    for k, (bx, bz, ang, L, mat) in enumerate((
            (-1.40, -0.60, 2.02, 0.40, m_leaf), (-1.04, -0.82, 1.06, 0.44, m_leaf2),
            (-0.66, -0.90, 2.06, 0.42, m_leaf), (-0.27, -0.88, 1.06, 0.44, m_leaf2),
            (0.14, -0.80, 0.74, 0.42, m_leaf), (0.47, -0.64, 0.40, 0.40, m_leaf2))):
        leaf_xz("ui_title_leaf_%d" % k, (bx, bz), ang, L, 0.25, mat, rng, y=0.18)
    C.ellipsoid("ui_title_berry_a", (0.68, 0.12, -0.50), (0.090, 0.085, 0.090), m_berry,
                wobble=0.07, seed=4.1, segs=20, rings=12)
    C.ellipsoid("ui_title_berry_b", (0.82, 0.12, -0.64), (0.072, 0.068, 0.072), m_berry,
                wobble=0.07, seed=6.3, segs=20, rings=12)
    # ---- golden crescent moon (thin, open to the upper right) ----
    crescent_xz("ui_title_moon", (-0.60, 0.05, 0.02), 0.90, m_moon, spin=0.55, thickness=0.26,
                n=48, r_ratio=0.82, d_ratio=0.24)
    # ---- gold stars ----
    star4("ui_title_star_a", (0.38, -0.08, 0.58), 0.31, m_star, rot=0.10)
    star4("ui_title_star_b", (0.94, -0.08, 0.02), 0.22, m_star, rot=0.24)
    star4("ui_title_star_c", (0.08, -0.08, 1.10), 0.16, m_star, rot=-0.14)
    # ---- little honey/rose butterfly (upper-right) ----
    mm = dict(wing_a=m_wing_a, wing_b=m_wing_b, body=m_body, dot=m_dot)
    C.make_butterfly("ui_title_bfly", (1.36, 0.00, 0.60), 1.26, mm, rng, rot_z=0.10)


def build_panel_paper(fr):
    rng = random.Random(SEED + 53)
    W_, H_, R_, D_ = 4.50, 3.15, 0.38, 0.16
    m_frame = wm("ui_panel_frame", "#EDCB8E", dark="#D8AC66", light="#FBE6BC", edge="#B5823F",
                 emission=0.24, mottle_scale=1.6, mottle_detail=3.0, edge_fac=0.46, edge_blend=0.40,
                 grain=0.22, bump=0.10, bump_scale=30.0, rough=0.94, spec=0.05)
    m_side = wm("ui_panel_edge", "#C9903F", dark="#A6702C", light="#E8B45F", edge="#7C4D1C",
                emission=0.22, mottle_scale=2.6, edge_fac=0.48, grain=0.20, bump=0.08)
    m_sheet = wm("ui_panel_sheet", "#FBF0D6", dark="#EFD9AE", light="#FFF8E6", edge="#D6AD6C",
                 emission=0.25, mottle_scale=1.4, mottle_detail=3.0, edge_fac=0.40, edge_blend=0.42,
                 grain=0.20, bump=0.08, bump_scale=34.0, rough=0.95, spec=0.04)
    m_sheet_edge = wm("ui_panel_sheet_edge", "#DFC08A", dark="#C09A5E", light="#F5DDB2", edge="#9C6F3A",
                      emission=0.24, mottle_scale=3.0, edge_fac=0.46, grain=0.18, bump=0.06)
    m_gold = wm("ui_panel_gold", "#D09A3C", dark="#AE7824", light="#F2C96E", edge="#85521A",
                emission=0.30, mottle_scale=3.0, edge_fac=0.44, rough=0.58, spec=0.26, bump=0.05, grain=0.14)
    m_leaf = wm("ui_panel_leaf", "#5F9E63", dark="#417E52", light="#93C884", edge="#2E5C3E",
                emission=0.23, mottle_scale=3.6, edge_fac=0.48, bump=0.06, grain=0.16)
    m_leaf2 = wm("ui_panel_leaf2", "#8CC07F", dark="#64A064", light="#C0DFA0", edge="#467950",
                 emission=0.24, mottle_scale=3.6, edge_fac=0.46, bump=0.06, grain=0.16)
    m_berry = wm("ui_panel_berry", "#DD4F45", dark="#B03434", light="#F78970", edge="#7E2229",
                 emission=0.30, mottle_scale=4.0, edge_fac=0.48, bump=0.05, grain=0.14)
    rotx = (math.radians(90.0), 0.0, 0.0)
    # outer card + raised inner paper sheet
    C.make_slab("ui_panel_card", W_, H_, D_, R_, m_frame, m_side, loc=(0.0, 0.0, 0.0), rot=rotx,
                bevel=0.075, bevel_segs=4, n=12)
    C.make_slab("ui_panel_sheet", W_ - 0.24, H_ - 0.24, 0.055, R_ - 0.08, m_sheet, m_sheet_edge,
                loc=(0.0, -0.105, 0.0), rot=rotx, bevel=0.045, bevel_segs=3, n=12)
    # thin gold border line on the sheet
    bw, bh, br = W_ - 0.80, H_ - 0.80, 0.27
    outline = C.round_rect_outline(bw, bh, br, 10)
    pts = [(x, -0.146, z) for (x, z) in outline]
    C.curve_obj("ui_panel_border", pts, 0.034, m_gold, cyclic=True, resolution=2)
    # corner sprigs (small leaves + coral berry, pointing inward)
    for tag, sx, sz in (("tr", 1, 1), ("tl", -1, 1), ("bl", -1, -1), ("br", 1, -1)):
        base = (sx * 1.68, sz * 1.00)
        c = math.atan2(-sz, -sx)
        for k, (da, L, mat) in enumerate(((-0.64, 0.34, m_leaf2), (0.0, 0.46, m_leaf), (0.64, 0.34, m_leaf2))):
            ang = c + da
            bx = base[0] - 0.07 * math.cos(c)
            bz = base[1] - 0.07 * math.sin(c)
            leaf_xz("ui_panel_%s_leaf%d" % (tag, k), (bx, bz), ang, L, 0.24, mat, rng, y=-0.158)
        C.ellipsoid("ui_panel_%s_berry" % tag, (base[0] - 0.07 * math.cos(c), -0.166, base[1] - 0.07 * math.sin(c)),
                    (0.085, 0.062, 0.085), m_berry, wobble=0.06, seed=rng.uniform(0, 20), segs=18, rings=10)


def build_loading_mushroom(fr):
    rng = random.Random(SEED + 71)
    m_cap = wm("ui_mush_cap", "#D4524A", dark="#A83836", light="#EE7C66", edge="#7E2428",
               emission=0.25, mottle_scale=2.6, edge_fac=0.50, bump=0.10, grain=0.20)
    m_stem = wm("ui_mush_stem", "#F8E8C8", dark="#D9BD8C", light="#FFF9EC", edge="#BC9258",
                emission=0.34, mottle_scale=2.4, edge_fac=0.46, bump=0.10, grain=0.22)
    m_spot = wm("ui_mush_spot", "#FFF7E6", dark="#F0DDB8", light="#FFFFFF", edge="#D9B77A",
                emission=0.44, mottle_scale=3.4, edge_fac=0.34, bump=0.05, grain=0.20)
    m_leaf = wm("ui_mush_leaf", "#6BAE70", dark="#4A8C5C", light="#9FD28C", edge="#346444",
                emission=0.24, mottle_scale=3.6, edge_fac=0.46, bump=0.06, grain=0.16)
    m_leaf2 = wm("ui_mush_leaf2", "#96CB86", dark="#6EAA6C", light="#C8E5A8", edge="#4A7D54",
                 emission=0.25, mottle_scale=3.6, edge_fac=0.44, bump=0.06, grain=0.16)
    m_berry = wm("ui_mush_berry", "#DD4F45", dark="#B03434", light="#F78970", edge="#7E2229",
                 emission=0.30, mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.14)
    m_star = wm("ui_mush_star", "#F8C74F", dark="#E0952A", light="#FFE9A2", edge="#B8741F",
                emission=0.58, mottle_scale=4.0, edge_fac=0.42, rough=0.55, spec=0.22, bump=0.06, grain=0.16)
    m_fire = C.emission_mat("ui_mush_fire", "#FFC24A", 1.9)
    # ---- grass / leaves at the foot (behind the stem) ----
    for k, (bx, bz, ang, L, Wd, mat, yy) in enumerate((
            (-0.56, -0.97, 2.96, 0.36, 0.24, m_leaf2, 0.10), (-0.28, -0.99, 2.48, 0.44, 0.26, m_leaf, 0.08),
            (0.26, -0.99, 0.62, 0.46, 0.26, m_leaf, 0.08), (0.55, -0.97, 0.20, 0.38, 0.24, m_leaf2, 0.10))):
        leaf_xz("ui_mush_grass_%d" % k, (bx, bz), ang, L, Wd, mat, rng, y=yy)
    C.ellipsoid("ui_mush_berry_l", (-0.80, 0.06, -0.86), (0.082, 0.078, 0.082), m_berry,
                wobble=0.07, seed=4.4, segs=20, rings=12)
    C.ellipsoid("ui_mush_berry_r", (0.82, 0.06, -0.84), (0.070, 0.066, 0.070), m_berry,
                wobble=0.07, seed=7.9, segs=20, rings=12)
    # ---- the little mushroom ----
    mm = dict(stem=m_stem, cap=m_cap, spot=m_spot)
    C.make_mushroom("ui_mush", (0.0, 0.0, -0.96), 1.22, 0.88, mm, rng, tilt=(0.02, 0.0), n_spots=7,
                    stem_ratio=0.34, cap_tilt=(0.04, 0.0), spot_size=(0.19, 0.28), skirt=True, stem_lean=0.02)
    # ---- gold sparkles + fireflies (loading = drifting glow) ----
    star4("ui_mush_star_a", (1.02, -0.10, 0.72), 0.23, m_star, rot=0.12)
    star4("ui_mush_star_b", (-1.12, -0.10, 0.62), 0.17, m_star, rot=-0.16)
    star4("ui_mush_star_c", (0.90, -0.10, -0.52), 0.14, m_star, rot=0.22)
    for k, (x, z, r) in enumerate(((-0.90, 0.98, 0.080), (-1.18, 0.70, 0.066), (-1.34, 0.36, 0.052),
                                   (1.10, 0.30, 0.062), (1.16, -0.16, 0.052))):
        C.make_firefly("ui_mush_fire_%d" % k, (x, -0.06, z), r, m_fire)


BUILDERS = {
    "music_note": build_music_note,
    "voice_mic": build_voice_mic,
    "deco_title": build_deco_title,
    "panel_paper": build_panel_paper,
    "loading_mushroom": build_loading_mushroom,
}


# ============================================================================
#  Lighting (same warm day rig as the G2 icons) + scene assembly
# ============================================================================
def ui_lights(k=1.0):
    C.set_world("#FFF4E6", 0.48)
    C.area_light("key_sun", (4.4, -5.0, 8.4), (0.0, 0.0, 0.2), 470 * k, "#FFF1DE", size=7.5)
    C.area_light("fill_soft", (-5.6, -4.8, 5.5), (0.0, 0.0, 0.2), 175 * k, "#FFF8EE", size=8.5)
    C.area_light("top_air", (0.2, -1.2, 10.2), (0.0, 0.0, 0.1), 120 * k, "#FFF4E8", size=8.0)
    C.area_light("rim_back", (-1.6, 5.2, 6.8), (0.0, 0.2, 0.4), 170 * k, "#FFE8C4", size=7.0)


def build_scene(subject, fr, res, samples):
    C.purge_scene()
    C.TIME = "day"
    C.NIGHT = False
    C.MATS = {}
    C.RNG = None
    C.configure_render(res=res[0], samples=samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    C.apply_camera(fr)
    ui_lights(1.0)
    BUILDERS[subject](fr)
    bpy.context.view_layer.update()


# ============================================================================
#  Autofit / run / post
# ============================================================================
def autofit(subject, cam, res=(256, 256), samples=10):
    C.purge_scene()
    C.TIME = "day"
    C.NIGHT = False
    C.MATS = {}
    C.configure_render(res=res[0], samples=samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    C.apply_camera(cam)
    ui_lights(1.0)
    BUILDERS[subject](cam)
    bpy.context.view_layer.update()
    p = os.path.join(PREVIEW, "_fit_%s.png" % subject)
    sc.render.filepath = p
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    bb = C.measure_bbox(p, 0.03)
    W, H = res
    x0, y0, x1, y1 = bb
    wpp = cam["ortho"] / float(W)
    q = Quaternion(cam["quat"])
    right = q @ Vector((1, 0, 0))
    up = q @ Vector((0, 1, 0))
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    loc = Vector(cam["loc"])
    loc += right * ((cx - W / 2.0) * wpp) + up * ((cy - H / 2.0) * wpp)
    tw, th = TARGET[subject]
    new_ortho = max(cam["ortho"] * ((x1 - x0) / float(W)) / tw, cam["ortho"] * ((y1 - y0) / float(H)) / th)
    fr2 = dict(cam)
    fr2["loc"] = list(loc)
    fr2["ortho"] = float(new_ortho)
    fr2["fit_bbox"] = list(bb)
    log("AUTOFIT %s bbox=%s ortho=%.3f loc=%s (%.1fs)" % (
        subject, bb, fr2["ortho"], [round(x, 3) for x in fr2["loc"]], time.time() - t0))
    return fr2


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


def run_post(raw, out, check_dir=None):
    cmd = [C.VENV_PY, os.path.abspath(__file__), "--post-only", "--in", raw, "--out", out, "--time", "day"]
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
    st = C.postprocess(d["in"], d["out"], POST_SUBJECT, d.get("time", "day"), seed=SEED, check_dir=d.get("check-dir"))
    print("POST_STATS " + json.dumps(st, ensure_ascii=False), flush=True)


def run_one(subject, tm, fr, args, timings, details):
    asset = ASSET[subject]
    res = CANVAS[subject]
    if args.preview:
        raw = os.path.join(PREVIEW, "_raw_%s%s.png" % (asset, args.tag))
        out = os.path.join(PREVIEW, "%s%s.png" % (asset, args.tag))
        blend = None
        chk = None
    else:
        raw = os.path.join(RAW_DIR, "raw_%s.png" % asset)
        out = os.path.join(FINAL_DIR, "%s.png" % asset)
        blend = os.path.join(BLEND_DIR, "g2_%s.blend" % asset)
        chk = CHECK_DIR
    for d in (os.path.dirname(raw), os.path.dirname(out)):
        os.makedirs(d, exist_ok=True)
    if blend:
        os.makedirs(os.path.dirname(blend), exist_ok=True)
    t_build = time.time()
    build_scene(subject, fr, res, args.samples)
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
        sc.render.resolution_x = res[0]
        sc.render.resolution_y = res[1]
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t0
    log("RENDER_SECONDS %s %.2f" % (asset, render_s))
    post_s = 0.0
    stats = None
    if args.no_post:
        shutil.copyfile(raw, out)
    else:
        t1 = time.time()
        stats, _plog = run_post(raw, out, check_dir=chk)
        post_s = time.time() - t1
        log("POST_SECONDS %s %.2f" % (asset, post_s))
        if stats:
            log("WC_STATS " + json.dumps(stats, ensure_ascii=False))
    total = render_s + post_s
    key = asset
    if args.preview:
        log("PREVIEW_READY %s total=%.1fs res=%dx%d" % (out, total, res[0], res[1]))
        return
    timings[key] = round(total, 1)
    details[key] = {
        "render_seconds": round(render_s, 2), "post_seconds": round(post_s, 2), "build_seconds": round(build_s, 2),
        "total_seconds": round(total, 2), "resolution": [res[0], res[1]], "samples": args.samples,
        "engine": "CYCLES", "device": "CPU", "threads": THREADS, "raw": raw, "output": out, "blend": blend,
        "stats": stats,
    }
    merge_json(os.path.join(WORK, "timings.json"), {key: round(total, 1)})
    merge_json(os.path.join(WORK, "timings_detail.json"), {key: details[key]})
    log("UI_DONE %s render=%.2fs post=%.2fs total=%.2fs" % (key, render_s, post_s, total))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="style_c_g2_ui.py")
    ap.add_argument("--subjects", default=",".join(SUBJECTS))
    ap.add_argument("--samples", type=int, default=56)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--no-blend", action="store_true")
    ap.add_argument("--no-post", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--selfcheck", action="store_true")
    return ap.parse_args(argv)


def blender_main():
    args = parse_args()
    for d in (WORK, PREVIEW, RAW_DIR, CHECK_DIR, FINAL_DIR, BLEND_DIR, SIZES_DIR):
        os.makedirs(d, exist_ok=True)
    subjects = [s.strip() for s in args.subjects.split(",") if s.strip()]
    log("G2UI_START subjects=%s samples=%d preview=%s seed=%d threads=%d" % (
        subjects, args.samples, args.preview, SEED, THREADS))
    timings, details = {}, {}
    frames = load_frames()
    for subject in subjects:
        cam = frames.get(subject) or make_frame(subject)
        if args.refit or subject not in frames or args.preview or True:
            cam = autofit(subject, cam)
            frames[subject] = cam
            save_frames(frames)
        run_one(subject, "day", frames[subject], args, timings, details)
    log("G2UI_ALL_DONE")


# ============================================================================
#  Self-check + downsampled sizes + 24/32/48/64 contact sheets (venv python)
# ============================================================================
def selfcheck():
    import numpy as np
    from PIL import Image, ImageDraw

    items = [ASSET[s] for s in SUBJECTS]
    qa = {}
    ok = True
    for n in items:
        p = os.path.join(FINAL_DIR, n + ".png")
        if not os.path.exists(p):
            qa[n] = {"exists": False}
            ok = False
            continue
        im = Image.open(p)
        arr = np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0
        H, W = arr.shape[:2]
        A = arr[..., 3]
        ys, xs = np.where(A > 0.02)
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        corners = [float(A[0, 0]), float(A[0, W - 1]), float(A[H - 1, 0]), float(A[H - 1, W - 1])]
        d = {
            "file": p, "size": [W, H], "mode": im.mode,
            "bbox": [x0, y0, x1 + 1, y1 + 1],
            "fill_w": round((x1 - x0 + 1) / float(W), 4), "fill_h": round((y1 - y0 + 1) / float(H), 4),
            "margin_left": round(x0 / float(W), 4), "margin_right": round((W - 1 - x1) / float(W), 4),
            "margin_top": round(y0 / float(H), 4), "margin_bottom": round((H - 1 - y1) / float(H), 4),
            "alpha_cover": round(float((A > 0.02).mean()), 4),
            "corner_alpha": [round(c, 4) for c in corners],
            "has_alpha": bool((A < 0.02).any() and (A > 0.98).any()),
        }
        inside = A > 0.5
        if inside.any():
            lum = arr[..., :3][inside] @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
            d["mean_lum_inside"] = round(float(lum.mean()), 3)
            d["p05_lum_inside"] = round(float(np.percentile(lum, 5)), 3)
            d["p95_lum_inside"] = round(float(np.percentile(lum, 95)), 3)
        qa[n] = d
        # downsampled sizes: 128 and 64 on the long edge
        for sz in (128, 64):
            w2 = sz
            h2 = int(round(sz * H / float(W)))
            im2 = im.convert("RGBA").resize((w2, h2), Image.LANCZOS)
            sp = os.path.join(SIZES_DIR, "%s_%d.png" % (n, sz))
            os.makedirs(SIZES_DIR, exist_ok=True)
            im2.save(sp)
            a2 = np.asarray(im2).astype(np.float32)[..., 3] / 255.0
            d["size_%d" % sz] = {"file": sp, "size": [w2, h2], "alpha_cover": round(float((a2 > 0.02).mean()), 4),
                                 "opaque_cover": round(float((a2 > 0.9).mean()), 4)}
        log("QA %s fill=%.3fx%.3f margins L%.3f R%.3f T%.3f B%.3f corners=%s" % (
            n, d["fill_w"], d["fill_h"], d["margin_left"], d["margin_right"], d["margin_top"], d["margin_bottom"],
            d["corner_alpha"]))

    json.dump(qa, open(os.path.join(WORK, "qa.json"), "w"), indent=1, ensure_ascii=False)

    # ---- contact sheets: 64 / 48 / 32 / 24 px on cream & navy ----
    sizes = [64, 48, 32, 24]
    pad = 22
    label_h = 20
    for bgname, bg in (("cream", (253, 246, 228)), ("navy", (27, 23, 54))):
        # per row: each item scaled to `size` on its long edge
        col_ws = []
        for n in items:
            im = Image.open(os.path.join(FINAL_DIR, n + ".png")).convert("RGBA")
            col_ws.append(max(size * (im.width / float(max(im.size))) for size in sizes))
        row_ws = []
        for size in sizes:
            ws = []
            for n in items:
                im = Image.open(os.path.join(FINAL_DIR, n + ".png")).convert("RGBA")
                s = size / float(max(im.size))
                ws.append(max(1, int(round(im.width * s))))
            row_ws.append(ws)
        Wc = pad * 2 + max(sum(w) + 16 * (len(items) - 1) for w in row_ws)
        Hc = pad * 2 + sum(size + label_h + 16 for size in sizes) + 34
        sheet = Image.new("RGBA", (Wc, Hc), bg + (255,))
        dr = ImageDraw.Draw(sheet)
        fg = (74, 54, 42, 255) if bgname == "cream" else (240, 232, 214, 255)
        dr.text((pad, 8), "G2 Batch3 UI  |  %s  |  sizes 64 / 48 / 32 / 24 px" % bgname, fill=fg)
        y = pad + 26
        for size, ws in zip(sizes, row_ws):
            x = pad
            for n, w in zip(items, ws):
                im = Image.open(os.path.join(FINAL_DIR, n + ".png")).convert("RGBA")
                s = size / float(max(im.size))
                im2 = im.resize((w, max(1, int(round(im.height * s)))), Image.LANCZOS)
                sheet.alpha_composite(im2, (x, y + (size - im2.height) // 2))
                x += w + 16
            dr.text((pad, y + size + 3), "%dpx" % size, fill=fg)
            y += size + label_h + 16
        outp = os.path.join(PREVIEW, "contact_24_32_48_64_on_%s.png" % bgname)
        sheet.convert("RGB").save(outp)
        log("SHEET %s" % outp)

    # ---- 256 showcase sheets on cream & navy ----
    for bgname, bg in (("cream", (253, 246, 228)), ("navy", (27, 23, 54))):
        ims = [Image.open(os.path.join(FINAL_DIR, n + ".png")).convert("RGBA") for n in items]
        thumbs = []
        for im in ims:
            s = 256 / float(max(im.size))
            thumbs.append(im.resize((max(1, int(round(im.width * s))), max(1, int(round(im.height * s)))), Image.LANCZOS))
        gap = 14
        Wc = sum(t.width for t in thumbs) + gap * (len(thumbs) + 1)
        Hc = 256 + gap * 2
        sheet = Image.new("RGBA", (Wc, Hc), bg + (255,))
        x = gap
        for t in thumbs:
            sheet.alpha_composite(t, (x, gap + (256 - t.height) // 2))
            x += t.width + gap
        outp = os.path.join(PREVIEW, "contact_all_256_on_%s.png" % bgname)
        sheet.convert("RGB").save(outp)
        log("SHEET %s" % outp)

    # ---- size files QA ----
    for n in items:
        for sz in (128, 64):
            p = os.path.join(SIZES_DIR, "%s_%d.png" % (n, sz))
            im = Image.open(p)
            assert im.mode == "RGBA", (p, im.mode)
    log("SELFCHECK_OK=%s" % ok)
    return qa


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        selfcheck()
    elif "--post-only" in sys.argv:
        post_only()
    elif HAS_BPY:
        blender_main()
    else:
        print("Run with Blender (bpy) or --selfcheck / --post-only with venv python")
