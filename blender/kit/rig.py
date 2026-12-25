"""뼈대 만들기와 동작 굽기.

동작은 조종값(골반·가슴·머리의 방향, 손·발이 있어야 할 자리, 무기가 향하는 쪽)으로 짜고
프레임마다 두 마디 역운동학으로 풀어 Blender 액션에 키로 굽는다. 몸집과 무기가 달라도 같은 동작이 맞는다.

조종값의 좌표: l=캐릭터의 왼쪽, f=앞, u=위. 손과 무기 방향은 (방위, 고도)로 적는다. 방위 0=앞, +는 왼쪽.
"""
import math
import numpy as np
import bpy
from mathutils import Matrix, Quaternion, Vector
from .geo import A, norm, lerp

FPS = 30
D2R = math.pi / 180
X, Y, Z = np.eye(3)


# ── 뼈대 ─────────────────────────────────────────
def armature(c, name='Rig'):
    ar = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, ar); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n, (pr, h, t) in c.J.items():
        e = ar.edit_bones.new(n); e.head, e.tail = Vector(h), Vector(t)
        if e.length < .012:
            e.tail = e.head + (e.tail - e.head).normalized() * .012 if e.length > 1e-6 else e.head + Vector((0, 0, .02))
        e.align_roll(Vector((0, -1, 0)) if abs(e.vector.normalized().y) < .9 else Vector((0, 0, 1)))
    for n, (pr, h, t) in c.J.items():
        if pr:
            ar.edit_bones[n].parent = ar.edit_bones[pr]
    bpy.ops.object.mode_set(mode='OBJECT'); ar.display_type = 'STICK'; return ob


def bind(ar, mesh):
    mesh.parent = ar; m = mesh.modifiers.new('뼈대', 'ARMATURE'); m.object = ar; return mesh


# ── 회전 도우미 ─────────────────────────────────────────
def rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def eul(e):
    """(숙임+, 왼쪽으로 돌기+, 왼쪽으로 기울기+) 도 → 회전."""
    return rz(e[1] * D2R) @ rx(e[0] * D2R) @ ry(e[2] * D2R)


def quat(M):
    return Matrix(M.tolist()).to_quaternion()


def mid(Ma, Mb, t):
    return np.array(quat(Ma).slerp(quat(Mb), t).to_matrix())


def pol(az, el, r=1.0):
    a, e = az * D2R, el * D2R; return A(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)) * r


def lfu(v):
    return A(v[0], -v[1], v[2])


def frame(d, n):
    d = norm(d); n = n - d * (n @ d); L = np.linalg.norm(n); n = n / L if L > 1e-6 else norm(np.cross(d, A(.3, .5, .8))); return np.stack([d, n, np.cross(d, n)], 1)


def axis_rot(ax, a):
    return np.array(Quaternion(Vector(ax), a).to_matrix())


def ik(S, T, a, b, pole, stretch=1.0):
    """두 마디: 팔꿈치(무릎) 자리와 끝 자리, 굽힘 축, 늘어남."""
    d = T - S; L = np.linalg.norm(d); u = d / max(L, 1e-6); k = 1.0; m = (a + b) * .9985
    if L > m:
        k = min(L / m, stretch); L = min(L, m * k)
    a, b = a * k, b * k; L = max(L, abs(a - b) + 1e-4); ca = np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1); sa = math.sqrt(1 - ca * ca); p = pole - u * (pole @ u); n = np.linalg.norm(p); p = p / n if n > 1e-5 else norm(np.cross(u, A(.2, .1, .9)))
    return S + u * (a * ca) + p * (a * sa), S + u * L, np.cross(u, p), k


# ── 조종값 보간 ─────────────────────────────────────────
EASE = {'io': lambda t: t * t * (3 - 2 * t), 'in': lambda t: t ** 2.3, 'out': lambda t: 1 - (1 - t) ** 2.5, 'lin': lambda t: t, 'hold': lambda t: 1 - (1 - t) ** 4, 'back': lambda t: 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2, 'whip': lambda t: t ** 3.2}
# 골반이 먼저, 손이 뒤따르는 시간 차(초). 겹침 동작을 만든다.
LAG = dict(p=.022, h=.022, c=.008, n=-.012, w=-.012, wl=-.012, R=0, L=0, A=.01, B=.01)


