"""사람 모양이 아닌 몬스터: 네발 짐승(quad), 꼬마 정령(critter), 떠다니는 것(floater)."""
import math
import numpy as np
from .geo import A, Part, TAU, curve, lerp, norm, rad, smooth, xform, rot_axis, by_height, along
from .paint import hexc, lab, rgb, mix, tone, noise, metal_col
from .sculpt import Sculpt
from . import face as fc, body as bd, arms
from .human import GOLD, chain_bones, chain_w, ears, front, hair, hat, head, horns, leaf, lock, metal_gold, rose, _out

CLAW = dict(k='bone', c='#efe2c4')


def build(c):
    {'quad': quad, 'critter': critter, 'floater': floater}[c.L['rig']](c)
    if getattr(c, 'eye', None) and any(p.name == 'lid' for p in c.parts):
        x, z = c.eye; y = c.hc[1] - c.R * .6; c.J['lid'] = ('head', A(0, y, c.hc[2] + z), A(0, y, c.hc[2] + z + .05))
    return c


# ── 네발 짐승 ─────────────────────────────────────────
def quad(c):
    L = c.L; g = lambda k, d=1.0: L.get(k, d); W = c.W = .205 * g('wide'); leg = .40 * g('leg'); c.R = .232 * g('head'); y0 = leg + .055; c.hz = y0; hoof = L.get('kind') == 'hoof'; sn = L.get('snout'); drag = sn == 'lizard'; c.ak = 1.0; J = c.J; e = lambda p, r: Part(None, None).ell(p, r, 22, 14, up=1); up = .10 if hoof else 0
    c.hc = (0, -.47 - (.05 if hoof else 0), y0 + W * .55 + c.R * .62 + up * 2.0); c.H = c.hc[2] + c.R; hd = A(0, c.hc[1] + c.R * .55, c.hc[2] - c.R * .35)
    J['root'] = (None, A(0, 0, 0), A(0, 0, .1)); J['hips'] = ('root', A(0, .27, y0), A(0, .12, y0)); J['spine'] = ('hips', A(0, .10, y0 + .015), A(0, -.05, y0 + .02)); J['chest'] = ('spine', A(0, -.09, y0 + .02), A(0, -.26, y0 + .05)); J['neck'] = ('chest', A(0, -.27, y0 + .06), hd); J['head'] = ('neck', hd, hd + A(0, -.12, .06))
    s_arm = [A(W * .70, -.22, y0 - .015), A(W * .78, -.175, y0 * .53), A(W * .74, -.215, .072)]; s_leg = [A(W * .66, .25, y0 - .005), A(W * .80, .175, y0 * .54), A(W * .74, .285, y0 * .20 + .035)]
    if hoof:
        s_leg[2] = A(W * .72, .285, y0 * .30)
    for q, s in (('L', 1), ('R', -1)):
        f = A(s, 1, 1)
        for (a, b, h), P in ((('arm', 'fore', 'hand'), s_arm), (('leg', 'shin', 'foot'), s_leg)):
            J[a + q] = ('chest' if a == 'arm' else 'hips', P[0] * f, P[1] * f); J[b + q] = (a + q, P[1] * f, P[2] * f); J[h + q] = (b + q, P[2] * f, (A(P[2][0], P[2][1] - (.075 if h == 'hand' else .055), .02)) * f)
    # 몸통: 가슴통, 배, 엉덩이, 어깨 덩어리를 조각해 녹인다
    be = .92 if not hoof else .74
    S = Sculpt([e((0, -.17, y0 + .020), (W * 1.02, .200, W * 1.05)), e((0, .04, y0 + .012), (W * be, .240, W * be)), e((0, .24, y0 + .012), (W * .98, .170, W * .98)), e((W * .55, .23, y0 - .03), (W * .52, .115, W * .72)), e((-W * .55, .23, y0 - .03), (W * .52, .115, W * .72)), e((W * .58, -.20, y0 - .01), (W * .48, .10, W * .66)), e((-W * .58, -.20, y0 - .01), (W * .48, .10, W * .66)), e((0, -.30, y0 + .07), (W * .66, .110, W * .70))], .016, 6)
    S.crease([(W * .55, -.06, y0 + W * .62), (W * .95, -.05, y0), (W * .60, -.06, y0 - W * .6)], .022, .006); ax = lambda y: y0 + .015 + .0 * np.asarray(y, float); c.tq = Q = S.row(ax, -.385, .375); S.drop(); c.yb = (-.385, .375)
    belly = lambda px: smooth(-.30, -.72, px.N[:, 2]); wb = lambda V, uv: {'hips': smooth(.06, .20, V[:, 1]), 'spine': np.clip(1 - np.abs((V[:, 1] - .03) / .13), 0, 1) ** .6, 'chest': smooth(-.0, -.15, V[:, 1])}
    c.new('body', wb, dens=1.0, belly=belly, cell=.058 * (1 if c.L['scale'] < 3 else .8), stroke=14, aomin=.66).surface(lambda U, V: Q.at((U - .5) * TAU, lerp(.375, -.385, V)), 24, 14, closed=True, p0=True, p1=True, flip=True)
    nk = [A(0, -.20, y0 + W * .25), lerp(A(0, -.28, y0 + W * .55), hd, .45) + A(0, .01, .01), hd + A(0, -.02, 0)]; c.new('body', along(['chest', 'neck'], [.45], .25), dens=.95, belly=lambda px: smooth(.05, -.55, px.N[:, 1]) if not hoof else smooth(-.2, -.8, px.N[:, 1])).tube(nk, [(W * .84, W * .90), (W * (.72 if not hoof else .52), W * (.74 if not hoof else .60)), (c.R * .66, c.R * .62)], nu=14, nv=6, cap0=False, cap1=False)
    fur = c.T['body']['k'] == 'fur'; f = c.R; head(c, snout=bd.snout_shape(sn), nu=38, nv=26, nose=0, cheek=.4, belly=lambda px: np.clip((-(px.P[:, 2] - c.hc[2]) / f - .22) * 5, 0, 1) * (px.P[:, 1] < c.hc[1] + f * .5), cell=.050)
    bd.snout_parts(c, sn)
    if drag:
        dragon_face(c)
    if L.get('ears'):
        ears(c, L['ears'])
    if L.get('horns'):
        horns(c, L['horns'])
    r = W * (.40 if not hoof else .30); o = dict(mirror=True, dens=.9, cell=.045, aomin=.74); k2 = 1.16
    for P, (a, b, h), k in ((s_arm, ('armL', 'foreL', 'handL'), 1.0), (s_leg, ('legL', 'shinL', 'footL'), k2)):
        hind = h == 'footL'; rr = r * k; lo = P[2]; thin = .62 if not hoof else .46; pts = [P[0] + A(-W * .10, 0, .05), lerp(P[0], P[1], .48) + A(W * .04, 0, 0), P[1], lerp(P[1], P[2], .5), P[2]] + ([] if not hind else [A(lo[0], lo[1] - .012, .055)]); R_ = [(rr * 1.10, rr * 1.50), (rr * 1.12, rr * 1.42), (rr * .84, rr * .98), (rr * .70, rr * .74), (rr * thin, rr * thin)] + ([] if not hind else [(rr * thin * .95, rr * thin)])
        base = along([a, b] + ([h] if hind else []), [.44] + ([.80] if hind else []), .08); tr = 'hips' if hind else 'chest'

        def wl(V_, vu, base=base, tr=tr):  # 다리 뿌리는 몸통에 반쯤 붙여 이음매가 벌어지지 않게 한다
            q = base(V_, vu); k_ = .62 * (1 - smooth(.04, .34, vu[:, 1])); q = {n: np.asarray(x) * (1 - k_) for n, x in q.items()}; q[tr] = q.get(tr, 0) + k_; return q
        c.new('body', wl, **o).tube(pts, R_, nu=11, nv=10, cap1=False, round0=.05)
        py = lo[1] - (.0 if not hind else .012); px_ = lo[0]
        if hoof:
            c.new('leather', h, mirror=True, dens=1).tube([(px_, py - .004, .0), (px_, py, .055), (px_, py + .004, .085)], [(.047, .056), (.040, .046), (.034, .038)], nu=10, nv=3, cap1=False)
            for i in range(6):
                q = i / 6 * TAU; v = A(math.sin(q), math.cos(q), 0); lock(c, [A(px_, py, .125) + v * .028, A(px_, py, .10) + v * .052, A(px_, py, .045) + v * .060], .030, .016, bone=h, back=tuple(v), nu=5, nv=3, mirror=True, prof=(.7, 1, .9, .6, 0))
        else:
            z = .040; c.new('body', h, mirror=True, dens=1.05, cell=.04).tube([(px_, py + .050, z * .9), (px_, py, z * 1.15), (px_ + .003, py - .070, z), (px_ + .004, py - .122, z * .72)], [(.045, .038), (.060, .044), (.070, .038), (.056, .022)], nu=11, nv=6, back=(0, 0, 1), round0=.03, round1=.03)
            for i in (-1, 0, 1):
                q = A(px_ + .004 + i * .036, py - .112 + abs(i) * .012, .030); c.new(CLAW if c.T['leather']['k'] not in ('bone', 'ice') else 'leather', h, mirror=True, dens=.8).tube([q, q + A(i * .003, -.034, .006), q + A(i * .006, -.062, -.020)], [.0155, .0125, .0008], nu=6, nv=4, back=(0, 0, 1))
    hair_ = L.get('hair') == 'mane'
    if hair_:
        mane(c, hd, y0, W)
    ex = L.get('extras', []); kt = L.get('tail')
    if kt == 'lizard':
        P = bd.tail(c, 'lizard', (0, .335, y0 + .010), k=1.0 * (.9 + .1 * g('wide'))); 
        if 'ridge' in ex:
            for i in range(6):
                t = .10 + i * .15; q = np.array([np.interp(t * 4, range(5), np.array(P)[:, k]) for k in range(3)]); s = 1 - t * .75; spike(c, q + A(0, 0, np.interp(t * 4, range(5), [.105, .080, .056, .034, .004]) * .86), .105 * s, .040 * s, [(f'tail{min(4, int(t * 4) + 1)}', 1.0)])
        if c.L['el'] == 'fire' and c.L['star'] < 5:
            t = A(*P[-1]); c.J['flame'] = ('tail4', t, t + A(0, .05, .12)); flame(c, t + A(0, -.02, -.01), .062, .23, 'flame')
        elif c.L['star'] >= 5:
            t = A(*P[-1]); d = norm(A(*P[-1]) - A(*P[-2])); c.new('glow' if c.T['glow']['k'] != 'glass' else 'metal', 'tail4', dens=1, hard=20).tube([t - d * .05, t + d * .03, t + d * .17], [(.018, .016), (.060, .022), (.001, .001)], nu=6, nv=3, power=1.0)
    elif kt == 'wolf':
        P = bd.tail(c, 'wolf', (0, .345, y0 + .03), k=1.30)
    elif kt:
        bd.tail(c, kt, (0, .365, y0 + .04), k=1.5)
    top = lambda y: Q.at(np.array(0.0), np.array(y), 0)
    if 'ridge' in ex:
        for i in range(8):
            y = lerp(-.27, .29, i / 7); h = .10 + .085 * math.sin(i / 7 * math.pi); q = top(y) - A(0, 0, .014); spike(c, q, h, .050, [('hips', smooth(.05, .2, y)), ('spine', max(.001, 1 - abs(y - .03) / .15)), ('chest', smooth(0, -.15, y))])
        for i in range(3):
            t = .25 + i * .27; q = lerp(nk[0], nk[2], t) + A(0, (W * .74) * .80, W * .30 * (1 - t) + .02); spike(c, q, .10, .042, 'neck', back=.7)
    if 'moss' in ex:
        r_ = c.rng; ms = dict(k='foliage', c=c.T['cape']['c'] if c.T['cape']['k'] in ('foliage', 'leaf') else '#5a9a3a', c2=c.T['cape'].get('c2') or '#b8d860')
        for i in range(15):
            y = r_.uniform(-.28, .30); a = r_.uniform(-1.15, 1.15); q = Q.at(np.array(a), np.array(y), -.006); s = r_.uniform(.045, .085); wt = [('hips', 1.0)] if y > .14 else [('spine', 1.0)] if y > -.05 else [('chest', 1.0)]; n = norm(q - A(0, y, y0)); c.new(ms, wt, dens=.8, leafy=26).ell(tuple(q), (s, s * 1.15, s * .42), 9, 6, deform=lambda p: p * (1 + .14 * noise(p * 4 + i, 3))[..., None], rot=rot_axis('Y', math.degrees(a)))
        if c.L['star'] < 4:  # 등에 돋은 버섯
            for x, y, s in ((.06, -.02, 1.0), (.10, .06, .75), (-.09, .12, .85)):
                q = Q.at(np.array(x * 5), np.array(y), -.01); c.new(dict(k='skin', c='#f0e2c4'), 'spine').tube([q, q + A(x * .2, 0, .07 * s)], [.016 * s, .013 * s], nu=7, nv=2); c.new(dict(k='cap', c='#c8503a', c2='#fff0d0'), 'spine', dens=1, spots=26).ell(tuple(q + A(x * .2, 0, .075 * s)), (.044 * s, .044 * s, .028 * s), 10, 6)
    if 'barding' in ex:
        barding(c, Q, W, y0, hoof)
    if L.get('back'):
        k = {'leafwing': 1.45, 'bat': 1.60}[L['back']] * (1.08 if L['scale'] > 3 else 1.0); b = Q.at(np.array(.62), np.array(-.10), -.012); bd.wings(c, L['back'], base=b, size=k)
    c.style = 'body'; c.info['len'] = .8


