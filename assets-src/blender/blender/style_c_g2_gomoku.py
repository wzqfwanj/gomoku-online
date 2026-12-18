#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch2 C: gomoku board plates (opaque, top-down blank tray) + stone sprites (256 RGBA).
Run:
  /opt/blender-4.5.17/blender -b --factory-startup --python style_c_g2_gomoku.py -- --what board,stones --times day,night --samples 56
Outputs raw: work/g2_gomoku/{board,stone_black,stone_white}_{day,night}_raw.png
Blends: out/blend/g2_gomoku_{board,stone_black,stone_white}_{day,night}.blend
Post/overlay handled by g2_gomoku_post.py (venv python).
"""
import sys, os, time, json, math, random, argparse
sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C
import bpy
from mathutils import Vector

ROOT = '/root/game-art'
WORK = os.path.join(ROOT, 'work/g2_gomoku')
BLEND = os.path.join(ROOT, 'out/blend')
SEED = 20261218

def reset(night):
    C.purge_scene()
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    C.RNG = None

def top_camera(ortho):
    cam_d = bpy.data.cameras.new('GG_Cam')
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = ortho
    cam_d.clip_start = 0.1
    cam_d.clip_end = 100.0
    cam = bpy.data.objects.new('GG_Cam', cam_d)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (0.0, 0.0, 20.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.scene.camera = cam
    return cam

def wc(name, hexc, dk=0.82, ltv=0.55, **kw):
    return C.wc_mat(name, *C.auto_tri(hexc, dk=dk, ltv=ltv), **kw)

def build_board(night):
    reset(night)
    rng = random.Random(SEED + 701)
    C.configure_render(1024, 56, threads=8)
    top_camera(10.0)
    # lights (top-down)
    if not night:
        C.set_world('#FFF4E6', 0.46)
        C.area_light('gg_key', (-3.8, 4.2, 9.5), (0.0, 0.0, 0.0), 520, '#FFF1DE', size=8.5)
        C.area_light('gg_fill', (4.6, -3.6, 8.5), (0.0, 0.0, 0.0), 190, '#FFF8EE', size=8.5)
        C.area_light('gg_rim', (0.0, 5.0, 7.0), (0.0, 0.0, 0.0), 110, '#FFE8C4', size=7.0)
    else:
        C.set_world('#403C80', 0.84)
        C.area_light('gg_key', (-3.8, 4.2, 9.5), (0.0, 0.0, 0.0), 680, '#BCCBFF', size=8.5)
        C.area_light('gg_fill', (4.6, -3.6, 8.5), (0.0, 0.0, 0.0), 300, '#B5A0FF', size=8.5)
        C.area_light('gg_rim', (0.0, 5.0, 7.0), (0.0, 0.0, 0.0), 160, '#F6C77A', size=7.0)
    if not night:
        wood = wc('gg_wood', '#D6A05F', dk=0.78, ltv=0.52, rough=0.90, spec=0.08, mottle_scale=1.8, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.38, point_fac=0.20, bump=0.10, bump_scale=26.0, emission=0.18, grain=0.20)
        wood_d = wc('gg_wood_d', '#B97B42', dk=0.80, ltv=0.52, rough=0.92, spec=0.06, mottle_scale=2.0, edge_fac=0.42, bump=0.10, bump_scale=24.0, emission=0.15, grain=0.22)
        paper = wc('gg_paper', '#F9EED6', dk=0.86, ltv=0.56, rough=0.94, spec=0.05, mottle_scale=1.25, mottle_detail=4.2, edge_fac=0.30, edge_blend=0.42, point_fac=0.0, bump=0.055, bump_scale=36.0, emission=0.21, grain=0.10)
        leaf = wc('gg_leaf', '#5F9C6E', dk=0.76, ltv=0.52, rough=0.93, spec=0.05, mottle_scale=2.4, edge_fac=0.42, bump=0.06, emission=0.20, grain=0.18)
        leaf2 = wc('gg_leaf2', '#84B77F', dk=0.78, ltv=0.54, rough=0.93, spec=0.05, mottle_scale=2.4, edge_fac=0.42, bump=0.06, emission=0.21, grain=0.18)
        berry = wc('gg_berry', '#C9483F', dk=0.76, ltv=0.55, rough=0.80, spec=0.12, mottle_scale=3.2, edge_fac=0.48, bump=0.05, emission=0.22, grain=0.14)
        honey = wc('gg_honey', '#E2A93B', dk=0.78, ltv=0.55, rough=0.80, spec=0.12, mottle_scale=3.2, edge_fac=0.46, bump=0.05, emission=0.24, grain=0.14)
        dot = wc('gg_dot', '#6E452B', dk=0.82, ltv=0.52, rough=0.90, spec=0.06, emission=0.16, mottle_scale=4.0, bump=0.03)
    else:
        wood = wc('gg_wood', '#3B396A', dk=0.76, ltv=0.52, rough=0.88, spec=0.10, mottle_scale=1.8, mottle_detail=4.0, edge_fac=0.42, edge_blend=0.38, point_fac=0.20, bump=0.10, bump_scale=26.0, emission=0.22, grain=0.20)
        wood_d = wc('gg_wood_d', '#2A2854', dk=0.78, ltv=0.50, rough=0.92, spec=0.06, mottle_scale=2.0, edge_fac=0.42, bump=0.10, bump_scale=24.0, emission=0.20, grain=0.22)
        paper = wc('gg_paper', '#222B5C', dk=0.78, ltv=0.54, rough=0.92, spec=0.06, mottle_scale=1.25, mottle_detail=4.2, edge_fac=0.36, edge_blend=0.42, point_fac=0.0, bump=0.055, bump_scale=36.0, emission=0.26, grain=0.10)
        leaf = wc('gg_leaf', '#2B4C5E', dk=0.78, ltv=0.52, rough=0.93, spec=0.05, mottle_scale=2.4, edge_fac=0.42, bump=0.06, emission=0.26, grain=0.18)
        leaf2 = wc('gg_leaf2', '#3E7072', dk=0.78, ltv=0.52, rough=0.93, spec=0.05, mottle_scale=2.4, edge_fac=0.42, bump=0.06, emission=0.28, grain=0.18)
        berry = wc('gg_berry', '#C9647A', dk=0.78, ltv=0.55, rough=0.80, spec=0.12, mottle_scale=3.2, edge_fac=0.48, bump=0.05, emission=0.42, grain=0.14)
        honey = wc('gg_honey', '#F0C06A', dk=0.78, ltv=0.55, rough=0.80, spec=0.12, mottle_scale=3.2, edge_fac=0.46, bump=0.05, emission=0.52, grain=0.14)
        dot = wc('gg_dot', '#F0CE8A', dk=0.82, ltv=0.52, rough=0.88, spec=0.08, emission=0.55, mottle_scale=4.0, bump=0.03)

    # outer tray (wood) + inset paper/indigo top; both cover full 10x10 frame
    C.make_slab('gg_tray', 10.7, 10.7, 0.70, 0.85, wood, wood_d, loc=(0.0, 0.0, -0.36), bevel=0.09, bevel_segs=4, n=18, wobble=0.010, rng=rng)
    C.make_slab('gg_top', 9.72, 9.72, 0.12, 0.46, paper, wood_d, loc=(0.0, 0.0, -0.06), bevel=0.045, bevel_segs=3, n=16, wobble=0.006, rng=rng)
    ZT = 0.0

    # corner sprigs in the outer margin (kept inside corners, away from grid at +-4.35)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx, by = sx * 4.62, sy * 4.62
            for k in range(4):
                ang = (-2.35 if sx > 0 else -0.78) + sy * 0.22 + k * 0.42
                if sx < 0:
                    ang = math.pi + (0.88 - k * 0.42) - sy * 0.22
                length = 0.34 + 0.08 * (k % 2)
                mx = bx + math.cos(ang) * length * 0.55
                my = by + math.sin(ang) * length * 0.55
                ex = bx + math.cos(ang) * length
                ey = by + math.sin(ang) * length
                C.ribbon('gg_sprig_%d%d_%d' % (sx, sy, k), [(bx, by, ZT + 0.012), (mx + 0.02 * math.sin(k * 2.1), my, ZT + 0.040), (ex, ey, ZT + 0.018)], [0.055, 0.10, 0.018], leaf if k % 2 else leaf2, side_hint=(0.0, 0.0, 1.0))
            for k, (dx, dy) in enumerate(((0.10, -0.10), (0.24, 0.06), (-0.06, -0.26))):
                C.ellipsoid('gg_berry_%d%d_%d' % (sx, sy, k), (bx - sx * (0.20 + dx), by - sy * (0.20 + dy), ZT + 0.07), (0.075, 0.075, 0.060), berry if k != 1 else honey, wobble=0.05, seed=rng.uniform(0, 20), segs=18, rings=10)
    # tiny margin dots along the edges (outside grid): 4 sides x 3
    for side in range(4):
        for k in range(3):
            t = -1.9 + k * 1.9
            if side == 0: p = (t, 4.61)
            elif side == 1: p = (t, -4.61)
            elif side == 2: p = (4.61, t)
            else: p = (-4.61, t)
            C.ellipsoid('gg_dot_%d_%d' % (side, k), (p[0], p[1], ZT + 0.03), (0.035, 0.035, 0.022), honey if (k + side) % 2 else berry, segs=14, rings=8)

    bpy.context.view_layer.update()

def build_stone(night, color):
    reset(night)
    rng = random.Random(SEED + 811 + (0 if color == 'black' else 50))
    C.configure_render(256, 72, threads=8)
    sc = bpy.context.scene
    top_camera(1.0)
    if not night:
        C.set_world('#FFF4E6', 0.46)
        C.area_light('st_key', (-1.25, 1.25, 3.2), (0.0, 0.0, 0.0), 62, '#FFF1DE', size=2.4)
        C.area_light('st_fill', (1.2, -0.9, 2.2), (0.0, 0.0, 0.0), 18, '#FFF8EE', size=2.6)
        C.area_light('st_rim', (0.0, 1.4, 2.0), (0.0, 0.0, 0.0), 16, '#FFE8C4', size=2.0)
    else:
        C.set_world('#403C80', 0.84)
        C.area_light('st_key', (-1.25, 1.25, 3.2), (0.0, 0.0, 0.0), 78, '#BCCBFF', size=2.4)
        C.area_light('st_fill', (1.2, -0.9, 2.2), (0.0, 0.0, 0.0), 22, '#B5A0FF', size=2.6)
        C.area_light('st_rim', (0.0, 1.4, 2.0), (0.0, 0.0, 0.0), 22, '#F6C77A', size=2.0)

    R = 0.43  # stone radius -> diameter 86% of 1.0 frame
    if color == 'black':
        base, dk, lt, ed = ('#2F4A40', '#182F29', '#6E927B', '#10231F') if not night else ('#263C48', '#162833', '#86A3A8', '#0F1C24')
        em = 0.06 if not night else 0.10
        stone_m = C.wc_mat('st_stone', *C.auto_tri(base, dk=0.72, ltv=0.55), rough=0.42, spec=0.42, mottle_scale=3.4, mottle_detail=4.0, edge_fac=0.55, edge_blend=0.35, point_fac=0.25, bump=0.035, bump_scale=14.0, emission=em, grain=0.10)
    else:
        base, dk, lt, ed = ('#FFF4E0', '#E2CDA6', '#FFFFFF', '#C8B084') if not night else ('#EFE6DC', '#B8A88E', '#FFF8EC', '#D8C6A0')
        em = 0.13 if not night else 0.10
        stone_m = C.wc_mat('st_stone', *C.auto_tri(base, dk=0.88, ltv=0.58), rough=0.34, spec=0.34, mottle_scale=3.0, mottle_detail=4.0, edge_fac=0.50, edge_blend=0.36, point_fac=0.22, bump=0.030, bump_scale=14.0, emission=em, grain=0.08)
    # soft contact shadow (flattened, within 90% diameter)
    sh_m = wc('st_shadow', '#3A2A24' if not night else '#12142E', dk=0.7, ltv=0.5, rough=0.95, spec=0.02, mottle_scale=2.0, edge_fac=0.4, bump=0.02, emission=0.04 if not night else 0.06, grain=0.1)
    C.ellipsoid('st_shadow', (0.0, 0.0, -0.26), (0.445, 0.445, 0.075), sh_m, wobble=0.02, seed=3.1, segs=48, rings=20)
    # stone disc: slightly domed lens
    C.ellipsoid('st_stone', (0.0, 0.0, 0.0), (R, R, 0.27), stone_m, wobble=0.012, seed=rng.uniform(0, 20), segs=64, rings=32, subsurf=1)
    # subtle rim ring (gold at night, warm at day for white; sage for black)
    if night or color == 'white':
        ring_m = wc('st_ring', '#F2D08C' if night else '#E9C98F', dk=0.78, ltv=0.55, rough=0.55, spec=0.30, mottle_scale=4.0, edge_fac=0.4, bump=0.03, emission=0.55 if night else 0.30, grain=0.10)
        pts = []
        rr = R * 0.985
        for k in range(72):
            a = 2 * math.pi * k / 72
            pts.append((rr * math.cos(a), rr * math.sin(a), 0.020))
        C.curve_obj('st_ring', pts, 0.013, ring_m, cyclic=True, resolution=2)
    bpy.context.view_layer.update()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--what', default='board,stones')
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--samples', type=int, default=0)
    ap.add_argument('--preview', action='store_true')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    os.makedirs(WORK, exist_ok=True); os.makedirs(BLEND, exist_ok=True)
    whats = [x.strip() for x in a.what.split(',') if x.strip()]
    times = [x.strip() for x in a.times.split(',') if x.strip()]
    for tm in times:
        night = (tm == 'night')
        if 'board' in whats:
            t0 = time.time(); build_board(night)
            sc = bpy.context.scene
            if a.samples: sc.cycles.samples = a.samples
            scale = 0.5 if a.preview else 1.0
            sc.render.resolution_x = int(1024 * scale); sc.render.resolution_y = int(1024 * scale)
            sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGBA'
            raw = os.path.join(WORK, 'preview' if a.preview else '', 'board_%s_raw%s.png' % (tm, '_preview' if a.preview else ''))
            sc.render.filepath = raw; bpy.ops.render.render(write_still=True)
            if not a.preview:
                bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, 'g2_gomoku_board_%s.blend' % tm))
            print('GG_RENDER board %s %.2fs -> %s' % (tm, time.time() - t0, raw))
        if 'stones' in whats:
            for color in ('black', 'white'):
                t0 = time.time(); build_stone(night, color)
                sc = bpy.context.scene
                if a.samples: sc.cycles.samples = a.samples
                scale = 0.5 if a.preview else 1.0
                sc.render.resolution_x = int(256 * scale); sc.render.resolution_y = int(256 * scale)
                sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
                raw = os.path.join(WORK, 'preview' if a.preview else '', 'stone_%s_%s_raw%s.png' % (color, tm, '_preview' if a.preview else ''))
                sc.render.filepath = raw; bpy.ops.render.render(write_still=True)
                if not a.preview:
                    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, 'g2_gomoku_stone_%s_%s.blend' % (color, tm)))
                print('GG_RENDER stone_%s %s %.2fs -> %s' % (color, tm, time.time() - t0, raw))
    print('GG_DONE')

if __name__ == '__main__':
    main()
