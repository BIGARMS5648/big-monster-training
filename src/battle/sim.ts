import { Rng, TAU, angDiff, clamp, dampAng, dist } from '../core/math';
import { MON, MonsterDef } from '../data/monsters';
import { Element, SkillDef, elementMul } from '../data/types';
import type { Stats } from '../logic/stats';
import { Level, confine } from './level';
import { castSkill } from './skills';
import { bossThink } from './boss';

export type Style = 'slash' | 'heavy' | 'thrust' | 'dual' | 'bow' | 'gun' | 'cast' | 'body';
interface Swing { clip: string; dur: number; hit: number; pow: number; range: number; arc: number; step?: number }
/** 평타 연계. 클립 이름과 타격 시점은 애니메이션과 같은 값을 쓴다. */
export const ATTACK: Record<Style, Swing[]> = {
  slash: [{ clip: 'slash1', dur: 0.46, hit: 0.48, pow: 1, range: 2, arc: 2.3, step: 0.35 }, { clip: 'slash2', dur: 0.44, hit: 0.46, pow: 1, range: 2, arc: 2.3, step: 0.35 }, { clip: 'slash3', dur: 0.62, hit: 0.51, pow: 1.6, range: 2.3, arc: 1.8, step: 0.7 }],
  heavy: [{ clip: 'heavy1', dur: 0.72, hit: 0.52, pow: 1.65, range: 2.4, arc: 2.5, step: 0.45 }, { clip: 'heavy2', dur: 0.72, hit: 0.5, pow: 1.65, range: 2.4, arc: 2.7, step: 0.4 }, { clip: 'heavy3', dur: 0.92, hit: 0.56, pow: 2.6, range: 2.7, arc: 2, step: 0.6 }],
  thrust: [{ clip: 'thrust1', dur: 0.42, hit: 0.48, pow: 1, range: 2.7, arc: 1.1, step: 0.4 }, { clip: 'thrust2', dur: 0.4, hit: 0.46, pow: 1, range: 2.7, arc: 1.1, step: 0.4 }, { clip: 'thrust3', dur: 0.66, hit: 0.5, pow: 1.6, range: 2.6, arc: 2.6, step: 0.3 }],
  dual: [{ clip: 'dual1', dur: 0.32, hit: 0.5, pow: 0.72, range: 1.8, arc: 2, step: 0.35 }, { clip: 'dual2', dur: 0.32, hit: 0.5, pow: 0.72, range: 1.8, arc: 2, step: 0.35 }, { clip: 'dual3', dur: 0.52, hit: 0.53, pow: 1.4, range: 2, arc: 2.4, step: 0.6 }],
  bow: [{ clip: 'bow1', dur: 0.56, hit: 0.5, pow: 1.12, range: 8.5, arc: 0 }], gun: [{ clip: 'gun1', dur: 0.54, hit: 0.4, pow: 1.08, range: 8, arc: 0 }],
  cast: [{ clip: 'cast1', dur: 0.52, hit: 0.5, pow: 1.08, range: 6.8, arc: 0 }, { clip: 'cast2', dur: 0.54, hit: 0.52, pow: 1.12, range: 6.8, arc: 0 }],
  body: [{ clip: 'body1', dur: 0.52, hit: 0.5, pow: 1.05, range: 1.9, arc: 2, step: 0.5 }, { clip: 'body2', dur: 0.5, hit: 0.52, pow: 1.05, range: 1.9, arc: 2.4, step: 0.3 }, { clip: 'body3', dur: 0.7, hit: 0.66, pow: 1.7, range: 2.2, arc: 6.3, step: 0.6 }],
};
const STYLES: Record<string, Style> = { great: 'heavy', axe: 'heavy', hammer: 'heavy', anchor: 'heavy', scythe: 'heavy', spear: 'thrust', halberd: 'thrust', fork: 'thrust', dagger: 'dual', claw: 'dual', sickle: 'dual', bow: 'bow', crossbow: 'gun', staff: 'cast', wand: 'cast', book: 'cast', lute: 'cast', lantern: 'cast', torch: 'cast', bell: 'cast', censer: 'cast' };
export const styleOf = (d: MonsterDef): Style => (d.look.rig === 'floater' ? 'cast' : d.look.rig === 'quad' ? 'body' : d.look.rig === 'critter' ? (d.role === 'mage' || d.role === 'healer' ? 'cast' : 'body') : STYLES[d.look.weapon ?? ''] ?? 'slash');
/** 리그가 가진 클립으로 바꾼다. 떠다니거나 작은 몸은 마법 동작이 몸통 동작이다. */
export const clipFor = (d: MonsterDef, c: string) => {
  const st = styleOf(d), big = st === 'heavy' || st === 'slash' || st === 'thrust'; if (d.look.rig === 'critter') return c.startsWith('cast') ? 'body2' : c;
  if ((c === 'cast1' || c === 'cast2') && st !== 'cast') return st === 'bow' || st === 'gun' ? `${st}1` : `${st}2`; if (c === 'slam' && big) return 'heavy3'; return c === 'heavy3' && !big ? 'slam' : c;
};

