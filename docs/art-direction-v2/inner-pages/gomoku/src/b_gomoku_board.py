# -*- coding: utf-8 -*-
"""B papercraft 9x9 gomoku board for inner-page mockup (day/night).
Reuses style_b_paper.py helpers/materials (same palette, paper shader, Cycles CPU + OIDN).
Run: blender.exe -b --factory-startup --python b_gomoku_board.py -- day|night <out.png> [samples]
"""
import sys, os, random, math
ROOT = r'C:/Users/26876/Desktop/游戏平台'
sys.path.insert(0, os.path.join(ROOT, 'assets-src/blender/blender'))
import style_b_paper as B
import bpy

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
time = argv[0] if len(argv) > 0 else 'day'
out = argv[1] if len(argv) > 1 else os.path.join(ROOT, 'docs/art-direction-v2/inner-pages/gomoku/_gen/b-board', 'b-board-%s.png' % time)
samples = int(argv[2]) if len(argv) > 2 else 56
B.TIME = time
B.reset_scene()
TILT = 55.0; YAW = -5.0
BM = B.R(0, 0, B.rad(YAW)) @ B.R(B.rad(TILT), 0, 0)
rnd = random.Random(B.SEED + 404)

board_top = B.cpaper('gomoku_board', 'board', rough=0.88, bump=0.27, grain=44, mottle=0.055, sheen=0.14)
edge = B.cpaper('gomoku_edge', 'board_edge', rough=0.90, bump=0.24, grain=60, mottle=0.06)
back_top = B.cpaper('gomoku_back', 'board_back', rough=0.86, bump=0.26, grain=46, mottle=0.085)
back_side = B.cpaper('gomoku_back_side', 'board_back_side', rough=0.88, bump=0.24, grain=56, mottle=0.07)
if time == 'night':
    line_m = B.paper('gomoku_line', B.c('line'), rough=0.55, bump=0.14, grain=62, mottle=0.05, sheen=0.06, emission_hex='#FFD07A', emission_strength=0.26, metallic=0.45, coat=0.25)
    frame_m = B.paper('gomoku_frame', B.c('frame'), rough=0.55, bump=0.14, grain=62, mottle=0.05, sheen=0.06, emission_hex='#FFD07A', emission_strength=0.30, metallic=0.45, coat=0.25)
    black_m = B.paper('gomoku_ink_stone', B.c('ink_stone'), rough=0.13, bump=0.045, grain=110, mottle=0.035, spec=0.7, sheen=0.0, coat=0.5)
    pearl_m = B.paper('gomoku_pearl', B.c('pearl'), rough=0.36, bump=0.12, grain=70, mottle=0.045, spec=0.5, sheen=0.25, coat=0.2, emission_hex='#FFE3AE', emission_strength=0.15)
    seat_black = B.paper('gomoku_seat_b', '#B58A45', rough=0.62, bump=0.12, grain=64, mottle=0.05, metallic=0.3, coat=0.15, emission_hex='#C99A4E', emission_strength=0.12)
    seat_white = B.paper('gomoku_seat_w', '#A9803E', rough=0.62, bump=0.12, grain=64, mottle=0.05, metallic=0.3, coat=0.15, emission_hex='#C99A4E', emission_strength=0.10)
else:
    line_m = B.paper('gomoku_line', B.c('line'), rough=0.74, bump=0.16, grain=60, mottle=0.055, sheen=0.08)
    frame_m = B.paper('gomoku_frame', B.c('frame'), rough=0.74, bump=0.16, grain=60, mottle=0.055, sheen=0.08)
    black_m = B.paper('gomoku_ink_stone', B.c('ink_stone'), rough=0.27, bump=0.05, grain=110, mottle=0.035, spec=0.65, sheen=0.0, coat=0.32)
    pearl_m = B.paper('gomoku_pearl', B.c('pearl'), rough=0.68, bump=0.18, grain=66, mottle=0.05, spec=0.30, sheen=0.16)
    seat_black = None
    seat_white = B.paper('gomoku_seat_w', '#C38A2E', rough=0.74, bump=0.16, grain=62, mottle=0.05)

# backing + board
B.rounded_prism('gomoku_backing', 1.76, 1.76, 0.40, z_top=-0.088, z_bot=-0.215, mats=[back_top, back_side, back_side], top_mat=0, side_mat=1, bottom_mat=2, xf=BM @ B.T(0.05, -0.04, 0) @ B.R(0, 0, B.rad(3.8)), seg=8)
B.rounded_prism('gomoku_board', 1.64, 1.64, 0.33, z_top=0.0, z_bot=-0.17, mats=[board_top, edge, edge], top_mat=0, side_mat=1, bottom_mat=2, xf=BM, seg=8)
B.rounded_ring('gomoku_hairline', 1.56, 1.56, 0.295, 1.532, 1.532, 0.282, z=0.006, thick=0.012, mat=frame_m, xf=BM, seg=8)
B.rounded_ring('gomoku_frame', 1.50, 1.50, 0.27, 1.438, 1.438, 0.235, z=0.012, thick=0.016, mat=frame_m, xf=BM, seg=8)

