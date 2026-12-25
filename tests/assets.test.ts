/// <reference types="node" />
import { readFileSync, existsSync } from 'node:fs';
import { expect, test } from 'vitest';
import { THEMES } from '../src/art/themes';
import { SHARE } from '../src/art/props';
import { MONSTERS, MON } from '../src/data/monsters';
import { Sim } from '../src/battle/sim';
import { arenaLevel } from '../src/battle/level';
import { mobStats } from '../src/data/stages';
import { statsOf } from '../src/logic/stats';
const json = (f: string) => { const b = readFileSync(f); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };
const names = (t: string) => new Set<string>((json(`public/props/${t}.glb`).nodes as { name: string }[]).map((n) => n.name.replace(/_\d+$/, '')));
test('모든 지역의 소품이 GLB에 들어 있다', () => {
  const miss: string[] = []; for (const [k, th] of Object.entries(THEMES)) { const have = names(SHARE[k] ?? k); for (const [n] of [...th.near_, ...th.mid, ...th.tall, ...th.inner, ...th.clutter]) if (!have.has(n)) miss.push(`${k}:${n}`); } expect(miss).toEqual([]);
});
test('공용 소품', () => { const c = names('common'); for (const n of ['gatepost', 'gatewax', 'gateseal', 'arrow', 'dagger', 'chest', 'altar', 'podium', ...['fire', 'water', 'wood', 'light', 'dark'].map((e) => `spike_${e}`)]) expect(c.has(n), n).toBe(true); });
test('규칙이 재생하는 동작이 모든 몬스터 GLB에 있다', () => {
  const miss = new Set<string>();
  for (const m of MONSTERS) {
    const f = `public/models/${m.id}.glb`; expect(existsSync(f), m.id).toBe(true); const g = json(f), have = new Set((g.animations as { name: string }[]).map((x) => x.name)); expect(g.skins?.length, m.id).toBeGreaterThan(0);
    const S = new Sim(arenaLevel('arena', 3, 9), 5, { hp: 1e6, atk: 1e-6, lv: 1 }, mobStats), used = new Set(['idle', 'run', 'hit', 'stun', 'die', 'win', 'leap']); S.waves = (w) => (w ? [] : [{ id: 'puddlet' }, { id: 'puddlet' }]); S.maxWave = 9;
    S.addSide(0, [{ id: m.id, stats: statsOf(m, 30, 0), lv: 30 }], { auto: true, human: false, x: 0, z: 0, yaw: 0 }); const play = S.hero.play.bind(S.hero); S.hero.play = (c: string, d = 0) => { play(c, d); used.add(S.hero.clip); };
    for (let i = 0; i < 60 * 14; i++) { if (i === 200) S.useSkill(S.hero, 0); if (i === 420) S.useSkill(S.hero, 1); S.step(1 / 60); }
    if (m.boss) { const B = new Sim(arenaLevel('arena', 3, 9), 5, { hp: 1e6, atk: 1e-6, lv: 1 }, mobStats); B.waves = (w) => (w ? [] : [{ id: m.id, boss: true }]); B.maxWave = 9; B.addSide(0, [{ id: 'puddlet', stats: { ...statsOf(MON.puddlet, 30, 0), hp: 1e9 }, lv: 30 }], { auto: true, human: false, x: 0, z: 0, yaw: 0 }); for (let i = 0; i < 60 * 60; i++) { B.step(1 / 60); for (const u of B.units) if (u.opt.boss) used.add(u.clip); } }
    for (const c of used) if (!have.has(c)) miss.add(`${m.id}:${c}`);
  } expect([...miss]).toEqual([]);
});
