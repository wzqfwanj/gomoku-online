#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_g2_mono_d1.py -- G2 Batch2 D1 (Monopoly elements, Style C watercolor 3D, warm neutral light, no text).

Deliverables (all under /root/game-art/out/final/c_watercolor/monopoly/):
  mono_icon_{go,jail,free,gotojail,chance,tax}.png   512x512 RGBA transparent (badge + chunky 3D object)
  mono_dice_{day,night}.png                           768x512 RGBA transparent (3x2 grid, row-major pips 1,2,3 / 4,5,6)
  mono_token_{black,white}.png                        512x512 RGBA transparent (moss fox / cream-rose bunny clay tokens)
  mono_house.png / mono_hotel.png                     256x256 RGBA transparent (red-roof warm-window cottages/inn)
Downsamples (out/final/c_watercolor/sizes/monopoly/):
  mono_dice_{day,night}_384x256.png, mono_token_{black,white}_160.png, mono_house_64.png, mono_hotel_64.png,
  mono_icon_*_128.png (bonus convenience)
Other: out/blend/g2_mono_*.blend, work/g2_mono_d1/{raw,preview,preview/contact_*.png,selfcheck.json,timings*.json}
Panel: QA contact sheets + automated pip-count check + margins/alpha/RGBA check.

Usage:
  # 1st run: fit cameras (low-res 320 pass) + previews into work/g2_mono_d1/preview/
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_mono_d1.py -- \
      --assets all --preview --refit --samples 16
  # final: 512/768x512 60spp + post + blend + sizes + selfcheck
  /opt/blender-4.5.17/blender -b --factory-startup --python /root/game-art/blender/style_c_g2_mono_d1.py -- \
      --assets all --samples 60
  # QA only (venv python)
  /home/ai_infra/venv/bin/python /root/game-art/blender/style_c_g2_mono_d1.py --selfcheck
Cycles CPU threads=8 only, fixed seed, no GPU, no apt. Reuses style_c_watercolor.py helpers (C.wc_mat / make_slab /
ellipsoid / lathe / tube / curve_obj / mesh_obj / emission_mat / configure_render / apply_camera / area_light /
set_world / measure_bbox / refine_framing / postprocess 'gomoku_icon' low-texture config).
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
WORK = os.path.join(ROOT, "work/g2_mono_d1")
PREVIEW = os.path.join(WORK, "preview")
RAW = os.path.join(WORK, "raw")
FINAL = os.path.join(ROOT, "out/final/c_watercolor/monopoly")
SIZES = os.path.join(ROOT, "out/final/c_watercolor/sizes/monopoly")
BLEND = os.path.join(ROOT, "out/blend")
THREADS = 8
SEED = 20261218
POST_SUBJECT = "gomoku_icon"
FRAMES_JSON = os.path.join(WORK, "frames.json")

sys.path.insert(0, os.path.join(ROOT, "blender"))
import style_c_watercolor as C

try:
    import bpy
    from mathutils import Vector
    from mathutils import noise as mnoise
    HAS_BPY = True
except Exception:
    HAS_BPY = False

PI = math.pi
ICON_NAMES = ["go", "jail", "free", "gotojail", "chance", "tax"]

ASSETS = {}
for _n in ICON_NAMES:
    ASSETS["mono_icon_%s" % _n] = dict(kind="icon", sub=_n, res=(512, 512), out="mono_icon_%s.png" % _n,
                                       blend="g2_mono_icon_%s.blend" % _n, lk=0.80, ptime="day", prev=(384, 384))
ASSETS["mono_dice_day"] = dict(kind="dice", sub="day", res=(768, 512), out="mono_dice_day.png",
                               blend="g2_mono_dice_day.blend", lk=0.84, ptime="day", prev=(768, 512), night=False)
ASSETS["mono_dice_night"] = dict(kind="dice", sub="night", res=(768, 512), out="mono_dice_night.png",
                                 blend="g2_mono_dice_night.blend", lk=0.92, ptime="night", prev=(768, 512), night=True)
ASSETS["mono_token_black"] = dict(kind="token", sub="black", res=(512, 512), out="mono_token_black.png",
                                  blend="g2_mono_token_black.blend", lk=0.80, ptime="day", prev=(256, 256))
ASSETS["mono_token_white"] = dict(kind="token", sub="white", res=(512, 512), out="mono_token_white.png",
                                  blend="g2_mono_token_white.blend", lk=0.80, ptime="day", prev=(256, 256))
ASSETS["mono_house"] = dict(kind="building", sub="house", res=(512, 512), out="mono_house.png",
                            blend="g2_mono_house.blend", lk=1.0, ptime="day", prev=(320, 320), final=(256, 256), ds=64)
ASSETS["mono_hotel"] = dict(kind="building", sub="hotel", res=(512, 512), out="mono_hotel.png",
                            blend="g2_mono_hotel.blend", lk=1.0, ptime="day", prev=(320, 320), final=(256, 256), ds=64)
ALL_KEYS = list(ASSETS.keys())

FRAME_SPEC = {
    "icon": dict(offset=(0.10, -1.0, 1.55), dist=12.0, target=(0.0, 0.0, 0.38), ortho=4.90),
    "token": dict(offset=(0.05, -1.0, 3.05), dist=13.0, target=(0.0, 0.0, 0.21), ortho=4.92),
    "dice": dict(offset=(0.05, -1.0, 3.10), dist=14.0, target=(0.0, 0.0, 0.78), ortho=8.40),
    "house": dict(offset=(0.10, -1.0, 1.60), dist=12.0, target=(0.0, 0.0, 0.70), ortho=5.60),
    "hotel": dict(offset=(0.10, -1.0, 1.60), dist=12.0, target=(0.0, 0.0, 1.05), ortho=6.30),
}
DICE_PATTERNS = {
    1: [(0.0, 0.0)],
    2: [(-1.0, 1.0), (1.0, -1.0)],
    3: [(-1.0, 1.0), (0.0, 0.0), (1.0, -1.0)],
    4: [(-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)],
    5: [(-1.0, -1.0), (1.0, -1.0), (0.0, 0.0), (-1.0, 1.0), (1.0, 1.0)],
    6: [(-1.0, -1.0), (1.0, -1.0), (-1.0, 0.0), (1.0, 0.0), (-1.0, 1.0), (1.0, 1.0)],
}
DICE_ORDER = [1, 2, 3, 4, 5, 6]
DICE_FRONT = {1: 6, 2: 5, 3: 4, 4: 3, 5: 2, 6: 1}   # top face -> front face (opposite faces sum to 7)


def log(*a):
    print(*a, flush=True)


def W(name, base, dark, light, edge, **kw):
    return C.wc_mat(name, base, dark, light, edge, **kw)


# ============================================================================
#  camera / lights
# ============================================================================
def make_frame(kind):
    sp = FRAME_SPEC[kind]
    off = Vector(sp["offset"]).normalized()
    target = Vector(sp["target"])
    loc = target + off * sp["dist"]
    q = (-off).to_track_quat("-Z", "Y")
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=sp["ortho"], dist=sp["dist"],
                target=list(target), offset=list(sp["offset"]), kind=kind)


def lights_neutral(night=False, k=1.0):
    if not night:
        C.set_world("#FFF4E6", 0.50)
        C.area_light("key_sun", (4.2, -5.0, 8.2), (0.0, 0.0, 0.6), 470 * k, "#FFF1DE", size=7.5)
        C.area_light("fill_soft", (-5.4, -4.8, 5.6), (0.0, 0.0, 0.6), 180 * k, "#FFF8EE", size=8.5)
        C.area_light("top_air", (0.2, -1.0, 10.2), (0.0, 0.0, 0.5), 120 * k, "#FFF4E8", size=8.0)
        C.area_light("rim_back", (-1.6, 5.2, 6.8), (0.0, 0.2, 0.8), 160 * k, "#FFE8C4", size=7.0)
    else:
        C.set_world("#39366F", 0.70)
        C.area_light("key_moon", (-4.6, -4.8, 8.4), (0.0, 0.0, 0.5), 820 * k, "#B8C8FF", size=7.5)
        C.area_light("fill_dusk", (5.2, -4.6, 5.4), (0.0, 0.0, 0.5), 245 * k, "#A79BFF", size=8.5)
        C.area_light("rim_gold", (1.6, 5.2, 6.8), (0.0, 0.0, 0.8), 390 * k, "#F6C77A", size=7.0)
        C.area_light("top_air", (0.0, -1.2, 10.2), (0.0, 0.0, 0.5), 115 * k, "#A0ACFF", size=8.0)


def setup_scene(cam, res, samples, night=False, lk=1.0):
    C.purge_scene()
    C.TIME = "night" if night else "day"
    C.NIGHT = bool(night)
    C.MATS = {}
    C.RNG = None
    C.configure_render(res=max(res), samples=samples, threads=THREADS)
    sc = bpy.context.scene
    sc.render.resolution_x = int(res[0])
    sc.render.resolution_y = int(res[1])
    sc.render.resolution_percentage = 100
    C.apply_camera(cam)
    lights_neutral(night, lk)
    return sc


# ============================================================================
#  shared geometry helpers
# ============================================================================
def gable_roof(tag, parent, RX, RYF, RYB, zR, zE, th, mat, bevel=0.052, bevel_segs=3):
    """Two thick pitched roof slabs flanking an open gable; front flush at RYF, back at RYB."""
    for side in (-1.0, 1.0):
        if side > 0:
            prof = [(0.0, zR - th), (RX, zE - th), (RX, zE), (0.0, zR)]
        else:
            prof = [(-RX, zE - th), (0.0, zR - th), (0.0, zR), (-RX, zE)]
        nn = len(prof)
        verts = [(x, RYF, z) for x, z in prof] + [(x, RYB, z) for x, z in prof]
        faces = [tuple(range(nn)), tuple(reversed(range(nn, 2 * nn)))]
        for i in range(nn):
            j = (i + 1) % nn
            faces.append((i, nn + i, nn + j, j))
        C.mesh_obj("%s_%s" % (tag, "L" if side < 0 else "R"), verts, faces, mat, parent=parent, smooth=True,
                   bevel=bevel, bevel_segs=bevel_segs, weighted=True)


def window_unit(parent, tag, x, z, w, h, y_wall, frame_m, frame_side_m, glass_m, mull_m, glint_m, rng,
                mullions=True, glint=True):
    fw = w + 0.20
    fh = h + 0.20
    C.make_slab(tag + "_frame", fw, fh, 0.10, min(fw, fh) * 0.21, frame_m, frame_side_m,
                loc=(x, y_wall - 0.012, z), rot=(PI / 2.0, 0.0, 0.0), parent=parent, bevel=0.028, bevel_segs=3,
                n=8, wobble=0.004, rng=rng)
    C.make_slab(tag + "_glass", w, h, 0.07, min(w, h) * 0.16, glass_m, glass_m,
                loc=(x, y_wall - 0.055, z), rot=(PI / 2.0, 0.0, 0.0), parent=parent, bevel=0.022, bevel_segs=3,
                n=8, wobble=0.003, rng=rng)
    yg = y_wall - 0.094
    if mullions:
        pts = C.wobble_line((x, yg, z - h * 0.46), (x, yg, z + h * 0.46), amp=0.006, n=8, seed=11.0 + abs(x))
        C.curve_obj(tag + "_mv", pts, 0.026, mull_m, parent=parent, resolution=2)
        pts = C.wobble_line((x - w * 0.46, yg, z), (x + w * 0.46, yg, z), amp=0.006, n=8, seed=21.0 + abs(x))
        C.curve_obj(tag + "_mh", pts, 0.026, mull_m, parent=parent, resolution=2)
    if glint:
        C.ellipsoid(tag + "_gl1", (x - w * 0.18, yg - 0.004, z + h * 0.20), (w * 0.16, 0.012, h * 0.06), glint_m,
                    rot=(0.0, 0.62, 0.0), segs=16, rings=8, parent=parent)
        C.ellipsoid(tag + "_gl2", (x - w * 0.25, yg - 0.004, z + h * 0.07), (w * 0.09, 0.012, h * 0.034), glint_m,
                    rot=(0.0, 0.62, 0.0), segs=16, rings=8, parent=parent)


def door_unit(parent, tag, x, z, w, h, y_wall, frame_m, frame_side_m, door_m, glass_m, gold_m, rng,
              porthole=True, knob=True):
    C.make_slab(tag + "_frame", w + 0.16, h + 0.14, 0.07, (w + 0.16) * 0.32, frame_m, frame_side_m,
                loc=(x, y_wall - 0.008, z), rot=(PI / 2.0, 0.0, 0.0), parent=parent, bevel=0.024, bevel_segs=3,
                n=8, wobble=0.004, rng=rng)
    C.make_slab(tag + "_door", w, h, 0.08, w * 0.36, door_m, door_m,
                loc=(x, y_wall - 0.026, z), rot=(PI / 2.0, 0.0, 0.0), parent=parent, bevel=0.024, bevel_segs=3,
                n=8, wobble=0.004, rng=rng)
    yd = y_wall - 0.070
    if porthole:
        C.ellipsoid(tag + "_port", (x, yd, z + h * 0.18), (w * 0.19, 0.028, w * 0.19), glass_m, segs=20, rings=10,
                    parent=parent)
    if knob:
        C.ellipsoid(tag + "_knob", (x + w * 0.30, yd - 0.006, z - h * 0.06), (w * 0.085, 0.045, w * 0.085), gold_m,
                    segs=16, rings=10, parent=parent)


def smoke_puffs(tag, parent, base, mat, sizes, offsets, seed=5.0):
    for k, (sz, off) in enumerate(zip(sizes, offsets)):
        C.ellipsoid("%s_%d" % (tag, k), (base[0] + off[0], base[1] + off[1], base[2] + off[2]), sz, mat,
                    wobble=0.10, seed=seed + k * 2.3, subsurf=1, segs=26, rings=16, parent=parent)


def grass_tuft(tag, parent, x, y, z, sc, m_leaf, m_leaf2, rng, angs=(-0.35, 0.05, 0.40), lens=(0.28, 0.34, 0.26)):
    for j, (ang, ll) in enumerate(zip(angs, lens)):
        C.ellipsoid("%s_%d" % (tag, j), (x + 0.09 * math.sin(ang) * sc, y + 0.03 * j, z + ll * sc * 0.36),
                    (0.075 * sc, 0.048 * sc, ll * 0.62 * sc), m_leaf if j != 1 else m_leaf2, rot=(0.0, ang * 0.7, ang * 0.8),
                    wobble=0.10, seed=rng.uniform(0, 20), segs=16, rings=8, parent=parent)


