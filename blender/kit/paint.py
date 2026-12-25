"""손맵 페인터. 블렌더에서 구운 버퍼(위치, 노멀, AO, 볼록 모서리, 무늬 좌표) 위에 재질마다 붓질을 쌓는다."""
import numpy as np
import cv2
from scipy import ndimage as nd
from .geo import smooth, lerp, TAU


# ── 색 ─────────────────────────────────────────
def hexc(h):
    if not isinstance(h, str):
        return np.array(h, float)
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]])


def lab(c):
    c = np.asarray(c, float); l = np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
    return np.cbrt(l @ M1.T) @ M2.T


def rgb(o):
    l = (np.asarray(o) @ np.linalg.inv(M2).T) ** 3 @ np.linalg.inv(M1).T
    return np.clip(np.where(l <= 0.0031308, l * 12.92, 1.055 * np.maximum(l, 1e-9) ** (1 / 2.4) - 0.055), 0, 1)


def mix(a, b, t):
    t = np.asarray(t, float)
    return a + (b - a) * (t[..., None] if t.ndim else t)


def ramp(stops, t):
    xs = [s[0] for s in stops]; cs = np.array([s[1] for s in stops], float)
    return np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], -1)


CLEAN = [True]  # 몬스터는 맑게, 소품은 묵직하게 칠한다


def tone(base, t, warm=1.0, deep=0.56, lift=0.42):
    """기본색을 어두운 면은 보랏빛, 밝은 면은 노란빛으로 굴린다. t: 0 그늘, 0.5 본색, 1 빛."""
    o = lab(base); d, l = o.copy(), o.copy(); q = -0.35
    if CLEAN[0]:  # 밝은 색일수록 그늘을 얕게, 그늘은 채도를 올려 탁해지지 않게
        q = -0.10; deep = deep + (0.84 - deep) * smooth(0.45, 0.92, o[..., 0]) * 0.92 + 0.05; sat = 1.16
    else:
        sat = 1.0
    d[..., 0] = o[..., 0] * deep; d[..., 1] = o[..., 1] * 1.05 * sat + 0.018 * warm; d[..., 2] = o[..., 2] * 0.92 * sat - (0.036 if q < -0.2 else 0.026) * warm
    l[..., 0] = o[..., 0] + (0.985 - o[..., 0]) * lift; l[..., 1] = o[..., 1] * (0.86 if q < -0.2 else 0.95); l[..., 2] = o[..., 2] * (0.92 if q < -0.2 else 0.98) + 0.026 * warm
    t = np.asarray(t)[..., None]
    return rgb(np.where(t < 0.5, d + (o - d) * np.clip(t * 2, q, 1), o + (l - o) * np.clip(t * 2 - 1, 0, 1.25)))


# ── 잡음 ─────────────────────────────────────────
def _h(i, s):
    n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + (i[..., 2] * 2147483647 if i.shape[-1] > 2 else 0) + s * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 0xffffff


def noise(p, seed=0):
    """-1..1 값 잡음 (2차원 또는 3차원)."""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); D = p.shape[-1]; r = 0
    for c in range(1 << D):
        o = np.array([(c >> k) & 1 for k in range(D)]); w = np.prod(np.where(o, f, 1 - f), -1); r = r + w * _h(i + o, seed)
    return r * 2 - 1


def fbm(p, seed=0, oct=3):
    r, a = 0, 0.6
    for k in range(oct):
        r = r + noise(np.asarray(p) * 2**k, seed + k) * a; a *= 0.5
    return r


def cells(p, seed=0):
    """보로노이: (가장 가까운 거리, 두 번째와의 차이, 칸 난수)."""
    i = np.floor(p).astype(np.int64); D = p.shape[-1]; d1 = np.full(p.shape[:-1], 9.0); d2 = d1.copy(); idv = np.zeros(p.shape[:-1])
    for c in np.ndindex(*(3,) * D):
        q = i + np.array(c) - 1; o = np.stack([_h(q, seed + k * 57) for k in range(D)], -1); d = np.linalg.norm(q + 0.15 + o * 0.7 - p, axis=-1); r = _h(q, seed + 999)
        n = d < d1; d2 = np.where(n, d1, np.minimum(d2, d)); idv = np.where(n, r, idv); d1 = np.where(n, d, d1)
    return d1, d2 - d1, idv


def leaves(p, N, scale, seed=0, layers=3):
    """겹겹이 붙은 잎사귀: (맨 위 잎의 층 0..1, 잎맥에서의 거리, 잎 난수). 층이 높을수록 밝게 칠한다."""
    n = len(p); lv = np.zeros(n); rib = np.ones(n); rid = np.zeros(n); q = p * scale; dn = np.stack([N[:, 0] * N[:, 2], N[:, 1] * N[:, 2], N[:, 2] ** 2 - 1], -1); dn /= np.linalg.norm(dn, axis=1, keepdims=True) + 1e-6
    for L in range(layers):
        s = seed + L * 131; qq = q * (1 + .10 * L) + L * 3.7; i = np.floor(qq).astype(np.int64); best = np.full(n, 1.0)
        for c in np.ndindex(3, 3, 3):
            g = i + np.array(c) - 1; o = np.stack([_h(g, s + k * 57) for k in range(3)], -1); d = g + .1 + o * .8 - qq
            if not (np.abs(d).max(1) < 1.1).any():
                continue
            r = _h(g, s + 999); a = (r - .5) * 2.4; sd = np.cross(N, dn); ax = dn * np.cos(a)[:, None] + sd * np.sin(a)[:, None]; v = -(d * ax).sum(1); w = np.linalg.norm(d + ax * v[:, None], axis=1); t = np.clip((v + .72) / 1.44, 0, 1); hw = .40 * np.sin(np.pi * t ** .72) ** .85 + 1e-3; e = np.where((t > 0) & (t < 1), w / hw, 9.0); m = e < best; best = np.where(m, e, best); rib = np.where(m, w / .40, rib); rid = np.where(m, r, rid); lv = np.where(m, (L + 1) / layers - .18 * smooth(.62, 1.0, e) - .10 * (1 - t), lv)
    return lv, rib, rid