export type StatusK = 'burn' | 'slow' | 'stun' | 'poison' | 'weak' | 'rally' | 'invuln';
export interface Status { t: number; v: number; tick?: number; src?: Unit }
export interface Act { t: number; dur: number; ev: { t: number; f: () => void }[]; vx?: number; vz?: number; v0?: number; v1?: number; turn?: number; armor?: boolean; cancel?: number; kind: 'atk' | 'skill' | 'hit' | 'tag' | 'boss'; onStep?: (dt: number, u: Unit) => void }
export class Unit {
  x = 0; z = 0; yaw = 0; hp: number; shield = 0; dead = false; out = false; deadT = 0;
  clip = 'idle'; clipSeq = 0; clipDur = 0; act: Act | null = null; cd = [0, 0]; combo = 0; comboT = 0; atkGap = 0; st: Partial<Record<StatusK, Status>> = {};
  poise = 0; poiseMax = 0; kx = 0; kz = 0; target: Unit | null = null; think = 0; life = Infinity; aggro = false; style: Style; rad: number; scale: number; spawnT = 0; dmgDone = 0; phase = 0; pat = 0; hitBy = 0; swing = 0;
  constructor(public id: number, public def: MonsterDef, public stats: Stats, public team: 0 | 1, public opt: { boss?: boolean; elite?: boolean; mob?: boolean; friend?: boolean; lv: number; uid?: number }) {
    this.hp = stats.hp; this.style = styleOf(def); this.scale = (def.look.scale ?? 1) * (opt.elite ? 1.45 : 1); this.rad = clamp((opt.boss ? 0.46 : 0.32) * this.scale, 0.3, 1.9); if (opt.boss) this.poise = this.poiseMax = stats.hp * 0.3;
  }
  get alive() { return !this.dead && !this.out; }
  get stunned() { return !!this.st.stun; }
  play(c: string, dur = 0) { this.clip = clipFor(this.def, c); this.clipDur = dur; this.clipSeq++; }
}
export interface Proj { id: number; x: number; z: number; y: number; vx: number; vz: number; r: number; ttl: number; pow: number; src: Unit; el: Element; kind: 'arrow' | 'orb' | 'dagger' | 'big' | 'bullet' | 'bone'; home?: Unit; pierce?: boolean; boom?: number; hits: Set<number>; status?: SkillDef['status']; dead?: boolean }
export interface Zone { id: number; shape: 'circle' | 'line' | 'cone' | 'ring'; x: number; z: number; r: number; ang?: number; len?: number; arc?: number; inner?: number; delay: number; max: number; dur: number; tick: number; next: number; pow: number; src: Unit; el: Element; status?: SkillDef['status']; push?: number; warn: boolean; fx: string; follow?: Unit; hits?: number; pull?: number; t: number; dead?: boolean; heavy?: boolean }
export type Ev =
  | { e: 'hit'; u: Unit; src: Unit; dmg: number; crit: boolean; adv: number; el: Element; heavy: boolean; kill: boolean } | { e: 'heal'; u: Unit; v: number } | { e: 'shield'; u: Unit }
  | { e: 'swing'; u: Unit; r: number; arc: number; el: Element; heavy: boolean; idx: number; time: number } | { e: 'skill'; u: Unit; def: SkillDef; slot: number } | { e: 'boom'; x: number; z: number; r: number; el: Element; fx: string; zone?: Zone }
  | { e: 'zone'; z: Zone } | { e: 'chain'; pts: [number, number][]; el: Element } | { e: 'beam'; u: Unit; len: number; dur: number; el: Element; w: number } | { e: 'tag'; from: Unit | null; to: Unit } | { e: 'spawn'; u: Unit } | { e: 'gate'; i: number }
  | { e: 'boss'; u: Unit } | { e: 'break'; u: Unit } | { e: 'phase'; u: Unit } | { e: 'status'; u: Unit; k: StatusK } | { e: 'wave'; n: number } | { e: 'end'; win: boolean } | { e: 'friend'; u: Unit; on: boolean } | { e: 'shot'; u: Unit; el: Element } | { e: 'leap'; u: Unit; x: number; z: number; r: number } | { e: 'dash'; u: Unit; dur: number };
export interface Side { units: Unit[]; active: number; tagCd: number; auto: boolean; human: boolean; friend: { def: MonsterDef; stats: Stats; lv: number } | null; friendCd: number; friendUnit: Unit | null; dieT: number }
export interface Input { mx: number; mz: number; atk: boolean; skill: number; tag: number; friend: boolean }
export const noInput = (): Input => ({ mx: 0, mz: 0, atk: false, skill: -1, tag: -1, friend: false });
export interface MobMul { hp: number; atk: number; lv: number }

export class Sim {
  units: Unit[] = []; projs: Proj[] = []; zones: Zone[] = []; sides: [Side | null, Side | null] = [null, null]; t = 0; room = 0; wave = -1; over = 0; win = false; idc = 1; rng: Rng; input = noInput(); kills = 0; deaths = 0; drops = 0;
  timeLimit = 0; onEv: (e: Ev) => void = () => {}; waves: ((n: number) => { id: string; elite?: boolean; boss?: boolean }[]) | null = null; waveT = 0; maxWave = Infinity; mul: MobMul; mobStats: (d: MonsterDef, m: MobMul, o: { elite?: boolean; boss?: boolean }) => Stats; slowmo = 1;
  constructor(public level: Level, seed: number, mul: MobMul, mobStats: Sim['mobStats']) { this.rng = new Rng(seed); this.mul = mul; this.mobStats = mobStats; }
  emit(e: Ev) { this.onEv(e); }

