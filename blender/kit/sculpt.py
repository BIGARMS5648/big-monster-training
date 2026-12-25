"""조각. 덩어리를 복셀 리메시로 녹여 붙이고, 붓질로 형태를 잡은 다음, 깨끗한 격자를 그 표면에 투영한다."""
import math
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .geo import TAU, Part, mesh_object, norm, curve
from .plugin import run


class Sculpt:
    def __init__(s, blobs, voxel, smooth=4, sym=True):
        obs = []
        for p in blobs:
            m = p.hi or p.lo
            obs.append(mesh_object('blob', dict(m, UV=None)))
            if p.mirror:
                V = m['V'] * [-1, 1, 1]; obs.append(mesh_object('blob', dict(V=V, F=[f[::-1] for f in m['F']], UV=None)))
        bpy.context.view_layer.update()
        for o in bpy.context.view_layer.objects:
            if o:
                o.select_set(False)
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active; ob.name = 'Sculpt'
        run('sculpt_ops', objects=[ob.name], ops=[f'remesh={voxel}'] + ([f'smooth={smooth}', 'apply'] if smooth else []))
        s.ob, s.sym, s.voxel = ob, sym, voxel
        n = len(ob.data.vertices); a = np.empty(n * 3); ob.data.vertices.foreach_get('co', a); s.V = a.reshape(-1, 3).copy()
        e = np.empty(len(ob.data.edges) * 2, int); ob.data.edges.foreach_get('vertices', e); s.E = e.reshape(-1, 2)
        s.F = [tuple(p.vertices) for p in ob.data.polygons]; s.normals()

    def normals(s):
        s.ob.data.vertices.foreach_set('co', s.V.ravel()); s.ob.data.update(); a = np.empty(len(s.V) * 3); s.ob.data.vertices.foreach_get('normal', a); s.N = a.reshape(-1, 3)

    def _both(s, c):
        c = np.array(c, float); yield c, np.ones(3)
        if s.sym and np.abs(np.atleast_2d(c)[:, 0]).max() > 1e-6:
            yield c * [-1, 1, 1], np.array([-1, 1, 1])

    # ── 붓 ──
    def pull(s, c, r, d, dir=None):
        """둥근 붓으로 밀거나 당긴다. r은 반지름(값 하나 또는 축마다)."""
        for q, f in s._both(c):
            t = np.clip(1 - (((s.V - q) / r) ** 2).sum(1), 0, 1) ** 2; s.V += (s.N if dir is None else np.array(dir) * f) * (t * d)[:, None]
        s.normals(); return s

    def _line(s, P):
        d = np.full(len(s.V), 1e9); at = np.zeros(len(s.V)); P = np.array(P, float); k = 0; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
            ab = b - a; t = np.clip(((s.V - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); q = np.linalg.norm(s.V - a - t[:, None] * ab, axis=1); w = q < d; d[w] = q[w]; at[w] = (L[i] + t * (L[i + 1] - L[i]))[w] / L[-1]
        return d, at

    def crease(s, P, r, depth, lip=0.35, fade=0.15):
        """선을 따라 파내고 양옆을 살짝 돋운다. depth가 음수면 솟는 능선."""
        for q, _ in s._both(P):
            d, at = s._line(q); e = np.clip(np.minimum(at, 1 - at) / max(fade, 1e-6), 0, 1) if fade else 1.0; s.V -= s.N * ((np.exp(-(d / r) ** 2) - lip * np.exp(-((d - r * 1.9) / r) ** 2)) * depth * (0.25 + 0.75 * e))[:, None]
        s.normals(); return s

    def flatten(s, c, r, n, k=0.7):
        for q, f in s._both(c):
            m = norm(np.array(n, float) * f); t = np.clip(1 - (((s.V - q) / r) ** 2).sum(1), 0, 1) ** 1.2; h = (s.V - q) @ m; s.V -= m * (np.maximum(h, 0) * t * k)[:, None]
        s.normals(); return s

    def noise(s, amp, freq, seed=0, oct=3):
        from .paint import fbm
        s.V += s.N * (fbm(s.V * freq, seed, oct) * amp)[:, None]; s.normals(); return s

    def smooth(s, it=2, k=0.5, mask=None):
        n = len(s.V); deg = np.bincount(s.E.ravel(), minlength=n)[:, None]
        for _ in range(it):
            a = np.zeros_like(s.V); np.add.at(a, s.E[:, 0], s.V[s.E[:, 1]]); np.add.at(a, s.E[:, 1], s.V[s.E[:, 0]]); d = (a / np.maximum(deg, 1) - s.V) * k; s.V += d if mask is None else d * mask[:, None]
        s.normals(); return s

    def deform(s, f):
        s.V = f(s.V.copy()); s.normals(); return s

    # ── 투영 ──
    def bvh(s):
        return BVHTree.FromPolygons([tuple(v) for v in s.V], s.F)

    def star(s, c, na=144, ne=84):
        """중심에서 사방으로 쏘아 만든 반지름 표. 머리처럼 별 모양인 형태에 쓴다."""
        T = s.bvh(); az = np.linspace(-math.pi, math.pi, na + 1); el = np.linspace(-math.pi / 2, math.pi / 2, ne + 1); R = np.zeros((na + 1, ne + 1)); o = Vector(c)
        for i, a in enumerate(az):
            for j, e in enumerate(el):
                h = T.ray_cast(o, Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))); R[i, j] = h[3] if h[0] is not None else np.nan
        return Field(np.array(c, float), az, el, _fillnan(R), 'star')

    def column(s, axis, z0, z1, na=120, nz=64):
        """세로축에서 수평으로 쏘아 만든 표. axis(z)는 축의 y 위치."""
        T = s.bvh(); az = np.linspace(-math.pi, math.pi, na + 1); zz = np.linspace(z0, z1, nz + 1); R = np.zeros((na + 1, nz + 1))
        for j, z in enumerate(zz):
            o = Vector((0, float(axis(z)), float(z)))
            for i, a in enumerate(az):
                h = T.ray_cast(o, Vector((math.sin(a), -math.cos(a), 0))); R[i, j] = h[3] if h[0] is not None else np.nan
        return Field(axis, az, zz, _fillnan(R), 'column')

    def row(s, axis, y0, y1, na=96, ny=80):
        """등뼈를 따라가며 둘레로 쏘아 만든 표(네발 짐승 몸통). axis(y)는 등뼈의 높이."""
        T = s.bvh(); az = np.linspace(-math.pi, math.pi, na + 1); yy = np.linspace(y0, y1, ny + 1); R = np.zeros((na + 1, ny + 1))
        for j, y in enumerate(yy):
            o = Vector((0, float(y), float(axis(y))))
            for i, a in enumerate(az):
                h = T.ray_cast(o, Vector((math.sin(a), 0, math.cos(a)))); R[i, j] = h[3] if h[0] is not None else np.nan
        return Field(axis, az, yy, _fillnan(R), 'row')

    def drop(s):
        me = s.ob.data; bpy.data.objects.remove(s.ob); bpy.data.meshes.remove(me); bpy.context.view_layer.update()

    def retopo(s, mat, w, tris, flow=None, method='decimate', **o):
        """별 모양이 아닌 몸은 플러그인의 auto_retopo로 줄이고 펼친다. 고폴리는 저폴리를 쪼개 조각에 다시 붙여 만든다."""
        run('auto_retopo', objects=[s.ob.name], method=method, tris=tris)
        lo = bpy.data.objects[s.ob.name + '_low']; p = Part(mat, w, **o); me = lo.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V)
        for u in list(me.uv_layers):
            me.uv_layers.remove(u)
        run('uv_pack', objects=[lo.name], method='smart', angle=70.0, res=1024, margin_px=3)
        me = lo.data; uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); F = [tuple(f.vertices) for f in me.polygons]
        # 텍셀 밀도를 다른 부품과 맞춘다: 펼친 넓이가 실제 넓이와 같아지는 배율
        ar = sum(f.area for f in me.polygons); ua = 0; k = 0; UV = []
        for f in F:
            q = uv[k:k + len(f)]; k += len(f); UV.append([tuple(x) for x in q]); ua += abs(sum(q[i][0] * q[(i + 1) % len(f)][1] - q[(i + 1) % len(f)][0] * q[i][1] for i in range(len(f)))) / 2
        g = math.sqrt(ar / max(ua, 1e-9)); V = V.reshape(-1, 3); p.lo = dict(V=V, F=[list(f) for f in F], UV=[[(a * g, b * g) for a, b in f] for f in UV], vu=np.zeros((len(V), 2)), PAR=[[(0.5, 0.5)] * len(f) for f in F]); p.smart = True; p.size = (0.3, 0.3); p.src = s; p.flow = flow; p.up = 2
        bpy.data.objects.remove(lo); return p


