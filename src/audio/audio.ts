import { TRACKS, score, Ev } from './music';
import { Drum, Inst, RANGE, SFX, drum, note, sfx } from './synth';

/** 소리 재생기. 첫 터치 전에는 아무 소리도 만들지 않는다. */
export class AudioKit {
  private c: AudioContext | null = null; private master!: GainNode; private bus!: GainNode; private sBus!: GainNode; private rev!: GainNode; private vb = 0.55; private vs = 0.8; private bank = new Map<string, AudioBuffer>(); private last = new Map<string, number>(); private want = ''; private now = ''; private timer = 0; private ev: Ev[] = []; private len = 1; private i = 0; private t0 = 0; private mix: GainNode | null = null; private queue: (() => void)[] = []; private voices = 0;
  unlock() {
    if (this.c) { if (this.c.state === 'suspended' && !document.hidden) void this.c.resume(); return; } const C = window.AudioContext ?? (window as any).webkitAudioContext; if (!C) return; try { this.c = new C({ latencyHint: 'interactive' }); } catch { return; } const c = this.c!, comp = c.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 5; comp.attack.value = 0.004; comp.release.value = 0.2; this.master = c.createGain(); this.master.connect(comp); comp.connect(c.destination); this.bus = c.createGain(); this.sBus = c.createGain(); this.bus.connect(this.master); this.sBus.connect(this.master); const cv = c.createConvolver(); cv.buffer = this.room(); this.rev = c.createGain(); this.rev.gain.value = 0.32; this.rev.connect(cv); cv.connect(this.master); this.volume(this.vb, this.vs);
    for (const n of ['tap', 'seal', 'hit', 'swing', 'hitH', 'swingH', 'pop', 'boom', 'tag', 'cast', 'kill', 'crit']) this.queue.push(() => { for (let v = 0; v < VAR(n); v++) this.sbuf(n, v); }); this.work(); if (this.want) { const w = this.want; this.want = ''; this.music(w); }
  }
  /** 소리 만들기를 한 번에 조금씩 나눠 화면이 멈추지 않게 한다. */
  private work() { const f = this.queue.shift(); if (!f) return; f(); window.setTimeout(() => this.work(), 24); }
  private room() { const c = this.c!, n = Math.floor(c.sampleRate * 1.9), b = c.createBuffer(2, n, c.sampleRate); for (let k = 0; k < 2; k++) { const d = b.getChannelData(k); let y = 0; for (let i = 0; i < n; i++) { const u = i / n; y += ((Math.random() * 2 - 1) - y) * (0.75 - 0.55 * u); d[i] = y * (1 - u) ** 2.6 * (i < 400 ? i / 400 : 1); } } return b; }
  private buf(d: Float32Array) { const b = this.c!.createBuffer(1, d.length, this.c!.sampleRate); b.getChannelData(0).set(d); return b; }
  private sbuf(n: string, v: number) { const k = `s${n}${v}`; let b = this.bank.get(k); if (!b) { const d = sfx(n, this.c!.sampleRate, v); if (!d) return null; b = this.buf(d); this.bank.set(k, b); } return b; }
  volume(bgm: number, fx: number) { this.vb = bgm; this.vs = fx; if (!this.c) return; const t = this.c.currentTime; this.bus.gain.setTargetAtTime(bgm ** 1.6 * 0.95, t, 0.03); this.sBus.gain.setTargetAtTime(fx ** 1.6 * 0.9, t, 0.03); }
  hush(on: boolean) { if (!this.c) return; if (on) void this.c.suspend(); else void this.c.resume(); }
  sfx(n: string, v = 1, pan = 0) {
    const c = this.c; if (!c || c.state !== 'running' || this.vs <= 0 || !SFX[n]) return; const t = c.currentTime, gap = GAP[n] ?? 0.045; if (t - (this.last.get(n) ?? -9) < gap || this.voices > 26) return; this.last.set(n, t); const b = this.sbuf(n, Math.floor(Math.random() * VAR(n))); if (!b) return;
    const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.playbackRate.value = FLAT.has(n) ? 1 : 0.94 + Math.random() * 0.12; g.gain.value = v; s.connect(g); let o: AudioNode = g; if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; g.connect(p); o = p; } o.connect(this.sBus); if (WET.has(n)) { const w = c.createGain(); w.gain.value = this.vs ** 1.6 * 0.6; o.connect(w); w.connect(this.rev); } this.voices++; s.onended = () => { this.voices--; g.disconnect(); }; s.start();
  }
  /** 빈 글을 주면 서서히 끈다. */
  music(k: string) {
    if (k && !TRACKS[k]) k = 'field'; if (!this.c) { this.want = k; return; } if (k === this.now) return; this.now = k; const c = this.c, old = this.mix; clearInterval(this.timer); if (old) { old.gain.setTargetAtTime(0, c.currentTime, 0.35); window.setTimeout(() => old.disconnect(), 2500); } this.mix = null; if (!k) return;
    const T = TRACKS[k], s = score(T); this.ev = s.ev; this.len = s.len; const need = new Set<string>(); for (const e of s.ev) need.add(e.i ? `${e.i}:${near(e.i, e.m)}` : `*${e.d}`); this.queue = [...[...need].filter((n) => !this.bank.has(n)).map((n) => () => { if (!this.bank.has(n)) this.bank.set(n, this.make(n)); }), ...this.queue]; const go = () => { if (this.now !== k) return; if ([...need].some((n) => !this.bank.has(n))) { window.setTimeout(go, 60); return; } this.mix = c.createGain(); this.mix.gain.value = T.gain ?? 1; this.mix.connect(this.bus); const w = c.createGain(); w.gain.value = 0.55; this.mix.connect(w); w.connect(this.rev); this.i = 0; this.t0 = c.currentTime + 0.12; this.timer = window.setInterval(() => this.pump(), 90); this.pump(); }; this.work(); go();
  }
  private make(n: string) { const sr = this.c!.sampleRate; if (n[0] === '*') return this.buf(drum(n[1] as Drum, sr)); const [i, m] = n.split(':'); return this.buf(note(i as Inst, +m, sr)); }
  private pump() {
    const c = this.c!; if (c.state !== 'running' || !this.mix) return; const mv = this.vb ** 1.6; void mv; while (true) { const e = this.ev[this.i], at = this.t0 + e.t; if (at > c.currentTime + 0.35) return; if (at > c.currentTime - 0.05) this.play(e, Math.max(c.currentTime, at + (Math.random() - 0.5) * 0.008)); if (++this.i >= this.ev.length) { this.i = 0; this.t0 += this.len; } }
  }
  private play(e: Ev, at: number) {
    const c = this.c!, s = c.createBufferSource(), g = c.createGain(), base = e.i ? near(e.i, e.m) : 0; s.buffer = this.bank.get(e.i ? `${e.i}:${base}` : `*${e.d}`)!; if (e.i) s.playbackRate.value = 2 ** ((e.m - base) / 12); const v = e.v * (0.92 + Math.random() * 0.16); g.gain.setValueAtTime(v, at); if (e.i && !PLUCK.has(e.i)) { const end = at + e.dur; g.gain.setValueAtTime(v, Math.max(at, end - 0.03)); g.gain.setTargetAtTime(0, Math.max(at, end - 0.03), e.i === 'choir' || e.i === 'gurdy' ? 0.16 : 0.05); s.stop(end + 0.7); } s.connect(g); let o: AudioNode = g; if (e.pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = e.pan; g.connect(p); o = p; } o.connect(this.mix!); s.onended = () => o.disconnect(); s.start(at);
  }
}
const near = (i: Inst, m: number) => RANGE[i].reduce((a, b) => (Math.abs(b - m) < Math.abs(a - m) ? b : a));
const PLUCK = new Set<Inst>(['lute', 'harp', 'bell', 'bass']), WET = new Set(['cast', 'heal', 'shield', 'break', 'win', 'star4', 'star5', 'star6', 'reward', 'enhOk', 'roar', 'gate', 'crit', 'sealBreak', 'rally', 'fanfare']), FLAT = new Set(['win', 'lose', 'fanfare', 'reward', 'star4', 'star5', 'star6', 'enhOk', 'heal']), GAP: Record<string, number> = { hit: 0.05, swing: 0.07, pop: 0.06, boom: 0.09, pen: 0.05 }, VAR = (n: string) => (['hit', 'hitH', 'swing', 'pop', 'kill', 'crack'].includes(n) ? 3 : 1);
