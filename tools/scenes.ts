import * as THREE from 'three';
import { World } from '../src/view/world';
import { arenaLevel, pathLevel } from '../src/battle/level';
import { REGIONS, stageRooms } from '../src/data/stages';
import { loadProps } from '../src/art/props';
/** 모험 지도와 각 모드 화면에 까는 배경 그림을 게임 렌더러로 찍는다. */
const q = new URLSearchParams(location.search), V: Record<string, [number, number, number, number, number]> = { wheat: [1, 12, 0.36, 12, -0.35], abbey: [1, 5, 0.36, 12, 0.2], harbor: [1, 12, 0.4, 14, 0.5], mine: [2, 5, 0.38, 14, 0.3], frost: [1, 8, 0.34, 14, -0.4], castle: [2, 7, 0.38, 14, 0.4], tower: [0, 41, 0.34, 15, 0.2], arena: [0, 77, 0.36, 15, 0], cathedral: [0, 99, 0.34, 16, 0.2], vault: [0, 60, 0.4, 14, 0] };
const W = 1280, H = 640, r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(W, H); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; document.body.append(r.domElement); const out: Record<string, string> = {};
for (const t of (q.get('t') ?? Object.keys(V).join(',')).split(',')) {
  await loadProps(t); const [room, seed, P, D, yaw] = V[t], ri = REGIONS.findIndex((x) => x.id === t), L = ri < 0 ? arenaLevel(t, seed, t === 'cathedral' ? 11 : 9) : pathLevel(t, seed, stageRooms(0, ri, 5)), w = new World(L, t, true, 1), s = new THREE.Scene(), c = new THREE.PerspectiveCamera(38, W / H, 0.5, 120), f = L.rooms[room];
  s.background = new THREE.Color(w.th.sky); s.fog = w.fog; s.add(w.root); c.position.set(f.x + Math.sin(yaw) * Math.cos(P) * D, Math.sin(P) * D, f.z + Math.cos(yaw) * Math.cos(P) * D); c.lookAt(f.x, 1.2, f.z - 2); w.update(1 / 60, 2, new THREE.Vector3(f.x, 0, f.z)); r.render(s, c); out[t] = r.domElement.toDataURL('image/webp', 0.8); w.dispose();
}
(window as any).out = out; document.title = 'done';
