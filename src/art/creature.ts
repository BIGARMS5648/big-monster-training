import { Rng, TAU, clamp, lerp } from '../core/math';
import { Bind, Geo, PartOpt, Rig, V3 } from './geo';
import { FaceDef, TileDef } from './painter';

/** 재질 칸 약속: 0 몸 1 천 2 금속 3 가죽 4 털/머리 5 무기자루 6 빛/보석 7 망토/날개 */
export type Weapon = 'sword' | 'great' | 'axe' | 'hammer' | 'mace' | 'spear' | 'halberd' | 'scythe' | 'dagger' | 'bow' | 'crossbow' | 'staff' | 'wand' | 'book' | 'lute' | 'lantern' | 'claw' | 'fork' | 'sickle' | 'anchor' | 'torch' | 'bell' | 'censer' | 'none';
export interface Look {
  rig: 'biped' | 'quad' | 'critter' | 'floater';
  scale?: number; face: FaceDef; tiles: TileDef[];
  /** 비율: 머리, 몸통 폭, 다리, 팔 굵기 */
  head?: number; wide?: number; leg?: number; arm?: number; torsoH?: number;
  kind?: string; hair?: string; hat?: string; ears?: string; horns?: string; snout?: string;
  torso?: 'tunic' | 'plate' | 'robe' | 'leather' | 'bare' | 'mail'; skirt?: 'short' | 'long' | 'tasset' | 'none';
  shoulders?: 'plate' | 'spike' | 'fur' | 'leaf' | 'none'; back?: string; tail?: string; weapon?: Weapon; offhand?: 'shield' | 'kite' | 'tower' | 'dagger' | 'book' | 'lantern' | 'claw' | 'none';
  head2?: string; extras?: string[];
}

const both = (f: (s: 1 | -1, S: 'L' | 'R') => void) => { f(1, 'L'); f(-1, 'R'); };
const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

/** 머리 부위는 리그에 상관없이 head 뼈와 반지름 R만 알면 붙일 수 있다. */
function headParts(g: Geo, L: Look, c: V3, R: number, r: Rng) {
  const b: Bind = 'head', at = (x: number, y: number, z: number): V3 => [c[0] + x * R, c[1] + y * R, c[2] + z * R], rig = g.rig!;
  // 머리카락
  if (L.hair && L.hair !== 'bald') {
    const h = L.hair, low = { short: -0.05, bob: -0.5, long: -0.55, twin: -0.1, pony: -0.1, spiky: -0.1, braid: -0.15, mane: -0.5, tonsure: -0.2 }[h] ?? -0.1;
    g.surf(18, 7, (u, v) => {
      const a = u * TAU, fr = Math.cos((u - 0.5) * TAU), edge = lerp(low, 0.5, clamp((fr + 0.12) * 1.5) ** 0.7), y = lerp(edge, 1, v ** 0.8), rr = Math.sqrt(Math.max(0, 1 - y * y)), k = 1.09 + 0.03 * Math.sin(a * 7);
      return at(-Math.sin(a) * rr * k, y * 1.1, -Math.cos(a) * rr * k);
    }, { t: 4, b, ao: [0.8, 1.05] });
    const n = h === 'spiky' ? 15 : ['plume', 'kettle', 'horned', 'greathelm'].includes(L.hat ?? '') ? 0 : 7;
    for (let i = 0; i < n; i++) {
      if (h === 'spiky') { const a = r.range(0, TAU), e = r.range(0.25, 1), rr = Math.sqrt(1 - e * e); const d: V3 = [Math.sin(a) * rr, e, Math.cos(a) * rr - 0.35]; g.tube([at(d[0] * 0.8, d[1] * 0.8, d[2] * 0.8), at(d[0] * 1.2, d[1] * 1.22, d[2] * 1.2 - 0.1), at(d[0] * 1.5, d[1] * 1.45 + 0.1, d[2] * 1.5 - 0.3)], [R * 0.24, R * 0.17, 0.004], { t: 4, b, nu: 6 }); }
      else { const a = (i - 3) * 0.34 + 0.05, s = Math.sin(a), k = Math.cos(a), hd = L.hat && !['circlet', 'crown', 'halo', 'laurel', 'flame', 'flower', 'stained'].includes(L.hat), y0 = hd ? 0.6 : 0.92, dl = [0.02, 0.3, 0.12, 0.42, 0.24, 0.1, -0.05][i]; g.tube([at(s * 0.7, y0, k * (hd ? 0.8 : 0.55)), at(s * 1.02 + 0.05, Math.min(y0, 0.66), k * 1.03), at(s * 1.1 + 0.16, 0.14 + dl * 0.75, k * 1.07)], [R * 0.2, R * 0.25, 0.006], { t: 4, b, nu: 7, tint: 0.92 + (i % 3) * 0.07 }); }
    }
    if (h === 'bob' || h === 'long') both((s) => g.tube([at(s * 0.86, 0.3, 0.35), at(s * 1.06, -0.2, 0.36), at(s * 0.95, -0.85, 0.3)], [R * 0.2, R * 0.21, 0.01], { t: 4, b, nu: 7 }));
    const chain = (nm: string, x: number, y: number, z: number, len: number, w: number) => { const bs = [`${nm}1`, `${nm}2`, `${nm}3`]; g.tube([at(x, y, z), at(x * 1.25, y - len * 0.3, z - 0.18), at(x * 1.3, y - len * 0.7, z - 0.16), at(x * 1.15, y - len, z - 0.05)], [R * w * 0.6, R * w, R * w * 0.85, 0.008], { t: 4, bones: bs, nu: 8 }); };
    if (h === 'twin') both((s, S) => { chain(`hair${S}`, s * 0.98, 0.3, -0.15, 2, 0.32); g.ell(at(s * 0.98, 0.35, -0.12), [R * 0.17, R * 0.17, R * 0.17], { t: 6, b, nu: 8, nv: 6 }); });
    if (h === 'pony' || h === 'braid') { chain('hairB', 0, 0.45, -1.02, h === 'braid' ? 2.4 : 1.9, h === 'braid' ? 0.26 : 0.42); g.ell(at(0, 0.46, -1.02), [R * 0.18, R * 0.18, R * 0.18], { t: 6, b, nu: 8, nv: 6 }); }
    if (h === 'long') g.sheet(10, 6, (u, v) => { const a = (u - 0.5) * 2.7, w = lerp(1.25, 1.02, v); return at(Math.sin(a) * w, lerp(-1.75 + 0.14 * Math.sin(u * 28), 0.1, v), -Math.cos(a) * w); }, { t: 4, b: (_p, _u, v) => (v > 0.7 ? [['head', 1]] : v > 0.35 ? [['hairB1', 1]] : [['hairB2', 1]]), ao: [0.8, 1] });
    if (h === 'mane') for (let i = 0; i < 16; i++) { const a = (i / 16) * TAU; g.tube([at(Math.sin(a) * 0.85, Math.cos(a) * 0.85, -0.1), at(Math.sin(a) * 1.28, Math.cos(a) * 1.28, -0.25), at(Math.sin(a) * 1.6, Math.cos(a) * 1.55, -0.65)], [R * 0.25, R * 0.26, 0.006], { t: 4, b, nu: 6 }); }
  }
  // 주둥이와 부리
  switch (L.snout) {
    case 'wolf': g.tube([at(0, -0.2, 0.7), at(0, -0.24, 1.15), at(0, -0.28, 1.45)], [[R * 0.45, R * 0.36], [R * 0.3, R * 0.25], [R * 0.17, R * 0.15]], { t: 0, b, tint: 1.12 }); g.tube([at(0, -0.46, 0.6), at(0, -0.5, 1.25)], [[R * 0.3, R * 0.14], [R * 0.15, R * 0.08]], { t: 0, b: 'jaw', tint: 0.85 }); g.ell(at(0, -0.17, 1.5), [R * 0.13, R * 0.1, R * 0.1], { t: 0, b, tint: 0.18, nu: 8, nv: 6 }); both((s) => g.tube([at(s * 0.17, -0.42, 1.18), at(s * 0.17, -0.62, 1.22)], [R * 0.05, 0.002], { t: 0, b, tint: 1.6, nu: 5 })); break;
    case 'boar': g.tube([at(0, -0.22, 0.6), at(0, -0.26, 1.3)], [[R * 0.48, R * 0.42], [R * 0.34, R * 0.3]], { t: 0, b }); g.ell(at(0, -0.25, 1.34), [R * 0.33, R * 0.28, R * 0.09], { t: 0, b, tint: [1.2, 0.8, 0.8] }); both((s) => { g.ell(at(s * 0.12, -0.22, 1.43), [R * 0.06, R * 0.09, R * 0.03], { t: 0, b, tint: 0.2, nu: 6, nv: 5 }); g.tube([at(s * 0.32, -0.45, 0.95), at(s * 0.62, -0.4, 1.2), at(s * 0.68, 0.02, 1.32)], [R * 0.12, R * 0.1, 0.004], { t: 3, b, tint: [1.7, 1.6, 1.4], nu: 7 }); }); break;
    case 'beak': g.tube([at(0, -0.1, 0.8), at(0, -0.12, 1.25), at(0, -0.4, 1.56)], [[R * 0.3, R * 0.24], [R * 0.2, R * 0.18], 0.005], { t: 6, b }); g.tube([at(0, -0.33, 0.75), at(0, -0.42, 1.2)], [[R * 0.2, R * 0.1], 0.006], { t: 6, b: 'jaw', tint: 0.75 }); break;
    case 'cat': g.ell(at(0, -0.3, 0.83), [R * 0.36, R * 0.24, R * 0.24], { t: 0, b, tint: 1.18 }); g.ell(at(0, -0.17, 1.05), [R * 0.08, R * 0.055, R * 0.05], { t: 0, b, tint: [0.9, 0.35, 0.35], nu: 6, nv: 5 }); break;
    case 'deer': g.tube([at(0, -0.15, 0.6), at(0, -0.32, 1.2), at(0, -0.42, 1.42)], [[R * 0.42, R * 0.38], [R * 0.26, R * 0.25], [R * 0.2, R * 0.17]], { t: 0, b, tint: 1.1 }); g.ell(at(0, -0.33, 1.52), [R * 0.15, R * 0.09, R * 0.09], { t: 0, b, tint: 0.2, nu: 8, nv: 6 }); break;
    case 'lizard': g.tube([at(0, -0.05, 0.4), at(0, -0.18, 1.2), at(0, -0.24, 1.75)], [[R * 0.7, R * 0.42], [R * 0.45, R * 0.28], [R * 0.28, R * 0.17]], { t: 0, b }); g.tube([at(0, -0.4, 0.3), at(0, -0.46, 1.62)], [[R * 0.58, R * 0.18], [R * 0.24, R * 0.09]], { t: 0, b: 'jaw', tint: 0.8 }); for (let i = 0; i < 4; i++) both((s) => g.tube([at(s * (0.42 - i * 0.06), -0.28, 0.85 + i * 0.24), at(s * (0.42 - i * 0.06), -0.5, 0.9 + i * 0.24)], [R * 0.06, 0.002], { t: 3, b, tint: [1.8, 1.7, 1.5], nu: 5 })); break;
    case 'rat': g.tube([at(0, -0.2, 0.55), at(0, -0.26, 1.15), at(0, -0.24, 1.62)], [[R * 0.52, R * 0.42], [R * 0.32, R * 0.27], [R * 0.13, R * 0.12]], { t: 0, b, tint: 1.08 }); g.ell(at(0, -0.21, 1.64), [R * 0.13, R * 0.11, R * 0.1], { t: 0, b, tint: [1.3, 0.62, 0.62], nu: 8, nv: 6 }); g.box(at(0, -0.52, 1.36), [R * 0.12, R * 0.13, R * 0.04], { t: 0, b, tint: 2 }); both((s) => { for (const y of [0.1, -0.08]) g.tube([at(s * 0.18, -0.24, 1.35), at(s * 0.7, -0.24 + y * 2, 1.25)], [R * 0.022, 0.001], { t: 0, b, tint: 0.4, nu: 4 }); }); break;
    case 'nose': g.ell(at(0, -0.12, 1.0), [R * 0.13, R * 0.16, R * 0.18], { t: 0, b, tint: [1.12, 0.92, 0.88], nu: 8, nv: 6 }); break;
    case 'long': g.tube([at(0, 0.05, 0.85), at(0, -0.05, 1.3), at(0, -0.2, 1.6)], [R * 0.17, R * 0.14, 0.01], { t: 0, b, nu: 7, tint: [1.05, 0.95, 0.9] }); break;
  }
  // 귀
  switch (L.ears) {
    case 'elf': both((s) => g.tube([at(s * 0.85, 0, 0), at(s * 1.3, 0.16, -0.12), at(s * 1.78, 0.42, -0.3)], [[R * 0.08, R * 0.2], [R * 0.05, R * 0.15], 0.004], { t: 0, b, nu: 7 })); break;
    case 'wolf': case 'cat': both((s) => { const k = L.ears === 'wolf' ? 1.25 : 1; g.tube([at(s * 0.52, 0.62, 0.02), at(s * 0.66, 1.05 * k, 0), at(s * 0.7, 1.42 * k, -0.06)], [[R * 0.3, R * 0.13], [R * 0.21, R * 0.09], 0.005], { t: 0, b, nu: 8 }); g.tube([at(s * 0.53, 0.72, 0.12), at(s * 0.66, 1.25 * k, 0.06)], [[R * 0.19, R * 0.06], 0.004], { t: 0, b, tint: [1.05, 0.62, 0.62], nu: 6 }); }); break;
    case 'rabbit': both((s, S) => g.tube([at(s * 0.32, 0.8, 0), at(s * 0.45, 1.5, -0.06), at(s * 0.55, 2.2, -0.2)], [[R * 0.16, R * 0.08], [R * 0.24, R * 0.09], 0.01], { t: 0, bones: [`ear${S}1`, `ear${S}2`], nu: 8 })); break;
    case 'goat': case 'deer': both((s) => g.tube([at(s * 0.8, 0.3, -0.05), at(s * 1.25, 0.28, -0.05), at(s * 1.65, 0.05, -0.05)], [[R * 0.1, R * 0.1], [R * 0.09, R * 0.2], 0.006], { t: 0, b, nu: 7 })); break;
    case 'rat': both((s) => { g.ell(at(s * 0.86, 0.66, -0.1), [R * 0.44, R * 0.48, R * 0.09], { t: 0, b, nu: 12, nv: 8 }); g.ell(at(s * 0.86, 0.66, -0.03), [R * 0.3, R * 0.34, R * 0.06], { t: 0, b, tint: [1.45, 0.88, 0.85], nu: 10, nv: 7 }); }); break;
    case 'bear': both((s) => { g.ell(at(s * 0.68, 0.76, 0), [R * 0.28, R * 0.28, R * 0.14], { t: 0, b, nu: 10, nv: 8 }); g.ell(at(s * 0.68, 0.76, 0.1), [R * 0.16, R * 0.16, R * 0.09], { t: 0, b, tint: [1.2, 0.85, 0.75], nu: 8, nv: 6 }); }); break;
    case 'pig': both((s) => g.tube([at(s * 0.6, 0.62, 0.1), at(s * 0.95, 0.75, 0.25), at(s * 1.05, 0.45, 0.42)], [[R * 0.2, R * 0.08], [R * 0.24, R * 0.07], 0.005], { t: 0, b, nu: 7 })); break;
  }
  // 뿔
  switch (L.horns) {
    case 'ram': both((s) => g.tube([at(s * 0.55, 0.62, 0.05), at(s * 1.05, 0.95, -0.35), at(s * 1.42, 0.4, -0.55), at(s * 1.32, -0.22, -0.1), at(s * 1.22, -0.12, 0.42)], [R * 0.27, R * 0.25, R * 0.2, R * 0.13, 0.008], { t: 3, b, sub: 4 })); break;
    case 'bull': both((s) => g.tube([at(s * 0.6, 0.6, 0), at(s * 1.2, 0.78, 0.05), at(s * 1.5, 1.35, 0.22)], [R * 0.22, R * 0.17, 0.006], { t: 3, b })); break;
    case 'demon': both((s) => g.tube([at(s * 0.4, 0.82, 0.12), at(s * 0.68, 1.3, 0.05), at(s * 0.5, 1.75, -0.15)], [R * 0.16, R * 0.12, 0.004], { t: 3, b })); break;
    case 'stag': both((s) => { const m: V3[] = [at(s * 0.34, 0.85, 0), at(s * 0.75, 1.4, -0.2), at(s * 1.25, 1.85, -0.1), at(s * 1.35, 2.55, 0.12)]; g.tube(m, [R * 0.12, R * 0.1, R * 0.08, 0.006], { t: 3, b, nu: 7 }); g.tube([m[1], at(s * 0.62, 1.75, 0.3), at(s * 0.6, 2.15, 0.42)], [R * 0.08, R * 0.06, 0.004], { t: 3, b, nu: 6 }); g.tube([m[2], at(s * 1.7, 2.02, 0.12), at(s * 1.95, 2.4, 0.2)], [R * 0.07, R * 0.055, 0.004], { t: 3, b, nu: 6 }); g.tube([at(s * 1.05, 1.66, -0.15), at(s * 1.0, 2.1, -0.3), at(s * 0.92, 2.5, -0.3)], [R * 0.07, R * 0.05, 0.004], { t: 3, b, nu: 6 }); }); break;
    case 'unicorn': g.tube([at(0, 0.72, 0.62), at(0, 1.3, 0.95), at(0, 1.95, 1.28)], [R * 0.13, R * 0.085, 0.003], { t: 6, b }); break;
    case 'antenna': both((s) => { g.tube([at(s * 0.25, 0.85, 0.35), at(s * 0.45, 1.45, 0.5), at(s * 0.75, 1.7, 0.85)], [R * 0.05, R * 0.04, R * 0.03], { t: 3, b, nu: 5 }); g.ell(at(s * 0.78, 1.72, 0.88), [R * 0.11, R * 0.11, R * 0.11], { t: 6, b, nu: 8, nv: 6 }); }); break;
  }
  // 모자와 투구
  const ring = (y: number, rr: number, h: number, t: number, th = 0.05) => g.lathe(at(0, y, 0), [[rr * R, 0], [(rr + th) * R, h * R * 0.2], [(rr + th) * R, h * R * 0.8], [rr * R, h * R]], { t, b });
  switch (L.hat) {
    case 'witch': g.lathe(at(0, 0.52, -0.05), [[1.0 * R, -0.03 * R], [1.85 * R, -0.12 * R], [1.88 * R, -0.05 * R], [1.02 * R, 0.1 * R]], { t: 1, b, deform: (p) => [p[0], p[1] + Math.sin(p[0] * 9) * 0.02 - Math.abs(p[2] - c[2]) * 0.1, p[2]] }); g.tube([at(0, 0.45, -0.05), at(0, 1.05, -0.12), at(0.12, 1.7, -0.35), at(0.42, 2.05, -0.75)], [R * 1.03, R * 0.72, R * 0.32, 0.01], { t: 1, b, nu: 14 }); ring(0.6, 0.98, 0.26, 3, 0.06); g.box(at(0, 0.73, 1.0), [R * 0.17, R * 0.16, R * 0.05], { t: 6, b }); break;
    case 'crown': ring(0.62, 0.86, 0.24, 2); for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU, s = Math.sin(a) * 0.9, k = Math.cos(a) * 0.9; g.tube([at(s, 0.8, k), at(s * 1.06, 1.1, k * 1.06), at(s * 1.12, i % 2 ? 1.25 : 1.45, k * 1.12)], [[R * 0.17, R * 0.05], [R * 0.11, R * 0.04], 0.004], { t: 2, b, nu: 6 }); if (i % 2 === 0) g.ell(at(s * 1.08, 0.75, k * 1.08), [R * 0.08, R * 0.08, R * 0.08], { t: 6, b, nu: 6, nv: 5 }); } break;
    case 'circlet': ring(0.42, 0.95, 0.14, 2); g.ell(at(0, 0.5, 1.05), [R * 0.12, R * 0.16, R * 0.08], { t: 6, b, nu: 8, nv: 6 }); break;
    case 'kettle': g.lathe(at(0, 0.36, 0), [[1.5 * R, -0.08 * R], [1.52 * R, 0], [1.02 * R, 0.16 * R], [0.98 * R, 0.5 * R], [0.6 * R, 0.86 * R], [0.001, 0.98 * R]], { t: 2, b }); break;
    case 'horned': g.lathe(at(0, 0.18, 0), [[1.1 * R, 0], [1.12 * R, 0.2 * R], [1.02 * R, 0.55 * R], [0.62 * R, 0.95 * R], [0.001, 1.08 * R]], { t: 2, b }); g.box(at(0, 0.18, 1.06), [R * 0.1, R * 0.36, R * 0.06], { t: 2, b }); both((s) => g.tube([at(s * 0.95, 0.6, 0), at(s * 1.5, 0.85, 0.05), at(s * 1.62, 1.55, 0.15)], [R * 0.22, R * 0.17, 0.005], { t: 3, b, tint: [1.5, 1.4, 1.2] })); break;
    case 'plume': g.lathe(at(0, 0.1, -0.02), [[1.1 * R, 0], [1.13 * R, 0.25 * R], [1.02 * R, 0.65 * R], [0.6 * R, 1.02 * R], [0.001, 1.15 * R]], { t: 2, b }); g.tube([at(0, 1.15, 0.35), at(0, 1.75, -0.1), at(0, 1.5, -0.95), at(0, 0.75, -1.5)], [[R * 0.1, R * 0.18], [R * 0.17, R * 0.42], [R * 0.17, R * 0.4], 0.01], { t: 4, b, nu: 8 }); break;
    case 'greathelm': g.lathe(at(0, -0.95, 0), [[0.82 * R, 0], [1.1 * R, 0.4 * R], [1.14 * R, 1.3 * R], [1.02 * R, 1.75 * R], [0.7 * R, 2.02 * R], [0.001, 2.08 * R]], { t: 'face', b, nu: 18 }); break;
    case 'mitre': both((s) => g.surf(8, 5, (u, v) => { const a = (u - 0.5) * 2.9, w = 1 - v ** 2.2; return at(Math.sin(a) * 0.98 * lerp(1, w, 0.92), 0.5 + v * 1.35, s * Math.cos(a) * 0.98 * lerp(1, 0.25, v)); }, { t: 1, b, flip: s < 0 })); ring(0.46, 0.96, 0.22, 2); g.box(at(0, 1.05, 0.7), [R * 0.07, R * 0.3, R * 0.04], { t: 6, b }); g.box(at(0, 1.13, 0.71), [R * 0.2, R * 0.07, R * 0.04], { t: 6, b }); break;
    case 'hood': g.surf(20, 9, (u, v) => { const a = u * TAU, th = lerp(1.0, Math.PI, v ** 0.85), dn = Math.max(0, -Math.sin(a)), k = 1.2 + dn * 0.2 * (1 - v), x = Math.cos(a) * Math.sin(th) * k * (1 - dn * 0.1), y = Math.sin(a) * Math.sin(th) * k; return at(x, y * (y > 0 ? 1.1 : 1.02) + 0.02 + (v > 0.6 ? (v - 0.6) * 0.5 : 0), Math.cos(th) * k + 0.06 - (v > 0.7 ? (v - 0.7) * 0.9 : 0)); }, { t: 1, b, flip: false, ao: [1.08, 0.86] }); g.tube(Array.from({ length: 13 }, (_, i) => { const a = (i / 12) * TAU - Math.PI / 2, dn = Math.max(0, -Math.sin(a)), k = 1.21 + dn * 0.2, q = Math.sin(1.0) * k; return at(Math.cos(a) * q * (1 - dn * 0.1), Math.sin(a) * q * (Math.sin(a) > 0 ? 1.1 : 1.02) + 0.02, Math.cos(1.0) * k + 0.07); }), Array.from({ length: 13 }, () => R * 0.075), { t: 7, b, cap: false, nu: 6, sub: 2 }); break;
    case 'jester': both((s, S) => { g.tube([at(s * 0.1, 0.62, 0), at(s * 0.75, 1.35, 0), at(s * 1.55, 1.25, 0), at(s * 1.95, 0.55, 0.1)], [R * 0.8, R * 0.5, R * 0.3, R * 0.08], { t: s > 0 ? 1 : 7, bones: ['head', `ear${S}1`, `ear${S}2`], nu: 12 }); g.ell(at(s * 1.97, 0.48, 0.1), [R * 0.17, R * 0.17, R * 0.17], { t: 2, b: `ear${S}2`, nu: 8, nv: 6 }); }); ring(0.38, 0.99, 0.24, 2); break;
    case 'miner': g.lathe(at(0, 0.38, 0), [[1.28 * R, -0.06 * R], [1.05 * R, 0.1 * R], [0.98 * R, 0.45 * R], [0.6 * R, 0.78 * R], [0.001, 0.88 * R]], { t: 3, b }); g.lathe(at(0, 0.82, 0.88), [[R * 0.15, 0], [R * 0.14, R * 0.42], [0.001, R * 0.44]], { t: 0, b, tint: [1.4, 1.35, 1.15], nu: 8 }); g.tube([at(0, 1.24, 0.88), at(0, 1.42, 0.88), at(0, 1.68, 0.88)], [R * 0.05, R * 0.1, 0.002], { t: 6, b: 'flame', nu: 7 }); break;
    case 'straw': g.lathe(at(0, 0.5, 0), [[1.0 * R, 0], [2.0 * R, -0.2 * R], [2.02 * R, -0.12 * R], [1.02 * R, 0.16 * R], [0.82 * R, 0.72 * R], [0.001, 0.85 * R]], { t: 4, b, deform: (p) => [p[0], p[1] + Math.sin(p[0] * 13 + p[2] * 9) * 0.018, p[2]] }); ring(0.58, 0.98, 0.2, 1, 0.05); break;
    case 'laurel': for (let i = 0; i < 14; i++) { const a = -2.5 + (i / 13) * 5, s = Math.sin(a), k = Math.cos(a); g.tube([at(s * 1.0, 0.42, k * 1.0), at(s * 1.18, 0.62, k * 1.18), at(s * 1.22, 0.86, k * 1.22)], [[R * 0.05, R * 0.03], [R * 0.13, R * 0.04], 0.003], { t: 6, b, nu: 5 }); } break;
    case 'halo': g.surf(28, 8, (u, v) => { const a = u * TAU, q = v * TAU, rr = 0.82 + 0.075 * Math.cos(q); return at(Math.sin(a) * rr, 1.62 + 0.075 * Math.sin(q), Math.cos(a) * rr * 1 - 0.1); }, { t: 6, b }); break;
    case 'veil': g.lathe(at(0, 0.62, 0), [[1.62 * R, -0.05 * R], [1.05 * R, 0.12 * R], [0.95 * R, 0.45 * R], [0.001, 0.62 * R]], { t: 4, b }); break;
    case 'flower': for (let i = 0; i < 11; i++) { const a = (i / 11) * TAU, s = Math.sin(a), k = Math.cos(a); g.tube([at(s * 0.45, 0.72, k * 0.45), at(s * 1.05, 1.02, k * 1.05), at(s * 1.6, 0.8 + (i % 2) * 0.24, k * 1.6)], [[R * 0.16, R * 0.05], [R * 0.36, R * 0.05], 0.01], { t: 7, b, nu: 7 }); } g.ell(at(0, 0.88, 0), [R * 0.55, R * 0.32, R * 0.55], { t: 6, b }); break;
    case 'flame': g.tube([at(0, 0.7, 0), at(0, 1.25, 0), at(0.06, 1.95, -0.06), at(-0.03, 2.55, 0)], [R * 0.4, R * 0.58, R * 0.28, 0.004], { t: 6, b: 'flame', nu: 9 }); both((s) => g.tube([at(s * 0.4, 0.62, 0), at(s * 0.72, 1.1, 0), at(s * 0.6, 1.7, 0)], [R * 0.2, R * 0.24, 0.004], { t: 6, b: 'flame', nu: 7 })); break;
    case 'hornhelm': both((s) => g.tube([at(s * 0.8, 0.55, 0), at(s * 1.25, 1.25, -0.15), at(s * 0.95, 2.1, -0.35)], [R * 0.24, R * 0.17, 0.005], { t: 3, b })); break;
    case 'stained': for (let i = 0; i < 9; i++) { const a = -1.35 + (i / 8) * 2.7; g.tube([at(Math.sin(a) * 0.9, 0.2 + Math.cos(a) * 0.9, -0.72), at(Math.sin(a) * 1.5, 0.2 + Math.cos(a) * 1.5, -0.82), at(Math.sin(a) * 2.05, 0.2 + Math.cos(a) * 2.05, -0.92)], [[R * 0.13, R * 0.04], [R * 0.24, R * 0.05], 0.004], { t: i % 2 ? 7 : 6, b, nu: 6 }); } break;
  }
  void rig;
}

function weaponParts(g: Geo, w: Weapon, bone: string, L: Look, S: number) {
  const p = g.rig!.at(bone), o = (t: number, x: Partial<PartOpt> = {}) => ({ t, b: bone, ...x }) as PartOpt, at = (x: number, y: number, z: number): V3 => [p[0] + x * S, p[1] + y * S, p[2] + z * S];
  const pole = (a: number, b: number, r = 0.024, t = 5) => g.tube([at(0, 0, a), at(0, 0, (a + b) / 2), at(0, 0, b)], [r * S, r * S, r * S], { ...o(t), nu: 7 });
  const ball = (z: number, r: number, t = 6, y = 0) => g.ell(at(0, y, z), [r * S, r * S, r * S], { ...o(t), nu: 9, nv: 7 });
  const pr = (a: [number, number][]) => a.map(([x, y]) => [x * S, y * S] as [number, number]);
  switch (w) {
    case 'sword': pole(-0.1, 0.12, 0.024, 3); ball(-0.12, 0.038, 2); g.box(at(0, 0, 0.13), [0.035 * S, 0.13 * S, 0.028 * S], o(2)); ball(0.13, 0.036, 6); g.blade(at(0, 0, 0.14), [0, 0, 1], [0, 1, 0], pr([[0.052, 0], [0.056, 0.32], [0.044, 0.58], [0.001, 0.72]]), 0.018 * S, o(2, { tint: 1.12 })); break;
    case 'great': pole(-0.26, 0.16, 0.026, 3); ball(-0.28, 0.048, 2); g.box(at(0, 0, 0.18), [0.045 * S, 0.21 * S, 0.04 * S], o(2)); ball(0.18, 0.05, 6); g.blade(at(0, 0, 0.2), [0, 0, 1], [0, 1, 0], pr([[0.075, 0], [0.105, 0.12], [0.09, 0.5], [0.1, 0.85], [0.001, 1.1]]), 0.026 * S, o(2, { tint: 1.1 })); g.blade(at(0, 0, 0.24), [0, 0, 1], [0, 1, 0], pr([[0.024, 0], [0.026, 0.55], [0.001, 0.72]]), 0.034 * S, o(6)); break;
    case 'dagger': pole(-0.07, 0.07, 0.02, 3); g.box(at(0, 0, 0.08), [0.024 * S, 0.075 * S, 0.02 * S], o(2)); g.blade(at(0, 0, 0.09), [0, 0, 1], [0, 1, 0.25], pr([[0.038, 0], [0.042, 0.2], [0.001, 0.4]]), 0.014 * S, o(2, { tint: 1.15 })); break;
    case 'axe': pole(-0.3, 0.6); g.sheet(6, 6, (u, v) => at((v - 0.5) * 0.03, 0.03 + u * 0.27, 0.46 + (v - 0.5) * lerp(0.13, 0.42, u) - u * u * 0.02), o(2)); g.sheet(6, 6, (u, v) => at((0.5 - v) * 0.03, 0.03 + u * 0.25, 0.46 + (v - 0.5) * lerp(0.12, 0.38, u)), o(2, { flip: true })); g.box(at(0, 0, 0.46), [0.04 * S, 0.06 * S, 0.08 * S], o(2)); g.tube([at(0, -0.04, 0.46), at(0, -0.18, 0.44)], [0.04 * S, 0.004], { ...o(2), nu: 6 }); break;
    case 'hammer': pole(-0.32, 0.62, 0.028); g.box(at(0, 0, 0.62), [0.095 * S, 0.17 * S, 0.095 * S], o(2)); both((s) => g.box(at(0, s * 0.155, 0.62), [0.118 * S, 0.038 * S, 0.118 * S], o(2, { tint: 1.15 }))); g.box(at(0.1, 0, 0.62), [0.012 * S, 0.05 * S, 0.05 * S], o(6)); g.box(at(-0.1, 0, 0.62), [0.012 * S, 0.07 * S, 0.07 * S], o(6)); break;
    case 'mace': pole(-0.16, 0.38, 0.025); ball(0.45, 0.095, 2); for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU; g.tube([at(Math.cos(a) * 0.07, Math.sin(a) * 0.07, 0.45), at(Math.cos(a) * 0.17, Math.sin(a) * 0.17, 0.46)], [0.032 * S, 0.003], { ...o(2, { tint: 1.2 }), nu: 5 }); } g.tube([at(0, 0, 0.5), at(0, 0, 0.62)], [0.04 * S, 0.003], { ...o(2), nu: 5 }); break;
    case 'spear': case 'fork': pole(-0.5, 0.8, 0.022); if (w === 'spear') { g.blade(at(0, 0, 0.78), [0, 0, 1], [0, 1, 0], pr([[0.025, 0], [0.085, 0.12], [0.05, 0.24], [0.001, 0.4]]), 0.02 * S, o(2, { tint: 1.12 })); g.lathe(at(0, 0, 0.76), pr([[0.04, -0.05], [0.045, 0.05]]), { ...o(6), rot: [Math.PI / 2, 0, 0], nu: 8 }); } else { g.box(at(0, 0, 0.82), [0.02 * S, 0.12 * S, 0.02 * S], o(2)); for (const y of [-0.11, 0, 0.11]) g.tube([at(0, y, 0.82), at(0, y * 1.1, 1.0), at(0, y, 1.18)], [0.019 * S, 0.017 * S, 0.003], { ...o(2), nu: 6 }); } break;
    case 'halberd': pole(-0.5, 0.86, 0.024); g.blade(at(0, 0, 0.86), [0, 0, 1], [0, 1, 0], pr([[0.03, 0], [0.045, 0.1], [0.001, 0.36]]), 0.018 * S, o(2)); g.sheet(6, 6, (u, v) => at((v - 0.5) * 0.02, 0.02 + u * 0.25, 0.72 + (v - 0.5) * lerp(0.1, 0.36, u)), o(2)); g.tube([at(0, -0.02, 0.72), at(0, -0.14, 0.75), at(0, -0.24, 0.66)], [0.035 * S, 0.025 * S, 0.003], { ...o(2), nu: 6 }); break;
    case 'scythe': pole(-0.55, 0.78, 0.024); g.sheet(10, 4, (u, v) => { const a = u * 1.75, R = 0.55; return at((v - 0.5) * 0.015, Math.sin(a) * R, 0.76 - (1 - Math.cos(a)) * R * 0.82 + (v - 0.5) * 0.15 * (1 - u) ** 0.6); }, o(2, { tint: 1.1 })); ball(0.76, 0.05, 6); break;
    case 'sickle': pole(-0.1, 0.16, 0.022); g.sheet(10, 3, (u, v) => { const a = u * 3.4 - 0.5, R = 0.17; return at((v - 0.5) * 0.012, R - Math.cos(a) * R - 0.02, 0.3 + Math.sin(a) * R + (v - 0.5) * 0.075 * (1 - u) ** 0.6); }, o(2, { tint: 1.1 })); break;
    case 'bow': g.tube([at(0, 0.56, -0.16), at(0, 0.36, 0.05), at(0, 0.1, 0.09), at(0, 0, 0.05), at(0, -0.1, 0.09), at(0, -0.36, 0.05), at(0, -0.56, -0.16)], [0.006, 0.024, 0.03, 0.026, 0.03, 0.024, 0.006].map((x) => x * S), { ...o(5), nu: 7 }); g.tube([at(0, 0.55, -0.15), at(0, 0, -0.16), at(0, -0.55, -0.15)], [0.005 * S, 0.005 * S, 0.005 * S], { ...o(6), nu: 4 }); both((s) => ball(0.07, 0.03, 6, s * 0.1)); break;
    case 'crossbow': pole(-0.2, 0.4, 0.038); g.tube([at(0.4, 0, 0.2), at(0.22, 0, 0.36), at(0, 0, 0.4), at(-0.22, 0, 0.36), at(-0.4, 0, 0.2)], [0.008, 0.026, 0.034, 0.026, 0.008].map((x) => x * S), { ...o(2), nu: 6 }); g.tube([at(0.39, 0.02, 0.2), at(0, 0.03, 0.05), at(-0.39, 0.02, 0.2)], [0.005 * S, 0.005 * S, 0.005 * S], { ...o(3), nu: 4 }); g.tube([at(0, 0.045, 0.02), at(0, 0.045, 0.5)], [0.013 * S, 0.003], { ...o(6), nu: 5 }); break;
    case 'staff': pole(-0.52, 0.66, 0.026); g.tube([at(0, 0, 0.62), at(0, 0.14, 0.72), at(0, 0.13, 0.92), at(0, -0.02, 0.98), at(0, -0.1, 0.88)], [0.03, 0.03, 0.026, 0.018, 0.004].map((x) => x * S), { ...o(5), nu: 6 }); ball(0.82, 0.075, 6); break;
    case 'wand': pole(-0.06, 0.36, 0.017); g.tube([at(0, 0, 0.34), at(0, 0, 0.42), at(0, 0, 0.52)], [0.02 * S, 0.05 * S, 0.003], { ...o(6), nu: 6 }); break;
    case 'torch': pole(-0.14, 0.32, 0.028); g.lathe(at(0, 0, 0.3), pr([[0.035, 0], [0.075, 0.1], [0.07, 0.12]]), { ...o(2), rot: [Math.PI / 2, 0, 0], nu: 9 }); g.tube([at(0, 0, 0.36), at(0, 0, 0.5), at(0, 0.02, 0.72)], [0.05 * S, 0.09 * S, 0.003], { ...o(6), nu: 7 }); break;
    case 'book': g.box(at(0, 0.02, 0.08), [0.16 * S, 0.035 * S, 0.12 * S], o(3)); g.box(at(0, 0.03, 0.08), [0.145 * S, 0.028 * S, 0.128 * S], o(0, { tint: 1.3 })); g.box(at(0, 0.06, 0.08), [0.05 * S, 0.012 * S, 0.05 * S], o(6)); break;
    case 'lute': g.lathe(at(0, 0, 0.02), pr([[0.001, -0.17], [0.13, -0.08], [0.15, 0.04], [0.08, 0.17], [0.03, 0.22]]), { ...o(5), rot: [Math.PI / 2, 0, 0], sz: 0.55 }); pole(0.2, 0.56, 0.018, 3); g.ell(at(0, 0.075, 0.02), [0.045 * S, 0.012 * S, 0.045 * S], o(6)); g.box(at(0, -0.02, 0.6), [0.04 * S, 0.02 * S, 0.06 * S], o(5)); break;
    case 'lantern': case 'censer': case 'bell': g.tube([at(0, 0.02, 0), at(0, -0.02, 0.18), at(0, -0.1, 0.24)], [0.014 * S, 0.014 * S, 0.012 * S], { ...o(2), nu: 6 }); if (w === 'bell') { g.lathe(at(0, -0.42, 0.24), pr([[0.17, 0], [0.15, 0.05], [0.1, 0.17], [0.08, 0.26], [0.001, 0.32]]), o(2)); ball(0.24, 0.045, 6, -0.42); } else { g.lathe(at(0, -0.38, 0.24), pr([[0.08, 0], [0.1, 0.03], [0.09, 0.05]]), { ...o(2), nu: 6 }); g.lathe(at(0, -0.33, 0.24), pr([[0.07, 0], [0.085, 0.08], [0.07, 0.16]]), { ...o(6), nu: 6 }); g.lathe(at(0, -0.18, 0.24), pr([[0.11, 0], [0.07, 0.06], [0.001, 0.1]]), { ...o(2), nu: 6 }); } break;
    case 'claw': for (const y of [-0.05, 0, 0.05]) g.tube([at(y, 0.03, 0.04), at(y * 1.2, 0.05, 0.18), at(y * 1.2, 0.0, 0.32)], [0.022 * S, 0.018 * S, 0.002], { ...o(2, { tint: 1.2 }), nu: 5 }); g.box(at(0, 0.02, 0.03), [0.08 * S, 0.04 * S, 0.05 * S], o(3)); break;
    case 'anchor': pole(-0.3, 0.7, 0.036, 2); g.tube([at(0, 0.34, 0.45), at(0, 0.27, 0.68), at(0, 0, 0.8), at(0, -0.27, 0.68), at(0, -0.34, 0.45)], [0.008, 0.055, 0.065, 0.055, 0.008].map((x) => x * S), { ...o(2), nu: 7 }); g.box(at(0, 0, -0.1), [0.03 * S, 0.18 * S, 0.035 * S], o(5)); ball(-0.33, 0.055, 2); break;
  }
  void L;
}

function shieldPart(g: Geo, kind: string, bone: string, S: number) {
  const p = g.rig!.at(bone), W = kind === 'tower' ? 0.24 : kind === 'kite' ? 0.2 : 0.2, H = kind === 'tower' ? 0.38 : kind === 'kite' ? 0.32 : 0.2;
  const f = (k: number, z: number) => (u: number, v: number): V3 => {
    const y = v * 2 - 1; let w = Math.sqrt(Math.max(0, 1 - y * y)); if (kind === 'tower') w = Math.min(1, (1 - Math.abs(y)) * 9) ** 0.5; if (kind === 'kite') w = y > 0.3 ? Math.sqrt(Math.max(0, 1 - ((y - 0.3) / 0.7) ** 2.6)) : Math.max(0, (y + 1) / 1.3) ** 0.65;
    const x = (u * 2 - 1) * w; return [p[0] + 0.06 * S + z * S + (1 - x * x) * 0.05 * S, p[1] + 0.02 + y * H * k * S, p[2] + 0.03 - x * W * k * S];
  };
  g.sheet(10, 10, f(1.08, 0), { t: 2, b: bone }); g.sheet(10, 10, f(0.93, 0.02), { t: 1, b: bone }); g.ell([p[0] + 0.14 * S, p[1] + 0.03, p[2] + 0.03], [0.04 * S, 0.06 * S, 0.06 * S], { t: 2, b: bone, nu: 10, nv: 8 });
}

function backParts(g: Geo, L: Look, anchor: string, y: number, z: number, W: number, S: number) {
  const rig = g.rig!, a = rig.at(anchor);
  switch (L.back) {
    case 'cape': g.sheet(10, 9, (u, v) => { const k = 1 - v, w = lerp(W * 1.5, W * 1.02, v), x = (u - 0.5) * 2; return [a[0] + x * w, a[1] + y - k * 0.72 * S - (k > 0.98 ? Math.abs(Math.sin(u * 14)) * 0.03 : 0), a[2] + z - 0.03 - k * 0.12 + (1 - k) * 0.06 * x * x + Math.sin(x * 5) * 0.022 * k]; }, { t: 7, b: (_p, _u, v) => { const k = (1 - v) * 3; return k < 1 ? [['cape1', 1 - k * 0.5], ['cape2', k * 0.5]] : k < 2 ? [['cape2', 1.5 - k * 0.5], ['cape3', k * 0.5 - 0.5]] : [['cape3', 1]]; } }); break;
    case 'bat': case 'feather': case 'insect': case 'leafwing': both((s, SS) => {
      const w1 = rig.at(`wing${SS}1`), sz = S * (L.back === 'insect' ? 0.8 : 1);
      const bind: Bind = (p) => { const d = Math.abs(p[0] - w1[0]) / (0.42 * sz); return d < 0.8 ? [[`wing${SS}1`, 1]] : d < 1.2 ? [[`wing${SS}1`, 0.5], [`wing${SS}2`, 0.5]] : [[`wing${SS}2`, 1]]; };
      if (L.back === 'bat') { const rib: V3[] = [w1, add(w1, [s * 0.24 * sz, 0.32 * sz, -0.05]), add(w1, [s * 0.56 * sz, 0.3 * sz, -0.1]), add(w1, [s * 0.98 * sz, -0.06 * sz, -0.14])]; g.tube(rib, [0.04 * sz, 0.032 * sz, 0.024 * sz, 0.004], { t: 3, b: bind, nu: 6 }); g.sheet(16, 5, (u, v) => { const X = u * 0.96, top = X < 0.26 ? lerp(0, 0.31, X / 0.26) : X < 0.56 ? 0.31 : lerp(0.31, -0.06, (X - 0.56) / 0.42), bot = -0.36 + X * 0.22 + Math.abs(Math.sin(u * Math.PI * 3)) * 0.13; return add(w1, [s * X * sz, lerp(Math.min(bot, top), top, v) * sz, -0.05 - X * 0.09]); }, { t: 7, b: bind }); }
      else if (L.back === 'insect') { for (const [ang, len, k] of [[0.55, 0.85, 1], [-0.25, 0.6, 0.8]]) g.sheet(8, 6, (u, v) => { const l = u * len, w = Math.sin(u ** 0.7 * Math.PI) * 0.17 * k * (v * 2 - 1); return add(w1, [s * (Math.cos(ang) * l - Math.sin(ang) * w) * sz, (Math.sin(ang) * l + Math.cos(ang) * w) * sz, -0.06 - u * 0.1]); }, { t: 7, b: bind }); }
      else for (let row = 0; row < 3; row++) for (let i = 0; i < 6 - row; i++) { const q = i / (5 - row || 1), bx = (0.06 + q * 0.5) * sz, by = (0.05 + Math.sin(q * 1.6) * 0.23) * sz, ang = lerp(-1.75, -0.35, q), len = lerp(0.36, 0.62, q) * (1 - row * 0.27) * sz, wd = (L.back === 'leafwing' ? 0.13 : 0.085) * sz; g.sheet(4, 5, (u, v) => { const w = Math.sin(clamp(v * 0.94 + 0.06) ** 0.6 * Math.PI) * wd * (u * 2 - 1); return add(w1, [s * (bx + Math.cos(ang) * v * len - Math.sin(ang) * w), by + Math.sin(ang) * v * len + Math.cos(ang) * w, -0.06 + row * 0.026 - v * 0.05]); }, { t: 7, b: bind, tint: 1 - row * 0.1, uv: [0, 1, 1, 0] }); }
    }); break;
    case 'quiver': g.lathe([a[0] - W * 0.25, a[1] + y - 0.36, a[2] + z - 0.12], [[0.001, 0], [0.07, 0.01], [0.08, 0.34], [0.07, 0.35]], { t: 3, b: anchor, rot: [0.1, 0, -0.35], nu: 9 }); for (let i = 0; i < 4; i++) g.tube([[a[0] + 0.02 + i * 0.026, a[1] + y - 0.06, a[2] + z - 0.12], [a[0] + 0.07 + i * 0.03, a[1] + y + 0.12, a[2] + z - 0.12]], [0.012, 0.022], { t: 6, b: anchor, nu: 5 }); break;
    case 'pack': g.box([a[0], a[1] + y - 0.2, a[2] + z - 0.15], [W * 0.95, 0.2, 0.14], { t: 3, b: anchor }); g.lathe([a[0] - 0.16, a[1] + y + 0.05, a[2] + z - 0.15], [[0.001, 0], [0.07, 0.01], [0.07, 0.31], [0.001, 0.32]], { t: 1, b: anchor, rot: [0, 0, -Math.PI / 2], nu: 9 }); break;
    case 'shell': g.ell([a[0], a[1] + y - 0.18, a[2] + z - 0.12], [W * 1.5, 0.34, 0.26], { t: 2, b: anchor }); break;
    case 'candles': for (let i = 0; i < 5; i++) { const x = (i - 2) * W * 0.42, h = 0.24 + (2 - Math.abs(i - 2)) * 0.1; g.lathe([a[0] + x, a[1] + y - 0.12, a[2] + z - 0.1], [[0.045, 0], [0.042, h], [0.001, h + 0.01]], { t: 0, b: anchor, nu: 8, tint: 1.15 }); g.tube([[a[0] + x, a[1] + y - 0.12 + h, a[2] + z - 0.1], [a[0] + x, a[1] + y - 0.04 + h, a[2] + z - 0.1], [a[0] + x, a[1] + y + 0.06 + h, a[2] + z - 0.1]], [0.014, 0.034, 0.002], { t: 6, b: anchor, nu: 6 }); } break;
    case 'spikes': for (let i = 0; i < 7; i++) { const k = i / 6; g.tube([[a[0], a[1] + y - k * 0.5, a[2] + z], [a[0], a[1] + y - k * 0.5 + 0.06, a[2] + z - 0.12], [a[0], a[1] + y - k * 0.5 + 0.16, a[2] + z - 0.24 + k * 0.05]], [0.06, 0.04, 0.002], { t: 6, b: anchor, nu: 6 }); } break;
  }
}

export interface Built { rig: Rig; geo: Geo; height: number; radius: number; style: string }

function springs(rig: Rig, L: Look, headR: number, chest: string, W: number, wingY: number, wingZ: number, tailRoot: string, tailZ: number, S: number) {
  rig.bone('jaw', 'head', 0, -headR * 0.05, headR * 0.3); rig.bone('flame', 'head', 0, headR * 1.7, 0);
  const chain = (n: string, par: string, off: V3, seg: V3, k: number, stiff: number, grav: number) => { const bs: string[] = []; for (let i = 1; i <= k; i++) { rig.bone(`${n}${i}`, i === 1 ? par : `${n}${i - 1}`, ...(i === 1 ? off : seg)); bs.push(`${n}${i}`); } rig.springs.push({ bones: bs, stiff, drag: 0.16, grav }); };
  if (L.hair === 'twin') both((s, SS) => chain(`hair${SS}`, 'head', [s * headR * 0.98, headR * 1.0, -headR * 0.15], [0, -headR * 0.62, 0], 3, 26, 5));
  if (L.hair === 'pony' || L.hair === 'braid' || L.hair === 'long') chain('hairB', 'head', [0, headR * 0.9, -headR], [0, -headR * 0.62, 0], 3, 26, 5);
  if (L.ears === 'rabbit' || L.hat === 'jester') both((s, SS) => chain(`ear${SS}`, 'head', [s * headR * 0.5, headR * 1.6, 0], [s * headR * 0.2, headR * 0.6, 0], 2, 60, 1));
  if (L.back === 'cape') chain('cape', chest, [0, wingY, wingZ - 0.03], [0, -0.23 * S, -0.03], 3, 16, 7);
  if (['bat', 'feather', 'insect', 'leafwing'].includes(L.back ?? '')) both((s, SS) => { rig.bone(`wing${SS}1`, chest, s * W * 0.35, wingY - 0.05, wingZ - 0.03); rig.bone(`wing${SS}2`, `wing${SS}1`, s * 0.42 * S, 0.08 * S, -0.04); });
  if (L.tail && L.tail !== 'none') chain('tail', tailRoot, [0, 0.02, -tailZ], [0, 0.0, -0.16 * S], 4, 38, 1.2);
}

function tailPart(g: Geo, L: Look, S: number) {
  const rig = g.rig!; if (!L.tail || L.tail === 'none') return; const p = rig.at('tail1'), q = (y: number, z: number): V3 => [p[0], p[1] + y * S, p[2] - z * S], bones = ['tail1', 'tail2', 'tail3', 'tail4'];
  const spec: Record<string, [V3[], number[], number]> = { wolf: [[q(0, 0), q(0.05, 0.2), q(0.1, 0.42), q(0.2, 0.66)], [0.06, 0.12, 0.13, 0.008], 4], cat: [[q(0, 0), q(0, 0.2), q(0.12, 0.42), q(0.34, 0.62)], [0.04, 0.036, 0.034, 0.024], 0], lizard: [[q(0, -0.05), q(-0.04, 0.22), q(-0.08, 0.5), q(-0.02, 0.86)], [0.17, 0.12, 0.07, 0.006], 0], demon: [[q(0, 0), q(-0.05, 0.22), q(0.05, 0.46), q(0.26, 0.64)], [0.035, 0.028, 0.022, 0.014], 0], stub: [[q(0, 0), q(0.05, 0.1), q(0.08, 0.2)], [0.06, 0.07, 0.01], 4], horse: [[q(0, 0), q(0.02, 0.18), q(-0.22, 0.34), q(-0.56, 0.38)], [0.05, 0.1, 0.12, 0.01], 4], fish: [[q(0, 0), q(-0.04, 0.24), q(-0.02, 0.5), q(0.04, 0.72)], [0.15, 0.1, 0.05, 0.03], 0] };
  const [pts, rad, t] = spec[L.tail] ?? spec.wolf; g.tube(pts, rad.map((x) => x * S), { t, bones, nu: 9 });
  const e = pts[pts.length - 1];
  if (L.tail === 'demon') g.sheet(4, 4, (u, v) => [e[0] + (u - 0.5) * 0.2 * (1 - v) * S, e[1] + (v * 0.2 - 0.03) * S, e[2] - v * 0.12 * S], { t: 0, b: 'tail4' });
  if (L.tail === 'fish') both((s) => g.sheet(4, 5, (u, v) => [e[0] + s * v * 0.26 * S, e[1] + (u - 0.5) * 0.06, e[2] - (u - 0.2) * 0.22 * S - v * 0.12 * S], { t: 7, b: 'tail4' }));
  if (L.tail === 'lizard') for (let i = 0; i < 7; i++) { const k = i / 7; g.tube([q(0.1 - k * 0.09, k * 0.75), q(0.24 - k * 0.12, 0.08 + k * 0.75)], [0.045 * S * (1 - k * 0.6), 0.002], { t: 6, b: bones[Math.min(3, Math.floor(k * 4))], nu: 5 }); }
}

function buildBiped(L: Look, r: Rng): Built {
  const rig = new Rig(), W = 0.19 * (L.wide ?? 1), leg = 0.36 * (L.leg ?? 1), tH = 0.36 * (L.torsoH ?? 1), HR = 0.29 * (L.head ?? 1), ar = 0.062 * (L.arm ?? 1), S = 1, aL = 0.3 * (0.7 + 0.3 * (L.arm ?? 1)) + (leg - 0.36) * 0.3;
  rig.bone('root', null, 0, 0, 0).bone('hips', 'root', 0, leg + 0.05, 0).bone('spine', 'hips', 0, tH * 0.2, 0).bone('chest', 'spine', 0, tH * 0.4, 0).bone('neck', 'chest', 0, tH * 0.38, 0).bone('head', 'neck', 0, 0.03, 0);
  both((s, X) => { rig.bone(`arm${X}`, 'chest', s * (W + ar * 0.55), tH * 0.24, 0).bone(`fore${X}`, `arm${X}`, s * 0.025, -aL * 0.5, 0).bone(`hand${X}`, `fore${X}`, s * 0.015, -aL * 0.5, 0); rig.bone(`leg${X}`, 'hips', s * W * 0.52, 0, 0).bone(`shin${X}`, `leg${X}`, 0, -leg * 0.46, 0).bone(`foot${X}`, `shin${X}`, 0, -leg * 0.46, 0); });
  rig.bone('wpn', 'handR', 0, -0.035, 0.02).bone('off', 'handL', 0, -0.02, 0.0);
  springs(rig, L, HR, 'chest', W, tH * 0.3, -W * 0.62, 'hips', W * 0.6, S);
  const g = new Geo(rig), hp = rig.at('hips'), cp = rig.at('chest'), hc = add(rig.at('head'), [0, HR * 0.86, 0]);
  const bodyBind: Bind = (p) => { const y = (p[1] - hp[1]) / tH; return y < 0.1 ? [['hips', 1]] : y < 0.35 ? [['hips', 0.5 - (y - 0.1) * 2], ['spine', 0.5 + (y - 0.1) * 2]] : y < 0.6 ? [['spine', 1 - (y - 0.35) * 4], ['chest', (y - 0.35) * 4]] : [['chest', 1]]; };
  const bt = L.torso === 'bare' ? 0 : L.torso === 'plate' ? 2 : L.torso === 'leather' ? 3 : L.torso === 'mail' ? 2 : 1, bulk = L.torso === 'plate' ? 1.12 : 1;
  g.lathe([0, hp[1], 0], [[W * 0.6, -0.09], [W * 0.98, -0.02], [W * 0.88, tH * 0.28], [W * 1.12 * bulk, tH * 0.68], [W * 0.92 * bulk, tH * 0.92], [W * 0.42, tH * 1.02]], { t: bt, b: bodyBind, sz: 0.78, ao: [0.72, 1.06], nu: 16 });
  g.lathe([0, hp[1] + tH * 0.17, 0], [[W * 0.98, 0], [W * 1.06, 0.015], [W * 1.05, 0.06], [W * 0.95, 0.075]], { t: 3, b: 'hips', sz: 0.8, nu: 16 }); g.box([0, hp[1] + tH * 0.17 + 0.037, W * 0.86], [0.046, 0.042, 0.018], { t: 2, b: 'hips' });
  if (L.torso === 'plate') { g.ell([0, cp[1] + 0.03, W * 0.42], [W * 0.92, tH * 0.32, W * 0.58], { t: 2, b: 'chest', e: 0.9, tint: 1.08 }); g.box([0, cp[1] + 0.05, W * 1.0], [0.035, 0.05, 0.012], { t: 6, b: 'chest' }); g.lathe([0, cp[1] + tH * 0.27, 0], [[W * 0.7, 0], [W * 0.66, 0.05], [W * 0.56, 0.07]], { t: 2, b: 'chest', sz: 0.85 }); }
  if (L.torso === 'tunic' || L.torso === 'mail') { g.lathe([0, cp[1] + tH * 0.22, 0], [[W * 1.02, -0.02], [W * 0.86, 0.045], [W * 0.5, 0.075]], { t: L.torso === 'mail' ? 1 : 7, b: 'chest', sz: 0.86 }); g.ell([0, cp[1] + tH * 0.17, W * 0.86], [0.036, 0.036, 0.018], { t: 6, b: 'chest', nu: 9, nv: 7 }); }
  // 다리와 신발
  const long = L.skirt === 'long';
  both((s, X) => {
    const a = rig.at(`leg${X}`), f = rig.at(`foot${X}`), lr = 0.075 * (0.6 + 0.4 * (L.wide ?? 1));
    if (!long) g.tube([add(a, [0, 0.03, 0]), rig.at(`shin${X}`), add(f, [0, 0.01, 0])], [lr * 1.12, lr * 0.9, lr * 0.78], { t: L.torso === 'plate' ? 2 : L.torso === 'bare' ? 0 : 3, bones: [`leg${X}`, `shin${X}`], ao: [1, 0.8] });
    g.ell([f[0], 0.052, f[2] + 0.035], [0.075, 0.056, 0.115], { t: L.torso === 'plate' ? 2 : L.torso === 'bare' ? 0 : 3, b: `foot${X}`, e: 0.8, nu: 12, nv: 8, tint: 0.92 });
    if (!long && L.torso !== 'bare') g.lathe([f[0], f[1] - 0.005, f[2]], [[0.07, 0], [0.086, 0.07], [0.094, 0.1], [0.08, 0.104]], { t: L.torso === 'plate' ? 2 : 3, b: `shin${X}`, nu: 10 });
    // 팔
    const A = rig.at(`arm${X}`), Fo = rig.at(`fore${X}`), H = rig.at(`hand${X}`), sl = L.torso === 'robe' ? 1.35 : 1;
    g.tube([add(A, [-s * 0.03, 0.02, 0]), add(A, [0, -aL * 0.22, 0]), Fo, H], [ar * 1.15, ar * 1.05, ar * 0.95 * sl, ar * (L.torso === 'robe' ? 1.65 : 0.82)], { t: L.torso === 'bare' ? 0 : L.torso === 'plate' ? 2 : L.torso === 'mail' ? 2 : 1, bones: [`arm${X}`, `fore${X}`] });
    if (L.torso === 'leather' || L.torso === 'plate' || L.torso === 'mail') g.lathe([H[0], H[1] + 0.005, H[2]], [[ar * 1.05, 0], [ar * 1.35, aL * 0.26], [ar * 1.45, aL * 0.32], [ar * 1.1, aL * 0.33]], { t: L.torso === 'plate' ? 2 : 3, b: `fore${X}`, nu: 10 });
    g.ell(add(H, [0, -0.035, 0.008]), [ar * 0.98, ar * 1.05, ar * 1.05], { t: L.torso === 'plate' ? 2 : 0, b: `hand${X}`, nu: 10, nv: 8 }); g.ell(add(H, [-s * ar * 0.5, -0.03, ar * 0.85]), [ar * 0.36, ar * 0.5, ar * 0.4], { t: L.torso === 'plate' ? 2 : 0, b: `hand${X}`, nu: 7, nv: 6 });
    const sh = add(A, [s * 0.012, 0.035, 0]);
    if (L.shoulders === 'plate') { g.ell(sh, [ar * 1.75, ar * 1.35, ar * 1.7], { t: 2, b: `arm${X}`, nu: 12 }); g.ell(add(sh, [s * 0.025, -0.045, 0]), [ar * 1.6, ar * 1.0, ar * 1.55], { t: 2, b: `arm${X}`, nu: 12, tint: 0.88 }); }
    if (L.shoulders === 'spike') { g.ell(sh, [ar * 1.7, ar * 1.3, ar * 1.6], { t: 2, b: `arm${X}` }); for (const z of [-0.5, 0.5]) g.tube([add(sh, [s * ar * 0.7, ar * 0.6, z * ar]), add(sh, [s * ar * 2, ar * 2.3, z * ar * 1.7])], [ar * 0.5, 0.003], { t: 3, b: `arm${X}`, nu: 7 }); }
    if (L.shoulders === 'fur') for (let i = 0; i < 9; i++) { const q = (i / 9) * TAU; g.tube([add(sh, [Math.cos(q) * ar * 0.5, 0.025, Math.sin(q) * ar * 0.6]), add(sh, [Math.cos(q) * ar * 1.7 + s * 0.02, -0.01, Math.sin(q) * ar * 1.7]), add(sh, [Math.cos(q) * ar * 2.1 + s * 0.02, -0.09, Math.sin(q) * ar * 2])], [ar * 0.7, ar * 0.72, 0.004], { t: 4, b: `arm${X}`, nu: 6 }); }
    if (L.shoulders === 'leaf') for (let i = 0; i < 4; i++) { const q = i * 0.9 - 1.35; g.sheet(4, 5, (u, v) => { const w = Math.sin(v ** 0.7 * Math.PI) * 0.06 * (u * 2 - 1); return add(sh, [s * (v * 0.19 * Math.cos(q) + 0.0), 0.05 - v * v * 0.09, v * 0.19 * Math.sin(q) + w]); }, { t: 7, b: `arm${X}`, tint: 1 - i * 0.05 }); }
  });
  if (L.skirt && L.skirt !== 'none') {
    const len = L.skirt === 'long' ? hp[1] - 0.045 : 0.2, fl = L.skirt === 'long' ? 1.75 : 1.5;
    const legBind: Bind = (p, _u, v) => { const k = (1 - v) * (L.skirt === 'long' ? 0.7 : 0.55), x = clamp(p[0] / (W * 1.2) * 0.5 + 0.5); return [['hips', 1 - k], ['legL', k * x], ['legR', k * (1 - x)]]; };
    if (L.skirt === 'tasset') for (let i = 0; i < 7; i++) { const a0 = (i / 7) * TAU; g.surf(5, 4, (u, v) => { const a = a0 + (u - 0.5) * 0.98, k = 1 - v, R = W * lerp(1.12, 1.55, k); return [Math.sin(a) * R, hp[1] + 0.07 - k * 0.2 - (Math.abs(u - 0.5) < 0.2 ? k * 0.025 : 0), Math.cos(a) * R * 0.84]; }, { t: i % 2 ? 2 : 1, b: legBind }); }
    else g.lathe([0, hp[1] + 0.06 - len, 0], [[W * fl, 0], [W * fl * 0.93, len * 0.25], [W * 1.24, len * 0.62], [W * 1.0, len]], { t: 1, b: legBind, sz: 0.88, nu: 20, deform: (p, u, v) => { const k = 1 + Math.sin(u * TAU * 7) * 0.055 * (1 - v); return [p[0] * k, p[1], p[2] * k]; } });
    if (L.skirt === 'long') g.sheet(4, 6, (u, v) => { const k = 1 - v; return [(u - 0.5) * W * lerp(0.65, 0.95, k), hp[1] + 0.05 - k * len * 0.86, W * 0.86 * lerp(1.0, fl * 1.06, k ** 1.3)]; }, { t: 7, b: legBind });
  }
  // 머리
  g.tube([add(rig.at('neck'), [0, -0.06, 0]), add(rig.at('head'), [0, 0.07, 0])], [0.07, 0.068], { t: L.kind === 'skull' ? 0 : 0, b: 'neck', cap: false, nu: 9, tint: 0.82 });
  const df = L.kind === 'skull' ? (p: V3): V3 => { const y = (p[1] - hc[1]) / HR; const k = y < -0.15 ? 1 - (-0.15 - y) * 0.42 : 1; return [hc[0] + (p[0] - hc[0]) * k, p[1], hc[2] + (p[2] - hc[2]) * (y < -0.15 ? 1 - (-0.15 - y) * 0.15 : 1)]; }
    : L.kind === 'sack' ? (p: V3): V3 => { const y = (p[1] - hc[1]) / HR; return [hc[0] + (p[0] - hc[0]) * (1 + Math.sin(y * 9) * 0.035) * (y < -0.5 ? 0.86 : 1.02), p[1], hc[2] + (p[2] - hc[2])]; }
      : (p: V3): V3 => { const y = (p[1] - hc[1]) / HR, k = y < 0 ? 1 - 0.13 * y * y : 1; return [hc[0] + (p[0] - hc[0]) * k, p[1], hc[2] + (p[2] - hc[2]) * k]; };
  if (L.hat !== 'greathelm') g.ell(hc, [HR, HR * 0.96, HR * 0.95], { t: 'face', b: 'head', nu: 22, nv: 16, deform: df, ao: [0.95, 1.05] });
  headParts(g, L, hc, HR, r);
  backParts(g, L, 'chest', tH * 0.3, -W * 0.62, W, S); tailPart(g, L, S);
  if (L.weapon && L.weapon !== 'none') { weaponParts(g, L.weapon, L.weapon === 'bow' || L.weapon === 'crossbow' && false ? 'off' : 'wpn', L, 1.12); if (L.weapon === 'claw') weaponParts(g, 'claw', 'off', L, 1.12); }
  if (L.offhand === 'dagger' || L.offhand === 'book' || L.offhand === 'lantern' || L.offhand === 'claw') weaponParts(g, L.offhand, 'off', L, 1.05); else if (L.offhand && L.offhand !== 'none') shieldPart(g, L.offhand, 'off', 1.12);
  const w = L.weapon ?? 'none', style = ['great', 'axe', 'hammer', 'anchor', 'scythe'].includes(w) ? 'heavy' : ['spear', 'halberd', 'fork'].includes(w) ? 'thrust' : ['dagger', 'claw', 'none', 'sickle'].includes(w) ? 'dual' : w === 'bow' ? 'bow' : ['crossbow'].includes(w) ? 'gun' : ['staff', 'wand', 'book', 'lute', 'lantern', 'torch', 'bell', 'censer'].includes(w) ? 'cast' : 'slash';
  return { rig, geo: g, height: hc[1] + HR * 1.1, radius: W + 0.14, style };
}

function buildQuad(L: Look, r: Rng): Built {
  const rig = new Rig(), W = 0.2 * (L.wide ?? 1), leg = 0.42 * (L.leg ?? 1), len = 0.34 * (L.torsoH ?? 1), HR = 0.23 * (L.head ?? 1), y0 = leg + 0.06;
  rig.bone('root', null, 0, 0, 0).bone('hips', 'root', 0, y0, -len).bone('spine', 'hips', 0, 0.02, len * 0.8).bone('chest', 'spine', 0, 0.02, len * 0.95).bone('neck', 'chest', 0, 0.1, 0.12).bone('head', 'neck', 0, 0.16 * (L.leg ?? 1), 0.12);
  both((s, X) => { rig.bone(`arm${X}`, 'chest', s * W * 0.66, -0.04, 0.02).bone(`fore${X}`, `arm${X}`, 0, -(y0) * 0.45, 0).bone(`hand${X}`, `fore${X}`, 0, -(y0) * 0.45, 0); rig.bone(`leg${X}`, 'hips', s * W * 0.62, -0.02, 0).bone(`shin${X}`, `leg${X}`, 0, -y0 * 0.45, 0).bone(`foot${X}`, `shin${X}`, 0, -y0 * 0.42, 0); });
  springs(rig, L, HR, 'chest', W, 0.2, -0.02, 'hips', W * 0.75, 1);
  const g = new Geo(rig), hp = rig.at('hips'), cp = rig.at('chest'), hd = rig.at('head'), hc = add(hd, [0, 0.03, 0.05]);
  g.tube([add(hp, [0, 0.0, -W * 0.8]), add(hp, [0, 0.03, 0]), add(rig.at('spine'), [0, 0.02, 0]), add(cp, [0, 0.03, 0]), add(cp, [0, 0.02, W * 0.95])], [[W * 0.5, W * 0.5], [W * 0.98, W * 0.98], [W * 0.86, W * 0.9], [W * 1.12, W * 1.18], [W * 0.7, W * 0.72]], { t: 0, b: (p) => { const k = clamp((p[2] - hp[2]) / (cp[2] - hp[2])); return k < 0.5 ? [['hips', 1 - k * 2], ['spine', k * 2]] : [['spine', 2 - k * 2], ['chest', k * 2 - 1]]; }, nu: 14, sub: 3 });
  g.tube([add(cp, [0, 0.04, 0.06]), add(rig.at('neck'), [0, 0.06, 0.04]), add(hd, [0, 0, 0.02])], [W * 0.88, W * 0.7, HR * 0.72], { t: L.hair === 'mane' ? 4 : 0, bones: ['chest', 'neck'], nu: 12 });
  both((s, X) => { for (const [a, b2, c, k] of [[`arm${X}`, `fore${X}`, `hand${X}`, 1], [`leg${X}`, `shin${X}`, `foot${X}`, 1.12]] as const) { const A = rig.at(a), F = rig.at(c); g.tube([add(A, [0, 0.07, 0]), add(A, [s * 0.012, -y0 * 0.18, 0.01]), rig.at(b2), add(F, [0, 0.02, 0])], [W * 0.45 * k, W * 0.42 * k, W * 0.25, W * 0.21], { t: 0, bones: [a, b2], ao: [1, 0.85] }); if (L.kind === 'hoof') g.lathe([F[0], 0, F[2] + 0.01], [[0.062, 0], [0.05, 0.075], [0.001, 0.08]], { t: 3, b: c, nu: 9 }); else { g.ell([F[0], 0.042, F[2] + 0.04], [0.068, 0.046, 0.092], { t: 0, b: c, nu: 10, nv: 7 }); for (const x of [-0.035, 0, 0.035]) g.tube([[F[0] + x, 0.045, F[2] + 0.1], [F[0] + x, 0.012, F[2] + 0.165]], [0.017, 0.002], { t: 3, b: c, nu: 5, tint: [1.5, 1.4, 1.25] }); } } });
  g.ell(hc, [HR, HR * 0.92, HR * 0.95], { t: 'face', b: 'head', nu: 20, nv: 14 }); headParts(g, L, hc, HR, r); tailPart(g, L, 1.05);
  const ex = L.extras ?? [];
  if (ex.includes('saddle')) { g.surf(10, 8, (u, v) => { const a = (u - 0.5) * 3.7, z = lerp(-0.2, 0.2, v); return [Math.sin(a) * W * 1.18, hp[1] + 0.05 + Math.cos(a) * W * 1.16, (hp[2] + cp[2]) / 2 + z]; }, { t: 1, b: 'spine' }); g.ell([0, hp[1] + W * 1.22, (hp[2] + cp[2]) / 2], [W * 0.6, 0.05, 0.16], { t: 3, b: 'spine' }); }
  if (ex.includes('barding')) { g.ell(add(cp, [0, 0.04, 0.07]), [W * 1.26, W * 1.24, W * 0.95], { t: 2, b: 'chest', e: 0.85 }); both((s) => g.ell(add(hp, [s * W * 0.5, 0.05, 0]), [W * 0.72, W * 0.95, W * 1.05], { t: 2, b: 'hips', e: 0.85 })); g.ell(add(hc, [0, HR * 0.45, HR * 0.55]), [HR * 0.5, HR * 0.55, HR * 0.55], { t: 2, b: 'head' }); }
  if (ex.includes('ridge')) for (let i = 0; i < 9; i++) { const k = i / 8, z = lerp(hp[2] - 0.12, cp[2] + 0.16, k), h = 0.1 + Math.sin(k * Math.PI) * 0.15; g.tube([[0, hp[1] + W * 0.88, z], [0, hp[1] + W + h * 0.6, z - 0.03], [0, hp[1] + W + h, z - 0.1]], [0.055, 0.04, 0.002], { t: 6, b: k < 0.33 ? 'hips' : k < 0.66 ? 'spine' : 'chest', nu: 6 }); }
  if (ex.includes('moss')) for (let i = 0; i < 16; i++) { const k = r.next(), z = lerp(hp[2] - 0.1, cp[2] + 0.12, k), a = r.range(-1, 1); g.ell([Math.sin(a) * W * 0.95, hp[1] + 0.04 + Math.cos(a) * W * 0.98, z], [r.range(0.05, 0.1), 0.045, r.range(0.05, 0.1)], { t: 7, b: k < 0.33 ? 'hips' : k < 0.66 ? 'spine' : 'chest', nu: 7, nv: 5 }); }
  if (L.back) backParts(g, L, 'chest', 0.2, -0.02, W, 1.15);
  return { rig, geo: g, height: hc[1] + HR * 1.1, radius: W + 0.24, style: 'body' };
}

function buildCritter(L: Look, r: Rng): Built {
  const rig = new Rig(), H = 0.62 * (L.torsoH ?? 1), W = 0.3 * (L.wide ?? 1), k = L.kind ?? 'candle', legH = 0.1 * (L.leg ?? 1);
  rig.bone('root', null, 0, 0, 0).bone('hips', 'root', 0, legH, 0).bone('spine', 'hips', 0, H * 0.25, 0).bone('chest', 'spine', 0, H * 0.25, 0).bone('neck', 'chest', 0, 0, 0).bone('head', 'neck', 0, H * 0.1, 0);
  both((s, X) => { rig.bone(`arm${X}`, 'chest', s * W * 0.92, -H * 0.06, 0.02).bone(`fore${X}`, `arm${X}`, s * 0.04, -0.09, 0.01).bone(`hand${X}`, `fore${X}`, s * 0.01, -0.09, 0.02); rig.bone(`leg${X}`, 'hips', s * W * 0.45, 0.02, 0).bone(`shin${X}`, `leg${X}`, 0, -legH * 0.4, 0).bone(`foot${X}`, `shin${X}`, 0, -legH * 0.4, 0); });
  rig.bone('wpn', 'handR', 0, -0.03, 0.03).bone('off', 'handL', 0, -0.03, 0.03); const HR = W; springs(rig, L, HR, 'chest', W, H * 0.1, -W * 0.8, 'hips', W * 0.8, 0.9);
  const g = new Geo(rig), y0 = legH, bind: Bind = (p) => { const y = (p[1] - y0) / H; return y < 0.25 ? [['hips', 1 - y * 2], ['spine', y * 2]] : y < 0.55 ? [['spine', 1 - (y - 0.25) * 3], ['chest', (y - 0.25) * 3]] : y < 0.8 ? [['chest', 1 - (y - 0.55) * 4], ['head', (y - 0.55) * 4]] : [['head', 1]]; };
  const P: Record<string, [number, number][]> = {
    candle: [[0.001, 0], [W * 1.12, 0.01], [W * 1.05, H * 0.12], [W * 0.92, H * 0.4], [W * 0.9, H * 0.8], [W * 0.98, H * 0.95], [W * 0.8, H], [0.001, H * 0.93]],
    mushroom: [[0.001, 0], [W * 0.8, 0.01], [W * 0.92, H * 0.2], [W * 0.78, H * 0.5], [W * 0.7, H * 0.75], [0.001, H * 0.9]],
    root: [[0.001, -0.02], [W * 0.5, 0.0], [W * 0.95, H * 0.22], [W * 1.0, H * 0.5], [W * 0.72, H * 0.8], [W * 0.4, H * 0.96], [0.001, H]],
    drop: [[0.001, 0], [W * 1.05, 0.01], [W * 1.2, H * 0.22], [W * 1.05, H * 0.5], [W * 0.65, H * 0.8], [W * 0.2, H * 1.05], [0.001, H * 1.2]],
    barrel: [[0.001, 0], [W * 0.85, 0], [W * 1.05, H * 0.3], [W * 1.08, H * 0.5], [W * 1.02, H * 0.72], [W * 0.85, H], [0.001, H]],
    bell: [[0.001, 0.02], [W * 1.25, 0], [W * 1.12, H * 0.16], [W * 0.86, H * 0.5], [W * 0.72, H * 0.8], [W * 0.4, H * 0.98], [0.001, H]],
    ball: [[0.001, 0], [W * 0.75, H * 0.05], [W * 1.12, H * 0.32], [W * 1.12, H * 0.62], [W * 0.75, H * 0.92], [0.001, H]],
    loaf: [[0.001, 0], [W * 1.2, H * 0.04], [W * 1.3, H * 0.3], [W * 1.12, H * 0.66], [W * 0.6, H * 0.9], [0.001, H * 0.94]],
  };
  const prof = P[k] ?? P.ball; g.lathe([0, y0, 0], prof, { t: 'face', b: bind, nu: 24, sub: 3, ao: [0.78, 1.05] });
  both((s, X) => { const A = rig.at(`arm${X}`), F = rig.at(`foot${X}`); if (!(L.extras ?? []).includes('noarm')) { g.tube([add(A, [-s * 0.05, 0, 0]), rig.at(`fore${X}`), rig.at(`hand${X}`)], [0.045, 0.038, 0.034], { t: 0, bones: [`arm${X}`, `fore${X}`], nu: 8 }); g.ell(add(rig.at(`hand${X}`), [0, -0.02, 0.01]), [0.05, 0.05, 0.05], { t: 0, b: `hand${X}`, nu: 8, nv: 7 }); } if (!(L.extras ?? []).includes('noleg')) g.ell([F[0], 0.045, F[2] + 0.035], [0.075, 0.05, 0.1], { t: 3, b: `foot${X}`, nu: 10, nv: 7 }); });
  const top = y0 + H, HC: V3 = [0, top - HR * 0.95, 0], ex = L.extras ?? [];
  if (k === 'mushroom') { g.lathe([0, y0 + H * 0.62, 0], [[W * 0.7, 0.02], [W * 1.95, -0.06], [W * 2.05, 0.03], [W * 1.7, H * 0.32], [W * 0.95, H * 0.56], [0.001, H * 0.64]], { t: 7, b: 'head', nu: 22 }); }
  if (k === 'barrel') for (const y of [0.16, 0.8]) g.lathe([0, y0 + H * y, 0], [[W * 0.98, 0], [W * 1.1, 0.01], [W * 1.1, 0.05], [W * 0.98, 0.06]], { t: 2, b: y < 0.5 ? 'hips' : 'head', nu: 20 });
  if (k === 'candle') { g.lathe([0, y0, 0], [[W * 1.24, 0], [W * 1.32, 0.035], [W * 1.12, 0.07], [W * 1.02, 0.1]], { t: 2, b: 'hips' }); for (let i = 0; i < 9; i++) { const a = r.range(0, TAU), l = r.range(0.1, 0.32); g.tube([[Math.sin(a) * W * 0.95, top - 0.02, Math.cos(a) * W * 0.95], [Math.sin(a) * W * 0.99, top - l * 0.6, Math.cos(a) * W * 0.99], [Math.sin(a) * W * 0.98, top - l, Math.cos(a) * W * 0.98]], [0.03, 0.026, 0.04], { t: 0, b: 'head', nu: 6 }); } g.tube([[0, top - 0.05, 0], [0, top + 0.05, 0]], [0.018, 0.013], { t: 3, b: 'head', nu: 5, tint: 0.3 }); g.tube([[0, top + 0.03, 0], [0, top + 0.13, 0], [0, top + 0.36, 0]], [0.04, 0.1, 0.003], { t: 6, b: 'flame', nu: 8 }); }
  if (k === 'root') { for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU + 0.3; g.sheet(4, 6, (u, v) => { const w = Math.sin(v ** 0.75 * Math.PI) * 0.1 * (u * 2 - 1), l = v * 0.36; return [Math.sin(a) * l * 0.8 + Math.cos(a) * w, top - 0.05 + v * 0.44 - v * v * 0.26, Math.cos(a) * l * 0.8 - Math.sin(a) * w]; }, { t: 7, b: 'head', uv: [0, 1, 1, 0] }); } if (ex.includes('bloom')) for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU; g.ell([Math.sin(a) * 0.075, top + 0.13, Math.cos(a) * 0.075], [0.065, 0.035, 0.065], { t: 6, b: 'head', nu: 8, nv: 6 }); } if (ex.includes('bloom')) { g.tube([[0, top - 0.04, 0], [0, top + 0.13, 0]], [0.028, 0.022], { t: 7, b: 'head', nu: 6 }); g.ell([0, top + 0.155, 0], [0.045, 0.035, 0.045], { t: 0, b: 'head', nu: 8, nv: 6, tint: [1.5, 1.3, 0.6] }); } }
  if (k === 'bell') { g.surf(14, 6, (u, v) => { const a = u * Math.PI, q = v * TAU, R = 0.1 + 0.025 * Math.cos(q); return [Math.cos(a) * R, top + Math.sin(a) * R * 1.1 - 0.01, Math.sin(q) * 0.025]; }, { t: 2, b: 'head' }); g.ell([0, y0 - 0.02, 0], [0.09, 0.09, 0.09], { t: 2, b: 'hips', tint: 0.7 }); }
  if (ex.includes('spines')) for (let j = 0; j < 5; j++) for (let i = 0; i < 9; i++) { const a = (i / 9 + j * 0.055) * TAU, e = 0.12 + j * 0.27, fr = Math.cos(a); if (fr > 0.45 && e < 0.95) continue; const d: V3 = [Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)], c: V3 = [0, y0 + H * 0.42, 0]; g.tube([add(c, [d[0] * W * 0.95, d[1] * H * 0.5, d[2] * W * 0.95]), add(c, [d[0] * W * 1.6, d[1] * H * 0.88 + 0.05, d[2] * W * 1.6 - 0.05])], [0.055, 0.003], { t: 4, b: j > 1 ? 'head' : 'chest', nu: 6 }); }
  if (ex.includes('shell')) { g.surf(26, 10, (u, v) => { const a = u * 11, R = 0.32 * (1 - u * 0.88), q = v * TAU, w = R * 0.52; return [Math.sin(q) * w * 1.1, y0 + H * 0.62 + Math.sin(a) * (R * 0.72 + Math.cos(q) * w * 0.7), -W * 0.75 - Math.cos(a) * (R * 0.72 + Math.cos(q) * w * 0.7)]; }, { t: 7, b: 'chest' }); }
  if (ex.includes('stalk')) both((s) => { g.tube([[s * 0.12, top - 0.06, W * 0.4], [s * 0.16, top + 0.13, W * 0.55]], [0.035, 0.03], { t: 0, b: 'head', nu: 7 }); g.ell([s * 0.165, top + 0.17, W * 0.57], [0.07, 0.07, 0.07], { t: 6, b: 'head', nu: 9, nv: 7 }); });
  if (ex.includes('claws')) both((s, X) => { const h = rig.at(`hand${X}`); g.ell(add(h, [s * 0.07, 0.02, 0.09]), [0.11, 0.09, 0.16], { t: 2, b: `hand${X}`, nu: 10 }); for (const o of [-1, 1]) g.tube([add(h, [s * 0.07 + o * 0.05, 0.02, 0.2]), add(h, [s * 0.07 + o * 0.09, 0.03, 0.32]), add(h, [s * 0.07 + o * 0.02, 0.03, 0.42])], [0.06, 0.05, 0.004], { t: 2, b: `hand${X}`, nu: 7 }); });
  if (ex.includes('crown')) { const l2: Look = { ...L, hat: 'crown', hair: undefined, ears: undefined, horns: undefined, snout: undefined }; headParts(g, l2, [0, top - HR * 0.75, 0], HR * 0.85, r); } else headParts(g, L, HC, HR, r);
  if (L.weapon && L.weapon !== 'none') weaponParts(g, L.weapon, 'wpn', L, 0.85); if (L.offhand && ['shield', 'kite', 'tower'].includes(L.offhand)) shieldPart(g, L.offhand, 'off', 0.85);
  if (L.back) backParts(g, L, 'chest', H * 0.1, -W * 0.85, W * 0.8, 0.8); tailPart(g, L, 0.8);
  return { rig, geo: g, height: top + 0.12, radius: W + 0.08, style: L.weapon && L.weapon !== 'none' ? 'cast' : 'body' };
}

function buildFloater(L: Look, r: Rng): Built {
  const rig = new Rig(), W = 0.2 * (L.wide ?? 1), HR = 0.26 * (L.head ?? 1), H = 0.42 * (L.torsoH ?? 1), y0 = 0.72;
  rig.bone('root', null, 0, 0, 0).bone('hips', 'root', 0, y0, 0).bone('spine', 'hips', 0, 0.08, 0).bone('chest', 'spine', 0, 0.12, 0).bone('neck', 'chest', 0, 0.12, 0).bone('head', 'neck', 0, 0.02, 0);
  both((s, X) => { rig.bone(`arm${X}`, 'chest', s * (W + 0.03), 0.05, 0).bone(`fore${X}`, `arm${X}`, s * 0.05, -0.13, 0.02).bone(`hand${X}`, `fore${X}`, s * 0.03, -0.13, 0.05); });
  rig.bone('wpn', 'handR', 0, -0.02, 0.03).bone('off', 'handL', 0, -0.02, 0.02); springs(rig, L, HR, 'chest', W, 0.1, -W * 0.6, 'hips', W * 0.5, 1);
  rig.bone('robe1', 'hips', 0, 0, 0).bone('robe2', 'robe1', 0, -H * 0.4, -0.02).bone('robe3', 'robe2', 0, -H * 0.4, -0.05); rig.springs.push({ bones: ['robe1', 'robe2', 'robe3'], stiff: 14, drag: 0.14, grav: 3 });
  const g = new Geo(rig), hc = add(rig.at('head'), [0, HR * 0.85, 0]), cp = rig.at('chest'), wisp = L.kind === 'wisp' || L.kind === 'jelly';
  if (!wisp) {
    g.lathe([0, y0 - H, 0], [[W * 1.5, 0], [W * 1.62, H * 0.25], [W * 1.36, H * 0.62], [W * 1.02, H], [W * 1.1, H + 0.2], [W * 0.85, H + 0.29], [W * 0.4, H + 0.33]], { t: 1, b: (p) => { const y = (p[1] - (y0 - H)) / H; return y > 1.2 ? [['chest', 1]] : y > 0.95 ? [['hips', 0.5], ['chest', 0.5]] : y > 0.6 ? [['robe1', 1]] : y > 0.3 ? [['robe2', 1]] : [['robe3', 1]]; }, sz: 0.85, nu: 22, sub: 3, deform: (p, u, v) => { const k = 1 + Math.sin(u * TAU * 6) * 0.13 * clamp(1 - v * 1.5); return [p[0] * k, p[1] + (v < 0.05 ? Math.sin(u * TAU * 6) * 0.07 + Math.sin(u * TAU * 3 + 1) * 0.05 : 0), p[2] * k - clamp(1 - v * 1.4) * 0.12]; } });
    g.lathe([0, cp[1] + 0.05, 0], [[W * 1.2, -0.03], [W * 0.95, 0.05], [W * 0.5, 0.08]], { t: 7, b: 'chest', sz: 0.9 });
    both((s, X) => { g.tube([add(rig.at(`arm${X}`), [-s * 0.04, 0.02, 0]), rig.at(`fore${X}`), rig.at(`hand${X}`)], [0.075, 0.09, 0.125], { t: 1, bones: [`arm${X}`, `fore${X}`], cap: false }); g.ell(add(rig.at(`hand${X}`), [0, -0.03, 0.02]), [0.055, 0.06, 0.055], { t: 0, b: `hand${X}`, nu: 9, nv: 7 }); });
  } else {
    for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU, R = HR * 0.6; g.tube([[Math.sin(a) * R, hc[1] - HR * 0.6, Math.cos(a) * R], [Math.sin(a) * R * 1.15, hc[1] - HR * 1.4, Math.cos(a) * R * 1.15 - 0.03], [Math.sin(a) * R * 0.9, hc[1] - HR * 2.2, Math.cos(a) * R * 0.9 - 0.08], [Math.sin(a) * R * 1.05, hc[1] - HR * 2.9, Math.cos(a) * R - 0.14]], [0.05, 0.04, 0.03, 0.004], { t: i % 2 ? 7 : 0, b: (_p, _u, v) => (v < 0.2 ? [['head', 1]] : v < 0.5 ? [['robe1', 1]] : v < 0.8 ? [['robe2', 1]] : [['robe3', 1]]), nu: 6 }); }
  }
  const dome = L.kind === 'jelly';
  g.ell(hc, [HR * (dome ? 1.2 : 1), HR * 0.96, HR * (dome ? 1.2 : 0.96)], { t: 'face', b: 'head', nu: 22, nv: 16, deform: dome ? (p) => [p[0], p[1] < hc[1] - HR * 0.45 ? hc[1] - HR * 0.45 + (p[1] - hc[1] + HR * 0.45) * 0.3 : p[1], p[2]] : undefined }); headParts(g, L, hc, HR, r);
  if (L.weapon && L.weapon !== 'none') weaponParts(g, L.weapon, 'wpn', L, 1.05); if (L.offhand === 'book' || L.offhand === 'lantern' || L.offhand === 'dagger') weaponParts(g, L.offhand, 'off', L, 1); else if (L.offhand && L.offhand !== 'none') shieldPart(g, L.offhand, 'off', 1);
  backParts(g, L, 'chest', 0.12, -W * 0.7, W, 1); tailPart(g, L, 1);
  return { rig, geo: g, height: hc[1] + HR * 1.1, radius: W + 0.14, style: 'cast' };
}

export function buildCreature(L: Look, seed: string): Built {
  const r = new Rng(seed);
  return L.rig === 'quad' ? buildQuad(L, r) : L.rig === 'critter' ? buildCritter(L, r) : L.rig === 'floater' ? buildFloater(L, r) : buildBiped(L, r);
}
