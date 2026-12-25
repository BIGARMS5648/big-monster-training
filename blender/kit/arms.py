"""무기와 보조 장비. 국소 좌표: 손이 원점, +Z가 무기 끝, +X가 날 방향(손마디 쪽)."""
import math
import numpy as np
from .geo import A, TAU, curve, lerp, norm, rad, smooth, xform, rot_axis
from .paint import hexc, lab, rgb, mix, tone, metal_col
from .human import GOLD, leaf, rose, metal_gold, lock


class Hold:
    """국소 좌표로 만든 부품을 손으로 옮긴다."""

    def __init__(s, c, side, k=1.0, bone=None, frame=None):
        s.c, s.k, s.bone = c, k, bone or ('wpn' if side == 'R' else 'off'); f = A(-1 if side == 'R' else 1, 1, 1); d = c.ad * f; o = c.gp * f; Z = A(0, -1, 0); X = d
        if frame is not None:
            X, Z = frame
        s.M = np.eye(4); s.M[:3, 0] = X; s.M[:3, 1] = np.cross(Z, X); s.M[:3, 2] = Z; s.M[:3, :3] *= k; s.M[:3, 3] = o

    def new(s, mat, **o):
        p = s.c.new(mat, o.pop('bone', s.bone), **o); q = Proxy(p, s); return q


class Proxy:
    def __init__(s, p, h):
        s.p, s.h = p, h

    def __getattr__(s, n):
        f = getattr(s.p, n)
        def g(*a, **o):
            f(*a, **o); s.p.xf(s.h.M); s.p.size = tuple(x * s.h.k for x in s.p.size); return s.p
        return g


def _steel(c):
    return dict(k='metal', c=c.T['metal']['c'], c2=c.T['metal'].get('c2'))


def _trim(c):
    return dict(k='metal', c=c.T['metal'].get('c2') or '#e2b04a') if c.L['star'] >= 3 else dict(k='metal', c='#8b7a5c')


def blade(h, mat, z0, z1, w, t=.018, curve_x=0.0, prof=(1, .96, .92, .86, 0), fuller=True, serr=0, edge=None, glow=None):
    """마름모 단면의 칼날. 가운데 홈은 칠로, 능선은 형태로 만든다."""
    n = len(prof); z = np.linspace(z0, z1, n); z[-2] = lerp(z0, z1, .86) if n == 5 else z[-2]; pts = [(curve_x * ((q - z0) / (z1 - z0)) ** 2, 0, q) for q in z]; c = h.c; ec = hexc(edge or '#ffffff'); g = hexc(glow) if glow else None
    def ov(px, col):
        x = np.abs(((px.u * 4) % 2) - 1); e = smooth(.70, .90, 1 - np.abs(np.abs(np.cos((px.u) * TAU + math.pi / 2)) - 1) * 1.6); col = mix(col, mix(col, ec, .75), e * .75)
        if fuller:
            q = np.abs(np.cos(px.u * TAU + math.pi / 2)); f = (1 - smooth(.16, .22, q)) * smooth(.02, .06, px.v) * (1 - smooth(.60, .70, px.v)); col = mix(col, (tone(g, .75) if g is not None else col * .52), f * (.95 if g is not None else .75))
        return col
    return h.new(mat, dens=1.25, hard=24, over=ov, name='blade').tube(pts, [(max(w * k / 2, .0008), max(t * (k ** .6) / 2, .0008)) for k in prof], nu=8, nv=7, power=1.0, back=(0, 1, 0), cap0=False, sect=(lambda th, v: 1 - .10 * np.abs(np.sin(v * serr * math.pi)) * np.abs(np.cos(th))) if serr else None)


def grip(h, z0, z1, r=.013, wrap=True, mat='leather', knob=True):
    c = h.c; h.new(mat, dens=1, detail=(lambda u, v, co: -.0022 * (np.abs(np.sin((v * (z1 - z0) / .016 + u) * math.pi)) < .25)) if wrap else None).tube([(0, 0, z0), (0, 0, (z0 + z1) / 2), (0, 0, z1)], [r, r * 1.12, r], nu=8, nv=3, cap0=False, cap1=False)
    if knob:
        h.new(_trim(c), dens=1).ell((0, 0, z0 - r * .7), (r * 1.7, r * 1.3, r * 1.6), 9, 6)


