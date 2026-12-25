import * as THREE from 'three';
import { World } from '../src/view/world';
import { pathLevel, arenaLevel } from '../src/battle/level';
import { stageRooms } from '../src/data/stages';
import { Model, loadModels } from '../src/art/model';
import { loadProps } from '../src/art/props';
const q = new URLSearchParams(location.search), ths = (q.get('t') ?? 'wheat,abbey,harbor,mine,frost,castle').split(','), cols = +(q.get('cols') ?? 3), room = +(q.get('room') ?? 1);
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(innerWidth, innerHeight); document.body.append(r.domElement); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; const rows = Math.ceil(ths.length / cols), w = innerWidth / cols, h = innerHeight / rows; r.setScissorTest(true); const log: string[] = [];
await Promise.all([loadModels(['graymane']), ...ths.map(loadProps)]);
ths.forEach((t, i) => {
  const t0 = performance.now(), arena = ['tower', 'arena', 'cathedral', 'vault'].includes(t), ri = Math.max(0, ['wheat', 'abbey', 'harbor', 'mine', 'frost', 'castle'].indexOf(t)), L = arena ? arenaLevel(t, 5) : pathLevel(t, +(q.get('seed') ?? 7), stageRooms(0, ri, +(q.get('s') ?? 5))), W = new World(L, t), s = new THREE.Scene(); s.background = new THREE.Color(W.th.sky); s.fog = W.fog; s.add(W.root);
  const R = L.rooms[Math.min(room, L.rooms.length - 1)], f = new THREE.Vector3(R.x, 0, R.z + 1); W.update(0, 3, f); const m = new Model('graymane'); m.root.position.set(f.x, 0, f.z); s.add(m.root); for (let k = 0; k < 10; k++) m.update(1 / 60);
  const cam = new THREE.PerspectiveCamera(38, w / h, 0.5, 90), D = +(q.get('d') ?? 15.5), P = +(q.get('p') ?? 47) * Math.PI / 180; cam.position.set(f.x, Math.sin(P) * D, f.z + Math.cos(P) * D); cam.lookAt(f.x, 0.6, f.z - 0.8);
  r.setViewport((i % cols) * w, innerHeight - (Math.floor(i / cols) + 1) * h, w, h); r.setScissor((i % cols) * w, innerHeight - (Math.floor(i / cols) + 1) * h, w, h); const t1 = performance.now(); r.info.reset(); r.render(s, cam); log.push(`${t}: build ${Math.round(t1 - t0)}ms calls ${r.info.render.calls} tris ${r.info.render.triangles}`);
});
console.log(log.join('\n')); document.title = 'done';
