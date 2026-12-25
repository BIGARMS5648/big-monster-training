"""입체 아이콘. python icons.py [이름,이름 | all] [미리보기.png]  →  public/ui/icons.webp 와 src/ui/icons.json"""
import json, re, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from kit import *

TS = open(os.path.join(ROOT, 'blender', 'ui', 'glyphs.json')).read(); G = json.loads(TS); CELL = 160
W = mat
DROP = 'M12 3c3.4 4 5 6.600 5 9.400a5 5 0 0 1-10 0c0-2.800 1.600-5.400 5-9.400z'
def seal_(c, c2, R=.92, seed=3, y=0, emb=DROP):
    flat(c, [blob(R, seed=seed, amp=.07)], .22, .11, (0, y, 0)); flat(c, [[(math.cos(i / 40 * TAU) * R * .72, math.sin(i / 40 * TAU) * R * .72) for i in range(40)], [(math.cos(i / 40 * TAU) * R * .60, math.sin(i / 40 * TAU) * R * .60) for i in range(40)]], .10, .035, (0, y - .16, 0)); flat(c2, svg(emb, 1.5 * R), .16, .05, (0, y - .15, 0))


I = {}
def icon(f):
    I[f.__name__.rstrip('_')] = f; return f


@icon
def gold():
    for x, y, z, r in ((.34, .34, -.36, (72, 18, 0)), (-.40, .30, -.30, (80, -14, 0)), (.0, -.12, .06, (90, 0, 0))):
        o = [lathe(GOLD(), [(.0, -.10), (.70, -.10), (.76, -.05), (.76, .05), (.70, .10), (.60, .10), (.57, .05), (0, .05)], n=64)]; bpy.context.view_layer.update(); turn(r, (x, y, z), 1, o)
    flat(mat('metal', '#ffe08a', rough=.2), svg('M4 18V8l4 4 4-7 4 7 4-4v10z', 1.0), .10, .035, (0, -.24, .05))
@icon
def wax(): seal_(RED(), mat('wax', '#ff5a44')); turn((0, -8, 8))
@icon
def gwax(): seal_(GOLD(), mat('metal', '#fff0a8', rough=.18), seed=8, emb='M12 2.800l2.700 5.700 6.200.8-4.600 4.300 1.200 6.100L12 16.700l-5.500 3 1.200-6.100L3.100 9.300l6.200-.8z'); turn((0, -8, -8))
@icon
def keys():
    g = GOLD(); ring(g, .36, .115, (0, 0, .52)); ring(g, .20, .06, (0, 0, .52)); ball(mat('gem', '#3a8cff'), .15, (0, -.06, .52)); tube(g, [(0, 0, .12), (0, 0, -.98)], .095, smooth=False); lathe(g, [(.0, -.07), (.17, -.07), (.20, 0), (.17, .07), (0, .07)], (0, 0, .08)); box(g, (.40, .15, .14), (.22, 0, -.88), bevel=.03); box(g, (.30, .15, .14), (.17, 0, -.60), bevel=.03); turn((0, 38, 0), (.05, 0, .10), 1.04)
@icon
def fp(): flat(mat('wax', '#ff5a86'), svg('M12 20.500C5.500 16 2.500 12.500 2.500 8.800A5 5 0 0 1 12 6.200a5 5 0 0 1 9.500 2.600c0 3.700-3 7.200-9.500 11.700z', 2.1), .36, .13, seg=7); ball(mat('glow', '#ffffff', es=1.0), .11, (-.46, -.36, .36)); turn((0, -8, -10))
@icon
def honor():
    b = mat('matte', '#2f62e8'); flat(b, [[(-.62, 1.0), (-.14, 1.0), (.20, .10), (-.26, .02)]], .06, .02, (0, .06, 0)); flat(mat('matte', '#f6f0ff'), [[(.62, 1.0), (.14, 1.0), (-.20, .10), (.26, .02)]], .06, .02, (0, .0, 0)); g = GOLD(); flat(g, [star(12, .66, .56)], .14, .05, (0, -.08, -.36)); flat(mat('metal', '#ffe79a', rough=.2), [star(5, .40, .19)], .12, .04, (0, -.22, -.36))