def spike(c, p, h, w, bone, back=.45):
    m = c.T['glow'] if c.T['glow']['k'] in ('glow', 'ice', 'glass') else c.T['leather']; c.new(m, bone, dens=.95, glow=.5 if m['k'] != 'glow' else .9, hard=22).tube([p, p + A(0, h * back * .4, h * .55), p + A(0, h * back, h)], [(w * .30, w), (w * .24, w * .72), (.0008, .0008)], nu=6, nv=3, power=1.1, back=(0, 1, 0), cap0=False)


def flame(c, p, r, h, bone, m=None):
    m = m or dict(c.T['glow'], k='glow'); p = A(*p); c.new(m, bone, flame=True, glow=1, dens=1).tube([p, p + A(0, 0, h * .22), p + A(.006, .008, h * .55), p + A(-.004, .02, h)], [r * .30, r, r * .62, .001], nu=10, nv=8, sect=lambda th, v: 1 + .16 * np.sin(th * 3 + v * 7) * smooth(0, .3, v)); 
    for i in range(3):
        a = i / 3 * TAU + .5; q = p + A(math.cos(a), math.sin(a), 0) * r * .55; c.new(m, bone, flame=True, glow=1, dens=.8).tube([q, q + A(math.cos(a) * r * .5, math.sin(a) * r * .5, h * .20), q + A(math.cos(a) * r * .3, math.sin(a) * r * .3 + .01, h * (.50 + .1 * i))], [r * .22, r * .46, .001], nu=7, nv=5)


def dragon_face(c):
    """도마뱀 머리: 눈두덩 뿔판, 콧구멍, 입선, 이빨, 볏."""
    R, hc, H = c.R, A(*c.hc), c.hf; at = lambda *p: hc + A(*p) * R; hr = c.T['leather']
    for i, (a, e, l) in enumerate(((68, 34, .36), (92, 12, .44), (100, -16, .38))):
        p = H.at(np.array(rad(a)), np.array(rad(e)), -.04 * R); v = norm(p - hc + A(0, .55, .10) * R); c.new(hr if hr['k'] != 'leather' else CLAW, 'head', mirror=True, dens=.8).tube([p, p + v * l * .5 * R, p + (v * l + A(0, .10, .06)) * R], [.095 * R, .062 * R, .001], nu=7, nv=4)
    head_ = next(p for p in c.parts if p.name == 'head'); old = head_.opt['over']
    def ov(px, col):
        x, y, z = [(px.P[:, k] - hc[k]) / R for k in range(3)]; col = old(px, col); d = np.abs(z - (-.46 + .10 * np.clip(-y - .5, 0, 1) - .10 * np.abs(x))); m = (1 - smooth(.014, .032, d)) * (y < -.34) * (np.abs(x) < .92); col = mix(col, col * .22, m * .95); n = 1 - smooth(.045, .062, np.hypot((np.abs(x) - .17), (z + .20) * 1.3)); return mix(col, col * .15, n * (y < -1.2))
    head_.opt['over'] = ov
    for x, y, s in ((.20, -1.70, 1.0), (.36, -1.45, .8), (.45, -1.15, .7)):
        q = front_side(H, hc, R, x, y, -.43); c.new(CLAW, 'head', mirror=True, dens=.6).tube([q + A(0, 0, .03 * R), q + A(.01, -.02, -.06 * s) * R, q + A(.0, .0, -.15 * s) * R], [.050 * R * s, .040 * R * s, .001], nu=5, nv=3)


