export type Element = 'fire' | 'water' | 'wood' | 'light' | 'dark';
export type Role = 'guard' | 'fighter' | 'rogue' | 'ranger' | 'mage' | 'healer';
export type SkillKind =
  | 'cleave' | 'spin' | 'dash' | 'leap' | 'volley' | 'barrage' | 'bolt' | 'beam' | 'nova' | 'march' | 'storm'
  | 'heal' | 'shield' | 'rally' | 'root' | 'chain' | 'meteor' | 'flurry';
export interface SkillDef {
  name: string; k: SkillKind; /** 공격력 배율 합계 */ pow: number; cd: number; desc?: string;
  n?: number; r?: number; len?: number; dur?: number; status?: 'burn' | 'slow' | 'stun' | 'poison' | 'weak'; push?: number;
}
export type PassiveKind = 'atk' | 'hp' | 'def' | 'crit' | 'critDmg' | 'haste' | 'leech' | 'thorns' | 'elem' | 'regen' | 'execute' | 'cdr' | 'tag' | 'gold';
export interface Passive { name: string; k: PassiveKind; v: number; team?: boolean }
export const EL: Record<Element, { name: string; c: string; c2: string }> = {
  fire: { name: '불', c: '#ff6a2b', c2: '#ffd061' }, water: { name: '물', c: '#38a8ff', c2: '#c4f1ff' }, wood: { name: '숲', c: '#5fc63c', c2: '#e2ff8a' },
  light: { name: '빛', c: '#ffd85a', c2: '#fffbe0' }, dark: { name: '어둠', c: '#a05cff', c2: '#f0b8ff' },
};
export const ROLE: Record<Role, string> = { guard: '수호', fighter: '투사', rogue: '암습', ranger: '사수', mage: '마도', healer: '치유' };
/** 불 > 숲 > 물 > 불, 빛과 어둠은 서로에게 강하다. */
export function elementMul(a: Element, d: Element) {
  if ((a === 'fire' && d === 'wood') || (a === 'wood' && d === 'water') || (a === 'water' && d === 'fire') || (a === 'light' && d === 'dark') || (a === 'dark' && d === 'light')) return 1.3;
  if ((d === 'fire' && a === 'wood') || (d === 'wood' && a === 'water') || (d === 'water' && a === 'fire')) return 0.8;
  return 1;
}
