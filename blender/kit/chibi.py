"""SD 두상과 머리카락. 얼굴은 코와 입술을 새기지 않은 매끈한 면으로 두고 그림이 표정을 맡는다."""
import math
import numpy as np
from . import face as fc
from .geo import A, TAU, curve, lerp, norm, rad, smooth
from .paint import hexc, lab, rgb, mix, noise
from .sculpt import Field


# ── 형태: 타원체를 부드럽게 합친 거리장을 중심에서 훑어 반지름 표로 만든다 ──
def _ell(p, c, r):
    q = p - A(*c); r = A(*(r if isinstance(r, (tuple, list)) else (r, r, r))); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def star(hc, R, blobs, k=0.16, front=None, cut=(), na=168, ne=96, tmax=2.4):
    """blobs: (중심, 반지름[, 섞는 폭]). front는 얼굴을 살짝 눌러 펴는 평면의 거리, cut은 파내는 타원체."""
    az = np.linspace(-math.pi, math.pi, na + 1); el = np.linspace(-math.pi / 2, math.pi / 2, ne + 1); a, e = np.meshgrid(az, el, indexing='ij'); D = np.stack([np.cos(e) * np.sin(a), -np.cos(e) * np.cos(a), np.sin(e)], -1)
    def sd(t):
        p = D * t[..., None]; d = _ell(p, *blobs[0][:2])
        for b in blobs[1:]:
            for s in ((1, -1) if abs(b[0][0]) > 1e-6 else (1,)):
                q = _ell(p, (b[0][0] * s, *b[0][1:]), b[1]); kk = b[2] if len(b) > 2 else k; h = np.clip(0.5 + 0.5 * (d - q) / kk, 0, 1); d = d * (1 - h) + q * h - kk * h * (1 - h)
        if front:
            q = (-p[..., 1] - front) * 0.98; h = np.clip(0.5 - 0.5 * (d - q) / 0.16, 0, 1); d = d * (1 - h) + q * h + 0.16 * h * (1 - h)
        for b in cut:
            for s in ((1, -1) if abs(b[0][0]) > 1e-6 else (1,)):
                q = -_ell(p, (b[0][0] * s, *b[0][1:]), b[1]); kk = b[2] if len(b) > 2 else 0.10; h = np.clip(0.5 - 0.5 * (d - q) / kk, 0, 1); d = d * (1 - h) + q * h + kk * h * (1 - h)
        return d
    T = np.linspace(tmax, 0.05, 150); hi = np.full(a.shape, tmax); lo = np.full(a.shape, 0.05); done = np.zeros(a.shape, bool); prev = np.full(a.shape, tmax)
    for t in T:
        m = (sd(np.full(a.shape, t)) < 0) & ~done; lo = np.where(m, t, lo); hi = np.where(m, prev, hi); done |= m; prev = np.where(done, prev, t)
    for _ in range(18):
        mid = (lo + hi) / 2; ins = sd(mid) < 0; lo = np.where(ins, mid, lo); hi = np.where(ins, hi, mid)
    r = (lo + hi) / 2 * R; r[-1] = r[0]; r[:, 0] = r[:, 0].mean(); r[:, -1] = r[:, -1].mean(); return Field(A(*hc), az, el, r, 'star')


HUMAN = dict(blobs=[((0, .05, .12), (.98, .96, .92)), ((0, -.12, -.28), (.90, .80, .58), .20), ((0, -.42, -.62), (.43, .43, .27), .34)], front=.90)
SHAPES = {
    'human': HUMAN,
    'round': dict(blobs=[((0, .03, .02), (1.00, .96, .94)), ((0, -.10, -.28), (.94, .84, .62), .2)], front=.92),
    'skull': dict(blobs=[((0, .06, .14), (1.02, 1.00, .92)), ((0, -.24, -.30), (.82, .68, .46), .16), ((0, -.42, -.62), (.52, .44, .30), .14)], front=.94),
}


def grid(u):
    """얼굴 앞쪽에 정점을 더 준다."""
    return np.interp(u, [0, 0.10, 0.90, 1], [0, 0.20, 0.80, 1])


