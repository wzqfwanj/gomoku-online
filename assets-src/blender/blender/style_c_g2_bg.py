#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch3 E1 (Lead): backgrounds bg_home + bg_gomoku, 1600x1000 opaque, day/night.
Run: /opt/blender-4.5.17/blender -b --factory-startup --python style_c_g2_bg.py -- --which home,gomoku --times day,night --res 1600x1000 --samples 60
Post (venv): g2_bg_post.py (or inline in this file's --post-only? no) -> see below; outputs raw to work/g2_b3_bg/.
"""
import sys, os, time, json, math, random, argparse
sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C
import bpy
from mathutils import Vector, Quaternion

ROOT = '/root/game-art'; WORK = ROOT + '/work/g2_b3_bg'; BLEND = ROOT + '/out/blend'
SEED = 20261218

def _lin(h):
    c = C.wc_lin(h); return (c[0], c[1], c[2])

def sky_material(name, stops, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (620, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (400, 0); em.inputs['Strength'].default_value = strength
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (60, 0)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-460, 0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-260, 0)
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    els = ramp.color_ramp.elements
    while len(els) < len(stops): els.new(0.5)
    for i, (pos, hx) in enumerate(stops):
        els[i].position = pos; r, g, b = _lin(hx); els[i].color = (r, g, b, 1.0)
    nt.links.new(ramp.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m

def flat_disc(name, loc, r, mat):
    verts = [(r * math.cos(2 * math.pi * i / 40), 0.0, r * math.sin(2 * math.pi * i / 40)) for i in range(40)]
    return C.mesh_obj(name, verts, [tuple(range(40))], mat, loc=loc)

def bg_framing():
    off = Vector((0.10, -1.0, 0.17)).normalized()
    target = Vector((0.0, 0.0, 1.60)); dist = 16.0
    loc = target + off * dist
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=10.6, dist=dist, target=list(target), offset=list(off))

def fp(fr, u, v, frac=0.0):
    loc = Vector(fr['loc']); q = Quaternion(fr['quat'])
    right = q @ Vector((1, 0, 0)); up = q @ Vector((0, 1, 0)); fwd = q @ Vector((0, 0, -1))
    hw = fr['ortho']; vh = fr['ortho'] * 1000.0 / 1600.0
    return loc + right * ((u - 0.5) * hw) + up * ((v - 0.5) * vh) + fwd * (fr['dist'] + frac)

def wc(name, hx, **kw):
    return C.wc_mat(name, *C.auto_tri(hx, dk=kw.pop('dk', 0.80), ltv=kw.pop('ltv', 0.54)), **kw)

def build_bg(which, night):
    C.purge_scene(); C.TIME = 'night' if night else 'day'; C.NIGHT = night; C.MATS = {}; C.RNG = None
    fr = bg_framing(); C.apply_camera(fr)
    rng = random.Random(SEED + (901 if which == 'home' else 977))
    # ---- world / lights ----
    if not night:
        C.set_world('#FFF2DC', 0.95)
        C.area_light('bg_key', (-4.2, 4.6, 9.8), (0.0, 0.0, 0.6), 560, '#FFF1DE', size=9.5)
        C.area_light('bg_fill', (5.0, -4.0, 8.8), (0.0, 0.0, 0.6), 200, '#FFF8EE', size=9.5)
        C.area_light('bg_rim', (0.0, 5.4, 7.2), (0.0, 0.0, 0.6), 120, '#FFE8C4', size=8.0)
    else:
        C.set_world('#403C80', 0.84)
        C.area_light('bg_key', (-4.2, 4.6, 9.8), (0.0, 0.0, 0.6), 700, '#BCCBFF', size=9.5)
        C.area_light('bg_fill', (5.0, -4.0, 8.8), (0.0, 0.0, 0.6), 320, '#B5A0FF', size=9.5)
        C.area_light('bg_rim', (0.0, 5.4, 7.2), (0.0, 0.0, 0.6), 170, '#F6C77A', size=8.0)

    # ---- sky plane (gradient, full-bleed) ----
    if not night:
        stops = [(0.0, '#FBDFB8'), (0.28, '#FDEBCF'), (0.55, '#FFF4E1'), (0.80, '#FFF7EA'), (1.0, '#FCEEDA')]
        # day sky is composited in post (warm gradient + sun glow); no sky plane -> film transparent
    else:
        stops = [(0.0, '#544B8C'), (0.26, '#383068'), (0.55, '#241F4C'), (0.82, '#191635'), (1.0, '#110F28')]
        sky = sky_material('bg_sky', stops, 1.0)
        C.mesh_obj('bg_sky_plane', [(-10, 0, -4.2), (10, 0, -4.2), (10, 0, 4.0), (-10, 0, 4.0)], [(0, 1, 2, 3)], sky, loc=(0, 9.6, 1.60))

    # ---- sun / moon & stars (top corners; keep centre clear) ----
    if not night:
        sun = C.emission_mat('bg_sun', '#FFD98C', 2.0); halo = C.emission_mat('bg_sun_halo', '#FFE7BC', 1.05)
        sp = fp(fr, 0.715, 0.84, frac=6.6); hp = fp(fr, 0.715, 0.84, frac=6.9)
        flat_disc('bg_halo', tuple(hp), 0.62, halo); flat_disc('bg_sun', tuple(sp), 0.34, sun)
    else:
        mh = fp(fr, 0.715, 0.84, frac=6.9)
        halo = C.emission_mat('bg_moon_halo', '#8E86D8', 0.50)
        flat_disc('bg_moon_halo', tuple(mh), 0.62, halo)
        # crescent moon (two discs: light disc + sky-coloured offset disc)
        mp = fp(fr, 0.715, 0.84, frac=6.6)
        md = C.emission_mat('bg_moon', '#FFEFC2', 1.7)
        flat_disc('bg_moon_a', tuple(mp), 0.27, md)
        offp = fp(fr, 0.732, 0.858, frac=6.4)
        mk = C.emission_mat('bg_moon_b', '#211D48', 1.0)
        flat_disc('bg_moon_b', tuple(offp), 0.24, mk)
        star_m = C.emission_mat('bg_star', '#FFE5A8', 1.8); star_m2 = C.emission_mat('bg_star2', '#E8E4FF', 1.3)
        for i in range(26):
            u = rng.uniform(0.05, 0.95); v = rng.uniform(0.66, 0.96)
            if 0.25 < u < 0.75 and v < 0.86: continue
            p = tuple(fp(fr, u, v, frac=-2.2))
            C.make_firefly('bg_star_%d' % i, p, (fr['ortho'] * 1000.0 / 1600.0) * rng.uniform(0.0025, 0.006), star_m if i % 3 else star_m2)

    # ---- distant hills (behind, low contrast, lower third) ----
    if not night:
        hills = [(-3.6, 3.8, 0.25, 3.4, 0.9, 1.0, '#B4CFA4'), (3.4, 3.8, 0.22, 3.5, 0.9, 1.0, '#A9C797'), (0.0, 2.8, 0.05, 3.0, 0.8, 0.65, '#BFD5AE')]
        em = 0.34
    else:
        hills = [(-3.6, 3.8, 0.25, 3.4, 0.9, 1.0, '#2C386C'), (3.4, 3.8, 0.22, 3.5, 0.9, 1.0, '#273264'), (0.0, 2.8, 0.05, 3.0, 0.8, 0.65, '#2E3A70')]
        em = 0.26
    for i, (x, y, z, rx, ry, rz, hx) in enumerate(hills):
        mt = wc('bg_hill_%d' % i, hx, rough=0.95, spec=0.04, mottle_scale=1.0, edge_fac=0.28, edge_blend=0.42, bump=0.04, bump_scale=8.0, emission=em, grain=0.08)
        C.ellipsoid('bg_hill_%d' % i, (x, y, z), (rx, ry, rz), mt, wobble=0.10, seed=rng.uniform(0, 30), segs=36, rings=18)

    # ---- side trees (canopy arch at left/right edges; centre top stays sky) ----
    if not night:
        bark = wc('bg_bark', '#8A5A3C', rough=0.95, spec=0.05, mottle_scale=2.0, edge_fac=0.45, bump=0.10, emission=0.16, grain=0.2)
        leaf_cols = ['#4F8B62', '#6FA877', '#84B77F', '#5F9C6E']; em_l = 0.20
    else:
        bark = wc('bg_bark', '#3A355E', rough=0.95, spec=0.05, mottle_scale=2.0, edge_fac=0.45, bump=0.10, emission=0.22, grain=0.2)
        leaf_cols = ['#2B4C5E', '#35606B', '#3E7072', '#2E5560']; em_l = 0.26
    leaf_mats = [wc('bg_leaf_%d' % i, hx, rough=0.95, spec=0.05, mottle_scale=1.8, edge_fac=0.42, edge_blend=0.36, bump=0.09, bump_scale=26.0, emission=em_l, grain=0.22) for i, hx in enumerate(leaf_cols)]
    # trunks at far sides
    for sx in (-1, 1):
        C.tube('bg_trunk_%d' % sx, [(sx * 4.85, 2.6, -0.9), (sx * 4.75, 2.5, 0.9), (sx * 4.95, 2.4, 2.5), (sx * 4.85, 2.3, 3.6)], [0.33, 0.28, 0.22, 0.15], bark, segs=14)
    # canopy clusters: sides + top corners, leaving central ~±2.6 clear
    clusters = []
    for sx in (-1, 1):
        clusters += [(sx * 4.55, 2.4, 2.9, 1.0, 0.72, 0.85), (sx * 3.75, 2.5, 3.35, 0.9, 0.66, 0.75), (sx * 4.75, 2.3, 3.7, 0.95, 0.68, 0.72),
                     (sx * 3.55, 2.6, 4.05, 0.82, 0.60, 0.60), (sx * 4.35, 2.5, 4.25, 0.80, 0.58, 0.55)]
    for i, (x, y, z, rx, ry, rz) in enumerate(clusters):
        C.ellipsoid('bg_canopy_%d' % i, (x, y, z), (rx, ry, rz), leaf_mats[i % len(leaf_mats)], wobble=0.13, seed=rng.uniform(0, 40), subsurf=1, segs=32, rings=16)

    # ---- foreground grass bank: low-contrast carpet across bottom, edges a bit richer ----
    if not night:
        fg_a = wc('bg_fg_a', '#9FC295', rough=0.94, spec=0.05, mottle_scale=1.4, mottle_detail=3.8, edge_fac=0.34, edge_blend=0.40, bump=0.08, bump_scale=28.0, emission=0.26, grain=0.10)
        fg_b = wc('bg_fg_b', '#B1CEA3', rough=0.94, spec=0.05, mottle_scale=1.5, mottle_detail=3.8, edge_fac=0.34, edge_blend=0.40, bump=0.08, bump_scale=28.0, emission=0.28, grain=0.10)
        fg_c = wc('bg_fg_c', '#7FAE86', rough=0.94, spec=0.05, mottle_scale=1.5, mottle_detail=3.8, edge_fac=0.36, edge_blend=0.38, bump=0.09, bump_scale=28.0, emission=0.24, grain=0.12)
    else:
        fg_a = wc('bg_fg_a', '#2B4A5E', rough=0.94, spec=0.05, mottle_scale=1.4, mottle_detail=3.8, edge_fac=0.36, edge_blend=0.40, bump=0.08, bump_scale=28.0, emission=0.28, grain=0.10)
        fg_b = wc('bg_fg_b', '#35596A', rough=0.94, spec=0.05, mottle_scale=1.5, mottle_detail=3.8, edge_fac=0.36, edge_blend=0.40, bump=0.08, bump_scale=28.0, emission=0.30, grain=0.10)
        fg_c = wc('bg_fg_c', '#223D54', rough=0.94, spec=0.05, mottle_scale=1.5, mottle_detail=3.8, edge_fac=0.36, edge_blend=0.38, bump=0.09, bump_scale=28.0, emission=0.26, grain=0.12)
    C.ellipsoid('bg_fg_mid', (0.0, -0.4, -1.78), (7.6, 1.9, 1.02), fg_a, wobble=0.06, seed=11.2, subsurf=1, segs=48, rings=22)
    C.ellipsoid('bg_fg_L', (-5.0, -0.2, -1.15), (2.9, 1.6, 0.95), fg_c, wobble=0.08, seed=12.6, subsurf=1, segs=40, rings=20)
    C.ellipsoid('bg_fg_R', (5.0, -0.2, -1.15), (2.9, 1.6, 0.95), fg_b, wobble=0.08, seed=13.9, subsurf=1, segs=40, rings=20)
    # low foreground band near wall bottom to fill corners
    C.ellipsoid('bg_fg_front', (0.0, -1.0, -2.35), (7.8, 1.4, 0.80), fg_a, wobble=0.05, seed=15.1, subsurf=1, segs=44, rings=18)

    # ---- corner props: mushrooms / flowers / ferns (kept away from centre) ----
    mm_mush = dict(
        stem=C.mat_of('mush_cream', name='bg_mush_stem', emission=0.22 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.12),
        cap=C.mat_of('mush_red', name='bg_mush_cap', emission=0.16 if not night else 0.18, mottle_scale=2.0, edge_fac=0.60, point_fac=0.30, bump=0.14),
        spot=C.mat_of('mush_spot', name='bg_mush_spot', emission=0.24 if not night else 0.80, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.12))
    mm_flower = dict(
        petal=C.mat_of('petal', name='bg_petal', emission=0.24 if not night else 0.16, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9),
        center=C.mat_of('petal_center', name='bg_petal_center', emission=0.34 if not night else 0.28, mottle_scale=5.0, bump=0.05),
        stem=C.mat_of('grass_dark', name='bg_flower_stem', emission=0.13 if not night else 0.12, mottle_scale=3.4, bump=0.05),
        leaf=C.mat_of('leaf_mid', name='bg_flower_leaf', emission=0.14 if not night else 0.12, mottle_scale=3.2, bump=0.05))
    # mushrooms at corners / sides
    for i, (mx, my, mz, sh, cr, tilt) in enumerate(((-4.35, -0.55, -0.72, 0.62, 0.48, (0.05, -0.08)), (-3.7, -0.75, -0.86, 0.42, 0.33, (-0.04, 0.10)),
                                                   (4.4, -0.55, -0.72, 0.68, 0.52, (-0.05, 0.10)), (3.75, -0.78, -0.86, 0.40, 0.31, (0.05, -0.10)),
                                                   (-4.8, -0.12, -0.45, 0.46, 0.36, (0.03, 0.06)), (4.82, -0.12, -0.45, 0.44, 0.34, (-0.03, -0.06)))):
        C.make_mushroom('bg_mush_%d' % i, (mx, my, mz), sh, cr, mm_mush, rng, tilt=tilt, n_spots=7)
    # flowers at corners / bottom edge
    for i, (fx, fy, fz, fs) in enumerate(((-4.55, -1.0, -0.72, 0.18), (-3.95, -1.12, -0.82, 0.15), (-3.1, -1.32, -0.96, 0.14), (4.55, -1.0, -0.72, 0.18), (3.95, -1.12, -0.82, 0.15), (3.15, -1.32, -0.96, 0.14), (-2.35, -1.5, -1.05, 0.13), (2.35, -1.5, -1.05, 0.13))):
        C.make_flower('bg_fl_%d' % i, (fx, fy, fz), rng.uniform(0.20, 0.30), fs, mm_flower, rng, tilt_x=rng.uniform(-0.25, 0.25), tilt_y=rng.uniform(-0.32, 0.32), petals=5)
    # fern tufts at far corners
    if not night:
        tuft_m = C.mat_of('leaf_mid', name='bg_tuft', emission=0.15, mottle_scale=3.0, edge_fac=0.42, bump=0.05)
        tuft_d = C.mat_of('leaf_dark', name='bg_tuft_d', emission=0.12, mottle_scale=3.0, bump=0.05)
    else:
        tuft_m = C.mat_of('leaf_mid', name='bg_tuft', emission=0.12, mottle_scale=3.0, edge_fac=0.42, bump=0.05)
        tuft_d = C.mat_of('leaf_dark', name='bg_tuft_d', emission=0.11, mottle_scale=3.0, bump=0.05)
    for i, (bx, by, bz, ang) in enumerate(((-5.0, -1.0, -0.85, 0.7), (-4.75, -1.05, -0.86, 0.35), (5.0, -1.0, -0.85, -0.7), (4.75, -1.05, -0.86, -0.35))):
        for k in range(3):
            a = ang + (k - 1) * 0.38
            tip = (bx + math.sin(a) * 0.62, by - 0.02, bz + 0.42 + 0.10 * (k % 2))
            C.ribbon('bg_tuft_%d_%d' % (i, k), [(bx, by, bz), ((bx + tip[0]) / 2, by, bz + 0.24), tip], [0.09, 0.065, 0.015], tuft_m if k % 2 else tuft_d, side_hint=(0.0, -1.0, 0.0))

    # ---- page-specific accents ----
    if which == 'gomoku':
        # hanging paper lanterns at top-left & top-right (warm glow; subtle at day, stronger at night)
        lant_col = '#F6C77A' if night else '#FBE3B6'
        lant_em = 1.9 if night else 0.9
        lant_m = C.emission_mat('bg_lantern', lant_col, lant_em)
        for i, u in enumerate((0.075, 0.925)):
            p = fp(fr, u, 0.78, frac=-1.2)
            C.ellipsoid('bg_lantern_%d' % i, tuple(p), (0.26, 0.26, 0.34), lant_m, wobble=0.03, seed=3 + i, segs=28, rings=16)
            # cap + string
            C.ellipsoid('bg_lantern_cap_%d' % i, (p[0], p[1], p[2] + 0.36), (0.10, 0.10, 0.06), wc('bg_lcap', '#8A5A3C' if not night else '#6A5A8A', rough=0.9, spec=0.08, emission=0.2, mottle_scale=3.0), segs=18, rings=8)
            C.tube('bg_lantern_str_%d' % i, [(p[0], p[1], p[2] + 0.38), (p[0] + 0.04 * (1 if i else -1), p[1], p[2] + 0.85), (p[0], p[1], 4.9)], [0.018, 0.016, 0.014], wc('bg_lstr', '#6A5A3A' if not night else '#4A4470', rough=0.9, spec=0.05, emission=0.16), segs=8)
            if night:
                C.make_firefly('bg_lant_glow_%d' % i, tuple(p), 0.055, C.emission_mat('bg_lg%d' % i, '#FFE08A', 2.6))
        # a few extra leaves on the bottom corners
        if night:
            ff_m = C.emission_mat('bg_ff', '#FFE08A', 2.8)
            for i, (u, v, r) in enumerate(((0.08, 0.32, 0.0075), (0.15, 0.22, 0.0058), (0.86, 0.30, 0.0072), (0.92, 0.20, 0.0055), (0.22, 0.42, 0.0050), (0.78, 0.43, 0.0052), (0.05, 0.52, 0.0046))):
                C.make_firefly('bg_ff_%d' % i, tuple(fp(fr, u, v, frac=-1.4)), (fr['ortho'] * 1000.0 / 1600.0) * r, ff_m)
    else:
        # home: butterflies + a few extra sparkles / fireflies at edges
        mm_bfly = dict(
            wing_a=C.mat_of('butterfly_honey', name='bg_bfly_a', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
            wing_b=C.mat_of('butterfly_rose', name='bg_bfly_b', emission=0.32, mottle_scale=5.0, edge_fac=0.45, bump=0.04, grain=0.15),
            dot=C.mat_of('butterfly_honey', name='bg_bfly_dot', pal_key='fox_cream', emission=0.34, mottle_scale=5.0, bump=0.02, grain=0.1),
            body=C.mat_of('butterfly_body', name='bg_bfly_body', emission=0.10, mottle_scale=6.0, bump=0.02, grain=0.1))
        for i, (u, v, sz) in enumerate(((0.16, 0.80, 0.26), (0.84, 0.84, 0.24), (0.24, 0.70, 0.20), (0.76, 0.71, 0.21))):
            p = fp(fr, u, v, frac=-1.2)
            C.make_butterfly('bg_bfly_%d' % i, tuple(p), sz, mm_bfly, rng, rot_z=rng.uniform(-0.4, 0.4))
        if night:
            ff_m = C.emission_mat('bg_ff', '#FFE08A', 2.8)
            for i, (u, v, r) in enumerate(((0.07, 0.34, 0.0078), (0.14, 0.23, 0.0058), (0.87, 0.32, 0.0074), (0.93, 0.22, 0.0056), (0.22, 0.45, 0.0050), (0.80, 0.44, 0.0052), (0.04, 0.55, 0.0045), (0.96, 0.54, 0.0046))):
                C.make_firefly('bg_ff_%d' % i, tuple(fp(fr, u, v, frac=-1.4)), (fr['ortho'] * 1000.0 / 1600.0) * r, ff_m)
    bpy.context.view_layer.update()
    return fr

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--which', default='home,gomoku'); ap.add_argument('--times', default='day,night')
    ap.add_argument('--res', default='1600x1000'); ap.add_argument('--samples', type=int, default=60)
    ap.add_argument('--preview', action='store_true')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    os.makedirs(WORK, exist_ok=True); os.makedirs(BLEND, exist_ok=True)
    w, h = [int(x) for x in a.res.lower().split('x')]
    for which in [x.strip() for x in a.which.split(',') if x.strip()]:
        for tm in [x.strip() for x in a.times.split(',') if x.strip()]:
            night = (tm == 'night'); t0 = time.time()
            C.configure_render(max(w, h), a.samples, threads=7)
            fr = build_bg(which, night)
            sc = bpy.context.scene
            sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.film_transparent = (not night); sc.render.image_settings.color_mode = 'RGBA'
            raw = os.path.join(WORK, 'preview' if a.preview else '', 'bg_%s_%s_raw%s.png' % (which, tm, '_preview' if a.preview else ''))
            os.makedirs(os.path.dirname(raw), exist_ok=True)
            sc.render.filepath = raw; bpy.ops.render.render(write_still=True)
            if not a.preview:
                bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, 'g2_bg_%s_%s.blend' % (which, tm)))
            print('BG_RENDER %s %s %.2fs -> %s' % (which, tm, time.time() - t0, raw))
    print('BG_DONE')

if __name__ == '__main__':
    main()
