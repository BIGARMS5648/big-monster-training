"""배경 소품. 미터 단위로 만들고 K를 곱해 몬스터와 같은 붓 크기로 굽는다. 앞은 -Y, 위는 +Z, 바닥 중심이 원점."""
import json, math, os
import bpy
import numpy as np
from mathutils import Matrix, Vector
from . import bake, paint
from .geo import A, Part, TAU, curve, lerp, norm, rot_axis, smooth

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = .36; rad = math.radians
KIND = ['bark', 'foliage', 'stone', 'brick', 'wood', 'shingle', 'straw', 'metal', 'cloth', 'wax', 'crystal', 'glow', 'plaster', 'foliage', 'leather', 'flat']
BARK, LEAF, STONE, BRICK, WOOD, ROOF, STRAW, METAL, CLOTH, WAX, GEM, GLOW, PLAS, LEAF2, LTHR, FLAT = range(16)
FLAME = dict(k='glow', c='#ffb030', c2='#fff8d0', c3='#ff6a1a')


def M(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1.0):
    q = Matrix.Diagonal((s, s, s, 1)) if np.isscalar(s) else Matrix.Diagonal((*s, 1)); return Matrix.Translation(Vector((x, y, z))) @ (rot_axis('Z', rz) @ rot_axis('Y', ry) @ rot_axis('X', rx)).to_4x4() @ q


class Prop:
    def __init__(s, name, T, seed, snow=None):
        s.name, s.T, s.parts, s.r, s.snow = name, T, [], np.random.default_rng(seed), snow

    def u(s, a, b):
        return float(s.r.uniform(a, b))

    def new(s, m, **o):
        p = Part(s.T[m] if isinstance(m, int) else m, 'x', **o); p.copies = []; s.parts.append(p); return p

    # ── 기본꼴 ──
    def box(s, m, c, h, rot=(0, 0, 0), bev=.025, taper=(1, 1), **o):
        return s.new(m, **o).box((0, 0, 0), h, bevel=min(bev, min(h) * .6), taper=taper).xf(M(*c, *rot))

    def lathe(s, m, c, prof, nu=10, flat=None, nv=None, fn=None, rot=(0, 0, 0), sc=(1, 1), **o):
        """prof: [(반지름, 높이)]"""
        P = np.array(prof, float); n = len(P) - 1; p0, p1 = P[0, 0] < .003, P[-1, 0] < .003
        def f(U, V):
            q = V * n; r, z = np.interp(q, range(n + 1), P[:, 0]), np.interp(q, range(n + 1), P[:, 1]); a = TAU * U + math.pi / 2; k = fn(a, V) if fn else 1.0; return np.stack([np.cos(a) * r * k * sc[0], np.sin(a) * r * k * sc[1], z], -1)
        return s.new(m, **o).surface(f, nu, nv or n, closed=True, p0=p0, p1=p1).xf(M(*c, *rot))

    def tube(s, m, pts, r, nu=7, nv=None, **o):
        kw = {k: o.pop(k) for k in ('sect', 'back', 'cap0', 'cap1', 'round0', 'round1', 'power', 'twist') if k in o}; return s.new(m, **o).tube(pts, r, nu=nu, nv=nv, **kw)

    def rock(s, c, z, m=STONE, nu=10, nv=7, n=15, **o):
        """평면으로 깎아 낸 바위. 모서리가 살아 붓으로 칠하기 좋다."""
        N = norm(s.r.normal(size=(n, 3)) * [1, 1, .8]); h = s.r.uniform(.70, .98, n); q = s.r.uniform(0, 9); z = A(*(z if isinstance(z, (tuple, list)) else (z, z * s.u(.8, 1.05), z * s.u(.62, .85))))
        def d(p):
            t = np.maximum(p @ N.T, .05); r = np.minimum((h / t).min(-1), 1.0); return p * r[..., None]
        e = dict(top=(s.snow, 1.0)) if s.snow and 'top' not in o else {}
        return s.new(m, **{'dens': .9, **e, **o}).ell(tuple(A(*c) + A(0, 0, z[2] * .42)), tuple(z), nu, nv, deform=d)

    def clump(s, c, R, m=LEAF, nu=10, nv=7, cards=9, squash=.84, card=.30, **o):
        """잎 뭉치: 울퉁불퉁한 덩어리에 뾰족한 잎을 꽂는다."""
        q = s.r.uniform(0, 9, 3); c = A(*c); e = dict(top=(s.snow, .9)) if s.snow else {}
        def d(p):
            return p * (1 + .10 * np.sin(p[..., 0] * 5.1 + q[0]) * np.sin(p[..., 1] * 4.7 + q[1]) + .08 * np.sin(p[..., 2] * 6.3 + q[2] + p[..., 0] * 3))[..., None]
        s.new(m, dens=.72, leaves=o.pop('leafy', 13), clump=1, detail=lambda u, v, co: .05 * (.5 - paint.cells(co * 5, 3)[0]), **{**e, **o}).ell(tuple(c), (R, R, R * squash), nu, nv, deform=d)
        L = getattr(s, '_card', {}).get(m)
        if cards and L is None:
            L = s.new(dict(s.T[m] if isinstance(m, int) else m, k='leaf') if isinstance(m, int) else m, dens=1.0, **e).surface(lambda U, V: np.stack([(U - .5) * .20 * np.sin(np.clip(V, 0, 1) ** .75 * math.pi), -(np.abs(U - .5) * .10) + .03 * np.sin(V * 3), V * .34], -1), 2, 3, p0=True, p1=True); L.first = True; s._card = {**getattr(s, '_card', {}), m: L}
        for _ in range(cards):
            v = norm(s.r.normal(size=3) * [1, 1, .55] + [0, 0, .1]); p = c + v * [R, R, R * squash] * .92; z = norm(v + A(0, 0, -.35) + s.r.normal(size=3) * .25); x = norm(np.cross(z, v + A(.01, .02, .3))); y = np.cross(z, x); k = s.u(.75, 1.25) * card / .30; m4 = Matrix.Identity(4)
            for i in range(3):
                m4[i][0], m4[i][1], m4[i][2], m4[i][3] = x[i] * k, y[i] * k, z[i] * k, p[i]
            L.copies.append(m4)

    def blades(s, m, n, R, h0, h1, w=.05, bend=.13, base=0):
        """풀잎 다발. 한 잎을 여러 번 옮겨 쓴다."""
        L = s.new(dict(s.T[m] if isinstance(m, int) else m, k='leaf'), dens=1.2).surface(lambda U, V: np.stack([(U - .5) * w * 2 * (1 - V ** 1.6), -bend * V ** 2, V], -1), 1, 3, p1=True); L.first = True
        for i in range(n):
            a = s.u(0, 360); d = s.u(.1, 1) * R; L.copies.append(M(math.sin(rad(a)) * d, -math.cos(rad(a)) * d, base, 0, 0, a + s.u(-50, 50), (1, 1 + s.u(-.3, .6), s.u(h0, h1))))
        return L

    def flame(s, p, z):
        p = A(*p); return s.tube(FLAME, [p, p + A(0, 0, z * .3), p + A(.01 * z, 0, z * .62), p + A(-.02 * z, 0, z)], [z * .06, z * .21, z * .13, .001], nu=7, nv=5, glow=1, flame=True, dens=1.2)

    def candle(s, x, y, r, h, z=0, m=WAX, fl=True):
        dr = s.r.uniform(0, 9); f = lambda a, v: 1 + .13 * np.sin(a * 3 + dr) * (v < .95) * smooth(.1, .6, v) + .10 * np.maximum(0, np.sin(a * 5 + dr)) ** 3
        s.lathe(m, (x, y, z), [(r * 1.55, 0), (r * 1.15, h * .10), (r * .98, h * .45), (r, h * .90), (r * .86, h), (r * .30, h * .965), (.001, h * .96)], 9, fn=f, dens=1.0); w = max(.14, r * 1.5)
        if fl:
            s.tube(dict(k='flat', c='#3a2a24'), [(x, y, z + h * .95), (x, y, z + h + w * .16)], [.012, .010], nu=4, nv=1, dens=.5); s.flame((x, y, z + h + w * .06), w * 1.35)

    def banner(s, x, y, z, w, h, m=CLOTH, tail=.18, em=True):
        def ov(px, col):
            u, v = (px.u - .5) * w, (px.v - .52) * h; d = np.hypot(u, v); r = w * .20; t = np.clip((v + r * .9) / (r * 2.1), 0, 1); wd = r * .72 * np.sin(np.pi * t ** 1.6 * .999) ** .8; on = (np.abs(u) < wd) | (np.abs(d - w * .33) < w * .030); return paint.mix(col, paint.metal_col(px, paint.hexc(s.T[m].get('c2') or '#e0b050'), gold=True), on * 1.0) if em else col
        return s.new(m, solid=.02, dens=1.0, over=ov, trim=[dict(w=.035, sides='uv', m=dict(k='metal', c=s.T[m].get('c2') or '#e0b050'))]).surface(lambda U, V: np.stack([x + (U - .5) * w, y - .03 - .05 * np.sin(U * 5 + V * 4) * (1 - V), z - (1 - V) * (h + tail * (1 - np.abs(U - .5) * 2)) + 0 * U], -1), 6, 6)

    def planks(s, c, L, W, n, t=.04, m=WOOD, axis='x', rot=(0, 0, 0), jit=.02):
        """나란한 널빤지. axis는 널이 뻗는 방향, W는 늘어선 폭."""
        B = M(*c, *rot)
        for i in range(n):
            q = (i + .5) / n * W - W / 2; l = L / 2 * (1 + s.u(-jit, jit)); h = (l, W / n / 2 * .95, t / 2) if axis == 'x' else (W / n / 2 * .95, l, t / 2); p = (s.u(-jit, jit) * L, q, 0) if axis == 'x' else (q, s.u(-jit, jit) * L, 0); s.new(m, dens=.95, stroke=18).box((0, 0, 0), h, bevel=.014).xf(B @ M(*p, s.u(-1, 1), s.u(-1, 1), s.u(-.8, .8)))

    def wheel(s, c, R, sp=8, w=.07, m=WOOD):
        B = M(*c, 90, 0, 0); s.new(m, dens=.8).surface(lambda U, V: (lambda a, q: np.stack([np.cos(a) * (R + np.cos(q) * .045), np.sin(a) * (R + np.cos(q) * .045), np.sin(q) * w * .5], -1))(TAU * U, TAU * V + .8), 14, 4, closed=True).xf(B); s.lathe(METAL, (0, 0, 0), [(.001, -.09), (R * .20, -.085), (R * .24, 0), (R * .20, .085), (.001, .09)], 8).xf(B); q = s.new(m, dens=.8).box((R * .5, 0, 0), (R * .46, .026, .022), bevel=.008); q.xf(B); q.copies = [B @ M(0, 0, 0, 0, 0, i / sp * 360) @ B.inverted() for i in range(1, sp)]


