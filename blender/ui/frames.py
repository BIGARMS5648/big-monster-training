"""틀과 단추, 카드 테두리, 입체 글자. python frames.py [이름,이름 | all]  →  src/ui/img/*.webp
한 단위가 100px인 정면 그림이다. 9조각으로 늘여 쓰는 것은 모서리만 장식한다."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
IMG = os.path.join(ROOT, 'src', 'ui', 'img'); os.makedirs(IMG, exist_ok=True); FONT = os.path.join(os.environ.get('TMPD', '/tmp'), 'logo.ttf')
F = {}
def frame(w, h, q=88, out=0, **o):
    def d(f):
        F[f.__name__.rstrip('_')] = (f, w, h, q, out, o); return f
    return d


def rim(m, w, h, r, t, y=0, n=10):
    return tube(m, [(x, y, z) for x, z in rrect(w, h, r, n)], t, closed=True, smooth=False, res=5)
def slab(m, w, h, r, depth=.2, bevel=.08, y=0, seg=6, n=10):
    return flat(m, [rrect(w, h, r, n)], depth, bevel, (0, y, 0), seg=seg)
def hollow(m, w, h, r, t, depth=.16, bevel=.05, y=0, n=10):
    return flat(m, [rrect(w, h, r, n), rrect(w - 2 * t, h - 2 * t, max(.02, r - t), n)], depth, bevel, (0, y, 0), seg=5)
gem = lambda c, r, loc: (ring(GOLD(), r * 1.12, r * .26, loc), ball(mat('gem', c, es=.35), (r, r * .7, r), loc))


# ── 큰 틀 ────────────────────────────────────────
@frame(320, 320)
def panel():
    hollow(mat('metal', '#c98420', rough=.3), 3.04, 3.04, .40, .30, .16, .06); rim(GOLD(), 2.94, 2.94, .36, .065, -.08); rim(mat('metal', '#ffe08a', rough=.2), 2.50, 2.50, .16, .035, -.06)
    for a in (-1, 1):
        for b in (-1, 1):
            c = [(0, .16), (.05, .05), (.16, 0), (.62, 0), (.56, .10), (.38, .13), (.33, .27), (.27, .33), (.13, .38), (.10, .56), (0, .62)]; P = [(a * (1.50 - x), b * (1.50 - y)) for x, y in c]; flat(GOLD(), [P if a * b > 0 else P[::-1]], .12, .045, (0, -.14, 0), seg=5); gem('#ff4a42', .105, (a * 1.285, -.26, b * 1.285))
@frame(200, 200)
def plate():
    slab(mat('paint', '#131c56', rough=.6, coat=.15), 1.90, 1.90, .30, .10, .05); rim(GOLD(), 1.84, 1.84, .28, .040, -.06)
@frame(160, 76)
def pill():
    slab(mat('paint', '#0d1440', rough=.6, coat=.1), 1.50, .64, .315, .08, .04); rim(mat('metal', '#d9962c', rough=.3), 1.46, .60, .30, .035, -.05)
@frame(220, 64)
def trough():
    slab(mat('paint', '#1c1836', rough=.7, coat=.0), 2.10, .52, .255, .06, .03); rim(GOLD(), 2.06, .48, .24, .050, -.05)
@frame(460, 132)
def ribbon():
    b, d = mat('paint', '#2f62e8', c2='#1d3fae', z0=-.4, z1=.4, rough=.45, coat=.35), mat('paint', '#17307e', rough=.6, coat=.1)
    for s in (-1, 1):
        P = [(s * 1.50, .22), (s * 2.24, .22), (s * 2.02, -.10), (s * 2.24, -.42), (s * 1.50, -.42)]; flat(b, [P if s < 0 else P[::-1]], .06, .02, (0, .16, 0)); T = [(s * 1.50, -.42), (s * 1.74, -.42), (s * 1.74, -.28)]; flat(d, [T if s > 0 else T[::-1]], .04, .01, (0, .05, 0))
    flat(b, [rrect(3.48, .82, .06)], .12, .04, (0, 0, .06)); [box(GOLD(), (3.40, .05, .045), (0, -.10, z), bevel=.015) for z in (.385, -.265)]
def button(c, c2, hi, rimc='#ffcf5a', dark='#7a4a10'):
    slab(mat('metal', rimc, rough=.24), 2.06, 1.10, .36, .20, .09, .02); slab(mat('paint', c, c2=c2, z0=-.42, z1=.40, rough=.2, coat=1), 1.86, .90, .28, .22, .13, -.10, 8); flat(mat('glow', hi, es=.42), [rrect(1.58, .26, .13)], .02, .008, (0, -.232, .20))
for n, a in dict(btn_green=('#58d03c', '#1f8f2c', '#c8ff9a'), btn_blue=('#3f94ff', '#1b4fd0', '#a8dcff'), btn_gold=('#ffc02a', '#ef7d12', '#fff0a0'), btn_red=('#ff5a42', '#c01a22', '#ffb8a0'), btn_grey=('#a9adc0', '#6d7088', '#d8dae6', '#c4c8d4'), btn_cream=('#fff3d2', '#e6bd78', '#ffffff')).items():
    F[n] = ((lambda a=a: button(*a)), 224, 128, 90, 3, {})
@frame(200, 116)
def tab_on():
    slab(GOLD(), 1.90, 1.40, .26, .14, .06, .02).location.z = -.18; slab(mat('paint', '#fff3d0', rough=.7, coat=0), 1.76, 1.40, .22, .14, .05, -.06).location.z = -.24
@frame(200, 116)
def tab_off():
    slab(mat('metal', '#b8791c', rough=.36), 1.90, 1.40, .26, .14, .06, .02).location.z = -.22; slab(mat('paint', '#3a57b8', c2='#22357c', z0=-.5, z1=.5, rough=.5, coat=.3), 1.78, 1.40, .22, .14, .05, -.06).location.z = -.28


# ── 둥근 것 ───────────────────────────────────────
circ = lambda r, n=72: [(math.cos(i / n * TAU) * r, math.sin(i / n * TAU) * r) for i in range(n)]
@frame(200, 200, out=4)
def ring_():
    flat(mat('metal', '#c98420', rough=.3), [circ(.94), circ(.72)], .16, .05, seg=5); ring(GOLD(), .88, .062, (0, -.08, 0), n=80); ring(mat('metal', '#ffe08a', rough=.2), .735, .035, (0, -.06, 0), n=80)
    for a in (45, 135, 225, 315):
        x, z = math.cos(math.radians(a)) * .87, math.sin(math.radians(a)) * .87; ball(GOLD(), (.13, .10, .13), (x, -.10, z))
def dome(c, c2, e=.1):
    lathe(GOLD(), curve([(0, -.10), (.86, -.10), (.95, -.02), (.92, .08), (.80, .10), (.74, .04)]) + [(0, .04)], (0, 0, 0), (90, 0, 0), 80); lathe(mat('gem', c, c2=c2, z0=-.7, z1=.6, es=e, e=c), curve([(0, .34), (.36, .30), (.60, .19), (.74, .04)]) + [(0, .0)], (0, 0, 0), (90, 0, 0), 80)
for n, a in dict(rb_blue=('#3f94ff', '#173fae'), rb_red=('#ff5a42', '#a81420'), rb_green=('#58d03c', '#177a2c'), rb_gold=('#ffc02a', '#e0700e'), rb_grey=('#8e93ac', '#54586e')).items():
    F[n] = ((lambda a=a: dome(*a)), 160, 160, 90, 4, dict(span=2.14))
@frame(280, 280, out=5)
def atk():
    g = GOLD(); flat(g, [star(24, 1.30, 1.18)], .12, .05, (0, .06, 0)); ring(g, 1.12, .10, (0, -.06, 0), n=96); ring(mat('metal', '#ffe08a', rough=.2), .98, .035, (0, -.12, 0), n=96); lathe(mat('gem', '#ff4c36', c2='#a80f1c', z0=-1, z1=.9, es=.12, e='#ff3a20'), curve([(0, .40), (.50, .35), (.80, .22), (.98, .02)]) + [(0, .0)], (0, 0, 0), (90, 0, 0), 96)
    for a in (0, 90, 180, 270):
        gem('#ffd84a', .10, (math.cos(math.radians(a)) * 1.13, -.16, math.sin(math.radians(a)) * 1.13))
@frame(72, 72, span=.86, out=3)
def dot(): ball(mat('gem', '#ff3a34', es=.25), .33); [flat(mat('glow', '#ffffff', es=1), [p], .04, .012, (0, -.34, 0)) for p in (rrect(.10, .26, .045, 6, 0, .07), rrect(.10, .10, .048, 6, 0, -.15))]
def node(c, c2, m):
    lathe(m, curve([(0, -.16), (.80, -.16), (.92, -.06), (.88, .06), (.74, .10)]) + [(.68, .02), (0, .02)], (0, 0, -.06), (90, 0, 0), 64); lathe(mat('paint', c, c2=c2, z0=-.6, z1=.5, rough=.2, coat=1), curve([(0, .22), (.40, .19), (.62, .08), (.70, -.02)]) + [(0, -.02)], (0, 0, -.06), (90, 0, 0), 64)
for n, a in dict(node_done=('#46a0ff', '#1c4cc8'), node_now=('#ff6a4a', '#c81c24'), node_lock=('#8a8ea6', '#565a72')).items():
    F[n] = ((lambda a=a, n=n: node(*a, STEEL() if 'lock' in n else GOLD())), 144, 144, 90, 4, dict(span=2.14))
@frame(220, 240, span=2.62, out=5)
def node_boss():
    g = GOLD(); flat(mat('metal', '#c98420', rough=.3), [circ(.90), circ(.70)], .18, .05); ring(g, .86, .07, (0, -.09, 0), n=80); ring(mat('metal', '#ffe08a', rough=.2), .71, .03, (0, -.07, 0), n=80)
    for s in (-1, 1):
        tube(PARCH(), [(s * .60, 0, .56), (s * .84, 0, .80), (s * .92, 0, 1.06), (s * .70, 0, 1.18)], .13, taper=[1, .9, .6, .05])
    flat(g, [star(3, .26, .15)], .12, .05, (0, -.08, .90)); gem('#ff3a34', .10, (0, -.20, .90)); flat(mat('paint', '#d8241e', rough=.4), [[(-.62, .13), (.62, .13), (.74, -.0), (.62, -.15), (-.62, -.15), (-.74, .0)]], .10, .035, (0, -.20, -.90))


# ── 카드 ─────────────────────────────────────────
CARD = {1: ('#8e93ac', '#c8cddc', '#6a7088'), 2: ('#3fa866', '#9af0b4', '#1f6a40'), 3: ('#3f7ef0', '#a8d0ff', '#1c4098'), 4: ('#a552f0', '#e2b4ff', '#5a2098'), 5: ('#ffb52a', '#fff0a8', '#b0600e'), 6: ('#ff4a3a', '#ffd0a0', '#98121c')}
def card(s):
    a, b, d = CARD[s]; w, h = 2.0, 2.44; m = mat('metal', a, rough=.26); hollow(m, w - .06, h - .06, .20, .145, .18, .055); rim(mat('metal', b, rough=.18), w - .15, h - .15, .16, .036, -.11); rim(mat('metal', d, rough=.3), w - .36, h - .36, .06, .022, -.06)
    if s >= 3:
        for x in (-1, 1):
            for z in (-1, 1):
                P = [(x * (.99 - u), z * (1.21 - v)) for u, v in [(0, .13), (.04, .04), (.13, 0), (.38, 0), (.31, .09), (.15, .15), (.09, .31), (0, .38)]]; flat(GOLD() if s > 3 else mat('metal', b, rough=.2), [P if x * z > 0 else P[::-1]], .10, .035, (0, -.16, 0))
    if s >= 4:
        gem({4: '#e070ff', 5: '#ff5a3a', 6: '#ffd84a'}[s], .10 if s < 6 else .115, (0, -.24, 1.10))
    if s >= 5:
        for x in (-1, 1):
            P = [(x * u, 1.135 + v) for u, v in [(.08, -.07), (.24, .07), (.46, .08), (.70, .02), (.44, -.02), (.26, -.08)]]; flat(GOLD(), [P if x > 0 else P[::-1]], .10, .03, (0, -.18, 0))
for i in range(1, 7):
    F[f'card_{i}'] = ((lambda i=i: card(i)), 200, 244, 90, 0, dict(span=2.44))
@frame(200, 244, span=2.44)
def card_0(): hollow(mat('paint', '#7a5a9a', rough=.5, coat=.2), 1.92, 2.36, .22, .12, .10, .04)


# ── 입체 글자 ──────────────────────────────────────
def word(t, m1, m2, size=1.0, sp=1.0, y=0, z=0, ext=.10, m3=None):
    f = bpy.data.fonts.load(FONT)
    for m, off, e, yy in ((m1, 0, ext, y),):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = t; cu.font = f; cu.size = size; cu.space_character = sp; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = e; cu.bevel_depth = .024 * size + (off and .035); cu.bevel_resolution = 4; cu.offset = -.004 + (off and .01); ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); cu.materials.append(m); ob.rotation_euler = (math.pi / 2, 0, 0); ob.location = (0, yy, z)
@frame(1000, 420, q=90, span=4.2, out=7, el=6, rim='#a3141f')
def logo():
    word('밀랍의 서약', mat('metal', '#ffd84a', c2='#f58a16', z0=-.55, z1=.62, rough=.2), None, 1.72, 1.0, 0, .22); [ball(mat('wax', '#ff3a28'), (r, .10, q), (x, -.02, z)) for x, z, r, q in ()]
    b = mat('paint', '#2f62e8', c2='#1d3fae', z0=-1.7, z1=-1.1, rough=.45, coat=.35)
    flat(RED(), [blob(.50, seed=5, amp=.08)], .16, .10, (0, .0, -1.28)); flat(mat('wax', '#ff7a60'), svg('M12 3c3.400 4 5 6.600 5 9.400a5 5 0 0 1-10 0c0-2.800 1.600-5.400 5-9.400z', .84), .08, .03, (0, -.20, -1.28))
    for s in (-1, 1):
        tube(GOLD(), [(s * .62, 0, -1.28), (s * 1.5, 0, -1.20), (s * 2.5, 0, -1.30), (s * 3.3, 0, -1.18)], .055, taper=[1.2, 1, .8, .2]); tube(GOLD(), [(s * 1.5, 0, -1.22), (s * 1.8, 0, -1.02), (s * 2.1, 0, -1.04), (s * 2.0, 0, -1.16)], .04, taper=[1, 1, .8, .3]); gem('#3a8cff', .10, (s * 2.5, -.06, -1.29))
for n, t, c, c2, d in (('t_win', '승리', '#ffe05a', '#ff9a1a', '#a3141f'), ('t_done', '봉인 완료', '#ffe05a', '#ff9a1a', '#a3141f'), ('t_lose', '패배', '#c8d4f4', '#6f80b8', '#2f3a86'), ('t_fail', '물러났습니다', '#c8d4f4', '#6f80b8', '#2f3a86')):
    F[n] = ((lambda t=t, c=c, c2=c2: word(t, mat('metal', c, c2=c2, z0=-.5, z1=.5, rough=.2), None, 1.5 if len(t) < 6 else 1.2, 1.08)), {2: 390, 5: 780, 6: 900}[len(t)], 230, 90, 6, dict(span=2.3, el=6, rim=d))


def make(n):
    f, w, h, q, out, o = F[n]; reset(); f(); bpy.context.view_layer.update(); p = os.path.join(os.environ.get('TMPD', '/tmp'), f'fr_{n}.png'); im = shoot(p, w * 2, h * 2, span=o.get('span', h / 100), el=o.get('el', 0)); im = grade(im, 1.12, 1.04)
    if o.get('rim'):
        im = outline(im, 11, o['rim'])
    if out:
        im = outline(im, out * 2, '#2a1236', shadow=out)
    else:
        im = outline(im, 3, '#2a1236', a_=.8)
    a = cv2.resize(im[..., 3], (w, h), interpolation=cv2.INTER_AREA); c = cv2.resize(im[..., :3] * im[..., 3:], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(a, 1e-4)[..., None]; kit.OUT = IMG; save(f'{n}.webp', np.dstack([c, a]), q)


if __name__ == '__main__':
    want = list(F) if len(sys.argv) < 2 or sys.argv[1] == 'all' else sys.argv[1].split(','); part = os.environ.get('PART'); studio(32)
    if part:
        a, b = map(int, part.split('/')); want = want[a::b]
    for n in want:
        try:
            make(n)
        except Exception as e:
            print('ERR', n, repr(e), flush=True)
    print('done', len(want))
