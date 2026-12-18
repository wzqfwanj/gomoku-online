#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_b_paper.py  —  Style B: low-poly papercraft / storybook style
====================================================================
Three assets x day/night, 1024x1024 RGBA transparent PNG, Cycles CPU + OIDN.

Run (reproducible):
  /opt/blender-4.5.17/blender -b --factory-startup --python style_b_paper.py
  /opt/blender-4.5.17/blender -b --factory-startup --python style_b_paper.py -- \
        --subjects fox --times day --outdir /root/game-art/work/b_paper/preview \
        --blenddir '' --timings '' --samples 40

Fixed seed, no external downloads, no textures on disk (procedural paper shader).
"""
import bpy
import bmesh
import math
import random
import os
import sys
import json
import time
import argparse
import traceback
from mathutils import Vector, Matrix, Euler

ROOT = '/root/game-art'
RAW_DIR = ROOT + '/out/raw/b_paper'
BLEND_DIR = ROOT + '/out/blend'
WORK_DIR = ROOT + '/work/b_paper'
SEED = 20261218

# ----------------------------------------------------------------------------
# Palette (brand "C soft v2" fairytale paper). sRGB hex.
# ----------------------------------------------------------------------------
DAY = {
    'cream': '#FFF4DE', 'cream_hi': '#FFFBF0', 'cream_edge': '#F1DFC0',
    'cream_shade': '#F6E7CC', 'gill': '#F5E2BA', 'kraft': '#D8B98C',
    'fox': '#D97D3C', 'fox_dark': '#BF6830', 'fox_light': '#E38B4E',
    'rose': '#EBA3A8', 'rose_deep': '#DE8B93', 'rose_light': '#F6C7BE',
    'ink': '#3A2A20', 'ink_soft': '#4A372B', 'eye': '#2B1B13',
    'berry': '#B93B52', 'berry_dark': '#8E2A3D', 'berry_hi': '#D65C70',
    'mush_red': '#C9483F', 'mush_red_dark': '#AC3832', 'mush_red_hi': '#DB5D52',
    'forest': '#2F6B4F', 'forest_dark': '#234F3A', 'forest_deep': '#1B3D2E',
    'forest_hi': '#3F8463',
    'moss': '#8FBE84', 'moss_hi': '#BBD79E', 'moss_dark': '#6FA57A',
    'fir_2': '#4C8D6C', 'fir_3': '#5D9A74',
    'sage': '#A9C99B',
    'honey': '#E2A93B', 'honey_dark': '#B57C22', 'honey_hi': '#F3C56B',
    'sun': '#F6C25A',
    'water': '#7FC2CB', 'water_hi': '#B6DFE2',
    'stone': '#BDB4A6', 'stone_dark': '#928A80', 'stone_light': '#D9CEBB',
    'brown': '#8A5A3A', 'brown_dark': '#6E452C',
    'white': '#FFFAF0',
    'board': '#FBF2DD', 'board_edge': '#F1DFC0', 'board_back': '#2F6B4F', 'board_back_side': '#234F3A',
    'line': '#8F5C2C', 'frame': '#845426', 'tape': '#EBA3A8',
    'ink_stone': '#1F1D22', 'ink_stone_hi': '#38343A',
    'pearl': '#FFF8EA', 'pearl_shade': '#F2E2C4',
    'dot_red': '#C23C53',
    'glass': '#F3C56B',
    'base_bot': '#234F3A', 'base_bot_side': '#1B3D2E',
    'base_mid': '#FFF4DE', 'base_mid_side': '#F1DFC0',
    'base_top': '#8FBE84', 'base_top_side': '#6FA57A',
    'patch_dark': '#7FB07C', 'patch_light': '#A6CC93',
    'firefly': '#FFE08A', 'firefly_core': '#FFF3C0',
    'moon': '#FFE5A8',
}
NIGHT = {
    'cream': '#EFE3CF', 'cream_hi': '#FBF3E2', 'cream_edge': '#D6C6AA',
    'cream_shade': '#E6D9C4', 'gill': '#FFD08A', 'kraft': '#A99A8C',
    'fox': '#DC8447', 'fox_dark': '#C46B32', 'fox_light': '#E89454',
    'rose': '#EFA3AC', 'rose_deep': '#DD8C99', 'rose_light': '#F6C7BE',
    'ink': '#2E2230', 'ink_soft': '#3D2D3D', 'eye': '#211624',
    'berry': '#C24A63', 'berry_dark': '#8E2A45', 'berry_hi': '#E27188',
    'mush_red': '#D05A60', 'mush_red_dark': '#A9444E', 'mush_red_hi': '#E4757A',
    'forest': '#2C6660', 'forest_dark': '#1F4B4D', 'forest_deep': '#173840',
    'forest_hi': '#3E8777',
    'moss': '#3D6E66', 'moss_hi': '#5A8A7C', 'moss_dark': '#2C5853',
    'fir_2': '#2E6B67', 'fir_3': '#3A7B72',
    'sage': '#5E8C7E',
    'honey': '#E8B25A', 'honey_dark': '#B57C22', 'honey_hi': '#F6C77A',
    'sun': '#F6C77A',
    'water': '#3F6C8A', 'water_hi': '#84ABBE',
    'stone': '#9995AC', 'stone_dark': '#73708F', 'stone_light': '#BCB6C6',
    'brown': '#6B5158', 'brown_dark': '#4E3A45',
    'white': '#F7F0E2',
    'board': '#272247', 'board_edge': '#8C7EC2', 'board_back': '#3A2E68', 'board_back_side': '#2A2152',
    'line': '#F3C56B', 'frame': '#E8B25A', 'tape': '#C9798F',
    'ink_stone': '#191727', 'ink_stone_hi': '#3A3550',
    'pearl': '#F3E6CB', 'pearl_shade': '#E3D2B2',
    'dot_red': '#FF6C82',
    'glass': '#FFC46B',
    'base_bot': '#1C1838', 'base_bot_side': '#141130',
    'base_mid': '#B7A9D8', 'base_mid_side': '#8C7EBB',
    'base_top': '#3A6D64', 'base_top_side': '#4F8679',
    'patch_dark': '#315F5B', 'patch_light': '#4E8175',
    'firefly': '#FFE08A', 'firefly_core': '#FFF3C0',
    'moon': '#FFE5A8',
}

TIME = 'day'


def c(key):
    """Palette colour for the active time."""
    try:
        return (NIGHT if TIME == 'night' else DAY)[key]
    except KeyError:
        return DAY[key]


# ----------------------------------------------------------------------------
# Colour helpers
# ----------------------------------------------------------------------------

def _s2l(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def hexlin(h, mul=1.0):
    h = h.lstrip('#')
    return (_s2l(int(h[0:2], 16)) * mul, _s2l(int(h[2:4], 16)) * mul,
            _s2l(int(h[4:6], 16)) * mul, 1.0)


def mulcol(col, k):
    return (col[0] * k, col[1] * k, col[2] * k, 1.0)


def lerpcol(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3)) + (1.0,)


# ----------------------------------------------------------------------------
# Matrix helpers
# ----------------------------------------------------------------------------

def T(x, y, z):
    return Matrix.Translation(Vector((x, y, z)))


def R(rx=0.0, ry=0.0, rz=0.0):
    return Euler((rx, ry, rz), 'XYZ').to_matrix().to_4x4()


def S(sx=1.0, sy=None, sz=None):
    if sy is None:
        sy = sx
    if sz is None:
        sz = sx
    return Matrix.Diagonal((sx, sy, sz, 1.0))


def TRS(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return T(*loc) @ R(*rot) @ S(*scale)


def rad(d):
    return math.radians(d)


def mirror_x(m):
    return S(-1, 1, 1) @ m


# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
_MATS = {}


def _clear_mats():
    _MATS.clear()


def _paper_node_graph(mat, base_hex, rough=0.86, bump=0.20, grain=58.0,
                      mottle=0.075, spec=0.26, sheen=0.14, emission_hex=None,
                      emission_strength=0.0, coat=0.0, metallic=0.0,
                      alpha=1.0, use_bump=True, brick=0.0, scale_obj=True):
    """Procedural matte paper: fine fibre bump + subtle tonal mottling + rough variation."""
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (900, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (560, 0)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-1200, 0)
    obj = tex.outputs['Object']

    base = hexlin(base_hex)
    dark = mulcol(base, 1.0 - mottle * 1.7)
    light = mulcol(base, 1.0 + mottle * 1.05)

    # coarse mottling (paper pulp tone variation)
    n_coarse = nodes.new('ShaderNodeTexNoise')
    n_coarse.location = (-800, 240)
    n_coarse.inputs['Scale'].default_value = 5.2
    n_coarse.inputs['Detail'].default_value = 2.4
    n_coarse.inputs['Roughness'].default_value = 0.55
    n_coarse.inputs['Distortion'].default_value = 0.7
    links.new(obj, n_coarse.inputs['Vector'])

    mr = nodes.new('ShaderNodeMapRange')
    mr.location = (-580, 300)
    mr.inputs['From Min'].default_value = 0.34
    mr.inputs['From Max'].default_value = 0.68
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0
    links.new(n_coarse.outputs['Fac'], mr.inputs['Value'])

    mix = nodes.new('ShaderNodeMixRGB')
    mix.location = (-330, 240)
    mix.blend_type = 'MIX'
    mix.inputs['Color1'].default_value = dark
    mix.inputs['Color2'].default_value = light
    links.new(mr.outputs['Result'], mix.inputs['Fac'])
    links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])

    # roughness variation from same coarse noise
    rr = nodes.new('ShaderNodeMapRange')
    rr.location = (-330, 470)
    rr.inputs['From Min'].default_value = 0.34
    rr.inputs['From Max'].default_value = 0.68
    rr.inputs['To Min'].default_value = max(0.05, rough - 0.055)
    rr.inputs['To Max'].default_value = min(1.0, rough + 0.055)
    links.new(n_coarse.outputs['Fac'], rr.inputs['Value'])
    links.new(rr.outputs['Result'], bsdf.inputs['Roughness'])

    if use_bump:
        # fine paper grain + stretched fibres
        n_fine = nodes.new('ShaderNodeTexNoise')
        n_fine.location = (-980, -260)
        n_fine.inputs['Scale'].default_value = grain
        n_fine.inputs['Detail'].default_value = 4.0
        n_fine.inputs['Roughness'].default_value = 0.68
        n_fine.inputs['Distortion'].default_value = 0.45
        links.new(obj, n_fine.inputs['Vector'])

        map_f = nodes.new('ShaderNodeMapping')
        map_f.location = (-1000, -520)
        map_f.inputs['Scale'].default_value = (1.0, 3.0, 1.0)
        map_f.inputs['Rotation'].default_value = (0.0, 0.0, rad(28))
        links.new(obj, map_f.inputs['Vector'])

        n_fib = nodes.new('ShaderNodeTexNoise')
        n_fib.location = (-750, -500)
        n_fib.inputs['Scale'].default_value = grain * 1.9
        n_fib.inputs['Detail'].default_value = 2.0
        n_fib.inputs['Roughness'].default_value = 0.62
        n_fib.inputs['Distortion'].default_value = 0.9
        links.new(map_f.outputs['Vector'], n_fib.inputs['Vector'])

        mixh = nodes.new('ShaderNodeMixRGB')
        mixh.location = (-500, -340)
        mixh.blend_type = 'MIX'
        mixh.inputs['Fac'].default_value = 0.42
        links.new(n_fine.outputs['Fac'], mixh.inputs['Color1'])
        links.new(n_fib.outputs['Fac'], mixh.inputs['Color2'])

        bumpn = nodes.new('ShaderNodeBump')
        bumpn.location = (-160, -300)
        bumpn.inputs['Strength'].default_value = bump
        bumpn.inputs['Distance'].default_value = 0.012
        links.new(mixh.outputs['Color'], bumpn.inputs['Height'])
        links.new(bumpn.outputs['Normal'], bsdf.inputs['Normal'])

    bsdf.inputs['Specular IOR Level'].default_value = spec
    bsdf.inputs['Sheen Weight'].default_value = sheen
    bsdf.inputs['Sheen Roughness'].default_value = 0.55
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Coat Roughness'].default_value = 0.12
    bsdf.inputs['Alpha'].default_value = alpha
    bsdf.inputs['IOR'].default_value = 1.45
    if emission_hex is not None:
        bsdf.inputs['Emission Color'].default_value = hexlin(emission_hex)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    return mat


def paper(name, hexcol, **kw):
    """Get/create a cached paper material."""
    key = 'paper|' + name
    if key in _MATS:
        return _MATS[key]
    mat = bpy.data.materials.new('paper_' + name)
    _paper_node_graph(mat, hexcol, **kw)
    _MATS[key] = mat
    return mat


def cpaper(name, key, **kw):
    return paper(name, c(key), **kw)


# ----------------------------------------------------------------------------
# Scene bookkeeping / mesh builders
# ----------------------------------------------------------------------------
FIT_OBJECTS = []


def new_obj(name, verts, faces, mats, face_mat=None, xf=None, flat=True,
            recalc=False, fit=True, shade_auto=None):
    """Create mesh object. verts/faces are in local coords, baked with xf."""
    if xf is not None:
        verts = [tuple(xf @ Vector(v)) for v in verts]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update(calc_edges=True)
    if not isinstance(mats, (list, tuple)):
        mats = [mats]
    for m in mats:
        me.materials.append(m)
    if face_mat is not None:
        for p, mi in zip(me.polygons, face_mat):
            p.material_index = int(mi)
    for p in me.polygons:
        p.use_smooth = not flat
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    if fit:
        FIT_OBJECTS.append(ob)
    return ob


# ---- primitive geometry generators ----------------------------------------

_ICO_CACHE = {}


def ico_data(subdiv=2):
    if subdiv in _ICO_CACHE:
        return _ICO_CACHE[subdiv]
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    bm.verts.ensure_lookup_table()
    vs = [tuple(v.co) for v in bm.verts]
    fs = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    _ICO_CACHE[subdiv] = (vs, fs)
    return vs, fs


def blob(name, mat, center=(0, 0, 0), radii=(1, 1, 1), subdiv=2, rot=(0, 0, 0),
         xf=None, jitter=0.0, seed=1, pear=0.0, fit=True, top_flat=None,
         recalc=True):
    """Faceted low-poly ellipsoid ('paper folded balloon').
    pear>0 widens the bottom, narrows the top."""
    vs, fs = ico_data(subdiv)
    rnd = random.Random(seed)
    out = []
    for (x, y, z) in vs:
        v = Vector((x, y, z))
        if jitter:
            v *= (1.0 + rnd.uniform(-jitter, jitter))
        f = 1.0 + pear * (-v.z)
        pw = Vector((v.x * radii[0] * f, v.y * radii[1] * f, v.z * radii[2]))
        out.append(tuple(pw))
    m = T(*center) @ R(*rot)
    if xf is not None:
        m = xf @ m
    return new_obj(name, out, fs, mat, xf=m, recalc=False, fit=fit)


def prism(name, pts2d, z_top, z_bot, mats, top_mat=0, side_mat=1, bottom_mat=2,
          xf=None, fit=True, top_tri=False):
    """Extruded polygon from CCW 2D outline (local XY). Top face at z_top."""
    n = len(pts2d)
    verts = [(p[0], p[1], z_top) for p in pts2d] + [(p[0], p[1], z_bot) for p in pts2d]
    faces = []
    fmat = []
    if top_tri:
        for i in range(1, n - 1):
            faces.append((0, i, i + 1))
            fmat.append(top_mat)
    else:
        faces.append(tuple(range(n)))
        fmat.append(top_mat)
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
        fmat.append(side_mat)
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    fmat.append(bottom_mat)
    return new_obj(name, verts, faces, mats, face_mat=fmat, xf=xf, recalc=True, fit=fit)


def wobbly_ellipse(rx, ry, n=44, wob=0.03, seed=0, phase=0.0):
    """Hand-cut paper oval outline (CCW)."""
    rnd = random.Random(seed)
    a1 = rnd.uniform(0.55, 1.0) * wob
    a2 = rnd.uniform(0.25, 0.55) * wob
    a3 = rnd.uniform(0.15, 0.35) * wob
    p1, p2, p3 = (rnd.uniform(0, math.tau) for _ in range(3))
    pts = []
    for i in range(n):
        th = phase + math.tau * i / n
        k = 1.0 + a1 * math.sin(2 * th + p1) + a2 * math.sin(3 * th + p2) + a3 * math.sin(5 * th + p3)
        pts.append((rx * k * math.cos(th), ry * k * math.sin(th)))
    return pts


def paper_layer(name, rx, ry, z_top, depth, top_mat, side_mat, cx=0.0, cy=0.0,
                yaw=0.0, seed=0, wob=0.03, n=46, fit=True):
    pts = wobbly_ellipse(rx, ry, n=n, wob=wob, seed=seed)
    m = T(cx, cy, 0) @ R(0, 0, yaw)
    return prism(name, pts, z_top, z_top - depth, [top_mat, side_mat], 0, 1, 1,
                 xf=m, fit=fit)


def rounded_rect(hw, hh, r, seg=7):
    """CCW outline of rounded rectangle centred at origin."""
    r = min(r, hw, hh)
    pts = []
    corners = [(hw - r, hh - r, 0.0), (-(hw - r), hh - r, math.pi / 2),
               (-(hw - r), -(hh - r), math.pi), (hw - r, -(hh - r), 3 * math.pi / 2)]
    for (cx, cy, a0) in corners:
        for i in range(seg + 1):
            a = a0 + (math.pi / 2) * i / seg
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def rounded_prism(name, hw, hh, r, z_top, z_bot, mats, top_mat=0, side_mat=1,
                  bottom_mat=2, xf=None, seg=7, fit=True):
    pts = rounded_rect(hw, hh, r, seg=seg)
    return prism(name, pts, z_top, z_bot, mats, top_mat, side_mat, bottom_mat, xf=xf, fit=fit)


def rounded_ring(name, hw_out, hh_out, r_out, hw_in, hh_in, r_in, z, thick, mat,
                 xf=None, seg=7, fit=True):
    """Flat rounded-rectangle frame strip sitting on a surface (top at z, thickness down)."""
    po = rounded_rect(hw_out, hh_out, r_out, seg=seg)
    pi = rounded_rect(hw_in, hh_in, r_in, seg=seg)
    n = len(po)
    verts = []
    for zz in (z, z - thick):
        for p in po:
            verts.append((p[0], p[1], zz))
        for p in pi:
            verts.append((p[0], p[1], zz))
    # index helpers
    def o(k, top=True):
        return k if top else 2 * n + k

    def i(k, top=True):
        return n + k if top else 3 * n + k
    faces = []
    for k in range(n):
        j = (k + 1) % n
        faces.append((o(k), o(j), i(j), i(k)))          # top face strip
        faces.append((o(k, False), i(k, False), i(j, False), o(j, False)))  # bottom
        faces.append((o(k), i(k), i(k, False), o(k, False)))   # inner wall
        faces.append((o(k, False), o(j, False), o(j), o(k)))   # outer wall
    return new_obj(name, verts, faces, [mat], xf=xf, recalc=True, fit=fit)


def box(name, mat, center, size, rot=(0, 0, 0), xf=None, fit=True, mats=None,
        face_mat=None, recalc=True):
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    vs = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
          (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    m = T(*center) @ R(*rot)
    if xf is not None:
        m = xf @ m
    return new_obj(name, vs, fs, mats if mats is not None else mat, face_mat=face_mat,
                   xf=m, recalc=recalc, fit=fit)


def lathe(name, profile, mat, segs=10, xf=None, jitter=0.0, seed=0, fit=True,
          mat_per_ring=None, mats=None, recalc=True, twist=0.0, shear=(0.0, 0.0),
          z_jitter=0.0):
    """Surface of revolution around Z. profile=[(r,z), ...] bottom->top (r=0 closes).
    jitter radially perturbs vertices for a hand-cut look."""
    rnd = random.Random(seed)
    verts = []
    rings = []
    for (r, z) in profile:
        sx, sy = shear[0] * z, shear[1] * z
        if r <= 1e-6:
            rings.append([len(verts)])
            verts.append((sx, sy, z))
        else:
            idxs = []
            for s in range(segs):
                th = math.tau * s / segs + twist * z
                k = 1.0 + (rnd.uniform(-jitter, jitter) if jitter else 0.0)
                zz = z + (rnd.uniform(-z_jitter, z_jitter) if z_jitter else 0.0)
                idxs.append(len(verts))
                verts.append((r * k * math.cos(th) + sx, r * k * math.sin(th) + sy, zz))
            rings.append(idxs)
    faces = []
    fm = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        mi = mat_per_ring[i] if mat_per_ring is not None else 0
        if len(a) == 1 and len(b) > 1:
            for s in range(segs):
                faces.append((a[0], b[s], b[(s + 1) % segs]))
                fm.append(mi)
        elif len(a) > 1 and len(b) == 1:
            for s in range(segs):
                faces.append((a[s], a[(s + 1) % segs], b[0]))
                fm.append(mi)
        elif len(a) > 1 and len(b) > 1:
            for s in range(segs):
                s2 = (s + 1) % segs
                faces.append((a[s], a[s2], b[s2], b[s]))
                fm.append(mi)
    ms = mats if mats is not None else ([mat] if not isinstance(mat, (list, tuple)) else mat)
    return new_obj(name, verts, faces, ms, face_mat=(fm if mat_per_ring is not None else None),
                   xf=xf, recalc=recalc, fit=fit)


def tube(name, pts, radii, mat, sides=6, xf=None, fit=True, caps=True, twist=0.0):
    """Low-poly tapered tube along a 3D polyline. radii per point."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    verts = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0])
        elif i == n - 1:
            t = (pts[-1] - pts[-2])
        else:
            t = (pts[i + 1] - pts[i - 1])
        t.normalize()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        a = t.cross(ref).normalized()
        b = t.cross(a).normalized()
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        for s in range(sides):
            th = math.tau * s / sides + twist * i
            verts.append(tuple(p + a * (r * math.cos(th)) + b * (r * math.sin(th))))
    faces = []
    for i in range(n - 1):
        for s in range(sides):
            s2 = (s + 1) % sides
            faces.append((i * sides + s, i * sides + s2, (i + 1) * sides + s2, (i + 1) * sides + s))
    if caps:
        faces.append(tuple(range(sides - 1, -1, -1)))
        faces.append(tuple((n - 1) * sides + s for s in range(sides)))
    return new_obj(name, verts, faces, mat, xf=xf, recalc=True, fit=fit)