@icon
def ticket():
    p = PARCH(); box(p, (1.80, .16, 1.22), bevel=.05); flat(mat('matte', '#e8cd92'), [[(-.88, .58), (.88, .58), (.10, -.10), (-.10, -.10)]], .05, .02, (0, -.10, 0)); flat(RED(), [blob(.34, seed=5, amp=.08)], .12, .06, (0, -.18, -.08)); flat(mat('wax', '#ff7a60'), svg(DROP, .52), .06, .02, (0, -.28, -.08)); turn((0, 0, 14), (0, 0, 0), .98); turn((0, -10, 0))
@icon
def xp():
    c = mat('paint', '#2e78e6'); box(c, (1.36, .42, 1.66), bevel=.08); box(PARCH(), (1.30, .30, 1.52), (.06, 0, 0), bevel=.02); box(c, (.20, .44, 1.66), (-.62, 0, 0), bevel=.08); g = GOLD()
    for x, z in ((.56, .70), (.56, -.70)):
        flat(g, [[(-.20, .20), (.20, .20), (.20, -.20)]] if z > 0 else [[(-.20, -.20), (.20, .20), (.20, -.20)]], .06, .025, (x - .02, -.22, z + (-.02 if z > 0 else .02)))
    flat(g, svg('M12 4l7 7.500h-4.500V20h-5v-8.500H5z', 1.0), .10, .035, (.06, -.24, 0)); turn((0, 0, 24)); turn((0, -8, 0))
@icon
def axp(): flat(mat('gem', '#2fd890', es=.35), [star(5, 1.0, .52)], .30, .15, seg=5); turn((0, -6, 0))
@icon
def star_on(): flat(mat('metal', '#ffc933', rough=.2), [star(5, 1.0, .53)], .26, .16, seg=5); flat(mat('glow', '#fff3b0', es=.55), [star(5, .52, .27)], .10, .05, (0, -.24, .01))
@icon
def star_off(): flat(mat('paint', '#3c3a5c'), [star(5, 1.0, .53)], .22, .14, seg=4)
@icon
def mons():
    g = mat('paint', '#53c06a'); ball(g, (.92, .82, .80), (0, 0, -.12)); ball(mat('matte', '#dff6c0'), (.56, .30, .42), (0, -.62, -.40))
    for s in (-1, 1):
        ball(mat('paint', '#221830'), (.155, .10, .215), (s * .34, -.76, .02)); ball(mat('glow', '#ffffff', es=1.2), .062, (s * .34 - .05, -.87, .10)); ball(mat('matte', '#ff9a8a'), (.13, .05, .07), (s * .62, -.62, -.24)); lathe(PARCH(), [(.20, 0), (.17, .16), (.10, .34), (.001, .50)], (s * .52, .02, .52), (0, s * 26, 0)); ball(g, (.20, .12, .26), (s * .92, 0, .04), (0, s * 40, 0))
    tube(mat('matte', '#7a2a30'), [(-.16, -.90, -.24), (0, -.93, -.32), (.16, -.90, -.24)], .032)
@icon
def gear():
    b = BLUE(); flat(mat('metal', '#ffbf3c', rough=.24), svg('M12 1.500l9 3v7c0 5.500-4 9.500-9 11.500-5-2-9-6-9-11.500v-7z', 1.9), .16, .07, (-.12, .10, -.02)); flat(b, svg('M12 3.800l6.800 2.200v5.600c0 4.200-2.900 7.200-6.800 9-3.900-1.800-6.800-4.800-6.800-9V6z', 1.9), .14, .05, (-.12, -.02, -.02)); s = STEEL(); n = len(bpy.data.objects); o = [flat(s, [[(-.13, -.30), (-.13, .92), (0, 1.16), (.13, .92), (.13, -.30)]], .08, .04, (0, 0, 0)), box(GOLD(), (.62, .16, .14), (0, 0, -.34), bevel=.05), tube(WOOD(), [(0, 0, -.40), (0, 0, -.74)], .085, smooth=False), ball(GOLD(), .13, (0, 0, -.82))]; turn((0, 40, 0), (.06, -.26, .02), 1.0, o)
