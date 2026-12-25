import { TAU, clamp, dist } from '../core/math';
import type { Sim, Unit } from './sim';
type Pat = (s: Sim, u: Unit, f: Unit) => void;

const act = (u: Unit, clip: string, dur: number, ev: { t: number; f: () => void }[] = [], x = {}) => { u.play(clip, clip === 'spin' || clip === 'channel' ? 0 : dur); u.act = { t: 0, dur, ev, kind: 'boss', armor: true, ...x }; };
const face = (u: Unit, f: Unit) => (u.yaw = Math.atan2(f.x - u.x, f.z - u.z));
const quick = (u: Unit) => (u.phase ? 0.82 : 1);

/** 보스 패턴 모음. 모두 바닥 예고가 먼저 뜬다. */
export const PATTERNS: Record<string, Pat> = {
  /** 정면 부채꼴 두 번 */
  sweep(s, u, f) { face(u, f); const q = quick(u); act(u, 'heavy2', 1.9 * q); s.zone({ x: u.x, z: u.z, r: 5.2, shape: 'cone', ang: u.yaw, arc: 2.3, pow: 1.5, src: u, fx: 'cleave', delay: 0.95 * q, push: 1 }); s.zone({ x: u.x, z: u.z, r: 6, shape: 'cone', ang: u.yaw, arc: 1.3, pow: 1.4, src: u, fx: 'cleave', delay: 1.5 * q, push: 1 }); },
  /** 뛰어올라 내려찍기 */
  crush(s, u, f) { face(u, f); const T = 1.25 * quick(u), L = Math.min(9, dist(u.x, u.z, f.x, f.z) - 0.4), a = u.yaw; act(u, 'leap', T + 0.5, [], { vx: (Math.sin(a) * L) / (T * 0.5), vz: (Math.cos(a) * L) / (T * 0.5), v0: T * 0.45, v1: T * 0.95 }); s.zone({ x: u.x + Math.sin(a) * L, z: u.z + Math.cos(a) * L, r: 3.6, pow: 2, src: u, fx: 'slam', delay: T, push: 2 }); s.emit({ e: 'leap', u, x: u.x + Math.sin(a) * L, z: u.z + Math.cos(a) * L, r: 3.6 }); },
  /** 일직선 돌진 */
  charge(s, u, f) { face(u, f); const W = 1.05 * quick(u), L = 12, a = u.yaw, n = u.phase ? 2 : 1; act(u, 'dash', W + 0.55, [{ t: W, f: () => s.emit({ e: 'dash', u, dur: 0.45 }) }], { vx: (Math.sin(a) * L) / 0.45, vz: (Math.cos(a) * L) / 0.45, v0: W, v1: W + 0.45 }); s.zone({ x: u.x, z: u.z, r: 1.6, shape: 'line', ang: a, len: L, pow: 1.8, src: u, fx: 'dash', delay: W + 0.18, push: 2.4 }); if (n > 1) u.atkGap = 0.2; },
  /** 플레이어 주변에 떨어지는 비 */
  rain(s, u, f) { act(u, 'raise', 1.5); const n = u.phase ? 16 : 11; for (let i = 0; i < n; i++) { const a = s.rng.range(0, TAU), d = i % 4 ? s.rng.range(1.5, 7) : 0; s.zone({ x: f.x + Math.sin(a) * d, z: f.z + Math.cos(a) * d, r: 1.45, pow: 1.1, src: u, fx: 'rain', delay: 1 + i * 0.13 }); } },
  /** 안쪽이 안전한 고리와 바깥이 안전한 원을 번갈아 쓴다 */
  ring(s, u) { act(u, 'slam', 1.6); const inner = s.rng.chance(0.5); if (inner) s.zone({ x: u.x, z: u.z, r: 9.5, inner: 3.6, shape: 'ring', pow: 1.7, src: u, fx: 'nova', delay: 1.25 * quick(u) }); else s.zone({ x: u.x, z: u.z, r: 4.8, pow: 1.8, src: u, fx: 'nova', delay: 1.15 * quick(u), push: 2 }); if (u.phase) s.zone(inner ? { x: u.x, z: u.z, r: 4.2, pow: 1.5, src: u, fx: 'nova', delay: 2.2, push: 2 } : { x: u.x, z: u.z, r: 9.5, inner: 4, shape: 'ring', pow: 1.5, src: u, fx: 'nova', delay: 2.1 }); },
  /** 바닥을 뚫고 다가오는 세 갈래 */
  march(s, u, f) { face(u, f); act(u, 'heavy3', 1.5); for (const o of u.phase ? [-0.62, -0.21, 0.21, 0.62] : [-0.45, 0, 0.45]) for (let i = 0; i < 6; i++) { const a = u.yaw + o; s.zone({ x: u.x + Math.sin(a) * (2 + i * 1.7), z: u.z + Math.cos(a) * (2 + i * 1.7), r: 1.25, pow: 1.3, src: u, fx: 'pillar', delay: 0.9 * quick(u) + i * 0.13 }); } },
  /** 회전 탄막 */
  spiral(s, u) { const n = u.phase ? 26 : 18; act(u, 'channel', 0.6 + n * 0.09, Array.from({ length: n }, (_, i) => ({ t: 0.6 + i * 0.09, f: () => { for (const k of [0, 1, 2]) s.shoot(u, u.yaw + i * 0.27 + (k * TAU) / 3, { pow: 0.7, kind: 'orb', speed: 5.6, ttl: 2.2, r: 0.3 }); } }))); },
  /** 정면을 태우는 숨결. 옆으로 피한다 */
  breath(s, u, f) { face(u, f); const W = 1.05 * quick(u), T = 1.25; act(u, 'channel', W + T, [{ t: W, f: () => s.emit({ e: 'beam', u, len: 12, dur: T, el: u.def.el, w: 1.5 }) }]); s.zone({ x: u.x, z: u.z, r: 1.7, shape: 'line', ang: u.yaw, len: 12, pow: 0.5, src: u, fx: 'beam', delay: W, dur: T - 0.05, tick: 0.2, heavy: false, status: 'burn' }); },
  /** 회오리 몸통 돌기 */
  whirl(s, u) { const W = 0.9, T = 2.4; act(u, 'spin', W + T, [], { onStep: (dt: number, v: Unit) => { if (v.act!.t < W) return; const f = s.nearest(v); if (f) { const a = Math.atan2(f.x - v.x, f.z - v.z); v.x += Math.sin(a) * 2.7 * dt; v.z += Math.cos(a) * 2.7 * dt; } } }); s.zone({ x: u.x, z: u.z, r: 3.5, pow: 0.55, src: u, fx: 'spin', delay: W, dur: T, tick: 0.35, follow: u, heavy: false }); },
  /** 오래 남는 장판 */
  pools(s, u, f) { act(u, 'raise', 1.2); for (let i = 0; i < (u.phase ? 4 : 3); i++) { const a = s.rng.range(0, TAU), d = i ? s.rng.range(2.5, 6) : 0; s.zone({ x: f.x + Math.sin(a) * d, z: f.z + Math.cos(a) * d, r: 2.3, pow: 0.35, src: u, fx: 'storm', delay: 1.1, dur: 4.5, tick: 0.5, status: 'slow', heavy: false }); } },
  /** 부하 부르기 */
  call(s, u) { act(u, 'raise', 1.1); if (s.units.filter((x) => x.team === u.team && !x.dead).length > 4) return; const id = CALL[u.def.id] ?? 'gravelad'; for (let i = 0; i < 3; i++) { const a = (i / 3) * TAU + s.rng.next(); s.spawn(id, u.x + Math.sin(a) * 4, u.z + Math.cos(a) * 4); } },
};
const CALL: Record<string, string> = { threshking: 'hayrat', abbeygaunt: 'gravelad', brinequeen: 'puddlet', furnacelord: 'cinderimp', hoarstag: 'squirebun', candleking: 'wickling', cathedrake: 'cinderimp' };
const BOOK: Record<string, [string[], string[]]> = {
  threshking: [['sweep', 'rain', 'whirl'], ['whirl', 'call', 'sweep', 'rain']], abbeygaunt: [['spiral', 'pools', 'rain'], ['ring', 'call', 'spiral', 'rain']], brinequeen: [['pools', 'march', 'spiral'], ['ring', 'spiral', 'march', 'pools']],
  furnacelord: [['crush', 'march', 'breath'], ['ring', 'crush', 'breath', 'march']], hoarstag: [['charge', 'rain', 'ring'], ['charge', 'charge', 'ring', 'rain']], candleking: [['sweep', 'crush', 'pools'], ['ring', 'whirl', 'rain', 'crush', 'call']],
  cathedrake: [['breath', 'ring', 'rain', 'sweep'], ['crush', 'breath', 'spiral', 'ring', 'rain', 'march']],
};
export function bossThink(s: Sim, u: Unit, dt: number) {
  const f = s.nearest(u); if (!f) { if (u.clip === 'run') u.play('idle'); return; }
  if (!u.phase && u.hp / u.stats.hp < 0.5) { u.phase = 1; u.pat = 0; s.emit({ e: 'phase', u }); act(u, 'raise', 1.3); u.st.invuln = { t: 1.2, v: 1 }; u.atkGap = 0.3; return; }
  const d = dist(u.x, u.z, f.x, f.z) - f.rad, list = (BOOK[u.def.id] ?? BOOK.threshking)[u.phase]; u.think -= dt;
  if (u.think <= 0) { PATTERNS[list[u.pat++ % list.length]](s, u, f); u.think = clamp((u.act?.dur ?? 1) + (u.phase ? 1.5 : 2.4), 1.5, 8); return; }
  s.engage(u, f, d, dt);
}