def shaft(h, z0, z1, r=.0125, mat=None, rings=3):
    c = h.c; m = mat or c.T['shaft']; h.new(m, dens=.8).tube([(0, 0, z0), (0, 0, lerp(z0, z1, .5)), (0, 0, z1)], [r, r * 1.05, r], nu=8, nv=4)
    h.new('leather', dens=1, detail=lambda u, v, co: -.002 * (np.abs(np.sin((v * 7 + u) * math.pi)) < .25)).tube([(0, 0, -.055), (0, 0, .055)], [r * 1.22, r * 1.22], nu=8, nv=1, cap0=False, cap1=False)
    for i in range(rings):
        z = [z0 + .02, z1 - .02, lerp(z0, z1, .72)][i]; h.new(_trim(c), dens=.9).tube([(0, 0, z - .012), (0, 0, z + .012)], [r * 1.45, r * 1.45], nu=9, nv=1)


def guard(h, z, w, mat, droop=.02, gem=True, t=.014):
    c = h.c; h.new(mat, dens=1.1).tube([(-w, 0, z + droop), (-w * .45, 0, z), (0, 0, z - .004), (w * .45, 0, z), (w, 0, z + droop)], [(.011, .010), (.012, .012), (.019, .017), (.012, .012), (.011, .010)], nu=8, nv=10, back=(0, 1, 0), round0=.008, round1=.008)
    for s in (-1, 1):
        h.new(mat, dens=.8).ell((s * w, 0, z + droop), (.016, .013, .016), 8, 6)
    if gem:
        h.new('glow', dens=1).ell((0, 0, z), (.016, .021, .019), 8, 6)


def crystal(h, z, r, hh, mat='glow', x=0.0, y=0.0):
    h.new(mat, dens=1.1, hard=20, glow=.9).tube([(x, y, z), (x, y, z + hh * .38), (x, y, z + hh)], [.003, r, .001], nu=6, nv=2, up=6)


