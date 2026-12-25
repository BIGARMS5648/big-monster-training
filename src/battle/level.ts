import { Rng, clamp, noise2 } from '../core/math';
export interface Spawn { id: string; x: number; z: number; boss?: boolean; elite?: boolean }
export interface Room { x: number; z: number; r: number; waves: Spawn[][]; boss?: boolean }
export interface Gate { x: number; z: number; ang: number; w: number; open: boolean; /** 지나온 문. 다시 돌아가지 못하게 앞으로 밀어낸다. */ passed?: boolean }
export interface Level { rooms: Room[]; gates: Gate[]; links: { ax: number; az: number; bx: number; bz: number; w: number }[]; seed: number; theme: string; min: [number, number]; max: [number, number]; sdf(x: number, z: number): number; /** 소품을 비워 둘 자리: x, z, 반지름 */ clear?: [number, number, number] }

/** 방과 길을 거리장으로 합친다. 충돌과 지형 메시가 같은 함수를 쓰므로 보이는 모양과 걷는 영역이 항상 일치한다. */
function finish(rooms: Room[], links: Level['links'], gates: Gate[], seed: number, theme: string): Level {
  const sdf = (x: number, z: number) => {
    let d = 1e9;
    const sm = (a: number, b: number, k: number) => { const h = clamp(0.5 + (0.5 * (b - a)) / k); return b * (1 - h) + a * h - k * h * (1 - h); };
    for (const r of rooms) d = sm(d, Math.hypot(x - r.x, z - r.z) - r.r, 1.6);
    for (const l of links) { const vx = l.bx - l.ax, vz = l.bz - l.az, t = clamp(((x - l.ax) * vx + (z - l.az) * vz) / (vx * vx + vz * vz)); d = sm(d, Math.hypot(x - l.ax - vx * t, z - l.az - vz * t) - l.w, 1.6); }
    return d + (noise2(x * 0.45, z * 0.45, seed) - 0.5) * 1.5;
  };
  const xs = rooms.flatMap((r) => [r.x - r.r, r.x + r.r]), zs = rooms.flatMap((r) => [r.z - r.r, r.z + r.r]);
  return { rooms, gates, links, seed, theme, sdf, min: [Math.min(...xs), Math.min(...zs)], max: [Math.max(...xs), Math.max(...zs)] };
}
export function pathLevel(theme: string, seed: number, roomDefs: { ids: { id: string; elite?: boolean; boss?: boolean }[][]; boss?: boolean }[]): Level {
  const R = new Rng(seed), rooms: Room[] = [{ x: 0, z: 0, r: 4.2, waves: [] }], links: Level['links'] = [], gates: Gate[] = []; let side = R.chance(0.5) ? 1 : -1;
  for (const d of roomDefs) {
    const p = rooms[rooms.length - 1], r = d.boss ? 9.5 : R.range(6, 7.2), a = side * R.range(0.35, 0.95), L = p.r + r + R.range(3.2, 5), x = p.x + Math.sin(a) * L, z = p.z - Math.cos(a) * L; side = R.chance(0.72) ? -side : side;
    const waves = d.ids.map((w) => w.map((s, i): Spawn => { const q = (i / w.length) * Math.PI * 2 + R.range(0, 0.8), k = s.boss ? 0 : R.range(0.32, 0.68) * r; return { ...s, x: x + Math.sin(q) * k, z: z + Math.cos(q) * k - (s.boss ? 2 : 0) }; }));
    rooms.push({ x, z, r, waves, boss: d.boss }); links.push({ ax: p.x, az: p.z, bx: x, bz: z, w: 2.3 });
    const t = (p.r + 0.9) / L; gates.push({ x: p.x + (x - p.x) * t, z: p.z + (z - p.z) * t, ang: Math.atan2(x - p.x, z - p.z), w: 2.9, open: rooms.length === 2 });
  }
  return finish(rooms, links, gates, seed, theme);
}
export function arenaLevel(theme: string, seed: number, r = 10.5): Level { return finish([{ x: 0, z: 0, r, waves: [] }], [], [], seed, theme); }

/** 벽 밖으로 나간 위치를 안쪽으로 되돌린다. 닫힌 문도 벽으로 다룬다. */
export function confine(l: Level, p: { x: number; z: number }, rad: number) {
  for (let i = 0; i < 3; i++) { const d = l.sdf(p.x, p.z) + rad; if (d <= 0) break; const e = 0.15, gx = l.sdf(p.x + e, p.z) - l.sdf(p.x - e, p.z), gz = l.sdf(p.x, p.z + e) - l.sdf(p.x, p.z - e), n = Math.hypot(gx, gz) || 1; p.x -= (gx / n) * d; p.z -= (gz / n) * d; }
  for (const g of l.gates) if (!g.open) { const dx = p.x - g.x, dz = p.z - g.z, s = Math.sin(g.ang), c = Math.cos(g.ang), al = dx * s + dz * c, la = dx * c - dz * s; if (Math.abs(la) >= g.w) continue; const m = rad + 0.25; if (g.passed ? al < m && al > -2.2 : al > -m && al < 1.6) { const q = (g.passed ? m : -m) - al; p.x += s * q; p.z += c * q; } }
}
