import { Rng, TAU } from '../core/math';
import { RGB, css, hex, mix, shade } from './color';
import type { GroundKind } from './themes';

/** 양끝이 가늘어지는 붓 자국 하나 */
function stroke(g: CanvasRenderingContext2D, x: number, y: number, len: number, ang: number, w: number, col: string, bend = 0) {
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

/** 사방이 이어지는 바닥 손맵. 가장자리에 걸친 붓질은 반대편에도 그린다. */
export function paintGround(kind: GroundKind, a: string, b: string, seed: number, S = 512): HTMLCanvasElement {
  const cv = document.createElement('canvas'); cv.width = cv.height = S; const g = cv.getContext('2d')!, r = new Rng(seed), c = hex(a), c2 = hex(b), k = S / 512;
  g.fillStyle = css(c); g.fillRect(0, 0, S, S);
  const wrap = (x: number, y: number, rad: number, f: () => void) => { for (const dx of [-S, 0, S]) for (const dy of [-S, 0, S]) { if (x + dx < -rad || x + dx > S + rad || y + dy < -rad || y + dy > S + rad) continue; g.save(); g.translate(x + dx, y + dy); f(); g.restore(); } };
  const st = (len: number, ang: number, w: number, col: RGB, al: number, bend = 0) => { const x = r.next() * S, y = r.next() * S; wrap(x, y, len * k + 8, () => stroke(g, 0, 0, len * k, ang, w * k, css(col, al), bend * k)); };
  const blob = (x: number, y: number, rad: number, col: RGB, al: number, n = 7, j = 0.25) => { const rs = Array.from({ length: n }, () => rad * (1 + r.range(-j, j))), rot = r.range(0, TAU); wrap(x, y, rad * 1.5, () => { g.fillStyle = css(col, al); g.beginPath(); for (let i = 0; i <= n; i++) { const p = (i % n) / n * TAU + rot, q = ((i + 0.5) % n) / n * TAU + rot, R = rs[i % n], Q = rs[(i + 1) % n]; const X = Math.cos(p) * R, Y = Math.sin(p) * R, X2 = Math.cos(q + TAU / n / 2) * Q, Y2 = Math.sin(q + TAU / n / 2) * Q; if (!i) g.moveTo((X + X2) / 2, (Y + Y2) / 2); else g.quadraticCurveTo(X, Y, (X + X2) / 2, (Y + Y2) / 2); } g.fill(); }); };
  const wash = (n: number, amt: number, size = 70) => { for (let i = 0; i < n; i++) blob(r.next() * S, r.next() * S, r.range(size * 0.5, size) * k, shade(mix(c, c2, r.next() * 0.5), r.range(-amt, amt)), 0.22, 8, 0.4); };
  const stones = (n: number, rad: number, base: RGB, gap: RGB, sq = false) => {
    g.fillStyle = css(gap); g.fillRect(0, 0, S, S); const m = Math.round(n), q = S / m;
    for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) {
      const x = (i + 0.5 + (j % 2 ? 0.5 : 0) + r.range(-0.1, 0.1)) * q, y = (j + 0.5 + r.range(-0.07, 0.07)) * q, w = q * rad * r.range(0.92, 1.08), h = q * rad * (sq ? 0.95 : 0.88) * r.range(0.92, 1.05), t = shade(mix(base, c2, r.next() * 0.45), r.range(-0.14, 0.12)), rot = r.range(-0.05, 0.05), sd = r.next();
      wrap(x, y, q, () => {
        g.rotate(rot); const R = sq ? q * 0.09 : Math.min(w, h) * 0.34, path = (o: number, dy = 0) => { g.beginPath(); g.roundRect(-w / 2 + o, -h / 2 + o + dy, w - o * 2, h - o * 2, R); };
        path(-1.5 * k, 3 * k); g.fillStyle = css(shade(gap, -0.4)); g.fill(); path(0); g.fillStyle = css(shade(t, -0.24)); g.fill(); path(2 * k, -2.5 * k); g.fillStyle = css(t); g.fill();
        path(q * 0.07, -4 * k); g.fillStyle = css(shade(t, 0.12), 0.7); g.fill(); stroke(g, -w * 0.36, -h * 0.4, w * 0.6, 0.03, 5 * k, css(shade(t, 0.55), 0.75)); stroke(g, -w * 0.2, h * 0.3 * (sd - 0.3), w * 0.45, 0.4 - sd, 4 * k, css(shade(t, -0.3), 0.4));
        if (sd > 0.72) { g.strokeStyle = css(shade(t, -0.6), 0.7); g.lineWidth = 1.8 * k; g.beginPath(); g.moveTo(-w * 0.2, -h * 0.45); g.lineTo(-w * 0.05, -h * 0.1); g.lineTo(w * 0.12, h * 0.06); g.lineTo(w * 0.16, h * 0.4); g.stroke(); }
      });
    }
  };
  switch (kind) {
    case 'grass': wash(46, 0.28); for (let i = 0; i < 1500; i++) { const q = r.next(); st(r.range(12, 30), -Math.PI / 2 + r.range(-0.6, 0.6), r.range(1.6, 3.8), shade(mix(c, c2, q * q), r.range(-0.34, 0.2)), 0.55, r.range(-4, 4)); } for (let i = 0; i < 120; i++) st(r.range(14, 26), -Math.PI / 2 + r.range(-0.5, 0.5), 2.6, shade(c2, 0.35), 0.6, r.range(-5, 5)); break;
    case 'wheat': wash(40, 0.2); for (let i = 0; i < 900; i++) st(r.range(22, 48), -Math.PI / 2 + r.range(-0.3, 0.3), r.range(2, 4.5), shade(mix(c, c2, r.next()), r.range(-0.36, 0.22)), 0.55, r.range(-6, 6)); for (let i = 0; i < 160; i++) { const x = r.next() * S, y = r.next() * S; wrap(x, y, 14, () => { for (let j = 0; j < 4; j++) stroke(g, 0, -j * 4 * k, 9 * k, -0.9, 3 * k, css(shade(c2, 0.3), 0.8)); }); } break;
    case 'dirt': case 'sand': case 'ash': { wash(70, 0.18); const m = kind === 'sand' ? 0.16 : 0.26; for (let i = 0; i < 420; i++) st(r.range(26, 78), r.range(-0.3, 0.3), r.range(2, 6), shade(mix(c, c2, r.next()), r.range(-m, m)), 0.34, r.range(-7, 7)); if (kind === 'sand') for (let i = 0; i < 26; i++) st(r.range(110, 200), r.range(-0.12, 0.12), 4, shade(c2, 0.4), 0.42, r.range(-14, 14)); for (let i = 0; i < (kind === 'sand' ? 26 : 74); i++) { const x = r.next() * S, y = r.next() * S, q = r.range(3, 10) * k, t = shade(mix(c, c2, r.next()), r.range(-0.2, 0.1)); blob(x, y + q * 0.35, q * 1.12, shade(c, -0.55), 0.5, 6, 0.1); blob(x, y, q, t, 1, 6, 0.12); blob(x - q * 0.2, y - q * 0.3, q * 0.5, shade(t, 0.4), 0.8, 5, 0.1); } if (kind === 'ash') for (let i = 0; i < 26; i++) { const x = r.next() * S, y = r.next() * S; blob(x, y, r.range(1.5, 4) * k, [255, 150, 60], 0.8, 5); } break; }
    case 'cobble': stones(6, 0.95, c, shade(c, -0.42)); break;
    case 'flag': stones(4, 0.965, c, shade(c, -0.5), true); for (let i = 0; i < 90; i++) st(r.range(14, 40), r.range(0, TAU), 2.4, shade(c, r.range(-0.4, 0.3)), 0.35); break;
    case 'planks': { const n = 8, h = S / n; for (let j = 0; j < n; j++) { const off = r.next() * S; for (let i = 0; i < 2; i++) { const t = shade(mix(c, c2, r.next() * 0.6), r.range(-0.14, 0.1)), x = off + i * S / 2; wrap(x + S / 4, j * h + h / 2, S / 2, () => { g.translate(-S / 4, -h / 2); g.fillStyle = css(shade(t, -0.6)); g.fillRect(0, 0, S / 2, h); g.fillStyle = css(t); g.fillRect(2 * k, 2 * k, S / 2 - 4 * k, h - 5 * k); g.fillStyle = css(shade(t, 0.4), 0.7); g.fillRect(3 * k, 2 * k, S / 2 - 6 * k, 3 * k); }); for (let q = 0; q < 12; q++) { const X = x + r.range(8, S / 2 - 90) , Y = j * h + r.range(9, h - 9); const len = r.range(30, 86), al = r.range(-0.45, 0.24); wrap(X, Y, 100, () => stroke(g, 0, 0, len * k, r.range(-0.03, 0.03), 2.6 * k, css(shade(t, al), 0.5), 2)); } for (const X of [x + 9 * k, x + S / 2 - 9 * k]) for (const Y of [0.28, 0.72]) wrap(X, (j + Y) * h, 6, () => { g.fillStyle = css(shade(t, -0.7)); g.beginPath(); g.arc(0, 0, 3 * k, 0, TAU); g.fill(); g.fillStyle = css(shade(t, 0.5)); g.beginPath(); g.arc(-0.8 * k, -0.8 * k, 1.3 * k, 0, TAU); g.fill(); }); } } break; }
    case 'snow': case 'ice': { wash(60, kind === 'snow' ? 0.1 : 0.22, 90); if (kind === 'snow') { for (let i = 0; i < 90; i++) st(r.range(60, 170), r.range(-0.25, 0.25), r.range(4, 11), shade(c, r.range(-0.14, 0.4)), 0.4, r.range(-18, 18)); for (let i = 0; i < 60; i++) { const x = r.next() * S, y = r.next() * S; blob(x, y, r.range(1, 2.6) * k, [255, 255, 255], 0.95, 5); } } else { for (let i = 0; i < 60; i++) st(r.range(60, 160), 0.7 + r.range(-0.15, 0.15), r.range(4, 14), shade(c2, 0.2), 0.3); for (let i = 0; i < 9; i++) { let x = r.next() * S, y = r.next() * S; for (let j = 0; j < 8; j++) { const q = r.range(0, TAU), l = r.range(18, 50); wrap(x, y, 60, () => stroke(g, 0, 0, l * k, q, 2.4 * k, css([255, 255, 255], 0.75))); x += Math.cos(q) * l * k; y += Math.sin(q) * l * k; } } } break; }
    case 'wax': wash(46, 0.12, 80); for (let i = 0; i < 46; i++) { const x = r.next() * S, y = r.next() * S, q = r.range(16, 58) * k, t = shade(c, r.range(-0.08, 0.14)); blob(x, y + 4 * k, q * 1.05, shade(c, -0.3), 0.5, 8, 0.2); blob(x, y, q, t, 0.95, 8, 0.2); blob(x - q * 0.22, y - q * 0.3, q * 0.42, shade(c2, 0.5), 0.7, 6, 0.2); } break;
    case 'rock': { wash(50, 0.32); for (let i = 0; i < 90; i++) { const x = r.next() * S, y = r.next() * S, q = r.range(18, 62) * k, t = shade(mix(c, c2, r.next() * 0.7), r.range(-0.26, 0.16)), n = r.int(5, 7), rot = r.range(0, TAU), pts = Array.from({ length: n }, (_, j) => [Math.cos(j / n * TAU + rot) * q * r.range(0.7, 1.1), Math.sin(j / n * TAU + rot) * q * r.range(0.55, 0.85)]); wrap(x, y, q * 1.4, () => { const P = (dy: number, s: number) => { g.beginPath(); pts.forEach(([X, Y], j) => (j ? g.lineTo(X * s, Y * s + dy) : g.moveTo(X * s, Y * s + dy))); g.closePath(); }; P(5 * k, 1.04); g.fillStyle = css(shade(t, -0.5), 0.8); g.fill(); P(0, 1); g.fillStyle = css(t); g.fill(); P(-q * 0.12, 0.7); g.fillStyle = css(shade(t, 0.24), 0.65); g.fill(); }); } break; }
    case 'water': case 'lava': break;
  }
  return cv;
}
/** 물, 용암, 촛농 표면의 흐르는 무늬. 밝기만 담고 색은 셰이더가 입힌다. */
export function paintFlow(seed: number, S = 512) {
  const cv = document.createElement('canvas'); cv.width = cv.height = S; const g = cv.getContext('2d')!, r = new Rng(seed), im = g.createImageData(S, S), N = 34, P = Array.from({ length: N }, () => [r.next() * S, r.next() * S]);
  const W = TAU / S; for (let py = 0; py < S; py++) for (let px = 0; px < S; px++) { /* 물결지게 비틀어 곧은 금이 보이지 않게 한다 */ const x = (px + 13 * Math.sin(py * W * 3) + 7 * Math.sin(px * W * 5 + 1) + S) % S, y = (py + 13 * Math.sin(px * W * 3 + 2) + 7 * Math.sin(py * W * 6) + S) % S; let a = 1e9, b = 1e9; for (const [ox, oy] of P) { let dx = Math.abs(x - ox), dy = Math.abs(y - oy); if (dx > S / 2) dx = S - dx; if (dy > S / 2) dy = S - dy; const d = dx * dx + dy * dy; if (d < a) { b = a; a = d; } else if (d < b) b = d; } const e = Math.sqrt(b) - Math.sqrt(a), i = (py * S + px) * 4, v = Math.max(0, 1 - e / 15) ** 1.4; im.data[i] = v * 255; im.data[i + 1] = Math.min(255, Math.sqrt(a) * 3); im.data[i + 2] = 0; im.data[i + 3] = 255; }
  g.putImageData(im, 0, 0); return cv;
}
/** 방 한가운데에 깔리는 낡은 원형 문양 */
export function paintMedallion(c: string, c2: string, seed: number, S = 512) {
  const cv = document.createElement('canvas'); cv.width = cv.height = S; const g = cv.getContext('2d')!, r = new Rng(seed), a = hex(c), b = hex(c2), C = S / 2; g.translate(C, C); g.lineCap = 'round';
  const ring = (R: number, w: number, col: RGB, al: number) => { g.strokeStyle = css(col, al); g.lineWidth = w; g.beginPath(); g.arc(0, 0, R, 0, TAU); g.stroke(); };
  g.fillStyle = css(shade(a, -0.2), 0.55); g.beginPath(); g.arc(0, 0, C * 0.95, 0, TAU); g.fill(); ring(C * 0.92, 15, shade(a, -0.45), 0.85); ring(C * 0.915, 9, shade(b, 0.1), 0.95); ring(C * 0.7, 7, shade(b, -0.1), 0.9);
  for (let i = 0; i < 24; i++) { g.save(); g.rotate(i / 24 * TAU); g.fillStyle = css(shade(i % 2 ? a : b, r.range(-0.14, 0.12)), 0.92); g.beginPath(); g.moveTo(-C * 0.085, -C * 0.86); g.lineTo(C * 0.085, -C * 0.86); g.lineTo(C * 0.066, -C * 0.745); g.lineTo(-C * 0.066, -C * 0.745); g.fill(); g.restore(); }
  for (let i = 0; i < 8; i++) { g.save(); g.rotate(i / 8 * TAU); const t = i % 2 ? b : shade(a, 0.1); g.fillStyle = css(shade(t, -0.35), 0.9); g.beginPath(); g.moveTo(0, -C * 0.63); g.quadraticCurveTo(C * 0.24, -C * 0.36, 0, -C * 0.13); g.quadraticCurveTo(-C * 0.24, -C * 0.36, 0, -C * 0.63); g.fill(); g.fillStyle = css(t, 0.95); g.beginPath(); g.moveTo(0, -C * 0.59); g.quadraticCurveTo(C * 0.18, -C * 0.36, 0, -C * 0.17); g.quadraticCurveTo(-C * 0.18, -C * 0.36, 0, -C * 0.59); g.fill(); stroke(g, -C * 0.03, -C * 0.5, C * 0.22, Math.PI / 2 + 0.1, 8, css(shade(t, 0.5), 0.8)); g.restore(); }
  g.fillStyle = css(shade(b, -0.3)); g.beginPath(); g.arc(0, 4, C * 0.15, 0, TAU); g.fill(); g.fillStyle = css(b); g.beginPath(); g.arc(0, 0, C * 0.14, 0, TAU); g.fill(); g.fillStyle = css(shade(b, 0.4)); g.beginPath(); g.arc(-C * 0.04, -C * 0.04, C * 0.06, 0, TAU); g.fill();
  g.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 150; i++) { const q = r.range(0, TAU), d = Math.sqrt(r.next()) * C, w = r.range(4, 26) * (0.4 + d / C); g.fillStyle = `rgba(0,0,0,${r.range(0.25, 0.8)})`; g.beginPath(); g.ellipse(Math.cos(q) * d, Math.sin(q) * d, w, w * r.range(0.3, 0.8), r.range(0, 3), 0, TAU); g.fill(); } return cv;
}
