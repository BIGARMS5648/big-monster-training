import * as THREE from 'three';
import { Model, loadModels, paintedMaterial, trimModels } from '../art/model';
import { loadProps, propSet, trimProps } from '../art/props';
import { ATTACK, clipFor, styleOf } from '../battle/sim';
import { pathLevel } from '../battle/level';
import { TAU, clamp, damp, dampAng, smooth } from '../core/math';
import { MON } from '../data/monsters';
import { REGIONS, stageRooms } from '../data/stages';
import { Fx, PAL } from './fx';
import { CELL } from './fxtex';
import { World } from './world';

/** 지역마다 가장 보기 좋은 자리: 방 번호, 씨앗, 카메라가 보는 방향 */
const SPOT: Record<string, [number, number, number]> = { wheat: [1, 12, -0.35], abbey: [1, 5, 0.2], harbor: [1, 12, 0.5], mine: [2, 5, 0.3], frost: [1, 8, -0.4], castle: [2, 7, 0.4] };
interface Actor { m: Model; id: string; x: number; z: number; yaw: number; idle: number; on: boolean; born: number }
export type Shot = { k: 'team' } | { k: 'one'; id: string } | { k: 'seal'; star: number } | { k: 'far' };

/** 전투가 아닌 모든 3D 화면(로비, 몬스터 상세, 소환)을 그리는 작은 무대 */
export class Stage {
  scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(30, 1, 0.3, 110); fx = new Fx(); world?: World; theme = ''; shot: Shot = { k: 'far' }; private actors: Actor[] = []; private solo: Actor | null = null; private t = 0; private o = new THREE.Vector3(); private yaw = 0; private spin = 0; private spinTo = 0;
  private at = new THREE.Vector3(); private to = new THREE.Vector3(); private pos = new THREE.Vector3(); private posTo = new THREE.Vector3(); private snap = true; private w = 1; private h = 1; private shift = new THREE.Vector2(); private shiftTo = new THREE.Vector2(); private podium?: THREE.Mesh; private seal?: THREE.Mesh; private sealMat?: THREE.Material; private shake = 0; private key = 0; private dark = 0; private darkTo = 0; private sky = new THREE.Color(); onTap: (id: string) => void = () => {};
  constructor() { this.scene.add(this.fx.root); this.scene.background = this.sky; this.scene.fog = new THREE.Fog('#1b1e3f', 20, 50); }
  async setTheme(theme: string, q: { shadows: boolean; density: number }) {
    const k = ++this.key; if (this.theme === theme && this.world) return; await loadProps(theme); if (k !== this.key) return; this.drop(); this.theme = theme; const [room, seed, yaw] = SPOT[theme] ?? SPOT.wheat, ri = Math.max(0, REGIONS.findIndex((r) => r.id === theme)), L = pathLevel(theme, seed, stageRooms(0, ri, 5)); L.clear = [L.rooms[room].x, L.rooms[room].z, 3.4];
    /* 카메라 쪽 문기둥은 화면 앞을 가리므로 뺀다 */ L.gates = L.gates.filter((g) => (g.x - L.rooms[room].x) * Math.sin(yaw) + (g.z - L.rooms[room].z) * Math.cos(yaw) < 0.5);
    this.world = new World(L, theme, q.shadows, q.density); this.scene.add(this.world.root); this.scene.fog = this.world.fog; const r = L.rooms[room]; this.o.set(r.x, 0, r.z); this.yaw = yaw; this.snap = true; const P = propSet('common'), mat = paintedMaterial(P.tex, { rim: 0.5, glow: true }); this.sealMat = mat;
    this.podium = new THREE.Mesh(P.geo.podium[0], mat); this.podium.receiveShadow = this.podium.castShadow = true; this.podium.visible = false; this.seal = new THREE.Mesh(P.geo.gateseal[0], mat); this.seal.visible = false; this.scene.add(this.podium, this.seal); for (const a of this.actors) this.seat(a); if (this.solo) this.seat(this.solo); trimProps(theme);
  }
  /** 전투로 들어갈 때 로비 세계를 비운다 */
  drop() { this.world?.root.removeFromParent(); this.world?.dispose(); this.world = undefined; this.podium?.removeFromParent(); this.seal?.removeFromParent(); this.sealMat?.dispose(); this.theme = ''; this.fx.clear(); }
  private make(id: string, x: number, z: number, yaw: number): Actor { const a: Actor = { m: new Model(id), id, x, z, yaw, idle: 2 + Math.random() * 6, on: true, born: this.t }; this.seat(a); this.scene.add(a.m.root); a.m.ready.then(() => a.m.anim.play('idle', { fade: 0 })); return a; }
  private seat(a: Actor) { const s = Math.sin(this.yaw), c = Math.cos(this.yaw); a.m.root.position.set(this.o.x + a.x * c + a.z * s, 0, this.o.z - a.x * s + a.z * c); a.m.root.rotation.y = this.yaw + a.yaw; }
  async setTeam(ids: string[]) {
    const same = ids.join() === this.actors.map((a) => a.id).join(); if (same) return; await loadModels(ids); for (const a of this.actors) a.m.dispose(); const n = ids.length, W = ids.map((id) => Math.max(0.75, (MON[id].look.scale ?? 1) * 0.72)), P = n === 1 ? [[0, 0, 0]] : n === 2 ? [[-0.8, 0.1, 0.12], [0.85, 0, -0.12]] : [[0, 0.55, 0], [-1.35, -0.25, 0.2], [1.35, -0.25, -0.2]];
    this.actors = ids.map((id, i) => this.make(id, P[i][0] * (0.55 + 0.5 * Math.max(W[0], W[i])), P[i][1] * (1 + W[i] * 0.2), P[i][2])); this.show(this.shot); trimModels(new Set([...ids, ...(this.solo ? [this.solo.id] : [])]), 14);
  }
  /** 화면에서 3D가 차지하는 중심을 옮긴다. x, y는 화면 크기에 대한 비율이다. */
  offset(x: number, y: number) { this.shiftTo.set(x, y); if (this.snap) this.shift.copy(this.shiftTo); }
  show(s: Shot, o: { cut?: boolean } = {}) {
    this.shot = s; if (o.cut) this.snap = true; const team = s.k === 'team' || s.k === 'far'; for (const a of this.actors) a.m.root.visible = team; if (this.podium) this.podium.visible = s.k === 'one'; if (this.seal) this.seal.visible = s.k === 'seal'; this.darkTo = s.k === 'seal' ? 0.86 : s.k === 'one' ? 0.22 : 0;
    if (s.k !== 'one' && this.solo) { this.solo.m.dispose(); this.solo = null; } if (s.k === 'one' && this.solo?.id !== s.id) { this.solo?.m.dispose(); this.solo = this.make(s.id, 0, 0, 0); this.spin = this.spinTo = 0.3; }
  }
  /** 소환된 몬스터가 뛰어 들어오는 연출 */
  enter(id: string, big: boolean) { this.show({ k: 'one', id }); const a = this.solo!, p = PAL[MON[id].el]; this.dark = 0.7; a.m.ready.then(() => { a.m.anim.play('leap', { fade: 0, dur: 0.6 }); window.setTimeout(() => { if (this.solo === a) a.m.anim.play('win', { fade: 0.15 }); }, 620); window.setTimeout(() => { if (this.solo === a) a.m.anim.play('idle', { fade: 0.25 }); }, 2600); }); const { x, z } = this.o; this.fx.column(x, z, big ? 1.9 : 1.3, big ? 8 : 5.5, p, big ? 1.5 : 0.8); this.fx.ring(x, z, big ? 4 : 2.6, p, 0.7); if (big) this.fx.ring(x, z, 6, PAL.light, 1); this.fx.burst(MON[id].el, x, 0.6, z, big ? 46 : 22, 1.3); this.shake = big ? 0.8 : 0.3; }
  press(k: number) { this.shake = Math.max(this.shake, k); const q = this.o; this.fx.emit({ cell: CELL.wax, n: 5, at: [q.x, 1.15, q.z], v: [1, 3], up: [1, 3], g: 12, life: [0.4, 0.7], s: [0.06, 0.14], c: ['#c4342a', '#ec6a54'], add: 0 }); }
  break(star: number) { const q = this.o, c = STAR_C[star]; if (this.seal) this.seal.visible = false; this.fx.emit({ cell: CELL.wax, n: 46, at: [q.x, 1.15, q.z], v: [2, 7], up: [1, 7], g: 13, life: [0.6, 1.1], s: [0.1, 0.3], c: ['#c4342a', '#ec6a54', '#8a1c18'], add: 0 }); this.fx.emit({ cell: CELL.star, n: star >= 5 ? 60 : 24, at: [q.x, 1.15, q.z], v: [2, 9], up: [0, 7], life: [0.5, 1.1], s: [0.12, 0.4], c, add: 0.95 }); this.fx.emit({ cell: CELL.glow, at: [q.x, 1.15, q.z], life: [0.35, 0.4], s: [5, 5], s1: 2, c, add: 1 }); this.shake = 0.7; }
  play(clip: string) { const a = this.solo; if (!a) return; a.m.anim.play(clipFor(MON[a.id], clip), { fade: 0.1 }); a.idle = a.m.anim.length(clipFor(MON[a.id], clip)) + 0.02; a.on = false; }
  drag(dx: number) { this.spinTo += dx * 0.011; }
  tap(nx: number, ny: number) {
    const r = new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2(nx * 2 - 1, 1 - ny * 2), this.cam); let best: Actor | null = null, bd = 99; for (const a of this.solo ? [this.solo] : this.actors) { const p = a.m.root.position, c = new THREE.Vector3(p.x, a.m.height * 0.5, p.z), d = r.ray.distanceToPoint(c); if (d < a.m.height * 0.55 && c.distanceTo(this.cam.position) < bd) { bd = c.distanceTo(this.cam.position); best = a; } }
    if (!best) return; const def = MON[best.id], l = ATTACK[styleOf(def)], c = clipFor(def, Math.random() < 0.4 ? 'win' : l[Math.floor(Math.random() * l.length)].clip); best.m.anim.play(c, { fade: 0.1 }); best.idle = c === 'win' ? 2 : best.m.anim.length(c) + 0.02; best.on = false; this.onTap(best.id);
  }
  resize(w: number, h: number) { this.w = w; this.h = h; this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); }
  private aim() {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), asp = this.w / this.h, put = (dist: number, y: number, ly: number, side = 0) => { const pull = asp < 0.8 ? (this.shot.k === 'team' ? 1.95 : (this.solo?.m.height ?? 1) > 2.4 ? 2.25 : 1.62) : asp < 1.2 ? 1.25 : 1; this.to.set(this.o.x, ly, this.o.z); this.posTo.set(this.o.x + s * dist * pull + c * side, y * (0.6 + 0.4 * pull), this.o.z + c * dist * pull - s * side); };
    if (this.shot.k === 'team') { const H = Math.max(1.5, ...this.actors.map((a) => a.m.height)); put(5.6 + H * 1.35, 1.9 + H * 0.28, H * 0.44); } else if (this.shot.k === 'far') put(9.4, 2.9, 1.75, -1); else if (this.shot.k === 'seal') put(5.2, 1.5, 1.15); else { const m = this.solo?.m, H = clamp(m?.height ?? 1.4, 1.1, 5); put(2.6 + H * 2.35, 0.7 + H * 0.62, 0.12 + H * 0.52); }
  }
  frame(dt: number) {
    dt = Math.min(0.05, dt); this.t += dt; if (!this.world) return; this.aim(); const k = this.snap ? 1 : 1 - Math.exp(-dt * 5); this.snap = false; this.at.lerp(this.to, k); this.pos.lerp(this.posTo, k); this.shift.lerp(this.shiftTo, k);
    this.cam.position.copy(this.pos); this.cam.position.x += Math.sin(this.t * 0.23) * 0.06; this.cam.position.y += Math.sin(this.t * 0.31) * 0.04; this.shake = Math.max(0, this.shake - dt * 1.6); if (this.shake > 0) { const q = this.shake ** 2 * 0.16; this.cam.position.x += Math.sin(this.t * 61) * q; this.cam.position.y += Math.sin(this.t * 73) * q; } this.cam.lookAt(this.at); this.cam.setViewOffset(this.w, this.h, -this.shift.x * this.w, -this.shift.y * this.h, this.w, this.h); this.cam.updateMatrixWorld();
    for (const a of [...this.actors, ...(this.solo ? [this.solo] : [])]) { if (!a.m.root.visible) continue; a.idle -= dt; if (a.idle < 0) { if (!a.on) { a.on = true; a.idle = 5 + Math.random() * 8; a.m.anim.play('idle', { fade: 0.22 }); } else if (!this.solo && this.shot.k === 'team') { a.on = false; a.idle = 2.2; a.m.anim.play(Math.random() < 0.6 ? 'rest' : 'win', { fade: 0.25 }); } else a.idle = 6; } a.m.update(dt); }
    if (this.solo) { this.spin = damp(this.spin, this.spinTo, 9, dt); this.solo.m.root.rotation.y = this.yaw + this.spin; const H = this.podium!; const s = 0.55 + Math.max(0.5, this.solo.m.radius) * 0.75; H.scale.setScalar(s); H.position.set(this.o.x, -0.02, this.o.z); if (!H.geometry.boundingBox) H.geometry.computeBoundingBox(); this.solo.m.root.position.y = H.geometry.boundingBox!.max.y * s * PODIUM - 0.02; }
    if (this.seal?.visible && this.shot.k === 'seal') { const q = this.shake; this.seal.position.set(this.o.x, 1.15 + Math.sin(this.t * 1.7) * 0.04, this.o.z); this.seal.rotation.set(0, this.yaw + Math.sin(this.t * 0.9) * 0.16 + Math.sin(this.t * 50) * q * 0.08, Math.sin(this.t * 43) * q * 0.06); this.seal.scale.setScalar(1.7 * (1 + q * 0.06)); const c = STAR_C[this.shot.star]; if (Math.random() < dt * (this.shot.star >= 5 ? 26 : 9)) this.fx.emit({ cell: CELL.star, at: [this.o.x, 1.15, this.o.z], ring: 0.75, v: [0, 0.4], up: [0.2, 1.2], life: [0.7, 1.3], s: [0.06, 0.17], c, add: 0.95 }); }
    this.dark = damp(this.dark, this.darkTo, 4, dt); const W = this.world, d = 1 - this.dark; W.hemi.intensity = W.th.hemi[2] * (0.35 + 0.65 * d); W.sun.intensity = W.th.sunK * (0.55 + 0.45 * d); this.sky.set(W.th.sky).lerp(NIGHT, this.dark); W.fog.color.set(W.th.fog).lerp(NIGHT, this.dark); W.fog.near = W.th.near * (0.25 + 0.75 * d); W.fog.far = W.th.far * (0.3 + 0.7 * d);
    this.fx.update(dt, this.cam); W.update(dt, this.t, this.o); void smooth; void TAU; void dampAng;
  }
  head() { const a = this.solo ?? this.actors[0]; if (!a) return null; const v = new THREE.Vector3(a.m.root.position.x, a.m.height + 0.2, a.m.root.position.z).project(this.cam); return { x: (v.x + 1) / 2, y: (1 - v.y) / 2 }; }
}
/** 발판 윗면은 장식 테두리보다 조금 낮다 */
const PODIUM = 0.94, NIGHT = new THREE.Color('#141632');
export const STAR_C = ['#ffffff', '#c8d0e8', '#7ae0b0', '#7ab0ff', '#c890ff', '#ffd860', '#ff8a5a'];
