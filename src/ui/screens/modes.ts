import { MON } from '../../data/monsters';
import { gauge } from '../../data/stages';
import { DUNGEONS, Dungeon, TIERS, dungeonLoot, tierOf } from '../../game/rewards';
import { DAILY_TIERS, Run, TOWER_BUFFS, arenaRun, dailyRun, raidGauge, raidHp, raidRun, towerRun } from '../../game/run';
import { Rng } from '../../core/math';
import { power } from '../../logic/stats';
import { App, Params, head, pic } from '../app';
import { Kid, bar, cost, dot, h, icon, monTile, num, panel, seal, short } from '../dom';
import { friendPick, recLine, teamStrip } from './shared';

const ready = (a: App) => (a.G.teamMons().length ? '' : '팀에 몬스터가 없습니다');
/** 시작 함수를 재도전에도 그대로 쓴다. 까닭이 있으면 글로 돌려준다. */
function launch(a: App, f: () => Run | string) { const r = f(); if (typeof r === 'string') return a.toast(r, true); a.repeat = false; a.again = f; void a.fight(r); }
const page = (a: App, t: string, p: string, ...k: Kid[]) => h('.screen', pic(p, true), head(a, t, ['gold', 'wax']), ...k);
const big = (n: string, w = 7) => { const i = icon(n); i.style.cssText += `width:${w}rem;height:${w}rem`; return i; };

