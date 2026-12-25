"""사람형 몸: 몸통 조각, 옷과 갑옷, 팔다리, 망토, 날개, 꼬리, 주둥이."""
import math
import numpy as np
from .geo import A, Part, TAU, curve, lerp, norm, rad, smooth, xform, rot_axis, by_height, along
from .paint import hexc, lab, rgb, mix, tone, noise, metal_col
from .sculpt import Sculpt
from .human import C, GOLD, chain_bones, chain_w, leaf, lock, rose, metal_gold, _out

FEM = {'rosaline', 'lumiere', 'morrigelle', 'ironmarta', 'nettlejen', 'brasswyn', 'hexpot', 'leviatte', 'tidenun', 'nocthrone', 'brinequeen', 'waxseraph'}


def setup(c):
    """치수와 뼈대. 뼈는 팔다리 방향을 따르고 팔은 A자로 벌린다."""
    L = c.L; g = lambda k, d=1.0: L.get(k, d); w = g('wide'); c.wd = w; c.fem = c.id in FEM; c.ak = g('arm')
    c.R = .258 * g('head'); c.W = W = .150 * (.35 + .65 * w) * (.93 if c.fem else 1.0) * (1 + .12 * max(0, c.ak - 1)); c.leg = .385 * g('leg'); c.hz = hz = c.leg + .035; c.ht = .325 * g('torsoH'); c.zs = zs = hz + c.ht
    c.hc = (0, -.012, zs + .018 + c.R * .80); c.H = c.hc[2] + c.R; big = c.ak >= 1.55; a = rad(37); d = A(math.sin(a), 0, -math.cos(a)); c.ad = d
    c.ra = .047 * c.ak ** .75 * (.92 if c.fem else 1); c.l1 = .148 * (1.18 if big else 1); c.l2 = .142 * (1.24 if big else 1); c.sh = A(W * .90 + (c.ra - .047) * .7, .008, zs - .052); c.el = c.sh + d * c.l1 + A(0, .004, 0); c.wr = c.el + d * c.l2 + A(0, -.006, 0); c.hk = max(.85, c.ra / .047) ** .9; c.gp = c.wr + d * .040 * c.hk
    c.lr = .064 * (.45 + .55 * w); c.lx = W * .50; c.hp = A(c.lx, .0, hz - .005); c.kn = A(c.lx * 1.10, -.008, .055 + (hz - .06) * .50); c.an = A(c.lx * 1.18, .012, .058); J = c.J
    J['root'] = (None, A(0, 0, 0), A(0, 0, .08)); J['hips'] = ('root', A(0, 0, hz), A(0, 0, hz + .06)); J['spine'] = ('hips', A(0, 0, hz + c.ht * .28), A(0, 0, hz + c.ht * .52)); J['chest'] = ('spine', A(0, 0, hz + c.ht * .52), A(0, 0, zs - .01)); J['neck'] = ('chest', A(0, .004, zs - .01), A(0, 0, zs + .035)); J['head'] = ('neck', A(0, 0, zs + .035), A(0, 0, zs + .035 + c.R))
    for q, s in (('L', 1), ('R', -1)):
        f = A(s, 1, 1); J['arm' + q] = ('chest', c.sh * f, c.el * f); J['fore' + q] = ('arm' + q, c.el * f, c.wr * f); J['hand' + q] = ('fore' + q, c.wr * f, (c.wr + d * .07 * c.hk) * f)
        J['leg' + q] = ('hips', c.hp * f, c.kn * f); J['shin' + q] = ('leg' + q, c.kn * f, c.an * f); J['foot' + q] = ('shin' + q, c.an * f, (c.an + A(0, -.085, -.030)) * f)
    J['wpn'] = ('handR', c.gp * A(-1, 1, 1), c.gp * A(-1, 1, 1) + A(0, -.1, 0)); J['off'] = ('handL', c.gp.copy(), c.gp + A(0, -.1, 0)); return c


def tor_w(c):
    hz, h = c.hz, c.ht; return by_height([(hz + h * .16, {'hips': 1}), (hz + h * .34, {'spine': 1}), (hz + h * .52, {'spine': .55, 'chest': .45}), (hz + h * .70, {'chest': 1}), (c.zs + .5, {'chest': 1})])


def torso_sculpt(c, bare=False):
    W, hz, zs, h = c.W, c.hz, c.zs, c.ht; dp = .62 + .10 * (c.wd > 1.15); wa = (.64 if c.fem else .76) * W; e = lambda p, r: Part(None, None).ell(p, r, 22, 14, up=1); gut = c.L.get('gut', 0) + (.25 if c.wd >= 1.3 else 0)
    B = [e((0, .004, hz + .012), (W * (.88 if c.fem else .82), W * dp * 1.02, .078)), e((0, -.004 - gut * W * .25, hz + h * .36), (wa * (1 + gut), W * dp * (.80 + gut), h * .30)), e((0, .002, hz + h * .68), (W * .90, W * dp * 1.0, h * .30)), e((W * .62, .008, zs - .045), (.062, .058, .046)), e((-W * .62, .008, zs - .045), (.062, .058, .046)), e((0, .010, zs - .012), (W * .52, W * .40, .040))]
    S = Sculpt(B, .0125, 6); y = -W * dp
    if c.fem:
        S.pull((W * .40, y * .98, hz + h * .66), (.056, .07, .052), .020)
    if bare:
        S.crease([(0, y, hz + h * .92), (0, y * 1.05, hz + h * .55), (0, y, hz + h * .20)], .012, .0055).crease([(W * .06, y, hz + h * .60), (W * .42, y * .95, hz + h * .565), (W * .78, y * .55, hz + h * .66)], .013, .0075); S.pull((W * .42, y * .96, hz + h * .72), (.062, .06, .048), .010)
        for k in (.46, .33):
            S.crease([(0, y, hz + h * k), (W * .40, y * .9, hz + h * (k + .01))], .010, .0035)
    c.zb = hz - .075; c.tf = S.column(lambda z: np.zeros_like(np.asarray(z, float)), c.zb, zs + .012); c.ts = S; S.drop()
    c.tor = lambda az, z, off=0.0: c.tf.at(az, z, off)


def shell(c, mat, z0, z1, off, nu=22, nv=5, a0=-math.pi, a1=math.pi, prof=None, w=None, p1=False, **o):
    """몸통 표면에서 띄운 옷감. z0, z1은 값이거나 방위의 함수."""
    f0, f1 = (z0 if callable(z0) else lambda a: np.full_like(a, z0)), (z1 if callable(z1) else lambda a: np.full_like(a, z1)); cl = a1 - a0 > TAU - .01
    def fn(U, V):
        a = lerp(a0, a1, U); z = f0(a) + (f1(a) - f0(a)) * V; return c.tor(a, z, off if prof is None else off * curve(prof, V))
    return c.new(mat, w or tor_w(c), **o).surface(fn, nu, nv, closed=cl, p1=p1)


def ring(c, mat, z, h, off, t=.010, nu=22, w=None, tilt=0.0, **o):
    """몸통을 두르는 도톰한 띠(허리띠, 깃)."""
    def fn(U, V):
        a = (U - .5) * TAU; x = V * 2 - 1; return c.tor(a, z + x * h / 2 + tilt * np.cos(a), off + t * np.sqrt(np.clip(1 - np.abs(x) ** 3, 0, 1)))
    return c.new(mat, w or tor_w(c), **o).surface(fn, nu, 4, closed=True)


def leg_w(c, th=.75, sh=0.0):
    """치마는 골반을 따르다가 아래로 갈수록 허벅지와 정강이를 따라간다."""
    def f(V, uv):
        s = smooth(-c.W * .5, c.W * .5, V[:, 0]); fr = 1 - smooth(-.05, .05, V[:, 1]); k = np.clip((c.hz + .03 - V[:, 2]) / (c.hz + .03 - c.kn[2]), 0, 1) ** (.8 - .3 * fr) * (th + (1 - th) * .85 * fr); q = np.clip((c.kn[2] + .03 - V[:, 2]) / max(c.kn[2] - .03, .02), 0, 1) * sh; return {'hips': 1 - k, 'legL': k * s * (1 - q), 'legR': k * (1 - s) * (1 - q), 'shinL': k * s * q, 'shinR': k * (1 - s) * q}
    return f


