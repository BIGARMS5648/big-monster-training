import { MON, MonsterDef } from '../data/monsters';
import type { Role } from '../data/types';
import type { Gear, Owned } from './types';

export interface Stats { hp: number; atk: number; def: number; crit: number; critDmg: number; haste: number; move: number; leech: number; thorns: number; elem: number; regen: number; execute: number; cdr: number; tag: number; gold: number }
export const MAX_STAR = 6, BASE_CAP = 30, MAX_ENH = 5, LIMIT_STEP = 5, MAX_LIMIT = 4;
export const levelCap = (o: { id: string; limit?: number }) => BASE_CAP + (MON[o.id].star === MAX_STAR ? (o.limit ?? 0) * LIMIT_STEP : 0);
export const ROLE_MUL: Record<Role, { hp: number; atk: number; def: number; crit: number }> = {
  guard: { hp: 1.45, atk: 0.76, def: 0.26, crit: 0.05 }, fighter: { hp: 1.12, atk: 1, def: 0.18, crit: 0.08 }, rogue: { hp: 0.92, atk: 1.12, def: 0.12, crit: 0.16 },
  ranger: { hp: 0.86, atk: 1.12, def: 0.09, crit: 0.12 }, mage: { hp: 0.84, atk: 1.18, def: 0.09, crit: 0.08 }, healer: { hp: 1, atk: 0.86, def: 0.13, crit: 0.05 },
};
export const starMul = (s: number) => 1.5 ** (s - 1);
export const levelMul = (l: number) => 1 + 0.055 * (l - 1);
export const enhMul = (e: number) => 1 + 0.08 * e;
export const growth = (star: number, lv: number, enh: number) => starMul(star) * levelMul(lv) * enhMul(enh);

export function gearStat(g: Gear) {
  const k = 1.42 ** (g.star - 1) * (1 + g.enh * 0.1);
  return g.slot === 'weapon' ? { atk: 9 * k } : g.slot === 'armor' ? { hp: 110 * k } : { atk: 3.4 * k, hp: 42 * k };
}
export function statsOf(def: MonsterDef, lv: number, enh: number, gear: Gear[] = [], bonus: Partial<Stats> = {}): Stats {
  const r = ROLE_MUL[def.role], g = growth(def.star, lv, enh);
  const s: Stats = { hp: 260 * r.hp * g, atk: 20 * r.atk * g, def: r.def, crit: r.crit, critDmg: 1.6, haste: 0, move: 4.3, leech: 0, thorns: 0, elem: 0, regen: 0, execute: 0, cdr: 0, tag: 0, gold: 0 };
  let ap = bonus.atk ?? 0, hp = bonus.hp ?? 0;
  for (const e of gear) {
    const b = gearStat(e); s.atk += b.atk ?? 0; s.hp += b.hp ?? 0;
    for (const o of e.opts) { if (o.k === 'atk') ap += o.v; else if (o.k === 'hp') hp += o.v; else s[o.k] += o.v; }
  }
  for (const k of Object.keys(bonus) as (keyof Stats)[]) if (k !== 'atk' && k !== 'hp') s[k] += bonus[k]!;
  const p = def.passive; if (!p.team) { if (p.k === 'atk') ap += p.v; else if (p.k === 'hp') hp += p.v; else s[p.k] += p.v; }
  s.atk *= 1 + ap; s.hp *= 1 + hp; s.def = Math.min(0.65, s.def); s.cdr = Math.min(0.4, s.cdr);
  return s;
}
/** 팀 전체에 적용되는 패시브를 모은다. */
export function teamBonus(ids: string[]): Partial<Stats> {
  const b: Partial<Stats> = {}; for (const id of ids) { const p = MON[id].passive; if (p.team) b[p.k] = (b[p.k] ?? 0) + p.v; } return b;
}
export function power(s: Stats) { return Math.round((s.atk * 7 * (1 + s.crit * (s.critDmg - 1)) * (1 + s.haste) * (1 + s.elem * 0.5) + s.hp * 0.55 / (1 - s.def)) * 0.6); }
export const ownedStats = (o: Owned, gear: Gear[], bonus: Partial<Stats> = {}) => statsOf(MON[o.id], o.lv, o.enh, gear, bonus);