class Clip:
    def __init__(s, name, dur, keys, loop=False, base=None, two=False, sp='w', stretch=1.18, lag=1.0, fn=None):
        s.name, s.dur, s.loop, s.two, s.sp, s.stretch, s.lag = name, dur, loop, two, sp, stretch, lag; s.base = base or {}; s.fn = fn; s.keys = []
        for k in keys or []:
            t, p = k[0], dict(s.base, **k[1]); s.keys.append((t, p, k[2] if len(k) > 2 else 'io'))

    def at(s, t):
        """정규화한 시간 t의 조종값."""
        if s.fn:
            return dict(s.base, **s.fn(t % 1.0 if s.loop else t))
        out = {}; names = set().union(*(k[1].keys() for k in s.keys))
        for n in names:
            q = t + LAG.get(n, 0) * s.lag / s.dur; q = q % 1.0 if s.loop else min(max(q, 0), 1); K = s.keys; i = 0
            while i < len(K) - 2 and q > K[i + 1][0]:
                i += 1
            a, b = K[i], K[min(i + 1, len(K) - 1)]; va, vb = a[1].get(n), b[1].get(n)
            if va is None or vb is None:
                v = va if va is not None and (vb is None or q < (a[0] + b[0]) / 2) else vb
            else:
                f = EASE[b[2]](min(max((q - a[0]) / max(b[0] - a[0], 1e-6), 0), 1)); v = tuple(x + (y - x) * f for x, y in zip(va, vb)) if isinstance(va, (tuple, list)) else va + (vb - va) * f
            if v is not None:
                out[n] = v
        return out


