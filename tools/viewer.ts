import * as THREE from 'three';
import { MONSTERS } from '../src/data/monsters';
import { Model, loadModels } from '../src/art/model';
const q = new URLSearchParams(location.search), ids = (q.get('ids') ?? MONSTERS.slice(0, 8).map((m) => m.id).join(',')).split(','), clips = (q.get('clip') ?? 'idle').split(','), cols = +(q.get('cols') ?? 4), yaw = +(q.get('yaw') ?? 0.45), at = (q.get('at') ?? '0.5').split(',').map(Number);
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(innerWidth, innerHeight); document.body.append(r.domElement);
r.toneMapping = THREE.NoToneMapping;
const n = Math.max(ids.length, clips.length, at.length), rows = Math.ceil(n / cols), w = innerWidth / cols, h = innerHeight / rows; r.setScissorTest(true); const t0 = performance.now(); await loadModels(ids);
for (let i = 0; i < n; i++) {
  const def = MONSTERS.find((m) => m.id === ids[i % ids.length])!, s = new THREE.Scene(); s.background = new THREE.Color('#7488a4');
  s.add(new THREE.HemisphereLight('#cfe0ff', '#7a6a80', 1.7)); const d = new THREE.DirectionalLight('#fff0d0', 2.6); d.position.set(3, 6, 5); s.add(d);
  const m = new Model(def.id); s.add(m.root); m.root.rotation.y = yaw; const c = clips[i % clips.length], a = at[i % at.length];
  m.anim.play(c, { fade: 0, at: a, speed: 0 }); for (let k = 0; k < 20; k++) m.update(1 / 60);
  const cam = new THREE.PerspectiveCamera(26, w / h, 0.1, 50), H = m.height; cam.position.set(0, H * 0.75, H * 3.1); cam.lookAt(0, H * 0.5, 0);
  r.setViewport((i % cols) * w, innerHeight - (Math.floor(i / cols) + 1) * h, w, h); r.setScissor((i % cols) * w, innerHeight - (Math.floor(i / cols) + 1) * h, w, h); r.render(s, cam);
}
(window as any).done = performance.now() - t0; document.title = 'done';