def front_side(H, hc, R, x, y, z):
    d = norm(A(x, y, z)); a, e = math.atan2(d[0], -d[1]), math.asin(d[2]); return H.at(np.array(a), np.array(e), -.02 * R)


def mane(c, hd, y0, W):
    """목덜미 갈기: 앞가슴부터 목 뒤까지 겹겹이."""
    R, hc = c.R, A(*c.hc); m = c.T['hair'] if c.T['hair']['k'] == 'fur' else dict(c.T['hair'], k='hair'); a0 = A(0, -.22, y0 + W * .30)
    for j, (t, n, l, sp) in enumerate(((.05, 11, .20, 1.12), (.38, 11, .19, 1.02), (.70, 10, .17, .96))):
        ce = lerp(a0, hd, t); ax = norm(hd - a0); X = A(1, 0, 0); Y = np.cross(ax, X); rr = lerp(W * .78, R * .66, t) * sp
        for i in range(n):
            a = (i + .5 * (j % 2)) / n * TAU; v = X * math.sin(a) + Y * math.cos(a); p = ce + v * rr * .86; down = A(0, .10 if v[1] > 0 else -.02, -.9); L_ = l * (1.0 + .25 * (v[1] < -.3)); lock(c, [p, p + v * .055 + down * L_ * .30, p + v * .062 + down * L_ * .68, p + v * .034 + down * L_], .062, .030, mat=m, bone=[('neck', .35 + .5 * t), ('chest', .65 - .5 * t)], back=tuple(v), nu=5, nv=4, prof=(.6, 1, 1, .7, 0), fur=.7)
    for i in range(6):  # 정수리에서 목 뒤로
        t = i / 5; p = hc + A(0, lerp(-.25, .85, t), lerp(.98, .20, t)) * R * 1.0; lock(c, [p, p + A(0, .06, .055), p + A(0, .15, .02), p + A(0, .20, -.06)], .058, .034, mat=m, bone='head', back=(0, .3, 1), nu=6, nv=4, fur=.7)


def barding(c, Q, W, y0, hoof):
    gold = dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a'); mt = c.T['metal']; wb = lambda V, uv: {'hips': smooth(.06, .20, V[:, 1]), 'spine': np.clip(1 - np.abs((V[:, 1] - .03) / .13), 0, 1) ** .6, 'chest': smooth(-.0, -.15, V[:, 1])}; el = c.L['el']
    cl = c.T['cloth']; a = 1.95
    def blanket(U, V):  # 안장 덮개
        s = U * 2 - 1; y = lerp(.30, -.02, V); q = Q.at(s * a, y, .016); d = np.clip(np.abs(s) * a - 1.35, 0, 1)[..., None]; return q + A(0, 0, -.10) * d + np.stack([np.sign(s) * .02 * d[..., 0], 0 * s, 0 * s], -1)
    if cl['k'] == 'glass':
        c.new(cl, wb, dens=1.15, solid=.010, pane=11, glow=.35, trim=[dict(w=.020, m=gold)]).surface(blanket, 16, 6)
    else:
        c.new(cl, wb, dens=1.1, solid=.008, trim=[dict(w=.022, m=dict(k='cloth', c=cl.get('c2') or '#e0f0ff'), style='braid')], over=None).surface(blanket, 16, 6)
    # 가슴받이와 목 비늘 갑옷
    for i, (y1, y2, off) in enumerate(((-.12, -.27, .020), (-.22, -.355, .030))):
        c.new(mt, 'chest', dens=1.05, solid=.010, trim=[dict(w=.013, sides='v', m=gold)], detail=lambda u, v, co: .004 * np.exp(-(((u - .5) * 14) % 1 - .5) ** 2 / .02)).surface(lambda U, V, y1=y1, y2=y2, off=off: Q.at((U - .5) * 2 * 2.45, lerp(y1, y2, V) + .03 * np.cos((U - .5) * 4.9), off), 18, 3, flip=True)
    p = Q.at(np.array(math.pi * .5), np.array(.24), .012)
    for s in (1,):  # 엉덩이 판
        c.new(mt, [('hips', .7), ('legL', .3)], mirror=True, dens=1, solid=.010, trim=[dict(w=.012, m=gold)]).surface(lambda U, V: Q.at(lerp(.95, 2.15, U), lerp(.335, .13, V) + .02 * np.sin(U * math.pi), .026 + .010 * np.sin(U * math.pi)), 7, 4, flip=True); c.new(mt, [('chest', .6), ('armL', .4)], mirror=True, dens=1, solid=.010, trim=[dict(w=.012, m=gold)]).surface(lambda U, V: Q.at(lerp(1.02, 2.2, U), lerp(-.12, -.30, V), .040 + .012 * np.sin(U * math.pi)), 7, 4, flip=True); c.new('glow' if c.T['glow']['k'] == 'glow' else gold, [('chest', .6), ('armL', .4)], mirror=True).ell(tuple(Q.at(np.array(1.55), np.array(-.21), .058)), (.018, .028, .028), 9, 6)
    # 이마 가리개
    R, hc, H = c.R, A(*c.hc), c.hf
    def chamfron(U, V):
        x = (U * 2 - 1); az = x * lerp(rad(46), rad(16), V); el = lerp(rad(62), rad(4 if hoof else 10), V); return H.at(az, el, .045 * R + .03 * R * (1 - x * x))
    c.new(mt, 'head', dens=1.2, solid=.008, trim=[dict(w=.012, m=gold)], detail=lambda u, v, co: .004 * np.exp(-((u - .5) / .06) ** 2)).surface(chamfron, 7, 6, flip=True); c.new('glow' if c.T['glow']['k'] == 'glow' else gold, 'head', dens=1.1).ell(tuple(H.at(np.array(0.0), np.array(rad(44)), .10 * R)), (.075 * R, .06 * R, .11 * R), 9, 7)
    if c.id == 'cathedrake':  # 등에 솟은 파이프 오르간과 첨탑
        pm = dict(k='metal', c='#c89a4a', c2='#ffe0a0'); dk = dict(k='metal', c='#2a2028')
        for sd in (1,):
            for i in range(5):
                y = .20 - i * .062; h = .17 + .055 * (2 - abs(i - 2)); q = Q.at(np.array(.40), np.array(y), -.02); v = norm(A(.30, .16, 1)); wt = [('hips', 1.0)] if y > .12 else [('spine', 1.0)]; r = .024; c.new(pm, wt, mirror=True, dens=.95, over=lambda px, col, q=q, v=v, h=h, r=r: mix(col, hexc('#1c1216') * np.ones(3), (np.abs(((px.P - q) @ v) - h * .32) < .014) * (px.N[:, 0] * np.sign(px.P[:, 0]) > .3) * 1.0)).tube([q, q + v * h * .5, q + v * h], [r, r, r * 1.05], nu=9, nv=3, cap1=True); c.new(gold, wt, mirror=True, dens=.7).tube([q + v * (h - .012), q + v * (h + .006)], [r * 1.25, r * 1.25], nu=9, nv=1, cap0=False, cap1=False); c.new(dk, wt, mirror=True, dens=.4).tube([q + v * (h + .001), q + v * (h + .004)], [r * .9, r * .9], nu=9, nv=1)
        st = c.T['leather']
        for y, h, r in ((.13, .27, .044), (-.02, .20, .036)):
            q = Q.at(np.array(0.0), np.array(y), -.02); w_ = 'spine'; c.new(st, w_, dens=1).tube([q, q + A(0, 0, h * .55)], [(r, r), (r * .92, r * .92)], nu=8, nv=3, power=3.0); c.new(cl, w_, dens=1, glow=.6, pane=30).tube([q + A(0, 0, h * .30), q + A(0, 0, h * .46)], [r * 1.04, r * 1.02], nu=8, nv=1, cap0=False, cap1=False); c.new(dict(k='metal', c='#4a6a7a'), w_, dens=1).tube([q + A(0, 0, h * .54), q + A(0, 0, h * .60), q + A(0, 0, h * 1.15)], [r * 1.22, r * 1.10, .001], nu=8, nv=4); c.new(gold, w_, dens=.7).ell(tuple(q + A(0, 0, h * 1.17)), .010, 7, 5)


