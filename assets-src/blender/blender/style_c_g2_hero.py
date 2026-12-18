#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch1 hero_home (C watercolor 3D) -- 1040x1200 opaque background, day/night.
Run:
  /opt/blender-4.5.17/blender -b --factory-startup --python style_c_g2_hero.py -- --times day,night [--res 520x600] [--samples 24] [--preview]
Post-process (venv python): see run_post.py / --post-only.
"""
import sys, os, time, json, math, random, argparse
sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C
import bpy
from mathutils import Vector

ROOT = '/root/game-art'
WORK = os.path.join(ROOT, 'work/g2_hero')
FINAL = os.path.join(ROOT, 'out/final/c_watercolor/hero')
BLEND = os.path.join(ROOT, 'out/blend')
W, H = 1040, 1200
SEED = 20261218

def _lin(h):
    c = C.wc_lin(h)
    return (c[0], c[1], c[2])

def sky_material(name, stops, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (620, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (400, 0)
    em.inputs['Strength'].default_value = strength
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (60, 0)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-460, 0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-260, 0)
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    els = ramp.color_ramp.elements
    # first two default; add more as needed
    while len(els) < len(stops):
        els.new(0.5)
    for i, (pos, hexc) in enumerate(stops):
        els[i].position = pos
        r, g, b = _lin(hexc)
        els[i].color = (r, g, b, 1.0)
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m

def flat_disc(name, loc, rx, rz, mat):
    verts = []
    n = 40
    for i in range(n):
        a = 2 * math.pi * i / n
        verts.append((rx * math.cos(a), 0.0, rz * math.sin(a)))
    faces = [tuple(range(n))]
    return C.mesh_obj(name, verts, faces, mat, loc=loc)

def hero_framing():
    off = Vector((0.14, -1.0, 0.20)).normalized()
    target = Vector((0.0, 0.0, 1.50))
    dist = 16.0
    loc = target + off * dist
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=6.95, dist=dist,
                target=list(target), offset=list(off))

def build_hero(night):
    C.purge_scene()
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    C.RNG = None
    fr = hero_framing()
    C.apply_camera(fr)
    # 1) reuse G0 fox scene (ground, fox, mushrooms, flowers, butterflies/fireflies/moon/stars, lights)
    C.build_fox(fr)

    rng = random.Random(SEED + 501)
    # 2) sky backdrop (emission gradient), opaque -> fills entire frame
    if not night:
        stops = [(0.0, '#F6C584'), (0.24, '#FBD49B'), (0.50, '#FFE4B7'), (0.76, '#FEEDD0'), (1.0, '#F9E6CF')]
        sky = sky_material('hero_sky', stops, strength=1.0)
        C.mesh_obj('hero_sky_plane', [(-6, 0, -3.7), (6, 0, -3.7), (6, 0, 3.7), (-6, 0, 3.7)], [(0, 1, 2, 3)], sky, loc=(0, 9.0, 1.5))
        # sun + halo (upper right)
        sun = C.emission_mat('hero_sun', '#FFD27A', 2.3)
        halo = C.emission_mat('hero_sun_halo', '#FFE2AF', 1.15)
        hp = C.frame_point(fr, 0.635, 0.825, frac=6.9)
        sp = C.frame_point(fr, 0.635, 0.825, frac=6.5)
        flat_disc('hero_halo', tuple(hp), 1.15, 1.15, halo)
        flat_disc('hero_sun', tuple(sp), 0.53, 0.53, sun)
        # soft cloud puffs (flat, cream) on upper left/right
        cloud_m = C.emission_mat('hero_cloud', '#FFF6E8', 1.0)
        for i, (cu, cv, sx, sz) in enumerate(((0.255, 0.865, 0.85, 0.22), (0.345, 0.885, 0.55, 0.18), (0.835, 0.73, 0.78, 0.20), (0.90, 0.755, 0.50, 0.16))):
            cp = C.frame_point(fr, cu, cv, frac=6.7)
            C.ellipsoid('hero_cloud_%d' % i, tuple(cp), (sx, 0.02, sz), cloud_m, wobble=0.05, seed=rng.uniform(0, 20), segs=24, rings=12)
    else:
        stops = [(0.0, '#6E5C9A'), (0.26, '#403870'), (0.55, '#272250'), (0.82, '#1B1738'), (1.0, '#12102A')]
        sky = sky_material('hero_sky', stops, strength=1.0)
        C.mesh_obj('hero_sky_plane', [(-6, 0, -3.7), (6, 0, -3.7), (6, 0, 3.7), (-6, 0, 3.7)], [(0, 1, 2, 3)], sky, loc=(0, 9.0, 1.5))
        halo = C.emission_mat('hero_moon_halo', '#8E86D8', 0.55)
        mh = C.frame_point(fr, 0.816, 0.846, frac=6.9)
        flat_disc('hero_moon_halo', tuple(mh), 0.98, 0.98, halo)
        # extra stars in sky
        star_m = C.emission_mat('hero_star', '#FFE5A8', 1.7)
        star_m2 = C.emission_mat('hero_star2', '#E8E4FF', 1.3)
        for i in range(22):
            u = rng.uniform(0.06, 0.94); v = rng.uniform(0.62, 0.96)
            p = tuple(C.frame_point(fr, u, v, frac=-2.2))
            C.make_firefly('hero_star_%d' % i, p, fr['ortho'] * rng.uniform(0.003, 0.007), star_m if i % 3 else star_m2)

    # 3) distant misty hills (behind fox)
    if not night:
        hills = [(0.0, 3.8, 0.52, 4.6, 0.9, 1.25, '#B7D0A4'), (-2.4, 3.2, 0.30, 2.8, 0.8, 1.10, '#A3C492'), (2.5, 3.2, 0.28, 2.9, 0.8, 1.05, '#9DBE8C')]
        em = 0.30
    else:
        hills = [(0.0, 3.8, 0.52, 4.6, 0.9, 1.25, '#2F3B70'), (-2.4, 3.2, 0.30, 2.8, 0.8, 1.10, '#283264'), (2.5, 3.2, 0.28, 2.9, 0.8, 1.05, '#232C5C')]
        em = 0.22
    for i, (x, y, z, rx, ry, rz, hexc) in enumerate(hills):
        mt = C.wc_mat('hero_hill_%d' % i, *C.auto_tri(hexc, dk=0.80, ltv=0.55), rough=0.95, spec=0.05,
                      mottle_scale=1.0, edge_fac=0.30, edge_blend=0.40, bump=0.05, bump_scale=8.0,
                      emission=em, grain=0.08)
        C.ellipsoid('hero_hill_%d' % i, (x, y, z), (rx, ry, rz), mt, wobble=0.10, seed=rng.uniform(0, 30), subsurf=1, segs=36, rings=18)

    # 4) side trees / canopy arch framing the top corners
    if not night:
        bark = C.wc_mat('hero_bark', *C.auto_tri('#8A5A3C', dk=0.72, ltv=0.50), rough=0.95, spec=0.05, mottle_scale=2.0, edge_fac=0.45, bump=0.10, emission=0.16, grain=0.2)
        leaf_cols = ['#4F8B62', '#6FA877', '#84B77F', '#5F9C6E']
        em_l = 0.20
    else:
        bark = C.wc_mat('hero_bark', *C.auto_tri('#3A355E', dk=0.72, ltv=0.50), rough=0.95, spec=0.05, mottle_scale=2.0, edge_fac=0.45, bump=0.10, emission=0.22, grain=0.2)
        leaf_cols = ['#2B4C5E', '#35606B', '#3E7072', '#2E5560']
        em_l = 0.26
    leaf_mats = []
    for i, hx in enumerate(leaf_cols):
        leaf_mats.append(C.wc_mat('hero_leaf_%d' % i, *C.auto_tri(hx, dk=0.76, ltv=0.50), rough=0.95, spec=0.05,
                                  mottle_scale=1.8, edge_fac=0.42, edge_blend=0.36, bump=0.09, bump_scale=26.0, emission=em_l, grain=0.22))
    # trunks
    C.tube('hero_trunkL', [(-2.75, 2.5, -0.5), (-2.65, 2.4, 0.9), (-2.82, 2.3, 2.2), (-2.72, 2.2, 3.0)], [0.30, 0.25, 0.20, 0.14], bark, segs=14)
    C.tube('hero_trunkR', [(2.82, 2.5, -0.5), (2.72, 2.4, 0.9), (2.86, 2.3, 2.2), (2.74, 2.2, 3.0)], [0.30, 0.25, 0.20, 0.14], bark, segs=14)
    # canopy clusters (left & right, arching into top corners)
    clusters = [
        (-2.95, 2.2, 3.35, 0.92, 0.70, 0.78), (-2.25, 2.3, 3.55, 0.82, 0.62, 0.70), (-3.35, 2.1, 2.75, 0.72, 0.60, 0.62), (-2.55, 2.2, 3.05, 0.8, 0.62, 0.62),
        (2.95, 2.2, 3.35, 0.92, 0.70, 0.78), (2.25, 2.3, 3.55, 0.82, 0.62, 0.70), (3.35, 2.1, 2.75, 0.72, 0.60, 0.62), (2.55, 2.2, 3.05, 0.8, 0.62, 0.62),
        (-2.55, 2.4, 4.05, 0.72, 0.55, 0.52), (2.55, 2.4, 4.05, 0.72, 0.55, 0.52),
    ]
    for i, (x, y, z, rx, ry, rz) in enumerate(clusters):
        C.ellipsoid('hero_canopy_%d' % i, (x, y, z), (rx, ry, rz), leaf_mats[i % len(leaf_mats)], wobble=0.13, seed=rng.uniform(0, 40), subsurf=1, segs=32, rings=16)

    # 5) foreground extras: pond (lower-left), extra mushrooms/flowers, grass mound edges
    if not night:
        water = C.wc_mat('hero_water', *C.auto_tri('#9FD3D6', dk=0.80, ltv=0.58), rough=0.55, spec=0.25, mottle_scale=2.6, edge_fac=0.40, bump=0.03, emission=0.22, grain=0.10)
        rim = C.wc_mat('hero_pondrim', *C.auto_tri('#D9C89E', dk=0.80, ltv=0.55), rough=0.95, spec=0.05, emission=0.16, mottle_scale=2.2, bump=0.08)
    else:
        water = C.wc_mat('hero_water', *C.auto_tri('#3F6C8E', dk=0.78, ltv=0.55), rough=0.55, spec=0.22, mottle_scale=2.6, edge_fac=0.40, bump=0.03, emission=0.30, grain=0.10)
        rim = C.wc_mat('hero_pondrim', *C.auto_tri('#5E5A84', dk=0.80, ltv=0.55), rough=0.95, spec=0.05, emission=0.22, mottle_scale=2.2, bump=0.08)
    C.ellipsoid('hero_pond_rim', (-1.72, -1.02, 0.10), (0.86, 0.34, 0.15), rim, wobble=0.08, seed=3.3, segs=32, rings=14)
    C.ellipsoid('hero_pond', (-1.72, -1.06, 0.16), (0.74, 0.27, 0.10), water, wobble=0.06, seed=4.1, segs=32, rings=14)

    # extra mushrooms & flowers at the two front corners (scale slightly larger for depth)
    mm_mush = dict(
        stem=C.mat_of('mush_cream', name='hero_mush_stem', emission=0.22 if not night else 0.20, mottle_scale=2.6, edge_fac=0.50, bump=0.12),
        cap=C.mat_of('mush_red', name='hero_mush_cap', emission=0.16 if not night else 0.18, mottle_scale=2.0, edge_fac=0.60, point_fac=0.30, bump=0.14),
        spot=C.mat_of('mush_spot', name='hero_mush_spot', emission=0.24 if not night else 0.80, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.12),
    )
    mm_flower = dict(
        petal=C.mat_of('petal', name='hero_petal', emission=0.24 if not night else 0.16, mottle_scale=4.5, edge_fac=0.42, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9),
        center=C.mat_of('petal_center', name='hero_petal_center', emission=0.34 if not night else 0.28, mottle_scale=5.0, bump=0.05),
        stem=C.mat_of('grass_dark', name='hero_flower_stem', emission=0.13 if not night else 0.12, mottle_scale=3.4, bump=0.05),
        leaf=C.mat_of('leaf_mid', name='hero_flower_leaf', emission=0.14 if not night else 0.12, mottle_scale=3.2, bump=0.05),
    )
    C.make_mushroom('hero_mush_L', (-2.15, -0.15, 0.28), 0.70, 0.52, mm_mush, rng, tilt=(0.06, -0.10), n_spots=7)
    C.make_mushroom('hero_mush_R', (2.18, -0.10, 0.28), 0.56, 0.42, mm_mush, rng, tilt=(-0.05, 0.12), n_spots=6)
    for i, (fx, fy, fz, fs) in enumerate(((-2.45, -0.62, 0.30, 0.15), (-1.05, -0.88, 0.27, 0.13), (1.55, -0.86, 0.27, 0.14), (2.45, -0.55, 0.30, 0.15), (0.72, -0.92, 0.25, 0.12))):
        C.make_flower('hero_fl_%d' % i, (fx, fy, fz), rng.uniform(0.20, 0.30), fs, mm_flower, rng, tilt_x=rng.uniform(-0.20, 0.20), tilt_y=rng.uniform(-0.25, 0.25), petals=5)

    # 5b) foreground grass bank to fill bottom of the 13:15 frame
    if not night:
        fg_a = C.mat_of('grass_mid', name='hero_fg_a', emission=0.16, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=28.0)
        fg_b = C.mat_of('grass_light', name='hero_fg_b', emission=0.17, mottle_scale=1.7, edge_fac=0.42, edge_blend=0.32, bump=0.10, bump_scale=28.0)
        fg_c = C.mat_of('grass_dark', name='hero_fg_c', emission=0.14, mottle_scale=1.5, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=28.0)
    else:
        fg_a = C.mat_of('grass_mid', name='hero_fg_a', emission=0.20, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=28.0)
        fg_b = C.mat_of('grass_light', name='hero_fg_b', emission=0.20, mottle_scale=1.7, edge_fac=0.42, edge_blend=0.32, bump=0.10, bump_scale=28.0)
        fg_c = C.mat_of('grass_dark', name='hero_fg_c', emission=0.20, mottle_scale=1.5, edge_fac=0.42, edge_blend=0.34, bump=0.10, bump_scale=28.0)
    C.ellipsoid('hero_fg_mid', (0.0, -0.55, -1.02), (4.6, 1.7, 1.00), fg_a, wobble=0.07, seed=11.2, subsurf=1, segs=44, rings=22)
    C.ellipsoid('hero_fg_L', (-2.95, -0.35, -0.72), (1.75, 1.25, 0.78), fg_c, wobble=0.08, seed=12.6, subsurf=1, segs=36, rings=18)
    C.ellipsoid('hero_fg_R', (2.95, -0.35, -0.72), (1.75, 1.25, 0.78), fg_b, wobble=0.08, seed=13.9, subsurf=1, segs=36, rings=18)
    # front grass tufts + tiny flowers on the bank
    for i, (gx, gy, gz) in enumerate(((-1.95, -1.05, -0.16), (-1.35, -1.25, -0.20), (1.55, -1.20, -0.18), (2.25, -1.00, -0.14), (0.20, -1.35, -0.22))):
        C.make_flower('hero_fg_fl_%d' % i, (gx, gy, gz), rng.uniform(0.20, 0.28), rng.uniform(0.11, 0.15), mm_flower, rng, tilt_x=rng.uniform(-0.25, 0.25), tilt_y=rng.uniform(-0.3, 0.3), petals=5)
    # a couple of leafy tufts at front corners
    if not night:
        tuft_m = C.mat_of('leaf_mid', name='hero_tuft', emission=0.15, mottle_scale=3.0, edge_fac=0.42, bump=0.05)
        tuft_d = C.mat_of('leaf_dark', name='hero_tuft_d', emission=0.12, mottle_scale=3.0, bump=0.05)
    else:
        tuft_m = C.mat_of('leaf_mid', name='hero_tuft', emission=0.12, mottle_scale=3.0, edge_fac=0.42, bump=0.05)
        tuft_d = C.mat_of('leaf_dark', name='hero_tuft_d', emission=0.11, mottle_scale=3.0, bump=0.05)
    for i, (bx, by, bz, ang) in enumerate(((-2.55, -1.15, -0.12, 0.7), (-2.35, -1.20, -0.15, 0.35), (2.55, -1.15, -0.12, -0.7), (2.35, -1.20, -0.15, -0.35), (0.62, -1.42, -0.20, 0.15))):
        for k in range(3):
            a = ang + (k - 1) * 0.38
            tip = (bx + math.sin(a) * 0.62, by - 0.02, bz + 0.42 + 0.10 * (k % 2))
            C.ribbon('hero_tuft_%d_%d' % (i, k), [(bx, by, bz), ((bx + tip[0]) / 2, by, bz + 0.24), tip], [0.09, 0.065, 0.015], tuft_m if k % 2 else tuft_d, side_hint=(0.0, -1.0, 0.0))

    # 6) night extra fireflies near foreground corners (in addition to fox scene ones)
    if night:
        ff_m = C.emission_mat('hero_ff', '#FFE08A', 2.8)
        for i, (u, v, r) in enumerate(((0.10, 0.36, 0.0090), (0.16, 0.24, 0.0068), (0.86, 0.40, 0.0086), (0.90, 0.27, 0.0062), (0.26, 0.50, 0.0058), (0.74, 0.52, 0.0062))):
            C.make_firefly('hero_ff_%d' % i, tuple(C.frame_point(fr, u, v, frac=-1.4)), fr['ortho'] * r, ff_m)

    bpy.context.view_layer.update()
    return fr

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--res', default='1040x1200')
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--no-blend', action='store_true')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    os.makedirs(WORK, exist_ok=True); os.makedirs(FINAL, exist_ok=True); os.makedirs(BLEND, exist_ok=True)
    w, h = [int(x) for x in args.res.lower().split('x')]
    timings = {}
    for tm in [x.strip() for x in args.times.split(',') if x.strip()]:
        night = (tm == 'night')
        t0 = time.time()
        C.configure_render(max(w, h), args.samples, threads=8)
        fr = build_hero(night)
        sc = bpy.context.scene
        sc.render.resolution_x = w; sc.render.resolution_y = h
        sc.render.film_transparent = False
        sc.render.image_settings.color_mode = 'RGBA'
        if args.preview:
            raw = os.path.join(WORK, 'preview', 'hero_home_%s_raw.png' % tm)
        else:
            raw = os.path.join(WORK, 'hero_home_%s_raw.png' % tm)
        os.makedirs(os.path.dirname(raw), exist_ok=True)
        sc.render.filepath = raw
        bpy.ops.render.render(write_still=True)
        render_s = time.time() - t0
        if not args.preview and not args.no_blend:
            bp = os.path.join(BLEND, 'g2_hero_home_%s.blend' % tm)
            bpy.ops.wm.save_as_mainfile(filepath=bp)
        print('HERO_RENDER %s %.2fs -> %s' % (tm, render_s, raw))
        timings[tm] = {'render': round(render_s, 2), 'raw': raw, 'w': w, 'h': h}
    if not args.preview:
        tp = os.path.join(WORK, 'timings_render.json')
        old = {}
        if os.path.exists(tp):
            try: old = json.load(open(tp))
            except Exception: pass
        old.update(timings); json.dump(old, open(tp, 'w'), indent=1)
    print('DONE')

if __name__ == '__main__':
    main()
