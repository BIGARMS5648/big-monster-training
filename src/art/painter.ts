import { Rng, TAU, clamp } from '../core/math';
import { RGB, css, hex, mix, shade } from './color';

/** 손맵 재질. 각각 붓질 방식이 다르다. */
export type Kind =
  | 'cloth' | 'fur' | 'metal' | 'leather' | 'skin' | 'wood' | 'bone' | 'stone' | 'leaf' | 'scale' | 'feather'
  | 'wax' | 'hair' | 'crystal' | 'mail' | 'quarter' | 'stripe' | 'glow' | 'membrane' | 'straw' | 'cap' | 'brick'
  | 'plank' | 'roof' | 'bark' | 'foliage' | 'plaster' | 'glass' | 'ice' | 'lava' | 'flat';
export interface TileDef { k: Kind; c: string; c2?: string; c3?: string }

type Ctx = CanvasRenderingContext2D;

/** 양끝이 가늘어지는 붓 자국 하나 */
export function stroke(g: Ctx, x: number, y: number, len: number, ang: number, w: number, col: string, bend = 0) {
  const dx = Math.cos(ang), dy = Math.sin(ang), nx = -dy, ny = dx;
  const mx = x + dx * len * 0.5 + nx * bend, my = y + dy * len * 0.5 + ny * bend;
  const ex = x + dx * len, ey = y + dy * len;
  g.fillStyle = col;
  g.beginPath();
  g.moveTo(x, y);
  g.quadraticCurveTo(mx + nx * w, my + ny * w, ex, ey);
  g.quadraticCurveTo(mx - nx * w, my - ny * w, x, y);
  g.fill();
}

export class Brush {
  constructor(public g: Ctx, public x: number, public y: number, public w: number, public h: number, public r: Rng) {}
  /** 좌우가 이어지는 붓질. 원통형 부위의 뒤쪽 이음매가 보이지 않게 한다. */
  st(u: number, v: number, len: number, ang: number, wid: number, c: RGB, a: number, bend = 0) {
    const s = this.w, X = this.x + u * s, Y = this.y + v * this.h, col = css(c, a), L = len * s, W = wid * s, B = bend * s;
    stroke(this.g, X, Y, L, ang, W, col, B);
    if (u < 0.3) stroke(this.g, X + s, Y, L, ang, W, col, B);
    if (u > 0.7) stroke(this.g, X - s, Y, L, ang, W, col, B);
  }
  fill(c: RGB) { this.g.fillStyle = css(c); this.g.fillRect(this.x, this.y, this.w, this.h); }
  /** 위에서 빛을 받고 아래로 어두워지는 기본 명암 */
  grad(top: RGB, bot: RGB, a = 1) {
    const l = this.g.createLinearGradient(0, this.y, 0, this.y + this.h);
    l.addColorStop(0, css(top, a)); l.addColorStop(1, css(bot, a));
    this.g.fillStyle = l; this.g.fillRect(this.x, this.y, this.w, this.h);
  }
  band(v0: number, v1: number, c: RGB, a = 1) {
    this.g.fillStyle = css(c, a); this.g.fillRect(this.x, this.y + v0 * this.h, this.w, (v1 - v0) * this.h);
  }
  dot(u: number, v: number, rad: number, c: RGB, a = 1) {
    this.g.fillStyle = css(c, a); this.g.beginPath();
    this.g.arc(this.x + u * this.w, this.y + v * this.h, rad * this.w, 0, TAU); this.g.fill();
  }
  /** 큰 붓으로 얼룩덜룩하게 색을 섞는다 */
  mottle(c: RGB, n: number, amt: number, size = 0.16, ang = 0, spread = 0.6) {
    const r = this.r;
    for (let i = 0; i < n; i++) {
      const v = r.next(), k = (0.5 - v) * amt * 0.8 + r.range(-amt, amt) * 0.7;
      this.st(r.next(), v, size * r.range(0.6, 1.5), ang + r.range(-spread, spread), size * r.range(0.12, 0.3), shade(c, k), 0.34, r.range(-0.03, 0.03));
    }
  }
}

const H = Math.PI / 2;

