/// <reference types="node" />
import { writeFileSync } from 'node:fs';
import { test } from 'vitest';
import { MON, byStar } from '../src/data/monsters';
import { gauge, keyCost } from '../src/data/stages';
import { towerLoot } from '../src/game/rewards';
import { DAILY_TIERS, raidGauge, raidRun, dailyRun, arenaRun, stageRun, Run } from '../src/game/run';
import { Game } from '../src/game/state';
import { keeper } from '../src/game/bot';
import type { Owned } from '../src/logic/types';
/* 전투를 전투력 비교로 갈음해 몇 달치 성장을 몇 초에 본다. PLAY는 하루에 도는 판 수. */
const PLAY = +(process.env.PLAY ?? 60), DAYS = +(process.env.DAYS ?? 120), star = (o: Owned) => MON[o.id].star;
const force = (r: Run, win: boolean, t: number) => { r.sim.t = t; r.sim.win = win; return r.finish(); };
function run(seed: number) {
  let T = new Date(2026, 0, 5, 10).getTime(); const G = new Game(null, () => T, seed), s = G.s, out: string[] = [], mark: Record<string, number> = {}; G.gain({ mons: ['kilnmaw', 'squirebun', 'moldcap'] }); let runs = 0, sec = 0;
  const { got, push, farm, grow } = keeper(G);
  const line = (d: number, x: string) => out.push(`${x} ${d}일 판${runs} ${(sec / 3600).toFixed(0)}시간 n${G.furthest()} 배율${push().toFixed(1)}/${gauge(G.furthest()).toFixed(1)} Lv${s.lv} 금${Math.round(s.gold / 1000)}k 밀랍${s.wax} 소환${got.pull}(6성${got.six}) 합성${s.stat.fuse ?? 0} 팀${G.teamMons().map((m) => `${star(m)}성${m.lv}+${m.enh}L${m.limit}`).join(' ')} 장비${G.teamMons().map((m) => G.gearOf(m.uid).map((g) => g.star).join('')).join('/')} 탑${s.tower.best} 레이드${s.raid.lv}`);
  for (let d = 1; d <= DAYS && !G.starsAt(179); d++) {
    if (d > 1) T += 86400e3; G.tick(); s.keys = Math.max(s.keys, 60) + 60;
    for (let i = 0; i < PLAY; i++) {
      grow(); const n = G.furthest(), f = farm(), save = [...s.team], pg = push(), need = gauge(n); let m = n, win = true, tg = pg; if (pg < need * 0.86) { s.team = save; farm(); tg = f; m = n - 1; while (m > 0 && gauge(m) > f * 0.95) m--; m = Math.max(0, Math.min(n - 1, m)); } const D = Math.floor(m / 60), S = m % 10; if (s.keys < keyCost(D, S)) break; G.startStage(D, S); const t = 50 * Math.min(2.4, Math.max(0.55, gauge(m) / tg)) + (S === 9 ? 30 : 0); win = tg > gauge(m) * 0.8; force(stageRun(G, D, Math.floor((m % 60) / 10), S, i % 12), win, tg > gauge(m) * 1.02 ? 40 : 400); runs++; sec += t + 12;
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
