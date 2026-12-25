/// <reference types="node" />
import { test } from 'vitest';
import { MON, PLAYABLE } from '../src/data/monsters';
import { gauge } from '../src/data/stages';
import { Rng } from '../src/core/math';
import { Run, stageRun } from '../src/game/run';
import { Game } from '../src/game/state';
/** 권장 전투력에 견준 팀의 세기마다 승률, 별, 시간을 본다. 팀은 그 무렵 흔한 등급에서 고르고 능력치를 비율에 맞춘다. HP, AT로 적을 바꿔 볼 수 있다. */
test('권장 전투력 곡선', { timeout: 110000 }, () => {
  const HP = +(process.env.HP ?? 1), AT = +(process.env.AT ?? 1), N = +(process.env.N ?? 8), ratios = [0.55, 0.65, 0.75, 0.85, 1, 1.2], rows: string[] = ['단계      ' + ratios.map((r) => String(r).padStart(16)).join('')];
  for (const n of (process.env.AT_STAGES ?? '3,9,14,24,29,39,49,59,74,89,104,119,137,149,164,179').split(',').map(Number)) {
    const st = n < 10 ? 2 : n < 25 ? 3 : n < 50 ? 4 : n < 110 ? 5 : 6, cells = ratios.map((q) => {
      let w = 0, stars = 0, t = 0; for (let i = 0; i < N; i++) {
        const R = new Rng(n * 97 + i * 13 + 5), G = new Game(null, () => 1.8e12, i + 1), pool = PLAYABLE.filter((m) => m.star === st), pick = (f: (r: string) => boolean) => R.pick(pool.filter((m) => f(m.role)).length ? pool.filter((m) => f(m.role)) : pool).id, ids = [pick((r) => r === 'fighter' || r === 'guard'), pick((r) => r === 'mage' || r === 'ranger'), pick((r) => (i % 2 ? r === 'healer' : r !== 'healer'))];
        G.gain({ mons: ids }); G.s.team = G.s.mons.slice(-3).map((m) => m.uid); G.s.stars = Array.from({ length: n }, () => 3); const k = (q * gauge(n)) / G.teamGauge(), r: Run = stageRun(G, Math.floor(n / 60), Math.floor((n % 60) / 10), n % 10, i % 8); for (const u of r.sim.sides[0]!.units) { u.stats.atk *= k; u.stats.hp *= k; u.hp = u.stats.hp; } r.sim.mul.hp *= HP; r.sim.mul.atk *= AT;
        while (!r.sim.over && r.sim.t < 400) r.sim.step(1 / 30); const z = r.finish(); w += z.win ? 1 : 0; stars += z.stars ?? 0; t += r.sim.t;
      } return `${Math.round((w / N) * 100)}%/${(stars / N).toFixed(1)}/${Math.round(t / N)}초`.padStart(16); });
    rows.push(`${String(n).padEnd(4)}${st}성 ` + cells.join(''));
  }
  console.log(rows.join('\n')); void MON;
});
