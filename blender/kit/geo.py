"""형상 도구. 좌표는 블렌더 기준: +X 왼쪽, -Y 앞, +Z 위.

모든 부품은 Part 하나다. 매개변수 면(grid, tube)은 같은 함수를 성긴 격자와 촘촘한 격자로 각각 평가해
저폴리 메시와 베이크용 고폴리 메시를 만든다. UV와 무늬 좌표(par)는 두 메시가 똑같이 공유한다.
"""
import math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

TAU = math.tau
rad = math.radians


def A(*x):
    return np.array(x, dtype=float)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a if b != a else 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def gauss(x, y, cx, cy, sx, sy):
    return np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))


def curve(keys, t):
    """제어값을 부드럽게 잇는 1차원 곡선. keys는 값 목록이거나 (위치, 값) 목록."""
    k = np.array([x[1] if isinstance(x, tuple) else x for x in keys], float)
    p = np.array([x[0] if isinstance(x, tuple) else i / max(1, len(keys) - 1) for i, x in enumerate(keys)], float)
    t = np.asarray(t, float)
    if len(k) == 1:
        return np.full(t.shape, k[0])
    m = np.zeros_like(k)
    d = np.diff(k) / np.maximum(np.diff(p), 1e-9)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(k) - 1):  # 단조 3차 보간: 오버슈트가 없어 실루엣이 울지 않는다
        m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = np.clip(np.searchsorted(p, t, side='right') - 1, 0, len(k) - 2)
    h = p[i + 1] - p[i]
    s = np.clip((t - p[i]) / np.maximum(h, 1e-9), 0, 1)
    return (2 * s**3 - 3 * s**2 + 1) * k[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (-2 * s**3 + 3 * s**2) * k[i + 1] + (s**3 - s**2) * h * m[i + 1]


class Path:
    """캣멀롬 곡선과 비틀림 없는 단면 틀."""

    def __init__(self, pts, back=(0, 1, 0), n=96):
        P = np.array(pts, float)
        if len(P) == 2:
            P = np.array([P[0], (P[0] + P[1]) / 2, P[1]])
        E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        t = np.linspace(0, len(P) - 1, n)
        i = np.minimum(t.astype(int), len(P) - 2)
        s = (t - i)[:, None]
        a, b, c, d = E[i], E[i + 1], E[i + 2], E[i + 3]
        C = 0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s**2 + (3 * b - a - 3 * c + d) * s**3)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        self.len = seg[-1]
        self.t = seg / max(seg[-1], 1e-9)
        # 제어점이 놓인 호 길이 비율. 반지름 곡선이 제어점과 정확히 맞는다.
        self.kt = np.interp(np.linspace(0, len(P) - 1, len(P)), t, self.t)
        T = norm(np.gradient(C, axis=0))
        bk = np.array(back, float)
        X = np.cross(bk, T)
        weak = np.linalg.norm(X, axis=1) < 0.15
        if weak.any():
            alt = np.cross(A(0, 0, -1) if abs(bk[2]) < 0.5 else A(0, 1, 0), T)
            X[weak] = alt[weak]
        X = norm(X)
        for j in range(1, n):  # 축이 뒤집히지 않게 앞 단면에 맞춘다
            if X[j] @ X[j - 1] < 0:
                X[j] = -X[j]
        self.C, self.T, self.X, self.Y = C, T, X, np.cross(T, X)

    def at(self, v):
        f = lambda M: np.stack([np.interp(v, self.t, M[:, k]) for k in range(3)], -1)
        return f(self.C), norm(f(self.X)), norm(f(self.Y)), norm(f(self.T))