# ── 꼬마 정령 ─────────────────────────────────────────
def limbs(c, W, z_arm, r=.036, mat='body', foot='leather', armlen=1.0, legs=True, spread=.86, palm=1.0):
    J, T = c.J, c.T; s = A(W * spread, -.012, z_arm); d = norm(A(.62, -.10, -.78)); e = s + d * .085 * armlen; h = e + norm(A(.30, -.22, -.92)) * .080 * armlen; c.sh, c.el, c.wr = s, e, h; c.ad = norm(h - e); c.ad = norm(c.ad * A(1, 0, 1)); c.gp = h + c.ad * .030; c.hk = .9; c.ra = r
    for q, k in (('L', 1), ('R', -1)):
        f = A(k, 1, 1); J['arm' + q] = ('chest', s * f, e * f); J['fore' + q] = ('arm' + q, e * f, h * f); J['hand' + q] = ('fore' + q, h * f, (h + c.ad * .05) * f)
    J['wpn'] = ('handR', c.gp * A(-1, 1, 1), c.gp * A(-1, 1, 1) + A(0, -.1, 0)); J['off'] = ('handL', c.gp.copy(), c.gp + A(0, -.1, 0))
    if mat:
        c.new(mat, along(['armL', 'foreL'], [.5], .14), mirror=True, dens=.9).tube([s - d * .05, e, h], [r * 1.05, r * .95, r * .80], nu=9, nv=6, cap1=False, round0=.02); c.new(mat, 'handL', mirror=True, dens=1.1).ell(tuple(c.gp), (r * 1.22 * palm, r * 1.30 * palm, r * 1.22 * palm), 11, 8); c.new(mat, 'handL', mirror=True, dens=.9).tube([c.gp + A(0, -r * .7, r * .2), c.gp + A(0, -r * 1.65, r * .55)], [r * .50, r * .36], nu=7, nv=2, round0=.008, round1=.010)
    if legs:
        hz = c.hz; x = W * .46; hp, kn, an = A(x, 0, hz + .02), A(x * 1.08, -.012, hz * .62 + .012), A(x * 1.14, .004, .045)
        for q, k in (('L', 1), ('R', -1)):
            f = A(k, 1, 1); J['leg' + q] = ('hips', hp * f, kn * f); J['shin' + q] = ('leg' + q, kn * f, an * f); J['foot' + q] = ('shin' + q, an * f, (an + A(0, -.08, -.02)) * f)
        if mat:
            c.new(mat, along(['legL', 'shinL'], [.5], .14), mirror=True, dens=.8).tube([hp + A(0, 0, .02), kn, an + A(0, 0, -.01)], [r * 1.25, r * 1.10, r * .95], nu=9, nv=4, cap1=False)
        c.new(foot, 'footL', mirror=True, dens=1, stitch=.008).tube([an + A(0, .050, -.012), an + A(0, 0, .002), an + A(.004, -.060, -.012), an + A(.006, -.104, -.022)], [(.036, .032), (.048, .042), (.056, .034), (.044, .020)], nu=11, nv=6, back=(0, 0, 1), round0=.025, round1=.03)


def core(c, prof, W, z0, H, mat='body', sharp=None, sculpt=None, detail=None, voxel=.013, nv=16, yk=1.0, over=None, w=None, y=None, fz=.60, fr=1.0, fy=0.0, belly=None, dens=1.35, smooth_=4, **o):
    """몸통이 곧 얼굴인 정령. 윤곽을 조각으로 굽혀 다듬고 얼굴을 앞면에 그린다."""
    ks = [(p[1], p[0]) for p in prof]; pts = [(0, 0 if y is None else y(k[0]), z0 + H * k[0]) for k in ks]; b = Part(None, None).surface(lambda U, V: (lambda a, r, z: np.stack([np.sin(a) * r, -np.cos(a) * r * yk + (0 if y is None else y((z - z0) / H)), z], -1))((U - .5) * TAU, W * curve(ks, lerp(ks[0][0], ks[-1][0], V)), z0 + H * lerp(ks[0][0], ks[-1][0], V)), 32, 24, closed=True, p0=True, p1=True, up=1); S = Sculpt([b], voxel, smooth_)
    if sculpt:
        sculpt(S)
    zl, zh = z0 + H * ks[0][0] + .004, z0 + H * ks[-1][0] - .004; c.tf = S.column(lambda z: np.zeros_like(np.asarray(z, float)) + (0 if y is None else y((np.asarray(z, float) - z0) / H)), zl, zh, 144, 90); c.tor = lambda a, z, off=0.0: c.tf.at(a, z, off); c.R = W * fr; c.hc = (0, 0, z0 + H * fz); f = c.L['face']; img = fc.draw(f); ov = fc.overlay(img, c.hc, c.R, front=.35); c.hf = S.star((0, 0, c.hc[2])); S.drop()
    H_ = z0 + H; wt = w or by_height([(z0, {'hips': 1}), (z0 + H * .28, {'spine': 1}), (z0 + H * .55, {'chest': 1}), (z0 + H * .80, {'head': 1}), (H_ + 1, {'head': 1})]); c.wt = wt
    p = c.new(mat, wt, dens=dens, name='head', stroke=14, detail=detail, belly=belly, over=(lambda px, k: ov(px, over(px, k))) if over else ov, **o).surface(lambda U, V: c.tf.at((U - .5) * TAU, lerp(zl, zh, V)), 28, nv, closed=True, p0=True, p1=True, uw=lambda u: np.interp(u, [0, .12, .88, 1], [0, .19, .81, 1]))
    if f.get('eye') not in ('glow', 'socket', 'button'):
        o_ = fc.layout(f); w_ = o_['w']; cl = fc.overlay(fc.draw(f, True), c.hc, c.R, front=9); st = f.get('eye') if f.get('eye') in fc.SHAPE else 'round'; up, lo = fc.eye_curves(st, o_['x'], o_['z'], w_, 1); lo = lo[::-1]; F = c.hf; R = c.R; X = np.linspace(-1.1, 1.1, 9)
        def lid(U, V):
            x = (U * 2 - 1) * 1.10; k = np.clip(x, -.995, 1.0) * w_ + o_['x']; a = np.interp(k, up[:, 0], up[:, 1]) + w_ * .13; b_ = np.interp(k, lo[:, 0], lo[:, 1]) - w_ * .16; return front(F, (o_['x'] + x * w_) * R, (a + (b_ - a) * V) * R, R * .03)
        c.eye = (o_['x'] * R, (max(up[:, 1].max(), lo[:, 1].max()) + w_ * .16) * R); c.new(mat, 'lid', mirror=True, late=True, dens=1.5, name='lid', over=cl, stroke=14).surface(lid, 7, 4, flip=True)
    return p


def spine_bones(c, z0, H):
    c.hz = z0; J = c.J; J['root'] = (None, A(0, 0, 0), A(0, 0, .06)); J['hips'] = ('root', A(0, 0, z0), A(0, 0, z0 + .05)); J['spine'] = ('hips', A(0, 0, z0 + H * .22), A(0, 0, z0 + H * .40)); J['chest'] = ('spine', A(0, 0, z0 + H * .44), A(0, 0, z0 + H * .60)); J['neck'] = ('chest', A(0, 0, z0 + H * .62), A(0, 0, z0 + H * .68)); J['head'] = ('neck', A(0, 0, z0 + H * .68), A(0, 0, z0 + H))


