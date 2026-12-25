import * as THREE from 'three';

/** GLB의 scenes[0].extras에 담긴 정보. blender/kit/export.py가 쓴다. */
export interface Meta { id: string; style: string; height: number; radius: number; head: number; scale: number; tip: number | null; springs: { bones: string[]; stiff: number; drag: number; grav: number }[]; flap: boolean; clips: Record<string, number>; loops: string[] }
/** 없는 동작은 성격이 가까운 동작으로 대신한다. */
const NEAR: Record<string, string[]> = { heavy1: ['slash1', 'thrust1', 'body2'], heavy2: ['slash2', 'thrust3', 'body2', 'body1'], heavy3: ['slam', 'slash3', 'body3', 'leap'], slam: ['heavy3', 'body3', 'raise', 'leap'], slash1: ['heavy1', 'thrust1', 'body2'], slash2: ['heavy2', 'body2'], slash3: ['heavy3', 'body3'], thrust1: ['slash1', 'body1'], thrust2: ['slash2', 'body1'], thrust3: ['slash3', 'body2'], dual1: ['slash1', 'heavy1', 'thrust1', 'body2'], dual2: ['slash2', 'heavy2', 'thrust2', 'body2'], dual3: ['slash3', 'heavy2', 'thrust3', 'body2'], bow1: ['gun1', 'cast1', 'body2', 'body1'], gun1: ['bow1', 'cast1', 'body2'], cast1: ['cast2', 'raise', 'body2', 'body1'], cast2: ['cast1', 'raise', 'body2', 'body1'], body1: ['body2', 'slash1', 'heavy1', 'cast1'], body2: ['body1', 'heavy2', 'slash2', 'cast1'], body3: ['slam', 'heavy3', 'body1'], spin: ['heavy2', 'slash2', 'body2'], channel: ['raise', 'cast1'], dash: ['run'], raise: ['cast1'], rest: ['idle'], win: ['raise'] };

interface Track { a: THREE.AnimationAction; name: string; w: number; loop: boolean }
interface Spring { b: THREE.Object3D; rest: THREE.Quaternion; stiff: number; drag: number; grav: number; len: number; axis: THREE.Vector3; tail: THREE.Vector3; prev: THREE.Vector3 }
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion();