# ── 재질 ─────────────────────────────────────────
class Px:
    """한 부품에 속한 픽셀 묶음."""

    def __init__(s, B, idx, part, H):
        s.P, s.N, s.u, s.v = B['pos'][idx], B['nrm'][idx], B['par'][idx][:, 0], B['par'][idx][:, 1]
        a = B['ao'][idx]; s.cav, s.conv, s.ao = a[:, 0], a[:, 1], a[:, 2]
        s.part, s.H, s.seed = part, getattr(part, 'H', H), part.seed; s.gr = .20 if hasattr(part, 'H') else .09
        s.U, s.V = s.u * part.size[0], s.v * part.size[1]
        N = s.N
        s.lam = np.clip(N @ np.array([0.0, -0.50, 0.866]), -1, 1) * 0.5 + 0.5
        # 붓결: 길이 방향으로 늘어진 잡음으로 명암 경계를 흔든다
        k = part.opt.get('stroke', 26)
        s.br = fbm(np.stack([s.U * k * 2.4, s.V * k * 0.62], -1), s.seed, 2)
        s.grain = noise(np.stack([s.U * 190, s.V * 70], -1), s.seed + 5)
        s.lo = fbm(s.P * 5.5, s.seed + 9, 2)
        k_ = part.mat['k']; am = part.opt.get('aomin')
        if am:  # 움직이면 드러나는 이음매에는 그늘을 옅게 굽는다
            s.ao = am + (1 - am) * s.ao; s.cav = am + (1 - am) * s.cav
        if hasattr(part, 'H'):  # 소품: 모서리 빛을 줄이고, 여러 번 옮겨 쓰는 부품은 자리에 상관없이 고르게 밝힌다
            s.conv = s.conv * (0.45 if k_ == 'metal' else 0.8)
            if getattr(part, 'first', False):
                s.lam = 0.42 + 0.34 * s.v + 0.10 * (s.u > 0.5); s.ao = np.ones_like(s.ao); s.cav = np.ones_like(s.cav); s.gr = 0
        if k_ in ('hair', 'straw'):  # 머리채는 서로 덮으며 겹친다. 가려진 속면이 비쳐도 얼룩지지 않게 음영을 눅인다
            s.ao = 0.50 + 0.50 * s.ao; s.cav = 0.55 + 0.45 * s.cav
        if part.name == 'head' and k_ in ('skin', 'fur', 'wax', 'leaf', 'scale'):  # 얼굴은 맑게
            f = 0.55; s.ao = 1 - (1 - s.ao) * f; s.cav = 1 - (1 - s.cav) * f; s.br = s.br * 0.45; s.lo = s.lo * 0.3
        if part.solid and not part.mat['k'] in ('fur', 'hair'):  # 얇은 판의 끝은 닳아 밝다
            d = np.minimum(s.v, 1 - s.v) * part.size[1]; s.conv = np.maximum(s.conv, 0.8 * (1 - smooth(0.0025, 0.006, d)))

    def light(s, k=1.0, br=0.085):
        """부드러운 계단 명암. 0..1"""
        if CLEAN[0]:
            t = 0.53 + (s.lam - 0.52) * 1.02 * k + s.br * br * 0.45 + s.lo * 0.018 - (1 - s.ao) * 0.40 - (1 - smooth(0.25, 0.9, s.cav)) * 0.10 - s.gr * (1 - np.clip(s.P[:, 2] / s.H, 0, 1)); q = t * 4.0; f = np.floor(q); return (f + smooth(0.10, 0.90, q - f)) / 4.0 * 0.5 + t * 0.5
        t = 0.5 + (s.lam - 0.54) * 1.12 * k + s.br * br + s.lo * 0.045
        t = t - (1 - s.ao) * 0.62 - (1 - smooth(0.25, 0.9, s.cav)) * 0.20
        t = t - s.gr * (1 - np.clip(s.P[:, 2] / s.H, 0, 1))
        n = 5.0; q = t * n; f = np.floor(q); return (f + smooth(0.22, 0.78, q - f)) / n * 0.6 + t * 0.4

    def edge(s, lo=0.30, hi=0.62):
        return smooth(lo, hi, s.conv + s.br * 0.05)


def border(px, w, sides='uv', closed=False):
    """가장자리에서 실제 거리 w 안쪽이면 1."""
    U, V = px.part.size; d = np.full(px.u.shape, 9.0)
    if 'u' in sides:
        d = np.minimum(d, np.minimum(px.u, 1 - px.u) * U)
    if 'v' in sides:
        d = np.minimum(d, np.minimum(px.v, 1 - px.v) * V)
    if '0' in sides:
        d = np.minimum(d, px.v * V)
    if '1' in sides:
        d = np.minimum(d, (1 - px.v) * V)
    if 'l' in sides:
        d = np.minimum(d, px.u * U)
    if 'r' in sides:
        d = np.minimum(d, (1 - px.u) * U)
    return d, 1 - smooth(w * 0.88, w, d)


