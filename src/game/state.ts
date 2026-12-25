import { Rng, clamp } from '../core/math';
import { MON, PLAYABLE, byStar } from '../data/monsters';
import { gauge, keyCost, stageNo } from '../data/stages';
import { Element } from '../data/types';
import { Banner, addXp, canFuse, canLimit, enhCost, enhance, fuseCost, fuseResult, gearChance, gearCost, gearSell, limitWax, monSell, summonOnce } from '../logic/growth';
import { Stats, growth, ownedStats, power, statsOf, teamBonus } from '../logic/stats';
import type { Gear, Owned, Slot } from '../logic/types';
import { DUNGEONS, Dungeon, Loot, TIERS, noLoot, starWax, tierOf } from './rewards';

export const KEY_CAP = 60, KEY_MS = 180e3, MON_CAP = 200, GEAR_CAP = 200, FRIEND_CD = 15 * 60e3, FUSE_KEEP = 0;
export const COST = { normal: 2500, premium: 30, premium10: 270, friend: 60, keys: 20, tickets: 30, raid: 40 };
export interface Friend { name: string; id: string; k: number; sent: string; used: number }
export interface Foe { name: string; team: { id: string; lv: number; enh: number }[]; pts: number; mul: number }
export type QK = 'stage' | 'arena' | 'summon' | 'enhance' | 'daily' | 'friend' | 'tower' | 'raid';
export interface Save {
  v: number; name: string; lv: number; xp: number; gold: number; wax: number; gwax: number; fp: number; honor: number; ticket: number; keys: number; keyT: number; mons: Owned[]; gear: Gear[]; uid: number; team: (number | 0)[]; stars: number[]; pity: number; dex: string[]; dexGot: number[];
  day: string; q: Partial<Record<QK, number>>; qGot: string[]; stat: Record<string, number>; achGot: string[]; attend: { n: number; day: string }; friends: Friend[]; arena: { pts: number; left: number; foes: Foe[]; best: number; streak: number; gift: string }; raid: { lv: number; hp: number; left: number }; tower: { best: number; left: number }; daily: { left: Record<Dungeon, number> }; free: Record<string, string>;
  set: { bgm: number; sfx: number; q: 'auto' | 'high' | 'mid' | 'low'; auto: boolean; speed: number; shake: boolean; cine: boolean }; story: string[]; tut: number; seen: Record<string, 1>; made: number;
}
const FRIENDS: [string, string][] = [['밀랍장이 토비', 'ironmarta'], ['양초가게 린', 'rosaline'], ['종루지기 한스', 'bellwarden'], ['유랑악사 페넬', 'brasswyn'], ['약초꾼 이다', 'nettlejen'], ['방앗간 고르디', 'gildmole'], ['등대지기 마레', 'tidenun'], ['수습기사 엘로', 'graymane'], ['필경사 우고', 'hexpot'], ['사냥꾼 베르', 'duskjester'], ['유리공 소피', 'stagprior'], ['무덤지기 라프', 'barrowlord']];
const FOE_NAMES = ['검은 깃 용병단', '포도주 상인 조합', '서쪽 문 수비대', '떠돌이 결투사', '은촛대 형제회', '물레방아 자경단', '왕실 사냥꾼', '세 고개 산적단', '붉은 장갑 길드', '새벽 순례단', '종탑 도박사들', '바람개비 극단', '늪지 마녀회', '모루 형제단', '별점 치는 노파'];
export const QUESTS: { k: QK; n: number; text: string; gold?: number; wax?: number; fp?: number; keys?: number }[] = [
  { k: 'stage', n: 5, text: '모험 5번 클리어하기', wax: 10 }, { k: 'friend', n: 3, text: '친구 3번 부르기', fp: 60 }, { k: 'enhance', n: 3, text: '몬스터나 장비 3번 강화하기', gold: 4000 }, { k: 'summon', n: 1, text: '몬스터 소환하기', wax: 5 }, { k: 'arena', n: 2, text: '팀 대전 2번 치르기', wax: 10 }, { k: 'daily', n: 1, text: '요일 던전 다녀오기', keys: 10 }, { k: 'tower', n: 1, text: '무한의 탑 도전하기', gold: 5000 }, { k: 'raid', n: 1, text: '레이드 도전하기', wax: 10 },
];
export const ACHS: { k: string; name: string; text: (n: number) => string; at: number[]; wax: number }[] = [
  { k: 'clear', name: '봉인사의 발자국', text: (n) => `모험 ${n}번 클리어`, at: [10, 50, 150, 400, 1000], wax: 10 }, { k: 'stars', name: '별을 모으는 손', text: (n) => `별 ${n}개 모으기`, at: [30, 90, 180, 300, 450, 540], wax: 25 }, { k: 'dex', name: '서약 수집가', text: (n) => `몬스터 ${n}종 만나기`, at: [8, 16, 26, 36, 44], wax: 25 },
  { k: 'enh', name: '불 앞의 끈기', text: (n) => `몬스터 강화 ${n}번 성공`, at: [5, 25, 80, 200], wax: 15 }, { k: 'fuse', name: '두 서약을 하나로', text: (n) => `합성 ${n}번 하기`, at: [1, 5, 15, 40], wax: 25 }, { k: 'summon', name: '인장을 뜯는 자', text: (n) => `몬스터 ${n}마리 소환`, at: [10, 60, 200, 500], wax: 15 },
  { k: 'boss', name: '왕관 사냥', text: (n) => `지역 보스 ${n}번 쓰러뜨리기`, at: [1, 6, 20, 60], wax: 20 }, { k: 'arenaWin', name: '광장의 이름', text: (n) => `팀 대전 ${n}승`, at: [3, 20, 60, 150], wax: 20 }, { k: 'tower', name: '끝없는 계단', text: (n) => `무한의 탑 ${n}층 도달`, at: [5, 15, 30, 50, 80], wax: 20 }, { k: 'raidKill', name: '첨탑을 내린 자', text: (n) => `오르간테 ${n}번 토벌`, at: [1, 5, 15], wax: 30 }, { k: 'gearMax', name: '대장장이의 친구', text: (n) => `장비 ${n}개 +10 달성`, at: [1, 6, 15], wax: 25 },
];
export const ATTEND: { text: string; l: Partial<Loot> & { keys?: number } }[] = [{ text: '금화 5,000', l: { gold: 5000 } }, { text: '밀랍 30', l: { wax: 30 } }, { text: '열쇠 20', l: { keys: 20 } }, { text: '우정 120', l: { fp: 120 } }, { text: '고급 소환권', l: { ticket: 1 } }, { text: '금화 15,000', l: { gold: 15000 } }, { text: '밀랍 80', l: { wax: 80 } }, { text: '황금 밀랍 5', l: { gwax: 5 } }, { text: '열쇠 30', l: { keys: 30 } }, { text: '금화 30,000', l: { gold: 30000 } }, { text: '우정 240', l: { fp: 240 } }, { text: '밀랍 100', l: { wax: 100 } }, { text: '고급 소환권 2장', l: { ticket: 2 } }, { text: '4성 이상 확정 소환', l: { mons: ['*4'] } }];
export const dayKey = (t: number) => { const d = new Date(t); return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`; };
export const axpNeed = (lv: number) => 45 + lv * 16;
export const DEX_STEPS = [5, 10, 15, 20, 25, 30, 35, 40, 44];

export class Game {
  s: Save; r: Rng; onChange: () => void = () => {};
  constructor(save: Save | null, public now: () => number = Date.now, seed = (Date.now() ^ 0x5bd1e995) >>> 0) { this.r = new Rng(seed); this.s = save ?? this.fresh(); this.migrate(); this.tick(); }
  private fresh(): Save { return { v: 1, name: '견습 봉인사', lv: 1, xp: 0, gold: 6000, wax: 60, gwax: 0, fp: 60, honor: 0, ticket: 0, keys: KEY_CAP, keyT: this.now(), mons: [], gear: [], uid: 1, team: [0, 0, 0], stars: [], pity: 0, dex: [], dexGot: [], day: '', q: {}, qGot: [], stat: {}, achGot: [], attend: { n: 0, day: '' }, friends: FRIENDS.map(([name, id], i) => ({ name, id, k: 0.9 + (i % 5) * 0.12, sent: '', used: 0 })), arena: { pts: 1000, left: 5, foes: [], best: 1000, streak: 0, gift: '' }, raid: { lv: 1, hp: 1, left: 3 }, tower: { best: 0, left: 3 }, daily: { left: { gold: 2, xp: 2, gear: 2 } }, free: {}, set: { bgm: 0.55, sfx: 0.8, q: 'auto', auto: true, speed: 1, shake: true, cine: true }, story: [], tut: 0, seen: {}, made: this.now() }; }
  /** 빠진 항목을 채워 옛 저장도 열리게 한다. 없는 몬스터 id는 버린다. */
  private migrate() { const f = this.fresh() as unknown as Record<string, unknown>, s = this.s as unknown as Record<string, unknown>; for (const k of Object.keys(f)) if (s[k] === undefined) s[k] = f[k]; else if (f[k] && typeof f[k] === 'object' && !Array.isArray(f[k])) s[k] = { ...(f[k] as object), ...(s[k] as object) }; this.s.mons = this.s.mons.filter((m) => MON[m.id]); this.s.team = this.s.team.map((u) => (this.mon(u) ? u : 0)); }
  uid = () => this.s.uid++;
  mon(u: number) { return this.s.mons.find((m) => m.uid === u); }
  gearOf(u: number) { return this.s.gear.filter((g) => g.on === u); }
  bump(k: string, n = 1) { this.s.stat[k] = (this.s.stat[k] ?? 0) + n; }
  quest(k: QK, n = 1) { this.s.q[k] = (this.s.q[k] ?? 0) + n; }

  /** 열쇠 충전과 날짜 갱신 */
  tick() {
    const s = this.s, t = this.now(); if (s.keyT > t) s.keyT = t; if (s.keys >= KEY_CAP) s.keyT = t; else { const n = Math.floor((t - s.keyT) / KEY_MS); if (n > 0) { s.keys = Math.min(KEY_CAP, s.keys + n); s.keyT += n * KEY_MS; } } const d = dayKey(t); if (s.day !== d) { s.day = d; s.q = {}; s.qGot = []; s.arena.left = Math.max(s.arena.left, 5); s.raid.left = 3; s.tower.left = 3; s.daily.left = { gold: 2, xp: 2, gear: 2 }; }
  }
  keyWait() { return this.s.keys >= KEY_CAP ? 0 : KEY_MS - (this.now() - this.s.keyT); }

  /* ── 능력치 ── */
  dexBonus(): Partial<Stats> { const n = this.s.dex.length, step = DEX_STEPS.filter((x) => n >= x).length, b: Partial<Stats> = { atk: step * 0.02, hp: step * 0.02 }; const els: Element[] = ['fire', 'water', 'wood', 'light', 'dark']; b.elem = els.filter((e) => PLAYABLE.filter((m) => m.el === e).every((m) => this.s.dex.includes(m.id))).length * 0.05; return b; }
  bonus(team = this.s.team): Partial<Stats> { const ids = team.map((u) => this.mon(u)?.id).filter((x): x is string => !!x), b = teamBonus(ids), d = this.dexBonus(); for (const k of Object.keys(d) as (keyof Stats)[]) b[k] = (b[k] ?? 0) + d[k]!; return b; }
  stats(o: Owned, inTeam = true) { return ownedStats(o, this.gearOf(o.uid), inTeam && this.s.team.includes(o.uid) ? this.bonus() : this.dexBonus()); }
  power(o: Owned) { return power(this.stats(o)); }
  teamMons() { return this.s.team.map((u) => this.mon(u)).filter((m): m is Owned => !!m); }
  teamPower() { return this.teamMons().reduce((a, m) => a + this.power(m), 0); }
  /** 적 능력치와 같은 잣대로 잰 팀의 성장 배율 */
  teamGauge() { const t = this.teamMons(); if (!t.length) return 1; return t.reduce((a, m) => { const s = this.stats(m), b = statsOf(MON[m.id], 1, 0), k = 1.5 ** (MON[m.id].star - 1), dps = (x: Stats) => x.atk * (1 + x.crit * (x.critDmg - 1)) * (1 + x.haste); return a + Math.sqrt((dps(s) / (dps(b) / k)) * (s.hp / (1 - s.def) / (b.hp / (1 - b.def) / k))); }, 0) / t.length; }

  /* ── 얻고 쓰기 ── */
  addMon(id: string, lv = 1) { const o: Owned = { uid: this.uid(), id, lv, xp: 0, enh: 0, limit: 0, born: this.now() }; this.s.mons.push(o); const fresh = !this.s.dex.includes(id); if (fresh) { this.s.dex.push(id); this.s.stat.dex = this.s.dex.length; } return { o, fresh }; }
  gain(l: Partial<Loot> & { keys?: number }) { const s = this.s, r: { mons: { o: Owned; fresh: boolean }[] } = { mons: [] }; s.gold += l.gold ?? 0; s.wax += l.wax ?? 0; s.gwax += l.gwax ?? 0; s.fp += l.fp ?? 0; s.honor += l.honor ?? 0; s.ticket += l.ticket ?? 0; s.keys += l.keys ?? 0; for (const id of l.mons ?? []) r.mons.push(this.addMon(id.startsWith('*') ? this.r.pick(byStar(+id[1])).id : id)); for (const g of l.gear ?? []) { if (s.gear.length < GEAR_CAP) s.gear.push(g); else s.gold += gearSell(g); } return r; }
  pay(k: 'gold' | 'wax' | 'gwax' | 'fp' | 'honor' | 'keys' | 'ticket', n: number) { if (this.s[k] < n) return false; this.s[k] -= n; if (k === 'keys' && this.s.keys + n >= KEY_CAP && this.s.keys < KEY_CAP) this.s.keyT = this.now(); return true; }
  accountXp(n: number) { const s = this.s; let up = 0; s.xp += n; while (s.xp >= axpNeed(s.lv)) { s.xp -= axpNeed(s.lv); s.lv++; up++; s.keys = Math.max(s.keys, KEY_CAP); s.wax += 5; } return up; }
  teamXp(xp: number) { return this.teamMons().map((m) => { const from = m.lv, up = addXp(m, xp); return { uid: m.uid, from, to: m.lv, up }; }); }

  /* ── 모험 ── */
  starsAt(n: number) { return this.s.stars[n] ?? 0; }
  unlocked(d: number, r: number, i: number) { const n = stageNo(d, r, i); return n === 0 || this.starsAt(n - 1) > 0; }
  furthest() { let n = 0; while (n < 180 && this.starsAt(n) > 0) n++; return Math.min(179, n); }
  startStage(d: number, i: number) { return this.pay('keys', keyCost(d, i)); }
  finishStage(d: number, n: number, stars: number, loot: Loot) { const old = this.starsAt(n), first = old === 0; if (stars > old) { loot.wax += (stars - old) * starWax(d); this.s.stars[n] = stars; for (let i = 0; i < this.s.stars.length; i++) this.s.stars[i] ??= 0; this.s.stat.stars = this.s.stars.reduce((a, b) => a + (b ?? 0), 0); } this.bump('clear'); if (n % 10 === 9) this.bump('boss'); this.quest('stage'); const xp = this.teamXp(loot.xp), got = this.gain(loot), up = this.accountXp(loot.axp); return { first, xp, got, up }; }

  /* ── 육성 ── */
  canFeed(m: Owned) { return !m.lock && !this.s.team.includes(m.uid); }
  private consume(uids: number[]) { for (const u of uids) for (const g of this.gearOf(u)) g.on = undefined; this.s.mons = this.s.mons.filter((m) => !uids.includes(m.uid)); }
  enhance(u: number, mats: number[]) { const t = this.mon(u), ms = mats.map((x) => this.mon(x)).filter((m): m is Owned => !!m && this.canFeed(m) && m.uid !== u); if (!t || !ms.length || t.enh >= 5 || !this.pay('gold', enhCost(t, ms.length))) return null; const ok = enhance(t, ms, this.r); this.consume(ms.map((m) => m.uid)); this.quest('enhance'); if (ok) this.bump('enh'); return ok; }
  fuse(a: number, b: number) { const x = this.mon(a), y = this.mon(b); if (!canFuse(x, y) || !this.pay('gold', fuseCost(MON[x!.id].star))) return null; const id = fuseResult(x!, y!, this.r), slot = this.s.team.findIndex((u) => u === a || u === b); this.s.team = this.s.team.map((u) => (u === a || u === b ? 0 : u)); this.consume([a, b]); this.bump('fuse'); const g = this.addMon(id); if (slot >= 0) this.s.team[slot] = g.o.uid; return g; }
  limit(a: number, b: number) { const t = this.mon(a), m = this.mon(b); if (!t || !m || !canLimit(t, m) || !this.canFeed(m) || !this.pay('gwax', limitWax(t, m))) return false; t.limit++; this.consume([b]); return true; }
  sell(uids: number[]) { let g = 0; const ok = uids.filter((u) => { const m = this.mon(u); if (!m || !this.canFeed(m)) return false; g += monSell(m); return true; }); this.consume(ok); this.s.gold += g; return g; }
  equip(gid: number, u: number | null) { const g = this.s.gear.find((x) => x.uid === gid); if (!g) return; if (u) for (const o of this.gearOf(u)) if (o.slot === g.slot) o.on = undefined; g.on = u ?? undefined; }
  /** 남는 장비 중 가장 좋은 것으로 채운다 */
  autoEquip(u: number) { const o = this.mon(u); if (!o) return; for (const slot of ['weapon', 'armor', 'charm'] as Slot[]) { let best: Gear | null = null, bp = -1; for (const g of this.s.gear) if (g.slot === slot && (!g.on || g.on === u)) { const keep = this.gearOf(u).filter((x) => x.slot !== slot), p = power(ownedStats(o, [...keep, g], this.dexBonus())); if (p > bp) { bp = p; best = g; } } if (best) this.equip(best.uid, u); } }
  enhGear(gid: number) { const g = this.s.gear.find((x) => x.uid === gid); if (!g || g.enh >= 10 || !this.pay('gold', gearCost(g))) return null; const ok = this.r.next() < gearChance(g.enh); if (ok) { g.enh++; if (g.enh === 10) this.bump('gearMax'); } this.quest('enhance'); return ok; }
  sellGear(ids: number[]) { let n = 0; this.s.gear = this.s.gear.filter((g) => { if (ids.includes(g.uid) && !g.on && !g.lock) { n += gearSell(g); return false; } return true; }); this.s.gold += n; return n; }

  /* ── 소환 ── */
  summonPrice(b: Banner, n: 1 | 10): { k: 'gold' | 'wax' | 'fp' | 'ticket'; v: number } { if (b === 'premium' && n === 1 && this.s.ticket > 0) return { k: 'ticket', v: 1 }; if (b === 'premium') return { k: 'wax', v: n === 10 ? COST.premium10 : COST.premium }; if (b === 'normal') return { k: 'gold', v: COST.normal * n }; return { k: 'fp', v: COST.friend * n }; }
  freeSummon(b: Banner) { return b === 'normal' && this.s.free.normal !== dayKey(this.now()); }
  summon(b: Banner, n: 1 | 10) {
    if (this.s.mons.length + n > MON_CAP) return 'full' as const; if (n === 1 && this.freeSummon(b)) this.s.free.normal = dayKey(this.now()); else { const p = this.summonPrice(b, n); if (!this.pay(p.k, p.v)) return 'poor' as const; } const out: { o: Owned; fresh: boolean }[] = [];
    for (let i = 0; i < n; i++) { const floor = n === 10 && i === 9 && b === 'premium' && !out.some((x) => MON[x.o.id].star >= 4) ? 4 : 0, q = summonOnce(b, this.r, this.s.pity, floor); if (b === 'premium') this.s.pity = q.star === 6 ? 0 : this.s.pity + 1; out.push(this.addMon(q.id)); } this.bump('summon', n); this.quest('summon'); return out;
  }

  /* ── 친구 ── */
  friendLv(f: Friend) { const g = gauge(this.furthest()) * f.k * 1.15, star = MON[f.id].star; const base = 1.5 ** (star - 1); return clamp(Math.round(1 + (g / base / 1.24 - 1) / 0.055), 3, 50); }
  /** 친구 레벨이 50을 넘어야 할 만큼 진행하면 남는 몫을 배율로 준다. */
  friendStats(f: Friend) { const lv = this.friendLv(f), s = statsOf(MON[f.id], lv, 3), k = Math.max(1, (gauge(this.furthest()) * f.k * 1.15) / growth(MON[f.id].star, lv, 3)); s.atk *= k; s.hp *= k; return s; }
  friendReady(f: Friend) { return this.now() - f.used >= FRIEND_CD; }
  useFriend(i: number) { const f = this.s.friends[i]; if (!f) return; f.used = this.now(); this.s.fp += 10; this.quest('friend'); }
  sendFriend(i: number) { const f = this.s.friends[i], d = dayKey(this.now()); if (!f || f.sent === d) return false; f.sent = d; this.s.fp += 5; return true; }

  /* ── 팀 대전 ── */
  makeFoes() { const a = this.s.arena, base = Math.max(1, this.teamGauge()), names = [...FOE_NAMES]; a.foes = [0.82, 0.97, 1.13].map((k, i) => { const pts = Math.max(800, Math.round(a.pts + [-70, 10, 95][i] + this.r.range(-20, 20))), g = base * k * (1 + tierOf(a.pts) * 0.02), star = clamp(Math.round(1 + Math.log(g / 1.6) / Math.log(1.62)), 1, 6), nm = names.splice(this.r.int(0, names.length - 1), 1)[0], team: Foe['team'] = [], used: string[] = []; for (let j = 0; j < 3; j++) { const st = clamp(star + (j === 2 && this.r.chance(0.5) ? -1 : 0), 1, 6), id = this.r.pick(byStar(st).filter((m) => !used.includes(m.id))).id; used.push(id); const enh = clamp(Math.round(star - 1), 0, 5), lv = clamp(Math.round(1 + (g / 1.5 ** (st - 1) / (1 + 0.08 * enh) - 1) / 0.055), 1, 30); team.push({ id, lv, enh }); } const real = team.reduce((x, m) => x + 1.5 ** (MON[m.id].star - 1) * (1 + 0.055 * (m.lv - 1)) * (1 + 0.08 * m.enh), 0) / 3; return { name: nm, team, pts, mul: clamp(g / real, 0.6, 4) }; }); return a.foes; }
  foeStats(f: Foe) { return f.team.map((m) => { const s = statsOf(MON[m.id], m.lv, m.enh, [], teamBonus(f.team.map((x) => x.id))); s.atk *= f.mul; s.hp *= f.mul; return s; }); }
  finishArena(i: number, win: boolean) { const a = this.s.arena, f = a.foes[i], exp = 1 / (1 + 10 ** ((f.pts - a.pts) / 400)), d = Math.round((win ? 1 - exp : -exp) * 44) + (win ? 4 : 2); const before = tierOf(a.pts); a.pts = Math.max(800, a.pts + d); a.best = Math.max(a.best, a.pts); a.streak = win ? a.streak + 1 : 0; const l = noLoot(); l.gold = Math.round((win ? 1400 : 500) * (1 + gauge(this.furthest()) * 0.12)); l.honor = (win ? 30 : 10) + (win ? Math.min(20, a.streak * 4) : 0); l.axp = 10; const up = tierOf(a.pts) > before; if (up) l.wax = TIERS[tierOf(a.pts)].wax; if (win) this.bump('arenaWin'); this.quest('arena'); this.gain(l); this.accountXp(l.axp); this.makeFoes(); return { d, l, up }; }

  /* ── 요일 던전 ── */
  openDungeons() { const d = new Date(this.now()).getDay(); return (Object.keys(DUNGEONS) as Dungeon[]).filter((k) => DUNGEONS[k].days.includes(d)); }

  /* ── 임무와 도감 ── */
  questDone(i: number) { return (this.s.q[QUESTS[i].k] ?? 0) >= QUESTS[i].n; }
  claimQuest(i: number) { const q = QUESTS[i], id = String(i); if (!this.questDone(i) || this.s.qGot.includes(id)) return null; this.s.qGot.push(id); const l = { ...noLoot(), gold: q.gold ?? 0, wax: q.wax ?? 0, fp: q.fp ?? 0, keys: q.keys ?? 0 }; this.gain(l); return l; }
  allQuest() { return QUESTS.every((_, i) => this.s.qGot.includes(String(i))) && !this.s.qGot.includes('all'); }
  claimAll() { if (!this.allQuest()) return null; this.s.qGot.push('all'); const l = { ...noLoot(), wax: 40 }; this.gain(l); return l; }
  achNext(a: (typeof ACHS)[number]) { const i = a.at.findIndex((_, k) => !this.s.achGot.includes(a.k + k)); return i < 0 ? null : { i, need: a.at[i], have: this.s.stat[a.k] ?? 0, wax: a.wax * (i + 1) }; }
  claimAch(a: (typeof ACHS)[number]) { const n = this.achNext(a); if (!n || n.have < n.need) return null; this.s.achGot.push(a.k + n.i); const l = { ...noLoot(), wax: n.wax }; this.gain(l); return l; }
  dexReady() { return DEX_STEPS.filter((n) => this.s.dex.length >= n && !this.s.dexGot.includes(n)); }
  claimDex() { const r = this.dexReady(); if (!r.length) return null; this.s.dexGot.push(...r); const l = { ...noLoot(), wax: r.length * 30 }; this.gain(l); return l; }
  canAttend() { return this.s.attend.day !== dayKey(this.now()); }
  attend() { if (!this.canAttend()) return null; const a = ATTEND[this.s.attend.n % ATTEND.length]; this.s.attend.n++; this.s.attend.day = dayKey(this.now()); return { a, got: this.gain({ ...a.l }) }; }
  badges() { return { quest: QUESTS.some((_, i) => this.questDone(i) && !this.s.qGot.includes(String(i))) || this.allQuest() || ACHS.some((a) => { const n = this.achNext(a); return !!n && n.have >= n.need; }), dex: this.dexReady().length > 0, summon: this.freeSummon('normal') || this.s.ticket > 0 || this.s.wax >= COST.premium10, attend: this.canAttend(), friend: this.s.friends.some((f) => f.sent !== dayKey(this.now())) }; }
}