/** 블렌더에서 구운 클립을 섞어 틀고, 머리카락·망토·꼬리는 용수철로 따라오게 한다. */
export class Animator {
  private mix?: THREE.AnimationMixer; private meta?: Meta; private clips = new Map<string, THREE.AnimationClip>(); private acts = new Map<string, THREE.AnimationAction[]>();
  private tracks: Track[] = []; private sp: Spring[] = []; private flame?: THREE.Object3D; private time = Math.random() * 10; private fadeK = 40; private want: [string, object] = ['idle', { fade: 0 }]; private root?: THREE.Object3D;
  /** 모델 파일이 도착하면 뼈대를 붙인다. 그 전에 받은 요청은 기억해 두었다가 이어서 튼다. */
  attach(root: THREE.Object3D, meta: Meta, clips: THREE.AnimationClip[]) {
    this.meta = meta; this.root = root; this.mix = new THREE.AnimationMixer(root); for (const c of clips) this.clips.set(c.name, c); const by = (n: string) => root.getObjectByName(n);
    for (const s of meta.springs) s.bones.forEach((n, i) => { const b = by(n); if (!b) return; const nx = s.bones[i + 1] ? by(s.bones[i + 1]) : null, ax = nx ? nx.position.clone() : new THREE.Vector3(0, i ? b.position.length() : 0.1, 0); this.sp.push({ b, rest: b.quaternion.clone(), stiff: s.stiff, drag: s.drag, grav: s.grav, len: ax.length() || 0.1, axis: ax.normalize(), tail: new THREE.Vector3(NaN), prev: new THREE.Vector3() }); });
    this.flame = by('flame'); const f = this.clips.get('flap'); if (f) { const a = this.mix.clipAction(f); a.time = Math.random() * f.duration; a.play(); }
    this.play(this.want[0], { ...this.want[1], fade: 0 });
  }
  get current() { return this.tracks.length ? this.tracks[this.tracks.length - 1].name : this.want[0]; }
  has(n: string) { return this.clips.has(n); }
  length(n: string) { return this.clips.get(n)?.duration ?? 0; }
  private pick(n: string) { if (this.clips.has(n)) return n; for (const k of NEAR[n] ?? []) if (this.clips.has(k)) return k; return 'idle'; }
  /** 이름이 같은 반복 동작은 다시 시작하지 않는다. */
  play(name: string, o: { fade?: number; speed?: number; dur?: number; at?: number } = {}) {
    if (!this.mix) { this.want = [name, o]; return; }
    const n = this.pick(name), clip = this.clips.get(n)!, loop = this.meta!.loops.includes(n) && n === name || n === 'run' || n === 'idle', speed = o.dur ? clip.duration / o.dur : o.speed ?? 1, top = this.tracks[this.tracks.length - 1];
    if (top && top.name === name && loop) { top.a.timeScale = speed; return; }
    this.fadeK = o.fade === 0 ? 1e4 : 3.4 / (o.fade ?? 0.09); const pool = this.acts.get(n) ?? []; this.acts.set(n, pool);
    let a = pool.find((x) => !this.tracks.some((t) => t.a === x)); if (!a) { if (pool.length < 2) { a = this.mix.clipAction(pool.length ? clip.clone() : clip); pool.push(a); } else { a = pool[0]; this.tracks = this.tracks.filter((t) => t.a !== a); } }
    a.reset(); a.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); a.clampWhenFinished = true; a.time = (o.at ?? 0) * clip.duration; a.timeScale = speed; a.paused = false; a.play();
    this.tracks.push({ a, name, w: o.fade === 0 || !top ? 1 : 0, loop }); if (o.fade === 0) this.cut(this.tracks.length - 1); if (this.tracks.length > 4) this.cut(1);
  }
  private cut(n: number) { for (const t of this.tracks.splice(0, n)) t.a.stop(); }
  update(dt: number, springsOn = true) {
    if (!this.mix) return; this.time += dt; const T = this.tracks, n = T.length; if (n) { const t = T[n - 1]; t.w += (1 - t.w) * (1 - Math.exp(-this.fadeK * dt)); if (t.w > 0.995) { t.w = 1; this.cut(n - 1); } }
    let rest = 1; for (let i = T.length - 1; i >= 0; i--) { const w = i ? rest * T[i].w : rest; T[i].a.setEffectiveWeight(w); rest -= w; }
    this.mix.update(dt); if (this.flame) { const q = this.time; this.flame.scale.set(1 + Math.sin(q * 17) * 0.09, 1 + Math.sin(q * 13) * 0.15 + Math.sin(q * 29) * 0.07, 1 + Math.cos(q * 19) * 0.09); }
    if (springsOn && this.sp.length) this.springStep(Math.min(dt, 1 / 30));
  }
  private _v = new THREE.Vector3(); private _w = new THREE.Vector3(); private _d = new THREE.Vector3();
  /** 부모부터 차례로 꼬리 끝을 물리로 따라오게 한 뒤, 그 방향으로 뼈를 돌린다. */
  private springStep(dt: number) {
    this.root!.updateWorldMatrix(true, true);
    for (const s of this.sp) {
      const b = s.b, P = b.parent!; b.quaternion.copy(s.rest); b.updateWorldMatrix(false, false); const head = this._v.setFromMatrixPosition(b.matrixWorld), scale = P.matrixWorld.getMaxScaleOnAxis(), L = s.len * scale;
      P.getWorldQuaternion(_q); const restDir = this._d.copy(s.axis).applyQuaternion(_q2.copy(_q).multiply(b.quaternion));
      if (Number.isNaN(s.tail.x) || s.tail.distanceToSquared(head) > 9 * scale * scale) { s.tail.copy(head).addScaledVector(restDir, L); s.prev.copy(s.tail); }
      const w = this._w.copy(s.tail).sub(s.prev).multiplyScalar(1 - s.drag); s.prev.copy(s.tail); s.tail.add(w).addScaledVector(restDir, s.stiff * dt * dt * 14 * L); s.tail.y -= s.grav * dt * dt * scale;
      w.copy(s.tail).sub(head).normalize(); if (w.dot(restDir) < 0.25) w.addScaledVector(restDir, 0.6).normalize(); s.tail.copy(head).addScaledVector(w, L);
      _q2.setFromUnitVectors(restDir, w).multiply(b.getWorldQuaternion(_q3)); b.quaternion.copy(_q.invert().multiply(_q2)); b.updateMatrixWorld(true);
    }
  }
  dispose() { this.mix?.stopAllAction(); if (this.root) this.mix?.uncacheRoot(this.root); }
}
