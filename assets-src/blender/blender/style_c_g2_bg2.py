#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 Batch3 E1 - C watercolor 3D backgrounds, 1600x1000 opaque, day/night, same framing.
  bg_llk      : garden / fruit path (pale cream paper + sage meadow, daisies, fruit trees, mushrooms, puddle, butterflies; night = indigo + crescent + fireflies)
  bg_monopoly : forest market (honey paper, little cabin, striped stall, gold coins, lanterns, crates, mushrooms; night = purple-blue + warm lanterns)
Run (remote):
  /opt/blender-4.5.17/blender -b --factory-startup --python blender/style_c_g2_bg2.py -- --which llk,monopoly --times day,night --res 1600x1000 --samples 64
  preview: add --preview --res 800x500 --samples 24
Post (numpy/PIL) runs automatically via /home/ai_infra/venv/bin/python.
"""
import sys, os, time, json, math, random, argparse, subprocess

ROOT = '/root/game-art'
WORK = os.path.join(ROOT, 'work/g2_b3_bg2')
FINAL = os.path.join(ROOT, 'out/final/c_watercolor/backgrounds')
SIZES = os.path.join(ROOT, 'out/final/c_watercolor/sizes/backgrounds')
BLEND = os.path.join(ROOT, 'out/blend')
SCRIPT = os.path.abspath(__file__)
SEED = 20261218
VENV_PY = '/home/ai_infra/venv/bin/python'

# ============================================================================
#  POST (pure numpy + PIL; runs under venv python, no bpy)
# ============================================================================
POST_CFG = {
    'llk':      dict(tooth=0.032, wash=0.036, sat=1.05, bloom=0.82, dry=0.020),
    'monopoly': dict(tooth=0.034, wash=0.038, sat=1.06, bloom=0.95, dry=0.020),
}
_LUMW = None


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


def _merge_json(path, upd):
    old = {}
    if os.path.exists(path):
        try:
            old = json.load(open(path))
        except Exception:
            old = {}
    old.update(upd)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(old, open(path, 'w'), indent=1, ensure_ascii=False)


def _post_mode():
    import numpy as np
    from PIL import Image
    a = sys.argv[sys.argv.index('--post') + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--subject', required=True)
    ap.add_argument('--time', required=True)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--sizes', action='store_true')
    ap.add_argument('--work', default=WORK)
    args = ap.parse_args(a)
    night = (args.time == 'night')
    cfg = POST_CFG[args.subject]
    arr = np.asarray(Image.open(args.raw).convert('RGB')).astype(np.float32) / 255.0
    H, W = arr.shape[:2]
    rng = np.random.default_rng((SEED + (101 if night else 17) + sum(ord(c) * 3 for c in args.subject)) & 0x7FFFFFFF)
    rgb = arr.copy()
    s = max(W, H) / 1200.0
    wts = np.array([0.299, 0.587, 0.114], dtype=np.float32)

    # 1) watercolour wash mottling + gentle hue drift
    wash_big = _noise_field(38.0 * s, rng, H, W)
    wash_mid = _noise_field(10.0 * s, rng, H, W)
    wash_sm = _noise_field(3.0 * s, rng, H, W)
    wk = cfg['wash'] * (0.09 if not night else 1.0)
    rgb *= (1.0 + wk * (0.95 * wash_big + 0.62 * wash_mid + 0.50 * wash_sm))[..., None]
    hue = _noise_field(31.0 * s, rng, H, W)
    drift = 0.006 if not night else 0.012
    rgb[..., 0] *= 1.0 + drift * hue
    rgb[..., 1] *= 1.0 + 0.35 * drift * hue
    rgb[..., 2] *= 1.0 - 0.75 * drift * hue

    # 2) cold-press paper tooth / fibres / dry-brush lift / granulation
    fine = _noise_field(0.72 * s, rng, H, W)
    med = _noise_field(2.4 * s, rng, H, W)
    coarse = _noise_field(7.5 * s, rng, H, W)
    fib_h = _noise_field(4.6 * s, rng, H, W, sigma_y=0.65 * s)
    fib_v = _noise_field(0.65 * s, rng, H, W, sigma_y=4.2 * s)
    tooth = 0.50 * fine + 0.27 * med + 0.13 * coarse + 0.11 * (fib_h + fib_v) * 0.7
    tooth = (tooth - tooth.mean()) / (tooth.std() + 1e-6)
    ta = cfg['tooth'] * (0.62 if not night else 1.0)
    rgb *= (1.0 + ta * tooth)[..., None]
    paper_col = np.array([1.0, 0.965, 0.885] if not night else [0.80, 0.78, 0.95], dtype=np.float32)
    dry = np.clip(tooth * 0.85 - 0.62, 0.0, 1.6) * cfg['dry'] * (0.30 if not night else 1.0)
    rgb = rgb + paper_col * dry[..., None] * (0.55 + 0.45 * (1.0 - rgb))
    speck = np.clip(fine - 0.95, 0.0, 2.2) * np.clip(0.55 + 0.5 * med, 0.0, 1.4)
    rgb *= (1.0 - (0.010 if not night else 0.022) * speck)[..., None]
    rgb = np.clip(rgb, 0.0, 4.0)

    # 3) glow: warm bloom on night lights, subtle highlight bloom by day
    lum = rgb @ wts
    if night:
        bright = _smoothstep(lum, 0.78, 0.985)
        g1 = _gblur(bright, 7.0 * s)
        g2 = _gblur(bright, 18.0 * s)
        g3 = _gblur(bright, 40.0 * s)
        glow = np.clip(0.58 * g1 + 0.40 * g2 + 0.18 * g3, 0.0, None) * cfg['bloom']
        rgb = rgb + np.array([1.0, 0.80, 0.46], dtype=np.float32) * (glow * 1.05)[..., None]
    else:
        bright = _smoothstep(lum, 0.97, 1.0)
        glow = 0.55 * _gblur(bright, 6.0 * s) + 0.45 * _gblur(bright, 15.0 * s)
        rgb = rgb + np.array([1.0, 0.93, 0.79], dtype=np.float32) * (glow * 0.16 * cfg['bloom'])[..., None]
    rgb = np.clip(rgb, 0.0, 1.0)

    # 4) tone polish
    l2 = (rgb @ wts)[..., None]
    rgb = l2 + (rgb - l2) * cfg['sat']
    if not night:
        rgb = rgb * 0.992 + np.array([0.010, 0.007, 0.002], dtype=np.float32)
    else:
        low = np.clip(1.0 - l2, 0.0, 1.0)
        rgb = rgb + np.array([0.010, 0.008, 0.024], dtype=np.float32) * low * 0.9
    rgb = np.clip(rgb, 0.0, 1.0)

    # 5) save RGBA opaque
    alpha = np.ones((H, W, 1), dtype=np.float32)
    u8 = np.clip(np.concatenate([rgb, alpha], axis=2) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    Image.fromarray(u8, 'RGBA').save(args.out, optimize=True)

    # 6) sizes (final only)
    if args.sizes:
        os.makedirs(SIZES, exist_ok=True)
        for sw, sh in ((800, 500), (400, 250)):
            sm = Image.fromarray(u8, 'RGBA').resize((sw, sh), Image.LANCZOS)
            sm.save(os.path.join(SIZES, 'bg_%s_%s_%dx%d.png' % (args.subject, args.time, sw, sh)), optimize=True)

    # 7) QA stats
    lum_img = rgb @ wts
    sat_img = rgb.max(axis=2) - rgb.min(axis=2)

    def reg(x0, x1, y0, y1):
        sub = rgb[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
        l = sub @ wts
        st = sub.max(axis=2) - sub.min(axis=2)
        return dict(mean_lum=round(float(l.mean()), 4), std_lum=round(float(l.std()), 4),
                    p05=round(float(np.percentile(l, 5)), 4), p95=round(float(np.percentile(l, 95)), 4),
                    mean_sat=round(float(st.mean()), 4),
                    mean_rgb=[int(round(float(v) * 255)) for v in sub.reshape(-1, 3).mean(axis=0)])

    def grad(x0, x1, y0, y1):
        l = lum_img[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
        gx = np.abs(np.diff(l, axis=1)).mean()
        gy = np.abs(np.diff(l, axis=0)).mean()
        return round(float(gx + gy), 5)

    # border ring (outer 7%) and center (u 0.20-0.80, v 0.14-0.86)
    mask_b = np.ones((H, W), dtype=bool)
    mask_b[int(0.07 * H):int(0.93 * H), int(0.07 * W):int(0.93 * W)] = False
    stats = {
        'file': args.out, 'subject': args.subject, 'time': args.time, 'w': W, 'h': H, 'mode': 'RGBA',
        'alpha_min': int(u8[..., 3].min()), 'alpha_max': int(u8[..., 3].max()),
        'center': reg(0.20, 0.80, 0.14, 0.86),
        'border_ring': dict(mean_lum=round(float(lum_img[mask_b].mean()), 4), std_lum=round(float(lum_img[mask_b].std()), 4),
                            mean_rgb=[int(round(float(v) * 255)) for v in rgb[mask_b].mean(axis=0)]),
        'grad_center': grad(0.22, 0.78, 0.16, 0.84), 'grad_border': grad(0.0, 0.08, 0.0, 1.0),
        'bright_frac_gt_0.985': round(float((lum_img > 0.985).mean()), 5),
        'dark_frac_lt_0.05': round(float((lum_img < 0.05).mean()), 5),
        'preview': bool(args.preview),
    }
    qa_path = os.path.join(args.work, 'qa_preview.json' if args.preview else 'qa.json')
    _merge_json(qa_path, {'%s_%s' % (args.subject, args.time): stats})
    print('POST_STATS ' + json.dumps(stats))


if __name__ == '__main__' and '--post' in sys.argv:
    _post_mode()
    sys.exit(0)

# ============================================================================
#  BLENDER PART
# ============================================================================
sys.path.insert(0, '/root/game-art/blender')
import style_c_watercolor as C
import bpy
from mathutils import Vector, Quaternion

ASPECT = 1.6
ORTHO = 10.1
ORTHO_V = ORTHO / ASPECT
TARGET_Z = 1.80
DIST = 20.0
FR = None


def make_fr():
    off = Vector((0.0, -1.0, 0.06)).normalized()
    target = Vector((0.0, 0.0, TARGET_Z))
    loc = target + off * DIST
    q = (-off).to_track_quat('-Z', 'Y')
    return dict(loc=list(loc), quat=[q.w, q.x, q.y, q.z], ortho=ORTHO, dist=DIST,
                target=list(target), offset=list(off))


def P(u, v, frac=0.0):
    """World position for frame coordinate (u from left, v from bottom); frac>0 = further from camera."""
    loc = Vector(FR['loc'])
    q = Quaternion(FR['quat'])
    right = q @ Vector((1, 0, 0))
    up = q @ Vector((0, 1, 0))
    fwd = q @ Vector((0, 0, -1))
    return loc + right * ((u - 0.5) * ORTHO) + up * ((v - 0.5) * ORTHO_V) + fwd * (DIST + frac)


def WC(name, hexc, dk=0.80, ltv=0.52, em=0.22, **kw):
    rough = kw.pop('rough', 0.95)
    spec = kw.pop('spec', 0.05)
    grain = kw.pop('grain', 0.14)
    base, dark, light, edge = C.auto_tri(hexc, dk=dk, ltv=ltv)
    return C.wc_mat(name, base, dark, light, edge, rough=rough, spec=spec, emission=em, grain=grain, **kw)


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
    n = 40
    verts = [(rx * math.cos(2 * math.pi * i / n), 0.0, rz * math.sin(2 * math.pi * i / n)) for i in range(n)]
    ob = C.mesh_obj(name, verts, [tuple(range(n))], mat, loc=loc, smooth=False)
    ob.visible_shadow = False
    return ob


def halo_disc(name, loc, R, stops):
    """Radial-gradient emission disc (soft moon halo). stops: [(pos, hex), ...] pos 0=edge, 1=centre."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (620, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (400, 0)
    em.inputs['Strength'].default_value = 1.0
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (60, 0)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-460, 0)
    grad = nt.nodes.new('ShaderNodeTexGradient'); grad.location = (-260, 0)
    grad.gradient_type = 'SPHERICAL'
    nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    nt.links.new(grad.outputs['Fac'], ramp.inputs['Fac'])
    els = ramp.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for i, (pos, hexc) in enumerate(stops):
        els[i].position = pos
        r, g, b = _lin(hexc)
        els[i].color = (r, g, b, 1.0)
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    ob = flat_disc(name, loc, R, R, m)
    return ob


