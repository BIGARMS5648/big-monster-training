import * as THREE from 'three';
import { MONSTERS } from '../src/data/monsters';
import { SPEAKER, STORY } from '../src/data/stages';
import { Model, loadModels } from '../src/art/model';
/** 도감과 목록에 쓰는 초상화 한 장을 게임 렌더러로 찍는다. 순서는 MONSTERS와 같고, 그 뒤에 이야기에만 나오는 사람(STORY)이 온다. 한 줄에 8칸이다. */
const LIST = [...MONSTERS.map((m) => ({ id: m.id, look: m.look as { rig: string; hair?: string } })), ...STORY.map((id) => ({ id, look: { rig: 'biped' } as { rig: string; hair?: string } }))];
const C = 8, Z = 256, rows = Math.ceil(LIST.length / C), r = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); const BIG = location.search === '?big', N = 760, out: Record<string, string> = {}; r.setPixelRatio(1); r.setSize(BIG ? N : C * Z, BIG ? N : rows * Z); r.setClearColor(0, 0); document.body.style.cssText = 'margin:0;background:transparent'; document.body.append(r.domElement); r.setScissorTest(true);
const L = BIG ? LIST.filter((d) => Object.values(SPEAKER).includes(d.id)) : LIST; await loadModels(L.map((m) => m.id));
L.forEach((d, i) => {
  const s = new THREE.Scene(); s.add(new THREE.HemisphereLight('#dfe8ff', '#8a7090', 2)); const k = new THREE.DirectionalLight('#fff0d0', 2.7); k.position.set(2.5, 5, 5); s.add(k); const b = new THREE.DirectionalLight('#a8c0ff', 1.6); b.position.set(-4, 3, -4); s.add(b);
  const m = new Model(d.id); s.add(m.root); m.root.rotation.y = 0.42; m.anim.play('idle', { fade: 0 }); for (let j = 0; j < 30; j++) m.update(1 / 60); for (const w of ['wpn', 'off']) m.bone[w]?.scale.setScalar(0.001); m.root.updateMatrixWorld(true);
  /* 머리 뼈에 붙은 꼭짓점으로 머리 너비를 재서, 모자나 뿔이 커도 얼굴이 같은 크기로 들어오게 한다 */
  const head = m.bone.head ?? m.bone.body ?? m.root, p = new THREE.Vector3(); head.getWorldPosition(p); const H = m.height, rig = d.look.rig, whole = rig === 'critter', hi = m.mesh!.skeleton.bones.indexOf(m.bone.head as THREE.Bone), G = m.mesh!.geometry, SI = G.attributes.skinIndex, SW = G.attributes.skinWeight, v = new THREE.Vector3(), xs: number[] = [], ys: number[] = [];
  if (!whole) for (let q = 0; q < SI.count; q += 2) if (SI.getX(q) === hi && SW.getX(q) > 0.6) { m.mesh!.getVertexPosition(q, v); v.applyMatrix4(m.mesh!.matrixWorld); xs.push(v.x); ys.push(v.y); } xs.sort((a, b) => a - b); ys.sort((a, b) => a - b); const at = (l: number[], k: number) => l[Math.floor((l.length - 1) * k)] ?? 0, w = at(xs, 0.9) - at(xs, 0.1), cx = whole ? p.x : (at(xs, 0.9) + at(xs, 0.1)) / 2;
  const span = whole ? H * 1.12 : w * (rig === 'quad' ? 2.35 : d.look.hair === 'none' ? 2.2 : 1.95), cy = whole ? H * 0.47 : p.y + span * (rig === 'quad' ? 0.1 : 0.2), cam = new THREE.PerspectiveCamera(20, 1, 0.1, 60), D = span / 2 / Math.tan((10 * Math.PI) / 180);
  if (BIG) { /* 이야기 장면에 세울 큰 그림: 머리부터 허리까지 */
    const S2 = Math.max(w * 2.5, H * 0.86), top = m.height * 1.04, y2 = top - S2 / 2, D2 = S2 / 2 / Math.tan((10 * Math.PI) / 180); cam.position.set(cx + S2 * 0.04, y2 + D2 * 0.05, p.z + D2); cam.lookAt(cx, y2, p.z); r.setViewport(0, 0, N, N); r.setScissor(0, 0, N, N); r.clear(); r.render(s, cam); out[d.id] = r.domElement.toDataURL('image/webp', 0.88); return; }
  cam.position.set(cx, cy + D * 0.12, p.z * 0.6 + D); cam.lookAt(cx, cy, p.z * 0.6); const x = (i % C) * Z, y = (rows - 1 - Math.floor(i / C)) * Z; r.setViewport(x, y, Z, Z); r.setScissor(x, y, Z, Z); r.render(s, cam);
});
(window as any).done = rows; (window as any).out = out; document.title = 'done';