weapon = lambda: None
@icon
def weapon_():
    s = STEEL(); flat(s, [[(-.20, -.26), (-.20, .98), (0, 1.34), (.20, .98), (.20, -.26)]], .10, .07); flat(mat('metal', '#f4f8ff', rough=.18), [[(-.05, -.20), (-.05, .95), (0, 1.10), (.05, .95), (.05, -.20)]], .10, .02, (0, -.07, 0)); g = GOLD(); tube(g, [(-.52, 0, -.26), (-.30, 0, -.36), (0, 0, -.32), (.30, 0, -.36), (.52, 0, -.26)], .10); ball(g, .12, (-.54, 0, -.24)); ball(g, .12, (.54, 0, -.24)); tube(mat('paint', '#8a2f3a'), [(0, 0, -.38), (0, 0, -.88)], .105, smooth=False); ball(mat('gem', '#ff4a5a'), .16, (0, 0, -1.0)); turn((0, 42, 0), (-.06, 0, -.06), .90)
@icon
def armor():
    s = mat('metal', '#b9c8e6', rough=.28); g = GOLD(); flat(s, svg('M7 4.500l3 1.500h4l3-1.500 2.500 4-1.500 4.500V20c-3.500 2-8.500 2-12 0v-7L4.500 8.500z', 2.2), .34, .20, seg=6); flat(g, svg('M9 5.500c1 1.800 5 1.800 6 0l1.400-.6c-1 3.600-7.800 3.600-8.800 0z', 2.2), .14, .03, (0, -.34, 0)); flat(g, svg('M6 17.500c3.500 1.800 8.500 1.800 12 0v1.700c-3.500 1.800-8.500 1.800-12 0z', 2.2), .10, .03, (0, -.34, .0)); ball(mat('gem', '#38a0ff'), .17, (0, -.42, .02)); ring(g, .19, .045, (0, -.42, .02))
    for q in (-1, 1):
        ball(s, (.30, .32, .24), (q * .74, 0, .56), (0, q * 24, 0))
@icon
def charm():
    g = GOLD(); tube(g, [(-.62, .1, 1.0), (-.70, 0, .5), (-.42, 0, .12), (0, 0, .02), (.42, 0, .12), (.70, 0, .5), (.62, .1, 1.0)], .055); flat(g, svg('M12 5l6 7-6 9-6-9z', 1.9), .16, .06, (0, .0, -.32)); flat(mat('gem', '#ff3a4e', es=.4), svg('M12 7l4.300 5L12 18.500 7.700 12z', 1.9), .24, .12, (0, -.12, -.32), seg=2); ball(g, .11, (0, 0, .04))
@icon
def fusion():
    k = IRON(); lathe(k, [(.0, -.74), (.42, -.72), (.76, -.46), (.86, -.08), (.76, .24), (.66, .34), (.82, .42), (.84, .54), (.70, .56), (.64, .44), (0, .44)]); ball(mat('gem', '#b45aff', es=.8), (.66, .66, .16), (0, 0, .44)); [tube(k, [(q * .46, -.3, -.60), (q * .60, -.34, -.96)], .09, smooth=False) for q in (-1, 1)]
    for x, z, r, c in ((-.26, .72, .17, '#e09aff'), (.24, .86, .22, '#c86aff'), (.02, 1.10, .11, '#ffd0ff')):
        ball(mat('gem', c, es=.8), r, (x, -.1, z))
    ring(GOLD(), .80, .05, (0, 0, .20), (0, 0, 0)); [ring(GOLD(), .16, .045, (q * .92, 0, .12), (90, 0, 90)) for q in (-1, 1)]; turn((0, 0, 0), (0, 0, -.10), .92)
