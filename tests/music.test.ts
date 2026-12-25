import { expect, test } from 'vitest';
import { TRACKS, score, tune } from '../src/audio/music';
import { RANGE, SFX, drum, note, sfx } from '../src/audio/synth';
test('모든 곡의 마디가 맞고 음이 악기 범위 안에 있다', () => {
  for (const [k, T] of Object.entries(TRACKS)) {
    for (const [n, s] of Object.entries(T.sec)) { const bars = s.ch.split(' ').length; expect(s.mel.split('|').length, `${k}${n}`).toBe(bars); s.mel.split('|').forEach((b, i) => expect(tune(b).reduce((a, x) => a + x.d, 0), `${k}${n} ${i + 1}마디`).toBe(T.bar)); }
    const { ev, len } = score(T); expect(len, k).toBeGreaterThan(40); for (const e of ev) if (e.i) { const R = RANGE[e.i], d = Math.min(...R.map((r) => Math.abs(r - e.m))); expect(d, `${k} ${e.i} ${e.m}`).toBeLessThanOrEqual(9); }
  }
});
test('효과음과 악기가 깨지지 않는다', () => {
  const ok = (n: string, d: Float32Array) => { let m = 0, e = 0; for (const x of d) { if (!Number.isFinite(x)) throw new Error(n); m = Math.max(m, Math.abs(x)); e += x * x; } expect(m, n).toBeLessThanOrEqual(1); expect(Math.sqrt(e / d.length), n).toBeGreaterThan(0.005); };
  for (const n of Object.keys(SFX)) ok(n, sfx(n, 22050)!); for (const i of Object.keys(RANGE) as (keyof typeof RANGE)[]) ok(i, note(i, RANGE[i][1], 22050)); for (const d of 'DdtjkG'.toLowerCase().replace('d', 'D') + 'd') ok(d, drum(d as 'D', 22050));
});
test('코드가 부르는 소리 이름이 모두 있다', async () => {
  const fs = await import('node:fs'), dir = (d: string): string[] => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? dir(`${d}/${e.name}`) : [`${d}/${e.name}`]));
  for (const f of dir('src').filter((x) => x.endsWith('.ts') && !x.includes('/audio/'))) for (const m of fs.readFileSync(f, 'utf8').matchAll(/sfx\(((?:[^(),]|\([^)]*\))+)/g)) for (const q of m[1].matchAll(/'([a-zA-Z0-9]+)'/g)) { if (['bow', 'gun', 'magic'].includes(q[1]) || !/===\s*'?$/.test(m[1].slice(0, q.index))) expect(Object.keys(SFX), `${f}: ${q[1]}`).toContain(q[1]); }
});