def build(c, kind, side='R', k=1.0, frame=None):
    h = Hold(c, side, k, frame=frame); st, tr = _steel(c), _trim(c); star = c.L['star']; gl = c.T['glow']; rich = star >= 5; wood = c.T['shaft']; I = c.info
    if kind == 'none' or not kind:
        return
    if kind == 'sword':
        grip(h, -.060, .050); guard(h, .062, .082, tr, .022); blade(h, st, .070, .66, .070, .020, glow=gl['c'] if star >= 4 else None); I['tip'] = .66
    elif kind == 'great':
        grip(h, -.200, .070, .015); guard(h, .088, .125, tr, .036, t=.02); h.new(st, dens=1.1, hard=24).tube([(0, 0, .100), (0, 0, .150), (0, 0, .190)], [(.036, .015), (.050, .016), (.040, .015)], nu=8, nv=2, power=1.0, cap0=False, cap1=False)
        for s in (-1, 1):
            h.new(tr, dens=.9).tube([(s * .030, 0, .165), (s * .072, 0, .175), (s * .096, 0, .215)], [(.012, .010), (.010, .009), (.001, .001)], nu=7, nv=4)
        blade(h, st, .185, .98, .118, .026, glow=gl['c'] if star >= 4 else None, prof=(.92, 1.02, .96, .90, 0)); I['tip'] = .98; I['grip2'] = -.130
    elif kind == 'dagger':
        grip(h, -.050, .040, .011); guard(h, .046, .044, tr, -.014, gem=star >= 3); blade(h, st, .052, .33, .052, .015, curve_x=.035, prof=(1, 1.08, .98, .70, 0), glow=gl['c'] if star >= 4 else None); I['tip'] = .33
    elif kind == 'spear':
        shaft(h, -.42, .62); h.new(tr, dens=1).tube([(0, 0, .60), (0, 0, .67)], [.022, .015], nu=9, nv=2); blade(h, st, .655, .94, .078, .020, prof=(.45, 1.05, .86, .52, 0), glow=gl['c'] if star >= 4 else None); I['tip'] = .94; I['grip2'] = -.215
        for s in (-1, 1):
            h.new(tr, dens=.9).tube([(s * .016, 0, .640), (s * .050, 0, .655), (s * .066, 0, .715)], [(.010, .008), (.009, .007), (.001, .001)], nu=6, nv=4)
        if star >= 3:
            for i in range(5):
                a = i / 5 * TAU; lock(c, *_loc(h, [(math.cos(a) * .012, math.sin(a) * .012, .60), (math.cos(a) * .040, math.sin(a) * .040, .565), (math.cos(a) * .036, math.sin(a) * .036, .49)]), .016 * k, .010 * k, mat=dict(k='hair', c=c.T['cape']['c'], c2=c.T['cape'].get('c2')), bone=h.bone, nu=5, nv=3)
    elif kind == 'fork':
        shaft(h, -.40, .52, rings=2); I['tip'] = .80; I['grip2'] = -.200; h.new(st, dens=1).tube([(-.075, 0, .570), (-.055, 0, .525), (0, 0, .515), (.055, 0, .525), (.075, 0, .570)], [.011] * 5, nu=7, nv=8)
        for x in (-.075, 0, .075):
            h.new(st, dens=1).tube([(x, 0, .52 + abs(x) * .6), (x, -.008, .68), (x, 0, .80)], [.010, .009, .001], nu=7, nv=4)
    elif kind == 'halberd':
        shaft(h, -.48, .66, .0145); I['tip'] = 1.02; I['grip2'] = -.235; blade(h, st, .70, 1.02, .056, .018, prof=(.8, 1, .8, .5, 0)); ax = [(.016, .56), (.060, .575), (.115, .500), (.158, .545), (.176, .640), (.158, .735), (.112, .780), (.060, .705), (.016, .718)]
        h.new(st, dens=1.2, sharp=False, over=_axe_edge(h, .176, .64)).prism(ax, .024, bevel=.007); h.new(st, dens=1).tube([(-.012, 0, .645), (-.070, 0, .655), (-.135, 0, .600)], [(.026, .012), (.018, .010), (.001, .001)], nu=7, nv=4, back=(0, 1, 0)); h.new(tr, dens=1).tube([(0, 0, .545), (0, 0, .735)], [.023, .023], nu=9, nv=2); h.new('glow', dens=1).ell((0, 0, .64), (.017, .029, .021), 8, 6)
    elif kind == 'scythe':
        P = [(-.02, 0, -.46), (.012, 0, -.20), (0, 0, 0), (-.022, 0, .30), (0, 0, .62), (.030, 0, .78)]; h.new(wood, dens=.8).tube(P, [.013, .0145, .0145, .014, .0135, .012], nu=8, nv=10); h.new('leather').tube([(.004, 0, -.055), (-.003, 0, .055)], [.018, .018], nu=8, nv=1); I['tip'] = .86; I['grip2'] = -.225; I['edge'] = .44
        h.new(tr, dens=1).tube([(.004, 0, .660), (.024, 0, .770)], [.024, .023], nu=9, nv=2); B = [(.020, 0, .735), (.150, 0, .800), (.330, 0, .745), (.470, 0, .560), (.520, 0, .400)]; m = st if star < 5 else dict(st)
        h.new(m, dens=1.25, hard=24, over=lambda px, col: mix(mix(col, tone(hexc(gl['c']), .8), smooth(.62, .30, px.v) * 0 + (1 - smooth(.05, .16, np.abs(np.cos(px.u * TAU + math.pi / 2)))) * smooth(.02, .1, px.v) * (1 - smooth(.6, .8, px.v)) * .9), np.ones(3), smooth(.90, .99, np.cos(px.u * TAU + math.pi / 2)) * .6)).tube(B, [(.040, .013), (.058, .013), (.052, .012), (.032, .009), (.0008, .0008)], nu=8, nv=12, power=1.0, back=(0, 1, 0))
        h.new(m, dens=1).tube([(.0, 0, .735), (-.060, 0, .775), (-.105, 0, .845)], [(.024, .010), (.016, .009), (.001, .001)], nu=7, nv=4); h.new('glow', dens=1).ell((.018, 0, .725), (.018, .028, .022), 8, 6)
        for i in range(3):
            h.new(tr, dens=.8).tube([(.055 + i * .075, 0, .835 - i * .006), (.052 + i * .08, 0, .875 - i * .010), (.075 + i * .085, 0, .895 - i * .012)], [(.013, .007), (.009, .006), (.001, .001)], nu=6, nv=3)
    elif kind in ('mace', 'hammer', 'anchor'):
        z1 = {'mace': .40, 'hammer': .60, 'anchor': .64}[kind]; I['tip'] = z1 + .06; two = kind != 'mace'; shaft(h, -.14 if not two else -.34, z1, .0135 if not two else .0165, rings=2, mat=st if kind == 'anchor' else None)
        if two:
            I['grip2'] = -.190
        if kind == 'mace':
            h.new(st, dens=1.1).ell((0, 0, .455), (.052, .052, .062), 12, 8)
            for i in range(7):
                a = i / 7 * TAU; X = (math.cos(a), math.sin(a), 0); h.new(st, dens=1).prism([(.028, -.052), (.066, -.040), (.086, .004), (.066, .042), (.028, .052)], .014, origin=(0, 0, .455), X=X, Y=(0, 0, 1), bevel=.004)
            h.new(tr, dens=1).tube([(0, 0, .505), (0, 0, .525), (0, 0, .570)], [.026, .018, .001], nu=8, nv=3); h.new(tr, dens=1).tube([(0, 0, .385), (0, 0, .405)], [.024, .030], nu=9, nv=1)
        if kind == 'hammer':
            b = 1.0 if c.id != 'gildmole' else .92; h.new(st, dens=1.15).box((0, 0, .62), (.115 * b, .066 * b, .070 * b), .016, seg=1)
            for s in (-1, 1):
                h.new(tr, dens=1.05).box((s * .118 * b, 0, .62), (.022 * b, .078 * b, .082 * b), .014, seg=1); h.new(st, dens=1).box((s * .143 * b, 0, .62), (.012 * b, .062 * b, .066 * b), .010)
            h.new('glow', dens=1).ell((0, 0, .62), (.034 * b, .074 * b, .034 * b), 10, 7); h.new(tr, dens=1).tube([(0, 0, .535), (0, 0, .56)], [.030, .038], nu=9, nv=1); h.new(tr, dens=1).tube([(0, 0, .685), (0, 0, .705), (0, 0, .76)], [.034, .024, .001], nu=8, nv=3)
        if kind == 'anchor':
            h.new(st, dens=1.1, detail=lambda u, v, co: .002 * np.sin(co[:, 0] * 90) * np.sin(co[:, 1] * 80)).tube([(-.235, 0, .515), (-.195, 0, .640), (-.090, 0, .715), (0, 0, .735), (.090, 0, .715), (.195, 0, .640), (.235, 0, .515)], [(.014, .014), (.026, .024), (.033, .028), (.038, .032), (.033, .028), (.026, .024), (.014, .014)], nu=9, nv=14, back=(0, 1, 0))
            for s in (-1, 1):
                h.new(st, dens=1).prism([(-.050, -.030), (0, -.050), (.050, -.030), (0, .075)], .026, origin=(s * .235, 0, .500), bevel=.006)
            h.new(wood, dens=1).tube([(0, -.13, .05), (0, .13, .05)], [.014, .014], nu=8, nv=2, back=(0, 0, 1)) if False else h.new(wood, dens=1).tube([(-.12, 0, .20), (.12, 0, .20)], [.016, .016], nu=8, nv=3, round0=.012, round1=.012); h.new(tr, dens=1).tube([(math.cos(t) * .036, 0, -.375 + math.sin(t) * .036) for t in np.linspace(0, TAU, 11)], [.009] * 11, nu=6, nv=14, cap0=False, cap1=False)
            for i in range(5):  # 감긴 밧줄
                h.new(dict(k='straw', c='#c8a868', c2='#f0dca8'), dens=.8, strand=.5).tube([(math.cos(t) * .023, math.sin(t) * .023, .27 + i * .020 + t * .003) for t in np.linspace(0, TAU, 9)], [.010] * 9, nu=5, nv=9, cap0=False, cap1=False)
    elif kind == 'staff':
        z1 = .56; I['tip'] = .74; I['grip2'] = None; m = wood; h.new(m, dens=.85).tube([(0, 0, -.52), (.006, 0, -.2), (0, 0, .1), (.004, 0, .40), (0, 0, z1)], [.011, .014, .014, .015, .018], nu=8, nv=9); h.new('leather').tube([(0, 0, -.055), (0, 0, .055)], [.018, .018], nu=8, nv=1); h.new(tr, dens=.9).tube([(0, 0, -.55), (0, 0, -.50)], [.007, .017], nu=8, nv=2)
        g = c.L['el']; z = z1 + .09
        if c.id == 'moldcap' or g == 'wood':
            for s in (-1, 1):
                h.new(m, dens=.9).tube([(0, 0, z1 - .02), (s * .062, 0, z1 + .055), (s * .058, 0, z1 + .15), (s * .012, .0, z1 + .215)], [.017, .014, .010, .002], nu=7, nv=8)
            h.new('glow', dens=1.1, glow=1).ell((0, 0, z), (.036, .036, .040), 10, 8)
            for i in range(4):
                a = i / 4 * TAU + .4; q = h.M[:3, :3] @ A(math.cos(a), math.sin(a), .35); p = (h.M @ A(math.cos(a) * .02, math.sin(a) * .02, z1 - .01, 1))[:3]; leaf(c, p, p + q * .085, .024 * k, tuple(h.M[:3, 2]), dict(k='leaf', c='#5a9a42', c2='#b8e078'), h.bone)
        elif g == 'water':
            crystal(h, z1 + .005, .036, .20)
            for i in range(5):
                a = i / 5 * TAU; crystal(h, z1 - .01, .016, .11, x=math.cos(a) * .036, y=math.sin(a) * .036)
            h.new(tr, dens=1).tube([(0, 0, z1 - .05), (0, 0, z1 - .01), (0, 0, z1 + .03)], [.020, .034, .046], nu=9, nv=3, cap1=False, solid=None) if False else h.new(tr, dens=1).tube([(0, 0, z1 - .05), (0, 0, z1 - .01), (0, 0, z1 + .02)], [.020, .034, .040], nu=9, nv=3)
        elif g == 'fire':
            h.new(tr, dens=1).tube([(0, 0, z1 - .03), (0, 0, z1 + .02), (0, 0, z1 + .05)], [.020, .046, .052], nu=11, nv=3)
            for i in range(5):
                a = i / 5 * TAU; h.new(tr, dens=.8).tube([(math.cos(a) * .048, math.sin(a) * .048, z1 + .03), (math.cos(a) * .064, math.sin(a) * .064, z1 + .085), (math.cos(a) * .040, math.sin(a) * .040, z1 + .135)], [.010, .008, .001], nu=6, nv=4)
            h.new(dict(gl, k='glow'), dens=1, flame=True, glow=1).tube([(0, 0, z1 + .03), (0, 0, z1 + .09), (.004, 0, z1 + .15), (0, 0, z1 + .235)], [.010, .040, .028, .001], nu=9, nv=7)
        elif g == 'dark':
            h.new(tr, dens=1).tube([(math.cos(t) * .085, 0, z + .025 + math.sin(t) * .085) for t in np.linspace(-1.9, 2.4, 13)], [(.004, .004)] + [(.012, .010)] * 5 + [(.016, .012)] * 3 + [(.012, .010)] * 3 + [(.001, .001)], nu=7, nv=16); h.new('glow', dens=1.1, glow=1).ell((0, 0, z + .02), (.040, .040, .040), 11, 8)
        else:
            n = 8; h.new(tr, dens=1).tube([(math.cos(t) * .070, 0, z + .02 + math.sin(t) * .070) for t in np.linspace(0, TAU, 17)], [.010] * 17, nu=7, nv=20, cap0=False, cap1=False); h.new('glow', dens=1.1, glow=1).ell((0, 0, z + .02), (.040, .034, .040), 11, 8)
            for i in range(n):
                a = i / n * TAU; q = (math.cos(a), 0, math.sin(a)); r = .118 if i % 2 == 0 else .100; h.new(tr, dens=.8).tube([(q[0] * .074, 0, z + .02 + q[2] * .074), (q[0] * r, 0, z + .02 + q[2] * r)], [(.013, .009), (.001, .001)], nu=6, nv=2)
    elif kind == 'censer':  # 사슬 향로
        z1 = .40; shaft(h, -.20, z1, .012, rings=2, mat=st); I['tip'] = .55; h.new(tr, dens=1).tube([(0, 0, z1 - .01), (.045, 0, z1 + .035), (.095, 0, z1 + .010)], [.010, .009, .007], nu=7, nv=6); 
        for i in range(5):
            h.new(tr, dens=.6).ell((.098 + i * .021, 0, z1 - .002 - .002 * i), (.013, .005 if i % 2 else .009, .009 if i % 2 else .005), 7, 5)
        cx = .262; h.new(tr, dens=1.2, over=lambda px, col: mix(col, hexc(gl['c']) * np.ones(3), smooth(.55, .62, np.abs(np.sin(px.u * TAU * 4))) * smooth(.34, .38, px.v) * (1 - smooth(.62, .66, px.v)))).ell((cx, 0, z1 - .012), (.062, .058, .058), 14, 10); h.new(st, dens=1).tube([(cx - .010, 0, z1 - .012), (cx + .006, 0, z1 - .012)], [.066, .066], nu=14, nv=1); h.new(tr, dens=.9).tube([(cx + .050, 0, z1 - .012), (cx + .075, 0, z1 - .012), (cx + .098, 0, z1 - .012)], [.022, .014, .001], nu=8, nv=3)
    elif kind == 'lute':
        I['tip'] = .55; h.new(dict(k='wood', c='#b8743a', c2='#6a3a1c'), dens=1.05, detail=lambda u, v, co: .0025 * np.abs(np.cos(u * TAU * 4))).tube([(0, .0, .06), (0, .02, .16), (0, .02, .27), (0, .0, .36)], [(.020, .018), (.085, .055), (.112, .066), (.050, .030)], nu=16, nv=9, power=2.3, round0=.012, round1=.045, back=(0, 1, 0)); h.new(dict(k='wood', c='#e8c07a', c2='#b8843a'), dens=1.2, over=lambda px, col: _lute_top(h, px, col)).tube([(0, -.030, .095), (0, -.034, .165), (0, -.034, .27), (0, -.030, .345)], [(.022, .010), (.076, .012), (.102, .012), (.052, .010)], nu=16, nv=8, round0=.012, round1=.04, back=(0, 1, 0))
        h.new(wood, dens=1).box((0, -.018, -.09), (.015, .010, .165), .004); h.new(wood, dens=1).box((0, .004, -.275), (.026, .010, .042), .006, rot=rot_axis('X', 24))
        for s in (-1, 1):
            for i in range(2):
                h.new(tr, dens=.7).tube([(s * .022, .004, -.262 - i * .028), (s * .044, .004, -.262 - i * .028)], [.005, .007], nu=6, nv=1)
        for i in range(4):
            h.new(dict(k='flat', c='#fff4d8'), dens=.4).tube([(-.0135 + i * .009, -.046, .305), (-.0085 + i * .0057, -.031, -.24)], [.0014, .0014], nu=4, nv=1)
        h.new('leather', dens=1).box((0, -.047, .308), (.032, .007, .008), .003)
    elif kind == 'bell':
        I['tip'] = .46; I['grip2'] = -.12; shaft(h, -.24, .22, .016, rings=1); h.new(st, dens=1.2, trim=[dict(w=.018, sides='1', m=tr), dict(w=.014, sides='0', m=tr)], solid=.012, over=None, detail=lambda u, v, co: .004 * np.exp(-((v - .42) / .02) ** 2) + .004 * np.exp(-((v - .50) / .02) ** 2)).tube([(0, 0, .175), (0, 0, .215), (0, 0, .31), (0, 0, .40), (0, 0, .455)], [.030, .078, .094, .112, .150], nu=18, nv=9, cap1=False, round0=.03); h.new(tr, dens=1).ell((0, 0, .425), (.040, .040, .046), 10, 7); h.new(dict(k='metal', c='#3a2a20'), dens=.5).tube([(0, 0, .25), (0, 0, .42)], [.008, .008], nu=6, nv=1)
    elif kind == 'claw':
        I['tip'] = .24; h.new(st, dens=1, trim=[dict(w=.006, sides='uv', m=tr)]).box((-.030, 0, 0), (.012, .044, .034), .007) if False else None
        for sd in ('R', 'L'):
            q = Hold(c, sd, k, bone='hand' + sd); 
            for i in range(3):
                y = -.026 + i * .026; q.new(st, dens=1.1, hard=24).tube([(.030, 0, y), (.085, 0, y * 1.25 - .0), (.150, 0, y * 1.5), (.215, 0, y * 1.5 - .035)], [(.013, .008), (.015, .008), (.011, .006), (.0008, .0008)], nu=6, nv=6, power=1.2, back=(0, 1, 0))
            q.new(tr, dens=1).tube([(.026, 0, -.042), (.026, 0, .042)], [(.016, .030), (.016, .030)], nu=9, nv=2, back=(0, 1, 0), round0=.008, round1=.008)
    elif kind == 'crossbow':  # 팔을 앞으로 뻗었을 때 +X가 앞
        I['tip'] = .1; I['gun'] = .34; h.new(wood, dens=1).box((.105, 0, .040), (.185, .017, .024), .008); h.new(wood, dens=1).box((-.072, 0, .010), (.030, .015, .040), .008, rot=rot_axis('Y', -24)); h.new(tr, dens=1).box((.115, 0, .066), (.165, .007, .005), .002)
        for s in (-1, 1):
            h.new(st, dens=1).tube([(.262, 0, .045), (.258, s * .085, .045), (.215, s * .170, .045), (.158, s * .212, .045)], [(.013, .010), (.013, .009), (.010, .008), (.005, .005)], nu=7, nv=7, back=(0, 0, 1)); h.new(dict(k='flat', c='#f4e8d0'), dens=.4).tube([(.160, s * .210, .047), (.040, 0, .066)], [.0026, .0026], nu=4, nv=1)
        h.new(tr, dens=1).box((.262, 0, .045), (.018, .026, .032), .006); b = [(.045, 0, .078), (.300, 0, .078)]; h.new('shaft', dens=.7).tube(b, [.006, .006], nu=6, nv=1); h.new('glow' if star >= 3 else st, dens=.8).tube([(.290, 0, .078), (.312, 0, .078), (.358, 0, .078)], [.006, .015, .001], nu=6, nv=2)
    elif kind == 'bow':  # 왼손에 든다. 앞(+X)이 과녁 쪽
        I['tip'] = .1; m = dict(k='wood', c=c.T['shaft']['c'], c2=c.T['shaft'].get('c2'))
        for s in (-1, 1):
            h.new(m if star < 5 else st, dens=1).tube([(0, 0, 0), (.022, 0, s * .12), (.004, 0, s * .26), (-.062, 0, s * .385), (-.040, 0, s * .455)], [(.015, .012), (.019, .012), (.016, .011), (.010, .008), (.004, .004)], nu=8, nv=11, back=(0, 1, 0)); h.new(tr, dens=.9).tube([(.021, 0, s * .15), (.016, 0, s * .185)], [(.021, .015), (.020, .015)], nu=8, nv=1)
            h.new(tr, dens=.8).tube([(-.056, 0, s * .37), (-.064, 0, s * .40)], [.012, .010], nu=7, nv=1); h.new(dict(k='flat', c='#fff4d8'), dens=.4, bone=[(h.bone, 1.0)]).tube([(-.060, 0, s * .39), (-.075, 0, 0)], [.0024, .0024], nu=4, nv=2)
            if star >= 4:
                h.new('glow', dens=.9).ell((.026, 0, s * .11), (.012, .014, .018), 8, 6)
        h.new('leather', dens=1).tube([(.004, 0, -.052), (.006, 0, .052)], [(.017, .016), (.017, .016)], nu=8, nv=2)
        if star >= 4:
            for s in (-1, 1):
                for i in range(3):
                    a = (h.M @ A(.010 - i * .02, 0, s * (.23 + i * .055), 1))[:3]; leaf(c, a, a + (h.M[:3, :3] @ A(.055, 0, s * .055)), .016 * k, tuple(h.M[:3, 1]), dict(k='leaf', c=c.T['cape']['c'], c2=c.T['cape'].get('c2') or '#fff0b0'), h.bone, bend=.1)
        # 화살은 오른손(wpn)에
        q = Hold(c, 'R', k); q.new('shaft', dens=.7).tube([(-.02, 0, 0), (.40, 0, 0)], [.0055, .0055], nu=6, nv=1, back=(0, 0, 1)); q.new(st, dens=.9).tube([(.39, 0, 0), (.41, 0, 0), (.455, 0, 0)], [.006, .016, .001], nu=6, nv=2, back=(0, 0, 1))
        for r in (0, 120, 240):
            q.new(dict(k='feather', c='#fff4e0', c2=c.T['cape']['c']), dens=.7).surface(lambda U, V, r=r: np.stack([lerp(-.015, .055, U), math.sin(rad(r)) * .022 * V * np.sin(U * math.pi * .8 + .3), math.cos(rad(r)) * .022 * V * np.sin(U * math.pi * .8 + .3)], -1), 2, 1)