@icon
def summon():
    p = PARCH(); g = mat('glow', '#ffe58a', es=1.6); flat(mat('matte', '#d9b878'), [[(-.88, .10), (0, .86), (.88, .10)]], .05, .02, (0, .10, -.05)); flat(g, svg('M12 1l2.200 7.300L21.500 10l-7.300 2.200L12 19.500 9.800 12.200 2.500 10l7.300-1.700z', 1.5), .10, .04, (0, .02, .50)); box(p, (1.76, .12, 1.0), (0, -.10, -.44), bevel=.05); flat(mat('matte', '#e8cd92'), [[(-.86, .04), (-.86, -.92), (.86, -.92), (.86, .04), (0, -.52)]], .05, .02, (0, -.18, 0)); flat(RED(), [blob(.34, seed=5, amp=.08)], .12, .07, (0, -.28, -.46)); flat(mat('wax', '#ff7a60'), svg(DROP, .52), .06, .02, (0, -.40, -.46)); turn((0, 0, 0), (0, 0, .02), 1.0)
@icon
def shop():
    m = mat('paint', '#b5622c', rough=.45, coat=.4); lathe(m, curve([(0, -.82), (.50, -.80), (.80, -.52), (.84, -.12), (.62, .28), (.34, .46), (.29, .56), (.38, .76), (.47, .88)]) + [(.40, .88), (.24, .64), (0, .60)]); ring(GOLD(), .335, .075, (0, 0, .50), (0, 0, 0)); g = GOLD(); lathe(g, [(0, -.06), (.36, -.06), (.40, 0), (.36, .06), (.29, .06), (.27, .03), (0, .03)], (0, -.80, -.20), (78, 0, 0)); flat(mat('metal', '#ffe79a', rough=.2), svg('M4 18V8l4 4 4-7 4 7 4-4v10z', .46), .05, .015, (0, -.90, -.18)); turn((0, 0, 0), (0, 0, .02), 1.04)
@icon
def quests():
    p = PARCH(); box(p, (1.24, .10, 1.44), (0, 0, 0), bevel=.03); d = mat('matte', '#e3c587')
    for z in (.78, -.78):
        tube(d, [(-.66, -.02, z), (.66, -.02, z)], .16, smooth=False); [ball(RED(), .15, (q * .78, -.02, z)) for q in (-1, 1)]
    for i, z in enumerate((.38, .04, -.30)):
        box(INK(), (.56, .04, .085), (.16, -.07, z), bevel=.02); flat(mat('paint', '#28a86a'), svg('M4 12.500l2.300-2.400 3.700 3.600 7.800-8.200 2.300 2.300L10 18.500z', .36), .05, .015, (-.36, -.08, z))
    turn((0, 9, 14))
@icon
def attend():
    box(WHITE(), (1.56, .26, 1.44), (0, 0, -.12), bevel=.08); box(RED(), (1.58, .30, .48), (0, -.01, .50), bevel=.08); [ring(STEEL(), .13, .045, (x, -.08, .82), (0, 90, 0)) for x in (-.44, .44)]; flat(mat('metal', '#ffc933', rough=.2), [star(5, .46, .23)], .12, .07, (0, -.20, -.26)); turn((0, -6, 16))
@icon
def dex():
    c = mat('paint', '#7a3ad0'); box(c, (1.44, .50, 1.70), bevel=.09); box(PARCH(), (1.38, .38, 1.56), (.06, 0, 0), bevel=.02); box(c, (.22, .52, 1.70), (-.64, 0, 0), bevel=.09); g = GOLD(); flat(g, [rrect(1.02, 1.30, .10), rrect(.88, 1.16, .06)], .04, .015, (.10, -.27, 0)); flat(mat('metal', '#ffe08a', rough=.2), svg(G['paw'], .84), .08, .025, (.10, -.28, 0)); [box(g, (.24, .54, .10), (-.64, 0, z), bevel=.02) for z in (.52, -.52)]; turn((0, 0, 24)); turn((0, -8, 0), (0, 0, 0), .98)