  /* ── 편성 ── */
  addSide(i: 0 | 1, team: { id: string; stats: Stats; lv: number; uid?: number; hp?: number }[], o: { auto: boolean; human: boolean; friend?: Side['friend']; x: number; z: number; yaw: number }) {
    const units = team.map((m, k) => { const u = new Unit(this.idc++, MON[m.id], m.stats, i, { lv: m.lv, uid: m.uid }); u.out = k > 0; u.x = o.x; u.z = o.z; u.yaw = o.yaw; if (m.hp !== undefined) u.hp = m.hp; this.units.push(u); return u; });
    this.sides[i] = { units, active: 0, tagCd: 0, auto: o.auto, human: o.human, friend: o.friend ?? null, friendCd: 0, friendUnit: null, dieT: 0 }; this.emit({ e: 'spawn', u: units[0] });
  }
  get hero() { const s = this.sides[0]!; return s.units[s.active]; }
  spawn(id: string, x: number, z: number, o: { elite?: boolean; boss?: boolean } = {}, team: 0 | 1 = 1) {
    const d = MON[id], u = new Unit(this.idc++, d, this.mobStats(d, this.mul, o), team, { ...o, mob: true, lv: this.mul.lv }); u.x = x; u.z = z; u.spawnT = o.boss ? 1.4 : 0.55; u.yaw = Math.atan2(this.hero.x - x, this.hero.z - z); u.atkGap = this.rng.range(0.4, 1.6); confine(this.level, u, u.rad); this.units.push(u); this.emit({ e: 'spawn', u }); if (o.boss) this.emit({ e: 'boss', u }); return u;
  }

  /* ── 진행 ── */
  step(dt: number) {
    if (this.over > 9) return; this.t += dt; if (this.over) this.over += dt;
    if (!this.over) this.progress(dt);
    for (const s of this.sides) if (s) this.sideStep(s, dt);
    for (const u of this.units) this.unitStep(u, dt);
    this.separate(); this.projStep(dt); this.zoneStep(dt);
    this.units = this.units.filter((u) => !(u.dead && u.deadT > 1.6 && u.opt.mob) && !(u.opt.friend && u.out && u.deadT > 1)); this.input.skill = -1; this.input.tag = -1; this.input.friend = false;
  }
  foes(team: number) { return this.units.filter((u) => u.team !== team && u.alive && u.spawnT <= 0); }
  mates(team: number) { return this.units.filter((u) => u.team === team && u.alive); }
  nearest(u: Unit, max = 99, cone = 0) {
    let b: Unit | null = null, bd = max; for (const f of this.units) { if (f.team === u.team || !f.alive || f.spawnT > 0) continue; let d = dist(u.x, u.z, f.x, f.z) - f.rad; if (cone) d += Math.abs(angDiff(u.yaw, Math.atan2(f.x - u.x, f.z - u.z))) * cone; if (d < bd) { bd = d; b = f; } } return b;
  }
  private finish(win: boolean) { if (this.over) return; this.over = 0.001; this.win = win; for (const z of this.zones) z.dead = true; for (const p of this.projs) p.dead = true; this.emit({ e: 'end', win }); if (win) for (const m of this.mates(0)) if (!m.act) m.play('win'); }
  private progress(dt: number) {
    const L = this.level, mobs = this.units.some((u) => u.team === 1 && u.opt.mob && !u.dead);
    if (this.timeLimit && this.t >= this.timeLimit) return this.finish(this.sides[1] ? this.hpFrac(0) > this.hpFrac(1) : false);
    if (this.sides[1]) { if (this.sides[1].units.every((u) => u.dead)) return this.finish(true); }
    else if (this.waves) {
      if (!mobs) { this.waveT -= dt; if (this.waveT <= 0) { this.wave++; if (this.wave >= this.maxWave) return this.finish(true); this.waveT = 1.1; this.emit({ e: 'wave', n: this.wave }); const w = this.waves(this.wave), r = L.rooms[0].r; w.forEach((m, i) => { const a = (i / w.length) * TAU + this.rng.range(0, 0.6), k = m.boss ? 0 : r * 0.62; this.spawn(m.id, L.rooms[0].x + Math.sin(a) * k, L.rooms[0].z + Math.cos(a) * k - (m.boss ? 3 : 0), m); }); } }
    } else {
      const nx = this.room + 1; if (nx < L.rooms.length) {
        const r = L.rooms[nx]; if (this.wave < 0) { if (dist(this.hero.x, this.hero.z, r.x, r.z) < r.r - 0.6) { this.wave = 0; L.gates[this.room].open = false; L.gates[this.room].passed = true; this.spawnWave(r.waves[0], 0); } }
        else if (!mobs) { this.wave++; if (this.wave < r.waves.length) this.spawnWave(r.waves[this.wave], this.wave); else { this.room = nx; this.wave = -1; if (nx === L.rooms.length - 1) this.finish(true); else { L.gates[nx].open = true; this.emit({ e: 'gate', i: nx }); } } }
      }
    }
    if (this.sides[0]!.units.every((u) => u.dead)) this.finish(false);
  }
  private spawnWave(w: { id: string; x: number; z: number; elite?: boolean; boss?: boolean }[], n: number) { this.emit({ e: 'wave', n }); for (const s of w) this.spawn(s.id, s.x, s.z, s); }
  hpFrac(i: 0 | 1) { const u = this.sides[i]!.units; return u.reduce((a, b) => a + Math.max(0, b.hp), 0) / u.reduce((a, b) => a + b.stats.hp, 0); }

