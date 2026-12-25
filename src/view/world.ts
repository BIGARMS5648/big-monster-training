import * as THREE from 'three';
import { Rng, clamp, fbm, noise2, smooth } from '../core/math';
import { Geo } from '../art/geo';
import { paintedMaterial } from '../art/model';
import { paintTile } from '../art/painter';
import { paintFlow, paintGround, paintMedallion } from '../art/ground';
import { PROPS, TALL } from '../art/props';
import { THEMES, Theme, tileDefs } from '../art/themes';
import type { Level } from '../battle/level';

const texCache = new Map<string, THREE.Texture>();
/** 테마 텍스처는 처음 한 번만 그린다. */
export function cached(key: string, make: () => HTMLCanvasElement, repeat = false) {
  let t = texCache.get(key); if (!t) { t = new THREE.CanvasTexture(make()); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; texCache.set(key, t); if (texCache.size > 34) { const k = texCache.keys().next().value!; texCache.get(k)!.dispose(); texCache.delete(k); } } else { texCache.delete(key); texCache.set(key, t); } return t;
}
const geoCache = new Map<string, THREE.BufferGeometry>();
function propGeo(name: string, v: number) { const k = name + v; let g = geoCache.get(k); if (!g) { const b = new Geo(null); PROPS[name](b, new Rng(k)); g = b.build(); geoCache.set(k, g); } return g; }
function propTex(theme: string, th: Theme) {
  return cached(`prop:${theme}`, () => { const S = 1024, q = S / 4, cv = document.createElement('canvas'); cv.width = cv.height = S; const g = cv.getContext('2d')!; tileDefs(th.tiles).forEach((t, i) => paintTile(g, (i % 4) * q, Math.floor(i / 4) * q, q, q, t, new Rng(theme + i))); return cv; });
}

