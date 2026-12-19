# -*- coding: utf-8 -*-
"""Clay 9x9 gomoku board with 21-stone mid-game (same position as B/E1 gomoku) for three-sets.
Opens existing a_clay_gomoku_icon_{day,night}.blend (keeps clay rim/face/grid/ornaments/lights/camera),
removes old 5-in-row stones, adds 21 clay stones + highlights + berry last-move at (7,4).
Run: blender.exe -b a_clay_gomoku_icon_day.blend --python clay_gomoku_board.py -- day <out.png>
"""
import sys, os, math, bpy
from mathutils import Matrix, Euler, Vector
ROOT = r'C:/Users/26876/Desktop/游戏平台'
sys.path.insert(0, os.path.join(ROOT, 'assets-src/blender/blender'))
import style_a_clay as A
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
time = argv[0]
out = argv[1]
night = (time == 'night')
def M(name, hexcol, **kw):
    return A.make_mat(name, hexcol, **kw)
if night:
    m_black = M('GS_obsidian', '#15122A', rough=0.18, coat=0.78, coat_rough=0.04, sss=0.0, grain=0.06, bump=0.08, spec=0.68)
    m_white = M('GS_moonstone', '#F5F0FF', rough=0.20, coat=0.55, coat_rough=0.05, sss=0.28, sss_scale=0.12, sss_radius=(1.0, 0.82, 1.0), grain=0.045, bump=0.10, spec=0.6, emission='#DCD4FF', emission_strength=0.22)
    m_berry = M('GS_berry', '#F194A6', rough=0.34, coat=0.40, sss=0.18, sss_scale=0.08, grain=0.07, bump=0.14, emission='#F194A6', emission_strength=1.25)
    m_hi = M('GS_hi', '#FFF9EE', rough=0.32, sss=0.0, grain=0.0, bump=0.0, emission='#FFF3DC', emission_strength=1.9)
    m_ring = M('GS_ring', '#F2B854', rough=0.40, metallic=0.10, coat=0.2, sss=0.0, grain=0.08, bump=0.18, bump_freq=6.0, emission='#FFB840', emission_strength=0.60)
else:
    m_black = M('GS_ink', '#2B2420', rough=0.30, coat=0.55, coat_rough=0.06, sss=0.03, grain=0.06, bump=0.10, spec=0.56)
    m_white = M('GS_pearl', '#FFF5E2', rough=0.33, coat=0.38, coat_rough=0.07, sss=0.18, sss_scale=0.09, sss_radius=(1.0, 0.7, 0.5), grain=0.05, bump=0.11, spec=0.52)
    m_berry = M('GS_berry', '#B93B52', rough=0.42, coat=0.38, coat_rough=0.07, sss=0.16, sss_scale=0.08, grain=0.08, bump=0.15, spec=0.5)
    m_hi = M('GS_hi', '#FFF9EE', rough=0.30, sss=0.0, grain=0.0, bump=0.0, emission='#FFF3DC', emission_strength=1.0)
    m_ring = M('GS_ring', '#CF9A44', rough=0.54, sss=0.10, sss_scale=0.07, grain=0.11, bump=0.28, bump_freq=5.0)
# remove old stones / markers / sparkles
for ob in list(bpy.data.objects):
    n = ob.name
    if n.startswith(('gomoku_stone', 'gomoku_hi', 'gomoku_speck', 'gomoku_lastmove', 'gomoku_last_star')):
        bpy.data.objects.remove(ob, do_unlink=True)
P_board = Matrix.Translation((0.0, 0.0, 1.16)) @ Euler((math.radians(-6.0), math.radians(1.5), math.radians(-2.2)), 'XYZ').to_matrix().to_4x4()
BLACK = [(2, 2), (3, 3), (4, 4), (2, 4), (3, 4), (4, 3), (6, 4), (4, 6), (1, 5), (5, 5), (7, 4)]
WHITE = [(3, 2), (4, 2), (2, 3), (5, 3), (5, 4), (3, 5), (4, 5), (6, 3), (6, 5), (2, 5)]
S = 0.94
step = 2 * S / 8.0
stone_y = -0.306
stone_r = (0.108, 0.105, 0.108)
def gp(col, row):
    return (-S + col * step, -S + row * step)
def add_stone(tag, col, row, kind, idx):
    sx, sz = gp(col, row)
    mat = m_black if kind == 'black' else m_white
    A.ellipsoid('gs_%s_%d' % (kind, idx), (sx, stone_y, sz), stone_r, mat, parent=P_board, seg=32, rings=20, lump=(0.0045, 15.0, 600 + idx))
    hx, hz = sx - 0.036, sz + 0.047
    hy = stone_y - stone_r[1] * math.sqrt(max(0.0, 1.0 - (0.036 / stone_r[0]) ** 2 - (0.047 / stone_r[2]) ** 2))
    A.ellipsoid('gs_hi_%s_%d' % (kind, idx), (hx, hy - 0.002, hz), (0.020, 0.011, 0.020), m_hi, parent=P_board, seg=14, rings=8)
i = 0
for c, r in WHITE:
    add_stone('w', c, r, 'white', i); i += 1
i = 0
for c, r in BLACK:
    add_stone('b', c, r, 'black', i); i += 1
# last move marker on black (7,4)
lx, lz = gp(7, 4)
ly = stone_y - stone_r[1]
A.ellipsoid('gs_lastmove', (lx, ly - 0.010, lz), (0.050, 0.036, 0.050), m_berry, parent=P_board, seg=24, rings=14, lump=(0.004, 14.0, 620.0))
A.ellipsoid('gs_lastmove_hi', (lx - 0.016, ly - 0.043, lz + 0.018), (0.015, 0.009, 0.015), m_hi, parent=P_board, seg=12, rings=8)
ring = [Vector((lx + 0.070 * math.cos(a), ly - 0.022, lz + 0.070 * math.sin(a))) for a in [2 * math.pi * k / 28 for k in range(28)]]
A.tube('gs_lastmove_ring', ring, 0.0105, m_ring, parent=P_board, seg=8, closed=True)
sc = bpy.context.scene
sc.render.resolution_x = 1024
sc.render.resolution_y = 1024
sc.render.resolution_percentage = 100
try:
    sc.cycles.samples = 48
except Exception:
    pass
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('CLAY_BOARD_DONE', out)
