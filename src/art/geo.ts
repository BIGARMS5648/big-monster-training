import * as THREE from 'three';
import { TAU, clamp, lerp } from '../core/math';

export type V3 = [number, number, number];
export type Bind = string | ((p: V3, u: number, v: number) => [string, number][]);
export interface PartOpt {
  /** 재질 타일 0~7, 또는 'face' */
  t: number | 'face'; b: Bind; tint?: number | [number, number, number]; ao?: [number, number];
  deform?: (p: V3, u: number, v: number) => V3; flat?: boolean; uv?: [number, number, number, number]; flip?: boolean;
}
const sgp = (x: number, e: number) => Math.sign(x) * Math.abs(x) ** e;

/** 뼈 목록. 바인드 자세의 회전은 모두 0이라 클립 각도를 직관적으로 쓸 수 있다. */
export class Rig {
  names: string[] = []; parent: number[] = []; pos: V3[] = []; world: V3[] = [];
  springs: { bones: string[]; stiff: number; drag: number; grav: number }[] = [];
  bone(name: string, parent: string | null, x: number, y: number, z: number) {
    const pi = parent ? this.names.indexOf(parent) : -1;
    if (parent && pi < 0) throw new Error(`rig: ${parent} 없음 (${name})`);
    const w = pi >= 0 ? this.world[pi] : ([0, 0, 0] as V3);
    this.names.push(name); this.parent.push(pi); this.pos.push([x, y, z]); this.world.push([w[0] + x, w[1] + y, w[2] + z]);
    return this;
  }
  idx(n: string) { const i = this.names.indexOf(n); if (i < 0) throw new Error(`rig: 뼈 ${n} 없음`); return i; }
  has(n: string) { return this.names.includes(n); }
  at(n: string): V3 { return this.world[this.idx(n)]; }
}

export class Geo {
  pos: number[] = []; nor: number[] = []; uv: number[] = []; col: number[] = []; si: number[] = []; sw: number[] = []; idx: number[] = [];
  constructor(public rig: Rig | null, public tilesX = 4, public tilesY = 4) {}