def metal_col(px, base, k=1.0, gold=False):
    n = px.N; r = n[:, 2] * 0.80 - n[:, 1] * 0.42; r = r + px.br * 0.07 + px.lo * 0.05
    t = np.interp(r, [-0.9, -0.42, -0.12, 0.10, 0.30, 0.46, 0.60, 0.78, 0.92, 1.0], [0.08, 0.17, 0.33, 0.27, 0.43, 0.55, 0.49, 0.74, 0.96, 0.84])
    if CLEAN[0]:  # 반사 대비를 눅이고 흠집과 때를 뺀다
        r = n[:, 2] * 0.80 - n[:, 1] * 0.42 + px.br * 0.03; t = np.interp(r, [-0.9, -0.42, -0.12, 0.10, 0.30, 0.46, 0.60, 0.78, 0.92, 1.0], [0.16, 0.26, 0.40, 0.36, 0.48, 0.58, 0.54, 0.78, 0.98, 0.86]) - (1 - px.ao) * 0.34 - (1 - smooth(0.2, 0.85, px.cav)) * 0.12; c = tone(base, t * k, warm=1.25 if gold else 0.5, deep=0.50, lift=0.76); return mix(c, tone(base, np.full(len(t), 1.2), lift=0.88), px.edge() * 0.75)
    t = t - (1 - px.ao) * 0.55 - (1 - smooth(0.2, 0.85, px.cav)) * 0.25 + px.grain * 0.018
    c = tone(base, t * k, warm=1.35 if gold else 0.7, deep=0.42, lift=0.72)
    e = px.edge(); c = mix(c, tone(base, np.full(len(t), 1.2), deep=0.4, lift=0.85), e * 0.72)
    scr = (noise(np.stack([px.U * 60, px.V * 260], -1), px.seed + 77) > 0.72) * smooth(0.2, 0.6, noise(px.P * 9, px.seed + 3))
    return mix(c, c * 0.8, scr * 0.5)


def gem_col(px, c, c2=None, c3=None):
    a, b = hexc(c), hexc(c2 or '#ffffff'); n = px.N; t = np.clip(0.42 + n[:, 2] * 0.30 - n[:, 1] * 0.25 + px.br * 0.05, 0, 1)
    dk = hexc(c3) if c3 else rgb(lab(a) * [0.66, 1.05, 1.05]); o = ramp([(0, dk), (0.45, a), (0.8, mix(a, b, 0.6)), (1, b)], t)
    return mix(o, b, smooth(0.45, 0.9, px.conv) * 0.6)