def skirt(c, mat, zt, zb, off=.012, flare=.06, folds=9, fold=.010, th=.75, sh=0.0, a0=-math.pi, a1=math.pi, nu=26, nv=5, pw=.8, hem=0.0, zig=0, **o):
    cl = a1 - a0 > TAU - .01; ph = c.rng.uniform(0, 6)
    def fn(U, V):
        a = lerp(a0, a1, U); d = 1 - V; e = zb + hem * np.cos(a) + (zig and (np.abs((U * zig) % 1 - .5) * 2 - .5) * .03); z = e + (zt - e) * V; q = c.tor(a, np.maximum(z, c.hz - .01), off); r = (flare * d ** pw + fold * d ** .7 * np.sin(a * folds + ph + 1.2 * np.sin(a * 2)))[..., None]; q = q + np.stack([np.sin(a), -np.cos(a), 0 * a], -1) * r; q[..., 2] = z; return q
    return c.new(mat, leg_w(c, th, sh), **{'solid': .007, 'dens': 1.0, **o}).surface(fn, nu, nv, closed=cl)


# ── 덧칠 무늬 ─────────────────────────────────────────
def lacing(c, z0, z1, col='#f0dcb0', w=.024, n=5):
    def f(px, k):
        x, z, fr = px.P[:, 0], px.P[:, 2], px.N[:, 1] < -.1; t = (z - z0) / (z1 - z0) * n; i = t % 1; on = fr * (z > z0) * (z < z1); gap = (1 - smooth(w * .30, w * .38, np.abs(x))) * on; k = mix(k, k * .30, gap * .9); xx = np.minimum(np.abs(x / w - (i * 2 - 1)), np.abs(x / w + (i * 2 - 1))) * w; l = (1 - smooth(.0024, .0040, xx)) * on * (np.abs(x) < w * 1.04); k = mix(k, k * .45, (1 - smooth(.0040, .0068, xx)) * on * (np.abs(x) < w * 1.1)); k = mix(k, tone(hexc(col), px.light() + .12), l); ey = np.hypot(np.abs(x) - w * 1.08, ((t + .5) % 1 - .5) * (z1 - z0) / n); return mix(k, metal_gold(px), (1 - smooth(.0036, .005, ey)) * on)
    return f


def buttons(c, z0, z1, n=4, col='#e2b04a', x0=0.0):
    def f(px, k):
        x, z, fr = px.P[:, 0] - x0, px.P[:, 2], px.N[:, 1] < -.1; on = fr * (z > z0 - .01) * (z < z1 + .01); k = mix(k, k * .55, (1 - smooth(.0012, .0030, np.abs(x + .012))) * on * .8); t = np.clip((z - z0) / (z1 - z0) * (n - 1), 0, n - 1); d = np.hypot(x, (t - np.rint(t)) * (z1 - z0) / (n - 1)); k = mix(k, k * .45, (1 - smooth(.0075, .0110, d)) * fr); return mix(k, metal_col(px, hexc(col), gold=True), (1 - smooth(.0060, .0072, d)) * fr)
    return f


def emblem(c, kind, z, r, col='#e2b04a', x0=0.0, back=False):
    """가슴이나 앞자락에 수놓은 문장. 원소마다 모양이 다르다."""
    def sd(x, y):
        a = np.arctan2(x, y); q = np.hypot(x, y)
        if kind == 'fire':
            return np.minimum(np.hypot(x * 1.15, y + .30) - .52, np.maximum(np.abs(x + .10 * np.sin(y * 5)) - .40 * np.clip(1 - y, 0, 1) * .8, np.abs(y - .30) - .68))
        if kind == 'water':
            return np.minimum(np.hypot(x, y + .28) - .52, np.maximum(np.abs(x) - .46 * np.clip((.95 - y) / 1.1, 0, 1), -y - .25))
        if kind == 'wood':
            return q - (.34 + .52 * np.abs(np.cos(a * 1.5)) ** .8)
        if kind == 'dark':
            return np.maximum(q - .80, -(np.hypot(x - .34, y - .10) - .62))
        return q - (.40 + .45 * (np.abs(np.cos(a * 4)) ** 3))
    def f(px, k):
        x, y = (px.P[:, 0] - x0) / r, (px.P[:, 2] - z) / r; fr = (px.N[:, 1] > .1) if back else (px.N[:, 1] < -.1); d = sd(x, y); k = mix(k, k * .45, (1 - smooth(.06, .16, d)) * fr * .8); return mix(k, metal_col(px, hexc(col), gold=True), (1 - smooth(-.02, .04, d)) * fr)
    return f


def layers(*fs):
    def f(px, k):
        for q in fs:
            if q:
                k = q(px, k)
        return k
    return f