def critter(c):
    L = c.L; k = L.get('kind'); W = c.W = .27 * L.get('wide', 1.0); H = .58 * L.get('torsoH', 1.0); z0 = .115; c.ak = 1; c.zs = z0 + H * .7
    if k == 'candle':
        spine_bones(c, z0, H); P = [(.92, .0), (1.02, .04), (.98, .16), (.90, .45), (.90, .80), (.97, .93), (.86, .985), (.30, 1.0)]
        def sc(S):
            r = np.random.default_rng(4)
            for i in range(11):  # 흘러내린 촛농
                a = i / 11 * TAU + r.uniform(-.15, .15); fr = abs((a + math.pi) % TAU - math.pi) < .75; l = r.uniform(.05, .10) if fr else r.uniform(.12, .34); x, y = math.sin(a), -math.cos(a); zt = z0 + H * .97
                S.crease([(x * W * .92, y * W * .92, zt), (x * W * .92, y * W * .92, zt - l * .6), (x * W * .93, y * W * .93, zt - l)], .026, -.020, lip=0, fade=.05); S.pull((x * W * .94, y * W * .94, zt - l), (.036, .036, .042), .016) if True else None
            S.pull((0, 0, z0 + H), (W * .55, W * .55, .05), -.035, dir=(0, 0, 1)); S.sym = True
        core(c, P, W, z0, H, sculpt=lambda S: (setattr(S, 'sym', False), sc(S)), fz=.52, fr=.80); top = z0 + H - .03; limbs(c, W, z0 + H * .34, .036); m = c.T['metal']
        c.new(m, 'hips', dens=1.1, trim=[dict(w=.012, sides='1', m=GOLD)]).surface(lambda U, V: (lambda a, r, z: np.stack([np.sin(a) * r, -np.cos(a) * r, z], -1))((U - .5) * TAU, W * curve([(0, .55), (.3, 1.05), (.62, 1.36), (.8, 1.42), (1, 1.16)], V), z0 + curve([(0, -.045), (.3, -.05), (.62, -.015), (.8, .022), (1, .012)], V)), 26, 7, closed=True, p0=True)
        c.new(m, 'hips', dens=1).tube([(math.cos(t) * .060 * -1, W * 1.44 + .045 + math.sin(t) * .055, z0 + .0) for t in np.linspace(0, TAU, 13)], [.014] * 13, nu=7, nv=15, cap0=False, cap1=False, back=(0, 0, 1)); c.new('cloth', 'chest', dens=1, trim=[dict(w=.010, sides='v', m=dict(k='cloth', c='#e8b04a'))], detail=lambda u, v, co: .006 * np.sin(u * 60)).surface(lambda U, V: c.tor((U - .5) * TAU, z0 + H * .235 + (V - .5) * .062 - .008 * np.cos((U - .5) * TAU), .008 + .024 * np.sqrt(np.clip(1 - (2 * V - 1) ** 2, 0, 1))), 24, 4, closed=True)
        for s in (-1, 1):
            q = c.tor(np.array(.18 * s), z0 + H * .21, .025); c.new('cloth', 'spine', dens=1, solid=.006, trim=[dict(w=.010, sides='0', m=dict(k='cloth', c='#e8b04a'))]).surface(lambda U, V, q=q, s=s: q + np.stack([s * .035 * (1 - V) + (U - .5) * (.05 + .03 * (1 - V)), -.012 - .010 * np.sin(V * 3), -.115 * (1 - V)], -1), 2, 4)
        c.new(dict(k='flat', c='#3a2a24'), 'head', dens=.6).tube([(0, 0, top - .02), (.004, 0, top + .03), (.012, 0, top + .065)], [.013, .011, .009], nu=6, nv=3); c.J['flame'] = ('head', A(.010, 0, top + .035), A(.010, 0, top + .20)); flame(c, (.010, 0, top + .035), .070, .29, 'flame')
    elif k == 'root':
        spine_bones(c, z0, H); P = [(.40, -.02), (.72, .06), (.98, .26), (1.02, .48), (.84, .74), (.56, .92), (.20, 1.0)]
        core(c, P, W, z0, H, sculpt=lambda S: (S.crease([(W * .3, -W, z0 + H * .14), (W * .9, -W * .5, z0 + H * .18)], .012, .008), S.crease([(W * .55, -W * .8, z0 + H * .80), (W * .9, -W * .2, z0 + H * .74), (W * .6, W * .7, z0 + H * .78)], .012, .009), S.crease([(W * .5, W * .8, z0 + H * .5), (0, W, z0 + H * .46)], .012, .008), S.noise(.008, 9, 3)), fz=.50, fr=.82, detail=lambda u, v, co: .004 * np.sin(v * 46 + 1.5 * np.sin(u * TAU * 2)))
        limbs(c, W, z0 + H * .42, .034, foot='body', armlen=1.15); top = z0 + H * .97; bk = 'leather'
        for a, l in ((40, .15), (-130, .17), (160, .13), (95, .12), (-75, .14)):  # 잔뿌리
            v = A(math.sin(rad(a)), -math.cos(rad(a)), 0); p = A(0, 0, z0 + .06) + v * W * .62; lock(c, [p, p + v * l * .5 + A(0, 0, -.02), p + v * l + A(0, 0, -.075)], .030, .028, mat='body', bone='hips', back=(0, 0, 1), nu=6, nv=4, prof=(1, .8, .55, .3, 0))
        for i in range(7):
            a = i / 7 * TAU + .3; v = A(math.sin(a), -math.cos(a), 0); p = A(0, 0, top - .02) + v * .02; l = .30 + .05 * (i % 2); c.new('cape', 'head', dens=1, solid=.005).surface(lambda U, V, v=v, p=p, l=l, a=a: p + v * (l * .92 * V)[..., None] + A(0, 0, 1) * (l * (1.05 * V - 1.10 * V * V))[..., None] + np.cross(v, A(0, 0, 1)) * ((U * 2 - 1) * .085 * np.sin(np.clip(V, 0, 1) ** .8 * math.pi * .97) ** .8)[..., None] + A(0, 0, 1) * (np.abs(U * 2 - 1) * .022)[..., None], 4, 6)
        c.new('cape', 'head', dens=.8).tube([(0, 0, top - .03), (.01, 0, top + .07), (0, -.01, top + .15)], [.022, .015, .014], nu=7, nv=4); rose(c, (0, -.012, top + .15), .095, (0, -.25, 1), dict(k='cloth', c='#ff7a9a', c2='#ffd0dc')); c.new(dict(k='flat', c='#ffd860'), 'head').ell((0, -.022, top + .185), .024, 8, 6)
    elif k == 'drop':
        z0 = .03; spine_bones(c, z0, H); P = [(.90, .0), (1.18, .06), (1.20, .22), (1.06, .46), (.74, .74), (.36, .96), (.10, 1.16)]; yy = lambda t: .10 * np.clip(np.asarray(t, float) - .72, 0, 1) ** 1.2 * 1.6
        core(c, P, W, z0, H, fz=.42, fr=1.02, y=yy, facet=5); limbs(c, W, z0 + H * .40, .044, legs=False, spread=1.04, armlen=.72, palm=1.15)
        for q, s in (('L', 1), ('R', -1)):
            c.J['leg' + q] = ('hips', A(s * W * .5, 0, z0 + .03), A(s * W * .5, 0, .02)); c.J['shin' + q] = ('leg' + q, A(s * W * .5, 0, .02), A(s * W * .5, 0, .01)); c.J['foot' + q] = ('shin' + q, A(s * W * .5, 0, .01), A(s * W * .5, -.05, .01))
        c.new(dict(k='crystal', c='#3a92cc', c2='#c8f2ff'), 'root', dens=.9, detail=lambda u, v, co: .004 * np.sin(v * 24)).surface(lambda U, V: (lambda a, r: np.stack([np.sin(a) * r, -np.cos(a) * r, .004 + .050 * smooth(0, 1, V)], -1))((U - .5) * TAU, W * (1.62 + .16 * np.sin((U - .5) * TAU * 3 + 1) + .08 * np.sin((U - .5) * TAU * 5)) * (1 - .32 * V)), 26, 4, closed=True, p1=True)
        for i, (a, r, z, s) in enumerate(((60, 1.35, .62, .040), (-75, 1.42, .50, .030), (170, 1.38, .72, .034))):
            v = A(math.sin(rad(a)), -math.cos(rad(a)), 0) * W * r; c.new('glow', 'chest', dens=.9).tube([v + A(0, 0, z0 + H * z), v + A(0, 0, z0 + H * z + s), v + A(0, 0, z0 + H * z + s * 3.0)], [s * .4, s, .001], nu=9, nv=5, round0=s * .5)
        lf = dict(k='leaf', c='#4a9a5a', c2='#b8e890'); q = A(0, float(yy(.92)), z0 + H * 1.00); c.new(lf, 'head', dens=1.1, solid=.006).surface(lambda U, V: q + np.stack([V * W * .92 * np.sin((U * 1.80 + .10) * math.pi), -V * W * .92 * np.cos((U * 1.80 + .10) * math.pi), .012 * np.sin(U * 17) * V - .040 * V ** 1.6], -1), 20, 4, flip=True); w_ = A(0, float(yy(1.05)), z0 + H * 1.0); rose(c, w_ + A(W * .25, -W * .30, .012), W * .34, (.2, -.45, 1), dict(k='cloth', c='#ff9ac0', c2='#ffe4f0'))
    elif k == 'bell':
        spine_bones(c, z0, H); P = [(.80, .015), (1.30, .0), (1.26, .06), (1.08, .20), (.90, .46), (.80, .74), (.62, .92), (.22, 1.0)]; tr = dict(k='metal', c=c.T['metal'].get('c2') or '#f4dc8a')
        core(c, P, W, z0, H, fz=.54, fr=.74, detail=lambda u, v, co: .007 * (np.exp(-((v - .20) / .012) ** 2) + np.exp(-((v - .235) / .008) ** 2) + np.exp(-((v - .86) / .012) ** 2)), smooth_=2); limbs(c, W, z0 + H * .40, .034, mat=dict(k='leather', c='#7a4a2c', c2='#c08a4a'), spread=.92); top = z0 + H; c.new(c.T['metal'], 'hips', dens=.9).ell((0, 0, z0 - .010), (.075, .075, .066), 11, 7)
        c.new(tr, 'head', dens=1).tube([(math.cos(t) * .085, 0, top - .01 + math.sin(t) * .10) for t in np.linspace(0, math.pi, 11)], [.024] * 11, nu=8, nv=12, back=(0, 1, 0)); c.new(tr, 'head', dens=1).tube([(0, 0, top - .02), (0, 0, top + .018)], [.10, .085], nu=14, nv=1); c.W = W * .82; c.new('cape', 'chest', dens=1, trim=[dict(w=.010, sides='v', m=dict(k='cloth', c='#e8c86a'))], detail=lambda u, v, co: .005 * np.sin(u * 50)).surface(lambda U, V: c.tor((U - .5) * TAU, z0 + H * .275 + (V - .5) * .058 - .010 * np.cos((U - .5) * TAU), .008 + .024 * np.sqrt(np.clip(1 - (2 * V - 1) ** 2, 0, 1))), 24, 4, closed=True); q = c.tor(np.array(0.0), z0 + H * .26, .034)
        for s in (-1, 1):  # 리본
            c.new('cape', 'chest', dens=1, solid=.006).surface(lambda U, V, s=s: q + np.stack([s * V * .085, -.012 + 0 * V, (U - .5) * (.022 + .060 * V) - .010 * V], -1), 2, 3)
        c.new('metal', 'chest').ell(tuple(q + A(0, -.014, 0)), (.020, .016, .020), 8, 6); y = float(c.tor(np.array(math.pi), z0 + H * .28, .02)[1]); zt = z0 + H * .30
        chain_bones(c, 'cape', 'chest', [A(0, y, zt), A(0, y + .06, zt - .10), A(0, y + .10, zt - .22)]); c.springs.append(dict(bones=['cape1', 'cape2'], stiff=34, drag=.15, grav=6)); w = lambda V, uv: {'chest': smooth(.70, 1, uv[:, 1]), 'cape1': np.clip(1 - np.abs(uv[:, 1] - .55) / .35, 0, 1), 'cape2': smooth(.45, .15, uv[:, 1])}
        c.new('cape', w, dens=1, solid=.007, trim=[dict(w=.014, sides='ulr0', m=dict(k='cloth', c='#e8c86a'), style='braid')], over=bd.emblem(c, 'light', zt - .11, .045, '#e8c86a', back=True)).surface(lambda U, V: np.stack([(1 - 2 * U) * W * lerp(1.25, .80, V), y + .015 + .075 * (1 - V) ** .8 - .10 * np.abs(1 - 2 * U) ** 2 * lerp(.6, 1.5, V) + .010 * np.sin(U * 30) * (1 - V), lerp(z0 + .0, zt, V)], -1), 10, 6)
    elif k == 'ball':
        spine_bones(c, z0, H); P = [(.40, .0), (.86, .08), (1.12, .32), (1.12, .58), (.86, .86), (.30, 1.0)]; sn = [((.17, -.98, -.28), .20), ((-.17, -.98, -.28), .20)]
        core(c, P, W, z0, H, fz=.50, fr=1.08, sculpt=lambda S: (S.pull((0, -W * 1.1, z0 + H * .40), (W * .55, .16, W * .42), .060, dir=(0, -1, 0)), S.pull((W * .62, -W * .8, z0 + H * .40), (W * .4, .12, W * .4), .018)), belly=lambda px: smooth(.30, .70, -px.N[:, 1]) * 0); limbs(c, W, z0 + H * .34, .036, foot='body', spread=.98); hc = A(*c.hc); R = c.R
        p = c.tor(np.array(0.0), z0 + H * .455, .004); c.new(dict(k='leather', c='#3a2428', c2='#b08a90'), 'chest', dens=1.1).ell(tuple(p), (.032, .022, .024), 10, 7); c.J['tmp'] = None; del c.J['tmp']
        for s in (1,):
            c.new('body', 'head', mirror=True, dens=.9).tube([c.tor(np.array(rad(52)), z0 + H * .80, -.02), c.tor(np.array(rad(54)), z0 + H * .90, .045), c.tor(np.array(rad(56)), z0 + H * .98, .085)], [(.050, .024), (.056, .020), (.020, .012)], nu=9, nv=5, back=(0, 1, 0), round1=.02)
        r = np.random.default_rng(9)
        for j, (el, n, l) in enumerate(((-14, 8, .15), (10, 10, .18), (32, 10, .20), (54, 8, .20), (76, 4, .19))):
            for i in range(n):
                a = rad(62) + (i + .5 * (j % 2)) / n * (TAU - rad(124)) if el < 50 else (i + .5 * (j % 2)) / n * TAU
                if el >= 50 and math.cos(a) > .55 and el < 70:
                    continue
                e = rad(el + r.uniform(-4, 4)); d = A(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); ce = A(0, .02, z0 + H * .46); q = ce + d * W * 1.0 * (.98 if el < 40 else .92); v = norm(d + A(0, .35, .25)); L_ = l * r.uniform(.85, 1.15); lock(c, [q, q + d * L_ * .45, q + (d * .6 + v * .55) * L_], .056, .044, mat='hair', bone='chest' if el < 20 else 'head', back=tuple(norm(A(0, 0, 1) + d * .3)), nu=6, nv=3, prof=(.9, 1, .7, .4, 0), strand=.6)
        for i, (a, z) in enumerate(((150, .92), (215, .74), (120, .66))):
            q = ball_at(W, z0, H, a, z); leaf(c, q, q + norm(q - A(0, 0, z0 + H * .5)) * .12, .045, (0, 0, 1), dict(k='leaf', c='#5a9a3a', c2='#c0e070'), 'head')
    elif k == 'mushroom':
        spine_bones(c, z0, H); P = [(.62, .0), (.90, .08), (.96, .26), (.90, .55), (.84, .84), (.40, .98)]; core(c, P, W, z0, H, fz=.50, fr=.74); limbs(c, W, z0 + H * .36, .034, foot='cloth', spread=.80)
        zc = z0 + H * .80; cap = lambda r, z: None
        c.new('cape', 'head', dens=1.25, spots=5.6, name='cap', detail=lambda u, v, co: .004 * noise(co * 24, 5)).surface(lambda U, V: (lambda a, r, z: np.stack([np.sin(a) * r, -np.cos(a) * r + .03 * V, z], -1))((U - .5) * TAU, W * curve([(0, 1.72), (.10, 1.92), (.34, 1.76), (.64, 1.20), (1, .02)], V) * (1 + .035 * np.sin((U - .5) * TAU * 3 + .6) * (1 - V)), zc + H * curve([(0, -.04), (.10, .01), (.34, .20), (.64, .43), (1, .56)], V)), 28, 9, closed=True, p1=True); c.new(dict(k='skin', c='#e8d0a8'), 'head', dens=.8, over=lambda px, col: mix(col, col * .62, smooth(.3, .8, np.abs(np.sin(px.u * math.pi * 34))) * .75)).surface(lambda U, V: (lambda a, r: np.stack([np.sin(a) * r, -np.cos(a) * r, zc + H * (-.04 + .11 * np.sin(np.clip(V * 1.1, 0, 1) * math.pi / 2))], -1))((U - .5) * TAU, W * lerp(1.73, .60, V)), 28, 3, closed=True)
        c.new(dict(k='skin', c='#f6e8cc'), 'chest', dens=.9, solid=.006, detail=lambda u, v, co: .008 * np.sin(u * 70) * (1 - v)).surface(lambda U, V: c.tor((U - .5) * TAU, z0 + H * lerp(.10, .185, V), lerp(.045, .004, V) + .006 * np.sin(U * TAU * 9) * (1 - V)), 26, 3, closed=True)
        for x, y, s in ((.20, .10, .62), (-.27, -.02, .5)):  # 갓 위의 아기 버섯
            z = zc + H * .33; c.new(dict(k='skin', c='#f0dfc0'), 'head').tube([(x, y, z - .02), (x * 1.1, y, z + .07 * s)], [.022 * s * 1.5, .018 * s * 1.5], nu=7, nv=2); c.new('cape', 'head', spots=22).ell((x * 1.1, y, z + .078 * s), (.085 * s, .085 * s, .055 * s), 11, 7)
        c.new('cloth', 'chest', dens=1, stitch=.006).tube([c.tor(np.array(rad(-60)), z0 + H * .24, .016), c.tor(np.array(0.0), z0 + H * .09, .022), c.tor(np.array(rad(62)), z0 + H * .06, .022)], [(.012, .006)] * 3, nu=6, nv=8, back=(0, -1, 0)); arms.build(c, 'staff', 'R', k=.82)
    elif k == 'loaf':
        z0 = .13; spine_bones(c, z0, H); P = [(.70, .0), (1.16, .07), (1.26, .30), (1.10, .62), (.72, .88), (.24, 1.0)]; core(c, P, W, z0, H, fz=.40, fr=1.05, belly=lambda px: smooth(.10, -.45, px.N[:, 2]), cell=.045); limbs(c, W, z0 + H * .42, .040, armlen=1.05, legs=True, spread=1.02, foot='metal'); top = z0 + H
        for y in (.05, .15):  # 곁다리
            for i in (0,):
                p = A(W * .95, y, z0 + .06); lock(c, [p, p + A(.10, .02, .05), p + A(.17, .03, -.05), p + A(.20, .03, -.13)], .036, .032, mat='metal', bone=[('hips', .7), ('legL', .3)], back=(0, 1, 0), nu=7, nv=6, prof=(1, .95, .7, .4, 0), mirror=True, cell=.03)
        for s in (1,):  # 집게
            g = c.gp; c.new('metal', 'handL', mirror=True, dens=1.05, cell=.035).tube([g + A(-.01, .03, .01), g + A(.02, -.05, .01), g + A(.03, -.13, .015)], [(.050, .044), (.088, .066), (.070, .052)], nu=12, nv=6, round0=.03, round1=.02, back=(0, 0, 1))
            for o in (-1, 1):
                q = g + A(.03 + o * .034, -.12, .015); c.new('metal', 'handL', mirror=True, dens=1, cell=.03).tube([q, q + A(o * .034, -.075, .012), q + A(o * -.004, -.165, .008)], [(.042, .036), (.034, .028), (.002, .002)], nu=9, nv=6, back=(0, 0, 1))
        for s in (1,):  # 더듬이 등불
            p = c.tor(np.array(rad(30)), z0 + H * .88, -.01); c.new('body', 'head', mirror=True, dens=.9).tube([p, p + A(.02, -.03, .08), p + A(.05, -.07, .14)], [.022, .018, .016], nu=8, nv=5); c.new('glow', 'head', mirror=True, glow=1, dens=1).ell(tuple(p + A(.052, -.075, .165)), (.040, .040, .042), 11, 8); c.new(GOLD, 'head', mirror=True).tube([p + A(.050, -.072, .125), p + A(.050, -.072, .142)], [.024, .034], nu=9, nv=1)
        ce = A(0, .15, z0 + H * 1.06)
        def shell_(U, V):  # 소라 껍데기: 로그 나선
            t = U * TAU * 2.05; R = .345 * np.exp(-.235 * t); w = R * .60 * (1 + .04 * np.sin(t * 9)); q = V * TAU; rr = R * .62 + w * np.cos(q) * .74; ang = -t + 2.45; return ce + np.stack([w * np.sin(q) * 1.10 + 0 * t, np.sin(ang) * rr * -1.0, np.cos(ang) * rr], -1)
        c.new('cape', 'chest', dens=1.1, detail=lambda u, v, co: .006 * np.abs(np.sin(u * 60))).surface(shell_, 34, 9, flip=True)
        for i in range(5):
            t = i * .62 + .2; R = .345 * math.exp(-.235 * t); an_ = -t + 2.45; d = A(0, -math.sin(an_), math.cos(an_)); p = ce + d * R * 1.04; c.new('leather', 'chest', dens=.9).tube([p, p + d * .055 * (1 - i * .12), p + d * .115 * (1 - i * .12) + A(0, .02, 0)], [.036 * (1 - i * .12), .024 * (1 - i * .12), .001], nu=7, nv=4)
    c.style = 'cast' if c.L['role'] in ('mage', 'healer') else 'body'; c.H = max(p.lo['V'][:, 2].max() for p in c.parts)