def kind_col(px, m):
    k, c = m['k'], hexc(m['c']); c2 = m.get('c2'); c2 = None if c2 is None or isinstance(c2, str) and not c2 else hexc(c2); c3 = m.get('c3'); o = px.part.opt; n = len(px.u); S = px.seed
    t = px.light(); U, V = px.U, px.V
    if k == 'skin':
        if o.get('clean', True):  # 맑은 살결: 분홍 그늘과 흰 빛 두 단계로만 칠한다
            L = lab(c); l = 0.5 + 0.5 * (px.N @ np.array([0.0, -0.42, 0.907])) - (1 - px.ao) * 0.30; sh = rgb(L * [0.84, 1.25, 1.10] + [0, 0.030, 0.008]); r = mix(sh, c, smooth(0.16, 0.58, l)); return mix(r, rgb(L * [1, 0.7, 0.8] + [0.035, 0, 0.004]), smooth(0.70, 1.0, l) * 0.5)
        L = px.light(0.92, 0.05); r = tone(c, L * 0.9 + 0.09, warm=0.4, deep=0.66, lift=0.40)
        warm = np.clip((0.62 - L) * 2.2, 0, 1) * np.clip((L - 0.06) * 3, 0, 1); r = mix(r, r * [1.05, 0.88, 0.86], warm * 0.75)
        return mix(r, tone(c, np.full(n, 0.95)), px.edge(0.42, 0.8) * 0.22)
    if k in ('cloth', 'stripe', 'quarter'):
        b = np.broadcast_to(c, (n, 3)).copy()
        if k == 'stripe':
            f = o.get('stripes', 8); w = smooth(0.42, 0.5, np.abs((px.u * f + 0.25) % 1 - 0.5) * 2 + px.br * 0.03); b = mix(b, c2, w)
        if k == 'quarter':
            q = (np.floor(px.u * o.get('qu', 4)) + np.floor(px.v * o.get('qv', 1) * 0.9999)) % 2; b = mix(b, c2, q)
        r = tone(b, t, deep=0.50, lift=0.46)
        r = mix(r, tone(b, np.full(n, 0.93)), px.edge(0.34, 0.75) * 0.42)
        weave = noise(np.stack([U * 260, V * 260], -1), S); return r * (1 + weave * 0.022)[:, None]
    if k == 'metal':
        return metal_col(px, c)
    if k == 'leather':
        mot = fbm(np.stack([U * 34, V * 34], -1), S, 3) * (0.35 if CLEAN[0] else 1); r = tone(c, t + mot * 0.11, deep=0.46, lift=0.40)
        wr = smooth(0.55, 0.8, noise(np.stack([U * 22, V * 85], -1), S + 4)); r = mix(r, r * 0.80, wr * (0.10 if CLEAN[0] else 0.35))
        return mix(r, tone(c2 if c2 is not None else c, np.full(n, 0.72)), px.edge(0.28, 0.62) * 0.68)
    if k == 'hair' and o.get('clean'):
        return hair_col(px, c, c2)
    if k in ('hair', 'straw'):
        f = o.get('strand', 1.0); s1 = noise(np.stack([U * 95 * f, V * 5], -1), S); s2 = noise(np.stack([U * 230 * f, V * 9], -1), S + 1); lob = noise(np.stack([U * 34 * f, V * 2.4], -1), S + 2)
        tip = c2 if c2 is not None else tone(c[None], np.array([0.85]))[0]
        b = mix(np.broadcast_to(c, (n, 3)), tip, np.clip(smooth(0.42, 1.05, px.v) * 0.62 + lob * 0.12, 0, 1))
        r = tone(b, t * 0.94 + s1 * 0.11 + s2 * 0.05 + lob * 0.07 - 0.12 * (1 - smooth(0, 0.22, px.v)) * o.get('root', 1), deep=0.46, lift=0.46)
        if k == 'hair':  # 머리카락 광택 띠
            h = px.N[:, 2] * 0.8 - px.N[:, 1] * 0.45 + s1 * 0.09 + lob * 0.05; g = smooth(0.60, 0.70, h) * (1 - smooth(0.80, 0.93, h)); r = mix(r, tone(tip, np.full(n, 1.12), lift=0.62), g * 0.55)
        else:
            r = mix(r, tone(b, np.full(n, 0.2)), smooth(0.5, 0.75, s1) * 0.35)
        return mix(r, tone(tip, np.full(n, 0.98)), px.edge(0.34, 0.72) * 0.42)
    if k == 'fur':
        fu = o.get('fur', 1.0); q = np.stack([U * 62 * fu, V * 15 * fu], -1); w = noise(np.stack([U * 14, V * 8], -1), S + 3) * 0.8; q[:, 0] += w * 2
        s1 = noise(q, S); s2 = noise(q * [2.6, 1.7], S + 1); tuft = noise(np.stack([U * 20 * fu, V * 11 * fu], -1), S + 2)
        b = np.broadcast_to(c, (n, 3)).copy(); bel = o.get('belly')
        if c2 is not None:
            b = mix(b, c2, np.clip(tuft * 0.22 + s1 * 0.10, 0, 0.35))
            if bel is not None:
                b = mix(b, c2, np.clip(bel(px) + s1 * 0.22 * (bel(px) > 0.03), 0, 1))
        fk = 0.40 if CLEAN[0] else 1.0; r = tone(b, t * 0.95 + (s1 * 0.12 + s2 * 0.05 + tuft * 0.09) * fk, deep=0.50, lift=0.42)
        return mix(r, tone(b, np.full(n, 0.98)), px.edge(0.36, 0.8) * 0.35)
    if k == 'scale':
        sc = o.get('cell', 0.055); x, y = U / sc, V / sc * 1.35; best = np.zeros(n); d = np.full(n, 9.0); idv = np.zeros(n); yy = np.zeros(n)
        for r0 in (1, 0, -1):  # 기와처럼 겹친 비늘
            row = np.floor(y) + r0; xs = x + (row % 2) * 0.5; ce = np.floor(xs) + 0.5; dx = xs - ce; dy = (y - row); dd = np.sqrt((dx * 1.75) ** 2 + ((dy - 0.05) * 0.86) ** 2 * (1 + 0.0 * dy)); ins = (dd < 1.0) & (dy > 0) & (best == 0)
            d = np.where(ins, dd, d); yy = np.where(ins, dy, yy); idv = np.where(ins, _h(np.stack([ce.astype(np.int64), row.astype(np.int64)], -1), S), idv); best = np.where(ins, 1, best)
        d = np.clip(d, 0, 1); b = mix(np.broadcast_to(c, (n, 3)), c2 if c2 is not None else c, np.clip((idv - 0.62) * 0.9, 0, 0.35)); bel = o.get('belly')
        if bel is not None and c2 is not None:
            b = mix(b, c2, bel(px))
        fk = 0.55 if CLEAN[0] else 1.0; r = tone(b, t * 0.92 + 0.06 + ((0.5 - d) * 0.30 + (idv - 0.5) * 0.10 - smooth(0.80, 1.0, d) * 0.34) * fk, deep=0.42, lift=0.46)
        return mix(r, tone(b, np.full(n, 1.05)), np.clip(smooth(0.60, 0.74, d) * (1 - smooth(0.78, 0.86, d)) * smooth(0.45, 0.7, t) * 0.55 + px.edge(0.36, 0.8) * 0.3, 0, 1))
    if k == 'feather':
        ln, wd = o.get('flen', 0.12), o.get('fwid', 0.05); x, y = U / wd, V / ln * 1.7; done = np.zeros(n, bool); d = np.ones(n); dxs = np.zeros(n); idv = np.zeros(n); tip = np.zeros(n)
        for r0 in (0, -1, -2):
            row = np.floor(y) + r0; xs = x + (row % 2) * 0.5; ce = np.floor(xs) + 0.5; dx = xs - ce; dy = (y - row) / 1.7; w = 0.60 * np.sqrt(np.clip(1 - np.clip(dy, 0, 1) ** 3, 0, 1)); ins = (np.abs(dx) < w) & (dy >= 0) & (dy < 1) & ~done
            d = np.where(ins, np.abs(dx) / np.maximum(w, 1e-3), d); dxs = np.where(ins, dx, dxs); tip = np.where(ins, dy, tip); idv = np.where(ins, _h(np.stack([ce.astype(np.int64), row.astype(np.int64)], -1), S), idv); done |= ins
        b = mix(np.broadcast_to(c, (n, 3)), c2 if c2 is not None else c, np.clip(smooth(0.45, 1.0, tip) * 0.55 + (idv - 0.5) * 0.25, 0, 1)); barb = noise(np.stack([dxs * 6 + tip * 26, dxs * 3], -1), S)
        r = tone(b, t * 0.92 + 0.04 + (idv - 0.5) * (0.06 if CLEAN[0] else 0.12) + barb * (0.02 if CLEAN[0] else 0.05) - smooth(0.72, 1, d) * (0.15 if CLEAN[0] else 0.22) + (1 - smooth(0.02, 0.10, np.abs(dxs))) * 0.12, deep=0.46, lift=0.46)
        return mix(r, tone(b, np.full(n, 1.0)), px.edge(0.32, 0.7) * 0.4)
    if k in ('wood', 'bark'):
        g = fbm(np.stack([U * 55, V * 4.5], -1), S, 3); fine = noise(np.stack([U * 170, V * 9], -1), S + 6); r = tone(c, t + g * 0.16 + fine * 0.05, deep=0.42, lift=0.38)
        if k == 'bark':
            d1, d2, idv = cells(np.stack([U * 24, V * 7.5], -1) + noise(np.stack([U * 30, V * 30], -1), S)[:, None] * 0.25, S); cr = 1 - smooth(0.04, 0.20, d2); r = mix(tone(np.broadcast_to(c, (n, 3)), t + (idv - 0.5) * 0.22 + g * 0.14, deep=0.40), tone(c, np.full(n, -0.12)), cr * 0.85)
        else:
            r = mix(r, tone(c2 if c2 is not None else c, np.full(n, 0.2)), smooth(0.38, 0.55, g) * 0.45)
        if k == 'bark' and c2 is not None:
            mo = smooth(0.05, 0.4, fbm(px.P * 8, S + 8, 3) + px.N[:, 2] * 0.55 - 0.25); r = mix(r, tone(c2, t + noise(px.P * 60, S) * 0.16), mo * 0.9)
        return mix(r, tone(c, np.full(n, 0.95)), px.edge(0.32, 0.66) * 0.55)
    if k in ('leaf', 'foliage'):
        tip = c2 if c2 is not None else tone(c[None], np.array([0.9]))[0]
        if k == 'leaf' and not o.get('clump'):
            x = np.abs(px.u - 0.5) * 2; vein = 1 - smooth(0.0, 0.07, x); sv = np.abs(((px.v * 7 - x * 1.5) % 1) - 0.5) * 2; sv = smooth(0.80, 0.98, sv) * smooth(0.02, 0.2, 1 - x)
            b = mix(np.broadcast_to(c, (n, 3)), tip, np.clip(smooth(0.3, 1.1, px.v) * 0.6 + smooth(0.75, 1, x) * 0.3, 0, 1)); r = tone(b, t + 0.10 * np.cos(sv * 3) - 0.03 + px.br * 0.05, deep=0.46, lift=0.42)
            return mix(mix(r, tone(tip, np.full(n, 0.95)), np.clip(vein + sv * 0.55, 0, 1) * 0.6), tone(tip, np.full(n, 1.0)), px.edge(0.3, 0.7) * 0.4)
        if o.get('leaves'):
            lv, rib, idv = leaves(px.P, px.N, o['leaves'], S); b = mix(np.broadcast_to(c, (n, 3)), tip, np.clip(idv * 0.45 + (lv - 0.6) * 0.5, 0, 0.75)); r = tone(b, t * 0.80 - 0.20 + lv * 0.58 + (idv - 0.5) * 0.10, deep=0.40, lift=0.46); return mix(r, tone(tip, np.full(n, 0.95)), (1 - smooth(0.05, 0.13, rib)) * (lv > 0.5) * 0.30)
        d1, d2, idv = cells(px.P * o.get('leafy', 17), S); b = mix(np.broadcast_to(c, (n, 3)), tip, idv ** 1.6 * 0.75); return tone(b, t + (0.45 - d1) * 0.42 - (1 - smooth(0, 0.14, d2)) * 0.28, deep=0.40, lift=0.44)
    if k == 'bone':
        r = tone(c, px.light(1.0, 0.05) * 0.95 + 0.06 + fbm(px.P * 16, S, 2) * 0.07, warm=0.3, deep=0.44, lift=0.42); d1, d2, _ = cells(px.P * 7 + noise(px.P * 24, S)[:, None] * 0.3, S); cr = (1 - smooth(0.0, 0.035, d2)) * smooth(0.0, 0.5, noise(px.P * 3, S + 2)); r = mix(r, tone(c, np.full(n, 0.02)), cr * 0.6)
        r = mix(r, r * [0.86, 0.72, 0.56], (1 - smooth(0.2, 0.9, px.cav)) * 0.7); return mix(r, tone(c, np.full(n, 1.1)), px.edge(0.34, 0.7) * 0.5)
    if k == 'stone':
        q = px.P * 9; f = fbm(q, S, 4); d1, d2, idv = cells(px.P * 5.5 + noise(px.P * 13, S)[:, None] * 0.35, S + 1); r = tone(np.broadcast_to(c, (n, 3)), t + f * 0.20 + (idv - 0.5) * 0.14, warm=0.6, deep=0.44, lift=0.40); r = mix(r, tone(c, np.full(n, -0.1)), (1 - smooth(0.01, 0.06, d2)) * 0.62)
        r = mix(r, tone(c, np.full(n, 1.0)), px.edge(0.28, 0.6) * 0.62)
        if c2 is not None:
            mo = smooth(0.12, 0.42, fbm(px.P * 7, S + 8, 3) + px.N[:, 2] * 0.5 - 0.22); r = mix(r, tone(c2, t + noise(px.P * 70, S) * 0.18, deep=0.5), mo * 0.85)
        return r
    if k in ('brick', 'block'):  # 세상 좌표로 쌓은 벽돌과 다듬돌
        w, h = (0.150, 0.066) if k == 'brick' else (0.235, 0.125); w, h = o.get('course', (w, h)); N = np.abs(px.N); hz = N[:, 2] > 0.72; a = np.where(N[:, 0] > N[:, 1], px.P[:, 1], px.P[:, 0]); y = np.where(hz, px.P[:, 1], px.P[:, 2]); wob = noise(px.P * 11, S) * 0.006; y = (y + wob) / h; row = np.floor(y); x = (a + wob) / w + 0.5 * (row % 2) + _h(np.stack([row.astype(np.int64)] * 2, -1), S) * 0.3; col_ = np.floor(x); idv = _h(np.stack([col_.astype(np.int64), row.astype(np.int64)], -1), S); fx, fy = x - col_, y - row
        d = np.minimum(np.minimum(fx, 1 - fx) * w, np.minimum(fy, 1 - fy) * h); b = mix(np.broadcast_to(c, (n, 3)), c2 if c2 is not None else c, np.clip((idv - 0.70) * 2.2, 0, 0.6)); f = fbm(px.P * 10, S, 3); r = tone(b, t * 0.95 + (idv - 0.5) * 0.20 + f * 0.13 + (fy - 0.5) * 0.10, warm=0.7, deep=0.44, lift=0.40)
        r = mix(r, tone(b, np.full(n, 0.92)), smooth(0.70, 0.95, fy) * (1 - smooth(0.005, 0.0085, np.abs(d - 0.0085))) * 0.45); r = mix(r, tone(c, np.full(n, -0.08)), (1 - smooth(0.0035, 0.0075, d + f * 0.0015)) * 0.80); return mix(r, tone(c, np.full(n, 0.98)), px.edge(0.28, 0.6) * 0.5)
    if k == 'shingle':
        w, h = o.get('course', (0.080, 0.075)); x, y = U / w, V / h; row = np.floor(y); xs = x + (row % 2) * 0.5; ce = np.floor(xs); fx, fy = xs - ce, y - row; idv = _h(np.stack([ce.astype(np.int64), row.astype(np.int64)], -1), S); rd = fy - 0.22 * (np.abs(fx - 0.5) * 2) ** 2.6; low = rd < 0.0; d = np.minimum(np.minimum(fx, 1 - fx) * w, np.abs(rd) * h)
        b = mix(np.broadcast_to(c, (n, 3)), c2 if c2 is not None else c, np.clip((idv - 0.55) * 1.3, 0, 0.6)); r = tone(b, t * 0.92 + (idv - 0.5) * 0.22 + 0.10 - fy * 0.22 + noise(np.stack([U * 60, V * 12], -1), S) * 0.07, deep=0.42, lift=0.42); r = mix(r, tone(b, np.full(n, 1.0)), (1 - smooth(0.006, 0.013, np.abs(rd * h - 0.010))) * 0.5); return mix(r, tone(c, np.full(n, -0.1)), np.clip((1 - smooth(0.002, 0.0055, d)) + low * 0.35, 0, 1) * 0.78)
    if k in ('glow', 'flat'):
        if k == 'flat':
            return tone(c, t * 0.9 + 0.1)
        if o.get('flame'):
            b, w = hexc(c), hexc(m.get('c2') or '#fff'); d = hexc(c3) if c3 else b * [1, .5, .3]; f = px.v + noise(np.stack([U * 26, V * 9], -1), S) * 0.13
            return ramp([(0, w), (0.28, mix(w, b, 0.35)), (0.55, b), (0.9, d), (1.1, d * 0.9)], np.clip(f + (0.5 - np.abs(px.N[:, 1])) * 0.25, 0, 1.1))
        return gem_col(px, m['c'], m.get('c2'), c3)
    if k in ('crystal', 'ice'):
        hi = c2 if c2 is not None else hexc('#ffffff'); d1, d2, idv = cells(px.P * o.get('facet', 7), S); r = tone(np.broadcast_to(c, (n, 3)), t * 0.85 + 0.12 + (idv - 0.5) * (0.42 if k == 'ice' else 0.22), warm=0.3, deep=0.56, lift=0.5)
        r = mix(r, hi, np.clip((1 - smooth(0.0, 0.05, d2)) * (0.5 if k == 'ice' else 0.18) + px.edge(0.28, 0.6) * 0.7 + smooth(0.82, 0.95, px.N[:, 2] * 0.7 - px.N[:, 1] * 0.6) * 0.6, 0, 0.9)); return r
    if k == 'wax':
        L = px.light(0.75, 0.03); r = tone(c, L * 0.8 + 0.20, warm=0.2, deep=0.68, lift=0.55); r = mix(r, r * [1.04, 0.90, 0.76], np.clip(0.75 - L, 0, 1) * 0.8); g = px.N[:, 2] * 0.55 - px.N[:, 1] * 0.75 + px.br * 0.03; return mix(r, c2 if c2 is not None else hexc('#fffaf0'), np.clip(smooth(0.86, 0.95, g) * 0.65 + px.edge(0.36, 0.7) * 0.35, 0, 1))
    if k == 'membrane':
        ribs = o.get('ribs', 4); x = np.abs(((px.u * ribs) % 1) - 0.5) * 2; vein = smooth(0.90, 0.985, x); sv = smooth(0.86, 0.99, np.abs(((px.v * 5 + x * 0.8 + noise(np.stack([U * 9, V * 9], -1), S) * 0.3) % 1) - 0.5) * 2) * 0.35; hi = c2 if c2 is not None else c
        r = tone(mix(np.broadcast_to(c, (n, 3)), hi, smooth(0.35, 1.05, px.v) * 0.35), t + (0.5 - x) * 0.18 + px.br * 0.05, deep=0.46, lift=0.4); return mix(r, tone(hi, t + 0.2), np.clip(vein * 0.8 + sv, 0, 1) * 0.75)
    if k == 'cap':
        d1, d2, idv = cells(np.stack([px.P[:, 0], px.P[:, 1], px.P[:, 2] * 0.6], -1) * o.get('spots', 5.2), S); r = tone(c, t, deep=0.48, lift=0.42); sp = 1 - smooth(0.24, 0.29, d1 + px.br * 0.02 + (idv < 0.35) * 0.09); return mix(r, tone(c2, t * 0.8 + 0.22), sp)
    if k == 'lava':
        d1, d2, idv = cells(px.P * 6 + noise(px.P * 14, S)[:, None] * 0.3, S); g = 1 - smooth(0.02, 0.34, d2 + fbm(px.P * 12, S, 2) * 0.1); hot = ramp([(0, hexc(c3 or '#c02a08') * 0.55), (0.35, hexc(c3 or '#e04a10')), (0.7, c), (1, c2 if c2 is not None else hexc('#ffe080'))], np.clip(g * 1.0 + 0.12 + (idv - 0.5) * 0.3, 0, 1)); return hot
    if k == 'plaster':
        r = tone(c, px.light(0.9, 0.04) * 0.9 + 0.1 + fbm(px.P * 18, S, 2) * 0.05, warm=0.3, deep=0.56, lift=0.42); d1, d2, _ = cells(px.P * 5 + noise(px.P * 20, S)[:, None] * 0.25, S); return mix(r, r * 0.62, (1 - smooth(0, 0.028, d2)) * smooth(-0.1, 0.4, noise(px.P * 3.3, S + 4)) * 0.7)
    if k == 'glass':
        d1, d2, idv = cells(np.stack([U, V], -1) * o.get('pane', 16), S); b = ramp([(0, c), (0.34, c), (0.36, c2), (0.68, c2), (0.7, hexc('#f0c050')), (0.86, hexc('#f0c050')), (0.88, hexc('#4aa870')), (1, hexc('#4aa870'))], idv); r = tone(b, 0.55 + (0.4 - d1) * 0.6 + t * 0.2, lift=0.6); return mix(r, hexc('#231c26'), 1 - smooth(0.06, 0.13, d2))
    return tone(c, t)


