import { clamp } from '../core/math';
export type RGB = [number, number, number];
export const hex = (h: string): RGB => {
  const n = parseInt(h.slice(1), 16);
  return h.length === 4
    ? [((n >> 8) & 15) * 17, ((n >> 4) & 15) * 17, (n & 15) * 17]
    : [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
export const css = (c: RGB, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
export const mix = (a: RGB, b: RGB, t: number): RGB => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
/** 손맵 음영: 어두운 쪽은 차가운 남보라, 밝은 쪽은 따뜻한 노랑으로 색상까지 옮긴다. */
export const shade = (c: RGB, k: number): RGB => {
  if (k < 0) {
    const t = clamp(-k);
    return mix([c[0] * (1 - t * 0.78), c[1] * (1 - t * 0.82), c[2] * (1 - t * 0.62)], [38, 24, 62], t * 0.42);
  }
  return mix(c, [255, 246, 214], clamp(k) * 0.85);
};
export const num = (h: string) => parseInt(h.slice(1), 16);