# ── 나무와 풀 ─────────────────────────────────────────
def tree(g):
    r = g.r; h = g.u(1.5, 2.0); b = g.u(-.25, .25); ph = g.u(0, 6)
    g.tube(BARK, [(0, 0, -.12), (b * .35, .03, h * .35), (b * .8, 0, h * .7), (b, 0, h + .25)], [.34, .22, .18, .12], nu=9, nv=6, sect=lambda th, v: 1 + .30 * np.exp(-v * 7) * np.sin(th * 5 + ph) + .06 * np.sin(th * 3 + v * 5), dens=.9)
    for i in range(3):
        a = rad(i * 120 + 25 + g.u(-20, 20)); g.tube(BARK, [(b * .85, 0, h * (.62 + .08 * i)), (b + math.sin(a) * .42, -math.cos(a) * .40, h + .05), (b + math.sin(a) * .72, -math.cos(a) * .66, h + .42)], [.11, .08, .03], nu=6, nv=3, dens=.8)
    for x, y, z, R, m in ((0, 0, .95, .92, LEAF), (.78, .10, .45, .62, LEAF2), (-.74, -.05, .50, .66, LEAF), (.10, -.66, .42, .62, LEAF2), (-.12, .66, .55, .60, LEAF), (.30, -.10, 1.42, .52, LEAF2)):
        g.clump((b + x + g.u(-.1, .1), y, h + z), R * g.u(.92, 1.08), m, cards=13, card=.36)


def pine(g):
    h = g.u(3.0, 3.8); g.tube(BARK, [(0, 0, -.1), (0, 0, h * .4), (.02, 0, h * .8)], [.20, .13, .05], nu=7, nv=3, sect=lambda th, v: 1 + .25 * np.exp(-v * 8) * np.sin(th * 5), dens=.8); n = 5; e = dict(top=(g.snow, .92)) if g.snow else {}
    for i in range(n):
        k = i / (n - 1); z = .55 + k * h * .70; R = lerp(1.18, .34, k ** .9); H = h * .34 * lerp(1.05, .85, k); nz = 7 if i < 3 else 5; q = g.u(0, 6)
        def f(U, V, z=z, R=R, H=H, nz=nz, q=q):
            a = TAU * U; e_ = 1 + .17 * np.cos(a * nz + q) * np.clip(1 - V, 0, 1) ** .7; ins = V < .2; rr = np.where(ins, lerp(.35, 1, V / .2), (1 - (V - .2) / .8) ** 1.15) * R * np.where(ins, lerp(1, e_, V / .2), e_); zz = np.where(ins, .10 - .22 * V / .2, -.12 + (H + .12) * ((V - .2) / .8) ** .92) - .12 * np.cos(a * nz + q) * np.exp(-((V - .2) / .16) ** 2); return np.stack([np.sin(a) * rr, -np.cos(a) * rr, z + zz], -1)
        g.new(LEAF if i % 2 else LEAF2, dens=.70, leaves=15, clump=1, detail=lambda u, v, co: .012 * np.abs(np.sin(u * 60 + np.sin(v * 9) * 2)) * (v > .2), **e).surface(f, nz * 2, 5, closed=True, p1=True)


def bush(g):
    for x, y, z, R, m in ((0, 0, .30, .50, LEAF), (.42, -.10, .22, .36, LEAF2), (-.40, -.04, .20, .36, LEAF)):
        g.clump((x, y, z), R * g.u(.9, 1.1), m, nu=9, nv=6, cards=10, card=.26)


def tuft(g):
    g.blades(LEAF, 6, .14, .22, .38); g.blades(LEAF2, 4, .12, .16, .30)


def flower(g):
    g.blades(LEAF, 5, .12, .16, .26)
    for i in range(3):
        x, y, h = g.u(-.18, .18), g.u(-.18, .18), g.u(.24, .38); g.tube(dict(g.T[LEAF], k='flat'), [(x, y, 0), (x, y, h)], [.010, .008], nu=3, nv=1, dens=.5); g.lathe(CLOTH, (x, y, h - .02), [(.012, 0), (.075, .035), (.085, .05)], 10, nv=1, fn=lambda a, v: 1 + .26 * np.cos(a * 5) * v, rot=(g.u(10, 35), 0, g.u(-40, 40)), solid=.006); g.new(dict(k='flat', c='#ffe070')).ell((x, y - .015, h + .012), .024, 6, 4)


def wheatclump(g):
    st = g.tube(STRAW, [(0, 0, 0), (.02, 0, .5), (.10, 0, .93)], [.018, .015, .011], nu=3, nv=2, dens=.8); st.first = True
    ear = g.tube(STRAW, [(.10, 0, .90), (.13, 0, 1.02), (.19, 0, 1.18)], [.018, .050, .006], nu=5, nv=2, dens=1.3, sect=lambda th, v: 1 + .22 * np.sin(v * 38 + np.round(th) * 1.5)); ear.first = True
    for i in range(12):
        m = M(g.u(-.55, .55), g.u(-.42, .42), 0, g.u(-7, 7), g.u(-5, 9), g.u(0, 360), g.u(.72, 1.05)); st.copies.append(m); ear.copies.append(m)
    g.blades(STRAW, 9, .5, .35, .7, w=.045)


# ── 돌과 얼음 ─────────────────────────────────────────
def rock(g):
    s = g.u(.62, .95); g.rock((0, 0, 0), s); g.rock((s * .80, -.20, -.02), s * .50, nu=8, nv=6); g.rock((-s * .70, -.25, -.02), s * .38, nu=8, nv=6)


def pebble(g):
    for i in range(3):
        g.rock((g.u(-.25, .25), g.u(-.25, .25), 0), g.u(.06, .13), nu=6, nv=4, n=9)


def spire(g):
    h = g.u(3.6, 4.8)
    for x, y, k, H in ((0, 0, 1, 1), (.72, -.35, .55, .58), (-.62, -.10, .48, .42)):
        N = g.r.uniform(0, TAU, 7); d = g.r.uniform(.74, .96, 7); e = dict(top=(g.snow, 1.1)) if g.snow else {}
        def f(U, V, x=x, y=y, k=k, H=H, N=N, d=d):
            a = TAU * U; c = np.cos(a[..., None] - N - V[..., None] * .5); r = np.minimum((d / np.maximum(c, .08)).min(-1), 1) * k * curve([1.15, .86, .70, .46, .02], V); z = -.5 + (h * H + .5) * V; return np.stack([x + np.sin(a) * r + V ** 2 * .35 * k, y - np.cos(a) * r, z + .10 * np.sin(a * 3 + V * 9)], -1)
        g.new(STONE, dens=.55, **e).surface(f, 10, 7, closed=True, p1=True)


def rocksnow(g):
    rock(g)


def drift(g):
    for x, y, a, b, c in ((0, 0, 1.0, .62, .40), (.62, -.16, .55, .40, .27), (-.60, -.12, .42, .32, .20)):
        g.new(WAX, dens=.6, detail=lambda u, v, co: .012 * np.sin(co[:, 0] * 30 + np.sin(co[:, 1] * 14) * 2)).ell((x, y, -.03), (a, b, c), 12, 7, deform=lambda p: p * (1 + .10 * np.sin(p[..., 0] * 4 + p[..., 1] * 3))[..., None])


def snowlump(g):
    for i in range(2):
        g.new(WAX, dens=.8).ell((g.u(-.25, .25), g.u(-.2, .2), -.01), (g.u(.16, .30), g.u(.13, .2), g.u(.07, .12)), 8, 5)


def shards(g, m, n, h0, h1, R, r=.24, lean=26, nu=6):
    for i in range(n):
        a = i / max(1, n - 1) * 360 + g.u(-20, 20); k = 0 if i == 0 else R; h = h1 if i == 0 else g.u(h0, h1 * .62); q = r * (1 if i == 0 else g.u(.55, .8)); o = g.u(-.12, .12)
        g.lathe(m, (math.sin(rad(a)) * k, -math.cos(rad(a)) * k, -.08), [(q * .80, 0), (q, h * .16), (q * .84, h * .70), (.001, h)], nu, rot=(0 if i == 0 else lean * math.cos(rad(a)), 0 if i == 0 else lean * math.sin(rad(a)), g.u(0, 60)), hard=20, dens=.85, facet=5, fn=lambda a_, v, o=o: 1 + o * np.sin(a_ * 2))


def icespike(g):
    shards(g, GEM, 6, .45, 1.65, .40)


def crystal(g):
    g.rock((0, .05, 0), .62); shards(g, GEM, 5, .5, 1.35, .34, r=.20)


def crystalsmall(g):
    shards(g, GEM, 3, .16, .34, .10, r=.055, nu=5)


# ── 나무 세간 ─────────────────────────────────────────
def fence(g):
    for x in (-.88, 0, .88):
        h = g.u(.44, .52); g.box(WOOD, (x, 0, h - .08), (.075, .075, h), (g.u(-3, 3), g.u(-4, 4), g.u(-8, 8)), taper=(.8, .8), stroke=16); g.tube(LTHR, [(x - .10, -.09, .60), (x, -.115, .62), (x + .10, -.09, .60)], [.020] * 3, nu=5, nv=2)
    for z in (.36, .68):
        g.box(WOOD, (0, -.09, z), (1.02, .026, .065), (0, g.u(-3, 3), 0), stroke=16)


def hay(g):
    B = (0, 90, 0); f = lambda a, v: 1 + .025 * np.sin(a * 13) + .02 * np.sin(a * 29 + v * 5); g.lathe(STRAW, (-.46, 0, .46), [(.001, .01), (.24, .0), (.43, .02), (.475, .12), (.475, .80), (.43, .90), (.24, .92), (.001, .91)], 14, rot=B, fn=f, dens=.85, strand=.6, detail=lambda u, v, co: .010 * np.sin(u * 160 + v * 20)); 
    for x in (-.24, .22):
        g.lathe(LTHR, (x, 0, .46), [(.484, 0), (.494, .015), (.484, .05)], 14, rot=B)
    g.blades(STRAW, 16, .60, .10, .30, w=.03)


def barrel(g):
    f = lambda a, v: 1 - .018 * (np.abs(np.sin(a * 6)) < .16); P = [(.001, .03), (.25, .03), (.27, 0), (.325, .16), (.355, .38), (.355, .44), (.325, .66), (.27, .80), (.25, .77), (.001, .77)]; g.lathe(WOOD, (0, 0, 0), P, 12, fn=f, detail=lambda u, v, co: -.006 * (np.abs(np.sin(u * TAU * 6)) < .12), stroke=20)
    for z, r in ((.10, .315), (.27, .350), (.53, .350), (.70, .315)):
        g.lathe(METAL, (0, 0, z), [(r, 0), (r + .016, .012), (r + .016, .045), (r, .057)], 12, dens=.8)


