import { MON } from '../../data/monsters';
import { DIFF, REGIONS, gauge, keyCost, stageNo, stageRooms } from '../../data/stages';
import { starWax, gearStar, stageGold, stageXp } from '../../game/rewards';
import { stageRun } from '../../game/run';
import { Rng } from '../../core/math';
import { App, Params, bg, head, pic } from '../app';
import { cost, h, icon, monTile, portrait, ribbon, seal, short, stars } from '../dom';
import { friendPick, recLine, teamStrip } from './shared';

const WIDE = [[7, 76], [17, 50], [28, 72], [38, 45], [49, 69], [59, 42], [69, 68], [79, 44], [90, 70], [90, 25]], TALL = [[17, 91], [47, 85], [78, 77], [52, 68], [20, 60], [47, 51], [78, 43], [50, 35], [20, 27], [55, 13]];
function way(P: number[][]) { let d = `M${P[0]}`; for (let i = 0; i < P.length - 1; i++) { const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], e = P[Math.min(P.length - 1, i + 2)]; d += `C${b[0] + (c[0] - a[0]) / 6},${b[1] + (c[1] - a[1]) / 6} ${c[0] - (e[0] - b[0]) / 6},${c[1] - (e[1] - b[1]) / 6} ${c[0]},${c[1]}`; } return d; }