# ── 몸통 옷 ─────────────────────────────────────────
def torso(c):
    k = c.L.get('torso', 'tunic'); sk = c.L.get('skirt', 'none'); hz, zs, h, W = c.hz, c.zs, c.ht, c.W; bare = k == 'bare'; el = c.L['el'] if 'el' in c.L else 'light'; torso_sculpt(c, bare); beast = c.T['body']['k'] in ('fur', 'scale', 'feather', 'stone', 'bark'); gold = dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a') if k == 'plate' else GOLD; tr = lambda w, s='v', m=None, **o: dict(w=w, sides=s, m=m or dict(k='cloth', c=c.T['cloth'].get('c2') or '#d8b45c'), **o); el_ = el
    neck = 'bone' if c.L.get('kind') == 'skull' else None
    c.new('body', [('neck', .8), ('chest', .2)], dens=.8).tube([(0, .010, zs - .035), (0, .004, zs + .02), (0, -.004, zs + .085)], [(.062, .058), (.052, .052), (.058, .058)], nu=12, nv=3, cap0=False, cap1=False)
    pants = dict(c.T['cloth'], c=rgb(lab(hexc(c.T['cloth']['c'])) * [.80, .80, .80])); pants.pop('c2', None); pants['k'] = 'cloth'; c.pants = pants
    if bare:
        shell(c, 'body', c.zb, zs + .012, 0, 24, 10, p1=True, dens=1.05, stroke=16, belly=(lambda px: smooth(.35, .75, -px.N[:, 1]) * smooth(.12, .0, np.abs(px.P[:, 0]) - W * .28) * .9) if beast else None); shell(c, 'cloth', c.zb, hz + .035, .008, 22, 3); ring(c, 'leather', hz + .040, .030, .006, .009, stitch=.005)
    elif k == 'tunic':
        shell(c, 'cloth', c.zb, zs + .010, .006, 24, 8, p1=True, over=layers(buttons(c, hz + h * .36, zs - .045, 4)), qu=2); ring(c, dict(c.T['cloth'], c=c.T['cloth'].get('c2') or '#f0e0b0', k='cloth'), zs + .004, .040, .012, .010, tilt=-.016); shell(c, 'leather', hz + h * .50, zs - .012, .016, 22, 5, stitch=.007, trim=[tr(.010, 'v', GOLD)], over=layers(lacing(c, hz + h * .54, zs - .05, n=3)), solid=.006) if c.L['star'] >= 3 else None
    elif k == 'leather':
        shell(c, dict(c.T['cloth'], k='cloth'), c.zb, zs + .010, .004, 22, 6, p1=True); lo = lambda a: hz + .030 + .010 * np.cos(a); hi = lambda a: zs - .010 - .042 * np.clip(np.cos(a), 0, 1) ** 2; shell(c, 'leather', lo, hi, .015, 24, 7, solid=.008, stitch=.007, trim=[tr(.011, 'v', dict(k='leather', c=c.T['leather'].get('c2') or '#c08a4a'))], over=lacing(c, hz + h * .40, zs - .070, n=4))
        for s in (0, 1):
            pass
        c.new('leather', tor_w(c), dens=1, solid=.006, stitch=.005).surface(lambda U, V: c.tor(lerp(rad(-62), rad(56), V), lerp(hz + h * .42, zs - .004, V) + (U - .5) * .030, .024), 3, 9); c.new('metal', 'chest', dens=1).ell(tuple(c.tor(0, hz + h * .72, .028)), (.016, .008, .016), 9, 6)
    elif k == 'mail':
        mail = dict(k='scale', c=c.T['metal']['c'], c2='#e8ecf4'); shell(c, mail, c.zb, zs + .010, .008, 24, 8, p1=True, cell=.017, dens=1.1); tb = dict(c.T['cloth']); a1 = rad(62)
        shell(c, tb, hz + .02, lambda a: zs - .006 - .034 * np.clip(np.cos(a), 0, 1), .018, 12, 7, -a1, a1, solid=.005, trim=[tr(.010, 'uv')], over=emblem(c, el_, hz + h * .62, .052, tb.get('c2') or '#e2b04a'), qu=2); shell(c, tb, hz + .02, zs - .006, .018, 10, 6, math.pi - a1, math.pi + a1, solid=.005, trim=[tr(.010, 'uv')], qu=2); ring(c, 'metal', zs + .004, .034, .014, .010, tilt=-.014)
    elif k == 'plate':
        shell(c, dict(k='scale', c=rgb(lab(hexc(c.T['metal']['c'])) * [.62, .5, .5]), c2='#c8ccd8'), c.zb, zs + .010, .004, 22, 6, p1=True, cell=.016); lo = lambda a: hz + h * .30 + .012 * np.cos(a); hi = lambda a: zs - .008 - .030 * np.clip(np.cos(a), 0, 1) ** 2
        def ridge(u, v, co):
            x = np.abs(co[:, 0]); fr = smooth(0, -.04, co[:, 1]); return fr * (.0045 * np.exp(-(x / .010) ** 2) - .0028 * np.exp(-((x - W * .52 - .03 * (v - .5)) / .006) ** 2)) + .0025 * np.exp(-((v - .22) / .04) ** 2)
        shell(c, 'metal', lo, hi, .020, 26, 8, prof=(.8, 1.05, 1.25, 1.15, .85), solid=.009, dens=1.2, trim=[tr(.011, 'v', gold)], detail=ridge, over=emblem(c, el_, hz + h * .70, .036, gold['c'])); shell(c, 'metal', hz + .022, hz + h * .34, .013, 24, 4, dens=1.0, detail=lambda u, v, co: .0035 * np.abs(np.sin(v * math.pi * 3)), trim=[tr(.006, '0', gold)])
        def gor(U, V):
            a = (U - .5) * TAU; return c.tor(a, lerp(zs - .020, zs + .050, V) - .018 * np.cos(a) * (1 - V * .4), lerp(.030, -.012, smooth(0, .55, V)) + .016 * V ** 3)
        c.new('metal', [('chest', .75), ('neck', .25)], dens=1, solid=.007, trim=[tr(.009, 'v', gold)]).surface(gor, 22, 5, closed=True)
    elif k == 'robe':
        shell(c, 'cloth', c.zb, zs + .010, .008, 24, 8, p1=True); st = dict(k='cloth', c=c.T['cape']['c'] if c.T['cape']['c'] != c.T['cloth']['c'] else (c.T['cloth'].get('c2') or '#d8b45c')); c.stole = st
        for s in (1,):
            c.new(st, tor_w(c), mirror=True, dens=1.1, solid=.005, trim=[tr(.008, 'u', GOLD)]).surface(lambda U, V: c.tor(lerp(rad(12), rad(38), U) * lerp(1.0, 1.55, V), lerp(hz + .02, zs + .004, V), .017), 3, 7)
        ring(c, st, zs + .006, .044, .016, .012, tilt=-.012, trim=[tr(.007, 'v', GOLD)]); c.new('glow', 'chest', dens=1).ell(tuple(c.tor(0, hz + h * .80, .026)), (.017, .010, .021), 9, 7); c.new(GOLD, 'chest', dens=.8).tube([c.tor(rad(40) * t, zs - .012 - .055 * (1 - t * t), .024) for t in np.linspace(-1, 1, 9)], [.0035] * 9, nu=5, nv=12)
    # 허리띠
    if k != 'bare':
        z = hz + (.034 if k in ('plate', 'mail') else .040); ring(c, 'leather', z, .034, .016, .010, stitch=.005, trim=[tr(.004, 'v', dict(k='leather', c=c.T['leather'].get('c2') or '#c08a4a'))]); p = c.tor(0, z, .028); M = xform(p, rot_axis('X', 0), 1); c.new(gold if k == 'plate' else GOLD, 'hips', dens=1.2).prism([(-.026, -.022), (.026, -.022), (.026, .022), (-.026, .022)], .012, bevel=.004).xf(M)
        c.new('glow' if c.L['star'] >= 4 else 'leather', 'hips', dens=1).ell((p[0], p[1] - .006, p[2]), (.013, .007, .012), 8, 6)
        if k in ('leather', 'tunic') and c.L['star'] <= 4:
            q = c.tor(rad(74), z - .030, .034); c.new('leather', [('hips', .8), ('legL', .2)], dens=1, stitch=.005, over=lambda px, col: mix(col, metal_gold(px), 1 - smooth(.005, .006, np.hypot(px.P[:, 1] - q[1], px.P[:, 2] - q[2])))).box(tuple(q), (.017, .026, .028), .008, rot=rot_axis('Z', -14))
    # 아랫단
    zt = hz + .030
    if sk == 'short':
        short = c.kn[2] + .040; skirt(c, 'leather' if k == 'bare' and c.T['cloth']['k'] == 'leather' else dict(c.T['cloth']), zt, short, .012, .058, 8, .010, trim=[tr(.013, '0', None, style='braid' if c.L['star'] >= 4 else '')], qu=4, stripes=12, zig=0 if c.L['star'] > 2 else 14)
    if sk == 'long':
        b = c.id in ('morrigelle', 'rosaline', 'lumiere', 'nettlejen'); skirt(c, dict(c.T['cloth']), zt, .030 if k == 'robe' else .055, .012, .125 if b else .095, 10, .016, th=.62, sh=.55, nu=30, nv=8, pw=.72, trim=[tr(.022, '0', GOLD if c.L['star'] >= 5 else None, style='dots' if c.L['star'] >= 5 else 'braid')], qu=4, stripes=12)
        if k == 'robe':
            c.new(c.stole, leg_w(c, .62, .55), mirror=True, dens=1.1, solid=.005, trim=[tr(.008, 'u', GOLD), tr(.020, '0', GOLD, style='dots')], over=emblem(c, el_, .135, .030, '#e2b04a', x0=c.W * .34)).surface(lambda U, V: _front_strip(c, U, V, zt, .075, .127 if b else .098), 3, 8)
    if sk == 'tasset':
        skirt(c, dict(c.T['cloth']), zt, c.kn[2] + .030, .008, .046, 8, .010, trim=[tr(.012, '0')], qu=4, stripes=12); n = 6
        for i in range(n):
            a = (i + .5) / n * TAU - math.pi; hw = TAU / n * .46; big = abs(abs(a) - rad(90)) < rad(40); zb = c.kn[2] + (.055 if big else .075)
            def fn(U, V, a=a, hw=hw, zb=zb):
                x = U * 2 - 1; e = zb + .024 * x * x; z = e + (zt + .004 - e) * V; aa = a + x * hw * lerp(.92, 1.0, V); q = c.tor(aa, np.maximum(z, hz - .01), .022); d = np.stack([np.sin(a) * np.ones_like(aa), -np.cos(a) * np.ones_like(aa), 0 * aa], -1); q = q + d * (.050 * (1 - V) ** .85 + .007 * (1 - x * x))[..., None]; q[..., 2] = z; return q
            c.new('metal', leg_w(c, .55), dens=1.05, solid=.007, trim=[tr(.007, 'uv', gold)], detail=lambda u, v, co: .0035 * np.exp(-((v - .36) / .03) ** 2) + .0035 * np.exp(-((v - .70) / .03) ** 2)).surface(fn, 4, 4)


def _front_strip(c, U, V, zt, zb, flare):
    a = lerp(rad(12), rad(36), U); d = 1 - V; z = lerp(zb, zt, V); q = c.tor(a * lerp(.78, 1, V), np.maximum(z, c.hz - .01), .020); q = q + np.stack([np.sin(a), -np.cos(a), 0 * a], -1) * (flare * d ** .72 + .010 * d)[..., None]; q[..., 2] = z; return q


# ── 팔다리 ─────────────────────────────────────────
def arm_w(V, uv=None):
    return None


