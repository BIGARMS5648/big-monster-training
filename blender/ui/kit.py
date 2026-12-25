"""화면 부품을 만드는 도구: 재질, 형태, 조명, 렌더, 외곽선."""
import math, os, sys
import bpy, bmesh
import numpy as np
import cv2
from mathutils import Matrix, Vector
from svgelements import Path

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); OUT = os.path.join(ROOT, 'public', 'ui')
TAU = math.tau


def srgb(h):
    h = h.lstrip('#'); return tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


_M = {}
def mat(kind='paint', c='#ffffff', c2=None, **o):
    """paint 광택 도료, metal 금속, gem 보석, wax 밀랍, matte 무광, glow 빛."""
    k = (kind, c, c2, tuple(sorted(o.items())))
    if k in _M:
        return _M[k]
    m = bpy.data.materials.new(kind); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = srgb(c)
    if c2:  # 위에서 아래로 흐르는 색
        g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeValToRGB'); mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = o.get('z0', -1); mr.inputs['From Max'].default_value = o.get('z1', 1); l.new(g.outputs['Position'], s.inputs[0]); l.new(s.outputs['Z'], mr.inputs['Value']); l.new(mr.outputs[0], r.inputs[0]); r.color_ramp.elements[0].color = srgb(c2); r.color_ramp.elements[1].color = srgb(c); l.new(r.outputs[0], I['Base Color'])
    if kind == 'paint':
        I['Roughness'].default_value = o.get('rough', .34); I['Coat Weight'].default_value = o.get('coat', .7); I['Coat Roughness'].default_value = .10
    elif kind == 'metal':
        I['Metallic'].default_value = 1; I['Roughness'].default_value = o.get('rough', .26)
    elif kind == 'gem':
        I['Roughness'].default_value = .05; I['Coat Weight'].default_value = 1; I['Emission Color'].default_value = srgb(o.get('e', c)); I['Emission Strength'].default_value = o.get('es', .28)
    elif kind == 'wax':
        I['Roughness'].default_value = .30; I['Coat Weight'].default_value = .55; I['Coat Roughness'].default_value = .16; I['Subsurface Weight'].default_value = .25; I['Subsurface Radius'].default_value = (.4, .12, .08); I['Subsurface Scale'].default_value = .12
    elif kind == 'matte':
        I['Roughness'].default_value = .75; I['Specular IOR Level'].default_value = .25
    elif kind == 'glow':
        I['Emission Color'].default_value = srgb(c); I['Emission Strength'].default_value = o.get('es', 2.2)
    _M[k] = m; return m


GOLD = lambda: mat('metal', '#ffbf3c', rough=.24)
GOLD2 = lambda: mat('metal', '#d98a20', rough=.30)
STEEL = lambda: mat('metal', '#d3def0', rough=.26)
IRON = lambda: mat('metal', '#6e7a94', rough=.36)
PARCH = lambda: mat('matte', '#f6e3b8')
INK = lambda: mat('matte', '#3a2438')
RED = lambda: mat('wax', '#e2281e')
BLUE = lambda: mat('paint', '#2a5ae0')
WOOD = lambda: mat('paint', '#9a5a2a', rough=.5, coat=.3)
WHITE = lambda: mat('paint', '#fff6e4')


# ── 형태 ─────────────────────────────────────────
def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for d in (bpy.data.meshes, bpy.data.curves):
        for x in list(d):
            d.remove(x)


def put(me, m, smooth=40, loc=(0, 0, 0), rot=(0, 0, 0), sc=1, bevel=0, seg=3, sub=0):
    ob = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(m)
    if hasattr(me, 'shade_smooth') and isinstance(me, bpy.types.Mesh):
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]; ob.scale = (sc,) * 3 if not hasattr(sc, '__len__') else sc
    if bevel:
        b = ob.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(35); b.harden_normals = False
    if sub:
        s = ob.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    return ob


def mesh(V, F):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.validate(); me.update(); return me


def box(m, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.06, seg=4):
    x, y, z = [s / 2 for s in size]; V = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; return put(mesh(V, F), m, loc=loc, rot=rot, bevel=bevel, seg=seg)