@icon
def friends():
    for x, y, c, s in ((.40, .30, '#ff7a96', .88), (-.30, -.10, '#3f8cff', 1.0)):
        o = [lathe(mat('paint', c), [(0, -.92), (.56, -.92)] + curve([(.61, -.86), (.58, -.60), (.44, -.28), (.24, -.06), (.0, .0)])), ball(mat('paint', '#ffdcb8'), .40, (0, 0, .30)), lathe(mat('paint', c), curve([(.44, .34), (.43, .48), (.33, .66), (.17, .78), (.0, .82)]), sc=1)]; turn((0, 0, 0), (x, y, 0), s, o)
@icon
def settings():
    P = []
    for i in range(8):
        for a, r in ((-.5, .70), (-.30, .98), (.30, .98), (.5, .70)):
            t = (i + a * .72) / 8 * TAU; P.append((math.cos(t) * r, math.sin(t) * r))
    flat(mat('metal', '#a9bad8', rough=.28), [P, [(math.cos(i / 40 * TAU) * .34, math.sin(i / 40 * TAU) * .34) for i in range(40)]], .24, .07); ring(GOLD(), .36, .08, (0, -.18, 0)); turn((0, 12, 16))
@icon
def map_():
    p = PARCH(); xs = [-.92, -.31, .31, .92]
    for i in range(3):
        box(p, (.64, .07, 1.32), ((xs[i] + xs[i + 1]) / 2, 0, -.10), (0, 0, 22 * (-1) ** i), bevel=.02); box(mat('matte', ('#8fc46a', '#7ab8e0', '#e0a85a')[i]), (.44, .05, .84), ((xs[i] + xs[i + 1]) / 2, -.05, -.14), (0, 0, 22 * (-1) ** i), bevel=.02)
    tube(WOOD(), [(.24, -.40, -.30), (.24, -.40, 1.02)], .055, smooth=False); flat(RED(), [[(0, .32), (.74, .10), (0, -.16)]], .10, .05, (.26, -.40, .70)); tube(RED(), [(-.66, -.20, -.46), (-.34, -.22, -.12), (-.02, -.24, -.38), (.22, -.30, -.30)], .045); turn((0, 0, 0), (-.04, 0, -.06), .98)
adventure = None
@icon
def tower():
    s = mat('paint', '#b9b4cc', rough=.6, coat=.15); lathe(s, [(0, -1.0), (.58, -1.0), (.60, -.86), (.44, -.74), (.40, .16), (.54, .26), (.54, .44), (0, .44)], n=40); lathe(mat('paint', '#3a62d8'), [(.66, .42), (.62, .46), (.30, .92), (.02, 1.30), (0, 1.30)], n=40); ball(GOLD(), .09, (0, 0, 1.32)); w = mat('glow', '#ffd060', es=1.4)
    for z, a in ((-.10, -14), (-.52, 18)):
        flat(w, [[(-.09, -.14), (.09, -.14), (.09, .06), (.0, .16), (-.09, .06)]], .05, .015, (math.sin(math.radians(a)) * .42, -math.cos(math.radians(a)) * .42, z))
    flat(mat('paint', '#7a4a28'), [[(-.17, -.24), (.17, -.24), (.17, .10), (.0, .26), (-.17, .10)]], .08, .02, (0, -.50, -.78)); [box(s, (.16, .12, .14), (math.sin(t) * .50, -math.cos(t) * .50, .34), (0, 0, math.degrees(t)), bevel=.02) for t in np.linspace(-1.2, 1.2, 5)]; turn((0, 0, 0), (0, 0, -.16), .92)