  /* ── 조작과 자동전투 ── */
  private sideStep(s: Side, dt: number) {
    s.tagCd = Math.max(0, s.tagCd - dt); s.friendCd = Math.max(0, s.friendCd - dt); const u = s.units[s.active];
    for (const b of s.units) if (b.out && !b.dead) { b.hp = Math.min(b.stats.hp, b.hp + b.stats.hp * 0.009 * dt); for (let i = 0; i < 2; i++) b.cd[i] = Math.max(0, b.cd[i] - dt * 0.7); }
    if (s.friendUnit && (s.friendUnit.dead || (s.friendUnit.life -= dt) <= 0)) { const f = s.friendUnit; if (!f.dead) { f.out = true; f.deadT = 0; } this.emit({ e: 'friend', u: f, on: false }); s.friendUnit = null; }
    if (u.dead) { s.dieT += dt; if (s.dieT > 0.75) { const n = s.units.findIndex((x) => !x.dead); if (n >= 0) this.tag(s, n, true); } return; }
    if (this.over) return; const I = s.human ? this.input : noInput();
    if (I.friend) this.callFriend(s); if (I.tag >= 0) this.tag(s, I.tag);
    const v = s.units[s.active]; if (v.stunned) return; const moving = Math.hypot(I.mx, I.mz) > 0.15;
    if (I.skill >= 0) this.useSkill(v, I.skill);
    if (moving) { if (!v.act || (v.act.cancel !== undefined && v.act.t > v.act.cancel)) { v.act = null; this.move(v, I.mx, I.mz, dt); } return; }
    if (I.atk) { const t = this.nearest(v, 7, 0.8), rg = ATTACK[v.style][0].range; if (t && dist(v.x, v.z, t.x, t.z) - t.rad > rg * 0.92 && !v.act) this.move(v, t.x - v.x, t.z - v.z, dt); else this.attack(v, t); return; }
    if (s.auto) this.autoPlay(s, v, dt); else if (!v.act && v.clip === 'run') v.play('idle');
  }
  private autoPlay(s: Side, u: Unit, dt: number) {
    const foe = this.nearest(u), hp = u.hp / u.stats.hp;
    if (!foe) { if (this.sides[1] || this.waves) { if (!u.act && u.clip === 'run') u.play('idle'); return; } this.walkOn(u, dt); return; }
    const d = dist(u.x, u.z, foe.x, foe.z) - foe.rad;
    if (s.tagCd <= 0 && !u.act) {
      const alt = s.units.map((b, i) => ({ b, i })).filter(({ b, i }) => i !== s.active && !b.dead); const best = alt.sort((a, b) => b.b.hp / b.b.stats.hp - a.b.hp / a.b.stats.hp)[0];
      if (best && hp < 0.32 && best.b.hp / best.b.stats.hp > hp + 0.2) { this.tag(s, best.i); return; }
      const fresh = alt.find(({ b }) => b.hp / b.stats.hp > 0.45 && b.cd[0] <= 0 && b.cd[1] <= 0); if (fresh && u.cd[0] > 2.5 && u.cd[1] > 2.5) { this.tag(s, fresh.i); return; }
    }
    if (s.friend && s.friendCd <= 0 && (foe.opt.boss || this.foes(u.team).length >= 4 || hp < 0.4)) this.callFriend(s);
    if (!u.act) for (const i of [1, 0]) if (u.cd[i] <= 0 && this.worth(u, u.def.skills[i], d, hp)) { this.useSkill(u, i); return; }
    this.engage(u, foe, d, dt);
  }
  worth(u: Unit, k: SkillDef, d: number, hp: number) {
    if (k.k === 'heal') return hp < 0.68 || this.mates(u.team).some((m) => m.hp / m.stats.hp < 0.5); if (k.k === 'shield') return hp < 0.85 && d < 5; if (k.k === 'rally') return d < 6;
    const near = { cleave: (k.r ?? 2) + 0.4, spin: (k.r ?? 2) + 0.4, nova: (k.r ?? 3) * 0.8, dash: k.len ?? 5, flurry: 2.2, leap: 6, beam: (k.len ?? 6) * 0.8, march: (k.len ?? 7) * 0.8 }[k.k as string] ?? 7; return d < near;
  }
  /** 사이에 벽이 없는지 본다. 모서리를 사이에 둔 원거리 교착을 막는다. */
  sees(u: Unit, f: Unit) { for (let i = 1; i < 6; i++) { const k = i / 6; if (this.level.sdf(u.x + (f.x - u.x) * k, u.z + (f.z - u.z) * k) > 0.55) return false; } return true; }
  engage(u: Unit, foe: Unit, d: number, dt: number) {
    const rg = ATTACK[u.style][0].range; if (u.act) return; if (rg > 5 && d > 1.5 && !this.sees(u, foe)) return this.move(u, foe.x - u.x, foe.z - u.z, dt); const kite = rg > 5 && d < 2.6 && !u.opt.boss && u.opt.mob;
    if (d > rg * 0.88) this.move(u, foe.x - u.x, foe.z - u.z, dt); else if (kite && u.atkGap > 0) this.move(u, u.x - foe.x, u.z - foe.z, dt, 0.6);
    else if (u.atkGap <= 0) this.attack(u, foe); else { u.yaw = dampAng(u.yaw, Math.atan2(foe.x - u.x, foe.z - u.z), 9, dt); if (u.clip === 'run') u.play('idle'); }
  }
  private walkOn(u: Unit, dt: number) {
    if (u.act) return; const L = this.level, n = this.room + 1; if (n >= L.rooms.length) return; const r = L.rooms[n], g = L.gates[this.room]; let tx = r.x, tz = r.z;
    if (g) { const s = Math.sin(g.ang), c = Math.cos(g.ang), al = (u.x - g.x) * s + (u.z - g.z) * c, la = (u.x - g.x) * c - (u.z - g.z) * s; if (al < 0.6 && Math.abs(la) > 0.9) { tx = g.x - s * 1.2; tz = g.z - c * 1.2; if (dist(u.x, u.z, tx, tz) < 1) { tx = g.x + s * 2; tz = g.z + c * 2; } } }
    this.move(u, tx - u.x, tz - u.z, dt);
  }
  move(u: Unit, dx: number, dz: number, dt: number, k = 1) {
    const l = Math.hypot(dx, dz); if (l < 0.05) return; const sp = u.stats.move * (u.opt.mob ? (u.opt.boss ? 0.62 : 0.68) : 1) * (u.st.slow ? 0.55 : 1) * k; u.x += (dx / l) * sp * dt; u.z += (dz / l) * sp * dt; u.yaw = dampAng(u.yaw, Math.atan2(dx, dz), 14, dt); if (u.clip !== 'run') u.play('run');
  }
  tag(s: Side, i: number, forced = false) {
    const from = s.units[s.active], to = s.units[i]; if (!to || i === s.active || to.dead || (!forced && (s.tagCd > 0 || from.stunned))) return false;
    s.active = i; s.tagCd = 5; s.dieT = 0; to.out = false; to.x = from.x; to.z = from.z; to.yaw = from.yaw; to.act = null; to.st = {}; if (!from.dead) { from.out = true; from.act = null; from.deadT = 0; }
    to.st.invuln = { t: 1, v: 1 }; const pow = 1.9 * (1 + to.stats.tag); to.play('leap', 0.5);
    to.act = { t: 0, dur: 0.5, kind: 'tag', armor: true, cancel: 0.36, ev: [{ t: 0.3, f: () => { this.emit({ e: 'boom', x: to.x, z: to.z, r: 2.7, el: to.def.el, fx: 'tag' }); for (const f of this.foes(to.team)) if (dist(f.x, f.z, to.x, to.z) - f.rad < 2.7) { this.damage(to, f, pow, { heavy: true }); this.push(f, to.x, to.z, 1.6); } } }] };
    this.emit({ e: 'tag', from, to }); return true;
  }
  callFriend(s: Side) {
    if (!s.friend || s.friendCd > 0 || s.friendUnit) return; const h = s.units[s.active], u = new Unit(this.idc++, s.friend.def, s.friend.stats, h.team, { friend: true, lv: s.friend.lv }); u.x = h.x + 1; u.z = h.z + 1; confine(this.level, u, u.rad); u.life = 14; s.friendUnit = u; s.friendCd = 60; this.units.push(u); u.play('leap', 0.6); this.emit({ e: 'friend', u, on: true }); this.emit({ e: 'boom', x: u.x, z: u.z, r: 2.4, el: u.def.el, fx: 'tag' });
  }