# ============================================================================
#  ICONS: 6 rounded badges + chunky 3D objects
# ============================================================================
BADGE_PAL = {
    "go": dict(frame=("#D99B5C", "#B9763F", "#EDB879", "#96582E"), frame_d=("#B9763F", "#96582E", "#D99B5C", "#7A4524"),
               face=("#F7E6C4", "#E4CDA2", "#FCF1D8", "#C2A070"), face_d=("#E4CDA2", "#CDB286", "#F7E6C4", "#B29262"),
               accent=("#D98A3A", "#BE6E2C", "#F4B26A", "#9C5A22")),
    "jail": dict(frame=("#6E86B0", "#506A96", "#93AAD0", "#3C5280"), frame_d=("#506A96", "#3C5280", "#6E86B0", "#2E4268"),
                 face=("#BFD1E8", "#A4BBD9", "#DDE9F6", "#859CBE"), face_d=("#A4BBD9", "#8AA3C6", "#BFD1E8", "#7890B4"),
                 accent=("#5B78A8", "#44608C", "#8AA6D0", "#344C74")),
    "free": dict(frame=("#5E9C86", "#457E6C", "#86BFA8", "#326457"), frame_d=("#457E6C", "#326457", "#5E9C86", "#275248"),
                 face=("#CBE6D1", "#AECFB8", "#E2F2E5", "#8BB49E"), face_d=("#AECFB8", "#93BCA6", "#CBE6D1", "#7CA48E"),
                 accent=("#4E8F7A", "#3A7262", "#7FBEA6", "#2A5A4E")),
    "gotojail": dict(frame=("#5C6FA8", "#43558A", "#8194C8", "#2F3F70"), frame_d=("#43558A", "#2F3F70", "#5C6FA8", "#24325C"),
                     face=("#BAC3E4", "#9FABD3", "#DCE1F3", "#808CB8"), face_d=("#9FABD3", "#8794C0", "#BAC3E4", "#7480AC"),
                     accent=("#E2A93B", "#C08A2E", "#F6D07A", "#9A6E24")),
    "chance": dict(frame=("#6E55A6", "#523D84", "#8F76C4", "#3C2C68"), frame_d=("#523D84", "#3C2C68", "#6E55A6", "#2E2054"),
                   face=("#CFBCEA", "#B49FD6", "#E6DBF5", "#927ABE"), face_d=("#B49FD6", "#9A86C6", "#CFBCEA", "#8874B4"),
                   accent=("#E2A93B", "#C08A2E", "#F6D07A", "#9A6E24")),
    "tax": dict(frame=("#C47764", "#9F5A4C", "#E09A84", "#7E4038"), frame_d=("#9F5A4C", "#7E4038", "#C47764", "#66302A"),
                face=("#F6DCC2", "#E7C4A4", "#FDEEDD", "#C79F80"), face_d=("#E7C4A4", "#D6B08E", "#F6DCC2", "#BE9878"),
                accent=("#C98A3A", "#A86E2C", "#E9B46A", "#865424")),
}

OBJ_BUILDERS = {}


def obj_builder(name):
    def deco(fn):
        OBJ_BUILDERS[name] = fn
        return fn
    return deco


@obj_builder("go")
def obj_go(o, rng, root=None):
    wood = W("go_pole", "#D99B5C", "#B9763F", "#EDB879", "#96582E", emission=0.20, mottle_scale=2.4, edge_fac=0.52,
             edge_blend=0.40, point_fac=0.18, bump=0.10, bump_scale=30.0, grain=0.22, rough=0.82, spec=0.12)
    gold = W("go_gold", "#E9B24E", "#C98A32", "#F9D98A", "#A56A24", emission=0.36, mottle_scale=4.0, edge_fac=0.44,
             bump=0.05, grain=0.14, rough=0.58, spec=0.30)
    red = W("go_flag", "#D2605A", "#A9433F", "#F09482", "#7E2C30", emission=0.24, mottle_scale=2.2, mottle_detail=3.6,
            edge_fac=0.58, edge_blend=0.42, point_fac=0.14, bump=0.09, bump_scale=28.0, grain=0.20, rough=0.82, spec=0.10)
    cream = W("go_cream", "#FFF6E2", "#EDDAB8", "#FFFCF4", "#D0B58A", emission=0.40, mottle_scale=3.6, edge_fac=0.44,
              bump=0.05, grain=0.12, rough=0.7, spec=0.16)
    red_d = W("go_star", "#C9585B", "#A43F44", "#EE8A80", "#7E2C34", emission=0.30, mottle_scale=4.0, edge_fac=0.44,
              bump=0.04, grain=0.12)
    green = W("go_grass", "#6FAE7A", "#4C8A64", "#A2CF96", "#356B4E", emission=0.20, mottle_scale=3.4, edge_fac=0.52,
              bump=0.08, grain=0.20)
    green2 = W("go_grass2", "#86BE84", "#5F9C6E", "#B8DBA4", "#427A56", emission=0.22, mottle_scale=3.4, edge_fac=0.50,
               bump=0.08, grain=0.20)
    fl = W("go_flower", "#F3C56B", "#D9A44E", "#FFE5A8", "#B9823C", emission=0.44, mottle_scale=4.0, edge_fac=0.42,
           bump=0.04, grain=0.12)
    # grassy knoll
    C.ellipsoid("go_mound", (0.0, 0.05, 0.02), (1.28, 0.96, 0.36), green, wobble=0.04, seed=3.1, subsurf=1, segs=36,
                rings=20, parent=o)
    for k, (gx, gy, ang, ll) in enumerate(((-0.80, -0.44, -0.55, 0.44), (-0.58, -0.62, -0.15, 0.48), (0.72, -0.54, 0.35, 0.42),
                                           (0.94, -0.32, 0.62, 0.36), (-1.04, -0.16, -0.8, 0.38))):
        C.ellipsoid("go_tuft_%d" % k, (gx, gy, 0.38), (0.078, 0.052, ll * 0.62), green2, rot=(0.0, ang * 0.7, ang),
                    wobble=0.10, seed=rng.uniform(0, 20), segs=16, rings=8, parent=o)
    for k, (fx, fy, fz) in enumerate(((0.80, -0.36, 0.44), (-0.94, -0.08, 0.42), (0.50, 0.30, 0.44))):
        C.ellipsoid("go_flower_%d" % k, (fx, fy, fz), (0.105, 0.10, 0.078), fl, wobble=0.08, seed=rng.uniform(0, 20),
                    segs=16, rings=8, parent=o)
    # flag pole + finial
    C.tube("go_pole", [(-0.34, 0.05, 0.10), (-0.30, 0.08, 1.30), (-0.24, 0.11, 2.48), (-0.22, 0.11, 2.74)],
           [0.115, 0.095, 0.080, 0.070], wood, segs=14, steps=6, parent=o)
    C.ellipsoid("go_collar", (-0.335, 0.05, 0.24), (0.19, 0.19, 0.105), gold, segs=20, rings=10, parent=o)
    C.ellipsoid("go_finial", (-0.215, 0.11, 2.84), (0.16, 0.16, 0.16), gold, wobble=0.04, seed=2.0, segs=22, rings=12,
                parent=o)
    # wavy swallow-tail flag (XZ grid, facing -Y)
    nu, nv = 16, 9
    fx0, fx1, zc0 = -0.26, 1.60, 2.12
    nvv = nv + 1
    block = (nu + 1) * nvv
    verts_f = []
    for iy in (0, 1):
        for iu in range(nu + 1):
            u = iu / nu
            for iv in range(nv + 1):
                v = iv / nv
                x = fx0 + (fx1 - fx0) * u
                hh = 0.54 * (1.0 - 0.08 * u)
                if u > 0.78:
                    kk = (u - 0.78) / 0.22
                    hh *= (1.0 - 0.46 * kk * (1.0 - abs(v - 0.5) * 2.0))
                z = zc0 + (v - 0.5) * 2.0 * hh
                wave = 0.16 * math.sin(u * 4.4 + 0.35) + 0.05 * math.sin(v * 3.1 + u * 2.0)
                y = 0.06 + wave + (-0.05 if iy == 0 else 0.05)
                verts_f.append((x, y, z))
    faces_f = []
    for iu in range(nu):
        for iv in range(nv):
            a = iu * nvv + iv
            b = (iu + 1) * nvv + iv
            faces_f.append((a, b, b + 1, a + 1))                       # front (-Y)
            faces_f.append((a + block, a + block + 1, b + block + 1, b + block))  # back (+Y)
    for iu in range(nu):
        a = iu * nvv + nv
        b = (iu + 1) * nvv + nv
        faces_f.append((a, b, b + block, a + block))                   # top edge (+Z)
        a = iu * nvv
        b = (iu + 1) * nvv
        faces_f.append((a, a + block, b + block, b))                   # bottom edge (-Z)
    for iv in range(nv):
        a = nu * nvv + iv
        b = a + block
        faces_f.append((a, b, b + 1, a + 1))                           # trailing edge (+X)
        a = iv
        b = a + block
        faces_f.append((a, a + 1, b + 1, b))                           # leading edge (-X)
    C.mesh_obj("go_flag", verts_f, faces_f, red, parent=o, smooth=True)
    # coin/star emblem on the flag (front at y~0.14 at x=0.66)
    C.ellipsoid("go_em_coin", (0.66, 0.095, 2.12), (0.255, 0.255, 0.055), cream, rot=(PI / 2.0, 0.0, 0.0), segs=28,
                rings=14, parent=o)
    for k, rz in enumerate((0.0, PI / 2.0, PI / 4.0)):
        C.ellipsoid("go_em_star_%d" % k, (0.66, 0.028, 2.12), (0.150, 0.052, 0.034), red_d, rot=(PI / 2.0, 0.0, rz),
                    segs=16, rings=8, parent=o)


@obj_builder("jail")
def obj_jail(o, rng, root=None):
    wood = W("jl_bar", "#C98648", "#A5662F", "#E5A968", "#844F24", emission=0.16, mottle_scale=2.2, edge_fac=0.54,
             edge_blend=0.40, point_fac=0.18, bump=0.10, bump_scale=30.0, grain=0.22, rough=0.82, spec=0.12)
    wood2 = W("jl_bar2", "#D99B5C", "#B9763F", "#EDB879", "#96582E", emission=0.18, mottle_scale=2.4, edge_fac=0.52,
              bump=0.10, bump_scale=30.0, grain=0.20, rough=0.82, spec=0.12)
    gold = W("jl_gold", "#E2A93B", "#BE852C", "#F6D07A", "#9A6E24", emission=0.26, mottle_scale=4.0, edge_fac=0.44,
             bump=0.05, grain=0.14, rough=0.58, spec=0.30)
    gold_d = W("jl_gold_d", "#C58A32", "#9E6C24", "#E9B35E", "#7E5418", emission=0.24, mottle_scale=4.0, edge_fac=0.44,
               bump=0.05, grain=0.14, rough=0.58, spec=0.28)
    dark = W("jl_key", "#5A3A2A", "#3E261B", "#7A5238", "#2E1B12", emission=0.10, mottle_scale=4.0, edge_fac=0.4,
             bump=0.04, grain=0.10, rough=0.6, spec=0.2)
    cream = W("jl_glint", "#FFF8EA", "#EFE0C6", "#FFFFFF", "#D2BC98", emission=0.36, mottle_scale=3.0, edge_fac=0.42,
              bump=0.05, grain=0.10, rough=0.9, spec=0.06)
    leaf = W("jl_leaf", "#6FAE7A", "#4C8A64", "#A2CF96", "#356B4E", emission=0.18, mottle_scale=3.6, edge_fac=0.52,
             bump=0.08, grain=0.20)
    # side posts + rounded caps
    for sx in (-1.00, 1.00):
        nm = "L" if sx < 0 else "R"
        C.ellipsoid("jl_post_" + nm, (sx, 0.04, 1.03), (0.165, 0.16, 0.98), wood, wobble=0.03, seed=rng.uniform(0, 20),
                    segs=28, rings=16, parent=o)
        C.ellipsoid("jl_cap_" + nm, (sx, 0.04, 2.06), (0.215, 0.205, 0.135), wood2, wobble=0.04, seed=rng.uniform(0, 20),
                    segs=24, rings=12, parent=o)
    # four chunky rounded bars
    for k, bx in enumerate((-0.58, -0.19, 0.19, 0.58)):
        C.ellipsoid("jl_bar_%d" % k, (bx, 0.03, 1.04), (0.115, 0.11, 0.88), wood2 if k % 2 == 0 else wood,
                    wobble=0.025, seed=rng.uniform(0, 20), segs=24, rings=14, parent=o)
    # arched top beam + soft bottom rail
    C.tube("jl_arch", [(-1.00, 0.04, 1.98), (-0.62, 0.045, 2.12), (0.0, 0.05, 2.20), (0.62, 0.045, 2.12), (1.00, 0.04, 1.98)],
           [0.145, 0.150, 0.155, 0.150, 0.145], wood, segs=14, steps=6, parent=o)
    C.tube("jl_beam", [(-1.00, 0.02, 0.30), (-0.52, 0.03, 0.24), (0.0, 0.03, 0.21), (0.52, 0.03, 0.24), (1.00, 0.02, 0.30)],
           [0.140, 0.146, 0.150, 0.146, 0.140], wood, segs=14, steps=6, parent=o)
    # big friendly gold padlock hanging at the centre front
    C.ellipsoid("jl_lock_body", (0.0, -0.18, 0.98), (0.40, 0.15, 0.36), gold, wobble=0.04, seed=5.0, segs=28,
                rings=16, parent=o)
    C.tube("jl_lock_shackle", [(-0.215, -0.19, 1.24), (-0.225, -0.19, 1.48), (0.0, -0.19, 1.63), (0.225, -0.19, 1.48),
                               (0.215, -0.19, 1.24)], [0.070, 0.078, 0.086, 0.078, 0.070], gold_d, segs=12, steps=5,
           parent=o)
    C.ellipsoid("jl_key_hole", (0.0, -0.335, 0.99), (0.078, 0.05, 0.12), dark, segs=18, rings=10, parent=o)
    C.ellipsoid("jl_key_dot", (0.0, -0.338, 0.88), (0.060, 0.045, 0.060), dark, segs=16, rings=8, parent=o)
    C.ellipsoid("jl_lock_gl", (-0.16, -0.33, 1.12), (0.09, 0.04, 0.05), cream, rot=(0.0, 0.0, 0.5), segs=14,
                rings=8, parent=o)
    # small leaves at the base corners
    for k, (lx, ly, lz, ang) in enumerate(((-1.14, -0.36, 0.28, 0.7), (1.14, -0.38, 0.28, -0.7))):
        C.ellipsoid("jl_leaf_%d" % k, (lx, ly, lz), (0.22, 0.085, 0.045), leaf, rot=(0.1, 0.25, ang), wobble=0.08,
                    seed=rng.uniform(0, 20), segs=18, rings=8, parent=o)


