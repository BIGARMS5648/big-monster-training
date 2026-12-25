"""얼굴 그림. 머리를 정면에서 본 평면(x, z가 -1..1, 단위는 머리 반지름)에 눈, 눈썹, 입, 문양을 그린다."""
import math
import numpy as np
import cv2
from .paint import hexc, lab, rgb, mix, tone

S = 1536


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


# ── 눈 ─────────────────────────────────────────
# 눈 모양: 안쪽 꼬리, 위 제어점 둘, 바깥 꼬리, 아래 제어점 둘. 가로는 바깥이 +, 단위는 눈 너비 절반
SHAPE = {
    'round': ((-0.96, 0.02), (-0.86, 1.34), (0.50, 1.66), (1.04, 0.36), (1.02, -1.36), (-0.70, -1.52)),
    'sharp': ((-1.00, -0.16), (-0.62, 0.86), (0.40, 1.44), (1.12, 0.66), (1.02, -1.10), (-0.56, -1.34)),
    'calm': ((-1.00, 0.10), (-0.70, 0.98), (0.52, 1.10), (1.08, 0.18), (0.92, -1.30), (-0.66, -1.44)),
}
SHAPE['slit'] = SHAPE['sharp']
WING = {'round': (0.30, -0.10), 'sharp': (0.36, 0.26), 'slit': (0.36, 0.26), 'calm': (0.30, -0.16)}


def layout(f, wide=1.0):
    """눈 중심(x, z), 눈 너비 절반 w, 입 높이 m, 눈썹 높이 b. 단위는 머리 반지름."""
    if f.get('crit'):  # 몸통이 곧 얼굴인 정령
        w = 0.245 * f.get('es', 1.0); z = -0.06 + (0.5 - f.get('ey', 0.5)) * 2.0; return dict(x=0.40 * f.get('sep', 0.085) / 0.085 * wide, z=z, w=w, m=-0.46 - (f.get('my', 0.665) - 0.665) * 1.6, b=z + w * 1.9)
    w = 0.248 * f.get('es', 1.0); z = f.get('ez', -0.14); return dict(x=f.get('ex', 0.405) * wide, z=z, w=w, m=f.get('mz', -0.60), b=z + w * f.get('bz', 1.98))


def eye_curves(style, x, z, w, d):
    q = [np.array([x + d * p[0] * w, z + p[1] * w]) for p in SHAPE[style]]; return bez(q[0], q[1], q[2], q[3], n=40), bez(q[3], q[4], q[5], q[0], n=40)