  /* ── 행동 ── */
  attack(u: Unit, foe: Unit | null) {
    if (u.act || u.stunned || u.atkGap > 0) return; const C = ATTACK[u.style], sw = C[u.combo % C.length], sp = (1 + u.stats.haste + (u.st.rally ? u.st.rally.v * 0.5 : 0)) * (u.st.slow ? 0.8 : 1) * (u.opt.mob ? (u.opt.boss ? 0.62 : 0.66) : 1), dur = sw.dur / sp, idx = u.combo % C.length;
    if (foe) u.yaw = Math.atan2(foe.x - u.x, foe.z - u.z); u.play(sw.clip, dur); u.combo++; u.comboT = dur + 0.7; const hs = u.opt.mob ? u.scale : 1, heavy = idx === C.length - 1 && C.length > 1, R = sw.range + (hs - 1) * 1.1;
    u.act = { t: 0, dur, kind: 'atk', cancel: dur * (sw.hit + 0.16), ev: [{ t: dur * sw.hit, f: () => {
      if (sw.arc) { for (const f of this.foes(u.team)) { const dx = f.x - u.x, dz = f.z - u.z, d = Math.hypot(dx, dz) - f.rad; if (d < R && (d < 0.4 || Math.abs(angDiff(u.yaw, Math.atan2(dx, dz))) < sw.arc / 2)) { this.damage(u, f, sw.pow, { heavy }); if (heavy) this.push(f, u.x, u.z, 0.9); } } }
      else { if (foe?.alive) u.yaw = Math.atan2(foe.x - u.x, foe.z - u.z); this.shoot(u, u.yaw, { pow: sw.pow, kind: u.style === 'bow' ? 'arrow' : u.style === 'gun' ? 'bullet' : 'orb', home: u.style === 'cast' ? foe ?? undefined : undefined, speed: u.opt.mob ? 7.5 : u.style === 'cast' ? 13 : 20 }); }
    } }], v0: dur * sw.hit * 0.5, v1: dur * sw.hit, vx: Math.sin(u.yaw) * (sw.step ?? 0) / (dur * sw.hit * 0.5), vz: Math.cos(u.yaw) * (sw.step ?? 0) / (dur * sw.hit * 0.5) };
    if (foe && dist(u.x, u.z, foe.x, foe.z) - foe.rad < 0.9) { u.act.vx = u.act.vz = 0; }
    if (sw.arc) this.emit({ e: 'swing', u, r: R, arc: sw.arc, el: u.def.el, heavy, idx, time: dur * sw.hit });
    if (u.opt.mob && idx === C.length - 1) u.atkGap = this.rng.range(1, 2); else if (u.opt.mob) u.atkGap = this.rng.range(0.5, 1.3);
  }
  useSkill(u: Unit, i: number) {
    const k = u.def.skills[i]; if (!k || u.cd[i] > 0 || u.stunned || (u.act && u.act.kind !== 'atk')) return false; u.cd[i] = k.cd * (1 - u.stats.cdr); u.combo = 0; castSkill(this, u, k); this.emit({ e: 'skill', u, def: k, slot: i }); return true;
  }
  shoot(u: Unit, a: number, o: { pow: number; kind: Proj['kind']; home?: Unit; speed?: number; r?: number; ttl?: number; pierce?: boolean; boom?: number; status?: SkillDef['status']; off?: number }) {
    const s = o.speed ?? 14, k = u.rad + 0.35; this.projs.push({ id: this.idc++, x: u.x + Math.sin(a) * k + Math.cos(a) * (o.off ?? 0), z: u.z + Math.cos(a) * k - Math.sin(a) * (o.off ?? 0), y: 0.75 * Math.min(1.6, u.scale), vx: Math.sin(a) * s, vz: Math.cos(a) * s, r: o.r ?? 0.28, ttl: o.ttl ?? 10 / s, pow: o.pow, src: u, el: u.def.el, kind: o.kind, home: o.home, pierce: o.pierce, boom: o.boom, status: o.status, hits: new Set() }); this.emit({ e: 'shot', u, el: u.def.el });
  }
  zone(z: Partial<Zone> & Pick<Zone, 'x' | 'z' | 'r' | 'pow' | 'src' | 'fx'>) {
    const q: Zone = { id: this.idc++, shape: 'circle', delay: 0, dur: 0, tick: 0.4, next: 0, el: z.src.def.el, warn: z.src.opt.mob === true, t: 0, max: z.delay ?? 0, ...z }; this.zones.push(q); this.emit({ e: 'zone', z: q }); return q;
  }
  inZone(z: Zone, x: number, y: number, r: number) {
    const dx = x - z.x, dz = y - z.z, d = Math.hypot(dx, dz); if (z.shape === 'circle') return d < z.r + r; if (z.shape === 'ring') return d < z.r + r && d > (z.inner ?? 0) - r * 0.4;
    if (z.shape === 'cone') return d < z.r + r && (d < 0.8 || Math.abs(angDiff(z.ang!, Math.atan2(dx, dz))) < z.arc! / 2 + 0.05); const s = Math.sin(z.ang!), c = Math.cos(z.ang!), al = dx * s + dz * c, la = dx * c - dz * s; return al > -r && al < z.len! + r && Math.abs(la) < z.r + r;
  }