class Part:
    """부품 하나. w: 뼈 이름, [(뼈, 비중)], 또는 f(V, uv) -> {뼈: 배열}."""
    count = 0

    def __init__(self, mat, w, *, name=None, dens=1.0, mirror=False, detail=None, solid=0.0, thick_in=True, tint=None, bevel=0.0, hard=None, hide_ao=False, late=False, seed=0, **opt):
        Part.count += 1
        self.name = name or f'p{Part.count}'
        self.mat, self.w, self.dens, self.mirror, self.detail = mat, w, dens, mirror, detail
        self.solid, self.thick_in, self.bevel, self.hard = solid, thick_in, bevel, hard
        self.hide_ao, self.late, self.seed, self.opt = hide_ao, late, seed or Part.count * 7 + 3, opt
        self.lo = self.hi = None
        self.size = (1, 1)
        self.smart = False; self.src = None; self.flow = None; self.up = 2

    # ── 매개변수 면 ─────────────────────────────────────────
    def surface(self, fn, nu, nv, closed=False, p0=False, p1=False, up=4, flip=False, uw=None):
        """fn(U, V) -> (..., 3). uw는 u의 표본 간격을 바꾸는 단조 함수(얼굴 앞쪽에 정점과 텍셀을 더 준다)."""
        def build(a, b):
            U = np.linspace(0, 1, a + 1)
            V = np.linspace(0, 1, b + 1)
            uu, vv = np.meshgrid(U, V, indexing='ij')
            P = fn(uw(uu) if uw else uu, vv)
            return P, uu, vv
        self.lo = self._mesh(*build(nu, nv), closed, p0, p1, flip, uw)
        self.hi = self._mesh(*build(nu * up, nv * up), closed, p0, p1, flip, uw)
        P, _, _ = build(max(nu, 12), max(nv, 12))
        du = np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0)
        dv = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1)
        self.size = (max(1e-3, 0.6 * du.max() + 0.4 * du.mean()), max(1e-3, dv.mean()))
        return self

    def _mesh(self, P, uu, vv, closed, p0, p1, flip, uw):
        nu, nv = P.shape[0] - 1, P.shape[1] - 1
        cols = nu if closed else nu + 1
        idx = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
        if closed:
            idx[nu] = idx[0]
        if p0:
            idx[:, 0] = idx[0, 0]
        if p1:
            idx[:, nv] = idx[0, nv]
        V = P.reshape(-1, 3)
        if p0:
            V[idx[0, 0]] = P[:cols, 0].mean(0)
        if p1:
            V[idx[0, nv]] = P[:cols, nv].mean(0)
        F, UV = [], []
        for i in range(nu):
            for j in range(nv):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if p0 and j == 0:
                    q = [q[0], q[2], q[3]]
                elif p1 and j == nv - 1:
                    q = [q[0], q[1], q[2]]
                if flip:
                    q = q[::-1]
                F.append([idx[a] for a in q])
                UV.append([(uu[a], vv[a]) for a in q])
        bad = [f for f in F if len(set(int(x) for x in f)) < len(f)]
        if bad:
            raise ValueError(f'{self.name}: 찌그러진 면 {len(bad)}개 (nu={nu}, nv={nv})')
        used = np.unique(np.concatenate([np.array(f) for f in F]))
        re = np.full(len(V), -1)
        re[used] = np.arange(len(used))
        return dict(V=V[used], F=[[int(re[k]) for k in f] for f in F], UV=UV, vu=np.stack([uu.reshape(-1)[used], vv.reshape(-1)[used]], -1))

    def tube(self, pts, r, nu=10, nv=None, back=(0, 1, 0), cap0=True, cap1=True, sect=None, twist=0.0, up=4, power=2.0, rkeys=None, flip=False, round0=0.0, round1=0.0):
        """제어점을 따라가는 관. r은 제어점마다 반지름 또는 (가로, 세로). sect(θ, v)는 반지름 배율."""
        path = Path(pts, back)
        n = len(r)
        keys = rkeys if rkeys is not None else (path.kt if n == len(path.kt) else np.linspace(0, 1, n))
        rx = [(float(k), x[0] if isinstance(x, (tuple, list)) else x) for k, x in zip(keys, r)]
        ry = [(float(k), x[1] if isinstance(x, (tuple, list)) else x) for k, x in zip(keys, r)]
        nv = nv or max(2, 2 * (len(pts) - 1))
        L = path.len
        big = lambda x: max(x) if isinstance(x, (tuple, list)) else x
        # 끝마개는 전용 줄을 쓴다. 뾰족한 끝은 줄 없이 한 점으로 모은다.
        tip = min(0.0045, 0.4 * max(big(x) for x in r))  # 굵기가 고른 가는 줄은 뾰족한 끝이 아니다
        k0 = 0 if not cap0 or big(r[0]) < tip else 2 if round0 > 0.02 else 1
        k1 = 0 if not cap1 or big(r[-1]) < tip else 2 if round1 > 0.02 else 1
        nv = max(nv, 2 if cap0 and cap1 and not k0 and not k1 else 1)
        n0 = nv + k0 + k1; c0, c1 = k0 / n0, k1 / n0; w0, w1 = min(max(round0, 1e-5) / L, 0.45), min(max(round1, 1e-5) / L, 0.45)
        if not k0:
            w0 = 0.0
        if not k1:
            w1 = 0.0

        def fn(U, V0):
            q0 = np.clip(V0 / c0, 0, 1) if k0 else np.ones_like(V0); q1 = np.clip((1 - V0) / c1, 0, 1) if k1 else np.ones_like(V0)
            V = w0 + (1 - w0 - w1) * np.clip((V0 - c0) / max(1 - c0 - c1, 1e-9), 0, 1)
            kr = 1.0
            for q, w, rd, sg in ((q0, w0, round0, -1), (q1, w1, round1, 1)):
                if rd > 0:
                    V = V + sg * w * np.cos(q * math.pi / 2) * (q < 1); kr = kr * np.sin(q * math.pi / 2)
                else:
                    kr = kr * q
            V = np.clip(V, 0, 1)
            th = TAU * U + math.pi / 2 + twist * V
            C, X, Y, T = path.at(V)
            ax, ay = curve(rx, V) * kr, curve(ry, V) * kr
            c, s = np.cos(th), np.sin(th)
            if power != 2.0:
                q = (np.abs(c) ** power + np.abs(s) ** power) ** (-1 / power)
                c, s = c * q, s * q
            k = sect(th, V) if sect else 1.0
            return C + X * (ax * c * k)[..., None] + Y * (ay * s * k)[..., None]
        return self.surface(fn, nu, n0, closed=True, p0=cap0, p1=cap1, up=up, flip=flip)

    def ell(self, c, r, nu=14, nv=10, deform=None, up=4, rot=None):
        c = A(*c); r = A(*(r if isinstance(r, (tuple, list)) else (r, r, r)))
        M = np.array(rot.to_3x3()) if rot is not None else None

        def fn(U, V):
            a, e = TAU * U + math.pi / 2, (V - 0.5) * math.pi
            p = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
            if deform:
                p = deform(p)
            p = p * r
            if M is not None:
                p = p @ M.T
            return c + p
        return self.surface(fn, nu, nv, closed=True, p0=True, p1=True, up=up)

    # ── 각진 부품 ─────────────────────────────────────────
    def prism(self, poly, t, origin=(0, 0, 0), X=(1, 0, 0), Y=(0, 0, 1), taper=None, bevel=0.0, seg=1, ridge=0.0):
        """2차원 윤곽을 두께 t로 세운 판. ridge가 있으면 가운데 능선을 솟게 해 칼날이 된다."""
        X, Y = norm(A(*X)), norm(A(*Y)); Z = np.cross(X, Y); o = A(*origin)
        bm = bmesh.new()
        pts = [A(*p) for p in poly]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts = pts[::-1]
        top = [bm.verts.new(o + X * p[0] + Y * p[1] + Z * t / 2) for p in pts]
        bot = [bm.verts.new(o + X * p[0] + Y * p[1] - Z * t / 2) for p in pts]
        bm.faces.new(top); bm.faces.new(bot[::-1])
        n = len(pts)
        for i in range(n):
            bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
        return self._hard(bm, bevel, seg)

    def box(self, c, s, bevel=0.01, rot=None, taper=(1, 1), seg=1):
        bm = bmesh.new()
        M = Matrix.Translation(Vector(c)) @ (rot.to_4x4() if rot is not None else Matrix())
        vs = []
        for z in (-1, 1):
            k = taper if z > 0 else (1, 1)
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(bm.verts.new(M @ Vector((x * s[0] * k[0], y * s[1] * k[1], z * s[2]))))
        for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([vs[i] for i in f])
        return self._hard(bm, bevel, seg)

    def _hard(self, bm, bevel, seg):
        bm.normal_update()
        def pack(b):
            b.verts.ensure_lookup_table(); b.verts.index_update()
            return dict(V=np.array([v.co[:] for v in b.verts], float), F=[[v.index for v in f.verts] for f in b.faces], UV=None, vu=None)
        def bev(b, s):
            if bevel > 0:
                bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=s, profile=0.6, affect='EDGES', clamp_overlap=True)
            bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
            return b
        self.base = bm.copy()
        lo = bev(bm, seg)
        self.lo = pack(lo); self.hi = None
        lo.free(); self.smart = True; self.hard = self.hard if self.hard is not None else 40
        V = self.lo['V']; ext = V.max(0) - V.min(0); o = np.argsort(-ext)
        self.size = (float(ext[o[1]]), float(ext[o[0]]))
        n01 = (V - V.min(0)) / np.maximum(ext, 1e-9)
        self.lo['vu'] = n01[:, [o[1], o[0]]]; self.lo['PAR'] = [[tuple(self.lo['vu'][k]) for k in f] for f in self.lo['F']]
        self.lo['UV'] = box_uv(V, self.lo['F'])
        return self

    def xf(self, M):
        """부품 전체를 옮긴다(무기, 모자 등)."""
        M = np.array(M)
        for m in (self.lo, self.hi):
            if m is not None:
                m['V'] = m['V'] @ M[:3, :3].T + M[:3, 3]
        return self


