import * as THREE from 'three';
import { MONSTERS } from '../src/data/monsters';
import { Model, loadModels } from '../src/art/model';
/** 도감과 목록에 쓰는 초상화 한 장을 게임 렌더러로 찍는다. 순서는 MONSTERS와 같고 한 줄에 8칸이다. */
const C = 8, Z = 224, rows = Math.ceil(MONSTERS.length / C), r = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); r.setPixelRatio(1); r.setSize(C * Z, rows * Z); r.setClearColor(0, 0); document.body.style.cssText = 'margin:0;background:transparent'; document.body.append(r.domElement); r.setScissorTest(true);
await loadModels(MONSTERS.map((m) => m.id));
MONSTERS.forEach((d, i) => {
  const s = new THREE.Scene(); s.add(new THREE.HemisphereLight('#dfe8ff', '#8a7090', 2)); const k = new THREE.DirectionalLight('#fff0d0', 2.7); k.position.set(2.5, 5, 5); s.add(k); const b = new THREE.DirectionalLight('#a8c0ff', 1.6); b.position.set(-4, 3, -4); s.add(b);
  const m = new Model(d.id); s.add(m.root); m.root.rotation.y = 0.42; m.anim.play('idle', { fade: 0 }); for (let j = 0; j < 30; j++) m.update(1 / 60); m.root.updateMatrixWorld(true);
  const head = m.bone.head ?? m.bone.body ?? m.root, p = new THREE.Vector3(); head.getWorldPosition(p); const H = m.height, biped = d.look.rig === 'biped' || d.look.rig === 'floater', whole = d.look.rig === 'critter', span = whole ? H * 1.16 : biped ? Math.min(H * 0.92, Math.max(H * 0.62, 0.7 * (d.look.scale ?? 1))) : H * 0.92, cy = whole ? H * 0.5 : biped ? H - span * 0.46 : H - span * 0.5, cam = new THREE.PerspectiveCamera(20, 1, 0.1, 60), D = span / 2 / Math.tan((10 * Math.PI) / 180);
  cam.position.set(p.x * 0.8, cy + D * 0.12, p.z * 0.6 + D); cam.lookAt(p.x * 0.8, cy, p.z * 0.6); const x = (i % C) * Z, y = (rows - 1 - Math.floor(i / C)) * Z; r.setViewport(x, y, Z, Z); r.setScissor(x, y, Z, Z); r.render(s, cam);
});
(window as any).done = rows; document.title = 'done';