# 9x9 grid
SP = 0.312; N = 9; half = SP * (N - 1) / 2.0
for i in range(N):
    p = -half + SP * i
    rz = rnd.uniform(-0.004, 0.004)
    B.box('grid_v_%d' % i, line_m, center=(p + rnd.uniform(-0.003, 0.003), 0.0, 0.008), size=(0.050, 2.60, 0.016), rot=(0, 0, rz), xf=BM)
    B.box('grid_h_%d' % i, line_m, center=(0.0, p + rnd.uniform(-0.003, 0.003), 0.005), size=(2.60, 0.050, 0.016), rot=(0, 0, rz), xf=BM)
for k, (sx, sy) in enumerate([(0, 0), (2, 2), (2, -2), (-2, 2), (-2, -2)]):
    B.disc('star_%d' % k, line_m, (sx * SP, sy * SP, 0.004), (0, 0, 1), radius=0.050, thick=0.016, sides=14, xf=BM)

def gp(col, row): return ((col - 4) * SP, (row - 4) * SP)
# mid-game position (no five-in-row); black to move last at (7,4)
BLACK = [(2, 2), (3, 3), (4, 4), (2, 4), (3, 4), (4, 3), (6, 4), (4, 6), (1, 5), (5, 5), (7, 4)]
WHITE = [(3, 2), (4, 2), (2, 3), (5, 3), (5, 4), (3, 5), (4, 5), (6, 3), (6, 5), (2, 5)]
for i, (c_, r_) in enumerate(BLACK):
    x, y = gp(c_, r_)
    if time == 'night': B.disc('stone_seat_b_%d' % i, seat_black, (x, y, 0.002), (0, 0, 1), radius=0.156, thick=0.012, sides=18, xf=BM)
    B.make_gomoku_stone('stone_b_%d' % i, black_m, x, y, seed=800 + i, xf=BM)
for i, (c_, r_) in enumerate(WHITE):
    x, y = gp(c_, r_)
    if time == 'day': B.disc('stone_seat_w_%d' % i, seat_white, (x, y, 0.002), (0, 0, 1), radius=0.148, thick=0.012, sides=18, xf=BM)
    B.make_gomoku_stone('stone_w_%d' % i, pearl_m, x, y, seed=850 + i, xf=BM)
lx, ly = gp(7, 4)
if time == 'night':
    dot_m = B.paper('gomoku_dot', '#FF5C76', rough=0.34, bump=0.06, grain=80, mottle=0.03, spec=0.5, coat=0.2, emission_hex='#FF5C76', emission_strength=1.3)
else:
    dot_m = B.paper('gomoku_dot', B.c('dot_red'), rough=0.40, bump=0.08, grain=80, mottle=0.04, spec=0.5, coat=0.22)
B.blob('gomoku_last_dot', dot_m, center=(lx, ly, 0.121), radii=(0.060, 0.060, 0.036), subdiv=2, jitter=0.02, seed=5, xf=BM, fit=False)

# camera/light/render (based on build_gomoku_icon)
B.setup_camera(az_deg=0.0, el_deg=24.0, fit=0.86, target=(0.0, 0.0, 0.0))
if time == 'day':
    B.setup_world((1.0, 0.94, 0.86), 0.42)
    B.setup_render(samples=samples, threads=10, exposure=-0.12)
    B.add_area('key', (4.6, -6.6, 8.4), (0.0, 0.0, 0.0), 1280, (1.0, 0.92, 0.82), 6.5)
    B.add_area('fill', (-6.4, -5.6, 3.6), (0.0, 0.0, 0.0), 420, (1.0, 0.96, 0.90), 7.5)
    B.add_area('rim', (1.2, 6.0, 7.2), (0.0, 0.0, 0.2), 560, (1.0, 0.85, 0.64), 5.0)
else:
    B.setup_world((0.30, 0.35, 0.72), 0.24)
    B.setup_render(samples=samples, threads=10, exposure=0.20)
    B.add_area('moon_key', (-5.2, -6.2, 8.8), (0.0, 0.0, 0.0), 1900, (0.56, 0.68, 1.0), 6.5)
    B.add_area('cool_fill', (6.0, -5.6, 3.8), (0.0, 0.0, 0.0), 480, (0.58, 0.62, 0.96), 7.5)
    B.add_area('warm_rim', (4.4, 5.0, 6.2), (0.0, 0.0, 0.2), 1100, (1.0, 0.74, 0.46), 5.0)
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print('DONE', out)