@icon
def arena():
    for q in (-1, 1):
        o = [flat(STEEL(), [[(-.15, -.30), (-.15, .92), (0, 1.20), (.15, .92), (.15, -.30)]], .08, .05), box(GOLD(), (.66, .16, .15), (0, 0, -.36), bevel=.05), tube(mat('paint', '#2f62e8' if q < 0 else '#d8372b'), [(0, 0, -.42), (0, 0, -.82)], .09, smooth=False), ball(GOLD(), .14, (0, 0, -.92))]; turn((0, 45 * q, 0), (0, q * .10, -.02), .98, o)
    flat(GOLD(), svg('M12 2l8.500 3v6.500c0 5-3.500 8.500-8.500 10.500-5-2-8.500-5.500-8.500-10.500V5z', 1.02), .14, .06, (0, -.34, -.02)); flat(RED(), svg('M12 4.500l6 2.100v5c0 3.600-2.400 6.200-6 7.800-3.600-1.600-6-4.200-6-7.800v-5z', 1.02), .12, .04, (0, -.44, -.02))
@icon
def raid():
    m = mat('paint', '#8a3a5e'); d = mat('paint', '#5c2544'); ball(m, (.74, .66, .66), (0, 0, .06)); ball(m, (.52, .52, .34), (0, -.52, -.32)); ball(mat('matte', '#f0b070'), (.46, .46, .22), (0, -.52, -.50))
    for s in (-1, 1):
        tube(PARCH(), [(s * .42, .05, .52), (s * .74, .1, .82), (s * 1.02, .06, .72), (s * 1.04, -.04, .34)], .17, taper=[1, .85, .5, .04]); ball(mat('gem', '#ffc21e', es=.9), (.17, .10, .13), (s * .32, -.58, .12), (0, s * 22, 0)); ball(mat('paint', '#1c1020'), (.04, .06, .11), (s * .32, -.66, .12)); box(d, (.44, .22, .11), (s * .34, -.56, .28), (0, s * 22, 0), bevel=.05); ball(d, .055, (s * .16, -.98, -.20)); lathe(PARCH(), [(.07, 0), (.001, -.20)], (s * .26, -.90, -.42)); lathe(d, [(.14, 0), (.001, .34)], (s * .70, .1, -.10), (0, s * 100, 0))
    flat(d, [[(-.12, 0), (0, .36), (.12, 0)]], .10, .03, (0, -.1, .66)); turn((0, 0, 0), (0, 0, -.06), .94)
def chest_(open_):
    w = mat('paint', '#a55a26', rough=.45, coat=.4); g = GOLD(); box(w, (1.60, 1.0, .72), (0, 0, -.44), bevel=.06); [box(g, (.18, 1.06, .78), (x, 0, -.44), bevel=.04) for x in (-.66, .66)]; box(g, (1.66, 1.06, .12), (0, 0, -.10), bevel=.03)
    lid = [flat(w, [[(-.5, 0), (-.5, .16), (-.42, .34), (-.24, .46), (0, .50), (.24, .46), (.42, .34), (.5, .16), (.5, 0)]], 1.60, .02, (0, 0, 0), (0, 0, 90))] + [flat(g, [[(-.53, -.02), (-.53, .17), (-.44, .37), (-.25, .49), (0, .54), (.25, .49), (.44, .37), (.53, .17), (.53, -.02)]], .18, .03, (x, 0, 0), (0, 0, 90)) for x in (-.66, .66)]
    if open_:
        turn((-62, 0, 0), (0, .50, .26), 1, lid); turn((0, 0, 0), (0, 0, 0), 1, []); gl = mat('metal', '#ffd24a', rough=.2, )
        r = np.random.default_rng(3)
        for i in range(26):
            lathe(gl, [(0, -.04), (.17, -.04), (.19, 0), (.17, .04), (0, .04)], (r.uniform(-.56, .56), r.uniform(-.36, .30), r.uniform(-.02, .16)), (r.uniform(-50, 50), r.uniform(-40, 40), 0), n=20)
        ball(mat('gem', '#ff4a5a'), .15, (-.30, -.30, .22)); ball(mat('gem', '#3ab8ff'), .13, (.36, -.28, .20)); ball(mat('gem', '#5ae08a'), .12, (.06, -.36, .24))
    else:
        turn((0, 0, 0), (0, 0, -.04), 1, lid)
    box(g, (.32, .10, .34), (0, -.54, -.16), bevel=.05); box(mat('paint', '#2a1830'), (.07, .06, .13), (0, -.60, -.18), bevel=.02); turn((0, 0, 24)); turn((0, 0, 0), (0, 0, .02), .96)
