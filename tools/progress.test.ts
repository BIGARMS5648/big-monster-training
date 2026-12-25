/// <reference types="node" />
import { writeFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { MON } from '../src/data/monsters';
import { gauge, keyCost } from '../src/data/stages';
import { keeper } from '../src/game/bot';
import { DAILY_TIERS, Run, arenaRun, dailyRun, raidRun, stageRun, towerRun } from '../src/game/run';
import { Game } from '../src/game/state';
/** 봇이 처음부터 악몽 끝까지 모든 전투를 실제로 치른다. PLAY는 하루에 도는 판 수, READY는 도전을 시작할 권장 전투력 비율, LIMIT은 쓸 시간(초). */
const PLAY = +(process.env.PLAY ?? 60), READY = +(process.env.READY ?? 0.88), sim = (r: Run) => { while (!r.sim.over && r.sim.t < 400) r.sim.step(1 / 30); return r; };
test('진행 봇이 처음부터 악몽까지 간다', { timeout: 280000 }, () => {
  let T = new Date(2026, 0, 5, 10).getTime(); const G = new Game(null, () => T, +(process.env.SEED ?? 42)), s = G.s, K = keeper(G), log: string[] = [], t0 = Date.now(), mark = new Set<number>(), left = () => Date.now() - t0 < +(process.env.LIMIT ?? 55) * 1000; G.gain({ mons: ['kilnmaw', 'squirebun', 'moldcap'] }); let runs = 0, fails = 0, hard = 0, sec = 0, day = 1;
  const row = (x: string) => log.push(`${x} ${day}일 판${runs} ${(sec / 3600).toFixed(1)}시간 배율${K.push().toFixed(1)}/${gauge(G.furthest()).toFixed(1)} 짐${fails}(도전 중 ${hard}) Lv${s.lv} 금${Math.round(s.gold / 1000)}k 밀랍${s.wax} 소환${K.got.pull}(6성${K.got.six}) 합성${s.stat.fuse ?? 0} 몬스터${s.mons.length} 팀${G.teamMons().map((m) => `${MON[m.id].star}성${m.lv}+${m.enh}L${m.limit}`).join(' ')} 탑${s.tower.best} 레이드${s.raid.lv} 대전${s.arena.pts}`);
  const go = (r: Run) => { sim(r); sec += r.sim.t + 12; return r.finish(); };
  for (; !G.starsAt(179) && left(); day++) {
    if (day > 1) T += 86400e3; G.tick(); s.keys = Math.max(s.keys, 60) + 60;
    for (let i = 0; i < PLAY && left(); i++) {
      K.grow(); const n = G.furthest(), f = K.farm(), save = [...s.team], pg = K.push(); let m = n; if (pg < gauge(n) * READY) { s.team = save; K.farm(); m = n - 1; while (m > 0 && gauge(m) > f * 0.95) m--; m = Math.max(0, Math.min(n - 1, m)); }
      const D = Math.floor(m / 60), S = m % 10; if (s.keys < keyCost(D, S) || !G.startStage(D, S)) break; const q = go(stageRun(G, D, Math.floor((m % 60) / 10), S, i % 12)); runs++; if (!q.win) { fails++; if (m === n) hard++; }
      const nn = G.furthest(); if (nn % 10 === 0 && nn && !mark.has(nn)) { mark.add(nn); row(`${Math.floor(nn / 60)}-${(nn % 60) / 10}`); }
    }
    K.push(); const tg = G.teamGauge(), n = G.furthest(); if (n >= 5) go(towerRun(G, [], 0)); if (n >= 15) for (let i = 0; i < 3; i++) go(raidRun(G, 0)); if (n >= 8) for (const k of G.openDungeons()) for (let i = 0; i < 2; i++) { let t = 0; while (t + 1 < DAILY_TIERS.length && gauge(DAILY_TIERS[t + 1]) < tg) t++; go(dailyRun(G, k, t, 0)); } if (n >= 3) for (let i = 0; i < 5; i++) { G.makeFoes(); go(arenaRun(G, 1)); }
  }
  row(G.starsAt(179) ? '악몽 완료' : '시간 끝'); console.log(log.join('\n')); if (process.env.OUT) { writeFileSync(process.env.OUT, log.join('\n')); writeFileSync(process.env.OUT + '.json', JSON.stringify(s)); } expect(G.furthest()).toBeGreaterThan(20);
});
