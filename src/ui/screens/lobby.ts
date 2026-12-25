import { MON } from '../../data/monsters';
import { DIFF, REGIONS } from '../../data/stages';
import { ELNAME } from './shared';
import { ROLE } from '../../data/types';
import { TIERS, tierOf } from '../../game/rewards';
import { ATTEND, COST, QUESTS, axpNeed } from '../../game/state';
import { enhMatChance, fuseCost, isMaxed } from '../../logic/growth';
import { App, bg, lootRow, resBar } from '../app';
import { Kid, bar, dot, elIcon, face, h, icon, josa, monTile, num, portrait, ribbon, roleIcon, seal, stars } from '../dom';

/** 모드가 열리는 시점: 처음부터 센 스테이지 수 */
export const OPEN: Record<string, [number, string]> = { arena: [3, '1-3'], tower: [5, '1-5'], daily: [8, '1-8'], raid: [15, '2-5'] };
export const isOpen = (a: App, k: string) => a.G.starsAt(OPEN[k][0] - 1) > 0;

/** 지금 가장 도움이 되는 일 하나. 할 일이 없으면 다음 스테이지를 가리킨다. */
function todo(a: App): { t: string; s: string; ic: string; f: () => void } | null {
  const G = a.G, s = G.s, full = s.mons.filter((m) => isMaxed(m) && !m.lock && MON[m.id].star < 6), pair = full.find((m) => full.some((x) => x !== m && MON[x.id].star === MON[m.id].star)); if (!G.starsAt(0)) return null; const st = pair ? MON[pair.id].star : 0;
  if (pair && s.gold >= fuseCost(st)) return { t: '합성할 수 있습니다', s: `다 키운 ${st}성 둘로 ${st + 1}성 만들기`, ic: 'fusion', f: () => a.go('fusion', { a: pair.uid, b: full.find((x) => x !== pair && MON[x.id].star === st)!.uid }) };
  if (G.badges().quest) return { t: '임무 보상이 있습니다', s: '받지 않은 보상 받기', ic: 'quests', f: () => a.go('quests', { t: QUESTS.some((_, i) => G.questDone(i) && !s.qGot.includes(String(i))) || G.allQuest() ? 'day' : 'ach' }) };
  if (s.wax >= COST.premium10 && s.mons.length < 190) return { t: '열 번 소환할 수 있습니다', s: '밀랍을 충분히 모았습니다', ic: 'summon', f: () => a.go('summon', {}) };
  const e = G.teamMons().find((m) => m.enh < 5 && s.mons.filter((x) => G.canFeed(x) && MON[x.id].star <= MON[m.id].star && x.lv < 10 && enhMatChance(m, x) > 0.1).length >= 3); if (e) return { t: `${josa(MON[e.id].name, '을', '를')} 강화할 수 있습니다`, s: '쓰지 않는 몬스터를 재료로 쓰기', ic: 'enhance', f: () => a.go('detail', { uid: e.uid, tab: 'enh' }) };
  const bare = G.teamMons().find((m) => (['weapon', 'armor', 'charm'] as const).some((k) => !G.gearOf(m.uid).some((g) => g.slot === k) && s.gear.some((g) => g.slot === k && !g.on))); if (bare) return { t: `${MON[bare.id].name}의 장비 자리가 비었습니다`, s: '가방의 장비 끼우기', ic: 'gear', f: () => a.go('detail', { uid: bare.uid, tab: 'gear' }) };
  return null;
}
export function lobby(a: App) {
  const G = a.G, s = G.s, b = G.badges(), n = G.furthest(), d = Math.floor(n / 60), r = Math.floor((n % 60) / 10), i = n % 10, R = REGIONS[r], done = G.starsAt(179) > 0, lead = G.teamMons()[0]; void a.show3d({ k: 'team' }, a.portrait ? 0 : -0.12, a.portrait ? -0.1 : 0.02);
  const btn = (k: string, t: string, on: boolean, f?: () => void, cls = '') => h('button', { class: cls, onclick: f ?? (() => a.go(k)) }, icon(k), h('span', t), on && dot());
  const gate = (k: string, bgk: string, t: string, sub: string, on = false) => { const ok = isOpen(a, k); return h('button.gate', { class: ok ? '' : 'shut', style: `background-image:url("${bg(bgk)}")`, onclick: () => (ok ? a.go(k) : a.toast(`보통 ${OPEN[k][1]}을 클리어하면 열립니다`)) }, icon(ok ? k : 'lock'), h('span', h('b', t), h('small', ok ? sub : `${OPEN[k][1]} 클리어 후 열림`)), ok && on && dot()); };
  const el = h('.lobby', h('button.acct', { onclick: () => a.go('settings'), 'aria-label': '계정과 설정' }, face(lead?.id ?? 'squirebun'), h('span.lvb', String(s.lv)), h('span.nm', h('b', s.name), bar(s.xp / axpNeed(s.lv), 'xp'))), resBar(a, ['keys', 'gold', 'wax']),
    h('.side', btn('attend', '출석', b.attend, () => attend(a)), btn('quests', '임무', b.quest), btn('dex', '도감', b.dex), btn('friends', '친구', b.friend), btn('settings', '설정', false)),
    h('.mid', ((q) => q && h('button.todo', { onclick: q.f }, icon(q.ic), h('span', q.t, h('small', q.s))))(todo(a)), h('.pw', h('span', '팀 전투력'), num(G.teamPower()), h('button.btn.y.sm', { onclick: () => a.go('mons') }, '팀 편성'))),
    h('.play', h('button.gate.main', { style: `background-image:url("${bg(R.id)}")`, onclick: () => a.go('adventure', { d, r }) }, h('.por0', portrait(R.boss)), icon('map'), h('span', h('b', '모험'), h('small', done ? '모든 봉인을 되찾았습니다' : `${DIFF[d]} ${r + 1}-${i + 1} ${R.stages[i]}`))), gate('tower', 'tower', '무한의 탑', `최고 ${s.tower.best}층`, s.tower.left > 0), gate('arena', 'arena', '팀 대전', TIERS[tierOf(s.arena.pts)].name, s.arena.left > 0), gate('raid', 'cathedral', '레이드', `토벌 ${s.raid.lv}단계`, s.raid.left > 0), gate('daily', 'vault', '요일 던전', `오늘 ${G.openDungeons().length}곳 열림`)),
    h('nav.dock', btn('mons', '몬스터', false), btn('gear', '장비', false), btn('summon', '소환', b.summon, undefined, 'hot'), btn('fusion', '합성', false), btn('shop', '상점', false)));
  if (b.attend && n > 0 && !attended) { attended = true; window.setTimeout(() => { if (a.here?.k === 'lobby' && !a.battle && G.canAttend()) attend(a); }, 500); } return el;
}
let attended = false;
/** 첫 동료 고르기 */
export function starter(a: App, p: { id?: string }) {
  const L = ['kilnmaw', 'gildmole', 'tidenun'], id = p.id ?? L[0], d = MON[id]; void a.show3d({ k: 'one', id }, a.portrait ? 0 : -0.18, a.portrait ? -0.2 : 0); const say: Record<string, string> = { kilnmaw: '멀리서 불덩이를 던져 한꺼번에 태웁니다. 몰려드는 적에 강합니다.', gildmole: '앞에서 크게 휘두릅니다. 튼튼하고 다루기 쉽습니다.', tidenun: '동료의 체력을 채웁니다. 오래 버티는 싸움에 강합니다.' };
  return h('.screen.clear', h('.hit', { style: 'position:absolute;inset:0' }), h('.bd', { style: a.portrait ? 'align-items:end' : 'justify-items:end;align-items:center' }, h('.leaf.gilt.col', { style: 'width:min(29rem,100%);margin-top:1.6rem' }, ribbon('첫 동료 고르기'), h('p', '대륙의 서약이 모두 풀렸습니다. 셋 가운데 하나와 먼저 약속하세요. 견습토끼와 곰팡모자도 함께 갑니다.'), h('.slots', L.map((x) => monTile({ id: x }, { on: x === id, click: () => a.swap('starter', { id: x }) }))), h('.in.col', { style: 'gap:.35rem' }, h('.row', h('h2', d.name), stars(d.star)), h('.row', h('span', elIcon(d.el), ` ${ELNAME(d.el)}`), h('span', roleIcon(d.role), ` ${ROLE[d.role]}`)), h('p', say[id])), seal('이 동료와 서약하기', () => { const G = a.G, m = [id, 'squirebun', 'moldcap'].map((x) => G.addMon(x).o); G.s.team = m.map((x) => x.uid); a.save(); a.home(); void a.story(REGIONS[0].intro).then(() => { G.s.story.push('0-0i'); a.go('adventure', { d: 0, r: 0, s: 0 }); }); })))) as HTMLElement;
}
export function attend(a: App) {
  const G = a.G, n = G.s.attend.n % ATTEND.length, can = G.canAttend(); let close = () => {};
  const take = () => { const g = G.attend(); close(); if (g) { a.reward('출석 보상', g.a.l.mons ? {} : g.a.l, g.got.mons.map((m) => ({ id: m.o.id, fresh: m.fresh }))); a.render(); } };
  close = a.modal((c) => h('div', h('h2', '출석'), h('p', { style: 'text-align:center' }, '하루에 한 번 받습니다. 빠진 날이 있어도 이어집니다.'), h('.att', ATTEND.map((x, i) => { const got = i < n, l = x.l as Record<string, any>, k = ['ticket', 'gwax', 'wax', 'keys', 'fp', 'gold'].find((q) => l[q]); return h('div', { class: `${got ? 'got' : ''} ${i === n && can ? 'now' : ''} ${(i + 1) % 7 === 0 ? 'big' : ''}` }, h('b', `${i + 1}일`), icon(l.mons ? 'egg' : k ?? 'chest'), h('small', x.text), got ? h('span.ck', icon('check')) : null); })), h('.row', can ? h('button.btn.g', { onclick: take }, '오늘 보상 받기') : h('button.btn.q', { onclick: c }, '오늘은 받았습니다'))), { wide: true });
}
export const kids = (x: Kid) => x; void lootRow;