def tri_flag(name, loc, w, h, mat):
    verts = [(-w / 2, 0, 0), (w / 2, 0, 0), (0, 0, -h)]
    ob = C.mesh_obj(name, verts, [(0, 1, 2)], mat, loc=loc, smooth=False)
    ob.visible_shadow = False
    return ob


def box(name, center, size, mat, rot=(0, 0, 0), bevel=0.04, segs=3):
    w, d, h = size
    x, y, z = w / 2.0, d / 2.0, h / 2.0
    verts = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
             (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return C.mesh_obj(name, verts, faces, mat, loc=center, rot=rot, bevel=bevel, bevel_segs=segs, weighted=True)


def roof_prism(name, base, w, h, d, mat, bevel=0.04):
    x0, x1 = -w / 2.0, w / 2.0
    y0, y1 = -d / 2.0, d / 2.0
    verts = [(x0, y0, 0), (x1, y0, 0), (0, y0, h), (x0, y1, 0), (x1, y1, 0), (0, y1, h)]
    faces = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
    return C.mesh_obj(name, verts, faces, mat, loc=base, bevel=bevel, bevel_segs=3, weighted=True)


def backdrop(name, stops, strength=1.0, frac=5.0):
    m = sky_material(name, stops, strength)
    loc = P(0.5, 0.5, frac)
    return C.mesh_obj(name + '_plane', [(-5.6, 0, -3.6), (5.6, 0, -3.6), (5.6, 0, 3.6), (-5.6, 0, 3.6)],
                      [(0, 1, 2, 3)], m, loc=tuple(loc))


def lights_bg(night):
    if not night:
        C.set_world('#FFF3E2', 0.52)
        C.area_light('key_sun', (-5.2, -6.5, 7.6), (0.0, 0.0, 1.4), 700, '#FFF0D6', size=10.0)
        C.area_light('fill_sky', (5.6, -5.5, 3.6), (0.0, 0.0, 1.2), 270, '#FFF8EC', size=10.0)
        C.area_light('rim_warm', (0.6, 6.0, 6.8), (0.0, 0.0, 1.5), 330, '#FFE7BE', size=9.0)
    else:
        C.set_world('#3B386E', 0.82)
        C.area_light('key_moon', (-5.2, -6.2, 7.6), (0.0, 0.0, 1.4), 940, '#BCCBFF', size=10.0)
        C.area_light('fill_dusk', (5.6, -5.5, 3.6), (0.0, 0.0, 1.2), 440, '#B5A0FF', size=10.0)
        C.area_light('rim_gold', (0.6, 6.0, 6.8), (0.0, 0.0, 1.5), 500, '#F6C77A', size=9.0)


def canopy(name, clusters, leaf_mats, frac, rng, ryf=0.62):
    for i, (u, v, rx, rz, mi) in enumerate(clusters):
        C.ellipsoid('%s_%d' % (name, i), tuple(P(u, v, frac)), (rx, max(0.42, rx * ryf), rz), leaf_mats[mi % len(leaf_mats)],
                    wobble=0.12, seed=rng.uniform(0, 40), subsurf=1, segs=30, rings=16)


def add_flower(tag, u, vb, frac, h, size, mm, rng, petals=5):
    C.make_flower(tag, tuple(P(u, vb, frac)), h, size, mm, rng,
                  tilt_x=rng.uniform(-0.18, 0.18), tilt_y=rng.uniform(-0.22, 0.22), petals=petals)


def flower_mm(name, petal_hex, center_hex='#F6C84C', night=False, stem_hex='#6FA57A', leaf_hex='#7FAE7E'):
    pe = 0.26 if not night else 0.36
    se = 0.16 if not night else 0.22
    return dict(
        petal=WC(name + '_petal', petal_hex, dk=0.86, ltv=0.32, em=pe, mottle_scale=4.5, edge_fac=0.34, edge_blend=0.32, bump=0.06, grain=0.12, rough=0.9),
        center=WC(name + '_center', center_hex, dk=0.82, ltv=0.36, em=0.36 if not night else 0.46, mottle_scale=5.0, bump=0.05),
        stem=WC(name + '_stem', stem_hex, dk=0.80, ltv=0.50, em=se, mottle_scale=3.4, bump=0.05),
        leaf=WC(name + '_leaf', leaf_hex, dk=0.80, ltv=0.50, em=se, mottle_scale=3.2, bump=0.05),
    )


def mushroom_mm(name, cap_hex, night=False, spot_hex='#FFF3DC'):
    return dict(
        stem=WC(name + '_stem', '#F3E3C8' if not night else '#CFC9DC', dk=0.84, ltv=0.45, em=0.24 if not night else 0.28, mottle_scale=2.6, edge_fac=0.45, bump=0.10),
        cap=WC(name + '_cap', cap_hex, dk=0.78, ltv=0.45, em=0.22 if not night else 0.30, mottle_scale=2.0, edge_fac=0.55, point_fac=0.25, bump=0.14),
        spot=WC(name + '_spot', spot_hex, dk=0.90, ltv=0.30, em=0.30 if not night else 0.85, rough=0.90, bump=0.06, edge_fac=0.30, grain=0.10),
    )


def butterfly_mm(name, night=False):
    em = 0.34 if not night else 0.42
    if not night:
        wa, wb, body, dot = '#FFD27A', '#FFB48A', '#8A6A4F', '#FFF6E0'
    else:
        wa, wb, body, dot = '#A9C2F2', '#D6B6F2', '#7C79B0', '#FFE9B0'
    return dict(
        body=WC(name + '_body', body, dk=0.78, ltv=0.4, em=em * 0.7, mottle_scale=4.0, bump=0.04),
        wing_a=WC(name + '_wa', wa, dk=0.80, ltv=0.4, em=em, mottle_scale=4.0, edge_fac=0.36, bump=0.05, grain=0.1),
        wing_b=WC(name + '_wb', wb, dk=0.80, ltv=0.4, em=em, mottle_scale=4.0, edge_fac=0.36, bump=0.05, grain=0.1),
        dot=WC(name + '_dot', dot, dk=0.85, ltv=0.35, em=em + 0.12, mottle_scale=4.0, bump=0.04),
    )


def tuft(name, u, v, frac, mat1, mat2, rng, n=3, span=0.56, h=0.46, w=0.10):
    bx, by, bz = P(u, v, frac)
    ang = rng.uniform(-0.28, 0.28)
    for k in range(n):
        a = ang + (k - (n - 1) / 2.0) * 0.44
        tip = (bx + math.sin(a) * span * 0.92, by - 0.02, bz + h * (0.86 + 0.22 * (k % 2)))
        C.ribbon('%s_%d' % (name, k), [(bx, by, bz), ((bx + tip[0]) / 2.0, by, bz + h * 0.48), tip],
                 [w, w * 0.72, 0.018], mat1 if k % 2 else mat2, side_hint=(0.0, -1.0, 0.0))


def sky_decor(night, rng, stars, sun_u=0.80, sun_v=0.875, clouds=(), halo_stops=None):
    """Sun / crescent moon / stars / soft cloud puffs (kept in the top band)."""
    if not night:
        halo = C.emission_mat('sky_halo', '#FFE8B4', 1.05)
        core = C.emission_mat('sky_sun', '#FFD98A', 1.75)
        flat_disc('sky_sun_halo', tuple(P(sun_u, sun_v, 1.65)), 0.68, 0.68, halo)
        flat_disc('sky_sun_core', tuple(P(sun_u, sun_v, 1.60)), 0.32, 0.32, core)
        cloud_m = C.emission_mat('sky_cloud', '#FFFCF2', 0.98)
        for ci, (cu, cv) in enumerate(clouds):
            for k, (du, dv, rx, rz) in enumerate(((-0.032, -0.008, 0.36, 0.145), (0.0, 0.008, 0.46, 0.215), (0.036, -0.007, 0.34, 0.14))):
                C.ellipsoid('sky_cloud_%d_%d' % (ci, k), tuple(P(cu + du, cv + dv, -2.6)), (rx, 0.07, rz), cloud_m,
                            wobble=0.07, seed=ci * 5 + k + 1.3, segs=24, rings=12)
    else:
        halo_disc('sky_moon_halo', tuple(P(sun_u, sun_v, 1.65)), 1.20, halo_stops or
                  [(0.0, '#24284F'), (0.10, '#2C3160'), (0.30, '#5E5C9C'), (0.50, '#A99BC4'), (0.70, '#FFE4B4'), (0.90, '#FFF2C8')])
        moon_m = WC('sky_moon', '#FFE9B5', dk=0.80, ltv=0.25, em=0.98, rough=0.90, spec=0.05,
                    mottle_scale=3.2, edge_fac=0.5, bump=0.05, grain=0.15, emit_from='final')
        C.make_crescent('sky_moon', tuple(P(sun_u, sun_v, 1.55)), 0.42, moon_m, spin=0.36, thickness=0.055, r_ratio=0.84, d_ratio=0.34)
        star_m = C.emission_mat('sky_star_a', '#FFE5A8', 2.0)
        star_m2 = C.emission_mat('sky_star_b', '#E8E4FF', 1.5)
        for i, (u, v, f) in enumerate(stars):
            C.make_firefly('sky_star_%d' % i, tuple(P(u, v, -2.5)), 0.052 * f, star_m if i % 3 else star_m2)


# ============================================================================
#  SUBJECT 1 : bg_llk  - garden / fruit path
# ============================================================================
def build_llk(night, rng):
    if not night:
        stops = [(0.0, '#E9EFD0'), (0.22, '#F0F0D6'), (0.48, '#F7F0DB'), (0.72, '#FCF2DF'), (1.0, '#FEF5E4')]
    else:
        stops = [(0.0, '#34456D'), (0.24, '#2E3A63'), (0.52, '#2A325B'), (0.78, '#262C54'), (1.0, '#22254C')]
    backdrop('llk_sky', stops, 1.0)

    # ---- far side hills (soft pale sage, keep centre clear) ----
    hill_m = [WC('llk_hill0', '#D9E7C4' if not night else '#364A6C', dk=0.90, ltv=0.45, em=0.44 if not night else 0.50, mottle_scale=1.0, edge_fac=0.16, bump=0.03, grain=0.08),
              WC('llk_hill1', '#D0E1BC' if not night else '#31436A', dk=0.90, ltv=0.45, em=0.42 if not night else 0.48, mottle_scale=1.0, edge_fac=0.16, bump=0.03, grain=0.08)]
    for i, (u, v, rx, rz, mi) in enumerate(((-0.02, 0.285, 2.6, 1.50, 0), (1.02, 0.285, 2.6, 1.50, 1))):
        C.ellipsoid('llk_hill%d' % i, tuple(P(u, v, 3.4)), (rx, 0.8, rz), hill_m[mi], wobble=0.08, seed=3.1 + i, segs=36, rings=18)

    # ---- trees / canopies framing the top corners ----
    bark = WC('llk_bark', '#8A5A3C' if not night else '#3E3A62', dk=0.74, ltv=0.50, em=0.20 if not night else 0.28, mottle_scale=2.0, edge_fac=0.42, bump=0.10, grain=0.20)
    leafcols = ['#6FA57A', '#8ABB86', '#5C9370', '#9CC58E'] if not night else ['#35586B', '#3F6A78', '#2F4E63', '#4B7A82']
    lem = 0.22 if not night else 0.30
    leaf_mats = [WC('llk_leaf%d' % i, hx, dk=0.78, ltv=0.52, em=lem, mottle_scale=1.8, edge_fac=0.40, edge_blend=0.36, bump=0.09, bump_scale=26.0, grain=0.22)
                 for i, hx in enumerate(leafcols)]
    C.tube('llk_trunkL', [tuple(P(0.036, 0.02, 0.75)), tuple(P(0.042, 0.30, 0.75)), tuple(P(0.030, 0.56, 0.75)), tuple(P(0.052, 0.72, 0.75))],
           [0.30, 0.26, 0.20, 0.13], bark, segs=14)
    C.tube('llk_branchL1', [tuple(P(0.035, 0.58, 0.75)), tuple(P(0.110, 0.74, 0.75)), tuple(P(0.150, 0.82, 0.75))], [0.10, 0.07, 0.04], bark, segs=12)
    C.tube('llk_branchL2', [tuple(P(0.038, 0.55, 0.75)), tuple(P(0.005, 0.72, 0.75)), tuple(P(-0.01, 0.80, 0.75))], [0.09, 0.06, 0.035], bark, segs=12)
    C.tube('llk_trunkR', [tuple(P(0.968, 0.05, 0.85)), tuple(P(0.962, 0.34, 0.85)), tuple(P(0.972, 0.60, 0.85))], [0.26, 0.21, 0.14], bark, segs=14)
    C.tube('llk_branchR1', [tuple(P(0.970, 0.58, 0.85)), tuple(P(0.905, 0.76, 0.85)), tuple(P(0.875, 0.84, 0.85))], [0.09, 0.06, 0.035], bark, segs=12)
    lc = [(0.055, 0.845, 1.00, 0.72, 0), (0.005, 0.905, 0.86, 0.62, 1), (0.115, 0.925, 0.86, 0.62, 2),
          (0.100, 0.775, 0.62, 0.48, 3), (0.175, 0.890, 0.55, 0.44, 1), (0.010, 0.775, 0.62, 0.46, 2),
          (0.165, 0.985, 0.58, 0.38, 0)]
    rc = [(0.955, 0.860, 0.92, 0.68, 0), (0.905, 0.935, 0.80, 0.56, 1), (1.000, 0.920, 0.80, 0.58, 2),
          (0.990, 0.790, 0.60, 0.46, 3), (0.865, 0.955, 0.52, 0.40, 0), (0.830, 0.985, 0.46, 0.34, 2)]
    canopy('llk_canL', lc, leaf_mats, 0.90, rng)
    canopy('llk_canR', rc, leaf_mats, 0.90, rng)

    # ---- fruit on the trees ----
    fruit_cols = ['#E86A5A', '#F29A56', '#F6C95C']
    fruit_m = [WC('llk_fruit%d' % i, hx, dk=0.74, ltv=0.48, em=0.36 if not night else 0.44, mottle_scale=3.0, edge_fac=0.36, bump=0.08, grain=0.10)
               for i, hx in enumerate(fruit_cols)]
    fruits = [(0.088, 0.755, 0.30, 0.125, 0), (0.132, 0.805, 0.30, 0.115, 1), (0.062, 0.720, 0.25, 0.110, 0), (0.158, 0.858, 0.28, 0.120, 2),
              (0.108, 0.870, 0.25, 0.105, 1), (0.030, 0.702, 0.22, 0.100, 0), (0.188, 0.820, 0.30, 0.110, 1), (0.150, 0.765, 0.35, 0.100, 0),
              (0.912, 0.800, 0.30, 0.120, 0), (0.956, 0.762, 0.28, 0.110, 1), (0.888, 0.870, 0.25, 0.100, 2), (0.930, 0.900, 0.25, 0.100, 0)]
    for i, (u, v, fr, r, mi) in enumerate(fruits):
        C.ellipsoid('llk_fruit_%d' % i, tuple(P(u, v, fr)), (r, r * 0.9, r * 1.06), fruit_m[mi], wobble=0.06, seed=i * 1.7 + 0.5, segs=20, rings=12)

    # ---- side bushes + berries along left / right edges ----
    for i, (u, v, rx, rz, mi) in enumerate(((0.975, 0.360, 0.55, 0.48, 0), (0.925, 0.345, 0.42, 0.36, 1), (0.992, 0.290, 0.42, 0.36, 2), (0.900, 0.395, 0.34, 0.28, 3))):
        C.ellipsoid('llk_bushR_%d' % i, tuple(P(u, v, 1.05)), (rx, 0.5, rz), leaf_mats[mi], wobble=0.11, seed=20 + i * 2.3, subsurf=1, segs=28, rings=14)
    for i, (u, v, rx, rz, mi) in enumerate(((0.035, 0.330, 0.60, 0.52, 1), (0.072, 0.300, 0.45, 0.38, 3))):
        C.ellipsoid('llk_bushL_%d' % i, tuple(P(u, v, 1.15)), (rx, 0.5, rz), leaf_mats[mi], wobble=0.11, seed=30 + i * 2.1, subsurf=1, segs=28, rings=14)
    berries = [(0.905, 0.335, 0.80, 0.110, 1), (0.940, 0.300, 0.80, 0.115, 0), (0.965, 0.345, 0.80, 0.105, 2),
               (0.895, 0.382, 0.80, 0.100, 0), (0.935, 0.402, 0.80, 0.100, 1), (0.055, 0.362, 0.82, 0.105, 1),
               (0.030, 0.285, 0.85, 0.100, 0), (0.078, 0.310, 0.82, 0.095, 2), (0.052, 0.405, 0.82, 0.095, 0)]
    for i, (u, v, fr, r, mi) in enumerate(berries):
        C.ellipsoid('llk_ber_%d' % i, tuple(P(u, v, fr)), (r, r * 0.9, r * 1.08), fruit_m[mi], wobble=0.06, seed=40 + i * 1.3, segs=20, rings=12)

    # ---- foreground bank (soft sage) ----
    if not night:
        bcols = ('#D6E6BE', '#E2EED0', '#C6DEB0')
    else:
        bcols = ('#3F5778', '#4B6888', '#36496E')
    bm_mid = WC('llk_bank_mid', bcols[0], dk=0.84, ltv=0.58, em=0.26 if not night else 0.30, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.30, edge_blend=0.34, bump=0.10, bump_scale=28.0, grain=0.16)
    bm_l = WC('llk_bank_l', bcols[2], dk=0.84, ltv=0.58, em=0.25 if not night else 0.29, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.30, edge_blend=0.34, bump=0.10, bump_scale=28.0, grain=0.16)
    bm_r = WC('llk_bank_r', bcols[1], dk=0.84, ltv=0.58, em=0.26 if not night else 0.30, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.30, edge_blend=0.34, bump=0.10, bump_scale=28.0, grain=0.16)
    C.ellipsoid('llk_bank_mid', tuple(P(0.5, -0.048, -1.15)), (5.70, 1.55, 1.02), bm_mid, wobble=0.07, seed=11.2, subsurf=1, segs=44, rings=22)
    C.ellipsoid('llk_bank_L', tuple(P(0.045, 0.020, -1.40)), (1.90, 1.20, 1.05), bm_l, wobble=0.08, seed=12.6, subsurf=1, segs=36, rings=18)
    C.ellipsoid('llk_bank_R', tuple(P(0.955, 0.020, -1.40)), (1.90, 1.20, 1.05), bm_r, wobble=0.08, seed=13.9, subsurf=1, segs=36, rings=18)

    # ---- flowers (front, left & right corner beds only) ----
    m_daisy = flower_mm('llk_daisy', '#FFF9EC', '#F6C84C', night)
    m_pink = flower_mm('llk_pink', '#F7B9C8', '#FBE08A', night)
    m_peach = flower_mm('llk_peach', '#FFC59B', '#FBE08A', night)
    m_lav = flower_mm('llk_lav', '#C9B6EE', '#FFE08A', night)
    m_blue = flower_mm('llk_blue', '#A9CFEE', '#FFE08A', night)
    fmap = dict(daisy=m_daisy, pink=m_pink, peach=m_peach, lavender=m_lav, blue=m_blue)
    flowers = [
        (0.030, 0.140, -2.25, 0.62, 1.02, 'daisy', 5), (0.052, 0.165, -2.20, 0.84, 1.14, 'daisy', 5),
        (0.074, 0.190, -2.15, 0.66, 1.00, 'pink', 6), (0.118, 0.178, -2.10, 0.52, 0.86, 'peach', 5),
        (0.158, 0.155, -2.22, 0.58, 0.96, 'lavender', 6), (0.185, 0.125, -2.30, 0.44, 0.84, 'daisy', 5),
        (0.860, 0.150, -2.22, 0.62, 1.00, 'daisy', 5), (0.888, 0.172, -2.15, 0.82, 1.10, 'blue', 5),
        (0.925, 0.180, -2.10, 0.64, 0.96, 'daisy', 5), (0.960, 0.158, -2.18, 0.78, 1.04, 'peach', 6),
        (0.982, 0.130, -2.28, 0.52, 0.90, 'daisy', 5),
    ]
    for i, (u, vb, fr, h, sz, key, pt) in enumerate(flowers):
        add_flower('llk_fl%d' % i, u, vb, fr, h, sz, fmap[key], rng, petals=pt)

    # ---- mushrooms (coral left, apricot right) ----
    mm_coral = mushroom_mm('llk_mc', '#E8795A', night)
    mm_apri = mushroom_mm('llk_ma', '#F0A65E', night)
    C.make_mushroom('llk_mush_L1', tuple(P(0.130, 0.110, -2.55)), 0.38, 0.34, mm_coral, rng, tilt=(0.06, -0.10), n_spots=7)
    C.make_mushroom('llk_mush_L2', tuple(P(0.163, 0.102, -2.70)), 0.23, 0.20, mm_coral, rng, tilt=(-0.05, 0.12), n_spots=5)
    C.make_mushroom('llk_mush_R1', tuple(P(0.905, 0.108, -2.55)), 0.36, 0.32, mm_apri, rng, tilt=(-0.05, 0.10), n_spots=6)
    C.make_mushroom('llk_mush_R2', tuple(P(0.872, 0.100, -2.70)), 0.22, 0.18, mm_apri, rng, tilt=(0.06, -0.10), n_spots=5)

    # ---- little pond at lower-left with lily pads and pebbles ----
    water = WC('llk_water', '#A8DADC' if not night else '#3F6C8E', dk=0.80, ltv=0.58, em=0.30 if not night else 0.38, rough=0.50, spec=0.25, mottle_scale=2.6, edge_fac=0.40, bump=0.03, grain=0.10)
    rim = WC('llk_pondrim', '#E3D6B0' if not night else '#5E5A84', dk=0.82, ltv=0.52, em=0.20 if not night else 0.26, mottle_scale=2.2, bump=0.08)
    C.ellipsoid('llk_pond_rim', tuple(P(0.082, 0.100, -2.86)), (0.84, 0.30, 0.16), rim, wobble=0.07, seed=3.3, segs=32, rings=14)
    C.ellipsoid('llk_pond_water', tuple(P(0.082, 0.110, -2.88)), (0.70, 0.26, 0.105), water, wobble=0.05, seed=4.1, segs=32, rings=14)
    pad_m = WC('llk_pad', '#8FBF8A' if not night else '#4A7A82', dk=0.80, ltv=0.45, em=0.26 if not night else 0.32, edge_fac=0.34, bump=0.05)
    C.ellipsoid('llk_pad1', tuple(P(0.062, 0.112, -2.93)), (0.15, 0.03, 0.055), pad_m, wobble=0.10, seed=1.1, segs=24, rings=10)
    C.ellipsoid('llk_pad2', tuple(P(0.106, 0.108, -2.93)), (0.11, 0.03, 0.045), pad_m, wobble=0.10, seed=2.2, segs=24, rings=10)
    peb_m = WC('llk_pebble', '#D8CDB4' if not night else '#6A6690', dk=0.80, ltv=0.50, em=0.20 if not night else 0.28, edge_fac=0.36, bump=0.10)
    for i, (u, v, r) in enumerate(((0.028, 0.104, 0.16), (0.155, 0.100, 0.14), (0.940, 0.092, 0.13), (0.168, 0.092, 0.09))):
        C.ellipsoid('llk_peb%d' % i, tuple(P(u, v, -2.82)), (r, r * 0.8, r * 0.62), peb_m, wobble=0.14, seed=50 + i, segs=24, rings=12)

    # ---- leafy tufts at corners ----
    tuft_m1 = WC('llk_tuft1', '#6FA57A' if not night else '#3A6070', dk=0.80, ltv=0.48, em=0.16 if not night else 0.24, mottle_scale=3.0, edge_fac=0.40, bump=0.05)
    tuft_m2 = WC('llk_tuft2', '#8ABB86' if not night else '#4A7A82', dk=0.80, ltv=0.48, em=0.16 if not night else 0.24, mottle_scale=3.0, edge_fac=0.40, bump=0.05)
    for i, (u, v, fr) in enumerate(((0.018, 0.112, -2.30), (0.105, 0.092, -2.40), (0.170, 0.095, -2.38), (0.990, 0.108, -2.30), (0.838, 0.098, -2.42), (0.958, 0.092, -2.38))):
        tuft('llk_tuft_%d' % i, u, v, fr, tuft_m1, tuft_m2, rng, n=3, span=0.50, h=0.42, w=0.10)

    # ---- sky: sun / crescent / stars / clouds ----
    stars = [(0.29, 0.93, 1.0), (0.36, 0.87, 0.8), (0.43, 0.95, 0.9), (0.50, 0.88, 0.7), (0.57, 0.94, 1.0), (0.64, 0.86, 0.8),
             (0.70, 0.94, 0.9), (0.75, 0.83, 0.7), (0.33, 0.80, 0.7), (0.46, 0.81, 0.8), (0.60, 0.80, 0.7), (0.40, 0.975, 0.8),
             (0.67, 0.975, 0.8), (0.26, 0.86, 0.7)]
    sky_decor(night, rng, stars, sun_u=0.80, sun_v=0.875, clouds=((0.335, 0.930), (0.615, 0.948)),
              halo_stops=[(0.0, '#24284F'), (0.10, '#2C3160'), (0.30, '#5E5C9C'), (0.50, '#A99BC4'), (0.70, '#FFE4B4'), (0.90, '#FFF2C8')])

    # ---- butterflies ----
    bfly = butterfly_mm('llk_bf', night)
    C.make_butterfly('llk_bfly1', tuple(P(0.155, 0.660, -3.2)), 0.62, bfly, rng, rot_z=0.22)
    C.make_butterfly('llk_bfly2', tuple(P(0.862, 0.625, -3.2)), 0.56, bfly, rng, rot_z=-0.26)
    C.make_butterfly('llk_bfly3', tuple(P(0.908, 0.525, -3.1)), 0.46, bfly, rng, rot_z=0.38)

    # ---- night: fireflies + two warm corner point lights ----
    if night:
        ff_a = C.emission_mat('llk_ff_a', '#FFE08A', 3.0)
        ff_b = C.emission_mat('llk_ff_b', '#FFD078', 2.2)
        ffs = [(0.050, 0.560, 0.072, 0), (0.086, 0.440, 0.058, 1), (0.150, 0.360, 0.066, 0), (0.110, 0.250, 0.052, 1), (0.205, 0.220, 0.060, 0),
               (0.248, 0.560, 0.048, 1), (0.952, 0.570, 0.070, 0), (0.930, 0.430, 0.058, 1), (0.870, 0.350, 0.062, 0), (0.820, 0.215, 0.056, 1),
               (0.978, 0.660, 0.050, 0), (0.385, 0.070, 0.044, 1), (0.625, 0.080, 0.048, 0)]
        for i, (u, v, rr, w) in enumerate(ffs):
            C.make_firefly('llk_ff_%d' % i, tuple(P(u, v, -3.0 if i % 2 == 0 else -2.7)), rr, ff_a if w == 0 else ff_b)
        C.point_light('llk_pl_L', tuple(P(0.085, 0.30, -1.6)), 9.0, '#FFD08A', radius=0.55)
        C.point_light('llk_pl_R', tuple(P(0.930, 0.32, -1.6)), 9.0, '#FFD08A', radius=0.55)


# ============================================================================
#  SUBJECT 2 : bg_monopoly - forest market
# ============================================================================
def build_monopoly(night, rng):
    if not night:
        stops = [(0.0, '#F3E3C0'), (0.28, '#F8EACB'), (0.55, '#FCF0D8'), (0.80, '#FEF4E2'), (1.0, '#FFF7E8')]
    else:
        stops = [(0.0, '#322B50'), (0.28, '#2C2749'), (0.58, '#262142'), (0.82, '#201C38'), (1.0, '#1C1933')]
    backdrop('mo_sky', stops, 1.0)

    # ---- far rounded trees along the side edges ----
    ft_cols = ['#C3D4A2', '#CFDDB0', '#B8CC9C'] if not night else ['#3A4568', '#333E60', '#41507A']
    ft_m = [WC('mo_far%d' % i, hx, dk=0.88, ltv=0.46, em=0.44 if not night else 0.48, mottle_scale=1.1, edge_fac=0.18, bump=0.04, grain=0.10)
            for i, hx in enumerate(ft_cols)]
    fars = [(0.235, 0.300, 0.85, 1.25, 0), (0.765, 0.300, 0.85, 1.25, 0), (0.285, 0.240, 0.60, 0.85, 1), (0.720, 0.240, 0.60, 0.85, 2),
            (0.165, 0.340, 0.62, 0.92, 2), (0.835, 0.340, 0.62, 0.92, 1), (0.328, 0.205, 0.46, 0.62, 0), (0.672, 0.205, 0.46, 0.62, 0)]
    for i, (u, v, rx, rz, mi) in enumerate(fars):
        C.ellipsoid('mo_far_%d' % i, tuple(P(u, v, 2.9)), (rx, 0.7, rz), ft_m[mi], wobble=0.09, seed=60 + i * 1.9, segs=32, rings=16)

    # ---- near trees / canopies at the top corners ----
    bark = WC('mo_bark', '#8A5A3C' if not night else '#3E3A62', dk=0.74, ltv=0.50, em=0.20 if not night else 0.28, mottle_scale=2.0, edge_fac=0.42, bump=0.10, grain=0.20)
    leafcols = ['#6E9A6A', '#86AE72', '#5A8A66', '#A3BE7C'] if not night else ['#35566A', '#3F6570', '#2F4C60', '#4A7478']
    lem = 0.22 if not night else 0.30
    leaf_mats = [WC('mo_leaf%d' % i, hx, dk=0.78, ltv=0.52, em=lem, mottle_scale=1.8, edge_fac=0.40, edge_blend=0.36, bump=0.09, bump_scale=26.0, grain=0.22)
                 for i, hx in enumerate(leafcols)]
    C.tube('mo_trunkL', [tuple(P(0.030, 0.05, 0.80)), tuple(P(0.034, 0.32, 0.80)), tuple(P(0.028, 0.58, 0.80))], [0.30, 0.26, 0.18], bark, segs=14)
    C.tube('mo_trunkR', [tuple(P(0.972, 0.05, 0.90)), tuple(P(0.966, 0.34, 0.90)), tuple(P(0.975, 0.60, 0.90))], [0.28, 0.24, 0.16], bark, segs=14)
    lc = [(0.040, 0.840, 0.98, 0.72, 0), (0.100, 0.945, 0.88, 0.62, 1), (0.005, 0.940, 0.85, 0.56, 2),
          (0.155, 0.900, 0.65, 0.48, 3), (0.075, 0.780, 0.66, 0.46, 2), (0.190, 0.985, 0.55, 0.36, 0), (0.130, 0.845, 0.55, 0.42, 1)]
    rc = [(0.955, 0.850, 0.95, 0.68, 0), (0.895, 0.940, 0.80, 0.56, 1), (1.000, 0.930, 0.80, 0.56, 2),
          (0.985, 0.780, 0.62, 0.48, 3), (0.860, 0.970, 0.50, 0.38, 0), (0.825, 0.985, 0.44, 0.32, 2), (0.925, 0.850, 0.52, 0.40, 1)]
    canopy('mo_canL', lc, leaf_mats, 0.90, rng)
    canopy('mo_canR', rc, leaf_mats, 0.90, rng)

    # ---- foreground bank (soft moss / warm sage) ----
    if not night:
        bcols = ('#DCE5BE', '#E6EDCE', '#CEDDB2')
    else:
        bcols = ('#3E4A6A', '#4A5878', '#364060')
    bm_mid = WC('mo_bank_mid', bcols[0], dk=0.84, ltv=0.58, em=0.26 if not night else 0.30, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.30, edge_blend=0.34, bump=0.10, bump_scale=28.0, grain=0.16)
    bm_l = WC('mo_bank_l', bcols[2], dk=0.84, ltv=0.58, em=0.25 if not night else 0.29, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.30, edge_blend=0.34, bump=0.10, bump_scale=28.0, grain=0.16)
    bm_r = WC('mo_bank_r', bcols[1], dk=0.84, ltv=0.58, em=0.26 if not night else 0.30, mottle_scale=1.5, mottle_detail=3.5, edge_fac=0.30, edge_blend=0.34, bump=0.10, bump_scale=28.0, grain=0.16)
    C.ellipsoid('mo_bank_mid', tuple(P(0.5, -0.048, -1.15)), (5.70, 1.55, 1.02), bm_mid, wobble=0.07, seed=11.2, subsurf=1, segs=44, rings=22)
    C.ellipsoid('mo_bank_L', tuple(P(0.045, 0.020, -1.40)), (1.90, 1.20, 1.05), bm_l, wobble=0.08, seed=12.6, subsurf=1, segs=36, rings=18)
    C.ellipsoid('mo_bank_R', tuple(P(0.955, 0.020, -1.40)), (1.90, 1.20, 1.05), bm_r, wobble=0.08, seed=13.9, subsurf=1, segs=36, rings=18)

    # ---- materials: honey wood, terracotta roof, awning, glow ----
    m_wall = WC('mo_wall', '#C9935C' if not night else '#5E4C74', dk=0.80, ltv=0.46, em=0.22 if not night else 0.30, mottle_scale=1.6, edge_fac=0.34, bump=0.08, grain=0.18)
    m_wall_d = WC('mo_wall_d', '#B27C4A' if not night else '#4E4066', dk=0.80, ltv=0.46, em=0.22 if not night else 0.30, mottle_scale=1.6, edge_fac=0.34, bump=0.08, grain=0.18)
    m_trim = WC('mo_trim', '#F6E3BE' if not night else '#8C86B0', dk=0.84, ltv=0.40, em=0.26 if not night else 0.32, mottle_scale=2.0, edge_fac=0.34, bump=0.07, grain=0.16)
    m_roof = WC('mo_roof', '#D27960' if not night else '#7A4A66', dk=0.78, ltv=0.42, em=0.22 if not night else 0.30, mottle_scale=1.8, edge_fac=0.42, bump=0.10, grain=0.20)
    m_roof_d = WC('mo_roof_d', '#B8604A' if not night else '#5E3A56', dk=0.78, ltv=0.40, em=0.22 if not night else 0.28, mottle_scale=2.0, edge_fac=0.42, bump=0.10, grain=0.20)
    m_door = WC('mo_door', '#9A6238' if not night else '#5E4660', dk=0.78, ltv=0.42, em=0.20 if not night else 0.28, mottle_scale=2.2, edge_fac=0.38, bump=0.08, grain=0.18)
    m_win = WC('mo_win', '#FFE2A0' if not night else '#FFDA8C', dk=0.88, ltv=0.22, em=0.80 if not night else 2.55, mottle_scale=3.0, edge_fac=0.40, bump=0.05, grain=0.10)
    m_lant = WC('mo_lant', '#FFD27A' if not night else '#FFD07A', dk=0.86, ltv=0.22, em=0.65 if not night else 2.75, mottle_scale=3.2, edge_fac=0.40, bump=0.04, grain=0.10)
    m_wood = WC('mo_wood', '#D8A468' if not night else '#5C4A6A', dk=0.80, ltv=0.46, em=0.22 if not night else 0.30, mottle_scale=1.7, edge_fac=0.36, bump=0.08, grain=0.18)
    m_wood_l = WC('mo_wood_l', '#EBC58A' if not night else '#6E5A7E', dk=0.82, ltv=0.44, em=0.24 if not night else 0.32, mottle_scale=1.7, edge_fac=0.36, bump=0.08, grain=0.18)
    m_wood_d = WC('mo_wood_d', '#B57C4E' if not night else '#4E4060', dk=0.78, ltv=0.44, em=0.20 if not night else 0.28, mottle_scale=1.9, edge_fac=0.38, bump=0.08, grain=0.18)
    m_coral = WC('mo_coral', '#E8826A' if not night else '#B4606A', dk=0.80, ltv=0.42, em=0.28 if not night else 0.36, mottle_scale=1.9, edge_fac=0.38, bump=0.07, grain=0.18)
    m_cream = WC('mo_cream', '#FFF1D6' if not night else '#E6D2B4', dk=0.86, ltv=0.36, em=0.28 if not night else 0.34, mottle_scale=1.9, edge_fac=0.34, bump=0.07, grain=0.16)
    m_flag_y = WC('mo_flag_y', '#F6D27A' if not night else '#B9A26A', dk=0.82, ltv=0.40, em=0.32 if not night else 0.38, mottle_scale=2.4, edge_fac=0.34, bump=0.05)
    m_flag_g = WC('mo_flag_g', '#9CC58E' if not night else '#5E8A8A', dk=0.82, ltv=0.42, em=0.28 if not night else 0.36, mottle_scale=2.4, edge_fac=0.34, bump=0.05)
    m_gold = WC('mo_gold', '#F5C95A' if not night else '#F2C567', dk=0.80, ltv=0.36, em=0.50 if not night else 0.80, mottle_scale=3.0, edge_fac=0.40, bump=0.05, grain=0.12)
    m_stone = WC('mo_stone', '#D8CDB4' if not night else '#6A6690', dk=0.80, ltv=0.50, em=0.20 if not night else 0.28, edge_fac=0.36, bump=0.10)
    coinmm = dict(gold_o=C.emission_mat('mo_gold_o', '#F2BC48' if not night else '#F6C455', 1.0 if not night else 1.05),
                  gold_i=C.emission_mat('mo_gold_i', '#FFD97A' if not night else '#FFE08A', 1.05 if not night else 1.12),
                  gold_c=C.emission_mat('mo_gold_c', '#D89A34' if not night else '#E0A040', 1.0))

    def coin_at(tag, pos, r):
        x, y, z = pos
        flat_disc('mo_coin_%s_o' % tag, (x, y, z), r, r, coinmm['gold_o'])
        flat_disc('mo_coin_%s_i' % tag, (x, y - 0.012, z), r * 0.70, r * 0.70, coinmm['gold_i'])
        flat_disc('mo_coin_%s_c' % tag, (x, y - 0.024, z), r * 0.26, r * 0.26, coinmm['gold_c'])

    # ---------------- cabin (left edge) ----------------
    bx, by, bz = P(0.105, 0.165, 0.35)
    bw, bd, bh = 2.05, 0.86, 1.34
    box('mo_wall', (bx, by, bz + bh / 2), (bw, bd, bh), m_wall, bevel=0.05)
    box('mo_found', (bx, by, bz + 0.06), (bw + 0.10, bd + 0.08, 0.12), m_trim, bevel=0.02)
    roof_prism('mo_roof', (bx, by, bz + bh - 0.02), 2.55, 1.05, 1.08, m_roof, bevel=0.045)
    box('mo_ridge', (bx, by, bz + bh + 1.03), (0.14, 1.12, 0.11), m_roof_d, bevel=0.03)
    cx = bx + 0.60
    box('mo_chim', (cx, by + 0.05, bz + bh + 0.78), (0.30, 0.34, 0.74), m_wall_d, bevel=0.035)
    box('mo_chimcap', (cx, by + 0.05, bz + bh + 1.17), (0.40, 0.42, 0.11), m_roof_d, bevel=0.03)
    fy = by - bd / 2.0 - 0.03
    box('mo_door', (bx - 0.48, fy - 0.03, bz + 0.54), (0.56, 0.10, 0.94), m_door, bevel=0.045)
    C.ellipsoid('mo_knob', (bx - 0.27, fy - 0.10, bz + 0.54), (0.05, 0.04, 0.05), m_gold, segs=18, rings=10)
    wx, wz = bx + 0.46, bz + 0.82
    box('mo_winframe', (wx, fy, wz), (0.66, 0.09, 0.60), m_trim, bevel=0.04)
    box('mo_glass', (wx, fy - 0.05, wz), (0.50, 0.08, 0.45), m_win, bevel=0.025)
    box('mo_mull_v', (wx, fy - 0.105, wz), (0.048, 0.05, 0.45), m_door, bevel=0.012)
    box('mo_mull_h', (wx, fy - 0.105, wz), (0.50, 0.05, 0.048), m_door, bevel=0.012)
    # little eave bunting on the gable
    fxm = bx + 0.02
    fys = by - bd / 2.0 - 0.05
    for k, off in enumerate((-0.92, -0.55, -0.18, 0.19, 0.56, 0.93)):
        fmat = (m_coral, m_flag_y, m_flag_g, m_trim, m_flag_y, m_coral)[k]
        tri_flag('mo_flag_%d' % k, (bx + off, fys, bz + bh + 0.02), 0.21, 0.19, fmat)
    # chimney smoke
    smoke_m = C.emission_mat('mo_smoke', '#FFF8EC' if not night else '#8C88B4', 0.92 if not night else 0.72)
    for k, (dx, dz, rx, rz) in enumerate(((0.02, 1.36, 0.13, 0.13), (0.13, 1.60, 0.19, 0.17), (0.29, 1.90, 0.25, 0.20))):
        C.ellipsoid('mo_smoke_%d' % k, (cx + dx, by + 0.02, bz + bh + dz), (rx, 0.10, rz), smoke_m, wobble=0.09, seed=70 + k * 2.3, segs=24, rings=12)

    # ---------------- market stall (right edge) ----------------
    sx, sy, sz = P(0.895, 0.170, 0.30)
    sw = 2.10
    box('mo_counter', (sx, sy, sz + 0.36), (sw, 0.62, 0.72), m_wood, bevel=0.05)
    box('mo_counter_top', (sx, sy - 0.02, sz + 0.76), (sw + 0.20, 0.76, 0.10), m_wood_l, bevel=0.04)
    box('mo_cloth', (sx - 0.08, sy - 0.355, sz + 0.38), (0.98, 0.05, 0.52), m_cream, bevel=0.02)
    flat_disc('mo_cloth_coin', (sx - 0.08, sy - 0.40, sz + 0.40), 0.075, 0.075, coinmm['gold_i'])
    for sgn in (-1, 1):
        box('mo_post_%d' % sgn, (sx + sgn * 0.99, sy, sz + 0.98), (0.13, 0.13, 1.96), m_wood_d, bevel=0.035)
    nst = 8
    pw = 0.268
    for i in range(nst):
        x = sx + (i - (nst - 1) / 2.0) * pw
        mat = m_coral if i % 2 == 0 else m_cream
        box('mo_awn_%d' % i, (x, sy - 0.14, sz + 1.84), (pw * 0.99, 1.02, 0.075), mat, rot=(math.radians(16), 0, 0), bevel=0.03)
        box('mo_val_%d' % i, (x, sy - 0.62, sz + 1.60), (pw * 0.99, 0.06, 0.20), mat, bevel=0.025)
    # lanterns at the awning corners
    for sgn in (-1, 1):
        lx, ly, lz = sx + sgn * 0.90, sy - 0.68, sz + 1.43
        C.tube('mo_lstr_%d' % sgn, [(lx, ly + 0.02, lz + 0.17), (lx, ly + 0.05, lz + 0.26)], [0.018, 0.018], m_wood_d, segs=8, steps=2)
        box('mo_lcap_%d' % sgn, (lx, ly, lz + 0.19), (0.15, 0.15, 0.055), m_wood_d, bevel=0.02)
        C.ellipsoid('mo_lant_%d' % sgn, (lx, ly, lz), (0.125, 0.125, 0.165), m_lant, wobble=0.05, seed=80 + sgn, segs=24, rings=14)
        C.ellipsoid('mo_ltass_%d' % sgn, (lx, ly, lz - 0.19), (0.05, 0.05, 0.07), m_coral, wobble=0.08, seed=81 + sgn, segs=16, rings=8)
        if night:
            C.point_light('mo_pl_lant_%d' % sgn, (lx, ly - 0.30, lz - 0.02), 17.0, '#FFC470', radius=0.45)
    # hanging wooden coin sign under the awning
    box('mo_sign', (sx, sy - 0.66, sz + 1.36), (0.68, 0.06, 0.42), m_wood_l, bevel=0.035)
    box('mo_signrim', (sx, sy - 0.635, sz + 1.36), (0.76, 0.05, 0.50), m_wood_d, bevel=0.03)
    flat_disc('mo_sign_coin', (sx, sy - 0.71, sz + 1.36), 0.155, 0.155, coinmm['gold_o'])
    flat_disc('mo_sign_coini', (sx, sy - 0.722, sz + 1.36), 0.108, 0.108, coinmm['gold_i'])
    flat_disc('mo_sign_coinc', (sx, sy - 0.734, sz + 1.36), 0.040, 0.040, coinmm['gold_c'])
    for dx in (-0.26, 0.26):
        C.tube('mo_sstr_%d' % int(dx * 100), [(sx + dx, sy - 0.66, sz + 1.57), (sx + dx, sy - 0.63, sz + 1.69)], [0.015, 0.015], m_wood_d, segs=8, steps=2)

    # goods on the counter
    jar1 = WC('mo_jar1', '#F2B24C' if not night else '#E8A650', dk=0.78, ltv=0.40, em=0.34 if not night else 0.72, rough=0.55, spec=0.18, mottle_scale=3.0, edge_fac=0.40, bump=0.05)
    jar2 = WC('mo_jar2', '#E56B5D' if not night else '#D86A68', dk=0.78, ltv=0.40, em=0.32 if not night else 0.66, rough=0.55, spec=0.18, mottle_scale=3.0, edge_fac=0.40, bump=0.05)
    pear = WC('mo_pear', '#A7C97C' if not night else '#7EA87E', dk=0.78, ltv=0.42, em=0.30 if not night else 0.44, rough=0.70, spec=0.12, mottle_scale=3.0, edge_fac=0.40, bump=0.06)
    C.ellipsoid('mo_jar1', (sx - 0.68, sy - 0.05, sz + 0.98), (0.145, 0.135, 0.175), jar1, wobble=0.05, seed=1.5, segs=24, rings=14)
    C.ellipsoid('mo_jar1_lid', (sx - 0.68, sy - 0.05, sz + 1.165), (0.105, 0.10, 0.055), m_cream, wobble=0.05, seed=2.2, segs=24, rings=10)
    C.ellipsoid('mo_jar2', (sx - 0.42, sy - 0.10, sz + 0.94), (0.11, 0.10, 0.14), jar2, wobble=0.05, seed=2.5, segs=24, rings=14)
    C.ellipsoid('mo_jar2_lid', (sx - 0.42, sy - 0.10, sz + 1.085), (0.085, 0.08, 0.045), m_trim, wobble=0.05, seed=3.2, segs=24, rings=10)
    C.ellipsoid('mo_apple1', (sx - 0.12, sy - 0.13, sz + 0.90), (0.12, 0.11, 0.115), jar2, wobble=0.06, seed=4.2, segs=22, rings=12)
    C.ellipsoid('mo_apple2', (sx + 0.07, sy - 0.07, sz + 0.90), (0.115, 0.11, 0.11), jar1, wobble=0.06, seed=5.2, segs=22, rings=12)
    C.ellipsoid('mo_pear', (sx + 0.25, sy - 0.11, sz + 0.92), (0.105, 0.10, 0.13), pear, wobble=0.07, seed=6.2, segs=22, rings=12)
    box('mo_smallcrate', (sx + 0.62, sy - 0.04, sz + 0.94), (0.34, 0.34, 0.26), m_wood_l, bevel=0.035)
    coin_at('counter1', (sx + 0.58, sy - 0.34, sz + 0.99), 0.095)
    coin_at('counter2', (sx + 0.70, sy - 0.36, sz + 0.93), 0.085)
    coin_at('counter3', (sx + 0.47, sy - 0.36, sz + 0.90), 0.082)

    # ---------------- bottom-left crates + coins + mushrooms ----------------
    c1x, c1y, c1z = P(0.050, 0.108, -2.35)
    box('mo_crate1', (c1x, c1y, c1z + 0.28), (0.76, 0.64, 0.56), m_wood, bevel=0.05)
    box('mo_crate1_rim', (c1x, c1y, c1z + 0.57), (0.82, 0.70, 0.08), m_wood_l, bevel=0.03)
    for k, dz in enumerate((-0.15, 0.0, 0.15)):
        box('mo_crate1_slat%d' % k, (c1x, c1y - 0.335, c1z + 0.28 + dz), (0.62, 0.035, 0.045), m_wood_d, bevel=0.012)
    coin_at('c1a', (c1x - 0.14, c1y - 0.42, c1z + 0.70), 0.128)
    coin_at('c1b', (c1x + 0.14, c1y - 0.43, c1z + 0.65), 0.116)
    coin_at('c1c', (c1x + 0.01, c1y - 0.46, c1z + 0.57), 0.120)
    c2x, c2y, c2z = P(0.112, 0.098, -2.28)
    box('mo_crate2', (c2x, c2y, c2z + 0.21), (0.56, 0.52, 0.42), m_wood_l, bevel=0.045)
    box('mo_crate2_rim', (c2x, c2y, c2z + 0.43), (0.62, 0.58, 0.07), m_wood, bevel=0.03)
    coin_at('c2a', (c2x - 0.05, c2y - 0.33, c2z + 0.55), 0.105)
    coin_at('c2b', (c2x + 0.15, c2y - 0.34, c2z + 0.50), 0.095)

    # ---------------- bottom-right crates + coins ----------------
    d1x, d1y, d1z = P(0.938, 0.100, -2.35)
    box('mo_crate3', (d1x, d1y, d1z + 0.24), (0.68, 0.58, 0.48), m_wood, bevel=0.05)
    box('mo_crate3_rim', (d1x, d1y, d1z + 0.49), (0.74, 0.64, 0.08), m_wood_l, bevel=0.03)
    for k, dz in enumerate((-0.12, 0.0, 0.12)):
        box('mo_crate3_slat%d' % k, (d1x, d1y - 0.305, d1z + 0.24 + dz), (0.55, 0.035, 0.04), m_wood_d, bevel=0.012)
    coin_at('d1a', (d1x - 0.12, d1y - 0.36, d1z + 0.60), 0.118)
    coin_at('d1b', (d1x + 0.12, d1y - 0.38, d1z + 0.56), 0.108)
    coin_at('d1c', (d1x + 0.00, d1y - 0.40, d1z + 0.47), 0.112)
    d2x, d2y, d2z = P(0.878, 0.094, -2.42)
    coin_at('d2a', (d2x, d2y - 0.06, d2z + 0.13), 0.105)
    coin_at('d2b', (d2x + 0.19, d2y - 0.10, d2z + 0.10), 0.095)

    # ---------------- mushrooms + flowers + tufts at the bottom corners ----------------
    mm_coral = mushroom_mm('mo_mc', '#E8795A', night)
    mm_apri = mushroom_mm('mo_ma', '#F0A65E', night)
    C.make_mushroom('mo_mush_L1', tuple(P(0.186, 0.108, -2.55)), 0.33, 0.28, mm_coral, rng, tilt=(0.06, -0.10), n_spots=6)
    C.make_mushroom('mo_mush_L2', tuple(P(0.210, 0.100, -2.68)), 0.21, 0.17, mm_coral, rng, tilt=(-0.05, 0.12), n_spots=5)
    C.make_mushroom('mo_mush_R1', tuple(P(0.846, 0.106, -2.55)), 0.30, 0.25, mm_apri, rng, tilt=(-0.05, 0.10), n_spots=6)
    C.make_mushroom('mo_mush_R2', tuple(P(0.826, 0.098, -2.68)), 0.19, 0.16, mm_apri, rng, tilt=(0.06, -0.10), n_spots=5)

    m_daisy = flower_mm('mo_daisy', '#FFF9EC', '#F6C84C', night)
    m_peach = flower_mm('mo_peach', '#FFC59B', '#FBE08A', night)
    m_pink = flower_mm('mo_pink', '#F7B9C8', '#FBE08A', night)
    m_blue = flower_mm('mo_blue', '#A9CFEE', '#FFE08A', night)
    fmap = dict(daisy=m_daisy, peach=m_peach, pink=m_pink, blue=m_blue)
    flowers = [
        (0.148, 0.140, -2.22, 0.56, 0.98, 'daisy', 5), (0.174, 0.152, -2.15, 0.68, 1.04, 'peach', 6),
        (0.160, 0.098, -2.36, 0.34, 0.72, 'blue', 5), (0.856, 0.138, -2.22, 0.58, 1.00, 'daisy', 5),
        (0.882, 0.152, -2.15, 0.70, 1.04, 'pink', 6), (0.800, 0.100, -2.38, 0.36, 0.74, 'daisy', 5),
    ]
    for i, (u, vb, fr, h, sz, key, pt) in enumerate(flowers):
        add_flower('mo_fl%d' % i, u, vb, fr, h, sz, fmap[key], rng, petals=pt)
    tuft_m1 = WC('mo_tuft1', '#6E9A6A' if not night else '#3A6070', dk=0.80, ltv=0.48, em=0.16 if not night else 0.24, mottle_scale=3.0, edge_fac=0.40, bump=0.05)
    tuft_m2 = WC('mo_tuft2', '#86AE72' if not night else '#4A7A82', dk=0.80, ltv=0.48, em=0.16 if not night else 0.24, mottle_scale=3.0, edge_fac=0.40, bump=0.05)
    for i, (u, v, fr) in enumerate(((0.020, 0.105, -2.30), (0.100, 0.086, -2.42), (0.236, 0.085, -2.40), (0.988, 0.104, -2.30), (0.790, 0.084, -2.42), (0.972, 0.088, -2.38), (0.332, 0.068, -2.4), (0.668, 0.070, -2.4))):
        tuft('mo_tuft_%d' % i, u, v, fr, tuft_m1, tuft_m2, rng, n=3, span=0.48, h=0.40, w=0.10)

    # ---------------- sky + butterflies ----------------
    stars = [(0.30, 0.93, 1.0), (0.37, 0.85, 0.8), (0.44, 0.95, 0.9), (0.52, 0.88, 0.8), (0.60, 0.94, 1.0), (0.67, 0.85, 0.8),
             (0.72, 0.94, 0.9), (0.34, 0.79, 0.7), (0.47, 0.80, 0.8), (0.58, 0.79, 0.7), (0.66, 0.80, 0.8), (0.40, 0.975, 0.8),
             (0.68, 0.975, 0.8), (0.27, 0.87, 0.7), (0.50, 0.84, 0.7)]
    sky_decor(night, rng, stars, sun_u=0.775, sun_v=0.868, clouds=((0.345, 0.932), (0.605, 0.950)),
              halo_stops=[(0.0, '#1F1C38'), (0.10, '#262447'), (0.30, '#514E84'), (0.50, '#A99BC4'), (0.70, '#FFE4B4'), (0.90, '#FFF2C8')])
    bfly = butterfly_mm('mo_bf', night)
    C.make_butterfly('mo_bfly1', tuple(P(0.242, 0.565, -3.2)), 0.54, bfly, rng, rot_z=0.24)
    C.make_butterfly('mo_bfly2', tuple(P(0.782, 0.560, -3.2)), 0.50, bfly, rng, rot_z=-0.28)

    # ---------------- night: fireflies + warm point lights ----------------
    if night:
        ff_a = C.emission_mat('mo_ff_a', '#FFE08A', 3.0)
        ff_b = C.emission_mat('mo_ff_b', '#FFD078', 2.2)
        ffs = [(0.045, 0.500, 0.062, 0), (0.085, 0.420, 0.055, 1), (0.130, 0.470, 0.050, 0), (0.222, 0.405, 0.056, 1), (0.252, 0.255, 0.052, 0),
               (0.190, 0.320, 0.046, 1), (0.960, 0.560, 0.060, 0), (0.985, 0.460, 0.050, 1), (0.842, 0.440, 0.052, 0), (0.800, 0.360, 0.048, 1),
               (0.822, 0.560, 0.044, 0), (0.310, 0.660, 0.046, 1), (0.690, 0.670, 0.048, 0)]
        for i, (u, v, rr, w) in enumerate(ffs):
            C.make_firefly('mo_ff_%d' % i, tuple(P(u, v, -3.0 if i % 2 == 0 else -2.7)), rr, ff_a if w == 0 else ff_b)
        C.point_light('mo_pl_win', (wx, fy - 0.55, wz), 11.0, '#FFCF80', radius=0.45)
        C.point_light('mo_pl_under', (sx, sy - 0.55, sz + 1.28), 13.0, '#FFC878', radius=0.50)
        C.point_light('mo_pl_coinsL', tuple(P(0.060, 0.24, -2.05)), 6.0, '#FFD08A', radius=0.50)
        C.point_light('mo_pl_coinsR', tuple(P(0.935, 0.24, -2.05)), 6.0, '#FFD08A', radius=0.50)


def build_scene(which, night):
    global FR
    C.purge_scene()
    C.TIME = 'night' if night else 'day'
    C.NIGHT = night
    C.MATS = {}
    C.RNG = None
    FR = make_fr()
    C.apply_camera(FR)
    rng = random.Random(SEED + (701 if which == 'llk' else 811))
    lights_bg(night)
    if which == 'llk':
        build_llk(night, rng)
    else:
        build_monopoly(night, rng)
    bpy.context.view_layer.update()


def blender_main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--which', default='llk,monopoly')
    ap.add_argument('--times', default='day,night')
    ap.add_argument('--res', default='1600x1000')
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--threads', type=int, default=7)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--no-blend', action='store_true')
    ap.add_argument('--no-post', action='store_true')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    w, h = [int(x) for x in args.res.lower().split('x')]
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(FINAL, exist_ok=True)
    os.makedirs(SIZES, exist_ok=True)
    os.makedirs(BLEND, exist_ok=True)
    for which in [x.strip() for x in args.which.split(',') if x.strip()]:
        for tm in [x.strip() for x in args.times.split(',') if x.strip()]:
            night = (tm == 'night')
            t0 = time.time()
            build_scene(which, night)
            # build_scene() purges the scene (factory reset), so render/colour settings must be applied AFTER it
            C.configure_render(max(w, h), args.samples, threads=args.threads)
            sc = bpy.context.scene
            sc.view_settings.view_transform = 'Standard'
            sc.view_settings.look = 'None'
            sc.view_settings.exposure = 0.0
            sc.view_settings.gamma = 1.0
            sc.render.resolution_x = w
            sc.render.resolution_y = h
            sc.render.resolution_percentage = 100
            sc.render.film_transparent = False
            sc.render.image_settings.color_mode = 'RGBA'
            sc.render.image_settings.color_depth = '8'
            sc.render.image_settings.compression = 15
            if args.preview:
                raw = os.path.join(WORK, 'preview', 'bg_%s_%s_raw.png' % (which, tm))
                out = os.path.join(WORK, 'preview', 'bg_%s_%s.png' % (which, tm))
            else:
                raw = os.path.join(WORK, 'raw', 'bg_%s_%s_raw.png' % (which, tm))
                out = os.path.join(FINAL, 'bg_%s_%s.png' % (which, tm))
            os.makedirs(os.path.dirname(raw), exist_ok=True)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            sc.render.filepath = raw
            bpy.ops.render.render(write_still=True)
            render_s = round(time.time() - t0, 2)
            blend_s = None
            bp = None
            if not args.preview and not args.no_blend:
                tb = time.time()
                bp = os.path.join(BLEND, 'g2_bg_%s_%s.blend' % (which, tm))
                bpy.ops.wm.save_as_mainfile(filepath=bp)
                blend_s = round(time.time() - tb, 2)
            post_s = 0.0
            post_stats = None
            if not args.no_post:
                tp = time.time()
                cmd = [VENV_PY, SCRIPT, '--post', '--raw', raw, '--out', out, '--subject', which, '--time', tm, '--work', WORK]
                cmd += ['--preview'] if args.preview else ['--sizes']
                r = subprocess.run(cmd, capture_output=True, text=True)
                post_s = round(time.time() - tp, 2)
                if r.returncode != 0:
                    print('POST_FAIL', r.stdout[-1200:], r.stderr[-2500:])
                    raise RuntimeError('post failed')
                for line in r.stdout.splitlines():
                    if line.startswith('POST_STATS '):
                        post_stats = json.loads(line[len('POST_STATS '):])
            total = round(time.time() - t0, 2)
            rec = dict(subject=which, time=tm, res=[w, h], samples=args.samples, threads=args.threads,
                       render_s=render_s, blend_s=blend_s, post_s=post_s, total_s=total, raw=raw, final=out,
                       preview=bool(args.preview), blend=bp, stats=post_stats)
            key = '%s_%s_%s' % (which, tm, 'preview' if args.preview else 'final')
            _merge_json(os.path.join(WORK, 'timings.json'), {key: rec})
            print('BG2_RENDER %s %s render=%.2fs post=%.2fs total=%.2fs -> %s' % (which, tm, render_s, post_s, total, out))
    print('BG2_DONE')


if __name__ == '__main__':
    blender_main()
