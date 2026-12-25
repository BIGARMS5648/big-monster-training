import { expect, test } from 'vitest';
import { Rng } from '../src/core/math';
import { MON, byStar } from '../src/data/monsters';
import { PITY, RATES, summonOnce, canFuse, fuseResult, enhChance, addXp, xpNeed, canLimit, limitWax, rollGear } from '../src/logic/growth';
import { levelCap, statsOf } from '../src/logic/stats';
import type { Owned } from '../src/logic/types';
const own = (id: string, o: Partial<Owned> = {}): Owned => ({ uid: Math.random(), id, lv: 1, xp: 0, enh: 0, limit: 0, born: 0, ...o });
test('소환 확률이 표기와 같다', () => {
  for (const b of Object.keys(RATES) as (keyof typeof RATES)[]) { expect(RATES[b].reduce((a, x) => a + x[1], 0), b).toBeCloseTo(100); const r = new Rng(5), N = 200000, c: Record<number, number> = {}; for (let i = 0; i < N; i++) { const s = summonOnce(b, r, 0).star; c[s] = (c[s] ?? 0) + 1; } for (const [s, w] of RATES[b]) expect(Math.abs((c[s] ?? 0) / N * 100 - w), `${b} ${s}성`).toBeLessThan(0.4); }
  expect(summonOnce('premium', new Rng(1), PITY - 1).star).toBe(6);
});
test('합성은 다 키운 같은 등급 둘만, 결과는 반드시 다음 등급', () => {
  const [a, b] = byStar(4), A = own(a.id, { lv: 30, enh: 5 }), B = own(b.id, { lv: 30, enh: 5 }); expect(canFuse(A, B)).toBe(true); expect(canFuse(A, { ...B, enh: 4 })).toBe(false); expect(canFuse(A, A)).toBe(false); expect(canFuse(A, own(byStar(3)[0].id, { lv: 30, enh: 5 }))).toBe(false); const r = new Rng(3); for (let i = 0; i < 60; i++) expect(MON[fuseResult(A, B, r)].star).toBe(5); const S = byStar(6); expect(canFuse(own(S[0].id, { lv: 30, enh: 5 }), own(S[1].id, { lv: 30, enh: 5 }))).toBe(false);
});
test('강화 확률은 0에서 1 사이고 같은 몬스터와 높은 등급이 유리하다', () => { const t = own(byStar(3)[0].id), x = own(byStar(3)[1].id), hi = own(byStar(4)[0].id), lo = own(byStar(1)[0].id); expect(enhChance({ ...t, enh: 3 }, [hi])).toBeGreaterThan(enhChance({ ...t, enh: 3 }, [x])); expect(enhChance({ ...t, enh: 3 }, [x])).toBeGreaterThan(enhChance({ ...t, enh: 3 }, [lo])); expect(enhChance(t, [x, x, x, x, x])).toBe(1); });
test('경험치는 최대 레벨에서 멈추고 6성만 한계를 넘는다', () => { const o = own(byStar(1)[0].id); addXp(o, 1e9); expect(o.lv).toBe(30); expect(o.xp).toBe(0); const s = own(byStar(6)[0].id, { limit: 4 }); expect(levelCap(s)).toBe(50); addXp(s, 1e12); expect(s.lv).toBe(50); expect(xpNeed(3, 10)).toBeGreaterThan(xpNeed(2, 10)); expect(canLimit(s, own(byStar(6)[1].id))).toBe(false); const u = own(byStar(6)[0].id); expect(limitWax(u, own(u.id))).toBe(0); expect(limitWax(u, own(byStar(6)[1].id))).toBe(20); });
test('등급이 오르면 능력도 오르고 장비 수치가 유한하다', () => { let p = 0; for (let s = 1; s <= 6; s++) { const m = byStar(s)[0], x = statsOf(m, 30, 5); expect(x.atk * x.hp).toBeGreaterThan(p); p = x.atk * x.hp; } const r = new Rng(9); for (let i = 0; i < 300; i++) { const g = rollGear(1 + (i % 6), r, i); expect(g.opts.length).toBeGreaterThan(0); for (const o of g.opts) expect(Number.isFinite(o.v) && o.v > 0).toBe(true); expect(new Set(g.opts.map((o) => o.k)).size).toBe(g.opts.length); } });