def lathe(m, prof, loc=(0, 0, 0), rot=(0, 0, 0), n=56, sc=1, smooth=38):
    """prof: (반지름, 높이) 목록. z축으로 돌린다."""
    V, F = [], []
    for r, z in prof:
        for i in range(n):
            a = i / n * TAU; V.append((math.cos(a) * r, math.sin(a) * r, z))
    for j in range(len(prof) - 1):
        for i in range(n):
            k = (i + 1) % n; F.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    F.append(tuple(reversed(range(n)))); F.append(tuple((len(prof) - 1) * n + i for i in range(n))); me = mesh(V, F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return put(me, m, smooth, loc, rot, sc)


def curve(P, k=8):
    """단면 점들을 부드럽게 잇는다."""
    P = [P[0]] + list(P) + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = (np.array(P[j], float) for j in (i - 1, i, i + 1, i + 2))
        for t in np.linspace(0, 1, k, endpoint=False):
            q = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); out.append((max(0, q[0]), q[1]))
    return out + [P[-1]]


def ball(m, r, loc=(0, 0, 0), rot=(0, 0, 0)):
    n = 20; return lathe(m, [(max(1e-4, math.sin(i / n * math.pi)), -math.cos(i / n * math.pi)) for i in range(n + 1)], loc, rot, 48, r)


def tube(m, pts, r, loc=(0, 0, 0), rot=(0, 0, 0), closed=False, res=6, taper=None, smooth=True):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True; cu.resolution_u = 14
    sp = cu.splines.new('NURBS' if smooth else 'POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1); sp.points[i].radius = 1 if taper is None else taper[i]
    if smooth:
        sp.order_u = min(4, len(pts)); sp.use_endpoint_u = True
    sp.use_cyclic_u = closed; ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); cu.materials.append(m); ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]; return ob


def ring(m, R, r, loc=(0, 0, 0), rot=(90, 0, 0), n=48):
    return tube(m, [(math.cos(i / n * TAU) * R, math.sin(i / n * TAU) * R, 0) for i in range(n)], r, loc, rot, closed=True, smooth=False)


def flat(m, polys, depth=.12, bevel=.05, loc=(0, 0, 0), rot=(0, 0, 0), sc=1, seg=4):
    """x-z 평면의 다각형들(구멍은 안쪽 다각형)을 앞(-y)으로 도톰하게 돋운다."""
    cu = bpy.data.curves.new('f', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = depth / 2; cu.bevel_depth = bevel; cu.bevel_resolution = seg; cu.offset = -bevel
    for P in polys:
        s = cu.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = True
        for i, (x, y) in enumerate(P):
            s.points[i].co = (x, y, 0, 1)
    ob = bpy.data.objects.new('f', cu); bpy.context.scene.collection.objects.link(ob); cu.materials.append(m); ob.matrix_world = Matrix.Translation(loc) @ _eul(rot) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Diagonal((sc, sc, sc, 1)); return ob


def _eul(r):
    from mathutils import Euler
    return Euler([math.radians(a) for a in r]).to_matrix().to_4x4()


def svg(d, size=2.0, box_=24.0, step=.35):
    """24칸 격자의 SVG 길을 다각형 목록으로."""
    out = []
    for sub in Path(d).as_subpaths():
        P = Path(sub); L = P.length(error=1e-3); n = max(8, int(L / step)); pts = []
        for seg in P:
            if type(seg).__name__ == 'Move' or seg.start is None:
                continue
            k = 1 if type(seg).__name__ in ('Line', 'Close') else max(3, int(seg.length(error=1e-2) / step)); pts += [seg.point(i / k) for i in range(k)]
        Q = []
        for p in pts:
            q = ((p.x / box_ - .5) * size, (.5 - p.y / box_) * size)
            if not Q or math.hypot(q[0] - Q[-1][0], q[1] - Q[-1][1]) > .006:
                Q.append(q)
        if len(Q) > 1 and math.hypot(Q[0][0] - Q[-1][0], Q[0][1] - Q[-1][1]) < .006:
            Q.pop()
        if len(Q) > 2:
            out.append(Q)
    return out


def star(n=5, R=1.0, r=.5, rot=0, soft=0):
    P = []
    for i in range(n * 2):
        a = i / (n * 2) * TAU + math.pi / 2 + rot; k = R if i % 2 == 0 else r; P.append((math.cos(a) * k, math.sin(a) * k))
    return P


def blob(R=1.0, n=72, amp=.06, seed=1):
    """가장자리가 흘러내린 밀랍 도장의 테두리."""
    r = np.random.default_rng(seed); ph = r.uniform(0, TAU, 5); return [(math.cos(a) * k, math.sin(a) * k) for a in [i / n * TAU for i in range(n)] for k in [R * (1 + amp * (.6 * math.sin(3 * a + ph[0]) + .5 * math.sin(5 * a + ph[1]) + .5 * math.sin(8 * a + ph[2]) + .3 * math.sin(11 * a + ph[3])))]]


def rrect(w, h, r, n=8, x=0, y=0):
    P = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); P.append((x + cx + math.cos(a) * r, y + cy + math.sin(a) * r))
    return P


