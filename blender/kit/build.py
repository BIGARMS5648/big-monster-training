"""조립: 디자인 데이터 → 부품 목록 → UV·베이크·손맵 → 저폴리 스킨 메시."""
import json, os, time
import numpy as np
import bpy
from . import bake, paint
from .geo import A, Part
from .human import C, head, ears, hair, horns, hat
from . import body as bd, arms

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKS = json.load(open(os.path.join(HERE, '..', 'art', 'looks.json')))
for _k, _v in json.load(open(os.path.join(HERE, 'tweaks.json'))).items():  # 새 모델에 맞춘 디자인 조정
    _t = _v.pop('tiles', {}); LOOKS[_k]['face'].update(_v.pop('face', {})); LOOKS[_k].update(_v)
    for _i, _m in _t.items():
        LOOKS[_k]['tiles'][int(_i)].update(_m)


def biped(c):
    L = c.L; bd.setup(c); sn = L.get('snout'); kd = L.get('kind', 'human'); hk = 'skull' if kd == 'skull' else 'human'; helm = L.get('hat') == 'greathelm'
    bd.torso(c); furry = sn in ('rat', 'wolf', 'cat', 'deer')
    if helm:
        head(c, kind='human', face=False)
        c.parts.pop()
    else:
        head(c, kind=hk, snout=bd.snout_shape(sn) if sn else None, nu=36 if furry else 30, nv=24 if furry else 20, nose=0 if sn or hk == 'skull' or kd == 'sack' else 1, belly=(lambda px: np.clip((-(px.P[:, 1] - c.hc[1]) / c.R - .75) * 3, 0, 1) * np.clip((-(px.P[:, 2] - c.hc[2]) / c.R + .0) * 4, 0, 1)) if furry else None)
    if sn:
        bd.snout_parts(c, sn)
    bd.arms(c); bd.legs(c); hs = L.get('hair')
    if hs and hs != 'none' and not helm:
        hair(c, hs)
    e = L.get('ears')
    if e and e != 'none':
        ears(c, e)
    elif not sn and hk == 'human' and kd != 'sack' and not helm and L.get('hat') != 'hood':
        ears(c, 'human')
    if L.get('horns') and L['horns'] != 'none':
        horns(c, L['horns'])
    if L.get('hat'):
        hat(c, L['hat'])
    bd.shoulders(c, L.get('shoulders')); bd.back(c, L.get('back')); bd.tail(c, L.get('tail')); wp = L.get('weapon', 'sword')
    arms.build(c, wp, 'L' if wp == 'bow' else 'R', k=1.0 + .25 * (c.ak >= 1.55)); arms.offhand(c, L.get('offhand')); bd.extras(c) if hasattr(bd, 'extras') else None
    if 'lid' not in c.J and getattr(c, 'eye', None):
        x, z = c.eye; c.J['lid'] = ('head', A(0, c.hc[1] - c.R * .6, c.hc[2] + z), A(0, c.hc[1] - c.R * .6, c.hc[2] + z + .05))
    return c


def make(id):
    L = LOOKS[id]; c = C(L, id); Part.count = 0; bake.reset()
    if L['rig'] == 'biped':
        biped(c)
    else:
        from . import beasts
        beasts.build(c)
    return c


def texture(c, size=1024, log=print):
    t = time.time(); parts = c.parts; bake.pack(parts, size); t1 = time.time(); log(f'  UV {t1 - t:.1f}s'); B = bake.buffers(parts, size, log=log); t2 = time.time(); log(f'  베이크 {t2 - t1:.1f}s'); H = max(p.lo['V'][:, 2].max() for p in parts)
    img, glow, mask = paint.paint(B, parts, H); log(f'  채색 {time.time() - t2:.1f}s  채움 {mask.mean() * 100:.0f}%'); return img, glow, mask


def image(name, arr, path=None):
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True); a = np.ones((h, w, 4), np.float32); a[..., :arr.shape[2]] = arr; im.pixels.foreach_set(a[::-1].ravel())
    if path:
        im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    im.pack(); return im


def preview(ob, img, out, views=((24, 7), (-58, 6), (160, 10)), res=460, zoom=1.0):
    """Cycles로 정면 비스듬히, 옆, 뒤를 한 장에 늘어놓는다."""
    s = bpy.context.scene; im = img if not isinstance(img, np.ndarray) else image('pv', img); m = bpy.data.materials.new('pv'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new('ShaderNode' + t); o, e, tx, g, dt, mr, mx = N('OutputMaterial'), N('Emission'), N('TexImage'), N('NewGeometry'), N('VectorMath'), N('MapRange'), N('VectorMath'); tx.image = im
    dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = (.35, -.55, .76); mr.inputs[1].default_value = -.6; mr.inputs[2].default_value = .9; mr.inputs[3].default_value = .66; mr.inputs[4].default_value = 1.12; mx.operation = 'SCALE'; L = nt.links.new; L(g.outputs['Normal'], dt.inputs[0]); L(dt.outputs['Value'], mr.inputs[0]); L(tx.outputs[0], mx.inputs[0]); L(mr.outputs[0], mx.inputs['Scale']); L(mx.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[0])
    old = list(ob.data.materials); ob.data.materials.clear(); ob.data.materials.append(m); w = bpy.data.worlds.new('pv'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.12, .14, .22, 1)
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); V = np.empty(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); lo, hi = V.min(0), V.max(0); ce = (lo + hi) / 2; cam = bpy.data.objects.new('pvc', bpy.data.cameras.new('pvc')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'
    s.render.resolution_x = s.render.resolution_y = res; s.render.resolution_percentage = 100; s.cycles.samples = 12; s.cycles.use_denoising = False; s.cycles.max_bounces = 0; s.render.film_transparent = False; tiles = []; from mathutils import Euler, Vector; import math, cv2
    for az, el in views:
        a, b = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); R = d.to_track_quat('Z', 'Y'); q = (V - ce) @ np.array(R.to_matrix()); ext = max(np.ptp(q[:, 0]), np.ptp(q[:, 1])); mid = (q.max(0) + q.min(0)) / 2; cam.data.ortho_scale = ext * 1.06 / zoom; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = R; cam.location = Vector(ce) + R @ Vector((mid[0], mid[1], 0)) + d * 20; cam.data.clip_end = 100; s.render.filepath = out + '.tmp.png'; bpy.ops.render.render(write_still=True); tiles.append(cv2.imread(out + '.tmp.png'))
    os.remove(out + '.tmp.png'); cv2.imwrite(out, np.hstack(tiles)); bpy.data.objects.remove(cam); ob.data.materials.clear(); [ob.data.materials.append(x) for x in old]