def anime(g, d, x, z, w, st, iris, ink, skin, fem=True, white=True, pupil=None, look=0.0):
    """만화풍 큰 눈 하나. 위 속눈썹은 굵고 아래는 거의 비우며, 빛은 두 눈 모두 왼쪽 위에서 든다."""
    up, lo = eye_curves(st, x, z, w, d); clip = g.mask(np.vstack([up, lo])); P = lambda u, v: np.array([x + d * u * w, z + v * w]); one = np.ones(3)
    g.put(clip, mix(hexc('#b9b2dc'), hexc('#fffdfb'), np.clip((z + w * 0.62 - g.Z) / (w * 0.75), 0, 1)) if white else mix(iris * 0.32, iris * 0.62, np.clip((z + w - g.Z) / (2 * w), 0, 1)))
    ry = {'round': 1.02, 'sharp': 0.96, 'slit': 0.96, 'calm': 0.98}[st] * w; rx = 0.72 * w; cx, cz = x - d * 0.05 * w + look * w, z + {'round': 0.02, 'sharp': 0.02, 'slit': 0.02, 'calm': -0.10}[st] * w
    L = lab(iris); dk = rgb(L * [0.36, 0.95, 0.95]); md = rgb(L * [0.86, 1.18, 1.18]); lt = rgb(L * [1.0, 0.95, 0.95] + [0.24, 0, 0.015]); t = np.clip((cz + ry - g.Z) / (2 * ry), 0, 1)[..., None]
    col = np.where(t < 0.55, dk + (md - dk) * np.clip((t - 0.12) / 0.43, 0, 1), md + (lt - md) * np.clip((t - 0.55) / 0.40, 0, 1))
    g.put(g.mask(oval(cx, cz, rx, ry)) * clip, dk * 0.55); g.put(g.mask(oval(cx, cz - ry * 0.01, rx * 0.88, ry * 0.92)) * clip, col)
    g.soft(cx, cz - ry * 0.62, rx * 0.80, ry * 0.42, np.clip(lt * 1.12 + 0.06, 0, 1), 0.85, clip * g.mask(oval(cx, cz, rx * 0.84, ry * 0.88)))
    if pupil == 'slit':
        g.fill(np.vstack([bez((cx, cz + ry * 0.78), (cx + rx * 0.30, cz), (cx, cz - ry * 0.74)), bez((cx, cz - ry * 0.74), (cx - rx * 0.30, cz), (cx, cz + ry * 0.78))]), dk * 0.28, clip=clip)
    else:
        g.fill(oval(cx, cz + ry * 0.05, rx * 0.40, ry * 0.42), dk * 0.32, 0.95, 0.006, clip)
    g.put(clip * np.clip((g.Z - (z + w * {'round': 0.52, 'sharp': 0.34, 'slit': 0.34, 'calm': 0.30}[st])) / (w * 0.42), 0, 1), hexc('#2c1a48'), 0.50)
    g.fill(oval(cx - rx * 0.36, cz + ry * 0.40, w * 0.25, w * 0.32, 0.25), one, clip=clip); g.fill(oval(cx + rx * 0.40, cz - ry * 0.34, w * 0.125, w * 0.145), one, 0.95, clip=clip); g.fill(oval(cx - rx * 0.44, cz - ry * 0.10, w * 0.06, w * 0.06), one, 0.8, clip=clip)
    # 위 속눈썹
    k = np.linspace(0, 1, len(up)); hv = 1.0 if fem else 0.82; th = w * hv * np.interp(k, [0, 0.10, 0.45, 0.85, 1], [0.03, 0.12, 0.21, 0.27, 0.22]); T = np.gradient(up, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], -1) * d; e = up[-1]; q = WING[st]
    g.fill(np.vstack([up + N * th[:, None], [e + [d * w * q[0] * (1.15 if fem else 0.7), w * q[1]]], [e + [d * w * 0.02, -w * 0.16]], (up - N * th[:, None] * 0.18)[::-1]]), ink)
    if fem:
        for i, (a, ln) in enumerate(((0.80, 0.30), (0.93, 0.34))):
            j = int(a * 39); b0 = up[j] + N[j] * th[j] * 0.7; di = N[j] * 0.7 + T[j] * 0.75; di /= np.linalg.norm(di); s = T[j] * w * 0.075; g.fill(np.array([b0 - s, b0 + di * w * ln, b0 + s]), ink)
    g.line(lo[2:18], (0.001, w * 0.045, 0.001), mix(ink, skin, 0.25), 0.9)
    g.line(up[6:-3] + N[6:-3] * w * 0.40, (0.001, w * 0.035, 0.001), rgb(lab(skin) * [0.66, 1.5, 1.25] + [0, 0.02, 0]), 0.75)