def turn(rot=(0, 0, 0), loc=(0, 0, 0), sc=1, obs=None):
    """지금까지 놓은 것을 한꺼번에 돌리고 옮긴다."""
    M = Matrix.Translation(loc) @ _eul(rot) @ Matrix.Diagonal((sc, sc, sc, 1)); bpy.context.view_layer.update()
    for o in (obs if obs is not None else [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT')]):
        o.matrix_world = M @ o.matrix_world


# ── 촬영 ─────────────────────────────────────────
def studio(samples=40, frame=False):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.cycles.transparent_max_bounces = 6; s.render.film_transparent = True; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.render.threads_mode = 'FIXED'; s.render.threads = int(os.environ.get('THREADS', 2))
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; n = w.node_tree.nodes; l = w.node_tree.links; tc = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeValToRGB'); mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1; l.new(tc.outputs['Generated'], sp.inputs[0]); l.new(sp.outputs['Z'], mr.inputs[0]); l.new(mr.outputs[0], r.inputs[0]); E = r.color_ramp.elements
    E[0].position = 0; E[0].color = (.10, .05, .14, 1); E[1].position = 1; E[1].color = (1.0, .98, .92, 1)
    for p, c in ((.17, (.26, .15, .24, 1)), (.27, (.80, .66, .58, 1)), (.38, (1.0, .95, .88, 1)), (.55, (.92, .90, .92, 1)), (.65, (.40, .38, .54, 1)), (.80, (.86, .89, 1.0, 1))):
        e = E.new(p); e.color = c
    l.new(r.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = .85


LIGHTS = []
def lights():
    for o in LIGHTS:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except ReferenceError:
            pass
    LIGHTS.clear()
    for d, e, a, c in (((-.45, -.75, .95), 2.6, 9, (1, .95, .86)), ((.9, -.5, .1), .75, 30, (.75, .82, 1)), ((.2, .7, .9), 1.6, 12, (1, .9, .8))):
        L = bpy.data.lights.new('l', 'SUN'); L.energy = e; L.angle = math.radians(a); L.color = c; o = bpy.data.objects.new('l', L); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); LIGHTS.append(o)


def shoot(path, w, h, span=2.3, el=14, az=0, center=(0, 0, 0)):
    """span: 화면 세로에 들어오는 길이."""
    s = bpy.context.scene; lights(); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = span * max(1, w / h); a, b = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); cam.location = Vector(center) + d * 10; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.filepath = path; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(cam, do_unlink=True); return cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255


def outline(im, px=5, c='#241638', shadow=0, a_=1.0):
    """어두운 외곽선을 두르고 밑에 그림자를 깐다. im은 BGRA."""
    a = im[..., 3]; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px * 2 + 1,) * 2); d = cv2.GaussianBlur(cv2.dilate(a, k), (0, 0), .9); col = np.array([int(c[i:i + 2], 16) / 255 for i in (5, 3, 1)], np.float32); o = np.zeros_like(im); al = np.maximum(d * a_, a); rgb = im[..., :3] * a[..., None] + col * (1 - a[..., None]) * (d * a_)[..., None]
    if shadow:
        M = np.float32([[1, 0, 0], [0, 1, shadow]]); sh = cv2.GaussianBlur(cv2.warpAffine(al, M, (im.shape[1], im.shape[0])), (0, 0), shadow * .6) * .5; al2 = al + sh * (1 - al); rgb = rgb + col * .35 * (sh * (1 - al))[..., None]; al = al2
    o[..., :3] = rgb / np.maximum(al, 1e-4)[..., None]; o[..., 3] = al; return np.clip(o, 0, 1)


def grade(im, sat=1.18, con=1.06, lift=0.0):
    g = im[..., :3].mean(-1, keepdims=True); c = g + (im[..., :3] - g) * sat; im = im.copy(); im[..., :3] = np.clip((c - .5) * con + .5 + lift, 0, 1); return im


def save(name, im, q=90):
    from PIL import Image
    a = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(a[..., [2, 1, 0, 3]] if a.shape[2] == 4 else a[..., ::-1]).save(os.path.join(OUT, name), quality=q, method=6, exact=False)