def crate(g):
    s = .36; z = s; g.box(WOOD, (0, 0, z), (s * .94, s * .94, s * .94), (0, 0, 0), stroke=16, detail=None)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box(WOOD, (sx * s * .93, sy * s * .93, z), (.05, .05, s * 1.02), bev=.012)
    q = g.box(WOOD, (0, -s * .97, z + s * .90), (s * .86, .030, .055), bev=.010); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]; q = g.box(WOOD, (0, -s * .97, z - s * .90), (s * .86, .030, .055), bev=.010); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]
    q = g.box(WOOD, (0, -s * .97, z), (s * 1.12, .024, .045), (0, 45, 0), bev=.010); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]
    for a in (0, 90, 180, 270):
        c = rot_axis('Z', a) @ Vector((-s * .93, -s * .99, z + s * .90)); g.new(METAL, dens=.6).ell(tuple(c), .026, 5, 4)


def cart(g):
    g.planks((0, 0, .46), 1.55, .82, 5, .06); g.planks((0, -.43, .66), 1.55, .30, 2, .05, rot=(90, 0, 0)); g.planks((0, .43, .66), 1.55, .30, 2, .05, rot=(90, 0, 0)); g.planks((.76, 0, .66), .80, .30, 2, .05, rot=(90, 0, 90))
    for x in (-.70, .70):
        for y in (-.47, .47):
            g.box(WOOD, (x, y, .66), (.045, .035, .24))
    for y in (-.56, .56):
        g.wheel((.12, y, .36), .36)
    g.tube(WOOD, [(.12, -.60, .36), (.12, .60, .36)], [.045, .045], nu=6, nv=1); 
    for y in (-.30, .30):
        g.tube(WOOD, [(-.7, y, .44), (-1.2, y * .9, .34), (-1.7, y * .8, .10)], [.045, .04, .032], nu=6, nv=3)
    g.new(STRAW, dens=.7, strand=.6).ell((.05, 0, .62), (.68, .36, .30), 11, 6, deform=lambda p: p * (1 + .08 * np.sin(p[..., 0] * 7 + p[..., 1] * 5))[..., None]); g.blades(STRAW, 16, .55, .12, .3, w=.03, base=.78)


def scarecrow(g):
    g.box(WOOD, (0, 0, .85), (.05, .05, .92)); g.box(WOOD, (0, 0, 1.28), (.68, .04, .045), (0, 3, 0)); g.new(CLOTH, dens=1, solid=.012, trim=[dict(w=.03, sides='0', m=g.T[LTHR])]).surface(lambda U, V: (lambda a, r: np.stack([np.sin(a) * r, -np.cos(a) * r * .62, .66 + .80 * V + .05 * np.sin(a * 5) * (1 - V)], -1))(TAU * U, curve([.36, .27, .25, .27, .12], V)), 14, 6, closed=True)
    for s in (-1, 1):
        g.tube(CLOTH, [(s * .20, 0, 1.30), (s * .44, 0, 1.28), (s * .62, 0, 1.24)], [.10, .10, .13], nu=8, nv=3, dens=.9); 
    L = g.blades(STRAW, 10, .05, .2, .32, w=.03); L.copies = [M(s * .62, 0, 1.24, g.u(-28, 28), s * 90 + g.u(-28, 28), 0, (1, 1, g.u(.18, .30))) for s in (-1, 1) for _ in range(6)]
    def face(px, col):
        x, z, f = px.P[:, 0] / K, px.P[:, 2] / K, px.N[:, 1] < -.2; x = x - g.off[0] / K; e = np.minimum(np.hypot(x - .075, (z - 1.67) * .9), np.hypot(x + .075, (z - 1.67) * .9)); m_ = np.abs(z - (1.545 + .9 * x * x)); on = f * np.clip((1 - smooth(.026, .032, e)) + (1 - smooth(.006, .011, m_)) * (np.abs(x) < .10) + (1 - smooth(.004, .008, np.abs(x % .036 - .018))) * (np.abs(m_) < .022) * (np.abs(x) < .10), 0, 1); return paint.mix(col, col * .22, on)
    g.new(LTHR if False else dict(k='leather', c='#d8b47a', c2='#f0d8a8'), over=face, dens=1.2).ell((0, -.01, 1.64), (.21, .20, .22), 12, 9); g.lathe(STRAW, (0, .02, 1.74), [(.46, -.05), (.24, .02), (.20, .06), (.16, .30), (.001, .36)], 12, fn=lambda a, v: 1 + .05 * np.sin(a * 7), solid=.02, dens=.9); g.lathe(CLOTH, (0, .02, 1.785), [(.222, 0), (.228, .02), (.212, .07)], 12); g.tube(CLOTH, [(-.18, -.10, 1.43), (0, -.20, 1.40), (.18, -.10, 1.43)], [.05, .055, .05], nu=6, nv=3)


# ── 건물 ─────────────────────────────────────────
def roof(g, c, L, W, H, over=.22, m=ROOF, yaw=0):
    """맞배지붕. 두 판이 용마루에서 만난다."""
    s = math.hypot(W / 2 + over, H * (W / 2 + over) / (W / 2)); a = math.atan2(H, W / 2); B = M(*c, 0, 0, yaw)
    for q in (-1, 1):
        p = g.new(m, solid=.09, dens=.62, detail=lambda u, v, co: .010 * (1 - (v * s * K / .075) % 1)).surface(lambda U, V, q=q: np.stack([(U - .5) * -q * (L + over * 2) + 0 * V, q * (math.cos(a) * s * (1 - V)) - q * .0, H - math.sin(a) * s * (1 - V) + .02 * np.sin(U * 9) * (1 - V) - .035 * np.sin(U * math.pi) * V], -1), 6, 5); p.xf(B)
    g.tube(WOOD, [(-L / 2 - over * .9, 0, H + .02), (0, 0, H - .01), (L / 2 + over * .9, 0, H + .02)], [.055] * 3, nu=6, nv=4).xf(B)


def window(g, x, y, z, w, h, sh=True, rz=0):
    B = M(x, y, z, 0, 0, rz); g.new(GLOW, glow=.8, dens=.8).box((0, -.01, 0), (w, .02, h), bevel=.005).xf(B)
    for a, b in (((0, -.035, h), (w + .05, .035, .035)), ((0, -.045, -h), (w + .07, .05, .04)), ((-w, -.035, 0), (.035, .035, h)), ((w, -.035, 0), (.035, .035, h)), ((0, -.03, 0), (.014, .02, h)), ((0, -.03, 0), (w, .02, .014))):
        g.new(WOOD, dens=.7).box(a, b, bevel=.008).xf(B)
    if sh:
        for s in (-1, 1):
            g.new(ROOF if False else CLOTH, dens=.7).box((s * (w * 1.55 + .05), -.03, 0), (w * .5, .016, h * 1.0), bevel=.008).xf(B)


def door(g, x, y, z, w, h, rz=0):
    B = M(x, y, z, 0, 0, rz)
    for i in range(4):
        g.new(WOOD, dens=.8, stroke=16).box(((i - 1.5) * w * .5, -.03, h), (w * .24, .03, h * (1 - .03 * abs(i - 1.5))), bevel=.010).xf(B)
    for s in (-1, 1):
        g.new(WOOD, dens=.7).box((s * (w + .05), -.045, h), (.055, .055, h + .06), bevel=.012).xf(B)
    g.new(WOOD, dens=.7).box((0, -.05, h * 2 + .06), (w + .15, .065, .06), bevel=.012).xf(B); g.new(METAL).ell((w * .55, -.08, h * .95), .035, 6, 5).xf(B)
    for q in (.5, 1.5):
        g.new(METAL, dens=.6).box((-w * .2, -.065, h * q), (w * .7, .010, .025), bevel=.004).xf(B)


def house(g):
    w, d, h = g.u(2.1, 2.4), 1.8, 1.45; g.box(STONE if False else dict(g.T[STONE], k='block'), (0, 0, .17), (w / 2 + .05, d / 2 + .05, .24), bev=.04, dens=.6); g.box(PLAS, (0, 0, .38 + h / 2), (w / 2, d / 2, h / 2), bev=.02, dens=.62)
    for x in (-1, 1):
        for y in (-1, 1):
            g.box(WOOD, (x * w / 2, y * d / 2, .38 + h / 2), (.075, .075, h / 2), stroke=16)
    for y in (-1, 1):
        g.box(WOOD, (0, y * d / 2, .38 + h), (w / 2 + .09, .075, .075), stroke=16); g.box(WOOD, (0, y * d / 2, .38 + h * .52), (w / 2, .055, .055), stroke=16)
    g.box(WOOD, (-.02, -d / 2, .38 + h * .5), (.055, .055, h / 2), stroke=16)
    for x in (-1, 1):
        g.box(WOOD, (x * w / 2, 0, .38 + h), (.06, d / 2, .065)); g.box(WOOD, (x * w / 2, 0, .38 + h * .5), (.05, .05, h / 2)); g.new(PLAS, dens=.6).prism([(-d / 2, 0), (d / 2, 0), (0, .92)], .06, origin=(x * (w / 2 - .03), 0, .38 + h), X=(0, 1, 0), Y=(0, 0, 1), bevel=.005); g.box(WOOD, (x * (w / 2 + .01), 0, .38 + h + .45), (.045, .05, .46)); window(g, x * (w / 2 + .01), 0, .38 + h * .50 + .28, .20, .20, False, x * 90)
    door(g, -w * .25, -d / 2 - .01, .24, .24, .50); window(g, w * .25, -d / 2 - .01, 1.02, .21, .21); roof(g, (0, 0, .38 + h + .02), w, d, .95, .24); g.box(BRICK, (w * .28, .34, 2.55), (.17, .17, .55), dens=.7); g.box(dict(g.T[STONE], k='block'), (w * .28, .34, 3.12), (.22, .22, .06)); g.box(WOOD, (w * .25, -d / 2 - .13, .73), (.30, .08, .06)); g.clump((w * .25, -d / 2 - .14, .82), .13, LEAF, nu=7, nv=5, cards=5, card=.14, squash=.6)