def ball_at(W, z0, H, a, z):
    e = (z - .46) * 2; r = W * 1.12 * math.sqrt(max(.05, 1 - e * e)); return A(math.sin(rad(a)) * r, -math.cos(rad(a)) * r, z0 + H * z)


# ── 떠다니는 것 ─────────────────────────────────────────
def floater(c):
    L = c.L; jelly = L.get('kind') == 'jelly'; skull = L.get('kind') == 'skull'; visor = L['face'].get('mark') == 'visor'; L.setdefault('torso', 'plate' if visor else 'bare' if jelly else 'robe'); L['skirt'] = 'none'; L['leg'] = 1.62; bd.setup(c)
    for q in 'LR':
        for b in ('leg', 'shin', 'foot'):
            c.J.pop(b + q)
    bd.torso(c)
    head(c, kind='skull' if skull else 'human', nose=0 if skull or visor or jelly and False else 1, face=not visor, over=visor_face(c) if visor else None)
    if visor:  # 투구 면갑
        R, hc, H = c.R, A(*c.hc), c.hf; tr = dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a'); c.new('body', 'head', dens=1.2, solid=.010, trim=[dict(w=.012, m=tr)], detail=lambda u, v, co: .004 * np.exp(-((u - .5) / .035) ** 2)).surface(lambda U, V: H.at((U - .5) * 2.7, lerp(rad(-56), rad(-14), V) + .10 * np.cos((U - .5) * 5), .05 * R + .20 * R * np.exp(-((U - .5) / .16) ** 2) * np.sin(np.clip(V, 0, 1) * math.pi * .8)), 14, 5); c.new('body', 'head', dens=1.1, solid=.010, trim=[dict(w=.012, sides='0', m=tr)]).surface(lambda U, V: H.at((U - .5) * TAU, lerp(rad(10) + rad(-34) * smooth(1.1, 1.9, np.abs((U - .5) * TAU)), math.pi / 2, V), .06 * R), 22, 7, closed=True, p1=True)
    bd.arms(c)
    if L.get('hair'):
        hair(c, L['hair'])
    if L.get('horns'):
        horns(c, L['horns'])
    if jelly:
        jelly_parts(c)
    else:
        ghost_robe(c, visor)
    if L.get('hat'):
        hat(c, L['hat'])
    bd.shoulders(c, 'spike' if visor else None)
    if L.get('back') == 'cape':
        bd.cape(c, .20)
    elif L.get('back'):
        bd.wings(c, L['back'], size=1.30)
    arms.build(c, L.get('weapon'), 'R'); arms.offhand(c, L.get('offhand'))
    if c.id == 'pagewight':
        pages(c)
    if c.id == 'tidenun':
        for i in range(4):  # 몸을 도는 물방울
            a = i / 4 * TAU + .6; v = A(math.sin(a) * .34, -math.cos(a) * .34, .42 + .09 * (i % 2)); c.new('glow', 'robe1', glow=.8).tube([v, v + A(0, 0, .034), v + A(0, 0, .095)], [.012, .028, .001], nu=9, nv=4, round0=.015)
    c.style = 'cast'