  /** 모든 형태의 바탕: 매개변수 곡면 격자. u는 뒤쪽에서 시작해 앞(0.5)을 지난다. */
  surf(nu: number, nv: number, f: (u: number, v: number) => V3, o: PartOpt, vs?: number[]) {
    const E = 1e-3, base = this.pos.length / 3, F = (u: number, v: number): V3 => { const p = f(u, v); return o.deform ? o.deform(p, u, v) : p; };
    const V = vs ?? Array.from({ length: nv + 1 }, (_, i) => i / nv); nv = V.length - 1;
    const P: V3[][] = [], N: V3[][] = [];
    for (let j = 0; j <= nv; j++) {
      P.push([]); N.push([]);
      for (let i = 0; i <= nu; i++) {
        const u = i / nu, v = V[j], vv = clamp(v, 0.012, 0.988);
        P[j].push(F(u, v));
        const a = F(u - E, vv), b = F(u + E, vv), c = F(u, vv - E), d = F(u, vv + E);
        const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - c[0], vy = d[1] - c[1], vz = d[2] - c[2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1, s = o.flip ? -1 : 1;
        N[j].push([(nx / l) * s, (ny / l) * s, (nz / l) * s]);
      }
    }
    const put = (i: number, j: number, n: V3) => this.vert(P[j][i], n, i / nu, V[j], o);
    if (o.flat) {
      for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
        const a = P[j][i], b = P[j][i + 1], c = P[j + 1][i + 1], d = P[j + 1][i];
        const e1 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], e2 = [d[0] - b[0], d[1] - b[1], d[2] - b[2]];
        let n: V3 = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]; const l = (Math.hypot(...n) || 1) * (o.flip ? -1 : 1); n = [n[0] / l, n[1] / l, n[2] / l];
        const k = this.pos.length / 3; put(i, j, n); put(i + 1, j, n); put(i + 1, j + 1, n); put(i, j + 1, n);
        if (o.flip) this.idx.push(k, k + 2, k + 1, k, k + 3, k + 2); else this.idx.push(k, k + 1, k + 2, k, k + 2, k + 3);
      }
      return this;
    }
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) put(i, j, N[j][i]);
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = base + j * (nu + 1) + i, d = a + nu + 1; if (o.flip) this.idx.push(a, d + 1, a + 1, a, d, d + 1); else this.idx.push(a, a + 1, d + 1, a, d + 1, d); }
    return this;
  }
  private vert(p: V3, n: V3, u: number, v: number, o: PartOpt) {
    this.pos.push(...p); this.nor.push(...n);
    const r = o.uv ?? [0, 0, 1, 1]; let U = lerp(r[0], r[2], u), W = lerp(r[1], r[3], v); const pad = 0.012; U = clamp(U, pad, 1 - pad); W = clamp(W, pad, 1 - pad);
    if (o.t === 'face') this.uv.push(U * 0.5, 0.5 + W * 0.5);
    else { const tx = o.t % this.tilesX, ty = Math.floor(o.t / this.tilesX), oy = this.tilesY === 4 && this.tilesX === 4 && this.rig ? 0.5 : 1; this.uv.push((tx + U) / this.tilesX, oy - (ty + 1 - W) / this.tilesY); }
    const t = o.tint ?? 1, tc = typeof t === 'number' ? [t, t, t] : t, a = o.ao ? lerp(o.ao[0], o.ao[1], v) : 1;
    this.col.push(tc[0] * a, tc[1] * a, tc[2] * a);
    if (this.rig) {
      const w = typeof o.b === 'string' ? ([[o.b, 1]] as [string, number][]) : o.b(p, u, v); const I = [0, 0, 0, 0], K = [0, 0, 0, 0]; let s = 0;
      w.slice(0, 4).forEach(([n2, k], i) => { I[i] = this.rig!.idx(n2); K[i] = k; s += k; });
      this.si.push(...I); this.sw.push(...K.map((k) => k / (s || 1)));
    }
  }

  /** 초타원체. e<1이면 각지고 1이면 둥글다. */
  ell(c: V3, r: V3, o: PartOpt & { e?: number; nu?: number; nv?: number; rot?: V3 }) {
    const e = o.e ?? 1, m = o.rot ? new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...o.rot, 'YXZ')) : null, t = new THREE.Vector3();
    return this.surf(o.nu ?? 14, o.nv ?? 10, (u, v) => {
      const a = u * TAU, b = v * Math.PI, sb = sgp(Math.sin(b), e);
      const p: V3 = [-sgp(Math.sin(a), e) * sb * r[0], -sgp(Math.cos(b), e) * r[1], -sgp(Math.cos(a), e) * sb * r[2]];
      if (m) { t.set(...p).applyMatrix4(m); return [t.x + c[0], t.y + c[1], t.z + c[2]]; }
      return [p[0] + c[0], p[1] + c[1], p[2] + c[2]];
    }, o);
  }
  /** 회전체. profile은 아래에서 위로 [반지름, 높이]. sx, sz로 납작하게 만든다. */
  lathe(c: V3, prof: [number, number][], o: PartOpt & { nu?: number; sx?: number; sz?: number; rot?: V3; sub?: number }) {
    const n = prof.length - 1, m = o.rot ? new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...o.rot, 'YXZ')) : null, t = new THREE.Vector3();
    const at = (v: number) => {
      const f = clamp(v) * n, i = Math.min(n - 1, Math.floor(f)), k = f - i, p0 = prof[Math.max(0, i - 1)], p1 = prof[i], p2 = prof[i + 1], p3 = prof[Math.min(n, i + 2)];
      const cr = (a: number, b: number, c2: number, d: number) => (o.flat ? lerp(b, c2, k) : b + 0.5 * k * (c2 - a + k * (2 * a - 5 * b + 4 * c2 - d + k * (3 * (b - c2) + d - a))));
      return [Math.max(0, cr(p0[0], p1[0], p2[0], p3[0])), cr(p0[1], p1[1], p2[1], p3[1])];
    };
    return this.surf(o.nu ?? 14, n * (o.sub ?? (o.flat ? 1 : 2)), (u, v) => {
      const [r, y] = at(v), a = u * TAU, p: V3 = [-Math.sin(a) * r * (o.sx ?? 1), y, -Math.cos(a) * r * (o.sz ?? 1)];
      if (m) { t.set(...p).applyMatrix4(m); return [t.x + c[0], t.y + c[1], t.z + c[2]]; }
      return [p[0] + c[0], p[1] + c[1], p[2] + c[2]];
    }, o);
  }
  /** 점들을 잇는 관. 팔다리, 꼬리, 뿔, 머리카락에 쓴다. bones를 주면 관절에서 가중치를 섞는다. */
  tube(pts: V3[], rad: (number | [number, number])[], o: Omit<PartOpt, 'b'> & { b?: Bind; bones?: string[]; nu?: number; sub?: number; cap?: boolean; soft?: number }) {
    const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), false, 'catmullrom', 0.5), n = pts.length - 1, sub = o.sub ?? 3;
    const vs: number[] = o.cap === false ? [] : [0, 0.012, 0.04]; for (let i = o.cap === false ? 0 : 1; i < n * sub + (o.cap === false ? 1 : 0); i++) vs.push(i / (n * sub)); if (o.cap !== false) vs.push(0.96, 0.988, 1);
    vs.sort((a, b) => a - b);
    const up = new THREE.Vector3(), T = new THREE.Vector3(), A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3();
    const bind: Bind = o.b ?? ((_p, _u, v) => {
      const bs = o.bones!, k = v * bs.length, i = Math.min(bs.length - 1, Math.floor(k)), f = k - i, s = o.soft ?? 0.3;
      if (f < s && i > 0) return [[bs[i], 0.5 + (0.5 * f) / s], [bs[i - 1], 0.5 - (0.5 * f) / s]];
      if (f > 1 - s && i < bs.length - 1) return [[bs[i], 0.5 + (0.5 * (1 - f)) / s], [bs[i + 1], 0.5 - (0.5 * (1 - f)) / s]];
      return [[bs[i], 1]];
    });
    return this.surf(o.nu ?? 10, 0, (u, v) => {
      const k = clamp(v) * n, i = Math.min(n - 1, Math.floor(k)), f = k - i, g = (r: number | [number, number]): [number, number] => (typeof r === 'number' ? [r, r] : r), ra = g(rad[i]), rb = g(rad[i + 1]), s = f * f * (3 - 2 * f);
      let rx = lerp(ra[0], rb[0], s), rz = lerp(ra[1], rb[1], s);
      if (o.cap !== false) { const q = Math.min(v, 1 - v) / 0.06; if (q < 1) { const c = Math.sqrt(Math.max(0, 1 - (1 - q) ** 2)); rx *= c; rz *= c; } }
      curve.getPoint(clamp(k / n), C); curve.getTangent(clamp(k / n, 0.001, 0.999), T);
      up.set(0, 0, 1); if (Math.abs(T.z) > 0.9) up.set(0, 1, 0);
      A.crossVectors(T, up).normalize(); B.crossVectors(A, T).normalize();
      const a = u * TAU, cx = -Math.sin(a) * rx, cz = -Math.cos(a) * rz;
      return [C.x + A.x * cx + B.x * cz, C.y + A.y * cx + B.y * cz, C.z + A.z * cx + B.z * cz];
    }, { ...o, b: bind }, vs);
  }
  /** 두께가 있는 얇은 판. 망토, 날개, 잎에 쓴다. 양면 재질이라 한 겹만 만든다. */
  sheet(nu: number, nv: number, f: (u: number, v: number) => V3, o: PartOpt) { return this.surf(nu, nv, f, o); }
  /** 마름모 단면의 칼날. dir 방향으로 뻗는다. */
  blade(base: V3, dir: V3, side: V3, prof: [number, number][], thick: number, o: PartOpt) {
    const D = new THREE.Vector3(...dir).normalize(), S = new THREE.Vector3(...side).normalize(), N = new THREE.Vector3().crossVectors(D, S), n = prof.length - 1;
    const ring: [number, number][] = [[0, -1], [-1, 0], [0, 1], [1, 0], [0, -1]];
    return this.surf(4, n, (u, v) => {
      const i = Math.round(clamp(u) * 4), j = clamp(v) * n, a = Math.min(n - 1, Math.floor(j)), w = lerp(prof[a][0], prof[a + 1][0], j - a), l = lerp(prof[a][1], prof[a + 1][1], j - a), k = ring[i], t = thick * Math.min(1, w / (thick * 1.2) + 0.05);
      return [base[0] + D.x * l + S.x * k[0] * w + N.x * k[1] * t, base[1] + D.y * l + S.y * k[0] * w + N.y * k[1] * t, base[2] + D.z * l + S.z * k[0] * w + N.z * k[1] * t];
    }, { ...o, flat: true });
  }
  box(c: V3, r: V3, o: PartOpt & { e?: number; rot?: V3 }) { return this.ell(c, r, { e: 0.25, nu: 12, nv: 8, ...o }); }

  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nor, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    if (this.rig) { g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.si, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(this.sw, 4)); }
    g.setIndex(this.idx); return g;
  }
}