@icon
def daily(): chest_(True)
@icon
def chest(): chest_(False)
@icon
def lock():
    tube(STEEL(), [(-.40, 0, 0), (-.40, 0, .50), (-.30, 0, .86), (0, 0, .98), (.30, 0, .86), (.40, 0, .50), (.40, 0, 0)], .12); box(GOLD(), (1.32, .46, 1.02), (0, 0, -.38), bevel=.14, seg=5); ball(INK(), (.15, .06, .15), (0, -.24, -.28)); box(INK(), (.12, .06, .34), (0, -.23, -.46), bevel=.02)
@icon
def open_():
    tube(STEEL(), [(.36, 0, 0), (.36, 0, .50), (.46, 0, .86), (.76, 0, .98), (1.06, 0, .86), (1.14, 0, .56)], .11); box(mat('metal', '#a9bad8', rough=.3), (1.32, .46, 1.02), (-.20, 0, -.38), bevel=.14, seg=5); ball(INK(), (.15, .06, .15), (-.20, -.24, -.28)); box(INK(), (.12, .06, .34), (-.20, -.23, -.46), bevel=.02); turn((0, 0, 0), (-.08, 0, 0), .92)
@icon
def enhance():
    k = IRON(); box(k, (1.0, .66, .26), (0, 0, -.80), bevel=.06); lathe(k, [(.0, -.70), (.36, -.70), (.26, -.46), (.34, -.26), (0, -.26)]); box(k, (1.20, .60, .34), (.06, 0, -.14), bevel=.07); lathe(k, [(.17, 0), (.13, .26), (.001, .56)], (-.52, 0, -.10), (0, -90, 0)); o = [box(mat('metal', '#d3def0', rough=.24), (.80, .42, .42), (0, 0, .0), bevel=.08), tube(WOOD(), [(0, 0, -.10), (0, 0, -1.06)], .085, smooth=False)]; turn((0, 52, 0), (-.18, -.1, .56), 1, o); s = mat('glow', '#ffd24a', es=2.4)
    for x, z, k_ in ((.36, .30, .30), (.62, .14, .20), (.10, .16, .16)):
        flat(s, [star(4, k_, k_ * .28)], .04, .01, (x, -.5, z))
@icon
def feather(): flat(WHITE(), svg('M21 2c.5 7-3 13.500-11.500 14.500L5 22l-1.700-1.300 4-6C6.500 7.500 12 2 21 2z', 2.0), .10, .05); tube(GOLD(), [(-.74, -.12, -.78), (-.2, -.14, -.1), (.55, -.12, .62)], .03)
@icon
def flame():
    o = 'M12 22C7 22 4 18.600 4 14.600c0-3.400 2-5.200 3.200-8 1.500.8 2.300 1.900 2.700 3.300C11.600 7.700 12.600 5 12 1.500c4.500 2.300 8 6.900 8 12.500 0 4.600-3.200 8-8 8z'; flat(mat('gem', '#ff5a1a', es=.45, e='#ff4a08'), svg(o, 2.1), .26, .10, seg=5); flat(mat('gem', '#ffa62a', es=.7, e='#ff9a18'), svg(o, 1.46), .12, .06, (0, -.22, -.24)); flat(mat('glow', '#fff2a0', es=1.2), svg(o, .84), .10, .04, (0, -.34, -.46))