@obj_builder("free")
def obj_free(o, rng, root=None):
    cream = W("fr_cup", "#F5E4C4", "#DEC89E", "#FDF5E4", "#B59467", emission=0.16, mottle_scale=1.8, mottle_detail=3.8,
              edge_fac=0.58, edge_blend=0.42, edge_lo=0.40, edge_hi=0.94, point_fac=0.12, bump=0.08, bump_scale=34.0,
              grain=0.14, rough=0.64, spec=0.20)
    cream_d = W("fr_cup_d", "#E8D3AC", "#CEB388", "#F7E9CE", "#A98A62", emission=0.14, mottle_scale=2.0, edge_fac=0.55,
                edge_blend=0.42, edge_lo=0.40, edge_hi=0.94, point_fac=0.10, bump=0.08, bump_scale=34.0, grain=0.15,
                rough=0.68, spec=0.16)
    tea = W("fr_tea", "#D98E3A", "#B86F2A", "#F0B86A", "#8E5320", emission=0.42, mottle_scale=2.6, edge_fac=0.52,
            bump=0.04, grain=0.12, rough=0.36, spec=0.42, emit_from="final")
    honey = W("fr_honey", "#D9A044", "#B77E2E", "#F3C77A", "#956420", emission=0.30, mottle_scale=4.0, edge_fac=0.42,
              bump=0.05, grain=0.14, rough=0.62, spec=0.26)
    tea_dark = W("fr_teadark", "#8E5320", "#6E3E16", "#B87A3C", "#52300E", emission=0.24, mottle_scale=3.6, edge_fac=0.46,
                 bump=0.04, grain=0.12, rough=0.5, spec=0.3)
    rose = W("fr_rose", "#E88A94", "#CC6C7C", "#F8BEC2", "#AC5262", emission=0.26, mottle_scale=3.6, edge_fac=0.50,
             bump=0.05, grain=0.12)
    leaf = W("fr_leaf", "#6FAE7A", "#4C8A64", "#A2CF96", "#356B4E", emission=0.18, mottle_scale=3.6, edge_fac=0.52,
             bump=0.08, grain=0.20)
    leaf2 = W("fr_leaf2", "#86BE84", "#5F9C6E", "#B8DBA4", "#427A56", emission=0.20, mottle_scale=3.6, edge_fac=0.50,
              bump=0.08, grain=0.20)
    steam_m = W("fr_steam", "#FFF8E8", "#EDE0C8", "#FFFFFF", "#D2C2A4", emission=0.52, mottle_scale=2.6, edge_fac=0.36,
                bump=0.03, grain=0.06, rough=0.98, spec=0.02)
    # saucer
    C.lathe("fr_saucer", [(0.0, 0.0), (0.92, 0.0), (1.22, 0.045), (1.28, 0.10), (1.20, 0.16), (0.86, 0.20), (0.50, 0.21),
                          (0.0, 0.21)], cream_d, segs=48, loc=(0.0, 0.02, 0.02), wobble=0.012, seed=3.3, parent=o)
    # cup
    cup_prof = [(0.0, 0.0), (0.50, 0.0), (0.62, 0.07), (0.79, 0.34), (0.90, 0.68), (0.96, 0.96), (0.93, 1.05), (0.86, 1.055),
                (0.82, 0.98), (0.74, 0.68), (0.58, 0.32), (0.36, 0.13), (0.0, 0.11)]
    CZ = 0.24
    C.lathe("fr_cup", cup_prof, cream, segs=48, loc=(0.0, 0.02, CZ), wobble=0.014, seed=5.1, parent=o)
    pts = []
    for k in range(44):
        th = 2 * PI * k / 44
        pts.append((0.915 * math.cos(th), 0.02 + 0.915 * math.sin(th), CZ + 1.035))
    C.curve_obj("fr_rim", pts, 0.055, honey, parent=o, resolution=2, cyclic=True)
    # tea surface + cream swirl
    C.ellipsoid("fr_tea", (0.0, 0.02, CZ + 0.955), (0.845, 0.845, 0.075), tea, wobble=0.02, seed=3.0, segs=36,
                rings=16, parent=o)
    sp = []
    for k in range(22):
        t = k / 21.0
        ang = 0.5 + t * 3.4
        rr = 0.16 + 0.42 * t
        sp.append((rr * math.cos(ang), 0.02 + rr * math.sin(ang), CZ + 0.955 + 0.062))
    C.curve_obj("fr_swirl", sp, 0.036, cream, parent=o, resolution=2)
    # little honey-leaf floating on the tea
    C.ellipsoid("fr_tealeaf", (-0.36, 0.10, CZ + 1.01), (0.16, 0.085, 0.035), leaf2, rot=(0.15, 0.25, 0.65),
                wobble=0.08, seed=4.0, segs=18, rings=8, parent=o)
    # handle (slightly deeper cream so it separates from the mint badge)
    C.tube("fr_handle", [(0.84, 0.02, CZ + 0.68), (1.30, 0.02, CZ + 0.78), (1.52, 0.02, CZ + 0.54), (1.40, 0.02, CZ + 0.24),
                         (0.78, 0.02, CZ + 0.16)], [0.115, 0.12, 0.115, 0.105, 0.10], cream_d, segs=14, steps=6, parent=o)
    # steam curls
    C.tube("fr_steam1", [(-0.28, 0.06, CZ + 1.22), (-0.44, 0.08, CZ + 1.48), (-0.24, 0.10, CZ + 1.68), (-0.38, 0.12, CZ + 1.92)],
           [0.090, 0.105, 0.090, 0.048], steam_m, segs=12, steps=6, parent=o)
    C.tube("fr_steam2", [(0.14, 0.08, CZ + 1.24), (0.32, 0.10, CZ + 1.48), (0.14, 0.12, CZ + 1.66), (0.28, 0.14, CZ + 1.86)],
           [0.074, 0.088, 0.074, 0.040], steam_m, segs=12, steps=6, parent=o)
    # leaves + blossoms on the saucer
    for k, (fx, fy, fz, ang) in enumerate(((-0.96, -0.42, 0.34, 0.6), (-1.10, -0.20, 0.32, -0.3), (1.04, -0.42, 0.32, -0.6))):
        C.ellipsoid("fr_leaf_%d" % k, (fx, fy, fz), (0.24, 0.095, 0.05), leaf if k != 1 else leaf2, rot=(0.15, 0.25, ang),
                    wobble=0.08, seed=rng.uniform(0, 20), segs=18, rings=8, parent=o)
    for k, (fx, fy, fz) in enumerate(((-1.00, -0.34, 0.47), (1.06, -0.34, 0.44))):
        for pp in range(5):
            ang = 2 * PI * pp / 5
            C.ellipsoid("fr_petal_%d_%d" % (k, pp), (fx + 0.085 * math.cos(ang), fy + 0.085 * math.sin(ang), fz),
                        (0.085, 0.062, 0.036), rose if k == 0 else cream, rot=(0.1, 0.0, ang), wobble=0.06,
                        seed=rng.uniform(0, 20), segs=14, rings=8, parent=o)
        C.ellipsoid("fr_flower_c_%d" % k, (fx, fy, fz + 0.035), (0.060, 0.060, 0.045), honey, segs=14, rings=8, parent=o)


@obj_builder("gotojail")
def obj_gotojail(o, rng, root=None):
    gold = W("gj_gold", "#E9B24E", "#C98A32", "#F9D98A", "#A56A24", emission=0.40, mottle_scale=3.6, edge_fac=0.50,
             edge_blend=0.40, point_fac=0.14, bump=0.07, bump_scale=30.0, grain=0.16, rough=0.58, spec=0.28)
    gold_d = W("gj_gold_d", "#D19A44", "#AD782C", "#EDBE6E", "#8A5C22", emission=0.36, mottle_scale=3.8, edge_fac=0.48,
               bump=0.07, bump_scale=30.0, grain=0.16, rough=0.60, spec=0.24)
    red = W("gj_red", "#D84345", "#A82C36", "#F47C6E", "#7A1E2A", emission=0.68, mottle_scale=2.6, mottle_detail=3.2,
            edge_fac=0.66, edge_blend=0.42, edge_lo=0.40, edge_hi=0.92, point_fac=0.10, bump=0.05, bump_scale=36.0,
            grain=0.12, rough=0.26, spec=0.56, emit_from="final")
    glint = C.emission_mat("gj_glint", "#FFF6E6", 1.7)
    ray = W("gj_ray", "#F6C77A", "#E0AE58", "#FFE5A8", "#C58F3C", emission=0.82, mottle_scale=4.0, edge_fac=0.40,
            bump=0.04, grain=0.10, rough=0.5, spec=0.3)
    # gold plinth + collar
    C.lathe("gj_base", [(0.0, 0.0), (0.94, 0.0), (1.06, 0.06), (1.08, 0.26), (1.00, 0.38), (0.82, 0.46), (0.60, 0.50),
                        (0.0, 0.50)], gold, segs=48, loc=(0.02, 0.04, 0.02), wobble=0.012, seed=3.7, parent=o)
    C.ellipsoid("gj_collar", (0.02, 0.04, 0.54), (0.86, 0.86, 0.20), gold_d, wobble=0.03, seed=4.0, segs=36, rings=16,
                parent=o)
    # glowing red dome
    C.ellipsoid("gj_dome", (0.02, 0.04, 0.74), (0.90, 0.90, 1.06), red, wobble=0.018, seed=5.5, segs=44, rings=26,
                parent=o)
    ringpts = []
    for k in range(48):
        th = 2 * PI * k / 48
        ringpts.append((0.02 + 0.915 * math.cos(th), 0.04 + 0.915 * math.sin(th), 0.76))
    C.curve_obj("gj_band", ringpts, 0.060, gold, parent=o, resolution=2, cyclic=True)
    C.ellipsoid("gj_gl1", (-0.34, -0.56, 1.18), (0.22, 0.11, 0.15), glint, rot=(0.5, -0.35, 0.4), segs=20, rings=10,
                parent=o)
    C.ellipsoid("gj_gl2", (-0.50, -0.50, 0.98), (0.075, 0.05, 0.06), glint, rot=(0.5, -0.35, 0.4), segs=16, rings=8,
                parent=o)
    # alert rays + dots
    C.ellipsoid("gj_ray_l", (-1.02, 0.06, 1.72), (0.115, 0.075, 0.30), ray, rot=(0.0, -0.70, 0.0), segs=20, rings=10,
                parent=o)
    C.ellipsoid("gj_ray_r", (1.06, 0.06, 1.72), (0.115, 0.075, 0.30), ray, rot=(0.0, 0.70, 0.0), segs=20, rings=10,
                parent=o)
    C.ellipsoid("gj_ray_t", (0.02, 0.08, 2.10), (0.125, 0.08, 0.28), ray, segs=20, rings=10, parent=o)
    for k, (dx, dy, dz, r) in enumerate(((-1.36, 0.06, 1.34, 0.08), (1.40, 0.06, 1.34, 0.08), (-0.98, 0.08, 2.26, 0.07),
                                         (1.02, 0.08, 2.26, 0.07))):
        C.ellipsoid("gj_dot_%d" % k, (dx, dy, dz), (r, r * 0.7, r), ray, segs=16, rings=8, parent=o)


@obj_builder("chance")
def obj_chance(o, rng, root=None):
    gold = W("ch_gold", "#E9B24E", "#C98A32", "#F9D98A", "#A56A24", emission=0.40, mottle_scale=3.6, edge_fac=0.50,
             edge_blend=0.40, point_fac=0.14, bump=0.07, bump_scale=30.0, grain=0.16, rough=0.58, spec=0.28)
    gold_d = W("ch_gold_d", "#D19A44", "#AD782C", "#EDBE6E", "#8A5C22", emission=0.36, mottle_scale=3.8, edge_fac=0.48,
               bump=0.07, bump_scale=30.0, grain=0.16, rough=0.60, spec=0.24)
    orb = W("ch_orb", "#A678E0", "#7450B8", "#E2C8FF", "#56379A", emission=0.78, mottle_scale=2.2, mottle_detail=3.4,
            edge_fac=0.62, edge_blend=0.42, edge_lo=0.38, edge_hi=0.92, point_fac=0.0, bump=0.035, bump_scale=30.0,
            grain=0.08, rough=0.20, spec=0.62, emit_from="final")
    swirl = W("ch_swirl", "#FFE8C4", "#F3C98A", "#FFFBF0", "#D9A45E", emission=0.80, mottle_scale=4.0, edge_fac=0.36,
              bump=0.03, grain=0.06, rough=0.35, spec=0.4)
    glint = C.emission_mat("ch_glint", "#FFF8EC", 1.7)
    star = W("ch_star", "#FFE08A", "#F3C56B", "#FFF6D0", "#D9A44E", emission=0.95, mottle_scale=4.0, edge_fac=0.40,
             bump=0.04, grain=0.10, rough=0.5, spec=0.3)
    # gold pedestal
    C.lathe("ch_base", [(0.0, 0.0), (1.00, 0.0), (1.12, 0.07), (1.14, 0.24), (1.02, 0.36), (0.72, 0.44), (0.48, 0.52),
                        (0.46, 0.64), (0.60, 0.72), (0.70, 0.80), (0.62, 0.86), (0.0, 0.88)], gold, segs=48,
            loc=(0.0, 0.04, 0.02), wobble=0.012, seed=3.9, parent=o)
    C.ellipsoid("ch_ring", (0.0, 0.04, 0.70), (0.88, 0.88, 0.13), gold_d, wobble=0.03, seed=6.0, segs=36, rings=14,
                parent=o)
    c = Vector((0.0, 0.04, 1.22))
    Rr = 0.965
    C.ellipsoid("ch_orb", tuple(c), (Rr, Rr, Rr), orb, wobble=0.014, seed=8.5, segs=52, rings=30, parent=o)
    # S-shaped swirl on the front of the orb
    sw = []
    for k in range(20):
        t = k / 19.0
        az = -0.75 + t * 1.7
        el = 0.55 - t * 1.05
        d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
        sw.append(tuple(c + d * (Rr * 1.012)))
    C.curve_obj("ch_swirl", sw, 0.062, swirl, parent=o, resolution=2,
                taper=[0.25 + 0.75 * math.sin(PI * (k / 19.0)) + 0.15 for k in range(20)])

    def surf(dxz):
        d = Vector(dxz).normalized()
        return tuple(c + d * (Rr * 1.01)), d

    # gold sparkle stars on the orb
    for k, (d, sz) in enumerate((((0.55, -0.62, 0.42), 0.26), ((-0.42, -0.72, -0.30), 0.17), ((0.10, -0.88, 0.40), 0.12))):
        p, dn = surf(d)
        q = dn.to_track_quat("Z", "Y")
        C.ellipsoid("ch_star_%d_a" % k, p, (sz, sz * 0.34, 0.045), star, quat=q, segs=18, rings=8, parent=o)
        C.ellipsoid("ch_star_%d_b" % k, p, (sz * 0.34, sz, 0.045), star, quat=q, segs=18, rings=8, parent=o)
    # soft glints on the upper-left
    for k, (d, sz) in enumerate((((-0.42, -0.62, 0.66), 0.24), ((-0.56, -0.50, 0.44), 0.11), ((-0.20, -0.78, 0.60), 0.08))):
        p, dn = surf(d)
        q = dn.to_track_quat("Z", "Y")
        C.ellipsoid("ch_gl_%d" % k, p, (sz, sz * 0.55, 0.035), glint, quat=q, segs=18, rings=8, parent=o)
    # floating gold sparkles (billboard-facing the camera)
    camn = Vector((0.10, -1.0, 1.55)).normalized()
    qb = camn.to_track_quat("Z", "Y")
    for k, (px, py, pz, sz) in enumerate(((-1.24, 0.10, 1.96, 0.20), (1.28, 0.10, 1.72, 0.17), (1.02, 0.12, 2.22, 0.15),
                                          (-1.42, 0.10, 1.42, 0.13))):
        C.ellipsoid("ch_sp_%d_a" % k, (px, py, pz), (sz, sz * 0.32, 0.05), star, quat=qb, segs=18, rings=8, parent=o)
        C.ellipsoid("ch_sp_%d_b" % k, (px, py, pz), (sz * 0.32, sz, 0.05), star, quat=qb, segs=18, rings=8, parent=o)
        C.ellipsoid("ch_sp_%d_c" % k, (px, py, pz), (sz * 0.55, sz * 0.55, 0.05), star, rot=(0.0, 0.0, 0.785), segs=18,
                    rings=8, parent=o)