def hair_col(px, c, c2=None):
    """매끈한 머리카락: 뿌리는 짙고 끝은 밝게, 가는 결 몇 가닥, 머리 전체를 한 바퀴 도는 윤기 띠."""
    o = px.part.opt; S = px.seed; L = lab(c); dk = rgb(L * [0.60, 1.10, 1.10] + [0, 0.012, -0.014]); md = rgb(L * [0.82, 1.08, 1.06] + [0, 0.005, -0.006]); lt = rgb(L * [1.0, 0.86, 0.92] + [0.075, 0, 0.004]); tip = c2 if c2 is not None else lt; gl = rgb(lab(tip) * [1.0, 0.45, 0.55] + [0.12, 0, 0.008])
    d = (px.P - px.part.hc) / px.part.R; q = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); el = np.degrees(np.arcsin(np.clip(q[:, 2], -1, 1))); az = np.arctan2(q[:, 0], -q[:, 1]); wh = o.get('whorl')
    l = 0.5 + 0.5 * (px.N @ np.array([0.0, -0.40, 0.917])) - (1 - px.ao) * 0.26; t = np.clip(1 - px.v, 0, 1) if wh else px.v
    b = mix(np.broadcast_to(c, (len(px.u), 3)), tip, smooth(0.40, 1.05, t) * (0.25 if wh else 0.72)); r = mix(np.broadcast_to(md, b.shape), b, smooth(0.26, 0.60, l)); r = mix(r, dk, (1 - smooth(0.10, 0.34, l)) * 0.85)
    k = (az * wh * 1.6) if wh else px.u * 17.0; s1 = noise(np.stack([k + 0.6 * np.sin(t * 3 + S), t * 1.3 + S * .37], -1), S); r = mix(r, md, smooth(0.42, 0.62, s1) * 0.55); r = mix(r, mix(b, lt, 0.6), smooth(0.40, 0.62, -s1) * 0.40)
    if not wh:
        r = mix(r, dk, (1 - smooth(0.0, 0.16, t)) * 0.35)
    zz = 4.2 * np.abs(((az * 3.1 + S * 0.21) % 1) - 0.5) * 2 + 3.0 * s1; g = np.exp(-((el - 40 - zz) / 5.0) ** 2) * smooth(0.40, 0.62, l) * (np.linalg.norm(d, axis=1) < 1.5) * (1 - 0.35 * smooth(0.1, 0.5, s1)); return mix(r, gl, np.clip(g * 0.85, 0, 1))