export function tower(a: App, p: Params) {
  const G = a.G, T = G.s.tower, B: Set<string> = (p.b ??= new Set<string>()), pay = [...B].length * 1000, start = Math.floor((T.best * 0.6) / 5) * 5;
  return page(a, '무한의 탑', 'tower', h('.bd.two', h('.col.sc.low', h('.navy.row', { style: 'flex-wrap:nowrap;gap:1rem' }, big('tower', 8), h('div', h('h1.out', { style: 'font-size:2.6rem' }, T.best ? `최고 ${T.best}층` : '첫 도전'), h('p', `쓰러질 때까지 오르는 탑입니다. ${start + 1}층에서 시작합니다. 다섯 층마다 밀랍을, 열 층마다 황금 밀랍을 처음 한 번 받습니다.`))), h('h3.out', '오르기 전에 준비하기'), h('.cards', { style: 'grid-template-columns:repeat(auto-fit,minmax(11.5rem,1fr))' }, TOWER_BUFFS.map((b) => h('button.li', { 'aria-pressed': String(B.has(b.id)), class: B.has(b.id) ? 'sel' : '', onclick: () => { if (B.has(b.id)) B.delete(b.id); else B.add(b.id); a.render(); } }, icon(B.has(b.id) ? 'check' : 'plus'), h('span.tx', h('b', b.name), h('small', b.text)), cost('gold', b.cost))))), panel('우리 팀', teamStrip(a), recLine(a, 0.85 * 1.072 ** Math.max(1, start + 1)), friendPick(a, p), h('p.dim', { style: 'text-align:center' }, `오늘 ${T.left}번 남았습니다.`), seal('오르기', () => launch(a, () => { const e = ready(a); if (e) return e; if (T.left < 1) return '오늘은 모두 올랐습니다. 내일 다시 열립니다'; const pr = B.size * 1000; if (G.s.gold < pr) return '금화가 모자랍니다'; G.pay('gold', pr); T.left--; return towerRun(G, [...B], p.friend ?? -1); }), { off: T.left < 1, cost: pay ? cost('gold', pay, G.s.gold < pay) : undefined }))));
}
export function arena(a: App) {
  const G = a.G, A = G.s.arena; if (!A.foes.length) G.makeFoes(); const t = tierOf(A.pts), T = TIERS[t], N = TIERS[t + 1];
  return page(a, '팀 대전', 'arena', h('.bd.sc', { style: 'align-content:start' }, h('.leaf.gilt.row', { style: 'gap:1rem' }, big('arena', 6), h('div', { style: 'flex:1;min-width:12rem' }, h('h1', T.name), h('p', `인장 점수 ${num(A.pts)}${A.streak > 1 ? `, ${A.streak}연승` : ''}`), N ? h('div', bar((A.pts - T.at) / (N.at - T.at)), h('small', `${N.name}까지 ${N.at - A.pts}점, 오르면 밀랍 ${N.wax}`)) : h('small', '가장 높은 인장입니다')), h('div', { style: 'text-align:right' }, h('h3', `오늘 ${A.left}번 남음`), h('button.btn.sm', { onclick: () => { if (!G.pay('gold', 500)) return a.poor('gold'); G.makeFoes(); a.render(); } }, '상대 바꾸기', cost('gold', 500)))), h('.cards', A.foes.map((f, i) => { const pw = G.foeStats(f).reduce((x, s) => x + power(s), 0); return h('.leaf.card', h('.row', h('h2', f.name), h('.sp'), h('span.dim', `인장 점수 ${f.pts}`)), h('.slots', f.team.map((m) => monTile(m))), h('.in.row.center', { style: 'padding:.3rem' }, h('span', '전투력'), h('h3', num(pw)), h('b', { class: pw <= G.teamPower() * 1.05 ? 'good' : 'bad' }, pw <= G.teamPower() * 1.05 ? '해 볼 만합니다' : '강합니다')), h('button.btn.y', { disabled: A.left < 1, onclick: () => launch(a, () => { const e = ready(a); if (e) return e; if (A.left < 1) return '오늘 대전을 모두 치렀습니다'; A.left--; return arenaRun(G, Math.min(i, A.foes.length - 1)); }) }, '대전하기')); })), h('p', { style: 'text-align:center' }, '세 몬스터가 교대하며 90초 동안 겨룹니다. 시간이 다 되면 남은 체력이 많은 쪽이 이깁니다. 이길 때마다 명예를 받아 상점에서 씁니다.')));
}
export function raid(a: App, p: Params) {
  const G = a.G, R = G.s.raid, hp = raidHp(R.lv);
  void a.show3d({ k: 'one', id: 'cathedrake' }, a.portrait ? 0 : -0.2, a.portrait ? -0.15 : 0);
  return h('.screen.clear', h('.hit', { style: 'position:absolute;inset:0;touch-action:none' }), head(a, '레이드', ['gold', 'wax']), h('.bd.two.thru', h('.navy.col', { style: `align-self:${a.portrait ? 'start' : 'end'};gap:.5rem` }, h('.row', h('h1.out', '대성당룡 오르간테'), h('span.newb', `${R.lv}단계`)), bar(R.hp, 'lg wax', `${short(hp * R.hp)} / ${short(hp)}`), h('p', '90초 동안 깎은 체력은 다음 도전까지 남습니다. 쓰러뜨리면 다음 단계가 열리고 황금 밀랍을 많이 받습니다.')),
    panel('우리 팀', teamStrip(a), recLine(a, raidGauge(R.lv) * 1.4), friendPick(a, p), h('p.dim', { style: 'text-align:center' }, `오늘 ${R.left}번 남았습니다.`), seal('토벌 시작', () => launch(a, () => { const e = ready(a); if (e) return e; if (R.left < 1) return '오늘 도전을 모두 썼습니다'; R.left--; return raidRun(G, p.friend ?? -1); }), { off: R.left < 1 }))));
}
const DAY = '일월화수목금토';
export function daily(a: App, p: Params) {
  const G = a.G, open = G.openDungeons(), k: Dungeon = (p.k ??= open[0] ?? 'gold'), D = DUNGEONS[k], can = open.includes(k), tier: number = (p.t ??= Math.max(0, DAILY_TIERS.reduce((m, n, i) => (gauge(n) < G.teamGauge() * 1.05 && G.furthest() >= n ? i : m), 0))), left = G.s.daily.left[k], l = dungeonLoot(k, DAILY_TIERS[tier], new Rng(5), () => 0);
  return page(a, '요일 던전', D.theme, h('.bd.two', h('.col.sc.low', (Object.keys(DUNGEONS) as Dungeon[]).map((x) => { const q = DUNGEONS[x], on = open.includes(x); return h('button.li', { 'aria-pressed': String(x === k), class: `${x === k ? 'sel' : ''} ${on ? '' : 'done'}`, onclick: () => { p.k = x; a.render(); } }, big({ gold: 'gold', xp: 'xp', gear: 'gear' }[x], 5), h('span.tx', h('b', q.name), h('small', q.sub)), h('b', on ? `${G.s.daily.left[x]}번 남음` : q.days.map((d) => DAY[d]).join(', ')), on && G.s.daily.left[x] > 0 && dot()); })), panel(D.name, h('.seg', { style: 'overflow-x:auto;align-self:center;max-width:100%' }, DAILY_TIERS.map((n, i) => { const ok = G.furthest() >= n || G.starsAt(n) > 0; return h('button', { 'aria-pressed': String(i === tier), disabled: !ok, style: ok ? '' : 'opacity:.4', onclick: () => { p.t = i; a.render(); } }, `${i + 1}단계`); })), recLine(a, gauge(DAILY_TIERS[tier])), h('.in.row.center', { style: 'gap:.3rem 1.1rem' }, cost('gold', `${short(l.gold)}`), l.xp ? cost('xp', `경험 ${short(l.xp)}`) : null, l.gear.length ? cost('weapon', '장비 3개') : null), friendPick(a, p), seal('들어가기', () => launch(a, () => { const e = ready(a); if (e) return e; if (!G.openDungeons().includes(k)) return '오늘은 열리지 않는 곳입니다'; if (G.s.daily.left[k] < 1) return '오늘은 모두 다녀왔습니다'; return dailyRun(G, k, tier, p.friend ?? -1); }), { off: !can || left < 1 }), can ? null : h('p.dim', `${D.days.map((d) => DAY[d]).join(', ')}요일에 열립니다.`))));
}
void MON;