def arms(c):
    k = c.L.get('torso', 'tunic'); sh, el, wr, d, r = c.sh, c.el, c.wr, c.ad, c.ra; aw = along(['armL', 'foreL'], [.52], .11); top = sh - d * .012; k2 = c.T['cloth'].get('c2'); gold = dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a') if k == 'plate' else GOLD; sect = lambda th, v: 1 + .05 * np.cos(2 * th)
    full = lambda s: [(r * 1.10 * s, r * 1.14 * s), (r * 1.02 * s, r * 1.06 * s), (r * .86 * s, r * .88 * s), (r * .98 * s, r * .98 * s), (r * .74 * s, r * .74 * s)]; P = [top, lerp(sh, el, .55), el, lerp(el, wr, .42), wr + d * .010]; o = dict(mirror=True, dens=.95)
    skin = k in ('bare', 'tunic', 'leather')
    if skin:
        c.new('body', aw, **o, stroke=16).tube(P, full(1.0), nu=11, nv=10, sect=sect, round0=.03, cap1=False)
    if k in ('tunic', 'leather'):  # 부푼 소매
        c.new('cloth', aw, **o, detail=lambda u, v, co: .004 * np.sin(v * 30 + 2 * np.sin(u * TAU)) * smooth(0, .3, v), trim=[dict(w=.010, sides='1', m=dict(k='cloth', c=k2 or '#d8b45c'))]).tube([sh - d * .022, lerp(sh, el, .35), lerp(sh, el, .78), lerp(sh, el, .98)], [r * 1.18, r * 1.42, r * 1.34, r * 1.06], nu=12, nv=6, cap1=False, round0=.035)
    if k == 'mail':
        c.new(dict(k='scale', c=c.T['metal']['c'], c2='#e8ecf4'), aw, **o, cell=.017).tube([sh - d * .02, lerp(sh, el, .5), lerp(el, wr, .10)], [r * 1.22, r * 1.24, r * 1.18], nu=12, nv=6, cap1=False, round0=.035); c.new('cloth', 'foreL', **o).tube([lerp(el, wr, .0), wr], [r * 1.0, r * .85], nu=11, nv=3)
    if k == 'plate':
        c.new(dict(k='scale', c=rgb(lab(hexc(c.T['metal']['c'])) * [.62, .5, .5]), c2='#c8ccd8'), aw, **o, cell=.016).tube(P, full(1.02), nu=10, nv=8, round0=.03, cap1=False); c.new('metal', 'armL', **o, trim=[dict(w=.007, sides='v', m=gold)]).tube([lerp(sh, el, .18), lerp(sh, el, .82)], [r * 1.26, r * 1.16], nu=12, nv=3, cap0=False, cap1=False, up=6)
        c.new('metal', [('foreL', .6), ('armL', .4)], **o, trim=[dict(w=.006, sides='uv', m=gold)]).ell(tuple(el + A(.006, .006, 0)), (r * 1.20, r * 1.34, r * 1.10), 11, 8); c.new(gold, [('foreL', .6), ('armL', .4)], **o).ell(tuple(el + A(r * .75, .012, r * .62)), (.012, .012, .012), 7, 5)
    if k == 'robe':  # 넓은 종 모양 소매
        c.new('cloth', aw, **o, solid=.006, detail=lambda u, v, co: .005 * np.sin(u * TAU * 5 + v * 5) * smooth(.3, 1, v), trim=[dict(w=.018, sides='1', m=GOLD if c.L['star'] >= 5 else dict(k='cloth', c=k2 or '#d8b45c'), style='braid')]).tube([sh - d * .022, lerp(sh, el, .5), lerp(el, wr, .1), lerp(el, wr, .92)], [r * 1.18, r * 1.30, r * 1.42, (r * 1.95, r * 2.25)], nu=14, nv=8, cap1=False, round0=.035); c.new('body', 'foreL', **o).tube([lerp(el, wr, .5), wr + d * .010], [r * .85, r * .72], nu=9, nv=2, cap1=False)
    # 팔목
    if k in ('tunic', 'leather', 'mail'):
        m = 'metal' if k == 'mail' or c.L.get('shoulders') == 'plate' else 'leather'; c.new(m, 'foreL', **o, stitch=.006 if m == 'leather' else None, trim=[dict(w=.008, sides='v', m=gold if m == 'metal' else dict(k='leather', c=c.T['leather'].get('c2') or '#c08a4a'))]).tube([lerp(el, wr, .26), lerp(el, wr, .62), lerp(el, wr, 1.0)], [r * 1.18, r * 1.14, r * 1.02], nu=12, nv=3, cap0=False, cap1=False, up=6)
    if k == 'plate':
        c.new('metal', 'foreL', **o, trim=[dict(w=.008, sides='v', m=gold)], detail=lambda u, v, co: .003 * np.exp(-((u - .5) / .05) ** 2)).tube([lerp(el, wr, .16), lerp(el, wr, .45), lerp(el, wr, .98)], [r * 1.34, r * 1.36, r * 1.08], nu=12, nv=4, cap0=False, cap1=False, up=6); c.new('metal', 'foreL', **o, solid=.005, trim=[dict(w=.006, sides='1', m=gold)]).tube([lerp(el, wr, .86), lerp(el, wr, 1.12)], [r * 1.10, r * 1.52], nu=12, nv=2, cap0=False, cap1=False)
    if k == 'bare':
        w = c.T['leather']; c.new(dict(k='leather', c=w['c'], c2=w.get('c2')), 'foreL', **o, detail=lambda u, v, co: .003 * np.abs(np.sin(v * 16 + u * 6))).tube([lerp(el, wr, .52), lerp(el, wr, 1.0)], [r * 1.06, r * .92], nu=11, nv=3, cap0=False, cap1=False)
    hand(c, 'metal' if k == 'plate' else 'leather' if k in ('leather', 'mail') else 'body')


def hand(c, mat):
    """막대를 감아쥔 주먹. 손가락 마디는 막대 축(앞뒤)을 따라 늘어선다."""
    d, s, g = c.ad, c.hk, c.gp; out = A(d[2], 0, -d[0]) * -1; claw = c.T['body']['k'] in ('fur', 'scale') or c.L.get('horns') in ('demon', 'bull')
    def shape(p):
        q = p.copy(); k = np.abs(np.sin((p[..., 1] * .5 + .5) * math.pi * 4)) ** .5; m = smooth(-.1, .5, p[..., 2]); q *= (1 - .07 * (1 - k) * m)[..., None]; e = 3.2; r = (np.abs(p) ** e).sum(-1) ** (-1 / e); return q * (np.minimum(r, 1.16))[..., None]
    M = np.eye(4); M[:3, 0] = norm(np.cross(A(0, 1, 0), d)); M[:3, 1] = A(0, 1, 0); M[:3, 2] = d; M[:3, 3] = g
    c.new(mat, 'handL', mirror=True, dens=1.25, stroke=16).ell((0, 0, 0), (.033 * s, .041 * s, .038 * s), 14, 9, deform=shape).xf(M); m0 = c.m(mat)
    c.new(mat, 'handL', mirror=True, dens=1.1, stroke=16).tube([g + (A(-d[2] * -1, 0, d[0] * -1) * 0 - d * .026 + A(0, -.030, 0)) * s, g + (A(0, -.050, 0) + d * .004) * s, g + (A(0, -.040, 0) + d * .028) * s], [.014 * s, .0135 * s, .011 * s], nu=8, nv=5, round0=.010, round1=.010 * s)
    if claw:
        for i in range(4):
            y = (-.030 + .020 * i) * s; p = g + d * .034 * s + A(0, y, 0); c.new(dict(k='bone', c='#efe2c4'), 'handL', mirror=True, dens=.7).tube([p, p + d * .016 * s - M[:3, 0] * .004, p + d * .028 * s - M[:3, 0] * .014], [.0062 * s, .0048 * s, .0006], nu=5, nv=3)