# ── 자세 풀기 ─────────────────────────────────────────
class Solver:
    """뼈의 새 방향(세계 회전 변화 D)과 자리를 조종값에서 구한다."""

    def __init__(s, c):
        J = c.J; s.c, s.J = c, J; s.rest = {n: A(*v[1]) for n, v in J.items()}; s.par = {n: v[0] for n, v in J.items()}; s.quad = c.L['rig'] == 'quad'; P = s.rest
        s.legs = 'legL' in J and np.linalg.norm(P['legL'] - P['shinL']) + np.linalg.norm(P['shinL'] - P['footL']) > .05
        s.arms = 'armL' in J; s.nose = P['hips'][2]; s.hz = s.nose; s.rz = max(s.hz, float(c.hc[2]) * .42)
        s.al = (np.linalg.norm(P['armL'] - P['foreL']) + np.linalg.norm(P['foreL'] - P['handL'])) if s.arms else .3
        s.ll = (np.linalg.norm(P['legL'] - P['shinL']) + np.linalg.norm(P['shinL'] - P['footL'])) if s.legs else .3
        s.ref = {}
        for a, b, h in (('arm', 'fore', 'hand'), ('leg', 'shin', 'foot')):
            for q in 'LR':
                if a + q not in J:
                    continue
                S, E, T = P[a + q], P[b + q], P[h + q]; u = norm(T - S); o = E - S - u * ((E - S) @ u); df = A(0, 1, 0) if a == 'arm' else A(0, -1, 0); pole = norm(o) if np.linalg.norm(o) > .006 else df; n = np.cross(u, pole); s.ref[a + q] = (frame(E - S, n), frame(T - E, n), pole)
        g = getattr(c, 'gp', None); ad = getattr(c, 'ad', None); s.grip = {'L': g, 'R': None if g is None else g * A(-1, 1, 1)}; s.edge = {'L': ad, 'R': None if ad is None else ad * A(-1, 1, 1)}
        s.grip2 = c.info.get('grip2')

    def solve(s, q, two=False, sp='w', stretch=1.18):
        P, par, D, O = s.rest, s.par, {}, {}; k = s.quad; I = np.eye(3)
        Dh, Dc, Dn = eul(q.get('h', (0, 0, 0))), eul(q.get('c', (0, 0, 0))), eul(q.get('n', (0, 0, 0))); sc = q.get('q', 1.0)
        D['root'] = I; O['root'] = P['root'] + lfu(q.get('r', (0, 0, 0))) * s.rz; D['hips'] = Dh; O['hips'] = O['root'] + P['hips'] - P['root'] + lfu(q.get('p', (0, 0, 0))) * s.hz
        def put(n, M, pos=None):
            pr = par[n]; D[n] = M; O[n] = O[pr] + D[pr] @ (P[n] - P[pr]) if pos is None else pos
        put('spine', mid(Dh, Dc, .5)); put('chest', Dc); put('neck', eul(q['k']) if 'k' in q else mid(Dc, Dn, .5)); put('head', Dn)
        if 'jaw' in par:
            put('jaw', Dn @ rx(q.get('j', 0) * D2R))
        if s.arms and not k:
            ce = lambda: (O['chest'] + Dc @ ((P['armL'] + P['armR']) / 2 - P['chest'])); C = ce(); B = Dc if sp == 'c' else I; al = s.al; W = {}
            for sd in ('R', 'L'):
                f = 1 if sd == 'L' else -1; put('arm' + sd, Dc); S = O['arm' + sd]; wk = 'w' if sd == 'R' else 'wl'; dr = q.get(wk); N = q.get('N' if sd == 'R' else 'Nl'); g = s.grip[sd]; gr = g - P['hand' + sd]; follow = two and sd == 'L' and s.grip2 is not None
                if follow:
                    dw = W['dir']; T = W['pos'] + dw * s.grip2 * q.get('g', 1.0)
                else:
                    h = q.get(sd, (f * 60, -62, 1.0)); T = C + B @ pol(*h[:2], h[2] * al); dw = B @ pol(*dr) if dr is not None else None
                pole = B @ lfu(q.get('e' + sd, (f * .62, -.55, -.62))); a, b = np.linalg.norm(P['arm' + sd] - P['fore' + sd]), np.linalg.norm(P['fore' + sd] - P['hand' + sd]); fr0 = frame(A(0, -1, 0), s.edge[sd]); H = None; Tw = T - norm(T - S) * np.linalg.norm(gr)
                for _ in range(3):
                    E, W_, n, kk = ik(S, Tw, a, b, pole, stretch); fd = norm(W_ - E); F1, F2, _p = s.ref['arm' + sd]; Du, Df = frame(E - S, n) @ F1.T, frame(fd, n) @ F2.T
                    if dw is None:
                        H = Df
                    else:
                        xe = q.get('x' if sd == 'R' else 'xl'); ed = B @ pol(*xe) if xe is not None else np.cross(B @ lfu(N), dw) if N is not None else fd + dw * 1e-3
                        if xe is None and N is None and abs(fd @ dw) > .92:  # 팔과 무기가 한 줄이면 손등 쪽을 날로 삼는다
                            ed = norm(np.cross(np.cross(dw, A(0, 0, 1)) + 1e-4, dw)) * -1
                        H = frame(dw, ed) @ fr0.T
                    Tw = T - H @ gr
                # 손목 비틀림의 절반을 아래팔이 나눠 갖는다
                R = H @ Df.T; r = quat(R); ax = Vector(fd); v = Vector((r.x, r.y, r.z)); tw = 2 * math.atan2(v.dot(ax), r.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi; Df = axis_rot(fd, max(-1.4, min(1.4, tw * .55))) @ Df
                put('arm' + sd, Du); put('fore' + sd, Df, E); put('hand' + sd, H, W_)
                if sd == 'R' and dw is not None:
                    W.update(dir=dw, pos=W_ + H @ gr)
        limbs = [('leg', 'shin', 'foot', 'hips', 'AB')] + ([('arm', 'fore', 'hand', 'chest', 'FG')] if k else [])
        if s.legs:
            for a, b, h, pr, ks in limbs:
                for sd, key in zip('LR', ks):
                    f = q.get(key, (0, 0, 0)); f = tuple(f) + (0,) * (5 - len(f)); put(a + sd, D[pr]); S = O[a + sd]; T = O['root'] + P[h + sd] - P['root'] + lfu(f[:3]) * s.ll; Y_ = rz(f[4] * D2R); F1, F2, pole = s.ref[a + sd]; la, lb = np.linalg.norm(P[a + sd] - P[b + sd]), np.linalg.norm(P[b + sd] - P[h + sd]); po = Y_ @ (mid(I, D[pr], .5) @ pole)
                    E, W_, n, kk = ik(S, T, la, lb, po, 1.0); put(a + sd, frame(E - S, n) @ F1.T); put(b + sd, frame(W_ - E, n) @ F2.T, E); put(h + sd, Y_ @ rx(f[3] * D2R), W_)
        yw = q.get('y')
        if yw is not None:  # 온몸을 세로축으로 돌린다
            M = rz(yw * D2R); o = O['root'].copy()
            for n in D:
                D[n] = M @ D[n]; O[n] = o + M @ (O[n] - o)
        return D, O, sc


# ── 굽기 ─────────────────────────────────────────
SKIP = ('wing', 'cape', 'hair', 'tail', 'robe', 'ear', 'lid', 'flame', 'wpn', 'off')


def bake(ar, solver, clip, fps=FPS, extra=None):
    """클립을 풀어 액션으로 굽는다. extra(t) -> {뼈: 회전 변화}는 날개처럼 따로 도는 뼈용."""
    J = solver.J; ob = ar; n = max(2, int(round(clip.dur * fps))); names = [b for b in J if not b.startswith(SKIP)]; Rb = {b: np.array(ob.data.bones[b].matrix_local.to_3x3()) for b in J}; rel = {b: P for b, P in solver.rest.items()}
    qs, ls, ss = {b: [] for b in names}, {b: [] for b in names}, []
    for i in range(n + 1):
        t = i / n; D, O, sc = solver.solve(clip.at(t), clip.two, clip.sp, clip.stretch); ss.append(sc)
        for b in names:
            if b not in D:
                D[b] = D[solver.par[b]]; O[b] = O[solver.par[b]] + D[b] @ (rel[b] - rel[solver.par[b]])
            pr = solver.par[b]; Dp = D[pr] if pr else np.eye(3); Op = O[pr] if pr else np.zeros(3); rp = rel[pr] if pr else np.zeros(3)
            qs[b].append(quat(Rb[b].T @ Dp.T @ D[b] @ Rb[b])); ls[b].append(Rb[b].T @ (Dp.T @ (O[b] - Op) - (rel[b] - rp)))
    old = bpy.data.actions.get(clip.name)
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(clip.name); act.use_fake_user = True; ob.animation_data_create(); ob.animation_data.action = act
    if clip.loop:
        act.use_cyclic = True
    act.use_frame_range = True; act.frame_start, act.frame_end = 0, n; fr = np.arange(n + 1, dtype=np.float32)
    def curve(path, idx, val, grp):
        fc = act.fcurve_ensure_for_datablock(ob, path, index=idx, group_name=grp); fc.keyframe_points.add(n + 1 - len(fc.keyframe_points)); co = np.empty((n + 1) * 2, np.float32); co[0::2], co[1::2] = fr, val; fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.full(n + 1, 1, np.int32)); fc.update()
    for b in names:
        if b in ('root',) and abs(np.array(ss) - 1).max() < 1e-4 and np.abs(np.array(ls[b])).max() < 1e-5 and min(abs(x.w) for x in qs[b]) > 1 - 1e-6:
            continue
        Q = qs[b]
        for i in range(1, len(Q)):
            if Q[i].dot(Q[i - 1]) < 0:
                Q[i].negate()
        q = np.array([x[:] for x in Q]); l = np.array(ls[b]); p = f'pose.bones["{b}"].'
        for k in range(4):
            curve(p + 'rotation_quaternion', k, q[:, k], b)
        if np.abs(l).max() > 2e-4:
            for k in range(3):
                curve(p + 'location', k, l[:, k], b)
    if abs(np.array(ss) - 1).max() > 1e-4:  # 찌그러짐: 부피를 지키며 늘이고 누른다
        z = np.array(ss); w = 1 / np.sqrt(np.maximum(z, .2)); V = np.stack([w, w, z], 1); R = Rb['root']; m = np.abs(R.T).argmax(1)
        for k in range(3):
            curve('pose.bones["root"].scale', k, V[:, m[k]], 'root')
    return act