def windmill(g):
    st = dict(g.T[STONE], k='block'); f = lambda a, v: 1 / np.maximum(np.cos((a + math.pi / 8) % (math.pi / 4) - math.pi / 8), .9) * .97; g.lathe(st, (0, 0, -.1), [(1.42, 0), (1.34, .55), (1.30, .62)], 16, dens=.45, fn=f); g.lathe(PLAS, (0, 0, .5), [(1.26, 0), (1.10, 1.3), (.92, 2.9), (.90, 3.05)], 16, dens=.42, fn=f)
    for z, r in ((1.75, 1.13), (3.42, .96)):
        g.lathe(WOOD, (0, 0, z), [(r - .06, 0), (r + .05, .03), (r + .05, .13), (r - .06, .16)], 16, dens=.6, fn=f)
    g.lathe(ROOF, (0, 0, 3.52), [(.6, -.02), (1.22, -.08), (1.02, .30), (.66, .86), (.26, 1.30), (.001, 1.55)], 14, dens=.5, course=(.085, .075)); door(g, 0, -1.29, 0, .32, .62); window(g, 0, -1.05, 2.45, .20, .24, False); g.tube(WOOD, [(0, -.5, 3.62), (0, -1.45, 3.70)], [.12, .10], nu=8, nv=2); g.lathe(METAL, (0, -1.42, 3.70), [(.001, -.02), (.17, 0), (.17, .10), (.001, .20)], 8, rot=(90, 0, 0)); 
    C = (0, -1.40, 3.70); B = M(*C, 0, 12, 0); a = [g.new(WOOD, dens=.55, stroke=14).box((0, 0, 1.0), (.045, .040, 1.0), bevel=.012), g.new(CLOTH, dens=.5, solid=.012, trim=[dict(w=.02, sides='uv', m=g.T[WOOD])]).surface(lambda U, V: np.stack([.06 + U * .44, -.03 - .07 * np.sin(U * math.pi) * np.sin(V * math.pi), .42 + V * 1.52], -1), 3, 5)]
    a += [g.new(WOOD, dens=.5).box((.27, .01, z), (.27, .022, .022), bevel=.006) for z in (.40, .92, 1.44, 1.96)] + [g.new(WOOD, dens=.5).box((.52, .01, 1.18), (.022, .022, .80), bevel=.006)]
    for p in a:
        p.xf(B); p.copies = [B @ M(0, 0, 0, 0, i * 90, 0) @ B.inverted() for i in (1, 2, 3)]


def block(g, c, h, bev=.035, rot=(0, 0, 0), m=None, **o):
    e = dict(top=(g.snow, 1.0)) if g.snow else {}; return g.box(m or STONE, c, h, rot, bev, **{'dens': .7, **e, **o})


def wall(g, w, h, d=.5, broken=False, m=BRICK, bumps=True, dens=.52):
    n = max(2, round(w / .8)); q = w / n
    for i in range(n):
        x = (i + .5) * q - w / 2; hh = h * (g.u(.35, 1.0) if broken else 1); g.box(m, (x, 0, hh / 2), (q / 2 + .004, d / 2, hh / 2), bev=.03 if broken else .012, dens=dens)
        if broken:
            block(g, (x + g.u(-.1, .1), 0, hh + .03), (q * g.u(.28, .42), d * .52, .07), rot=(g.u(-5, 5), g.u(-6, 6), g.u(-6, 6)))
        elif bumps and i % 2 == 0:
            g.box(m, (x, 0, h + .19), (q * .40, d / 2 + .02, .19), dens=dens); block(g, (x, 0, h + .40), (q * .46, d / 2 + .06, .045))


def wallbroken(g):
    wall(g, 2.0, 1.0, broken=True); block(g, (0, 0, .08), (1.06, .34, .13)); g.rock((.72, -.48, 0), .26, nu=8, nv=5); g.rock((-.5, -.44, 0), .18, nu=7, nv=5); g.blades(LEAF, 7, .5, .15, .3)


def castlewall(g):
    wall(g, 3.6, 2.9, .56); block(g, (0, 0, .16), (1.86, .40, .20), m=dict(g.T[STONE], k='block'))
    for x in (-1.45, 1.45):
        g.box(BRICK, (x, -.34, 1.15), (.24, .16, 1.15), taper=(1, .55), dens=.5); block(g, (x, -.36, 2.30), (.29, .16, .06))
    block(g, (0, -.05, 2.82), (1.84, .34, .07)); g.banner(0, -.33, 2.60, .95, 1.55)


def pillar(g, h=None):
    h = h or g.u(2.0, 3.2); block(g, (0, 0, .10), (.50, .50, .14)); block(g, (0, 0, .28), (.42, .42, .07)); br = g.name.endswith('1'); fl = lambda a, v: 1 - .055 * np.clip(np.cos(a * 10), 0, 1) ** 2; g.lathe(STONE, (0, 0, .34), [(.39, 0), (.36, .06), (.31, .12), (.30, h * .5), (.28, h * .96), (.33, h)] + ([] if not br else [(.20, h + .06), (.001, h + .10)]), 14, fn=fl, dens=.62, **(dict(top=(g.snow, 1)) if g.snow else {}))
    if not br:
        block(g, (0, 0, .34 + h + .07), (.42, .42, .09)); block(g, (0, 0, .34 + h + .20), (.50, .50, .06))
    else:
        g.rock((.62, -.30, 0), .24, nu=8, nv=5); g.lathe(STONE, (-.62, -.20, .27), [(.001, -.3), (.27, -.29), (.27, .28), (.001, .3)], 12, fn=fl, rot=(90, 0, 35), dens=.6)


def pillarlow(g):
    block(g, (0, 0, .10), (.44, .44, .14)); h = g.u(.30, .55); g.lathe(STONE, (0, 0, .22), [(.32, 0), (.28, .06), (.27, h), (.16, h + .07), (.001, h + .03)], 12, fn=lambda a, v: 1 - .055 * np.clip(np.cos(a * 10), 0, 1) ** 2); g.rock((.5, -.2, 0), .15, nu=7, nv=5)


def voussoir(g, r, z, d, n, skip=(), pt=1.0, w=.17, m=STONE):
    """쐐기돌을 돌려 쌓은 뾰족 아치."""
    for i in range(n):
        if i in skip:
            continue
        t = (i + .5) / n * math.pi; x = math.cos(t) * r; zz = z + math.sin(t) ** .85 * r * pt; dx, dz = -math.sin(t), math.cos(t) * pt; block(g, (x, 0, zz), (r * math.pi / n * .54 * (1 + .25 * (pt - 1)), d, w), rot=(0, -math.degrees(math.atan2(dz, dx)), 0), m=m)


def arch(g):
    for s in (-1, 1):
        block(g, (s * 1.18, 0, .12), (.42, .42, .16)); g.box(dict(g.T[STONE], k='block'), (s * 1.18, 0, 1.15), (.30, .30, .98), dens=.6); block(g, (s * 1.18, 0, 2.18), (.38, .38, .08))
    voussoir(g, 1.18, 2.28, .27, 11, (3, 4) if g.name.endswith('1') else (), 1.15); g.rock((.3, -.55, 0), .24, nu=8, nv=5); g.clump((-1.2, -.18, 2.36), .34, LEAF, nu=8, nv=5, cards=9, squash=.55); L = g._card[LEAF]
    for i in range(14):
        L.copies.append(M(-1.18 + g.u(-.30, .30), -.31, g.u(.7, 2.2), 180 + g.u(-10, 14), 0, g.u(-30, 30), g.u(.6, .9)))


def abbeywall(g):
    b = dict(g.T[STONE], k='block'); wall(g, 3.4, 1.05, .52, bumps=False, m=BRICK); block(g, (0, 0, .14), (1.80, .40, .20)); block(g, (0, 0, 1.08), (1.25, .33, .06))
    for s, h in ((-1, g.u(3.4, 3.9)), (1, g.u(2.5, 3.2))):
        g.box(BRICK, (s * 1.42, 0, h / 2), (.31, .27, h / 2), dens=.5); g.box(b, (s * 1.42, -.32, h * .36), (.22, .18, h * .36), taper=(1, .6), dens=.5); block(g, (s * 1.42, 0, h + .03), (.38, .34, .08), rot=(0, g.u(-5, 5), 0)); g.lathe(STONE, (s * 1.42, 0, h + .08), [(.26, 0), (.12, .32), (.001, .62)], 4, hard=30) if s < 0 else None
    voussoir(g, .98, 2.05, .24, 11, (0, 1) if g.name.endswith('1') else (), 1.30, .15); gl = dict(k='glass', c=g.T[GEM]['c'], c2=g.T[GEM].get('c2') or '#5a8ad8')
    g.new(gl, dens=.9, solid=.03, glow=.25, pane=13).surface(lambda U, V: (lambda t, x: np.stack([x * (1 - .0 * V), .02 + 0 * U, 1.12 + V * (0.55 + .5 * np.sqrt(np.clip(1 - (x / .9) ** 2, 0, 1)) + .20 * np.abs(np.sin(U * 11)))], -1))(0, (U - .5) * 1.72), 9, 3)
    for x in (-.30, .30):
        g.box(STONE, (x, -.01, 2.0), (.045, .07, .95), dens=.6)
    g.clump((1.42, -.10, 2.7), .36, LEAF, nu=8, nv=5, cards=8, squash=.5); L = g._card[LEAF]
    for i in range(26):
        L.copies.append(M(g.u(1.12, 1.70) if i % 2 else g.u(-1.7, .8), -.30, g.u(.5, 2.5) if i % 2 else g.u(.2, 1.0), 180 + g.u(-14, 10), 0, g.u(-35, 35), g.u(.6, 1.0)))


def grave(g):
    k = int(g.name[-1]) if g.name[-1].isdigit() else 0; t = (g.u(-6, 6), g.u(-6, 6), g.u(-8, 8)); block(g, (0, 0, .04), (.36, .20, .10))
    if k == 0:
        def ov(px, col):
            x, z = px.P[:, 0] / K - g.off[0] / K, px.P[:, 2] / K; ln = np.min([np.abs(z - q) for q in (.36, .44, .28)], 0); on = (px.N[:, 1] < -.6) * (((1 - smooth(.006, .012, ln)) * (np.abs(x) < .15)) + (1 - smooth(.008, .016, np.abs(np.hypot(x, z - .62) - .085)))); return paint.mix(col, col * .45, np.clip(on, 0, 1))
        P = [(-.27, 0), (.27, 0), (.27, .52)] + [(math.cos(a) * .27, .52 + math.sin(a) * .27) for a in np.linspace(0, math.pi, 7)[1:-1]] + [(-.27, .52)]; g.new(STONE, dens=.9, over=ov).prism(P, .15, bevel=.025).xf(M(0, 0, .06, *t))
    elif k == 1:
        g.new(STONE, dens=.8).box((0, 0, .46), (.17, .17, .46), bevel=.025, taper=(.72, .72)).xf(M(0, 0, 0, *t)); g.lathe(STONE, (0, 0, .90), [(.19, 0), (.19, .06), (.001, .28)], 4, hard=30, rot=(0, 0, 45)).xf(M(0, 0, 0, *t)); g.candle(.28, -.22, .05, .14)
    else:
        g.new(STONE, dens=.8).box((0, 0, .26), (.28, .09, .30), bevel=.03).xf(M(0, 0, 0, t[0] - 9, 0, t[2])); g.new(STONE, dens=.8).box((.12, -.40, .06), (.22, .16, .07), bevel=.03).xf(M(0, 0, 0, 0, 6, 25)); g.blades(LEAF, 5, .3, .15, .3)