def visor_face(c):
    def f(px, col):
        x, z = (px.P[:, 0] - c.hc[0]) / c.R, (px.P[:, 2] - c.hc[2]) / c.R; fr = px.P[:, 1] < c.hc[1]; ir = hexc(c.L['face']['iris']); col = mix(col, hexc('#0e0818') * np.ones(3), fr * (np.abs(z + .02) < .42) * 1.0); e = np.exp(-(((np.abs(x) - .36) / .20) ** 2 + ((z + .02 - (np.abs(x) - .36) * .45) / .085) ** 2) * 1.2) * fr; g = np.exp(-(((np.abs(x) - .36) / .34) ** 2 + ((z + .02) / .22) ** 2)) * fr; col = mix(col, ir * .7, g * .5); col = mix(col, ir, np.clip(e * 1.8, 0, 1)); return mix(col, np.ones(3), np.clip(e * 2.4 - 1.2, 0, 1))
    return f


def robe_bones(c, zt, zb):
    chain_bones(c, 'robe', 'hips', [A(0, 0, zt), A(0, .015, lerp(zt, zb, .33)), A(0, .05, lerp(zt, zb, .66)), A(0, .11, zb)]); c.springs.append(dict(bones=['robe1', 'robe2', 'robe3'], stiff=20, drag=.14, grav=3))


