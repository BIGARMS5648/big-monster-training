import * as THREE from 'three';
import { BattleView } from '../src/view/battle';
import { Sim } from '../src/battle/sim';
import { pathLevel, arenaLevel } from '../src/battle/level';
import { stageRooms, mobMul, mobStats, REGIONS } from '../src/data/stages';
import { MON } from '../src/data/monsters';
import { loadModels } from '../src/art/model';
import { loadProps } from '../src/art/props';
import { statsOf } from '../src/logic/stats';
/** 자동전투를 빠르게 돌리다 정해진 시각들의 화면을 바둑판으로 남긴다 */
const q = new URLSearchParams(location.search), rg = +(q.get('r') ?? 0), st = +(q.get('s') ?? 4), team = (q.get('team') ?? 'solarian,pyrelisk,glacielle').split(','), at = (q.get('at') ?? '6,8,10,12,14,16').split(',').map(Number), cols = +(q.get('cols') ?? 3), n = rg * 10 + st;
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(innerWidth, innerHeight); r.autoClear = false; document.body.append(r.domElement); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; const rows = Math.ceil(at.length / cols), w = innerWidth / cols, h = innerHeight / rows;
const L = pathLevel(REGIONS[rg].id, 7 + n, stageRooms(0, rg, st)), g = +(q.get('g') ?? 1), S = new Sim(L, 5, mobMul(n), mobStats); const lv = +(q.get('lv') ?? 10); S.addSide(0, team.map((id) => ({ id, stats: statsOf(MON[id], lv, 0), lv })), { auto: true, human: true, x: 0, z: 0, yaw: Math.PI, friend: { def: MON.gargrim, stats: statsOf(MON.gargrim, lv, 0), lv } }); void g; void arenaLevel;
await Promise.all([loadProps(REGIONS[rg].id), loadModels([...team, 'gargrim', ...L.rooms.flatMap((x) => x.waves.flat().map((m) => m.id))])]);
const V = new BattleView(S, REGIONS[rg].id, { shadows: true, low: false, density: 1 }); V.resize(w, h); r.setScissorTest(true); let i = 0, t = 0; const skip = +(q.get('skip') ?? 0); const ev: Record<string, number> = {}; V.onEvent = (e) => { ev[e.e] = (ev[e.e] ?? 0) + 1; };
if (q.get('room')) { const k = +q.get('room')!; for (let j = 0; j < k; j++) { L.gates[j].open = true; } S.room = k - 0; const R = L.rooms[k]; S.hero.x = R.x; S.hero.z = R.z; if (L.gates[k]) L.gates[k].open = true; }
while (t < skip && !S.over) { S.step(1 / 60); t += 1 / 60; } t = 0; const T0 = performance.now(); let frames = 0;
while (i < at.length) { V.frame(1 / 60); t += 1 / 60; frames++; if (t >= at[i]) { const x = (i % cols) * w, y = innerHeight - (Math.floor(i / cols) + 1) * h; r.setViewport(x, y, w, h); r.setScissor(x, y, w, h); r.clear(); r.render(V.scene, V.cam); i++; } }
console.warn('CPU ms/frame', ((performance.now() - T0) / frames).toFixed(2), 'calls', r.info.render.calls, 'tris', r.info.render.triangles, JSON.stringify(ev), 'over', S.over, S.win); document.title = 'done';
