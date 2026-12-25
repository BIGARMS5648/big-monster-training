/// <reference types="node" />
import { writeFileSync } from 'node:fs';
import { test } from 'vitest';
import { MON, byStar } from '../src/data/monsters';
import { gauge, keyCost } from '../src/data/stages';
import { towerLoot } from '../src/game/rewards';
import { DAILY_TIERS, raidGauge, raidRun, dailyRun, arenaRun, stageRun, Run } from '../src/game/run';
import { ACHS, Game } from '../src/game/state';
import { canFuse, enhChance, enhCost, enhMatChance, fuseCost, gearCost } from '../src/logic/growth';
import { levelCap } from '../src/logic/stats';
import type { Owned } from '../src/logic/types';
/* 전투를 전투력 비교로 갈음해 몇 달치 성장을 몇 초에 본다. PLAY는 하루에 도는 판 수. */
const PLAY = +(process.env.PLAY ?? 60), DAYS = +(process.env.DAYS ?? 120), star = (o: Owned) => MON[o.id].star, worth = (o: Owned) => star(o) * 100 + o.enh * 6 + o.lv * 0.6 + o.limit * 20;
const force = (r: Run, win: boolean, t: number) => { r.sim.t = t; r.sim.win = win; return r.finish(); };
function run(seed: number) {
  let T = new Date(2026, 0, 5, 10).getTime(); const G = new Game(null, () => T, seed), s = G.s, out: string[] = [], got = { pull: 0, six: 0 }, mark: Record<string, number> = {}; G.gain({ mons: ['kilnmaw', 'squirebun', 'moldcap'] }); let runs = 0, sec = 0;
  const set = (t: Owned[]) => { s.team = [t[0]?.uid ?? 0, t[1]?.uid ?? 0, t[2]?.uid ?? 0]; }, best = () => { const o = [...s.mons].sort((a, b) => worth(b) - worth(a)), r: Owned[] = []; for (const m of o) if (r.length < 3 && !r.some((x) => x.id === m.id)) r.push(m); return r; };
  const push = () => { set(best()); for (const m of G.teamMons()) G.autoEquip(m.uid); return G.teamGauge(); };
  const farm = () => { const b = best()[0], o = s.mons.filter((m) => m.uid !== b.uid && !(m.lv >= levelCap(m))), pick: Owned[] = []; if (b.lv < levelCap(b)) { /* 아직 크는 중 */ } for (let k = 5; k >= 1 && pick.length < 2; k--) { const c = o.filter((m) => star(m) === k), full = s.mons.filter((m) => m.uid !== b.uid && star(m) === k).length; if (full >= 2) for (const m of c.sort((x, y) => worth(y) - worth(x))) if (pick.length < 2 && m.id !== b.id && !pick.some((x) => x.id === m.id)) pick.push(m); } if (pick.length < 2) for (const m of best()) if (pick.length < 2 && m.uid !== b.uid && !pick.some((x) => x.id === m.id)) pick.push(m); set([b, ...pick]); for (const g of s.gear) if (g.on && g.on !== b.uid) g.on = undefined; G.autoEquip(b.uid); const save = s.team; s.team = [b.uid, 0, 0]; const g = G.teamGauge(); s.team = save; return g * 0.82; };
  const grow = () => {
    if (G.freeSummon('normal')) G.summon('normal', 1); while (s.wax >= 270) { const r = G.summon('premium', 10); if (typeof r === 'string') break; got.pull += 10; got.six += r.filter((x) => star(x.o) === 6).length; } while (s.ticket > 0 && typeof G.summon('premium', 1) !== 'string') got.pull++; while (s.fp >= 60 && s.mons.length < 170) G.summon('friend', 1); while (s.gold > 60000 + 9000 * star(best()[0]) && s.mons.length < 150) G.summon('normal', 1);
    G.attend(); for (let i = 0; i < 8; i++) G.claimQuest(i); G.claimAll(); G.claimDex(); s.friends.forEach((_, i) => G.sendFriend(i)); for (const a of ACHS) while (G.claimAch(a));
    set(best()); const keep = new Set(best().map((m) => m.uid));
    for (let k = 1; k < 6; k++) for (let j = 0; j < 4; j++) { const f = s.mons.filter((m) => star(m) === k && m.lv >= 30 && m.enh >= 5).sort((a, b) => +keep.has(a.uid) - +keep.has(b.uid)); if (f.length >= 2 && canFuse(f[0], f[1]) && s.gold >= fuseCost(k)) G.fuse(f[0].uid, f[1].uid); }
    // 강화: 팀, 그다음 합성 재료로 다 자란 몬스터
    const tg = [...best(), ...s.mons.filter((m) => m.lv >= 30 && star(m) < 6).sort((a, b) => star(b) - star(a))]; for (const t of tg) { let guard = 0; while (t.enh < 5 && s.mons.includes(t) && guard++ < 30) { const need = [...s.mons].filter((m) => m !== t && G.canFeed(m) && !keep.has(m.uid) && m.lv < 10 && !m.enh && star(m) <= star(t) && (star(m) < 4 || star(m) < star(t) - 0 && s.mons.filter((x) => star(x) === star(m)).length > 6)).sort((a, b) => star(a) - star(b)); const use: Owned[] = []; for (const m of need.reverse()) if (use.length < 5 && enhChance(t, use) < 0.95 && enhMatChance(t, m) > 0.03) use.push(m); if (!use.length || enhChance(t, use) < 0.25 || s.gold < enhCost(t, use.length)) break; G.enhance(t.uid, use.map((m) => m.uid)); } }
    for (const m of best()) { for (const g of G.gearOf(m.uid)) while (g.enh < 10 && s.gold > gearCost(g) * 5) G.enhGear(g.uid); if (star(m) === 6 && m.lv >= levelCap(m)) for (const x of s.mons.filter((y) => star(y) === 6 && !keep.has(y.uid))) if (G.limit(m.uid, x.uid)) break; }
    G.sellGear(s.gear.filter((g) => !g.on).sort((a, b) => b.star - a.star).slice(25).map((g) => g.uid)); if (s.mons.length > 185) G.sell(s.mons.filter((m) => G.canFeed(m) && star(m) <= 2 && m.lv < 5).slice(0, 40).map((m) => m.uid));
  };
  const line = (d: number, x: string) => out.push(`${x} ${d}일 판${runs} ${(sec / 3600).toFixed(0)}시간 n${G.furthest()} 배율${push().toFixed(1)}/${gauge(G.furthest()).toFixed(1)} Lv${s.lv} 금${Math.round(s.gold / 1000)}k 밀랍${s.wax} 소환${got.pull}(6성${got.six}) 합성${s.stat.fuse ?? 0} 팀${G.teamMons().map((m) => `${star(m)}성${m.lv}+${m.enh}L${m.limit}`).join(' ')} 장비${G.teamMons().map((m) => G.gearOf(m.uid).map((g) => g.star).join('')).join('/')} 탑${s.tower.best} 레이드${s.raid.lv}`);
  for (let d = 1; d <= DAYS && !G.starsAt(179); d++) {
    if (d > 1) T += 86400e3; G.tick(); s.keys = Math.max(s.keys, 60) + 60;
    for (let i = 0; i < PLAY; i++) {
      grow(); const n = G.furthest(), f = farm(), save = [...s.team], pg = push(), need = gauge(n); let m = n, win = true, tg = pg; if (pg < need * 0.86) { s.team = save; farm(); tg = f; m = n - 1; while (m > 0 && gauge(m) > f * 1.12) m--; m = Math.max(0, Math.min(n - 1, m)); } const D = Math.floor(m / 60), S = m % 10; if (s.keys < keyCost(D, S)) break; G.startStage(D, S); const t = 50 * Math.min(2.4, Math.max(0.55, gauge(m) / tg)) + (S === 9 ? 30 : 0); win = tg > gauge(m) * 0.8; force(stageRun(G, D, Math.floor((m % 60) / 10), S, i % 12), win, tg > gauge(m) * 1.02 ? 40 : 400); runs++; sec += t + 12;
      const nn = G.furthest(); for (const [k, v] of [['1지역', 10], ['3지역', 30], ['보통', 60], ['어려움 절반', 90], ['어려움', 120], ['악몽 절반', 150]] as const) if (nn >= v && !mark[k]) { mark[k] = d; line(d, k); }
    }
    push(); const tg = G.teamGauge(); if (G.furthest() >= 5) { const fl = Math.floor(Math.log(tg / 0.85 / 0.8) / Math.log(1.072)); for (let j = 0; j < 1; j++) { const l = towerLoot(Math.max(0, fl), s.tower.best, tg, 1); s.tower.best = Math.max(s.tower.best, fl); s.stat.tower = s.tower.best; G.teamXp(l.xp); G.gain(l); G.accountXp(l.axp); G.quest('tower'); sec += 240; } }
    if (G.furthest() >= 15) for (let j = 0; j < 3; j++) { const r = raidRun(G, 0), L = s.raid.lv, dealt = Math.min(s.raid.hp, 0.42 * (tg / raidGauge(L)) ** 1.6); (r.sim as never as { __d: number }).__d = dealt; const h = s.raid.hp; s.raid.hp = h; r.sim.spawn('cathedrake', 0, 0, { boss: true } as never, 1 as never); const b = r.sim.units.find((u) => u.opt.boss)!; b.hp = b.stats.hp * (h - dealt); r.finish(); sec += 95; }
    if (G.furthest() >= 8) for (const k of G.openDungeons()) for (let j = 0; j < 2; j++) { let t = 0; while (t + 1 < DAILY_TIERS.length && gauge(DAILY_TIERS[t + 1]) < tg) t++; force(dailyRun(G, k, t, 0), true, 60); sec += 60; }
    if (G.furthest() >= 3) for (let j = 0; j < 5; j++) { G.makeFoes(); force(arenaRun(G, 1), G.r.chance(0.7), 60); sec += 60; }
    if (d % 20 === 0) line(d, '  …');
  }
  line(0, G.starsAt(179) ? '악몽 완료' : '중단'); void byStar; if (process.env.OUT) writeFileSync(`${process.env.OUT}_${seed}.json`, JSON.stringify(s)); return out;
}
test('성장 속도', { timeout: 100000 }, () => { const o: string[] = []; for (const sd of (process.env.SEEDS ?? '42,7').split(',')) o.push(`── ${sd}`, ...run(+sd)); if (process.env.OUT) writeFileSync(process.env.OUT + '.txt', o.join('\n')); });