def ghost_robe(c, visor=False):
    """아래로 갈수록 흩어지는 옷자락."""
    zt, zb = c.hz + .030, .06; robe_bones(c, zt, zb); star = c.L['star']; hem = GOLD if star >= 4 else dict(k='cloth', c=c.T['cloth'].get('c2') or '#d8b45c'); ph = c.rng.uniform(0, 6); rag = c.id in ('pagewight', 'abbeygaunt', 'nocthrone')
    def fn(a, V, k=1.0, off=.012, n=7, zz=zb, amp=.055):
        d = 1 - V; e = zz + amp * np.sin(a * n + ph) * .6 + amp * .6 * np.sin(a * 3 + 1 + ph); z = e + (zt - e) * V; q = c.tor(a, np.maximum(z, c.hz - .01), off); r = k * (.17 * d ** .60 - .075 * d ** 2.4 + .022 * d ** .8 * np.sin(a * 8 + ph + 2 * d)); q = q + np.stack([np.sin(a) * r, -np.cos(a) * r + .12 * d ** 2, 0 * a], -1); q[..., 2] = z; return q
    w = lambda V, uv: (lambda t: {'hips': 1 - smooth(.0, .30, t), 'robe1': np.clip(1 - np.abs(t - .33) / .28, 0, 1), 'robe2': np.clip(1 - np.abs(t - .62) / .28, 0, 1), 'robe3': smooth(.55, .92, t)})(np.clip((zt - V[:, 2]) / (zt - zb), 0, 1))
    c.new('cloth', w, solid=.007, dens=1.1, trim=[dict(w=.022, sides='0', m=hem, style='dots' if star >= 4 else 'braid')], qu=8).surface(lambda U, V: fn((U - .5) * TAU, V), 32, 10, closed=True)
    if star >= 3 or visor:  # 덧옷
        c.new('cape', w, solid=.007, dens=1.05, trim=[dict(w=.018, sides='ulr0', m=hem, style='braid')]).surface(lambda U, V: fn(lerp(rad(48), rad(312), U), V, 1.10, .024, 5, zb + .13, .04), 24, 8)
    st = getattr(c, 'stole', None)
    if st:
        c.new(st, w, mirror=True, dens=1.1, solid=.005, trim=[dict(w=.008, sides='u', m=GOLD), dict(w=.020, sides='0', m=GOLD, style='dots')]).surface(lambda U, V: fn(lerp(rad(12), rad(36), U) * lerp(.72, 1, V), V, 1.10, .026, 0, zb + .16, 0), 3, 8)
    if c.id == 'nocthrone':  # 옷자락 끝에 맺힌 밤의 불꽃
        for i in range(7):
            a = i / 7 * TAU; q = fn(np.array(a), np.array(.12)); flame(c, tuple(q + A(0, 0, -.02)), .020, .10, 'robe3', dict(c.T['glow'], k='glow'))


def pages(c):
    r = c.rng; m = dict(k='flat', c='#f2e4c4')
    for i in range(9):
        a = i / 9 * TAU + .3; R = r.uniform(.30, .42); z = r.uniform(.22, .92); n = norm(A(math.sin(a), -math.cos(a), r.uniform(-.5, .5))); X = norm(np.cross(n, A(r.uniform(-.4, .4), 0, 1))); Y = np.cross(n, X); p = A(math.sin(a) * R, -math.cos(a) * R, z); c.new(m, 'robe1' if z < .55 else 'chest', dens=1.15, solid=.003, over=lambda px, col: mix(col, hexc('#5a4058') * np.ones(3), (np.abs(((px.v * 7) % 1) - .5) < .14) * (np.abs(px.u - .5) < .36) * (np.abs(px.v - .5) < .40) * .7)).surface(lambda U, V, p=p, X=X, Y=Y, n=n: p + X * ((U - .5) * .105)[..., None] + Y * ((V - .5) * .140)[..., None] + n * (.022 * np.sin(U * 3.0 + V * 2))[..., None], 3, 3)


def jelly_parts(c):
    """해파리 여왕: 갓 모양 머리장식, 촉수 머리카락, 촉수 치마."""
    R, hc = c.R, A(*c.hc); at = lambda *p: hc + A(*p) * R; zt, zb = c.hz + .035, .03; robe_bones(c, zt, zb); cr, mb = c.T['body'], c.T['cape']; tr = GOLD
    c.new(dict(mb, k='membrane'), 'head', dens=1.2, ribs=12, glow=.25, solid=.010, trim=[dict(w=.016, sides='0', m=dict(k='glow', c='#e8d0ff', c2='#ffffff'))]).surface(lambda U, V: (lambda a, r, z: hc + np.stack([np.sin(a) * r, -np.cos(a) * r + .08, z], -1) * R)((U - .5) * TAU, curve([(0, 1.62), (.12, 1.74), (.42, 1.50), (.74, .92), (1, .02)], V) * (1 + .05 * np.cos((U - .5) * TAU * 12) * (1 - V)), curve([(0, .20), (.12, .34), (.42, .84), (.74, 1.24), (1, 1.42)], V)), 36, 9, closed=True, p1=True)
    chain_bones(c, 'hairB', 'head', [at(0, .8, .2), at(0, 1.2, -.6), at(0, 1.3, -1.5), at(0, 1.2, -2.4)]); c.springs.append(dict(bones=['hairB1', 'hairB2', 'hairB3'], stiff=20, drag=.14, grav=3))
    for i in range(14):  # 촉수 머리카락
        a = i / 14 * TAU; s, k = math.sin(a), -math.cos(a); fr = k < -.45; L_ = 1.05 if fr else 2.5 + .3 * (i % 3); x = 1.45 if not fr else 1.52; P = [at(s * x, k * x + .08, .28), at(s * x * 1.02, k * x + .12, .28 - L_ * .35), at(s * x * .94 + .10 * math.sin(i * 2), k * x + .16, .28 - L_ * .7), at(s * x * 1.02, k * x + .22, .28 - L_)]
        if fr and abs(s) < .5:
            continue
        lock(c, P, R * .13, R * .11, mat=mb if i % 2 else dict(k='crystal', c='#8ad0e0', c2='#f0ffff'), bone=chain_w('hairB', 3, 'head', .10) if not fr else 'head', back=(s, k, 0), nu=6, nv=8, prof=(1, .9, .75, .5, .1), ribs=1)
    hair(c, 'bob')
    w0 = lambda V, uv: (lambda t: {'hips': 1 - smooth(.0, .30, t), 'robe1': np.clip(1 - np.abs(t - .33) / .28, 0, 1), 'robe2': np.clip(1 - np.abs(t - .62) / .28, 0, 1), 'robe3': smooth(.55, .92, t)})(np.clip((zt - V[:, 2]) / (zt - zb), 0, 1))
    for i in range(11):  # 촉수 치마
        a = i / 11 * TAU + .15; v = A(math.sin(a), -math.cos(a), 0); p = c.tor(np.array(a), zt - .01, -.012); o = .16 + .05 * (i % 2); P = [p, p + v * .075 + A(0, 0, -.12), p + v * o + A(0, .03, -.30), p + v * (o + .03) + A(0, .07, -.44), p + v * (o + .11) + A(0, .10, -.47 + .05 * (i % 3))]; c.new(cr if i % 2 else dict(k='crystal', c='#b88ad0', c2='#ffe0ff'), w0, dens=.9, facet=11, detail=lambda u, v, co: .0025 * np.sin(v * 90)).tube(P, [.054, .058, .040, .024, .004], nu=9, nv=13, back=tuple(v))
        for j in range(4):
            q = [lerp(P[1], P[2], .1), lerp(P[1], P[2], .6), lerp(P[2], P[3], .2), lerp(P[2], P[3], .8)][j]; r_ = [.056, .048, .036, .027][j]; c.new(dict(k='flat', c='#fbe6ff'), [('robe1' if j < 1 else 'robe2' if j < 3 else 'robe3', 1.0)], dens=.5).ell(tuple(q + v * r_ * .93), tuple(np.abs(v) * -.0 + r_ * .26), 7, 5)
    c.new(dict(mb, k='membrane'), w0, dens=1.05, solid=.007, ribs=14, glow=.2, trim=[dict(w=.014, sides='0', m=dict(k='glow', c='#e8d0ff', c2='#fff'))]).surface(lambda U, V: (lambda a, d: np.concatenate([(c.tor(a, zt - .0, .010) + np.stack([np.sin(a) * .150 * d ** .7, -np.cos(a) * .150 * d ** .7, 0 * a], -1))[..., :2], (zt - .20 * d - .020 * np.abs(np.sin(a * 5.5)) * d)[..., None]], -1))((U - .5) * TAU, 1 - V), 30, 5, closed=True); bd.shell(c, dict(k='scale', c='#d8c078', c2='#fff0c0'), c.hz + c.ht * .50, c.zs - .055, .012, 22, 4, cell=.026, trim=[dict(w=.010, sides='v', m=tr)], solid=.006)
    c.new('glow', 'chest', dens=1).ell(tuple(c.tor(np.array(0.0), c.hz + c.ht * .72, .022)), (.022, .012, .026), 9, 7)