@obj_builder("tax")
def obj_tax(o, rng, root=None):
    bag = W("tx_bag", "#E3A84E", "#B97E32", "#F7CE84", "#8E5E24", emission=0.22, mottle_scale=2.0, mottle_detail=3.6,
            edge_fac=0.60, edge_blend=0.42, edge_lo=0.42, edge_hi=0.94, point_fac=0.14, bump=0.09, bump_scale=30.0,
            grain=0.20, rough=0.62, spec=0.24)
    ribbon = W("tx_ribbon", "#C24C54", "#9C3640", "#EA7E76", "#75242C", emission=0.22, mottle_scale=3.6, edge_fac=0.54,
               bump=0.06, grain=0.14, rough=0.70, spec=0.18)
    coin = W("tx_coin", "#F0BC5C", "#CE963E", "#FFE0A0", "#A56A24", emission=0.44, mottle_scale=3.6, edge_fac=0.46,
             bump=0.05, grain=0.14, rough=0.54, spec=0.32)
    coin_rim = W("tx_coin_rim", "#FFD98E", "#D8A452", "#FFEFC0", "#B37E36", emission=0.50, mottle_scale=4.0, edge_fac=0.44,
                 bump=0.04, grain=0.12, rough=0.52, spec=0.34)
    coin_emb = W("tx_coin_emb", "#B9792E", "#8E5A1E", "#D99A4A", "#6E4212", emission=0.30, mottle_scale=4.0, edge_fac=0.40,
                 bump=0.04, grain=0.12, rough=0.56, spec=0.30)
    cream = W("tx_coinface", "#FBEFC6", "#E6CB90", "#FFFAE2", "#CDA66A", emission=0.50, mottle_scale=3.6, edge_fac=0.46,
              bump=0.05, grain=0.12, rough=0.50, spec=0.32)
    glint = C.emission_mat("tx_glint", "#FFF8E6", 1.7)
    # money pouch (cinched neck + small ruffle top)
    prof = [(0.0, 0.0), (0.62, 0.03), (0.92, 0.14), (1.08, 0.36), (1.12, 0.58), (1.06, 0.80), (0.92, 0.98), (0.72, 1.12),
            (0.52, 1.24), (0.40, 1.32), (0.36, 1.38), (0.42, 1.44), (0.56, 1.52), (0.64, 1.60), (0.60, 1.68), (0.48, 1.74),
            (0.26, 1.78), (0.0, 1.80)]
    C.lathe("tx_bag", prof, bag, segs=48, loc=(0.0, 0.05, 0.02), wobble=0.028, seed=6.4, parent=o)
    # berry drawstring + bow at the neck
    rpts = []
    for k in range(44):
        th = 2 * PI * k / 44
        rpts.append((0.415 * math.cos(th), 0.05 + 0.415 * math.sin(th), 0.02 + 1.375))
    C.curve_obj("tx_tie", rpts, 0.092, ribbon, parent=o, resolution=2, cyclic=True)
    C.ellipsoid("tx_bow_knot", (-0.03, -0.375, 0.02 + 1.375), (0.120, 0.10, 0.120), ribbon, wobble=0.06, seed=2.0,
                segs=22, rings=12, parent=o)
    C.ellipsoid("tx_bow_l", (-0.27, -0.345, 0.02 + 1.42), (0.215, 0.085, 0.135), ribbon, rot=(0.0, 0.0, 0.48), wobble=0.07,
                seed=3.0, segs=22, rings=12, parent=o)
    C.ellipsoid("tx_bow_r", (0.21, -0.345, 0.02 + 1.42), (0.215, 0.085, 0.135), ribbon, rot=(0.0, 0.0, -0.48), wobble=0.07,
                seed=4.0, segs=22, rings=12, parent=o)
    C.ellipsoid("tx_tail1", (-0.20, -0.50, 0.02 + 1.09), (0.105, 0.065, 0.29), ribbon, rot=(0.30, 0.42, 0.34), wobble=0.07,
                seed=5.0, segs=20, rings=10, parent=o)
    C.ellipsoid("tx_tail2", (-0.40, -0.44, 0.02 + 1.05), (0.095, 0.06, 0.25), ribbon, rot=(0.26, 0.68, 0.44), wobble=0.07,
                seed=6.0, segs=20, rings=10, parent=o)
    # round gold coin emblem on the pouch front (big, proud of the surface)
    ey = -1.07
    ez = 0.76
    C.ellipsoid("tx_em_coin", (0.0, ey, ez), (0.39, 0.39, 0.10), coin, rot=(PI / 2.0, 0.0, 0.0), segs=28, rings=14,
                parent=o)
    C.ellipsoid("tx_em_face", (0.0, ey - 0.065, ez), (0.29, 0.29, 0.065), cream, rot=(PI / 2.0, 0.0, 0.0), segs=28,
                rings=14, parent=o)
    for k, rz in enumerate((0.0, PI / 2.0, PI / 4.0)):
        C.ellipsoid("tx_em_star_%d" % k, (0.0, ey - 0.115, ez), (0.165, 0.056, 0.035), ribbon, rot=(PI / 2.0, 0.0, rz),
                    segs=16, rings=8, parent=o)
    croot = root if root is not None else o
    zf = 0.514

    def coin_at(tag, x, y, z, R, rz, tilt=0.0):
        e = C.add_empty("tx_%s" % tag, (x, y, z), (tilt, 0.0, rz), parent=croot)
        pr = [(0.0, 0.0), (R * 0.93, 0.0), (R, 0.020), (R, 0.060), (R * 0.94, 0.082), (R * 0.80, 0.092), (0.0, 0.094)]
        C.lathe("tx_%s_body" % tag, pr, coin, segs=36, loc=(0, 0, 0), parent=e, wobble=0.016, seed=rng.uniform(0, 20))
        rp = []
        for k in range(32):
            th = 2 * PI * k / 32
            rp.append((R * 0.80 * math.cos(th), R * 0.80 * math.sin(th), 0.102))
        C.curve_obj("tx_%s_rim" % tag, rp, 0.032, coin_rim, parent=e, resolution=2, cyclic=True)
        for k, rzz in enumerate((0.0, PI / 2.0)):
            C.ellipsoid("tx_%s_emb_%d" % (tag, k), (0.0, 0.0, 0.100), (R * 0.42, R * 0.13, 0.028), coin_emb,
                        rot=(0.0, 0.0, rzz), segs=16, rings=8, parent=e)
        C.ellipsoid("tx_%s_gl" % tag, (-R * 0.34, R * 0.40, 0.110), (R * 0.26, R * 0.14, 0.03), glint,
                    rot=(0.0, 0.0, 0.7), segs=14, rings=8, parent=e)

    coin_at("c1", -1.04, -0.52, zf, 0.36, 0.20)
    coin_at("c2", -1.04, -0.54, zf + 0.105, 0.35, 0.75, tilt=0.05)
    coin_at("c3", -0.62, -0.98, zf, 0.32, -0.25)
    coin_at("c4", 1.00, -0.46, zf, 0.30, 0.55)
    # little sparkles above the pouch
    star = W("tx_star", "#FFE08A", "#F3C56B", "#FFF6D0", "#D9A44E", emission=0.90, mottle_scale=4.0, edge_fac=0.40,
             bump=0.04, grain=0.10, rough=0.5, spec=0.3)
    camn = Vector((0.10, -1.0, 1.55)).normalized()
    qb = camn.to_track_quat("Z", "Y")
    for k, (px, py, pz, sz) in enumerate(((0.68, 0.14, 2.12, 0.17), (-0.76, 0.14, 2.00, 0.13), (0.34, 0.14, 2.32, 0.10))):
        C.ellipsoid("tx_sp_%d_a" % k, (px, py, pz), (sz, sz * 0.32, 0.05), star, quat=qb, segs=18, rings=8, parent=o)
        C.ellipsoid("tx_sp_%d_b" % k, (px, py, pz), (sz * 0.32, sz, 0.05), star, quat=qb, segs=18, rings=8, parent=o)


def build_badge(key, sub):
    rng = random.Random(SEED + sum(ord(ch) for ch in sub) * 7)
    root = C.add_empty("bd_" + sub, (0.0, 0.0, 0.0), (0.0, 0.0, 0.10))
    P = BADGE_PAL[sub]
    frame_m = W("bd_%s_frame" % sub, *P["frame"], emission=0.12, mottle_scale=1.8, mottle_detail=4.0, edge_fac=0.52,
                edge_blend=0.38, point_fac=0.28, bump=0.11, bump_scale=30.0, grain=0.24)
    frame_d = W("bd_%s_framed" % sub, *P["frame_d"], emission=0.10, mottle_scale=2.2, edge_fac=0.52, bump=0.11,
                bump_scale=30.0, grain=0.26)
    face_m = W("bd_%s_face" % sub, *P["face"], emission=0.14, mottle_scale=1.6, mottle_detail=4.0, edge_fac=0.45,
               edge_blend=0.38, point_fac=0.10, bump=0.09, bump_scale=36.0, grain=0.16)
    face_d = W("bd_%s_faced" % sub, *P["face_d"], emission=0.12, mottle_scale=2.0, edge_fac=0.48, bump=0.09,
               bump_scale=36.0, grain=0.16)
    accent_m = W("bd_%s_accent" % sub, *P["accent"], emission=0.20, mottle_scale=4.2, edge_fac=0.42, bump=0.05,
                 grain=0.14, rough=0.72, spec=0.18)
    C.make_slab("bd_%s_body" % sub, 3.55, 3.55, 0.44, 0.86, frame_m, frame_d, loc=(0, 0, 0.22), parent=root, bevel=0.065,
                bevel_segs=4, n=10, wobble=0.010, rng=rng)
    C.make_slab("bd_%s_face" % sub, 3.14, 3.14, 0.105, 0.62, face_m, face_d, loc=(0, 0, 0.458), parent=root, bevel=0.038,
                bevel_segs=3, n=10, wobble=0.008, rng=rng)
    pts = C.round_rect_outline(2.68, 2.68, 0.52, n=10)
    bw = []
    for (x, y) in pts:
        wx = 0.010 * mnoise.noise(Vector((x * 1.1 + 3.1, y * 1.1 + 0.7, 2.2)))
        wy = 0.010 * mnoise.noise(Vector((x * 1.1 + 8.3, y * 1.1 + 4.9, 5.6)))
        bw.append((x + wx, y + wy, 0.522))
    C.curve_obj("bd_%s_border" % sub, bw, 0.030, accent_m, parent=root, resolution=2, cyclic=True)
    for ci, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        C.ellipsoid("bd_%s_dot_%d" % (sub, ci), (sx * 1.32, sy * 1.32, 0.524), (0.075, 0.075, 0.030), accent_m,
                    wobble=0.06, seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)
    obj = C.add_empty("bd_%s_obj" % sub, (0.0, 0.06, 0.512), (-0.20, 0.0, 0.0), parent=root)
    OBJ_BUILDERS[sub](obj, rng, root)


