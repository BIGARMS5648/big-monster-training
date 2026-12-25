/** 자동전투 밸런스 점검. 기대 성장 단계의 팀으로 각 구간을 돌려 승률과 시간을 본다. */
import { it } from 'vitest';
import { Sim } from '../src/battle/sim'; import { pathLevel, arenaLevel } from '../src/battle/level';
import { gauge, mobMul, mobStats, stageNo, stageRooms } from '../src/data/stages';
import { PLAYABLE, MON, byStar } from '../src/data/monsters'; import { growth, statsOf, teamBonus } from '../src/logic/stats'; import { Rng } from '../src/core/math';
const plan: [number, number, number, number][] = [[0, 1, 1, 0], [2, 1, 6, 0], [4, 1, 11, 1], [9, 1, 24, 3], [14, 2, 14, 2], [19, 2, 26, 3], [29, 3, 22, 3], [39, 4, 20, 2], [49, 4, 30, 4], [59, 5, 20, 2], [75, 5, 30, 4], [89, 6, 20, 3], [119, 6, 30, 5], [149, 6, 40, 5], [179, 6, 50, 5]];
export function run(team: string[], n: number, lv: number, enh: number, seed: number, gearK: number) {
  const [d, r, s] = [Math.floor(n / 60), Math.floor((n % 60) / 10), n % 10], b = teamBonus(team), sim = new Sim(pathLevel('x', n * 7 + 3, stageRooms(d, r, s)), seed, mobMul(n), mobStats);
  sim.addSide(0, team.map((id) => { const q = statsOf(MON[id], lv, enh, [], b); q.atk *= gearK; q.hp *= gearK; return { id, stats: q, lv }; }), { auto: true, human: true, x: 0, z: 0, yaw: Math.PI }); let k = 0; while (sim.over < 1 && k++ < 60 * 240) sim.step(1 / 30); return { win: sim.win, t: sim.t, hp: sim.hpFrac(0), dead: sim.deaths };
}
it('balance', () => {
  const rows: string[] = []; for (const [n, st, lv, enh] of plan) { const R = new Rng(n + 5), gk = 1 + Math.min(0.75, n * 0.007); let w = 0, t = 0, hp = 0, dd = 0; const N = 14; for (let i = 0; i < N; i++) { const p = byStar(st), team = [0, 1, 2].map(() => R.pick(p).id), o = run(team, n, lv, enh, i + 1, gk); w += +o.win; t += o.t; hp += o.hp; dd += o.dead; } rows.push(`${String(n).padStart(4)} ${st}★${lv}+${enh} G=${gauge(n).toFixed(1)} P=${(growth(st, lv, enh) * gk).toFixed(1)} win ${w}/${N} t=${(t / N).toFixed(0)}s hp=${(hp / N).toFixed(2)} dead=${(dd / N).toFixed(1)}`); } console.log(rows.join('\n'));
}, 100000);
it('roles', () => {
  const rows = PLAYABLE.map((m) => { let t = 0, w = 0; const g = growth(m.star, 20, 2), n = 24; const N = 6; for (let i = 0; i < N; i++) { const sim = new Sim(pathLevel('x', i * 7 + 3, stageRooms(0, 2, 4)), i + 1, { hp: g, atk: g * 0.62, lv: 10 }, mobStats); sim.addSide(0, [0, 1, 2].map(() => ({ id: m.id, stats: statsOf(m, 20, 2), lv: 20 })), { auto: true, human: true, x: 0, z: 0, yaw: 3 }); let k = 0; while (sim.over < 1 && k++ < 30 * 200) sim.step(1 / 30); t += sim.t; w += +sim.win; } void n; return { id: m.id, s: `${m.star}★ ${m.role.padEnd(8)}${m.id.padEnd(14)} ${w}/${N} ${(t / N).toFixed(0)}s`, t: t / N }; }).sort((a, b) => a.t - b.t); console.log(rows.map((r) => r.s).join('\n')); void arenaLevel; void stageNo;
}, 100000);
