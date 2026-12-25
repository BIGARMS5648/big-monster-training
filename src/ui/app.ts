import * as THREE from 'three';
import { AudioKit } from '../audio/audio';
import { Model, assetUrl, loadModels } from '../art/model';
import { MON } from '../data/monsters';
import { REGIONS, SPEAKER } from '../data/stages';
const stand = (w: string) => assetUrl(`ui/st_${SPEAKER[w]}.webp`);
import type { Loot } from '../game/rewards';
import type { Result, Run } from '../game/run';
import { Game, Save, dayKey } from '../game/state';
import { Stage, Shot } from '../view/stage';
import { Battle } from './battle';
import { Kid, bar, clock, face, gearTile, h, icon, josa, monTile, num, ribbon, round, seal, short } from './dom';
import LOGO from './img/logo.webp';
const FRAMES = Object.values(import.meta.glob<string>('./img/*.webp', { eager: true, query: '?url', import: 'default' }));
import { SCREENS } from './screens';

const KEY = 'waxbound.save';
export type Params = Record<string, any>;
export type Cur = 'gold' | 'wax' | 'gwax' | 'fp' | 'honor' | 'keys' | 'ticket';
export const CUR: Record<Cur, string> = { gold: '금화', wax: '밀랍', gwax: '황금 밀랍', fp: '우정', honor: '명예', keys: '열쇠', ticket: '고급 소환권' };
export interface Quality { pr: number; shadows: boolean; density: number; low: boolean }
/** 말하는 이의 초상화. 없으면 이름 첫 글자를 금박 머리글자로 보여 준다. */