def finish(px, col, m):
    """테두리 장식, 바느질, 징, 큰 음영 정리."""
    o = px.part.opt; tr = o.get('trim')
    if tr:
        for q in (tr if isinstance(tr, list) else [tr]):
            d, w = border(px, q.get('w', 0.02), q.get('sides', 'uv')); mm = q.get('m') or dict(k='metal', c=m.get('c2') or '#d8b45c')
            tc = metal_col(px, hexc(mm['c']), gold=True) if mm['k'] == 'metal' else tone(hexc(mm['c']), px.light() + 0.05)
            if q.get('style') == 'braid':
                s = (px.U + px.V) / q.get('w', 0.02) * 1.1; z = np.abs((s % 1) - 0.5) * 2; tc = mix(tc, tc * 0.55, smooth(0.72, 0.95, z) * 0.8)
            if q.get('style') == 'dots':
                s = ((px.U + px.V) / q.get('w', 0.02) * 0.55) % 1 - 0.5; e = (d / q.get('w', 0.02) - 0.5) * 0.9; tc = mix(tc, tone(hexc(q.get('dot', '#7a2a24')), px.light() + 0.2), 1 - smooth(0.16, 0.22, np.hypot(s, e)))
            line = smooth(q.get('w', 0.02) * 0.95, q.get('w', 0.02) * 1.0, d) * (1 - smooth(q.get('w', 0.02) * 1.08, q.get('w', 0.02) * 1.32, d)); col = mix(col, col * 0.45, line * 0.8); col = mix(col, tc, w)
    st = o.get('stitch')
    if st:
        d, _ = border(px, st, o.get('stitch_sides', 'uv')); s = ((px.U + px.V) / 0.016) % 1; z = (1 - smooth(0.0016, 0.0032, np.abs(d - st))) * smooth(0.12, 0.2, s) * (1 - smooth(0.62, 0.7, s)); col = mix(col, tone(hexc(o.get('stitch_c', '#e8c890')), px.light() + 0.12), z * 0.85)
    tp = o.get('top')
    if tp:  # 위를 보는 면에 쌓인 눈·이끼·먼지
        a = smooth(0.30, 0.46, px.N[:, 2] * tp[1] + fbm(px.P * 9, px.seed + 21, 2) * 0.16 - 0.12); col = mix(col, tone(hexc(tp[0]), px.light(0.7) * 0.7 + 0.30, deep=0.62), a)
    f = o.get('over')
    if f:
        col = f(px, col)
    return col


