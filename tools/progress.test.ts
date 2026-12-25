/// <reference types="node" />
import { writeFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { Game } from '../src/game/state';
import { manage } from '../src/game/bot';
import { stageRun, towerRun, raidRun, arenaRun, dailyRun, DAILY_TIERS, Run } from '../src/game/run';
import { mobMul, gauge } from '../src/data/stages';
const sim = (r: Run) => { while (!r.sim.over && r.sim.t < 400) r.sim.step(1 / 30); return r; };
test('진행 봇이 처음부터 악몽까지 간다', { timeout: 280000 }, () => {
  let T = new Date(2026, 0, 5, 10).getTime(); const G = new Game(null, () => T, +(process.env.SEED ?? 42)); G.gain({ mons: ['kilnmaw', 'squirebun', 'moldcap'] }); const log: string[] = []; let runs = 0, days = 1, keysT = 0, battle = 0, fails = 0; const mark = new Map<number, string>(); const t0 = Date.now(); void mobMul;
  while (G.furthest() < 179 || !G.starsAt(179)) {
    if (Date.now() - t0 > +(process.env.LIMIT ?? 100) * 1000) break; G.tick(); manage(G); const n = G.furthest(), d = Math.floor(n / 60), r = Math.floor((n % 60) / 10), s = n % 10, tg = G.teamGauge(), need = gauge(n), ready = tg > need * 0.88;
    const m = ready ? n : (() => { let k = n; while (k > 0 && gauge(k) > tg * 1.1) k--; return Math.min(k, n - 1 < 0 ? 0 : n - 1); })(), D = Math.floor(m / 60), R = Math.floor((m % 60) / 10), S = m % 10;
    const cost = 1 + D + (S === 9 ? 1 : 0); if (G.s.keys < cost) { days++; T += 86400e3; G.tick(); for (let i = 0; i < 3; i++) sim(raidRun(G, 0)).finish(); G.s.raid.left = 0; sim(towerRun(G, [], 0)).finish(); for (const k of G.openDungeons()) for (let i = 0; i < 2; i++) { let t = 0; while (t + 1 < DAILY_TIERS.length && gauge(DAILY_TIERS[t + 1]) < tg) t++; sim(dailyRun(G, k, t, 0)).finish(); } for (let i = 0; i < 5; i++) { G.makeFoes(); sim(arenaRun(G, 1)).finish(); } continue; }
    G.startStage(D, S); const q = sim(stageRun(G, D, R, S, runs % 12)); battle += q.sim.t; const res = q.finish(); runs++; if (!res.win) fails++; void keysT; void d; void r; void s; if (n % 10 === 9 && res.win && m === n && !mark.has(n)) { const line = `n${n} runs ${runs} days ${days} hours ${(battle / 3600).toFixed(1)} gauge ${tg.toFixed(1)}/${need.toFixed(1)} lv ${G.s.lv} gold ${G.s.gold} wax ${G.s.wax} fails ${fails} stars ${G.teamMons().map((x) => `${x.id}${x.lv}+${x.enh}L${x.limit}`).join(' ')} mons ${G.s.mons.length} gear ${G.teamMons().map((x) => G.gearOf(x.uid).map((g) => g.star + '+' + g.enh).join(',')).join('|')} tower ${G.s.tower.best} raid ${G.s.raid.lv} pts ${G.s.arena.pts} fuse ${G.s.stat.fuse ?? 0}`; mark.set(n, line); log.push(line); }
  }
  const out = (x: string) => { console.log(x); if (process.env.OUT) writeFileSync(process.env.OUT, x); }; out(log.join('\n') + `\nEND n=${G.furthest()} runs=${runs} days=${days} hours=${(battle / 3600).toFixed(1)}`); if (process.env.OUT) writeFileSync(process.env.OUT + '.json', JSON.stringify(G.s)); expect(G.furthest()).toBeGreaterThan(20);
});
