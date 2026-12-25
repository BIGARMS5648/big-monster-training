"""부품 → UV 묶기 → 고폴리 버퍼 베이크(위치, 노멀, 무늬 좌표, AO) → 저폴리 메시."""
import numpy as np
import bpy
from .geo import mesh_object, flip_name, smooth


SHAPE, MM = 'CONCAVE', 'FRACTION'


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.render.fps = 30
    s.view_settings.view_transform = 'Standard'
    return s


def select(obs, active=None):
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        if o:
            o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]


def pack(parts, size):
    """모든 부품의 UV를 실제 크기 × 밀도로 맞춰 한 장에 채우고, 부품마다 적용할 2x3 변환을 돌려준다."""
    obs, src = [], []
    for p in parts:
        m = p.lo
        # 매개변수 면은 네모 한 장으로 채운다. 극점 톱니 사이에 다른 조각이 끼어 고폴리와 겹치는 것을 막는다.
        box = dict(V=np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float), F=[[0, 1, 2, 3]], UV=[[(0, 0), (1, 0), (1, 1), (0, 1)]]); m = m if p.smart else box
        ob = mesh_object('uv_' + p.name, m)
        k = np.array([p.size[0], p.size[1]]) * p.dens if not p.smart else np.array([p.dens, p.dens])
        uv = np.array([c for f in m['UV'] for c in f], float)
        ob.data.uv_layers['UVMap'].data.foreach_set('uv', (uv * k).ravel())
        ob.data.uv_layers.active = ob.data.uv_layers['UVMap']
        obs.append(ob); src.append(uv)
    select(obs)
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method=MM, margin=2.6 / size, shape_method=SHAPE)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p, ob, uv in zip(parts, obs, src):
        n = len(uv); out = np.zeros(n * 2)
        ob.data.uv_layers['UVMap'].data.foreach_get('uv', out)
        out = out.reshape(-1, 2)
        if p.smart:
            i = 0; q = []
            for f in p.lo['F']:
                q.append([tuple(out[i + k]) for k in range(len(f))]); i += len(f)
            p.lo['ATL'] = q
        else:
            M, *_ = np.linalg.lstsq(np.c_[uv, np.ones(n)], out, rcond=None)
            for m in (p.lo, p.hi):
                a = np.array([c for f in m['UV'] for c in f], float)
                b = np.c_[a, np.ones(len(a))] @ M; i = 0; q = []
                for f in m['F']:
                    q.append([tuple(b[i + k]) for k in range(len(f))]); i += len(f)
                m['ATL'] = q
        bpy.data.meshes.remove(ob.data)


def build(p, m, pid, name):
    ob = mesh_object(name, dict(m, UV=m['ATL']))
    par = np.array([c for f in (m.get('PAR') or m['UV']) for c in f], float)
    ob.data.uv_layers['par'].data.foreach_set('uv', par.ravel())
    ob.data.uv_layers.active = ob.data.uv_layers['UVMap']
    a = ob.data.attributes.new('pid', 'FLOAT', 'FACE'); a.data.foreach_set('value', [float(pid)] * len(ob.data.polygons))
    if p.hard:
        ob.data.set_sharp_from_angle(angle=np.radians(p.hard))
    return ob


