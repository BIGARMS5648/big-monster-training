import type { Drum, Inst } from './synth';

/* 지역마다 새로 지은 선율. 음계 위의 도수로 적는다: 5.2는 다섯째 음을 8분음표 두 개 길이로, 1'은 한 옥타브 위, 7,는 아래, -는 쉼. */
const MODE: Record<string, number[]> = { ionian: [0, 2, 4, 5, 7, 9, 11], dorian: [0, 2, 3, 5, 7, 9, 10], mixo: [0, 2, 4, 5, 7, 9, 10], aeolian: [0, 2, 3, 5, 7, 8, 10], phryg: [0, 1, 3, 5, 7, 8, 10], harm: [0, 2, 3, 5, 7, 8, 11], lydian: [0, 2, 4, 6, 7, 9, 11] };
type Role = 'mel' | 'mel2' | 'arp' | 'pad' | 'drone' | 'bass' | 'ost';
export interface Track { key: number; mode: string; unit: number; bar: number; sec: Record<string, { ch: string; mel: string }>; form: string; /** 역할: [악기, 세기, 옥타브, 몇째 부분부터, 좌우] */ parts: Partial<Record<Role, [Inst, number, number, number, number]>>; drum?: [string, number, number]; gain?: number }
export const TRACKS: Record<string, Track> = {
  lobby: { key: 67, mode: 'ionian', unit: 0.29, bar: 6, form: 'AABCAB', parts: { mel: ['flute', 0.42, 0, 1, 0.15], mel2: ['lute', 0.34, 0, 0, -0.2], arp: ['harp', 0.26, -1, 0, -0.35], bass: ['bass', 0.34, -2, 1, 0], pad: ['fiddle', 0.1, -1, 2, 0.35] }, drum: ['D..t.t', 0.2, 3], sec: {
    A: { ch: '1 1 4 1 6 4 5 1', mel: '3.2 5.1 5.2 6.1 | 5.3 3.3 | 4.2 6.1 1\'.2 6.1 | 5.6 | 6.2 1\'.1 1\'.2 2\'.1 | 1\'.2 6.1 4.3 | 5.2 4.1 3.2 2.1 | 1.6' },
    B: { ch: '6 3 4 1 4 1 2 5', mel: '1\'.3 7.1 6.2 | 5.3 3.3 | 6.2 5.1 4.2 6.1 | 5.6 | 4.2 6.1 1\'.2 2\'.1 | 3\'.3 1\'.2 6.1 | 2\'.2 1\'.1 7.2 6.1 | 7.3 5.3' },
    C: { ch: '1 5 6 3 4 1 5 1', mel: '5.2 1\'.1 3\'.2 1\'.1 | 2\'.3 7.3 | 1\'.2 7.1 6.2 1\'.1 | 5.3 3.3 | 4.1 5.1 6.1 1\'.2 6.1 | 5.2 3.1 1.3 | 2.2 3.1 4.2 7,.1 | 1.6' } } },
  field: { key: 62, mode: 'mixo', unit: 0.235, bar: 8, form: 'AABBAB', parts: { mel: ['flute', 0.42, 1, 1, 0.15], mel2: ['fiddle', 0.26, 0, 0, -0.2], arp: ['lute', 0.3, 0, 0, -0.35], drone: ['gurdy', 0.13, -2, 0, 0.3], bass: ['bass', 0.36, -2, 1, 0] }, drum: ['D..td.t.', 0.34, 1], sec: {
    A: { ch: '1 7 4 1 1 7 5 1', mel: '1.1 2.1 3.2 5.2 3.1 2.1 | 7,.2 2.2 4.2 2.2 | 4.1 3.1 4.1 5.1 6.2 4.2 | 5.4 3.2 5.2 | 1\'.2 7.1 6.1 5.2 3.2 | 4.1 3.1 2.1 4.1 7,.2 2.2 | 1.1 2.1 3.1 4.1 5.2 2.2 | 1.6 5,.2' },
    B: { ch: '4 1 7 1 4 1 7 1', mel: '6.2 6.1 5.1 4.2 6.2 | 5.3 3.1 1.4 | 4.2 4.1 3.1 2.2 4.2 | 3.1 4.1 5.6 | 6.2 1\'.1 6.1 4.2 6.2 | 5.1 6.1 5.1 3.1 1.4 | 2.2 4.1 2.1 7,.2 2.2 | 1.8' } } },
  abbey: { key: 57, mode: 'aeolian', unit: 0.33, bar: 8, form: 'AABBA', parts: { mel: ['flute', 0.4, 1, 1, 0.1], mel2: ['choir', 0.2, 0, 2, -0.2], arp: ['harp', 0.27, 0, 0, -0.3], pad: ['choir', 0.13, 0, 0, 0.2], bass: ['bass', 0.36, -1, 0, 0] }, drum: ['D.....d.', 0.26, 2], sec: {
    A: { ch: '1 6 4 1 1 7 5 1', mel: '1.4 5.4 | 6.3 5.1 3.4 | 4.2 3.2 2.2 4.2 | 1.8 | 5.4 1\'.4 | 7.3 6.1 5.2 4.2 | 5.2 3.2 2.4 | 1.8' },
    B: { ch: '3 7 1 5 6 3 4 1', mel: '3.2 5.2 7.4 | 6.2 4.2 2.4 | 3.3 4.1 5.2 3.2 | 2.8 | 1.2 3.2 6.4 | 5.4 3.4 | 4.2 3.2 2.2 7,.2 | 1.8' } } },
  harbor: { gain: 0.92, key: 64, mode: 'dorian', unit: 0.205, bar: 6, form: 'AABBAABB', parts: { mel: ['fiddle', 0.34, 0, 0, 0.15], mel2: ['flute', 0.32, 1, 2, -0.2], arp: ['lute', 0.32, -1, 0, -0.35], drone: ['gurdy', 0.11, -2, 2, 0.3], bass: ['bass', 0.38, -2, 1, 0] }, drum: ['D.jd.j', 0.32, 1], sec: {
    A: { ch: '1 1 7 7 1 1 7 1', mel: '1.2 5.1 5.2 4.1 | 3.2 4.1 5.3 | 4.2 2.1 2.2 1.1 | 7,.2 1.1 2.3 | 1.2 5.1 5.2 6.1 | 7.2 5.1 1\'.3 | 7.2 5.1 4.2 2.1 | 1.6' },
    B: { ch: '3 3 7 7 4 1 7 1', mel: '5.2 7.1 7.2 5.1 | 3.2 5.1 7.3 | 6.2 4.1 4.2 2.1 | 4.2 5.1 6.3 | 6.2 1\'.1 1\'.2 6.1 | 5.2 3.1 1.3 | 2.2 4.1 2.2 7,.1 | 1.6' } } },
  mine: { gain: 1.6, key: 60, mode: 'phryg', unit: 0.27, bar: 8, form: 'AABBAB', parts: { mel: ['reed', 0.24, 0, 0, 0.12], mel2: ['fiddle', 0.2, 0, 2, -0.25], ost: ['lute', 0.34, -1, 0, -0.3], bass: ['bass', 0.42, -2, 0, 0], pad: ['brass', 0.09, -1, 2, 0.25] }, drum: ['D.k.D.kt', 0.36, 0], sec: {
    A: { ch: '1 1 2 1 1 7 2 1', mel: '1.2 1.1 2.1 3.2 2.2 | 1.3 5,.1 1.4 | 2.2 2.1 3.1 4.2 3.2 | 2.2 1.6 | 5.2 5.1 4.1 3.2 5.2 | 4.2 3.1 2.1 7,.4 | 2.1 3.1 4.1 3.1 2.2 4.2 | 1.8' },
    B: { ch: '6 3 2 1 6 7 2 1', mel: '6.3 5.1 3.4 | 5.3 4.1 3.4 | 4.2 3.2 2.2 3.2 | 1.8 | 6.2 1\'.2 7.2 6.2 | 7.2 5.2 4.2 2.2 | 2.2 3.1 2.1 7,.2 2.2 | 1.8' } } },
  frost: { key: 66, mode: 'aeolian', unit: 0.31, bar: 6, form: 'AABBAB', parts: { mel: ['flute', 0.4, 0, 1, 0.1], mel2: ['bell', 0.2, 1, 0, -0.25], arp: ['harp', 0.33, -1, 0, -0.3], pad: ['choir', 0.11, -1, 2, 0.3], bass: ['bass', 0.32, -2, 1, 0] }, drum: ['D...j.', 0.16, 2], sec: {
    A: { ch: '1 6 3 7 1 4 5 1', mel: '5.4 3.2 | 1\'.4 7.2 | 7.2 5.2 3.2 | 4.6 | 5.2 4.2 3.2 | 4.2 3.2 1.2 | 2.4 7,.2 | 1.6' },
    B: { ch: '6 7 3 1 6 7 5 1', mel: '1\'.2 7.2 6.2 | 7.4 4.2 | 5.2 3.2 7.2 | 5.6 | 1\'.2 2\'.2 3\'.2 | 2\'.4 7.2 | 5.2 7.2 2\'.2 | 1\'.6' } } },
  castle: { gain: 1.25, key: 62, mode: 'harm', unit: 0.29, bar: 8, form: 'AABBAB', parts: { mel: ['fiddle', 0.32, 0, 0, 0.15], mel2: ['brass', 0.18, -1, 2, -0.2], arp: ['harp', 0.26, -1, 0, -0.3], pad: ['choir', 0.13, -1, 1, 0.25], bass: ['bass', 0.42, -2, 0, 0] }, drum: ['D..dD.dd', 0.32, 1], sec: {
    A: { ch: '1 4 5 1 1 6 5 1', mel: '1.3 2.1 3.2 5.2 | 6.3 5.1 4.4 | 5.2 4.2 3.2 2.2 | 3.2 2.1 7,.1 1.4 | 1\'.3 7.1 1\'.2 5.2 | 6.2 4.2 1\'.4 | 7.2 5.2 2.2 4.2 | 1.8' },
    B: { ch: '6 1 4 5 6 1 5 1', mel: '6.4 1\'.4 | 5.3 4.1 3.4 | 4.2 6.2 5.2 4.2 | 5.8 | 1\'.2 6.2 4.2 6.2 | 5.2 3.2 1.4 | 2.2 4.2 7,.2 2.2 | 1.8' } } },
  tower: { gain: 1.45, key: 64, mode: 'dorian', unit: 0.2, bar: 8, form: 'AABBAB', parts: { mel: ['reed', 0.2, 0, 1, 0.15], mel2: ['fiddle', 0.24, 0, 0, -0.2], ost: ['lute', 0.34, -1, 0, -0.3], bass: ['bass', 0.42, -2, 0, 0], pad: ['choir', 0.11, -1, 2, 0.3] }, drum: ['D.tdD.dt', 0.36, 0], sec: {
    A: { ch: '1 1 4 4 7 7 1 1', mel: '1.1 3.1 5.1 3.1 1\'.2 5.2 | 6.1 5.1 3.1 5.1 1.4 | 4.1 6.1 1\'.1 6.1 2\'.2 1\'.2 | 7.1 6.1 4.1 6.1 4.4 | 2.1 4.1 7.1 4.1 2\'.2 7.2 | 6.1 7.1 6.1 4.1 2.4 | 1\'.2 7.1 5.1 6.2 4.2 | 5.2 3.2 1.4' },
    B: { ch: '3 4 1 1 3 4 7 1', mel: '3\'.4 2\'.2 7.2 | 1\'.4 6.4 | 5.2 6.1 7.1 1\'.2 5.2 | 3.8 | 7.4 2\'.4 | 1\'.2 6.2 4.2 6.2 | 7.2 2\'.2 7.2 4.2 | 1\'.8' } } },
  arena: { gain: 1.55, key: 60, mode: 'mixo', unit: 0.21, bar: 8, form: 'AABBAB', parts: { mel: ['reed', 0.24, 0, 0, 0.12], mel2: ['brass', 0.2, 0, 1, -0.2], arp: ['lute', 0.3, 0, 0, -0.3], drone: ['gurdy', 0.14, -1, 0, 0.3], bass: ['bass', 0.4, -1, 1, 0] }, drum: ['D.jdDjdj', 0.38, 0], sec: {
    A: { ch: '1 1 7 1 4 1 7 1', mel: '1\'.2 5.1 5.1 1\'.2 2\'.2 | 3\'.2 2\'.1 1\'.1 5.4 | 7.2 4.1 4.1 7.2 1\'.2 | 1\'.2 5.2 3.4 | 6.2 4.1 6.1 1\'.2 6.2 | 5.2 3.1 5.1 1\'.4 | 7.1 1\'.1 7.1 6.1 5.2 4.2 | 1.2 1.1 1.1 1.4' },
    B: { ch: '4 1 7 1 4 1 5 1', mel: '6.1 5.1 4.1 5.1 6.2 1\'.2 | 5.1 4.1 3.1 4.1 5.2 1\'.2 | 4.1 3.1 2.1 3.1 4.2 7.2 | 5.4 3.4 | 6.2 6.2 1\'.1 7.1 6.2 | 5.2 5.2 1\'.1 6.1 5.2 | 4.2 3.2 2.2 7,.2 | 1.8' } } },
  boss: { key: 60, mode: 'harm', unit: 0.185, bar: 8, form: 'AABBAB', parts: { mel: ['brass', 0.32, 0, 0, 0.1], mel2: ['fiddle', 0.24, 1, 1, -0.2], ost: ['fiddle', 0.2, -1, 0, -0.35], bass: ['bass', 0.46, -2, 0, 0], pad: ['choir', 0.16, -1, 1, 0.3] }, drum: ['DdtdDdDt', 0.42, 0], sec: {
    A: { ch: '1 1 6 6 4 4 5 5', mel: '1.4 3.2 2.2 | 1.2 5,.2 1.4 | 6.4 1\'.2 7.2 | 6.2 5.2 3.4 | 4.4 6.2 5.2 | 4.2 3.2 1.4 | 2.2 4.2 5.2 7.2 | 5.8' },
    B: { ch: '6 4 1 1 6 4 5 5', mel: '3\'.4 1\'.4 | 1\'.2 6.2 4.4 | 1\'.2 5.2 3.2 5.2 | 1\'.8 | 3\'.2 1\'.2 6.2 1\'.2 | 6.2 4.2 1\'.2 6.2 | 7.2 5.2 2\'.4 | 7.8' } } },
  raid: { key: 65, mode: 'harm', unit: 0.2, bar: 8, form: 'AABBAB', parts: { mel: ['organ', 0.28, 0, 0, 0.1], mel2: ['brass', 0.22, 0, 1, -0.2], ost: ['fiddle', 0.18, -1, 1, -0.35], bass: ['organ', 0.24, -2, 0, 0], pad: ['choir', 0.17, -1, 0, 0.3] }, drum: ['D.dtD.dd', 0.42, 1], sec: {
    A: { ch: '1 5 6 4 1 4 5 1', mel: '1.2 3.2 5.2 1\'.2 | 7.2 5.2 2.2 5.2 | 6.2 1\'.2 6.2 3.2 | 4.2 6.2 1\'.4 | 1\'.2 2\'.2 3\'.2 2\'.2 | 1\'.2 6.2 4.2 6.2 | 5.2 4.2 2.2 7,.2 | 1.8' },
    B: { ch: '4 1 5 1 6 4 5 1', mel: '6.3 5.1 4.2 6.2 | 5.3 4.1 3.2 5.2 | 4.3 3.1 2.2 4.2 | 3.4 1.4 | 3\'.2 1\'.2 6.4 | 1\'.2 6.2 4.4 | 5.1 4.1 2.1 4.1 7.2 5.2 | 1\'.8' } } },
  summon: { gain: 1.5, key: 62, mode: 'lydian', unit: 0.27, bar: 6, form: 'AABA', parts: { mel: ['bell', 0.3, 1, 0, 0.1], arp: ['harp', 0.34, 0, 0, -0.25], pad: ['choir', 0.15, 0, 0, 0.25], bass: ['bass', 0.3, -1, 1, 0] }, sec: {
    A: { ch: '1 2 1 2 6 2 5 1', mel: '5.4 1\'.2 | 2\'.4 6.2 | 5.4 3.2 | 4.6 | 1\'.4 3\'.2 | 2\'.4 6.2 | 7.2 5.2 2.2 | 1.6' }, B: { ch: '3 6 2 2 3 6 2 5', mel: '7.4 5.2 | 6.4 3.2 | 4.2 6.2 2\'.2 | 1\'.6 | 7.4 2\'.2 | 1\'.4 6.2 | 6.2 4.2 2.2 | 5.6' } } },
};
export interface Ev { t: number; i: Inst | null; d?: Drum; m: number; dur: number; v: number; pan: number }
const deg = (s: number[], n: number) => { const k = ((n % 7) + 7) % 7; return s[k] + 12 * Math.floor(n / 7); };
/** 선율 글을 음으로 푼다 */
export function tune(s: string) { return s.replace(/\|/g, ' ').trim().split(/\s+/).map((x) => { const m = /^(-|[1-7])([',]*)\.(\d+)$/.exec(x); if (!m) throw new Error(`알 수 없는 음 ${x}`); let n = m[1] === '-' ? NaN : +m[1] - 1; for (const c of m[2]) n += c === "'" ? 7 : -7; return { n, d: +m[3] }; }); }
export function score(T: Track): { ev: Ev[]; len: number } {
  const ev: Ev[] = [], S = MODE[T.mode], U = T.unit; let t0 = 0; const put = (p: [Inst, number, number, number, number] | undefined, sec: number, n: number, at: number, d: number, v = 1) => { if (!p || sec < p[3] || Number.isNaN(n)) return; ev.push({ t: t0 + at * U, i: p[0], m: T.key + p[2] * 12 + deg(S, n), dur: d * U, v: p[1] * v, pan: p[4] }); };
  [...T.form].forEach((name, k) => {
    const s = T.sec[name], ch = s.ch.split(' ').map((c) => +c - 1), P = T.parts; let at = 0; for (const { n, d } of tune(s.mel)) { const acc = at % T.bar === 0 ? 1 : at % 2 === 0 ? 0.9 : 0.8; put(P.mel, k, n, at, d * 0.96, acc); if (!(P.mel2 && P.mel && P.mel2[3] === 0 && k >= P.mel[3] && P.mel[3] > 0)) put(P.mel2, k, n, at, d * 0.96, acc); at += d; }
    ch.forEach((c, b) => {
      const o = b * T.bar, tri = [c, c + 2, c + 4], low = c > 3 ? c - 7 : c; put(P.bass, k, low, o, T.bar === 6 ? 3 : 3.6); put(P.bass, k, T.bar === 6 ? low : low + 4 > 6 ? low : low + 4, o + T.bar / 2, T.bar === 6 ? 2.6 : 3, 0.75); for (const n of tri) put(P.pad, k, n, o, T.bar * 1.04); if (b % 2 === 0) put(P.drone, k, 0, o, T.bar * 2.05);
      (T.bar === 6 ? [0, 4, 7, 9, 7, 4] : [0, 4, 7, 4, 9, 4, 7, 4]).forEach((x, i) => put(P.arp, k, c + x, o + i, 2.4, i === 0 ? 1 : i % 2 ? 0.62 : 0.78)); (T.bar === 6 ? [0, 0, 4, 0, 0, 4] : [0, 0, 4, 0, 0, 2, 4, 2]).forEach((x, i) => put(P.ost, k, c + x, o + i, 0.86, i % 4 === 0 ? 1 : 0.68));
      if (T.drum && k >= T.drum[2]) { const last = b === ch.length - 1; [...T.drum[0]].forEach((d, i) => { if (d !== '.') ev.push({ t: t0 + (o + i) * U, i: null, d: d as Drum, m: 0, dur: 0, v: T.drum![1] * (i === 0 ? 1 : 0.72), pan: d === 'j' ? 0.3 : d === 't' ? -0.25 : 0 }); }); if (last) for (let i = 0; i < 3; i++) ev.push({ t: t0 + (o + T.bar - 1.5 + i * 0.5) * U, i: null, d: 'd', m: 0, dur: 0, v: T.drum[1] * (0.5 + i * 0.2), pan: 0.1 }); }
    }); t0 += ch.length * T.bar * U;
  }); return { ev: ev.sort((a, b) => a.t - b.t), len: t0 };
}