export function adventure(a: App, p: Params) {
  const G = a.G, far = G.furthest(), d: number = (p.d ??= Math.floor(far / 60)), r: number = (p.r ??= Math.floor((far % 60) / 10)), R = REGIONS[r], P = a.portrait ? TALL : WIDE, got = (x: number, dd = d) => R && Array.from({ length: 10 }, (_, i) => G.starsAt(stageNo(dd, x, i))).reduce((m, v) => m + v, 0);
  const regs = h('.regs.sc', { role: 'tablist', 'aria-label': '지역', 'data-sc': 'regs' }, REGIONS.map((x, i) => { const ok = G.unlocked(d, i, 0); return h('button', { role: 'tab', 'aria-selected': String(i === r), disabled: !ok, style: `background-image:url("${bg(x.id)}")`, onclick: () => a.swap('adventure', { d, r: i }) }, h('span', h('b', x.name), ok ? h('small', `별 ${got(i)}/30`) : h('small', '잠김'))); }));
  const node = (i: number) => { const n = stageNo(d, r, i), st = G.starsAt(n), ok = G.unlocked(d, r, i), boss = i === 9; return h('button.node', { class: `${st ? 'done' : ''} ${ok ? '' : 'shut'} ${ok && !st ? 'now' : ''} ${boss ? 'boss' : ''}`, style: `left:${P[i][0]}%;top:${P[i][1]}%`, disabled: !ok, 'aria-label': `${r + 1}-${i + 1} ${R.stages[i]}${ok ? `, 별 ${st}개` : ', 잠김'}`, onclick: () => sheet(a, d, r, i) }, h('i.nd', boss ? [portrait(R.boss), h('i.nf')] : ok ? String(i + 1) : icon('lock')), ok || boss ? stars(st, 3) : null); };
  const map = h('.map', { style: `background-image:url("${bg(R.id)}")` }); map.innerHTML = `<svg class="way" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="${way(P)}" fill="none" stroke="#3a1c30" stroke-width="13" stroke-linecap="round" vector-effect="non-scaling-stroke" opacity=".7"/><path d="${way(P)}" fill="none" stroke="#ffe08a" stroke-width="6" stroke-linecap="round" stroke-dasharray="1 13" vector-effect="non-scaling-stroke"/></svg>`; map.append(...P.map((_, i) => node(i)));
  const diff = h('.seg', { role: 'group', 'aria-label': '난이도' }, DIFF.map((t, i) => h('button', { 'aria-pressed': String(i === d), disabled: !G.unlocked(i, 0, 0), title: G.unlocked(i, 0, 0) ? '' : `${DIFF[i - 1]}을 모두 클리어하면 열립니다`, style: G.unlocked(i, 0, 0) ? '' : 'opacity:.45', onclick: () => a.swap('adventure', { d: i, r: G.unlocked(i, r, 0) ? r : 0 }) }, t)));
  if (p.s !== undefined) { const s = p.s; p.s = undefined; window.setTimeout(() => sheet(a, d, r, s), 60); }
  return h('.screen', pic(R.id), head(a, '모험', ['keys', 'gold', 'wax'], a.portrait ? null : diff), a.portrait ? h('div', { style: 'padding-bottom:.5rem;text-align:center' }, diff) : null, h('.bd.adv', regs, map));
}
/** 스테이지 안내와 출발 준비 */
function sheet(a: App, d: number, r: number, s: number) {
  const G = a.G, R = REGIONS[r], n = stageNo(d, r, s), rooms = stageRooms(d, r, s), ids = [...new Set(rooms.flatMap((x) => x.ids.flat().map((m) => m.id)))], key = keyCost(d, s), st = G.starsAt(n), pool = [...R.mobs, ...(d ? R.elites : [])].filter((id, i, l) => l.indexOf(id) === i && MON[id].star <= 2 + d + (s === 9 ? 1 : 0)), gs = Array.from({ length: 24 }, (_, i) => gearStar(n + (s === 9 ? 10 : 0), new Rng(i + 1))), p: { friend?: number } = {}; let close = () => {};
  const rep = h('button.btn.q.sm', { 'aria-pressed': 'false', onclick: () => { a.repeat = !a.repeat; upd(); } }), upd = () => { rep.replaceChildren(icon(a.repeat ? 'check' : 'auto'), a.repeat ? '계속 반복 켜짐' : '계속 반복'); rep.setAttribute('aria-pressed', String(a.repeat)); }; a.repeat = false; upd();
  close = a.modal(() => h('div', ribbon(`${r + 1}-${s + 1} ${R.stages[s]}`), h('.row.center', { style: 'gap:.5rem' }, h('b', DIFF[d]), h('span', { style: 'font-size:1.4rem' }, stars(st, 3))),
    h('.sc.col', h('.two2', h('.col', h('div', h('h3', '만나는 적'), h('.foes', { style: 'margin-top:.4rem' }, ids.map((id) => monTile({ id }, { note: MON[id].boss ? '보스' : undefined })))), h('div', h('h3', '얻을 수 있는 것'), h('.in.row', { style: 'margin-top:.3rem;gap:.3rem 1rem' }, cost('gold', `${short(stageGold(n) * (s === 9 ? 1.6 : 1))}쯤`), cost('xp', `경험 ${short(stageXp(n))}`), cost('weapon', `${Math.min(...gs) === Math.max(...gs) ? '' : `${Math.min(...gs)}~`}${Math.max(...gs)}성 장비`), st < 3 ? cost('wax', `첫 별마다 ${starWax(d)}`) : null), h('.foes', { style: 'margin-top:.5rem' }, pool.map((id) => monTile({ id }))))), h('.col', recLine(a, gauge(n)), h('div', h('h3', '우리 팀'), h('div', { style: 'margin-top:.4rem' }, teamStrip(a))), friendPick(a, p)))),
    h('.row', rep, seal('출발', () => { const e = enter(a, d, r, s, p.friend ?? -1); if (typeof e === 'string') return a.toast(e, true); close(); void a.fight(e); }, { cost: cost('keys', key, G.s.keys < key) }))), { wide: true }); void close;
}
/** 열쇠를 내고 전투를 만든다. 낼 수 없으면 까닭을 돌려준다. */
export function enter(a: App, d: number, r: number, s: number, friend: number) {
  const G = a.G; if (!G.teamMons().length) return '팀에 몬스터가 없습니다'; if (G.s.mons.length >= 200) return '몬스터가 200마리입니다. 합성하거나 놓아 준 뒤 떠나세요'; if (!G.startStage(d, s)) return '열쇠가 모자랍니다. 3분마다 하나씩 생깁니다'; const f = friend >= 0 && G.friendReady(G.s.friends[friend]) ? friend : -1, run = stageRun(G, d, r, s, f);
  a.stack = [{ k: 'lobby', p: {} }, { k: 'adventure', p: { d, r } }]; a.again = () => enter(a, d, r, s, friend); const n = stageNo(d, r, s) + 1; if (n < 180) run.next = () => { const D = Math.floor(n / 60), Rr = Math.floor((n % 60) / 10); a.stack = [{ k: 'lobby', p: {} }, { k: 'adventure', p: { d: D, r: Rr, s: n % 10 } }]; a.leave(); }; return run;
}