def disc(name, mat, center, normal, radius, thick=0.02, sides=12, xf=None,
         fit=True, wob=0.0, seed=1, dome=0.0):
    """Low-poly paper disc oriented along normal (sticker / dot / petal)."""
    nrm = Vector(normal).normalized()
    ref = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
    a = nrm.cross(ref).normalized()
    b = nrm.cross(a).normalized()
    rnd = random.Random(seed)
    cen = Vector(center)
    verts = []
    for s in range(sides):
        th = math.tau * s / sides
        k = 1.0 + (rnd.uniform(-wob, wob) if wob else 0.0)
        verts.append(tuple(cen + a * (radius * k * math.cos(th)) + b * (radius * k * math.sin(th))))
    for s in range(sides):
        th = math.tau * s / sides
        k = 1.0 + (rnd.uniform(-wob, wob) if wob else 0.0)
        verts.append(tuple(cen + nrm * thick + a * (radius * 0.97 * k * math.cos(th)) + b * (radius * 0.97 * k * math.sin(th))))
    top_center = len(verts)
    verts.append(tuple(cen + nrm * (thick + dome)))
    faces = []
    for s in range(sides):
        s2 = (s + 1) % sides
        faces.append((s, s2, sides + s2, sides + s))
        faces.append((sides + s, sides + s2, top_center))
    faces.append(tuple(range(sides - 1, -1, -1)))
    return new_obj(name, verts, faces, mat, xf=xf, recalc=True, fit=fit)


def leaf(name, mat, base, tip, side, width, fold=0.05, xf=None, fit=True,
         bulge=0.42, sharp=0.55, hint=None):
    """Origami leaf: creased centre ridge, 4 front triangles + flat back, closed."""
    B = Vector(base)
    Tp = Vector(tip)
    d = Tp - B
    L = d.length
    d = d.normalized()
    sd = Vector(side)
    sd = (sd - d * sd.dot(d)).normalized()
    n = d.cross(sd).normalized()
    if hint is not None:
        if n.dot(Vector(hint)) < 0:
            n = -n
    elif n.y > 0.0:
        n = -n
    W = width * 0.5
    Lm = B + d * (L * bulge) + sd * W - n * (fold * 0.35)
    Rm = B + d * (L * bulge) - sd * W - n * (fold * 0.35)
    c1 = B + d * (L * 0.36) + n * fold
    c2 = B + d * (L * 0.70) + n * (fold * 0.8)
    Mb = B + d * (L * 0.52) - n * (fold * 0.30)
    verts = [tuple(B), tuple(Lm), tuple(c1), tuple(c2), tuple(Rm), tuple(Tp), tuple(Mb)]
    B_, L_, c1_, c2_, R_, T_, Mb_ = range(7)
    faces = [(B_, L_, c1_), (L_, c2_, c1_), (L_, T_, c2_), (B_, c1_, Mb_),
             (c1_, c2_, Mb_), (c2_, T_, Mb_), (T_, R_, c2_), (c2_, R_, c1_),
             (R_, B_, c1_), (R_, c1_, Mb_), (R_, Mb_, T_)]
    if xf is not None:
        verts = [tuple(xf @ Vector(v)) for v in verts]
    return new_obj(name, verts, faces, mat, xf=None, recalc=True, fit=fit)


def tri_tuft(name, mat, pts, ridge_push, xf=None, fit=True):
    """Origami folded triangle (cheek fur tuft / ear / paper corner)."""
    A, B, C = (Vector(p) for p in pts)
    G = (A + B + C) / 3.0 + Vector(ridge_push)
    verts = [tuple(A), tuple(B), tuple(C), tuple(G)]
    faces = [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)]
    return new_obj(name, verts, faces, mat, xf=xf, recalc=True, fit=fit)


# ============================================================================
# Shared papercraft props
# ============================================================================

def layer_stack(layers, prefix='base'):
    """2-3 offset hand-cut paperboard layers (bottom -> top)."""
    for i, L in enumerate(layers):
        top = cpaper('lay_%s_top' % L['top'], L['top'], rough=0.87, bump=0.26,
                     grain=L.get('grain', 50), mottle=0.075, sheen=0.16)
        side = cpaper('lay_%s_side' % L['side'], L['side'], rough=0.90, bump=0.22,
                      grain=70, mottle=0.06, sheen=0.12)
        paper_layer('%s_layer_%d' % (prefix, i), L['rx'], L['ry'], L['z'], L['d'],
                    top, side, cx=L.get('dx', 0.0), cy=L.get('dy', 0.0),
                    yaw=rad(L.get('yaw', 0.0)), seed=L.get('seed', 41 + i),
                    wob=L.get('wob', 0.028), n=L.get('n', 48))


def flat_blob(name, top_key, rx, ry, cx, cy, z_top, depth=0.025, seed=1, yaw=0.0,
              wob=0.10, n=22, top_extra=None, side_key=None):
    top = cpaper('blob_%s_%s' % (name, top_key), top_key, rough=0.88, bump=0.26,
                 grain=48, mottle=0.08, sheen=0.15)
    side = cpaper('blob_%s_side_%s' % (name, side_key or top_key), side_key or top_key,
                  rough=0.90, bump=0.22, grain=64, mottle=0.06)
    pts = wobbly_ellipse(rx, ry, n=n, wob=wob, seed=seed)
    return prism(name, pts, z_top, z_top - depth, [top, side], 0, 1, 1,
                 xf=T(cx, cy, 0) @ R(0, 0, yaw), fit=True)


def arch_outline(w, h, n=7):
    r = w * 0.5
    pts = [(-r, 0.0), (r, 0.0)]
    for i in range(n + 1):
        a = (math.pi / 2) * i / n
        pts.append((r * math.cos(a), h - r + r * math.sin(a)))
    for i in range(n + 1):
        a = math.pi / 2 + (math.pi / 2) * i / n
        pts.append((r * math.cos(a), h - r + r * math.sin(a)))
    return pts


def arch_solid(name, mat, w, h, z0, x_off, y_front, y_back, xf=None, fit=True, n=7):
    """Arched paper piece lying in the local XZ plane, facing -Y."""
    pts = arch_outline(w, h, n=n)
    k = len(pts)
    verts = [(p[0] + x_off, y_front, p[1] + z0) for p in pts] + \
            [(p[0] + x_off, y_back, p[1] + z0) for p in pts]
    faces = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))]
    for i in range(k):
        j = (i + 1) % k
        faces.append((i, j, k + j, k + i))
    return new_obj(name, verts, faces, mat, xf=xf, recalc=True, fit=fit)


# ---- mushrooms --------------------------------------------------------------

def _cap_rn(t):
    """Cap radial profile r_norm(t) for z_norm t in [0.10, 1.0]."""
    if t < 0.30:
        return 1.00 - (t - 0.10) / 0.20 * 0.06
    if t < 0.54:
        return 0.94 - (t - 0.30) / 0.24 * 0.14
    if t < 0.76:
        return 0.80 - (t - 0.54) / 0.22 * 0.22
    if t < 0.92:
        return 0.58 - (t - 0.76) / 0.16 * 0.28
    return 0.30 * max(0.0, 1.0 - (t - 0.92) / 0.08)


def _cap_surface(cap_r, cap_h, z_cap, theta, t):
    rn = _cap_rn(t)
    r = rn * cap_r
    z = z_cap + t * cap_h
    p = Vector((r * math.cos(theta), r * math.sin(theta), z))
    dt = 0.012
    t2 = min(1.0, t + dt)
    dr = (_cap_rn(t2) - rn) * cap_r / max(1e-5, (t2 - t))
    dz = cap_h
    n = Vector((dz * math.cos(theta), dz * math.sin(theta), -dr)).normalized()
    return p, n


