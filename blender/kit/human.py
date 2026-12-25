"""사람형 머리: 두상 조각, 얼굴, 머리카락, 귀, 뿔, 모자."""
import math
import numpy as np
from mathutils import Matrix, Vector
from . import face as fc
from .geo import A, Part, TAU, curve, gauss, lerp, norm, rad, smooth, xform, rot_axis
from .paint import hexc, lab, rgb, mix, tone, noise
from .sculpt import Sculpt


class C:
    """한 몬스터를 만드는 동안 쓰는 작업대: 치수, 재질표, 부품 목록."""

    def __init__(s, L, id):
        s.L, s.id, s.parts = L, id, []
        s.T = dict(zip(('body', 'cloth', 'metal', 'leather', 'hair', 'shaft', 'glow', 'cape'), L['tiles'])); s.rng = np.random.default_rng(sum(ord(c) * (i + 7) for i, c in enumerate(id)))
        s.J, s.springs, s.info = {}, [], {}

    def m(s, k, **over):
        t = s.T[k] if isinstance(k, str) and k in s.T else k; return dict(t, **over)

    def new(s, k, w, **o):
        p = Part(s.m(k), w, **o); p.hc, p.R = (A(*s.hc), s.R) if hasattr(s, 'hc') else (A(0, 0, .7), .25); s.parts.append(p); return p

    def add(s, *p):
        s.parts += p; return p[0]


# ── 두상 ─────────────────────────────────────────
def head_sculpt(R, kind='human', jaw=1.0, chin=1.0, cheek=1.0, nose=1.0, brow=0.0, snout=None):
    e = lambda c, r, **o: Part(None, None).ell([x * R for x in c], [x * R for x in (r if isinstance(r, tuple) else (r, r, r))], 26, 18, up=1, **o)
    if kind == 'skull':
        S = Sculpt([e((0, .06, .16), (.98, .98, .84)), e((0, -.26, -.18), (.80, .64, .56)), e((0, -.44, -.58), (.50 * jaw, .40, .26)), e((.52, -.52, -.24), (.24, .26, .14)), e((-.52, -.52, -.24), (.24, .26, .14))], R * .045, 3)
        S.pull(A(.40, -.86, -.06) * R, R * .36, -R * .17).pull(A(0, -.92, -.30) * R, A(.16, .3, .18) * R, -R * .08).crease(A((.86, -.2, -.02), (.76, -.55, -.06), (.62, -.72, -.10)) * R, R * .07, -R * .04)
        S.pull(A(.62, -.42, -.52) * R, R * .20, -R * .09).pull(A(.40, -.86, .28) * R, A(.36, .4, .12) * R, R * .06); return S
    S = Sculpt([e((0, .05, .10), (1.0, .98, .90)), e((0, -.24, -.22), (.80, .68, .62)), e((0, -.46, -.62), (.34 * jaw, .38, .26 * chin)), e((.38, -.46, -.32), (.33, .36, .32)), e((-.38, -.46, -.32), (.33, .36, .32))] + [e(*q) for q in snout or []], R * .045, 5)
    S.pull(A(.375, -.90, -.05) * R, A(.32, .5, .27) * R, -R * .075).pull(A(0, -.95, .24) * R, A(.72, .5, .20) * R, R * (.025 + brow)).pull(A(.55, -.72, -.36) * R, R * .32, R * .05 * cheek)
    if nose:
        S.pull(A(0, -.93, -.10) * R, A(.10, .4, .24) * R, R * .05 * nose).pull(A(0, -.97, -.235) * R, A(.105, .3, .10) * R, R * .125 * nose)
    S.pull(A(0, -.90, -.46) * R, A(.20, .3, .11) * R, R * .03).pull(A(0, -.86, -.57) * R, A(.17, .3, .06) * R, -R * .025).pull(A(0, -.80, -.74) * R, A(.20, .3, .15) * R, R * .05 * chin); return S


def warp(k=0.60):
    """얼굴 앞쪽에 정점과 텍셀을 더 준다."""
    return lambda u: np.interp(u, [0, 0.12, 0.88, 1], [0, 0.22, 0.78, 1]) if k else u


def head(c, shape=None, kind='human', nu=30, nv=20, mat='body', face=True, wide=1.0, over=None, dens=1.55, lids=True, belly=None, cell=None, **sk):
    R, hc = c.R, c.hc; S = head_sculpt(R, kind, **sk); 
    if shape:
        shape(S, R)
    c.hf = H = S.star((0, 0, 0)); H.c = np.array(hc); S.drop()
    f = c.L['face']; img = fc.draw(f, wide=wide) if face else None; ov = fc.overlay(img, hc, R) if face else None
    fn = lambda U, V: H.at((U - 0.5) * TAU, (V - 0.5) * math.pi)
    p = c.new(mat, 'head', dens=dens, name='head', over=(lambda px, col: ov(px, over(px, col) if over else col)) if ov else over, stroke=14, belly=belly, **({'cell': cell} if cell else {})).surface(fn, nu, nv, closed=True, p0=True, p1=True, uw=warp())
    if face and lids and f.get('eye', 'round') not in ('glow', 'socket', 'button') and f.get('mark') != 'visor':
        o = fc.layout(f, wide); w = o['w']; cl = fc.overlay(fc.draw(f, True, wide=wide), hc, R, front=9); st = f.get('eye', 'round'); st = st if st in fc.SHAPE else 'round'
        up, lo = fc.eye_curves(st, o['x'], o['z'], w, 1); lo = lo[::-1]; X = np.linspace(-1.10, 1.10, 9); tops = max(up[:, 1].max(), lo[:, 1].max()) + w * 0.16
        def lid(U, V):
            x = (U * 2 - 1) * 1.10; q = o['x'] + x * w; k = np.clip(x, -0.995, 1.0) * w + o['x']; a = np.interp(k, up[:, 0], up[:, 1]) + w * 0.13; b = np.interp(k, lo[:, 0], lo[:, 1]) - w * 0.16; z = a + (b - a) * V; return front(H, q * R, z * R, R * 0.028)
        c.eye = (o['x'] * R, tops * R); c.new(mat, 'lid', mirror=True, late=True, dens=1.5, name='lid', over=cl, stroke=14).surface(lid, 7, 4, flip=True)
    return p