def flap(ar, c, fps=FPS):
    """날갯짓. 다른 동작과 따로 겹쳐 돈다."""
    if 'wingL1' not in c.J:
        return None
    k = c.L.get('back') or 'feather'; dur, a1, a2 = {'bat': (.95, 24, 20), 'feather': (1.05, 22, 18), 'insect': (.16, 34, 6), 'leafwing': (1.6, 14, 12)}.get(k, (1, 20, 16)); n = max(4, int(round(dur * fps))); act = bpy.data.actions.new('flap'); act.use_fake_user = True; ar.animation_data_create(); ar.animation_data.action = act; act.use_frame_range = True; act.frame_start, act.frame_end = 0, n; act.use_cyclic = True
    Rb = {b: np.array(ar.data.bones[b].matrix_local.to_3x3()) for b in c.J}; cur = {}
    for i in range(n + 1):
        t = i / n * 2 * math.pi
        for sd, f in (('L', 1), ('R', -1)):
            y = (a1 * math.sin(t) + (0 if k == 'insect' else 6)) * f; z = (a1 * .5 * math.sin(t + .5)) * f; D1 = rz(-z * D2R) @ ry(-y * D2R); D2 = D1 @ ry(-(a2 * math.sin(t - .9)) * f * D2R); pr = c.J[f'wing{sd}1'][0]
            for b, Dp, D in ((f'wing{sd}1', np.eye(3), D1), (f'wing{sd}2', D1, D2)):
                cur.setdefault(b, []).append(quat(Rb[b].T @ Dp.T @ D @ Rb[b]))
    for b, Q in cur.items():
        for i in range(1, len(Q)):
            if Q[i].dot(Q[i - 1]) < 0:
                Q[i].negate()
        q = np.array([x[:] for x in Q])
        for k_ in range(4):
            fc = act.fcurve_ensure_for_datablock(ar, f'pose.bones["{b}"].rotation_quaternion', index=k_, group_name=b); fc.keyframe_points.add(n + 1 - len(fc.keyframe_points)); co = np.empty((n + 1) * 2, np.float32); co[0::2], co[1::2] = np.arange(n + 1), q[:, k_]; fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.full(n + 1, 1, np.int32)); fc.update()
    return act