def _loc(h, pts):
    return ([(h.M @ A(*p, 1))[:3] for p in pts],)


def _axe_edge(h, x1, zc):
    Mi = np.linalg.inv(h.M)
    def f(px, col):
        q = np.c_[px.P, np.ones(len(px.P))] @ Mi.T; e = smooth(x1 - .045, x1 - .025, q[:, 0] + ((q[:, 2] - zc) * 2.0) ** 2 * .35); return mix(col, tone(np.array([.86, .90, .96]), px.light() + .2), e * .75)
    return f


def _lute_top(h, px, col):
    Mi = np.linalg.inv(h.M); q = np.c_[px.P, np.ones(len(px.P))] @ Mi.T; d = np.hypot(q[:, 0], q[:, 2] - .185); col = mix(col, metal_gold(px), (1 - smooth(.030, .033, d))); col = mix(col, hexc('#2a160c') * np.ones(3), 1 - smooth(.021, .024, d)); return col


# ── 방패, 책, 등불 ─────────────────────────────────────────
def offhand(c, kind):
    if not kind or kind == 'none':
        return
    if kind == 'dagger':
        return build(c, 'dagger', 'L')
    tr = _trim(c); star = c.L['star']
    if kind in ('shield', 'kite'):  # 팔뚝 바깥에 멘다. 국소 +Z가 바깥, Y가 위
        d = c.ad; out = norm(A(d[2], 0, -d[0]) * -1); o = lerp(c.el, c.wr, .72) + out * (c.ra * 1.25 + .022); M = np.eye(4); M[:3, 2] = out; M[:3, 1] = -d; M[:3, 0] = np.cross(M[:3, 1], out); M[:3, 3] = o; Y = M[:3, 1]; k = 1.0 if star < 4 else 1.12
        from .body import emblem
        cf = c.T['cape'] if c.T['cape']['c'] != c.T['metal']['c'] else c.T['cloth']; w, u, dn = (.135, .150, .165) if kind == 'shield' else (.140, .175, .270)
        def out_r(a):  # 방위별 반지름: 위가 넓고 아래가 뾰족한 방패
            x, y = np.sin(a), np.cos(a); up = np.where(y > 0, u, dn); p = np.where(y > 0, 3.2, 1.55); return (np.abs(x / w) ** p + np.abs(y / up) ** p) ** (-1 / p) * k
        def face(U, V):
            a = U * TAU; r = out_r(a) * (1 - V); return np.stack([np.sin(a) * r, np.cos(a) * r, .030 * k * (1 - (1 - V) ** 2.2)], -1)
        def ov(px, col):
            q = (px.P - o) @ M[:3, :3]; q2 = dict(cf); half = (q[:, 0] > 0) ^ (q[:, 1] > .0); b = hexc(cf['c']); b2 = hexc(cf.get('c2') or c.T['cloth'].get('c2') or '#f0e4c0'); col = tone(np.where(half[:, None], b, b2 if star >= 3 else b), px.light(.8) + .05); x, y = np.abs(q[:, 0]), q[:, 1] - .01; cr = np.maximum(x < .012 * k, np.abs(y) < .012 * k); col = mix(col, metal_gold(px), cr.astype(float)); r = np.hypot(q[:, 0], y); col = mix(col, col * .5, (1 - smooth(.040 * k, .046 * k, r))); col = mix(col, metal_gold(px), (1 - smooth(.036 * k, .039 * k, r))); rim = px.v * out_r(np.zeros(1))[0]; ed = 1 - smooth(.15, .17, px.v); return mix(mix(col, col * .5, 1 - smooth(.17, .21, px.v)), metal_col(px, hexc(tr['c']), gold=star >= 3), ed)
        c.new(c.T['metal'], 'off' if False else 'foreL', dens=1.25, over=ov, solid=.012, name='shield').surface(face, 22, 5, closed=True, p1=True, flip=True).xf(M); c.new('glow' if star >= 4 else tr, 'foreL', dens=1).ell((0, 0, 0), (.026 * k, .026 * k, .018 * k), 11, 7).xf(M @ np.array(xform((0, .010, .034 * k))))
        c.new('leather', 'foreL', dens=.7).box((0, 0, -.012), (.012, .10, .010), .004).xf(M); I = c.info; I['shield'] = True
    if kind == 'lantern':
        h = Hold(c, 'L'); h2 = h; x = .050; h.new(tr, dens=1).tube([(math.cos(t) * .034 + x, 0, math.sin(t) * .030) for t in np.linspace(math.pi * .5, math.pi * 1.5, 7)] and [(.0, 0, -.034), (.052, 0, -.028), (.060, 0, 0), (.052, 0, .028), (.0, 0, .034)], [.005] * 5, nu=6, nv=8); zc = 0
        for a, r0, r1, m in ((.060, .012, .046, tr), (.170, .048, .040, tr)):
            h.new(m, dens=1).tube([(a, 0, 0), (a + .024, 0, 0)], [r0, r1], nu=8, nv=1, back=(0, 0, 1))
        h.new('glow', dens=1.1, glow=1).tube([(.084, 0, 0), (.128, 0, 0), (.170, 0, 0)], [.034, .038, .034], nu=8, nv=2, back=(0, 0, 1), hard=20)
        for i in range(4):
            a = i / 4 * TAU + .4; h.new(tr, dens=.8).tube([(.080, math.sin(a) * .042, math.cos(a) * .042), (.172, math.sin(a) * .042, math.cos(a) * .042)], [.005, .005], nu=5, nv=1)
    if kind == 'book':
        h = Hold(c, 'L'); lt = dict(k='leather', c=c.T['leather']['c'], c2=c.T['leather'].get('c2') or '#d8a85a')
        def cov(U, V):  # 펼친 표지
            x = (U - .5) * 2; return np.stack([np.full_like(U, .058) - .030 * np.abs(x) ** 1.4, x * .135, (V - .5) * .20], -1)
        c1 = h.new(lt, dens=1.1, solid=.010, trim=[dict(w=.012, m=tr)]).surface(cov, 8, 2, flip=True)
        def pg(U, V):
            x = (U - .5) * 2; return np.stack([.052 - .034 * np.abs(x) ** 1.3 - .026 * np.sin(np.clip(np.abs(x), 0, 1) * math.pi) ** .7, x * .124, (V - .5) * .180], -1)
        gl = hexc(c.T['glow']['c'])
        h.new(dict(k='flat', c='#f6e8c8'), dens=1.25, over=lambda px, col: mix(mix(col, hexc('#6a4a3a') * np.ones(3), (np.abs(((px.v * 9) % 1) - .5) < .16) * (np.abs(px.v - .5) < .40) * (np.abs(np.abs(px.u - .5) - .26) < .17) * .75), gl * np.ones(3), (1 - smooth(.10, .13, np.hypot((np.abs(px.u - .5) - .26) * 2.0, px.v - .55))) * (px.u > .5) * .9)).surface(pg, 12, 2)
