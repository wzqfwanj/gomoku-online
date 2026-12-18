#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_c_watercolor.py  --  Style C: hand-painted watercolor 3D storybook renders.

Reproducible Blender 4.5 LTS (Cycles CPU) procedural scenes:
    fox, mushroom_forest, gomoku_icon   x   day, night
Outputs: 1024x1024 RGBA transparent PNGs + .blend files + timings.

Run (full batch, reproducible):
    /opt/blender-4.5.17/blender -b --factory-startup \
        --python /root/game-art/blender/style_c_watercolor.py -- [options]

Options (after `--`):
    --subjects fox,mushroom_forest,gomoku_icon   --times day,night
    --samples 96 --res 1024 --preview --reframe --no-blend --no-post --tag NAME
Post-processing (paper grain / pigment pooling / wash mottling / soft bleed / bloom)
is executed in a child process with /home/ai_infra/venv/bin/python (Pillow + numpy),
using the same file in `--post-child` mode.  All geometry, materials, lighting,
camera framing and noise are deterministic (fixed seeds).

Only writes under /root/game-art/{blender,out/raw/c_watercolor,out/blend,work/c_watercolor}.
"""
import sys
import os
import json
import math
import time
import random
import colorsys
import argparse
import subprocess

ROOT = "/root/game-art"
OUT_RAW = os.path.join(ROOT, "out/raw/c_watercolor")
OUT_BLEND = os.path.join(ROOT, "out/blend")
WORK = os.path.join(ROOT, "work/c_watercolor")
PREVIEW_DIR = os.path.join(WORK, "preview")
CHECK_DIR = os.path.join(PREVIEW_DIR, "check")
VENV_PY = "/home/ai_infra/venv/bin/python"
BLENDER = "/opt/blender-4.5.17/blender"
SEED = 20261218
TARGET_SPAN = 0.828      # raw subject extent (fraction of frame); post bleed adds ~0.3-0.5%
FRAME_VERSION = 3
THREADS = 10

try:
    import bpy
    import bmesh
    from mathutils import Vector, Matrix, Quaternion, Euler
    from mathutils import noise as mnoise
    HAS_BPY = True
except Exception:  # pragma: no cover - child postprocess runs without bpy
    HAS_BPY = False


# ============================================================================
#  Colour palette  (brand palette C-soft v2; sRGB hex -> linear for Blender)
# ============================================================================
BASE_DAY = {
    'grass_dark': '#5F9C6E', 'grass_mid': '#74AC7E', 'grass_light': '#8FBE84', 'grass_top': '#A9CD91',
    'earth': '#C0916A', 'earth_dark': '#9A7352',
    'leaf_dark': '#3F7E5C', 'leaf_mid': '#5F9C6E', 'leaf_light': '#8FBE84',
    'tree_dark': '#3E7E64', 'tree_mid': '#5E9E78', 'tree_light': '#8BBE8A', 'tree_honey': '#C9C26A',
    'trunk': '#A4744F', 'mint': '#BBD79E',
    'fox_orange': '#D97D3C', 'fox_deep': '#C96F36', 'fox_cream': '#FFF3DC',
    'fox_ear_in': '#F6C7B2', 'fox_blush': '#EE9296',
    'ink': '#3A2A20', 'eye': '#2B1B16',
    'honey': '#E9AD45', 'honey_light': '#F6C77A', 'honey_dark': '#B77C26',
    'rose': '#E8A0A8', 'berry': '#B93B52', 'berry_deep': '#8E2A3D',
    'mush_red': '#C9483F', 'mush_cream': '#FFF1D8', 'mush_spot': '#FFFAF0',
    'petal': '#FFF9EC', 'petal_center': '#F3C56B',
    'stone': '#C8BDAE', 'water': '#86C4BD', 'water_light': '#C6E6DC',
    'book_cover': '#B93B52', 'book_page': '#FFF8EA', 'bookmark': '#F0B24A',
    'butterfly_honey': '#F3C56B', 'butterfly_rose': '#EFA5AC', 'butterfly_body': '#4A362A',
    'board_body': '#D99B5C', 'board_body_dark': '#B9763F',
    'board_paper': '#F2DDB6', 'board_paper_light': '#F9E9CC',
    'board_line': '#63391C', 'board_frame': '#84552C',
    'board_orn_leaf': '#7FB37E', 'board_orn_berry': '#C9483F', 'board_orn_gold': '#E2A93B',
    'stone_ink': '#2F2A35', 'stone_ink_light': '#4B4454', 'stone_ink_edge': '#16131B',
    'stone_pearl': '#FFFAEF', 'stone_pearl_dark': '#E2CEAC', 'stone_pearl_light': '#FFFFFF',
    'glint_warm': '#FFE7B0', 'glint_cool': '#C9D6FF', 'red_dot': '#C9483F',
    'moon': '#F6C77A',
}
BASE_NIGHT = {
    'grass_dark': '#355F60', 'grass_mid': '#4C8377', 'grass_light': '#7FB197', 'grass_top': '#6BA28C',
    'earth': '#6F5C66', 'earth_dark': '#514350',
    'leaf_dark': '#2D5A60', 'leaf_mid': '#417C76', 'leaf_light': '#74B09E',
    'tree_dark': '#2C5861', 'tree_mid': '#3E7872', 'tree_light': '#6EAE9C', 'tree_honey': '#8FCFAE',
    'trunk': '#6B4B4F', 'mint': '#8FD3B0',
    'fox_orange': '#D67B44', 'fox_deep': '#B45F36', 'fox_cream': '#F6E8D4',
    'fox_ear_in': '#E8A79E', 'fox_blush': '#DE8589',
    'ink': '#2A1C22', 'eye': '#1E141B',
    'honey': '#E9B465', 'honey_light': '#F6C77A', 'honey_dark': '#A9793C',
    'rose': '#E2707C', 'berry': '#D9616F', 'berry_deep': '#A84459',
    'mush_red': '#D9616F', 'mush_cream': '#F0DFCC', 'mush_spot': '#FFE9B8',
    'petal': '#F7E8D0', 'petal_center': '#F6C77A',
    'stone': '#918CA9', 'water': '#6C8AD0', 'water_light': '#B4C8F2',
    'book_cover': '#8E3A55', 'book_page': '#F3E3CC', 'bookmark': '#FFD98A',
    'butterfly_honey': '#F3C56B', 'butterfly_rose': '#E2707C', 'butterfly_body': '#2E2630',
    'board_body': '#27356E', 'board_body_dark': '#131C46',
    'board_paper': '#1E2B5E', 'board_paper_light': '#2C3B79',
    'board_line': '#E8C482', 'board_frame': '#DFB774',
    'board_orn_leaf': '#8FD3B0', 'board_orn_berry': '#F194A6', 'board_orn_gold': '#F6C77A',
    'stone_ink': '#181A3C', 'stone_ink_light': '#363B70', 'stone_ink_edge': '#06071A',
    'stone_pearl': '#F6EEDC', 'stone_pearl_dark': '#B7B2D8', 'stone_pearl_light': '#FFFAF0',
    'glint_warm': '#FFE5A8', 'glint_cool': '#C9D6FF', 'red_dot': '#F194A6',
    'moon': '#FFE5A8',
}


def _hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rgb_hex(rgb):
    return '#%02X%02X%02X' % tuple(int(max(0, min(1, c)) * 255 + 0.5) for c in rgb)


def _tint(rgb, mul, add=(0, 0, 0)):
    return tuple(max(0.0, min(1.0, rgb[i] * mul[i] + add[i])) for i in range(3))


def auto_tri(base, dk=0.72, ltv=0.46, sat_d=1.10, sat_l=0.80, edge_v=0.57, edge_s=1.16):
    """Derive (base, dark, light, edge) watercolor tones in sRGB hex from one brand base."""
    r, g, b = _hex_rgb(base)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)

    def hsv(hh, ss, vv):
        return colorsys.hsv_to_rgb(hh % 1.0, max(0.0, min(1.0, ss)), max(0.0, min(1.0, vv)))

    dark = hsv(h, s * sat_d, v * dk)
    dark = _tint(dark, (1.05, 0.99, 0.92))
    light = hsv(h, s * sat_l, v + (1.0 - v) * ltv)
    light = _tint(light, (1.02, 1.0, 0.97))
    edge = hsv(h, s * edge_s, v * edge_v)
    edge = _tint(edge, (1.04, 0.97, 0.90))
    return (base, _rgb_hex(dark), _rgb_hex(light), _rgb_hex(edge))


PAL = {}


def _build_palettes():
    pal = {}
    for t, base in (('day', BASE_DAY), ('night', BASE_NIGHT)):
        d = {}
        for k, hx in base.items():
            custom = None
            if k.startswith('stone_ink') or k.startswith('stone_pearl'):
                custom = (hx, None, None, None)
            if k == 'board_body':
                d[k] = auto_tri(hx, dk=0.78, ltv=0.30)
            elif k in ('board_paper',):
                d[k] = auto_tri(hx, dk=0.80, ltv=0.32, sat_l=0.75)
            elif k in ('fox_cream', 'mush_cream', 'petal', 'stone_pearl', 'book_page'):
                d[k] = auto_tri(hx, dk=0.80, ltv=0.30, sat_l=0.72, sat_d=1.25)
            elif k.startswith('stone_'):
                d[k] = auto_tri(hx, dk=0.74, ltv=0.42, sat_d=1.12, sat_l=0.80)
            elif k in ('tree_honey', 'mint'):
                d[k] = auto_tri(hx, dk=0.74, ltv=0.40, sat_l=0.8)
            else:
                d[k] = auto_tri(hx)
        # explicit overrides for the gomoku ink/pearl stones
        if t == 'day':
            d['stone_ink'] = ('#2F2A35', '#201C26', '#4B4454', '#15121A')
            d['stone_pearl'] = ('#FFFBF0', '#D6BE9A', '#FFFFFF', '#A98A62')
            d['board_paper'] = ('#F2DDB6', '#DFC69C', '#F9E9CC', '#C4A370')
            d['board_body'] = ('#D99B5C', '#B9763F', '#EDB879', '#96582E')
        else:
            d['stone_ink'] = ('#1B2148', '#0D1230', '#414C8C', '#070A20')
            d['stone_pearl'] = ('#F6EEDC', '#B7B2D8', '#FFFAF0', '#8C87B6')
            d['board_paper'] = ('#1E2B5E', '#111A42', '#2C3B79', '#0B1234')
            d['board_body'] = ('#27356E', '#131C46', '#3B4B8C', '#0E1638')
        pal[t] = d
    return pal


PAL = _build_palettes()


def wc_lin(h, a=1.0):
    """sRGB hex -> linear RGBA tuple for shader inputs."""
    r, g, b = _hex_rgb(h)
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), a)


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


# ============================================================================
#  Blender-side globals / small utilities
# ============================================================================
TIME = 'day'
NIGHT = False
MATS = {}
RNG = None


def mat_of(key, name=None, pal_key=None, **kw):
    name = name or key
    if name in MATS:
        return MATS[name]
    tri = PAL[TIME][pal_key or key]
    m = wc_mat(name, tri[0], tri[1], tri[2], tri[3], **kw)
    MATS[name] = m
    return m


def purge_scene():
    global MATS, RNG
    MATS = {}
    RNG = None
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ============================================================================
#  Watercolor material: wash noise + granulation + edge pooling + emission lift
# ============================================================================
def _node(nt, typ, loc=(0, 0)):
    n = nt.nodes.new(typ)
    n.location = loc
    return n


def wc_mat(name, base, dark, light, edge, *, rough=0.95, spec=0.08,
           mottle_scale=1.9, mottle_detail=3.5, warp=0.65, mottle_pos=(0.33, 0.5, 0.67),
           grain=0.30, grain_scale=7.0, grain_pos=(0.50, 0.72),
           edge_fac=0.58, edge_blend=0.42, edge_lo=0.46, edge_hi=0.97,
           point_fac=0.0, point_lo=0.55, point_hi=0.72,
           emission=0.16, emit_from='wash',
           bump=0.16, bump_scale=36.0, bump_dist=0.012,
           noise_coord='Object'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _node(nt, 'ShaderNodeOutputMaterial', (960, 0))
    bsdf = _node(nt, 'ShaderNodeBsdfPrincipled', (600, 0))
    tc = _node(nt, 'ShaderNodeTexCoord', (-1160, 0))

    # ---- 1. big wash: 3-stop noise blend dark -> base -> light ------------
    n1 = _node(nt, 'ShaderNodeTexNoise', (-880, 160))
    n1.noise_dimensions = '3D'
    n1.inputs['Scale'].default_value = mottle_scale
    n1.inputs['Detail'].default_value = mottle_detail
    n1.inputs['Roughness'].default_value = 0.56
    n1.inputs['Distortion'].default_value = warp
    nt.links.new(tc.outputs[noise_coord], n1.inputs['Vector'])
    ramp = _node(nt, 'ShaderNodeValToRGB', (-650, 160))
    ramp.color_ramp.interpolation = 'EASE'
    el = ramp.color_ramp.elements
    el[0].position = mottle_pos[0]
    el[0].color = wc_lin(dark)
    el[1].position = mottle_pos[2]
    el[1].color = wc_lin(light)
    mid = el.new(mottle_pos[1])
    mid.color = wc_lin(base)
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    cur = ramp.outputs['Color']

    # ---- 2. fine granulation: darker pigment settling ----------------------
    n2 = _node(nt, 'ShaderNodeTexNoise', (-880, -160))
    n2.noise_dimensions = '3D'
    n2.inputs['Scale'].default_value = grain_scale
    n2.inputs['Detail'].default_value = 2.4
    n2.inputs['Roughness'].default_value = 0.52
    n2.inputs['Distortion'].default_value = 0.25
    nt.links.new(tc.outputs[noise_coord], n2.inputs['Vector'])
    r2 = _node(nt, 'ShaderNodeValToRGB', (-650, -160))
    r2.color_ramp.interpolation = 'EASE'
    r2.color_ramp.elements[0].position = grain_pos[0]
    r2.color_ramp.elements[0].color = (0, 0, 0, 1)
    r2.color_ramp.elements[1].position = grain_pos[1]
    r2.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n2.outputs['Fac'], r2.inputs['Fac'])
    gmul = _node(nt, 'ShaderNodeMath', (-420, -160))
    gmul.operation = 'MULTIPLY'
    gmul.inputs[1].default_value = grain
    nt.links.new(r2.outputs['Color'], gmul.inputs[0])
    mixg = _node(nt, 'ShaderNodeMixRGB', (-180, 120))
    mixg.blend_type = 'MULTIPLY'
    mixg.inputs['Color2'].default_value = wc_lin(dark)
    nt.links.new(gmul.outputs[0], mixg.inputs['Fac'])
    nt.links.new(cur, mixg.inputs['Color1'])
    cur = mixg.outputs['Color']

    # ---- 3. edge pigment pooling (facing / fresnel) ------------------------
    lw = _node(nt, 'ShaderNodeLayerWeight', (-880, -440))
    lw.inputs['Blend'].default_value = edge_blend
    re = _node(nt, 'ShaderNodeValToRGB', (-650, -440))
    re.color_ramp.interpolation = 'EASE'
    re.color_ramp.elements[0].position = edge_lo
    re.color_ramp.elements[0].color = (0, 0, 0, 1)
    re.color_ramp.elements[1].position = edge_hi
    re.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(lw.outputs['Facing'], re.inputs['Fac'])
    emul = _node(nt, 'ShaderNodeMath', (-420, -440))
    emul.operation = 'MULTIPLY'
    emul.inputs[1].default_value = edge_fac
    nt.links.new(re.outputs['Color'], emul.inputs[0])
    mixe = _node(nt, 'ShaderNodeMixRGB', (80, 120))
    mixe.blend_type = 'MULTIPLY'
    mixe.inputs['Color2'].default_value = wc_lin(edge)
    nt.links.new(emul.outputs[0], mixe.inputs['Fac'])
    nt.links.new(cur, mixe.inputs['Color1'])
    cur = mixe.outputs['Color']

    # ---- 4. optional convex-tip darkening (pointiness) ---------------------
    if point_fac > 0.001:
        geo = _node(nt, 'ShaderNodeNewGeometry', (-880, -720))
        rp = _node(nt, 'ShaderNodeValToRGB', (-650, -720))
        rp.color_ramp.interpolation = 'EASE'
        rp.color_ramp.elements[0].position = point_lo
        rp.color_ramp.elements[0].color = (0, 0, 0, 1)
        rp.color_ramp.elements[1].position = point_hi
        rp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(geo.outputs['Pointiness'], rp.inputs['Fac'])
        pm = _node(nt, 'ShaderNodeMath', (-420, -720))
        pm.operation = 'MULTIPLY'
        pm.inputs[1].default_value = point_fac
        nt.links.new(rp.outputs['Color'], pm.inputs[0])
        mixp = _node(nt, 'ShaderNodeMixRGB', (330, 120))
        mixp.blend_type = 'MULTIPLY'
        mixp.inputs['Color2'].default_value = wc_lin(edge)
        nt.links.new(pm.outputs[0], mixp.inputs['Fac'])
        nt.links.new(cur, mixp.inputs['Color1'])
        cur = mixp.outputs['Color']

    # ---- 5. paper-grain bump -----------------------------------------------
    if bump > 0.001:
        nb = _node(nt, 'ShaderNodeTexNoise', (-880, -1000))
        nb.noise_dimensions = '3D'
        nb.inputs['Scale'].default_value = bump_scale
        nb.inputs['Detail'].default_value = 3.0
        nb.inputs['Roughness'].default_value = 0.58
        nb.inputs['Distortion'].default_value = 0.2
        nt.links.new(tc.outputs[noise_coord], nb.inputs['Vector'])
        bp = _node(nt, 'ShaderNodeBump', (80, -320))
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = bump_dist
        nt.links.new(nb.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])

    # ---- 6. principled: matte, no plastic sheen, emission lift -------------
    bsdf.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1.0)
    nt.links.new(cur if emit_from == 'final' else ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.42
    bsdf.inputs['Specular IOR Level'].default_value = spec
    bsdf.inputs['Coat Weight'].default_value = 0.0
    bsdf.inputs['Sheen Weight'].default_value = 0.0
    if emission > 0.0:
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = emission
    else:
        bsdf.inputs['Emission Strength'].default_value = 0.0
    nt.links.new(bsdf.outputs[0], out.inputs['Surface'])
    return m


def emission_mat(name, hexc, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _node(nt, 'ShaderNodeOutputMaterial', (240, 0))
    em = _node(nt, 'ShaderNodeEmission', (0, 0))
    em.inputs['Color'].default_value = wc_lin(hexc)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def eye_mat(name, hexc, night=False):
    return wc_mat(name, hexc, auto_tri(hexc, dk=0.55)[1], auto_tri(hexc, ltv=0.55)[2], '#120C0E',
                  rough=0.20, spec=0.55, mottle_scale=6.0, mottle_detail=2.0, mottle_pos=(0.38, 0.5, 0.62),
                  grain=0.05, bump=0.0, edge_fac=0.25, edge_blend=0.25, emission=0.06 if not night else 0.14,
                  emit_from='final')


# ============================================================================
#  Geometry helpers
# ============================================================================
def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_obj(name, verts, faces, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1),
             parent=None, smooth=True, subsurf=0, bevel=0.0, bevel_segs=3,
             weighted=False, mat_indices=None, solidify=0.0, quat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate(verbose=False)
    me.update()
    if smooth and len(me.polygons):
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    link(ob)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                me.materials.append(m)
            if mat_indices is not None:
                me.polygons.foreach_set('material_index', list(mat_indices))
        else:
            me.materials.append(mat)
    ob.location = loc
    if quat is not None:
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = quat
    else:
        ob.rotation_euler = rot
    ob.scale = scale
    if parent is not None:
        ob.parent = parent
    if solidify > 0.0:
        mod = ob.modifiers.new('solid', 'SOLIDIFY')
        mod.thickness = solidify
        mod.offset = 0.0
    if bevel > 0.0:
        mod = ob.modifiers.new('bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = bevel_segs
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(38)
        mod.use_clamp_overlap = True
    if subsurf > 0:
        mod = ob.modifiers.new('subsurf', 'SUBSURF')
        mod.levels = subsurf
        mod.render_levels = subsurf
        mod.uv_smooth = 'PRESERVE_BOUNDARIES'
    if weighted:
        mod = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
        mod.keep_sharp = False
        mod.weight = 60
    return ob


def add_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    link(e)
    e.location = loc
    e.rotation_euler = rot
    if parent is not None:
        e.parent = parent
    return e


def uvsphere_data(segs=28, rings=16, wobble=0.0, seed=0.0):
    verts = [(0.0, 0.0, 1.0)]
    for i in range(1, rings):
        phi = math.pi * i / rings
        sp = math.sin(phi)
        cp = math.cos(phi)
        for j in range(segs):
            th = 2 * math.pi * j / segs
            x = sp * math.cos(th)
            y = sp * math.sin(th)
            z = cp
            if wobble:
                k = 1.0 + wobble * mnoise.noise(Vector((x * 1.7 + seed * 1.3, y * 1.7 + seed * 0.7, z * 1.7 + seed * 2.1)))
                x *= k
                y *= k
                z *= k
            verts.append((x, y, z))
    verts.append((0.0, 0.0, -1.0))
    faces = []
    for j in range(segs):
        faces.append((0, 1 + j, 1 + (j + 1) % segs))
    for i in range(rings - 2):
        a = 1 + i * segs
        b = 1 + (i + 1) * segs
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((a + j, b + j, b + j2, a + j2))
    last = len(verts) - 1
    a = 1 + (rings - 2) * segs
    for j in range(segs):
        faces.append((last, a + (j + 1) % segs, a + j))
    return verts, faces


def ellipsoid(name, loc, scale, mat, rot=(0, 0, 0), quat=None, segs=28, rings=16,
              wobble=0.0, seed=0.0, subsurf=0, parent=None, smooth=True):
    v, f = uvsphere_data(segs=segs, rings=rings, wobble=wobble, seed=seed)
    return mesh_obj(name, v, f, mat, loc=loc, rot=rot, quat=quat, scale=scale,
                    parent=parent, smooth=smooth, subsurf=subsurf)


def catmull_rom(pts, steps=6):
    P = [Vector(p) for p in pts]
    if len(P) < 2:
        return P
    ext = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(steps):
            t = s / steps
            t2 = t * t
            t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


def _interp_list(vals, t):
    if len(vals) == 1:
        return vals[0]
    x = t * (len(vals) - 1)
    i = min(int(x), len(vals) - 2)
    f = x - i
    return vals[i] * (1 - f) + vals[i + 1] * f


def lathe(name, profile, mat, segs=32, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1),
          parent=None, wobble=0.0, seed=0.0, bend=(0.0, 0.0), subsurf=0, smooth=True):
    zmax = max(z for r, z in profile) or 1.0
    verts = []
    rings = []
    for (r, z) in profile:
        if r <= 1e-6:
            idx = len(verts)
            verts.append((bend[0] * (z / zmax) ** 2, bend[1] * (z / zmax) ** 2, z))
            rings.append((idx, 0))
        else:
            start = len(verts)
            for j in range(segs):
                th = 2 * math.pi * j / segs
                k = 1.0 + wobble * mnoise.noise(Vector((math.cos(th) * 1.5 + seed * 1.7, math.sin(th) * 1.5 + seed * 0.6, z * 1.9 + seed * 0.9)))
                x = r * math.cos(th) * k + bend[0] * (z / zmax) ** 2
                y = r * math.sin(th) * k + bend[1] * (z / zmax) ** 2
                verts.append((x, y, z))
            rings.append((start, segs))
    faces = []
    for i in range(len(profile) - 1):
        a, ac = rings[i]
        b, bc = rings[i + 1]
        if ac == 0 and bc == segs:
            for j in range(segs):
                faces.append((a, b + (j + 1) % segs, b + j))
        elif ac == segs and bc == 0:
            for j in range(segs):
                faces.append((b, a + j, a + (j + 1) % segs))
        elif ac == segs and bc == segs:
            for j in range(segs):
                j2 = (j + 1) % segs
                faces.append((a + j, a + j2, b + j2, b + j))
    return mesh_obj(name, verts, faces, mat, loc=loc, rot=rot, scale=scale, parent=parent,
                    smooth=smooth, subsurf=subsurf)


def tube(name, pts, radii, mat, segs=14, steps=6, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1),
         parent=None, wobble=0.0, rng=None, smooth=True, subsurf=0, end_round=0.55):
    ctrl = [Vector(p) for p in pts]
    path = catmull_rom(ctrl, steps)
    n = len(path)
    ts = [i / (n - 1) for i in range(n)]
    rr = [_interp_list(radii, t) for t in ts]
    if wobble and rng is not None:
        rr = [max(0.002, r * (1.0 + wobble * rng.uniform(-1.0, 1.0))) for r in rr]
    tangents = []
    for i in range(n):
        if i == 0:
            tg = path[1] - path[0]
        elif i == n - 1:
            tg = path[-1] - path[-2]
        else:
            tg = path[i + 1] - path[i - 1]
        tangents.append(tg.normalized() if tg.length > 1e-9 else Vector((0, 0, 1)))
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    verts = []
    faces = []
    for i in range(n):
        tg = tangents[i]
        if i > 0:
            q = tangents[i - 1].rotation_difference(tg)
            nrm = q @ nrm
            nrm = (nrm - tg * nrm.dot(tg)).normalized()
        bn = tg.cross(nrm)
        for j in range(segs):
            th = 2 * math.pi * j / segs
            p = path[i] + nrm * (rr[i] * math.cos(th)) + bn * (rr[i] * math.sin(th))
            verts.append(tuple(p))
    for i in range(n - 1):
        a = i * segs
        b = (i + 1) * segs
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((a + j, a + j2, b + j2, b + j))
    c0 = len(verts)
    verts.append(tuple(path[0] - tangents[0] * rr[0] * end_round))
    for j in range(segs):
        faces.append((c0, (j + 1) % segs, j))
    c1 = len(verts)
    verts.append(tuple(path[-1] + tangents[-1] * rr[-1] * end_round))
    base = (n - 1) * segs
    for j in range(segs):
        faces.append((c1, base + j, base + (j + 1) % segs))
    return mesh_obj(name, verts, faces, mat, loc=loc, rot=rot, scale=scale, parent=parent,
                    smooth=smooth, subsurf=subsurf)


def ribbon(name, pts, widths, mat, side_hint=(0.0, -1.0, 0.0), loc=(0, 0, 0), rot=(0, 0, 0),
           parent=None, smooth=True, subsurf=0):
    P = [Vector(p) for p in pts]
    hint = Vector(side_hint).normalized()
    n = len(P)
    if not isinstance(widths, (list, tuple)):
        widths = [widths] * n
    verts = []
    for i, p in enumerate(P):
        tg = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
        tg = tg.normalized() if tg.length > 1e-9 else Vector((0, 0, 1))
        side = tg.cross(hint)
        if side.length < 1e-5:
            side = Vector((1, 0, 0))
        side.normalize()
        w = widths[i] * 0.5
        verts.append(tuple(p - side * w))
        verts.append(tuple(p + side * w))
    faces = []
    for i in range(n - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return mesh_obj(name, verts, faces, mat, loc=loc, rot=rot, parent=parent, smooth=smooth, subsurf=subsurf)


def curve_obj(name, pts, radius, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), cyclic=False,
              resolution=2, taper=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = resolution
    cu.resolution_u = 1
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
        if taper is not None:
            sp.points[i].radius = taper[i]
    sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu)
    link(ob)
    cu.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = rot
    if parent is not None:
        ob.parent = parent
    return ob


def wobble_line(p0, p1, amp=0.015, n=18, seed=0.0, rng=None):
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-9:
        return [tuple(p0)]
    d.normalize()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    pts = []
    for i in range(n + 1):
        t = i / n
        env = math.sin(math.pi * t) ** 0.7
        w1 = mnoise.noise(Vector((t * 5.2 + seed * 1.31, seed * 0.77, 0.35)))
        w2 = mnoise.noise(Vector((t * 5.2 + seed * 1.31, seed * 2.11, 7.35)))
        off = u * (amp * env * (w1 * 1.6 + 0.45 * math.sin(t * math.pi * 2.0 + seed))) + v * (amp * 0.6 * env * w2)
        pts.append(tuple(p0 + d * (L * t) + off))
    return pts


def leaf_pts(base, tip, lift=0.12, curve=0.35, n=7):
    """Curved leaf/blade centreline from base to tip, lifting in +Z."""
    b = Vector(base)
    t = Vector(tip)
    d = t - b
    pts = []
    for i in range(n + 1):
        u = i / n
        p = b + d * u
        p.z += lift * math.sin(math.pi * u) + 0.0
        p.x += curve * 0.0
        pts.append(tuple(p))
    return pts


def round_rect_outline(w, h, r, n=8):
    pts = []
    for (cx, cy, a0) in ((w / 2 - r, h / 2 - r, 0.0), (-(w / 2 - r), h / 2 - r, 90.0),
                         (-(w / 2 - r), -(h / 2 - r), 180.0), (w / 2 - r, -(h / 2 - r), 270.0)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def make_slab(name, w, h, depth, radius, mat_top, mat_side, loc=(0, 0, 0), rot=(0, 0, 0),
              parent=None, bevel=0.035, bevel_segs=3, n=8, wobble=0.0, rng=None, smooth=True):
    outline = round_rect_outline(w, h, radius, n)
    if wobble and rng is not None:
        outline = [(x + wobble * rng.uniform(-1, 1), y + wobble * rng.uniform(-1, 1)) for x, y in outline]
    N = len(outline)
    zt = depth / 2
    zb = -depth / 2
    verts = [(x, y, zt) for x, y in outline] + [(x, y, zb) for x, y in outline]
    faces = []
    fmat = []
    faces.append(tuple(range(N)))
    fmat.append(0)
    faces.append(tuple(reversed(range(N, 2 * N))))
    fmat.append(0)
    for i in range(N):
        i2 = (i + 1) % N
        faces.append((i, N + i, N + i2, i2))
        fmat.append(1)
    return mesh_obj(name, verts, faces, [mat_top, mat_side], loc=loc, rot=rot, parent=parent,
                    smooth=smooth, bevel=bevel, bevel_segs=bevel_segs, weighted=True, mat_indices=fmat)


# ============================================================================
#  Reusable scene pieces (mushrooms, flowers, grass, ferns, butterflies, moon)
# ============================================================================
def make_mushroom(tag, base, stem_h, cap_r, mm, rng, tilt=(0.0, 0.0), n_spots=7,
                  stem_ratio=0.30, cap_tilt=(0.0, 0.0), spot_size=(0.20, 0.31), skirt=True,
                  stem_lean=0.0, spot_mat=None):
    """mm: dict of materials: stem, cap, spot."""
    root = add_empty('mush_' + tag, base, (tilt[0], tilt[1], 0.0))
    sr = cap_r * stem_ratio
    prof = [(0.0, 0.0), (sr * 1.52, 0.0), (sr * 1.62, stem_h * 0.035), (sr * 1.24, stem_h * 0.15),
            (sr * 1.02, stem_h * 0.40), (sr * 0.93, stem_h * 0.68), (sr * 0.96, stem_h * 0.88),
            (sr * 1.08, stem_h * 0.97), (0.0, stem_h)]
    lathe('stem_' + tag, prof, mm['stem'], segs=26, wobble=0.035, seed=rng.uniform(0, 20),
          bend=(stem_lean * cap_r, 0.0), subsurf=1, parent=root)
    if skirt:
        ellipsoid('skirt_' + tag, (stem_lean * cap_r * 0.72, 0.0, stem_h * 0.72),
                  (sr * 1.62, sr * 1.62, sr * 0.42), mm['stem'], wobble=0.05, seed=rng.uniform(0, 20),
                  segs=20, rings=10, parent=root)
    cap_z = stem_h - 0.10 * cap_r
    cp = [(0.0, 0.015 * cap_r), (0.30 * cap_r, 0.0), (0.70 * cap_r, 0.0), (0.92 * cap_r, 0.045 * cap_r),
          (1.0 * cap_r, 0.13 * cap_r), (1.0 * cap_r, 0.25 * cap_r), (0.95 * cap_r, 0.38 * cap_r),
          (0.82 * cap_r, 0.53 * cap_r), (0.62 * cap_r, 0.66 * cap_r), (0.36 * cap_r, 0.76 * cap_r),
          (0.0, 0.80 * cap_r)]
    cap = lathe('cap_' + tag, cp, mm['cap'], loc=(0.0, 0.0, cap_z), rot=(cap_tilt[0], cap_tilt[1], 0.0),
                segs=40, wobble=0.032, seed=rng.uniform(0, 20), subsurf=1, parent=root)
    # cream spots hugging the dome
    cap_off = Vector((0.0, 0.0, cap_z))
    Rc = Euler((cap_tilt[0], cap_tilt[1], 0.0)).to_matrix()
    spots = []
    want_top = n_spots >= 5
    attempts = 0
    while len(spots) < n_spots and attempts < 200:
        attempts += 1
        if want_top and len(spots) == 0:
            s, phi = rng.uniform(0.02, 0.14), rng.uniform(-math.pi, math.pi)
        else:
            s = rng.uniform(0.30, 0.84)
            phi = -math.pi / 2 + rng.uniform(-1.22, 1.22)
        ux, uy = s * math.cos(phi), s * math.sin(phi)
        if any((ux - qx) ** 2 + (uy - qy) ** 2 < 0.085 for qx, qy, _ in spots):
            continue
        spots.append((ux, uy, rng.uniform(spot_size[0], spot_size[1])))
    for k, (ux, uy, frac) in enumerate(spots):
        s = math.hypot(ux, uy)
        phi = math.atan2(uy, ux)
        zloc = cap_r * (0.13 + 0.67 * math.sqrt(max(0.0, 1.0 - s * s)))
        p_cap = Vector((s * cap_r * math.cos(phi), s * cap_r * math.sin(phi), zloc))
        n_cap = Vector((math.cos(phi) * s, math.sin(phi) * s, (zloc - 0.13 * cap_r) / (0.67 * cap_r) * 0.62)).normalized()
        p_root = cap_off + Rc @ p_cap
        n_root = (Rc @ n_cap).normalized()
        sr_s = frac * cap_r
        quat = n_root.to_track_quat('Z', 'Y')
        p_pos = p_root + n_root * (sr_s * 0.10)
        ellipsoid('spot_%s_%d' % (tag, k), tuple(p_pos), (sr_s, sr_s * rng.uniform(0.86, 1.0), sr_s * 0.34),
                  spot_mat or mm['spot'], quat=quat, segs=20, rings=10, wobble=0.10,
                  seed=rng.uniform(0, 50), parent=root)
    return root


def make_flower(tag, pos, h, size, mm, rng, tilt_x=0.0, tilt_y=0.0, petals=5, leaf=True,
                head_dir=None, stem_mat=None):
    """mm: dict petal, center, stem, leaf."""
    root = add_empty('flower_' + tag, pos, (tilt_x, tilt_y, 0.0))
    sway = rng.uniform(-0.06, 0.06) * h
    pts = [(0.0, 0.0, -0.02), (sway * 0.4, rng.uniform(-0.02, 0.02), h * 0.45),
           (sway, rng.uniform(-0.03, 0.03), h * 0.98)]
    tube('stem_' + tag, pts, [0.030 * size + 0.008, 0.023 * size + 0.006, 0.020 * size + 0.004],
         stem_mat or mm['stem'], segs=9, steps=5, parent=root, wobble=0.06, rng=rng)
    if leaf:
        sgn = 1.0 if rng.random() > 0.5 else -1.0
        lz = h * rng.uniform(0.22, 0.38)
        lp = [(sway * 0.4, 0.0, lz), (sgn * 0.11 * size, -0.02, lz + 0.05 * size),
              (sgn * 0.22 * size, -0.03, lz + 0.015 * size)]
        ribbon('leaf_' + tag, leaf_pts(lp[0], lp[2], lift=0.035, n=6), [0.035 * size, 0.085 * size, 0.095 * size, 0.075 * size, 0.045 * size, 0.02 * size, 0.004 * size],
               mm['leaf'], parent=root)
    top = Vector((sway, 0.0, h))
    if head_dir is None:
        nd = Vector((rng.uniform(-0.18, 0.18), -0.80, 0.62)).normalized()
    else:
        nd = Vector(head_dir).normalized()
    head = add_empty('head_' + tag, tuple(top), parent=root)
    head.rotation_euler = nd.to_track_quat('Z', 'Y').to_euler()
    for k in range(petals):
        a = 2 * math.pi * k / petals + rng.uniform(-0.08, 0.08)
        r = 0.105 * size
        ellipsoid('petal_%s_%d' % (tag, k), (r * math.cos(a), r * math.sin(a), 0.0),
                  (0.098 * size * rng.uniform(0.9, 1.08), 0.062 * size, 0.024 * size),
                  mm['petal'], rot=(0.0, 0.0, a), segs=18, rings=10, wobble=0.07,
                  seed=rng.uniform(0, 30), parent=head)
    ellipsoid('center_' + tag, (0.0, 0.0, 0.022 * size), (0.055 * size, 0.055 * size, 0.040 * size),
              mm['center'], segs=18, rings=10, wobble=0.06, seed=rng.uniform(0, 30), parent=head)
    return root


def make_butterfly(tag, pos, size, mm, rng, rot_z=0.0, wing_a=None, wing_b=None):
    root = add_empty('bfly_' + tag, pos, (rng.uniform(-0.12, 0.12), rng.uniform(-0.3, 0.3), rot_z + rng.uniform(-0.22, 0.22)))
    wa = wing_a or mm['wing_a']
    wb = wing_b or mm['wing_b']
    ellipsoid('bfly_body_' + tag, (0.0, -0.012, 0.0), (0.030 * size, 0.032 * size, 0.095 * size),
              mm['body'], rot=(0.0, 0.0, 0.10), segs=16, rings=10, parent=root)
    ellipsoid('bfly_head_' + tag, (0.0, -0.02, 0.10 * size), (0.045 * size, 0.042 * size, 0.046 * size),
              mm['body'], segs=16, rings=10, parent=root)
    for sgn, ry in ((-1.0, -0.52), (1.0, 0.52)):
        ellipsoid('bfly_uw_%s_%s' % (tag, 'L' if sgn < 0 else 'R'),
                  (sgn * 0.180 * size, 0.022, 0.085 * size), (0.175 * size, 0.024 * size, 0.128 * size),
                  wa, rot=(0.06, ry, sgn * -0.26), segs=22, rings=12, wobble=0.06,
                  seed=rng.uniform(0, 20), parent=root)
        ellipsoid('bfly_lw_%s_%s' % (tag, 'L' if sgn < 0 else 'R'),
                  (sgn * 0.135 * size, 0.006, -0.072 * size), (0.118 * size, 0.020 * size, 0.092 * size),
                  wb, rot=(0.06, ry * 0.82, sgn * -0.44), segs=20, rings=10, wobble=0.06,
                  seed=rng.uniform(0, 20), parent=root)
        ellipsoid('bfly_dot_%s_%s' % (tag, 'L' if sgn < 0 else 'R'),
                  (sgn * 0.205 * size, -0.002, 0.100 * size), (0.044 * size, 0.022 * size, 0.042 * size),
                  mm['dot'], rot=(0.0, ry, sgn * -0.26), segs=16, rings=8, parent=root)
        ant = [(sgn * 0.018 * size, -0.02, 0.118 * size), (sgn * 0.052 * size, -0.035, 0.180 * size),
               (sgn * 0.100 * size, -0.045, 0.212 * size)]
        curve_obj('bfly_ant_%s_%s' % (tag, 'L' if sgn < 0 else 'R'),
                  catmull_rom(ant, 4), 0.007 * size, mm['body'], parent=root, resolution=1)
    return root


def make_firefly(tag, pos, r, mat_core, mat_halo=None):
    e = ellipsoid('firefly_' + tag, pos, (r, r, r), mat_core, segs=14, rings=8)
    e.visible_shadow = False
    e.visible_diffuse = False
    e.visible_glossy = False
    return e


def make_crescent(name, pos, R, mat, spin=0.0, thickness=0.055, n=30, r_ratio=0.87, d_ratio=0.42):
    """Crescent in XZ plane facing -Y (camera). Local mesh built normalised then scaled."""
    Rr = 1.0
    rr = r_ratio
    d = d_ratio
    xi = (Rr * Rr - rr * rr + d * d) / (2.0 * d)
    yi = math.sqrt(max(0.0, Rr * Rr - xi * xi))
    th0 = math.atan2(yi, xi)
    al0 = math.atan2(yi, xi - d)
    cs, sn = math.cos(spin), math.sin(spin)

    def rot2(x, y):
        return (x * cs - y * sn, x * sn + y * cs)

    out = []
    inn = []
    for k in range(n + 1):
        th = th0 + (2 * math.pi - 2 * th0) * k / n
        out.append(rot2(Rr * math.cos(th), Rr * math.sin(th)))
    for k in range(1, n):
        al = (2 * math.pi - al0) + (2 * al0 - 2 * math.pi) * k / n
        inn.append(rot2(d + rr * math.cos(al), rr * math.sin(al)))
    # strip: outer pts 0..n, inner pts correspond to k=1..n-1
    verts2 = out + inn
    faces = []
    for k in range(n - 1):
        faces.append((k, k + 1, n + 1 + k, n + k))
    # close ends with triangles: (out[0], out[1], inn[0]) is already first quad degenerate at outer[0]==inner[0]?
    # first quad uses verts out[0], out[1], inn[1], inn[0] where inn[0] is first inner (k=1) -> not degenerate.
    # need small triangles at both tips:
    faces.append((0, n + 0, n + 1))       # tip 1: out0, inn(k=1), out1  (order adjusted below)
    faces[-1] = (0, 1, n + 0)
    faces.append((n, n + n - 2 + 0, 0))   # placeholder removed below
    faces.pop()
    # last tip: out[n-1], out[n], inn_last
    faces.append((n - 1, n, n + (n - 2)))
    verts = [(x, y, 0.0) for x, y in verts2]
    ob = mesh_obj(name, verts, faces, mat, loc=pos, rot=(math.radians(90), 0.0, 0.0),
                  scale=(R, R, R), solidify=thickness, smooth=False)
    ob.visible_shadow = False
    return ob


def frame_point(fr, u, v, frac=0.0):
    """World position for a normalised frame coordinate (u from left, v from bottom).
    frac: offset toward scene from the target plane (negative = closer to camera)."""
    loc = Vector(fr['loc'])
    q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0))
    up = q @ Vector((0, 1, 0))
    fwd = q @ Vector((0, 0, -1))
    return loc + right * ((u - 0.5) * fr['ortho']) + up * ((v - 0.5) * fr['ortho']) + fwd * (fr['dist'] + frac)


def make_stars(fr, positions, mat, rng, base_frac=0.007):
    objs = []
    for i, (u, v, f) in enumerate(positions):
        p = frame_point(fr, u, v, frac=-1.0)
        r = base_frac * f * fr['ortho']
        objs.append(make_firefly('star_%d' % i, tuple(p), r, mat))
    return objs


# ============================================================================
#  Camera / framing / render / lights
# ============================================================================
CAM_SPECS = {
    'fox': dict(target=(0.05, 0.0, 1.10), offset=(0.24, -1.0, 0.35), ortho=4.7, dist=12.0, span=0.838),
    'mushroom_forest': dict(target=(0.0, 0.0, 1.20), offset=(0.27, -1.0, 0.41), ortho=5.7, dist=13.0, span=0.832),
    'gomoku_icon': dict(target=(0.0, 0.0, 0.30), offset=(0.14, -1.0, 2.30), ortho=6.8, dist=14.0, span=0.842),
}


def default_framing(subject):
    sp = CAM_SPECS[subject]
    off = Vector(sp['offset']).normalized()
    target = Vector(sp['target'])
    loc = target + off * sp['dist']
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=sp['ortho'], dist=sp['dist'],
                target=list(target), offset=list(sp['offset']))


def apply_camera(fr):
    cam_d = bpy.data.cameras.new('WC_Camera')
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = fr['ortho']
    cam_d.clip_start = 0.1
    cam_d.clip_end = 100.0
    cam = bpy.data.objects.new('WC_Camera', cam_d)
    link(cam)
    cam.location = fr['loc']
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = Quaternion(fr['quat'])
    bpy.context.scene.camera = cam
    return cam


def refine_framing(fr, bbox, W, H, target_span):
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    wpp = fr['ortho'] / float(W)
    q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0))
    up = q @ Vector((0, 1, 0))
    loc = Vector(fr['loc'])
    loc += right * ((cx - W / 2.0) * wpp) + up * ((cy - H / 2.0) * wpp)
    span = max((x1 - x0), (y1 - y0)) / float(W)
    new_ortho = fr['ortho'] * span / target_span
    out = dict(fr)
    out['loc'] = list(loc)
    out['ortho'] = float(new_ortho)
    return out


def measure_bbox(path, thresh=0.035):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    arr = arr.reshape(h, w, 4)
    a = arr[..., 3]
    ys, xs = np.where(a > thresh)
    bpy.data.images.remove(img)
    if len(xs) == 0:
        return None
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def configure_render(res=1024, samples=96, threads=THREADS):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.adaptive_min_samples = 12
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    try:
        sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        sc.cycles.denoising_prefilter = 'ACCURATE'
        sc.cycles.denoising_quality = 'HIGH'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.use_fast_gi = False
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
    sc.render.film_transparent = True
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.pixel_aspect_x = 1.0
    sc.render.pixel_aspect_y = 1.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 25
    sc.render.image_settings.color_management = 'FOLLOW_SCENE'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.use_file_extension = True
    sc.render.film_transparent = True
    try:
        sc.render.dither_intensity = 1.0
    except Exception:
        pass


def set_world(hexc, strength):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('WC_World')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = _node(nt, 'ShaderNodeOutputWorld', (240, 0))
    bg = _node(nt, 'ShaderNodeBackground', (0, 0))
    bg.inputs['Color'].default_value = wc_lin(hexc)
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])


def area_light(name, loc, target, energy, color_hex, size=6.0, shape='DISK'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size
    ld.energy = energy
    ld.color = _hex_rgb(color_hex)
    ob = bpy.data.objects.new(name, ld)
    link(ob)
    ob.location = loc
    d = (Vector(target) - Vector(loc)).normalized()
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def point_light(name, loc, energy, color_hex, radius=0.3):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = _hex_rgb(color_hex)
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    link(ob)
    ob.location = loc
    return ob


# ============================================================================
#  POST-PROCESSING  (numpy + Pillow; run in child process by venv python)
# ============================================================================
def _to_u8(arr):
    import numpy as np
    return np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)


def _gblur(a, sigma_x, sigma_y=None):
    import numpy as np
    if sigma_y is None:
        sigma_y = sigma_x
    out = a.astype(np.float32, copy=True)
    for axis, sig in ((0, sigma_y), (1, sigma_x)):
        if sig <= 0.02:
            continue
        r = max(1, int(math.ceil(sig * 3.0)))
        k = np.exp(-0.5 * (np.arange(-r, r + 1, dtype=np.float32) / sig) ** 2)
        k /= k.sum()
        pad = [(0, 0)] * out.ndim
        pad[axis] = (r, r)
        p = np.pad(out, pad, mode='edge')
        acc = np.zeros_like(out)
        n = out.shape[axis]
        for i in range(2 * r + 1):
            sl = [slice(None)] * out.ndim
            sl[axis] = slice(i, i + n)
            acc += k[i] * p[tuple(sl)]
        out = acc
    return out


def _upsample(a, H, W):
    import numpy as np
    h, w = a.shape
    yi = np.linspace(0, h - 1, H, dtype=np.float32)
    xi = np.linspace(0, w - 1, W, dtype=np.float32)
    y0 = np.floor(yi).astype(np.int32)
    x0 = np.floor(xi).astype(np.int32)
    y1 = np.minimum(y0 + 1, h - 1)
    x1 = np.minimum(x0 + 1, w - 1)
    wy = (yi - y0)[:, None]
    wx = (xi - x0)[None, :]
    out = (a[y0][:, x0] * (1 - wy) * (1 - wx) + a[y1][:, x0] * wy * (1 - wx) +
           a[y0][:, x1] * (1 - wy) * wx + a[y1][:, x1] * wy * wx)
    return out.astype(np.float32)


def _noise_field(sigma, rng, H, W, sigma_y=None):
    import numpy as np
    sy = sigma_y if sigma_y is not None else sigma
    if max(sigma, sy) <= 4.0:
        a = rng.standard_normal((H, W)).astype(np.float32)
        if max(sigma, sy) > 0.3:
            a = _gblur(a, sigma, sy)
    else:
        k = max(1.0, min(sigma, sy) / 2.0)
        h = max(6, int(round(H / k)))
        w = max(6, int(round(W / k)))
        a = rng.standard_normal((h, w)).astype(np.float32)
        a = _gblur(a, max(0.4, sigma / k), max(0.4, sy / k))
        a = _upsample(a, H, W)
        a = _gblur(a, 0.9)
    a -= a.mean()
    a /= (a.std() + 1e-6)
    return a


def _smoothstep(x, a, b):
    import numpy as np
    t = np.clip((x - a) / (b - a + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _load_rgba(path):
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    return np.asarray(im).astype(np.float32) / 255.0


def _save_rgba(arr, path):
    from PIL import Image
    Image.fromarray(_to_u8(arr), 'RGBA').save(path, optimize=True)


def _save_rgb(arr, path):
    import numpy as np
    from PIL import Image
    Image.fromarray(_to_u8(np.clip(arr, 0, 1)), 'RGB').save(path, optimize=True)


POST_CFG = {
    # subject: (edge_strength, tooth_amount, wash_amount, fringe, bloom, sat)
    'fox':            dict(edge=0.50, tooth=0.058, wash=0.046, fringe=0.40, bloom=0.62, sat=1.07, edge_tint_d=(0.82, 0.75, 0.69), edge_tint_n=(0.62, 0.65, 0.91)),
    'mushroom_forest': dict(edge=0.50, tooth=0.060, wash=0.048, fringe=0.40, bloom=0.95, sat=1.07, edge_tint_d=(0.82, 0.75, 0.69), edge_tint_n=(0.62, 0.65, 0.91)),
    'gomoku_icon':    dict(edge=0.42, tooth=0.044, wash=0.030, fringe=0.34, bloom=0.95, sat=1.06, edge_tint_d=(0.84, 0.78, 0.72), edge_tint_n=(0.64, 0.67, 0.91)),
}


def postprocess(in_path, out_path, subject, time, seed=SEED, check_dir=None, verbose=True):
    import numpy as np
    from PIL import Image
    arr = _load_rgba(in_path)
    H, W = arr.shape[:2]
    night = (time == 'night')
    cfg = POST_CFG.get(subject, POST_CFG['fox'])
    rng = np.random.default_rng((seed + (101 if night else 17) + sum(ord(c) * 3 for c in subject)) & 0x7FFFFFFF)
    rgb = arr[..., :3].astype(np.float32).copy()
    A = np.clip(arr[..., 3].astype(np.float32), 0.0, 1.0)

    # ---- 1. wash mottling / pigment pooling inside the subject -------------
    wash_big = _noise_field(38.0, rng, H, W)
    wash_mid = _noise_field(10.0, rng, H, W)
    wash_sm = _noise_field(3.0, rng, H, W)
    wk = cfg['wash']
    val = 1.0 + wk * (0.95 * wash_big + 0.62 * wash_mid + 0.50 * wash_sm)
    rgb *= val[..., None]
    hue = _noise_field(31.0, rng, H, W)
    drift = 0.022 if not night else 0.014
    rgb[..., 0] *= 1.0 + drift * hue
    rgb[..., 1] *= 1.0 + 0.35 * drift * hue
    rgb[..., 2] *= 1.0 - 0.75 * drift * hue

    # ---- 2. paper tooth / fibres / granulation ------------------------------
    fine = _noise_field(0.70, rng, H, W)
    med = _noise_field(2.4, rng, H, W)
    coarse = _noise_field(7.5, rng, H, W)
    fib_h = _noise_field(4.6, rng, H, W, sigma_y=0.65)
    fib_v = _noise_field(0.65, rng, H, W, sigma_y=4.2)
    tooth = 0.50 * fine + 0.27 * med + 0.13 * coarse + 0.11 * (fib_h + fib_v) * 0.7
    tooth = (tooth - tooth.mean()) / (tooth.std() + 1e-6)
    ta = cfg['tooth'] * (1.0 if not night else 0.78)
    rgb *= (1.0 + ta * tooth)[..., None]
    # dry-brush paper show-through: lift the highest tooth peaks toward paper colour
    paper_col = np.array([1.0, 0.965, 0.885] if not night else [0.80, 0.78, 0.95], dtype=np.float32)
    dry = np.clip(tooth * 0.85 - 0.62, 0.0, 1.6) * (0.024 if not night else 0.016)
    rgb = rgb + paper_col * dry[..., None] * (0.55 + 0.45 * (1.0 - rgb))
    # dark granulation specks (pigment settled in paper valleys)
    speck = np.clip(fine - 0.95, 0.0, 2.2) * np.clip(0.55 + 0.5 * med, 0.0, 1.4)
    rgb *= (1.0 - 0.034 * speck)[..., None]

    # ---- 3. edge pigment pooling (tide marks at the silhouette) -------------
    Ab1 = _gblur(A, 3.0)
    Ab2 = _gblur(A, 9.5)
    e1 = np.clip((A - Ab1) * 2.2, 0.0, 1.0)
    e2 = np.clip((A - Ab2) * 1.9, 0.0, 1.0)
    edge = np.clip(0.72 * e1 + 0.44 * e2, 0.0, 1.0) * (A > 0.04)
    et_noise = np.clip(_noise_field(3.2, rng, H, W), -1.5, 1.5) / 1.5
    edge *= (0.84 + 0.16 * et_noise)
    edge_tint = np.array(cfg['edge_tint_n'] if night else cfg['edge_tint_d'], dtype=np.float32)
    es = cfg['edge'] * (0.94 if night else 1.0)
    rgb *= (1.0 - es * edge[..., None] * (1.0 - edge_tint))
    lum_e = (rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32))[..., None]
    sat_e = 0.26 if not night else 0.20
    rgb = lum_e + (rgb - lum_e) * (1.0 + sat_e * edge[..., None])
    rgb = np.clip(rgb, 0.0, 4.0)

    # ---- 4. soft watercolour bleed / wash fringe just outside the contour ---
    Ab3 = _gblur(A, 2.3)
    pm = rgb * A[..., None]
    den = np.maximum(_gblur(A, 2.8), 1e-3)
    near = _gblur(pm, 2.8) / den[..., None]
    fr = np.clip((Ab3 - A) * 1.55, 0.0, 1.0)
    fr *= np.clip(0.60 + 0.46 * _noise_field(4.2, rng, H, W), 0.0, 1.35)
    fr_a = np.clip(fr * cfg['fringe'], 0.0, 0.85) * (A < 0.995)
    paper_light = np.array([1.0, 0.972, 0.90] if not night else [0.70, 0.72, 0.96], dtype=np.float32)
    fcol = np.clip(0.66 * near + 0.34 * paper_light, 0.0, 1.0)
    P = rgb * A[..., None]
    A_bleed = fr_a * (1.0 - A)
    P = P + fcol * A_bleed[..., None]
    A_out = np.clip(A + A_bleed, 0.0, 1.0)

    # ---- 5. glow / bloom around emissive accents (fireflies, moon, spots) ---
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    if night:
        bright = _smoothstep(lum, 0.80, 0.985) * (A > 0.35)
        g1 = _gblur(bright, 6.0)
        g2 = _gblur(bright, 15.0)
        g3 = _gblur(bright, 32.0)
        glow = np.clip(0.58 * g1 + 0.40 * g2 + 0.18 * g3, 0.0, None) * cfg['bloom']
        glow_col = np.array([1.0, 0.80, 0.46], dtype=np.float32)
        P = P + glow_col * (glow * 1.35)[..., None]
        A_glow = np.clip(glow * 2.15 - 0.018, 0.0, 0.94)
        A_out = np.clip(A_out + A_glow * (1.0 - A_out), 0.0, 1.0)
    else:
        bright = _smoothstep(lum, 0.95, 1.0) * (A > 0.5)
        glow = 0.55 * _gblur(bright, 6.0) + 0.45 * _gblur(bright, 15.0)
        P = P + np.array([1.0, 0.93, 0.79], dtype=np.float32) * (glow * 0.30 * cfg['bloom'])[..., None]

    # ---- 6. tone polish -----------------------------------------------------
    rgb_out = P / np.maximum(A_out, 1e-4)[..., None]
    l2 = (rgb_out @ np.array([0.299, 0.587, 0.114], dtype=np.float32))[..., None]
    rgb_out = l2 + (rgb_out - l2) * cfg['sat']
    if not night:
        rgb_out = rgb_out * 0.990 + np.array([0.014, 0.009, 0.003], dtype=np.float32)
        # gentle warm highlight lift
        rgb_out = np.clip(rgb_out, 0.0, 1.0)
    else:
        low = np.clip(1.0 - l2, 0.0, 1.0)
        rgb_out = rgb_out + np.array([0.010, 0.008, 0.026], dtype=np.float32) * low * 0.9
        rgb_out = np.clip(rgb_out, 0.0, 1.0)
    rgb_out = np.clip(rgb_out, 0.0, 1.0)
    A_out = np.clip(A_out, 0.0, 1.0)
    A_out[A_out < 0.004] = 0.0
    rgb_out[A_out <= 0.0] = 0.0
    out = np.concatenate([rgb_out, A_out[..., None]], axis=2)
    _save_rgba(out, out_path)

    # ---- stats / checks -----------------------------------------------------
    ys, xs = np.where(A_out > 0.02)
    stats = {
        'file': out_path, 'w': int(W), 'h': int(H), 'mode': 'RGBA', 'time': time, 'subject': subject,
    }
    if len(xs):
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
        stats.update({
            'bbox': [x0, y0, x1 + 1, y1 + 1],
            'margin_left': round(x0 / W, 4), 'margin_right': round((W - 1 - x1) / W, 4),
            'margin_top': round(y0 / H, 4), 'margin_bottom': round((H - 1 - y1) / H, 4),
            'alpha_cover': round(float((A_out > 0.02).mean()), 4),
            'opaque_cover': round(float((A_out > 0.98).mean()), 4),
        })
    inside = A > 0.5
    if inside.any():
        lum_in = rgb_out[inside] @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        stats['mean_lum_inside'] = round(float(lum_in.mean()), 3)
        stats['p05_lum_inside'] = round(float(np.percentile(lum_in, 5)), 3)
        stats['p95_lum_inside'] = round(float(np.percentile(lum_in, 95)), 3)
        stats['mean_rgb_inside'] = [round(float(x), 3) for x in rgb_out[inside].mean(axis=0)]
    stats['raw_alpha_cover'] = round(float((A > 0.02).mean()), 4)
    if check_dir:
        os.makedirs(check_dir, exist_ok=True)
        for nm, bg in (('cream', (253, 246, 228)), ('navy', (27, 23, 54))):
            bgc = np.array(bg, dtype=np.float32) / 255.0
            comp = rgb_out * A_out[..., None] + bgc * (1.0 - A_out[..., None])
            _save_rgb(comp, os.path.join(check_dir, '%s_%s_on_%s.png' % (subject, time, nm)))
    return stats


def run_post(in_path, out_path, subject, time, check_dir=None):
    cmd = [VENV_PY, os.path.abspath(__file__), '--post-child', '--in', in_path, '--out', out_path,
           '--subject', subject, '--time', time]
    if check_dir:
        cmd += ['--check-dir', check_dir]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('postprocess failed (%s):\n%s\n%s' % (r.returncode, r.stdout[-1500:], r.stderr[-2500:]))
    stats = None
    for line in r.stdout.splitlines():
        if line.startswith('POST_STATS '):
            stats = json.loads(line[len('POST_STATS '):])
    return stats, r.stdout


def post_child_cli():
    a = sys.argv[1:]
    d = {}
    i = 0
    while i < len(a):
        if a[i] == '--post-child':
            i += 1
            continue
        if a[i].startswith('--'):
            d[a[i][2:]] = a[i + 1]
            i += 2
        else:
            i += 1
    st = postprocess(d['in'], d['out'], d.get('subject', 'fox'), d.get('time', 'day'),
                     seed=int(d.get('seed', SEED)), check_dir=d.get('check-dir'))
    print('POST_STATS ' + json.dumps(st, ensure_ascii=False))


# ============================================================================
#  SUBJECT 1 : FOX  (阿栗 sitting on a mossy slope, hugging a storybook)
# ============================================================================
def fox_top_z(x, y):
    h = [-9.0]
    for (cx, cy, cz, rx, ry, rz) in (
        (0.18, 0.78, 0.02, 1.92, 0.95, 0.74),
        (-0.20, 0.36, -0.03, 1.86, 1.02, 0.62),
        (0.02, -0.28, -0.10, 1.86, 1.10, 0.52),
    ):
        q = 1.0 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
        if q > 0:
            h.append(cz + rz * math.sqrt(q))
    return max(h)


def fox_lights(fr, night):
    if not night:
        set_world('#FFF4E6', 0.46)
        area_light('key_sun', (4.8, -5.4, 6.4), (0.0, 0.0, 1.2), 440, '#FFF1DE', size=7.5)
        area_light('fill_soft', (-5.4, -4.6, 2.8), (0.0, 0.0, 1.0), 168, '#FFF8EE', size=8.0)
        area_light('rim_warm', (-1.4, 5.2, 5.8), (0.0, 0.2, 1.4), 235, '#FFE8C4', size=6.5)
        area_light('top_air', (0.5, -0.8, 8.6), (0.0, 0.0, 0.8), 95, '#FFF4E8', size=7.0)
    else:
        set_world('#403C80', 0.84)
        area_light('key_moon', (-4.9, -5.2, 6.6), (0.0, 0.0, 1.2), 800, '#BCCBFF', size=7.5)
        area_light('fill_dusk', (5.0, -4.6, 2.8), (0.0, 0.0, 1.0), 380, '#B5A0FF', size=8.0)
        area_light('rim_gold', (1.8, 5.2, 5.6), (0.0, 0.2, 1.3), 430, '#F6C77A', size=6.5)
        area_light('top_air', (0.0, -1.2, 8.6), (0.0, 0.0, 0.9), 130, '#A0ACFF', size=7.0)


def build_fox(fr):
    rng = random.Random(20261218 + 11)
    night = NIGHT

    # ---------------- materials ------------------------------------------
    mm_mush = dict(
        stem=mat_of('mush_cream', name='fx_mush_stem', emission=0.22 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.12),
        cap=mat_of('mush_red', name='fx_mush_cap', emission=0.16 if not night else 0.18, mottle_scale=2.0, edge_fac=0.60, point_fac=0.30, bump=0.14),
        spot=mat_of('mush_spot', name='fx_mush_spot', emission=0.24 if not night else 0.80, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.12),
    )
    mm_flower = dict(
        petal=mat_of('petal', name='fx_petal', emission=0.24 if not night else 0.16, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9),
        center=mat_of('petal_center', name='fx_petal_center', emission=0.34 if not night else 0.28, mottle_scale=5.0, bump=0.05),
        stem=mat_of('grass_dark', name='fx_flower_stem', emission=0.13 if not night else 0.12, mottle_scale=3.4, bump=0.05),
        leaf=mat_of('leaf_mid', name='fx_flower_leaf', emission=0.14 if not night else 0.12, mottle_scale=3.2, bump=0.05),
    )
    mm_fern = dict(
        stem=mat_of('leaf_dark', name='fx_fern_stem', emission=0.12 if not night else 0.11, mottle_scale=3.0, bump=0.05),
        leaf=mat_of('leaf_mid', name='fx_fern_leaf', emission=0.15 if not night else 0.12, mottle_scale=3.0, edge_fac=0.42, bump=0.05),
        leaf2=mat_of('leaf_light', name='fx_fern_leaf2', emission=0.16 if not night else 0.12, mottle_scale=3.0, edge_fac=0.42, bump=0.05),
    )
    mm_bfly = dict(
        wing_a=mat_of('butterfly_honey', name='fx_bfly_a', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        wing_b=mat_of('butterfly_rose', name='fx_bfly_b', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        dot=mat_of('butterfly_honey', name='fx_bfly_dot', pal_key='fox_cream', emission=0.34, mottle_scale=5.0, bump=0.02, grain=0.1),
        body=mat_of('butterfly_body', name='fx_bfly_body', emission=0.10, mottle_scale=6.0, bump=0.02, grain=0.1),
    )
    mm_bfly2 = dict(
        wing_a=mat_of('butterfly_rose', name='fx_bfly2_a', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        wing_b=mat_of('butterfly_honey', name='fx_bfly2_b', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        dot=mm_bfly['dot'], body=mm_bfly['body'],
    )

    fox_lights(fr, night)

    # ---------------- mossy layered ground ---------------------------------
    grass_back = mat_of('grass_dark', name='fx_grass_back', emission=0.14 if not night else 0.20, mottle_scale=1.5, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.34, point_fac=0.0, bump=0.10, bump_scale=30.0)
    grass_mid = mat_of('grass_mid', name='fx_grass_mid', emission=0.16 if not night else 0.20, mottle_scale=1.6, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=30.0)
    grass_front = mat_of('grass_light', name='fx_grass_front', emission=0.17 if not night else 0.20, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.32, bump=0.10, bump_scale=30.0)
    grass_top_m = mat_of('grass_top', name='fx_grass_top', emission=0.17 if not night else 0.20, mottle_scale=1.6, mottle_detail=3.5, edge_fac=0.40, edge_blend=0.34, bump=0.10, bump_scale=28.0)

    ellipsoid('hill_back', (0.18, 0.78, 0.02), (1.92, 0.95, 0.74), grass_back, wobble=0.075, seed=1.2, subsurf=1, segs=40, rings=22)
    ellipsoid('hill_mid', (-0.20, 0.36, -0.03), (1.86, 1.02, 0.62), grass_mid, wobble=0.07, seed=2.4, subsurf=1, segs=40, rings=22)
    ellipsoid('hill_front', (0.02, -0.28, -0.10), (1.86, 1.10, 0.52), grass_front, wobble=0.065, seed=3.6, subsurf=1, segs=40, rings=22)
    ellipsoid('moss_patch_a', (-0.92, -0.52, 0.205), (0.62, 0.44, 0.15), grass_top_m, wobble=0.10, seed=4.4, segs=28, rings=14)
    ellipsoid('moss_patch_b', (1.02, 0.10, 0.35), (0.55, 0.38, 0.14), grass_top_m, wobble=0.10, seed=5.1, segs=28, rings=14)
    ellipsoid('moss_patch_c', (0.55, -0.72, 0.26), (0.36, 0.26, 0.09), grass_top_m, wobble=0.10, seed=5.8, segs=24, rings=12)

    # ---------------- fox 阿栗 --------------------------------------------
    orange = mat_of('fox_orange', name='fx_orange', emission=0.17 if not night else 0.19, mottle_scale=1.9, mottle_detail=4.0, edge_fac=0.62, edge_blend=0.40, point_fac=0.35, bump=0.09, bump_scale=34.0, grain=0.24)
    orange_d = mat_of('fox_deep', name='fx_orange_deep', emission=0.16 if not night else 0.17, mottle_scale=2.2, edge_fac=0.58, point_fac=0.35, bump=0.09, bump_scale=34.0, grain=0.24)
    cream = mat_of('fox_cream', name='fx_cream', emission=0.17 if not night else 0.20, mottle_scale=2.4, edge_fac=0.50, edge_blend=0.36, point_fac=0.20, bump=0.07, bump_scale=36.0, grain=0.16)
    ear_in = mat_of('fox_ear_in', name='fx_ear_in', emission=0.21 if not night else 0.22, mottle_scale=2.6, edge_fac=0.48, edge_blend=0.34, bump=0.07, bump_scale=36.0, grain=0.16)
    blush_m = mat_of('fox_blush', name='fx_blush', emission=0.46 if not night else 0.36, mottle_scale=3.4, edge_fac=0.36, edge_blend=0.30, bump=0.03, grain=0.08, rough=0.85)
    ink_m = mat_of('ink', name='fx_ink', emission=0.08, mottle_scale=5.0, edge_fac=0.30, bump=0.0, grain=0.10, rough=0.55, spec=0.30)
    brow_m = mat_of('honey_light', name='fx_brow', emission=0.38 if not night else 0.34, mottle_scale=4.0, edge_fac=0.35, bump=0.04, grain=0.10)
    eye_m = eye_mat('fx_eye', '#2B1B16', night=night)
    glint_hi = emission_mat('fx_glint_hi', '#FFF9EC', 5.0)
    glint_lo = emission_mat('fx_glint_lo', '#FFE9C0', 2.6)
    freckle_m = mat_of('honey_dark', name='fx_freckle', emission=0.16, mottle_scale=5.0, edge_fac=0.3, bump=0.0, grain=0.08)

    # base body
    ellipsoid('fox_body', (0.05, 0.02, 0.90), (0.66, 0.59, 0.64), orange, wobble=0.035, seed=11.0, subsurf=1, segs=36, rings=22)
    ellipsoid('fox_chest', (0.0, -0.42, 0.88), (0.44, 0.31, 0.46), cream, wobble=0.035, seed=12.0, subsurf=1, segs=32, rings=18)
    # head
    ellipsoid('fox_head', (0.0, -0.20, 1.76), (0.83, 0.70, 0.66), orange, wobble=0.028, seed=13.0, subsurf=1, segs=44, rings=26)
    # cheek fluff tips
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ellipsoid('fox_cheekfluff_' + tag, (sgn * 0.79, -0.12, 1.60), (0.21, 0.17, 0.15), orange_d,
                  rot=(0.0, sgn * 0.55, sgn * 0.15), wobble=0.06, seed=14.0 + sgn, segs=24, rings=14)
    # cream cheeks
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ellipsoid('fox_cheek_' + tag, (sgn * 0.27, -0.62, 1.55), (0.40, 0.27, 0.28), cream,
                  rot=(0.0, 0.0, sgn * 0.10), wobble=0.035, seed=15.0 + sgn, subsurf=1, segs=32, rings=18)
    # muzzle
    ellipsoid('fox_muzzle', (0.0, -0.85, 1.57), (0.29, 0.16, 0.19), cream, wobble=0.04, seed=16.0, subsurf=1, segs=32, rings=18)

    def cheek_front(s, x, z):
        cx = s * 0.27
        q = 1.0 - ((x - cx) / 0.40) ** 2 - ((z - 1.55) / 0.28) ** 2
        q = max(0.0, q)
        return -0.62 - 0.27 * math.sqrt(q)

    def muzzle_front(x, z):
        q = 1.0 - (x / 0.29) ** 2 - ((z - 1.57) / 0.19) ** 2
        q = max(0.0, q)
        return -0.85 - 0.16 * math.sqrt(q)

    # nose
    ellipsoid('fox_nose', (0.0, -1.004, 1.652), (0.098, 0.078, 0.074), ink_m, wobble=0.03, seed=17.0, segs=28, rings=16)
    # mouth "w"
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        pts = [(0.0, 1.585), (0.0, 1.552), (sgn * 0.030, 1.532), (sgn * 0.070, 1.518), (sgn * 0.115, 1.522), (sgn * 0.145, 1.540)]
        p3 = [(x, muzzle_front(x, z) - 0.010, z) for x, z in pts]
        curve_obj('fox_mouth_' + tag, catmull_rom(p3, 5), 0.0115, ink_m, resolution=2)
    # eyes
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ex, ez = sgn * 0.30, 1.865
        ey = -0.848
        ellipsoid('fox_eye_' + tag, (ex, ey, ez), (0.088, 0.064, 0.104), eye_m, segs=28, rings=18)
        ellipsoid('fox_glint1_' + tag, (ex - 0.028, ey - 0.058, ez + 0.036), (0.027, 0.016, 0.031), glint_hi,
                  rot=(0.0, 0.0, 0.25), segs=16, rings=10)
        ellipsoid('fox_glint2_' + tag, (ex + 0.032, ey - 0.056, ez - 0.030), (0.013, 0.010, 0.015), glint_lo,
                  segs=14, rings=8)
    # brows
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ellipsoid('fox_brow_' + tag, (sgn * 0.365, -0.795, 2.015), (0.085, 0.030, 0.034), brow_m,
                  rot=(0.0, sgn * 0.28, sgn * 0.24), wobble=0.08, seed=18.0 + sgn, segs=20, rings=10)
    # blush + freckles on cheeks
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        bx, bz = sgn * 0.495, 1.615
        by = cheek_front(sgn, bx, bz)
        n = Vector((sgn * 0.43, -0.87, 0.20)).normalized()
        qb = n.to_track_quat('Y', 'Z')
        ellipsoid('fox_blush_' + tag, (bx + n.x * 0.020, by + n.y * 0.020, bz + n.z * 0.020),
                  (0.132, 0.030, 0.086), blush_m, quat=qb, wobble=0.08, seed=19.0 + sgn, segs=24, rings=12)
        for k, (fx, fz) in enumerate(((0.585, 1.665), (0.635, 1.605), (0.585, 1.545))):
            fy = cheek_front(sgn, sgn * fx, fz)
            ellipsoid('fox_freckle_%s_%d' % (tag, k), (sgn * fx, fy - 0.008, fz), (0.020, 0.012, 0.020), freckle_m,
                      segs=14, rings=8)

    # ears (flattened tapered tubes) with inner ear pads
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        root = add_empty('ear_root_' + tag, (sgn * 0.475, 0.015, 2.14), (0.03, sgn * 0.34, 0.0))
        pts = [(0.0, 0.0, 0.0), (sgn * 0.016, 0.0, 0.27), (sgn * 0.065, 0.0, 0.54), (sgn * 0.125, 0.0, 0.79)]
        tube('ear_outer_' + tag, pts, [0.340, 0.322, 0.236, 0.125, 0.022], orange, segs=22, steps=7,
             scale=(1.0, 0.62, 1.0), parent=root, wobble=0.03, rng=rng)
        pts_i = [(sgn * -0.012, 0.0, 0.14), (sgn * 0.010, 0.0, 0.32), (sgn * 0.042, 0.0, 0.52), (sgn * 0.080, 0.0, 0.67)]
        tube('ear_inner_' + tag, pts_i, [0.208, 0.200, 0.136, 0.062, 0.012], ear_in, segs=20, steps=7,
             loc=(0.0, -0.142, 0.0), scale=(1.0, 0.30, 1.0), parent=root, wobble=0.04, rng=rng)

    # feet
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        ellipsoid('fox_foot_' + tag, (sgn * 0.43, -0.60, 0.49), (0.235, 0.33, 0.18), orange,
                  rot=(0.0, 0.0, sgn * 0.22), wobble=0.045, seed=21.0 + sgn, segs=28, rings=16)
        ellipsoid('fox_toe_' + tag, (sgn * 0.505, -0.865, 0.455), (0.165, 0.165, 0.13), cream,
                  rot=(0.10, 0.0, sgn * 0.22), wobble=0.05, seed=22.0 + sgn, segs=28, rings=16)

    # tail: curved fluffy tube + cream tip blobs (S-curve rising on the right)
    tail_pts = [(0.46, 0.38, 0.62), (1.04, 0.34, 0.55), (1.52, 0.18, 0.68), (1.82, -0.04, 0.98), (1.83, -0.17, 1.32), (1.66, -0.22, 1.60)]
    tube('fox_tail', tail_pts, [0.17, 0.30, 0.37, 0.37, 0.32, 0.25, 0.17, 0.08], orange, segs=26, steps=7, wobble=0.03, rng=rng, subsurf=1)
    ellipsoid('fox_tail_cream_a', (1.675, -0.225, 1.635), (0.222, 0.215, 0.300), cream, rot=(0.08, 0.52, 0.10), wobble=0.055, seed=23.0, subsurf=1, segs=30, rings=18)
    ellipsoid('fox_tail_cream_b', (1.765, -0.190, 1.455), (0.235, 0.21, 0.165), cream, rot=(0.0, 0.30, 0.0), wobble=0.065, seed=24.0, subsurf=1, segs=28, rings=16)

    # ---------------- storybook -------------------------------------------
    book_cover = mat_of('berry_deep', name='fx_book_cover', emission=0.14 if not night else 0.20, mottle_scale=2.4, edge_fac=0.55, point_fac=0.3, bump=0.10, grain=0.24)
    book_cover_d = mat_of('berry_deep', name='fx_book_cover_d', emission=0.16 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.08, grain=0.25)
    book_page = mat_of('book_page', name='fx_book_page', emission=0.30 if not night else 0.06, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.52, edge_blend=0.38, point_fac=0.25, bump=0.09, bump_scale=40.0, grain=0.22)
    bookmark_m = mat_of('bookmark', name='fx_bookmark', emission=0.26 if not night else 0.18, mottle_scale=3.4, edge_fac=0.45, bump=0.06, grain=0.2)
    text_m = mat_of('ink', name='fx_book_text', emission=0.10 if not night else 0.14, mottle_scale=5.0, edge_fac=0.2, bump=0.0, grain=0.1, rough=0.7, spec=0.15)

    HW, HH = 0.605, 0.385
    book_loc = Vector((0.0, -0.86, 0.98))
    book_R = Euler((math.radians(68.0), 0.0, math.radians(-2.5)), 'XYZ').to_matrix()
    book_M = Matrix.Translation(book_loc) @ book_R.to_4x4()
    book_root = add_empty('book_root', tuple(book_loc), book_R.to_euler())

    def page_pt(side, x_signed, y, z_extra=0.0):
        ang = 0.275 * (-side)
        R = Matrix.Rotation(ang, 3, 'Y')
        return book_M @ (R @ Vector((x_signed, y, z_extra)))

    def page_curl(x_signed):
        t = abs(x_signed) / HW
        return 0.078 * math.sin(math.pi * t) + 0.018 * t

    # cover slab (rounded, sits behind pages in book-local frame)
    make_slab('book_cover_slab', 1.37, 0.965, 0.070, 0.10, book_cover, book_cover_d,
              loc=(0.0, 0.0, -0.048), parent=book_root, bevel=0.026, bevel_segs=3, n=7)
    # pages: two curved grids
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
        mesh_obj('book_page_' + tag, verts, faces, book_page, smooth=True, solidify=0.040, subsurf=1)

    # hand-written wobbly ink lines on the pages
    def ink_line(tag, side, x0, x1, y, rad=0.0105, mat=None, extra_z=0.0, wamp=0.006):
        n = 12
        pts = []
        for i in range(n + 1):
            u = i / n
            x = x0 + (x1 - x0) * u
            yy = y + wamp * math.sin(u * 9.0 + y * 40.0) + 0.004 * mnoise.noise(Vector((u * 3.1, y * 12.0, 0.7)))
            pts.append(tuple(page_pt(side, x, yy, page_curl(x) + 0.034 + extra_z)))
        return curve_obj(tag, pts, rad, mat or text_m, resolution=2)

    left_lines = [(0.215, -0.500, -0.170), (0.125, -0.500, -0.120), (0.035, -0.500, -0.195), (-0.055, -0.500, -0.145), (-0.145, -0.500, -0.225), (-0.235, -0.500, -0.185)]
    for i, (y, xa, xb) in enumerate(left_lines):
        ink_line('book_line_L%d' % i, -1, xa, xb, y, rad=0.0094)
    right_lines = [(0.215, 0.170, 0.490), (0.125, 0.150, 0.465), (0.035, 0.170, 0.420), (-0.055, 0.150, 0.330), (-0.145, 0.170, 0.465)]
    for i, (y, xa, xb) in enumerate(right_lines):
        ink_line('book_line_R%d' % i, 1, xa, xb, y, rad=0.0094)
    # tiny mushroom doodle drawn in berry ink on the lower right page
    doodle_m = mat_of('berry', name='fx_book_doodle', emission=0.20 if not night else 0.26, mottle_scale=5.0, edge_fac=0.2, bump=0.0, grain=0.1, rough=0.7)
    dcap = []
    for i in range(13):
        a = math.pi * i / 12.0
        x = 0.395 + 0.095 * math.cos(a)
        yy = -0.268 + 0.078 * math.sin(a) * 0.95
        dcap.append(tuple(page_pt(1, x, yy, page_curl(x) + 0.044)))
    curve_obj('book_doodle_cap', dcap, 0.0122, doodle_m, resolution=2)
    stem_pts = [(0.366, -0.270), (0.370, -0.342), (0.424, -0.344), (0.428, -0.270)]
    curve_obj('book_doodle_stem', catmull_rom([tuple(page_pt(1, x, yy, page_curl(x) + 0.044)) for x, yy in stem_pts], 5), 0.0108, doodle_m, resolution=2)
    for k, (dx, dy) in enumerate(((0.358, -0.220), (0.422, -0.203), (0.460, -0.242))):
        p = page_pt(1, dx, dy, page_curl(dx) + 0.046)
        ellipsoid('book_doodle_dot_%d' % k, tuple(p), (0.017, 0.008, 0.017), doodle_m, rot=(0.0, 0.0, 0.3), segs=12, rings=8)

    # ribbon bookmark hanging from the spine
    bm0 = book_M @ Vector((0.012, -0.412, -0.005))
    bm_pts = [tuple(bm0), tuple(bm0 + Vector((0.012, -0.018, -0.095))), tuple(bm0 + Vector((0.050, -0.050, -0.200))), tuple(bm0 + Vector((0.026, -0.038, -0.300)))]
    ribbon('book_mark', bm_pts, [0.095, 0.100, 0.092, 0.058], bookmark_m, side_hint=(0.0, -1.0, 0.0))

    # paws + arms hugging the book
    for sgn, tag in ((-1, 'L'), (1, 'R')):
        paw = page_pt(sgn, sgn * 0.515, -0.278, 0.060) + Vector((-sgn * 0.016, -0.045, 0.0))
        ellipsoid('fox_paw_' + tag, tuple(paw), (0.170, 0.145, 0.146), cream, rot=(0.12, 0.0, sgn * 0.20),
                  wobble=0.05, seed=25.0 + sgn, subsurf=1, segs=28, rings=16)
        # two tiny finger notches on paw front
        for k, dx in enumerate((-0.060, 0.045)):
            q0 = paw + Vector((dx, -0.146, 0.040))
            q1 = q0 + Vector((dx * 0.20, -0.006, -0.058))
            curve_obj('fox_toe_line_%s_%d' % (tag, k), catmull_rom([tuple(q0), tuple((q0 + q1) * 0.5 + Vector((sgn * 0.006, -0.012, 0.0))), tuple(q1)], 4), 0.0095, freckle_m, resolution=1)
        sh = Vector((sgn * 0.56, -0.20, 1.26))
        el = Vector((sgn * 0.93, -0.62, 1.11))
        wr = paw + Vector((sgn * 0.070, 0.125, 0.085))
        tube('fox_arm_' + tag, [tuple(sh), tuple((sh + el) * 0.5 + Vector((sgn * 0.08, -0.03, 0.02))), tuple(el), tuple(wr)],
             [0.235, 0.220, 0.190, 0.150, 0.110], orange, segs=20, steps=6, wobble=0.03, rng=rng, subsurf=1)

    # ---------------- mushrooms, flowers, grass, ferns on the base --------
    make_mushroom('fx_big', (-1.36, -0.34, fox_top_z(-1.36, -0.34) - 0.05), 0.52, 0.445, mm_mush, rng,
                  tilt=(0.04, 0.11, 0.0), n_spots=9, cap_tilt=(-0.05, 0.08), spot_size=(0.125, 0.20))
    make_mushroom('fx_small', (1.17, -0.50, fox_top_z(1.17, -0.50) - 0.045), 0.36, 0.250, mm_mush, rng,
                  tilt=(-0.05, -0.14, 0.0), n_spots=6, cap_tilt=(0.05, -0.08), spot_size=(0.17, 0.25))

    # flowers (white daisies)
    flower_specs = [(-0.82, -0.90, 0.36, 1.02), (0.02, -1.04, 0.42, 1.28), (0.59, -1.05, 0.36, 1.10), (1.25, -0.93, 0.28, 0.82)]
    for i, (fx, fy, fh, fs) in enumerate(flower_specs):
        make_flower('fx_%d' % i, (fx, fy, fox_top_z(fx, fy) - 0.035), fh, fs, mm_flower, rng, petals=5)

    # grass blades clusters
    def grass_cluster(tag, x, y, n, h, spread=0.16, mats=None):
        z = fox_top_z(x, y) - 0.04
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
            w0 = rng.uniform(0.060, 0.092)
            mm = mats[k % len(mats)]
            ribbon('grass_%s_%d' % (tag, k), pts, [w0 * p for p in prof], mm, side_hint=(0.0, -1.0, 0.0))

    blade_mats = [mat_of('grass_dark', name='fx_blade_a', emission=0.15 if not night else 0.13, mottle_scale=3.6, edge_fac=0.5, edge_blend=0.34, bump=0.05, grain=0.20),
                  mat_of('grass_mid', name='fx_blade_b', emission=0.16 if not night else 0.13, mottle_scale=3.6, edge_fac=0.5, edge_blend=0.34, bump=0.05, grain=0.20),
                  mat_of('leaf_light', name='fx_blade_c', emission=0.17 if not night else 0.13, mottle_scale=3.6, edge_fac=0.48, edge_blend=0.34, bump=0.05, grain=0.18)]
    grass_specs = [(-1.86, -0.06, 6, 0.34), (-1.62, -0.86, 5, 0.25), (-0.38, -1.15, 6, 0.30), (0.34, -1.17, 5, 0.27),
                   (1.44, -0.38, 6, 0.32), (1.84, 0.14, 6, 0.35), (1.48, 0.44, 7, 0.36), (-0.72, 0.62, 5, 0.34),
                   (-1.02, -0.46, 4, 0.21), (0.86, -0.84, 4, 0.23), (-0.32, -0.74, 4, 0.23), (1.10, 0.42, 5, 0.32),
                   (-1.62, 0.18, 5, 0.29), (1.62, -0.74, 4, 0.22), (-0.22, 0.08, 4, 0.22), (0.62, 0.50, 5, 0.30)]
    for i, (gx, gy, gn, gh) in enumerate(grass_specs):
        grass_cluster('fx_%d' % i, gx, gy, gn, gh, spread=0.14, mats=blade_mats)

    # ferns
    def make_fern(tag, base, frond_dirs, leaf_mm, scale=1.0):
        root = add_empty('fern_' + tag, base)
        for fi, (dx, dy, h, L) in enumerate(frond_dirs):
            ctrl = [(0.0, 0.0, 0.0), (dx * 0.22 * L, dy * 0.22 * L, h * 0.62), (dx * 0.58 * L, dy * 0.58 * L, h * 1.0), (dx * L, dy * L, h * 0.68)]
            path = catmull_rom(ctrl, 8)
            tube('fern_stem_%s_%d' % (tag, fi), ctrl, [0.030 * scale, 0.026 * scale, 0.019 * scale, 0.008 * scale], leaf_mm['stem'], segs=10, steps=8, parent=root)
            npath = len(path)
            for k in range(3, npath - 1, 1):
                p = path[k]
                tg = (path[k + 1] - path[k - 1]).normalized()
                side = tg.cross(Vector((0, 0, 1)))
                if side.length < 1e-4:
                    continue
                side.normalize()
                frac = (k - 3) / max(1, (npath - 4))
                ll = (0.30 - 0.16 * frac) * L * 0.92
                for sgn in (-1.0, 1.0):
                    tipp = p + side * (sgn * ll) + Vector((-dx * 0.10 * ll, -dy * 0.10 * ll, -0.065 * ll - 0.02 * frac))
                    midp = (p + tipp) * 0.5 + Vector((0, 0, 0.045 * ll))
                    pts = [tuple(p), tuple(p + (tipp - p) * 0.35 + Vector((0, 0, 0.02 * ll))), tuple(midp), tuple(p + (tipp - p) * 0.78 + Vector((0, 0, 0.015 * ll))), tuple(tipp)]
                    wmax = (0.115 - 0.04 * frac) * scale * (1.0 + 0.12 * math.sin(k * 2.3 + sgn))
                    ribbon('fern_leaf_%s_%d_%d_%s' % (tag, fi, k, 'L' if sgn < 0 else 'R'), pts,
                           [0.30 * wmax, 0.90 * wmax, 1.0 * wmax, 0.72 * wmax, 0.06 * wmax],
                           leaf_mm['leaf'] if (k + (0 if sgn < 0 else 1)) % 2 == 0 else leaf_mm['leaf2'], parent=root)
        return root

    make_fern('fx_a', (-1.72, 0.32, fox_top_z(-1.72, 0.32) - 0.05),
              [(-0.85, 0.10, 0.50, 0.82), (-0.50, -0.28, 0.42, 0.74), (-0.95, 0.35, 0.38, 0.66)], mm_fern, scale=0.82)
    make_fern('fx_b', (1.68, 0.34, fox_top_z(1.68, 0.34) - 0.05),
              [(0.86, 0.15, 0.46, 0.78), (0.50, -0.26, 0.40, 0.70), (0.80, 0.40, 0.36, 0.60)], mm_fern, scale=0.78)

    # 2 tiny pebbles / stepping dots near the flowers
    stone_m = mat_of('stone', name='fx_stone', emission=0.17 if not night else 0.13, mottle_scale=3.0, edge_fac=0.52, bump=0.10, grain=0.25)
    for i, (sx, sy, ss) in enumerate(((0.82, -0.62, 0.10), (-0.48, -0.70, 0.085), (0.30, -0.80, 0.07))):
        ellipsoid('fx_pebble_%d' % i, (sx, sy, fox_top_z(sx, sy) + 0.015), (ss * 1.3, ss, ss * 0.62), stone_m,
                  rot=(0.0, 0.0, rng.uniform(-0.5, 0.5)), wobble=0.14, seed=rng.uniform(0, 20), segs=20, rings=12)

    # ---------------- day: butterflies ---------------------------------------
    if not night:
        p1 = frame_point(fr, 0.238, 0.842, frac=-0.8)
        make_butterfly('fx_a', tuple(p1), 1.24, mm_bfly, rng, rot_z=0.28)
        p2 = frame_point(fr, 0.796, 0.862, frac=-0.6)
        make_butterfly('fx_b', tuple(p2), 0.98, mm_bfly2, rng, rot_z=-0.34)

    # ---------------- night: moon, stars, fireflies, glow -------------------
    if night:
        moon_m = wc_mat('fx_moon', *auto_tri(BASE_NIGHT['moon'], dk=0.80, ltv=0.25, sat_l=0.7),
                        rough=0.9, spec=0.05, mottle_scale=3.2, edge_fac=0.5, bump=0.05,
                        emission=0.98, emit_from='final', grain=0.15)
        moon_pos = frame_point(fr, 0.816, 0.846, frac=-1.3)
        make_crescent('fx_moon', tuple(moon_pos), fr['ortho'] * 0.042, moon_m, spin=0.36, thickness=0.055, r_ratio=0.84, d_ratio=0.34)

        star_m = emission_mat('fx_star', '#FFE5A8', 1.7)
        for i, (u, v, f) in enumerate(((0.742, 0.870, 0.9), (0.878, 0.770, 0.8), (0.885, 0.876, 1.0),
                                       (0.145, 0.845, 0.85), (0.700, 0.812, 0.7))):
            make_firefly('fx_star_%d' % i, tuple(frame_point(fr, u, v, frac=-1.0)), fr['ortho'] * 0.0058 * f, star_m)

        ff_core = emission_mat('fx_ff_core', '#FFE08A', 3.1)
        ff_core2 = emission_mat('fx_ff_core2', '#FFD078', 2.2)
        ff_specs = [(0.122, 0.625, 0.0086, 0), (0.108, 0.505, 0.0062, 1), (0.178, 0.365, 0.0100, 0), (0.118, 0.235, 0.0066, 1),
                    (0.878, 0.600, 0.0090, 0), (0.890, 0.455, 0.0064, 1), (0.858, 0.320, 0.0080, 0), (0.800, 0.200, 0.0058, 1),
                    (0.642, 0.112, 0.0068, 0), (0.350, 0.115, 0.0082, 1), (0.245, 0.878, 0.0062, 0), (0.672, 0.880, 0.0074, 0),
                    (0.882, 0.735, 0.0056, 1)]
        for i, (u, v, rr, which) in enumerate(ff_specs):
            p = frame_point(fr, u, v, frac=-1.1 if i % 2 == 0 else -0.8)
            make_firefly('fx_ff_%d' % i, tuple(p), fr['ortho'] * rr, ff_core if which == 0 else ff_core2)
        # warm point lights: a cluster near the storybook + a couple in the air
        point_light('fx_warm_book', tuple(frame_point(fr, 0.43, 0.25, frac=-1.25)), 0.80, '#FFD98A', radius=0.35)
        point_light('fx_warm_left', tuple(frame_point(fr, 0.12, 0.52, frac=-1.4)), 0.85, '#FFD98A', radius=0.30)
        point_light('fx_warm_right', tuple(frame_point(fr, 0.88, 0.46, frac=-1.4)), 0.80, '#FFD98A', radius=0.30)


# ============================================================================
#  SUBJECT 2 : MUSHROOM FOREST  (a self-contained mossy islet with red-cap mushrooms)
# ============================================================================
def forest_top_z(x, y):
    h = [-9.0]
    for (cx, cy, cz, rx, ry, rz) in (
        (0.0, 0.0, -0.04, 2.25, 1.62, 0.54),
        (0.0, -0.10, 0.08, 1.88, 1.18, 0.44),
        (0.80, 0.42, 0.02, 1.10, 0.80, 0.34),
        (-1.05, 0.20, 0.00, 0.95, 0.72, 0.34),
    ):
        q = 1.0 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
        if q > 0:
            h.append(cz + rz * math.sqrt(q))
    return max(h)


def forest_lights(fr, night):
    if not night:
        set_world('#FFF4E6', 0.46)
        area_light('key_sun', (5.2, -5.8, 6.8), (0.0, 0.1, 1.3), 520, '#FFF1DE', size=8.0)
        area_light('fill_soft', (-5.8, -4.8, 3.0), (0.0, 0.0, 1.1), 190, '#FFF8EE', size=8.5)
        area_light('rim_warm', (-1.4, 5.6, 6.2), (0.0, 0.2, 1.6), 270, '#FFE8C4', size=7.0)
        area_light('top_air', (0.4, -1.0, 9.0), (0.0, 0.0, 0.9), 110, '#FFF4E8', size=7.5)
    else:
        set_world('#403C80', 0.86)
        area_light('key_moon', (-5.4, -5.4, 6.8), (0.0, 0.1, 1.4), 900, '#BCCBFF', size=8.0)
        area_light('fill_dusk', (5.4, -4.8, 3.2), (0.0, 0.0, 1.2), 380, '#B5A0FF', size=8.5)
        area_light('rim_gold', (1.8, 5.6, 6.0), (0.0, 0.2, 1.6), 470, '#F6C77A', size=7.0)
        area_light('top_air', (0.0, -1.2, 9.0), (0.0, 0.0, 0.9), 140, '#A0ACFF', size=7.5)


def build_mushroom_forest(fr):
    rng = random.Random(20261218 + 23)
    night = NIGHT

    # ---------------- materials ------------------------------------------
    def gm(base, name, **kw):
        return mat_of(base, name=name, **kw)

    mm_mush = dict(
        stem=gm('mush_cream', 'mf_mush_stem', emission=0.21 if not night else 0.16, mottle_scale=2.0, edge_fac=0.52, edge_blend=0.36, point_fac=0.25, bump=0.10, grain=0.20),
        cap=gm('mush_red', 'mf_mush_cap', emission=0.16 if not night else 0.16, mottle_scale=1.5, mottle_detail=4.0, edge_fac=0.62, edge_blend=0.40, point_fac=0.34, bump=0.12, bump_scale=30.0, grain=0.26),
        spot=(mat_of('mush_spot', name='mf_mush_spot', emission=0.24, rough=0.90, bump=0.05, edge_fac=0.32, grain=0.10) if not night else
              wc_mat('mf_mush_spot_n', '#FFE2A6', '#E8B86E', '#FFF2CC', '#D9A45C', emission=0.40, rough=0.92, spec=0.06,
                     mottle_scale=3.0, edge_fac=0.40, edge_blend=0.34, bump=0.05, grain=0.10)),
    )
    grass_dark = gm('grass_dark', 'mf_grass_dark', emission=0.14 if not night else 0.17, mottle_scale=1.5, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=30.0)
    grass_mid = gm('grass_mid', 'mf_grass_mid', emission=0.16 if not night else 0.17, mottle_scale=1.6, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=30.0)
    grass_light = gm('grass_light', 'mf_grass_light', emission=0.17 if not night else 0.17, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.32, bump=0.10, bump_scale=30.0)
    grass_top_m = gm('grass_top', 'mf_grass_top', emission=0.17 if not night else 0.17, mottle_scale=1.7, mottle_detail=3.5, edge_fac=0.40, edge_blend=0.34, bump=0.10, bump_scale=28.0)
    earth_m = gm('earth', 'mf_earth', emission=0.13 if not night else 0.14, mottle_scale=1.8, mottle_detail=4.0, edge_fac=0.48, edge_blend=0.34, bump=0.16, bump_scale=26.0, grain=0.34)
    earth_d = gm('earth_dark', 'mf_earth_d', emission=0.12 if not night else 0.13, mottle_scale=2.0, edge_fac=0.46, bump=0.15, bump_scale=26.0, grain=0.32)
    tree_d = gm('tree_dark', 'mf_tree_d', emission=0.15 if not night else 0.17, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.52, edge_blend=0.38, point_fac=0.30, bump=0.10, bump_scale=28.0, grain=0.24)
    tree_m = gm('tree_mid', 'mf_tree_m', emission=0.16 if not night else 0.17, mottle_scale=1.8, mottle_detail=4.0, edge_fac=0.52, edge_blend=0.38, point_fac=0.30, bump=0.10, bump_scale=28.0, grain=0.24)
    tree_l = gm('tree_light', 'mf_tree_l', emission=0.17 if not night else 0.17, mottle_scale=1.9, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.38, point_fac=0.30, bump=0.10, bump_scale=28.0, grain=0.22)
    tree_h = gm('tree_honey', 'mf_tree_h', emission=0.17 if not night else 0.20, mottle_scale=2.0, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.38, point_fac=0.30, bump=0.10, bump_scale=28.0, grain=0.22)
    leaf_d = gm('leaf_dark', 'mf_leaf_d', emission=0.14 if not night else 0.15, mottle_scale=3.0, edge_fac=0.48, edge_blend=0.34, bump=0.06, grain=0.22)
    leaf_m = gm('leaf_mid', 'mf_leaf_m', emission=0.16 if not night else 0.15, mottle_scale=3.0, edge_fac=0.48, edge_blend=0.34, bump=0.06, grain=0.22)
    leaf_l = gm('leaf_light', 'mf_leaf_l', emission=0.17 if not night else 0.15, mottle_scale=3.0, edge_fac=0.46, edge_blend=0.34, bump=0.06, grain=0.20)
    trunk_m = gm('trunk', 'mf_trunk', emission=0.14 if not night else 0.16, mottle_scale=2.4, mottle_detail=4.0, edge_fac=0.56, edge_blend=0.38, point_fac=0.25, bump=0.16, bump_scale=30.0, grain=0.28)
    stone_m = gm('stone', 'mf_stone', emission=0.18 if not night else 0.15, mottle_scale=2.6, edge_fac=0.52, edge_blend=0.36, bump=0.10, grain=0.24)
    petal_m = gm('petal', 'mf_petal', emission=0.24 if not night else 0.14, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9)
    pcenter_m = gm('petal_center', 'mf_petal_center', emission=0.34 if not night else 0.28, mottle_scale=5.0, bump=0.05)
    stem_f = gm('grass_dark', 'mf_flower_stem', emission=0.13 if not night else 0.15, mottle_scale=3.4, bump=0.05)
    leaf_f = gm('leaf_mid', 'mf_flower_leaf', emission=0.14 if not night else 0.15, mottle_scale=3.2, bump=0.05)
    mm_flower = dict(petal=petal_m, center=pcenter_m, stem=stem_f, leaf=leaf_f)
    mm_fern = dict(stem=leaf_d, leaf=leaf_m, leaf2=leaf_l)
    rose_m = gm('rose', 'mf_rose', emission=0.20 if not night else 0.24, mottle_scale=3.4, edge_fac=0.46, bump=0.06, grain=0.16)
    honey_m = gm('honey_light', 'mf_honey', emission=0.24 if not night else 0.28, mottle_scale=3.4, edge_fac=0.44, bump=0.05, grain=0.16)
    berry_m = gm('berry', 'mf_berry', emission=0.18 if not night else 0.22, mottle_scale=4.0, edge_fac=0.44, bump=0.05, grain=0.16)

    water_m = wc_mat('mf_water', *(['#7FC4C0', '#4F9FA2', '#C4EBE2', '#3B878D'] if not night else ['#6C8AD0', '#3E5DAA', '#AEC6F8', '#2E4488']),
                     rough=0.26 if not night else 0.22, spec=0.55, mottle_scale=2.2, mottle_detail=3.0, edge_fac=0.5, edge_blend=0.38, bump=0.08, bump_scale=26.0, grain=0.22, emission=0.24 if not night else 0.34)
    ripple_m = emission_mat('mf_ripple', '#FFF7E4' if not night else '#DCE8FF', 0.9 if not night else 1.15)
    sand_m = wc_mat('mf_sandstone',
                    *(['#EBD5B0', '#CDB089', '#FBEDD2', '#B3956E'] if not night else ['#B7A4B8', '#8A7A9E', '#D6C4D6', '#6B5D86']),
                    rough=0.92, spec=0.08, mottle_scale=3.2, mottle_detail=3.5, edge_fac=0.52, edge_blend=0.36, bump=0.12, bump_scale=36.0, grain=0.24, emission=0.20 if not night else 0.16)
    mm_bfly = dict(
        wing_a=gm('butterfly_honey', 'mf_bfly_a', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        wing_b=gm('butterfly_rose', 'mf_bfly_b', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
        dot=gm('fox_cream', 'mf_bfly_dot', emission=0.34, mottle_scale=5.0, bump=0.02, grain=0.1),
        body=gm('butterfly_body', 'mf_bfly_body', emission=0.10, mottle_scale=6.0, bump=0.02, grain=0.1),
    )
    mm_bfly2 = dict(wing_a=mm_bfly['wing_b'], wing_b=mm_bfly['wing_a'], dot=mm_bfly['dot'], body=mm_bfly['body'])

    forest_lights(fr, night)

    # ---------------- islet base ------------------------------------------
    ellipsoid('mf_earth', (0.0, 0.0, -0.32), (2.10, 1.50, 0.52), earth_m, wobble=0.07, seed=31.0, subsurf=1, segs=44, rings=24)
    ellipsoid('mf_earth_drip_a', (0.95, -0.55, -0.36), (0.72, 0.55, 0.42), earth_m, wobble=0.09, seed=32.0, subsurf=1, segs=28, rings=16)
    ellipsoid('mf_earth_drip_b', (-0.95, 0.20, -0.42), (0.80, 0.55, 0.44), earth_d, wobble=0.09, seed=33.0, subsurf=1, segs=28, rings=16)
    ellipsoid('mf_moss_main', (0.0, 0.0, -0.04), (2.25, 1.62, 0.54), grass_mid, wobble=0.07, seed=34.0, subsurf=1, segs=48, rings=26)
    ellipsoid('mf_moss_top', (0.0, -0.10, 0.08), (1.88, 1.18, 0.44), grass_light, wobble=0.07, seed=35.0, subsurf=1, segs=44, rings=24)
    ellipsoid('mf_moss_patch_a', (0.80, 0.42, 0.06), (1.10, 0.80, 0.35), grass_top_m, wobble=0.08, seed=36.0, subsurf=1, segs=32, rings=18)
    ellipsoid('mf_moss_patch_b', (-1.05, 0.20, 0.04), (0.95, 0.72, 0.35), grass_top_m, wobble=0.08, seed=37.0, subsurf=1, segs=32, rings=18)
    ellipsoid('mf_moss_patch_c', (-0.25, -0.62, 0.19), (0.75, 0.48, 0.22), grass_dark, wobble=0.09, seed=38.0, subsurf=1, segs=30, rings=16)
    ellipsoid('mf_moss_patch_d', (1.48, -0.05, 0.07), (0.62, 0.58, 0.28), grass_top_m, wobble=0.09, seed=39.0, subsurf=1, segs=28, rings=16)
    ellipsoid('mf_moss_patch_e', (-0.42, 0.86, 0.08), (0.72, 0.52, 0.28), grass_dark, wobble=0.09, seed=40.0, subsurf=1, segs=28, rings=16)

    # ---------------- pond (front-left), with sand bank, ripple arcs, lily pads ---
    pond_x, pond_y = -0.64, -0.96
    pz = forest_top_z(pond_x, pond_y)
    ellipsoid('mf_pond_bank', (pond_x, pond_y, pz - 0.005), (0.66, 0.395, 0.050), sand_m, rot=(0.12, 0.02, 0.10), wobble=0.08, seed=41.0, segs=30, rings=14)
    ellipsoid('mf_pond_water', (pond_x, pond_y, pz + 0.012), (0.575, 0.325, 0.036), water_m, rot=(0.12, 0.02, 0.10), wobble=0.05, seed=42.0, segs=34, rings=16)
    for k, (ru, rv, w) in enumerate(((0.30, 0.15, 0.10), (0.17, 0.085, 0.06))):
        pts = []
        for i in range(15):
            a = math.radians(-155 + 130 * i / 14.0)
            pts.append((pond_x - 0.04 + ru * math.cos(a), pond_y - 0.01 + rv * math.sin(a), pz + 0.048 + 0.12 * (rv * math.sin(a) + 0.01)))
        curve_obj('mf_ripple_%d' % k, pts, 0.012 if k == 0 else 0.009, ripple_m, resolution=1, taper=[0.4] * 4 + [0.9] * 7 + [0.4] * 4)
    ellipsoid('mf_lily_a', (pond_x - 0.26, pond_y + 0.08, pz + 0.050), (0.115, 0.095, 0.020), leaf_m, rot=(0.10, 0.0, 0.35), wobble=0.07, seed=43.0, segs=20, rings=10)
    ellipsoid('mf_lily_b', (pond_x + 0.20, pond_y - 0.06, pz + 0.050), (0.085, 0.072, 0.017), leaf_l, rot=(0.10, 0.0, -0.4), wobble=0.07, seed=44.0, segs=18, rings=10)

    # ---------------- stepping-stone path ----------------------------------
    path_specs = [(0.56, -1.14, 0.205), (0.55, -0.89, 0.195), (0.51, -0.65, 0.185), (0.45, -0.41, 0.175),
                  (0.37, -0.20, 0.160), (0.14, 0.02, 0.150), (-0.14, 0.19, 0.135)]
    for i, (sx, sy, ss) in enumerate(path_specs):
        zz = forest_top_z(sx, sy) + 0.006
        ellipsoid('mf_path_%d' % i, (sx, sy, zz), (ss * 1.28, ss * 0.92, 0.042), sand_m,
                  rot=(0.0, 0.0, rng.uniform(-0.55, 0.55)), wobble=0.12, seed=rng.uniform(0, 30), segs=24, rings=12)

    # ---------------- mushrooms ---------------------------------------------
    def fm(tag, x, y, stem_h, cap_r, n_spots, tilt, cap_tilt, sr=0.30, ss=(0.16, 0.26), spot_mat=None):
        base = (x, y, forest_top_z(x, y) - 0.065)
        return make_mushroom('mf_' + tag, base, stem_h, cap_r, mm_mush, rng, tilt=tilt, n_spots=n_spots,
                             stem_ratio=sr, cap_tilt=cap_tilt, spot_size=ss, spot_mat=spot_mat)

    fm('big', -0.62, 0.02, 1.26, 0.80, 11, (0.05, 0.10), (-0.06, 0.06), sr=0.295, ss=(0.105, 0.175))
    fm('med', 0.84, 0.24, 0.98, 0.56, 8, (-0.06, -0.10), (0.05, -0.07), sr=0.30, ss=(0.13, 0.205))
    fm('sm1', 0.22, -0.74, 0.40, 0.295, 6, (0.05, 0.12), (-0.04, 0.06), sr=0.32, ss=(0.17, 0.27))
    fm('sm2', -1.36, -0.62, 0.36, 0.255, 6, (-0.06, -0.14), (0.05, -0.08), sr=0.32, ss=(0.18, 0.28))
    fm('tiny', 1.44, -0.54, 0.285, 0.195, 5, (0.04, -0.10), (0.04, -0.06), sr=0.33, ss=(0.20, 0.30))

    # ---------------- trees --------------------------------------------------
    def frond_tree(tag, base, trunk_pts, trunk_radii, blobs, blossom_specs):
        bx, by, bz = base
        tube('tree_trunk_' + tag, [(bx + p[0], by + p[1], bz + p[2]) for p in trunk_pts], trunk_radii, trunk_m,
             segs=18, steps=7, wobble=0.035, rng=rng, subsurf=1)
        # root flare
        for k, (dx, dy) in enumerate(((-0.20, 0.04), (0.20, -0.02), (0.02, -0.17))):
            ellipsoid('tree_root_%s_%d' % (tag, k), (bx + dx, by + dy, bz + 0.05), (0.17, 0.13, 0.10), trunk_m,
                      rot=(0.0, 0.0, rng.uniform(-0.6, 0.6)), wobble=0.10, seed=rng.uniform(0, 20), segs=20, rings=12)
        for k, (dx, dy, dz, rx, ry, rz, mk) in enumerate(blobs):
            ellipsoid('tree_leaf_%s_%d' % (tag, k), (bx + dx, by + dy, bz + dz), (rx, ry, rz), mk,
                      wobble=0.085, seed=rng.uniform(0, 40), subsurf=1, segs=34, rings=20)
        for k, (dx, dy, dz, mat_k) in enumerate(blossom_specs):
            m = rose_m if mat_k == 'rose' else honey_m
            ellipsoid('tree_blossom_%s_%d' % (tag, k), (bx + dx, by + dy, bz + dz), (0.070, 0.032, 0.070), m,
                      rot=(0.0, 0.0, rng.uniform(0, 1)), wobble=0.06, seed=rng.uniform(0, 20), segs=18, rings=10)

    tb = (1.30, 0.62, forest_top_z(1.30, 0.62) - 0.07)
    frond_tree('A', tb,
               [(0.0, 0.0, 0.0), (0.06, 0.02, 0.45), (-0.04, 0.04, 0.95), (0.07, 0.02, 1.45), (0.03, 0.0, 1.98)],
               [0.24, 0.21, 0.17, 0.14, 0.11],
               [(0.00, 0.00, 2.14, 0.78, 0.68, 0.58, tree_m),
                (-0.62, -0.04, 1.94, 0.55, 0.50, 0.46, tree_d),
                (0.56, 0.02, 2.06, 0.56, 0.50, 0.46, tree_l),
                (-0.04, 0.18, 2.62, 0.52, 0.46, 0.42, tree_l),
                (0.14, -0.20, 1.72, 0.48, 0.42, 0.36, tree_d),
                (-0.44, 0.18, 2.44, 0.42, 0.37, 0.34, tree_m),
                (0.48, 0.14, 2.48, 0.38, 0.34, 0.32, tree_m)],
               [(-0.45, -0.52, 2.18, 'rose'), (0.20, -0.56, 2.42, 'honey'), (0.62, -0.44, 2.22, 'rose'),
                (-0.12, -0.55, 1.74, 'honey'), (0.78, -0.38, 2.02, 'honey'), (-0.80, -0.42, 2.02, 'rose')])
    tb2 = (-1.52, 0.62, forest_top_z(-1.52, 0.62) - 0.07)
    frond_tree('B', tb2,
               [(0.0, 0.0, 0.0), (0.05, 0.02, 0.42), (-0.03, 0.03, 0.86), (0.03, 0.02, 1.28)],
               [0.19, 0.165, 0.135, 0.105],
               [(0.00, 0.00, 1.26, 0.50, 0.45, 0.42, tree_l),
                (-0.40, 0.02, 1.06, 0.36, 0.33, 0.30, tree_m),
                (0.40, 0.04, 1.14, 0.36, 0.33, 0.30, tree_h),
                (0.04, 0.12, 1.58, 0.33, 0.30, 0.28, tree_m)],
               [(-0.30, -0.38, 1.22, 'honey'), (0.36, -0.28, 0.98, 'rose'), (0.10, -0.40, 1.36, 'honey')])

    # ---------------- bushes -------------------------------------------------
    def bush(tag, x, y, r, mat, berries=0, mat_b=None):
        bz = forest_top_z(x, y) - 0.04 + r[2] * 0.45
        ellipsoid('bush_' + tag, (x, y, bz), r, mat, wobble=0.095, seed=rng.uniform(0, 30), subsurf=1, segs=30, rings=18)
        for k in range(berries):
            a = rng.uniform(-1.1, 1.1)
            zz = rng.uniform(-0.05, 0.65)
            d = Vector((math.sin(a) * math.sqrt(max(0.05, 1 - zz * zz)), -math.cos(a) * math.sqrt(max(0.05, 1 - zz * zz)), zz))
            p = Vector((x, y, bz)) + Vector((d.x * r[0] * 0.96, d.y * r[1] * 0.96, d.z * r[2] * 0.96))
            ellipsoid('bush_berry_%s_%d' % (tag, k), tuple(p), (0.058, 0.050, 0.058), mat_b or berry_m, segs=16, rings=10)

    bush('a', -1.80, 0.00, (0.40, 0.36, 0.34), tree_m, berries=4)
    bush('b', 1.86, 0.32, (0.38, 0.34, 0.31), tree_l, berries=3, mat_b=rose_m)
    bush('c', 0.98, -0.98, (0.31, 0.28, 0.26), tree_d, berries=3, mat_b=honey_m)
    bush('d', -0.42, 1.02, (0.44, 0.38, 0.35), tree_m, berries=3)
    bush('e', 1.96, -0.40, (0.26, 0.26, 0.23), tree_l, berries=0)

    # ---------------- flowers ------------------------------------------------
    flower_specs = [(0.98, -1.08, 0.30, 0.95), (0.34, -1.27, 0.31, 1.02), (-0.36, -1.34, 0.28, 0.96),
                    (-1.40, -1.00, 0.29, 0.94), (1.76, -0.42, 0.29, 0.90), (-1.90, -0.48, 0.28, 0.86), (-0.02, -0.55, 0.26, 0.80)]
    for i, (fx, fy, fh, fs) in enumerate(flower_specs):
        make_flower('mf_%d' % i, (fx, fy, forest_top_z(fx, fy) - 0.04), fh, fs, mm_flower, rng, petals=5)

    # ---------------- grass clusters -----------------------------------------
    def grass_cluster(tag, x, y, n, h, spread=0.15, mats=None):
        z = forest_top_z(x, y) - 0.045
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
            w0 = rng.uniform(0.058, 0.090)
            ribbon('grass_%s_%d' % (tag, k), pts, [w0 * p for p in prof], mats[k % len(mats)], side_hint=(0.0, -1.0, 0.0))

    blade_mats = [gm('grass_dark', 'mf_blade_a', emission=0.15 if not night else 0.15, mottle_scale=3.6, edge_fac=0.5, edge_blend=0.34, bump=0.05, grain=0.20),
                  gm('grass_mid', 'mf_blade_b', emission=0.16 if not night else 0.15, mottle_scale=3.6, edge_fac=0.5, edge_blend=0.34, bump=0.05, grain=0.20),
                  gm('leaf_light', 'mf_blade_c', emission=0.17 if not night else 0.15, mottle_scale=3.6, edge_fac=0.48, edge_blend=0.34, bump=0.05, grain=0.18)]
    grass_specs = [(-2.06, -0.10, 6, 0.34), (-1.74, -0.86, 5, 0.25), (-0.98, -1.27, 5, 0.23), (0.64, -1.22, 5, 0.23),
                   (1.30, -0.88, 5, 0.25), (1.84, -0.74, 5, 0.25), (2.02, 0.10, 6, 0.32), (1.64, 0.56, 5, 0.27),
                   (-0.24, 0.70, 5, 0.33), (-1.06, 0.66, 5, 0.31), (0.56, 0.68, 5, 0.29), (-1.58, 0.34, 5, 0.29),
                   (0.06, -0.26, 4, 0.23), (-0.38, -0.50, 4, 0.24), (-1.10, -0.26, 5, 0.28), (0.46, -0.44, 4, 0.21),
                   (1.12, -0.14, 5, 0.27), (0.66, -0.60, 4, 0.20), (-0.26, -1.02, 4, 0.20), (1.55, 0.06, 5, 0.26),
                   (-1.60, -0.10, 4, 0.24), (0.20, 0.42, 4, 0.24)]
    for i, (gx, gy, gn, gh) in enumerate(grass_specs):
        grass_cluster('mf_%d' % i, gx, gy, gn, gh, spread=0.14, mats=blade_mats)

    # ---------------- ferns ---------------------------------------------------
    def make_fern(tag, base, frond_dirs, scale=1.0):
        root = add_empty('fern_' + tag, base)
        for fi, (dx, dy, h, L) in enumerate(frond_dirs):
            ctrl = [(0.0, 0.0, 0.0), (dx * 0.22 * L, dy * 0.22 * L, h * 0.62), (dx * 0.58 * L, dy * 0.58 * L, h * 1.0), (dx * L, dy * L, h * 0.68)]
            path = catmull_rom(ctrl, 8)
            tube('fern_stem_%s_%d' % (tag, fi), ctrl, [0.030 * scale, 0.026 * scale, 0.019 * scale, 0.008 * scale], leaf_d, segs=10, steps=8, parent=root)
            npath = len(path)
            for k in range(3, npath - 1):
                p = path[k]
                tg = (path[k + 1] - path[k - 1]).normalized()
                side = tg.cross(Vector((0, 0, 1)))
                if side.length < 1e-4:
                    continue
                side.normalize()
                frac = (k - 3) / max(1, (npath - 4))
                ll = (0.30 - 0.16 * frac) * L * 0.92
                for sgn in (-1.0, 1.0):
                    tipp = p + side * (sgn * ll) + Vector((-dx * 0.10 * ll, -dy * 0.10 * ll, -0.065 * ll - 0.02 * frac))
                    midp = (p + tipp) * 0.5 + Vector((0, 0, 0.045 * ll))
                    pts = [tuple(p), tuple(p + (tipp - p) * 0.35 + Vector((0, 0, 0.02 * ll))), tuple(midp), tuple(p + (tipp - p) * 0.78 + Vector((0, 0, 0.015 * ll))), tuple(tipp)]
                    wmax = (0.115 - 0.04 * frac) * scale * (1.0 + 0.12 * math.sin(k * 2.3 + sgn))
                    ribbon('fern_leaf_%s_%d_%d_%s' % (tag, fi, k, 'L' if sgn < 0 else 'R'), pts,
                           [0.30 * wmax, 0.90 * wmax, 1.0 * wmax, 0.72 * wmax, 0.06 * wmax],
                           leaf_m if (k + (0 if sgn < 0 else 1)) % 2 == 0 else leaf_l, parent=root)
        return root

    make_fern('mf_a', (-1.84, -0.38, forest_top_z(-1.84, -0.38) - 0.05),
              [(-0.88, 0.15, 0.50, 0.86), (-0.50, -0.42, 0.42, 0.78), (-0.92, 0.50, 0.38, 0.68)], scale=0.90)
    make_fern('mf_b', (1.86, -0.16, forest_top_z(1.86, -0.16) - 0.05),
              [(0.88, 0.20, 0.46, 0.80), (0.48, -0.30, 0.40, 0.72), (0.86, 0.55, 0.34, 0.60)], scale=0.82)

    # ---------------- pebbles --------------------------------------------------
    for i, (sx, sy, ss) in enumerate(((-1.20, -1.06, 0.11), (-0.12, -1.13, 0.085), (0.14, -0.96, 0.07), (1.04, -0.64, 0.065))):
        ellipsoid('mf_pebble_%d' % i, (sx, sy, forest_top_z(sx, sy) + ss * 0.25), (ss * 1.3, ss, ss * 0.68), stone_m,
                  rot=(0.0, 0.0, rng.uniform(-0.5, 0.5)), wobble=0.14, seed=rng.uniform(0, 20), segs=20, rings=12)

    # ---------------- day: butterflies ----------------------------------------
    if not night:
        make_butterfly('mf_a', tuple(frame_point(fr, 0.152, 0.795, frac=-0.9)), 1.20, mm_bfly, rng, rot_z=0.24)
        make_butterfly('mf_b', tuple(frame_point(fr, 0.652, 0.876, frac=-0.7)), 0.92, mm_bfly2, rng, rot_z=-0.30)

    # ---------------- night: moon, stars, fireflies, glow lights -------------
    if night:
        moon_m = wc_mat('mf_moon', *auto_tri('#F6C77A', dk=0.80, ltv=0.25, sat_l=0.7),
                        rough=0.9, spec=0.05, mottle_scale=3.2, edge_fac=0.5, bump=0.05,
                        emission=0.95, emit_from='final', grain=0.15)
        make_crescent('mf_moon', tuple(frame_point(fr, 0.182, 0.845, frac=-1.3)), fr['ortho'] * 0.046, moon_m, spin=0.36, thickness=0.055, r_ratio=0.84, d_ratio=0.34)
        star_m = emission_mat('mf_star', '#FFE5A8', 1.7)
        for i, (u, v, f) in enumerate(((0.290, 0.882, 0.9), (0.105, 0.760, 0.8), (0.312, 0.790, 0.75), (0.112, 0.878, 0.9), (0.395, 0.860, 0.7))):
            make_firefly('mf_star_%d' % i, tuple(frame_point(fr, u, v, frac=-1.0)), fr['ortho'] * 0.0058 * f, star_m)

        ff_core = emission_mat('mf_ff_core', '#FFE08A', 3.1)
        ff_core2 = emission_mat('mf_ff_core2', '#FFD078', 2.2)
        ff_specs = [(0.112, 0.60, 0.0084, 0), (0.118, 0.455, 0.0062, 1), (0.168, 0.30, 0.0098, 0), (0.112, 0.185, 0.0064, 1),
                    (0.285, 0.098, 0.0076, 0), (0.500, 0.082, 0.0058, 1), (0.720, 0.110, 0.0084, 0), (0.880, 0.205, 0.0060, 1),
                    (0.892, 0.395, 0.0080, 0), (0.885, 0.585, 0.0062, 1), (0.815, 0.705, 0.0074, 0), (0.560, 0.898, 0.0060, 1),
                    (0.382, 0.884, 0.0086, 0), (0.700, 0.845, 0.0062, 1), (0.330, 0.655, 0.0060, 0), (0.618, 0.560, 0.0052, 1)]
        for i, (u, v, rr, which) in enumerate(ff_specs):
            p = frame_point(fr, u, v, frac=-1.1 if i % 2 == 0 else -0.8)
            make_firefly('mf_ff_%d' % i, tuple(p), fr['ortho'] * rr, ff_core if which == 0 else ff_core2)
        # warm glow tucked under the big + medium caps, plus a soft ambient firefly cluster
        point_light('mf_warm_big', tuple(frame_point(fr, 0.395, 0.505, frac=-1.2)), 1.05, '#FFD98A', radius=0.45)
        point_light('mf_warm_med', tuple(frame_point(fr, 0.645, 0.545, frac=-1.2)), 0.65, '#FFD98A', radius=0.35)
        point_light('mf_warm_front', tuple(frame_point(fr, 0.43, 0.27, frac=-1.7)), 0.45, '#FFD98A', radius=0.40)


# ============================================================================
#  SUBJECT 3 : GOMOKU ICON  (near-frontal rounded watercolour paper board,
#              9x9 hand-drawn grid, 5 stones in one clear horizontal row)
# ============================================================================
def gomoku_lights(fr, night):
    if not night:
        set_world('#FFF4E6', 0.48)
        area_light('key_sun', (4.4, -5.0, 8.4), (0.0, 0.0, 0.2), 470, '#FFF1DE', size=7.5)
        area_light('fill_soft', (-5.6, -4.8, 5.5), (0.0, 0.0, 0.2), 175, '#FFF8EE', size=8.5)
        area_light('top_air', (0.2, -1.2, 10.2), (0.0, 0.0, 0.1), 120, '#FFF4E8', size=8.0)
        area_light('rim_back', (-1.6, 5.2, 6.8), (0.0, 0.2, 0.4), 170, '#FFE8C4', size=7.0)
    else:
        set_world('#39366F', 0.70)
        area_light('key_moon', (-4.6, -4.8, 8.4), (0.0, 0.0, 0.2), 820, '#B8C8FF', size=7.5)
        area_light('fill_dusk', (5.2, -4.6, 5.4), (0.0, 0.0, 0.2), 245, '#A79BFF', size=8.5)
        area_light('rim_gold', (1.6, 5.2, 6.8), (0.0, 0.2, 0.4), 390, '#F6C77A', size=7.0)
        area_light('top_air', (0.0, -1.2, 10.2), (0.0, 0.0, 0.1), 115, '#A0ACFF', size=8.0)


def build_gomoku_icon(fr):
    rng = random.Random(20261218 + 37)
    night = NIGHT
    ZTOP = 0.273
    G = 1.78                  # grid half-span (9 lines, 8 cells)
    SP = 2.0 * G / 8.0        # 0.445
    board_root = add_empty('board_root', (0.0, 0.0, 0.0), (0.0, 0.0, 0.14))

    body_m = mat_of('board_body', name='gk_body', emission=0.16 if not night else 0.13, mottle_scale=1.7, mottle_detail=4.0, edge_fac=0.52, edge_blend=0.38, point_fac=0.30, bump=0.12, bump_scale=30.0, grain=0.24)
    body_d = mat_of('board_body_dark', name='gk_body_d', emission=0.14 if not night else 0.12, mottle_scale=2.0, edge_fac=0.52, bump=0.12, bump_scale=30.0, grain=0.26)
    paper_m = mat_of('board_paper', name='gk_paper', emission=0.22 if not night else 0.17, mottle_scale=1.4, mottle_detail=4.0, edge_fac=0.44, edge_blend=0.38, point_fac=0.0, bump=0.09, bump_scale=38.0, grain=0.16)
    paper_light = mat_of('board_paper_light', name='gk_paper_light', emission=0.22 if not night else 0.17, mottle_scale=2.0, edge_fac=0.48, bump=0.09, bump_scale=38.0, grain=0.14)
    line_m = mat_of('board_line', name='gk_line', emission=0.16 if not night else 0.62, mottle_scale=4.5, edge_fac=0.38, edge_blend=0.30, bump=0.04, grain=0.16, rough=0.74, spec=0.18)
    frame_m = mat_of('board_frame', name='gk_frame', emission=0.16 if not night else 0.58, mottle_scale=4.5, edge_fac=0.38, edge_blend=0.30, bump=0.04, grain=0.16, rough=0.74, spec=0.18)
    gold_m = mat_of('board_orn_gold', name='gk_gold', emission=0.30 if not night else 0.58, mottle_scale=4.0, edge_fac=0.42, bump=0.05, grain=0.16, rough=0.7, spec=0.22)
    orn_leaf_m = mat_of('board_orn_leaf', name='gk_orn_leaf', emission=0.20 if not night else 0.34, mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.16)
    orn_berry_m = mat_of('board_orn_berry', name='gk_orn_berry', emission=0.22 if not night else 0.55, mottle_scale=4.0, edge_fac=0.46, bump=0.05, grain=0.14)

    gomoku_lights(fr, night)

    # ---------------- slab body + inset watercolour paper -------------------
    make_slab('gk_body', 5.25, 5.25, 0.42, 0.64, body_m, body_d, loc=(0.0, 0.0, 0.0), parent=board_root,
              bevel=0.065, bevel_segs=4, n=10, wobble=0.009, rng=rng)
    make_slab('gk_paper', 4.86, 4.86, 0.086, 0.46, paper_m, paper_light, loc=(0.0, 0.0, 0.230), parent=board_root,
              bevel=0.034, bevel_segs=3, n=10, wobble=0.007, rng=rng)

    # ---------------- hand-drawn wobbly grid (9 x 9 lines, continuous) ------
    zline = ZTOP + 0.022
    over = 0.085
    for i in range(9):
        c = -G + i * SP
        skew = 0.006 * math.sin(i * 1.7 + 0.4)
        pts = wobble_line((c + skew, -G - over, zline), (c - skew * 0.4, G + over, zline), amp=0.0068, n=30, seed=10.0 + i * 1.3)
        curve_obj('gk_vline_%d' % i, pts, 0.030, line_m, parent=board_root, resolution=2)
        pts = wobble_line((-G - over, c + skew * 0.7, zline), (G + over, c - skew, zline), amp=0.0068, n=30, seed=30.0 + i * 1.3)
        curve_obj('gk_hline_%d' % i, pts, 0.030, line_m, parent=board_root, resolution=2)

    # ---------------- wobbly hand-painted border frame ----------------------
    frame_pts = round_rect_outline(4.42, 4.42, 0.36, n=10)
    frame_w = []
    for k, (x, y) in enumerate(frame_pts):
        wx = 0.011 * mnoise.noise(Vector((x * 1.1 + 3.1, y * 1.1 + 0.7, 2.2)))
        wy = 0.011 * mnoise.noise(Vector((x * 1.1 + 8.3, y * 1.1 + 4.9, 5.6)))
        frame_w.append((x + wx, y + wy, ZTOP + 0.022))
    curve_obj('gk_frame', frame_w, 0.041, frame_m, parent=board_root, resolution=2, cyclic=True)

    # ---------------- star points (hoshi) ------------------------------------
    hoshi = [(-0.89, -0.89), (-0.89, 0.89), (0.89, -0.89), (0.89, 0.89), (0.0, 0.0)]
    for k, (hx, hy) in enumerate(hoshi):
        ellipsoid('gk_hoshi_%d' % k, (hx, hy, ZTOP + 0.026), (0.062, 0.062, 0.022), gold_m, segs=18, rings=10, wobble=0.05, seed=rng.uniform(0, 20))

    # ---------------- corner sprigs (leaves + berry) -------------------------
    for ci, (sx, sy) in enumerate(((-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0))):
        d = Vector((sx, sy)).normalized()
        p = Vector((-d.y, d.x))
        a0 = Vector((sx * 1.875, sy * 1.875, ZTOP + 0.030))
        a1 = Vector((sx * 1.955, sy * 1.955, ZTOP + 0.034))
        a2 = Vector((sx * 2.035, sy * 2.035, ZTOP + 0.034))
        curve_obj('gk_sprig_stem_%d' % ci, catmull_rom([tuple(a0), tuple(a1 + Vector((p.x, p.y, 0)) * 0.02), tuple(a2)], 5), 0.016, orn_leaf_m, parent=board_root, resolution=1)
        for lk, (rr, off, ang_off, ll) in enumerate(((1.955, 0.090, 0.95, 0.105), (1.955, -0.090, -0.95, 0.105), (2.020, 0.0, 0.0, 0.085))):
            base2 = Vector((sx * rr, sy * rr))
            ldir = (d * math.cos(ang_off) + p * math.sin(ang_off)).normalized()
            cen = base2 + p * off + ldir * (ll * 0.55)
            az = math.atan2(ldir.y, ldir.x)
            ellipsoid('gk_sprig_leaf_%d_%d' % (ci, lk), (cen.x, cen.y, ZTOP + 0.038), (ll * 0.72, 0.042, 0.026), orn_leaf_m,
                      rot=(0.0, 0.0, az), wobble=0.08, seed=rng.uniform(0, 20), segs=18, rings=10, parent=board_root)
        bpos = Vector((sx * 2.070, sy * 2.070, ZTOP + 0.054))
        ellipsoid('gk_sprig_berry_%d' % ci, tuple(bpos), (0.046, 0.046, 0.040), orn_berry_m, wobble=0.07, seed=rng.uniform(0, 20), segs=18, rings=10, parent=board_root)

    # ---------------- five stones in one clear horizontal row -----------------
    ink_base = PAL[TIME]['stone_ink']
    pearl_base = PAL[TIME]['stone_pearl']
    stone_ink_m = wc_mat('gk_stone_ink', ink_base[0], ink_base[1], ink_base[2], ink_base[3],
                         rough=0.40 if not night else 0.34, spec=0.42 if not night else 0.48,
                         mottle_scale=3.2, mottle_detail=3.0, edge_fac=0.80, edge_blend=0.40, edge_lo=0.42, edge_hi=0.95,
                         point_fac=0.30, bump=0.09, bump_scale=30.0, grain=0.20,
                         emission=0.14 if not night else 0.16, emit_from='final')
    stone_pearl_m = wc_mat('gk_stone_pearl', pearl_base[0], pearl_base[1], pearl_base[2], pearl_base[3],
                           rough=0.46 if not night else 0.40, spec=0.36 if not night else 0.42,
                           mottle_scale=3.0, mottle_detail=3.0, edge_fac=0.96, edge_blend=0.40, edge_lo=0.30, edge_hi=0.93,
                           point_fac=0.34, bump=0.09, bump_scale=30.0, grain=0.16,
                           emission=0.22 if not night else 0.20, emit_from='final')
    glint_day = emission_mat('gk_glint_warm_d', '#FFF0C8', 1.9)
    glint_night = emission_mat('gk_glint_cool', '#D6E0FF', 2.3)
    glint_pearl = emission_mat('gk_glint_pearl', '#FFFFFF', 1.6)
    red_dot_day = wc_mat('gk_red_dot', '#D24E55', '#A6373C', '#F29089', '#82272B', rough=0.42, spec=0.4,
                         mottle_scale=4.0, edge_fac=0.58, bump=0.06, grain=0.12, emission=0.46, emit_from='final')
    red_dot_night = wc_mat('gk_red_dot_n', '#F194A6', '#D9657F', '#FFD0D6', '#B64962', rough=0.42, spec=0.4,
                           mottle_scale=4.0, edge_fac=0.58, bump=0.06, grain=0.12, emission=1.20, emit_from='final')
    red_dot_m = red_dot_day if not night else red_dot_night
    shadow_m = wc_mat('gk_paint_shadow',
                      *(['#7E6042', '#644A30', '#987B58', '#523C28'] if not night else ['#0B0F2A', '#060921', '#182046', '#040612']),
                      rough=0.95, spec=0.04, mottle_scale=4.0, mottle_detail=2.0, edge_fac=0.3, bump=0.0, grain=0.10,
                      emission=0.12 if not night else 0.08)

    row = 4                    # centre row
    cols = [2, 3, 4, 5, 6]     # 5 stones, left -> right, 3 ink + 2 pearl alternating
    stone_r = 0.198
    for k, col in enumerate(cols):
        c = -G + col * SP
        y0 = -G + row * SP
        jx = rng.uniform(-0.009, 0.009)
        jy = rng.uniform(-0.007, 0.007)
        is_ink = (k % 2 == 0)
        m = stone_ink_m if is_ink else stone_pearl_m
        rs = stone_r * rng.uniform(0.975, 1.03)
        zr = 0.126 * (rs / stone_r)
        cen = (c + jx, y0 + jy, ZTOP + 0.104)
        # painted watercolour contact shadow (soft dark wash behind/left of stone)
        ellipsoid('gk_stone_shadow_%d' % k, (cen[0] - 0.048, cen[1] + 0.050, ZTOP + 0.008),
                  (rs * 1.16, rs * 1.13, 0.014), shadow_m, rot=(0.0, 0.0, rng.uniform(-0.3, 0.3)),
                  wobble=0.08, seed=rng.uniform(0, 20), segs=26, rings=12, parent=board_root)
        ellipsoid('gk_stone_%d' % k, cen, (rs, rs * rng.uniform(0.975, 1.02), zr), m,
                  rot=(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(-0.3, 0.3)),
                  wobble=0.032, seed=rng.uniform(0, 20), subsurf=1, segs=36, rings=22, parent=board_root)
        # watercolour glint on the upper-left dome of dark stones
        n = Vector((-0.34, 0.36, 0.87)).normalized()
        gm = (glint_day if not night else glint_night) if is_ink else glint_pearl
        ellipsoid('gk_glint_%d' % k, (cen[0] - 0.062, cen[1] + 0.070, cen[2] + zr * 0.82), (0.058, 0.040, 0.018), gm,
                  quat=n.to_track_quat('Z', 'Y'), segs=18, rings=10, parent=board_root)
        ellipsoid('gk_glint2_%d' % k, (cen[0] + 0.066, cen[1] - 0.052, cen[2] + zr * 0.72), (0.024, 0.018, 0.012),
                  gm, quat=n.to_track_quat('Z', 'Y'), segs=14, rings=8, parent=board_root)
        if k == len(cols) - 1:
            # last move: berry red dot on top of the winning stone
            dot = (cen[0], cen[1], cen[2] + zr + 0.012)
            ellipsoid('gk_last_dot', dot, (0.084, 0.084, 0.044), red_dot_m, wobble=0.05, seed=5.0, segs=26, rings=14, parent=board_root)
            ellipsoid('gk_last_dot_glint', (dot[0] - 0.028, dot[1] + 0.020, dot[2] + 0.034), (0.022, 0.016, 0.012),
                      glint_pearl, quat=n.to_track_quat('Z', 'Y'), segs=14, rings=8, parent=board_root)

    # ---------------- night sparkles / day honey dots on the paper ------------
    if night:
        spark_m = emission_mat('gk_spark', '#FFE5A8', 1.7)
        for i, (sx, sy, ss) in enumerate(((1.50, 1.955, 0.034), (1.955, 1.50, 0.028), (-1.955, -1.50, 0.030), (-1.50, -1.955, 0.026),
                                          (1.955, -1.50, 0.028))):
            ellipsoid('gk_spark_%d' % i, (sx, sy, ZTOP + 0.038), (ss, ss, 0.018), spark_m, segs=16, rings=8, parent=board_root)
    else:
        honey_dots = mat_of('honey_dark', name='gk_honey_dot', emission=0.28, mottle_scale=4.0, edge_fac=0.4, bump=0.04, grain=0.14)
        for i, (sx, sy, ss) in enumerate(((1.49, 1.955, 0.032), (1.955, 1.49, 0.026), (-1.955, -1.50, 0.028), (-1.50, -1.955, 0.024))):
            ellipsoid('gk_honey_dot_%d' % i, (sx, sy, ZTOP + 0.036), (ss, ss, 0.018), honey_dots, segs=16, rings=8, parent=board_root)


# ============================================================================
#  ORCHESTRATION :  build scene -> optional framing -> blend -> render -> post
# ============================================================================
def build_scene(subject, time, framing, res=1024, samples=96):
    global TIME, NIGHT, MATS, RNG
    purge_scene()
    TIME = time
    NIGHT = (time == 'night')
    MATS = {}
    RNG = None
    configure_render(res, samples)
    fr = framing if framing is not None else default_framing(subject)
    apply_camera(fr)
    builder = globals().get('build_' + subject)
    if builder is None:
        raise RuntimeError('no builder for subject ' + subject)
    builder(fr)
    bpy.context.view_layer.update()
    return fr


def load_frames():
    p = os.path.join(WORK, 'framing.json')
    if os.path.exists(p):
        try:
            d = json.load(open(p))
            if d.get('version') == FRAME_VERSION:
                return d.get('frames', {})
        except Exception:
            pass
    return {}


def save_frames(frames):
    os.makedirs(WORK, exist_ok=True)
    p = os.path.join(WORK, 'framing.json')
    old = {}
    try:
        old = load_frames()
    except Exception:
        old = {}
    old.update(frames)
    json.dump({'version': FRAME_VERSION, 'frames': old}, open(p, 'w'), indent=1)


def compute_framing(subject, force=False):
    os.makedirs(WORK, exist_ok=True)
    frames = {} if force else load_frames()
    if subject in frames and not force:
        return frames[subject]
    fr = default_framing(subject)
    target = CAM_SPECS[subject]['span']
    for it in range(4):
        build_scene(subject, 'day', fr, res=256, samples=10)
        sc = bpy.context.scene
        sc.render.resolution_x = 256
        sc.render.resolution_y = 256
        p = os.path.join(WORK, '_frame_%s.png' % subject)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        bb = measure_bbox(p, 0.03)
        if bb is None:
            raise RuntimeError('framing render is empty for ' + subject)
        x0, y0, x1, y1 = bb
        print('FRAMING %s it=%d bbox=(%d,%d)-(%d,%d) span=%.3f/%.3f' % (
            subject, it, x0, y0, x1, y1, (x1 - x0) / 256.0, (y1 - y0) / 256.0), flush=True)
        fr = refine_framing(fr, bb, 256, 256, target)
    # verification pass
    build_scene(subject, 'day', fr, res=256, samples=10)
    sc = bpy.context.scene
    sc.render.resolution_x = 256
    sc.render.resolution_y = 256
    sc.render.filepath = os.path.join(WORK, '_frame_%s.png' % subject)
    bpy.ops.render.render(write_still=True)
    bb = measure_bbox(os.path.join(WORK, '_frame_%s.png' % subject), 0.03)
    x0, y0, x1, y1 = bb
    print('FRAMING_OK %s margins L=%.3f R=%.3f T=%.3f B=%.3f ortho=%.3f' % (
        subject, x0 / 256.0, (256 - x1) / 256.0, y0 / 256.0, (256 - y1) / 256.0, fr['ortho']), flush=True)
    save_frames({subject: fr})
    return fr


def _merge_json(path, update):
    data = {}
    if os.path.exists(path):
        try:
            data = json.load(open(path))
        except Exception:
            data = {}
    data.update(update)
    json.dump(data, open(path, 'w'), indent=1, ensure_ascii=False)
    return data


def run_one(subject, tm, fr, args, timings, details):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(CHECK_DIR, exist_ok=True)
    os.makedirs(OUT_RAW, exist_ok=True)
    os.makedirs(OUT_BLEND, exist_ok=True)
    key = '%s_%s' % (subject, tm)
    build_scene(subject, tm, fr, res=args.res, samples=args.samples)
    sc = bpy.context.scene
    if args.preview:
        raw = os.path.join(PREVIEW_DIR, '_raw_%s%s.png' % (key, args.tag))
        out = os.path.join(PREVIEW_DIR, '%s%s.png' % (key, args.tag))
        blend = None
    else:
        raw = os.path.join(WORK, 'raw_%s.png' % key)
        out = os.path.join(OUT_RAW, 'c_watercolor_%s.png' % key)
        blend = os.path.join(OUT_BLEND, 'c_watercolor_%s.blend' % key)
    sc.render.filepath = raw
    if blend and not args.no_blend:
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        print('BLEND_SAVED %s' % blend, flush=True)
    sc = bpy.context.scene
    sc.render.filepath = raw
    sc.cycles.samples = args.samples
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = THREADS
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t0
    print('RENDER_SECONDS %s %.2f' % (key, render_s), flush=True)

    post_s = 0.0
    stats = None
    if args.no_post:
        import shutil
        shutil.copyfile(raw, out)
    else:
        t1 = time.time()
        stats, log = run_post(raw, out, subject, tm, check_dir=CHECK_DIR if args.preview else None)
        post_s = time.time() - t1
        print('POST_SECONDS %s %.2f' % (key, post_s), flush=True)
        if stats:
            print('WC_STATS ' + json.dumps(stats, ensure_ascii=False), flush=True)
    total = render_s + post_s
    if args.preview:
        print('PREVIEW_READY %s total=%.1fs res=%d' % (out, total, args.res), flush=True)
        return
    timings[key] = round(total, 1)
    details[key] = {
        'render_seconds': round(render_s, 2), 'post_seconds': round(post_s, 2), 'total_seconds': round(total, 2),
        'resolution': args.res, 'samples': args.samples, 'engine': 'CYCLES', 'device': 'CPU', 'threads': THREADS,
        'raw': raw, 'output': out, 'blend': blend, 'stats': stats,
    }
    _merge_json(os.path.join(WORK, 'timings.json'), timings)
    _merge_json(os.path.join(WORK, 'timings_detail.json'), details)
    print('WC_DONE %s render=%.2fs post=%.2fs total=%.2fs' % (key, render_s, post_s, total), flush=True)


def parse_blender_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(prog='style_c_watercolor.py')
    ap.add_argument('--subjects', default='fox,mushroom_forest,gomoku_icon')
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--samples', type=int, default=96)
    ap.add_argument('--res', type=int, default=1024)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--reframe', action='store_true')
    ap.add_argument('--no-blend', action='store_true')
    ap.add_argument('--no-post', action='store_true')
    ap.add_argument('--tag', default='')
    return ap.parse_args(argv)


def blender_main():
    args = parse_blender_args()
    for d in (WORK, PREVIEW_DIR, CHECK_DIR, OUT_RAW, OUT_BLEND):
        os.makedirs(d, exist_ok=True)
    subjects = [s.strip() for s in args.subjects.split(',') if s.strip()]
    times = [t.strip() for t in args.times.split(',') if t.strip()]
    print('WC_START subjects=%s times=%s res=%d samples=%d preview=%s seed=%d' % (
        subjects, times, args.res, args.samples, args.preview, SEED), flush=True)
    timings, details = {}, {}
    for subject in subjects:
        fr = compute_framing(subject, force=args.reframe)
        for tm in times:
            run_one(subject, tm, fr, args, timings, details)
    print('WC_ALL_DONE', flush=True)


def verify_pngs():
    from PIL import Image
    import numpy as np
    names = ['fox_day', 'fox_night', 'mushroom_forest_day', 'mushroom_forest_night', 'gomoku_icon_day', 'gomoku_icon_night']
    out = {}
    ok = True
    for n in names:
        p = os.path.join(OUT_RAW, 'c_watercolor_%s.png' % n)
        if not os.path.exists(p):
            out[n] = {'exists': False}
            ok = False
            continue
        im = Image.open(p)
        arr = np.asarray(im)
        al = arr[..., 3]
        ys, xs = np.where(al > 5)
        W, H = im.size
        d = {
            'exists': True, 'size': [W, H], 'mode': im.mode, 'bytes': os.path.getsize(p),
            'alpha_min': int(al.min()), 'alpha_max': int(al.max()),
            'transparent_frac': round(float((al == 0).mean()), 4),
            'opaque_frac': round(float((al == 255).mean()), 4),
            'margin_left': round(float(xs.min() / W), 4), 'margin_right': round(float((W - 1 - xs.max()) / W), 4),
            'margin_top': round(float(ys.min() / H), 4), 'margin_bottom': round(float((H - 1 - ys.max()) / H), 4),
        }
        if im.size != (1024, 1024) or im.mode != 'RGBA':
            ok = False
            d['ERROR'] = 'bad size/mode'
        out[n] = d
    print('VERIFY ' + json.dumps({'ok': ok, 'files': out}, ensure_ascii=False))
    return ok


if __name__ == '__main__':
    if '--post-child' in sys.argv:
        post_child_cli()
    elif '--verify' in sys.argv:
        verify_pngs()
    else:
        blender_main()


