import { STORY } from '../data/stages';
import { MONSTERS, MON, MonsterDef } from '../data/monsters';
import { EL, Element, Role, ROLE } from '../data/types';
import type { Gear, Owned, Slot } from '../logic/types';
import { assetUrl } from '../art/model';
import ICONS from './img/icons.json';

export type Kid = Node | string | number | null | undefined | false | Kid[];
type Props = Record<string, unknown>;
const put = (e: Element2, k: Kid): void => { if (Array.isArray(k)) k.forEach((x) => put(e, x)); else if (k !== null && k !== undefined && k !== false) e.append(typeof k === 'object' ? k : String(k)); };
type Element2 = HTMLElement;
/** 'button.seal.big' 꼴로 태그와 클래스를 한 번에 적는다. */
export function h(tag: string, props?: Props | Kid, ...kids: Kid[]): HTMLElement {
  const [t, ...cls] = tag.split('.'), e = document.createElement(t || 'div'); if (cls.length) e.className = cls.join(' ');
  if (props && typeof props === 'object' && !Array.isArray(props) && !(props instanceof Node)) {
    for (const [k, v] of Object.entries(props as Props)) { if (v === undefined || v === null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v as EventListener); else if (k === 'class') e.className += ` ${v}`; else if (k === 'html') e.innerHTML = String(v); else if (k === 'disabled') (e as HTMLButtonElement).disabled = !!v; else e.setAttribute(k, v === true ? '' : String(v)); }
  } else put(e, props as Kid);
  put(e, kids); if (t === 'button' && !e.hasAttribute('type')) e.setAttribute('type', 'button'); return e;
}

/* ── 입체 아이콘: 블렌더로 뽑은 한 장짜리 묶음에서 잘라 쓴다 ── */
const AT = new Map((ICONS as string[]).map((n, i) => [n, i])), AR = Math.ceil(ICONS.length / 10) - 1;
export function icon(n: string, cls = '') { const s = document.createElement('i'), i = AT.get(n) ?? 0; s.className = `ic ${cls}`; s.setAttribute('aria-hidden', 'true'); s.style.backgroundPosition = `${((i % 10) / 9) * 100}% ${(Math.floor(i / 10) / AR) * 100}%`; return s; }
export const elIcon = (e: Element) => { const s = icon(e, 'el'); s.title = EL[e].name; return s; };
export const roleIcon = (r: Role) => { const s = icon(r); s.title = ROLE[r]; return s; };