def draw(f, closed=False, wide=1.0, ink=None):
    """(열린 얼굴 | 감은 눈꺼풀) RGBA. 피부색은 비워 두고 살결 위에 얹는다."""
    g = Canvas(); st = f.get('eye', 'round'); o = layout(f, wide); base = hexc(f['base']['c']); iris = hexc(f.get('iris', '#4a7fc0')); w = o['w']; mk = f.get('mark'); mc = hexc(f.get('markC', '#8c2f2a')); fem = f.get('fem', True); one = np.ones(3); animal = f.get('animal', False)
    ink = hexc(ink) if isinstance(ink, str) else mix(hexc('#2b1424'), rgb(lab(hexc(f['brow'])) * [0.45, 1, 1]), 0.35) if f.get('brow') else hexc('#2b1424'); deep = rgb(lab(base) * [0.66, 1.35, 1.2] + [0, 0.045, 0.01]); lip = rgb(lab(base) * [0.42, 1.0, 1.0] + [0, 0.065, 0.02])
    if closed:
        for d in (-1, 1):
            if st in ('round', 'sharp', 'calm', 'slit'):
                _, lo = eye_curves(st, d * o['x'], o['z'], w, d); c = lo[::-1] * [1, 0.62] + [0, (o['z'] - w * 0.20) * 0.38]
            else:
                h = o['z'] - w * 0.25; c = bez((d * (o['x'] - w), h + w * 0.25), (d * (o['x'] - w * 0.6), h - w * 0.55), (d * (o['x'] + w * 0.6), h - w * 0.55), (d * (o['x'] + w), h + w * 0.25))
            g.line(c, (w * 0.05, w * 0.12, w * 0.09), ink); e = c[-1]
            for a, b in ((0.26, 0.02), (0.22, -0.18)):
                g.line(bez(e, e + [d * w * a * 0.6, w * b * 0.4], e + [d * w * a, w * b]), (w * 0.07, w * 0.05, 0.001), ink)
        return g.done()
    if mk == 'mask':
        z = o['z']; P = np.vstack([bez((-1.02, z + 0.24), (-0.72, z + 0.52), (-0.24, z + 0.42), (0, z + 0.14)), bez((0, z + 0.14), (0.24, z + 0.42), (0.72, z + 0.52), (1.02, z + 0.24)), bez((1.02, z + 0.24), (0.90, z - 0.40), (0.42, z - 0.46), (0, z - 0.14)), bez((0, z - 0.14), (-0.42, z - 0.46), (-0.90, z - 0.40), (-1.02, z + 0.24))]); m = g.mask(P)
        g.put(m, mix(mc * 0.75, np.clip(mc * 1.9 + 0.04, 0, 1), np.clip((g.Z - z + 0.34) / 0.8, 0, 1))); g.line(np.vstack([P, P[:1]]), 0.014, hexc('#e2b04a'), 1.0)
    if f.get('blush') or (not animal and f.get('blush') is not False and f['base'].get('k') == 'skin' and st in SHAPE):
        bl = hexc(f['blush']) if f.get('blush') else rgb(lab(base) * [0.92, 1.3, 1.2] + [0, 0.075, 0.02]); al = 0.80 if f.get('blush') else 0.55
        for d in (-1, 1):
            x, z = d * (o['x'] + w * 0.62), o['z'] - w * 1.52; g.soft(x, z, 0.235, 0.135, bl, al)
            if f.get('blush'):
                for k in range(3):
                    q = x + (k - 1) * 0.052; g.line([(q + 0.016, z + 0.030), (q - 0.016, z - 0.030)], (0.002, 0.0065, 0.002), bl * [0.93, 0.62, 0.64], 0.75)
    if mk == 'freckle':
        for x, z in ((0.17, -0.40), (0.25, -0.44), (0.33, -0.41), (0.21, -0.49)):
            for d in (-1, 1):
                g.fill(oval(d * x, z, 0.0135, 0.012), rgb(lab(base) * [0.70, 1.4, 1.4]), 0.75)
    if mk == 'paint':
        for d in (-1, 1):
            for x, h in ((1.30, 0.26), (0.86, 0.20)):
                X = d * o['x'] * x; t = o['z'] - w * 1.34; g.fill(np.array([(X - 0.040, t), (X + 0.040, t), (X + d * 0.012, t - h)]), mc, 0.95)
    if mk == 'stripe':
        for d in (-1, 1):
            for i in range(3):
                z = o['z'] + 0.25 - i * 0.24; g.fill(np.array([(d * 1.0, z + 0.05), (d * 1.0, z - 0.05), (d * 0.70, z - 0.03)]), mc, 0.9)
    for d in (-1, 1):
        x, z = d * o['x'], o['z']
        if st == 'glow':  # 스스로 빛나는 눈: 둥근 세모꼴에 밝은 심
            P = lambda q: np.array([x + d * q[0] * w, z + q[1] * w]); sh = f.get('gs', 'sly'); K = {'sly': ((-0.92, -0.16), (-0.40, 0.44), (0.55, 1.00), (1.05, 0.70), (1.05, -0.75), (-0.40, -1.10)), 'soft': ((-0.80, 0.10), (-0.70, 1.05), (0.70, 1.05), (0.80, 0.10), (0.75, -1.05), (-0.75, -1.05))}[sh]; e = np.vstack([bez(*[P(k) for k in K[:4]]), bez(P(K[3]), P(K[4]), P(K[5]), P(K[0]))]); c0 = np.array([x, z])
            g.soft(x, z, w * 1.75, w * 1.65, iris, 0.55); g.fill(c0 + (e - c0) * 1.16, rgb(lab(iris) * [0.55, 1.1, 1.1])); m = g.mask(e); g.put(m, mix(np.clip(iris * 1.05, 0, 1), mix(iris, one, 0.72), np.clip((z + w * 0.55 - g.Z) / (w * 1.2), 0, 1))); g.fill(c0 + (e - c0) * 0.55 + [0, -w * 0.06], one, 0.92, 0.010); continue
        if st == 'socket':  # 해골: 크고 둥근 눈구멍 속의 불꽃 눈동자
            P = oval(x, z, w * 1.20, w * 1.36, d * 0.22); m = g.mask(P); g.fill(oval(x, z, w * 1.32, w * 1.48, d * 0.22), rgb(lab(base) * [0.62, 1.2, 1.2])); g.put(m, mix(hexc('#1a1024'), hexc('#3a2448'), np.clip((z - g.Z) / w * 0.6 + 0.4, 0, 1))); g.soft(x, z - w * 0.10, w * 1.10, w * 1.20, iris, 0.70, m)
            g.fill(oval(x, z - w * 0.10, w * 0.56, w * 0.68), mix(iris, one, 0.25), 1, 0.012); g.fill(oval(x, z - w * 0.14, w * 0.34, w * 0.44), mix(iris, one, 0.88), 1, 0.014); g.fill(oval(x - w * 0.42, z + w * 0.66, w * 0.15, w * 0.19, 0.4), one, 0.85); continue
        if st == 'button':
            g.fill(oval(x + 0.012, z - 0.03, w * 1.06, w * 1.06), deep, 0.8, 0.008); g.fill(oval(x, z, w, w), iris * 0.55); g.fill(oval(x, z + 0.012, w * 0.93, w * 0.93), iris); g.fill(oval(x, z, w * 0.66, w * 0.66), iris * 0.74)
            for a in (-1, 1):
                for b in (-1, 1):
                    g.fill(oval(x + a * w * 0.22, z + b * w * 0.22, w * 0.11, w * 0.11), hexc('#1c1020'))
                g.line([(x - w * 0.24, z - a * w * 0.24), (x + w * 0.24, z + a * w * 0.24)], 0.017, hexc('#f0dcb0'))
            g.fill(oval(x - w * 0.42, z + w * 0.56, w * 0.24, w * 0.13, 0.7), one, 0.75); continue
        if st == 'bead':  # 짐승과 정령의 까만 눈: 아래쪽에 색이 비치고 빛점이 크다
            c = hexc(f['iris']) if f.get('iris') else hexc('#8a4a34'); rx, ry = w * 0.86, w * 1.10; P = oval(x, z, rx, ry); m = g.mask(P); g.fill(oval(x, z, rx * 1.05, ry * 1.04), ink * 0.55); g.put(m, mix(hexc('#1a0e1c'), mix(c, hexc('#1a0e1c'), 0.35), np.clip((z + ry * 0.2 - g.Z) / (ry * 1.1), 0, 1))); g.soft(x, z - ry * 0.58, rx * 0.80, ry * 0.46, mix(c, one, 0.30), 0.90, m)
            g.fill(oval(x - rx * 0.28, z + ry * 0.40, w * 0.33, w * 0.38, 0.2), one); g.fill(oval(x + rx * 0.38, z - ry * 0.26, w * 0.15, w * 0.17), one, 0.95); g.fill(oval(x - rx * 0.46, z - ry * 0.22, w * 0.07, w * 0.07), one, 0.8); continue
        anime(g, d, x, z, w, st, iris, ink, base, fem and not animal, white=not animal or f.get('white', False), pupil='slit' if st == 'slit' else None)
    if f.get('brow') and mk != 'mask':
        bc = mix(hexc(f['brow']), ink, 0.25); an = {'sharp': 0.40, 'slit': 0.40, 'round': -0.20, 'calm': -0.14}.get(st, 0.1); bw = 0.11 if fem else 0.17
        for d in (-1, 1):
            x, z = d * o['x'], o['b'] - (0.05 if st in ('sharp', 'slit') else 0); a = np.array([x - d * w * 0.78, z - an * w * 0.80]); b = np.array([x + d * w * 1.00, z + an * w * 0.45]); g.line(bez(a, (a + b) / 2 + [0, w * 0.42], b), (w * bw, w * bw * 1.15, 0.002), bc)
    # ── 코와 입 ──
    m, z = f.get('mouth', 'smile'), o['m']
    if m != 'none' and f['base'].get('k') in ('skin', 'wax', 'plaster', 'stone') and not f.get('nonose') and st in SHAPE:
        g.soft(0.012, z + 0.185, 0.055, 0.032, deep, 0.75); g.soft(-0.012, z + 0.222, 0.026, 0.022, one, 0.35)
    if m == 'smile':
        g.line(bez((-0.105, z + 0.030), (-0.055, z - 0.038), (0.055, z - 0.038), (0.105, z + 0.030)), (0.005, 0.0155, 0.005), lip)
        for d in (-1, 1):
            g.fill(oval(d * 0.108, z + 0.032, 0.013, 0.011), lip, 0.9)
        g.soft(0, z - 0.075, 0.07, 0.028, deep, 0.35)
    elif m == 'happy':  # 살짝 벌린 웃음
        W, h = 0.115, 0.135; P = np.vstack([bez((-W, z + 0.045), (-W * 0.4, z + 0.020), (W * 0.4, z + 0.020), (W, z + 0.045)), bez((W, z + 0.045), (W * 0.80, z - h), (-W * 0.80, z - h), (-W, z + 0.045))]); k = g.mask(P); g.put(k, hexc('#7a2230')); g.soft(0, z - h * 0.72, W * 0.80, h * 0.50, hexc('#f08a8a'), 1, k); g.fill(np.vstack([bez((-W * 0.86, z + 0.06), (0, z + 0.03), (W * 0.86, z + 0.06)), bez((W * 0.74, z + 0.012), (0, z - 0.012), (-W * 0.74, z + 0.012))]), hexc('#fffaf2'), clip=k); g.line(np.vstack([P, P[:2]]), 0.0095, lip)
    elif m == 'flat':
        g.line(bez((-0.070, z - 0.006), (0, z + 0.014), (0.070, z - 0.006)), (0.004, 0.0145, 0.004), lip); g.soft(0, z - 0.06, 0.055, 0.024, deep, 0.35)
    elif m == 'smirk':
        g.line(bez((-0.085, z - 0.008), (-0.01, z - 0.022), (0.105, z + 0.040)), (0.005, 0.0155, 0.007), lip); g.soft(0, z - 0.07, 0.06, 0.024, deep, 0.35)
    elif m == 'cat':  # 짐승의 ㅅ자 입
        for d in (-1, 1):
            g.line(bez((0, z + 0.055), (d * 0.012, z - 0.028), (d * 0.082, z - 0.040), (d * 0.120, z + 0.018)), (0.010, 0.0145, 0.005), lip)
    elif m in ('fang', 'snarl'):
        W = 0.26 if m == 'snarl' else 0.15; c = bez((-W, z - 0.02), (-W * 0.4, z + 0.035), (W * 0.4, z + 0.035), (W, z - 0.02)); g.line(c, (0.008, 0.020, 0.008), lip)
        for k in ((-0.62, 0.62)):
            i = int((k + 1) / 2 * 27); q = c[i]; up = 1 if m == 'snarl' else -1; P = np.array([q + [-0.034, 0], q + [0.034, 0], q + [0.004, up * 0.098]]); g.fill(P, hexc('#fffaf0')); g.line(np.vstack([P[1:], P[:1]]), 0.005, lip, 0.8)
    elif m in ('grin', 'open'):
        W, h = (0.245, 0.185) if m == 'grin' else (0.085, 0.120); P = np.vstack([bez((-W, z + 0.075), (-W * 0.45, z + 0.022), (W * 0.45, z + 0.022), (W, z + 0.075)), bez((W, z + 0.075), (W * 0.78, z - h * 1.05), (-W * 0.78, z - h * 1.05), (-W, z + 0.075))]); k = g.mask(P); g.put(k, hexc('#6a1c2c')); g.soft(0, z - h * 0.66, W * 0.68, h * 0.46, hexc('#ee7c80'), 1, k)
        if m == 'grin':
            g.fill(np.vstack([bez((-W, z + 0.10), (0, z + 0.03), (W, z + 0.10)), bez((W * 0.93, z + 0.022), (0, z - 0.040), (-W * 0.93, z + 0.022))]), hexc('#fffaf0'), clip=k)
            for d in (-1, 1):
                g.fill(np.array([(d * W * 0.74, z + 0.03), (d * W * 0.50, z + 0.01), (d * W * 0.60, z - 0.070)]), hexc('#fffaf0'), clip=k)
        g.line(np.vstack([P, P[:2]]), 0.0105, lip)
    elif m == 'stitch':
        c = bez((-0.34, z + 0.07), (-0.15, z - 0.07), (0.15, z - 0.07), (0.34, z + 0.07)); g.line(c, 0.013, lip)
        for i in range(2, 28, 4):
            q = c[i]; g.line([q + [-0.010, 0.046], q + [0.010, -0.046]], 0.011, lip * 0.8)
    elif m == 'teeth':  # 해골의 앞니: 둥근 이 여섯 개가 나란한 장난스러운 웃음
        W = 0.30; dk = hexc('#2a1a2c'); g.fill(np.vstack([bez((-W, z + 0.105), (0, z + 0.040), (W, z + 0.105)), bez((W, z + 0.105), (W * 0.86, z - 0.150), (-W * 0.86, z - 0.150), (-W, z + 0.105))]), dk)
        for i in range(-2, 3):
            x = i * W * 0.345; e = 1 - (i / 3.1) ** 2 * 0.40; zz = z - 0.022 + 0.030 * (i / 2) ** 2; hh = 0.082 * e; ww = W * 0.158; P = np.array([(x - ww, zz + hh), (x + ww, zz + hh), (x + ww, zz - hh * 0.55), (x + ww * 0.55, zz - hh), (x - ww * 0.55, zz - hh), (x - ww, zz - hh * 0.55)]); k = g.mask(P); g.put(k, mix(rgb(lab(base) * [0.86, 1.1, 1.1]), np.clip(base * 1.10 + 0.03, 0, 1), np.clip((g.Z - zz + hh) / hh / 1.4, 0, 1)))
        for d in (-1, 1):
            g.fill(np.vstack([bez((d * 0.012, z + 0.325), (d * 0.095, z + 0.235), (d * 0.075, z + 0.185)), bez((d * 0.075, z + 0.185), (d * 0.035, z + 0.170), (d * 0.012, z + 0.215))]), dk)
    if mk == 'scar':
        x, z = o['x'], o['z']; c = bez((x * 0.98, z - w * 1.25), (x * 1.22, z - w * 1.70), (x * 1.18, z - w * 2.35)); g.line(c, (0.003, 0.018, 0.003), rgb(lab(base) * [0.72, 1.7, 1.3])); g.line(c + [0.014, 0.004], (0.001, 0.007, 0.001), rgb(lab(base) + [0.10, 0, 0]), 0.9)
    if mk == 'crack':
        r = np.random.default_rng(5); P = [np.array([-0.62, 0.70])]
        while P[-1][1] > 0.16:
            P.append(P[-1] + [r.uniform(-0.06, 0.12), -r.uniform(0.07, 0.14)])
        P = np.array(P); t = np.linspace(0, len(P) - 1, 60); P2 = np.stack([np.interp(t, range(len(P)), P[:, k]) for k in (0, 1)], -1); g.line(P2, 0.032, mc, 0.35); g.line(P2, (0.020, 0.014, 0.003), mc)
        for i in (1, 3):
            if i + 1 < len(P):
                g.line([P[i], P[i] + [0.13 * (-1) ** i, -0.09]], (0.010, 0.006, 0.001), mc)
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