def legs(c):
    k = c.L.get('torso', 'tunic'); hp, kn, an, r = c.hp, c.kn, c.an, c.lr; lw = along(['legL', 'shinL'], [.50], .10); o = dict(mirror=True, dens=.9); L = c.L; bare = k == 'bare' and L.get('horns') in ('demon', 'bull') or c.id in ('furnacelord',); gold = dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a') if k == 'plate' else GOLD; mt = 'body' if bare else c.pants; long_ = L.get('skirt') == 'long'
    c.new(mt, lw, **o, detail=None if bare else (lambda u, v, co: .0035 * np.sin(v * 26 + 2 * np.sin(u * TAU)) * smooth(.1, .4, v))).tube([hp + A(0, 0, .030), lerp(hp, kn, .45), kn, lerp(kn, an, .40), an + A(0, 0, -.005)], [(r * 1.12, r * 1.18), (r * 1.12, r * 1.16), (r * .90, r * .90), ((r * .98, r * 1.04) if bare else (r * .74, r * .78)), (r * .60, r * .64)], nu=11, nv=9, round0=.03, cap1=False, sect=None)
    a = an; f = r / .064; 
    if bare:  # 발톱 달린 맨발
        c.new('body', 'footL', **o).tube([a + A(0, .040, -.026) * f, a + A(0, 0, -.022) * f, a + A(.004, -.055, -.034) * f, a + A(.006, -.098, -.042) * f], [(.034 * f, .030 * f), (.042 * f, .036 * f), (.050 * f, .026 * f), (.046 * f, .016 * f)], nu=10, nv=6, back=(0, 0, 1), round0=.02, round1=.02)
        for i in (-1, 0, 1):
            p = a + A(.006 + i * .028, -.095 + abs(i) * .008, -.040) * f; c.new(dict(k='bone', c='#efe2c4'), 'footL', **o).tube([p, p + A(i * .004, -.026, .002) * f, p + A(i * .006, -.044, -.012) * f], [.012 * f, .009 * f, .0008], nu=6, nv=3, back=(0, 0, 1))
        return
    metal = k in ('plate', 'mail'); m = 'metal' if metal else 'leather'; ct = kn[2] - (.012 if metal else .034); top = lerp(an, kn, (ct - an[2]) / (kn[2] - an[2])); dk = c.T['leather'].get('c2') or '#c08a4a'
    c.new(m, 'shinL', **o, solid=.006, stitch=None if metal else .006, trim=[dict(w=.010, sides='1', m=gold if metal else dict(k='leather', c=dk))], detail=(lambda u, v, co: .0035 * np.exp(-((u - .5) / .045) ** 2)) if metal else (lambda u, v, co: .003 * np.sin(v * 22 + np.sin(u * TAU) * 2) * (1 - v))).tube([an + A(0, .002, -.020), lerp(an, top, .4), lerp(an, top, .8), top], [(r * .80, r * .88), (r * .92, r * 1.02), (r * 1.10, r * 1.14), (r * 1.22, r * 1.24)], nu=12, nv=5, cap0=False, cap1=False)
    if not metal:  # 접어 내린 부츠 목
        c.new('leather', 'shinL', **o, solid=.005, tone=1.08, trim=[dict(w=.006, sides='0', m=dict(k='leather', c=dk))]).tube([top + A(0, 0, -.034), top + A(0, 0, .004)], [r * 1.38, r * 1.22], nu=12, nv=2, cap0=False, cap1=False)
    else:
        c.new('metal', [('shinL', .55), ('legL', .45)], **o, trim=[dict(w=.006, sides='uv', m=gold)]).ell(tuple(kn + A(0, -.010, 0)), (r * 1.10, r * 1.12, r * .98), 11, 7); c.new(gold, [('shinL', .55), ('legL', .45)], **o).ell(tuple(kn + A(0, -.010 - r * 1.08, 0)), (.013, .009, .015), 7, 5)
        if not long_:
            c.new('metal', 'legL', **o, trim=[dict(w=.006, sides='1', m=gold)]).tube([lerp(hp, kn, .35), lerp(hp, kn, .86)], [r * 1.26, r * 1.10], nu=11, nv=2, cap0=False, cap1=False)
    lame = (lambda u, v, co: .003 * np.abs(np.sin(v * math.pi * 5))) if metal else None
    c.new(m, 'footL', **o, detail=lame).tube([a + A(0, .046, -.022) * f, a + A(0, .010, -.012) * f, a + A(.002, -.040, -.022) * f, a + A(.004, -.098, -.034) * f], [(.034 * f, .032 * f), (.043 * f, .044 * f), (.050 * f, .034 * f), (.040 * f, .022 * f)], nu=11, nv=7, back=(0, 0, 1), round0=.022, round1=.030, sect=lambda th, v: 1 - .0 * v)
    c.new(dict(k='leather', c=rgb(lab(hexc(c.T['leather']['c'])) * [.6, .8, .8])), 'footL', **o).tube([a + A(0, .052, -.050) * f, a + A(.002, -.030, -.050) * f, a + A(.004, -.106, -.050) * f], [(.040 * f, .0085), (.053 * f, .0085), (.040 * f, .0085)], nu=11, nv=4, back=(0, 0, 1), round0=.02, round1=.03)


# ── 어깨 ─────────────────────────────────────────
def shoulders(c, kind):
    if not kind or kind == 'none':
        return
    r = c.ra * 1.18; s, d = c.sh, c.ad; w = [('armL', .62), ('chest', .38)]; gold = dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a'); o = dict(mirror=True, dens=1.1); up = norm(A(.62, 0, .78))
    if kind in ('plate', 'spike'):
        for i, (dn, k) in enumerate(((.060, 1.36), (.030, 1.50), (-.004, 1.66))):  # 아래 판부터 겹쳐 올린다
            q = s + d * dn; X = norm(np.cross(A(0, 1, 0), d)) * -1
            def fn(U, V, q=q, k=k, i=i, X=X):
                a = (U - .5) * TAU * .80; e = lerp(-.42 if i == 2 else -.10, 1.0 if i == 2 else .52, V) * math.pi / 2; rr = r * k * np.cos(e) ** (.8); return q + X * (np.cos(a) * rr)[..., None] + A(0, 1, 0) * (np.sin(a) * rr * 1.10)[..., None] - d * (np.sin(e) * r * k * (1.0 if i == 2 else .8))[..., None]
            c.new('metal', w, **o, solid=.007, trim=[dict(w=.009, sides='0', m=gold)], name=f'pauldron{i}').surface(fn, 11, 5 if i == 2 else 3, p1=i == 2, flip=False)
        if kind == 'spike':
            for a, e, l in ((0, 48, .085), (-42, 26, .062), (42, 26, .062)):
                X = norm(np.cross(A(0, 1, 0), d)) * -1; v = norm(X * math.cos(rad(a)) * math.cos(rad(e)) + A(0, 1, 0) * math.sin(rad(a)) * math.cos(rad(e)) - d * math.sin(rad(e))); p = s + v * r * 1.52; c.new(gold, w, mirror=True, dens=.8).tube([p, p + v * .010], [.021, .019], nu=8, nv=2); c.new(dict(k='bone', c='#d8ccb0') if c.L.get('kind') == 'skull' else 'metal', w, mirror=True, dens=.8).tube([p, p + v * l * .5, p + v * l], [.016, .010, .0008], nu=7, nv=3)
        else:
            X = norm(np.cross(A(0, 1, 0), d)) * -1; c.new('glow' if c.L['star'] >= 5 else gold, w, **o).ell(tuple(s + (X * .80 - d * .55) * r * 1.62), (.014, .014, .014), 8, 6)
    if kind == 'fur':  # 털 어깨 망토
        fur = dict(k='fur', c=c.T['cape'].get('c2') or c.T['hair']['c'], c2='#ffffff') if c.T['body']['k'] != 'fur' else dict(k='fur', c=c.T['hair']['c'], c2=c.T['hair'].get('c2') or '#fff'); zs = c.zs
        for i, (dz, off, n) in enumerate(((-.062, .040, 15), (-.020, .030, 13))):
            for j in range(n):
                a = (j + .5 * i) / n * TAU; p = c.tor(np.array(a), zs + dz + .030 - .012 * math.cos(a), off * .4); q = _out(a, 0) * A(1.25, 1, 1); L_ = .070 + .012 * ((j * 7 + i) % 3); ww = {'chest': 1.0} if abs(math.sin(a)) < .55 else {'chest': .6, ('armL' if math.sin(a) > 0 else 'armR'): .4}; lock(c, [p + A(0, 0, .010), p + q * .040 + A(0, 0, -.006), p + q * .058 + A(0, 0, -L_)], .036, .022, mat=fur, bone=list(ww.items()), back=tuple(q), nu=5, nv=3, prof=(.7, 1, 1, .75, 0), fur=.8)
        ring(c, fur, zs + .008, .052, .022, .022, w=[('chest', .8), ('neck', .2)], fur=.8, tilt=-.010)
    if kind == 'leaf':
        lf = dict(k='leaf', c='#4f8a3c', c2='#b8dc78') if c.id != 'sylvarch' else dict(k='leaf', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or '#d8e890'); X = norm(np.cross(A(0, 1, 0), d)) * -1
        for i, (a, e, l) in enumerate(((-64, -8, .13), (64, -8, .13), (0, -14, .155), (-34, 10, .135), (34, 10, .135), (0, 30, .10))):
            v = norm(X * math.cos(rad(a)) * math.cos(rad(e)) + A(0, 1, 0) * math.sin(rad(a)) - d * math.sin(rad(e))); p = s - d * .032 + X * .006; leaf(c, p, p + v * l * (c.ra / .047) ** .5 + A(0, 0, -.022), .040 * (c.ra / .047) ** .5, norm(v * .3 + A(0, 0, 1)), lf, w, bend=.26, mirror=True, solid=.004)