def auto_dots(cap_r, n, seed, theta_range=(-195.0, 15.0), t_range=(0.30, 0.82),
              size_range=(0.105, 0.165)):
    rnd = random.Random(seed)
    chosen = []
    tries = 0
    while len(chosen) < n and tries < 400:
        tries += 1
        th = rad(rnd.uniform(*theta_range))
        t = rnd.uniform(*t_range)
        sz = rnd.uniform(*size_range)
        # keep a clear margin from the rim & apex
        if t < 0.30 or t > 0.86:
            continue
        rr = _cap_rn(t) * cap_r
        ok = True
        for (th2, t2, s2, _p2) in chosen:
            rr2 = _cap_rn(t2) * cap_r
            d = math.sqrt(max(0.0, rr * rr + rr2 * rr2 - 2 * rr * rr2 * math.cos(th - th2)) +
                          ((t - t2) * cap_r * 0.72) ** 2)
            if d < (sz + s2) * cap_r * 1.38 + 0.03:
                ok = False
                break
        if ok:
            p, nn = _cap_surface(cap_r, cap_r * 0.72, 0.0, th, t)
            chosen.append((th, t, sz, (p, nn)))
    return [(th, t, sz) for (th, t, sz, _p) in chosen]


def make_mushroom(name, loc, cap_r, stem_h, seed=1, yaw=0.0, tilt=(0.0, 0.0),
                  dots=None, n_dots=5, dot_size=1.0, stem_r=None, skirt=True,
                  house=False, cap_key='mush_red', fit=True, glow=True,
                  shear=(0.0, 0.0), segs=11, dot_theta=(-195.0, 15.0)):
    """Papercraft mushroom built at local origin (stem base), front = -Y."""
    M = T(*loc) @ R(rad(tilt[0]), rad(tilt[1]), rad(yaw))
    stem_r = stem_r if stem_r is not None else cap_r * 0.36
    cap_h = cap_r * 0.72
    z_cap = stem_h - 0.04 * cap_r

    cap_mat = cpaper('mush_cap', cap_key, rough=0.80, bump=0.26, grain=52,
                     mottle=0.095, sheen=0.16, spec=0.24)
    stem_mat = cpaper('mush_stem', 'cream', rough=0.88, bump=0.24, grain=58,
                      mottle=0.07, sheen=0.14)
    skirt_mat = cpaper('mush_skirt', 'cream_edge', rough=0.90, bump=0.22, grain=64,
                       mottle=0.06)
    dot_mat = cpaper('mush_dot', 'cream_hi', rough=0.90, bump=0.22, grain=60,
                     mottle=0.055, sheen=0.16)
    if TIME == 'night' and glow:
        gill_mat = paper('mush_gill', c('gill'), rough=0.85, bump=0.2, grain=60,
                         mottle=0.05, emission_hex='#FFC27A',
                         emission_strength=1.25 if cap_r > 0.6 else 0.75)
    else:
        gill_mat = cpaper('mush_gill', 'gill', rough=0.88, bump=0.22, grain=58,
                          mottle=0.06)

    # stem
    r0 = stem_r
    prof = [(r0 * 1.34, 0.0), (r0 * 1.08, 0.07 * stem_h), (r0 * 0.93, 0.28 * stem_h),
            (r0 * 0.86, 0.52 * stem_h), (r0 * 0.85, 0.78 * stem_h),
            (r0 * 0.96, 0.985 * stem_h)]
    lathe(name + '_stem', prof, stem_mat, segs=10, xf=M, jitter=0.035, seed=seed,
          shear=shear)
    # skirt under cap
    if skirt and cap_r > 0.35:
        sk = [(r0 * 1.02, 0.835 * stem_h), (r0 * 1.58, 0.775 * stem_h),
              (r0 * 1.52, 0.762 * stem_h), (r0 * 0.99, 0.812 * stem_h)]
        lathe(name + '_skirt', sk, skirt_mat, segs=10, xf=M, jitter=0.04,
              seed=seed + 3, shear=shear)
    # gills (underside)
    gill_prof = [(0.955 * cap_r, z_cap - 0.060 * cap_h),
                 (0.62 * cap_r, z_cap - 0.10 * cap_h),
                 (0.30 * cap_r, z_cap - 0.30 * cap_h),
                 (0.0, z_cap - 0.38 * cap_h)]
    lathe(name + '_gills', gill_prof, gill_mat, segs=segs, xf=M, jitter=0.02,
          seed=seed + 5, shear=shear)
    # cap dome with a slightly downturned hand-cut rim
    cap_prof = [(0.70 * cap_r, z_cap - 0.035 * cap_h),
                (0.99 * cap_r, z_cap - 0.075 * cap_h),
                (1.025 * cap_r, z_cap + 0.015 * cap_h),
                (1.00 * cap_r, z_cap + 0.10 * cap_h)]
    for t in (0.30, 0.54, 0.76, 0.92):
        cap_prof.append((_cap_rn(t) * cap_r, z_cap + t * cap_h))
    cap_prof.append((0.0, z_cap + cap_h))
    lathe(name + '_cap', cap_prof, cap_mat, segs=segs, xf=M, jitter=0.032,
          seed=seed + 7, z_jitter=0.012, shear=shear)

    # cream paper dots
    if dots is None:
        dots = auto_dots(cap_r, n_dots, seed + 11, theta_range=dot_theta)
    for i, (th, t, sz) in enumerate(dots):
        p, nn = _cap_surface(cap_r, cap_h, z_cap, th, t)
        rr = sz * cap_r * dot_size
        cen = p + nn * 0.010
        disc('%s_dot_%d' % (name, i), dot_mat, cen, nn, rr, thick=0.020,
             sides=11, xf=M, wob=0.055, seed=seed + 20 + i, dome=0.012)

    if house:
        _mushroom_house(name, M, stem_r, stem_h, cap_r, seed)
    return M


def _mushroom_house(name, M, stem_r, stem_h, cap_r, seed):
    """Little arched door + round glowing window on the big mushroom stem."""
    rs = stem_r * 0.955 * 0.86       # flat front facet of the 10-gon stem
    yb = -(rs - 0.055)
    z0 = 0.015
    frame_mat = cpaper('house_frame', 'cream_edge', rough=0.88, bump=0.22, grain=60, mottle=0.06)
    door_mat = cpaper('house_door', 'forest', rough=0.82, bump=0.24, grain=56, mottle=0.09)
    door_hi = cpaper('house_door_hi', 'forest_hi', rough=0.84, bump=0.22, grain=56, mottle=0.08)
    knob_mat = paper('house_knob', c('honey'), rough=0.35, bump=0.05, grain=80,
                     mottle=0.03, spec=0.5, coat=0.3)
    arch_solid(name + '_door_frame', frame_mat, w=0.46, h=0.62, z0=z0, x_off=0.0,
               y_front=yb - 0.075, y_back=yb + 0.02, xf=M)
    arch_solid(name + '_door', door_mat, w=0.36, h=0.53, z0=z0 + 0.025, x_off=0.0,
               y_front=yb - 0.105, y_back=yb - 0.03, xf=M)
    # little door planks (two thin crease lines) + knob
    for k, xx in enumerate((-0.085, 0.085)):
        box('%s_door_plank_%d' % (name, k), door_hi, (xx, yb - 0.112, z0 + 0.23),
            (0.022, 0.012, 0.30), xf=M)
    blob(name + '_knob', knob_mat, center=(0.115, yb - 0.125, z0 + 0.235),
         radii=(0.042, 0.036, 0.042), subdiv=1, xf=M, jitter=0.02, seed=seed + 2)
    # round window above the door
    wz = z0 + 0.86
    wx = 0.015
    frame_mat2 = cpaper('house_win_frame', 'honey', rough=0.8, bump=0.2, grain=60)
    disc(name + '_win_frame', frame_mat2, (wx, yb + 0.01, wz), (0, -1, 0),
         radius=0.155, thick=0.085, sides=18, xf=M)
    if TIME == 'night':
        glass = paper('house_glass', '#FFD07A', rough=0.5, bump=0.1, grain=70,
                      mottle=0.03, emission_hex='#FFC46B', emission_strength=5.5)
    else:
        glass = paper('house_glass', c('glass'), rough=0.35, bump=0.08, grain=70,
                      mottle=0.04, spec=0.5, coat=0.25)
    disc(name + '_win_glass', glass, (wx, yb - 0.045, wz), (0, -1, 0),
         radius=0.118, thick=0.055, sides=18, xf=M)
    bar_mat = cpaper('house_win_bar', 'brown_dark', rough=0.82, bump=0.2, grain=64)
    box(name + '_win_bar_v', bar_mat, (wx, yb - 0.108, wz), (0.024, 0.018, 0.235), xf=M)
    box(name + '_win_bar_h', bar_mat, (wx, yb - 0.108, wz), (0.235, 0.018, 0.024), xf=M)
    # tiny window sill
    box(name + '_win_sill', cpaper('house_sill', 'cream_edge', rough=0.88, bump=0.2, grain=60),
        (wx, yb - 0.075, wz - 0.155), (0.30, 0.075, 0.035), xf=M)
    # a little arch step stone
    arch_solid(name + '_step', cpaper('house_step', 'stone_light', rough=0.9, bump=0.26, grain=54),
               w=0.60, h=0.10, z0=0.0, x_off=0.0, y_front=yb - 0.20, y_back=yb + 0.04, xf=M)


# ---- trees, plants, pebbles --------------------------------------------------

def zigzag_cone(name, mat, z_base, radius, height, spikes=8, inner=0.62,
                xf=None, phase=0.0, fit=True, twist=0.0, seed=0):
    rnd = random.Random(seed)
    n = spikes * 2
    verts = []
    ring0, ring1 = [], []
    for i in range(n):
        a = phase + math.tau * i / n
        rr = radius * (1.0 if i % 2 == 0 else inner) * (1.0 + rnd.uniform(-0.05, 0.05))
        z = z_base + rnd.uniform(-0.035, 0.035) * height * 0.25
        ring0.append(len(verts))
        verts.append((rr * math.cos(a), rr * math.sin(a), z))
    for i in range(n):
        a = phase + twist + math.tau * i / n
        rr = radius * 0.57 * (1.0 if i % 2 == 0 else 0.72) * (1.0 + rnd.uniform(-0.05, 0.05))
        z = z_base + height * 0.46 + rnd.uniform(-0.025, 0.025) * height * 0.25
        ring1.append(len(verts))
        verts.append((rr * math.cos(a), rr * math.sin(a), z))
    apex = len(verts)
    verts.append((0.0, 0.0, z_base + height))
    cbot = len(verts)
    verts.append((0.0, 0.0, z_base - 0.004))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((ring0[i], ring0[j], ring1[j], ring1[i]))
        faces.append((ring1[i], ring1[j], apex))
        faces.append((ring0[j], ring0[i], cbot))
    return new_obj(name, verts, faces, mat, xf=xf, recalc=True, fit=fit)


def make_conifer(name, loc, height=3.2, r_max=1.0, seed=1, yaw=0.0, tilt=(0.0, 0.0),
                 fit=True, tiers=4):
    """Layered cut-paper fir tree. loc is trunk base on the ground."""
    rnd = random.Random(seed)
    M = T(*loc) @ R(rad(tilt[0]), rad(tilt[1]), rad(yaw))
    trunk_mat = cpaper('tree_trunk', 'brown', rough=0.88, bump=0.26, grain=52, mottle=0.09)
    trunk_mat_d = cpaper('tree_trunk_d', 'brown_dark', rough=0.9, bump=0.26, grain=52, mottle=0.08)
    greens = [
        cpaper('fir_0', 'forest', rough=0.84, bump=0.26, grain=52, mottle=0.09),
        cpaper('fir_1', 'forest_hi', rough=0.84, bump=0.26, grain=52, mottle=0.09),
        cpaper('fir_2', 'fir_2', rough=0.86, bump=0.26, grain=52, mottle=0.09),
        cpaper('fir_3', 'fir_3', rough=0.86, bump=0.26, grain=52, mottle=0.09),
    ]
    # trunk
    tr = [(0.20, 0.0), (0.14, 0.12), (0.11, 0.5), (0.085, height * 0.72)]
    lathe(name + '_trunk', tr, [trunk_mat, trunk_mat_d], segs=7, xf=M, jitter=0.07,
          seed=seed, mat_per_ring=[0, 0, 1, 1])
    # tiers: from bottom to top
    z0 = height * 0.20
    span = height * 0.80
    for i in range(tiers):
        f = i / max(1, tiers - 1)
        zi = z0 + span * (0.02 + 0.70 * f) if tiers > 1 else z0
        # tier base heights: overlapping stack
        zi = height * (0.16 + 0.205 * i)
        ri = r_max * (1.0 - 0.235 * i)
        hi = height * (0.40 - 0.035 * i)
        mat = greens[min(i, len(greens) - 1)] if i > 0 else greens[0]
        # alternate green family for nice tier contrast
        mat = [greens[0], greens[1], greens[2], greens[3]][min(i, 3)]
        xoff = rnd.uniform(-0.045, 0.045)
        yoff = rnd.uniform(-0.035, 0.035)
        zigzag_cone('%s_tier_%d' % (name, i), mat,
                    z_base=zi, radius=ri, height=hi,
                    spikes=8 if i < 2 else 7, inner=0.60,
                    xf=M @ T(xoff, yoff, 0) @ R(0, 0, rad(rnd.uniform(-8, 8))),
                    phase=rnd.uniform(0, 0.6), twist=rad(rnd.uniform(-10, 10)),
                    seed=seed + 10 + i)