def on_front(H, x, z, off=0.0):
    """정면에서 본 (x, z)에 해당하는 표면의 점."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); r = np.full(x.shape, float(np.nanmax(H.R)))
    for _ in range(24):
        y = np.sqrt(np.maximum(r**2 - x**2 - z**2, (0.05 * r) ** 2)); r = r * 0.45 + 0.55 * H.r(np.arctan2(x, y), np.arctan2(z, np.hypot(x, y)))
    y = np.sqrt(np.maximum(r**2 - x**2 - z**2, 0)); P = np.stack([x, -y, z], -1); return H.c + P * ((r + off) / np.maximum(r, 1e-6))[..., None]


# ── 살결 ─────────────────────────────────────────
SKIN = {'#ecd8cc': '#ffe4d6', '#f2c49c': '#ffd6b4', '#c98d5f': '#dd9d6c'}


def flesh(c, base, tint=None):
    """맑은 살결: 위에서 내리는 부드러운 빛, 분홍 기가 도는 그늘, 앞머리 밑 그림자. 얼룩과 붓결은 없다."""
    b = hexc(base); L = lab(b); sh = rgb(L * [0.86, 1.25, 1.10] + [0, 0.030, 0.008]); sh2 = rgb(L * [0.74, 1.35, 1.10] + [0, 0.045, 0.004]); hi = rgb(L * [1.0, 0.7, 0.8] + [0.035, 0, 0.004]); hc, R = A(*c.hc), c.R; cover = bool(c.L.get('hair') and c.L['hair'] != 'none') or c.L.get('hat') in ('hood', 'miner', 'jester', 'mitre', 'kettle', 'straw', 'veil', 'plume', 'witch')
    def f(px, col=None):
        p = (px.P - hc) / R; n = px.N; l = 0.5 + 0.5 * (n @ np.array([0.0, -0.42, 0.907])); r = mix(sh, b, smooth(0.20, 0.60, l)); r = mix(r, hi, smooth(0.72, 1.0, l) * 0.55)
        r = mix(r, sh2, smooth(-0.66, -0.98, p[:, 2]) * 0.55 * (p[:, 1] < 0.2)); r = mix(r, sh, smooth(0.70, 1.02, np.abs(p[:, 0])) * 0.55)
        if cover:
            r = mix(r, sh, smooth(0.16, 0.40, p[:, 2]) * 0.75); r = mix(r, sh2, smooth(0.34, 0.62, p[:, 2]) * 0.8)
        return r
    return f


def plate_w(V):
    return np.interp(V, [0, .10, .25, .45, 1], [.50, .68, .90, 1.0, 1.0])


def head(c, shape='human', wide=1.0, nu=30, nv=18, over=None, mat='body', extra=None, plate=(-.80, .80, -.80, .34), lids=True, plate_flat=False):
    """두상 + 얼굴 판 + 눈꺼풀. 얼굴 판은 두상 앞에 살짝 떠 있는 조각으로, 텍셀을 촘촘히 받는다."""
    R, hc = c.R, c.hc; S = SHAPES[shape] if isinstance(shape, str) else shape; c.hf = H = star(hc, R, **S); f = c.L['face']; img = fc.draw(f, wide=wide); ov = fc.overlay(img, hc, R); base = over or flesh(c, f['base']['c']); two = lambda px, col: ov(px, base(px, col)); clean = dict(stroke=14, clean=True)
    fn = lambda U, V: H.at((U - .5) * TAU, (V - .5) * math.pi); c.new(mat, 'head', dens=.75, name='head', over=base if plate else two, **clean).surface(fn, nu, nv, closed=True, p0=True, p1=True, uw=grid)
    if plate:
        x0, x1, z0, z1 = plate; c.new(mat, 'head', dens=2.35, late=True, name='plate', over=two, sharp=True, **clean).surface(lambda U, V: on_front(H, lerp(x0, x1, U) * (plate_w(V) if not plate_flat else 1 - .12 * np.abs(V * 2 - 1) ** 3) * R, lerp(z0, z1, V) * R, R * .010 * np.clip(np.minimum(np.minimum(U, 1 - U) * 9, np.minimum(V, 1 - V if plate_flat else V) * 9), .15, 1)), 14, 11)
    st = f.get('eye', 'round')
    if lids and st not in ('glow', 'socket', 'button') and f.get('mark') != 'visor':
        o = fc.layout(f, wide); w = o['w']; cl = fc.overlay(fc.draw(f, True, wide=wide), hc, R, front=9); zt, zb = (1.30, -1.24) if st in fc.SHAPE else (1.20, -1.24)
        def edge(V):  # 눈을 덮는 둥근 네모
            return (1 - np.abs(V * 2 - 1) ** 3.2) ** (1 / 3.2)
        def lid(U, V):
            q = (U * 2 - 1) * 1.22 * np.maximum(edge(V * .98 + .01), .30); return on_front(H, (o['x'] + q * w) * R, (o['z'] + lerp(zt, zb, V) * w) * R, R * .022)
        c.eye = (o['x'] * R, (o['z'] + zt * w) * R); c.new(mat, 'lid', mirror=True, late=True, dens=1.6, name='lid', over=lambda px, col: cl(px, base(px, col)), **clean).surface(lid, 6, 5, flip=True)
    if extra:
        extra(H)
    return H


# ── 머리카락 ─────────────────────────────────────────
def lock(c, pts, w, t, back, bone='head', mat='hair', nu=8, nv=8, prof=(.42, .92, 1.0, .58, 0.0), keys=(0, .24, .48, .78, 1), **o):
    """머리 타래: 겉은 둥글고 속은 납작하다. 넓게 부풀었다가 뾰족하게 모인다."""
    sec = lambda th, v: 1 - .42 * np.clip(-np.sin(th), 0, 1) ** 1.5
    return c.new(mat, bone, **{'dens': .85, 'clean': True, **o}).tube(pts, [(max(w * k, .0012), max(t * (k ** .75), .0012)) for k in prof], nu=nu, nv=nv, back=back, rkeys=keys, sect=sec, up=4)


def out(a, z=0.0):
    return norm(A(math.sin(a), -math.cos(a), z))


def flow(c, az, el, lift, n=None):
    """두피를 따라가는 길. az, el, lift는 같은 길이의 목록(도, 도, 머리 반지름 배율)."""
    m = n or 6; t = np.linspace(0, 1, m); k = np.linspace(0, 1, len(az)); I = lambda v: np.array([curve(list(zip(k, v)), x) for x in t], float).reshape(-1); a, e, l = np.radians(I(az)), np.radians(I(el)), I(lift); H = c.hf; P = H.at(a, np.maximum(e, rad(-40)), 0) - A(*c.hc)
    return A(*c.hc) + P * l[:, None]


def cap(c, front=34, side=2, back=-30, k=1.10, lobes=13, top=1.03):
    """두피를 덮는 머리 껍질. 정수리에서 퍼지는 결을 골로 판다."""
    f, s, b = rad(front), rad(side), rad(back); H = c.hf
    def line(az):
        a = np.abs((az + math.pi) % TAU - math.pi); return np.interp(a, [0, rad(40), rad(74), rad(100), rad(140), math.pi], [f, f * .9, lerp(f, s, .6), s, lerp(s, b, .75), b])
    def fn(U, V):
        az = (U - .5) * TAU; e0 = line(az); el = e0 + (math.pi / 2 - e0) * V; r = np.clip(V / .14, 0, 1); kk = 1 + (k - 1) * np.sqrt(1 - (1 - r) ** 2) * (1 + (top - 1) * V / max(k - 1, .01) * .5) - .012 * np.abs(np.sin(az * lobes / 2 + V * 1.6 + .5 * np.sin(az * 3))) ** 5 * (1 - V) ** .6; return A(*c.hc) + (H.at(az, el) - A(*c.hc)) * kk[..., None]
    return c.new('hair', 'head', dens=.8, name='cap', clean=True, whorl=lobes).surface(fn, 28, 8, closed=True, p1=True)


def fringe(c, tips, top=70, part=0, w=.30, t=.13, lift=(1.06, 1.19, 1.17), root=.40):
    """앞머리. tips: (끝 방위, 끝 고도, 너비 배율, 휘는 정도[, 두께 더하기])."""
    R = c.R
    for i, q in enumerate(tips):
        a1, e1, k, bend = q[:4]; up = q[4] if len(q) > 4 else 0; a0 = part + (a1 - part) * root; am = part + (a1 - part) * .86 + bend * .4
        lock(c, flow(c, [a0, am, a1 + bend], [top - abs(a1 - part) * .10, lerp(top, e1, .52), e1], [lift[0], lift[1] + up, lift[2] + up]), R * w * k, R * t, tuple(out(rad(a1 * .9), .25)), seed=i + 3)


def side(c, x=.93, y=-.36, z=-.80, w=.21, t=.11, curl=.0, z0=.42, second=True, bone='head'):
    """얼굴 양옆을 감싸는 옆머리. 얼굴을 갸름하게 잡아 준다."""
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R
    lock(c, [at(.62, -.62, z0 + .22), at(x * 1.06, y - .20, z0 - .16), at(x * 1.13, y - .10, lerp(z0, z, .55)), at(x * 1.02 + curl * .10, y - .16, z)], R * w, R * t, (.82, -.57, 0), mirror=True, nv=8, bone=bone)
    if second:
        lock(c, [at(.74, -.36, z0 + .20), at(x * 1.16, y + .12, z0 - .18), at(x * 1.22, y + .22, lerp(z0, z, .50)), at(x * 1.10 - curl * .06, y + .24, z * .86)], R * w * 1.05, R * t, (.95, -.30, 0), mirror=True, nv=8, bone=bone)


def nape(c, n=7, el=-34, w=.36, t=.15, spread=118, top=46, lift=(1.05, 1.18, 1.16), flick=0.0, seed=0):
    """짧은 뒷머리."""
    R = c.R; r = np.random.default_rng(seed + 5)
    for ring, (tp, e1, m, off) in enumerate(((top + 14, el * .30 + 10, n - 1, .5), (top - 12, el, n, 0))):
        for i in range(m):
            x = ((i + (off if m > 1 else 0)) / (n - 1) - .5) * 2; a = 180 + x * spread + r.uniform(-5, 5); tw = r.uniform(-9, 9); k = 1 if ring else .94
            lock(c, flow(c, [180 + (a - 180) * .55, a * .5 + (180 + (a - 180) * .9) * .5, a + x * 6 + tw], [tp, lerp(tp, e1, .55), e1 + r.uniform(-9, 5)], [lift[0], lift[1] + .03 * (1 - ring), lift[2] + flick + .03 * (1 - ring)]), R * w * k, R * t, tuple(out(rad(a), .1)), seed=40 + ring * 10 + i)


def _chain(c, name, pts, stiff=26, grav=5, drag=.16):
    from .human import chain_bones
    chain_bones(c, name, 'head', pts); c.springs.append(dict(bones=[f'{name}{i + 1}' for i in range(len(pts) - 1)], stiff=stiff, drag=drag, grav=grav))


def _hairdo(c, style, **o):
    """머리 모양. 얼굴형을 잡는 앞머리와 옆머리를 먼저 놓고 뒷머리로 부피를 채운다."""
    from .human import chain_w
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; hat = c.L.get('hat'); cover = hat in ('plume', 'kettle', 'hood', 'witch', 'jester', 'miner', 'mitre', 'straw', 'veil'); hood = hat == 'hood'; tp = 46 if cover else 72; sd = len(c.id) * 3 + ord(c.id[0]); k = 1.07 if cover else 1.10; lf = (1.04, 1.13, 1.16) if cover else (1.07, 1.19, 1.20); fw = .31
    if style not in ('spiky', 'mane'):
        cap(c, k=k, lobes=13)
    F = dict(
        full=[(-62, -14, .80, -4), (-40, 2, .98, -5), (-17, 6, 1.10, -7, .02), (6, 3, .92, -5, .05), (24, 7, 1.02, 6, .01), (46, 0, .95, 5, .03), (66, -14, .78, 4)],
        sweep=[(-60, -20, .92, -6), (-34, -6, 1.10, -13, .02), (-9, 1, 1.18, -15, .04), (17, 8, 1.05, -13, .02), (42, 9, .95, 6, .02), (63, -12, .82, 4)],
        part=[(-62, -24, .92, -5), (-40, -9, 1.12, -10, .02), (-18, 6, 1.05, -11, .04), (17, 5, 1.10, 12, .04), (41, -9, 1.12, 10, .02), (62, -24, .92, 5)],
        wild=[(-60, -14, .88, -9, .03), (-37, -2, 1.0, -10, .04), (-15, 6, 1.08, -9, .06), (7, -5, .92, 6, .08), (31, 4, 1.0, 11, .04), (57, -10, .88, 9, .03)])
    kind = {'long': 'part', 'bob': 'full', 'short': 'sweep', 'pony': 'sweep', 'twin': 'full', 'braid': 'part', 'spiky': 'wild'}.get(style, 'full'); kind = {'solarian': 'sweep', 'leviatte': 'sweep', 'lumiere': 'full', 'morrigelle': 'sweep'}.get(c.id, kind)
    if c.L.get('beard'):  # 노인은 이마를 드러낸다
        F[kind] = [(q[0], q[1] + 17, *q[2:]) for q in F[kind]]
    if style != 'mane':
        fringe(c, F[kind], top=tp, w=fw, lift=lf, part={'sweep': 26}.get(kind, 0) if kind == 'sweep' else 0)
    if style == 'long':
        side(c, z=-1.34, w=.20, curl=.4); L = o.get('len', 2.6); _chain(c, 'hairB', [at(0, .92, -.05), at(0, 1.12, -.05 - L * .30), at(0, 1.10, -.05 - L * .62), at(0, 1.02, -.05 - L * .95)])
        r = np.random.default_rng(sd)
        for ring, m in ((0, 6), (1, 7)):  # 바깥 겹과 속 겹
            for i in range(m):
                x = (i / (m - 1) - .5) * 2; a = math.pi - x * rad(96 - 8 * ring) + r.uniform(-.06, .06); d = out(a); T = A(d[1], -d[0], 0); q = 1 - .08 * ring; dn = L * (1 - .10 * abs(x) + (.09 if i % 2 else 0) - .04 * ring + r.uniform(-.05, .05)); wv = (.15 if (i + ring) % 2 else -.15) * r.uniform(.7, 1.2); sq = A(.94, 1.06, 1)
                lock(c, [hc + (d * .50 + A(0, 0, .86)) * R, hc + (d * 1.11 * q + A(0, 0, .22)) * R, hc + (d * sq * 1.13 * q + T * wv * .5 + A(0, 0, -.55)) * R, hc + (d * A(.90, 1.15, 1) * q - T * wv + A(0, 0, -.62 - dn * .40)) * R, hc + (d * A(.92, 1.26, 1) * q + T * wv * 1.5 + A(0, 0, -.50 - dn * .84)) * R], R * r.uniform(.40, .48), R * .15, tuple(d), bone=chain_w('hairB', 3, 'head', .34), nu=8, nv=11, prof=(.45, .92, 1, .78, 0), keys=(0, .22, .48, .80, 1), seed=80 + i + ring * 20)
    elif style == 'bob':
        side(c, z=-.88, w=.25, curl=-.6)
        r = np.random.default_rng(sd)
        for ring, m in ((0, 7), (1, 8)):
            for i in range(m):
                x = (i / (m - 1) - .5) * 2; a = math.pi - x * rad(102 - 8 * ring) + r.uniform(-.08, .08); d = out(a); T = A(d[1], -d[0], 0); q = 1.0 - .07 * ring; tw = r.uniform(-.16, .16); z = -.86 - .16 * ring + r.uniform(-.10, .06)
                lock(c, [hc + (d * .55 + A(0, 0, .84)) * R, hc + (d * 1.11 * q + A(0, 0, .26)) * R, hc + (d * 1.18 * q + T * tw * .4 + A(0, 0, -.34)) * R, hc + (d * (.98 if ring else 1.08) * q + T * tw * 1.6 + A(0, 0, z)) * R], R * r.uniform(.36, .46), R * .16, tuple(d), nv=9, seed=40 + i + ring * 20)
    else:
        if style == 'short':
            side(c, z=-.62 if not hood else -.80, w=.19); nape(c, 7, -36, .38, seed=sd, top=tp - 14 if cover else 50)
        elif style != 'spiky' and style != 'mane':
            side(c, z=-1.05 if style in ('twin', 'pony') else -.80, w=.18, curl=.5); nape(c, 7, -30, .38, seed=sd, top=tp - 12 if cover else 52, flick=-.05)
    if style == 'pony':
        c.new('leather', 'head', dens=.7).tube([at(0, .94, .56), at(0, 1.16, .66)], [R * .19, R * .19], nu=10, nv=2); _chain(c, 'hairB', [at(0, 1.05, .60), at(0, 1.46, .28), at(0, 1.52, -.40), at(0, 1.34, -1.15)])
        for i, (x, w, y) in enumerate(((0, .36, .14), (-.22, .30, 0), (.22, .30, 0), (0, .30, -.12))):
            lock(c, [at(x * .3, 1.04, .64), at(x, 1.46 + y, .52), at(x * 1.7, 1.56 + y, -.26), at(x * 1.0, 1.30 + y * .5, -1.30 + abs(x))], R * w, R * .22, (0, 1, .1), bone=chain_w('hairB', 3, 'head', .06), nv=10, prof=(.40, 1, 1, .72, 0), seed=120 + i)
    if style == 'twin':
        for q, p in (('L', 1), ('R', -1)):
            _chain(c, f'hair{q}', [at(p * .98, .14, .50), at(p * 1.50, .18, .30), at(p * 1.68, .20, -.55), at(p * 1.50, .12, -1.50)])
        c.new(o.get('tie', 'glow'), 'head', mirror=True, dens=.9).ell(at(1.07, .14, .52), (R * .16, R * .21, R * .21), 10, 8)
        for i, (y, w, z) in enumerate(((0, .36, -1.75), (-.20, .27, -1.40), (.20, .27, -1.45))):
            lock(c, [at(1.04, .14 + y * .3, .52), at(1.52, .16 + y, .46), at(1.80, .18 + y * 1.4, -.40), at(1.42 + .10 * (i == 1), .10 + y, z)], R * w, R * .23, (.9, .2, .2), bone=chain_w('hairL', 3, 'head', .08), nv=10, prof=(.40, 1, 1.02, .74, 0), mirror=True, seed=130 + i)
    if style == 'braid':
        from .human import C  # noqa: F401  (땋은 머리는 뼈 이름을 그대로 쓴다)
        P = [at(0, .98, -.10), at(0, 1.18, -.62), at(0, 1.22, -1.20), at(0, 1.14, -1.80)]; _chain(c, 'hairB', P); Q = np.array(P)
        for i in range(7):
            t = i / 7 * 3; j = min(2, int(t)); q = Q[j] + (Q[j + 1] - Q[j]) * (t - j); b = f'hairB{j + 1}'; s = 1.12 - i * .06
            for sg, dz in ((1, .10), (-1, 0)):
                lock(c, [q + A(.15 * sg, .02, .10 + dz) * R * s, q + A(.12 * sg, .13, -.12 + dz) * R * s, q + A(-.10 * sg, .07, -.34 + dz) * R * s], R * .19 * s, R * .15 * s, (0, 1, 0), bone=b, nv=5, prof=(.5, 1, 1, .8, .2), seed=140 + i + (sg > 0) * 10)
        c.new('metal', 'hairB3', dens=.7).tube([at(0, 1.18, -1.66), at(0, 1.17, -1.82)], [R * .11, R * .11], nu=8, nv=2); lock(c, [at(0, 1.17, -1.78), at(0, 1.22, -1.98), at(0, 1.10, -2.22)], R * .16, R * .13, (0, 1, 0), bone='hairB3', nv=5, seed=160)
    if style == 'mane':  # 짐승의 갈기: 이마에서 목덜미로 겹겹이 흐른다
        r = np.random.default_rng(sd)
        for ring, (e0, n, l, w, sp) in enumerate(((74, 5, .52, .26, 62), (62, 7, .62, .30, 150), (24, 8, .66, .32, 190), (-10, 9, .62, .32, 220))):
            for i in range(n):
                x = (i / (n - 1) - .5); a = math.pi + x * rad(sp) if ring else x * rad(sp); p = c.hf.at(a, rad(e0), 0); d = norm(p - hc); s = l * R * r.uniform(.9, 1.15); lift = A(0, .55 if ring else .30, .30 - .30 * ring) * s; lock(c, [p - d * R * .10, p + d * s * .34 + lift * .20, p + d * s * .52 + lift * .75, p + d * s * .46 + lift * 1.35 + A(0, 0, -.18 * ring) * s], R * w, R * .15, tuple(norm(A(0, 0, .8) + d * .7)), nv=7, prof=(.60, 1, .92, .55, 0), seed=60 + ring * 10 + i)
    if style == 'spiky':
        cap(c, front=30, side=0, back=-28, k=1.08); side(c, z=-.58, w=.17); r = np.random.default_rng(sd)
        for ring, (el, n, ln, w) in enumerate(((66, 6, .74, .36), (40, 11, .70, .38), (14, 12, .60, .38), (-10, 12, .52, .36), (-32, 11, .40, .32))):
            for i in range(n):
                a = (i + .5 * (ring % 2)) / n * TAU; fr = math.cos(a)
                if fr > ((2, .42, .36, .20, .02)[ring]):
                    continue
                e = rad(el); p = c.hf.at(a, e, 0); d = norm(p - hc); s = ln * R * r.uniform(.92, 1.14); lift = A(0, .42, (.62, .42, .12, -.22, -.55)[ring]) * s; lock(c, [p - d * R * .16, p + d * s * .36 + lift * .10, p + d * s * .78 + lift * .42, p + d * s * .92 + lift * 1.05], R * w, R * .18, tuple(norm(A(0, 0, .9) + d * .5)), nv=7, prof=(.60, 1, .88, .50, 0), seed=60 + ring * 10 + i)
    if style in ('bob', 'short', 'long', 'twin') and not cover and c.L.get('hat') not in ('crown', 'stained', 'flower'):  # 정수리에 삐친 한 가닥
        lock(c, [at(.02, .02, 1.05), at(.10, -.06, 1.34), at(.30, -.20, 1.44), at(.46, -.34, 1.30)], R * .10, R * .06, (0, -.3, 1), nv=6, seed=199)


def beard(c):
    """턱수염, 콧수염, 숱 많은 눈썹. 노인을 만든다."""
    R, hc, H = c.R, A(*c.hc), c.hf; on = lambda x, z, o=0.0: on_front(H, x * R, z * R, o * R)
    for ring, (n, z0, z1, w) in enumerate(((6, -.60, -1.62, .30), (7, -.52, -1.34, .28))):
        for i in range(n):
            x = (i / (n - 1) - .5) * 2; k = abs(x); p = on(x * (.62 + .10 * ring), z0 + .34 * k ** 2, .01 + .03 * ring); m = hc + A(x * .56, -.98 - .04 * ring + .16 * k, lerp(z0, z1, .55) + .26 * k) * R; e = hc + A(x * .20 + .05 * (i % 2 - .5), -.86, z1 + .46 * k) * R
            lock(c, [p, lerp(p, m, .5) + A(0, -.07, 0) * R, m, e], R * w, R * .15, (0, -1, .2), seed=210 + ring * 10 + i)
    lock(c, [on(.03, -.42, .06), on(.24, -.47, .10), on(.46, -.56, .10), on(.66, -.46, .13)], R * .17, R * .12, (0, -1, .1), mirror=True, seed=230, prof=(.6, 1.05, 1, .6, 0))
    lock(c, [on(.16, .30, .04), on(.36, .42, .07), on(.58, .36, .06), on(.74, .20, .05)], R * .10, R * .08, (0, -1, .1), mirror=True, seed=231, prof=(.7, 1.05, 1, .6, 0))


def specs(c):
    """둥근 금테 안경"""
    R, H = c.R, c.hf; f = c.L['face']; x0, z0 = f.get('ex', .405), f.get('ez', -.14); r = .315; t = np.linspace(0, TAU, 25); P = np.array([on_front(H, (x0 + r * math.cos(a)) * R, (z0 + r * math.sin(a)) * R, .075 * R) for a in t])
    c.new('metal', 'head', mirror=True, dens=1.2, clean=True).tube(P, [R * .030] * 25, nu=6, nv=24); c.new('metal', 'head', dens=1.2, clean=True).tube([on_front(H, (x0 - r) * R * s, z0 * R + .05 * R * (1 - abs(s)), .085 * R) for s in (-1, 0, 1)], [R * .028] * 3, nu=6, nv=4)


def hairdo(c, style, **o):
    n = len(c.parts); _hairdo(c, style, **o); c.hairp = c.parts[n:]; c.hairpct = 40 if style == 'spiky' else 88


def _polar(c, V):
    q = V - A(*c.hc); l = np.linalg.norm(q, axis=1); d = q / np.maximum(l, 1e-6)[:, None]; az, el = np.arctan2(d[:, 0], -d[:, 1]), np.arcsin(np.clip(d[:, 2], -1, 1)); return q, az, el, l / np.linalg.norm(c.hf.at(az, el) - A(*c.hc), axis=1)


def hairline_k(c, el, pct=None, add=.0):
    """머리카락이 실제로 부푼 정도를 방위마다 재서 관과 띠를 거기에 맞춘다."""
    ps = getattr(c, 'hairp', None); pct = pct or getattr(c, 'hairpct', 88)
    if not ps:
        return lambda az: np.full_like(np.asarray(az, float), 1.0 + add)
    V = np.concatenate([p.hi['V'] for p in ps] + [p.hi['V'] * [-1, 1, 1] for p in ps if p.mirror]); _, az, e, k = _polar(c, V); X = np.linspace(-math.pi, math.pi, 49); T = []
    for x in X:
        ex = float(el(np.array(x))) if callable(el) else rad(el); m = (np.abs((az - x + math.pi) % TAU - math.pi) < rad(13)) & (np.abs(e - ex) < rad(8)); T.append(np.percentile(k[m], pct) if m.sum() > 4 else 1.08)
    T = np.array(T); T[-1] = T[0] = (T[0] + T[-1]) / 2; q = np.concatenate([T[:-1]] * 3); q = np.convolve(q, np.ones(7) / 7, 'same')[48:97]; return lambda az: np.interp((np.asarray(az, float) + math.pi) % TAU - math.pi, X, q) + add


def tuck(c, el0, k=1.045, soft=14):
    """모자 안쪽에 들어가는 머리카락을 눌러 넣는다."""
    for p in getattr(c, 'hairp', []):
        for m in (p.lo, p.hi):
            q, az, el, kk = _polar(c, m['V']); e0 = el0(az) if callable(el0) else rad(el0); w = smooth(0, 1, (el - e0) / rad(soft)); kn = np.minimum(kk, 1 + (kk - 1) * (k - 1) / .16); f = kn / np.maximum(kk, 1e-6); m['V'] = A(*c.hc) + q * (1 + (f - 1) * w)[:, None]


def bald(c):
    for p in list(getattr(c, 'hairp', [])):
        _, az, el, _k = _polar(c, p.lo['V']); a = math.atan2(np.sin(az).mean(), np.cos(az).mean())
        if p.name != 'cap' and p.w == 'head' and abs(a) > rad(80) and el.min() > rad(-62):
            c.parts.remove(p)


def plume(c, mat, base=(0, -.18, 1.08), k=1.0):
    """투구 위로 솟아 뒤로 넘어가는 큼직한 깃털 다발."""
    R, hc = c.R, A(*c.hc); b = A(*base)
    for i, (x, l, h, w) in enumerate(((0, 1.55, .78, .30), (.13, 1.38, .66, .26), (-.13, 1.38, .66, .26), (.05, 1.02, .92, .24), (-.05, .66, .84, .21))):
        lock(c, [hc + (b + A(x * .3, 0, 0)) * R, hc + (b + A(x * .8, l * .18, h * .92) * k) * R, hc + (b + A(x * 1.1, l * .58, h * 1.05) * k) * R, hc + (b + A(x * 1.2, l * .92, h * .62) * k) * R, hc + (b + A(x, l * 1.0, h * .08) * k) * R], R * w * k, R * .13 * k, (1, 0, 0) if abs(x) < .06 else (math.copysign(1, x), 0, .3), mat=mat, nv=11, nu=8, prof=(.32, .85, 1, .72, .12), seed=70 + i)



def ears(c, kind='human'):
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; f = flesh(c, c.L['face']['base']['c']); sh = rgb(lab(hexc(c.L['face']['base']['c'])) * [.87, 1.10, 1.02] + [0, .028, .004])
    def inner(px, col):
        return mix(f(px), sh, smooth(-.10, -.55, px.N[:, 1]) * smooth(.20, .32, .5 - np.abs(px.u - .5)) * smooth(.14, .34, px.v) * (1 - smooth(.72, .92, px.v)) * .70)
    if kind == 'human':
        c.new('body', 'head', mirror=True, dens=.7, over=inner, clean=True).tube([at(.92, .06, -.34), at(1.06, .08, -.20), at(1.04, .12, -.02)], [(R * .06, R * .07), (R * .13, R * .16), (R * .05, R * .11)], nu=8, nv=5, back=(1, 0, 0), round0=R * .05, round1=R * .08)
    if kind == 'elf':
        c.new('body', 'head', mirror=True, dens=.9, over=inner, clean=True).tube([at(.86, .02, -.22), at(1.22, .12, -.08), at(1.66, .28, .10), at(2.00, .44, .22)], [(R * .12, R * .08), (R * .23, R * .07), (R * .15, R * .05), (.002, .002)], nu=9, nv=7, back=(0, 1, 0))


# ── 짐승과 용 ─────────────────────────────────────────
MUZZLE = {
    'wolf': dict(blobs=[((0, .04, .04), (1.02, .95, .90)), ((.48, -.24, -.38), (.46, .46, .38), .22), ((0, -.66, -.38), (.34, .46, .25), .20), ((0, -.98, -.34), (.19, .20, .15), .14)], front=.92),
    'deer': dict(blobs=[((0, .04, .06), (.96, .95, .92)), ((0, -.30, -.36), (.62, .62, .46), .24), ((0, -.74, -.46), (.30, .48, .25), .22), ((0, -1.06, -.50), (.22, .20, .18), .14)], front=.90),
    'rat': dict(blobs=[((0, .04, .02), (1.00, .95, .90)), ((0, -.22, -.34), (.82, .70, .50), .22), ((0, -.80, -.42), (.26, .40, .21), .22)], front=.90),
    'cat': dict(blobs=[((0, .04, .06), (1.02, .95, .92)), ((0, -.10, -.32), (.94, .82, .58), .20), ((.13, -.86, -.45), (.17, .14, .125), .07)], front=.92),
    'boar': dict(blobs=[((0, .04, .02), (1.04, .96, .92)), ((0, -.24, -.34), (.86, .72, .54), .22), ((0, -.80, -.40), (.38, .38, .27), .18)], front=.92),
    'lizard': dict(blobs=[((0, .06, .06), (1.00, .96, .90)), ((0, -.22, -.36), (.80, .74, .48), .22), ((0, -.74, -.38), (.47, .56, .29), .24), ((0, -1.12, -.34), (.38, .26, .24), .18), ((.45, -.52, .52), (.24, .24, .10), .16), ((.17, -1.24, -.14), (.09, .10, .07), .07)], front=.92),
    'beak': dict(blobs=[((0, .04, .04), (1.02, .97, .94)), ((0, -.14, -.34), (.88, .76, .54), .20)], front=.92),
}


def _zig(p, k=9.0, a=.05):
    """털 경계의 톱니."""
    q = np.arctan2(p[:, 0], -p[:, 1] + .35) * k; return a * (np.abs((q % 1) - .5) * 2 - .5) + a * .5 * (np.abs(((q * 2.3 + p[:, 2] * 3) % 1) - .5) * 2 - .5)


def pelt(c, kind):
    """짐승 얼굴 바탕: 본색 위에 주둥이와 볼의 밝은 무늬를 얹는다. 결은 경계에서만 보인다."""
    T = c.T['body']; b = hexc(T['c']); L = lab(b); f = c.L['face']; k = T['k']; soft = {'wolf': 1, 'deer': 1, 'cat': 1, 'rat': 1, 'boar': .5}.get(kind, 0)
    lt = hexc(f['pale']) if f.get('pale') else hexc(T['c2']) if kind == 'lizard' and T.get('c2') else rgb([min(.965, L[0] + .26), L[1] * .35, L[2] * .55 + .012]); sh = rgb(L * [.70, 1.20, 1.10] + [0, .018, -.012]); hi = rgb(L * [1, .88, .96] + [.055, 0, .006]); ls = rgb(lab(lt) * [.84, 1.3, 1.1] + [0, .018, 0]); hc, R = A(*c.hc), c.R; dk = hexc(f['dark']) if f.get('dark') else None
    def m(p):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; j = _zig(p) * soft
        if kind == 'wolf':
            return smooth(.03, -.03, z - (-.40 + .62 * np.clip(x - .18, 0, .55)) + j) * (y < .25) + smooth(.02, -.02, np.hypot((x - .36) / .13, (z - .47) / .075) - 1) * (y < 0)
        if kind == 'deer':
            return np.maximum(smooth(.04, -.04, z + .52 - .20 * np.clip(x - .2, 0, 1) + j) * (y < 0), smooth(.03, -.03, np.hypot((x - .44) / .40, (z - .02) / .40) - 1 + j) * (y < -.2) * .55)
        if kind == 'cat':
            return smooth(.05, -.05, np.hypot(x / .40, (z + .50) / .27) - 1 + j * 1.4) * (y < -.2)
        if kind == 'rat':
            return smooth(.05, -.05, np.hypot(x / .56, (z + .54) / .34) - 1 + j * 1.4) * (y < -.2)
        if kind == 'boar':
            return smooth(.05, -.05, np.hypot(x / .50, (z + .48) / .30) - 1 + j) * (y < -.2) * .55
        if kind == 'lizard':
            return smooth(.02, -.02, z + .485 - .10 * np.clip(-y - .5, 0, 1) + .10 * x) * (y < .3)
        return np.zeros(len(p))
    def g(px, col=None):
        p = (px.P - hc) / R; n = px.N; l = .5 + .5 * (n @ np.array([0.0, -.42, .907])); r = mix(sh, b, smooth(.16, .56, l)); r = mix(r, hi, smooth(.70, 1.0, l) * .7); x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        if k == 'scale' or kind == 'lizard':  # 비늘은 이마와 볼에 드문드문
            q = np.stack([p[:, 0] * 4.6, z * 5.4 + y * 1.8], -1); row = np.floor(q[:, 1]); u = q[:, 0] + .5 * (row % 2); fx, fy = u - np.floor(u) - .5, q[:, 1] - row; arc = np.abs(np.hypot(fx * 1.05, fy - .95) - .62); w = smooth(.20, .55, z + .22 * x) * .8 + smooth(.62, .92, x) * .7; h = noise(np.stack([np.floor(u), row], -1) * 1.7, 5); r = mix(r, sh, (1 - smooth(.05, .11, arc)) * (fy < .95) * np.clip(w, 0, 1) * smooth(.55, .20, y) * (h > -.25) * .60)
        if k == 'feather':
            q = np.stack([np.arctan2(p[:, 0], -y) * 4.4, z * 5.0], -1); row = np.floor(q[:, 1]); u = q[:, 0] + .5 * (row % 2); fx, fy = u - np.floor(u) - .5, q[:, 1] - row; arc = np.abs(np.hypot(fx, fy - 1.0) - .58); r = mix(r, hi, (1 - smooth(.04, .10, arc)) * smooth(.1, .5, np.maximum(z, y)) * .55)
        if dk is not None:  # 이마와 눈가의 짙은 무늬
            r = mix(r, mix(dk * .8, dk, smooth(.2, .6, l)), smooth(.03, -.03, x - (.17 + .10 * np.clip(z - .2, 0, 1)) + _zig(p) * soft) * smooth(.12, .30, z) * (y < .9))
        r = mix(r, mix(ls, lt, smooth(.12, .52, l)), np.clip(m(p), 0, 1))
        if kind == 'lizard':
            d = np.abs(z - (-.475 + .10 * np.clip(-y - .5, 0, 1) - .10 * x)); r = mix(r, sh * .42, (1 - smooth(.013, .026, d)) * (y < -.30) * (x < .86) * .95); r = mix(r, sh * .30, (1 - smooth(.050, .066, np.hypot(x - .165, (z + .16) * 1.25))) * (y < -1.16))
        return r
    return g


def beast(c, kind, nu=36, nv=26):
    """짐승 머리: 넓적한 이마, 짧은 주둥이, 낮고 큰 눈."""
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; f = c.L['face']; b = 'head'; pl = (-.84, .84, -.36, .52) if kind != 'beak' else (-.84, .84, -.44, .50); H = head(c, MUZZLE[kind], nu=nu, nv=nv, over=pelt(c, kind), plate=pl, plate_flat=True); dark = dict(k='flat', c='#33242e'); lite = dict(k='bone', c='#fffaf0')
    def tip(z, x=0.0):
        e = math.atan2(z, 1.0); return H.at(np.array(math.atan2(x, 1.0)), np.array(e))
    def shine(p, r):
        c.new(dict(k='flat', c='#ffffff'), b, dens=.4).ell(tuple(p + A(-.30 * r[0], -.72 * r[1], .52 * r[2])), tuple(q * .24 for q in r), 6, 4)
    N = {'wolf': (-.30, (.150, .085, .095), '#33242e'), 'deer': (-.40, (.165, .085, .105), '#4a3038'), 'rat': (-.44, (.115, .080, .085), '#f08a94'), 'cat': (-.36, (.085, .050, .055), '#e88a92')}.get(kind)
    if N:
        p = tip(N[0]) + A(0, .25 * N[1][1], .1 * N[1][2]) * R; r = tuple(q * R for q in N[1]); c.new(dict(k='flat', c=f.get('nose', N[2])), b, dens=1).ell(tuple(p), r, 12, 8, deform=lambda q: q * np.stack([1 - .28 * np.clip(-q[..., 2], 0, 1), np.ones(q.shape[:-1]), np.ones(q.shape[:-1])], -1)); shine(p, r)
    if kind in ('rat', 'cat', 'wolf', 'deer'):  # 코 아래 'ㅅ' 모양 입
        z0 = N[0] - .7 * N[1][2]; w, d = {'wolf': (.20, .20), 'deer': (.16, .17), 'rat': (.15, .17), 'cat': (.17, .19)}[kind]; ink = dict(k='flat', c='#6a3440'); on = lambda x, z: on_front(H, np.array(x * R), np.array(z * R), .004 * R)
        c.new(ink, b, dens=.5).tube([on(0, z0), on(0, z0 - d * .30), on(0, z0 - d * .55)], [.013 * R] * 3, nu=5, nv=3); c.new(ink, b, mirror=True, dens=.5).tube([on(0, z0 - d * .52), on(w * .30, z0 - d * .92), on(w * .66, z0 - d * .92), on(w, z0 - d * .50)], [.013 * R, .017 * R, .015 * R, .003 * R], nu=5, nv=7)
    if kind in ('rat', 'cat'):
        for dz, a in ((-.40, .06), (-.50, -.04)):
            c.new(dict(k='flat', c='#fff8ec'), b, mirror=True, dens=.4).tube([at(.24, -.92, dz), at(.70, -.86, dz + a * .7), at(1.08, -.62, dz + a * 1.6)], [.012 * R, .010 * R, .002 * R], nu=5, nv=4)
    if kind == 'rat':
        q = tip(-.72); c.new(lite, b, mirror=True).box(tuple(q + A(.052, .02, .02) * R), (.048 * R, .028 * R, .085 * R), .012 * R)
    if kind == 'boar':
        p = tip(-.36); ns = dict(k='flat', c=f.get('nose', '#eda498')); c.new(ns, b, over=lambda px, col: mix(col, hexc('#8a4a4a'), 1 - smooth(.052 * R, .070 * R, np.hypot(np.abs(px.P[:, 0]) - .125 * R, (px.P[:, 2] - p[2]) * .70)))).tube([p + A(0, .12, 0) * R, p + A(0, -.06, 0) * R], [(.29 * R, .22 * R), (.31 * R, .235 * R)], nu=16, nv=2, back=(0, 0, 1), round1=.05 * R)
        c.new(lite, b, mirror=True).tube([at(.40, -.90, -.62), at(.56, -1.02, -.48), at(.55, -1.04, -.18)], [.085 * R, .072 * R, .002], nu=8, nv=5)
    if kind == 'wolf':  # 볼에 뻗친 털
        m = dict(c.T['body'], k='skin', c='#' + ''.join(f'{int(v * 255):02x}' for v in (hexc(f['pale']) if f.get('pale') else rgb([min(.965, lab(hexc(c.T['body']['c']))[0] + .26), 0, .02])))); m.pop('c2', None)
        for z, l, w in ((-.20, .50, .27), (-.46, .46, .26), (-.68, .32, .20)):
            p = at(.74 - .16 * (z < -.6), -.06, z); lock(c, [p, p + A(.22, .06, -.01) * R, p + A(l, .16, -.20) * R], R * w, R * .10, (.35, -.9, .1), mat=m, mirror=True, nv=6, nu=8, prof=(1, 1, .82, .45, 0))
    if kind == 'lizard':
        hr = c.T['leather']; hm = hr if hr['k'] != 'leather' else dict(k='bone', c='#f3e6c8')
        for a, e, l in ((66, 30, .34), (90, 6, .42), (98, -24, .36)):
            p = H.at(np.array(rad(a)), np.array(rad(e)), -.04 * R); v = norm(p - hc + A(0, .60, .12) * R); c.new(hm, b, mirror=True, dens=.8).tube([p, p + v * l * .5 * R, p + (v * l + A(0, .08, .06)) * R], [.115 * R, .075 * R, .001], nu=8, nv=5)
        for x, y, s in ((.17, -1.0, 1.0), (.34, -.84, .72)):
            d = norm(A(x, y, -.41)); q = H.at(np.array(math.atan2(d[0], -d[1])), np.array(math.asin(d[2])), -.015 * R); c.new(lite, b, mirror=True, dens=.6).tube([q + A(0, 0, .03) * R, q + A(.006, -.012, -.055 * s) * R, q + A(0, .0, -.135 * s) * R], [.050 * R * s, .040 * R * s, .001], nu=6, nv=3)
    if kind == 'beak':
        m = dict(k='flat', c='#f2b23c'); m2 = dict(k='flat', c='#d98a2a'); c.new(m, b, dens=1).tube([at(0, -.78, -.26), at(0, -1.12, -.24), at(0, -1.40, -.36), at(0, -1.50, -.56)], [(.29 * R, .19 * R), (.21 * R, .17 * R), (.12 * R, .12 * R), (.004, .004)], nu=12, nv=9, back=(0, 0, 1)); c.new(m2, b, dens=.9).tube([at(0, -.76, -.42), at(0, -1.02, -.46), at(0, -1.24, -.54)], [(.21 * R, .09 * R), (.14 * R, .07 * R), (.004, .004)], nu=10, nv=5, back=(0, 0, 1))
        for i, (a, l) in enumerate(((0, .66), (-22, .50), (22, .50), (0, .44))):  # 볏
            p = H.at(np.array(rad(a * 2.2)), np.array(rad(70 + 10 * (i == 3))), 0); lock(c, [p, p + A(a * .006, .16, .22) * R, p + A(a * .013, .52, l) * R, p + A(a * .016, .86, l * .92) * R], R * .17, R * .08, (0, -.5, 1), mat='hair', nv=6, nu=7)
    return H


def ruff(c, hd, y0, W):
    """짐승의 갈기: 목을 두른 크고 매끈한 털 다발. 아래로 갈수록 길어진다."""
    R, hc = c.R, A(*c.hc); m = c.T['hair']; mt = dict(m, k='hair') if m['k'] != 'hair' else m; a0 = A(0, -.22, y0 + W * .30); r = np.random.default_rng(len(c.id) * 7)
    for j, (t, n, l, sp, w) in enumerate(((.02, 11, .30, 1.10, .46), (.40, 12, .27, 1.05, .42), (.80, 11, .23, 1.02, .38))):
        ce = lerp(a0, hd, t); ax = norm(hd - a0); X = A(1, 0, 0); Y = np.cross(ax, X); rr = lerp(W * .78, R * .70, t) * sp
        for i in range(n):
            a = (i + .5 * (j % 2)) / n * TAU; v = X * math.sin(a) + Y * math.cos(a); p = ce + v * rr * .80; bk = v[1] > .2; down = norm(A(v[0] * .5, .75 if bk else -.10, -.70 if not bk else -.35)); L_ = l * r.uniform(.88, 1.15) * (1.10 if v[1] < -.3 else 1)
            lock(c, [p - v * .02, p + v * .070 + down * L_ * .22, p + v * .085 + down * L_ * .58, p + v * .055 + down * L_], R * w, R * .16, tuple(v), mat=mt, bone=[('neck', .35 + .5 * t), ('chest', .65 - .5 * t)], nu=7, nv=7, prof=(.50, 1, .96, .55, 0), seed=80 + j * 12 + i)
    for i in range(6):  # 정수리에서 목 뒤로 넘어가는 볏털
        t = i / 5; e = lerp(78, 178, t); p = hc + A(0, -math.cos(rad(e)) * .94, math.sin(rad(e)) * .90) * R; d = norm(p - hc); q = A(0, 1, 0); lock(c, [p - d * .02, p + d * R * .30 + q * R * .16, p + d * R * .34 + q * R * .52, p + d * R * .16 + q * R * .86 + A(0, 0, -.10) * R], R * (.34 + .06 * math.sin(t * 3)), R * .17, tuple(d), mat=mt, nu=8, nv=7, prof=(.45, 1, .92, .5, 0), seed=90 + i)


def skullface(c, wide=1.0):
    b = hexc(c.L['face']['base']['c']); L = lab(b); sh = rgb(L * [.80, 1.3, 1.15] + [0, .012, .006]); hi = rgb(L * [1, .6, .75] + [.05, 0, .004]); hc, R = A(*c.hc), c.R
    def g(px, col=None):
        p = (px.P - hc) / R; l = .5 + .5 * (px.N @ np.array([0.0, -.42, .907])); r = mix(sh, b, smooth(.16, .58, l)); r = mix(r, hi, smooth(.72, 1.0, l) * .7); r = mix(r, sh, smooth(.03, -.03, np.hypot((np.abs(p[:, 0]) - .74) / .22, (p[:, 2] + .38) / .15) - 1) * .7)  # 볼의 오목한 그늘
        x, z = p[:, 0] + .34, p[:, 2] - .62; d = np.abs(x + .10 * np.sign(np.sin(z * 26)) * np.abs(np.sin(z * 26)) ** .6 * .5); return mix(r, sh * .55, (1 - smooth(.010, .022, d)) * (z > -.14) * (z < .30) * (p[:, 1] < 0) * .8)
    return head(c, 'skull', wide=wide, over=g)


def sackface(c):
    b = hexc(c.L['face']['base']['c']); L = lab(b); sh = rgb(L * [.76, 1.2, 1.1] + [0, .015, 0]); hi = rgb(L * [1, .8, .9] + [.05, 0, .01]); hc, R = A(*c.hc), c.R
    def g(px, col=None):
        p = (px.P - hc) / R; l = .5 + .5 * (px.N @ np.array([0.0, -.42, .907])); r = mix(sh, b, smooth(.16, .58, l)); r = mix(r, hi, smooth(.72, 1.0, l) * .7); w = np.maximum(np.abs(np.sin(p[:, 0] * 62)), np.abs(np.sin(p[:, 2] * 62))) ** 8; r = mix(r, sh, w * .16)
        x, z = np.abs(p[:, 0] - .50) / .22, np.abs(p[:, 2] - .42) / .18; e = np.maximum(x, z); fr = p[:, 1] < 0; r = mix(r, hexc('#c86a4a') * (.82 + .25 * l[:, None]), (e < 1) * fr); s = (np.abs(((p[:, 0] + p[:, 2]) * 15) % 1 - .5) < .26); return mix(r, hexc('#fff0c8'), ((np.abs(e - .84) < .055) & s & fr) * 1.0)
    return head(c, 'round', over=g)