# ── 등 ─────────────────────────────────────────
def cape(c, z1=None, wide=1.0, mat='cape', bones=3):
    zs = c.zs; z1 = z1 if z1 is not None else .075; zt = zs + .004; L = zt - z1; yb = c.tor(np.array(math.pi), zs - .05, .03)[1]; pts = [A(0, yb * .9, zt - .01)] + [A(0, yb + .030 + .055 * t ** .8, zt - L * t) for t in np.linspace(0, 1, bones + 1)[1:]]; chain_bones(c, 'cape', 'chest', pts); c.springs.append(dict(bones=[f'cape{i + 1}' for i in range(bones)], stiff=30, drag=.14, grav=7)); hem = GOLD if c.L['star'] >= 5 else dict(k='cloth', c=c.T['cape'].get('c2') or '#d8b45c'); W = c.W
    def fn(U, V):
        s = 1 - 2 * U; t = 1 - V; a = math.pi - s * lerp(1.72, 1.45, np.clip(t * 5, 0, 1)); top = c.tor(a, zt - .018 * np.abs(s) ** 2 - .008, .030); wb = W * wide * 1.30; x = s * lerp(W * 1.12, wb, t ** .7); y = yb + .024 + .070 * t ** .75 - .055 * np.abs(s) ** 2.2 * (1 - .3 * t) + .017 * t ** .6 * np.sin(s * 9.5 + .7) + .006 * np.sin(s * 21) * t; z = zt - L * t * (1 - .035 * s * s) + .012 * np.sin(s * 9.5) * t; k = smooth(0, .20, t)[..., None]; return top * (1 - k) + np.stack([x, y, z], -1) * k
    def w(V, uv):
        t = np.clip(1 - uv[:, 1], 0, 1) * bones; o = {'chest': 1 - smooth(.05, .55, t)}
        for i in range(bones):
            o[f'cape{i + 1}'] = np.clip(1 - np.abs(np.clip(t, .5, bones - .5) - (i + .5)), 0, 1) * smooth(.05, .55, t)
        return o
    c.new(mat, w, solid=.008, dens=.95, name='cape', trim=[dict(w=.018, sides='ulr0', m=hem, style='dots' if c.L['star'] >= 5 else 'braid')], over=emblem(c, c.L['el'], z1 + L * .42, .062, (hem['c']), back=True) if c.L['star'] >= 4 else None).surface(fn, 14, 9)
    c.new(GOLD, 'chest', mirror=True, dens=.9).ell(tuple(c.tor(np.array(rad(48)), zs - .018, .036)), (.019, .012, .019), 9, 6)


def wings(c, kind, base=None, size=1.0, tilt=0.0, parent='chest'):
    b = A(*(base if base is not None else (c.W * .30, float(c.tor(np.array(math.pi), c.zs - .11, .0)[1]) + .006, c.zs - .115))); s = size; ou = norm(A(.93, .36, .02)); up = norm(A(-.04, .10, 1.0) - ou * 0); up = norm(up - ou * (up @ ou)); at = lambda x, y, z=0: b + (ou * x + up * y + np.cross(ou, up) * z) * s
    if kind == 'insect':
        ou = norm(A(.80, .60, .10)); up = norm(A(0, 0, 1) - ou * ou[2])
    J = c.J; mid = {'bat': (.20, .20), 'feather': (.17, .20), 'insect': (.16, .10), 'leafwing': (.16, .16)}[kind]; tip = {'bat': (.52, .30), 'feather': (.50, .28), 'insect': (.50, .28), 'leafwing': (.46, .28)}[kind]
    for q, f in (('L', 1), ('R', -1)):
        m = A(f, 1, 1); J[f'wing{q}1'] = (parent, b * m, at(*mid) * m); J[f'wing{q}2'] = (f'wing{q}1', at(*mid) * m, at(*tip) * m)
    w = lambda V, uv: (lambda x: {'wingL1': 1 - x, 'wingL2': x})(smooth(mid[0] - .06, mid[0] + .08, (V - b) @ ou / s)); o = dict(mirror=True)
    if kind == 'bat':
        bone = dict(c.T['leather'] if c.T['leather']['k'] != 'bone' else c.T['body']); el, wr = at(*mid), at(.27, .34); c.new('body', w, dens=.8, **o).tube([b, lerp(b, el, .5) + up * .02 * s, el, wr], [.026 * s, .022 * s, .020 * s, .015 * s], nu=8, nv=6); tips = [at(.60, .30), at(.58, .02), at(.40, -.18), at(.16, -.17)]; c.new(dict(k='bone', c='#efe2c4'), 'wingL2', dens=.7, **o).tube([wr, wr + up * .035 * s, wr + up * .066 * s + ou * .02 * s], [.013 * s, .009 * s, .001], nu=6, nv=3)
        for i, t in enumerate(tips[:3]):
            m = lerp(wr, t, .5) + up * (.045 - .02 * i) * s; c.new('body', w, dens=.7, **o).tube([wr, m, t], [.013 * s, .010 * s, .003 * s], nu=6, nv=5)
        fan = [b + up * -.02 * s] and [tips[0], tips[1], tips[2], tips[3], b - up * .05 * s]
        def fn(U, V):
            k = U * 4; i = np.clip(k.astype(int), 0, 3); f = k - i; T = np.array(fan); e = T[i] * (1 - f)[..., None] + T[i + 1] * f[..., None]; sag = .24 * np.sin(f * math.pi); e = e + (wr - e) * sag[..., None]; O = np.where((i == 3)[..., None], lerp(wr, el, 1) * f[..., None] + wr * (1 - f)[..., None], wr); m = .5 * (O + e) + up * (.030 * s * (1 - np.abs(2 * f - 1) * .4))[..., None]; q = V[..., None]; P = (1 - q) ** 2 * O + 2 * q * (1 - q) * m + q * q * e; return P + np.cross(ou, up) * (.022 * s * np.sin(f * math.pi) * np.sin(V * math.pi * .8))[..., None]
        c.new('cape' if c.T['cape']['k'] == 'membrane' else dict(k='membrane', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or c.T['body']['c']), w, ribs=4, dens=.95, **o).surface(fn, 16, 5)
    if kind == 'feather':
        ft = dict(k='feather', c=c.T['cape'].get('c2') or '#ffffff', c2=c.T['cape']['c']) if c.T['cape']['k'] != 'feather' else c.T['cape']; el, wr = at(*mid), at(.34, .33)
        def fe(p, q, wd, mt=ft, lift=.0):
            leaf(c, p, q, wd, tuple(np.cross(ou, up) + up * lift), dict(mt, k='leaf'), w, bend=.05, mirror=True, dens=.85)
        n = 9
        for i in range(n):  # 첫째 날개깃
            t = i / (n - 1); a = rad(lerp(8, -96, t)); p = lerp(wr, el, t * .75); L_ = lerp(.34, .22, t); fe(p, p + (ou * math.cos(a) + up * math.sin(a)) * L_ * s, .050 * s)
        for i in range(6):  # 둘째 날개깃
            t = i / 5; a = rad(lerp(-84, -104, t)); p = lerp(el, b, t * .9); fe(p, p + (ou * math.cos(a) + up * math.sin(a)) * lerp(.23, .13, t) * s, .048 * s)
        for i in range(8):  # 덮깃
            t = i / 7; p = lerp(wr, el, t * 2) if t < .5 else lerp(el, b, t * 2 - 1); a = rad(lerp(-20, -100, min(1, t * 1.4))); z = np.cross(ou, up) * .012 * s; fe(p - z, p - z + (ou * math.cos(a) + up * math.sin(a)) * lerp(.17, .11, t) * s, .044 * s, dict(k='leaf', c=mixh(ft['c'], ft.get('c2') or '#fff', .35), c2=mixh(ft.get('c2') or '#fff', '#ffffff', .6)))
        c.new(dict(k='skin', c=mixh(ft['c'], ft.get('c2') or '#ffffff', .5)), w, dens=.8, **o).tube([b, lerp(b, el, .5), el, wr, wr + ou * .05 * s], [(.022 * s, .026 * s), (.028 * s, .030 * s), (.030 * s, .030 * s), (.026 * s, .024 * s), (.006, .006)], nu=8, nv=7)
    if kind == 'insect':
        mt = dict(k='membrane', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or '#fff6d0')
        for x, y, wd in ((.50, .30, .085), (.40, -.06, .070)):
            c.new(mt, w, mirror=True, dens=1, ribs=5).surface(lambda U, V, x=x, y=y, wd=wd: (lambda T, S, k: b + T * V[..., None] + S * ((U * 2 - 1) * k * wd * s)[..., None])((ou * x + up * y) * s, norm(np.cross(norm(ou * x + up * y), np.cross(ou, up))), .25 + 1.0 * np.sin(np.clip(V, 0, 1) ** 1.35 * math.pi * .93) ** .8 * (V > 0)), 4, 7)
    if kind == 'leafwing':
        mt = dict(k='leaf', c=c.T['cape']['c'] if c.T['cape']['k'] == 'leaf' else '#4f8a3c', c2=c.T['cape'].get('c2') or '#c8e080'); c.new('leather' if c.T['leather']['k'] in ('wood', 'bark') else dict(k='bark', c='#6a4a30'), w, dens=.8, **o).tube([b, at(.10, .13), at(*mid), at(.40, .32)], [.026 * s, .022 * s, .017 * s, .004 * s], nu=7, nv=7, detail=None) if False else c.new(dict(k='bark', c='#6a4a30'), w, dens=.8, **o).tube([b, at(.10, .13), at(.24, .24), at(.42, .32)], [.026 * s, .022 * s, .016 * s, .003 * s], nu=7, nv=7)
        for i, (x0, y0, a, l, wd) in enumerate(((.38, .31, 14, .28, .070), (.34, .30, -18, .33, .078), (.27, .26, -46, .33, .080), (.18, .20, -70, .30, .076), (.10, .12, -92, .24, .066))):
            p = at(x0, y0); v = ou * math.cos(rad(a)) + up * math.sin(rad(a)); leaf(c, p, p + v * l * s, wd * s, tuple(np.cross(ou, up)), mt, w, bend=.10, mirror=True, dens=1, solid=.004)