def statue(g):
    """등불을 받쳐 든 수도자 석상."""
    block(g, (0, 0, .16), (.55, .55, .20)); block(g, (0, 0, .42), (.44, .44, .10)); z0 = .52; f = lambda a, v: 1 + .055 * np.sin(a * 11 + v * 2) * (1 - v) ** .6; g.lathe(STONE, (0, 0, z0), [(.40, 0), (.33, .30), (.26, .75), (.27, 1.00), (.12, 1.20)], 16, fn=f, sc=(1, .82), nv=8); g.new(STONE, dens=1).ell((0, .01, z0 + 1.36), (.20, .21, .24), 12, 9, deform=lambda p: p * (1 + .10 * np.clip(p[..., 2], 0, 1))[..., None]); g.new(dict(k='flat', c='#3a4038')).ell((0, -.10, z0 + 1.32), (.125, .12, .16), 10, 7)
    for s in (-1, 1):
        g.tube(STONE, [(s * .24, 0, z0 + 1.06), (s * .34, -.14, z0 + .82), (s * .10, -.36, z0 + .86)], [.10, .11, .075], nu=8, nv=4)
    g.box(METAL, (0, -.42, z0 + .92), (.09, .09, .018)); g.flame((0, -.42, z0 + .95), .26); g.box(METAL, (0, -.42, z0 + 1.20), (.10, .10, .018)); q = g.box(METAL, (.08, -.50, z0 + 1.06), (.010, .010, .13)); q.copies = [M(-.16, 0, 0), M(0, .16, 0), M(-.16, .16, 0)]; g.clump((-.40, -.30, .10), .20, LEAF, nu=7, nv=5, cards=6, squash=.5)


def mushrooms(g):
    cp = dict(k='cap', c=g.T[CLOTH]['c'], c2='#f4e8d0')
    for x, y, h in ((0, .04, .38), (.24, -.08, .24), (-.22, -.06, .20), (.06, -.24, .14)):
        h *= g.u(.9, 1.15); g.tube(PLAS, [(x, y, -.02), (x + .02, y, h * .5), (x, y, h)], [h * .20, h * .13, h * .14], nu=7, nv=3, cap0=False); g.lathe(cp, (x, y, h * .82), [(h * .16, .06 * h), (h * .54, 0), (h * .56, h * .08), (h * .40, h * .30), (.001, h * .44)], 11, spots=9, dens=1.1)


# ── 밀랍 ─────────────────────────────────────────
def puddle(g, R, h=.06, m=WAX):
    q = g.u(0, 6); g.lathe(m, (0, 0, -.02), [(R * 1.0, 0), (R * .96, h * .7), (R * .75, h), (.001, h * 1.05)], 14, fn=lambda a, v: 1 + .14 * np.sin(a * 3 + q) + .07 * np.sin(a * 7), dens=.7)


def candles(g):
    puddle(g, .48)
    for i, (x, y, r, h) in enumerate(((0, .02, .115, .62), (.24, -.10, .085, .36), (-.22, -.08, .10, .46), (.08, -.28, .075, .22), (-.10, .26, .09, .30))):
        g.candle(x, y, r, h * g.u(.85, 1.15))


def candlesmall(g):
    puddle(g, .16, .04); g.candle(0, 0, .06, g.u(.14, .22))


def candlegiant(g):
    h = g.u(2.8, 3.5); puddle(g, 1.15, .12); g.candle(0, 0, .52, h); g.candle(.92, -.34, .30, 1.45); g.candle(-.78, -.40, .22, .80)
    for i in range(9):
        a = i * 40 + g.u(-12, 12); z = g.u(h * .35, h * .82); x, y = math.sin(rad(a)), -math.cos(rad(a)); g.tube(WAX, [(x * .49, y * .49, z + .55), (x * .55, y * .55, z + .2), (x * .57, y * .57, z)], [.05, .075, .10], nu=6, nv=3, round1=.09, dens=.7)


def waxmite(g):
    for x, y, h, k in ((0, 0, g.u(1.2, 1.8), 1), (.55, -.20, .75, .62), (-.48, -.12, .52, .55)):
        q = g.u(0, 6); g.lathe(WAX, (x, y, -.05), [(.70 * k, 0), (.44 * k, .10), (.30 * k, h * .35), (.20 * k, h * .62), (.11 * k, h * .86), (.001, h)], 11, fn=lambda a, v, q=q: 1 + .15 * np.sin(a * 5 + q) * (1 - v) + .08 * np.sin(v * 17), dens=.7)


def bannerpole(g):
    block(g, (0, 0, .08), (.26, .26, .12)); g.tube(WOOD, [(0, 0, .1), (0, 0, 2.95)], [.050, .042], nu=7, nv=2, dens=.7); g.tube(WOOD, [(-.52, -.05, 2.68), (.52, -.05, 2.68)], [.035, .035], nu=6, nv=1); g.new(METAL).ell((0, 0, 3.02), (.085, .085, .11), 8, 6)
    for x in (-.53, .53):
        g.new(METAL).ell((x, -.05, 2.68), .055, 6, 5)
    g.banner(0, -.07, 2.66, .86, 1.45, tail=.30)


def armorstand(g):
    block(g, (0, 0, .06), (.34, .34, .09), m=WOOD); g.tube(WOOD, [(0, 0, .1), (0, 0, .85)], [.05, .05], nu=6, nv=1); g.lathe(METAL, (0, 0, .62), [(.22, 0), (.19, .10), (.25, .34), (.30, .52), (.24, .62), (.12, .68)], 14, sc=(1, .76), trim=[dict(w=.012, sides='01')]); g.new(CLOTH, solid=.01, trim=[dict(w=.012, sides='0')]).surface(lambda U, V: (lambda a, r: np.stack([np.sin(a) * r, -np.cos(a) * r * .8, .38 + .28 * V], -1))(TAU * U, .32 - .10 * V), 14, 2, closed=True)
    g.lathe(METAL, (0, 0, 1.30), [(.13, -.02), (.18, .04), (.19, .18), (.15, .30), (.001, .38)], 12, sc=(1, 1.08)); g.new(dict(k='flat', c='#1a1420')).box((0, -.185, 1.45), (.12, .02, .016), bevel=.004); g.tube(CLOTH, [(0, .04, 1.66), (0, .16, 1.86), (0, .34, 1.74), (0, .40, 1.50)], [.03, .07, .07, .01], nu=7, nv=5)
    for s in (-1, 1):
        g.new(METAL, trim=[dict(w=.012, sides='01')]).ell((s * .33, 0, 1.18), (.15, .15, .13), 10, 7)


# ── 항구 ─────────────────────────────────────────
def post(g):
    h = g.u(.85, 1.2); g.tube(WOOD, [(0, 0, -.6), (.02, 0, h * .4), (0, 0, h)], [.17, .155, .15], nu=9, nv=4, round1=.05, sect=lambda th, v: 1 + .05 * np.sin(th * 4 + v * 3))
    for i in range(3):
        g.tube(LTHR, [(math.sin(t) * .175, -math.cos(t) * .175, h * .52 + i * .065 + .02 * math.sin(t * 2)) for t in np.linspace(0, TAU, 9)], [.032] * 9, nu=5, nv=8, cap0=False, cap1=False, back=(0, 0, 1))
    g.tube(LTHR, [(.15, -.10, h * .5), (.26, -.16, .22), (.40, -.24, .03), (.62, -.16, .02)], [.030] * 4, nu=5, nv=6)


def net(g):
    for x in (-.72, .72):
        g.box(WOOD, (x, 0, .60), (.050, .050, .66), (0, g.u(-3, 3), 0))
    g.box(WOOD, (0, 0, 1.20), (.84, .04, .04))
    def ov(px, col):
        a, b = px.U / .075, px.V / .075; d = np.minimum(np.abs((a + b) % 1 - .5), np.abs((a - b) % 1 - .5)); return paint.mix(col * .34, col * 1.15, 1 - smooth(.09, .15, d))
    g.new(LTHR, solid=.012, over=ov).surface(lambda U, V: np.stack([(U - .5) * 1.36, -.06 - .10 * np.sin(U * math.pi) * (1 - V) - .03 * np.sin(U * 13), .16 + V * 1.0 + .10 * np.cos(U * TAU) * (1 - V)], -1), 8, 4)
    for x in (-.5, -.1, .35):
        g.new(CLOTH).ell((x, -.13, .20 + .06 * math.sin(x * 9)), .075, 8, 6)
    g.tube(METAL, [(.45, -.14, .75), (.52, -.17, .62), (.58, -.17, .44)], [(.02, .01), (.075, .03), (.01, .01)], nu=7, nv=5)


def anchorprop(g):
    B = M(0, 0, .02, 8, 14, 0); g.tube(METAL, [(0, 0, .02), (0, 0, 1.15)], [.075, .060], nu=7, nv=2).xf(B); g.tube(METAL, [(-.58, 0, .52), (-.46, 0, .20), (0, 0, .03), (.46, 0, .20), (.58, 0, .52)], [.025, .075, .10, .075, .025], nu=7, nv=8).xf(B); g.tube(WOOD, [(-.36, 0, 1.0), (.36, 0, 1.0)], [.05, .05], nu=6, nv=1).xf(B); g.tube(METAL, [(math.sin(t) * .13, 0, 1.28 - math.cos(t) * .13) for t in np.linspace(0, TAU, 9)], [.030] * 9, nu=5, nv=8, cap0=False, cap1=False, back=(0, 1, 0)).xf(B)
    for s in (-1, 1):
        g.new(METAL).prism([(0, 0), (.20, .02), (.06, .22)], .05, origin=(s * .50, 0, .42), X=(s, 0, 0), bevel=.010).xf(B)
    for i in range(6):
        q = i * .20; g.tube(METAL, [(math.sin(t) * .035 + .16 + q, -.05 + (math.cos(t) * .07 if i % 2 else 0), .06 + (0 if i % 2 else math.cos(t) * .045)) for t in np.linspace(0, TAU, 7)], [.016] * 7, nu=4, nv=6, cap0=False, cap1=False, dens=.6)


def boat(g):
    def hull(U, V):
        y = (V - .5) * 2.8; e = np.abs(V * 2 - 1); w = .66 * np.sqrt(np.clip(1 - e ** 2.6, 0, 1)) + .02; a = (U - .5) * math.pi; return np.stack([np.sin(a) * w, y * (1 + .05 * np.abs(np.sin(a))), .58 - np.cos(a) * .58 * (.35 + w * .95) + e ** 3 * .32], -1)
    g.new(WOOD, solid=.06, dens=.7, detail=lambda u, v, co: .010 * ((u * 9) % 1), stroke=14).surface(hull, 12, 9, flip=True); 
    for y in (-.62, .10, .72):
        g.box(WOOD, (0, y, .46), (.58 * math.sqrt(1 - (abs(y) / 1.4) ** 2.6), .11, .028))
    for s in (-1, 1):
        g.tube(WOOD, [(s * .10, -.9, .55), (s * .55, .1, .66), (s * .98, .9, .52)], [.026, .024, .022], nu=5, nv=3); g.new(WOOD).box((s * 1.04, 1.02, .50), (.07, .19, .014), bevel=.006)
    g.new(CLOTH, dens=.8).ell((.05, .42, .50), (.34, .24, .16), 9, 6)