  damage(src: Unit, u: Unit, pow: number, o: { heavy?: boolean; status?: SkillDef['status']; dot?: boolean } = {}) {
    if (!u.alive || this.over || u.st.invuln) return 0; const s = src.stats, adv = elementMul(src.def.el, u.def.el), crit = !o.dot && this.rng.next() < s.crit; let d = s.atk * pow * (1 - u.stats.def) * adv * this.rng.range(0.94, 1.06) * (1 + (src.st.rally?.v ?? 0)) * (1 + s.elem * (adv > 1 ? 1 : 0.6));
    if (crit) d *= s.critDmg; if (u.st.weak) d *= 1.22; if (u.poiseMax && u.st.stun) d *= 1.35; if (s.execute && u.hp / u.stats.hp < 0.35) d *= 1 + s.execute; if (this.sides[1] && !src.opt.mob) d *= 0.42;
    d = Math.max(1, Math.round(d)); let left = d; if (u.shield > 0) { const a = Math.min(u.shield, left); u.shield -= a; left -= a; } u.hp -= left; src.dmgDone += d; u.hitBy = src.id; u.aggro = true;
    if (s.leech && !o.dot) this.heal(src, d * s.leech, true); if (u.stats.thorns && !o.dot && src.alive && dist(src.x, src.z, u.x, u.z) < 3) { const r = Math.round(d * u.stats.thorns * 0.6); src.hp = Math.max(1, src.hp - r); }
    const kill = u.hp <= 0; if (kill) this.kill(u); else if (!o.dot) {
      if (o.status) this.status(u, o.status, src); if (u.poiseMax && !u.st.stun) { u.poise -= d * (o.heavy ? 1.3 : 0.8); if (u.poise <= 0) { u.poise = u.poiseMax; u.act = null; u.st.stun = { t: 4, v: 1 }; u.play('stun'); this.zones.forEach((z) => z.src === u && z.t < z.delay && (z.dead = true)); this.emit({ e: 'break', u }); } }
      const flinch = u.opt.mob && !u.opt.boss && !u.opt.elite && (o.heavy || !u.act || (u.act.kind === 'atk' && this.rng.next() < 0.35)); if (flinch && !u.act?.armor && !u.st.stun) { u.play('hit', 0.3); u.act = { t: 0, dur: 0.3, ev: [], kind: 'hit' }; u.atkGap = Math.max(u.atkGap, 0.4); }
    }
    this.emit({ e: 'hit', u, src, dmg: d, crit, adv, el: src.def.el, heavy: !!o.heavy, kill }); return d;
  }
  heal(u: Unit, v: number, quiet = false) { if (u.dead) return; const b = u.hp; u.hp = Math.min(u.stats.hp, u.hp + v); if (!quiet && u.hp - b > 1) this.emit({ e: 'heal', u, v: Math.round(u.hp - b) }); }
  status(u: Unit, k: NonNullable<SkillDef['status']>, src: Unit) {
    if (k === 'stun') { if (u.poiseMax) { u.poise -= u.poiseMax * 0.1; return; } const t = u.opt.mob ? 1.3 : 0.7; if (!u.st.stun) { u.st.stun = { t, v: 1 }; u.act = null; u.play('stun'); } } else u.st[k] = { t: k === 'weak' ? 5 : k === 'slow' ? 2.6 : 3, v: k === 'burn' ? 0.13 : 0.1, tick: 0.5, src }; this.emit({ e: 'status', u, k });
  }
  push(u: Unit, x: number, z: number, k: number) { if (u.opt.boss || u.st.invuln) return; const d = dist(u.x, u.z, x, z) || 1; if (u.opt.elite) k *= 0.35; u.kx += ((u.x - x) / d) * k * 7; u.kz += ((u.z - z) / d) * k * 7; }
  kill(u: Unit) { u.dead = true; u.hp = 0; u.act = null; u.st = {}; u.deadT = 0; u.play('die', 0.9); if (u.team === 1 && u.opt.mob) { this.kills++; if (u.opt.boss) for (const m of this.units) if (m.team === 1 && m.opt.mob && m !== u && !m.dead) this.kill(m); } if (u.team === 0 && !u.opt.friend) this.deaths++; }