def mixh(a, b, t):
    return rgb(lab(hexc(a)) * (1 - t) + lab(hexc(b)) * t)


def back(c, kind):
    if kind == 'cape':
        cape(c, .075 if c.L['star'] >= 4 else c.kn[2] - .02)
    elif kind in ('bat', 'feather', 'insect', 'leafwing'):
        wings(c, kind, size={'bat': 1.42, 'feather': 1.50, 'insect': 1.20, 'leafwing': 1.42}[kind] * (1.12 if c.L['star'] >= 5 else 1.0))
    elif kind == 'pack':
        y = float(c.tor(np.array(math.pi), c.zs - .12, 0)[1]); o = dict(k='leather', c=c.T['leather']['c'], c2=c.T['leather'].get('c2')); c.new(o, 'chest', dens=.9, stitch=.010).box((0, y + .066, c.zs - .135), (.100, .062, .105), .026, seg=2); c.new(o, 'chest', dens=.9, tone=1.12, trim=[dict(w=.010, m=GOLD)]).box((0, y + .070, c.zs - .055), (.106, .070, .032), .018, seg=2); c.new('cloth', 'chest', dens=.8).tube([(-.135, y + .064, c.zs + .010), (.135, y + .064, c.zs + .010)], [.044, .044], nu=11, nv=4, round0=.012, round1=.012, back=(0, 1, 0)); c.new('metal', 'chest', mirror=True).box((.045, y + .135, c.zs - .072), (.009, .008, .018), .003)
        c.new('shaft', 'chest').tube([(.13, y + .05, c.zs - .25), (.15, y + .06, c.zs + .13)], [.010, .010], nu=7, nv=2); c.new('metal', 'chest').tube([(.05, y + .06, c.zs + .10), (.15, y + .06, c.zs + .145), (.25, y + .06, c.zs + .09)], [.004, .018, .003], nu=7, nv=6)
    elif kind == 'quiver':
        y = float(c.tor(np.array(math.pi), c.zs - .12, 0)[1]) + .046; a, b = A(.055, y, c.zs - .26), A(-.075, y + .012, c.zs + .015); c.new('leather', 'chest', stitch=.007, solid=.006, trim=[dict(w=.016, sides='v', m=GOLD)]).tube([a, lerp(a, b, .5), b], [.032, .040, .043], nu=12, nv=4, cap1=False, round0=.012); d = norm(b - a)
        for i, (x, z) in enumerate(((0, 0), (.018, .012), (-.018, .010), (.004, -.018))):
            p = b + A(x, z, 0) - d * .04; e = b + A(x * 1.5, z * 1.5, 0) + d * (.10 + .012 * (i % 2)); c.new('shaft', 'chest', dens=.7).tube([p, e], [.0045, .0045], nu=5, nv=1)
            for r in (0, 90):
                X = norm(np.cross(d, A(0, 1, 0))) * math.cos(rad(r)) + A(0, 1, 0) * math.sin(rad(r)); c.new(dict(k='feather', c='#f4ecd8', c2=c.T['cape'].get('c2') or c.T['cloth']['c']), 'chest', dens=.7).surface(lambda U, V, e=e, X=X: e - d * (.052 * (1 - V))[..., None] + X * ((U * 2 - 1) * .015 * (.6 + .4 * V))[..., None], 1, 1)
    elif kind == 'candles':
        y = float(c.tor(np.array(math.pi), c.zs - .10, 0)[1]); wx = dict(k='wax', c='#f2dcb0', c2='#fff6e0')
        for i, (x, h) in enumerate(((-.13, .16), (-.05, .25), (.05, .21), (.14, .14))):
            p = A(x, y + .035 - abs(x) * .2, c.zs - .06); candle(c, p, h, .030, 'chest', wx)


def candle(c, p, h, r, bone, wx=None, flame=True):
    p = A(*p); wx = wx or dict(k='wax', c='#f2dcb0', c2='#fff6e0'); dr = lambda th, v: 1 + .16 * smooth(.35, 1, v) * (np.sin(th * 3 + 1) * .5 + .5) * smooth(1.0, .93, v) ; c.new(wx, bone, dens=.9).tube([p, p + A(0, 0, h * .5), p + A(0, 0, h)], [r * 1.10, r * .96, r], nu=11, nv=6, sect=dr, round1=.008)
    c.new(dict(k='flat', c='#3a2a24'), bone, dens=.5).tube([p + A(0, 0, h - .004), p + A(.002, 0, h + .018)], [.0035, .003], nu=5, nv=1)
    if flame:
        t = p + A(0, 0, h + .010); c.new(dict(k='glow', c='#ffb030', c2='#fff8d0', c3='#ff6a1a'), bone, flame=True, glow=1).tube([t, t + A(0, 0, r * .8), t + A(0, 0, r * 1.7), t + A(.003, 0, r * 2.9)], [.002, r * .46, r * .34, .0008], nu=8, nv=6)