def kuwahara(img, mask, r=3, amt=0.75):
    """붓으로 뭉개 칠한 듯 면을 정리하면서 경계는 살린다."""
    f = img.astype(np.float32); k = r + 1; best = np.full(f.shape[:2], 1e9, np.float32); out = f.copy(); g = f.mean(-1)
    for dy, dx in ((0, 0), (0, r), (r, 0), (r, r)):
        an = (k - 1 - dx if dx else 0, k - 1 - dy if dy else 0); an = ((r if dx else 0), (r if dy else 0))
        m = cv2.blur(f, (k, k), anchor=an, borderType=cv2.BORDER_REPLICATE); g1 = cv2.blur(g, (k, k), anchor=an, borderType=cv2.BORDER_REPLICATE); g2 = cv2.blur(g * g, (k, k), anchor=an, borderType=cv2.BORDER_REPLICATE); v = g2 - g1 * g1; w = v < best
        out[w] = m[w]; best = np.where(w, v, best)
    return f + (out - f) * amt


def dilate(img, mask):
    """섬 바깥을 가장 가까운 색으로 채워 밉맵에서 이음매가 새지 않게 한다."""
    i = nd.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return img[i[0], i[1]]


def paint(B, parts, H, brush=2, only=None):
    size = B['pid'].shape[0]; img = np.zeros((size, size, 3)); glow = np.zeros((size, size)); mask = B['pid'] > 0; sharp = np.zeros((size, size), bool)
    order = np.argsort(B['pid'], axis=None); pid = B['pid'].ravel()[order]
    for i, p in enumerate(parts):
        a, b = np.searchsorted(pid, [i + 1, i + 2]); q = order[a:b]
        if len(q) == 0:
            continue
        idx = np.unravel_index(q, (size, size)); px = Px(B, idx, p, H); c = finish(px, kind_col(px, p.mat), p.mat); ti = p.opt.get('tone')
        if ti:
            c = c * ti
        img[idx] = np.clip(c, 0, 1); glow[idx] = p.opt.get('glow', 0.9 if p.mat['k'] in ('glow', 'lava') else 0)
        if p.opt.get('sharp'):
            sharp[idx] = True
    img = dilate(img, mask)
    soft = kuwahara(img, mask, brush); soft = np.clip(soft + (soft - cv2.GaussianBlur(soft, (0, 0), 1.6)) * 0.45, 0, 1); soft[sharp] = img[sharp]
    return np.clip(soft, 0, 1), dilate(glow, mask), mask