def mast(g):
    g.tube(WOOD, [(0, 0, -1), (0, 0, 2), (0, 0, 4.6)], [.18, .145, .09], nu=8, nv=4, dens=.6)
    for z, w in ((1.95, 1.45), (3.25, 1.05)):
        g.tube(WOOD, [(-w, -.08, z + 1.05), (w, -.08, z + 1.05)], [.055, .055], nu=6, nv=1, dens=.6); g.new(CLOTH, solid=.018, dens=.55, trim=[dict(w=.022, sides='uv')]).surface(lambda U, V, z=z, w=w: np.stack([(U - .5) * w * 1.86 * (1 - .10 * (1 - V)), -.10 - .36 * np.sin(U * math.pi) * np.sin(V * math.pi * .9 + .15), z + V * 1.0 - .08 * np.sin(U * math.pi) * (1 - V)], -1), 8, 5)
    g.lathe(WOOD, (0, 0, 4.18), [(.12, 0), (.26, .05), (.30, .32), (.27, .32), (.001, .1)], 9, dens=.7); g.new(CLOTH, solid=.01).surface(lambda U, V: np.stack([.02 + U * .55, .04 * np.sin(U * 7), 4.62 + (V - .5) * .30 * (1 - U)], -1), 5, 2)
    for s in (-1, 1):
        g.tube(LTHR, [(s * .10, 0, 4.0), (s * .9, .25, 1.2), (s * 1.4, .35, -.2)], [.016] * 3, nu=4, nv=2, dens=.4)


def lighthouse(g):
    for a in range(0, 360, 60):
        g.rock((math.sin(rad(a)) * 1.05, -math.cos(rad(a)) * 1.05, -.2), .78, nu=8, nv=6, dens=.6)
    st = lambda px, c: paint.mix(c, paint.tone(paint.hexc(g.T[CLOTH].get('c2') or '#3a78a8'), px.light(), lift=.46), smooth(.47, .5, np.abs((px.v * 2.0 + px.u * 1.0 * 0 + .1) % 1 - .5) * 2)); g.lathe(PLAS, (0, 0, .1), [(1.12, 0), (.95, 1.0), (.82, 2.2), (.74, 3.5)], 16, nv=6, dens=.5, over=st); block(g, (0, 0, .20), (.0001 + 1.0, 1.0, .10), dens=.5) if False else None; g.lathe(STONE, (0, 0, 3.55), [(.70, 0), (.98, .08), (.98, .18), (.60, .20)], 16, dens=.6); q = g.box(METAL, (0, -.92, 3.92), (.018, .018, .20)); q.copies = [M(0, 0, 0, 0, 0, i * 30) for i in range(1, 12)]; g.lathe(METAL, (0, 0, 4.10), [(.905, 0), (.935, .015), (.905, .04)], 16, dens=.5)
    g.lathe(GLOW, (0, 0, 3.72), [(.44, 0), (.46, .1), (.46, .62), (.42, .70)], 10, glow=1, dens=.5); q = g.box(METAL, (0, -.47, 4.08), (.03, .03, .38)); q.copies = [M(0, 0, 0, 0, 0, i * 60) for i in range(1, 6)]; g.lathe(ROOF, (0, 0, 4.42), [(.40, .02), (.72, -.03), (.50, .32), (.16, .66), (.001, .84)], 12, dens=.6); g.new(METAL).ell((0, 0, 5.30), .075, 7, 6); door(g, 0, -1.08, .1, .26, .55); window(g, 0, -.84, 2.4, .13, .18, False)


def shell(g):
    g.lathe(PLAS, (0, 0, .03), [(.001, 0), (.10, .015), (.075, .05), (.001, .09)], 9, fn=lambda a, v: 1 + .12 * np.cos(a * 9), rot=(18, 0, 20))


# ── 갱도 ─────────────────────────────────────────
def minecart(g):
    q = g.box(METAL, (0, -.36, .05), (1.25, .035, .035), dens=.6); q.copies = [M(0, .72, 0)]; q = g.box(WOOD, (-.95, 0, 0), (.10, .56, .04)); q.copies = [M(x, 0, 0) for x in (.63, 1.27, 1.9)]
    for s in (-1, 1):
        for x in (-.34, .34):
            g.lathe(METAL, (x, s * .34, .20), [(.001, -.05), (.17, -.045), (.17, .02), (.13, .05), (.001, .05)], 10, rot=(90, 0, 0), dens=.7)
    o = dict(k='wood', c=g.T[WOOD]['c'], c2=g.T[WOOD].get('c2')); h = .29; g.new(METAL, dens=.8).box((0, 0, .32), (.50, .34, .05), bevel=.015)
    for rz, l, d in ((0, .60, .40), (90, .40, .60), (180, .60, .40), (270, .40, .60)):
        B = M(0, 0, .34, 0, 0, rz); p = g.new(WOOD, dens=.8, stroke=16).box((0, 0, 0), (l, .035, h), bevel=.012); p.xf(B @ M(0, -d + .02, h, 9, 0, 0)); g.new(METAL, dens=.7).box((0, 0, 0), (l + .07, .05, .045), bevel=.012).xf(B @ M(0, -d - .035, h * 1.94, 0, 0, 0)); g.new(METAL, dens=.7).box((0, 0, 0), (.045, .05, h), bevel=.012).xf(B @ M(l, -d + .01, h, 9, 0, 0))
    for i in range(7):
        a = i * 51; g.rock((math.sin(rad(a)) * (.0 if i == 0 else .30), -math.cos(rad(a)) * (0 if i == 0 else .18), .84), g.u(.16, .22), nu=6, nv=5, n=9)
    shards(g, GEM, 3, .2, .42, .12, r=.08, nu=5); [p.xf(M(.05, -.05, .98)) for p in g.parts[-3:]]


def anvil(g):
    g.lathe(BARK, (0, 0, -.02), [(.36, 0), (.33, .12), (.32, .42)], 11, fn=lambda a, v: 1 + .04 * np.sin(a * 5)); g.lathe(WOOD, (0, 0, .39), [(.32, 0), (.30, .02), (.001, .022)], 11); I = dict(g.T[METAL]); g.box(I, (0, 0, .50), (.24, .19, .08), taper=(.8, .75)); g.box(I, (0, 0, .62), (.15, .12, .07)); g.box(I, (0, 0, .77), (.36, .17, .09), bev=.03); g.tube(I, [(.30, 0, .78), (.50, 0, .79), (.78, 0, .82)], [(.15, .085), (.10, .07), .005], nu=8, nv=4); g.tube(WOOD, [(-.32, -.10, .89), (.16, -.02, .90)], [.024, .022], nu=5, nv=1); g.box(I, (.20, -.01, .92), (.06, .12, .06), (0, 0, 10))


def support(g):
    for x in (-1.08, 1.08):
        g.box(WOOD, (x, 0, 1.32), (.15, .15, 1.40), (0, -x * 2, g.u(-4, 4)), stroke=12, dens=.7); block(g, (x, 0, .03), (.24, .24, .10)); g.lathe(METAL, (x * .985, 0, 2.30), [(.19, 0), (.20, .02), (.20, .10), (.19, .12)], 4, hard=30, rot=(0, 0, 45))
    g.box(WOOD, (0, 0, 2.78), (1.45, .17, .16), (0, 1.2, 0), stroke=12, dens=.7)
    for s in (-1, 1):
        g.box(WOOD, (s * .78, 0, 2.38), (.44, .075, .075), (0, s * 45, 0), stroke=14)
    g.tube(METAL, [(.36, -.04, 2.62), (.36, -.04, 2.28)], [.014, .014], nu=4, nv=1); g.box(METAL, (.36, -.04, 2.24), (.10, .10, .02)); g.flame((.36, -.04, 1.97), .24); g.box(METAL, (.36, -.04, 1.95), (.10, .10, .02)); q = g.box(METAL, (.44, -.12, 2.09), (.011, .011, .14)); q.copies = [M(-.16, 0, 0), M(0, .16, 0), M(-.16, .16, 0)]


def forge(g):
    b = dict(g.T[STONE], k='block'); g.box(b, (0, .05, .16), (1.18, .86, .20), dens=.5)
    for s in (-1, 1):
        g.box(BRICK, (s * .82, 0, .72), (.28, .72, .56), dens=.55)
    g.box(BRICK, (0, .42, .72), (.60, .30, .56), dens=.55); g.box(b, (0, 0, 1.36), (1.18, .80, .10), dens=.5); g.new(dict(k='lava', c='#ff9a30', c2='#fff0b0', c3='#e04a10'), dens=.8, glow=1).ell((0, -.18, .40), (.54, .42, .20), 10, 6)
    for i in range(5):
        g.flame((-.34 + i * .17, -.20 + .06 * (i % 2), .50), g.u(.34, .55))
    g.lathe(BRICK, (0, .10, 1.44), [(.86, 0), (.52, .62), (.38, .90), (.36, 2.10), (.46, 2.16), (.46, 2.32), (.30, 2.32), (.001, 2.1)], 4, hard=30, rot=(0, 0, 45), dens=.5); g.box(METAL, (0, -.80, 1.16), (.66, .05, .08), trim=None)
    for x in (-.5, .5):
        g.new(METAL).ell((x, -.86, 1.16), .045, 6, 5)
    g.tube(LTHR, [(-1.15, -.30, .72), (-1.46, -.34, .74), (-1.80, -.36, .80)], [(.10, .10), (.20, .30), (.16, .26)], nu=9, nv=6, sect=lambda th, v: 1 + .10 * np.sin(v * 34)); g.box(WOOD, (-1.52, -.34, .22), (.10, .24, .24))


def watchtower(g):
    for x in (-1, 1):
        for y in (-1, 1):
            g.tube(WOOD, [(x * .92, y * .92, -.2), (x * .76, y * .76, 3.0)], [.115, .095], nu=6, nv=2, dens=.6)
    for z, k in ((.9, .87), (2.0, .81)):
        q = g.box(WOOD, (0, -k, z), (k, .045, .06), dens=.6); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]
    q = g.box(WOOD, (0, -.86, 1.45), (.98, .035, .05), (0, 35, 0), dens=.6); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]; g.planks((0, 0, 3.0), 2.1, 2.1, 6, .08); q = g.box(WOOD, (0, -1.0, 3.50), (1.05, .04, .05), dens=.6); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]; q = g.box(WOOD, (0, -1.0, 3.26), (1.0, .025, .13), dens=.6); q.copies = [M(0, 0, 0, 0, 0, i * 90) for i in (1, 2, 3)]
    for x in (-1, 1):
        for y in (-1, 1):
            g.box(WOOD, (x * .98, y * .98, 3.75), (.065, .065, .78), dens=.6)
    f = lambda a, v: 1; g.lathe(ROOF, (0, 0, 4.48), [(1.0, .06), (1.72, -.10), (.95, .56), (.001, 1.30)], 4, hard=30, rot=(0, 0, 45), dens=.5, **(dict(top=(g.snow, .92)) if g.snow else {})); g.tube(WOOD, [(0, 0, 5.7), (0, 0, 6.3)], [.03, .025], nu=5, nv=1); g.new(CLOTH, solid=.01).surface(lambda U, V: np.stack([.03 + U * .6, .05 * np.sin(U * 7), 6.05 + (V - .5) * .36 * (1 - U * .8)], -1), 5, 2)
    q = g.tube(WOOD, [(-.22, -1.0, 0), (-.22, -1.04, 3.0)], [.035, .035], nu=5, nv=1, dens=.5); q.copies = [M(.44, 0, 0)]; q = g.box(WOOD, (0, -1.03, .3), (.24, .025, .025), dens=.5); q.copies = [M(0, 0, z * .34) for z in range(1, 8)]