# ── 꼬리 ─────────────────────────────────────────
def tail(c, kind, root=None, parent='hips', k=1.0):
    if not kind or kind == 'none':
        return
    z = c.hz - .010; p = A(*(root if root is not None else (0, float(c.tor(np.array(math.pi), z, -.012)[1]), z))); T = {'cat': [(0, 0, 0), (0, .10, -.045), (0, .22, -.02), (0, .30, .09), (0, .31, .20)], 'wolf': [(0, 0, 0), (0, .09, -.02), (0, .20, -.05), (0, .30, -.03), (0, .38, .05)], 'demon': [(0, 0, 0), (0, .11, -.09), (0, .24, -.10), (0, .34, .0), (0, .33, .13)], 'fish': [(0, 0, 0), (0, .08, -.06), (0, .17, -.13), (0, .27, -.15), (0, .36, -.10)], 'lizard': [(0, 0, 0), (0, .15, -.06), (0, .32, -.11), (0, .50, -.10), (0, .68, -.02)]}
    if kind == 'stub':
        c.new(dict(c.T['body'], c=c.T['body'].get('c2') or c.T['body']['c']), parent).ell(tuple(p + A(0, .035, .020) * k), (.045 * k, .048 * k, .045 * k), 11, 8); return
    P = [p + A(*q) * k for q in T[kind]]; chain_bones(c, 'tail', parent, P); c.springs.append(dict(bones=[f'tail{i}' for i in range(1, 5)], stiff=34, drag=.15, grav=2)); w = chain_w('tail', 4, parent, .02)
    if kind == 'cat':
        rt = c.L.get('snout') == 'rat'; c.new(dict(k='skin', c='#d89a8a') if rt else 'body', w, dens=.8, detail=(lambda u, v, co: .002 * np.sin(v * 110)) if rt else None).tube(P, [.020 * k, .019 * k, .017 * k, .013 * k, .004 * k], nu=8, nv=14)
    if kind == 'wolf':
        c.new('body', w, dens=.9, belly=lambda px: smooth(.62, .85, px.v)).tube(P, [.022 * k, .050 * k, .072 * k, .060 * k, .003], nu=11, nv=12, sect=lambda th, v: 1 + .06 * np.sin(th * 5 + v * 20))
        for i in range(7):
            a = i / 7 * TAU; q = lerp(P[2], P[3], .5); v = A(math.cos(a), 0, math.sin(a)); lock(c, [q + v * .040 * k, q + v * .070 * k + A(0, .05, 0) * k, q + v * .050 * k + A(0, .13, .035) * k], .034 * k, .020 * k, mat=dict(c.T['body'], c=c.T['body'].get('c2') or c.T['body']['c']) if i % 2 else 'body', bone=[('tail3', .7), ('tail4', .3)], back=tuple(v), nu=5, nv=3, fur=.8)
    if kind == 'demon':
        c.new('body', w, dens=.8).tube(P, [.026 * k, .020 * k, .015 * k, .011 * k, .008 * k], nu=8, nv=13); d = norm(P[4] - P[3]); X = A(1, 0, 0); c.new('leather', 'tail4').prism([(-.004, -.012), (.004, -.012), (.048, .018), (.016, .024), (0, .085), (-.016, .024), (-.048, .018)], .014, bevel=.004).xf(np.vstack([np.c_[np.stack([X, np.cross(d, X) * -1, d], 1) * k, P[4]], [0, 0, 0, 1]]))
    if kind == 'fish':
        c.new(dict(k='scale', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or '#a0f0ff'), w, dens=.95, cell=.026).tube(P, [(.055 * k, .050 * k), (.052 * k, .048 * k), (.040 * k, .038 * k), (.024 * k, .026 * k), (.012 * k, .016 * k)], nu=11, nv=12)
        for s in (1,):
            leaf(c, P[4] - A(0, .01, 0), P[4] + A(.15, .13, .03) * k, .060 * k, (0, -.3, 1), dict(k='membrane', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or '#c0ffff'), 'tail4', bend=.1, mirror=True, ribs=5)
    if kind == 'lizard':
        c.new('body', w, dens=.9, belly=lambda px: smooth(-.25, -.75, px.N[:, 2])).tube(P, [.105 * k, .080 * k, .056 * k, .034 * k, .004 * k], nu=11, nv=15); return P
    return P


# ── 주둥이 ─────────────────────────────────────────
def snout_shape(kind, c=None):
    """두상 조각에 주둥이를 붙여 나온다."""
    e = lambda p, r: (p, r)
    return {'rat': [e((0, -.88, -.32), (.42, .46, .32)), e((0, -1.18, -.36), (.25, .34, .22))], 'wolf': [e((0, -.90, -.30), (.46, .50, .34)), e((0, -1.26, -.36), (.31, .42, .25)), e((.60, -.30, -.40), (.36, .40, .34)), e((-.60, -.30, -.40), (.36, .40, .34))], 'cat': [e((.17, -.86, -.32), (.24, .22, .19)), e((-.17, -.86, -.32), (.24, .22, .19)), e((0, -.80, -.48), (.22, .20, .14))], 'deer': [e((0, -.88, -.36), (.42, .54, .36)), e((0, -1.26, -.48), (.33, .36, .27))], 'boar': [e((0, -.84, -.30), (.56, .52, .44)), e((0, -1.22, -.34), (.40, .34, .33))], 'lizard': [e((0, -.86, -.26), (.60, .58, .38)), e((0, -1.32, -.34), (.46, .50, .28)), e((.42, -.62, .24), (.26, .36, .18)), e((-.42, -.62, .24), (.26, .36, .18))]}.get(kind, [])


def snout_parts(c, kind):
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; dark = dict(k='leather', c='#2e2428', c2='#8a7a80'); b = 'head'; H = c.hf; tipd = lambda z: float(H.r(np.array(0.0), np.array(math.atan2(z, 1.0))))
    def tip(z):
        r = tipd(z); return A(*c.hc) + norm(A(0, -1.0, z)) * r
    if kind in ('rat', 'wolf', 'cat', 'deer'):
        z, r = {'rat': (-.20, (.11, .09, .085)), 'wolf': (-.18, (.15, .12, .11)), 'cat': (-.24, (.085, .055, .06)), 'deer': (-.28, (.17, .10, .12))}[kind]; p = tip(z); c.new(dict(dark, c='#c87a80') if kind in ('rat', 'cat') else dark, b, dens=1).ell(tuple(p + A(0, .015 * R, 0)), tuple(x * R for x in r), 10, 7)
    if kind in ('rat', 'cat'):
        y = -1.16 if kind == 'rat' else -.98
        for dz, a in ((-.26, 8), (-.34, -8)):
            c.new(dict(k='flat', c='#fbf4e4'), b, mirror=True, dens=.4).tube([at(.20, y + .06, dz), at(.62, y + .12, dz + .05 * a / 8), at(1.0, y + .30, dz + .10 * a / 8)], [.011 * R, .009 * R, .002 * R], nu=4, nv=4)
    if kind == 'rat':
        c.new(dict(k='bone', c='#fbf4e0'), b, mirror=True).box(tuple(at(.055, -1.36, -.56)), (.050 * R, .025 * R, .10 * R), .012 * R)
    if kind in ('wolf', 'boar'):
        q = tip(-.42); k = 1 if kind == 'wolf' else 2.6
        c.new(dict(k='bone', c='#fbf4e0'), b, mirror=True).tube([at(.22 + .10 * (k > 1), -1.18, -.52), at(.27 + .22 * (k > 1), -1.26 - .06 * (k > 1), -.62 + .40 * (k > 1)), at(.25 + .26 * (k > 1), -1.27 - .02 * (k > 1), -.70 + .78 * (k > 1))], [.055 * R * k ** .6, .040 * R * k ** .6, .002], nu=6, nv=4)
    if kind == 'boar':
        p = tip(-.24); c.new(dict(k='skin', c='#d8958a'), b, over=lambda px, col: mix(col, col * .22, 1 - smooth(.055 * R, .075 * R, np.hypot(np.abs(px.P[:, 0]) - .13 * R, (px.P[:, 2] - p[2]) * .72)))).tube([p + A(0, .10, 0) * R, p + A(0, -.05, 0) * R], [(.32 * R, .27 * R), (.34 * R, .28 * R)], nu=13, nv=2, back=(0, 0, 1), round1=.05 * R)
    if kind == 'beak':
        m = dict(k='leather', c='#e0a03a', c2='#ffe090'); c.new(m, b, dens=1.1).tube([at(0, -.72, -.10), at(0, -1.12, -.10), at(0, -1.46, -.24), at(0, -1.62, -.46)], [(.34 * R, .24 * R), (.24 * R, .20 * R), (.13 * R, .13 * R), (.004, .004)], nu=11, nv=8, back=(0, 0, 1)); c.new(m, b, dens=1, tone=.82).tube([at(0, -.70, -.34), at(0, -1.05, -.38), at(0, -1.34, -.46)], [(.25 * R, .10 * R), (.17 * R, .08 * R), (.004, .004)], nu=9, nv=5, back=(0, 0, 1))
    if kind == 'nose':
        c.new('body', b, dens=1.1).tube([at(0, -.84, -.02), at(0, -1.10, -.13), at(0, -1.34, -.30), at(0, -1.42, -.44)], [(.09 * R, .09 * R), (.12 * R, .12 * R), (.14 * R, .13 * R), (.05 * R, .05 * R)], nu=9, nv=7, back=(0, 0, 1), round1=.08 * R)
