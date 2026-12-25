"""플러그인으로 검사하고 GLB로 내보낸 뒤, 애니메이션과 정점을 정수로 바꿔 용량을 줄인다."""
import io, json, os, struct
import bpy
import numpy as np
from . import plugin, clips as C

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


def read(path):
    d = open(path, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; return json.loads(d[20:20 + n]), d[20 + n + 8:]


def arr(g, b, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = CT[a['componentType']]; n = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride')
    if st and st != n * t().itemsize:
        return np.stack([np.frombuffer(b, t, n, o + k * st) for k in range(a['count'])])
    return np.frombuffer(b, t, a['count'] * n, o).reshape(-1, n) if n > 1 else np.frombuffer(b, t, a['count'], o)


class Packer:
    def __init__(s):
        s.buf = bytearray(); s.views = []; s.acc = []; s.memo = {}

    def raw(s, data, target=None, stride=None):
        while len(s.buf) % 4:
            s.buf.append(0)
        v = dict(buffer=0, byteOffset=len(s.buf), byteLength=len(data)); s.buf += data
        if target:
            v['target'] = target
        if stride:
            v['byteStride'] = stride
        s.views.append(v); return len(s.views) - 1

    def add(s, a, kind, norm=False, target=None, mm=False):
        a = np.ascontiguousarray(a); key = (a.tobytes(), kind, a.dtype.str, norm)
        if key in s.memo:
            return s.memo[key]
        ct = {np.dtype(v): k for k, v in CT.items()}[a.dtype]; n = NC[kind]; w = n * a.dtype.itemsize; data = a.tobytes(); stride = None
        if target == 34962 and w % 4:
            pad = np.zeros((len(a), (4 - w % 4) // a.dtype.itemsize), a.dtype); data = np.hstack([a, pad]).tobytes(); stride = w + 4 - w % 4
        q = dict(bufferView=s.raw(data, target, stride), componentType=ct, count=len(a), type=kind)
        if norm:
            q['normalized'] = True
        if mm:
            q['min'] = [float(x) for x in np.atleast_1d(a.min(0))]; q['max'] = [float(x) for x in np.atleast_1d(a.max(0))]
        s.acc.append(q); s.memo[key] = len(s.acc) - 1; return s.memo[key]


def thin(T, V, tol, rot):
    """직선(회전은 최단 호)으로 이어도 티가 안 나는 키를 뺀다."""
    n = len(T)
    if np.abs(V - V[0]).max() < tol * .5:
        return np.array([0])
    keep = [0]; i = 0
    while i < n - 1:
        j = min(i + 12, n - 1)
        while j > i + 1:
            t = ((T[i + 1:j] - T[i]) / (T[j] - T[i]))[:, None]; p = V[i] * (1 - t) + V[j] * t
            if rot:
                p /= np.linalg.norm(p, axis=1, keepdims=True)
            if np.abs(p - V[i + 1:j]).max() <= tol:
                break
            j -= 1
        keep.append(j); i = j
    return np.array(keep)


def pack(src, dst, img, meta, quality=86):
    from PIL import Image
    g, b = read(src); p = Packer(); out = dict(asset=dict(version='2.0', generator='waxbound kit'), extensionsUsed=['KHR_mesh_quantization', 'EXT_texture_webp'], extensionsRequired=['KHR_mesh_quantization', 'EXT_texture_webp'], scene=0, scenes=g['scenes'], nodes=g['nodes'])
    q = lambda a, k, t: np.round(np.clip(a, -1 if t in (np.int8, np.int16) else 0, 1) * k).astype(t); mesh = g['meshes'][0]; prims = []
    for pr in mesh['primitives']:
        at = pr['attributes']; P, N, U, J, W = (arr(g, b, at[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')); W = W.astype(np.float64); W = np.where(W < 1 / 510, 0, W); W /= W.sum(1, keepdims=True); w8 = np.floor(W * 255).astype(int); r = 255 - w8.sum(1); o = np.argsort(-(W * 255 - w8), 1)
        for k in range(4):
            np.add.at(w8, (np.arange(len(w8)), o[:, k]), (r > k).astype(int))
        J = np.where(w8 > 0, J, 0); I = arr(g, b, pr['indices'])
        prims.append(dict(attributes=dict(POSITION=p.add(P.astype(np.float32), 'VEC3', target=34962, mm=True), NORMAL=p.add(q(N, 127, np.int8), 'VEC3', True, 34962), TEXCOORD_0=p.add(q(U, 65535, np.uint16), 'VEC2', True, 34962), JOINTS_0=p.add(J.astype(np.uint8), 'VEC4', target=34962), WEIGHTS_0=p.add(w8.astype(np.uint8), 'VEC4', True, 34962)), indices=p.add(I.astype(np.uint16 if len(P) < 65535 else np.uint32), 'SCALAR', target=34963), material=0))
    out['meshes'] = [dict(name=mesh['name'], primitives=prims)]; sk = g['skins'][0]; out['skins'] = [dict({k: v for k, v in sk.items() if k != 'inverseBindMatrices'}, inverseBindMatrices=p.add(arr(g, b, sk['inverseBindMatrices']).astype(np.float32), 'MAT4'))]; an = []
    for a in g.get('animations', []):
        sam, ch = [], []
        for c in a['channels']:
            s = a['samplers'][c['sampler']]; T, V = arr(g, b, s['input']).astype(np.float32), arr(g, b, s['output']).astype(np.float64); path = c['target']['path']; rot = path == 'rotation'
            if rot:
                for i in range(1, len(V)):
                    if V[i] @ V[i - 1] < 0:
                        V[i] = -V[i]
            k = thin(T, V, .0016 if rot else .0009, rot); node = g['nodes'][c['target']['node']]; dv = np.array(node.get(path, [0, 0, 0, 1] if rot else [1, 1, 1] if path == 'scale' else [0, 0, 0]), float)
            if len(k) == 1 and path != 'rotation' and np.abs(V[0] - dv).max() < 6e-4:
                continue
            if len(k) == 1:
                k = np.array([0])
            sam.append(dict(input=p.add(T[k], 'SCALAR', mm=True), output=p.add(q(V[k], 32767, np.int16), 'VEC4', True) if rot else p.add(V[k].astype(np.float32), 'VEC3'), interpolation='LINEAR')); ch.append(dict(sampler=len(sam) - 1, target=c['target']))
        an.append(dict(name=a['name'], samplers=sam, channels=ch))
    out['animations'] = an; bio = io.BytesIO(); Image.fromarray(img, 'RGBA' if img.shape[2] == 4 else 'RGB').save(bio, 'WEBP', quality=quality, method=6, exact=True, alpha_quality=90); out['images'] = [dict(bufferView=p.raw(bio.getvalue()), mimeType='image/webp')]; out['samplers'] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]; out['textures'] = [dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))]; out['materials'] = [dict(name='painted', doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=1))]
    out['scenes'][0]['extras'] = meta; out['bufferViews'] = p.views; out['accessors'] = p.acc
    while len(p.buf) % 4:
        p.buf.append(0)
    out['buffers'] = [dict(byteLength=len(p.buf))]; js = json.dumps(out, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4); os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(p.buf)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(p.buf), 0x004E4942) + p.buf)
    return dict(tex=len(bio.getvalue()), anim=sum(p.views[p.acc[s[k]]['bufferView']]['byteLength'] for a in an for s in a['samplers'] for k in ('input', 'output')), size=os.path.getsize(dst))


def run(id, c, ob, ar, acts, cl, out, work):
    s = bpy.context.scene; rep = {}; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    r = plugin.tool('rig_check').run(armature=ar.name, meshes=[ob.name], profile='game'); rep['rig'] = [str(x)[:140] for x in r.get('errors', [])] + [str(x)[:140] for x in r.get('warnings', [])]; rep['loop'] = []
    for n, a in acts.items():
        if n == 'flap' or cl[n].loop:
            r = plugin.tool('loop_check').run(object=ar.name, action=a.name, tol_deg=.6, tol_m=.003)
            if n not in ('spin',) and not r.get('ok', True):
                rep['loop'].append((n, str(r)[:160]))
    q = plugin.tool('qa_check').run(objects=[ob.name], profile='game'); rep['qa'] = {k: v for k, v in q.items() if k in ('errors', 'issues', 'ok', 'summary')}; m = plugin.tool('mesh_stats').run(objects=[ob.name], budget='web'); rep['stats'] = m.get('totals', m.get('total'))
    im = bpy.data.images.new('t', 8, 8); mt = bpy.data.materials.new('painted'); mt.use_nodes = True; t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; mt.node_tree.links.new(t.outputs[0], mt.node_tree.nodes['Principled BSDF'].inputs['Base Color']); im.pack(); ob.data.materials.clear(); ob.data.materials.append(mt); ar.animation_data.action = None
    for b in ar.pose.bones:
        b.matrix_basis.identity()
    raw = f'{work}/{id}_raw.glb'; r = plugin.tool('export_asset').run(preset='gltf', objects=[ar.name], out=raw, set=['export_optimize_animation_size=false', 'export_force_sampling=true', 'export_frame_range=false']); rep['export'] = r.get('ok', True)
    w = c.info; st = C.style(c.L); f = lambda v: [round(float(v[0]), 4), round(float(v[2]), 4), round(float(-v[1]), 4)] if v is not None else None
    V = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); h = float(V[:, 2].max()); core = V[(V[:, 2] < h * .7)]
    J = {n: v[1] for n, v in c.J.items()}; meta = dict(id=id, style=st, height=round(float(c.H), 4), radius=round(float(np.percentile(np.hypot(V[:, 0], V[:, 1]), 60)), 4), head=round(float(c.hc[2]), 4), scale=c.L.get('scale', 1), tip=round(float(w['tip']), 4) if w.get('tip') else None, springs=[{**v, 'bones': list(v['bones'])} for v in (c.springs.values() if isinstance(c.springs, dict) else c.springs)] if c.springs else [], flap='flap' in acts, clips={n: round(float(k.dur), 3) for n, k in cl.items()}, loops=[n for n, k in cl.items() if k.loop] + (['flap'] if 'flap' in acts else []))
    rep['pack'] = pack(raw, f'{out}/{id}.glb', np.load(f'{work}/{id}.npy'), json.loads(json.dumps(meta, default=float))); os.remove(raw); json.dump(rep, open(f'{work}/{id}_report.json', 'w'), ensure_ascii=False, default=str, indent=1)
    print(f"{id}: {rep['pack']['size'] // 1024}KB (그림 {rep['pack']['tex'] // 1024} 동작 {rep['pack']['anim'] // 1024}) 뼈대 {len(rep['rig'])} 반복 {len(rep['loop'])} 검사 {rep['qa'].get('ok')}", flush=True)