@icon
def egg(): lathe(mat('paint', '#fff0d0'), [(max(1e-4, math.sin(i / 24 * math.pi)) * .74 * (1 + .16 * math.cos(i / 24 * math.pi)), -math.cos(i / 24 * math.pi) * .96) for i in range(25)]); [ball(mat('paint', c), (r, .08, r), (x, y, z)) for x, y, z, r, c in ((-.30, -.62, .22, .17, '#5ac07a'), (.34, -.66, -.16, .21, '#5ac07a'), (-.22, -.68, -.46, .13, '#5ac07a'), (.18, -.50, .60, .11, '#5ac07a'))]
def orb(c, d, e, name):
    def f():
        flat(GOLD(), [[(math.cos(i / 48 * TAU) * 1.0, math.sin(i / 48 * TAU) * 1.0) for i in range(48)]], .16, .10, (0, .10, 0)); lathe(mat('gem', c, c2=d, es=.25), [(0, .30), (.36, .27), (.62, .17), (.78, .02), (.80, -.05), (0, -.05)], (0, .0, 0), (90, 0, 0)); flat(mat('glow', '#fffdf4', es=.9), svg(e, 1.16), .10, .04, (0, -.32, 0))
    I[name] = f
EL = dict(fire=('#ff5a2a', '#b81e1a', G['fire']), water=('#3a9cff', '#1a4ac0', G['water']), wood=('#4ccf5e', '#1c7a3e', G['wood']), light=('#ffc53a', '#d07a14', G['light']), dark=('#a860f0', '#4a2390', G['dark']))
for k, (c, d, e) in EL.items():
    orb(c, d, e, k)
def badge(name):
    def f():
        flat(mat('metal', '#8fa2c8', rough=.3), svg('M12 1l9.500 5.500v11L12 23l-9.500-5.500v-11z', 2.05), .14, .08, (0, .1, 0)); flat(mat('paint', '#22305e'), svg('M12 3.200l7.600 4.400v8.800L12 20.800l-7.600-4.400V7.600z', 2.05), .10, .03, (0, 0, 0)); flat(mat('metal', '#fff3d0', rough=.22), svg(G[name], 1.12), .10, .035, (0, -.12, 0))
    I[name] = f
for k in ('guard', 'fighter', 'rogue', 'ranger', 'mage', 'healer'):
    badge(k)
def glyph(name, c='#fff4d8', kind='metal', key=None):
    def f(): flat(mat(kind, c, rough=.24) if kind == 'metal' else mat(kind, c), svg(G[key or name], 1.96), .16, .05, seg=4)
    I[name] = f
SKILLS = ('cleave', 'spin', 'dash', 'leap', 'volley', 'barrage', 'bolt', 'beam', 'nova', 'march', 'storm', 'heal', 'shield', 'rally', 'root', 'chain', 'meteor', 'flurry')
for k in SKILLS:
    glyph(k, '#fff2cc', 'paint')
for k in ('back', 'close', 'check', 'plus', 'pause', 'auto', 'speed', 'help', 'sound', 'up'):
    glyph(k, '#fff6e2', 'paint')


def make(name, size=CELL):
    reset(); I[name](); bpy.context.view_layer.update(); im = shoot(f'/tmp/ic_{name}_{os.getpid()}.png', size * 2, size * 2, span=2.62, el=16); os.remove(f'/tmp/ic_{name}_{os.getpid()}.png'); fl = name in SKILLS or name in ('back', 'close', 'check', 'plus', 'pause', 'auto', 'speed', 'help', 'sound', 'up'); im = grade(im, 1.15, 1.05); im = outline(im, 9 if not fl else 8, '#2a1840' if not fl else '#1c1436', shadow=5); return np.dstack([cv2.resize(im[..., :3] * im[..., 3:], (size, size), interpolation=cv2.INTER_AREA), cv2.resize(im[..., 3], (size, size), interpolation=cv2.INTER_AREA)])


if __name__ == '__main__':
    want = list(I) if len(sys.argv) < 2 or sys.argv[1] == 'all' else sys.argv[1].split(','); part = os.environ.get('PART'); tmp = os.environ.get('TMPD', '/tmp'); studio(36)
    if part:
        a, b = map(int, part.split('/')); want = want[a::b]
    for n in want:
        try:
            np.save(f'{tmp}/ic_{n}.npy', make(n))
        except Exception as e:
            print('ERR', n, e, flush=True)
    print('done', len(want))
