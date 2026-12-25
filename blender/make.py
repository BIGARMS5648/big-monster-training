"""몬스터 한 마리를 끝까지 만든다.

  python make.py model id [크기]   조각 → 리토폴로지 → UV → 베이크 → 채색 → 저폴리. 결과를 work/에 저장
  python make.py anim id            뼈대와 동작을 얹어 GLB로 내보내고 검사한다
  python make.py sheet id 결과.png [클립,클립]   동작을 여러 장으로 펼쳐 본다
"""
import os, sys, time, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from kit import build, bake, rig, clips
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('WAX_WORK', os.path.join(HERE, 'work')); OUT = os.path.join(HERE, '..', 'public', 'models'); os.makedirs(WORK, exist_ok=True)


AZ = float(os.environ.get('AZ', 28))


class Ctx:
    pass


def model(id, size=1024):
    t = time.time(); c = build.make(id); img, glow, mask = build.texture(c, size, log=lambda *a: None); body = [p for p in c.parts if p.name != 'lid']; H = max(p.lo['V'][:, 2].max() for p in body)
    ob = bake.lowpoly(c.parts, c.J); ob.name = id; ob.data.name = id; tris = sum(len(p.vertices) - 2 for p in ob.data.polygons); a = np.dstack([img, 1 - .5 * np.clip(glow, 0, 1)]); np.save(f'{WORK}/{id}.npy', (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    meta = dict(J=c.J, L=c.L, info=c.info, springs=c.springs, gp=getattr(c, 'gp', None), ad=getattr(c, 'ad', None), H=float(H), hc=[float(x) for x in c.hc], R=float(c.R), W=float(c.W)); pickle.dump(meta, open(f'{WORK}/{id}.pkl', 'wb'))
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{id}.blend', compress=True); print(f'{id}: 모델 {tris}면 {time.time() - t:.0f}s 채움 {mask.mean() * 100:.0f}%', flush=True)


def load(id):
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/{id}.blend'); c = Ctx(); c.id = id; c.__dict__.update(pickle.load(open(f'{WORK}/{id}.pkl', 'rb'))); c.L = dict(build.LOOKS[id]); bpy.context.scene.render.fps = rig.FPS; return c, bpy.data.objects[id]


def rigged(id, only=None):
    c, ob = load(id); ar = rig.armature(c, 'Rig_' + id); rig.bind(ar, ob); so = rig.Solver(c); cl = clips.clips(c); acts = {}
    for n, k in cl.items():
        if not only or n in only:
            acts[n] = rig.bake(ar, so, k)
    if not only:
        f = rig.flap(ar, c)
        if f:
            acts['flap'] = f
    return c, ob, ar, acts, cl


def sheet(id, out, only=None, n=8, res=230):
    c, ob, ar, acts, cl = rigged(id, only)
    # 눈꺼풀은 접어 둔다
    if 'lid' in ar.pose.bones:
        ar.pose.bones['lid'].scale = (.01, .01, .01)
    img = np.load(f'{WORK}/{id}.npy')[..., :3] / 255.0; rows = []; s = bpy.context.scene
    build.stage(ob, img, res); rs = []
    for n_, a in acts.items():
        ar.animation_data.action = a; ar.animation_data.action_slot = a.slots[0]; L = a.frame_end; T = []
        for i in range(n):
            s.frame_set(int(round(i / (n - 1) * L))); T.append(build.shot(res, c.H, AZ, 14)[int(res * .06):int(res * .94), int(res * .0):])
        rs.append((n_, np.hstack(T)))
    import cv2
    im = []
    for n_, r in rs:
        r = r.copy(); cv2.putText(r, n_, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA); im.append(r)
    k = 2 if len(im) > 5 else 1; im += [np.zeros_like(im[0])] * (-len(im) % k); cv2.imwrite(out, np.vstack([np.hstack(im[i:i + k]) for i in range(0, len(im), k)]))


def props(theme, size=2048, only=None, view=None):
    from kit import props as P, export
    t = time.time(); gs = P.make(theme, only); img, glow, mask = P.texture(gs, size); obs = [P.lowpoly(g) for g in gs]; a = np.dstack([img, 1 - .5 * np.clip(glow, 0, 1)]); a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); n = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs}
    print(f'{theme}: {len(gs)}개 {time.time() - t:.0f}s 채움 {mask.mean() * 100:.0f}% 삼각형 {n}', flush=True)
    if view:
        import cv2
        ims = []; r = 300; s = bpy.context.scene
        for i, o in enumerate(obs):
            for q in obs:
                q.hide_render = q is not o
            V = np.array([v.co for v in o.data.vertices]); h = max(V[:, 2].max(), np.ptp(V[:, 0]) * .8, .3)
            if i == 0:
                build.stage(o, img, r); mt = o.data.materials[0]
            o.data.materials.clear(); o.data.materials.append(mt); ims.append(build.shot(r, max(h, 1.05 * np.ptp(V[:, 1])), 24, 22, .80, (V[:, 2].max() + V[:, 2].min()) / 2)); cv2.putText(ims[-1], f'{o.name} {n[o.name]}', (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
        c = 6; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); cv2.imwrite(view, np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)]))
    else:
        export.props(theme, obs, a, OUT, WORK)


if __name__ == '__main__':
    cmd, id = sys.argv[1:3]
    if cmd == 'model':
        model(id, int(sys.argv[3]) if len(sys.argv) > 3 else 1024)
    if cmd == 'sheet':
        sheet(id, sys.argv[3], sys.argv[4].split(',') if len(sys.argv) > 4 else None)
    if cmd == 'props':  # props 지역 [크기] [미리보기.png] [이름,이름]
        a = sys.argv[3:]; props(id, int(a[0]) if a else 2048, a[2].split(',') if len(a) > 2 else None, a[1] if len(a) > 1 else None)
    if cmd == 'anim':
        from kit import export
        export.run(id, *rigged(id), out=OUT, work=WORK)