  /* ── 단위 시간 처리 ── */
  private unitStep(u: Unit, dt: number) {
    if (u.dead || u.out) { u.deadT += dt; if (u.dead) { u.x += u.kx * dt; u.z += u.kz * dt; u.kx *= Math.exp(-6 * dt); u.kz *= Math.exp(-6 * dt); } return; }
    if (u.spawnT > 0) { u.spawnT -= dt; return; } for (let i = 0; i < 2; i++) u.cd[i] = Math.max(0, u.cd[i] - dt); u.atkGap = Math.max(0, u.atkGap - dt); if ((u.comboT -= dt) < 0) u.combo = 0; if (u.stats.regen && !this.over) u.hp = Math.min(u.stats.hp, u.hp + u.stats.hp * u.stats.regen * dt);
    for (const k of Object.keys(u.st) as StatusK[]) { const s = u.st[k]!; s.t -= dt; if ((k === 'burn' || k === 'poison') && (s.tick! -= dt) <= 0) { s.tick = 0.5; if (s.src) this.damage(s.src, u, s.v, { dot: true }); if (u.dead) return; } if (s.t <= 0) { delete u.st[k]; if (k === 'stun' && !u.act) u.play('idle'); } }
    u.x += u.kx * dt; u.z += u.kz * dt; u.kx *= Math.exp(-9 * dt); u.kz *= Math.exp(-9 * dt);
    if (u.act) { const a = u.act, p = a.t; a.t += dt; if (a.vx !== undefined && a.t > (a.v0 ?? 0) && p < (a.v1 ?? a.dur)) { u.x += a.vx * dt; u.z += a.vz! * dt; } a.onStep?.(dt, u); for (const e of a.ev) if (p <= e.t && a.t > e.t) { e.f(); if (u.act !== a) break; } if (u.act === a && a.t >= a.dur) { u.act = null; u.play('idle'); } }
    else if (!u.stunned && !this.over && (u.opt.mob || u.opt.friend)) this.mobThink(u, dt); confine(this.level, u, Math.min(u.rad, 0.9));
  }
  private mobThink(u: Unit, dt: number) {
    if (u.opt.boss) return bossThink(this, u, dt); if ((u.think -= dt) <= 0 || !u.target?.alive) { u.think = 0.5; u.target = this.nearest(u); } const f = u.target; if (!f) { if (u.opt.friend) { const h = this.sides[u.team]!.units[this.sides[u.team]!.active]; if (dist(u.x, u.z, h.x, h.z) > 2.2) this.move(u, h.x - u.x, h.z - u.z, dt); else if (u.clip === 'run') u.play('idle'); } else if (u.clip === 'run') u.play('idle'); return; }
    const d = dist(u.x, u.z, f.x, f.z) - f.rad; if ((u.opt.elite || u.opt.friend || (u.def.star >= 2 && this.t > 6)) && u.atkGap <= 0) for (const i of u.opt.elite || u.opt.friend ? [1, 0] : [0]) if (u.cd[i] <= 0 && this.worth(u, u.def.skills[i], d, u.hp / u.stats.hp)) { u.yaw = Math.atan2(f.x - u.x, f.z - u.z); if (this.useSkill(u, i)) { if (!u.opt.friend) { u.cd[i] *= 1.7; u.atkGap = 1.2; } return; } } this.engage(u, f, d, dt);
  }
  private separate() { const a = this.units.filter((u) => u.alive); for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) { const p = a[i], q = a[j], dx = q.x - p.x, dz = q.z - p.z, m = (p.rad + q.rad) * 0.86, d = Math.hypot(dx, dz); if (d < m && d > 1e-4) { const k = (m - d) / d, wp = p.opt.boss ? 0 : q.opt.boss ? 1 : 0.5; p.x -= dx * k * wp; p.z -= dz * k * wp; q.x += dx * k * (1 - wp); q.z += dz * k * (1 - wp); } } }
  private projStep(dt: number) {
    for (const p of this.projs) {
      if (p.home?.alive) { const a = Math.atan2(p.vx, p.vz), s = Math.hypot(p.vx, p.vz), n = a + clamp(angDiff(a, Math.atan2(p.home.x - p.x, p.home.z - p.z)), -1, 1) * Math.min(1, 7 * dt); p.vx = Math.sin(n) * s; p.vz = Math.cos(n) * s; } p.x += p.vx * dt; p.z += p.vz * dt; p.ttl -= dt; let end = p.ttl <= 0 || this.level.sdf(p.x, p.z) > 0.8;
      if (!end) for (const f of this.foes(p.src.team)) if (!p.hits.has(f.id) && dist(p.x, p.z, f.x, f.z) < p.r + f.rad + 0.12) { p.hits.add(f.id); if (p.boom) { end = true; break; } this.damage(p.src, f, p.pow, { status: p.status }); if (!p.pierce) { end = true; break; } }
      if (end) { p.dead = true; if (p.boom) { this.emit({ e: 'boom', x: p.x, z: p.z, r: p.boom, el: p.el, fx: 'burst' }); for (const f of this.foes(p.src.team)) if (dist(p.x, p.z, f.x, f.z) < p.boom + f.rad) { this.damage(p.src, f, p.pow, { status: p.status, heavy: true }); this.push(f, p.x, p.z, 0.8); } } }
    } this.projs = this.projs.filter((p) => !p.dead);
  }
  private zoneStep(dt: number) {
    for (const z of this.zones) {
      z.t += dt; if (z.src.dead && z.src.opt.mob && z.t < z.delay) z.dead = true; if (z.dead) continue; if (z.follow) { z.x = z.follow.x; z.z = z.follow.z; if (!z.follow.alive) z.dead = true; } if (z.t < z.delay) continue;
      if (z.pull) for (const f of this.foes(z.src.team)) if (!f.opt.boss && this.inZone(z, f.x, f.z, f.rad)) { const d = dist(f.x, f.z, z.x, z.z); if (d > 0.5) { f.x += ((z.x - f.x) / d) * z.pull * dt; f.z += ((z.z - f.z) / d) * z.pull * dt; } }
      if (z.t - z.delay >= z.next) { z.next += z.tick; if (!z.dur || z.next === z.tick) this.emit({ e: 'boom', x: z.x, z: z.z, r: z.r, el: z.el, fx: z.fx, zone: z }); for (const f of this.foes(z.src.team)) if (this.inZone(z, f.x, f.z, f.rad)) { this.damage(z.src, f, z.pow, { status: z.status, heavy: z.heavy ?? !z.dur }); if (z.push) this.push(f, z.x, z.z, z.push); } } if (z.t - z.delay >= z.dur) z.dead = true;
    } this.zones = this.zones.filter((z) => !z.dead);
  }
}