def campfire(g):
    for i in range(7):
        a = rad(i * 51.4); g.rock((math.sin(a) * .38, -math.cos(a) * .38, 0), g.u(.12, .16), nu=7, nv=5, top=('#8a8a90', 0))
    q = g.tube(BARK, [(0, -.32, .05), (0, -.02, .34)], [.055, .045], nu=6, nv=2); q.copies = [M(0, 0, 0, 0, 0, i * 72) for i in range(1, 5)]
    for i in range(4):
        g.flame((.10 * math.sin(i * 1.6), .10 * math.cos(i * 1.6), .12), (.66, .44, .50, .38)[i])


# ── 투기장과 금고 ─────────────────────────────────────────
def stand(g):
    b = dict(g.T[STONE], k='block')
    for i in range(4):
        h = .5 + i * .5; g.box(b if i % 2 == 0 else BRICK, (0, i * .72, h / 2), (1.75, .37, h / 2), dens=.42); g.box(WOOD, (0, i * .72 - .04, h + .025), (1.77, .38, .03), dens=.5)
    cols = [g.T[CLOTH]['c'], g.T[ROOF]['c'], g.T[LEAF]['c'], '#5a7ab8']; bods = []; sk = ['#f0c49a', '#c88a5c', '#8a5a3c']
    B = [g.new(dict(k='cloth', c=c), dens=.8).tube([(0, 0, 0), (0, 0, .22), (0, 0, .40)], [.19, .19, .09], nu=6, nv=2) for c in cols]; H = [g.new(dict(k='skin', c=c), dens=.8).ell((0, 0, .52), (.135, .13, .145), 7, 5) for c in sk]; Hr = [g.new(dict(k='hair', c=c), dens=.7).ell((0, .025, .565), (.15, .145, .135), 7, 4) for c in ('#5a3a24', '#d8a84a', '#2a2430')]; Ar = [g.new(dict(k='cloth', c=c), dens=.7).tube([(.15, 0, .32), (.24, -.03, .46), (.22, -.05, .66)], [.058, .05, .04], nu=4, nv=2) for c in cols]
    for p in B + H + Hr + Ar:
        p.first = True
    for row in range(4):
        for j in range(5):
            if g.u(0, 1) < .22:
                continue
            m = M(-1.4 + j * .70 + g.u(-.12, .12), row * .72 - .02, .5 + row * .5 + .05, 0, 0, g.u(-15, 15), g.u(.9, 1.12)); k = int(g.u(0, 3.99)); B[k].copies.append(m); H[int(g.u(0, 2.99))].copies.append(m); Hr[int(g.u(0, 2.99))].copies.append(m); Ar[k].copies.append(m)
            if g.u(0, 1) < .5:
                Ar[k].copies.append(m @ Matrix.Scale(-1, 4, (1, 0, 0)))


def goldpile(g):
    gold = dict(k='metal', c='#e8b030', c2='#fff0a0'); q = g.u(0, 6); g.lathe(gold, (0, 0, -.03), [(.88, 0), (.62, .16), (.32, .34), (.001, .46)], 14, fn=lambda a, v: 1 + .12 * np.sin(a * 3 + q) + .05 * np.sin(a * 8), dens=.8, detail=lambda u, v, co: .020 * (.5 - paint.cells(co * 26, 5)[0]))
    c = g.lathe(gold, (0, 0, 0), [(.001, 0), (.095, .002), (.095, .024), (.001, .026)], 9, hard=40, dens=1.3); c.first = True
    for i in range(26):
        a, d = g.u(0, TAU), g.u(.05, .95); c.copies.append(M(math.sin(a) * d, -math.cos(a) * d, max(0, .43 * (1 - d) ** .9) + .01, g.u(-32, 32), g.u(-32, 32), 0))
    for i, (x, y, z) in enumerate(((.25, -.30, .30), (-.34, -.18, .27), (.02, .22, .38))):
        shards(g, dict(k='crystal', c=('#e04a5a', '#4aa8e0', '#5ac878')[i], c2='#ffffff'), 1, .1, .18, 0, r=.07, nu=6); g.parts[-1].xf(M(x, y, z, g.u(-25, 25), g.u(-25, 25), 0))
    g.lathe(gold, (.52, -.34, .10), [(.10, 0), (.03, .04), (.03, .12), (.10, .18), (.13, .30), (.11, .30), (.001, .16)], 10, rot=(20, 24, 0))


# ── 공용: 관문, 투사체, 기술 돌기 ─────────────────────────────────────────
def gatepost(g):
    block(g, (0, 0, .08), (.46, .46, .16)); g.lathe(STONE, (0, 0, .2), [(.40, 0), (.34, .10), (.27, .22), (.25, 1.15), (.34, 1.30), (.38, 1.42), (.36, 1.48), (.001, 1.48)], 12, fn=lambda a, v: 1 - .05 * np.clip(np.cos(a * 8), 0, 1) ** 2); puddle(g, .34, .10); g.parts[-1].xf(M(0, 0, 1.68)); g.candle(0, 0, .16, .46, 1.70); g.candle(.18, -.12, .08, .24, 1.70); g.candle(-.17, -.13, .09, .18, 1.70)


def gatewax(g):
    """폭 2로 만들고 길 너비에 맞춰 늘린다. 가운데 봉인."""
    red = dict(k='wax', c='#b8302c', c2='#ffb8a0'); g.new(red, solid=.10, dens=.8).surface(lambda U, V: (lambda x, top: np.stack([x, -.07 * np.sin(U * 14) - (1 - V) ** 2 * .34 * (.7 + .3 * np.sin(U * 31)), V * top - .05], -1))((U - .5) * 2.06, 1.28 + .10 * np.sin(U * 9) + .22 * np.abs(np.sin(U * 21)) ** 2 - .12 * np.sin(U * math.pi)), 26, 7)
    for i in range(11):
        x = -.95 + i * .19 + g.u(-.05, .05); h = g.u(.25, .75); g.tube(red, [(x, -.06, 1.18), (x, -.10, h + .2), (x, -.12, h)], [.030, .038, .062], nu=6, nv=3, round1=.05, dens=.7)


def gateseal(g):
    seal(g, (0, 0, 0), .5, nu=52)


def seal(g, c, R, m=None, nu=22):
    """밀랍 봉인: 눌린 가장자리와 가운데 촛불 문양."""
    red = m or dict(k='wax', c='#c8362c', c2='#ffc0a8'); q = g.u(0, 6); B = M(*c, 90, 0, 0)
    def rel(u, v, co):
        P = (np.array(B.inverted()) @ np.c_[co, np.ones(len(co))].T).T[:, :3]; return 0 * u
    g.lathe(red, (0, 0, 0), [(R * .90, -.04), (R * 1.08, .01), (R * 1.04, .09), (R * .86, .115), (R * .78, .075), (.001, .075)], nu, fn=lambda a, v: 1 + (.035 * np.sin(a * 5 + q) + .03 * np.sin(a * 9 + 1)) * (v < .75), dens=1.4).xf(B); g.lathe(red, (0, 0, .07), [(R * .66, 0), (R * .64, .022), (R * .59, .022), (R * .57, 0)], nu - 2, dens=1).xf(B)
    P = [(0, -.30), (.13, -.20), (.17, -.04), (.10, .12), (.02, .30), (-.05, .14), (-.15, .02), (-.17, -.10), (-.11, -.23)]; g.new(red, dens=1.4).prism([(x * R * 1.4, y * R * 1.4) for x, y in P], .035, origin=(0, 0, .085), X=(1, 0, 0), Y=(0, 1, 0), bevel=.012).xf(B)
    for i in range(12):
        a = i / 12 * TAU; g.new(red, dens=.6).ell((math.cos(a) * R * .49, math.sin(a) * R * .49, .08), (.016, .016, .014), 5, 4).xf(B)


def arrow(g):
    """+Z 게임 앞(블렌더 -Y)으로 날아간다."""
    w = dict(k='wood', c='#8a6038', c2='#5a3a20'); s = dict(k='metal', c='#a8b4c4'); f = dict(k='feather', c='#e8e0d0', c2='#c84a3a'); g.tube(w, [(0, .42, 0), (0, -.32, 0)], [.020, .020], nu=5, nv=1, back=(0, 0, 1)); g.new(s, dens=1.4).prism([(-.075, 0), (.075, 0), (0, .26)], .035, origin=(0, -.30, 0), X=(1, 0, 0), Y=(0, -1, 0), bevel=.012)
    q = g.new(f, solid=.006, flen=.05, fwid=.03).surface(lambda U, V: np.stack([0 * U, .44 - V * .24 - U * .05, .012 + U * .085], -1), 2, 3); q.copies = [M(0, 0, 0, 0, a, 0) for a in (120, 240)]


def dagger(g):
    s = dict(k='metal', c='#b8c4d4'); o = dict(k='metal', c='#e0b050'); g.new(s, dens=1.4).prism([(-.055, 0), (.055, 0), (.075, .12), (0, .46), (-.075, .12)], .035, origin=(0, -.02, 0), X=(1, 0, 0), Y=(0, -1, 0), bevel=.014); g.box(o, (0, 0, 0), (.12, .028, .028)); g.tube(dict(k='leather', c='#6a3a28'), [(0, .02, 0), (0, .24, 0)], [.028, .030], nu=6, nv=1, back=(0, 0, 1)); g.new(o).ell((0, .27, 0), .042, 6, 5)