def _fillnan(R):
    if np.isnan(R).any():
        from scipy import ndimage as nd
        i = nd.distance_transform_edt(np.isnan(R), return_distances=False, return_indices=True); R = R[tuple(i)]
    R[-1] = R[0]; return R


class Field:
    """방향으로 찾아보는 표면. 옷, 갑옷, 머리카락이 이 표면에서 일정 간격을 띄워 얹힌다."""

    def __init__(s, c, a, b, R, kind):
        s.c, s.a, s.b, s.R, s.kind = c, a, b, R, kind

    def r(s, a, b):
        a = (np.asarray(a, float) + math.pi) % TAU - math.pi; b = np.clip(b, s.b[0], s.b[-1]); a, b = np.broadcast_arrays(a, b); x = (a - s.a[0]) / (s.a[1] - s.a[0]); y = (b - s.b[0]) / (s.b[1] - s.b[0])
        i = np.clip(x.astype(int), 0, len(s.a) - 2); j = np.clip(y.astype(int), 0, len(s.b) - 2); fx, fy = x - i, y - j; R = s.R; return (R[i, j] * (1 - fx) + R[i + 1, j] * fx) * (1 - fy) + (R[i, j + 1] * (1 - fx) + R[i + 1, j + 1] * fx) * fy

    def at(s, a, b, off=0.0, k=1.0):
        """star: (방위, 고도), column: (방위, 높이). off는 바깥으로 띄우는 거리."""
        r = s.r(a, b) * k + off; a, b = np.asarray(a, float), np.asarray(b, float)
        if s.kind == 'star':
            return s.c + np.stack([np.cos(b) * np.sin(a) * r, -np.cos(b) * np.cos(a) * r, np.sin(b) * r], -1)
        a, b = np.broadcast_arrays(a, b)
        if s.kind == 'row':
            return np.stack([np.sin(a) * r, b, s.c(b) + np.cos(a) * r], -1)
        return np.stack([np.sin(a) * r, s.c(b) - np.cos(a) * r, b], -1)