def front(H, x, z, off=0.0):
    """정면에서 본 (x, z)에 해당하는 얼굴 표면의 점. 중심에서 쏜 반지름 표를 몇 번 되풀이해 찾는다."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); r = np.full(x.shape, float(np.nanmax(H.R)))
    for _ in range(14):
        y = np.sqrt(np.maximum(r**2 - x**2 - z**2, (0.05 * r) ** 2)); r = r * 0.4 + 0.6 * H.r(np.arctan2(x, y), np.arctan2(z, np.hypot(x, y)))
    y = np.sqrt(np.maximum(r**2 - x**2 - z**2, 0)); P = np.stack([x, -y, z], -1); return H.c + P * ((r + off) / np.maximum(r, 1e-6))[..., None]


def ears(c, kind):
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; b = 'head'
    if kind == 'human':
        c.new('body', b, mirror=True, dens=0.8, stroke=14).tube([at(.90, .02, -.20), at(1.05, .05, -.06), at(1.02, .08, .10)], [(R * .05, R * .06), (R * .10, R * .15), (R * .04, R * .10)], nu=8, nv=5, back=(1, 0, 0), round0=R * .05, round1=R * .08)
    if kind == 'elf':
        c.new('body', b, mirror=True, dens=0.9, stroke=14, over=_inner_ear(c)).tube([at(.86, .0, -.12), at(1.20, .10, .02), at(1.62, .26, .20), at(1.95, .42, .30)], [(R * .10, R * .07), (R * .19, R * .06), (R * .12, R * .04), (0.002, 0.002)], nu=8, nv=7, back=(0, 1, 0))
    if kind in ('cat', 'wolf'):
        h = 1.0 if kind == 'cat' else 1.12
        c.new('body', b, mirror=True, dens=0.9, over=_inner_ear(c)).tube([at(.50, .05, .62), at(.62, .08, .98), at(.74, .12, .82 + .62 * h)], [(R * .30, R * .14), (R * .25, R * .10), (0.002, 0.002)], nu=9, nv=6, back=(0, 1, 0))
    if kind == 'rat':
        c.new('body', b, mirror=True, dens=0.9, over=_inner_ear(c)).tube([at(.62, .05, .50), at(.90, .02, .84), at(1.10, .02, 1.12)], [(R * .20, R * .08), (R * .43, R * .06), (R * .30, R * .04)], nu=16, nv=11, back=(0, 1, 0), round1=R * .30)
    if kind == 'pig':
        c.new('body', b, mirror=True, dens=0.9, over=_inner_ear(c)).tube([at(.55, -.05, .70), at(.80, -.22, .92), at(.96, -.56, .70)], [(R * .22, R * .09), (R * .24, R * .06), (0.002, 0.002)], nu=9, nv=6, back=(0, 1, .3))
    if kind == 'deer':
        c.new('body', b, mirror=True, dens=0.9, over=_inner_ear(c)).tube([at(.74, .10, .42), at(1.12, .14, .54), at(1.62, .16, .42)], [(R * .10, R * .08), (R * .24, R * .07), (0.002, 0.002)], nu=9, nv=7, back=(0, 1, .2))
    if kind == 'rabbit':
        for q, k in (('L', 1), ('R', -1)):
            P = [at(.40, .11, .90) , at(.52, .15, 1.45), at(.70, .20, 2.25)]; chain_bones(c, 'ear' + q, 'head', [A(p[0] * k, p[1], p[2]) for p in P]); c.springs.append(dict(bones=[f'ear{q}1', f'ear{q}2'], stiff=46, drag=.16, grav=1))
        w = lambda V, uv: {'head': 1 - smooth(.18, .30, uv[:, 1]), 'earL1': smooth(.18, .30, uv[:, 1]) * (1 - smooth(.50, .66, uv[:, 1])), 'earL2': smooth(.50, .66, uv[:, 1])}
        c.new('body', w, mirror=True, dens=0.9, over=_inner_ear(c)).tube([at(.36, .10, .70), at(.46, .14, 1.20), at(.60, .16, 1.75), at(.70, .20, 2.25)], [(R * .13, R * .10), (R * .22, R * .09), (R * .23, R * .07), (R * .06, R * .03)], nu=9, nv=9, back=(0, 1, 0), round1=R * .10)


def _inner_ear(c):
    f_ = c.L['face']; pink = hexc(f_['pale']) if f_.get('pale') and c.L.get('snout') == 'wolf' else hexc('#ffb6ae') if c.T['body']['k'] != 'stone' else hexc(c.T['body']['c']) * .7
    def f(px, col):
        k = smooth(-0.15, -0.5, px.N[:, 1]) * smooth(0.18, 0.30, 0.5 - np.abs(px.u - 0.5)) * smooth(0.12, 0.3, px.v) * (1 - smooth(0.78, 0.95, px.v)); return mix(col, tone(pink, px.light(0.8) * 0.8 - 0.02), k * 0.85)
    return f


# ── 머리카락 ─────────────────────────────────────────
def lock(c, pts, w, t, mat='hair', bone='head', back=(0, 1, 0), nu=6, nv=6, prof=None, **o):
    """머리 타래: 납작한 렌즈 단면이 뿌리에서 부풀었다가 끝에서 모인다."""
    pr = prof or (0.55, 1.0, 0.92, 0.55, 0.0); return c.new(mat, bone, **{'dens': 0.95, **o}).tube(pts, [(max(w * k, .0012), max(t * (k ** 0.7), .0012)) for k in pr], nu=nu, nv=nv, back=back, rkeys=(0, .28, .58, .84, 1), sect=lambda th, v: 1 - 0.16 * np.abs(np.cos(th * 1.0)) ** 6, up=5)


def _sweep(c, az0, az1, el0, el1, k0=1.05, k1=1.13, n=5, flick=0.0, droop=None):
    """두피를 따라 흐르는 길. droop가 있으면 그만큼 더 아래로 늘어뜨린다."""
    t = np.linspace(0, 1, n); az = az0 + (az1 - az0) * t ** 1.1; el = el0 + (el1 - el0) * t ** 0.92; P = c.hf.at(az, np.maximum(el, rad(-38)), 0) - A(*c.hc); P = P * (k0 + (k1 - k0) * np.sin(t * math.pi * 0.62) + flick * np.clip(t - 0.7, 0, 1))[:, None] + A(*c.hc)
    return P


def scalp(c, line, mat='hair', k=1.055, top=1.0, **o):
    """두피를 덮는 머리 껍질. line(방위)은 이마선 고도."""
    H = c.hf
    def fn(U, V):
        az = (U - .5) * TAU; e0 = line(az); el = e0 + (math.pi / 2 - e0) * V; ro = np.clip(V / 0.10, 0, 1); kk = 1.0 + (k - 1) * np.sqrt(1 - (1 - ro) ** 2) + 0.018 * np.sin(az * 11) * (1 - V); return A(*c.hc) + (H.at(az, el) - A(*c.hc)) * (kk * (1 + (top - 1) * V))[..., None]
    return c.new(mat, 'head', dens=0.8, name='scalp', **o).surface(fn, 22, 8, closed=True, p1=True)


def hairline(front=28, side=-8, back=-34):
    f, s, b = rad(front), rad(side), rad(back)
    def g(az):
        a = np.abs((az + math.pi) % TAU - math.pi); return np.interp(a, [0, rad(38), rad(72), rad(100), rad(140), math.pi], [f, f * .92, lerp(f, s, .55), s, lerp(s, b, .7), b])
    return g


def bangs(c, n=7, spread=66, el=(14, 24), w=.25, sweep=10, top=74, seed=0, part=0, **o):
    """앞머리. part는 가르마 방위."""
    r = np.random.default_rng(seed + 11); R = c.R
    for i in range(n):
        x = (i / (n - 1) - .5) * 2; a1 = rad(x * spread); side = np.sign(x - part / spread) if x != part / spread else 1; e1 = rad(lerp(el[0], el[1], r.random()) - abs(x) * 12); a0 = rad(part) + (a1 - rad(part)) * .42
        lock(c, _sweep(c, a0, a1 + rad(sweep) * side * .6, rad(top - abs(x) * 6), e1, 1.085, 1.165 + .012 * (i % 2), flick=.10), R * w * (0.92 + .22 * r.random()), R * .085, back=tuple(_out(a1)), seed=i + 3, **o)


def _out(a, z=.25):
    return norm(A(math.sin(a), -math.cos(a), z))


def temples(c, z=-.62, w=.16, x=.96, y=-.30, curl=0, **o):
    """옆머리: 귀 앞으로 내려오는 두 타래."""
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R
    lock(c, [at(.55, -.55, .72), at(x * .98, y - .14, .30), at(x * 1.08, y - .06, -.12), at(x * .98 + curl * .12, y - .10, z)], R * w, R * .08, back=(.8, -.6, 0), mirror=True, **o)
    lock(c, [at(.62, -.35, .74), at(x * 1.08, y + .10, .24), at(x * 1.12, y + .18, -.16), at(x * 1.04, y + .16, z * .72)], R * w * .92, R * .08, back=(.9, -.3, 0), mirror=True, **o)


def backhair(c, n=9, el=-46, w=.30, spread=150, start=60, seed=0, flick=.12, **o):
    r = np.random.default_rng(seed + 5); R = c.R
    for i in range(n):
        x = (i / (n - 1) - .5) * 2; a = math.pi + rad(x * (180 - 180 + spread) / 2 * 1.35); lock(c, _sweep(c, math.pi + (a - math.pi) * .5, a, rad(start), rad(el + 10 * r.random()), 1.06, 1.15 + .02 * (i % 2), flick=flick), R * w * (.9 + .25 * r.random()), R * .10, back=tuple(_out(a, .1)), seed=i + 30, **o)


def chain_bones(c, name, parent, pts):
    """스프링 본 줄."""
    pr = parent
    for i, p in enumerate(pts[:-1]):
        n = f'{name}{i + 1}'; c.J[n] = (pr, A(*p), A(*pts[i + 1])); pr = n


def chain_w(name, k, root, t0=.10, by=None):
    """부품의 v를 뼈 줄에 나눠 싣는다. 시작은 root에 붙는다."""
    def f(V, uv):
        t = np.clip((uv[:, 1] - t0) / (1 - t0), 0, 1) * k; out = {root: 1 - smooth(0, .5, t)}
        for i in range(k):
            out[f'{name}{i + 1}'] = np.clip(1 - np.abs(np.clip(t, 0.5, k - .5) - (i + .5)), 0, 1) * smooth(0, .5, t)
        return out
    return f


def hair(c, style, **o):
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; hat = c.L.get('hat'); cover = hat in ('plume', 'kettle', 'hood', 'witch', 'jester', 'miner', 'mitre', 'straw', 'veil'); top = 50 if cover else 74; sd = len(c.id) * 3
    line = hairline(30, 0, -34); scalp(c, line, top=1.0 if cover else 1.03)
    if style == 'short':
        bangs(c, 7, 64, (10, 24), top=top, seed=sd); temples(c, -.34, .13); backhair(c, 9, -40, .27, start=top - 10, seed=sd)
    elif style == 'bob':
        bangs(c, 7, 62, (6, 16), .27, 6, top=top, seed=sd); temples(c, -.72, .19, 1.02)
        for i in range(11):
            a = math.pi + rad((i - 5) * 22); d = _out(a, 0); q = hc + d * R; lock(c, [hc + (d * .62 + A(0, 0, .80)) * R, hc + (d * 1.10 + A(0, 0, .22)) * R, hc + (d * 1.20 + A(0, 0, -.34)) * R, hc + (d * .98 + A(0, 0, -.86 + .05 * (i % 2))) * R], R * .30, R * .12, back=tuple(d), seed=40 + i)
    elif style == 'spiky':
        bangs(c, 6, 60, (16, 34), .24, 16, top=70, seed=sd); r = np.random.default_rng(sd); temples(c, -.20, .12)
        for ring, (el, n, ln) in enumerate(((78, 4, .62), (52, 8, .66), (24, 9, .52), (-6, 7, .42))):
            for i in range(n):
                a = (i + .5 * (ring % 2)) / n * TAU + r.uniform(-.12, .12); fr = math.cos(a)
                if fr > .55 and el < 60:
                    continue
                e = rad(el + r.uniform(-7, 7)); p = c.hf.at(a, e, 0); d = norm(p - hc); s = ln * R * r.uniform(.8, 1.2); lift = A(0, .30, .55 if el > 0 else -.1) * s; q = norm(d * 1.0 + A(0, .35, .45))
                lock(c, [p - d * R * .08, p + d * s * .42 + lift * .22, p + d * s * .72 + lift * .85], R * .23, R * .12, back=tuple(norm(A(0, 0, 1) + d * .4)), nv=5, seed=60 + ring * 10 + i)
    elif style in ('long', 'pony', 'braid', 'twin', 'mane'):
        if style == 'mane':
            bangs(c, 5, 40, (34, 46), .24, 20, top=72, seed=sd)
        else:
            bangs(c, 7, 64, (8, 20), .26, 10, top=top, seed=sd); temples(c, -.86 if style == 'long' else -.62, .16, curl=1 if style == 'twin' else 0)
        if style == 'long':
            L = o.get('len', 2.7); chain_bones(c, 'hairB', 'head', [at(0, .92, -.05), at(0, 1.12, -.05 - L * .30), at(0, 1.08, -.05 - L * .62), at(0, .98, -.05 - L * .95)]); c.springs.append(dict(bones=['hairB1', 'hairB2', 'hairB3'], stiff=26, drag=.16, grav=5))
            for i in range(9):
                x = (i - 4) / 4; a = math.pi - x * rad(100); d = _out(a, 0); k = 1 - .16 * abs(x); dn = L * (1 - .14 * abs(x) + .05 * (i % 2)); lock(c, [hc + (d * .52 + A(0, 0, .84)) * R, hc + (d * 1.10 + A(0, 0, .20)) * R, hc + (d * A(1.0, 1.10, 1) * 1.10 + A(0, 0, -.65)) * R, hc + (d * A(.86, 1.16, 1) + A(0, 0, -.65 - dn * .42)) * R, hc + (d * A(.66, 1.06, 1) + A(0, 0, -.55 - dn * .84)) * R], R * .34 * k, R * .13, bone=chain_w('hairB', 3, 'head', .34), back=tuple(d), nv=9, prof=(.6, 1, 1, .72, 0), seed=80 + i)
        else:
            backhair(c, 9, -36, .27, start=top - 8, seed=sd, flick=-.02)
        if style == 'pony':
            c.new('leather', 'head', dens=.7).tube([at(0, .92, .52), at(0, 1.12, .62)], [R * .17, R * .17], nu=9, nv=2)
            chain_bones(c, 'hairB', 'head', [at(0, 1.05, .60), at(0, 1.42, .28), at(0, 1.46, -.40), at(0, 1.30, -1.10)]); c.springs.append(dict(bones=['hairB1', 'hairB2', 'hairB3'], stiff=26, drag=.16, grav=5))
            for i, (x, w) in enumerate(((0, .30), (-.20, .24), (.20, .24), (0, .24))):
                lock(c, [at(x * .3, 1.04, .62 + (i == 3) * .05), at(x, 1.44 + (i == 3) * .12, .42), at(x * 1.5, 1.50 + (i == 3) * .1, -.30), at(x * 1.1, 1.24, -1.25 + abs(x))], R * w, R * .16, bone=chain_w('hairB', 3, 'head', .06), back=(0, 1, .1), nv=9, prof=(.5, 1, 1, .75, 0), seed=120 + i)
        if style == 'twin':
            for q, p in (('L', 1), ('R', -1)):
                chain_bones(c, f'hair{q}', 'head', [at(p * .96, .10, .52), at(p * 1.46, .14, .30), at(p * 1.62, .16, -.55), at(p * 1.46, .10, -1.45)]); c.springs.append(dict(bones=[f'hair{q}{i}' for i in (1, 2, 3)], stiff=26, drag=.16, grav=5))
            c.new(o.get('tie', 'glow'), 'head', mirror=True, dens=.8).ell(at(1.02, .10, .54), (R * .15, R * .19, R * .19), 9, 7)
            for i, (y, w) in enumerate(((0, .27), (-.17, .20), (.18, .20))):
                lock(c, [at(1.0, .10 + y * .4, .54), at(1.50, .12 + y, .40), at(1.70, .14 + y * 1.4, -.50), at(1.42, .08 + y, -1.75 + abs(y))], R * w, R * .17, bone=chain_w('hairL', 3, 'head', .08), back=(.9, .2, .2), nv=9, prof=(.5, 1, 1, .7, 0), mirror=True, seed=130 + i)
        if style == 'braid':
            P = [at(0, .98, -.10), at(0, 1.16, -.62), at(0, 1.18, -1.20), at(0, 1.10, -1.80)]; chain_bones(c, 'hairB', 'head', P); c.springs.append(dict(bones=['hairB1', 'hairB2', 'hairB3'], stiff=26, drag=.16, grav=5)); Q = np.array(P)
            for i in range(7):
                t = i / 7 * 3; j = min(2, int(t)); q = Q[j] + (Q[j + 1] - Q[j]) * (t - j); b = f'hairB{j + 1}'; s = 1 - i * .06
                lock(c, [q + A(.13, .02, .16) * R * s, q + A(.10, .12, -.06) * R * s, q + A(-.10, .06, -.26) * R * s], R * .17 * s, R * .13 * s, bone=b, back=(0, 1, 0), nv=4, prof=(.5, 1, 1, .8, .2), seed=140 + i); lock(c, [q + A(-.13, .02, .06) * R * s, q + A(-.10, .12, -.16) * R * s, q + A(.10, .06, -.36) * R * s], R * .17 * s, R * .13 * s, bone=b, back=(0, 1, 0), nv=4, prof=(.5, 1, 1, .8, .2), seed=150 + i)
            c.new('metal', 'hairB3', dens=.7).tube([at(0, 1.14, -1.66), at(0, 1.13, -1.80)], [R * .10, R * .10], nu=8, nv=2); lock(c, [at(0, 1.13, -1.78), at(0, 1.16, -1.95), at(0, 1.08, -2.15)], R * .13, R * .11, bone='hairB3', back=(0, 1, 0), nv=4, seed=160)


# ── 뿔 ─────────────────────────────────────────
def horns(c, kind, mat='leather'):
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R
    ring = lambda n, d: (lambda u, v, co: -d * (0.5 + 0.5 * np.cos(v * n * TAU)) ** 3 * (1 - v))
    if kind == 'demon':
        c.new(mat, 'head', mirror=True, dens=1, detail=ring(9, R * .03)).tube([at(.50, -.18, .74), at(.72, -.26, 1.10), at(.98, -.14, 1.46), at(.92, .06, 1.86)], [R * .17, R * .14, R * .09, .001], nu=8, nv=9)
    if kind == 'bull':
        c.new(mat, 'head', mirror=True, dens=1, detail=ring(9, R * .035)).tube([at(.70, 0, .46), at(1.20, -.04, .62), at(1.66, -.16, .98), at(1.62, -.26, 1.58)], [R * .23, R * .20, R * .14, .001], nu=9, nv=10)
    if kind == 'ram':
        P = [at(.62 + .34 * math.sin(t * .5), .02 + math.sin(t) * .52 * (1 - t * .06), .62 + (math.cos(t) - .4) * .56 * (1 - t * .05) - .10) + A(t * .055 * R, 0, 0) for t in np.linspace(.0, 4.9, 11)]
        c.new(mat, 'head', mirror=True, dens=1, detail=ring(16, R * .035)).tube(P, [R * .25 * (1 - i / 11) ** .8 + .001 for i in range(11)], nu=9, nv=20, back=(1, 0, 0))
    if kind == 'stag':
        main = [at(.36, .02, .84), at(.62, .16, 1.30), at(1.02, .30, 1.74), at(1.16, .22, 2.30), at(1.02, .02, 2.78)]; c.new(mat, 'head', mirror=True, dens=.9).tube(main, [R * .12, R * .10, R * .085, R * .06, .001], nu=7, nv=12)
        for a, b, d, r in ((( .56, .13, 1.22), (.60, -.22, 1.42), (.56, -.42, 1.80), .065), ((.98, .29, 1.70), (1.34, .22, 1.86), (1.62, .06, 2.20), .06), ((1.14, .24, 2.16), (1.42, .30, 2.42), (1.50, .26, 2.78), .05)):
            c.new(mat, 'head', mirror=True, dens=.9).tube([at(*a), at(*b), at(*d)], [R * r, R * r * .8, .001], nu=6, nv=5)
    if kind == 'antenna':
        c.new('leather', 'head', mirror=True, dens=.8).tube([at(.22, -.55, .84), at(.34, -.78, 1.38), at(.62, -.98, 1.62)], [R * .035, R * .028, R * .024], nu=6, nv=7); c.new('hair', 'head', mirror=True).ell(at(.65, -1.0, 1.66), R * .10, 8, 6)


# ── 모자 ─────────────────────────────────────────
GOLD = dict(k='metal', c='#e2b04a'); 


def hat(c, kind):
    from . import chibi as cb
    ti = {'witch': 28, 'kettle': 26, 'straw': 28, 'veil': 28, 'plume': lambda az: rad(28) - rad(34) * smooth(.9, 1.7, np.abs(az)), 'miner': lambda az: rad(26) - rad(18) * smooth(.9, 1.8, np.abs(az)), 'jester': lambda az: rad(22) - rad(30) * smooth(.9, 1.8, np.abs(az)), 'mitre': 30, 'hood': -80}.get(kind)
    if ti is not None:
        cb.tuck(c, ti, 1.05 if kind != 'hood' else 1.075)
        if kind == 'hood':  # 두건에 완전히 덮이는 뒷머리는 빼 둔다
            cb.bald(c)
    R, hc, H = c.R, A(*c.hc), c.hf; at = lambda *p: hc + A(*p) * R; b = 'head'; st = lambda az, el, k: hc + (H.at(az, el) - hc) * np.asarray(k)[..., None]; r = c.rng
    def dome(mat, e0, k, nu=22, nv=9, prof=None, **o):
        ef = e0 if callable(e0) else (lambda az: np.full_like(az, rad(e0)))
        def fn(U, V):
            az = (U - .5) * TAU; el = ef(az) + (math.pi / 2 - ef(az)) * V; kk = np.full_like(V, k) if prof is None else k * curve(prof, V); return st(az, el, kk)
        return c.new(mat, b, solid=R * .05, **{'dens': .95, **o}).surface(fn, nu, nv, closed=True, p1=True)
    def band(mat, el, h, k, nu=24, t=.05, **o):
        """머리를 두르는 띠."""
        ef = el if callable(el) else (lambda az: np.full_like(az, rad(el)))
        def fn(U, V):
            az = (U - .5) * TAU; z = (V - .5) * 2; return st(az, ef(az), (k(az) if callable(k) else k) + t * np.sqrt(np.clip(1 - np.abs(z) ** 3, 0, 1))) + A(0, 0, 1) * (z * h * R / 2)[..., None]
        return c.new(mat, b, **{'dens': 1.1, **o}).surface(fn, nu, 4, closed=True)
    if kind in ('crown', 'circlet'):
        cr = kind == 'crown'; tilt = lambda az: rad(47 if cr else 31) - rad(5 if cr else 9) * np.cos(az); h = .22 if cr else .13; hk = cb.hairline_k(c, tilt, add=.03 if c.L.get('hair') else .05)
        band('metal', tilt, h, hk, trim=[dict(w=R * .035, sides='v', m=GOLD if kind == 'circlet' else dict(k='metal', c=c.T['metal'].get('c2', '#ffe9a0')))])
        c.new('glow', b, dens=1.2).ell(tuple(st(np.array(0.0), np.array(tilt(np.array(0.0))), hk(0.0) + .055)), (R * .11, R * .06, R * .14), 10, 8)
        if kind == 'crown':
            n = 7
            if 'candles' in (c.L.get('extras') or []):  # 관 위에 촛대가 녹아 붙은 왕관
                from .body import candle
                for i in range(6):
                    a = (i + .5) / 6 * TAU; candle(c, st(a, rad(52) + rad(4) * (i % 2), 1.02), R * (.46 + .20 * (i * 5 % 3)), R * (.13 + .02 * (i % 2)), b)
                candle(c, st(.0, rad(88), .98), R * .74, R * .20, b); mt = dict(k='wax', c='#f2dcb0', c2='#fff6e0'); dome(mt, lambda az: rad(38) + rad(13) * np.sin(az * 5 + 1) + rad(6) * np.sin(az * 9), 1.06)
            for i in range(n):
                a = i / n * TAU; hgt = .60 if i == 0 else .44 if i % 2 == 0 else .38; p = st(a, tilt(np.array(a)), hk(a) + .025); d = _out(a, 0)
                c.new('metal', b, dens=1).tube([p + A(0, 0, .04) * R, p + d * R * .06 + A(0, 0, hgt * .5) * R, p + d * R * .11 + A(0, 0, hgt) * R], [(R * .17, R * .045), (R * .11, R * .045), (.002, .002)], nu=6, nv=4, back=tuple(d)); c.new('glow', b, dens=.8).ell(p + d * R * .075 + A(0, 0, .16) * R, R * .055, 6, 5)
    if kind == 'halo':
        c.new('glow', b, glow=1, name='halo').tube([at(math.cos(t) * .74, math.sin(t) * .74 + .08, 1.44) for t in np.linspace(0, TAU, 17)], [R * .055] * 17, nu=7, nv=26, cap0=False, cap1=False, back=(0, 0, 1))
        for i in range(8):
            t = i / 8 * TAU; d = A(math.cos(t), math.sin(t), 0); c.new('glow', b, glow=1, dens=.7).tube([at(0, .08, 1.44) + d * R * .78, at(0, .08, 1.44) + d * R * 1.00], [(R * .05, R * .03), (.002, .002)], nu=5, nv=2, back=(0, 0, 1))
    if kind == 'hood':
        face_a = rad(62)
        def fn(U, V):  # 얼굴을 빼고 머리를 감싸는 껍질. V=0이 얼굴 쪽 입구
            phi = (U - .5) * TAU; op = lerp(face_a, math.pi * .97, V ** .9); dx = np.sin(op) * np.sin(phi) * -1; dz = np.sin(op) * np.cos(phi); dy = -np.cos(op); el = np.arcsin(np.clip(dz, -1, 1)); az = np.arctan2(dx, -dy); kk = 1.17 + .07 * (1 - V) ** 3 + .10 * np.exp(-((V - .72) / .25) ** 2) * np.clip(dz + .3, 0, 1); P = st(az, el, kk); low = np.clip(-dz - .35, 0, 1); P[..., 2] = np.maximum(P[..., 2], hc[2] - R * 1.16); P[..., 0] *= 1 - low * .25; return P
        c.new('cape', b, solid=R * .10, dens=.9, name='hood', trim=[dict(w=R * .15, sides='0', m=dict(k='cloth', c=c.T['cape'].get('c2') or c.T['cloth'].get('c2') or '#c8a85a'), style='dots')], detail=lambda u, v, co: R * .025 * np.sin(u * 17 + v * 9) * smooth(.1, .5, v)).surface(fn, 26, 10, closed=True, p1=True, flip=False)
        c.new('cape', 'chest', dens=.8, solid=.012, detail=lambda u, v, co: .006 * np.sin(u * 40) * (1 - v)).surface(lambda U, V: c.tor((U - .5) * TAU, lerp(c.zs + .02, c.zs + .10, V), lerp(.050, -.02, V)), 22, 4, closed=True)
    if kind == 'plume':  # 기사 투구를 젖혀 쓴 모양 + 깃
        dome('metal', lambda az: rad(26) - rad(34) * smooth(.9, 1.7, np.abs(az)), 1.15, trim=[dict(w=R * .10, sides='0', m=GOLD)]); band('metal', 27, .10, 1.17)
        cb.plume(c, dict(k='hair', c=c.T['cape']['c'] if c.id != 'leviatte' else '#e8f4f8', c2=c.T['cape'].get('c2') or '#fff'))
        c.new(GOLD, b).ell(at(0, -.62, .92), (R * .11, R * .09, R * .13), 8, 6)
    if kind == 'kettle':
        dome('metal', 24, 1.13, prof=(1, 1.0, 1.02, 1.05), detail=lambda u, v, co: R * .035 * np.exp(-((np.abs(((u * 2) % 1) - .5) - .0) / .02) ** 2)); c.new('metal', b, solid=R * .04, dens=.9, trim=[dict(w=R * .06, sides='0', m=dict(k='metal', c='#8b7a5c'))]).surface(lambda U, V: st((U - .5) * TAU, np.full_like(U, rad(24)), lerp(1.50, 1.12, V)) + A(0, 0, -1) * (R * .20 * (1 - V) ** 1.4)[..., None], 26, 4, closed=True)
    if kind == 'miner':
        dome('leather', lambda az: rad(24) - rad(18) * smooth(.9, 1.8, np.abs(az)), 1.16, stitch=R * .08, stitch_sides='0'); band('metal', lambda az: rad(27) - rad(18) * smooth(.9, 1.8, np.abs(az)), .14, 1.17); c.new('metal', b).tube([at(0, -1.02, .58), at(0, -1.38, .60)], [R * .24, R * .28], nu=12, nv=2, cap1=False); c.new('glow', b, glow=1).ell(at(0, -1.34, .60), (R * .24, R * .12, R * .24), 11, 7)
    if kind == 'greathelm':
        def fn(U, V):
            a = (U - .5) * TAU; x, y = np.sin(a), -np.cos(a); q = (np.abs(x) ** 2.4 + np.abs(y) ** 2.4) ** (-1 / 2.4); z = lerp(-1.02, 1.16, V); k = curve([(0, .80), (.10, .86), (.30, 1.03), (.55, 1.10), (.74, 1.02), (.88, .74), (.96, .38), (1, .02)], V); P = np.stack([x * q * k * 1.0, y * q * k * 1.06 - .10 * np.clip(-y, 0, 1) ** 2 * (V < .8) * np.clip(1 - np.abs(x) * 2.4, 0, 1), z], -1); return hc + P * R
        def ov(px, col):
            x, z = (px.P[:, 0] - hc[0]) / R, (px.P[:, 2] - hc[2]) / R; fr = px.P[:, 1] < hc[1]; g = metal_gold(px); ax = np.abs(x); iris = hexc(c.L['face']['iris'])
            sd = np.hypot(np.maximum(ax - .62, 0), np.maximum(np.abs(z + .02) - .07, 0)) - .13; fr2 = (1 - smooth(.055, .068, sd)) * fr; bar = (1 - smooth(.070, .082, ax)) * fr * (sd > 0); col = mix(col, g, np.maximum(bar, fr2)); col = mix(col, g * .55, (1 - smooth(.010, .024, np.abs(sd - .066))) * fr * .8); col = mix(col, hexc('#1a1026') * np.ones((len(x), 3)), (1 - smooth(-.006, .006, sd)) * fr)
            ex, ez = (ax - .37) / .175, (z + .015) / .150; e = np.hypot(ex, ez); cut = smooth(-.02, .02, (.085 + .20 * (ax - .37)) - (z + .015)); hal = np.clip(1.9 - e, 0, 1) ** 2 * .75; col = mix(col, iris * .9, hal * (sd < 0) * fr); col = mix(col, iris, (1 - smooth(.95, 1.02, e)) * cut * fr); col = mix(col, iris * .25 + .75, (1 - smooth(.45, .85, np.hypot(ex, ez + .10))) * cut * fr)
            h = 1 - smooth(.030, .042, np.hypot((ax - .34) % .16 - .08, (z + .40) % .16 - .08)); return mix(col, col * .18, h * fr * (ax > .22) * (ax < .62) * (z < -.36) * (z > -.72))
        c.new(c.L['face']['base'], b, dens=1.3, name='helm', over=ov, glow=0).surface(fn, 28, 14, closed=True, p0=False, p1=True)
        if c.L.get('horns') in (None, 'none'):
            cb.plume(c, dict(k='hair', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or '#fff'), base=(0, -.10, 1.06), k=1.08)
            for x, l in ((.30, .95), (.10, .78), (-.10, .58)):  # 옆 날개 장식
                c.new(GOLD, b, mirror=True, dens=.8).tube([at(1.02, .02, .10 + x * .4), at(1.16, .26, .20 + x * 1.1), at(1.20, .30 + l * .55, .30 + x * 1.7)], [(R * .05, R * .12), (R * .05, R * .13), (.002, .002)], nu=7, nv=5, back=(1, 0, 0))
        for i in range(10):
            a = i / 10 * TAU + .3; c.new(GOLD, b, dens=.6).ell(hc + A(math.sin(a) * .96, -math.cos(a) * 1.0, -.86) * R, R * .045, 5, 4)
    if kind == 'witch':
        c.new('cloth', b, solid=R * .05, trim=[dict(w=R * .10, sides='0', m=dict(k='cloth', c=c.T['cloth'].get('c2', '#a8c050')))], detail=lambda u, v, co: R * .02 * np.sin(u * 30)).surface(lambda U, V: st((U - .5) * TAU, np.full_like(U, rad(26)), lerp(1.86, 1.04, V)) + A(0, 0, 1) * (R * (.16 * np.sin((U - .5) * TAU * 2 + .6) * (1 - V) + .10 * (1 - V) ** 2 - .06))[..., None], 28, 5, closed=True)
        c.new('cloth', b, dens=1, detail=lambda u, v, co: R * .05 * np.sin(v * 34 + np.sin(u * TAU) * 1.4) * smooth(.15, .4, v)).tube([at(0, .05, .36), at(.02, .08, .92), at(.10, .20, 1.46), at(.34, .44, 1.90), at(.78, .60, 1.98)], [R * 1.06, R * .72, R * .44, R * .24, R * .06], nu=16, nv=12, cap0=False, round1=R * .08)
        band('leather', 33, .20, 1.10, t=.06); c.new('metal', b).prism([(-.11, -.13), (.11, -.13), (.11, .13), (-.11, .13)], .05, bevel=.02).xf(xform(at(0, -1.10, .52), rot_axis('X', -14), R)); c.new('glow', b).ell(at(0, -1.14, .52), R * .06, 7, 5)
    if kind == 'jester':
        dome('cloth', lambda az: rad(20) - rad(30) * smooth(.9, 1.8, np.abs(az)), 1.12, qu=2); band('metal', lambda az: rad(21) - rad(30) * smooth(.9, 1.8, np.abs(az)), .16, 1.14)
        for q, p in (('L', 1), ('R', -1)):
            chain_bones(c, f'ear{q}', 'head', [at(p * .50, .05, .98), at(p * 1.02, .08, 1.50), at(p * 1.66, .06, 1.22)]); c.springs.append(dict(bones=[f'ear{q}1', f'ear{q}2'], stiff=50, drag=.18, grav=2))
            mt = dict(k='cloth', c=c.T['cloth']['c'] if p > 0 else c.T['cape']['c']); w = lambda V, uv, q=q: {'head': 1 - smooth(.1, .3, uv[:, 1]), f'ear{q}1': smooth(.1, .3, uv[:, 1]) * (1 - smooth(.5, .7, uv[:, 1])), f'ear{q}2': smooth(.5, .7, uv[:, 1])}
            c.new(mt, w, detail=lambda u, v, co: R * .03 * np.sin(v * 40)).tube([at(p * .34, .05, .66), at(p * .66, .06, 1.24), at(p * 1.22, .08, 1.50), at(p * 1.66, .06, 1.20), at(p * 1.74, .02, .78)], [R * .60, R * .44, R * .30, R * .17, R * .05], nu=12, nv=11, cap0=False); c.new('metal', f'ear{q}2').ell(at(p * 1.74, .02, .66), R * .13, 9, 7)
        c.new(dict(k='cloth', c='#c8385a'), 'head', detail=lambda u, v, co: R * .03 * np.sin(v * 40)).tube([at(0, .30, .70), at(0, .80, 1.30), at(0, 1.40, 1.20), at(0, 1.62, .70)], [R * .55, R * .36, R * .20, R * .05], nu=10, nv=8, cap0=False); c.new('metal', 'head').ell(at(0, 1.64, .60), R * .12, 9, 7)
    if kind in ('straw', 'veil'):
        mt = 'hair' if kind == 'straw' else dict(k='straw', c='#e8b84a', c2='#fff0b0'); rg = lambda u, v, co: R * .022 * np.sin(v * 46) + R * .012 * np.sin(u * 190)
        c.new(mt, b, solid=R * .05, detail=rg, strand=.5).surface(lambda U, V: st((U - .5) * TAU, np.full_like(U, rad(26)), lerp(1.95 if kind == 'straw' else 1.60, 1.04, V)) + A(0, 0, 1) * (R * (.10 * np.sin((U - .5) * TAU * 3 + 1) * (1 - V) - .20 * (1 - V) ** 1.3))[..., None], 28, 5, closed=True)
        dome(mt, 25, 1.12, prof=(1, 1.06, 1.16, 1.10), detail=rg, strand=.5); band(dict(k='cloth', c=c.T['cape']['c'] if kind == 'straw' else '#5a3a1a'), 32, .22, 1.15)
        if kind == 'straw':
            for i in range(9):
                a = rad(r.uniform(-60, 240)); d = _out(a, 0); q = st(np.array(a), np.array(rad(26)), 1.93) + A(0, 0, 1) * R * (.10 * math.sin(a * 3 + 1) - .20); p = q; lock(c, [p - d * R * .06, p + d * R * .10 + A(0, 0, -.05) * R, p + d * R * .22 + A(0, 0, -.20) * R], R * .06, R * .03, back=(0, 0, 1), nv=3, nu=5)
    if kind == 'mitre':
        def fn(U, V):
            a = (U - .5) * TAU; x, y = np.sin(a), -np.cos(a); w = curve([(0, .94), (.3, 1.08), (.7, .86), (1, .05)], V); d = curve([(0, .98), (.4, .80), (1, .04)], V); return hc + np.stack([x * w, y * d + .02, .36 + 1.62 * V - .12 * np.cos(a) * -1 * (1 - V) * .5], -1) * R
        def ov(px, col):
            x, z = (px.P[:, 0] - hc[0]) / R, (px.P[:, 2] - hc[2]) / R; t = np.clip((z - .72) / .86, 0, 1); w = .27 * np.sin(np.pi * t ** .62) ** .9; w2 = .27 * np.sin(np.pi * np.clip((z - .86) / .52, 0, 1) ** .62) ** .9 * .52; cr = (np.abs(x) < w) * ((np.abs(x) > w2) | (np.abs(x) < w2 * .42)); return mix(col, metal_gold(px), cr * 1.0)
        c.new('cloth', b, over=ov, solid=R * .05, trim=[dict(w=R * .16, sides='0', m=GOLD, style='dots')]).surface(fn, 22, 9, closed=True, p1=True)
        for s in (-1, 1):
            c.new('cape', b, solid=.008, trim=[dict(w=R * .06, sides='u0', m=GOLD)]).surface(lambda U, V, s=s: at(0, 0, 0) + np.stack([(s * .32 + (.5 - U) * .34), .98 + .16 * (1 - V), lerp(-1.25, .50, V)], -1) * R, 3, 6)
    if kind == 'flower':
        for i in range(9):
            a = rad(-100 + i * 25); s = 1.25 if i == 4 else .9 + .25 * (i % 2); p = st(a, rad(44) + rad(5) * (i % 2), 1.25); rose(c, p, R * .23 * s, norm(p - hc), 'cape' if i % 3 else 'glow')
        for i in range(8):
            a = rad(-108 + i * 31); p = st(a, rad(39), 1.23); d = _out(a, .1); leaf(c, p, p + (d * .5 + A(math.cos(a) * .3, math.sin(a) * .3, .16)) * R * .8, R * .15, d, dict(k='leaf', c='#5a8f42', c2='#a8d070'))
    if kind == 'flame':
        band('metal', 32, .13, 1.12); 
        for i in range(9):
            a = rad(-120 + i * 30) if i < 9 else 0; s = 1.2 - abs(i - 4) * .12; p = st(a, rad(44), 1.02); d = _out(a, .2); lock(c, [p, p + d * R * .16 + A(0, .10, .42) * R * s, p + d * R * .06 + A(0, .30, .92) * R * s, p + d * R * .10 + A(0, .30, 1.30) * R * s], R * .22 * s, R * .13 * s, mat=dict(c.T['glow'], k='glow'), bone='flame', back=tuple(d), flame=True, glow=1, prof=(.6, 1, .8, .4, 0))
        c.J['flame'] = ('head', at(0, .1, .62), at(0, .1, 1.2))
    if kind == 'stained':  # 스테인드글라스 후광
        cen = at(0, .62, .62)
        for i in range(11):
            a = rad(-125 + i * 25); d = A(math.sin(a), 0, math.cos(a)); col = ('#c83a4a', '#f0c050', '#3a7ac8')[i % 3]; L_ = 1.02 if i % 2 == 0 else .82
            c.new(dict(k='glass', c=col, c2='#ffe9a8'), b, glow=.55, pane=13, trim=[dict(w=R * .05, m=GOLD)], dens=.9).prism([(-.12, .62), (.12, .62), (.20, .62 + L_ * .62), (0, .62 + L_), (-.20, .62 + L_ * .62)], .05).xf(xform(cen, rot_axis('Y', math.degrees(a)), R))
        c.new(GOLD, b).tube([cen + A(math.sin(t), 0, math.cos(t)) * R * .66 for t in np.linspace(-2.4, 2.4, 13)], [R * .05] * 13, nu=6, nv=20, back=(0, 1, 0))


def metal_gold(px, c='#e2b04a'):
    from .paint import metal_col
    return metal_col(px, hexc(c), gold=True)


def leaf(c, a, b, w, up, mat='cape', bone='head', bend=.12, **o):
    """잎사귀 한 장."""
    a, b, up = A(*a), A(*b), norm(A(*up)); L = np.linalg.norm(b - a); mid = (a + b) / 2 + up * L * bend; T = norm(b - a); S = norm(np.cross(T, up))
    def fn(U, V):
        P = a + (b - a) * V[..., None] + up * (4 * V * (1 - V) * L * bend)[..., None]; k = np.sin(np.clip(V, 0, 1) ** .72 * math.pi) * (1 - .25 * V); x = U * 2 - 1; return P + S * (x * k * w)[..., None] + up * (np.abs(x) * k * w * .28)[..., None]
    return c.new(mat, bone, **{'dens': .9, **o}).surface(fn, 4, 5, flip=False)


def rose(c, p, r, d, mat='cape', bone='head'):
    """겹꽃: 꽃잎 고리 세 겹."""
    d = norm(A(*d)); X = norm(np.cross(d, A(0, .3, 1))); Y = np.cross(d, X); mt = c.m(mat); mt = dict(k='cloth', c=mt['c'], c2=mt.get('c2'))
    for ring, (n, ro, h, lift) in enumerate(((5, 1.0, .10, .20), (4, .66, .30, .55), (3, .36, .48, .85))):
        for i in range(n):
            a = (i + ring * .4) / n * TAU
            def fn(U, V, a=a, ro=ro, h=h, lift=lift):
                b = a + (U - .5) * TAU / n * 1.35; rr = ro * r * V ** .8 * (1 - .22 * np.abs(U - .5) ** 2 * 4 * V); q = X * np.cos(b)[..., None] + Y * np.sin(b)[..., None]; return p + q * rr[..., None] + d * (r * (h * .5 + lift * V ** 1.5 * .62))[..., None]
            c.new(dict(mt, c=mt['c'] if ring else (mt.get('c2') or mt['c'])), bone, dens=.7).surface(fn, 3, 3, flip=True)