def props(theme, obs, img, out, work):
    """소품 묶음 하나: 메시 여러 개가 그림 한 장을 나눠 쓴다. 검사도 플러그인 도구로 한다."""
    names = [o.name for o in obs]; q = plugin.tool('qa_check').run(objects=names, profile='game'); m = plugin.tool('mesh_stats').run(objects=names, budget='web'); im = bpy.data.images.new('t', 8, 8); mt = bpy.data.materials.new('painted'); mt.use_nodes = True; t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; mt.node_tree.links.new(t.outputs[0], mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    for o in obs:
        o.data.materials.clear(); o.data.materials.append(mt)
    raw = f'{work}/props_{theme}_raw.glb'; r = plugin.tool('export_asset').run(preset='gltf', objects=names, out=raw); from PIL import Image; g, b = read(raw); p = Packer(); z = lambda a, k, t: np.round(np.clip(a, -1 if t == np.int8 else 0, 1) * k).astype(t); meshes, nodes = [], []
    for n in g['nodes']:
        if 'mesh' not in n:
            continue
        pr = []
        for x in g['meshes'][n['mesh']]['primitives']:
            at = x['attributes']; P, N, U = (arr(g, b, at[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0')); I = arr(g, b, x['indices']); pr.append(dict(attributes=dict(POSITION=p.add(P.astype(np.float32), 'VEC3', target=34962, mm=True), NORMAL=p.add(z(N, 127, np.int8), 'VEC3', True, 34962), TEXCOORD_0=p.add(z(U, 65535, np.uint16), 'VEC2', True, 34962)), indices=p.add(I.astype(np.uint16 if len(P) < 65535 else np.uint32).reshape(-1), 'SCALAR', target=34963), material=0))
        nodes.append(dict(name=n['name'], mesh=len(meshes))); meshes.append(dict(name=n['name'], primitives=pr))
    bio = io.BytesIO(); Image.fromarray(img, 'RGBA').save(bio, 'WEBP', quality=84, method=6, exact=True, alpha_quality=90)
    js = dict(asset=dict(version='2.0', generator='waxbound kit'), extensionsUsed=['KHR_mesh_quantization', 'EXT_texture_webp'], extensionsRequired=['KHR_mesh_quantization', 'EXT_texture_webp'], scene=0, scenes=[dict(name=theme, nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=[dict(name='painted', doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=1))], textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], images=[dict(bufferView=p.raw(bio.getvalue()), mimeType='image/webp')]); js['bufferViews'] = p.views; js['accessors'] = p.acc
    while len(p.buf) % 4:
        p.buf.append(0)
    js['buffers'] = [dict(byteLength=len(p.buf))]; j = json.dumps(js, separators=(',', ':'), ensure_ascii=False).encode(); j += b' ' * (-len(j) % 4); dst = f'{out}/../props/{theme}.glb'; os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(p.buf)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(p.buf), 0x004E4942) + p.buf)
    os.remove(raw); json.dump(dict(qa=q, stats=m, export=r), open(f'{work}/props_{theme}_report.json', 'w'), ensure_ascii=False, default=str, indent=1); print(f"소품 {theme}: {os.path.getsize(dst) // 1024}KB (그림 {len(bio.getvalue()) // 1024}) 검사 {q.get('ok')} {str(q.get('summary', ''))[:200]}", flush=True)