export class World {
  root = new THREE.Group(); th: Theme; sun: THREE.DirectionalLight; hemi: THREE.HemisphereLight; fog: THREE.Fog; glow: THREE.PointLight; private flow?: THREE.ShaderMaterial; private gates: { g: THREE.Group; k: number }[] = []; private own: { dispose(): void }[] = [];
  constructor(public level: Level, public theme = level.theme, shadows = true, density = 1) {
    const th = (this.th = THEMES[theme] ?? THEMES.wheat); this.fog = new THREE.Fog(th.fog, th.near, th.far);
    this.sun = new THREE.DirectionalLight(th.sun, th.sunK); this.sun.castShadow = shadows; this.sun.shadow.mapSize.set(1024, 1024); const c = this.sun.shadow.camera; c.left = c.bottom = -13; c.right = c.top = 13; c.near = 1; c.far = 44; this.sun.shadow.bias = -0.0012; this.sun.shadow.normalBias = 0.05; this.sun.shadow.intensity = 0.72;
    this.hemi = new THREE.HemisphereLight(...th.hemi); this.glow = new THREE.PointLight('#fff', 0, 11, 1.6); this.root.add(this.sun, this.sun.target, this.hemi, this.glow);
    this.ground(); if (th.low) this.lowPlane(); this.medallions(); this.scatter(density); this.makeGates();
  }
  heightAt(x: number, z: number) {
    const d = this.level.sdf(x, z), s = this.level.seed; let h = (noise2(x * 0.6, z * 0.6, s + 3) - 0.5) * 0.05;
    if (d > 0) { if (this.th.edge === 'hill') h += smooth(0.1, 3.4, d) * (0.75 + fbm(x * 0.2, z * 0.2, s) * 1.5) + smooth(5, 13, d) * 2.4; else { h -= smooth(0.25, 0.95, d) * 3.2 * (0.75 + noise2(x * 0.7, z * 0.7, s) * 0.5); const isle = smooth(0.6, 0.72, noise2(x * 0.19 + 9, z * 0.19, s + 5)) * smooth(2.5, 4.5, d); h += isle * 3.4; } } return h;
  }
  private ground() {
    const L = this.level, m = 17, cs = 0.55, x0 = L.min[0] - m, z0 = L.min[1] - m - 6, nx = Math.ceil((L.max[0] - L.min[0] + m * 2) / cs), nz = Math.ceil((L.max[1] - L.min[1] + m * 2 + 6) / cs), n = (nx + 1) * (nz + 1), P = new Float32Array(n * 3), W = new Float32Array(n * 3), C = new Float32Array(n * 3), D = new Float32Array(n), cliff = this.th.edge === 'cliff';
    for (let j = 0, i = 0; j <= nz; j++) for (let k = 0; k <= nx; k++, i++) {
      const x = x0 + k * cs, z = z0 + j * cs, d = L.sdf(x, z), h = this.heightAt(x, z); D[i] = d; P[i * 3] = x; P[i * 3 + 1] = h; P[i * 3 + 2] = z;
      let path = 0; for (const l of L.links) { const vx = l.bx - l.ax, vz = l.bz - l.az, t = clamp(((x - l.ax) * vx + (z - l.az) * vz) / (vx * vx + vz * vz)); path = Math.max(path, 1 - smooth(0.7, 2.5, Math.hypot(x - l.ax - vx * t, z - l.az - vz * t) + (noise2(x * 0.8, z * 0.8, L.seed + 1) - 0.5) * 1.8)); }
      for (const r of L.rooms) path = Math.max(path, (1 - smooth(r.r * 0.42, r.r * 0.78, Math.hypot(x - r.x, z - r.z) + (noise2(x * 0.6, z * 0.6, L.seed + 2) - 0.5) * 3)) * 0.95);
      const edge = cliff ? smooth(0.05, 0.4, d) * (1 - smooth(4, 5, d) * 0.5) : smooth(0.4, 3, d + (noise2(x * 0.5, z * 0.5, L.seed + 4) - 0.5) * 2.2); W[i * 3] = Math.max(0.02, 1 - path) * (1 - edge); W[i * 3 + 1] = path * (1 - edge); W[i * 3 + 2] = edge;
      const ao = cliff ? 1 - smooth(0.3, 2, d) * 0.4 : 1 - smooth(-1.1, 0.35, d) * 0.2 + smooth(0.8, 3, d) * 0.12, v = 0.86 + fbm(x * 0.13, z * 0.13, L.seed + 9) * 0.3, warm = (noise2(x * 0.09, z * 0.09, L.seed + 11) - 0.5) * 0.14; C[i * 3] = ao * v * (1 + warm); C[i * 3 + 1] = ao * v; C[i * 3 + 2] = ao * v * (1 - warm);
    }
    const I: number[] = []; for (let j = 0; j < nz; j++) for (let k = 0; k < nx; k++) { const a = j * (nx + 1) + k, b = a + 1, c = a + nx + 1, d = c + 1; if (cliff && Math.min(D[a], D[b], D[c], D[d]) > 2.4 && Math.max(P[a * 3 + 1], P[b * 3 + 1], P[c * 3 + 1], P[d * 3 + 1]) < -2.4) continue; I.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); g.setAttribute('aW', new THREE.BufferAttribute(W, 3)); g.setIndex(I); g.computeVertexNormals();
    const T = this.th.ground.map(([k, a, b], i) => cached(`gr:${k}${a}${b}`, () => paintGround(k, a, b, 11 + i), true)), mat = new THREE.MeshLambertMaterial({ vertexColors: true });
    mat.onBeforeCompile = (s) => {
      s.uniforms.t0 = { value: T[0] }; s.uniforms.t1 = { value: T[1] }; s.uniforms.t2 = { value: T[2] };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aW; varying vec3 vW,vP; varying float vUp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=aW; vP=position; vUp=normal.y;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D t0,t1,t2; varying vec3 vW,vP; varying float vUp;').replace('#include <map_fragment>', `
        vec2 q=vP.xz*.21; vec3 A=texture2D(t0,q).rgb,B=texture2D(t1,q*1.02).rgb; vec2 qs=mix(vec2((vP.x+vP.z)*.2,vP.y*.24),vP.xz*.17,smoothstep(.45,.8,vUp)); vec3 D=texture2D(t2,qs).rgb;
        vec3 l=vec3(dot(A,vec3(.33)),dot(B,vec3(.33)),dot(D,vec3(.33))); vec3 w=vW*(.25+l); w=max(w-max(w.x,max(w.y,w.z))+.16,0.); w/=w.x+w.y+w.z; diffuseColor.rgb*=A*w.x+B*w.y+D*w.z;`);
    }; mat.customProgramCacheKey = () => 'ground';
    const me = new THREE.Mesh(g, mat); me.receiveShadow = true; this.root.add(me); this.own.push(g, mat);
  }
  private lowPlane() {
    const lo = this.th.low!, L = this.level, w = L.max[0] - L.min[0] + 90, h = L.max[1] - L.min[1] + 90, cx = (L.max[0] + L.min[0]) / 2, cz = (L.max[1] + L.min[1]) / 2, sx = Math.min(150, Math.round(w / 0.9)), sz = Math.min(190, Math.round(h / 0.9)), g = new THREE.PlaneGeometry(w, h, sx, sz).rotateX(-Math.PI / 2), p = g.attributes.position as THREE.BufferAttribute, D = new Float32Array(p.count);
    for (let i = 0; i < p.count; i++) { D[i] = lo.y - this.heightAt(p.getX(i) + cx, p.getZ(i) + cz); if (L.sdf(p.getX(i) + cx, p.getZ(i) + cz) > 16) D[i] = 3; } g.setAttribute('aD', new THREE.BufferAttribute(D, 1));
    const lava = lo.k === 'lava' ? 1 : 0; this.flow = new THREE.ShaderMaterial({ uniforms: { uT: { value: 0 }, map: { value: cached('flow', () => paintFlow(3), true) }, a: { value: new THREE.Color(lo.c) }, b: { value: new THREE.Color(lo.c2) }, fogC: { value: new THREE.Color(this.th.fog) }, nf: { value: new THREE.Vector2(this.th.near, this.th.far) }, lava: { value: lava } },
      vertexShader: 'attribute float aD; varying float vD,vZ; varying vec2 vQ; uniform float uT; void main(){ vD=aD; vec4 w=modelMatrix*vec4(position,1.); w.y+=sin(w.x*.6+uT*1.1)*.05+sin(w.z*.7-uT*.9)*.05; vQ=w.xz; vec4 m=viewMatrix*w; vZ=-m.z; gl_Position=projectionMatrix*m; }',
      fragmentShader: `varying float vD,vZ; varying vec2 vQ; uniform float uT,lava; uniform sampler2D map; uniform vec3 a,b,fogC; uniform vec2 nf;
        void main(){ vec2 q=vQ*.11; vec4 s=texture2D(map,q+vec2(uT*.012,uT*.008)),t=texture2D(map,q*1.7-vec2(uT*.016,-uT*.01)); float e=s.r*.7+t.r*.5, d=clamp(vD*.6,0.,1.);
          vec3 c=mix(mix(a,b,.34),a*.72,d); c=mix(c,b,smoothstep(.55,1.05,e)*.75);
          if(lava>.5){ float k=smoothstep(.0,.62,max(s.r*.95,t.r*.5)); float pu=.5+.5*sin(uT*.7+vQ.x*.25+vQ.y*.21); c=mix(vec3(.27,.075,.05),vec3(.52,.13,.05),s.g*.9*(.5+.5*pu)); c=mix(c,a,smoothstep(.0,.45,k)); c=mix(c,b,smoothstep(.45,1.,k)); }
          float w=.5+.5*sin(vD*9.-uT*1.8+s.g*4.); c=mix(c,mix(b,vec3(1.),.55-.25*lava),(1.-smoothstep(.05,.5,vD))*(.35+.55*step(.45,w)));
          c=mix(c,fogC,smoothstep(nf.x,nf.y,vZ)); gl_FragColor=vec4(c,1.); #include <colorspace_fragment>
        }`.replace(' #include', '\n#include') });
    const m = new THREE.Mesh(g, this.flow); m.position.set(cx, lo.y, cz); this.root.add(m); this.own.push(g, this.flow);
  }
  private medallions() {
    const [, a, b] = this.th.ground[1], t = cached(`med:${this.theme}`, () => paintMedallion(a, this.th.tiles[8].split(' ')[0], 5)), mat = new THREE.MeshLambertMaterial({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, opacity: 0.8 }); void b; this.own.push(mat);
    this.level.rooms.forEach((r, i) => { if (i && !r.boss && i !== this.level.rooms.length - 1) return; const s = i === 0 && this.level.rooms.length > 1 ? 2.2 : r.boss || this.level.rooms.length === 1 ? 5.4 : 2.9, g = new THREE.CircleGeometry(s, 40).rotateX(-Math.PI / 2), m = new THREE.Mesh(g, mat); m.position.set(r.x, 0.035, r.z); m.rotation.y = i * 1.3; m.receiveShadow = true; m.renderOrder = 1; this.root.add(m); this.own.push(g); });
  }
  private scatter(den: number) {
    const L = this.level, R = new Rng(L.seed + 77), th = this.th, tex = propTex(this.theme, th), mat = paintedMaterial(tex, { rim: 0.32 }); (mat.userData.u.uRimC.value as THREE.Color).set(th.rim); this.own.push(mat); const area = (L.max[0] - L.min[0] + 24) * (L.max[1] - L.min[1] + 24), put = new Map<string, THREE.Matrix4[]>(), placed: [number, number, number][] = [], q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    const zone = (list: [string, number][], n: number, lo: number, hi: number, gap: number, s0: number, s1: number) => {
      if (!list.length) return; for (let i = 0; i < n; i++) {
        const x = R.range(L.min[0] - 12, L.max[0] + 12), z = R.range(L.min[1] - 14, L.max[1] + 9), d = L.sdf(x, z); if (d < lo || d > hi) continue; const k = R.weighted(list), H = TALL[k] ?? 1, s = R.range(s0, s1), y = this.heightAt(x, z); if (th.low && y < th.low.y + 0.1 && !['post', 'boat', 'mast', 'rock', 'spire'].includes(k)) continue; if (k === 'boat' && (!th.low || y > th.low.y)) continue;
        if (H * s > 1.4) { let bad = false; for (let e = 0.5; e < H * s * 0.95; e += 0.7) if (L.sdf(x, z - e) < 0.25) { bad = true; break; } if (bad) continue; }
        const g = gap * (H > 2.5 ? 1.7 : 1); if (placed.some(([a, b, c]) => Math.hypot(a - x, b - z) < g + c)) continue; if (gap > 0.2) placed.push([x, z, gap * 0.5 * (H > 2.5 ? 1.6 : 1)]); if (L.gates.some((G) => Math.hypot(G.x - x, G.z - z) < 3.4 && gap > 0.2)) continue;
        const wall = ['fence', 'house', 'windmill', 'castlewall', 'abbeywall', 'stand', 'wallbroken', 'forge', 'mast', 'lighthouse', 'bannerpole', 'arch', 'support', 'watchtower'].includes(k), yaw = wall ? this.inward(x, z) + (k === 'fence' ? 0 : R.range(-0.25, 0.25)) : R.range(0, 6.28), key = k + '|' + R.int(0, 2); if (!put.has(key)) put.set(key, []);
        put.get(key)!.push(new THREE.Matrix4().compose(new THREE.Vector3(x, (k === 'boat' ? th.low!.y + 0.1 : y) - 0.04, z), q.setFromAxisAngle(up, yaw).clone(), new THREE.Vector3(s, s * R.range(0.92, 1.1), s)));
      }
    };
    const D = (area / 100) * den; zone(th.tall, D * 60, 1.9, 8, 1.35, 0.95, 1.3); zone(th.mid, D * 60, 1.2, 6, 0.75, 0.85, 1.25); zone(th.near_, D * 110, 0.3, 1.6, 0.6, 0.85, 1.2); zone(th.inner, D * 5, -1.4, -0.6, 0.8, 0.75, 0.95); zone(th.clutter, D * 34, -7, 1.4, 0.12, 0.8, 1.35); zone(th.clutter, D * 60, -1.4, 1.4, 0.12, 0.9, 1.5);
    const col = new THREE.Color(), CH = 26; for (const [key, ms] of put) {
      const [k, v] = key.split('|'), g = propGeo(k, +v), small = th.clutter.some((c) => c[0] === k), cells = new Map<number, THREE.Matrix4[]>(); for (const m of ms) { const c = Math.floor(m.elements[14] / CH); if (!cells.has(c)) cells.set(c, []); cells.get(c)!.push(m); }
      for (const list of cells.values()) { const im = new THREE.InstancedMesh(g, mat, list.length); list.forEach((m, i) => { im.setMatrixAt(i, m); const t = R.range(0.86, 1.12); im.setColorAt(i, col.setRGB(t * R.range(0.95, 1.05), t, t * R.range(0.93, 1.05))); }); im.castShadow = !small; im.receiveShadow = !small; im.computeBoundingSphere(); this.root.add(im); this.own.push(im); }
    }
  }
  private inward(x: number, z: number) { const e = 0.4, L = this.level; return Math.atan2(L.sdf(x - e, z) - L.sdf(x + e, z), L.sdf(x, z - e) - L.sdf(x, z + e)); }
  /** 닫힌 길은 촛농 장막으로 막고, 열리면 녹아내린다. */
  private makeGates() {
    const th = THEMES.castle, tex = propTex('castle', th), mat = paintedMaterial(tex, { rim: 0.8 }); if (this.level.gates.length) this.own.push(mat);
    for (const G of this.level.gates) {
      const post = new Geo(null), wax = new Geo(null), R = new Rng(3); for (const s of [-1, 1]) { post.lathe([s * (G.w + 0.15), -0.3, 0], [[0.42, 0], [0.34, 0.4], [0.27, 1.5], [0.36, 1.7], [0.001, 1.74]], { t: 2, b: 'x', nu: 10 }); post.lathe([s * (G.w + 0.15), 1.4, 0], [[0.2, 0], [0.17, 0.42], [0.001, 0.46]], { t: 9, b: 'x', nu: 9 }); post.tube([[s * (G.w + 0.15), 1.85, 0], [s * (G.w + 0.15), 2.02, 0], [s * (G.w + 0.15), 2.35, 0]], [0.05, 0.12, 0.002], { t: 11, b: 'x', nu: 7 }); }
      wax.sheet(30, 10, (u, v) => { const x = (u - 0.5) * G.w * 2.1, top = 1.25 + Math.sin(u * 9) * 0.12 + Math.abs(Math.sin(u * 23)) * 0.22 - Math.sin(u * Math.PI) * 0.1; return [x, v * top - 0.05, Math.sin(u * 14) * 0.07 + (1 - v) * (1 - v) * 0.3 * (0.6 + Math.sin(u * 31) * 0.4)]; }, { t: 8, b: 'x' }); for (let i = 0; i < 12; i++) { const x = R.range(-G.w, G.w); wax.tube([[x, 1.2, 0.05], [x, R.range(0.3, 0.8), 0.13]], [0.07, 0.13], { t: 8, b: 'x', nu: 7, tint: 1.12 }); }
      wax.lathe([0, 0.82, 0.12], [[0.001, 0], [0.62, 0], [0.7, 0.07], [0.6, 0.15], [0.46, 0.12], [0.001, 0.12]], { t: 8, b: 'x', nu: 26, rot: [Math.PI / 2, 0, 0], tint: 1.2, deform: (p, u) => { const k = 1 + Math.sin(u * 44) * 0.035 + Math.sin(u * 19) * 0.03; return [p[0] * k, 0.82 + (p[1] - 0.82) * k, p[2]]; } }); for (let i = 0; i < 6; i++) { const a = i / 6 * 6.283; wax.ell([Math.sin(a) * 0.24, 0.82 + Math.cos(a) * 0.24, 0.27], [0.1, 0.17, 0.05], { t: 11, b: 'x', nu: 8, nv: 6, rot: [0, 0, -a] }); }
      const g = new THREE.Group(), pg = post.build(), wg = wax.build(), pm = new THREE.Mesh(pg, mat), wm = new THREE.Mesh(wg, mat); pm.castShadow = wm.castShadow = true; g.add(pm, wm); g.position.set(G.x, 0, G.z); g.rotation.y = G.ang + (Math.cos(G.ang) < 0 ? Math.PI : 0); this.root.add(g); this.gates.push({ g, k: G.open ? 0 : 1 }); this.own.push(pg, wg); wm.scale.y = G.open ? 0.001 : 1; wm.visible = !G.open;
    }
  }
  update(dt: number, t: number, focus: THREE.Vector3) {
    if (this.flow) this.flow.uniforms.uT.value = t; const [a, b, c] = this.th.sunDir, k = 1.45, sx = Math.round(focus.x * 4) / 4, sz = Math.round((focus.z - 1.5) * 4) / 4; this.sun.position.set(sx + a * k, b * k, sz + c * k); this.sun.target.position.set(sx, 0, sz);
    this.level.gates.forEach((G, i) => { const q = this.gates[i], to = G.open ? 0 : 1; if (q.k !== to) { q.k = clamp(q.k + Math.sign(to - q.k) * dt * 2.2); const m = q.g.children[1]; m.visible = q.k > 0.01; m.scale.set(1 + (1 - q.k) * 0.12, Math.max(0.001, smooth(0, 1, q.k)), 1 + (1 - q.k) * 2.5); } });
  }
  gatePos(i: number) { return this.level.gates[i]; }
  dispose() { this.root.removeFromParent(); this.sun.shadow.map?.dispose(); for (const o of this.own) o.dispose(); }
}