export function paintTile(g: Ctx, x: number, y: number, w: number, h: number, t: TileDef, r: Rng) {
  const c = hex(t.c), c2 = hex(t.c2 ?? t.c), c3 = hex(t.c3 ?? t.c2 ?? t.c);
  const b = new Brush(g, x, y, w, h, r);
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  b.fill(c);
  if (t.k === 'skin' || t.k === 'wax' || t.k === 'plaster') b.grad(shade(c, 0.16), shade(c, -0.07)); else b.grad(shade(c, 0.26), shade(c, -0.38));
  switch (t.k) {
    case 'cloth': case 'quarter': case 'stripe': {
      if (t.k === 'quarter') for (let i = 0; i < 4; i++) {
        g.fillStyle = css(i % 2 ? c2 : c, 0.92); g.fillRect(x + (i * w) / 4, y, w / 4, h / 2);
        g.fillStyle = css(i % 2 ? shade(c, -0.18) : shade(c2, -0.18), 0.92); g.fillRect(x + (i * w) / 4, y + h / 2, w / 4, h / 2);
      }
      if (t.k === 'stripe') for (let i = 0; i < 8; i += 2) { g.fillStyle = css(c2, 0.9); g.fillRect(x + (i * w) / 8, y, w / 8, h); }
      b.mottle(c, 46, 0.2, 0.2, H, 0.5);
      for (let i = 0; i < 13; i++) {
        const u = (i + r.range(0.1, 0.9)) / 13;
        b.st(u, r.range(0.05, 0.35), r.range(0.45, 0.8), H + r.range(-0.12, 0.12), r.range(0.02, 0.05), shade(c, -0.5), 0.38, r.range(-0.04, 0.04));
        b.st(u + 0.035, r.range(0.05, 0.3), r.range(0.4, 0.7), H + r.range(-0.1, 0.1), r.range(0.01, 0.026), shade(c, 0.5), 0.42, r.range(-0.04, 0.04));
      }
      if (t.c2 && t.k === 'cloth') {
        b.band(0.87, 0.965, shade(c2, -0.1)); b.band(0.87, 0.888, shade(c2, 0.45), 0.85); b.band(0.955, 0.965, shade(c2, -0.6), 0.8);
        for (let i = 0; i < 12; i++) b.dot((i + 0.5) / 12, 0.922, 0.014, shade(c2, 0.55), 0.8);
      }
      break;
    }
    case 'fur': case 'hair': {
      const long = t.k === 'hair';
      for (let row = 0; row < (long ? 9 : 15); row++) for (let i = 0; i < (long ? 24 : 20); i++) {
        const v = (row + r.range(-0.4, 0.6)) / (long ? 9 : 15), k = (0.42 - v) * 0.7 + r.range(-0.28, 0.32);
        b.st((i + r.next()) / 20, v, (long ? 0.3 : 0.12) * r.range(0.7, 1.3), H + r.range(-0.24, 0.24), long ? 0.017 : 0.02, shade(r.chance(0.14) ? c2 : c, k), 0.62, r.range(-0.02, 0.02));
      }
      if (long) for (let i = 0; i < 26; i++) b.st(r.next(), r.range(0.15, 0.3), 0.15, H, 0.012, shade(c, 0.85), 0.5);
      break;
    }
    case 'metal': {
      b.mottle(c, 50, 0.3, 0.26, 0, 0.25);
      const l = g.createLinearGradient(x, 0, x + w, 0);
      for (const [p, k, a] of [[0, -0.5, 0.5], [0.22, 0.1, 0.1], [0.36, 0.95, 0.62], [0.44, 0.1, 0], [0.72, -0.4, 0.4], [0.86, 0.6, 0.35], [1, -0.5, 0.5]] as const) l.addColorStop(p, css(shade(c, k), a));
      g.fillStyle = l; g.fillRect(x, y, w, h);
      for (let i = 0; i < 16; i++) { const u = r.next(), v = r.next(), a = r.range(-0.6, 0.6); b.st(u, v, r.range(0.05, 0.14), a, 0.005, shade(c, 0.8), 0.7); b.st(u, v + 0.012, 0.09, a, 0.005, shade(c, -0.7), 0.5); }
      b.band(0, 0.045, shade(c2, 0.55), 0.95); b.band(0.045, 0.062, shade(c, -0.75), 0.75);
      b.band(0.93, 1, shade(c2, 0.1), 0.95); b.band(0.925, 0.938, shade(c, 0.75), 0.75);
      for (let i = 0; i < 10; i++) { const u = (i + 0.5) / 10; b.dot(u, 0.12, 0.018, shade(c, -0.65), 0.8); b.dot(u - 0.003, 0.114, 0.012, shade(c, 0.8)); }
      break;
    }
    case 'mail': {
      for (let j = 0; j < 17; j++) for (let i = 0; i < 18; i++) {
        const u = (i + (j % 2) * 0.5) / 18, v = (j + 0.5) / 17, k = (0.5 - v) * 0.5 + r.range(-0.12, 0.12);
        g.lineWidth = w * 0.011; g.strokeStyle = css(shade(c, -0.6 + k), 0.9); g.beginPath(); g.arc(x + u * w, y + v * h + 2, w * 0.027, 0, TAU); g.stroke();
        g.strokeStyle = css(shade(c, 0.35 + k), 0.9); g.beginPath(); g.arc(x + u * w, y + v * h, w * 0.027, Math.PI, TAU); g.stroke();
      }
      break;
    }
    case 'leather': {
      b.mottle(c, 100, 0.34, 0.12, 0.4, 1.4);
      for (let i = 0; i < 12; i++) b.st(r.next(), r.next(), r.range(0.06, 0.16), r.range(0, 3), 0.005, shade(c, -0.7), 0.5, 0.01);
      b.band(0.03, 0.1, shade(c2, -0.12), 0.9); b.band(0.9, 0.97, shade(c2, -0.2), 0.9); b.band(0.03, 0.043, shade(c2, 0.5), 0.8); b.band(0.9, 0.912, shade(c2, 0.4), 0.8);
      for (let i = 0; i < 18; i++) { b.st(i / 18, 0.13, 0.03, 0.2, 0.006, shade(c2, 0.7), 0.9); b.st(i / 18, 0.87, 0.03, 0.2, 0.006, shade(c2, 0.6), 0.9); }
      break;
    }
    case 'skin': b.mottle(c, 60, 0.13, 0.22, 0.6, 1.2); break;
    case 'wood': case 'plank': case 'bark': {
      const n = t.k === 'plank' ? 5 : 0;
      for (let i = 0; i < 80; i++) b.st(r.next(), r.range(-0.1, 0.9), r.range(0.2, 0.6), H + r.range(-0.05, 0.05), r.range(0.006, 0.02), shade(r.chance(0.2) ? c2 : c, r.range(-0.55, 0.4)), 0.5, r.range(-0.025, 0.025));
      if (t.k === 'bark') for (let i = 0; i < 46; i++) { const u = r.next(), v = r.next(); b.st(u, v, r.range(0.1, 0.26), H + r.range(-0.25, 0.25), 0.024, shade(c, -0.7), 0.75, r.range(-0.03, 0.03)); b.st(u + 0.022, v, r.range(0.08, 0.2), H, 0.01, shade(c, 0.5), 0.65); }
      for (let i = 0; i < 3; i++) { const u = r.next(), v = r.next(); b.dot(u, v, 0.032, shade(c, -0.6), 0.75); b.dot(u - 0.005, v - 0.005, 0.017, shade(c, -0.15), 0.9); }
      for (let i = 0; i < n; i++) { b.st((i + 0.5) / n, -0.05, 1.1, H, 0.009, shade(c, -0.9), 0.95); b.st((i + 0.5) / n + 0.014, -0.05, 1.1, H, 0.006, shade(c, 0.6), 0.8); }
      if (n) for (let i = 0; i < n; i++) for (const v of [0.08, 0.92]) b.dot(i / n + 0.01, v, 0.013, shade(c, -0.85));
      break;
    }
    case 'bone': case 'plaster': {
      b.mottle(c, 80, 0.26, 0.14, 1.2, 1.2);
      for (let i = 0; i < 12; i++) b.st(r.next(), r.next(), r.range(0.05, 0.17), H + r.range(-0.9, 0.9), 0.005, shade(c, -0.6), 0.65, r.range(-0.03, 0.03));
      break;
    }
    case 'stone': case 'brick': {
      b.mottle(c, 110, 0.34, 0.12, 0.3, 1.5);
      if (t.k === 'brick') {
        for (let j = 0; j < 6; j++) for (let i = 0; i < 4; i++) {
          const u = (i + (j % 2) * 0.5) / 4, k = r.range(-0.28, 0.24);
          for (const o of [0, -1]) {
            const X = x + (u + o) * w + 3, Y = y + (j * h) / 6 + 3, W = w / 4 - 6, Hh = h / 6 - 6;
            g.fillStyle = css(shade(r.chance(0.12) ? c2 : c, k), 0.82); g.beginPath(); g.roundRect(X, Y, W, Hh, 6); g.fill();
            g.fillStyle = css(shade(c, 0.5 + k), 0.6); g.fillRect(X + 4, Y + 1, W - 8, 4);
            g.fillStyle = css(shade(c, -0.7), 0.55); g.fillRect(X + 3, Y + Hh - 4, W - 6, 5);
          }
        }
        b.mottle(c, 30, 0.3, 0.09, 0.3, 1.5);
      } else for (let i = 0; i < 9; i++) {
        let u = r.next(), v = r.next(), a = r.range(0, TAU);
        for (let k = 0; k < 4; k++) { const L = r.range(0.05, 0.11); b.st(u, v, L, a, 0.008, shade(c, -0.8), 0.7); b.st(u, v + 0.012, L, a, 0.005, shade(c, 0.55), 0.6); u += Math.cos(a) * L; v += Math.sin(a) * L; a += r.range(-0.9, 0.9); }
      }
      if (t.c2) for (let i = 0; i < 24; i++) b.st(r.next(), r.range(0, 0.35) ** 1.4, r.range(0.04, 0.1), H + r.range(-0.5, 0.5), 0.028, shade(c2, r.range(-0.3, 0.3)), 0.55);
      break;
    }
    case 'leaf': case 'foliage': {
      if (t.k === 'foliage') {
        for (let j = 0; j < 11; j++) for (let i = 0; i < 16; i++) {
          const v = (j + r.next()) / 11, k = (0.45 - v) * 0.8 + r.range(-0.3, 0.3);
          b.st((i + r.next()) / 16, v - 0.05, r.range(0.09, 0.15), H + r.range(-0.8, 0.8), 0.036, shade(r.chance(0.18) ? c2 : c, k), 0.85);
        }
        for (let i = 0; i < 30; i++) b.st(r.next(), r.range(0, 0.5), 0.07, H + r.range(-0.8, 0.8), 0.02, shade(c2, 0.55), 0.75);
      } else {
        b.mottle(c, 40, 0.28, 0.14, H, 0.6);
        b.st(0.5, 0, 1, H, 0.014, shade(c, 0.7), 0.85);
        for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { b.st(0.5, 0.95 - i * 0.1, 0.42, -H + s * 0.95, 0.009, shade(c, 0.55), 0.65, s * 0.04); b.st(0.5, 0.98 - i * 0.1, 0.42, -H + s * 0.95, 0.01, shade(c, -0.6), 0.4, s * 0.04); }
      }
      break;
    }
    case 'scale': case 'feather': case 'roof': {
      const rows = t.k === 'roof' ? 8 : t.k === 'scale' ? 13 : 9, cols = t.k === 'roof' ? 8 : t.k === 'scale' ? 12 : 9;
      for (let j = -1; j <= rows; j++) for (let i = 0; i <= cols; i++) {
        const u = (i + (j % 2 ? 0.5 : 0)) / cols, v = 1 - (j + 1) / rows, k = (0.5 - v) * 0.45 + r.range(-0.2, 0.18);
        const X = x + u * w, Y = y + v * h, W = (w / cols) * 0.56, Hh = (h / rows) * (t.k === 'feather' ? 1.9 : 1.5), base = r.chance(0.15) ? c2 : c;
        g.beginPath(); g.moveTo(X - W, Y); g.quadraticCurveTo(X - W, Y + Hh, X, Y + Hh); g.quadraticCurveTo(X + W, Y + Hh, X + W, Y); g.closePath();
        const l = g.createLinearGradient(0, Y, 0, Y + Hh); l.addColorStop(0, css(shade(base, -0.45 + k))); l.addColorStop(0.75, css(shade(base, 0.12 + k))); l.addColorStop(1, css(shade(base, 0.42 + k)));
        g.fillStyle = l; g.fill(); g.strokeStyle = css(shade(base, -0.75), 0.5); g.lineWidth = w * 0.006; g.stroke();
        if (t.k === 'feather') stroke(g, X, Y, Hh * 0.85, H, w * 0.006, css(shade(base, 0.7), 0.7));
      }
      break;
    }
    case 'wax': {
      b.mottle(c, 40, 0.16, 0.25, H, 0.3);
      for (let i = 0; i < 15; i++) {
        const u = (i + r.range(0.2, 0.8)) / 15, L = r.range(0.2, 0.75), W = r.range(0.014, 0.028);
        b.st(u, -0.05, L, H, W, shade(c, 0.45), 0.75); b.dot(u, L - 0.06, W * 1.1, shade(c, 0.4), 0.95); b.dot(u - W * 0.35, L - 0.07, W * 0.4, [255, 255, 250], 0.95); b.st(u + W * 1.25, 0, L * 0.95, H, 0.008, shade(c, -0.5), 0.5);
      }
      break;
    }
    case 'crystal': case 'ice': case 'glass': {
      for (let i = 0; i < 26; i++) {
        const X = x + r.next() * w, Y = y + r.next() * h, R = w * r.range(0.1, 0.28), a = r.range(0, TAU);
        g.fillStyle = css(shade(r.chance(0.35) ? c2 : c, r.range(-0.4, 0.6)), 0.5); g.beginPath();
        for (let k = 0; k < 3; k++) g.lineTo(X + Math.cos(a + k * 2.1) * R, Y + Math.sin(a + k * 2.1) * R);
        g.fill();
      }
      for (let i = 0; i < 9; i++) b.st(r.next(), r.next(), r.range(0.15, 0.4), H + r.range(-0.5, 0.5), 0.007, [255, 255, 255], 0.85);
      if (t.k === 'glass') for (let i = 0; i < 5; i++) { b.st(i / 5, -0.1, 1.3, H, 0.012, [30, 26, 40], 1); b.st(0, i / 5, 1, 0, 0.012, [30, 26, 40], 1); }
      break;
    }
    case 'membrane': {
      b.mottle(c, 40, 0.3, 0.2, H, 0.5);
      for (let i = 0; i < 6; i++) { b.st(0.5, 0, 1.15, H + (i - 2.5) * 0.34, 0.02, shade(c2, -0.2), 0.85); b.st(0.512, 0, 1.1, H + (i - 2.5) * 0.34, 0.007, shade(c2, 0.6), 0.75); }
      break;
    }
    case 'straw': {
      for (let i = 0; i < 280; i++) { const v = r.range(-0.1, 1); b.st(r.next(), v, r.range(0.12, 0.3), H + r.range(-0.22, 0.22), 0.008, shade(r.chance(0.3) ? c2 : c, (0.4 - v) * 0.5 + r.range(-0.45, 0.5)), 0.75); }
      break;
    }
    case 'cap': {
      b.mottle(c, 60, 0.24, 0.18, H, 0.5);
      for (let i = 0; i < 15; i++) { const u = (i % 5) / 5 + r.range(0, 0.14), v = 0.1 + Math.floor(i / 5) * 0.28 + r.range(0, 0.1), R = r.range(0.035, 0.07); b.dot(u + 0.006, v + 0.01, R, shade(c, -0.5), 0.55); b.dot(u, v, R, c2); b.dot(u - R * 0.25, v - R * 0.3, R * 0.55, shade(c2, 0.6), 0.85); }
      break;
    }
    case 'glow': case 'lava': {
      b.fill(c);
      for (let i = 0; i < 60; i++) b.st(r.next(), r.next(), r.range(0.08, 0.25), H + r.range(-0.7, 0.7), 0.04, r.chance(0.5) ? c2 : c3, 0.5, r.range(-0.05, 0.05));
      if (t.k === 'lava') for (let i = 0; i < 24; i++) b.st(r.next(), r.next(), r.range(0.1, 0.25), r.range(0, 3), 0.045, [54, 30, 34], 0.9, 0.03);
      break;
    }
    case 'flat': b.fill(c); break;
  }
  g.restore();
}

