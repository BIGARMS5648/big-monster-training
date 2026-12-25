"""얼굴 그림. 머리를 정면에서 본 평면(x, z가 -1..1, 단위는 머리 반지름)에 눈, 눈썹, 입, 문양을 그린다."""
import math
import numpy as np
import cv2
from .paint import hexc, lab, rgb, mix, tone

S = 1024


class Canvas:
    """붓이 닿는 영역만 계산한다."""

    def __init__(s, n=S):
        s.n = n; s.c = np.zeros((n, n, 3), np.float32); s.a = np.zeros((n, n), np.float32)
        g = ((np.arange(n) + 0.5) / n * 2 - 1).astype(np.float32); s.X, s.Z = np.meshgrid(g, -g)

    def px(s, P):
        P = np.asarray(P, float); return np.stack([(P[:, 0] + 1) / 2 * s.n, (1 - P[:, 1]) / 2 * s.n], -1)

    def _roi(s, lo, hi, pad):
        x0, y0 = np.clip(np.floor(lo - pad).astype(int), 0, s.n - 1); x1, y1 = np.clip(np.ceil(hi + pad).astype(int) + 1, 1, s.n); return slice(y0, max(y1, y0 + 1)), slice(x0, max(x1, x0 + 1))

    def _poly(s, P, blur=0):
        q = s.px(P); sb = blur * s.n / 2; r = s._roi(q.min(0), q.max(0), 3 + sb * 3); m = np.zeros((r[0].stop - r[0].start, r[1].stop - r[1].start), np.uint8)
        cv2.fillPoly(m, [np.round((q - [r[1].start, r[0].start]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255
        return r, cv2.GaussianBlur(m, (0, 0), sb) if sb > 0.3 else m

    def mask(s, P, blur=0):
        r, m = s._poly(P, blur); o = np.zeros((s.n, s.n), np.float32); o[r] = m; return o

    def put(s, m, col, a=1.0, r=(slice(None), slice(None))):
        m = np.clip(m * a, 0, 1); col = np.asarray(col, np.float32); A, C = s.a[r], s.c[r]
        if col.ndim == 3 and col.shape[:2] != m.shape:
            col = col[r]
        k = A * (1 - m); na = m + k; s.c[r] = np.where(na[..., None] > 1e-5, (col * m[..., None] + C * k[..., None]) / np.maximum(na, 1e-5)[..., None], 0); s.a[r] = na

    def fill(s, P, col, a=1.0, blur=0, clip=None):
        r, m = s._poly(P, blur); s.put(m if clip is None else m * clip[r], col, a, r)

    def soft(s, x, z, rx, rz, col, a=1.0, clip=None):
        q = s.px([(x - rx, z + rz), (x + rx, z - rz)]); r = s._roi(q.min(0), q.max(0), 1); d = ((s.X[r] - x) / rx) ** 2 + ((s.Z[r] - z) / rz) ** 2; m = np.clip(1 - d, 0, 1) ** 1.5; s.put(m if clip is None else m * clip[r], col, a, r)

    def line(s, P, w, col, a=1.0, clip=None):
        """굵기가 변하는 붓선. w는 값 하나 또는 (시작, 가운데, 끝)."""
        P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); N = np.stack([-T[:, 1], T[:, 0]], -1); t = np.linspace(0, 1, len(P))
        k = np.interp(t, [0, 0.5, 1], w) if isinstance(w, tuple) else np.full(len(P), w); s.fill(np.vstack([P + N * k[:, None], (P - N * k[:, None])[::-1]]), col, a, clip=clip)

    def done(s):
        return np.dstack([s.c, s.a])


def bez(*p, n=28):
    t = np.linspace(0, 1, n)[:, None]; p = [np.array(q, float) for q in p]
    if len(p) == 3:
        return (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t**2 * p[2]
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t**2 * (1 - t) * p[2] + t**3 * p[3]


def oval(x, z, rx, rz, rot=0, n=48):
    a = np.linspace(0, math.tau, n, endpoint=False); c, s = np.cos(rot), np.sin(rot); u, v = np.cos(a) * rx, np.sin(a) * rz; return np.stack([x + u * c - v * s, z + u * s + v * c], -1)


# 눈 모양: 안쪽 꼬리, 위 제어점 둘, 바깥 꼬리, 아래 제어점 둘 (단위는 눈 너비 절반)
SHAPE = {
    'round': ((-1, -0.10), (-0.78, 1.34), (0.62, 1.52), (1.02, 0.16), (0.70, -1.18), (-0.62, -1.16)),
    'sharp': ((-1.02, -0.34), (-0.50, 0.52), (0.42, 1.10), (1.12, 0.52), (0.72, -0.86), (-0.50, -0.94)),
    'calm': ((-1, -0.06), (-0.55, 0.62), (0.52, 0.72), (1.08, -0.04), (0.62, -1.02), (-0.55, -1.02)),
}
SHAPE['slit'] = SHAPE['sharp']


def eye_curves(style, x, z, w, side):
    q = [np.array([x + side * p[0] * w, z + p[1] * w]) for p in SHAPE[style]]
    return bez(q[0], q[1], q[2], q[3]), bez(q[3], q[4], q[5], q[0])


def layout(f, wide=1.0):
    es = f.get('es', 1.0); return dict(x=0.375 * f.get('sep', 0.085) / 0.085 * wide, z=-0.06 + (0.5 - f.get('ey', 0.5)) * 2.0, w=0.222 * es, m=-0.46 - (f.get('my', 0.665) - 0.665) * 1.6)


def draw(f, closed=False, wide=1.0, ink='#2a1626'):
    """(열린 얼굴 | 감은 눈꺼풀) RGBA. 피부색은 비워 두고 굽는 쪽 명암 위에 얹는다."""
    g = Canvas(); st = f.get('eye', 'round'); o = layout(f, wide); ink = hexc(ink); base = hexc(f['base']['c']); iris = hexc(f.get('iris', '#4a7fc0')); w = o['w']; mk = f.get('mark'); mc = hexc(f.get('markC', '#8c2f2a'))
    dark = rgb(lab(base) * [0.42, 1.0, 1.0] + [0, 0.03, -0.01])
    if closed:
        for d in (-1, 1):
            up, lowc = eye_curves(st if st in SHAPE else 'round', d * o['x'], o['z'], w, d); c = lowc[::-1] * [1, 1]; c = c * [1, 0.72] + [0, (o['z'] - w * 0.18) * 0.28]
            g.line(c, (w * 0.07, w * 0.15, w * 0.10), ink); e = c[-1]; g.line(bez(e, e + [d * w * 0.16, w * 0.02], e + [d * w * 0.30, w * 0.16]), (w * 0.09, w * 0.06, 0.001), ink)
            g.line(c + [0, w * 0.62], (0.001, w * 0.035, 0.001), dark, 0.5)
        return g.done()
    if mk == 'mask':
        P = np.vstack([bez((-0.98, 0.16), (-0.6, 0.42), (-0.2, 0.30), (0, 0.12)), bez((0, 0.12), (0.2, 0.30), (0.6, 0.42), (0.98, 0.16)), bez((0.98, 0.16), (0.72, -0.34), (0.32, -0.36), (0, -0.14)), bez((0, -0.14), (-0.32, -0.36), (-0.72, -0.34), (-0.98, 0.16))]) + [0, o['z'] + 0.02]
        m = g.mask(P); g.put(m, mix(mc * 0.8, np.clip(mc * 1.7 + 0.05, 0, 1), np.clip((g.Z - o['z'] + 0.3) / 0.7, 0, 1))); g.line(np.vstack([P, P[:1]]), 0.012, np.clip(mc * 2.4 + 0.12, 0, 1), 0.9)
    if mk == 'muzzle':
        g.soft(0, o['m'] + 0.10, 0.56, 0.42, mc, 1.0); g.soft(0, o['m'] + 0.08, 0.40, 0.32, mc, 0.8)
        for d in (-1, 1):
            g.soft(d * o['x'] * 0.95, o['z'] + w * 1.75, w * 0.8, w * 0.55, mc, 0.7)
    if f.get('blush'):
        for d in (-1, 1):
            g.soft(d * o['x'] * 1.42, o['z'] - w * 1.55, 0.21, 0.13, hexc(f['blush']), 0.62)
            for k in range(3):
                x = d * o['x'] * 1.42 + (k - 1) * 0.055; g.line([(x + 0.018, o['z'] - w * 1.42), (x - 0.018, o['z'] - w * 1.68)], (0.002, 0.006, 0.002), hexc(f['blush']) * [0.92, 0.62, 0.62], 0.6)
    if mk == 'freckle':
        r = np.random.default_rng(3)
        for _ in range(16):
            x, z = r.uniform(-1, 1) * 0.56, o['z'] - w * r.uniform(1.1, 1.9); g.fill(oval(x, z, 0.012, 0.011), rgb(lab(base) * [0.72, 1.3, 1.3]), 0.7)
    if mk == 'paint':
        for d in (-1, 1):
            for i, (x, h) in enumerate(((1.24, 0.30), (0.82, 0.24))):
                X = d * o['x'] * x; t = o['z'] - w * 1.35; g.fill(np.array([(X - 0.045, t), (X + 0.045, t), (X + d * 0.01, t - h)]), mc, 0.92)
    if mk == 'stripe':
        for d in (-1, 1):
            for i in range(3):
                z = o['z'] + 0.25 - i * 0.24; g.fill(np.array([(d * 1.0, z + 0.05), (d * 1.0, z - 0.05), (d * 0.66, z - 0.03)]), mc, 0.9)
    # ── 눈 ──
    for d in (-1, 1):
        x, z = d * o['x'], o['z']
        if st in ('glow', 'socket'):
            if st == 'socket':
                g.fill(oval(x, z, w * 1.32, w * 1.42, d * 0.3), hexc('#1c1020')); g.soft(x, z, w * 1.5, w * 1.6, iris * 0.5, 0.5, g.mask(oval(x, z, w * 1.28, w * 1.38, d * 0.3)))
            g.soft(x, z, w * 1.55, w * 1.5, iris, 0.85); lens = np.vstack([bez((x - d * w * 0.95, z - w * 0.22), (x, z + w * 0.95), (x + d * w * 1.05, z + w * 0.42)), bez((x + d * w * 1.05, z + w * 0.42), (x + d * w * 0.2, z - w * 0.85), (x - d * w * 0.95, z - w * 0.22))]) if st == 'glow' else oval(x, z, w * 0.5, w * 0.56)
            g.fill(lens, mix(iris, np.ones(3), 0.35), 1, 0.006); g.fill(x * np.array([1, 0]) + np.array([0, z]) + (lens - [x, z]) * 0.55, mix(iris, np.ones(3), 0.92), 1, 0.008); continue
        if st == 'button':
            g.fill(oval(x + 0.015, z - 0.03, w * 1.05, w * 1.05), dark, 0.7, 0.01); g.fill(oval(x, z, w, w), iris * 0.62); g.fill(oval(x, z + 0.012, w * 0.93, w * 0.93), iris); g.fill(oval(x, z, w * 0.66, w * 0.66), iris * 0.78)
            for a in (-1, 1):
                for b in (-1, 1):
                    g.fill(oval(x + a * w * 0.24, z + b * w * 0.24, w * 0.12, w * 0.12), hexc('#1c1020'))
            for a in (-1, 1):
                g.line([(x - w * 0.26, z - a * w * 0.26), (x + w * 0.26, z + a * w * 0.26)], 0.018, hexc('#f0dcb0'))
            g.soft(x - w * 0.3, z + w * 0.45, w * 0.4, w * 0.25, np.ones(3), 0.5); continue
        if st == 'bead':
            g.fill(oval(x, z, w * 0.80, w * 1.02), ink * 0.7); g.soft(x, z - w * 0.45, w * 0.62, w * 0.5, mix(iris if 'iris' in f else hexc('#8a5a4a'), np.ones(3), 0.15), 0.75, g.mask(oval(x, z, w * 0.70, w * 0.92)))
            g.fill(oval(x - w * 0.20, z + w * 0.42, w * 0.27, w * 0.31), np.ones(3)); g.fill(oval(x + w * 0.24, z - w * 0.36, w * 0.13, w * 0.13), np.ones(3), 0.85); continue
        up, lo = eye_curves(st, x, z, w, d); E = np.vstack([up, lo]); clip = g.mask(E)
        g.soft(x, z + w * 0.2, w * 1.9, w * 1.9, dark, 0.32)  # 눈두덩 음영
        g.put(clip, mix(hexc('#c9c4dc'), hexc('#fffdf8'), np.clip((z + w * 0.75 - g.Z) / (w * 0.9), 0, 1)))
        hh = {'round': 1.10, 'sharp': 0.86, 'slit': 0.86, 'calm': 0.90}[st] * w; ix, iz = x - d * w * 0.07, z + (0.10 if st == 'round' else -0.10 if st == 'calm' else 0.02) * w; rx = w * (0.70 if st != 'round' else 0.74)
        t = np.clip((iz + hh - g.Z) / (2 * hh), 0, 1)[..., None]; c0, c1, c2 = rgb(lab(iris) * [0.40, 0.9, 0.9]), iris, rgb(lab(iris) * [1, 1.05, 1.05] + [0.20, 0, 0.02]); ic = np.where(t < 0.5, c0 + (c1 - c0) * t * 2, c1 + (c2 - c1) * (t * 2 - 1))
        im = g.mask(oval(ix, iz, rx, hh)); g.put(im * clip, c0 * 0.62); g.put(g.mask(oval(ix, iz, rx * 0.89, hh * 0.92)) * clip, ic)
        for k in range(9):  # 홍채 결
            a = math.pi * (1.12 + k * 0.095); g.line([(ix + math.cos(a) * rx * 0.45, iz + math.sin(a) * hh * 0.45), (ix + math.cos(a) * rx * 0.80, iz + math.sin(a) * hh * 0.82)], (0.001, w * 0.035, 0.001), np.clip(c2 * 1.2, 0, 1), 0.55, clip)
        g.fill(oval(ix, iz + hh * 0.04, rx * (0.17 if st == 'slit' else 0.43), hh * (0.74 if st == 'slit' else 0.46)), c0 * 0.30, clip=clip)
        g.put(clip * np.clip((g.Z - (z + w * (0.40 if st == 'round' else 0.12))) / (w * 0.5), 0, 1), hexc('#35204a'), 0.55)  # 속눈썹 그림자
        g.fill(oval(ix - w * 0.27, iz + hh * 0.42, w * 0.235, w * 0.29 if st == 'round' else w * 0.21, 0.2), np.ones(3), clip=clip); g.fill(oval(ix + w * 0.29, iz - hh * 0.42, w * 0.12, w * 0.12), np.ones(3), 0.9, clip=clip)
        # 속눈썹: 안쪽은 가늘고 바깥쪽은 굵게, 꼬리를 뺀다
        k = np.linspace(0, 1, len(up)); th = w * np.interp(k, [0, 0.4, 0.85, 1], [0.05, 0.17, 0.23, 0.14]); T = np.gradient(up, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], -1) * d; e = up[-1]
        g.fill(np.vstack([up + N * th[:, None], [e + [d * w * 0.34, w * 0.20]], (up - N * th[:, None] * 0.32)[::-1]]), ink)
        g.line(lo[4:16], (0.001, w * 0.055, w * 0.03), ink, 0.75); g.line(up[3:-2] + [0, w * (0.34 if st != 'calm' else 0.42)], (0.001, w * 0.045, 0.001), dark, 0.75)
    if f.get('brow'):
        bc = hexc(f['brow']) * 0.82; ang = {'sharp': 0.42, 'slit': 0.42, 'round': -0.16, 'calm': -0.10}.get(st, 0.1); top = {'round': 1.62, 'sharp': 1.36, 'slit': 1.36, 'calm': 1.30}.get(st, 1.4)
        for d in (-1, 1):
            x, z = d * o['x'], o['z'] + w * top; a = np.array([x - d * w * 0.92, z - ang * w * 0.78]); b = np.array([x + d * w * 1.02, z + ang * w * 0.62]); g.line(bez(a, (a + b) / 2 + [0, w * 0.34], b), (w * 0.13, w * 0.14, 0.004), bc)
    # ── 입 ──
    m, z = f.get('mouth', 'smile'), o['m']; lip = rgb(lab(base) * [0.44, 1.0, 1.0] + [0, 0.05, 0.02])
    if m == 'smile':
        g.line(bez((-0.115, z + 0.03), (-0.05, z - 0.045), (0.05, z - 0.045), (0.115, z + 0.03)), (0.008, 0.019, 0.008), lip); g.soft(0, z - 0.09, 0.09, 0.03, np.ones(3), 0.18)
    elif m == 'flat':
        g.line(bez((-0.085, z - 0.005), (0, z + 0.012), (0.085, z - 0.005)), (0.006, 0.017, 0.006), lip)
    elif m in ('fang', 'snarl'):
        W = 0.30 if m == 'snarl' else 0.16; c = bez((-W, z - 0.03), (-W * 0.4, z + 0.05), (W * 0.4, z + 0.05), (W, z - 0.03)); g.line(c, (0.012, 0.026, 0.012), lip)
        for k in ((-0.78, -0.30, 0.30, 0.78) if m == 'snarl' else (-0.6, 0.6)):
            i = int((k + 1) / 2 * 27); q = c[i]; up = 1 if m == 'snarl' and abs(k) > 0.5 else -1; g.fill(np.array([q + [-0.035, 0], q + [0.035, 0], q + [0.004, up * 0.10]]), hexc('#fff6e2')); g.line([q + [0.035, 0], q + [0.004, up * 0.10]], 0.005, hexc('#b89a78'))
    elif m in ('grin', 'open'):
        W, h = (0.27, 0.20) if m == 'grin' else (0.115, 0.145); P = np.vstack([bez((-W, z + 0.05), (0, z + (0.0 if m == 'grin' else 0.07)), (W, z + 0.05)), bez((W, z + 0.05), (W * 0.62, z - h * 1.15), (-W * 0.62, z - h * 1.15), (-W, z + 0.05))]); k = g.mask(P); g.put(k, hexc('#5a1826'))
        g.soft(0, z - h * 0.70, W * 0.62, h * 0.42, hexc('#e06a6a'), 1, k)
        if m == 'grin':
            g.fill(np.vstack([bez((-W, z + 0.06), (0, z + 0.01), (W, z + 0.06)), bez((W * 0.94, z + 0.0), (0, z - 0.055), (-W * 0.94, z + 0.0))]), hexc('#fff8ea'), clip=k)
        g.line(np.vstack([P, P[:2]]), 0.013, lip)
    elif m == 'stitch':
        c = bez((-0.36, z + 0.06), (-0.15, z - 0.07), (0.15, z - 0.07), (0.36, z + 0.06)); g.line(c, 0.013, lip)
        for i in range(2, 28, 4):
            q = c[i]; g.line([q + [-0.012, 0.055], q + [0.012, -0.055]], 0.011, lip * 0.8)
    elif m == 'teeth':
        W = 0.40; g.fill(np.vstack([bez((-W, z + 0.11), (0, z + 0.06), (W, z + 0.11)), bez((W * 0.94, z - 0.13), (0, z - 0.22), (-W * 0.94, z - 0.13))]), rgb(lab(base) * [0.30, 0.9, 0.9]))
        for i in range(-3, 4):
            for q in (0, 1):
                x = i * W * 0.262; zz = z + 0.075 - q * 0.13 - 0.02 * (1 - (i / 3.5) ** 2); hh = 0.058; ww = W * 0.118; P = np.array([(x - ww, zz + hh * 0.7), (x - ww * 0.6, zz + hh), (x + ww * 0.6, zz + hh), (x + ww, zz + hh * 0.7), (x + ww * 0.85, zz - hh * 0.7), (x + ww * 0.4, zz - hh), (x - ww * 0.4, zz - hh), (x - ww * 0.85, zz - hh * 0.7)]); k = g.mask(P); g.put(k, mix(rgb(lab(base) * [0.78, 1.2, 1.2]), np.clip(base * 1.12, 0, 1), np.clip((g.Z - zz + hh) / hh / 1.4, 0, 1)))
        for d in (-1, 1):
            g.fill(np.vstack([bez((d * 0.02, z + 0.42), (d * 0.13, z + 0.26), (d * 0.10, z + 0.20)), bez((d * 0.10, z + 0.20), (d * 0.05, z + 0.17), (d * 0.02, z + 0.24))]), hexc('#1c1020'))
    if mk == 'scar':
        c = bez((o['x'] * 0.62, o['z'] + 0.44), (o['x'] * 0.98, o['z'] + 0.1), (o['x'] * 1.30, o['z'] - 0.42)); g.line(c, (0.004, 0.017, 0.004), rgb(lab(base) * [0.74, 1.5, 1.2])); g.line(c + [0.016, 0.004], (0.001, 0.007, 0.001), rgb(lab(base) + [0.10, 0, 0]), 0.9)
    if mk == 'crack':
        r = np.random.default_rng(5); P = [np.array([-0.42, 0.86])]
        while P[-1][1] > -0.10:
            P.append(P[-1] + [r.uniform(-0.09, 0.15), -r.uniform(0.07, 0.15)])
        P = np.array(P); t = np.linspace(0, len(P) - 1, 60); P2 = np.stack([np.interp(t, range(len(P)), P[:, k]) for k in (0, 1)], -1); g.line(P2, 0.032, mc, 0.35); g.line(P2, (0.020, 0.014, 0.003), mc)
        for i in (1, 3):
            if i + 1 < len(P):
                g.line([P[i], P[i] + [0.16 * (-1) ** i, -0.10]], (0.010, 0.006, 0.001), mc)
    return g.done()


def sample(img, X, Y):
    """이중선형 보간. 바깥은 투명."""
    h, w = img.shape[:2]; ok = (X >= 0) & (X < w - 1) & (Y >= 0) & (Y < h - 1); X, Y = np.where(ok, X, 0), np.where(ok, Y, 0); i, j = X.astype(int), Y.astype(int); a, b = (X - i)[:, None], (Y - j)[:, None]
    return ((img[j, i] * (1 - a) + img[j, i + 1] * a) * (1 - b) + (img[j + 1, i] * (1 - a) + img[j + 1, i + 1] * a) * b) * ok[:, None]


def overlay(img, hc, R, front=0.12):
    """부품의 over 훅: 정면 평면에서 그림을 읽어 칠한다."""
    def f(px, col):
        x = (px.P[:, 0] - hc[0]) / R; z = (px.P[:, 2] - hc[2]) / R; X = ((x + 1) / 2 * S - 0.5).astype(np.float32); Y = ((1 - z) / 2 * S - 0.5).astype(np.float32)
        s = sample(img, X, Y); a = s[:, 3] * np.clip((front - px.N[:, 1] * 1.0) * 4, 0, 1) * (px.P[:, 1] < hc[1] + 0.05 * R)
        k = 0.86 + 0.14 * np.clip(px.ao * 1.2, 0, 1); return col + (s[:, :3] * k[:, None] - col) * a[:, None]
    return f
