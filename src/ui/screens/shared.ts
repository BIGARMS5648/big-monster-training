import { MON } from '../../data/monsters';
import { gauge } from '../../data/stages';
import { EL, Element, Passive, SkillDef } from '../../data/types';
import type { Owned } from '../../logic/types';
import type { App } from '../app';
import { emptyTile, h, icon, monTile, num, pct } from '../dom';

export const ELNAME = (e: Element) => EL[e].name;
/** 적의 세기를 지금 팀과 같은 잣대의 전투력으로 바꾼다. */
export const recPower = (a: App, g: number) => Math.round((a.G.teamPower() / Math.max(0.1, a.G.teamGauge())) * g);
export function fit(a: App, g: number) { const k = a.G.teamGauge() / g; return k >= 0.95 ? { c: 'good', t: '할 만합니다' } : k >= 0.72 ? { c: 'gold', t: '빠듯합니다' } : { c: 'bad', t: '위험합니다' }; }
export const recLine = (a: App, g: number) => { const f = fit(a, g); return h('.in.row', { style: 'justify-content:center;gap:.3rem .8rem;padding:.4rem .8rem' }, h('span', '권장 전투력'), h('h3', num(recPower(a, g))), h('b', { class: f.c }, f.t)); };
/** 속성 빛깔 둥근 테에 담은 기술 그림 */
export const skIcon = (k: string, e: Element) => h(`span.sg.e-${e}`, icon(k));
export const stageGauge = gauge;
export const teamStrip = (a: App) => h('.slots', { style: 'width:min(19rem,100%);margin:0 auto' }, a.G.s.team.map((u) => { const m = a.G.mon(u); return m ? monTile(m, { click: () => a.go('mons') }) : emptyTile('빈자리', () => a.go('mons')); }));
/** 함께 갈 친구 고르기. 고른 번호를 p.friend에 남긴다. */
export function friendPick(a: App, p: { friend?: number }) {
  const F = a.G.s.friends, order = F.map((_, i) => i).sort((x, y) => +a.G.friendReady(F[y]) - +a.G.friendReady(F[x]) || a.G.friendLv(F[y]) * MON[F[y].id].star - a.G.friendLv(F[x]) * MON[F[x].id].star); if (p.friend === undefined || (p.friend >= 0 && !a.G.friendReady(F[p.friend]))) p.friend = a.G.friendReady(F[order[0]]) ? order[0] : -1;
  const box = h('.pick', { 'data-sc': 'friend' }), draw = () => { box.replaceChildren(...order.map((i) => { const f = F[i], ok = a.G.friendReady(f), wait = Math.ceil((15 * 60e3 - (a.G.now() - f.used)) / 60e3); return monTile({ id: f.id, lv: a.G.friendLv(f) }, { on: p.friend === i, dim: !ok, badge: ok ? undefined : `${wait}분 뒤`, click: () => { if (!ok) return a.toast('방금 함께 싸운 친구입니다. 조금 쉬게 해 주세요.'); p.friend = p.friend === i ? -1 : i; draw(); } }); })); lab.textContent = p.friend! >= 0 ? `함께 갈 친구: ${F[p.friend!].name}` : '친구 없이 가기'; }, lab = h('h3'); draw(); return h('div', lab, box);
}
const AIL: Record<string, string> = { burn: '화상', slow: '둔화', stun: '기절', poison: '중독', weak: '약화' };
export function skillText(k: SkillDef) {
  const p = Math.round(k.pow * 100), s = k.status ? ` 맞은 적은 ${AIL[k.status]} 상태가 됩니다.` : ''; const t: Record<string, string> = { cleave: `앞을 넓게 두 번 베어 공격력의 ${p}% 피해를 줍니다.`, spin: `빙글빙글 돌며 주변에 모두 ${p}% 피해를 줍니다.`, dash: `앞으로 돌진하며 지나간 적에게 ${p}% 피해를 줍니다.`, leap: `적에게 뛰어올라 내려찍어 ${p}% 피해를 줍니다.`, volley: `${k.n ?? 5}발을 쏘아 모두 ${p}% 피해를 줍니다.`, barrage: `하늘에서 ${k.n ?? 10}발을 쏟아 모두 ${p}% 피해를 줍니다.`, bolt: `커다란 탄을 날려 터지며 ${p}% 피해를 줍니다.`, beam: `곧게 뻗는 빛줄기로 ${p}% 피해를 줍니다.`, nova: `자기 둘레를 터뜨려 ${p}% 피해를 줍니다.`, march: `앞으로 줄지어 솟아나며 ${p}% 피해를 줍니다.`, storm: `한곳에 ${k.dur ?? 3}초 동안 몰아쳐 모두 ${p}% 피해를 줍니다.`, heal: `공격력의 ${Math.round(k.pow * 190)}%만큼 자신과 동료의 체력을 채웁니다.`, shield: `${p}%만큼 피해를 막는 보호막을 두릅니다.`, rally: '팀의 공격력과 공격 속도를 한동안 올립니다.', root: `땅에서 뿌리를 솟구쳐 ${p}% 피해를 주고 묶습니다.`, chain: `적 ${k.n ?? 4}마리에게 옮겨붙으며 ${p}% 피해를 줍니다.`, meteor: `거대한 덩이를 떨어뜨려 ${p}% 피해를 줍니다.`, flurry: `${k.n ?? 5}번 빠르게 찔러 모두 ${p}% 피해를 줍니다.` }; return t[k.k] + (['heal', 'shield', 'rally'].includes(k.k) ? '' : s);
}
const PK: Record<string, string> = { atk: '공격력', hp: '체력', def: '피해 감소', crit: '치명타 확률', critDmg: '치명타 피해', haste: '공격 속도', leech: '준 피해만큼 회복', thorns: '받은 피해 되돌리기', elem: '속성 피해', regen: '초당 체력 회복', execute: '약한 적에게 주는 피해', cdr: '기술 재사용 감소', tag: '교대 충격 피해', gold: '금화 획득' };
export const passiveText = (p: Passive) => `${p.team ? '팀 모두의 ' : ''}${PK[p.k]} ${pct(p.v, p.v < 0.02 ? 1 : 0)}`;
export const sortMons = (l: Owned[], by: string) => [...l].sort((a, b) => (by === 'new' ? b.born - a.born || b.uid - a.uid : by === 'lv' ? b.lv - a.lv || MON[b.id].star - MON[a.id].star : MON[b.id].star - MON[a.id].star || b.enh - a.enh || b.lv - a.lv || a.id.localeCompare(b.id)));
export const els: Element[] = ['fire', 'water', 'wood', 'light', 'dark'];
export const elFilter = (cur: string, f: (k: string) => void) => h('.seg', { role: 'group', 'aria-label': '속성 거르기' }, h('button', { 'aria-pressed': String(!cur), onclick: () => f('') }, '전체'), els.map((e) => h('button', { 'aria-pressed': String(cur === e), 'aria-label': EL[e].name, title: EL[e].name, style: 'padding:.1rem .45rem', onclick: () => f(e) }, icon(e))));