def box_uv(V, F):
    """면의 방향을 여섯 축으로 나눠 실제 크기 그대로 펼친다."""
    out = []
    for f in F:
        P = V[f]; n = np.zeros(3)
        for i in range(len(f)):
            n += np.cross(P[i] - P[0], P[(i + 1) % len(f)] - P[0])
        k = int(np.argmax(np.abs(n) * [1.0, 1.02, 1.01])); a, b = [(1, 2), (0, 2), (0, 1)][k]; s = 1 if n[k] > 0 else -1
        # 축과 부호가 다르면 떨어진 조각이 되도록 멀리 옮긴다
        out.append([(float(p[a]) * s + 40 * (k * 2 + (s > 0)), float(p[b])) for p in P])
    return out


def xform(loc=(0, 0, 0), rot=None, scale=1.0):
    R = rot.to_4x4() if rot is not None else Matrix()
    return Matrix.Translation(Vector(loc)) @ R @ Matrix.Scale(scale, 4)


def rot_axis(axis, deg):
    return Matrix.Rotation(rad(deg), 3, axis)


# ── 비중 도우미 ─────────────────────────────────────────
def along(bones, stops, blend=0.12, axis='v'):
    """관의 길이 방향으로 뼈를 바꿔 준다. stops는 뼈 사이 경계(0..1)."""
    def f(V, uv):
        t = uv[:, 1]
        out = {}
        for i, b in enumerate(bones):
            a = smooth(stops[i - 1] - blend, stops[i - 1] + blend, t) if i else np.ones_like(t)
            z = 1 - smooth(stops[i] - blend, stops[i] + blend, t) if i < len(bones) - 1 else np.ones_like(t)
            out[b] = out.get(b, 0) + a * z
        return out
    return f


def by_height(stops):
    """[(높이, {뼈: 비중})] 사이를 보간한다."""
    zs = [s[0] for s in stops]
    names = sorted({b for s in stops for b in s[1]})
    return lambda V, uv: {b: np.interp(V[:, 2], zs, [s[1].get(b, 0) for s in stops]) for b in names}


# ── 블렌더 메시 ─────────────────────────────────────────
def flip_name(b):
    import re
    return re.sub(r'(?<=[a-z])([LR])(?=\d*$)', lambda m: 'R' if m[1] == 'L' else 'L', b)


def mesh_object(name, m, par=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(m['V'].tolist(), [], m['F'])
    if m['UV'] is not None:
        flat = np.array([c for f in m['UV'] for c in f], float)
        for layer in ('UVMap', 'par'):
            me.uv_layers.new(name=layer).data.foreach_set('uv', flat.ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob
