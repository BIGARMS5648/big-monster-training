/* 모든 소리를 수식으로 만든다. 결과는 잘린 파형(Float32Array)이고, 재생은 audio.ts가 맡는다. */
export type Buf = Float32Array;
const PI2 = Math.PI * 2;
let seed = 1; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
const mk = (sr: number, s: number) => new Float32Array(Math.ceil(sr * s));
export const hz = (m: number) => 440 * 2 ** ((m - 69) / 12);

/** 상태 변수 필터. 매 표본마다 주파수를 바꿀 수 있다. */
function svf(sr: number) { let lo = 0, bd = 0; return (x: number, f: number, q: number, k: 'l' | 'b' | 'h') => { const g = 2 * Math.sin(Math.min(0.24, f / sr) * Math.PI), hi = x - lo - q * bd; bd += g * hi; lo += g * bd; return k === 'l' ? lo : k === 'b' ? bd : hi; }; }
function add(o: Buf, sr: number, at: number, dur: number, f: (t: number, u: number) => number) { const a = Math.floor(at * sr), n = Math.min(o.length - a, Math.floor(dur * sr)); for (let i = 0; i < n; i++) o[a + i] += f(i / sr, i / n); }
/** 걸러 낸 잡음 */
function noise(o: Buf, sr: number, at: number, dur: number, v: number, f0: number, f1: number, q: number, k: 'l' | 'b' | 'h', env: (u: number) => number) { const s = svf(sr); add(o, sr, at, dur, (_t, u) => s(rnd(), f0 * (f1 / f0) ** u, q, k) * v * env(u)); }
/** 음높이가 미끄러지는 소리 */
function tone(o: Buf, sr: number, at: number, dur: number, v: number, f0: number, f1: number, env: (u: number) => number, shape: (p: number) => number = (p) => Math.sin(p)) { let p = 0; add(o, sr, at, dur, (_t, u) => { p += (PI2 * f0 * (f1 / f0) ** u) / sr; return shape(p) * v * env(u); }); }
function bell(o: Buf, sr: number, at: number, dur: number, v: number, f: number, bright = 1) { for (const [r, a, d] of [[0.5, 0.35, 1], [1, 1, 0.9], [1.19, 0.4, 0.7], [1.5, 0.3, 0.6], [2, 0.5, 0.5], [2.74, 0.35 * bright, 0.35], [3.76, 0.22 * bright, 0.25], [5.4, 0.15 * bright, 0.15]]) tone(o, sr, at, dur * d, v * a * 0.4, f * r, f * r, (u) => Math.exp(-u * 5) * Math.min(1, u * 400)); }
const dec = (k: number) => (u: number) => Math.exp(-u * k), ad = (a: number, k: number) => (u: number) => (u < a ? u / a : Math.exp((-(u - a) / (1 - a)) * k)), bump = (u: number) => Math.sin(Math.PI * u) ** 1.4;
const sq = (p: number) => Math.tanh(Math.sin(p) * 4), saw = (p: number) => { let s = 0; for (let k = 1; k < 7; k++) s += Math.sin(p * k) / k; return s * 0.6; };
function pluck(o: Buf, sr: number, at: number, f: number, dur: number, v: number, bright: number, damp: number) {
  const N = sr / f, n = Math.floor(N), fr = N - n, d = new Float32Array(n + 2); let y = 0; for (let i = 0; i < n + 2; i++) { y += (rnd() - y) * bright; d[i] = y; } const pk = Math.max(1, Math.floor(n * 0.18)), c = d.slice(); for (let i = 0; i < n + 2; i++) d[i] = c[i] - c[(i + pk) % (n + 2)]; let p = 0, z = 0; const L = n + 1, g = 10 ** ((-3 / (dur * f)) * 1);
  add(o, sr, at, dur, (_t, u) => { const a = d[p], b = d[(p + 1) % L], x = a + (b - a) * (1 - fr); z += (x - z) * damp; d[p] = z * g; p = (p + 1) % L; return x * v * (u > 0.92 ? (1 - u) / 0.08 : 1); });
}
function finish(o: Buf, sr: number, peak: number, drive = 0) { let m = 0, dc = 0; for (let i = 0; i < o.length; i++) { dc += (o[i] - dc) * 0.0008; o[i] -= dc; if (drive) o[i] = Math.tanh(o[i] * drive); m = Math.max(m, Math.abs(o[i])); } const k = m ? peak / m : 0, f = Math.min(o.length, Math.floor(sr * 0.006)); for (let i = 0; i < o.length; i++) o[i] *= k; for (let i = 0; i < f; i++) o[o.length - 1 - i] *= i / f; return o; }

/* ── 효과음 ── */
type S = (o: Buf, sr: number) => void;
const chord = (o: Buf, sr: number, ms: number[], gap: number, dur: number, v: number) => ms.forEach((m, i) => bell(o, sr, i * gap, dur, v, hz(m)));
export const SFX: Record<string, [number, number, S, number?]> = {
  swing: [0.24, 0.5, (o, sr) => noise(o, sr, 0, 0.22, 1, 900, 3600, 0.7, 'b', bump)],
  swingH: [0.36, 0.65, (o, sr) => { noise(o, sr, 0, 0.34, 1, 420, 2100, 0.6, 'b', bump); noise(o, sr, 0.04, 0.26, 0.5, 180, 500, 0.8, 'b', bump); }],
  hit: [0.2, 0.75, (o, sr) => { tone(o, sr, 0, 0.13, 1, 260, 85, dec(5)); noise(o, sr, 0, 0.07, 0.9, 3000, 900, 0.9, 'b', dec(5)); noise(o, sr, 0.005, 0.12, 0.4, 900, 300, 0.8, 'b', dec(6)); }, 1.6],
  hitH: [0.36, 0.95, (o, sr) => { tone(o, sr, 0, 0.3, 1.2, 190, 48, dec(5)); noise(o, sr, 0, 0.1, 1.1, 2400, 500, 0.8, 'b', dec(5)); noise(o, sr, 0.01, 0.28, 0.5, 700, 160, 0.9, 'b', dec(5)); }, 2],
  crit: [0.4, 0.55, (o, sr) => { bell(o, sr, 0, 0.35, 0.8, 1760, 1.4); bell(o, sr, 0.03, 0.35, 0.5, 2637, 1.4); noise(o, sr, 0, 0.05, 0.7, 6000, 4000, 0.5, 'h', dec(4)); }],
  kill: [0.5, 0.8, (o, sr) => { tone(o, sr, 0, 0.35, 1, 170, 45, dec(4)); noise(o, sr, 0, 0.35, 0.8, 1600, 220, 0.6, 'b', dec(4)); for (let i = 0; i < 6; i++) tone(o, sr, 0.06 + i * 0.035, 0.08, 0.25, 700 + i * 160, 1100 + i * 190, bump); }, 1.4],
  cast: [0.6, 0.55, (o, sr) => { noise(o, sr, 0, 0.5, 0.6, 500, 4200, 0.4, 'b', ad(0.6, 3)); for (let i = 0; i < 5; i++) bell(o, sr, i * 0.05, 0.4, 0.3, hz(74 + [0, 3, 7, 10, 14][i])); }],
  zap: [0.42, 0.65, (o, sr) => { let g = 1; const s = svf(sr); add(o, sr, 0, 0.36, (t, u) => { if (Math.random() < 0.012) g = 0.3 + Math.random(); return s(rnd() * 0.7 + sq(PI2 * (900 - 700 * u) * t) * 0.5, 2600 - 1500 * u, 0.5, 'b') * g * Math.exp(-u * 3.4); }); }],
  bow: [0.34, 0.6, (o, sr) => { pluck(o, sr, 0, 196, 0.3, 1, 0.6, 0.7); noise(o, sr, 0.02, 0.24, 0.7, 2600, 900, 0.5, 'b', bump); }],
  gun: [0.5, 0.75, (o, sr) => { noise(o, sr, 0, 0.12, 1.2, 3600, 500, 0.6, 'b', dec(5)); tone(o, sr, 0, 0.2, 1, 210, 55, dec(5)); noise(o, sr, 0.03, 0.4, 0.3, 900, 240, 0.6, 'b', dec(4)); }, 1.8],
  magic: [0.4, 0.5, (o, sr) => { tone(o, sr, 0, 0.3, 0.7, 420, 1050, bump); bell(o, sr, 0.02, 0.32, 0.5, hz(83), 0.6); noise(o, sr, 0, 0.3, 0.3, 1400, 4200, 0.4, 'b', bump); }],
  beam: [1.1, 0.6, (o, sr) => { const s = svf(sr); add(o, sr, 0, 1.05, (t, u) => s(saw(PI2 * 110 * t) + saw(PI2 * 110.9 * t) + saw(PI2 * 220.7 * t) * 0.6 + rnd() * 0.25, 500 + 2300 * bump(u), 0.35, 'b') * (u < 0.08 ? u / 0.08 : u > 0.75 ? (1 - u) / 0.25 : 1)); }],
  boom: [0.9, 1, (o, sr) => { tone(o, sr, 0, 0.7, 1.3, 120, 32, dec(4)); noise(o, sr, 0, 0.7, 0.9, 1400, 110, 0.6, 'l', dec(4)); noise(o, sr, 0, 0.09, 0.8, 3500, 1200, 0.7, 'b', dec(4)); for (let i = 0; i < 7; i++) noise(o, sr, 0.15 + i * 0.07 + Math.random() * 0.03, 0.05, 0.25, 1500, 700, 0.5, 'b', dec(4)); }, 1.8],
  pop: [0.24, 0.6, (o, sr) => { tone(o, sr, 0, 0.16, 0.9, 320, 90, dec(5)); noise(o, sr, 0, 0.14, 0.7, 2200, 500, 0.6, 'b', dec(5)); }, 1.3],
  dash: [0.42, 0.6, (o, sr) => { noise(o, sr, 0, 0.4, 1, 700, 3800, 0.45, 'b', ad(0.25, 4)); tone(o, sr, 0, 0.2, 0.3, 200, 520, bump); }],
  jump: [0.26, 0.45, (o, sr) => { tone(o, sr, 0, 0.2, 0.6, 220, 520, bump); noise(o, sr, 0, 0.2, 0.5, 500, 1700, 0.6, 'b', bump); }],
  stomp: [0.7, 1, (o, sr) => { tone(o, sr, 0, 0.55, 1.3, 95, 30, dec(4)); noise(o, sr, 0, 0.4, 0.8, 700, 90, 0.7, 'l', dec(5)); }, 1.8],
  storm: [1.3, 0.5, (o, sr) => { const s = svf(sr); add(o, sr, 0, 1.25, (t, u) => s(rnd(), 700 + 500 * Math.sin(t * 9), 0.35, 'b') * bump(u)); }],
  heal: [1.2, 0.5, (o, sr) => { [74, 78, 81, 86, 90].forEach((m, i) => { bell(o, sr, i * 0.075, 0.9, 0.5, hz(m), 0.4); }); noise(o, sr, 0, 0.8, 0.12, 3000, 8000, 0.6, 'b', bump); }],
  shield: [0.9, 0.55, (o, sr) => { bell(o, sr, 0, 0.8, 0.8, 392, 1.2); bell(o, sr, 0.02, 0.8, 0.5, 588, 1); noise(o, sr, 0, 0.3, 0.3, 800, 3200, 0.5, 'b', bump); }],
  rally: [0.9, 0.6, (o, sr) => { [57, 64, 69].forEach((m, i) => { const f = hz(m), s = svf(sr); add(o, sr, i * 0.09, 0.75 - i * 0.09, (t, u) => s(saw(PI2 * f * t), 700 + 1600 * bump(Math.min(1, u * 1.6)), 0.7, 'l') * 0.6 * Math.min(1, u * 12) * (1 - u)); }); }],
  roar: [1.5, 0.95, (o, sr) => { const s = svf(sr), s2 = svf(sr); let p = 0; add(o, sr, 0, 1.4, (t, u) => { p += (PI2 * (78 + 40 * bump(u) + 9 * Math.sin(t * 37) + rnd() * 14)) / sr; const x = saw(p) + rnd() * 0.55; return (s(x, 420 + 700 * bump(u), 0.35, 'b') + s2(x, 1300 + 500 * bump(u), 0.4, 'b') * 0.5) * Math.min(1, u * 9) * (1 - u) ** 0.7; }); }, 2.4],
  spawn: [0.5, 0.4, (o, sr) => { tone(o, sr, 0, 0.35, 0.7, 130, 420, bump); noise(o, sr, 0, 0.4, 0.5, 400, 1600, 0.5, 'b', bump); }],
  tag: [0.55, 0.7, (o, sr) => { noise(o, sr, 0, 0.26, 0.8, 600, 4200, 0.4, 'b', bump); bell(o, sr, 0.1, 0.4, 0.6, hz(81)); bell(o, sr, 0.16, 0.38, 0.6, hz(88)); tone(o, sr, 0.2, 0.2, 0.8, 150, 55, dec(5)); }],
  gate: [1.5, 0.7, (o, sr) => { for (let i = 0; i < 16; i++) tone(o, sr, i * 0.07 + Math.random() * 0.04, 0.12, 0.35, 240 + Math.random() * 260, 560 + Math.random() * 300, bump); noise(o, sr, 0, 1.2, 0.5, 260, 700, 0.6, 'b', bump); bell(o, sr, 0.5, 1, 0.5, hz(74)); bell(o, sr, 0.65, 0.85, 0.5, hz(81)); }],
  break: [1.1, 0.95, (o, sr) => { for (let i = 0; i < 12; i++) bell(o, sr, Math.random() * 0.2, 0.3 + Math.random() * 0.4, 0.4, 1200 + Math.random() * 2600, 1.4); tone(o, sr, 0, 0.6, 1.2, 150, 38, dec(4)); noise(o, sr, 0, 0.35, 0.7, 5000, 900, 0.5, 'b', dec(4)); }, 1.3],
  win: [2.4, 0.7, (o, sr) => { chord(o, sr, [67, 71, 74, 79], 0.11, 1.9, 0.8); [55, 62, 67].forEach((m) => { const s = svf(sr), f = hz(m); add(o, sr, 0.42, 1.7, (t, u) => s(saw(PI2 * f * t), 1500 * (1 - u) + 350, 0.7, 'l') * 0.42 * Math.min(1, u * 14) * (1 - u)); }); }],
  lose: [2, 0.6, (o, sr) => { [62, 58, 55, 50].forEach((m, i) => bell(o, sr, i * 0.28, 1.1, 0.7, hz(m), 0.3)); }],
  tap: [0.09, 0.4, (o, sr) => { tone(o, sr, 0, 0.06, 0.8, 900, 520, dec(5)); noise(o, sr, 0, 0.02, 0.5, 3500, 2500, 0.5, 'b', dec(3)); }],
  seal: [0.32, 0.75, (o, sr) => { tone(o, sr, 0, 0.2, 1, 180, 62, dec(5)); noise(o, sr, 0, 0.14, 0.6, 900, 260, 0.7, 'b', dec(4)); noise(o, sr, 0.09, 0.14, 0.3, 2200, 1200, 0.5, 'b', bump); }, 1.3],
  no: [0.2, 0.45, (o, sr) => { tone(o, sr, 0, 0.09, 0.7, 210, 180, bump, sq); tone(o, sr, 0.1, 0.09, 0.7, 170, 140, bump, sq); }],
  reward: [1.3, 0.55, (o, sr) => chord(o, sr, [74, 79, 83, 86, 91], 0.06, 1, 0.7)], coin: [0.6, 0.5, (o, sr) => { for (let i = 0; i < 5; i++) bell(o, sr, i * 0.045 + Math.random() * 0.01, 0.25, 0.5, 2400 + Math.random() * 1500, 1.6); }],
  equip: [0.35, 0.55, (o, sr) => { bell(o, sr, 0, 0.25, 0.7, 880, 1.6); noise(o, sr, 0, 0.1, 0.8, 2600, 1300, 0.4, 'b', dec(4)); bell(o, sr, 0.08, 0.22, 0.5, 1320, 1.4); }],
  enhOk: [1.6, 0.75, (o, sr) => { tone(o, sr, 0, 0.18, 1, 200, 80, dec(5)); bell(o, sr, 0, 0.5, 0.7, 1200, 1.6); chord2(o, sr, 0.18, [69, 73, 76, 81, 85]); noise(o, sr, 0.15, 0.8, 0.14, 2500, 8000, 0.5, 'b', bump); }],
  enhNo: [0.8, 0.6, (o, sr) => { noise(o, sr, 0, 0.7, 0.8, 4200, 500, 0.5, 'b', dec(3)); tone(o, sr, 0.05, 0.5, 0.5, 260, 90, dec(3)); }],
  drip: [0.3, 0.4, (o, sr) => tone(o, sr, 0, 0.12, 0.8, 480, 1150, bump)], crack: [0.32, 0.8, (o, sr) => { for (let i = 0; i < 9; i++) noise(o, sr, Math.random() * 0.2, 0.02 + Math.random() * 0.03, 0.9, 1500 + Math.random() * 2600, 900, 0.5, 'b', dec(4)); tone(o, sr, 0, 0.1, 0.6, 210, 90, dec(5)); }, 1.4],
  sealBreak: [1.1, 0.95, (o, sr) => { for (let i = 0; i < 16; i++) noise(o, sr, Math.random() * 0.24, 0.03 + Math.random() * 0.04, 0.8, 1300 + Math.random() * 3200, 700, 0.5, 'b', dec(4)); tone(o, sr, 0, 0.6, 1.2, 160, 40, dec(4)); noise(o, sr, 0.04, 0.9, 0.35, 700, 7000, 0.5, 'b', ad(0.3, 3)); }, 1.4],
  star4: [1.7, 0.7, (o, sr) => chord(o, sr, [69, 73, 76, 81], 0.08, 1.4, 0.8)], star5: [2.3, 0.8, (o, sr) => { chord(o, sr, [67, 71, 74, 79, 83, 86], 0.075, 1.8, 0.8); swell(o, sr, [55, 62, 67, 71], 0.1, 2); }], star6: [3.4, 0.95, (o, sr) => { chord(o, sr, [62, 69, 74, 78, 81, 86, 90, 93], 0.085, 2.6, 0.8); swell(o, sr, [50, 57, 62, 66, 69], 0.05, 3.2); tone(o, sr, 0, 0.9, 0.9, 110, 34, dec(3)); }],
  pen: [0.05, 0.25, (o, sr) => noise(o, sr, 0, 0.045, 1, 3200, 2200, 0.5, 'b', bump)],
  fanfare: [2.6, 0.65, (o, sr) => { ([[0, 67, 0.16], [0.17, 67, 0.16], [0.34, 67, 0.16], [0.51, 74, 0.5], [1.02, 71, 0.24], [1.27, 74, 0.24], [1.52, 79, 1]] as const).forEach(([t, m, d]) => { for (const [k, v] of [[0, 0.7], [-12, 0.35], [-5, 0.3]]) { const f = hz(m + k), s = svf(sr); add(o, sr, t, d, (x, u) => s(saw(PI2 * f * x), 900 + 2200 * Math.min(1, u * 5) * (1 - u * 0.5), 0.6, 'l') * v * Math.min(1, x * 70) * Math.min(1, (d - x) * 22)); } }); }],
};
function chord2(o: Buf, sr: number, at: number, ms: number[]) { ms.forEach((m, i) => bell(o, sr, at + i * 0.055, 1.1, 0.7, hz(m))); }
function swell(o: Buf, sr: number, ms: number[], at: number, dur: number) { for (const m of ms) for (const dt of [0.997, 1.003]) { const f = hz(m) * dt, s = svf(sr); add(o, sr, at, dur, (t, u) => s(saw(PI2 * f * t), 500 + 1400 * bump(Math.min(1, u * 1.5)), 0.8, 'l') * 0.22 * Math.min(1, u * 5) * (1 - u)); } }
export function sfx(name: string, sr: number, v = 0) { const d = SFX[name]; if (!d) return null; seed = 1 + v * 7919 + name.length * 131; const o = mk(sr, d[0]); d[2](o, sr); return finish(o, sr, d[1], d[3]); }

/* ── 악기: 음 하나를 길게 만들어 두고 음높이를 조금씩 바꿔 쓴다 ── */
export type Inst = 'lute' | 'harp' | 'flute' | 'fiddle' | 'reed' | 'brass' | 'organ' | 'choir' | 'gurdy' | 'bell' | 'bass';
/** 한 음 주기로 이어지는 배음 악기 */
function held(o: Buf, sr: number, f: number, parts: [number, number][], O: { a: number; vib: number; vr?: number; noise?: number; nf?: number; form?: [number, number, number][]; voices?: number[] }) {
  const vs = O.voices ?? [0], F = O.form?.map(([a, q, g]) => [svf(sr), a, q, g] as const), nb = svf(sr); const ph = vs.map(() => Math.abs(rnd()) * 6), P = parts.filter(([k]) => f * k < sr * 0.42);
  for (let i = 0; i < o.length; i++) { const t = i / sr, vb = 1 + O.vib * Math.min(1, Math.max(0, (t - 0.25) * 2)) * Math.sin(PI2 * (O.vr ?? 5.2) * t); let x = 0; for (let v = 0; v < vs.length; v++) { ph[v] += (PI2 * f * vb * 2 ** (vs[v] / 1200)) / sr; for (const [k, a] of P) x += Math.sin(ph[v] * k) * a; } if (F) { let y = 0; for (const [s, a, q, g] of F) y += s(x, a, q, 'b') * g; x = y; } if (O.noise) x += nb(rnd(), O.nf ?? f * 2, 0.3, 'b') * O.noise * (1 + 3 * Math.exp(-t * 26)); o[i] = x * Math.min(1, t / O.a); }
}
const saws = (n: number, p = 1) => Array.from({ length: n }, (_, i) => [i + 1, 1 / (i + 1) ** p] as [number, number]);
export const RANGE: Record<Inst, number[]> = { lute: [43, 50, 57, 64, 71, 78, 85], harp: [48, 55, 62, 69, 76, 83, 90], flute: [62, 68, 74, 80, 86], fiddle: [48, 55, 62, 68, 74, 80], reed: [55, 61, 67, 73, 79], brass: [41, 48, 55, 62, 68, 74], organ: [36, 43, 50, 57, 64, 71, 78], choir: [48, 54, 60, 66, 72, 78], gurdy: [38, 45, 52], bell: [60, 67, 74, 81, 88], bass: [28, 34, 40, 46, 52] };
export function note(inst: Inst, m: number, sr: number) {
  seed = 77 + m * 31; const f = hz(m); let o: Buf; switch (inst) {
    case 'lute': o = mk(sr, 2.2); pluck(o, sr, 0, f, 2.2, 1, 0.62, 0.72); pluck(o, sr, 0.004, f * 2.003, 1.4, 0.3, 0.7, 0.8); break;
    case 'harp': o = mk(sr, 3.2); pluck(o, sr, 0, f, 3.2, 1, 0.34, 0.62); tone(o, sr, 0, 1.6, 0.12, f, f, dec(4)); break;
    case 'bass': o = mk(sr, 1.8); pluck(o, sr, 0, f, 1.8, 1, 0.3, 0.45); tone(o, sr, 0, 0.9, 0.35, f, f, dec(4)); break;
    case 'bell': o = mk(sr, 3); bell(o, sr, 0, 3, 1, f, 0.6); break;
    case 'flute': o = mk(sr, 4); held(o, sr, f, [[1, 1], [2, 0.2], [3, 0.14], [4, 0.03], [5, 0.03]], { a: 0.045, vib: 0.0045, noise: 0.1, nf: f * 2.6 }); break;
    case 'fiddle': o = mk(sr, 4); held(o, sr, f, saws(16, 0.95), { a: 0.07, vib: 0.0042, vr: 5.6, noise: 0.05, nf: 2600, form: [[460, 0.5, 0.8], [1100, 0.5, 0.6], [2700, 0.45, 0.45]] }); break;
    case 'reed': o = mk(sr, 3); held(o, sr, f, saws(18, 0.6), { a: 0.025, vib: 0.0025, form: [[900, 0.4, 0.7], [1700, 0.35, 0.7], [3000, 0.4, 0.35]] }); break;
    case 'brass': { o = mk(sr, 3); held(o, sr, f, saws(14, 0.9), { a: 0.05, vib: 0.0018, voices: [-4, 5] }); const s = svf(sr); for (let i = 0; i < o.length; i++) { const t = i / sr; o[i] = s(o[i], 420 + 1700 * Math.min(1, t * 9) * (0.6 + 0.4 * Math.exp(-t * 2)), 0.8, 'l'); } break; }
    case 'organ': o = mk(sr, 4); held(o, sr, f, [[0.5, 0.5], [1, 1], [2, 0.7], [3, 0.35], [4, 0.45], [6, 0.18], [8, 0.2]], { a: 0.03, vib: 0, voices: [-2, 3], noise: 0.02, nf: 3000 }); break;
    case 'choir': o = mk(sr, 4.6); held(o, sr, f, saws(20, 0.8), { a: 0.32, vib: 0.005, vr: 4.7, voices: [-13, -5, 4, 12], noise: 0.03, nf: 2600, form: [[680, 0.28, 0.9], [1120, 0.25, 0.6], [2700, 0.25, 0.22]] }); break;
    default: o = mk(sr, 4.6); held(o, sr, f, saws(22, 0.75), { a: 0.22, vib: 0, voices: [-5, 0, 702], form: [[520, 0.5, 0.8], [1450, 0.4, 0.5], [3100, 0.4, 0.28]] });
  } return finish(o, sr, 0.8);
}
export type Drum = 'D' | 'd' | 't' | 'j' | 'k' | 'g';
/** D 큰북, d 작은북, t 테두리, j 방울, k 망치, g 징 */
export function drum(k: Drum, sr: number) {
  seed = 5 + k.charCodeAt(0); let o: Buf; if (k === 'D') { o = mk(sr, 0.7); tone(o, sr, 0, 0.6, 1, 105, 50, dec(5)); noise(o, sr, 0, 0.06, 0.5, 1200, 400, 0.7, 'b', dec(4)); } else if (k === 'd') { o = mk(sr, 0.35); tone(o, sr, 0, 0.26, 0.9, 185, 120, dec(5)); noise(o, sr, 0, 0.16, 0.4, 1800, 900, 0.6, 'b', dec(5)); } else if (k === 't') { o = mk(sr, 0.12); noise(o, sr, 0, 0.07, 1, 2600, 1800, 0.35, 'b', dec(5)); tone(o, sr, 0, 0.04, 0.4, 700, 420, dec(5)); } else if (k === 'j') { o = mk(sr, 0.26); for (const f of [6200, 7400, 8900]) noise(o, sr, 0, 0.24, 0.6, f, f, 0.08, 'b', dec(5)); } else if (k === 'k') { o = mk(sr, 0.9); bell(o, sr, 0, 0.8, 1, 830, 2); bell(o, sr, 0, 0.5, 0.6, 1370, 2); noise(o, sr, 0, 0.03, 1, 4000, 2000, 0.4, 'b', dec(4)); } else { o = mk(sr, 3.4); for (const f of [92, 141, 187, 263, 331, 420, 566, 712]) tone(o, sr, 0, 3.2, 0.4, f, f * 0.995, ad(0.02, 4)); noise(o, sr, 0, 2, 0.35, 3000, 900, 0.5, 'b', ad(0.03, 4)); } return finish(o, sr, 0.85);
}
