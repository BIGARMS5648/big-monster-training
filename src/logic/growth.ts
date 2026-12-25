import { Rng } from '../core/math';
import { MON, byStar } from '../data/monsters';
import { BASE_CAP, MAX_ENH, MAX_LIMIT, MAX_STAR, levelCap } from './stats';
import type { Gear, OptKey, Owned, Slot } from './types';

/* 성장 규칙. 화면과 저장에서 떨어진 순수 함수라 그대로 테스트한다. */
export const xpNeed = (star: number, lv: number) => Math.round(34 * 1.62 ** (star - 1) * lv ** 1.46 + 18);
export function addXp(o: Owned, xp: number) { const cap = levelCap(o); let up = 0; if (o.lv >= cap) { o.xp = 0; return 0; } o.xp += Math.round(xp); while (o.lv < cap && o.xp >= xpNeed(MON[o.id].star, o.lv)) { o.xp -= xpNeed(MON[o.id].star, o.lv); o.lv++; up++; } if (o.lv >= cap) o.xp = 0; return up; }

/** 재료 한 마리가 올려 주는 강화 확률. 같은 등급이 기준이고 등급이 높을수록 크게 오른다. */
export const enhMatChance = (target: Owned, mat: Owned) => { const base = [1, 0.7, 0.5, 0.36, 0.26][target.enh] ?? 0, gap = MON[mat.id].star - MON[target.id].star; return Math.min(1, base * 2.1 ** gap * (1 + mat.enh * 0.25) * (mat.id === target.id ? 1.5 : 1)); };
export const enhChance = (t: Owned, mats: Owned[]) => Math.min(1, mats.reduce((a, m) => a + enhMatChance(t, m), 0));
export const enhCost = (t: Owned, n: number) => Math.round(120 * 1.9 ** (MON[t.id].star - 1) * (1 + t.enh * 0.6)) * Math.max(1, n);
export function enhance(t: Owned, mats: Owned[], r: Rng) { if (t.enh >= MAX_ENH || !mats.length || mats.length > 5) return false; const ok = r.next() < enhChance(t, mats); if (ok) t.enh++; return ok; }

export const isMaxed = (o: Owned) => o.lv >= BASE_CAP && o.enh >= MAX_ENH;
export const fuseCost = (star: number) => Math.round(600 * 2.2 ** (star - 1));
/** 같은 등급 두 마리를 끝까지 키워 합치면 반드시 다음 등급이 나온다. */
export function canFuse(a?: Owned, b?: Owned) { return !!a && !!b && a.uid !== b.uid && MON[a.id].star === MON[b.id].star && MON[a.id].star < MAX_STAR && isMaxed(a) && isMaxed(b); }
export function fuseResult(a: Owned, b: Owned, r: Rng) { const els = [MON[a.id].el, MON[b.id].el]; return r.weighted(byStar(MON[a.id].star + 1).map((m) => [m.id, els.includes(m.el) ? 2 : 1] as const)); }
/** 6성 한계돌파: 같은 몬스터 1마리 또는 아무 6성 1마리 + 황금 밀랍 */
export const canLimit = (t: Owned, m: Owned) => MON[t.id].star === MAX_STAR && t.limit < MAX_LIMIT && t.uid !== m.uid && MON[m.id].star === MAX_STAR;
export const limitWax = (t: Owned, m: Owned) => (t.id === m.id ? 0 : 20 * (t.limit + 1));

export type Banner = 'friend' | 'normal' | 'premium';
export const RATES: Record<Banner, [number, number][]> = { friend: [[1, 60], [2, 34], [3, 6]], normal: [[2, 66], [3, 29], [4, 5]], premium: [[3, 68], [4, 26], [5, 5.2], [6, 0.8]] };
export const PITY = 100;
export function summonOnce(b: Banner, r: Rng, pity: number, floor = 0) { let star = r.weighted(RATES[b]); if (b === 'premium' && pity + 1 >= PITY) star = 6; star = Math.max(star, floor); return { id: r.pick(byStar(star)).id, star }; }

const NAMES: Record<Slot, string[]> = { weapon: ['녹슨 송곳', '순찰대 검날', '은도금 날붙이', '서리 물린 강철', '공작가의 유물', '첫 새벽의 칼끝'], armor: ['누빈 조끼', '사슬 덧옷', '기사단 흉갑', '밀랍 입힌 판금', '용비늘 외투', '왕의 마지막 갑주'], charm: ['깨진 단추', '구리 고리', '성인의 메달', '별빛 브로치', '심해 진주 목걸이', '대봉랍 조각'] };
const OPTS: Record<Slot, OptKey[]> = { weapon: ['atk', 'crit', 'critDmg', 'elem', 'haste', 'leech'], armor: ['hp', 'def', 'atk', 'cdr', 'leech'], charm: ['atk', 'hp', 'crit', 'critDmg', 'haste', 'cdr', 'elem'] };
const OV: Record<OptKey, number> = { atk: 0.03, hp: 0.035, def: 0.012, crit: 0.014, critDmg: 0.05, haste: 0.014, leech: 0.005, elem: 0.03, cdr: 0.012 };
export const OPT_NAME: Record<OptKey, string> = { atk: '공격력', hp: '체력', def: '피해 감소', crit: '치명타 확률', critDmg: '치명타 피해', haste: '공격 속도', leech: '흡혈', elem: '속성 피해', cdr: '재사용 감소' };
export const SLOT_NAME: Record<Slot, string> = { weapon: '무기', armor: '갑옷', charm: '장신구' };
export function rollGear(star: number, r: Rng, uid: number, slot?: Slot): Gear {
  slot ??= r.pick(['weapon', 'armor', 'charm'] as const); const n = Math.min(4, star <= 1 ? 1 : star <= 3 ? 2 : star <= 5 ? 3 : 4), pool = [...OPTS[slot]], opts: Gear['opts'] = [];
  for (let i = 0; i < n; i++) { const k = pool.splice(Math.floor(r.next() * pool.length), 1)[0]; opts.push({ k, v: +(OV[k] * (0.55 + star * 0.33) * r.range(0.8, 1.25)).toFixed(4) }); } return { uid, slot, star, enh: 0, name: NAMES[slot][star - 1], opts };
}
export const gearChance = (e: number) => [1, 1, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.22][e] ?? 0;
export const gearCost = (g: Gear) => Math.round(150 * 1.8 ** (g.star - 1) * (1 + g.enh * 0.55));
export const gearSell = (g: Gear) => Math.round(90 * 1.9 ** (g.star - 1) * (1 + g.enh * 0.3));
export const monSell = (o: Owned) => Math.round(110 * 2 ** (MON[o.id].star - 1) * (1 + o.lv * 0.03 + o.enh * 0.4));
