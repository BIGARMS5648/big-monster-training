import { Rng, clamp } from '../core/math';
import { REGIONS } from '../data/stages';
import { MON } from '../data/monsters';
import { rollGear } from '../logic/growth';
import type { Gear } from '../logic/types';

/* 보상 곡선. n은 0~179 진행 번호. 진행 봇 테스트가 이 곡선 전체를 검증한다. */
export const stageGold = (n: number) => Math.round(320 * (1 + n * 0.11) ** 1.12);
export const stageXp = (n: number) => Math.round(260 + 2900 * (1 - Math.exp(-n / 9)) + 48 * n);
export const stageAxp = (n: number) => Math.round(16 + n * 0.45);
export const gearStar = (n: number, r: Rng) => clamp(Math.floor(1 + n / 24 + r.range(-0.55, 0.95)), 1, 6);
export interface Loot { gold: number; xp: number; axp: number; wax: number; gwax: number; fp: number; mons: string[]; gear: Gear[]; honor?: number; ticket?: number }
export const noLoot = (): Loot => ({ gold: 0, xp: 0, axp: 0, wax: 0, gwax: 0, fp: 0, mons: [], gear: [] });
/** 별 3개 조건: 클리어, 쓰러진 동료 없음, 제한 시간 안 */
export const parTime = (rooms: number, boss: boolean) => 45 + rooms * 18 + (boss ? 45 : 0);
export function stageLoot(d: number, r: number, s: number, n: number, rng: Rng, uid: () => number, bonusGold: number): Loot {
  const g = REGIONS[r], l = noLoot(), boss = s === 9; l.gold = Math.round(stageGold(n) * rng.range(0.92, 1.12) * (boss ? 1.6 : 1) * (1 + bonusGold)); l.xp = Math.round(stageXp(n) * (boss ? 1.35 : 1)); l.axp = stageAxp(n);
  const pool = [...g.mobs, ...(d ? g.elites : [])].filter((id) => MON[id].star <= 2 + d + (boss ? 1 : 0)), c = boss ? 0.8 : 0.5; if (rng.chance(c) && pool.length) l.mons.push(rng.pick(pool)); if (rng.chance(boss ? 0.95 : 0.42)) l.gear.push(rollGear(gearStar(n + (boss ? 10 : 0), rng), rng, uid())); if (d === 2 && boss) l.gwax = 4 + r; return l;
}
/** 처음 얻는 별마다 밀랍을 준다 */
export const starWax = (d: number) => [6, 8, 10][d];
/** 무한의 탑: 버틴 층수에 따른 보상 */
export function towerLoot(floor: number, best: number, power: number, mul: number): Loot { const l = noLoot(); l.gold = Math.round((180 + power * 26) * floor ** 1.1 * mul); l.xp = Math.round((150 + power * 30) * floor ** 0.95); l.axp = 6 + floor; for (let f = Math.floor(best / 5) + 1; f * 5 <= floor; f++) { l.wax += 12 + f * 2; if (f % 2 === 0) l.gwax += 2 + Math.floor(f / 4); } return l; }
export const TIERS: { name: string; at: number; c: string; wax: number }[] = [{ name: '구리 인장', at: 0, c: '#c07a4a', wax: 10 }, { name: '은 인장', at: 1100, c: '#b8c4d8', wax: 20 }, { name: '금 인장', at: 1300, c: '#e9b949', wax: 35 }, { name: '홍옥 인장', at: 1550, c: '#d8372b', wax: 50 }, { name: '청금 인장', at: 1850, c: '#4a72e0', wax: 70 }, { name: '대봉랍', at: 2200, c: '#f0dfba', wax: 100 }];
export const tierOf = (p: number) => { let i = 0; TIERS.forEach((t, k) => p >= t.at && (i = k)); return i; };
export function raidLoot(frac: number, lv: number, kill: boolean, rng: Rng, uid: () => number): Loot { const l = noLoot(), f = Math.sqrt(clamp(frac)); l.gold = Math.round((1200 + lv * 700) * (0.4 + f * 1.8)); l.gwax = Math.round(1 + f * 5 + (kill ? 6 + lv * 0.6 : 0)); l.xp = Math.round((900 + lv * 260) * (0.4 + f)); l.axp = 14; if (kill) { l.wax = 40 + Math.min(60, lv * 3); l.gear.push(rollGear(clamp(Math.floor(2 + lv / 4 + rng.range(0, 1)), 2, 6), rng, uid())); } return l; }
export type Dungeon = 'gold' | 'xp' | 'gear';
export const DUNGEONS: Record<Dungeon, { name: string; sub: string; days: number[]; theme: string }> = { gold: { name: '왕실 금고', sub: '금화가 쏟아지는 지하 금고', days: [1, 4, 6, 0], theme: 'vault' }, xp: { name: '달빛 수련장', sub: '빠르게 레벨을 올리는 곳', days: [2, 5, 6, 0], theme: 'tower' }, gear: { name: '버려진 병기고', sub: '높은 등급 장비가 잠든 곳', days: [3, 6, 0], theme: 'castle' } };
export function dungeonLoot(k: Dungeon, n: number, rng: Rng, uid: () => number): Loot { const l = noLoot(); l.axp = 12; if (k === 'gold') l.gold = Math.round(stageGold(n) * 7); else if (k === 'xp') { l.xp = stageXp(n) * 5; l.gold = stageGold(n); } else { l.gold = stageGold(n); for (let i = 0; i < 3; i++) l.gear.push(rollGear(clamp(gearStar(n + 12, rng), 1, 6), rng, uid())); } return l; }