/* ── 숫자와 시간 ── */
export const num = (n: number) => Math.round(n).toLocaleString('ko-KR');
/** 좁은 칸에 쓰는 줄임 수. 만 단위로 끊는다. */
export const short = (n: number) => (n >= 1e8 ? `${(n / 1e8).toFixed(n < 1e9 ? 1 : 0)}억` : n >= 1e5 ? `${(n / 1e4).toFixed(n < 1e6 ? 1 : 0)}만` : num(n));
export const pct = (n: number, d = 0) => `${(n * 100).toFixed(d)}%`;
export const clock = (s: number) => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, '0')}`;
/** 받침에 맞는 조사 */
export const josa = (w: string, a: string, b: string) => { const c = w.charCodeAt(w.length - 1); return w + (c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 ? a : b); };

/* ── 초상화와 카드 ── */
const CELLS = [...MONSTERS.map((m) => m.id), ...STORY], order = new Map(CELLS.map((id, i) => [id, i])), ROWS = Math.ceil(CELLS.length / 8);
document.documentElement.style.setProperty('--por', `url("${assetUrl('ui/portraits.webp')}")`);
export function portrait(id: string, cls = '') { const i = order.get(id)!, d = MON[id]; return h(`i.por.e-${d?.el ?? 'water'}`, { class: cls, role: 'img', 'aria-label': d?.name ?? '오드' }, h('b', { style: `background-position:${((i % 8) / 7) * 100}% ${(Math.floor(i / 8) / (ROWS - 1)) * 100}%;background-size:800% ${ROWS * 100}%` })); }
/** 금테를 두른 둥근 초상화 */
export const face = (id: string, cls = '') => h('span.face', { class: cls }, portrait(id), h('i.rg'));
export const stars = (n: number, max = 0) => { const s = h('span.stars', { role: 'img', 'aria-label': `${n}성` }); for (let i = 0; i < Math.max(n, max); i++) s.append(icon(i < n ? 'star_on' : 'star_off')); return s; };
export interface TileOpt { on?: boolean; who?: string; badge?: Kid; dim?: boolean; note?: string; click?: () => void; hold?: () => void }
export function monTile(o: { id: string; lv?: number; enh?: number; limit?: number; lock?: boolean }, t: TileOpt = {}) {
  const d = MON[o.id], e = h('button.tile', { class: `s${d.star} ${t.on ? 'on' : ''} ${t.dim ? 'dim' : ''}`, 'aria-label': `${d.name} ${d.star}성${o.lv ? ` 레벨 ${o.lv}` : ''}`, 'aria-pressed': t.on === undefined ? undefined : String(!!t.on), onclick: t.click }, portrait(o.id), h('i.fr'), h('span.tl', elIcon(d.el)), o.lv ? h('span.tr', h('small', 'Lv'), o.lv) : null, h('span.tb', stars(d.star)), o.enh ? h('span.en', `+${o.enh}`) : null, o.lock ? h('span.lk', icon('lock')) : null, t.badge ? h('span.bdg', t.badge) : null, t.note ? h('span.nt', t.note) : null, t.on ? h('span.ok', icon('check')) : null);
  if (t.hold) { let k = 0; const f = t.hold; e.addEventListener('contextmenu', (x) => { x.preventDefault(); f(); }); e.addEventListener('pointerdown', () => { k = window.setTimeout(() => { e.dataset.held = '1'; f(); }, 480); }); for (const n of ['pointerup', 'pointerleave', 'pointercancel', 'pointermove']) e.addEventListener(n, (x) => { if (n !== 'pointermove' || Math.abs((x as PointerEvent).movementY) > 3) clearTimeout(k); }); e.addEventListener('click', (x) => { if (e.dataset.held) { delete e.dataset.held; x.stopImmediatePropagation(); } }, true); } return e;
}
export const emptyTile = (text: string, click?: () => void, ic = 'plus') => h('button.tile.empty', { onclick: click, 'aria-label': text }, h('i.fr'), icon(ic), h('span', text));
export const gearTile = (g: Gear, t: TileOpt = {}) => h('button.tile.gt', { class: `s${g.star} ${t.on ? 'on' : ''} ${t.dim ? 'dim' : ''}`, onclick: t.click, 'aria-label': `${g.name} ${g.star}성 +${g.enh}` }, h('i.por', icon(g.slot)), h('i.fr'), h('span.tb', stars(g.star)), t.who ? face(t.who, 'who') : null, g.enh ? h('span.en', `+${g.enh}`) : null, g.lock ? h('span.lk', icon('lock')) : null, t.badge ? h('span.bdg', t.badge) : null, t.on ? h('span.ok', icon('check')) : null);
export const slotIcon = (s: Slot) => icon(s);
export const bar = (f: number, cls = '', label?: Kid) => h('span.bar', { class: cls }, h('span', h('i', { style: `width:${Math.max(0, Math.min(1, f)) * 100}%` })), label ? h('b', label) : null);
/** 붉은 밀랍 단추: 화면마다 가장 중요한 행동 하나에만 쓴다. */
export const seal = (label: Kid, click: () => void, o: { cost?: Kid; off?: boolean; cls?: string } = {}) => h('button.seal', { class: o.cls, disabled: o.off, onclick: click }, h('span', label), o.cost ? h('small', o.cost) : null);
export const cost = (k: string, v: number | string, poor = false) => h('span.cost', { class: poor ? 'poor' : '' }, icon(k), typeof v === 'number' ? num(v) : v);
/** 둥근 단추 */
export const round = (ic: string, label: string, f: () => void, cls = 'blue') => h(`button.rb.${cls}`, { 'aria-label': label, title: label, onclick: f }, icon(ic));
/** 큰 틀: 제목 띠와 닫기 단추를 얹는다. */
export const ribbon = (t: Kid) => h('div.rib', h('h2', t));
/** 제목 띠를 얹은 금테 창. 안쪽만 스크롤하고, 마지막 큰 단추는 늘 보이게 아래에 붙인다. */
export const panel = (t: Kid, ...k: Kid[]) => { const l = k[k.length - 1], cta = l instanceof HTMLElement && l.classList.contains('seal') ? l : null; return h('.leaf.gilt.pn', ribbon(t), h('.sc.col', { 'data-sc': 'pn' }, cta ? k.slice(0, -1) : k), cta); };
export const dot = () => h('i.dot');
export const star = (o: Owned) => MON[o.id].star;
export const defOf = (o: Owned): MonsterDef => MON[o.id];