export type EyeStyle = 'round' | 'sharp' | 'calm' | 'glow' | 'socket' | 'button' | 'slit' | 'bead';
export type MouthStyle = 'smile' | 'flat' | 'fang' | 'grin' | 'none' | 'stitch' | 'open' | 'snarl' | 'teeth';
export interface FaceDef {
  base: TileDef; eye?: EyeStyle; iris?: string; mouth?: MouthStyle; brow?: string; blush?: string;
  mark?: 'scar' | 'paint' | 'mask' | 'freckle' | 'beard' | 'muzzle' | 'crack' | 'stripe' | 'visor'; markC?: string;
  /** 눈 간격, 높이(0 위), 크기 */
  sep?: number; ey?: number; es?: number; my?: number;
  /** 가로 보정. 둥근 머리에 펼친 그림이 옆으로 늘어나는 것을 상쇄한다. */
  ax?: number;
}

/** 얼굴은 머리 타일의 가운데(u=0.5)에 직접 그린다. closed는 깜빡임과 피격 표정용. */
export function paintFace(g: Ctx, x: number, y: number, s: number, f: FaceDef, r: Rng, closed: boolean) {
  paintTile(g, x, y, s, s, f.base, r);
  const base = hex(f.base.c), cx = x + s * 0.5, ey = y + s * (f.ey ?? 0.5), ax = f.ax ?? 0.68, sep = s * (f.sep ?? 0.085) * 1.24, R = s * 0.06 * (f.es ?? 1), my = y + s * (f.my ?? 0.665);
  const iris = hex(f.iris ?? '#4a7fc0'), dark: RGB = [32, 20, 38], mc = hex(f.markC ?? '#8c2f2a');
  g.save(); g.beginPath(); g.rect(x, y, s, s); g.clip(); g.lineCap = 'round'; g.lineJoin = 'round'; g.translate(cx, 0); g.scale(ax, 1); g.translate(-cx, 0);
  const soft = (X: number, Y: number, rad: number, c: RGB, a: number, sy = 1) => {
    g.save(); g.translate(X, Y); g.scale(1, sy);
    const l = g.createRadialGradient(0, 0, 0, 0, 0, rad); l.addColorStop(0, css(c, a)); l.addColorStop(1, css(c, 0));
    g.fillStyle = l; g.fillRect(-rad, -rad, rad * 2, rad * 2); g.restore();
  };
  soft(cx, ey, s * 0.2, shade(base, 0.5), 0.55, 1.1);
  if (f.mark === 'muzzle') { soft(cx, my - s * 0.02, s * 0.12, mc, 1, 0.8); soft(cx, my - s * 0.02, s * 0.09, mc, 1, 0.8); }
  if (f.mark === 'mask') { g.fillStyle = css(mc, 0.92); g.beginPath(); g.ellipse(cx, ey, s * 0.185, s * 0.085, 0, 0, TAU); g.fill(); g.strokeStyle = css(shade(mc, 0.5), 0.8); g.lineWidth = s * 0.006; g.stroke(); }
  if (f.mark === 'beard') for (let i = 0; i < 90; i++) { const u = r.range(-1, 1); stroke(g, cx + u * s * 0.17, my - s * 0.015 + Math.abs(u) * -s * 0.05 + r.range(0, s * 0.03), s * r.range(0.07, 0.16), H - u * 0.35, s * 0.01, css(shade(mc, r.range(-0.4, 0.4)), 0.9)); }
  if (f.mark === 'paint') for (const d of [-1, 1]) { stroke(g, cx + d * sep * 1.6, ey + R * 1.2, s * 0.09, H, s * 0.014, css(mc, 0.95)); stroke(g, cx + d * sep * 1.15, ey + R * 1.4, s * 0.07, H, s * 0.011, css(mc, 0.95)); }
  if (f.mark === 'stripe') for (const d of [-1, 1]) for (let i = 0; i < 3; i++) stroke(g, cx + d * s * 0.24, ey - s * 0.07 + i * s * 0.07, s * 0.11, d > 0 ? Math.PI - 0.2 : 0.2, s * 0.016, css(mc, 0.9));
  if (f.blush) for (const d of [-1, 1]) { soft(cx + d * sep * 1.75, ey + R * 1.7, s * 0.05, hex(f.blush), 0.75, 0.7); }
  if (f.mark === 'freckle') for (let i = 0; i < 12; i++) { g.fillStyle = css(shade(base, -0.4), 0.7); g.beginPath(); g.arc(cx + r.range(-1, 1) * sep * 1.7, ey + R * r.range(1.2, 2), s * 0.004, 0, TAU); g.fill(); }
  // 눈
  for (const d of [-1, 1]) {
    const X = cx + d * sep, st = f.eye ?? 'round';
    if (closed && st !== 'socket' && st !== 'button' && st !== 'glow') {
      g.strokeStyle = css(dark); g.lineWidth = s * 0.012; g.beginPath(); g.arc(X, ey - R * 0.35, R * 0.95, 0.25, Math.PI - 0.25); g.stroke(); continue;
    }
    if (st === 'glow' || st === 'socket') {
      const k = closed ? 0.35 : 1;
      if (st === 'socket') { g.fillStyle = css([26, 15, 32]); g.beginPath(); g.ellipse(X, ey, R * 1.42, R * 1.5, d * 0.25, 0, TAU); g.fill(); g.strokeStyle = css(shade(base, 0.5), 0.7); g.lineWidth = s * 0.006; g.beginPath(); g.arc(X, ey + R * 0.1, R * 1.52, 0.4, Math.PI - 0.4); g.stroke(); }
      soft(X, ey, R * 2, iris, 0.85 * k); g.fillStyle = css(iris); g.beginPath(); g.ellipse(X, ey, R * 0.62, R * (st === 'socket' ? 0.62 : 0.95) * k, d * -0.25, 0, TAU); g.fill();
      g.fillStyle = css(mix(iris, [255, 255, 255], 0.8)); g.beginPath(); g.ellipse(X, ey, R * 0.32, R * 0.42 * k, 0, 0, TAU); g.fill(); continue;
    }
    if (st === 'button') { g.fillStyle = css(iris); g.beginPath(); g.arc(X, ey, R * 0.9, 0, TAU); g.fill(); g.strokeStyle = css(shade(iris, -0.6)); g.lineWidth = s * 0.008; g.stroke(); g.fillStyle = css(dark); for (const o of [-1, 1]) for (const p of [-1, 1]) { g.beginPath(); g.arc(X + o * R * 0.28, ey + p * R * 0.28, R * 0.13, 0, TAU); g.fill(); } continue; }
    if (st === 'bead') { g.fillStyle = css(dark); g.beginPath(); g.ellipse(X, ey, R * 0.72, R * 0.9, 0, 0, TAU); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(X - R * 0.22, ey - R * 0.36, R * 0.27, 0, TAU); g.fill(); continue; }
    const hh = st === 'sharp' || st === 'slit' ? 0.92 : st === 'calm' ? 0.95 : 1.28;
    g.save(); g.beginPath(); g.ellipse(X, ey, R * 0.98, R * hh, 0, 0, TAU);
    if (st === 'sharp' || st === 'slit' || st === 'calm') { g.clip(); g.beginPath(); const o = st === 'calm' ? 0.12 : 0.05; if (st === 'calm') { g.moveTo(X - R * 2, ey + R * 2); g.lineTo(X - R * 2, ey - R * (d > 0 ? 0.42 : -0.05)); g.quadraticCurveTo(X, ey - R * 0.62, X + R * 2, ey - R * (d > 0 ? -0.05 : 0.42)); g.lineTo(X + R * 2, ey + R * 2); } else g.moveTo(X - R * 2, ey + R * 2); if (st !== 'calm') { g.lineTo(X - R * 2, ey - R * (o + (d > 0 ? -0.1 : 0.75))); g.lineTo(X + R * 2, ey - R * (o + (d > 0 ? 0.75 : -0.1))); g.lineTo(X + R * 2, ey + R * 2); } }
    g.clip();
    g.fillStyle = '#fdf8ee'; g.fillRect(X - R * 2, ey - R * 2, R * 4, R * 4);
    const l = g.createLinearGradient(0, ey - R, 0, ey + R * 1.1); l.addColorStop(0, css(shade(iris, -0.65))); l.addColorStop(0.55, css(iris)); l.addColorStop(1, css(shade(iris, 0.6)));
    g.fillStyle = l; g.beginPath(); g.ellipse(X - d * R * 0.1, ey + R * 0.05, R * 0.76, R * hh * 0.86, 0, 0, TAU); g.fill();
    g.fillStyle = css(dark); g.beginPath(); g.ellipse(X - d * R * 0.1, ey + R * 0.02, st === 'slit' ? R * 0.15 : R * 0.36, R * hh * 0.5, 0, 0, TAU); g.fill();
    g.fillStyle = css([40, 24, 60], 0.35); g.fillRect(X - R * 2, ey - R * hh, R * 4, R * 0.5);
    g.fillStyle = '#fff'; g.beginPath(); g.ellipse(X - R * 0.34, ey - R * 0.4, R * 0.25, R * 0.32, 0, 0, TAU); g.fill();
    g.beginPath(); g.arc(X + R * 0.28, ey + R * 0.45, R * 0.13, 0, TAU); g.fill();
    g.restore();
    g.strokeStyle = css(dark); g.lineWidth = s * 0.0135; g.beginPath();
    if (st === 'round') g.arc(X, ey + R * 0.1, R * 1.14, Math.PI + 0.42, TAU - 0.42);
    else if (st === 'calm') { g.moveTo(X - R * 1.15, ey - R * (d > 0 ? 0.34 : 0.05)); g.quadraticCurveTo(X, ey - R * 0.72, X + R * 1.15, ey - R * (d > 0 ? 0.05 : 0.34)); }
    else { const o = 0.05; g.moveTo(X - R * 1.12, ey - R * (o + (d > 0 ? 0.12 : 0.5))); g.quadraticCurveTo(X, ey - R * (o + 0.52), X + R * 1.12, ey - R * (o + (d > 0 ? 0.5 : 0.12))); }
    g.stroke();
  }
  if (f.brow) for (const d of [-1, 1]) { const a = (f.eye === 'sharp' || f.eye === 'slit' ? 0.34 : -0.12) * d; stroke(g, cx + d * sep - R * 1.1, ey - R * 1.75 - Math.sin(a) * R * -1.1 * -1, R * 2.3, a * -1, s * 0.013, css(shade(hex(f.brow), -0.25)), -s * 0.012); }
  // 입
  g.strokeStyle = css(shade(base, -0.85)); g.lineWidth = s * 0.0095; const m = closed && f.mouth !== 'none' && f.mouth !== 'stitch' && f.mouth !== 'teeth' ? 'open' : f.mouth ?? 'smile';
  g.beginPath();
  if (m === 'smile') { g.arc(cx, my - s * 0.022, s * 0.032, 0.35, Math.PI - 0.35); g.stroke(); }
  else if (m === 'flat') { g.moveTo(cx - s * 0.024, my); g.lineTo(cx + s * 0.024, my - s * 0.004); g.stroke(); }
  else if (m === 'fang' || m === 'snarl') { const W = s * (m === 'snarl' ? 0.075 : 0.04); g.moveTo(cx - W, my); g.quadraticCurveTo(cx, my + s * 0.022, cx + W, my); g.stroke(); g.fillStyle = '#fffaf0'; for (const d of m === 'snarl' ? [-0.75, -0.25, 0.25, 0.75] : [-0.6, 0.6]) { g.beginPath(); g.moveTo(cx + d * W - s * 0.01, my + s * 0.006); g.lineTo(cx + d * W + s * 0.01, my + s * 0.006); g.lineTo(cx + d * W, my + s * 0.034); g.fill(); } }
  else if (m === 'grin' || m === 'open') { const W = s * (m === 'grin' ? 0.075 : 0.032), Hh = s * (m === 'grin' ? 0.046 : 0.042); g.moveTo(cx - W, my - s * 0.012); g.quadraticCurveTo(cx, my + (m === 'grin' ? 0 : -s * 0.02), cx + W, my - s * 0.012); g.quadraticCurveTo(cx + W * 0.7, my + Hh, cx, my + Hh); g.quadraticCurveTo(cx - W * 0.7, my + Hh, cx - W, my - s * 0.012); g.fillStyle = css([84, 22, 38]); g.fill(); g.stroke(); if (m === 'grin') { g.fillStyle = '#fffaf0'; g.fillRect(cx - W * 0.72, my - s * 0.003, W * 1.44, s * 0.013); } else { g.fillStyle = css([214, 96, 96]); g.beginPath(); g.ellipse(cx, my + Hh * 0.66, W * 0.55, Hh * 0.28, 0, 0, TAU); g.fill(); } }
  else if (m === 'stitch') { g.moveTo(cx - s * 0.08, my); g.quadraticCurveTo(cx, my + s * 0.03, cx + s * 0.08, my); g.stroke(); for (let i = -3; i <= 3; i++) { const X = cx + i * s * 0.022, Y = my + s * 0.014 - Math.abs(i) * s * 0.0035; g.beginPath(); g.moveTo(X, Y - s * 0.014); g.lineTo(X, Y + s * 0.014); g.stroke(); } }
  else if (m === 'teeth') { const W = s * 0.1, y0 = my - s * 0.02; g.fillStyle = css(shade(base, -0.75)); g.beginPath(); g.roundRect(cx - W, y0 - s * 0.004, W * 2, s * 0.062, s * 0.02); g.fill(); for (let i = -3; i <= 3; i++) for (const q of [0, 1]) { g.fillStyle = css(shade(base, q ? 0.1 : 0.45)); g.beginPath(); g.roundRect(cx + i * W * 0.27 - W * 0.115, y0 + q * s * 0.029, W * 0.23, s * 0.025, s * 0.006); g.fill(); } g.fillStyle = css([30, 18, 34]); for (const d of [-1, 1]) { g.beginPath(); g.moveTo(cx + d * s * 0.005, my - s * 0.092); g.quadraticCurveTo(cx + d * s * 0.034, my - s * 0.05, cx + d * s * 0.026, my - s * 0.042); g.quadraticCurveTo(cx + d * s * 0.012, my - s * 0.04, cx + d * s * 0.005, my - s * 0.05); g.fill(); } }
  if (f.mark === 'scar') { stroke(g, cx + sep * 0.7, ey - R * 2.2, R * 4.4, H - 0.25, s * 0.008, css(shade(mc, 0.2), 0.9)); }
  if (f.mark === 'crack') { let X = cx - s * 0.12, Y = y + s * 0.22; g.strokeStyle = css(mc); g.lineWidth = s * 0.009; g.beginPath(); g.moveTo(X, Y); for (let i = 0; i < 7; i++) { X += r.range(-0.03, 0.045) * s; Y += r.range(0.02, 0.05) * s; g.lineTo(X, Y); } g.stroke(); }
  if (f.mark === 'visor') { g.fillStyle = css([18, 12, 26]); g.beginPath(); g.roundRect(cx - s * 0.17, ey - s * 0.024, s * 0.34, s * 0.048, s * 0.02); g.fill(); for (const d of [-1, 1]) { soft(cx + d * sep, ey, s * 0.055, iris, closed ? 0.4 : 1, 0.6); g.fillStyle = css(mix(iris, [255, 255, 255], 0.65)); g.beginPath(); g.ellipse(cx + d * sep, ey, s * 0.024, s * 0.011, 0, 0, TAU); g.fill(); } g.fillStyle = css(shade(base, -0.7)); g.fillRect(cx - s * 0.006, ey + s * 0.03, s * 0.012, s * 0.2); for (let i = 0; i < 4; i++) for (const d of [-1, 1]) { g.beginPath(); g.arc(cx + d * s * 0.055, ey + s * 0.075 + i * s * 0.032, s * 0.008, 0, TAU); g.fill(); } }
  g.restore();
}

/** 1024 아틀라스: 왼쪽 위 2x2 얼굴(뜬 눈), 오른쪽 위 2x2 얼굴(감은 눈), 아래 8칸 재질 */
export function paintAtlas(face: FaceDef, tiles: TileDef[], seed: string, size = 1024) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size;
  const g = cv.getContext('2d')!, q = size / 4;
  paintFace(g, 0, 0, q * 2, face, new Rng(seed), false);
  paintFace(g, q * 2, 0, q * 2, face, new Rng(seed), true);
  tiles.slice(0, 8).forEach((t, i) => paintTile(g, (i % 4) * q, q * 2 + Math.floor(i / 4) * q, q, q, t, new Rng(seed + i)));
  return cv;
}
export { clamp };