def spike(el):
    def f(g):
        if el == 'wood':
            v = dict(k='bark', c='#5a7a34', c2='#8ac04a'); t = dict(k='leaf', c='#7ac83a', c2='#e0ff90')
            for i in range(6):
                a = i / 6 * TAU; H = .8 + (i % 3) * .2; P = [(math.sin(a + q) * R, -math.cos(a + q) * R, h * H) for q, R, h in ((0, .68, -.2), (.5, .55, .42), (1.1, .32, .88), (1.9, .22, 1.2), (2.6, .30, 1.38))]; g.tube(v, P, [.17, .13, .09, .05, .002], nu=7, nv=7, dens=.7)
                for j in (1, 2, 3):
                    p = A(*P[j]); d = norm(p * [1, 1, 0] + A(0, 0, .2)); g.tube(dict(k='bone', c='#e8f0b0'), [p, p + d * .20], [.045, .002], nu=5, nv=2, dens=.6)
            L = g.blades(t, 8, .5, .4, .8, w=.10)
        else:
            m = dict(fire=dict(k='crystal', c='#ff6a1c', c2='#fff0a0'), water=dict(k='ice', c='#6ac4f4', c2='#ffffff'), light=dict(k='crystal', c='#ffd860', c2='#ffffff'), dark=dict(k='crystal', c='#8a4ad8', c2='#f0c0ff'))[el]
            for i in range(6):
                a = rad(i * 72 + 20); k = 0 if i == 0 else .46; H = 1.45 if i == 0 else g.u(.7, .95); r = .27 if i == 0 else .19; g.lathe(m, (math.sin(a) * k, -math.cos(a) * k, -.12), [(r * .85, 0), (r, H * .18), (r * .62, H * .66), (.001, H)], 6 if el != 'fire' else 7, hard=22, rot=(0 if i == 0 else 24 * math.cos(a), 0 if i == 0 else 24 * math.sin(a), g.u(0, 60)), facet=5, dens=.8, glow=.55 if el in ('light', 'dark') else None or (.7 if el == 'fire' else .12))
    return f


def chest(g):
    o = dict(k='metal', c='#d8a040', c2='#fff0b0'); g.box(WOOD, (0, 0, .24), (.46, .30, .24), stroke=14); q = lambda V: math.pi * (1 - V); g.new(WOOD, dens=.9, stroke=14).surface(lambda U, V: np.stack([(U - .5) * .92, -np.cos(V * math.pi) * .30, .48 + np.sin(V * math.pi) * .24], -1), 2, 8)
    for s in (-1, 1):
        g.new(WOOD).prism([(math.cos(t) * .295, math.sin(t) * .235) for t in np.linspace(0, math.pi, 9)], .03, origin=(s * .445, 0, .48), X=(0, 1, 0), Y=(0, 0, 1), bevel=.004)
    for x in (-.40, 0, .40):
        g.new(o, solid=.02, dens=.8).surface(lambda U, V, x=x: np.stack([x + (U - .5) * .10, -np.cos(V * math.pi) * .315, .48 + np.sin(V * math.pi) * .255], -1), 1, 8); g.box(o, (x, -.305, .24), (.05, .014, .24), bev=.006)
    g.box(o, (0, -.31, .48), (.48, .016, .035), bev=.006); g.box(o, (0, -.335, .44), (.085, .02, .10)); g.new(dict(k='flat', c='#2a1a14')).ell((0, -.355, .43), (.022, .012, .034), 6, 5)


def altar(g):
    """소환 제단: 계단, 촛대, 봉인을 찍는 받침."""
    st = dict(k='block', c='#8a8298', c2='#a89ab0'); gold = dict(k='metal', c='#d8a848', c2='#fff0b8'); s2 = dict(k='stone', c='#9a92a8')
    for R, z in ((1.9, .0), (1.55, .16), (1.2, .32)):
        g.lathe(s2, (0, 0, z), [(R, 0), (R, .13), (R - .05, .17), (.001, .17)], 8, hard=30, dens=.45, trim=None); g.lathe(gold, (0, 0, z + .10), [(R + .004, 0), (R + .018, .012), (R + .004, .03)], 8, hard=30, dens=.4)
    g.lathe(s2, (0, 0, .49), [(.46, 0), (.34, .10), (.27, .22), (.27, .50), (.36, .62), (.56, .70), (.58, .80), (.52, .82), (.001, .80)], 12, dens=.7); g.lathe(gold, (0, 0, .98), [(.28, 0), (.31, .02), (.28, .06)], 12, dens=.6); seal(g, (0, 0, 0), .40); [p.xf(M(0, 0, 1.29) @ M(0, 0, 0, -90, 0, 0)) for p in g.parts[-15:]]
    for i in range(6):
        a = rad(i * 60 + 30); g.candle(math.sin(a) * 1.36, -math.cos(a) * 1.36, .10 + .02 * (i % 2), .34 + .16 * (i % 3), .32 if False else .16)


def podium(g):
    s2 = dict(k='stone', c='#8f88a0'); gold = dict(k='metal', c='#d8a848', c2='#fff0b8'); g.lathe(s2, (0, 0, -.22), [(.92, 0), (.92, .10), (.84, .14), (.80, .20), (.80, .218), (.001, .22)], 20, dens=.7, hard=35); g.lathe(gold, (0, 0, -.10), [(.862, 0), (.885, .015), (.862, .035)], 20, dens=.6)


SETS = {
    'wheat': [('tree', 2), ('house', 1), ('windmill', 1), ('bush', 2), ('fence', 1), ('hay', 1), ('wheatclump', 2), ('cart', 1), ('barrel', 1), ('scarecrow', 1), ('tuft', 2), ('flower', 2), ('pebble', 1)],
    'abbey': [('tree', 2), ('pine', 1), ('abbeywall', 2), ('arch', 2), ('pillar', 2), ('pillarlow', 1), ('statue', 1), ('wallbroken', 2), ('grave', 3), ('bush', 1), ('rock', 2), ('mushrooms', 1), ('candles', 1), ('tuft', 2), ('flower', 1), ('pebble', 1)],
    'harbor': [('lighthouse', 1), ('house', 1), ('mast', 1), ('boat', 1), ('rock', 2), ('post', 2), ('crate', 1), ('barrel', 1), ('net', 1), ('anchorprop', 1), ('shell', 1), ('pebble', 1), ('tuft', 1)],
    'mine': [('forge', 1), ('support', 1), ('spire', 2), ('rock', 2), ('minecart', 1), ('crate', 1), ('anvil', 1), ('crystal', 2), ('barrel', 1), ('crystalsmall', 1), ('pebble', 2)],
    'frost': [('pine', 2), ('watchtower', 1), ('spire', 2), ('rocksnow', 2), ('drift', 1), ('icespike', 2), ('fence', 1), ('campfire', 1), ('snowlump', 1), ('pebble', 1)],
    'castle': [('castlewall', 1), ('pillar', 2), ('candlegiant', 1), ('waxmite', 2), ('candles', 2), ('bannerpole', 1), ('armorstand', 1), ('wallbroken', 2), ('pillarlow', 1), ('candlesmall', 1), ('pebble', 1)],
    'arena': [('stand', 2), ('castlewall', 1), ('bannerpole', 1), ('fence', 1), ('barrel', 1), ('pebble', 1)],
    'vault': [('castlewall', 1), ('pillar', 2), ('support', 1), ('goldpile', 2), ('crate', 1), ('barrel', 1), ('candles', 1), ('crystalsmall', 1), ('pebble', 1)],
    'common': [('gatepost', 1), ('gatewax', 1), ('gateseal', 1), ('arrow', 1), ('dagger', 1), ('spike_fire', 1), ('spike_water', 1), ('spike_wood', 1), ('spike_light', 1), ('spike_dark', 1), ('chest', 1), ('altar', 1), ('podium', 1)],
}
THEMES = json.load(open(os.path.join(HERE, '..', 'art', 'themes.json')))


def mats(cols):
    out = []
    for i, c in enumerate(cols):
        q = c.split(' '); out.append({'k': KIND[i], 'c': q[0], **({'c2': q[1]} if len(q) > 1 else {}), **({'c3': q[2]} if len(q) > 2 else {})})
    return out


def make(theme, only=None):
    """한 지역의 소품을 모두 만든다. 서로 그늘지지 않게 멀리 떨어뜨려 놓고 굽는다."""
    bake.reset(); Part.count = 0; T = mats(THEMES['castle' if theme == 'common' else theme]); snow = '#f4faff' if theme == 'frost' else None; out = []; n = 0
    for name, cnt in SETS[theme]:
        if only and name not in only:
            continue
        for v in range(cnt):
            g = Prop(f'{name}_{v}', T, abs(hash_(theme + name)) % 9999 + v * 101, snow); g.off = (n * 7.0 * K, 0.0); fn = spike(name[6:]) if name.startswith('spike_') else globals()[name]; fn(g); H = max(p.lo['V'][:, 2].max() for p in g.parts if not getattr(p, 'first', False)) if any(not getattr(p, 'first', False) for p in g.parts) else 1; g.H = float(H); n += 1; out.append(g)
            for p in g.parts:
                p.size = (p.size[0] * K, p.size[1] * K); p.solid *= K; p.H = H * K; [m.__setitem__('V', m['V'] * K + A(g.off[0], 0, 0)) for m in (p.lo, p.hi) if m is not None]
                if p.smart:
                    p.lo['UV'] = [[(a * K, b * K) for a, b in f] for f in p.lo['UV']]
                if p.detail:
                    f = p.detail; p.detail = lambda u, v, co, f=f, o=g.off[0]: f(u, v, (co - A(o, 0, 0)) / K) * K
                for t in (p.opt.get('trim') or []):
                    t['w'] = t['w'] * (1 if t['w'] < .024 else K)
                p.late = p.late or bool(getattr(p, 'first', False)); p.dens *= .92 if g.H > 2.4 else 1.1 if g.H > .5 else 1.35
    return out


def hash_(s):
    h = 7
    for ch in s:
        h = (h * 131 + ord(ch)) % 1000003
    return h


def texture(gs, size=2048):
    paint.CLEAN[0] = False
    parts = [p for g in gs for p in g.parts]; bake.pack(parts, size); B = bake.buffers(parts, size, ao_samples=6); return paint.paint(B, parts, 1.0)


def lowpoly(g):
    """소품 하나를 원래 크기 메시로 합친다. 복사 부품은 같은 그림을 나눠 쓴다."""
    parts = []
    for p in g.parts:
        base = [] if getattr(p, 'first', False) else [Matrix.Identity(4)]
        for m in base + list(p.copies):
            q = Part(p.mat, 'x'); q.__dict__.update({k: v for k, v in p.__dict__.items() if k not in ('lo', 'hi')}); q.mirror = False; m = np.array(m); lo = dict(p.lo); V = (p.lo['V'] - A(g.off[0], 0, 0)) / K; lo['V'] = V @ m[:3, :3].T + m[:3, 3]; q.solid = p.solid / K
            if np.linalg.det(m[:3, :3]) < 0:
                lo['F'] = [f[::-1] for f in lo['F']]; lo['ATL'] = [f[::-1] for f in lo['ATL']]
            q.lo = lo; parts.append(q)
    ob = bake.lowpoly(parts, {'x': 1}); ob.name = ob.data.name = g.name; ob.vertex_groups.clear(); return ob