# ============================================================================
#  DICE SHEET (768x512, 3x2 cells 256px, pips row-major 1,2,3 / 4,5,6)
# ============================================================================
def build_dice_sheet(night):
    rng = random.Random(SEED + 401)
    root = C.add_empty("dice_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.05))
    if not night:
        body_c = ("#F0D8A8", "#D8B67A", "#FBE9C4", "#B28A52")
        body_d = ("#E4C78E", "#C49C5E", "#F5DCAE", "#A27C46")
        pip_c = ("#B23A40", "#88282E", "#DE6F68", "#681C22")
        pip_hi = C.emission_mat("dice_pip_hi", "#FFDCD4", 0.55)
        sh_c = ("#9A7E5E", "#7E6448", "#B49A7A", "#6A5238")
        body_em, pip_em = 0.12, 0.16
    else:
        body_c = ("#343C86", "#1C235C", "#535DAA", "#121840")
        body_d = ("#262E72", "#141A4A", "#444E98", "#0A1032")
        pip_c = ("#F0B95A", "#D29A44", "#FFE0A0", "#A67532")
        pip_hi = C.emission_mat("dice_pip_hi", "#FFF4D8", 1.35)
        sh_c = ("#0B0F2A", "#060921", "#182046", "#040612")
        body_em, pip_em = 0.20, 0.85
    body_m = W("dice_body", *body_c, emission=body_em, mottle_scale=1.9, mottle_detail=3.6, edge_fac=0.58, edge_blend=0.42,
               edge_lo=0.42, edge_hi=0.94, point_fac=0.12, bump=0.08, bump_scale=32.0, grain=0.18, rough=0.52, spec=0.24)
    body_side = W("dice_body_d", *body_d, emission=body_em * 0.9, mottle_scale=2.2, edge_fac=0.56, bump=0.08,
                  bump_scale=32.0, grain=0.18, rough=0.56, spec=0.20)
    pip_m = W("dice_pip", *pip_c, emission=pip_em, mottle_scale=4.2, edge_fac=0.48, edge_blend=0.40, point_fac=0.18,
              bump=0.07, bump_scale=36.0, grain=0.12, rough=0.40, spec=0.36,
              emit_from="final" if night else "wash")
    sh_m = W("dice_shadow", *sh_c, emission=0.10 if not night else 0.06, mottle_scale=4.0, edge_fac=0.30, bump=0.0,
             grain=0.10, rough=0.97, spec=0.02)
    L = 1.78
    h = L / 2.0
    rows = [1.40, -1.40]
    cols = [-2.80, 0.0, 2.80]
    rots = [-0.055, 0.045, -0.03, 0.035, -0.045, 0.025]
    verts = [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for k in range(6):
        top = DICE_ORDER[k]
        col = k % 3
        row = k // 3
        cx = cols[col]
        cy = rows[row]
        cz = h + 0.02
        e = C.add_empty("die_%d" % top, (cx, cy, cz), (0.0, 0.0, rots[k]), parent=root)
        # painted contact shadow on the transparent floor
        C.ellipsoid("die_sh_%d" % top, (cx - 0.07, cy + 0.045, 0.015), (h * 1.05, h * 1.05, 0.022), sh_m,
                    rot=(0.0, 0.0, rots[k]), wobble=0.06, seed=rng.uniform(0, 20), segs=30, rings=14, parent=root)
        C.mesh_obj("die_body_%d" % top, verts, faces, [body_m, body_side], loc=(0, 0, 0), parent=e, bevel=L * 0.105,
                   bevel_segs=5, smooth=True, weighted=True, mat_indices=[1, 0, 1, 1, 1, 1])
        a = 0.288 * L
        pr = 0.100 * L
        th = 0.56 * pr
        for kk, (ux, uy) in enumerate(DICE_PATTERNS[top]):
            px, py = ux * a, uy * a
            C.ellipsoid("die_%d_tp_%d" % (top, kk), (px, py, h - 0.012), (pr, pr, th), pip_m, wobble=0.035,
                        seed=rng.uniform(0, 20), segs=24, rings=14, parent=e)
            C.ellipsoid("die_%d_tg_%d" % (top, kk), (px - pr * 0.28, py + pr * 0.28, h - 0.012 + th * 0.86),
                        (pr * 0.28, pr * 0.23, th * 0.26), pip_hi, segs=12, rings=8, parent=e)
        ft = DICE_FRONT[top]
        af = 0.245 * L
        prf = 0.074 * L
        thf = 0.52 * prf
        for kk, (ux, uz) in enumerate(DICE_PATTERNS[ft]):
            C.ellipsoid("die_%d_fp_%d" % (top, kk), (ux * af, -(h - 0.012), uz * af), (prf, prf, thf), pip_m,
                        rot=(PI / 2.0, 0.0, 0.0), wobble=0.035, seed=rng.uniform(0, 20), segs=20, rings=10, parent=e)


# ============================================================================
#  TOKENS (512x512, shared): moss-green fox token (black) / cream-rose bunny token (white)
# ============================================================================
def build_token(side):
    rng = random.Random(SEED + (511 if side == "black" else 523))
    root = C.add_empty("tk_" + side, (0.0, 0.0, 0.0), (0.0, 0.0, 0.05))
    R = 2.02
    if side == "black":
        disc_c = ("#33604A", "#204233", "#568C6E", "#142A22")
        disc_d = ("#254B3A", "#163326", "#40755C", "#0E2018")
        rim_c = ("#E9B24E", "#C98A32", "#F9D98A", "#A56A24")
        em_c = ("#FFF3DC", "#EFD9B4", "#FFFBF0", "#D2B688")
        em2_c = ("#F4E2C2", "#E0C79E", "#FFF6E6", "#C0A074")
        dark_c = ("#203C30", "#122620", "#3A5E4C", "#0A1812")
        rose_c = ("#EE9AA2", "#D47A88", "#FCD0D2", "#B65C6E")
        honey_c = ("#F3C56B", "#D9A44E", "#FFE5A8", "#B9823C")
        sh_c = ("#6E5236", "#5A4028", "#8A6A48", "#4A3420")
        disc_em = 0.22
    else:
        disc_c = ("#FBF0D8", "#E9D5B0", "#FFFBF0", "#C9A97A")
        disc_d = ("#EFDDBE", "#D8BE94", "#FBF1DE", "#B5966A")
        rim_c = ("#E8A0A8", "#D47A88", "#FBD0D2", "#B65C6E")
        em_c = ("#D98A98", "#BE6E80", "#F5B4BE", "#9A4E62")
        em2_c = ("#CF7B8C", "#B45F74", "#EE9FAC", "#8E4258")
        dark_c = ("#8E3448", "#6A2232", "#B6546A", "#4E1622")
        rose_c = ("#B45F74", "#964860", "#D98A9A", "#7A344A")
        honey_c = ("#E9B24E", "#C98A32", "#F9D98A", "#A56A24")
        sh_c = ("#B08A62", "#96724E", "#C8A680", "#7E5E3E")
        disc_em = 0.26
    disc = W("tk_%s_disc" % side, *disc_c, emission=disc_em, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.56,
             edge_blend=0.40, edge_lo=0.42, edge_hi=0.94, point_fac=0.22, bump=0.10, bump_scale=32.0, grain=0.20,
             rough=0.72, spec=0.16)
    disc_d = W("tk_%s_discd" % side, *disc_d, emission=disc_em * 0.9, mottle_scale=2.0, edge_fac=0.54, bump=0.10,
               bump_scale=32.0, grain=0.22, rough=0.76, spec=0.14)
    rim = W("tk_%s_rim" % side, *rim_c, emission=0.38, mottle_scale=4.0, edge_fac=0.42, bump=0.05, grain=0.14,
            rough=0.60, spec=0.28)
    sh = W("tk_%s_sh" % side, *sh_c, emission=0.10, mottle_scale=4.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.97,
           spec=0.02)
    # painted contact shadow
    C.ellipsoid("tk_%s_sh" % side, (-0.10, -0.10, 0.012), (R * 0.97, R * 0.97, 0.03), sh, wobble=0.04, seed=2.5,
                segs=44, rings=20, parent=root)
    # thick rounded clay disc
    prof = [(0.0, 0.0), (R - 0.08, 0.0), (R, 0.05), (R, 0.34), (R - 0.04, 0.41), (R - 0.14, 0.455), (R - 0.45, 0.475),
            (0.0, 0.48)]
    C.lathe("tk_%s_disc" % side, prof, disc, segs=64, loc=(0.0, 0.0, 0.0), wobble=0.012, seed=3.4, parent=root)
    # darker rim band + decorative top ring
    for zz, rr, rad, mat in ((0.20, R - 0.015, 0.075, disc_d), (0.486, 1.76, 0.052, rim)):
        pts = []
        for k in range(64):
            th = 2 * PI * k / 64
            w = 0.010 * math.sin(th * 5 + (0.4 if zz < 0.4 else 1.7))
            pts.append(((rr + w) * math.cos(th), (rr + w) * math.sin(th), zz))
        C.curve_obj("tk_%s_ring_%d" % (side, 0 if zz < 0.4 else 1), pts, rad, mat, parent=root, resolution=2, cyclic=True)
    # emblem materials
    em = W("tk_%s_em" % side, *em_c, emission=0.34, mottle_scale=2.2, mottle_detail=3.6, edge_fac=0.56, edge_blend=0.42,
           edge_lo=0.42, edge_hi=0.94, point_fac=0.14, bump=0.07, bump_scale=34.0, grain=0.14, rough=0.66, spec=0.20)
    em2 = W("tk_%s_em2" % side, *em2_c, emission=0.36, mottle_scale=2.4, edge_fac=0.52, bump=0.07, bump_scale=34.0,
            grain=0.14, rough=0.68, spec=0.18)
    dark = W("tk_%s_dark" % side, *dark_c, emission=0.20, mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.12,
             rough=0.42, spec=0.40)
    rose = W("tk_%s_rose" % side, *rose_c, emission=0.34, mottle_scale=3.6, edge_fac=0.50, bump=0.05, grain=0.12,
             rough=0.66, spec=0.20)
    honey = W("tk_%s_honey" % side, *honey_c, emission=0.70, mottle_scale=4.0, edge_fac=0.44, bump=0.05, grain=0.12,
              rough=0.56, spec=0.30)
    glint = C.emission_mat("tk_%s_glint" % side, "#FFFBF0", 1.9)
    if side == "black":
        # --- little moss fox (cream emblem on dark green disc) ---
        for sgn in (-1.0, 1.0):
            rz = -sgn * 0.42
            C.ellipsoid("tk_fox_ear_%d" % int(sgn), (sgn * 0.60, 0.66, 0.545), (0.30, 0.58, 0.16), em, rot=(0.0, 0.0, rz),
                        wobble=0.05, seed=rng.uniform(0, 20), segs=26, rings=14, parent=root)
            C.ellipsoid("tk_fox_earin_%d" % int(sgn), (sgn * 0.59, 0.70, 0.605), (0.14, 0.32, 0.085), rose,
                        rot=(0.0, 0.0, rz), wobble=0.05, seed=rng.uniform(0, 20), segs=20, rings=12, parent=root)
            C.ellipsoid("tk_fox_cheek_%d" % int(sgn), (sgn * 0.62, -0.32, 0.52), (0.36, 0.32, 0.16), em,
                        wobble=0.05, seed=rng.uniform(0, 20), segs=26, rings=14, parent=root)
            C.ellipsoid("tk_fox_eye_%d" % int(sgn), (sgn * 0.32, -0.10, 0.635), (0.105, 0.125, 0.075), dark,
                        wobble=0.04, seed=rng.uniform(0, 20), segs=20, rings=12, parent=root)
            C.ellipsoid("tk_fox_gl_%d" % int(sgn), (sgn * 0.30, -0.075, 0.70), (0.040, 0.040, 0.030), glint,
                        segs=12, rings=8, parent=root)
            C.ellipsoid("tk_fox_blush_%d" % int(sgn), (sgn * 0.64, -0.28, 0.60), (0.15, 0.105, 0.045), rose,
                        rot=(0.0, 0.0, sgn * 0.25), segs=18, rings=10, parent=root)
        C.ellipsoid("tk_fox_head", (0.0, 0.00, 0.515), (0.88, 0.78, 0.19), em, wobble=0.03, seed=5.0, segs=36, rings=18,
                    parent=root)
        C.ellipsoid("tk_fox_muzzle", (0.0, -0.40, 0.545), (0.46, 0.38, 0.17), em2, wobble=0.04, seed=7.0, segs=30,
                    rings=16, parent=root)
        C.ellipsoid("tk_fox_nose", (0.0, -0.585, 0.625), (0.135, 0.095, 0.095), dark, wobble=0.04, seed=8.0, segs=22,
                    rings=12, parent=root)
        C.ellipsoid("tk_fox_mark", (0.0, 0.30, 0.685), (0.085, 0.105, 0.05), honey, rot=(0.0, 0.0, 0.0), segs=18,
                    rings=10, parent=root)
    else:
        # --- little cream-rose bunny (rose emblem on cream disc) ---
        for sgn in (-1.0, 1.0):
            rz = -sgn * 0.12
            C.ellipsoid("tk_bun_ear_%d" % int(sgn), (sgn * 0.36, 0.72, 0.545), (0.27, 0.64, 0.16), em, rot=(0.0, 0.0, rz),
                        wobble=0.05, seed=rng.uniform(0, 20), segs=28, rings=16, parent=root)
            C.ellipsoid("tk_bun_earin_%d" % int(sgn), (sgn * 0.36, 0.74, 0.605), (0.135, 0.42, 0.085), em2,
                        rot=(0.0, 0.0, rz), wobble=0.05, seed=rng.uniform(0, 20), segs=22, rings=12, parent=root)
            C.ellipsoid("tk_bun_cheek_%d" % int(sgn), (sgn * 0.58, -0.42, 0.52), (0.34, 0.30, 0.16), em,
                        wobble=0.05, seed=rng.uniform(0, 20), segs=26, rings=14, parent=root)
            C.ellipsoid("tk_bun_eye_%d" % int(sgn), (sgn * 0.30, -0.22, 0.635), (0.10, 0.12, 0.075), dark,
                        wobble=0.04, seed=rng.uniform(0, 20), segs=20, rings=12, parent=root)
            C.ellipsoid("tk_bun_gl_%d" % int(sgn), (sgn * 0.28, -0.195, 0.70), (0.040, 0.040, 0.030), glint,
                        segs=12, rings=8, parent=root)
            C.ellipsoid("tk_bun_blush_%d" % int(sgn), (sgn * 0.58, -0.36, 0.60), (0.145, 0.10, 0.045), rose,
                        rot=(0.0, 0.0, sgn * 0.20), segs=18, rings=10, parent=root)
        C.ellipsoid("tk_bun_head", (0.0, -0.16, 0.515), (0.82, 0.76, 0.19), em, wobble=0.03, seed=5.0, segs=36,
                    rings=18, parent=root)
        C.ellipsoid("tk_bun_muzzle", (0.0, -0.52, 0.545), (0.42, 0.34, 0.17), em2, wobble=0.04, seed=7.0, segs=30,
                    rings=16, parent=root)
        C.ellipsoid("tk_bun_nose", (0.0, -0.63, 0.625), (0.085, 0.07, 0.07), dark, wobble=0.04, seed=8.0, segs=22,
                    rings=12, parent=root)
    # small gold dot at the bottom of the disc (both tokens)
    C.ellipsoid("tk_%s_dot" % side, (0.0, -1.52, 0.492), (0.095, 0.095, 0.05), honey, rot=(0.0, 0.0, 0.785), segs=18,
                rings=10, parent=root)


# ============================================================================
#  BUILDINGS: mono_house (red-roof cottage) + mono_hotel (two-storey inn with sign)
# ============================================================================
def building_mats():
    M = {}
    M["wall"] = W("b_wall", "#FBF0D8", "#E8D3AC", "#FFFBF2", "#C7A878", emission=0.22, mottle_scale=1.8, mottle_detail=4.0,
                  edge_fac=0.52, edge_blend=0.40, point_fac=0.10, bump=0.10, bump_scale=34.0, grain=0.18)
    M["wall_d"] = W("b_wall_d", "#EAD6B4", "#D2B98C", "#F8ECD6", "#B89A6E", emission=0.18, mottle_scale=2.0, edge_fac=0.50,
                    bump=0.10, bump_scale=34.0, grain=0.18)
    M["roof"] = W("b_roof", "#CC5F4E", "#A3433A", "#EC8E78", "#7E2F2A", emission=0.17, mottle_scale=2.2, mottle_detail=3.6,
                  edge_fac=0.56, edge_blend=0.42, point_fac=0.16, bump=0.11, bump_scale=28.0, grain=0.24, rough=0.86,
                  spec=0.10)
    M["roof_d"] = W("b_roof_d", "#A3433A", "#7E2F2A", "#CC5F4E", "#5E2220", emission=0.15, mottle_scale=2.4, edge_fac=0.52,
                    bump=0.10, bump_scale=28.0, grain=0.24, rough=0.86, spec=0.10)
    M["roofline"] = W("b_roofline", "#F2A98E", "#E08A70", "#FFD0B8", "#C86A50", emission=0.28, mottle_scale=4.0,
                      edge_fac=0.40, bump=0.04, grain=0.14, rough=0.78, spec=0.16)
    M["trim"] = W("b_trim", "#D99B5C", "#B9763F", "#EDB879", "#96582E", emission=0.20, mottle_scale=2.6, edge_fac=0.52,
                  edge_blend=0.40, point_fac=0.20, bump=0.10, bump_scale=30.0, grain=0.22, rough=0.82, spec=0.12)
    M["trim_d"] = W("b_trim_d", "#B9763F", "#96582E", "#D99B5C", "#7A4524", emission=0.18, mottle_scale=2.8, edge_fac=0.50,
                    bump=0.10, bump_scale=30.0, grain=0.22)
    M["door"] = W("b_door", "#C97F45", "#A45F2E", "#E5A46A", "#7E4420", emission=0.18, mottle_scale=2.8, edge_fac=0.56,
                  edge_blend=0.42, point_fac=0.18, bump=0.10, bump_scale=30.0, grain=0.22, rough=0.80, spec=0.14)
    M["glass"] = W("b_glass", "#F8D27E", "#E3AE52", "#FFF0C4", "#C88C3C", emission=0.60, mottle_scale=2.4, mottle_detail=2.6,
                   edge_fac=0.62, edge_blend=0.42, edge_lo=0.40, edge_hi=0.92, point_fac=0.0, bump=0.04, grain=0.10,
                   rough=0.42, spec=0.26, emit_from="final")
    M["mull"] = W("b_mull", "#E9B26A", "#C58A3E", "#F8D28E", "#9C682C", emission=0.30, mottle_scale=4.0, edge_fac=0.42,
                  bump=0.04, grain=0.14, rough=0.74, spec=0.18)
    M["gold"] = W("b_gold", "#E9B24E", "#C98A32", "#F9D98A", "#A56A24", emission=0.36, mottle_scale=4.0, edge_fac=0.44,
                  bump=0.05, grain=0.14, rough=0.58, spec=0.30)
    M["chim"] = W("b_chim", "#C77A46", "#A45B32", "#E2A06E", "#7E4224", emission=0.18, mottle_scale=2.6, edge_fac=0.54,
                  edge_blend=0.42, point_fac=0.16, bump=0.11, bump_scale=30.0, grain=0.24, rough=0.84, spec=0.10)
    M["smoke"] = W("b_smoke", "#FFF6E4", "#E8DCC8", "#FFFFFF", "#D0C0A8", emission=0.44, mottle_scale=2.0, edge_fac=0.38,
                   bump=0.04, grain=0.08, rough=0.98, spec=0.02)
    M["mound"] = W("b_mound", "#7FAE72", "#5A8F62", "#A9CF98", "#3E6E4E", emission=0.18, mottle_scale=1.9, mottle_detail=4.0,
                   edge_fac=0.55, edge_blend=0.42, point_fac=0.20, bump=0.12, bump_scale=26.0, grain=0.22)
    M["stone"] = W("b_stone", "#EFE2C6", "#D6C4A0", "#FBF3E0", "#BBA47C", emission=0.22, mottle_scale=2.6, edge_fac=0.50,
                   bump=0.08, bump_scale=34.0, grain=0.16, rough=0.80, spec=0.12)
    M["deed"] = W("b_deed", "#FAEFD6", "#EAD8B4", "#FFFAEC", "#CDB183", emission=0.28, mottle_scale=1.8, mottle_detail=3.8,
                  edge_fac=0.50, edge_blend=0.40, point_fac=0.0, bump=0.07, bump_scale=36.0, grain=0.14, rough=0.86,
                  spec=0.10)
    M["berry"] = W("b_berry", "#D9616F", "#B54559", "#F59CA6", "#7E2A40", emission=0.32, mottle_scale=3.6, edge_fac=0.52,
                   bump=0.06, grain=0.14, rough=0.68, spec=0.18)
    M["honey"] = W("b_honey", "#F3C56B", "#D9A44E", "#FFE5A8", "#B9823C", emission=0.40, mottle_scale=3.8, edge_fac=0.46,
                   bump=0.05, grain=0.14, rough=0.66, spec=0.20)
    M["leaf"] = W("b_leaf", "#6FAE7A", "#4C8A64", "#A2CF96", "#356B4E", emission=0.22, mottle_scale=3.4, edge_fac=0.52,
                  bump=0.08, grain=0.20)
    M["leaf2"] = W("b_leaf2", "#86BE84", "#5F9C6E", "#B8DBA4", "#427A56", emission=0.24, mottle_scale=3.4, edge_fac=0.50,
                   bump=0.08, grain=0.20)
    M["stargold"] = W("b_stargold", "#D98A2E", "#B56A20", "#F0B458", "#8E5018", emission=0.26, mottle_scale=4.0,
                      edge_fac=0.44, bump=0.05, grain=0.14, rough=0.58, spec=0.26)
    M["glint"] = C.emission_mat("b_glint", "#FFF8E0", 1.35)
    return M


def mound_details(M, root, mx, my, mz, mrx, mry, mrz, rng, tufts, flowers, step=None, path=None, cloud=None):
    """Grass tufts / tiny blossoms / step stone / path dots on a mossy mound."""
    def mz_at(x, y):
        u = (x - mx) / mrx
        v = (y - my) / mry
        q = 1.0 - u * u - v * v
        return mz + mrz * math.sqrt(q) if q > 0 else mz
    for k, (gx, gy, sc) in enumerate(tufts):
        grass_tuft("gr_tuft_%d" % k, root, gx, gy, mz_at(gx, gy) - 0.02, sc, M["leaf"], M["leaf2"], rng)
    for k, (gx, gy, em) in enumerate(flowers):
        zz = mz_at(gx, gy)
        fm = M["berry"] if em else M["honey"]
        C.ellipsoid("gr_flower_%d" % k, (gx, gy, zz + 0.075), (0.085, 0.082, 0.065), fm, wobble=0.08,
                    seed=rng.uniform(0, 20), segs=18, rings=10, parent=root)
        C.ellipsoid("gr_flower_c_%d" % k, (gx, gy, zz + 0.118), (0.042, 0.042, 0.036), M["honey"], segs=14, rings=8, parent=root)
    if step is not None:
        sx, sy, rz = step
        C.make_slab("gr_step", 0.56, 0.32, 0.085, 0.085, M["stone"], M["stone"], loc=(sx, sy, mz_at(sx, sy) + 0.03),
                    rot=(-0.40, 0.0, rz), parent=root, bevel=0.028, bevel_segs=3, n=8, wobble=0.006, rng=rng)
    if path is not None:
        for k, (px, py, r) in enumerate(path):
            C.ellipsoid("gr_path_%d" % k, (px, py, 0.052), (r, r * 0.92, 0.022), M["honey"], wobble=0.06,
                        seed=rng.uniform(0, 20), segs=16, rings=8, parent=root)


def build_house():
    rng = random.Random(SEED + 601)
    M = building_mats()
    root = C.add_empty("house_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.06))
    # mossy knoll
    MX, MY, MZ, MRX, MRY, MRZ = 0.0, 0.42, 0.16, 2.05, 1.48, 0.62
    C.ellipsoid("hs_mound", (MX, MY, MZ), (MRX, MRY, MRZ), M["mound"], wobble=0.032, seed=4.2, subsurf=1, segs=44,
                rings=26, parent=root)
    hr = C.add_empty("hs_house", (0.0, 0.50, 0.42), (-0.32, 0.0, 0.0), parent=root)
    # plinth
    C.make_slab("hs_plinth", 2.45, 1.58, 0.16, 0.16, M["trim"], M["trim_d"], loc=(0, 0, 0.08), parent=hr, bevel=0.04,
                bevel_segs=3, n=8, wobble=0.006, rng=rng)
    # pentagon gable wall
    W2, D2 = 1.05, 0.625
    prof = [(-W2, 0.12), (W2, 0.12), (W2, 1.14), (0.0, 1.86), (-W2, 1.14)]
    verts = [(x, -D2, z) for x, z in prof] + [(x, D2, z) for x, z in prof]
    n = 5
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    C.mesh_obj("hs_wall", verts, faces, M["wall"], parent=hr, smooth=True, bevel=0.060, bevel_segs=3, weighted=True)
    # red roof slabs
    gable_roof("hs_roof", hr, RX=1.30, RYF=-0.64, RYB=0.86, zR=1.94, zE=1.02, th=0.16, mat=M["roof"], bevel=0.052)
    C.tube("hs_ridge", [(-1.33, 0.11, 1.90), (-0.80, 0.11, 1.945), (0.0, 0.11, 1.955), (0.80, 0.11, 1.945),
                        (1.33, 0.11, 1.90)], [0.045, 0.078, 0.084, 0.078, 0.045], M["gold"], segs=12, steps=4, parent=hr)
    for side in (-1.0, 1.0):
        for ti, t in enumerate((0.32, 0.58, 0.84)):
            xc = side * (t * 1.30 + 0.016)
            zc = 1.94 - 0.92 * t + 0.026
            pts = [(xc + 0.012 * math.sin(s / 14.0 * 7.0 + ti * 1.3 + side), -0.58 + 1.38 * s / 14.0,
                    zc + 0.010 * math.sin(s / 14.0 * 6.0 + ti * 0.9 + side * 0.7)) for s in range(15)]
            C.curve_obj("hs_tile_%s_%d" % ("L" if side < 0 else "R", ti), pts, 0.025, M["roofline"], parent=hr, resolution=2)
    # chimney + cap + smoke
    C.make_slab("hs_chimney", 0.32, 0.30, 0.72, 0.07, M["chim"], M["chim"], loc=(0.66, 0.20, 1.78), parent=hr, bevel=0.035,
                bevel_segs=3, n=6, wobble=0.006, rng=rng)
    C.make_slab("hs_chimcap", 0.42, 0.40, 0.105, 0.07, M["trim"], M["trim_d"], loc=(0.66, 0.20, 2.16), parent=hr,
                bevel=0.032, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    smoke_puffs("hs_smoke", hr, (0.69, 0.20, 2.31), M["smoke"], ((0.13, 0.12, 0.10), (0.17, 0.155, 0.13), (0.20, 0.18, 0.15)),
                ((0.0, 0.0, 0.0), (0.12, 0.02, 0.19), (0.26, 0.04, 0.37)))
    # timber posts, beam, bargeboards on the facade
    YF = -0.655
    for sx in (-0.985, 0.985):
        C.tube("hs_post_%s" % ("L" if sx < 0 else "R"), [(sx, YF, 0.13), (sx + 0.006, YF, 0.60), (sx, YF, 1.13)],
               [0.052, 0.058, 0.052], M["trim"], segs=10, steps=4, parent=hr)
    C.tube("hs_beam", [(-1.01, YF, 1.135), (-0.5, YF, 1.128), (0.0, YF, 1.135), (0.5, YF, 1.128), (1.01, YF, 1.135)],
           [0.050, 0.054, 0.056, 0.054, 0.050], M["trim"], segs=10, steps=4, parent=hr)
    C.tube("hs_barge", [(-1.07, YF, 1.12), (-0.56, YF, 1.48), (0.0, YF, 1.845), (0.56, YF, 1.48), (1.07, YF, 1.12)],
           [0.046, 0.052, 0.056, 0.052, 0.046], M["trim"], segs=10, steps=4, parent=hr)
    # door + window + flower box + attic round window
    door_unit(hr, "hs_door", -0.40, 0.53, 0.45, 0.74, -0.625, M["trim_d"], M["trim_d"], M["door"], M["glass"], M["gold"], rng)
    window_unit(hr, "hs_win", 0.45, 0.60, 0.72, 0.62, -0.625, M["trim_d"], M["trim_d"], M["glass"], M["mull"], M["glint"], rng)
    C.make_slab("hs_fbox", 0.86, 0.20, 0.155, 0.06, M["trim"], M["trim_d"], loc=(0.45, -0.735, 0.20), parent=hr, bevel=0.03,
                bevel_segs=3, n=8, wobble=0.004, rng=rng)
    for k, (dx, col) in enumerate(((-0.28, 1), (-0.11, 0), (0.07, 1), (0.25, 0))):
        C.ellipsoid("hs_fb_leaf_%d" % k, (0.45 + dx, -0.745, 0.295), (0.095, 0.070, 0.050), M["leaf"],
                    rot=(0.2, 0.1, 0.4 * (1 if k % 2 else -1)), segs=16, rings=8, parent=hr)
        fm = M["berry"] if col else M["honey"]
        C.ellipsoid("hs_fb_flower_%d" % k, (0.45 + dx + 0.02, -0.762, 0.345), (0.062, 0.058, 0.050), fm, wobble=0.08,
                    seed=rng.uniform(0, 20), segs=16, rings=8, parent=hr)
    C.ellipsoid("hs_attic_frame", (0.0, -0.642, 1.46), (0.175, 0.050, 0.175), M["trim_d"], segs=24, rings=12, parent=hr)
    C.ellipsoid("hs_attic_glass", (0.0, -0.672, 1.46), (0.122, 0.040, 0.122), M["glass"], segs=24, rings=12, parent=hr)
    for k, rz in enumerate((0.0, PI / 2.0)):
        C.ellipsoid("hs_attic_mull_%d" % k, (0.0, -0.714, 1.46), (0.118, 0.018, 0.022), M["mull"], rot=(0.0, 0.0, rz), segs=14,
                    rings=8, parent=hr)
    # wordless hanging sign (gold star) on the right
    C.tube("hs_sign_arm", [(0.95, -0.64, 1.16), (1.20, -0.64, 1.24), (1.42, -0.64, 1.22)], [0.05, 0.048, 0.042], M["gold"],
           segs=10, steps=4, parent=hr)
    C.tube("hs_sign_hook", [(1.32, -0.64, 1.22), (1.32, -0.64, 1.08)], [0.036, 0.032], M["trim"], segs=8, steps=3, parent=hr)
    C.make_slab("hs_sign", 0.46, 0.44, 0.085, 0.11, M["deed"], M["trim"], loc=(1.32, -0.665, 0.89), rot=(PI / 2.0, 0.0, 0.0),
                parent=hr, bevel=0.026, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    bpts = C.round_rect_outline(0.38, 0.36, 0.08, n=6)
    C.curve_obj("hs_sign_border", [(x, -0.712, 0.89 + y) for x, y in bpts], 0.020, M["trim_d"], parent=hr, resolution=2, cyclic=True)
    for k, rz in enumerate((0.0, PI / 2.0, PI / 4.0)):
        C.ellipsoid("hs_sign_star_%d" % k, (1.32, -0.718, 0.89), (0.115 if k < 2 else 0.066, 0.05 if k < 2 else 0.066, 0.04),
                    M["stargold"], rot=(PI / 2.0, 0.0, rz), segs=16, rings=8, parent=hr)
    # knoll dressing (no tray floor here: keep everything on the mound surface)
    mound_details(M, root, MX, MY, MZ, MRX, MRY, MRZ, rng,
                  tufts=((1.20, 0.02, 1.0), (1.48, 0.58, 0.85), (0.55, -0.46, 0.85), (-1.28, 0.60, 0.9), (-1.42, 0.02, 0.8)),
                  flowers=((1.34, 0.32, 1), (0.76, -0.52, 0), (-1.48, 0.28, 1), (-1.10, 0.74, 0)),
                  step=(-0.24, -0.34, 0.04), path=None)


def build_hotel():
    rng = random.Random(SEED + 613)
    M = building_mats()
    root = C.add_empty("hotel_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.05))
    MX, MY, MZ, MRX, MRY, MRZ = 0.0, 0.42, 0.16, 2.30, 1.62, 0.64
    C.ellipsoid("ht_mound", (MX, MY, MZ), (MRX, MRY, MRZ), M["mound"], wobble=0.032, seed=5.2, subsurf=1, segs=46,
                rings=28, parent=root)
    hr = C.add_empty("ht_building", (0.0, 0.48, 0.46), (-0.30, 0.0, 0.0), parent=root)
    # plinth
    C.make_slab("ht_plinth", 2.60, 1.66, 0.16, 0.17, M["trim"], M["trim_d"], loc=(0, 0, 0.08), parent=hr, bevel=0.04,
                bevel_segs=3, n=8, wobble=0.006, rng=rng)
    # ---- lower storey (box slab, front at y=-0.675) ----
    YF0 = -0.675
    C.make_slab("ht_lower", 2.32, 1.04, 1.35, 0.15, M["wall"], M["wall_d"], loc=(0.0, 0.0, 0.52), rot=(PI / 2.0, 0.0, 0.0),
                parent=hr, bevel=0.050, bevel_segs=3, n=10, wobble=0.006, rng=rng)
    # lower corner posts + top beam
    for sx in (-1.08, 1.08):
        C.tube("ht_lpost_%s" % ("L" if sx < 0 else "R"), [(sx, YF0 - 0.02, 0.07), (sx + 0.006, YF0 - 0.02, 0.52),
                                                           (sx, YF0 - 0.02, 1.00)], [0.052, 0.060, 0.052], M["trim"],
               segs=10, steps=4, parent=hr)
    C.tube("ht_lbeam", [(-1.10, YF0 - 0.02, 1.005), (-0.55, YF0 - 0.02, 0.996), (0.0, YF0 - 0.02, 1.005),
                        (0.55, YF0 - 0.02, 0.996), (1.10, YF0 - 0.02, 1.005)], [0.048, 0.052, 0.054, 0.052, 0.048],
           M["trim"], segs=10, steps=4, parent=hr)
    # lower door + big shop window + flower box
    door_unit(hr, "ht_door", -0.48, 0.46, 0.46, 0.74, YF0, M["trim_d"], M["trim_d"], M["door"], M["glass"], M["gold"], rng)
    window_unit(hr, "ht_win", 0.46, 0.53, 0.68, 0.56, YF0, M["trim_d"], M["trim_d"], M["glass"], M["mull"], M["glint"], rng)
    C.make_slab("ht_fbox", 0.82, 0.19, 0.15, 0.06, M["trim"], M["trim_d"], loc=(0.46, -0.775, 0.155), parent=hr, bevel=0.03,
                bevel_segs=3, n=8, wobble=0.004, rng=rng)
    for k, (dx, col) in enumerate(((-0.26, 1), (-0.09, 0), (0.08, 1), (0.25, 0))):
        C.ellipsoid("ht_fb_leaf_%d" % k, (0.46 + dx, -0.785, 0.245), (0.090, 0.065, 0.048), M["leaf"],
                    rot=(0.2, 0.1, 0.4 * (1 if k % 2 else -1)), segs=16, rings=8, parent=hr)
        fm = M["berry"] if col else M["honey"]
        C.ellipsoid("ht_fb_flower_%d" % k, (0.46 + dx + 0.02, -0.80, 0.295), (0.060, 0.056, 0.048), fm, wobble=0.08,
                    seed=rng.uniform(0, 20), segs=16, rings=8, parent=hr)
    # ---- little red eave / pent roof between the two storeys ----
    C.make_slab("ht_eave", 2.64, 1.70, 0.13, 0.17, M["roof"], M["roof_d"], loc=(0.0, 0.0, 1.060), parent=hr, bevel=0.052,
                bevel_segs=3, n=10, wobble=0.008, rng=rng)
    # ---- upper storey: pentagon gable prism, front at y=-0.525 ----
    W2u, D2u = 0.86, 0.525
    prof = [(-W2u, 1.10), (W2u, 1.10), (W2u, 1.84), (0.0, 2.36), (-W2u, 1.84)]
    verts = [(x, -D2u, z) for x, z in prof] + [(x, D2u, z) for x, z in prof]
    n = 5
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    C.mesh_obj("ht_upper", verts, faces, M["wall"], parent=hr, smooth=True, bevel=0.055, bevel_segs=3, weighted=True)
    # upper timber posts + beam + bargeboards
    YFu = -0.55
    for sx in (-0.815, 0.815):
        C.tube("ht_upost_%s" % ("L" if sx < 0 else "R"), [(sx, YFu, 1.12), (sx + 0.005, YFu, 1.48), (sx, YFu, 1.83)],
               [0.046, 0.050, 0.046], M["trim"], segs=10, steps=4, parent=hr)
    C.tube("ht_ubeam", [(-0.84, YFu, 1.835), (-0.42, YFu, 1.828), (0.0, YFu, 1.835), (0.42, YFu, 1.828), (0.84, YFu, 1.835)],
           [0.042, 0.046, 0.048, 0.046, 0.042], M["trim"], segs=10, steps=4, parent=hr)
    C.tube("ht_ubarge", [(-0.88, YFu, 1.83), (-0.46, YFu, 2.10), (0.0, YFu, 2.355), (0.46, YFu, 2.10), (0.88, YFu, 1.83)],
           [0.040, 0.046, 0.050, 0.046, 0.040], M["trim"], segs=10, steps=4, parent=hr)
    # upper roof slabs + gold ridge + tile rows
    gable_roof("ht_roof", hr, RX=1.08, RYF=-0.54, RYB=0.68, zR=2.44, zE=1.82, th=0.14, mat=M["roof"], bevel=0.050)
    C.tube("ht_ridge", [(-1.11, 0.07, 2.40), (-0.66, 0.07, 2.43), (0.0, 0.07, 2.44), (0.66, 0.07, 2.43), (1.11, 0.07, 2.40)],
           [0.042, 0.070, 0.076, 0.070, 0.042], M["gold"], segs=12, steps=4, parent=hr)
    for side in (-1.0, 1.0):
        for ti, t in enumerate((0.34, 0.66)):
            xc = side * (t * 1.08 + 0.014)
            zc = 2.44 - 0.62 * t + 0.022
            pts = [(xc + 0.010 * math.sin(s / 10.0 * 7.0 + ti * 1.3 + side), -0.50 + 1.12 * s / 10.0,
                    zc + 0.008 * math.sin(s / 10.0 * 6.0 + ti * 0.9 + side * 0.7)) for s in range(11)]
            C.curve_obj("ht_tile_%s_%d" % ("L" if side < 0 else "R", ti), pts, 0.022, M["roofline"], parent=hr, resolution=2)
    # two small glowing upper windows
    for k, wx in enumerate((-0.42, 0.42)):
        window_unit(hr, "ht_uwin_%d" % k, wx, 1.50, 0.35, 0.39, -0.525, M["trim_d"], M["trim_d"], M["glass"], M["mull"],
                    M["glint"], rng)
    # attic round window in the gable
    C.ellipsoid("ht_attic_frame", (0.0, -0.543, 1.99), (0.160, 0.045, 0.160), M["trim_d"], segs=24, rings=12, parent=hr)
    C.ellipsoid("ht_attic_glass", (0.0, -0.572, 1.99), (0.108, 0.036, 0.108), M["glass"], segs=24, rings=12, parent=hr)
    for k, rz in enumerate((0.0, PI / 2.0)):
        C.ellipsoid("ht_attic_mull_%d" % k, (0.0, -0.607, 1.99), (0.104, 0.016, 0.020), M["mull"], rot=(0.0, 0.0, rz), segs=14,
                    rings=8, parent=hr)
    # chimney + cap + smoke
    C.make_slab("ht_chimney", 0.28, 0.26, 0.62, 0.06, M["chim"], M["chim"], loc=(0.56, 0.15, 2.22), parent=hr, bevel=0.032,
                bevel_segs=3, n=6, wobble=0.006, rng=rng)
    C.make_slab("ht_chimcap", 0.38, 0.36, 0.10, 0.06, M["trim"], M["trim_d"], loc=(0.56, 0.15, 2.55), parent=hr, bevel=0.030,
                bevel_segs=3, n=8, wobble=0.004, rng=rng)
    smoke_puffs("ht_smoke", hr, (0.60, 0.15, 2.69), M["smoke"], ((0.11, 0.10, 0.09), (0.145, 0.13, 0.11), (0.17, 0.15, 0.13)),
                ((0.0, 0.0, 0.0), (0.10, 0.02, 0.16), (0.22, 0.04, 0.31)))
    # wordless hanging sign with gold star (right side, over the lawn)
    C.tube("ht_sign_arm", [(0.86, -0.58, 1.86), (1.14, -0.58, 1.94), (1.44, -0.58, 1.92)], [0.048, 0.046, 0.040], M["gold"],
           segs=10, steps=4, parent=hr)
    for k, hx in enumerate((1.20, 1.38)):
        C.tube("ht_sign_hook_%d" % k, [(hx, -0.58, 1.92), (hx, -0.58, 1.78)], [0.030, 0.028], M["trim"], segs=8, steps=2,
               parent=hr)
    C.make_slab("ht_sign", 0.48, 0.46, 0.085, 0.11, M["deed"], M["trim"], loc=(1.29, -0.605, 1.57), rot=(PI / 2.0, 0.0, 0.0),
                parent=hr, bevel=0.026, bevel_segs=3, n=8, wobble=0.004, rng=rng)
    bpts = C.round_rect_outline(0.38, 0.36, 0.085, n=6)
    C.curve_obj("ht_sign_border", [(x, -0.652, 1.57 + y) for x, y in bpts], 0.021, M["trim_d"], parent=hr, resolution=2, cyclic=True)
    for k, rz in enumerate((0.0, PI / 2.0, PI / 4.0)):
        C.ellipsoid("ht_sign_star_%d" % k, (1.29, -0.658, 1.57), (0.120 if k < 2 else 0.068, 0.05 if k < 2 else 0.068, 0.04),
                    M["stargold"], rot=(PI / 2.0, 0.0, rz), segs=16, rings=8, parent=hr)
    # knoll dressing
    mound_details(M, root, MX, MY, MZ, MRX, MRY, MRZ, rng,
                  tufts=((1.36, -0.10, 1.0), (1.66, 0.50, 0.85), (0.70, -0.55, 0.85), (-1.42, 0.55, 0.9), (-1.58, -0.08, 0.8),
                         (1.02, 0.90, 0.8)),
                  flowers=((1.52, 0.22, 1), (0.90, -0.62, 0), (-1.60, 0.22, 1), (-1.22, 0.80, 0), (1.72, 0.84, 0)),
                  step=(-0.32, -0.40, 0.04), path=None)


def build_asset(key):
    spec = ASSETS[key]
    kind = spec["kind"]
    sub = spec["sub"]
    if kind == "icon":
        build_badge(key, sub)
    elif kind == "dice":
        build_dice_sheet(sub == "night")
    elif kind == "token":
        build_token(sub)
    elif kind == "building":
        if sub == "house":
            build_house()
        else:
            build_hotel()


# ============================================================================
#  frames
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


def fit_one(key, cam, res=320, samples=10, target=0.85):
    setup_scene(cam, (res, res), samples, night=False, lk=1.0)
    build_asset(key)
    bpy.context.view_layer.update()
    p = os.path.join(PREVIEW, "_fit_%s.png" % key)
    bpy.context.scene.render.filepath = p
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    bb = C.measure_bbox(p, 0.03)
    fr = C.refine_framing(cam, bb, res, res, target)
    fr["fit_bbox"] = list(bb)
    fr["kind"] = cam["kind"]
    log("FIT %s bbox=%s ortho=%.3f (%.1fs)" % (key, bb, fr["ortho"], time.time() - t0))
    return fr


def compute_frames():
    frames = {}
    ro = {}
    for key in ["mono_icon_%s" % n for n in ICON_NAMES]:
        ro[key] = fit_one(key, make_frame("icon"))
    common = max(ro[k]["ortho"] for k in ro)
    for k in ro:
        fr = dict(ro[k])
        fr["ortho"] = common
        frames[k] = fr
    log("ICONS common ortho=%.3f" % common)
    tb = fit_one("mono_token_black", make_frame("token"))
    frames["mono_token_black"] = tb
    frames["mono_token_white"] = dict(tb)
    frames["mono_house"] = fit_one("mono_house", make_frame("house"))
    frames["mono_hotel"] = fit_one("mono_hotel", make_frame("hotel"))
    d = make_frame("dice")
    frames["mono_dice_day"] = dict(d)
    frames["mono_dice_night"] = dict(d)
    return frames


# ============================================================================
#  post / resize / selfcheck (venv python children)
# ============================================================================
def run_post(raw, out, tm, check_dir=None):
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
    return stats


def _post_argv():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    d = {}
    i = 0
    while i < len(argv):
        if argv[i] in ("--post-only", "--resize", "--selfcheck"):
            i += 1
            continue
        if argv[i].startswith("--"):
            d[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    return d


def post_only():
    d = _post_argv()
    st = C.postprocess(d["in"], d["out"], d.get("subject", POST_SUBJECT), d.get("time", "day"), seed=SEED,
                       check_dir=d.get("check-dir"))
    print("POST_STATS " + json.dumps(st, ensure_ascii=False), flush=True)


def resize_rgba(im, size):
    import numpy as np
    from PIL import Image
    if isinstance(size, int):
        size = (size, size)
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255.0
    pm = np.concatenate([a[..., :3] * a[..., 3:4], a[..., 3:4]], axis=2)
    chans = [Image.fromarray(np.clip(pm[..., i] * 255.0 + 0.5, 0, 255).astype(np.uint8)).resize(size, Image.LANCZOS)
             for i in range(4)]
    r = [np.asarray(c).astype(np.float32) / 255.0 for c in chans]
    al = np.clip(r[3], 0.0, 1.0)
    rgb = np.stack(r[:3], axis=2) / np.maximum(al[..., None], 1e-4)
    rgb = np.clip(rgb, 0.0, 1.0)
    rgb[al < 0.004] = 0.0
    al[al < 0.004] = 0.0
    out = np.concatenate([rgb, al[..., None]], axis=2)
    return Image.fromarray(np.clip(out * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")


def resize_only():
    from PIL import Image
    d = _post_argv()
    im = Image.open(d["in"]).convert("RGBA")
    sz = d["size"]
    size = tuple(int(v) for v in sz.split("x")) if "x" in sz else int(sz)
    out = resize_rgba(im, size)
    os.makedirs(os.path.dirname(d["out"]), exist_ok=True)
    out.save(d["out"])
    print("RESIZE_OK %s %s" % (d["out"], out.size), flush=True)


def run_resize(src, dst, size):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cmd = [C.VENV_PY, os.path.abspath(__file__), "--resize", "--in", src, "--out", dst, "--size", str(size)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("resize failed (%s):\n%s\n%s" % (r.returncode, r.stdout[-800:], r.stderr[-1500:]))


# ============================================================================
#  run
# ============================================================================
def run_preview(key, fr, args):
    spec = ASSETS[key]
    res = spec["prev"]
    setup_scene(fr, res, args.samples, night=spec.get("night", False), lk=spec.get("lk", 1.0))
    build_asset(key)
    bpy.context.view_layer.update()
    raw = os.path.join(PREVIEW, "_raw_%s.png" % key)
    out = os.path.join(PREVIEW, "%s_preview.png" % key)
    sc = bpy.context.scene
    sc.render.filepath = raw
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    rend = time.time() - t0
    st = run_post(raw, out, spec.get("ptime", "day"))
    log("PREVIEW %s render=%.1fs -> %s" % (key, rend, out))


def run_final(key, fr, args, timings, details):
    spec = ASSETS[key]
    night = spec.get("night", False)
    res = spec["res"]
    t0 = time.time()
    setup_scene(fr, res, args.samples, night=night, lk=spec.get("lk", 1.0))
    build_asset(key)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    raw = os.path.join(RAW, "raw_%s.png" % key)
    sc.render.filepath = raw
    blend = os.path.join(BLEND, spec["blend"])
    if not args.no_blend:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        log("BLEND_SAVED %s" % blend)
        sc = bpy.context.scene
        sc.render.filepath = raw
        sc.render.resolution_x = res[0]
        sc.render.resolution_y = res[1]
        sc.cycles.samples = args.samples
        sc.render.threads_mode = "FIXED"
        sc.render.threads = THREADS
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t1
    log("RENDER_SECONDS %s %.2f" % (key, render_s))
    t2 = time.time()
    out = os.path.join(FINAL, spec["out"])
    sizes = {}
    if spec["kind"] == "building":
        posttmp = os.path.join(RAW, "post_%s_512.png" % key)
        stats = run_post(raw, posttmp, spec.get("ptime", "day"))
        W_, H_ = spec["final"]
        run_resize(posttmp, out, "%dx%d" % (W_, H_))
        ds = spec["ds"]
        dpath = os.path.join(SIZES, "%s_%d.png" % (key, ds))
        run_resize(out, dpath, ds)
        sizes[key] = dpath
        shutil.copyfile(posttmp, os.path.join(RAW, "post_%s.png" % key))
    else:
        stats = run_post(raw, out, spec.get("ptime", "day"))
        if key.startswith("mono_dice_"):
            dpath = os.path.join(SIZES, "%s_384x256.png" % key)
            run_resize(out, dpath, "384x256")
            sizes[key] = dpath
        elif key.startswith("mono_token_"):
            dpath = os.path.join(SIZES, "%s_160.png" % key)
            run_resize(out, dpath, 160)
            sizes[key] = dpath
        elif key.startswith("mono_icon_"):
            dpath = os.path.join(SIZES, "%s_128.png" % key)
            run_resize(out, dpath, 128)
            sizes[key] = dpath
    post_s = time.time() - t2
    total = time.time() - t0
    log("POST_SECONDS %s %.2f (incl. downsample)" % (key, post_s))
    timings[key] = round(total, 1)
    details[key] = {"total_seconds": round(total, 2), "render_seconds": round(render_s, 2),
                    "post_downsample_seconds": round(post_s, 2), "resolution": list(res), "samples": args.samples,
                    "engine": "CYCLES", "device": "CPU", "threads": THREADS, "night": night,
                    "raw": raw, "output": out, "blend": blend, "sizes": sizes, "stats": stats}
    merge_json(os.path.join(WORK, "timings.json"), {key: round(total, 1)})
    merge_json(os.path.join(WORK, "timings_detail.json"), {key: details[key]})
    log("DONE %s total=%.1fs render=%.1fs post+ds=%.1fs" % (key, total, render_s, post_s))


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


# ============================================================================
#  SELF-CHECK (venv python: PIL + numpy)
# ============================================================================
def _count_components(mask, rgb, min_area=60, max_area=6000):
    """4-connected components on a boolean mask (small images).
    Returns list of dicts with area, bbox w/h, fill ratio and mean colour (compact round blobs only)."""
    H, W = mask.shape
    seen = [[False] * W for _ in range(H)]
    comps = []
    for y in range(H):
        row = mask[y]
        for x in range(W):
            if row[x] and not seen[y][x]:
                stack = [(y, x)]
                seen[y][x] = True
                area = 0
                x0 = x1 = x
                y0 = y1 = y
                sr = sg = sb = 0.0
                while stack:
                    cy, cx = stack.pop()
                    area += 1
                    if cx < x0:
                        x0 = cx
                    if cx > x1:
                        x1 = cx
                    if cy < y0:
                        y0 = cy
                    if cy > y1:
                        y1 = cy
                    sr += float(rgb[cy, cx, 0])
                    sg += float(rgb[cy, cx, 1])
                    sb += float(rgb[cy, cx, 2])
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < H and 0 <= nx < W and not seen[ny][nx] and mask[ny][nx]:
                            seen[ny][nx] = True
                            stack.append((ny, nx))
                if min_area <= area <= max_area:
                    bw = x1 - x0 + 1
                    bh = y1 - y0 + 1
                    comps.append({"area": area, "w": bw, "h": bh, "fill": area / float(bw * bh),
                                  "r": sr / area, "g": sg / area, "b": sb / area})
    return comps


def _pip_cells(arr, night):
    """Count pips on the top face of each of the 6 cells of the 768x512 dice sheet (row-major 1,2,3 / 4,5,6).
    Uses colour + compactness filtering so edge glints / painted shadows are not counted as pips."""
    import numpy as np
    H, W = arr.shape[:2]
    ch, cw = H // 2, W // 3
    res = []
    for k in range(6):
        r, c = k // 3, k % 3
        cell = arr[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw, :3]
        R, G, B = cell[..., 0], cell[..., 1], cell[..., 2]
        if not night:
            # red berry pips: clearly redder & darker than the honey-cream die body
            m = (R > 0.42) & ((R - G) > 0.17) & ((R - B) > 0.17) & (G < 0.60)
        else:
            # warm gold pips on deep indigo: bright, warm (R > B) pixels
            m = (R > 0.62) & (G > 0.46) & ((R - B) > 0.055) & ((G - B) > -0.02)
        m = m.copy()
        m[: int(ch * 0.03), :] = False          # ignore extreme top edge
        m[int(ch * 0.735):, :] = False          # only the top face region (front face is below)
        raw = _count_components(m, cell, min_area=int(0.006 * ch * cw), max_area=int(0.12 * ch * cw))
        keep = []
        for cc in raw:
            if cc["fill"] < 0.50 or cc["w"] < 0.045 * ch or cc["h"] < 0.045 * ch:
                continue
            aspect = cc["w"] / float(max(1, cc["h"]))
            if aspect < 0.60 or aspect > 1.67:
                continue
            if not night:
                if not (cc["r"] > 0.48 and (cc["r"] - cc["g"]) > 0.20 and cc["g"] < 0.55):
                    continue
            else:
                if not (cc["r"] > 0.68 and cc["g"] > 0.52 and (cc["r"] - cc["b"]) > 0.07):
                    continue
            keep.append(cc)
        res.append({"cell": k + 1, "expected": DICE_ORDER[k], "pips_found": len(keep),
                    "areas": sorted([cc["area"] for cc in keep], reverse=True)[:8],
                    "rejected": len(raw) - len(keep)})
    return res


def selfcheck():
    import numpy as np
    from PIL import Image, ImageDraw
    os.makedirs(PREVIEW, exist_ok=True)
    out = {"ok": True, "files": {}, "dice": {}, "tokens": {}, "contacts": {}}

    def stats_of(path, expect_size, name):
        if not os.path.exists(path):
            out["ok"] = False
            return {"exists": False, "ERROR": "missing"}
        im = Image.open(path)
        arr = np.asarray(im.convert("RGBA"))
        al = arr[..., 3]
        H, W = arr.shape[:2]
        ys, xs = np.where(al > 5)
        corners = [int(al[0, 0]), int(al[0, W - 1]), int(al[H - 1, 0]), int(al[H - 1, W - 1])]
        d = {"exists": True, "file": path, "size": [W, H], "mode": im.mode, "bytes": os.path.getsize(path),
             "alpha_min": int(al.min()), "alpha_max": int(al.max()), "corner_alpha_TL_TR_BL_BR": corners,
             "transparent_frac": round(float((al == 0).mean()), 4), "opaque_frac": round(float((al == 255).mean()), 4)}
        if len(xs):
            d.update({"bbox_alpha_gt5": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                      "margin_left": round(float(xs.min() / W), 4), "margin_right": round(float((W - 1 - xs.max()) / W), 4),
                      "margin_top": round(float(ys.min() / H), 4), "margin_bottom": round(float((H - 1 - ys.max()) / H), 4),
                      "subject_span_w": round(float((xs.max() - xs.min() + 1) / W), 4),
                      "subject_span_h": round(float((ys.max() - ys.min() + 1) / H), 4),
                      "alpha_cover": round(float((al > 5).mean()), 4)})
            inside = al > 128
            if inside.any():
                lum = (arr[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)) / 255.0
                d["mean_lum_inside"] = round(float(lum[inside].mean()), 3)
        if list(im.size) != list(expect_size) or im.mode != "RGBA" or any(c != 0 for c in corners):
            out["ok"] = False
            d["ERROR"] = "bad size/mode/corner alpha (expected %s)" % (expect_size,)
        return d

    # --- main finals ---
    for key, spec in ASSETS.items():
        p = os.path.join(FINAL, spec["out"])
        exp = list(spec["final"]) if spec["kind"] == "building" else list(spec["res"])
        out["files"][key] = stats_of(p, exp, key)
    # --- downsampled sizes ---
    for key, spec in ASSETS.items():
        if key.startswith("mono_dice_"):
            ps = os.path.join(SIZES, "%s_384x256.png" % key)
            out["files"][key + "_384x256"] = stats_of(ps, (384, 256), key)
        elif key.startswith("mono_token_"):
            ps = os.path.join(SIZES, "%s_160.png" % key)
            out["files"][key + "_160"] = stats_of(ps, (160, 160), key)
        elif key.startswith("mono_icon_"):
            ps = os.path.join(SIZES, "%s_128.png" % key)
            out["files"][key + "_128"] = stats_of(ps, (128, 128), key)
        elif spec["kind"] == "building":
            ps = os.path.join(SIZES, "%s_%d.png" % (key, spec["ds"]))
            out["files"][key + "_64"] = stats_of(ps, (64, 64), key)

    # --- dice pip order verification ---
    for tm in ("day", "night"):
        p = os.path.join(FINAL, "mono_dice_%s.png" % tm)
        im = Image.open(p).convert("RGBA")
        a = np.asarray(im).astype(np.float32) / 255.0
        # flatten onto the sheet background colour only for detection? use raw rgb where alpha>0.5
        cells = _pip_cells(a, tm == "night")
        good = all(cc["pips_found"] == cc["expected"] for cc in cells)
        out["dice"][tm] = {"cells": cells, "order_ok": good, "expected_order": DICE_ORDER,
                           "note": "row-major: row1 = 1,2,3 ; row2 = 4,5,6 (top face pips counted automatically)"}
        if not good:
            out["ok"] = False
        # write cell crops for QA
        for k in range(6):
            r, c = k // 3, k % 3
            crop = im.crop((c * 256, r * 256, (c + 1) * 256, (r + 1) * 256))
            crop.save(os.path.join(PREVIEW, "qa_dice_%s_cell%d.png" % (tm, k + 1)))

    # --- token contrast ---
    tl = {}
    for side in ("black", "white"):
        p = os.path.join(FINAL, "mono_token_%s.png" % side)
        arr = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255.0
        al = arr[..., 3]
        lum = arr[..., :3] @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        inside = al > 0.6
        tl[side] = {"mean_lum": round(float(lum[inside].mean()), 3),
                    "center_lum": round(float(lum[256 - 40:256 + 40, 256 - 40:256 + 40][al[256 - 40:256 + 40, 256 - 40:256 + 40] > 0.6].mean()), 3)}
    tl["lum_gap"] = round(abs(tl["black"]["mean_lum"] - tl["white"]["mean_lum"]), 3)
    tl["ok"] = tl["lum_gap"] >= 0.25
    if not tl["ok"]:
        out["ok"] = False
    out["tokens"] = tl

    # --- contact sheets ---
    CREAM = (253, 246, 228)
    NAVY = (27, 23, 54)
    ICONS = ["mono_icon_%s" % n for n in ICON_NAMES]

    def paste(sheet, im, x, y, w, h=None):
        if h is None:
            h = w
        r = resize_rgba(im.convert("RGBA"), (w, h))
        sheet.paste(r, (x, y), r)

    def make_sheet(bg, name, w, h, drawfn):
        sh = Image.new("RGB", (w, h), bg)
        drawfn(sh)
        p = os.path.join(PREVIEW, name)
        sh.save(p)
        try:
            shutil.copyfile(p, os.path.join(WORK, "contact-sheet-d1-" + name.replace("contact_", "")))
        except Exception:
            pass
        out["contacts"][name] = p
        return sh

    for label, bg in (("cream", CREAM), ("navy", NAVY)):
        def draw_icons(sh, bg=bg):
            # row 1: 128px, row 2: 56px, row 3: 40px, row 4: 24px, row 5: 20px
            for i, key in enumerate(ICONS):
                im = Image.open(os.path.join(FINAL, ASSETS[key]["out"]))
                paste(sh, im, 20 + i * 160, 16, 128)
                paste(sh, im, 20 + i * 160, 162, 56)
                paste(sh, im, 20 + i * 160, 232, 40)
                paste(sh, im, 20 + i * 160, 286, 28)
                paste(sh, im, 20 + i * 160, 328, 20)
        make_sheet(bg, "contact_icons_%s.png" % label, 6 * 160 + 20, 366, draw_icons)

        def draw_all(sh, bg=bg):
            x = 16
            for key in ICONS:
                im = Image.open(os.path.join(FINAL, ASSETS[key]["out"]))
                paste(sh, im, x, 14, 110)
                x += 124
            # dice sheet 384x256
            dim = Image.open(os.path.join(FINAL, "mono_dice_day.png"))
            r = resize_rgba(dim, (384, 256))
            sh.paste(r, (16, 140), r)
            dn = Image.open(os.path.join(FINAL, "mono_dice_night.png"))
            r = resize_rgba(dn, (384, 256))
            sh.paste(r, (410, 140), r)
            # tokens 120 + 56 + 24 + 18
            for i, side in enumerate(("black", "white")):
                im = Image.open(os.path.join(FINAL, "mono_token_%s.png" % side))
                paste(sh, im, 820 + i * 140, 140, 120)
                paste(sh, im, 820 + i * 140, 272, 56)
                paste(sh, im, 820 + i * 140, 338, 24)
                paste(sh, im, 820 + i * 140, 368, 18)
            # houses 140 / 64 / 32
            for i, key in enumerate(("mono_house", "mono_hotel")):
                im = Image.open(os.path.join(FINAL, ASSETS[key]["out"]))
                paste(sh, im, 16 + i * 170, 410, 140)
                paste(sh, im, 340 + i * 90, 442, 64)
                paste(sh, im, 340 + i * 90, 520, 32)
                paste(sh, im, 520 + i * 60, 470, 64)
            # icons at 40px & 24px on the right
            for i, key in enumerate(ICONS):
                im = Image.open(os.path.join(FINAL, ASSETS[key]["out"]))
                paste(sh, im, 660 + i * 44, 440, 40)
                paste(sh, im, 660 + i * 44, 496, 24)
        make_sheet(bg, "contact_all_%s.png" % label, 1120, 590, draw_all)

        # tokens readability sheet (128 / 64 / 40 / 32 / 24 / 18 / 16)
        def draw_tokens(sh, bg=bg):
            for i, side in enumerate(("black", "white")):
                im = Image.open(os.path.join(FINAL, "mono_token_%s.png" % side))
                x = 20 + i * 420
                paste(sh, im, x, 14, 128)
                for off, sz in zip((180, 256, 308, 352, 388, 418), (64, 40, 32, 24, 18, 16)):
                    paste(sh, im, x + off, 30 + (128 - sz) // 2, sz)
        make_sheet(bg, "contact_tokens_%s.png" % label, 900, 160, draw_tokens)

        # houses readability sheet (128/64/48/32)
        def draw_houses(sh, bg=bg):
            for i, key in enumerate(("mono_house", "mono_hotel")):
                im = Image.open(os.path.join(FINAL, ASSETS[key]["out"]))
                x = 24 + i * 520
                paste(sh, im, x, 16, 160)
                for j, sz in enumerate((96, 64, 48, 32)):
                    paste(sh, im, x + 190 + j * (sz + 14), 28 + (160 - sz) // 2, sz)
        make_sheet(bg, "contact_houses_%s.png" % label, 1050, 196, draw_houses)

    json.dump(out, open(os.path.join(WORK, "selfcheck.json"), "w"), indent=1, ensure_ascii=False)
    summary = {"ok": out["ok"],
               "files": {k: {kk: v.get(kk) for kk in ("size", "mode", "corner_alpha_TL_TR_BL_BR", "margin_left", "margin_right", "margin_top", "margin_bottom", "subject_span_w", "subject_span_h")} for k, v in out["files"].items()},
               "dice": {tm: {"ok": out["dice"][tm]["order_ok"], "found": [cc["pips_found"] for cc in out["dice"][tm]["cells"]]} for tm in ("day", "night")},
               "tokens": out["tokens"]}
    log("SELFCHECK " + json.dumps(summary, ensure_ascii=False))
    return out["ok"]


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="style_c_g2_mono_d1.py")
    ap.add_argument("--assets", default="all")
    ap.add_argument("--samples", type=int, default=60)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--no-blend", action="store_true")
    ap.add_argument("--selfcheck", action="store_true")
    return ap.parse_args(argv)


def blender_main():
    args = parse_args()
    for d in (WORK, PREVIEW, RAW, FINAL, SIZES, BLEND):
        os.makedirs(d, exist_ok=True)
    if args.assets.strip() == "all":
        keys = list(ALL_KEYS)
    else:
        keys = []
        for nm in args.assets.split(","):
            nm = nm.strip()
            if not nm:
                continue
            if nm in ("icons", "all_icons"):
                keys += ICONS
            elif nm in ASSETS:
                keys.append(nm)
            else:
                keys.append("mono_" + nm if ("mono_" + nm) in ASSETS else nm)
        keys = [k for k in keys if k in ASSETS]
    log("MONO_D1_START assets=%s preview=%s res=%s samples=%d" % (keys, args.preview, "prev" if args.preview else "final", args.samples))
    frames = load_frames()
    need_fit = args.refit or any(k not in frames for k in keys)
    if need_fit:
        frames = compute_frames()
        save_frames(frames)
    timings, details = {}, {}
    for key in keys:
        fr = frames[key]
        if args.preview:
            run_preview(key, fr, args)
        else:
            run_final(key, fr, args, timings, details)
    log("MONO_D1_DONE")
    if not args.preview:
        r = subprocess.run([C.VENV_PY, os.path.abspath(__file__), "--selfcheck"], capture_output=True, text=True)
        log(r.stdout[-6000:])
        if r.returncode != 0:
            log("SELFCHECK_CHILD_FAILED\n" + r.stderr[-2000:])


if __name__ == "__main__":
    if "--post-only" in sys.argv:
        post_only()
    elif "--resize" in sys.argv:
        resize_only()
    elif "--selfcheck" in sys.argv:
        sys.exit(0 if selfcheck() else 1)
    elif HAS_BPY:
        blender_main()