def make_round_tree(name, loc, height=2.5, seed=1, yaw=0.0, tilt=(0.0, 0.0),
                    fit=True):
    """Paper-folded round tree: trunk + faceted foliage blobs + berries."""
    rnd = random.Random(seed)
    M = T(*loc) @ R(rad(tilt[0]), rad(tilt[1]), rad(yaw))
    trunk_mat = cpaper('tree_trunk', 'brown', rough=0.88, bump=0.26, grain=52, mottle=0.09)
    trunk_mat_d = cpaper('tree_trunk_d', 'brown_dark', rough=0.9, bump=0.26, grain=52, mottle=0.08)
    g0 = cpaper('rtree_0', 'forest_dark', rough=0.85, bump=0.28, grain=50, mottle=0.10)
    g1 = cpaper('rtree_1', 'forest', rough=0.85, bump=0.28, grain=50, mottle=0.10)
    g2 = cpaper('rtree_2', 'forest_hi', rough=0.85, bump=0.28, grain=50, mottle=0.10)
    g3 = cpaper('rtree_3', 'moss_dark', rough=0.86, bump=0.28, grain=50, mottle=0.10)
    berry_m = cpaper('rtree_berry', 'berry', rough=0.55, bump=0.1, grain=70, mottle=0.05, spec=0.4)
    h = height
    pts = [(0.0, 0.0, 0.0), (0.04, 0.0, 0.18 * h), (0.10, -0.02, 0.52 * h), (0.06, 0.0, 0.8 * h)]
    tube(name + '_trunk', pts, [0.20, 0.145, 0.115, 0.10], trunk_mat, sides=7, xf=M)
    # root flare
    lathe(name + '_roots', [(0.30, 0.0), (0.19, 0.10), (0.14, 0.22)], trunk_mat_d,
          segs=7, xf=M, jitter=0.08, seed=seed + 1)
    clusters = [
        ((0.02, 0.02, 0.76 * h), (0.62, 0.58, 0.52), g1, 3),
        ((-0.42, 0.05, 0.66 * h), (0.46, 0.44, 0.40), g2, 1),
        ((0.46, 0.0, 0.70 * h), (0.48, 0.46, 0.42), g0, 1),
        ((0.06, 0.04, 0.98 * h), (0.42, 0.40, 0.36), g3, 1),
        ((-0.10, -0.10, 0.86 * h), (0.36, 0.34, 0.30), g1, 1),
        ((0.28, -0.06, 0.55 * h), (0.34, 0.32, 0.28), g2, 1),
    ]
    for i, (cen, radii, mat, sd) in enumerate(clusters):
        blob('%s_canopy_%d' % (name, i), mat, center=cen, radii=radii, subdiv=sd,
             xf=M, jitter=0.09, seed=seed + 20 + i, rot=(rnd.uniform(-0.3, 0.3),
                                                           rnd.uniform(-0.3, 0.3),
                                                           rnd.uniform(0, 3.0)))
    # berries / paper buds on the canopy (front side)
    buds = [(-0.42, -0.38, 0.72 * h), (0.24, -0.52, 0.76 * h), (0.62, -0.24, 0.74 * h),
            (-0.14, -0.42, 0.98 * h), (0.40, -0.2, 0.48 * h)]
    for i, p in enumerate(buds):
        blob('%s_bud_%d' % (name, i), berry_m, center=p,
             radii=(0.065, 0.06, 0.065), subdiv=1, xf=M, jitter=0.04, seed=seed + 40 + i)


def make_bush(name, loc, scale=1.0, seed=1, fit=True, berry=True):
    rnd = random.Random(seed)
    M = T(*loc) @ R(0, 0, rad(rnd.uniform(-15, 15)))
    g0 = cpaper('bush_0', 'forest_dark', rough=0.85, bump=0.28, grain=50, mottle=0.10)
    g1 = cpaper('bush_1', 'moss_dark', rough=0.86, bump=0.28, grain=50, mottle=0.10)
    g2 = cpaper('bush_2', 'moss', rough=0.86, bump=0.28, grain=50, mottle=0.10)
    berry_m = cpaper('rtree_berry', 'berry', rough=0.55, bump=0.1, grain=70, mottle=0.05, spec=0.4)
    blobs = [((0.0, 0.0, 0.30), (0.42, 0.38, 0.34), g0, 1),
             ((-0.32, -0.06, 0.24), (0.30, 0.28, 0.26), g1, 1),
             ((0.32, 0.02, 0.26), (0.32, 0.30, 0.27), g2, 1),
             ((0.06, -0.14, 0.48), (0.28, 0.27, 0.25), g1, 1)]
    for i, (cen, radii, mat, sd) in enumerate(blobs):
        blob('%s_b%d' % (name, i), mat, center=(cen[0] * scale, cen[1] * scale, cen[2] * scale),
             radii=(radii[0] * scale, radii[1] * scale, radii[2] * scale), subdiv=sd,
             xf=M, jitter=0.10, seed=seed + i, rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3)))
    if berry:
        for i, p in enumerate([(-0.32, -0.24, 0.36), (0.26, -0.22, 0.34), (0.06, -0.30, 0.62), (-0.08, -0.20, 0.52)]):
            blob('%s_berry%d' % (name, i), berry_m,
                 center=(p[0] * scale, p[1] * scale, p[2] * scale),
                 radii=(0.055 * scale, 0.05 * scale, 0.055 * scale), subdiv=1,
                 xf=M, jitter=0.04, seed=seed + 10 + i)


def make_fern(name, loc, scale=1.0, yaw=0.0, tilt=(0.0, 0.0), seed=1, fit=True,
              leaflets=6, mat_key='forest'):
    """Cut-paper fern frond: curved stem + folded leaflets both sides."""
    rnd = random.Random(seed)
    M = T(*loc) @ R(rad(tilt[0]), rad(tilt[1]), rad(yaw))
    stem_m = cpaper('fern_stem', 'forest_dark', rough=0.88, bump=0.24, grain=60, mottle=0.08)
    lm = cpaper('fern_leaf_a', mat_key, rough=0.85, bump=0.28, grain=54, mottle=0.10)
    lm2 = cpaper('fern_leaf_b', 'moss_dark', rough=0.86, bump=0.28, grain=54, mottle=0.10)
    lm3 = cpaper('fern_leaf_c', 'forest_hi', rough=0.85, bump=0.28, grain=54, mottle=0.10)
    L = 1.0 * scale
    # stem: arcs up and slightly toward camera at the tip
    sp = [(0.0, 0.0, 0.0), (0.02 * L, 0.0, 0.30 * L), (0.10 * L, -0.02 * L, 0.62 * L),
          (0.26 * L, -0.05 * L, 0.86 * L), (0.46 * L, -0.10 * L, 1.00 * L)]
    tube(name + '_stem', sp, [0.035 * L, 0.032 * L, 0.026 * L, 0.020 * L, 0.012 * L],
         stem_m, sides=5, xf=M)
    # leaflet positions along the stem (parametric)
    for i in range(leaflets):
        u = 0.22 + 0.66 * i / max(1, leaflets - 1)
        # point on a quadratic bezier-ish curve
        base = Vector((0.0 + 0.46 * L * u * u, -0.10 * L * u * u, 1.0 * L * (1 - (1 - u) ** 1.7)))
        base = Vector((base.x, base.y, base.z * 1.0))
        # tangent
        u2 = min(1.0, u + 0.04)
        p2 = Vector((0.46 * L * u2 * u2, -0.10 * L * u2 * u2, 1.0 * L * (1 - (1 - u2) ** 1.7)))
        tang = (p2 - base).normalized()
        # in-plane up/side vector
        sidev = Vector((tang.z, 0.0, -tang.x)).normalized()
        ll = (0.50 - 0.30 * u) * L
        for sgn, mk in ((1.0, lm), (-1.0, lm2 if i % 2 == 0 else lm3)):
            tip = base + sidev * (sgn * ll) + tang * (0.10 * L) + Vector((0, -0.05 * L, 0.0))
            b = base + tang * (0.04 * L)
            leaf('%s_leaf_%d_%s' % (name, i, 'a' if sgn > 0 else 'b'), mk,
                 base=b, tip=tip, side=tang, width=(0.135 - 0.06 * u) * L,
                 fold=0.045 * L, xf=M)
    # terminal leaflet
    tip0 = Vector((0.46 * L, -0.10 * L, 1.00 * L))
    leaf(name + '_tip', lm3, base=tip0 - Vector((0.04, 0, 0.06)), tip=tip0 + Vector((0.22 * L, -0.04 * L, 0.18 * L)),
         side=Vector((-0.6, 0, 0.8)), width=0.16 * L, fold=0.05 * L, xf=M)


def make_grass(name, loc, scale=1.0, seed=1, fit=True, blades=5, colors=None,
               spread=0.26):
    rnd = random.Random(seed)
    pal = colors or ['moss', 'forest_hi', 'moss_dark', 'forest']
    mats = [cpaper('grass_' + k, k, rough=0.86, bump=0.28, grain=56, mottle=0.10) for k in pal]
    for i in range(blades):
        ang = rnd.uniform(-spread, spread) + (i - (blades - 1) / 2.0) * 0.16
        ln = rnd.uniform(0.30, 0.56) * scale
        bx = rnd.uniform(-0.05, 0.05) * scale
        by = rnd.uniform(-0.05, 0.05) * scale
        base = Vector((loc[0] + bx, loc[1] + by, loc[2]))
        tip = base + Vector((math.sin(ang) * ln * 0.72, -0.06 * scale + rnd.uniform(-0.06, 0.06),
                             math.cos(ang) * ln))
        sidev = Vector((math.cos(ang), 0.35, -math.sin(ang) * 0.8))
        leaf('%s_%d' % (name, i), mats[rnd.randrange(len(mats))], base=base, tip=tip,
             side=sidev, width=0.105 * scale, fold=0.04 * scale, bulge=0.40, fit=fit)


def make_flower(name, loc, height=0.48, scale=1.0, seed=1, petal_key='white',
                center_key='honey', fit=True, petals=6, stem_key='forest_hi'):
    """Paper flower: slender stem + folded petals + honey bead centre."""
    rnd = random.Random(seed)
    pm = cpaper('flower_petal_' + petal_key, petal_key, rough=0.88, bump=0.24, grain=60,
                mottle=0.05, sheen=0.2)
    if TIME == 'night':
        pm = paper('flower_petal_' + petal_key, c(petal_key), rough=0.86, bump=0.2, grain=60,
                   mottle=0.04, emission_hex='#FFEFD0', emission_strength=0.16)
    cm = paper('flower_centre', c(center_key), rough=0.55, bump=0.14, grain=70, mottle=0.06, spec=0.4)
    sm = cpaper('flower_stem', stem_key, rough=0.86, bump=0.24, grain=60, mottle=0.08)
    base = Vector(loc)
    n = Vector((0.0, -0.62, 0.79)).normalized()
    u = Vector((1.0, 0.0, 0.0))
    v = n.cross(u).normalized()
    if v.z < 0:
        v = -v
    hc = base + Vector((rnd.uniform(-0.03, 0.03), -0.02, height))
    tube(name + '_stem', [base, base + Vector((0.03, -0.01, height * 0.5)), hc - n * 0.03],
         [0.024 * scale, 0.020 * scale, 0.018 * scale], sm, sides=5)
    Rr = 0.205 * scale
    W = 0.135 * scale
    for i in range(petals):
        a = math.tau * i / petals + rnd.uniform(-0.12, 0.12) + 0.25
        d = (u * math.cos(a) + v * math.sin(a))
        tip = hc + d * (Rr * rnd.uniform(0.88, 1.1)) + n * (0.025 * scale)
        sd = (-u * math.sin(a) + v * math.cos(a))
        leaf('%s_petal_%d' % (name, i), pm, base=hc + d * 0.012, tip=tip, side=sd,
             width=W * rnd.uniform(0.86, 1.08), fold=0.045 * scale, bulge=0.50)
    blob(name + '_centre', cm, center=tuple(hc + n * (0.035 * scale)),
         radii=(0.062 * scale, 0.062 * scale, 0.054 * scale), subdiv=1,
         rot=(0.55, 0.0, 0.2), jitter=0.05, seed=seed + 3, fit=fit)


def make_pebble(name, loc, rx=0.16, ry=0.12, rz=0.085, seed=1, key='stone',
                fit=True, rot=None, subdiv=1):
    rnd = random.Random(seed)
    m = cpaper('pebble_' + key, key, rough=0.88, bump=0.28, grain=46, mottle=0.10, sheen=0.12)
    blob(name, m, center=(loc[0], loc[1], loc[2] + rz * 0.62), radii=(rx, ry, rz),
         subdiv=subdiv, fit=fit, jitter=0.10, seed=seed,
         rot=rot or (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(0, 3.1)))


def make_pond(name, cx, cy, rx=0.52, ry=0.36, seed=1):
    """Layered paper pond: cream rim, blue water, ripple slivers, lily pad."""
    rim_m = cpaper('pond_rim', 'cream', rough=0.9, bump=0.26, grain=54, mottle=0.06)
    water_m = cpaper('pond_water', 'water', rough=0.55, bump=0.18, grain=40, mottle=0.08, spec=0.42, sheen=0.1)
    hi_m = cpaper('pond_hi', 'water_hi', rough=0.6, bump=0.14, grain=44, mottle=0.05, spec=0.35)
    pad_m = cpaper('pond_pad', 'moss_dark', rough=0.86, bump=0.26, grain=52, mottle=0.08)
    pts = wobbly_ellipse(rx * 1.16, ry * 1.16, n=26, wob=0.09, seed=seed)
    prism(name + '_rim', pts, 0.030, 0.0, [rim_m, rim_m], 0, 1, 1, xf=T(cx, cy, 0))
    pts = wobbly_ellipse(rx, ry, n=26, wob=0.07, seed=seed + 1)
    prism(name + '_water', pts, 0.048, 0.024, [water_m, water_m], 0, 1, 1, xf=T(cx, cy, 0))
    # ripple slivers
    for i, (ox, oy, rw, rh, rot) in enumerate([(-0.10, 0.04, 0.16, 0.035, 0.2), (0.12, -0.06, 0.11, 0.028, -0.25)]):
        pts = wobbly_ellipse(rw, rh, n=14, wob=0.12, seed=seed + 10 + i)
        prism('%s_ripple_%d' % (name, i), pts, 0.056, 0.046, [hi_m, hi_m], 0, 1, 1,
              xf=T(cx + ox, cy + oy, 0) @ R(0, 0, rot))
    # lily pad + tiny bud
    lx, ly = cx + rx * 0.42, cy - ry * 0.30
    pts = wobbly_ellipse(0.135, 0.105, n=14, wob=0.10, seed=seed + 20)
    prism(name + '_pad', pts, 0.062, 0.042, [pad_m, pad_m], 0, 1, 1, xf=T(lx, ly, 0))
    rose_m = cpaper('pond_bud', 'rose', rough=0.86, bump=0.22, grain=60, mottle=0.06)
    blob(name + '_bud', rose_m, center=(lx + 0.02, ly - 0.01, 0.115), radii=(0.05, 0.05, 0.065),
         subdiv=1, jitter=0.10, seed=seed + 21)
    blob(name + '_bud_c', cpaper('bud_cream', 'cream_hi', rough=0.88, bump=0.2, grain=60),
         center=(lx + 0.02, ly - 0.01, 0.15), radii=(0.032, 0.032, 0.038), subdiv=1,
         jitter=0.08, seed=seed + 22)


# ---- night fireflies / day butterfly ---------------------------------------

def _emissive_mat(name, color_hex, strength, alpha=1.0, rough=0.4):
    key = 'emit|' + name
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    _paper_node_graph(m, color_hex, rough=rough, bump=0.0, use_bump=False,
                      mottle=0.0, spec=0.2, sheen=0.0, emission_hex=color_hex,
                      emission_strength=strength, alpha=alpha)
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    _MATS[key] = m
    return m