export class App {
  G: Game; gl: THREE.WebGLRenderer; stage = new Stage(); au = new AudioKit(); ui = document.getElementById('ui')!; top = document.getElementById('top')!; stack: { k: string; p: Params }[] = []; battle: Battle | null = null; busy = false; noStore = false;
  /** 같은 전투를 다시 시작하는 방법. 비용을 낼 수 없으면 null을 준다. */
  again: (() => Run | string) | null = null; repeat = false; private ticks: (() => void)[] = []; private last = 0; private sec = 0; private slow = 0; private frames = 0; private auto: 'high' | 'mid' | 'low'; private live3d = true; private tall = innerHeight > innerWidth; private toastBox = h('.toasts', { role: 'status', 'aria-live': 'polite' }); private modals: { el: HTMLElement; close: () => void }[] = [];
  constructor() {
    let sv: Save | null = null; try { const t = localStorage.getItem(KEY); if (t) sv = JSON.parse(t); } catch { this.noStore = true; } const hot = (window as any).claude?.hot; if (hot?.data?.save) sv = hot.data.save; this.G = new Game(sv);
    this.gl = new THREE.WebGLRenderer({ canvas: document.getElementById('gl') as HTMLCanvasElement, antialias: true, powerPreference: 'high-performance' }); this.gl.shadowMap.type = THREE.PCFShadowMap; const coarse = matchMedia('(pointer:coarse)').matches; this.auto = coarse ? 'mid' : 'high'; this.top.append(this.toastBox); this.applySet(); this.resize();
    addEventListener('resize', () => this.resize()); addEventListener('pagehide', () => this.save()); document.addEventListener('visibilitychange', () => { this.au.hush(document.hidden); if (document.hidden) { this.save(); this.battle?.pause(true); } });
    addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (this.modals.length) this.modals[this.modals.length - 1].close(); else if (this.battle) this.battle.pause(); else this.back(); } }); addEventListener('pointerdown', () => this.au.unlock()); addEventListener('keydown', () => this.au.unlock());
    this.top.addEventListener('click', (e) => this.click(e)); this.ui.addEventListener('click', (e) => this.click(e)); hot?.snapshot?.(() => ({ save: this.G.s })); this.pointer(); requestAnimationFrame((t) => this.loop(t));
  }
  private click(e: Event) { const b = (e.target as HTMLElement).closest('button'); if (b && !b.closest('.hud')) this.au.sfx(b.classList.contains('seal') ? 'seal' : 'tap', 0.5); }

  /* ── 저장 ── */
  save() { if (this.wiped) return; try { localStorage.setItem(KEY, JSON.stringify(this.G.s)); this.noStore = false; } catch { this.noStore = true; } }
  private wiped = false;
  wipe(next?: Save) { this.wiped = true; try { if (next) localStorage.setItem(KEY, JSON.stringify(next)); else localStorage.removeItem(KEY); } catch { /* 저장소가 막힌 곳에서는 새로 고침만 한다 */ } location.reload(); }

  /* ── 화질 ── */
  get quality(): Quality { const q = this.G.s.set.q === 'auto' ? this.auto : this.G.s.set.q, d = Math.min(devicePixelRatio || 1, 3); return q === 'high' ? { pr: Math.min(d, 2), shadows: true, density: 1, low: false } : q === 'mid' ? { pr: Math.min(d, 1.5), shadows: true, density: 0.7, low: false } : { pr: Math.min(d, 1), shadows: false, density: 0.42, low: true }; }
  applySet() { const s = this.G.s.set, q = this.quality; Model.ink = !q.low; this.gl.setPixelRatio(q.pr); this.gl.shadowMap.enabled = q.shadows; this.au.volume(s.bgm, s.sfx); if (this.battle) this.battle.view.shake = s.shake ? 1 : 0; }
  resize() { const w = innerWidth, he = innerHeight; this.gl.setSize(w, he, false); this.stage.resize(w, he); this.battle?.view.resize(w, he); const t = he > w; if (t !== this.tall) { this.tall = t; if (!this.battle && this.stack.length) this.render(); } }
  get portrait() { return this.tall; }

  /* ── 화면 전환 ── */
  get here() { return this.stack[this.stack.length - 1]; }
  go(k: string, p: Params = {}) { this.stack.push({ k, p }); this.render(); }
  swap(k: string, p: Params = {}) { this.stack.pop(); this.go(k, p); }
  home() { this.stack = []; this.go('lobby'); }
  back() { if (this.stack.length > 1) { this.stack.pop(); this.render(); } }
  render() {
    const c = this.here; if (!c) return; this.ticks = []; const keep = new Map<string, number>(); this.ui.querySelectorAll<HTMLElement>('[data-sc]').forEach((e) => keep.set(e.dataset.sc!, e.scrollTop || e.scrollLeft)); const same = this.ui.dataset.k === c.k; this.live3d = false; const e = SCREENS[c.k](this, c.p); this.ui.replaceChildren(e); this.ui.dataset.k = c.k; if (same) this.ui.querySelectorAll<HTMLElement>('[data-sc]').forEach((x) => { const v = keep.get(x.dataset.sc!); if (v) { x.scrollTop = v; x.scrollLeft = v; } }); this.save();
  }
  every(f: () => void) { this.ticks.push(f); f(); }
  /** 뒤에 3D 무대를 보이는 화면이 부른다. */
  async show3d(s: Shot, x = 0, y = 0) { this.live3d = true; this.stage.offset(x, y); this.stage.show(s); const th = s.k === 'seal' || (s.k === 'one' && MON[s.id]?.boss) ? 'castle' : 'wheat'; try { await this.stage.setTheme(th, this.quality); await this.stage.setTeam(this.G.teamMons().map((m) => m.id)); } catch { this.toast('그림을 불러오지 못했습니다. 연결을 확인하고 다시 열어 주세요.', true); } }
  async start() {
    const el = h('.title', h('img.logo', { src: LOGO, alt: '밀랍의 서약' }), h('p', { class: 'msg' }, '불러오는 중'), bar(0)); this.ui.replaceChildren(el); this.live3d = true; const fill = el.querySelector<HTMLElement>('.bar i')!, ids = this.G.teamMons().map((m) => m.id); fill.style.width = '12%'; this.stage.show({ k: 'far' }, { cut: true });
    /* 틀 그림이 늦게 떠서 글자만 보이는 일이 없게 먼저 받아 둔다 */
    const art = Promise.all([...FRAMES, assetUrl('ui/portraits.webp')].map((u) => { const i = new Image(); i.src = u; return i.decode().catch(() => {}); }).concat(['치명약점막음', '0123456789'].map((t) => document.fonts.load('400 40px Jua', t).then(() => {}, () => {}))));
    try { await art; await this.stage.setTheme('wheat', this.quality); fill.style.width = '60%'; await loadModels(ids.length ? ids : ['kilnmaw', 'gildmole', 'tidenun'], (d, a) => (fill.style.width = `${60 + (d / Math.max(1, a)) * 40}%`)); await this.stage.setTeam(ids.length ? ids : ['kilnmaw', 'gildmole', 'tidenun']); } catch (e) { console.error(e); el.replaceChildren(h('h2', '게임 파일을 불러오지 못했습니다'), h('p', '인터넷 연결을 확인한 뒤 다시 시도해 주세요.'), h('button.btn', { onclick: () => location.reload() }, '다시 시도')); return; }
    this.stage.show({ k: 'team' }); const go = seal(this.G.s.mons.length ? '이어서 하기' : '시작하기', () => { this.au.unlock(); this.au.music('lobby'); if (this.G.s.mons.length) this.home(); else { this.stack = []; this.go('starter'); } }, { cls: 'big' }); el.querySelector('.msg')?.remove(); el.querySelector('.bar')?.replaceWith(go); if (this.noStore) el.append(h('p', '이 브라우저에서는 저장할 수 없습니다. 설정에서 저장 코드를 복사해 두세요.')); go.focus({ preventScroll: true });
  }

  /* ── 창과 알림 ── */
  toast(t: Kid, bad = false) { const e = h('.toast', { class: bad ? 'bad' : '' }, t); this.toastBox.append(e); while (this.toastBox.children.length > 3) this.toastBox.firstChild!.remove(); window.setTimeout(() => e.remove(), 2600); if (bad) this.au.sfx('no', 0.5); }
  modal(build: (close: () => void) => HTMLElement, o: { wide?: boolean; lock?: boolean; done?: () => void } = {}) {
    const prev = document.activeElement as HTMLElement | null, close = () => { const i = this.modals.findIndex((m) => m.el === v); if (i < 0) return; this.modals.splice(i, 1); v.remove(); prev?.focus?.({ preventScroll: true }); o.done?.(); }, d = build(close); d.classList.add('leaf', 'gilt', 'dlg'); if (o.wide) d.classList.add('wide'); if (!o.lock) d.append(round('close', '닫기', close, 'red.x')); d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true');
    const v = h('.veil', { onclick: (e: Event) => { if (e.target === v && !o.lock) close(); } }, d); this.top.insertBefore(v, this.toastBox); this.modals.push({ el: v, close: () => { if (!o.lock) close(); } }); ((d.querySelector('.seal:not(:disabled)') ?? d.querySelector('.btn:not(.q):not(:disabled)') ?? d.querySelector('button:not(:disabled)')) as HTMLElement | null)?.focus({ preventScroll: true }); return close;
  }
  ask(title: string, text: Kid, yes: string, f: () => void, no = '취소') { this.modal((c) => h('div', { style: 'text-align:center' }, h('h2', title), h('p', text), h('.row', h('button.btn.q', { onclick: c }, no), h('button.btn.g', { onclick: () => { c(); f(); } }, yes)))); }
  /** 받은 것을 한 번에 보여 준다. */
  reward(title: string, l: Partial<Loot> & { keys?: number }, mons: { id: string; fresh: boolean }[] = [], done?: () => void) { this.au.sfx('reward', 0.7); this.modal((c) => h('div', { style: 'text-align:center' }, h('h2', title), lootRow(l, mons), h('.row', h('button.btn.g', { onclick: c }, '확인'))), { done }); this.save(); }
  poor(k: Cur) { this.toast(`${josa(CUR[k], '이', '가')} 모자랍니다`, true); }
  story(lines: [string, string][]) {
    return new Promise<void>((ok) => { let i = 0, full = false, timer = 0; const h3 = h('h2'), p = h('p'), bust = h('img.stand', { alt: '' }) as HTMLImageElement, box = h('.leaf.gilt', h('.rib', h3), p, h('i.nx')), el = h('.story', { onclick: () => next() }, h('button.btn.q.sm', { style: 'position:absolute;right:var(--pr);top:calc(var(--st) + 1rem)', onclick: (e: Event) => { e.stopPropagation(); end(); } }, '건너뛰기'), bust, box); document.body.classList.add('talk'); for (const [w] of lines) if (SPEAKER[w]) new Image().src = stand(w); const end = () => { document.body.classList.remove('talk'); clearInterval(timer); removeEventListener('keydown', key); el.remove(); ok(); };
      const next = () => { if (!full) { full = true; clearInterval(timer); p.textContent = lines[i][1]; return; } if (++i >= lines.length) return end(); draw(); }, key = (e: KeyboardEvent) => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat) { e.preventDefault(); next(); } };
      const draw = () => { const [who, text] = lines[i], old = h3.textContent; full = false; h3.textContent = who; p.textContent = ''; if (who !== old) { bust.style.animation = 'none'; bust.src = stand(who); void bust.offsetWidth; bust.style.animation = ''; } let n = 0; clearInterval(timer); timer = window.setInterval(() => { n += 1; p.textContent = text.slice(0, n); if (n % 3 === 1) this.au.sfx('pen', 0.25); if (n >= text.length) { full = true; clearInterval(timer); } }, 28); };
      addEventListener('keydown', key); this.top.insertBefore(el, this.toastBox); draw(); });
  }

  /* ── 전투 ── */
  async fight(run: Run) {
    if (this.busy) return; this.busy = true; const tip = TIPS[Math.floor(Math.random() * TIPS.length)], ld = h('.load', { style: `background-image:url("${bg(run.theme)}")` }, h('h1.out', run.title), h('p', run.sub), bar(0.05, 'wax'), h('.tip', icon('mons'), h('span', tip))); this.top.insertBefore(ld, this.toastBox); const fill = ld.querySelector<HTMLElement>('.bar i')!;
    try {
      const S = run.sim, ids = new Set([...run.ids, ...S.units.map((u) => u.def.id), ...S.sides.flatMap((s) => [...(s?.units.map((u) => u.def.id) ?? []), ...(s?.friend ? [s.friend.def.id] : [])])]); this.stage.drop(); const b = new Battle(this, run); await b.load(ids, (k) => (fill.style.width = `${5 + k * 90}%`)); this.battle = b; this.ui.replaceChildren(b.el); this.ui.dataset.k = 'battle'; b.view.resize(innerWidth, innerHeight); this.applySet(); this.gl.compile(b.view.scene, b.view.cam); this.au.music(run.mode === 'raid' || S.level.rooms.some((r) => r.boss) ? 'boss' : b.view.world.th.music); await new Promise((r) => requestAnimationFrame(r)); ld.remove();
      if (run.intro && !this.G.s.story.includes(run.storyKey + 'i')) { b.view.paused = true; await this.story(run.intro); this.G.s.story.push(run.storyKey + 'i'); b.view.paused = false; } b.begin();
    } catch (e) { console.error(e); ld.remove(); this.battle = null; this.toast('전투를 불러오지 못했습니다. 연결을 확인해 주세요.', true); this.render(); } this.busy = false;
  }
  async finish(run: Run, r: Result) { this.save(); if (r.win && run.outro && !this.G.s.story.includes(run.storyKey + 'o')) { this.G.s.story.push(run.storyKey + 'o'); await this.story(run.outro); } this.battle?.result(r); }
  leave() { this.battle?.dispose(); this.battle = null; this.au.music('lobby'); if (!this.stack.length) this.home(); else this.render(); }
  retry() { const f = this.again; if (!f) return this.leave(); const r = f(); if (typeof r === 'string') { this.toast(r, true); this.repeat = false; return this.leave(); } this.battle?.dispose(); this.battle = null; void this.fight(r); }

  /* ── 매 프레임 ── */
  private loop(t: number) {
    requestAnimationFrame((x) => this.loop(x)); const dt = Math.min(0.1, (t - this.last) / 1000 || 0.016); this.last = t; if (document.hidden) return; this.sec += dt; if (this.sec > 1) { this.sec = 0; this.G.tick(); for (const f of this.ticks) f(); }
    if (this.battle) { this.battle.frame(dt); this.gl.render(this.battle.view.scene, this.battle.view.cam); this.measure(dt); } else if (this.live3d && this.stage.world) { this.stage.frame(dt); this.gl.render(this.stage.scene, this.stage.cam); }
  }
  /** 자동 화질: 느리면 한 단계 내린다. */
  private measure(dt: number) { if (this.G.s.set.q !== 'auto' || this.auto === 'low' || this.busy) return; this.frames++; if (dt > 0.03) this.slow++; if (this.frames >= 240) { if (this.slow > 150) { this.auto = this.auto === 'high' ? 'mid' : 'low'; const q = this.quality; this.gl.setPixelRatio(q.pr); if (!q.shadows && this.battle) this.battle.view.world.sun.castShadow = false; } this.frames = this.slow = 0; } }
  private pointer() { const c = this.gl.domElement; let x = 0, y = 0, mv = 0, on = false; const down = (e: PointerEvent) => { if (this.battle) return; const t = e.target as HTMLElement; if (t !== c && !t.classList.contains('hit')) return; on = true; x = e.clientX; y = e.clientY; mv = 0; }; addEventListener('pointerdown', down); addEventListener('pointermove', (e) => { if (!on) return; mv += Math.abs(e.clientX - x) + Math.abs(e.clientY - y); this.stage.drag(e.clientX - x); x = e.clientX; y = e.clientY; }); addEventListener('pointerup', (e) => { if (on && mv < 10) this.stage.tap(e.clientX / innerWidth, e.clientY / innerHeight); on = false; }); addEventListener('pointercancel', () => (on = false)); }
}
export const bg = (t: string) => new URL(`${import.meta.env.BASE_URL}ui/bg_${t}.webp`, document.baseURI).href;
export const today = (G: Game) => dayKey(G.now());
export function lootRow(l: Partial<Loot> & { keys?: number }, mons: { id: string; fresh: boolean }[] = []) {
  const e = h('.loot'), add = (k: string, n = 0) => { if (n) e.append(h('.it', { title: CUR[k as Cur] ?? '' }, icon(k), h('span', short(n)))); }; for (const k of ['gold', 'wax', 'gwax', 'ticket', 'keys', 'fp', 'honor', 'axp'] as const) add(k, (l as any)[k]); for (const m of mons) e.append(monTile({ id: m.id }, { badge: m.fresh ? '처음 만남' : undefined })); for (const g of l.gear ?? []) e.append(gearTile(g)); [...e.children].forEach((x, i) => (x as HTMLElement).style.setProperty('--i', String(i))); if (!e.children.length) e.append(h('p.dim', '이번에는 얻은 것이 없습니다.')); return e;
}
/** 재화 표시줄 */
export function resBar(a: App, ks: Cur[]) {
  const e = h('.res'); for (const k of ks) { const v = h('b'), t = k === 'keys' ? h('em') : null; a.every(() => { const n = a.G.s[k]; v.textContent = k === 'keys' ? `${n}/60` : short(n); if (t) { const w = a.G.keyWait(); t.textContent = w > 0 ? clock(w / 1000) : ''; } }); e.append(k === 'keys' || k === 'wax' ? h('button', { title: `${CUR[k]} 얻기`, 'aria-label': `${CUR[k]} 상점`, onclick: () => a.go('shop') }, icon(k), v, t) : h('span', { title: CUR[k] }, icon(k), v)); } return e;
}
export function head(a: App, title: string, ks: Cur[] = ['gold', 'wax'], ...more: Kid[]) { return h('.hd', round('back', '뒤로', () => a.back()), h('h1', title), ...more, h('.sp'), ks.length ? resBar(a, ks) : null); }
/** 화면 뒤에 까는 풍경 */
export const pic = (t: string, open = false) => h('.pic', { class: open ? 'open' : '', style: `background-image:url("${bg(t)}")` });
export const monName = (id: string) => MON[id].name;
const TIPS = ['불은 숲에, 숲은 물에, 물은 불에 강합니다. 유리한 속성이면 피해가 30% 늘어납니다.', '교대하며 들어오는 동료는 주변 적에게 충격을 주고 잠깐 무적이 됩니다.', '쉬는 동료는 체력을 조금씩 되찾고 기술도 빨리 돌아옵니다.', '보스의 노란 막대를 다 깎으면 한동안 움직이지 못합니다.', '레벨 30에 강화 +5인 같은 등급 두 마리를 합성하면 반드시 다음 등급이 나옵니다.', '강화 재료로 같은 몬스터를 쓰면 확률이 1.5배가 됩니다.', '친구는 한 번 부르면 14초 동안 함께 싸웁니다.', '붉은 바닥은 곧 공격이 떨어질 자리입니다. 밖으로 피하세요.', '무한의 탑은 가장 높이 오른 층의 60%쯤에서 다시 시작합니다.', '레이드에서 깎은 체력은 다음 도전까지 남아 있습니다.', '도감을 채우면 모든 몬스터의 공격력과 체력이 조금씩 오릅니다.', '쓰지 않는 몬스터도 등급이 높을수록 좋은 강화 재료가 됩니다.'];
export { num };
