import { loadModels } from '../art/model';
import { loadProps, trimProps } from '../art/props';
import type { Ev, Side, Unit } from '../battle/sim';
import { clamp } from '../core/math';
import { MON } from '../data/monsters';
import { EL } from '../data/types';
import type { Result, Run } from '../game/run';
import { BattleView } from '../view/battle';
import { App, lootRow } from './app';
import { bar, clock, elIcon, h, icon, monTile, portrait, seal } from './dom';

const KEYS: Record<string, string> = { KeyW: 'u', ArrowUp: 'u', KeyS: 'd', ArrowDown: 'd', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r', KeyJ: 'a', Space: 'a', KeyK: 's0', KeyL: 's1', KeyQ: 't0', KeyE: 't1', KeyF: 'f', KeyT: 'auto', KeyR: 'fast' };
/** 첫 전투에서 한 가지씩 알려 준다 */
const LESSON = [{ t: '화면 왼쪽을 누른 채 끌면 움직입니다. 키보드는 WASD입니다.', ok: 'move' }, { t: '바닥 화살표를 따라가 적을 만나면 붉은 단추로 공격하세요. 누르고 있으면 이어서 때립니다. 키보드는 J입니다.', ok: 'hit' }, { t: '금테 두른 둥근 단추는 기술입니다. 쓰고 나면 잠시 기다려야 합니다. 키보드는 K와 L입니다.', ok: 'skill' }, { t: '왼쪽 위 동료를 누르면 교대합니다. 들어오면서 적에게 충격을 줍니다. 키보드는 Q와 E입니다.', ok: 'tag' }];

export class Battle {
  el: HTMLElement; view!: BattleView; private held = new Set<string>(); private stick = { x: 0, y: 0, id: -1, ox: 0, oy: 0 }; private over = false; private endT = 0; private set: (() => void)[] = []; private act = -1; private lesson = -1; private lessonN = 0; private hintEl: HTMLElement | null = null; private off: (() => void)[] = []; private mid = h('.tc0'); private alts = h('.alts'); private meBox = h('.me'); private actBox = h('.act'); private hurt = h('.hurt'); private paused: (() => void) | null = null; private live = false; private count = 0;
  private side: Side;
  constructor(private a: App, private run: Run) {
    this.side = run.sim.sides[0]!; const set = a.G.s.set, tg = (ic: string, label: string, get: () => boolean, f: () => void, txt?: () => string) => { const b = h('button.tg', { 'aria-label': label, title: label, onclick: () => { f(); up(); } }, icon(ic), txt ? h('span', txt()) : null), up = () => { b.setAttribute('aria-pressed', String(get())); if (txt) b.lastElementChild!.textContent = txt(); }; up(); this.set.push(up); return b; };
    this.el = h('.hud', this.hurt, h('.pad'), h('.tl0', this.meBox, this.alts), this.mid, h('.tr0', run.mode === 'arena' && false, tg('auto', '자동 전투', () => this.side.auto, () => this.toggleAuto(), () => '자동'), tg('speed', '전투 속도', () => set.speed > 1, () => this.fast(), () => `${set.speed}배`), h('button.tg', { 'aria-label': '일시 정지', onclick: () => this.pause() }, icon('pause'))), this.actBox);
    this.pad(); this.keys(); this.midUi();
  }
  async load(ids: Set<string>, tick: (k: number) => void) { let p = 0, m = 0; const up = () => tick(p * 0.3 + m * 0.7); await Promise.all([loadProps(this.run.theme).then(() => { p = 1; up(); }), loadModels(ids, (d, n) => { m = d / Math.max(1, n); up(); })]); trimProps(this.run.theme); const q = this.a.quality; this.view = new BattleView(this.run.sim, this.run.theme, { shadows: q.shadows, low: q.low, density: q.density }); this.view.speed = this.a.G.s.set.speed; this.view.sfx = (n, v, x) => this.a.au.sfx(n, v ?? 1, x === undefined ? 0 : clamp((x - this.run.sim.hero.x) / 9, -0.8, 0.8)); this.view.onEvent = (e) => this.event(e); }
  begin() { this.live = true; const g = this.a.G; if (this.run.mode === 'stage' && g.s.tut < LESSON.length && this.run.ids.length < 5 && g.furthest() < 2) { this.side.auto = false; for (const f of this.set) f(); this.teach(g.s.tut); } else if (this.run.mode === 'stage' || this.run.mode === 'daily') this.say(this.run.title); }
  private toggleAuto() { const s = this.a.G.s.set; this.side.auto = s.auto = !this.side.auto; if (this.lesson >= 0) this.teach(99); }
  private fast() { const s = this.a.G.s.set; s.speed = s.speed >= 2 ? 1 : s.speed > 1 ? 2 : 1.5; this.view.speed = s.speed; }

  /* ── 조작 ── */
  private pad() {
    const p = this.el.querySelector<HTMLElement>('.pad')!, S = this.stick; let st: HTMLElement | null = null; const end = () => { S.id = -1; S.x = S.y = 0; st?.remove(); st = null; };
    p.addEventListener('pointerdown', (e) => { if (S.id >= 0) return; e.preventDefault(); S.id = e.pointerId; S.ox = e.clientX; S.oy = e.clientY; p.setPointerCapture(e.pointerId); const r = this.el.getBoundingClientRect(); st = h('.stick', { style: `left:${e.clientX - r.left}px;top:${e.clientY - r.top}px` }, h('i')); this.el.append(st); });
    p.addEventListener('pointermove', (e) => { if (e.pointerId !== S.id) return; const R = 46, dx = e.clientX - S.ox, dy = e.clientY - S.oy, l = Math.hypot(dx, dy), k = Math.min(1, l / R); S.x = l ? (dx / l) * k : 0; S.y = l ? (dy / l) * k : 0; (st?.firstChild as HTMLElement | null)?.style.setProperty('transform', `translate(${S.x * R}px,${S.y * R}px)`); });
    for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) p.addEventListener(n, (e) => { if ((e as PointerEvent).pointerId === S.id) end(); }); this.off.push(end);
  }
  private keys() {
    const dn = (e: KeyboardEvent) => { const k = KEYS[e.code]; if (!k || e.ctrlKey || e.metaKey || e.altKey || !this.live) return; if (this.paused || this.over) return; e.preventDefault(); if (e.repeat) return; this.held.add(k); if (k[0] === 's') this.skill(+k[1]); else if (k[0] === 't') this.tagNth(+k[1]); else if (k === 'f' && k.length === 1) this.friend(); else if (k === 'auto') { this.toggleAuto(); for (const f of this.set) f(); } else if (k === 'fast') { this.fast(); for (const f of this.set) f(); } }, up = (e: KeyboardEvent) => { const k = KEYS[e.code]; if (k) this.held.delete(k); }, blur = () => this.held.clear();
    addEventListener('keydown', dn); addEventListener('keyup', up); addEventListener('blur', blur); this.off.push(() => { removeEventListener('keydown', dn); removeEventListener('keyup', up); removeEventListener('blur', blur); });
  }
  private skill(i: number) { const u = this.hero; if (this.over || this.paused) return; if (u.cd[i] > 0) { this.a.au.sfx('no', 0.3); return; } this.run.sim.input.skill = i; }
  private tagNth(n: number) { const l = this.side.units.map((_, i) => i).filter((i) => i !== this.side.active); if (l[n] !== undefined) this.tagTo(l[n]); }
  private tagTo(i: number) { if (this.over || this.paused) return; if (this.side.tagCd > 0 || this.side.units[i].dead) { this.a.au.sfx('no', 0.3); return; } this.run.sim.input.tag = i; }
  private friend() { if (this.over || this.paused || !this.side.friend) return; if (this.side.friendCd > 0) { this.a.au.sfx('no', 0.3); return; } this.run.sim.input.friend = true; }
  private get hero(): Unit { return this.side.units[this.side.active]; }

  /* ── 화면 갱신 ── */
  private upd: (() => void)[] = []; private midUpd: () => void = () => {};
  /** 앞에 선 몬스터가 바뀔 때만 단추를 새로 만든다. */
  private layout() {
    this.act = this.side.active; this.upd = []; const u = this.hero, S = this.side, wd = (el: HTMLElement, f: () => number) => { let old = -1; this.upd.push(() => { const v = Math.round(clamp(f()) * 200) / 2; if (v !== old) { old = v; el.style.width = `${v}%`; } }); }, tx = (el: HTMLElement, f: () => string) => { let old = '\0'; this.upd.push(() => { const v = f(); if (v !== old) { old = v; el.textContent = v; } }); };
    const hb = bar(1, 'lg hp', ' '); this.meBox.replaceChildren(monTile({ id: u.def.id, lv: u.opt.lv }), h('.vit', h('b', u.def.name), hb)); wd(hb.querySelector('i')!, () => u.hp / u.stats.hp); tx(hb.querySelector('b')!, () => `${Math.max(0, Math.ceil(u.hp)).toLocaleString('ko-KR')}${u.shield > 0 ? ` +${Math.ceil(u.shield).toLocaleString('ko-KR')}` : ''}`);
    let n = 0; this.alts.replaceChildren(...S.units.flatMap((b, i) => { if (i === S.active) return []; const cv = h('.cv'), hp = h('i'), e = h('button.alt', { 'aria-label': `${b.def.name} 교대`, onpointerdown: (x: Event) => { x.preventDefault(); this.tagTo(i); }, onclick: (x: MouseEvent) => { if (x.detail === 0) this.tagTo(i); } }, portrait(b.def.id), h('span.hpb', hp), cv, h('kbd', 'QE'[n++])); wd(hp, () => b.hp / b.stats.hp); tx(cv, () => (b.dead ? '쓰러짐' : S.tagCd > 0 ? String(Math.ceil(S.tagCd)) : '')); this.upd.push(() => { cv.style.display = b.dead || S.tagCd > 0 ? '' : 'none'; cv.style.fontSize = b.dead ? '.78rem' : ''; e.classList.toggle('dead', b.dead); }); return [e]; }));
    const cdBtn = (cls: string, inner: Node, label: string, get: () => [number, number], f: () => void, key: string) => { const sw = h('i.sw'), t = h('span.n'), e = h(`button.sb.${cls}`, { 'aria-label': label, title: label, onpointerdown: (x: Event) => { x.preventDefault(); f(); }, onclick: (x: MouseEvent) => { if (x.detail === 0) f(); } }, inner, sw, t, h('kbd', key)); let was = false; this.upd.push(() => { const [c, m] = get(), on = c > 0.02; if (on || was) { sw.style.setProperty('--d', `${clamp(c / m) * 100}%`); } if (on !== was) { e.classList.toggle('cd', on); if (!on) { e.classList.remove('ready'); void e.offsetWidth; e.classList.add('ready'); } was = on; } }); tx(t, () => { const c = get()[0]; return c > 0.02 ? (c < 1 ? c.toFixed(1) : String(Math.ceil(c))) : ''; }); return e; };
    const atk = h('button.atk', { 'aria-label': '공격' }, icon('weapon'), h('kbd', 'J')); atk.addEventListener('pointerdown', (e) => { e.preventDefault(); this.held.add('btn'); atk.setPointerCapture(e.pointerId); }); for (const x of ['pointerup', 'pointercancel', 'lostpointercapture']) atk.addEventListener(x, () => this.held.delete('btn'));
    const B = u.def.skills.map((k, i) => { const e = cdBtn(`b${i}`, icon(k.k), k.name, () => [u.cd[i], k.cd * (1 - u.stats.cdr)], () => this.skill(i), 'KL'[i]); e.style.background = `radial-gradient(circle at 35% 25%, ${EL[u.def.el].c}, #1b1e3f 130%)`; return e; }); this.actBox.replaceChildren(atk, ...B); if (S.friend) this.actBox.append(cdBtn('fr', portrait(S.friend.def.id), `친구 ${S.friend.def.name} 부르기`, () => [S.friendCd, 60], () => this.friend(), 'F')); this.held.delete('btn');
  }
  private midUi() {
    const S = this.run.sim, m = this.run.mode, mid = this.mid; let boss: Unit | null = null, hpI: HTMLElement | null = null, poI: HTMLElement | null = null, t0 = ''; const tm = h('div', { style: 'font-size:1.25rem' }), note = h('div'), box = h('.boss'); mid.append(box, tm, note);
    if (m === 'arena') { const f = S.sides[1]!, ts = f.units.map((u) => { const i = h('i'); return { u, i, e: h('span.alt', { style: 'display:inline-block;margin:0 .15rem' }, portrait(u.def.id), h('span.hpb', i)) }; }); box.append(h('b', this.run.title), h('div', ts.map((x) => x.e))); this.midUpd = () => { for (const { u, i, e } of ts) { i.style.width = `${clamp(u.hp / u.stats.hp) * 100}%`; e.classList.toggle('dead', u.dead); } time(); }; } else this.midUpd = () => {
      const b = S.units.find((u) => u.opt.boss && !u.dead) ?? null; if (b !== boss) { boss = b; box.replaceChildren(); if (b) { const hb = bar(1, 'wax'), pb = bar(1, 'poise'); hpI = hb.querySelector('i'); poI = pb.querySelector('i'); box.append(h('b', elIcon(b.def.el), ' ', b.def.name), hb, pb); } } if (b && hpI && poI) { hpI.style.width = `${clamp(b.hp / b.stats.hp) * 100}%`; poI.style.width = `${clamp(b.poise / Math.max(1, b.poiseMax)) * 100}%`; }
      let s = ''; if (!b) s = m === 'stage' ? `${this.run.sub}, 구역 ${Math.min(S.room + 1, S.level.rooms.length - 1)}/${S.level.rooms.length - 1}` : m === 'daily' ? `${Math.max(1, Math.min(4, S.wave + 1))}/4번째 무리` : ''; if (note.textContent !== s) note.textContent = s; time();
    };
    const time = () => { const s = S.timeLimit ? clock(S.timeLimit - S.t) : m === 'tower' ? '' : ''; if (s !== t0) { t0 = s; tm.textContent = s; tm.style.color = S.timeLimit && S.timeLimit - S.t < 15 ? '#ff9a8a' : ''; } };
  }
  frame(dt: number) {
    const S = this.run.sim, H = this.held, k = this.stick; if (!this.paused && this.live) { let x = (H.has('r') ? 1 : 0) - (H.has('l') ? 1 : 0), y = (H.has('d') ? 1 : 0) - (H.has('u') ? 1 : 0); const l = Math.hypot(x, y); if (l) { x /= l; y /= l; } else { x = k.x; y = k.y; } S.input.mx = x; S.input.mz = y; S.input.atk = H.has('a') || H.has('btn'); if (this.lesson === 0 && Math.hypot(x, y) > 0.3) { this.lessonN += dt; if (this.lessonN > 0.7) this.learn('move'); } }
    if (this.act !== this.side.active) this.layout(); for (const f of this.upd) f(); this.midUpd(); if (this.live) this.view.frame(dt);
    if (S.over && !this.over) { this.endT += dt; if (this.endT > (S.win ? 2.3 : 1.7)) { this.over = true; const r = this.run.finish(); this.el.querySelectorAll('.pad,.act,.tl0,.tr0,.tc0,.hint').forEach((e) => ((e as HTMLElement).style.display = 'none')); void this.a.finish(this.run, r); } }
  }
  private event(e: Ev) {
    if (e.e === 'hit') { if (e.u === this.hero && e.dmg > e.u.stats.hp * 0.05) { this.hurt.style.opacity = String(clamp(0.3 + (e.dmg / e.u.stats.hp) * 2, 0, 0.9)); window.setTimeout(() => (this.hurt.style.opacity = this.hero.hp / this.hero.stats.hp < 0.25 ? '.35' : '0'), 130); } if (e.src === this.hero && this.run.sim.input.atk) this.learn('hit', 4); } else if (e.e === 'skill' && e.u === this.hero) this.learn('skill'); else if (e.e === 'tag' && e.to.team === 0) { this.hurt.style.opacity = '0'; if (e.from) this.learn('tag'); }
    else if (e.e === 'boss') this.say(e.u.def.name); else if (e.e === 'wave' && this.run.mode === 'tower') this.say(`${this.floor0 + this.run.sim.wave + 1}층`); else if (e.e === 'end') { if (this.lesson >= 0) this.teach(99); this.say(e.win ? '승리' : '쓰러졌습니다'); if (e.win) this.a.au.music(''); }
  }
  private get floor0() { return parseInt(this.run.sub, 10) - 1; }
  say(t: string) { this.el.querySelector('.say')?.remove(); const e = h('.say', t); this.el.append(e); window.setTimeout(() => e.remove(), 1750); }
  private teach(i: number) { this.lesson = i; this.lessonN = 0; this.hintEl?.remove(); this.hintEl = null; this.a.G.s.tut = Math.max(this.a.G.s.tut, Math.min(i, LESSON.length)); if (i < LESSON.length && (i < 3 || this.side.units.length > 1)) { this.hintEl = h('.hint', { role: 'status' }, LESSON[i].t); this.el.append(this.hintEl); } else { if (i < 99) { this.hintEl = h('.hint', '잘했습니다. 오른쪽 위 자동 단추를 켜면 알아서 싸웁니다.'); this.el.append(this.hintEl); const e = this.hintEl; window.setTimeout(() => e.remove(), 6000); } this.lesson = -1; } }
  private learn(k: string, need = 1) { if (this.lesson < 0 || LESSON[this.lesson].ok !== k) return; if (++this.lessonN < need && k !== 'move') return; this.teach(this.lesson + 1); }

  /* ── 멈춤과 결과 ── */
  pause(quiet = false) {
    if (!this.live || this.over || this.run.sim.over || this.paused) return; this.view.paused = true; this.held.clear(); void quiet; const s = this.a.G.s.set, rng = (k: 'bgm' | 'sfx', t: string) => { const i = h('input', { type: 'range', min: 0, max: 100, value: Math.round(s[k] * 100), 'aria-label': t }) as HTMLInputElement; i.addEventListener('input', () => { s[k] = +i.value / 100; this.a.applySet(); }); return h('label', t, i); };
    this.paused = this.a.modal((c) => h('div', h('h2', '잠시 멈춤'), h('p.dim', `${this.run.title}, ${clock(this.run.sim.t)} 지남`), rng('bgm', '음악'), rng('sfx', '효과음'), h('p.dim', '이동 WASD, 공격 J, 기술 K와 L, 교대 Q와 E, 친구 F, 자동 T, 속도 R'), h('.row', h('button.btn.q', { onclick: () => { c(); this.quit(); } }, this.run.mode === 'stage' ? '포기하고 나가기' : '여기서 끝내기'), h('button.btn', { onclick: c }, '계속 싸우기'))), { done: () => { this.paused = null; this.view.paused = false; this.a.save(); } });
  }
  private quit() { this.a.repeat = false; if (this.run.mode === 'stage') return this.a.leave(); this.over = true; this.view.paused = true; void this.a.finish(this.run, this.run.finish()); }
  result(r: Result) {
    const a = this.a, stage = r.mode === 'stage', loot = r.loot, box = h('.leaf.gilt'); a.au.music(''); if (r.win) a.au.sfx('fanfare', 0.7);
    box.append(h('h1', r.mode === 'arena' ? (r.win ? '승리' : '패배') : stage || r.mode === 'daily' ? (r.win ? '봉인 완료' : '물러났습니다') : r.title), h('p.dim', `${stage || r.mode === 'daily' || r.mode === 'arena' ? `${r.title}, ` : ''}${clock(r.time)} 걸림`)); if (r.note) box.append(h('p.gold', r.note));
    if (r.goals && r.win) box.append(h('.big3', { role: 'img', 'aria-label': `별 ${r.stars}개` }, [0, 1, 2].map((i) => { const s = icon('star', i < r.stars! ? 'y' : ''); s.style.setProperty('--d', `${0.15 + i * 0.22}s`); return s; })), h('.row', r.goals.map(([t, ok]) => h('span', { class: ok ? 'good' : 'dim' }, icon(ok ? 'check' : 'close'), ' ', t))));
    if (!r.win && (stage || r.mode === 'daily')) box.append(h('p', this.advice()), h('.row', h('button.btn.q', { onclick: () => { a.repeat = false; a.stack.push({ k: 'mons', p: {} }); a.leave(); } }, '몬스터 키우기'), h('button.btn.q', { onclick: () => { a.repeat = false; a.stack.push({ k: 'gear', p: {} }); a.leave(); } }, '장비 살펴보기'))); else box.append(lootRow(loot, r.got.mons));
    if (r.xp.length) box.append(h('.xpr', r.xp.map((x) => { const o = a.G.mon(x.uid)!; return h('.li', monTile({ id: o.id }), h('.tx', h('b', x.up ? `Lv ${x.from} → ${x.to}` : `Lv ${x.to}`), x.up ? h('small.good', '레벨 상승') : h('small', MON[o.id].name))); }))); if (r.up) box.append(h('p.gold', `봉인사 레벨이 ${a.G.s.lv}이 되었습니다. 열쇠를 채우고 밀랍 ${r.up * 10}을 받았습니다.`));
    const row = h('.row', { style: 'justify-content:flex-end' }), go = (f: () => void) => () => { clearInterval(this.count); f(); }; row.append(h('button.btn.q', { onclick: go(() => { a.repeat = false; a.leave(); }) }, '나가기')); if (a.again) row.append(h('button.btn.q', { onclick: go(() => a.retry()) }, stage ? '한 번 더' : '다시 도전')); const nx = r.win && this.run.next; if (nx) row.append(seal('다음 스테이지', go(() => { a.repeat = false; nx(); }))); box.append(row);
    if (a.repeat && a.again && r.win) { let n = 4; const t = h('p.dim'), up = () => (t.textContent = `${n}초 뒤 다시 시작합니다.`); up(); row.before(h('.row', t, h('button.btn.q.sm', { onclick: () => { clearInterval(this.count); a.repeat = false; t.parentElement!.remove(); } }, '반복 멈추기'))); this.count = window.setInterval(() => { if (--n <= 0) { clearInterval(this.count); a.retry(); } else up(); }, 1000); }
    this.el.append(h('.end', { style: 'pointer-events:auto' }, box)); (row.lastElementChild as HTMLElement).focus({ preventScroll: true }); a.save();
  }
  private advice() { const g = this.a.G, t = g.teamMons(), low = t.find((m) => m.lv < 15), en = t.find((m) => m.enh < 3); if (t.length < 3) return '팀에 빈자리가 있습니다. 셋을 채우면 교대하며 오래 버틸 수 있습니다.'; if (low) return `${MON[low.id].name}의 레벨이 ${low.lv}입니다. 앞 스테이지를 몇 번 돌면 금방 오릅니다.`; if (en) return `${MON[en.id].name}을 강화하면 한 단계마다 공격력과 체력이 8%씩 오릅니다.`; return '장비를 갈아 끼우거나, 다 키운 같은 등급 둘을 합성해 보세요.'; }
  dispose() { clearInterval(this.count); this.live = false; for (const f of this.off) f(); this.view?.dispose(); this.el.remove(); }
}