def add_firefly(name, loc, size=0.045, power=5.0, halo=3.3):
    core_m = _emissive_mat('firefly_core', '#FFF2C2', 20.0)
    blob(name + '_core', core_m, center=loc, radii=(size, size, size), subdiv=2,
         fit=False, jitter=0.0)
    if halo:
        hm = _halo_mat('firefly_halo', '#FFB45E', 1.55, power=2.3)
        blob(name + '_halo', hm, center=loc, radii=(size * halo, size * halo, size * halo),
             subdiv=3, fit=False, jitter=0.0)
    if power > 0:
        ld = bpy.data.lights.new(name + '_light', 'POINT')
        ld.energy = power
        ld.color = (1.0, 0.80, 0.50)
        ld.shadow_soft_size = size * 2.2
        ob = bpy.data.objects.new(name + '_light', ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc


def _halo_mat(name, color_hex, strength=2.4, power=2.8):
    """Soft radial glow: emission mixed with transparency by facing falloff (no hard sphere edge)."""
    key = 'halo|' + name
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    mix = nodes.new('ShaderNodeMixShader')
    mix.location = (380, 0)
    transp = nodes.new('ShaderNodeBsdfTransparent')
    transp.location = (140, 80)
    em = nodes.new('ShaderNodeEmission')
    em.location = (140, -100)
    col = hexlin(color_hex)
    em.inputs['Color'].default_value = col
    em.inputs['Strength'].default_value = strength
    lw = nodes.new('ShaderNodeLayerWeight')
    lw.location = (-380, -40)
    lw.inputs['Blend'].default_value = 0.42
    inv = nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.location = (-180, -40)
    inv.inputs[0].default_value = 1.0
    links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.location = (0, -40)
    pw.inputs[1].default_value = power
    links.new(inv.outputs[0], pw.inputs[0])
    links.new(pw.outputs[0], mix.inputs['Fac'])
    links.new(transp.outputs['BSDF'], mix.inputs[1])
    links.new(em.outputs['Emission'], mix.inputs[2])
    links.new(mix.outputs['Shader'], out.inputs['Surface'])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    _MATS[key] = m
    return m


def add_butterfly(name, loc, scale=1.0, yaw=0.0, tilt=0.0, seed=1):
    """Small paper butterfly (honey upper wings + rose lower wings)."""
    M = T(*loc) @ R(rad(tilt), rad(-12), rad(yaw))
    honey = cpaper('bfly_honey', 'honey_hi', rough=0.8, bump=0.2, grain=64, mottle=0.08)
    rose = cpaper('bfly_rose', 'rose', rough=0.82, bump=0.2, grain=64, mottle=0.08)
    ink_m = cpaper('bfly_body', 'ink', rough=0.6, bump=0.1, grain=70, mottle=0.04)
    s = scale
    for sx in (1.0, -1.0):
        # upper wing
        leaf('%s_up_%s' % (name, 'r' if sx > 0 else 'l'), honey,
             base=(sx * 0.02 * s, 0.0, 0.02 * s), tip=(sx * 0.30 * s, -0.02 * s, 0.30 * s),
             side=(sx * 0.20 * s, 0.0, 0.10 * s), width=0.30 * s, fold=0.055 * s,
             bulge=0.52, xf=M)
        # lower wing
        leaf('%s_lo_%s' % (name, 'r' if sx > 0 else 'l'), rose,
             base=(sx * 0.02 * s, 0.0, 0.0), tip=(sx * 0.24 * s, -0.02 * s, -0.20 * s),
             side=(sx * 0.14 * s, 0.0, -0.08 * s), width=0.22 * s, fold=0.04 * s,
             bulge=0.48, xf=M)
    blob(name + '_body', ink_m, center=(0, 0, 0.02 * s), radii=(0.035 * s, 0.035 * s, 0.13 * s),
         subdiv=1, xf=M, jitter=0.02, seed=seed)
    for sx in (1.0, -1.0):
        tube('%s_ant_%s' % (name, 'r' if sx > 0 else 'l'),
             [(sx * 0.02 * s, 0, 0.13 * s), (sx * 0.07 * s, -0.02 * s, 0.22 * s),
              (sx * 0.13 * s, -0.02 * s, 0.27 * s)],
             [0.010 * s, 0.008 * s, 0.006 * s], ink_m, sides=4, xf=M, fit=False)


# ============================================================================
# Lighting / camera / render
# ============================================================================

def setup_render(samples=72, threads=10, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'NONE'
    except Exception:
        pass
    sc.cycles.samples = samples
    sc.cycles.seed = 7
    sc.cycles.use_animated_seed = False
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.adaptive_min_samples = max(16, samples // 3)
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    try:
        sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        sc.cycles.denoising_prefilter = 'ACCURATE'
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.use_fast_gi = False
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
    sc.render.resolution_x = 1024
    sc.render.resolution_y = 1024
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 25
    sc.render.filter_size = 1.5
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = exposure
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = 'sRGB'
    sc.render.use_file_extension = True
    sc.render.image_settings.color_management = 'FOLLOW_SCENE'


def setup_world(color, strength):
    w = bpy.data.worlds.new('paper_world')
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (color[0], color[1], color[2], 1.0)
    bg.inputs['Strength'].default_value = strength
    bpy.context.scene.world = w


def add_area(name, loc, target, power, color, size, shape='DISK', size_y=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = power
    ld.color = color
    ld.shape = shape
    ld.size = size
    if shape == 'RECTANGLE' and size_y:
        ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_point(name, loc, power, color, radius=0.25):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = power
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    return ob


def setup_camera(az_deg, el_deg, fit=0.82, target=(0.0, 0.0, 1.0), dist=40.0):
    """Orthographic camera; auto-fit the projected bounds of all fit objects (margin = 1-fit)."""
    camd = bpy.data.cameras.new('Camera')
    camd.type = 'ORTHO'
    camd.ortho_scale = 6.0
    camd.clip_start = 0.1
    camd.clip_end = 200.0
    cam = bpy.data.objects.new('Camera', camd)
    bpy.context.scene.collection.objects.link(cam)
    az = rad(az_deg)
    el = rad(el_deg)
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    quat = d.to_track_quat('Z', 'Y')
    Rm = quat.to_matrix()
    right = Rm @ Vector((1, 0, 0))
    up = Rm @ Vector((0, 1, 0))
    umin = vmin = 1e9
    umax = vmax = -1e9
    bpy.context.view_layer.update()
    for ob in FIT_OBJECTS:
        try:
            mw = ob.matrix_world
            for v in ob.data.vertices:
                p = mw @ v.co
                u = p.dot(right)
                vv = p.dot(up)
                umin = min(umin, u)
                umax = max(umax, u)
                vmin = min(vmin, vv)
                vmax = max(vmax, vv)
        except Exception:
            continue
    loc = Vector(target) + d * dist
    cu = (umin + umax) * 0.5
    cv = (vmin + vmax) * 0.5
    loc = loc + right * (cu - loc.dot(right)) + up * (cv - loc.dot(up))
    cam.location = loc
    cam.rotation_euler = quat.to_euler()
    camd.ortho_scale = max((umax - umin) / fit, (vmax - vmin) / fit)
    bpy.context.scene.camera = cam
    print('CAM_FIT bbox_u=%.3f bbox_v=%.3f ortho=%.3f loc=(%.2f,%.2f,%.2f)' %
          (umax - umin, vmax - vmin, camd.ortho_scale, loc.x, loc.y, loc.z))
    return cam


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    FIT_OBJECTS.clear()
    _clear_mats()
    _ICO_CACHE.clear()


def render_to(path, samples=72, threads=10):
    sc = bpy.context.scene
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (os.path.basename(path), dt))
    return dt


# ============================================================================
# Asset 1 — FOX  "阿栗" reading a little paper book
# ============================================================================

def fox_tail(xf, orange, cream, orange_d):
    """Big origami brush tail: folded ridge ribbon sweeping up on the right."""
    pts = [
        (0.34, 0.48, 0.38, 0.20, 0.12),
        (0.90, 0.55, 0.42, 0.37, 0.22),
        (1.42, 0.54, 0.60, 0.44, 0.24),
        (1.76, 0.48, 0.96, 0.40, 0.22),
        (1.86, 0.42, 1.38, 0.32, 0.18),
        (1.76, 0.38, 1.80, 0.23, 0.13),
        (1.52, 0.34, 2.12, 0.13, 0.08),
    ]
    tip = Vector((1.30, 0.32, 2.31))
    rings = []
    for i, (x, y, z, w, t) in enumerate(pts):
        c = Vector((x, y, z))
        if i == 0:
            tan = Vector(pts[1][:3]) - c
        elif i == len(pts) - 1:
            tan = c - Vector(pts[-2][:3])
        else:
            tan = Vector(pts[i + 1][:3]) - Vector(pts[i - 1][:3])
        tan.normalize()
        s = tan.cross(Vector((0, 1, 0)))
        if s.length < 1e-5:
            s = Vector((0, 0, 1))
        s.normalize()
        L = c + s * w
        R = c - s * w
        F = c + Vector((0, -1, 0)) * t
        B = c + Vector((0, 1, 0)) * (t * 0.55)
        rings.append((L, F, R, B))
    verts = []
    for ring in rings:
        for p in ring:
            verts.append(tuple(p))
    faces = []
    fmat = []
    for i in range(len(rings) - 1):
        a = i * 4
        b = (i + 1) * 4
        m = 1 if i >= 5 else 0
        faces += [(a + 0, a + 1, b + 1, b + 0), (a + 1, a + 2, b + 2, b + 1),
                  (a + 2, a + 3, b + 3, b + 2), (a + 3, a + 0, b + 0, b + 3)]
        fmat += [m, m, m, m]
    ti = len(verts)
    verts.append(tuple(tip))
    a = (len(rings) - 1) * 4
    faces += [(a + 0, a + 1, ti), (a + 1, a + 2, ti), (a + 2, a + 3, ti), (a + 3, a + 0, ti)]
    fmat += [1, 1, 1, 1]
    faces.append((3, 2, 1, 0))
    fmat.append(0)
    return new_obj('fox_tail', verts, faces, [orange, cream], face_mat=fmat, xf=xf, recalc=True)


def build_fox(samples=72, threads=10):
    rnd = random.Random(SEED + 101)

    # ---------------- materials
    orange = cpaper('fox_orange', 'fox', rough=0.84, bump=0.24, grain=56, mottle=0.085, sheen=0.18)
    orange_d = cpaper('fox_orange_d', 'fox_dark', rough=0.85, bump=0.24, grain=56, mottle=0.08, sheen=0.16)
    cream = cpaper('fox_cream', 'cream', rough=0.88, bump=0.24, grain=58, mottle=0.065, sheen=0.16)
    cream_hi = cpaper('fox_cream_hi', 'cream_hi', rough=0.88, bump=0.22, grain=60, mottle=0.05, sheen=0.16)
    rose = cpaper('fox_rose', 'rose', rough=0.86, bump=0.24, grain=58, mottle=0.07, sheen=0.15)
    rose_l = cpaper('fox_rose_l', 'rose_light', rough=0.86, bump=0.24, grain=58, mottle=0.06)
    ink = cpaper('fox_ink', 'ink', rough=0.78, bump=0.2, grain=64, mottle=0.06)
    eye = paper('fox_eye', c('eye'), rough=0.16, bump=0.0, use_bump=False, mottle=0.0,
                spec=0.6, sheen=0.0, coat=0.4)
    spark = _emissive_mat('eye_spark', '#FFF6DC', 0.8, rough=0.25)
    berry = cpaper('fox_berry', 'berry', rough=0.82, bump=0.24, grain=58, mottle=0.075)
    berry_d = cpaper('fox_berry_d', 'berry_dark', rough=0.84, bump=0.24, grain=58, mottle=0.07)
    honey = cpaper('fox_honey', 'honey', rough=0.82, bump=0.22, grain=60, mottle=0.07)
    honey_d = cpaper('fox_honey_d', 'honey_dark', rough=0.84, bump=0.22, grain=60, mottle=0.07)
    honey_hi = cpaper('fox_honey_hi', 'honey_hi', rough=0.84, bump=0.22, grain=60, mottle=0.07)
    forest = cpaper('fox_forest', 'forest', rough=0.84, bump=0.24, grain=56, mottle=0.085)
    forest_hi = cpaper('fox_forest_hi', 'forest_hi', rough=0.84, bump=0.24, grain=56, mottle=0.085)
    white_m = cpaper('fox_white', 'white', rough=0.88, bump=0.22, grain=62, mottle=0.045, sheen=0.18)
    if TIME == 'night':
        page_m = paper('fox_page', c('cream_hi'), rough=0.9, bump=0.22, grain=64, mottle=0.04,
                       sheen=0.2, emission_hex='#FFE2B4', emission_strength=0.32)
    else:
        page_m = paper('fox_page', c('cream_hi'), rough=0.9, bump=0.22, grain=64, mottle=0.04, sheen=0.2)

    # ---------------- layered hand-cut paperboard base
    layers = [
        dict(rx=2.02, ry=1.58, z=-0.34, d=0.16, top='base_bot', side='base_bot_side', dx=-0.03, dy=0.02, yaw=2.0, seed=411),
        dict(rx=1.93, ry=1.48, z=-0.17, d=0.17, top='base_mid', side='base_mid_side', dx=0.08, dy=-0.03, yaw=-2.6, seed=412),
        dict(rx=1.78, ry=1.33, z=0.0, d=0.18, top='base_top', side='base_top_side', dx=-0.05, dy=0.02, yaw=1.4, seed=413),
    ]
    layer_stack(layers, 'foxbase')
    # moss cut-out patches on the top sheet
    flat_blob('fox_patch_a', 'patch_dark', rx=0.82, ry=0.42, cx=-0.82, cy=0.24, z_top=0.014, depth=0.02, seed=71, yaw=0.35)
    flat_blob('fox_patch_b', 'patch_light', rx=0.62, ry=0.32, cx=0.92, cy=-0.58, z_top=0.016, depth=0.02, seed=72, yaw=-0.45)
    flat_blob('fox_patch_c', 'patch_dark', rx=0.48, ry=0.26, cx=-1.25, cy=-0.72, z_top=0.018, depth=0.02, seed=73, yaw=0.2)

    # ---------------- fox body group (slight 3/4 yaw)
    G = R(0, 0, rad(-13))

    # body (pear: wider bottom), belly & chest
    blob('fox_body', orange, center=(0, 0.06, 0.94), radii=(0.74, 0.62, 0.90), subdiv=2,
         jitter=0.03, seed=3, pear=0.17, xf=G)
    blob('fox_belly', cream, center=(0, -0.455, 0.92), radii=(0.46, 0.22, 0.60), subdiv=2,
         jitter=0.03, seed=4, pear=0.10, rot=(rad(-4), 0, 0), xf=G)
    blob('fox_chest', cream, center=(0, -0.40, 1.44), radii=(0.34, 0.24, 0.26), subdiv=2,
         jitter=0.035, seed=5, xf=G)

    # haunches & cream paws
    for sx in (1.0, -1.0):
        MX = G @ S(sx, 1, 1)
        blob('fox_haunch_%s' % ('r' if sx > 0 else 'l'), orange, center=(0.62, 0.0, 0.36),
             radii=(0.40, 0.48, 0.38), subdiv=2, jitter=0.035, seed=5, xf=MX)
        blob('fox_paw_%s' % ('r' if sx > 0 else 'l'), cream, center=(0.56, -0.46, 0.20),
             radii=(0.27, 0.33, 0.185), subdiv=2, jitter=0.03, seed=6, xf=MX)
        for k, dx in enumerate((-0.065, 0.065)):
            box('fox_toe_%s_%d' % ('r' if sx > 0 else 'l', k), ink,
                center=(0.56 + dx, -0.742 + abs(dx) * 0.5, 0.265), size=(0.026, 0.03, 0.085),
                rot=(rad(18), 0, 0), xf=MX)

    # tail
    fox_tail(G, orange, cream, orange_d)

    # ---------------- head
    H = G @ T(0, -0.12, 2.24) @ R(rad(5), rad(-4), rad(5))
    blob('fox_head', orange, center=(0, 0, 0), radii=(0.86, 0.74, 0.72), subdiv=2,
         jitter=0.032, seed=7, pear=-0.05, xf=H)

    for sx in (1.0, -1.0):
        MX = H @ S(sx, 1, 1)
        tag = 'r' if sx > 0 else 'l'
        # cream cheek puff
        blob('fox_cheek_' + tag, cream, center=(0.48, -0.48, -0.22), radii=(0.32, 0.25, 0.25),
             subdiv=2, jitter=0.04, seed=8, xf=MX)
        # folded cream cheek tufts (origami)
        tri_tuft('fox_tuft_up_' + tag, cream_hi,
                 pts=[(0.62, -0.47, 0.04), (0.70, -0.46, -0.30), (1.16, -0.30, -0.07)],
                 ridge_push=(0.0, -0.10, 0.0), xf=MX)
        tri_tuft('fox_tuft_lo_' + tag, cream_hi,
                 pts=[(0.64, -0.43, -0.34), (0.58, -0.41, -0.58), (1.02, -0.26, -0.55)],
                 ridge_push=(0.0, -0.085, 0.03), xf=MX)
        # blush paper piece
        blob('fox_blush_' + tag, rose, center=(0.625, -0.645, -0.115), radii=(0.155, 0.058, 0.105),
             subdiv=2, rot=(0, rad(-10), rad(-16)), jitter=0.02, seed=9, xf=MX)
        # eyes: ink dots + catchlights
        MXE = H @ S(sx, 1, 1)
        blob('fox_eye_' + tag, eye, center=(0.33, -0.648, 0.10), radii=(0.105, 0.088, 0.128),
             subdiv=2, jitter=0.015, seed=10, xf=MXE)
        blob('fox_spark_' + tag, spark, center=(0.33 - 0.036, -0.728, 0.152),
             radii=(0.031, 0.026, 0.036), subdiv=2, xf=MXE, fit=False)
        blob('fox_spark2_' + tag, spark, center=(0.33 + 0.038, -0.726, 0.060),
             radii=(0.016, 0.014, 0.018), subdiv=1, xf=MXE, fit=False)
        # ear: folded orange pyramid + rose inner fold
        EX = H @ T(sx * 0.48, 0.04, 0.50) @ R(rad(-10), rad(sx * 0.40), rad(sx * 0.14)) @ S(sx, 1, 1)
        w, t, h = 0.31, 0.15, 0.90
        apex = (0.015, 0.02, h)
        e_verts = [(-w, 0.03, 0.0), (0.0, 0.16, 0.0), (w, 0.03, 0.0), (0.0, -t, 0.0), apex]
        e_faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)]
        new_obj('fox_ear_' + tag, e_verts, e_faces, orange, xf=EX, recalc=True)
        tri_tuft('fox_ear_in_' + tag, rose_l,
                 pts=[(-0.165, -0.125, 0.19), (0.165, -0.125, 0.19), (0.0, 0.0, 0.68)],
                 ridge_push=(0.0, -0.125, 0.07), xf=EX)
        tri_tuft('fox_ear_in2_' + tag, cream_hi,
                 pts=[(-0.075, -0.19, 0.22), (0.075, -0.19, 0.22), (0.0, -0.12, 0.46)],
                 ridge_push=(0.0, -0.075, 0.03), xf=EX)

    # muzzle, nose, smile
    blob('fox_muzzle', cream, center=(0, -0.655, -0.20), radii=(0.42, 0.36, 0.29), subdiv=2,
         jitter=0.035, seed=11, xf=H)
    nose_m = paper('fox_nose', '#33201B', rough=0.22, bump=0.04, grain=80, mottle=0.02,
                   spec=0.6, coat=0.35, sheen=0.0)
    blob('fox_nose', nose_m, center=(0, -0.985, -0.10), radii=(0.135, 0.10, 0.098), subdiv=2,
         jitter=0.02, seed=12, xf=H)
    blob('fox_nose_hi', spark, center=(0.04, -1.070, -0.065), radii=(0.030, 0.02, 0.022),
         subdiv=1, xf=H, fit=False)
    for sx in (1.0, -1.0):
        MX = H @ S(sx, 1, 1)
        tube('fox_smile_%s' % ('r' if sx > 0 else 'l'),
             [(0.0, -1.02, -0.205), (0.055, -1.005, -0.262), (0.125, -0.955, -0.255)],
             [0.016, 0.015, 0.012], ink, sides=5, xf=MX)
        blob('fox_freckle_%s_a' % ('r' if sx > 0 else 'l'), honey_d,
             center=(0.455, -0.712, -0.035), radii=(0.019, 0.015, 0.019), subdiv=1, xf=MX, fit=False)
        blob('fox_freckle_%s_b' % ('r' if sx > 0 else 'l'), honey_d,
             center=(0.525, -0.688, -0.02), radii=(0.016, 0.013, 0.016), subdiv=1, xf=MX, fit=False)

    # tiny forelock tuft between the ears
    tri_tuft('fox_tuft_top_a', orange, pts=[(-0.10, -0.22, 0.66), (0.02, -0.24, 0.66), (0.06, -0.08, 0.88)],
             ridge_push=(0.0, -0.06, 0.02), xf=H)
    tri_tuft('fox_tuft_top_b', cream_hi, pts=[(-0.04, -0.25, 0.68), (0.09, -0.22, 0.66), (0.13, -0.10, 0.84)],
             ridge_push=(0.0, -0.045, 0.01), xf=H)

    # ---------------- arms + paws holding the book
    for sx in (1.0, -1.0):
        MX = G @ S(sx, 1, 1)
        tag = 'r' if sx > 0 else 'l'
        tube('fox_arm_' + tag, [(0.62, -0.24, 1.32), (0.68, -0.52, 1.04), (0.575, -0.82, 0.80)],
             [0.17, 0.155, 0.14], orange, sides=7, xf=MX)
        blob('fox_hand_' + tag, cream, center=(0.535, -0.895, 0.735), radii=(0.155, 0.15, 0.18),
             subdiv=2, jitter=0.03, seed=13, xf=MX)
        # thumb-ish fold over the page edge
        blob('fox_thumb_' + tag, cream_hi, center=(0.435, -0.955, 0.815), radii=(0.09, 0.08, 0.105),
             subdiv=1, jitter=0.03, seed=14, xf=MX)

    # ---------------- the little paper picture book
    BK = G @ T(0.0, -0.80, 0.94) @ R(rad(-20), rad(2), rad(-4))
    alpha = rad(11)
    for sx in (1.0, -1.0):
        tag = 'r' if sx > 0 else 'l'
        HB = BK @ R(0, 0, -sx * alpha)
        # cover board (berry), page block (cream), top sheet (bright cream)
        box('book_cover_' + tag, berry, center=(sx * 0.27, 0.045, 0.0), size=(0.54, 0.055, 0.76), xf=HB)
        box('book_pages_' + tag, cream, center=(sx * 0.255, -0.012, 0.0), size=(0.49, 0.085, 0.68), xf=HB)
        box('book_top_' + tag, page_m, center=(sx * 0.255, -0.060, 0.0), size=(0.475, 0.014, 0.665), xf=HB)
        # slightly darker page edge strip on the outside
        box('book_edge_' + tag, cpaper('book_edge', 'cream_edge', rough=0.9, bump=0.2, grain=64),
            center=(sx * 0.487, -0.058, 0.0), size=(0.018, 0.02, 0.665), xf=HB)
    # spine strip
    box('book_spine', berry_d, center=(0.0, 0.03, 0.0), size=(0.075, 0.115, 0.765), xf=BK)
    box('book_spine_hi', cpaper('book_spine_hi', 'berry_hi', rough=0.82, bump=0.22, grain=58),
        center=(0.0, -0.035, 0.0), size=(0.032, 0.02, 0.72), xf=BK)

    # --- left page: "story lines" + small leaf stamp
    HL = BK @ R(0, 0, alpha)
    yb = -0.070
    for k, (lx, lz, lw) in enumerate([(-0.245, 0.175, 0.29), (-0.225, 0.095, 0.25), (-0.255, 0.015, 0.30)]):
        box('book_line_%d' % k, honey_d, center=(lx, yb, lz), size=(lw, 0.008, 0.026), xf=HL)
    # little green leaf sprig at lower left
    box('book_sprig_stem', forest, center=(-0.305, yb, -0.185), size=(0.018, 0.01, 0.13),
        rot=(0, rad(24), 0), xf=HL)
    for k, (lx, lz, ang, key, mk) in enumerate([(-0.325, -0.145, 0.7, 'forest', forest),
                                                 (-0.255, -0.20, -0.8, 'moss_dark', forest_hi),
                                                 (-0.335, -0.085, 0.3, 'forest_hi', forest_hi)]):
        pts = wobbly_ellipse(0.06, 0.026, n=10, wob=0.08, seed=90 + k)
        prism('book_leaf_%d' % k, pts, 0.0, -0.010, [mk, mk], 0, 1, 1,
              xf=HL @ T(lx, -0.077, lz) @ R(rad(90), 0, ang))
    # --- right page: tiny sun + hill + red mushroom picture, plus 2 short lines
    HR = BK @ R(0, 0, -alpha)
    # sun
    pts = wobbly_ellipse(0.070, 0.070, n=18, wob=0.04, seed=95)
    prism('book_sun', pts, 0.0, -0.012, [honey_hi, honey_hi], 0, 1, 1,
          xf=HR @ T(0.335, -0.077, 0.215) @ R(rad(90), 0, 0))
    # sun rays (tiny honey slivers)
    for k in range(6):
        a = math.tau * k / 6 + 0.3
        sx_, sz_ = 0.335 + 0.105 * math.cos(a), 0.215 + 0.105 * math.sin(a)
        box('book_ray_%d' % k, honey, center=(sx_, yb, sz_), size=(0.042, 0.008, 0.016),
            rot=(0, -a, 0), xf=HR)
    # hill
    pts = wobbly_ellipse(0.175, 0.085, n=16, wob=0.06, seed=96)
    prism('book_hill', pts, 0.0, -0.012, [forest_hi, forest_hi], 0, 1, 1,
          xf=HR @ T(0.255, -0.079, -0.145) @ R(rad(90), 0, 0))
    # mushroom (stem + red cap)
    box('book_mush_stem', cream_hi, center=(0.225, yb, -0.13), size=(0.045, 0.008, 0.115), xf=HR)
    pts = wobbly_ellipse(0.082, 0.058, n=14, wob=0.05, seed=97)
    prism('book_mush_cap', pts, 0.0, -0.012, [berry, berry], 0, 1, 1,
          xf=HR @ T(0.225, -0.084, -0.068) @ R(rad(90), 0, 0))
    blob('book_mush_dot_a', cream_hi, center=(0.205, -0.094, -0.060), radii=(0.023, 0.012, 0.018),
         subdiv=1, xf=HR, fit=False)
    blob('book_mush_dot_b', cream_hi, center=(0.258, -0.094, -0.075), radii=(0.018, 0.012, 0.015),
         subdiv=1, xf=HR, fit=False)
    for k, (lx, lz, lw) in enumerate([(0.135, 0.235, 0.15), (0.155, 0.185, 0.12)]):
        box('book_rline_%d' % k, honey_d, center=(lx, yb, lz), size=(lw, 0.008, 0.024), xf=HR)
    # little rose flower at lower right of the picture
    blob('book_rose', rose, center=(0.315, -0.086, -0.198), radii=(0.042, 0.022, 0.042),
         subdiv=1, xf=HR, fit=False)
    blob('book_rose_c', honey, center=(0.315, -0.098, -0.198), radii=(0.018, 0.012, 0.018),
         subdiv=1, xf=HR, fit=False)
    # a ribbon bookmark hanging from the bottom of the book
    RX = G @ T(0.30, -0.845, 0.60) @ R(rad(-18), rad(10), rad(-6))
    box('book_ribbon', honey, center=(0, 0, -0.11), size=(0.085, 0.014, 0.30), xf=RX)
    tri_tuft('book_ribbon_end', honey_hi, pts=[(-0.055, 0, -0.34), (0.055, 0, -0.34), (0.0, 0.0, -0.255)],
             ridge_push=(0, -0.03, 0), xf=RX, fit=False)

    # ---------------- props on the base
    make_mushroom('fox_mush_L', loc=(-1.42, -0.40, 0.0), cap_r=0.34, stem_h=0.50, seed=31,
                  yaw=22, tilt=(4, -7), n_dots=5, dot_size=1.0)
    make_mushroom('fox_mush_B', loc=(-1.56, 0.38, 0.0), cap_r=0.29, stem_h=0.74, seed=32,
                  yaw=-16, tilt=(-5, 5), n_dots=4, dot_size=1.05, dot_theta=(-160, 20))
    make_flower('fox_flower_a', (-0.92, -0.90, 0.0), height=0.46, scale=1.02, seed=41, petal_key='white')
    make_flower('fox_flower_b', (1.02, -0.68, 0.0), height=0.41, scale=0.95, seed=42, petal_key='white')
    make_flower('fox_flower_c', (-1.62, -0.08, 0.0), height=0.34, scale=0.86, seed=43, petal_key='white')
    make_flower('fox_flower_d', (1.50, -0.52, 0.0), height=0.30, scale=0.82, seed=44, petal_key='rose')
    for i, (gx, gy, gs) in enumerate([(-1.74, -0.24, 0.95), (-1.12, -0.76, 0.8), (0.94, -1.02, 0.9),
                                       (1.60, -0.22, 0.8), (1.36, 0.30, 0.85), (-0.36, -1.10, 0.8),
                                       (-0.68, -0.98, 0.6)]):
        make_grass('fox_grass_%d' % i, (gx, gy, 0.0), scale=gs, seed=50 + i, blades=5)
    for i, (px, py, prx, pry, prz, key) in enumerate([(0.20, -1.08, 0.17, 0.12, 0.08, 'stone'),
                                                       (-0.64, -1.04, 0.13, 0.10, 0.07, 'stone_light'),
                                                       (1.26, -0.82, 0.12, 0.09, 0.065, 'stone_dark'),
                                                       (-1.28, -0.88, 0.10, 0.08, 0.055, 'stone')]):
        make_pebble('fox_pebble_%d' % i, (px, py, 0.0), rx=prx, ry=pry, rz=prz, seed=60 + i, key=key)
    # tiny fallen leaves
    for i, (lx, ly, ang, key) in enumerate([(-0.42, -0.86, 0.7, 'honey'), (1.10, -0.98, -0.9, 'rose'),
                                             (-1.16, 0.44, 2.1, 'honey_hi')]):
        mk = cpaper('fox_leaf_' + key, key, rough=0.86, bump=0.24, grain=58, mottle=0.08)
        leaf('fox_fallen_%d' % i, mk, base=(lx, ly, 0.03), tip=(lx + 0.24 * math.cos(ang), ly + 0.22 * math.sin(ang), 0.045),
             side=(-math.sin(ang), math.cos(ang), 0.2), width=0.13, fold=0.035)

    # ---------------- night accents: fireflies + warm book light
    if TIME == 'night':
        for i, (fx, fy, fz, fs, pw) in enumerate([
                (-1.70, 0.05, 3.10, 0.036, 3.2), (-1.94, 0.0, 2.18, 0.028, 2.2),
                (-1.95, -0.22, 0.84, 0.030, 2.2), (1.92, 0.05, 3.02, 0.036, 3.0),
                (2.04, 0.05, 2.42, 0.027, 2.2), (0.94, -0.96, 1.70, 0.032, 2.6),
                (-0.98, -0.72, 3.02, 0.028, 2.2)]):
            add_firefly('fox_firefly_%d' % i, (fx, fy, fz), size=fs, power=pw)
        add_point('fox_book_glow', (0.0, -1.32, 1.08), 10.0, (1.0, 0.74, 0.46), radius=0.22)

    # ---------------- camera, world, lights
    cam = setup_camera(az_deg=0.0, el_deg=13.0, fit=0.84, target=(0.0, 0.0, 1.5))
    if TIME == 'day':
        setup_world((1.0, 0.94, 0.86), 0.26)
        setup_render(samples=samples, threads=threads, exposure=-0.21)
        add_area('key', (5.2, -5.6, 8.6), (0.25, 0.0, 1.15), 1680, (1.0, 0.92, 0.82), 6.0)
        add_area('fill', (-6.2, -5.2, 3.4), (0.0, 0.0, 1.2), 560, (1.0, 0.96, 0.91), 7.0)
        add_area('rim', (3.2, 5.2, 6.8), (0.1, 0.0, 1.7), 740, (1.0, 0.84, 0.62), 4.5)
    else:
        setup_world((0.30, 0.36, 0.74), 0.24)
        setup_render(samples=samples, threads=threads, exposure=0.04)
        add_area('moon_key', (-5.4, -4.2, 8.8), (0.0, 0.0, 1.3), 1820, (0.54, 0.68, 1.0), 6.0)
        add_area('cool_fill', (5.6, -5.2, 3.4), (0.0, 0.0, 1.2), 400, (0.58, 0.62, 0.96), 7.0)
        add_area('warm_rim', (4.2, 4.8, 6.4), (0.1, 0.0, 1.9), 820, (1.0, 0.72, 0.44), 4.5)
    return cam


# ============================================================================
# Asset 2 — MUSHROOM FOREST  (paper diorama island)
# ============================================================================

def build_mushroom_forest(samples=72, threads=10):
    rnd = random.Random(SEED + 202)

    # ---------------- layered paperboard island
    layers = [
        dict(rx=2.48, ry=1.94, z=-0.42, d=0.16, top='base_bot', side='base_bot_side', dx=-0.05, dy=0.03, yaw=2.2, seed=511),
        dict(rx=2.35, ry=1.82, z=-0.20, d=0.22, top='base_mid', side='base_mid_side', dx=0.09, dy=-0.04, yaw=-2.4, seed=512),
        dict(rx=2.18, ry=1.66, z=0.0, d=0.20, top='base_top', side='base_top_side', dx=-0.05, dy=0.03, yaw=1.2, seed=513),
    ]
    layer_stack(layers, 'forestbase')
    # mossy cut-out patches on the top sheet
    flat_blob('forest_patch_a', 'patch_dark', rx=1.06, ry=0.60, cx=-1.02, cy=0.56, z_top=0.016, depth=0.022, seed=81, yaw=0.25)
    flat_blob('forest_patch_b', 'patch_light', rx=0.92, ry=0.52, cx=0.80, cy=-0.50, z_top=0.018, depth=0.022, seed=82, yaw=-0.35)
    flat_blob('forest_patch_c', 'patch_dark', rx=0.58, ry=0.36, cx=1.52, cy=0.48, z_top=0.015, depth=0.022, seed=83, yaw=0.15)
    flat_blob('forest_patch_d', 'patch_light', rx=0.52, ry=0.30, cx=-1.55, cy=-0.72, z_top=0.017, depth=0.022, seed=84, yaw=-0.2)

    # ---------------- pond + stepping-stone path
    make_pond('forest_pond', cx=-0.98, cy=-0.98, rx=0.42, ry=0.275, seed=91)
    path_pts = [(0.42, -1.40, 0.20, 0.115), (0.36, -1.10, 0.17, 0.105), (0.46, -0.82, 0.16, 0.10),
                (0.54, -0.58, 0.145, 0.092)]
    for i, (px, py, prx, pry) in enumerate(path_pts):
        key = 'cream_edge' if i % 2 == 0 else 'stone_light'
        flat_blob('forest_path_%d' % i, key, rx=prx, ry=pry, cx=px, cy=py, z_top=0.030 - 0.002 * i,
                  depth=0.026, seed=95 + i, yaw=rnd.uniform(-0.4, 0.4), wob=0.11, n=18)

    # ---------------- trees & bushes
    make_conifer('forest_fir', (-1.32, 0.66, 0.0), height=3.50, r_max=1.02, seed=301,
                 tilt=(1.5, -2.0), yaw=18)
    make_round_tree('forest_round', (1.34, 0.64, 0.0), height=2.68, seed=302, yaw=-12, tilt=(-1.0, 2.0))
    make_bush('forest_bush_a', (-0.50, 0.60, 0.0), scale=0.95, seed=321)
    make_bush('forest_bush_b', (1.92, 0.10, 0.0), scale=0.60, seed=322, berry=False)

    # ---------------- mushrooms
    big_dots = [(rad(a), t, s) for (a, t, s) in [
        (-90, 0.35, 0.165), (-62, 0.64, 0.135), (-118, 0.62, 0.145),
        (-34, 0.44, 0.115), (-146, 0.42, 0.125), (-80, 0.80, 0.110),
        (-120, 0.81, 0.10)]]
    make_mushroom('forest_house', loc=(0.55, 0.10, 0.0), cap_r=0.98, stem_h=1.38, seed=331,
                  yaw=-10, tilt=(2.0, 2.0), dots=big_dots, house=True, skirt=True)
    make_mushroom('forest_mush_m', loc=(-0.98, -0.30, 0.0), cap_r=0.74, stem_h=1.02, seed=311,
                  yaw=15, tilt=(3, -4), n_dots=6, dot_size=1.0, skirt=True)
    make_mushroom('forest_mush_r', loc=(1.56, -0.42, 0.0), cap_r=0.60, stem_h=0.88, seed=312,
                  yaw=-20, tilt=(-3, 5), n_dots=5, dot_size=1.02, skirt=True,
                  dots=auto_dots(0.60, 5, 725, theta_range=(-190, 10)))
    make_mushroom('forest_mush_l', loc=(-1.72, -0.45, 0.0), cap_r=0.42, stem_h=0.62, seed=313,
                  yaw=10, tilt=(4, 6), n_dots=4, dot_size=1.05, skirt=False,
                  dots=auto_dots(0.42, 4, 726, theta_range=(-180, 0)))
    make_mushroom('forest_mush_t', loc=(0.06, -0.70, 0.0), cap_r=0.32, stem_h=0.46, seed=314,
                  yaw=-12, tilt=(-5, -4), n_dots=3, dot_size=1.12, skirt=False,
                  dots=auto_dots(0.32, 3, 727, theta_range=(-190, 10)))

    # ---------------- ferns
    make_fern('forest_fern_a', (-1.86, -0.10, 0.0), scale=0.95, yaw=8, tilt=(0, -6), seed=401, leaflets=6)
    make_fern('forest_fern_b', (1.28, -1.06, 0.0), scale=0.72, yaw=-28, tilt=(0, 8), seed=402, leaflets=5)
    make_fern('forest_fern_c', (-0.36, -1.28, 0.0), scale=0.52, yaw=-38, tilt=(0, -8), seed=403,
              leaflets=5, mat_key='forest_hi')

    # ---------------- flowers
    fl = [
        ('forest_flower_0', (-1.58, -0.86, 0.0), 0.48, 1.00, 'white', 431),
        ('forest_flower_1', (-0.40, -1.44, 0.0), 0.42, 0.94, 'white', 432),
        ('forest_flower_2', (0.90, -1.16, 0.0), 0.50, 1.00, 'white', 433),
        ('forest_flower_3', (1.12, -1.34, 0.0), 0.38, 0.86, 'white', 434),
        ('forest_flower_4', (-2.00, -0.26, 0.0), 0.43, 0.92, 'white', 435),
        ('forest_flower_5', (1.94, 0.40, 0.0), 0.42, 0.92, 'white', 436),
        ('forest_flower_6', (0.06, -1.06, 0.0), 0.34, 0.82, 'rose', 437),
        ('forest_flower_7', (-1.82, -1.10, 0.0), 0.32, 0.82, 'rose', 438),
    ]
    for (nm, pos, h, s, pk, sd) in fl:
        make_flower(nm, pos, height=h, scale=s, seed=sd, petal_key=pk)

    # ---------------- grass tufts
    gr = [(-2.00, -0.56, 0.95), (-1.44, -1.16, 0.85), (-0.74, -1.44, 0.9), (-0.10, -1.34, 0.75),
          (0.70, -1.44, 0.85), (1.44, -1.10, 0.9), (1.92, -0.72, 0.8), (1.98, 0.06, 0.8),
          (1.72, 0.42, 0.85), (0.92, 0.34, 0.75), (-0.62, 0.40, 0.8), (-1.74, 0.24, 0.85),
          (0.14, -0.44, 0.62), (-0.34, 0.24, 0.62)]
    for i, (gx, gy, gs) in enumerate(gr):
        make_grass('forest_grass_%d' % i, (gx, gy, 0.0), scale=gs, seed=450 + i, blades=5)

    # ---------------- pebbles
    for i, (px, py, prx, pry, prz, key) in enumerate([
            (-0.42, -1.14, 0.15, 0.11, 0.075, 'stone'), (-1.42, -0.66, 0.12, 0.095, 0.065, 'stone_light'),
            (0.72, -0.60, 0.11, 0.085, 0.06, 'stone_dark'), (1.24, 0.02, 0.13, 0.10, 0.07, 'stone'),
            (-0.12, -0.50, 0.10, 0.08, 0.055, 'stone_light'), (0.78, -0.88, 0.085, 0.07, 0.05, 'stone'),
            (1.66, -0.96, 0.10, 0.075, 0.055, 'stone_dark')]):
        make_pebble('forest_pebble_%d' % i, (px, py, 0.0), rx=prx, ry=pry, rz=prz, seed=470 + i, key=key)

    # ---------------- day butterfly / night fireflies + warm window & gill light
    if TIME == 'day':
        add_butterfly('forest_butterfly', (-0.46, -0.36, 2.76), scale=1.12, yaw=26, tilt=-16, seed=5)
    else:
        for i, (fx, fy, fz, fs, pw) in enumerate([
                (-2.04, 0.30, 3.00, 0.040, 3.2), (-2.20, -0.05, 1.96, 0.032, 2.2),
                (-0.58, 0.32, 3.14, 0.036, 2.8), (0.42, 0.00, 3.14, 0.042, 3.4),
                (1.62, 0.25, 3.26, 0.038, 3.0), (2.10, 0.20, 3.02, 0.034, 2.6),
                (0.92, -1.28, 1.04, 0.034, 2.4), (-0.48, -1.28, 0.90, 0.030, 2.2)]):
            add_firefly('forest_firefly_%d' % i, (fx, fy, fz), size=fs, power=pw)
        add_point('forest_window_glow', (0.61, -0.44, 1.02), 16.0, (1.0, 0.70, 0.40), radius=0.20)
        add_point('forest_gill_big', (0.55, -0.12, 1.30), 9.0, (1.0, 0.68, 0.42), radius=0.30)
        add_point('forest_gill_m', (-0.98, -0.42, 0.98), 5.0, (1.0, 0.68, 0.42), radius=0.25)

    # ---------------- camera, world, lights
    setup_camera(az_deg=0.0, el_deg=14.5, fit=0.84, target=(0.0, 0.0, 1.35))
    if TIME == 'day':
        setup_world((1.0, 0.94, 0.86), 0.28)
        setup_render(samples=samples, threads=threads, exposure=-0.28)
        add_area('key', (5.6, -5.8, 9.0), (0.2, 0.0, 1.1), 2250, (1.0, 0.92, 0.82), 6.5)
        add_area('fill', (-6.6, -5.4, 3.6), (0.0, 0.0, 1.2), 660, (1.0, 0.96, 0.90), 7.5)
        add_area('rim', (3.4, 5.6, 7.2), (0.0, 0.0, 1.6), 920, (1.0, 0.84, 0.62), 5.0)
    else:
        setup_world((0.30, 0.36, 0.74), 0.25)
        setup_render(samples=samples, threads=threads, exposure=0.10)
        add_area('moon_key', (-5.6, -4.4, 9.2), (0.0, 0.0, 1.3), 2250, (0.54, 0.68, 1.0), 6.5)
        add_area('cool_fill', (5.8, -5.4, 3.6), (0.0, 0.0, 1.2), 560, (0.58, 0.62, 0.96), 7.5)
        add_area('warm_rim', (4.6, 5.0, 6.8), (0.0, 0.0, 1.9), 1150, (1.0, 0.72, 0.44), 5.0)


# ============================================================================
# Asset 3 — GOMOKU ICON  (rounded paper board, 9x9, five in a row)
# ============================================================================

def make_gomoku_stone(name, mat, x, y, radius=0.138, height=0.112, seed=1, xf=None):
    prof_n = [(1.00, 0.0), (0.985, 0.12), (0.92, 0.34), (0.80, 0.56), (0.60, 0.76),
              (0.32, 0.90), (0.0, 0.97)]
    prof = [(r * radius, z * height) for (r, z) in prof_n]
    return lathe(name, prof, mat, segs=12, xf=xf @ T(x, y, 0.004), jitter=0.028,
                 seed=seed, recalc=True, fit=False, z_jitter=0.0)


def build_gomoku_icon(samples=72, threads=10):
    rnd = random.Random(SEED + 303)
    TILT = 57.0
    YAW = -6.5
    BM = R(0, 0, rad(YAW)) @ R(rad(TILT), 0, 0)

    board_top = cpaper('gomoku_board', 'board', rough=0.88, bump=0.27, grain=44, mottle=0.055, sheen=0.14)
    edge = cpaper('gomoku_edge', 'board_edge', rough=0.90, bump=0.24, grain=60, mottle=0.06)
    back_top = cpaper('gomoku_back', 'board_back', rough=0.86, bump=0.26, grain=46, mottle=0.085)
    back_side = cpaper('gomoku_back_side', 'board_back_side', rough=0.88, bump=0.24, grain=56, mottle=0.07)
    if TIME == 'night':
        line_m = paper('gomoku_line', c('line'), rough=0.55, bump=0.14, grain=62, mottle=0.05,
                       sheen=0.06, emission_hex='#FFD07A', emission_strength=0.26,
                       metallic=0.45, coat=0.25)
        frame_m = paper('gomoku_frame', c('frame'), rough=0.55, bump=0.14, grain=62, mottle=0.05,
                        sheen=0.06, emission_hex='#FFD07A', emission_strength=0.30,
                        metallic=0.45, coat=0.25)
        black_m = paper('gomoku_ink_stone', c('ink_stone'), rough=0.13, bump=0.045, grain=110,
                        mottle=0.035, spec=0.7, sheen=0.0, coat=0.5)
        pearl_m = paper('gomoku_pearl', c('pearl'), rough=0.36, bump=0.12, grain=70, mottle=0.045,
                        spec=0.5, sheen=0.25, coat=0.2, emission_hex='#FFE3AE', emission_strength=0.15)
        seat_black = paper('gomoku_seat_b', '#B58A45', rough=0.62, bump=0.12, grain=64, mottle=0.05,
                           metallic=0.3, coat=0.15, emission_hex='#C99A4E', emission_strength=0.12)
        seat_white = paper('gomoku_seat_w', '#A9803E', rough=0.62, bump=0.12, grain=64, mottle=0.05,
                           metallic=0.3, coat=0.15, emission_hex='#C99A4E', emission_strength=0.10)
    else:
        line_m = paper('gomoku_line', c('line'), rough=0.74, bump=0.16, grain=60, mottle=0.055, sheen=0.08)
        frame_m = paper('gomoku_frame', c('frame'), rough=0.74, bump=0.16, grain=60, mottle=0.055, sheen=0.08)
        black_m = paper('gomoku_ink_stone', c('ink_stone'), rough=0.27, bump=0.05, grain=110,
                        mottle=0.035, spec=0.65, sheen=0.0, coat=0.32)
        pearl_m = paper('gomoku_pearl', c('pearl'), rough=0.68, bump=0.18, grain=66, mottle=0.05,
                        spec=0.30, sheen=0.16)
        seat_black = None
        seat_white = paper('gomoku_seat_w', '#C38A2E', rough=0.74, bump=0.16, grain=62, mottle=0.05)
    tape_m = paper('gomoku_tape', c('tape'), rough=0.84, bump=0.24, grain=62, mottle=0.075,
                   sheen=0.12, alpha=0.94)
    tape_dot_m = cpaper('gomoku_tape_dot', 'cream_hi', rough=0.86, bump=0.2, grain=60, mottle=0.04)
    sprig_m = cpaper('gomoku_sprig', 'forest', rough=0.84, bump=0.24, grain=56, mottle=0.09)
    sprig_m2 = cpaper('gomoku_sprig2', 'forest_hi', rough=0.84, bump=0.24, grain=56, mottle=0.09)
    sprig_m3 = cpaper('gomoku_sprig3', 'moss_dark', rough=0.86, bump=0.24, grain=56, mottle=0.09)
    stem_m = cpaper('gomoku_stem', 'forest_dark', rough=0.86, bump=0.22, grain=60, mottle=0.08)
    berry_m = cpaper('gomoku_berry', 'berry', rough=0.42, bump=0.10, grain=80, mottle=0.05, spec=0.5, coat=0.2)

    # ---------------- backing card (slightly rotated / offset) + main board
    rounded_prism('gomoku_backing', 1.74, 1.74, 0.40, z_top=-0.088, z_bot=-0.215,
                  mats=[back_top, back_side, back_side], top_mat=0, side_mat=1, bottom_mat=2,
                  xf=BM @ T(0.045, -0.035, 0) @ R(0, 0, rad(4.2)), seg=8)
    rounded_prism('gomoku_board', 1.63, 1.63, 0.33, z_top=0.0, z_bot=-0.17,
                  mats=[board_top, edge, edge], top_mat=0, side_mat=1, bottom_mat=2,
                  xf=BM, seg=8)
    # thin inset cream-honey hairline on the face
    rounded_ring('gomoku_hairline', 1.548, 1.548, 0.295, 1.522, 1.522, 0.282, z=0.006,
                 thick=0.012, mat=frame_m, xf=BM, seg=8)
    # outer frame strip
    rounded_ring('gomoku_frame', 1.49, 1.49, 0.27, 1.428, 1.428, 0.235, z=0.012,
                 thick=0.016, mat=frame_m, xf=BM, seg=8)

    # ---------------- 9x9 grid
    SP = 0.315
    N = 9
    half = SP * (N - 1) / 2.0
    for i in range(N):
        p = -half + SP * i
        rz = rnd.uniform(-0.004, 0.004)
        box('grid_v_%d' % i, line_m, center=(p + rnd.uniform(-0.003, 0.003), 0.0, 0.008),
            size=(0.048, 2.575, 0.016), rot=(0, 0, rz), xf=BM)
        box('grid_h_%d' % i, line_m, center=(0.0, p + rnd.uniform(-0.003, 0.003), 0.005),
            size=(2.575, 0.048, 0.016), rot=(0, 0, rz), xf=BM)
    for k, (sx, sy) in enumerate([(0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]):
        disc('star_%d' % k, line_m, (sx * 2 * SP, sy * 2 * SP, 0.004), (0, 0, 1),
             radius=0.048, thick=0.016, sides=14, xf=BM)

    # ---------------- stones: ink / cream (day), obsidian / moon-pearl (night)
    def gp(col, row):
        return ((col - 4) * SP, (row - 4) * SP)

    BLACK = [(2, 4), (3, 4), (4, 4), (5, 4), (6, 4), (2, 6), (6, 2), (3, 1), (7, 7)]
    WHITE = [(1, 4), (7, 4), (3, 6), (5, 6), (4, 2), (2, 2), (5, 2), (6, 6)]
    for i, (c_, r_) in enumerate(BLACK):
        x, y = gp(c_, r_)
        if TIME == 'night':
            disc('stone_seat_b_%d' % i, seat_black, (x, y, 0.002), (0, 0, 1), radius=0.156,
                 thick=0.012, sides=18, xf=BM)
        make_gomoku_stone('stone_b_%d' % i, black_m, x, y, seed=600 + i, xf=BM)
    for i, (c_, r_) in enumerate(WHITE):
        x, y = gp(c_, r_)
        if TIME == 'day':
            disc('stone_seat_w_%d' % i, seat_white, (x, y, 0.002), (0, 0, 1), radius=0.148,
                 thick=0.012, sides=18, xf=BM)
        make_gomoku_stone('stone_w_%d' % i, pearl_m, x, y, seed=650 + i, xf=BM)

    # last-move berry-red dot on the winning stone (6,4)
    lx, ly = gp(6, 4)
    if TIME == 'night':
        dot_m = paper('gomoku_dot', '#FF5C76', rough=0.34, bump=0.06, grain=80, mottle=0.03,
                      spec=0.5, coat=0.2, emission_hex='#FF5C76', emission_strength=1.3)
    else:
        dot_m = paper('gomoku_dot', c('dot_red'), rough=0.40, bump=0.08, grain=80, mottle=0.04,
                      spec=0.5, coat=0.22)
    blob('gomoku_last_dot', dot_m, center=(lx, ly, 0.121), radii=(0.060, 0.060, 0.036),
         subdiv=2, jitter=0.02, seed=5, xf=BM, fit=False)

    # ---------------- washi tape tab across the top-left corner
    TX = BM @ T(-1.47, 1.47, 0.0) @ R(0, 0, rad(45))
    rounded_prism('gomoku_tape', 0.50, 0.115, 0.035, z_top=0.040, z_bot=0.012,
                  mats=[tape_m, tape_m, tape_m], top_mat=0, side_mat=1, bottom_mat=2,
                  xf=TX, seg=4)
    for i, (dx, dy) in enumerate([(-0.35, 0.012), (-0.175, -0.025), (0.0, 0.018), (0.175, -0.022), (0.35, 0.012)]):
        disc('tape_dot_%d' % i, tape_dot_m, (dx, dy, 0.036), (0, 0, 1), radius=0.041,
             thick=0.010, sides=10, xf=TX, wob=0.06, seed=700 + i)

    # ---------------- pressed leaf sprig + berries on the bottom-right corner
    tube('sprig_stem', [(1.12, -1.04, 0.030), (1.26, -1.19, 0.046), (1.44, -1.39, 0.058),
                        (1.68, -1.64, 0.070)],
         [0.028, 0.025, 0.021, 0.014], stem_m, sides=5, xf=BM)
    sprigs = [
        ((1.24, -1.18, 0.048), (0.99, -1.43, 0.072), (0.72, 0.69, 0.0), 0.20, 0.05, sprig_m),
        ((1.34, -1.28, 0.054), (1.60, -1.16, 0.076), (-0.72, 0.69, 0.0), 0.19, 0.05, sprig_m2),
        ((1.48, -1.42, 0.060), (1.29, -1.69, 0.086), (0.72, 0.69, 0.0), 0.18, 0.046, sprig_m3),
        ((1.56, -1.50, 0.066), (1.92, -1.78, 0.090), (-0.68, 0.73, 0.0), 0.19, 0.05, sprig_m2),
    ]
    for i, (b, tp, sd, wd, fd, mk) in enumerate(sprigs):
        leaf('sprig_leaf_%d' % i, mk, base=b, tip=tp, side=sd, width=wd, fold=fd,
             xf=BM, hint=(0, 0, 1), fit=False)
    for i, (bx, by, bz, br) in enumerate([(1.10, -1.24, 0.074, 0.060), (1.18, -1.10, 0.082, 0.052),
                                          (1.02, -1.04, 0.066, 0.046)]):
        blob('sprig_berry_%d' % i, berry_m, center=(bx, by, bz), radii=(br, br, br * 0.92),
             subdiv=2, jitter=0.04, seed=710 + i, xf=BM, fit=False)

    # tiny paper sparkle near the winning move (sits on the board, top-right of last dot)
    spark_m = paper('gomoku_spark', '#FFD98A' if TIME == 'night' else '#F0B64E', rough=0.7, bump=0.1, grain=70, mottle=0.04,
                    emission_hex='#FFE2A0' if TIME == 'night' else None,
                    emission_strength=1.6 if TIME == 'night' else 0.0)
    sxp, syp = lx + 0.215, ly + 0.215
    for k, ang in enumerate((0.0, math.pi / 2)):
        pts = wobbly_ellipse(0.105, 0.030, n=10, wob=0.10, seed=730 + k)
        prism('spark_%d' % k, pts, 0.0, -0.012, [spark_m, spark_m], 0, 1, 1,
              xf=BM @ T(sxp, syp, 0.062) @ R(0, 0, ang))

    # ---------------- camera, world, lights
    setup_camera(az_deg=0.0, el_deg=24.0, fit=0.84, target=(0.0, 0.0, 0.0))
    if TIME == 'day':
        setup_world((1.0, 0.94, 0.86), 0.42)
        setup_world((1.0, 0.94, 0.86), 0.26)
        setup_render(samples=samples, threads=threads, exposure=-0.12)
        add_area('key', (4.6, -6.6, 8.4), (0.0, 0.0, 0.0), 1280, (1.0, 0.92, 0.82), 6.5)
        add_area('fill', (-6.4, -5.6, 3.6), (0.0, 0.0, 0.0), 420, (1.0, 0.96, 0.90), 7.5)
        add_area('rim', (1.2, 6.0, 7.2), (0.0, 0.0, 0.2), 560, (1.0, 0.85, 0.64), 5.0)
    else:
        setup_world((0.30, 0.35, 0.72), 0.24)
        setup_render(samples=samples, threads=threads, exposure=0.20)
        add_area('moon_key', (-5.2, -6.2, 8.8), (0.0, 0.0, 0.0), 1900, (0.56, 0.68, 1.0), 6.5)
        add_area('cool_fill', (6.0, -5.6, 3.8), (0.0, 0.0, 0.0), 480, (0.58, 0.62, 0.96), 7.5)
        add_area('warm_rim', (4.4, 5.0, 6.2), (0.0, 0.0, 0.2), 1100, (1.0, 0.74, 0.46), 5.0)


# ============================================================================
# Main
# ============================================================================
BUILDERS = {}


def parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser()
    ap.add_argument('--subjects', default='fox,mushroom_forest,gomoku_icon')
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--samples', type=int, default=80)
    ap.add_argument('--threads', type=int, default=10)
    ap.add_argument('--outdir', default=RAW_DIR)
    ap.add_argument('--blenddir', default=BLEND_DIR)
    ap.add_argument('--timings', default=WORK_DIR + '/timings.json')
    return ap.parse_args(argv)


def main():
    global TIME
    args = parse_args()
    subjects = [s.strip() for s in args.subjects.split(',') if s.strip()]
    times = [t.strip() for t in args.times.split(',') if t.strip()]
    outdir = args.outdir or RAW_DIR
    os.makedirs(outdir, exist_ok=True)
    if args.blenddir:
        os.makedirs(args.blenddir, exist_ok=True)
    if args.timings:
        os.makedirs(os.path.dirname(args.timings), exist_ok=True)
    timings = {}
    if args.timings and os.path.exists(args.timings):
        try:
            with open(args.timings, 'r') as f:
                timings = json.load(f)
        except Exception:
            timings = {}
    failed = []
    t_all = time.time()
    for subject in subjects:
        if subject not in BUILDERS:
            print('SKIP unknown subject', subject)
            continue
        for tm in times:
            TIME = tm
            key = '%s_%s' % (subject, tm)
            png = os.path.join(outdir, 'b_paper_%s.png' % key)
            print('=== BUILD %s (samples=%d threads=%d) ===' % (key, args.samples, args.threads))
            try:
                reset_scene()
                time.sleep(0.05)
                BUILDERS[subject](samples=args.samples, threads=args.threads)
                dt = render_to(png, samples=args.samples, threads=args.threads)
                timings[key] = round(dt, 2)
                if args.timings:
                    with open(args.timings, 'w') as f:
                        json.dump(timings, f, indent=2, sort_keys=True)
                if args.blenddir:
                    blend_path = os.path.join(args.blenddir, 'b_paper_%s.blend' % key)
                    try:
                        bpy.context.preferences.filepaths.save_version = 0
                    except Exception:
                        pass
                    try:
                        bpy.ops.file.pack_all()
                    except Exception as ex:
                        print('pack_all note:', ex)
                    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
                    print('SAVED_BLEND', blend_path)
                print('DONE %s %.2fs -> %s' % (key, dt, png))
            except Exception:
                traceback.print_exc()
                failed.append(key)
                print('FAILED', key)
    print('ALL_DONE total=%.1fs failed=%s timings=%s' % (time.time() - t_all, failed, json.dumps(timings, sort_keys=True)))
    if failed:
        sys.exit(1)


BUILDERS['fox'] = build_fox
BUILDERS['mushroom_forest'] = build_mushroom_forest
BUILDERS['gomoku_icon'] = build_gomoku_icon

if __name__ == '__main__':
    main()