def mirrored(ob, name):
    me = ob.data.copy(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.transform(((-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); me.flip_normals()
    for g in ob.vertex_groups:
        pass
    return o


def hi_objects(parts):
    out, late, occ = [], [], []
    for i, p in enumerate(parts):
        m = p.hi or p.lo
        ob = build(p, m, i + 1, 'hi_' + p.name)
        if getattr(p, 'src', None):  # 조각에서 온 부품: 쪼갠 저폴리를 조각 표면에 붙인다
            sub = ob.modifiers.new('쪼개기', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = sub.render_levels = p.up
            sw = ob.modifiers.new('붙이기', 'SHRINKWRAP'); sw.target = p.src.ob; sw.wrap_method = 'NEAREST_SURFACEPOINT'
            p.src.ob.hide_render = True; select([ob]); bpy.ops.object.convert(target='MESH'); ob = bpy.context.view_layer.objects.active
        if p.detail:
            me = ob.data; n = len(me.vertices)
            co = np.zeros(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            no = np.zeros(n * 3); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
            d = p.detail(m['vu'][:, 0], m['vu'][:, 1], co) if not getattr(p, 'src', None) else p.detail(None, None, co)
            me.vertices.foreach_set('co', (co + no * np.asarray(d)[:, None]).ravel()); me.update()
        (late if p.late else out).append(ob)
        if p.mirror and not p.late and not p.hide_ao:
            occ.append(mirrored(ob, 'occ_' + p.name))
    return out, late, occ


def _material():
    mat = bpy.data.materials.new('bake'); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    N = lambda t: nt.nodes.new('ShaderNode' + t)
    out, em, geo, img = N('OutputMaterial'), N('Emission'), N('NewGeometry'), N('TexImage')
    nt.links.new(em.outputs[0], out.inputs[0])
    par, pid, comb = N('UVMap'), N('Attribute'), N('CombineXYZ')
    par.uv_map = 'par'; pid.attribute_name = 'pid'; pid.attribute_type = 'GEOMETRY'
    sep = N('SeparateXYZ'); nt.links.new(par.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1]); nt.links.new(pid.outputs['Fac'], comb.inputs[2])
    ao = N('CombineXYZ')
    aos = []
    for k, (dist, inside) in enumerate(((0.05, False), (0.30, False))):
        a = N('AmbientOcclusion'); a.inside = inside; a.samples = 16; a.inputs['Distance'].default_value = dist
        nt.links.new(a.outputs['AO'], ao.inputs[k * 2]); aos.append(a)
    nt.nodes.active = img
    return mat, nt, em, img, dict(pos=geo.outputs['Position'], nrm=geo.outputs['Normal'], par=comb.outputs[0], ao=ao.outputs[0]), aos


def buffers(parts, size, scale=1.0, ao_samples=8, log=lambda *a: None):
    """이미지 공간 버퍼를 굽는다. 픽셀마다 어느 부품의 어느 지점인지 알 수 있어 그 위에 손으로 칠하듯 그린다."""
    import time; T = time.time(); hi, late, occ = hi_objects(parts); log(f'    고폴리 {time.time() - T:.1f}s 면 {sum(len(o.data.polygons) for o in hi + late + occ)}')
    mat, nt, em, img, outs, aos = _material()
    for a, d in zip(aos, (0.05, 0.30)):
        a.inputs['Distance'].default_value = d * scale
    for o in hi + late + occ:
        o.data.materials.clear(); o.data.materials.append(mat)
    s = bpy.context.scene; s.render.bake.use_clear = True; s.render.bake.margin = 0; s.cycles.use_denoising = False
    res = {}
    groups = [(hi, occ, late)] + ([(late, [], hi + occ)] if late else [])
    for gi, (tgt, vis, hid) in enumerate(groups):
        for o in tgt + vis:
            o.hide_render = False
        for o in hid:
            o.hide_render = True
        if len(tgt) > 1:
            select(tgt); bpy.ops.object.join()
        t = bpy.context.view_layer.objects.active if len(tgt) > 1 else tgt[0]
        select([t])
        got = {}
        for name in ('par', 'pos', 'nrm', 'ao'):
            z = size // 2 if name == 'ao' else size  # AO는 부드러워 절반 크기로 굽고 키운다
            im = bpy.data.images.new(f'{name}{gi}', z, z, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
            im.generated_color = (0, 0, 0, 0); img.image = im
            nt.links.new(outs[name], em.inputs['Color'])
            s.cycles.samples = ao_samples if name == 'ao' else 1
            T = time.time(); bpy.ops.object.bake(type='EMIT', margin=0, use_clear=True); log(f'    {name}{gi} {time.time() - T:.1f}s')
            a = np.empty(z * z * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(z, z, 4)[::-1].copy(); got[name] = a[..., :3] if name != 'ao' else spread(a, size)
            bpy.data.images.remove(im)
        got['pid'] = np.rint(got['par'][..., 2]).astype(int)
        if not res:
            res = got
        else:
            m = got['pid'] > 0
            for k in got:
                res[k][m] = got[k][m]
        hi = [t] if gi == 0 else hi
        groups[1:] = [(late, [], [t] + occ)] if late and gi == 0 else groups[1:]
        for o in [t] + (occ if gi == 0 else []):
            o.hide_render = True
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.data.materials.remove(mat)
    res['ao'][..., 1] = convex(res, size, scale)
    return res


def spread(a, size, n=6):
    """칠해진 텍셀을 바깥으로 번지게 한 뒤 크기를 키운다. 조각 가장자리에 빈 값이 섞이지 않는다."""
    import cv2
    v, w = a[..., :3].astype(np.float32), (a[..., 3] > .5).astype(np.float32); k = np.ones((3, 3), np.float32)
    for _ in range(n):
        s = cv2.filter2D(v * w[..., None], -1, k, borderType=cv2.BORDER_CONSTANT); c = cv2.filter2D(w, -1, k, borderType=cv2.BORDER_CONSTANT); e = (w == 0) & (c > 0); v[e] = s[e] / c[e][:, None]; w = np.maximum(w, e)
    return cv2.resize(v, (size, size), interpolation=cv2.INTER_LINEAR)


def convex(B, size, scale=1.0):
    """볼록 모서리. 이웃 텍셀의 노멀이 벌어지는 정도로 곡률을 잰다(베이크 스킬의 노멀 발산 방식)."""
    k = max(1, round(size / 512)); P, N, I = B['pos'], B['nrm'], B['pid']; out = np.zeros(I.shape, np.float32)
    for ax in (0, 1):
        a = np.zeros(I.shape, np.float32); n = np.zeros(I.shape, np.float32)
        for d in (k, -k):
            P2, N2, I2 = np.roll(P, d, ax), np.roll(N, d, ax), np.roll(I, d, ax); dp, dn = P2 - P, N2 - N; q = (dp**2).sum(-1); ok = (I2 == I) & (I > 0) & (q > 1e-12) & (q < (0.05 * scale) ** 2); a += np.where(ok, (dn * dp).sum(-1) / np.maximum(q, 1e-12), 0); n += ok
        out = np.maximum(out, a / np.maximum(n, 1))
    import cv2
    return np.clip(cv2.blur(np.clip(out * scale, 0, 160), (3, 3)) / 110, 0, 1)


def lowpoly(parts, bones, limit=4):
    """저폴리 부품을 만들고 비중을 넣어 하나로 합친다."""
    obs = []
    for i, p in enumerate(parts):
        m = p.lo; ob = build(p, m, i + 1, 'lo_' + p.name)
        w = p.w
        n = len(m['V'])
        W = {w: np.ones(n)} if isinstance(w, str) else {b: np.full(n, float(k)) for b, k in w} if isinstance(w, list) else {b: np.broadcast_to(np.asarray(k, float), (n,)) for b, k in w(m['V'], m['vu']).items()}
        W = {b: k for b, k in W.items() if np.max(k) > 1e-3}
        M = np.stack(list(W.values()), 1); names = list(W)
        if M.shape[1] > limit:
            cut = np.sort(M, 1)[:, -limit][:, None]; M = np.where(M >= cut, M, 0)
        M = M / np.maximum(M.sum(1, keepdims=True), 1e-9)
        for b, col in zip(names, M.T):
            assert b in bones, f'{p.name}: 뼈 {b} 없음'
        ob['w'] = 0
        for b, col in zip(names, M.T):
            g = ob.vertex_groups.new(name=b)
            for v in np.nonzero(col > 1e-3)[0]:
                g.add([int(v)], float(col[v]), 'REPLACE')
        if p.solid:
            md = ob.modifiers.new('두께', 'SOLIDIFY'); md.thickness = p.solid; md.offset = -1 if p.thick_in else 1; md.use_rim = True; md.use_rim_only = True
        obs.append(ob)
        if p.mirror:
            r = mirrored(ob, 'lo_' + p.name + 'R')
            # 메시 복사본은 그룹 이름까지 물려받는다. 있으면 이름만 좌우로 바꾼다
            nm = [flip_name(g.name) for g in ob.vertex_groups]
            if len(r.vertex_groups) == len(nm):
                for i, g in enumerate(r.vertex_groups):
                    g.name = f'~{i}'
                for i, g in enumerate(r.vertex_groups):
                    g.name = nm[i]
            else:
                for x in nm:
                    r.vertex_groups.new(name=x)
            assert [g.name for g in r.vertex_groups] == nm
            if p.solid:
                md = r.modifiers.new('두께', 'SOLIDIFY'); md.thickness = p.solid; md.offset = -1 if p.thick_in else 1; md.use_rim = True; md.use_rim_only = True
            obs.append(r)
    select(obs)
    bpy.ops.object.convert(target='MESH')
    select(obs); bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = ob.data.name = 'Body'
    ob.data.uv_layers.remove(ob.data.uv_layers['par'])
    if 'pid' in ob.data.attributes:
        ob.data.attributes.remove(ob.data.attributes['pid'])
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges[:]); bm.to_mesh(ob.data); bm.free()  # 끝이 모인 자리의 넓이 없는 면
    return ob
