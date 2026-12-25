import * as THREE from 'three';
import { TAU, clamp, lerp } from '../core/math';
import { propSet } from '../art/props';
import { paintedMaterial } from '../art/model';
import type { Element } from '../data/types';
import type { Zone } from '../battle/sim';
import { CELL, digitAtlas, fxAtlas, strandTex } from './fxtex';

const C3 = (h: string): [number, number, number] => { const n = parseInt(h.slice(1), 16); return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]; };
/** 속성별 팔레트: 심지(가장 밝은), 몸통, 그림자, 보조 */
export const PAL: Record<Element | 'enemy', { hi: string; c: string; lo: string; sub: string }> = {
  fire: { hi: '#fff3b8', c: '#ff8a26', lo: '#c42814', sub: '#ffc83c' }, water: { hi: '#f0fdff', c: '#46b8ff', lo: '#1a4fc4', sub: '#a8f0ff' }, wood: { hi: '#f6ffc0', c: '#7ad23a', lo: '#1f7a3a', sub: '#ffb0d0' },
  light: { hi: '#fffef0', c: '#ffd64a', lo: '#d98a1a', sub: '#fff3a0' }, dark: { hi: '#fbe0ff', c: '#b266ff', lo: '#42188a', sub: '#ff6ac8' }, enemy: { hi: '#ffe0a0', c: '#ff4a26', lo: '#8a1010', sub: '#ff8a3a' },
};
const blend = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendEquation: THREE.AddEquation, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor } as const;
interface P { x: number; y: number; z: number; vx: number; vy: number; vz: number; g: number; drag: number; life: number; max: number; s0: number; s1: number; asp: number; rot: number; vr: number; c0: number[]; c1: number[]; a: number; add: number; cell: number; mode: number; floor: boolean }
export interface PO { cell: number; n?: number; at: [number, number, number]; spread?: number; v?: [number, number]; up?: [number, number]; dir?: number; cone?: number; g?: number; drag?: number; life?: [number, number]; s?: [number, number]; s1?: number; asp?: number; c: string | string[]; c1?: string; a?: number; add?: number; mode?: 0 | 1 | 2; rot?: number; vr?: number; floor?: boolean; ring?: number }

/** 스프라이트 한 덩어리. 입자와 숫자가 같은 구조를 쓰고 셰이더만 다르다. */
class Sprites {
  mesh: THREE.Mesh; buf: THREE.InstancedInterleavedBuffer; d: Float32Array; geo = new THREE.InstancedBufferGeometry(); n = 0;
  constructor(public cap: number, map: THREE.Texture, vs: string, fs: string, order: number, depth = true) {
    this.d = new Float32Array(cap * 16); this.buf = new THREE.InstancedInterleavedBuffer(this.d, 16); this.buf.setUsage(THREE.DynamicDrawUsage); this.geo.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); this.geo.setIndex([0, 1, 2, 0, 2, 3]); ['iA', 'iB', 'iC', 'iD'].forEach((n, i) => this.geo.setAttribute(n, new THREE.InterleavedBufferAttribute(this.buf, 4, i * 4)));
    this.mesh = new THREE.Mesh(this.geo, new THREE.ShaderMaterial({ ...blend, uniforms: { map: { value: map }, uAsp: { value: 1 }, uK: { value: 1 } }, vertexShader: vs, fragmentShader: fs, depthTest: depth, side: THREE.DoubleSide })); this.mesh.frustumCulled = false; this.mesh.renderOrder = order;
  }
  put(i: number, ...v: number[]) { this.d.set(v, i * 16); }
  flush(n: number) { this.geo.instanceCount = n; this.mesh.visible = n > 0; this.buf.clearUpdateRanges(); this.buf.addUpdateRange(0, n * 16); this.buf.needsUpdate = true; }
}
const HEAD = 'attribute vec4 iA,iB,iC,iD; varying vec2 vU; varying vec4 vC; varying float vA; varying vec2 vL;';
const VS_P = `${HEAD}
void main(){ vC=iC; vA=iD.x; vL=position.xy; float cell=iD.y; vU=(vec2(mod(cell,4.),3.-floor(cell/4.))+position.xy*.485+.5)*.25; float cs=cos(iB.w),sn=sin(iB.w); vec2 q=position.xy*vec2(iA.w,iA.w*iD.w);
 vec4 m; if(iD.z>1.5){ q=mat2(cs,sn,-sn,cs)*q; m=viewMatrix*vec4(iA.xyz+vec3(q.x,0.,q.y),1.); }
 else { m=viewMatrix*vec4(iA.xyz,1.); if(iD.z>.5){ vec3 v=(viewMatrix*vec4(iB.xyz,0.)).xyz; vec2 d=length(v.xy)>.001?normalize(v.xy):vec2(0.,1.); q=vec2(d.y,-d.x)*q.x+d*q.y; } else q=mat2(cs,sn,-sn,cs)*q; m.xy+=q; }
 gl_Position=projectionMatrix*m; }`;
const FS_P = 'uniform sampler2D map; varying vec2 vU; varying vec4 vC; varying float vA; varying vec2 vL; void main(){ vec4 t=texture2D(map,vU); float a=t.a*vC.a; if(a<.004) discard; gl_FragColor=vec4(vC.rgb*t.rgb*a,a*(1.-vA)); }';
const VS_D = `${HEAD} uniform float uAsp,uK;
void main(){ vC=iC; vA=iD.x; vL=position.xy; float cell=iD.y; vU=(vec2(mod(cell,4.),3.-floor(cell/4.))+position.xy*.49+.5)*.25; vec4 c=projectionMatrix*viewMatrix*vec4(iA.xyz,1.); float s=iA.w*uK; c.xy+=vec2((iB.x+position.x*iD.w*.5)*s/uAsp,(iB.y+position.y*.5)*s)*c.w; c.z=-c.w*.98; gl_Position=c; }`;
/** R채널이 채움, G채널이 위아래 그라데이션 */
const FS_D = 'uniform sampler2D map; varying vec2 vU; varying vec4 vC; varying float vA; varying vec2 vL; void main(){ vec4 t=texture2D(map,vU); float a=t.a*vC.a; if(a<.01) discard; vec3 hi=mix(vC.rgb,vec3(1.),.72); gl_FragColor=vec4(mix(vec3(.13,.05,.12),mix(vC.rgb*vec3(1.,.93,.86),hi,t.g),t.r)*a,a); }';

/** 예고 장판. 모양은 거리식으로 그리고 안쪽이 시간에 맞춰 차오른다. */
const FS_ZONE = `varying vec2 vP; uniform float uK,uA,uS,uR,uI,uArc,uLen,uT,uFill; uniform vec3 c,hi,lo; uniform sampler2D map;
float sd(vec2 p,float g){ float r=length(p); if(uS<.5) return r-uR*g; if(uS<1.5) return max(r-mix(uI,uR,g),uI-r); if(uS<2.5){ float a=abs(atan(p.x,p.y)); return max(r-uR*g,(a-uArc*.5)*min(r,uR)); } return max(abs(p.x)-uR,max(-p.y,p.y-uLen*g)); }
void main(){ float d=sd(vP,1.), f=sd(vP,uK); float n=texture2D(map,vP*.13+uT*.02).r; if(d>.12) discard; float edge=smoothstep(.12,.03,d)*smoothstep(-.2,-.04,d); float in0=smoothstep(.02,-.05,d); float fl=smoothstep(.05,-.1,f+n*.14)*in0; float front=smoothstep(.0,-.05,f)*smoothstep(-.5,-.05,f)*in0;
 float hatch=smoothstep(.35,.65,sin((vP.x+vP.y)*5.2-uT*2.4)*.5+.5); vec3 col=mix(lo,c,.55+n*.5); float a=in0*(.16+.1*hatch)+fl*(.32+n*.2)*uFill; col=mix(col,hi,edge*.7+front*.5*uFill); a=max(a,edge*.95); a+=front*.3*uFill; a=min(a,.95)*uA; gl_FragColor=vec4(col*a,a*.86); }`;
const VS_FLAT = 'varying vec2 vP; uniform float uExt; void main(){ vP=position.xz*uExt; vec4 w=modelMatrix*vec4(position.x*uExt,position.y,position.z*uExt,1.); gl_Position=projectionMatrix*viewMatrix*w; }';
/** 지속 장판: 소용돌이치는 붓결 */
const FS_FIELD = 'varying vec2 vP; uniform float uA,uR,uT; uniform vec3 c,hi,lo; uniform sampler2D map; void main(){ float r=length(vP)/uR; if(r>1.) discard; float a=atan(vP.y,vP.x)/6.2832; float s=texture2D(map,vec2(a*3.+r*.9-uT*.35,r*1.3+uT*.12)).r+texture2D(map,vec2(a*2.-r*1.4-uT*.6,r*.8)).r*.7; float rim=smoothstep(.8,.97,r)*smoothstep(1.,.97,r); float k=smoothstep(.25,1.1,s*(1.1-r*.3)); vec3 col=mix(lo,c,k); col=mix(col,hi,smoothstep(.75,1.25,s)+rim*.6); float al=(.3+k*.55+rim*.6)*smoothstep(1.,.9,r)*uA; al=min(al,.95); gl_FragColor=vec4(col*al,al*.62); }';
/** 검기: 끝으로 갈수록 가늘어지는 초승달이 휘둘러진다 */
const FS_SLASH = 'varying vec2 vQ; uniform float uK,uA,uW; uniform vec3 c,hi,lo; uniform sampler2D map; void main(){ float u=vQ.x, v=vQ.y; float head=uK*1.5; float d=head-u; if(d<0.) discard; float tail=smoothstep(1.05,.0,d); float th=mix(.25,1.,sin(clamp(u,0.,1.)*3.1416)); float s=texture2D(map,vec2(u*1.1-uK*.7,v*.8)).r; float body=smoothstep(1.-th*.98,1.-th*.55,v)*smoothstep(1.,.93,v); float core=smoothstep(.72,.93,v)*smoothstep(1.,.95,v); float a=(body*(.32+s*1.05)+core*.95)*tail*uA; vec3 col=mix(lo,c,smoothstep(.0,.55,a)); col=mix(col,hi,smoothstep(.55,1.1,a+core*.3)); a=min(a,1.); gl_FragColor=vec4(col*a,a*.45); }';
/** 옆면이 눈과 나란해지는 가장자리(vE→0)를 지워 원통의 딱딱한 윤곽을 없앤다. */
const VS_UV = 'varying vec2 vQ; varying float vE; void main(){ vQ=uv; vec4 m=modelViewMatrix*vec4(position,1.); vec3 n=normalize(normalMatrix*normal), ax=normalize((modelViewMatrix*vec4(0.,1.,0.,0.)).xyz), v=normalize(-m.xyz); v=normalize(v-ax*dot(v,ax)); vE=abs(dot(n,v)); gl_Position=projectionMatrix*m; }';
/** 기둥과 광선: 위로 흐르는 결 */
const FS_FLOW = 'varying vec2 vQ; varying float vE; uniform float uT,uA,uTile,uSoft; uniform vec3 c,hi,lo; uniform sampler2D map; void main(){ float s=texture2D(map,vec2(vQ.y*uTile-uT*2.2,vQ.x*2.)).r+texture2D(map,vec2(vQ.y*uTile*.6-uT*3.1,vQ.x*3.+.3)).r*.8; float fade=smoothstep(0.,.04,vQ.y)*mix(1.,smoothstep(1.,.25,vQ.y),uSoft); fade*=mix(smoothstep(0.,.3,vE),smoothstep(.05,.95,vE)*.85,uSoft); float a=clamp((.28+s*.95)*fade,0.,1.); vec3 col=mix(lo,c,smoothstep(.1,.5,a)); col=mix(col,hi,smoothstep(.55,1.,a)); a*=uA; gl_FragColor=vec4(col*a,a*.35); }';
const FS_RING = 'varying vec2 vP; uniform float uR,uK,uA,uT; uniform vec3 c,hi,lo; uniform sampler2D map; void main(){ float r=length(vP)/uR; if(r>1.) discard; float a=atan(vP.y,vP.x)/6.2832; float s=texture2D(map,vec2(a*4.,r*.7-uK)).r; float w=mix(.42,.1,uK); float b=smoothstep(uK-w,uK,r)*smoothstep(uK+.035,uK,r); float al=clamp(b*(.45+s*1.1),0.,1.)*uA; vec3 col=mix(lo,c,smoothstep(.0,.4,al)); col=mix(col,hi,smoothstep(.45,.95,al)); gl_FragColor=vec4(col*al,al*.4); }';
const FS_BUB = 'varying vec3 vN,vV; uniform float uA,uT; uniform vec3 c,hi,lo; void main(){ float f=1.-abs(dot(normalize(vN),normalize(vV))); float a=(pow(f,2.2)*1.1+.09+smoothstep(.93,1.,sin(vN.y*9.+uT*3.)*.5+.5)*.12)*uA; vec3 col=mix(c,hi,pow(f,3.)); gl_FragColor=vec4(col*a,a*.35); }';
const VS_BUB = 'varying vec3 vN,vV; void main(){ vec4 m=modelViewMatrix*vec4(position,1.); vN=normalMatrix*normal; vV=-m.xyz; gl_Position=projectionMatrix*m; }';

type Tint = { c: THREE.IUniform; hi: THREE.IUniform; lo: THREE.IUniform };
interface Live { m: THREE.Mesh; t: number; dur: number; upd: (k: number, m: THREE.Mesh, dt: number) => boolean | void; pool: THREE.Mesh[] }
export type Pal = { hi: string; c: string; lo: string; sub: string };

export class Fx {
  root = new THREE.Group(); private ps: P[] = []; private sp: Sprites; private dg: Sprites; private numK = 0; private nums: { x: number; y: number; z: number; s: string; words: number[]; t: number; dur: number; size: number; c: number[]; dx: number; kind: number }[] = []; private live: Live[] = []; private strand = strandTex(); private pools: Record<string, THREE.Mesh[]> = {}; time = 0; low = false;
  private spikeMat: Record<string, THREE.Material> = {}; private quad = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2); private cyl = new THREE.CylinderGeometry(1, 1, 1, 18, 1, true).translate(0, 0.5, 0); private arcs = new Map<number, THREE.BufferGeometry>(); private sph = new THREE.SphereGeometry(1, 20, 14);
  constructor() { this.sp = new Sprites(1500, fxAtlas(), VS_P, FS_P, 20); this.dg = new Sprites(420, digitAtlas(), VS_D, FS_D, 40, false); this.root.add(this.sp.mesh, this.dg.mesh); }

  /* ── 입자 ── */
  emit(o: PO) {
    let n = o.n ?? 1; if (this.low) n = Math.max(1, Math.round(n * 0.55)); const cs = Array.isArray(o.c) ? o.c : [o.c], r = Math.random;
    for (let i = 0; i < n; i++) {
      if (this.ps.length >= 1480) this.ps.shift(); const a = o.dir !== undefined ? o.dir + (r() - 0.5) * (o.cone ?? 0.6) : r() * TAU, v = lerp(...(o.v ?? [0, 0]), r()), sp = o.spread ?? 0, pa = r() * TAU, pr = o.ring ? o.ring : Math.sqrt(r()) * sp, life = lerp(...(o.life ?? [0.3, 0.6]), r()), s = lerp(...(o.s ?? [0.2, 0.4]), r()), c = C3(cs[Math.floor(r() * cs.length)]);
      this.ps.push({ x: o.at[0] + Math.sin(pa) * pr, y: o.at[1] + (o.mode === 2 ? 0 : (r() - 0.5) * sp * 0.5), z: o.at[2] + Math.cos(pa) * pr, vx: Math.sin(o.ring ? pa : a) * v, vy: lerp(...(o.up ?? [0, 0]), r()), vz: Math.cos(o.ring ? pa : a) * v, g: o.g ?? 0, drag: o.drag ?? 1.5, life, max: life, s0: s, s1: s * (o.s1 ?? 0.3), asp: o.asp ?? 1, rot: o.rot ?? r() * TAU, vr: (r() - 0.5) * 2 * (o.vr ?? 0), c0: c, c1: o.c1 ? C3(o.c1) : c, a: o.a ?? 1, add: o.add ?? 0.6, cell: o.cell, mode: o.mode ?? 0, floor: !!o.floor });
    }
  }
  /** 속성마다 다른 재료가 튄다 */
  burst(el: Element, x: number, y: number, z: number, n: number, k = 1, dir?: number) {
    const p = PAL[el], at: [number, number, number] = [x, y, z], cone = dir === undefined ? undefined : 1.5; this.emit({ cell: CELL.spark, n, at, v: [3 * k, 8 * k], up: [0.5, 4.5 * k], dir, cone, g: 9, drag: 2.4, life: [0.18, 0.42], s: [0.05, 0.1], asp: 3.4, mode: 1, c: [p.hi, p.c], c1: p.lo, add: 0.9 }); const m = Math.ceil(n * 0.55);
    if (el === 'fire') this.emit({ cell: CELL.flame, n: m, at, spread: 0.3 * k, v: [0.4, 2.4 * k], up: [1.2, 3.6], dir, cone, drag: 2.2, life: [0.25, 0.5], s: [0.16 * k, 0.34 * k], s1: 0.25, rot: 0, vr: 1, c: [p.sub, p.c], c1: p.lo, add: 0.55 });
    else if (el === 'water') this.emit({ cell: CELL.drop, n: m, at, v: [1.5, 4 * k], up: [2, 5], dir, cone, g: 13, life: [0.3, 0.6], s: [0.07, 0.15], s1: 0.7, c: [p.hi, p.sub, p.c], add: 0.2, rot: 0 });
    else if (el === 'wood') this.emit({ cell: CELL.leaf, n: m, at, v: [1, 3.8 * k], up: [1.6, 4.4], dir, cone, g: 5, drag: 2, life: [0.45, 0.85], s: [0.09, 0.19], s1: 0.7, vr: 9, c: [p.c, '#b6e85a', p.sub], add: 0 });
    else if (el === 'light') this.emit({ cell: CELL.star, n: m, at, spread: 0.5 * k, v: [0.5, 2.6 * k], up: [0.3, 2.2], dir, cone, life: [0.22, 0.5], s: [0.14, 0.36 * k], s1: 0.1, vr: 3, c: [p.hi, p.c], add: 0.95 });
    else this.emit({ cell: CELL.smoke, n: m, at, spread: 0.3 * k, v: [0.6, 2.4 * k], up: [0.3, 1.6], dir, cone, life: [0.3, 0.6], s: [0.16 * k, 0.32 * k], s1: 1.7, vr: 2, c: [p.lo, p.c], c1: '#2a0a4a', a: 0.7, add: 0.1 });
  }
  dust(x: number, z: number, n = 6, c = '#d8c4a4', k = 1) { this.emit({ cell: CELL.smoke, n, at: [x, 0.12, z], spread: 0.2 * k, v: [0.8 * k, 2.6 * k], up: [0.2, 0.9], drag: 4, life: [0.3, 0.6], s: [0.14 * k, 0.28 * k], s1: 1.9, vr: 1.4, c, a: 0.55, add: 0 }); }
  debris(x: number, z: number, n: number, c: string, k = 1) { this.emit({ cell: CELL.rock, n, at: [x, 0.2, z], spread: 0.4 * k, v: [1.5, 4.5 * k], up: [3, 7 * k], g: 17, drag: 0.6, life: [0.45, 0.85], s: [0.07, 0.17 * k], s1: 0.8, vr: 12, c, add: 0, floor: true }); }

  /* ── 숫자 ── */
  number(x: number, y: number, z: number, v: string, o: { c?: string; size?: number; word?: number[]; kind?: number } = {}) { if (this.nums.length > 60) this.nums.shift(); this.nums.push({ x, y: y + (this.numK++ % 4) * 0.2, z, s: v, words: o.word ?? [], t: 0, dur: o.kind === 1 ? 0.95 : 0.72, size: o.size ?? 0.05, c: C3(o.c ?? '#ffffff'), dx: (Math.random() - 0.5) * 1.5, kind: o.kind ?? 0 }); }

  /* ── 메시 이펙트 ── */
  private tint(p: Pal): Tint { return { c: { value: new THREE.Vector3(...C3(p.c)) }, hi: { value: new THREE.Vector3(...C3(p.hi)) }, lo: { value: new THREE.Vector3(...C3(p.lo)) } }; }
  private get(key: string, make: () => THREE.Mesh, p?: Pal) { const pool = (this.pools[key] ??= []); const m = pool.pop() ?? make(); m.visible = true; if (p) { const u = (m.material as THREE.ShaderMaterial).uniforms; (u.c.value as THREE.Vector3).set(...C3(p.c)); u.hi.value.set(...C3(p.hi)); u.lo.value.set(...C3(p.lo)); } this.root.add(m); return { m, pool }; }
  private run(g: { m: THREE.Mesh; pool: THREE.Mesh[] }, dur: number, upd: Live['upd']) { const l: Live = { ...g, t: 0, dur, upd }; upd(0, g.m, 0); this.live.push(l); return l; }
  private sm(vs: string, fs: string, u: Record<string, unknown>, p: Pal, x: Partial<THREE.ShaderMaterialParameters> = {}) { return new THREE.ShaderMaterial({ ...blend, side: THREE.DoubleSide, vertexShader: vs, fragmentShader: fs, uniforms: { ...Object.fromEntries(Object.entries(u).map(([k, value]) => [k, { value }])), map: { value: this.strand }, ...this.tint(p) }, ...x }); }
  private flat(fs: string, key: string, u: Record<string, unknown>, p: Pal, order: number) { return this.get(key, () => { const m = new THREE.Mesh(this.quad, this.sm(VS_FLAT, fs, u, p, { polygonOffset: true, polygonOffsetFactor: -4 - order, polygonOffsetUnits: -4 })); m.frustumCulled = false; m.renderOrder = order; return m; }, p); }
  un(m: THREE.Mesh) { return (m.material as THREE.ShaderMaterial).uniforms; }

  /** 전투 규칙의 장판 객체를 그대로 따라가므로 보이는 범위가 곧 맞는 범위다. */
  telegraph(z: Zone, foe: boolean) {
    const ext = z.shape === 'line' ? z.len! + 1 : z.r + 0.3, g = this.flat(FS_ZONE, 'zone', { uK: 0, uA: 1, uS: 0, uR: 1, uI: 0, uArc: 1, uLen: 1, uT: 0, uFill: 1, uExt: 1 }, foe ? PAL.enemy : PAL[z.el], 3), u = this.un(g.m);
    u.uS.value = { circle: 0, ring: 1, cone: 2, line: 3 }[z.shape]; u.uR.value = z.r; u.uI.value = z.inner ?? 0; u.uArc.value = z.arc ?? 1; u.uLen.value = z.len ?? 1; u.uExt.value = ext; u.uFill.value = 1; g.m.rotation.y = z.ang ?? 0;
    this.run(g, 99, (_k, m) => { m.position.set(z.x, 0.05, z.z); u.uT.value = this.time; const q = clamp(z.t / Math.max(0.01, z.delay)); u.uK.value = q; u.uA.value = Math.min(1, z.t * 7 + 0.15) * (foe ? 1 : 0.6); return z.dead || z.t >= z.delay; });
  }
  field(z: Zone, p: Pal) { const g = this.flat(FS_FIELD, 'field', { uA: 1, uR: 1, uT: 0, uExt: 1 }, p, 4), u = this.un(g.m); u.uR.value = z.r; u.uExt.value = z.r; let a = 0; this.run(g, 99, (_k, m, dt) => { m.position.set(z.x, 0.055, z.z); u.uT.value = this.time; a = clamp(a + (z.dead || z.t > z.delay + z.dur - 0.15 ? -5 : 5) * dt); u.uA.value = a; return z.dead && a <= 0; }); }
  ring(x: number, z: number, r: number, p: Pal, dur = 0.42, y = 0.07) { const g = this.flat(FS_RING, 'ring', { uR: 1, uK: 0, uA: 1, uT: 0, uExt: 1 }, p, 5), u = this.un(g.m); u.uR.value = u.uExt.value = r * 1.1; g.m.position.set(x, y, z); this.run(g, dur, (k) => { u.uK.value = 0.15 + 0.85 * (1 - (1 - k) ** 3); u.uA.value = 1 - k * k * k; }); }
  crack(x: number, z: number, r: number, c = '#2a1420', hot?: string) { this.emit({ cell: CELL.crack, at: [x, 0.045, z], life: [1.5, 1.7], s: [r * 0.8, r * 0.8], s1: 1, c, a: 0.42, add: 0, mode: 2 }); if (hot) this.emit({ cell: CELL.crack, at: [x, 0.05, z], life: [0.4, 0.5], s: [r * 0.78, r * 0.78], s1: 1, c: hot, add: 0.8, mode: 2 }); }
  private arcGeo(arc: number) { const k = Math.round(arc * 10); let g = this.arcs.get(k); if (!g) { g = new THREE.BufferGeometry(); const N = 26, P: number[] = [], U: number[] = [], I: number[] = []; for (let i = 0; i <= N; i++) for (const v of [0, 1]) { const a = (i / N - 0.5) * arc, R = v ? 1 : 0.36; P.push(Math.sin(a) * R, 0, Math.cos(a) * R); U.push(i / N, v); } for (let i = 0; i < N; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); this.arcs.set(k, g); } return g; }
  slash(x: number, y: number, z: number, yaw: number, r: number, arc: number, p: Pal, o: { flip?: boolean; tilt?: number; roll?: number; dur?: number; follow?: { x: number; z: number } } = {}) {
    const g = this.get('slash', () => { const m = new THREE.Mesh(this.quad, this.sm(VS_UV, FS_SLASH, { uK: 0, uA: 1, uW: 1 }, p)); m.frustumCulled = false; m.renderOrder = 12; m.rotation.order = 'YXZ'; return m; }, p), u = this.un(g.m); g.m.geometry = this.arcGeo(Math.min(6.2, arc + 0.5)); g.m.position.set(x, y, z); g.m.rotation.set(o.tilt ?? 0, yaw, o.roll ?? 0); g.m.scale.set(o.flip ? r : -r, 1, r);
    this.run(g, o.dur ?? 0.24, (k, m) => { if (o.follow) m.position.set(o.follow.x, y, o.follow.z); u.uK.value = 1 - (1 - k) ** 2.2; u.uA.value = 1 - smooth3(k); });
  }
  /** 찌르기: 앞으로 뻗는 창끝 */
  thrust(x: number, y: number, z: number, yaw: number, len: number, w: number, p: Pal, dur = 0.2) { const g = this.get('thrust', () => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2).translate(0, 0, 0.5), this.sm(VS_UV, 'varying vec2 vQ; uniform float uK,uA; uniform vec3 c,hi,lo; uniform sampler2D map; void main(){ float l=1.-vQ.y, s=abs(vQ.x-.5)*2.; float w=sin(pow(l,1.6)*3.1416)*.95+.05; float b=smoothstep(w,w*.15,s); float t=texture2D(map,vec2(l*1.2-uK*2.,vQ.x)).r; float a=clamp(b*(.45+t),0.,1.)*smoothstep(uK*1.1-1.,uK*1.1,l+.5)*uA; vec3 col=mix(lo,c,smoothstep(0.,.4,a)); col=mix(col,hi,smoothstep(.45,.95,a)); gl_FragColor=vec4(col*a,a*.4); }', { uK: 0, uA: 1 }, p)); m.frustumCulled = false; m.renderOrder = 12; return m; }, p), u = this.un(g.m); g.m.rotation.y = yaw; this.run(g, dur, (k, m) => { const q = 1 - (1 - k) ** 3; m.position.set(x + Math.sin(yaw) * len * 0.12 * q, y, z + Math.cos(yaw) * len * 0.12 * q); m.scale.set(w * (1 - k * 0.6), 1, len * (0.4 + 0.6 * q)); u.uK.value = k; u.uA.value = 1 - k * k; }); }
  column(x: number, z: number, r: number, h: number, p: Pal, dur = 0.5, soft = 1) { const g = this.get('col', () => { const m = new THREE.Mesh(this.cyl, this.sm(VS_UV, FS_FLOW, { uT: 0, uA: 1, uTile: 0.5, uSoft: 1 }, p)); m.frustumCulled = false; m.renderOrder = 13; return m; }, p), u = this.un(g.m); g.m.position.set(x, 0, z); g.m.rotation.set(0, Math.random() * TAU, 0); u.uSoft.value = soft; u.uTile.value = h * 0.22; this.run(g, dur, (k, m) => { const q = 1 - (1 - k) ** 4; m.scale.set(r * (0.55 + 0.45 * q) * (1 - k * k * 0.5), h * (0.25 + 0.75 * q), r * (0.55 + 0.45 * q) * (1 - k * k * 0.5)); u.uT.value = this.time; u.uA.value = k < 0.5 ? 1 : 2 - k * 2; }); }
  beam(get: () => { x: number; y: number; z: number; yaw: number; alive: boolean }, len: number, w: number, p: Pal, dur: number) {
    for (const [s, a, key] of [[1, 0.75, 'beamO'], [0.46, 1, 'beamI']] as const) { const pp = key === 'beamI' ? { ...p, c: p.hi, lo: p.c } : p, g = this.get(key, () => { const m = new THREE.Mesh(this.cyl, this.sm(VS_UV, FS_FLOW, { uT: 0, uA: 1, uTile: 0.5, uSoft: 0 }, pp)); m.frustumCulled = false; m.renderOrder = 14; m.rotation.order = 'YXZ'; return m; }, pp), u = this.un(g.m); this.run(g, dur + 0.18, (k, m) => { const q = get(), t = k * (dur + 0.18), on = clamp(t / 0.07) * clamp((dur + 0.18 - t) / 0.18) * (q.alive ? 1 : 0); m.position.set(q.x, q.y, q.z); m.rotation.set(Math.PI / 2, q.yaw, 0); const W = w * s * on * (1 + Math.sin(this.time * 47) * 0.07); m.scale.set(W + 0.001, len, W + 0.001); u.uT.value = this.time * 1.4; u.uA.value = a; }); }
    let acc = 0; const g = this.get('nul', () => new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial())); this.run(g, dur, (_k, _m, dt) => { acc += dt; const q = get(); if (!q.alive) return true; while (acc > 0.022) { acc -= 0.022; const d = Math.random() * len; this.emit({ cell: CELL.glow, at: [q.x + Math.sin(q.yaw) * d, q.y, q.z + Math.cos(q.yaw) * d], spread: w * 0.8, v: [0.3, 1.4], up: [0.3, 2], life: [0.2, 0.42], s: [0.08, 0.2], c: [p.hi, p.c], add: 0.9 }); this.emit({ cell: CELL.spark, at: [q.x + Math.sin(q.yaw) * len, q.y, q.z + Math.cos(q.yaw) * len], v: [2, 6], up: [1, 5], g: 9, life: [0.2, 0.4], s: [0.05, 0.1], asp: 3, mode: 1, c: [p.hi, p.sub], add: 0.9 }); } });
  }
  /** 번개 사슬: 몇 프레임마다 꺾인 모양을 새로 뽑는다 */
  chain(pts: [number, number][], p: Pal, y = 0.85) {
    const N = (pts.length - 1) * 7, g = this.get(`chain${N}`, () => { const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.BufferAttribute(new Float32Array((N + 1) * 6), 3)); G.setAttribute('uv', new THREE.BufferAttribute(new Float32Array((N + 1) * 4), 2)); const I: number[] = []; for (let i = 0; i < N; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); G.setIndex(I); const m = new THREE.Mesh(G, this.sm(VS_UV, 'varying vec2 vQ; uniform float uA; uniform vec3 c,hi,lo; void main(){ float s=abs(vQ.x-.5)*2.; float a=(smoothstep(1.,.0,s)*.55+smoothstep(.42,.2,s))*uA; vec3 col=mix(c,hi,smoothstep(.5,.2,s)); a=min(a,1.); gl_FragColor=vec4(col*a,a*.2); }', { uA: 1 }, p)); m.frustumCulled = false; m.renderOrder = 15; return m; }, p), u = this.un(g.m); let last = -1;
    this.run(g, 0.36, (k, m) => { u.uA.value = 1 - k * k; const f = Math.floor(k * 8); if (f === last) return; last = f; const P = m.geometry.attributes.position as THREE.BufferAttribute, U = m.geometry.attributes.uv as THREE.BufferAttribute; for (let i = 0; i <= N; i++) { const s = Math.min(pts.length - 2, Math.floor(i / 7)), q = i / 7 - s, a = pts[s], b = pts[s + 1], dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz) || 1, j = i % 7 ? (Math.random() - 0.5) * 0.75 : 0, x = lerp(a[0], b[0], q) - (dz / L) * j, z = lerp(a[1], b[1], q) + (dx / L) * j, Y = y + (i % 7 ? (Math.random() - 0.5) * 0.55 : 0) + Math.sin(q * Math.PI) * 0.3, w = 0.17 * (1 - k * 0.5), nx = (-dz / L) * w * 0.6, nz = (dx / L) * w * 0.6; P.setXYZ(i * 2, x + nx, Y + w * 0.7, z + nz); P.setXYZ(i * 2 + 1, x - nx, Y - w * 0.7, z - nz); U.setXY(i * 2, 0, i / N); U.setXY(i * 2 + 1, 1, i / N); } P.needsUpdate = U.needsUpdate = true; });
  }
  /** 땅에서 솟는 덩어리. 속성에 따라 뿌리, 얼음, 용암 이빨, 빛 결정, 그림자 가시가 된다. */
  spikes(x: number, z: number, r: number, el: Element, dur = 0.75, h = 1) {
    const { tex, geo } = propSet('common'); this.spikeMat[el] ??= (() => { const m = paintedMaterial(tex, { rim: 1.1, glow: true }); (m.userData.u.uRimC.value as THREE.Color).set(PAL[el].hi); return m; })();
    const g = this.get(`sp${el}`, () => { const m = new THREE.Mesh(geo[`spike_${el}`][0], this.spikeMat[el]); m.castShadow = true; return m; }); g.m.position.set(x, 0, z); g.m.rotation.y = Math.random() * TAU; this.run(g, dur, (k, m) => { const q = k < 0.16 ? (k / 0.16) ** 0.6 * 1.12 : k < 0.3 ? 1.12 - ((k - 0.16) / 0.14) * 0.12 : k > 0.72 ? 1 - ((k - 0.72) / 0.28) ** 2 : 1; m.scale.set(r * 0.95, Math.max(0.01, q * r * h), r * 0.95); });
  }
  /** 하늘에서 떨어지는 덩어리. 규칙의 폭발 시각에 정확히 닿는다. */
  fall(z: Zone, p: Pal, size: number, el: Element) { const g = this.get('orbM', () => { const m = new THREE.Mesh(this.sph, this.sm(VS_BUB, 'varying vec3 vN,vV; uniform vec3 c,hi,lo; void main(){ float f=abs(dot(normalize(vN),normalize(vV))); vec3 col=mix(c,hi,smoothstep(.35,.95,f)); gl_FragColor=vec4(col,1.); }', {}, p, { side: THREE.FrontSide, transparent: false, depthWrite: true, blending: THREE.NoBlending })); return m; }, p); let acc = 0; const t0 = z.t, T = Math.max(0.05, z.delay - t0), ox = 3.2, oz = -3; this.run(g, 9, (_k, m, dt) => { const k = clamp((z.t - t0) / T), q = k * k, x = z.x + ox * (1 - q), y = 11 * (1 - q) + size * 0.4, zz = z.z + oz * (1 - q); m.position.set(x, y, zz); m.scale.setScalar(size * (0.85 + 0.15 * Math.sin(this.time * 40))); acc += dt; while (acc > 0.016) { acc -= 0.016; this.emit({ cell: el === 'fire' ? CELL.flame : el === 'dark' ? CELL.smoke : CELL.glow, at: [x, y, zz], spread: size * 0.7, v: [0, 0.6], up: [0.5, 2], life: [0.25, 0.5], s: [size * 0.6, size * 1.15], s1: 0.2, c: [p.c, p.sub], c1: p.lo, add: 0.6, rot: 0 }); } return z.dead || z.t >= z.delay; }); }
  bubble(get: () => { x: number; y: number; z: number; r: number; on: boolean }, p: Pal) { const g = this.get('bub', () => { const m = new THREE.Mesh(this.sph, this.sm(VS_BUB, FS_BUB, { uA: 1, uT: 0 }, p, { side: THREE.FrontSide })); m.renderOrder = 11; return m; }, p), u = this.un(g.m); let a = 0; this.run(g, 99, (_k, m, dt) => { const q = get(); a = clamp(a + (q.on ? 6 : -5) * dt); u.uA.value = a; u.uT.value = this.time; m.position.set(q.x, q.y, q.z); m.scale.setScalar(q.r * (0.8 + 0.2 * a + (q.on ? 0 : (1 - a) * 0.4))); return !q.on && a <= 0; }); }

  /** 정해진 시간 동안 일정 간격으로 반복한다 */
  every(dur: number, gap: number, f: (i: number) => boolean | void) { const g = this.get('nul', () => new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial())); let acc = gap, i = 0; this.run(g, dur, (_k, _m, dt) => { acc += dt; while (acc >= gap) { acc -= gap; if (f(i++)) return true; } }); }

  update(dt: number, cam: THREE.PerspectiveCamera) {
    this.time += dt; for (let i = this.live.length - 1; i >= 0; i--) { const l = this.live[i]; l.t += dt; if (l.upd(clamp(l.t / l.dur), l.m, dt) || l.t >= l.dur) { l.m.visible = false; l.m.removeFromParent(); l.pool.push(l.m); this.live.splice(i, 1); } }
    let n = 0; const ps = this.ps; for (let i = 0; i < ps.length; i++) { const p = ps[i]; p.life -= dt; if (p.life <= 0) continue; const e = Math.exp(-p.drag * dt); p.vx *= e; p.vz *= e; p.vy = p.vy * (p.g ? 1 : e) - p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.rot += p.vr * dt; if (p.floor && p.y < 0.08 && p.vy < 0) { p.y = 0.08; p.vy *= -0.35; p.vx *= 0.6; p.vz *= 0.6; } ps[n] = p; const k = 1 - p.life / p.max, s = lerp(p.s0, p.s1, k), a = p.a * Math.min(1, p.life / p.max * 3) * Math.min(1, k * 12 + 0.3), c = k * k; this.sp.put(n, p.x, p.y, p.z, s, p.vx, p.vy, p.vz, p.rot, lerp(p.c0[0], p.c1[0], c), lerp(p.c0[1], p.c1[1], c), lerp(p.c0[2], p.c1[2], c), a, p.add, p.cell, p.mode, p.asp); n++; } ps.length = n; this.sp.flush(n);
    let m = 0; this.nums = this.nums.filter((q) => (q.t += dt) < q.dur); for (const q of this.nums) {
      const k = q.t / q.dur, pop = k < 0.12 ? 0.5 + (k / 0.12) * (q.kind === 1 ? 1.35 : 0.85) : k < 0.25 ? (q.kind === 1 ? 1.85 : 1.35) - ((k - 0.12) / 0.13) * (q.kind === 1 ? 0.6 : 0.35) : (q.kind === 1 ? 1.25 : 1), a = k > 0.68 ? 1 - (k - 0.68) / 0.32 : 1, sz = q.size * pop * 1.42, rise = (1 - (1 - k) ** 2) * 1.7, w = 0.56, L = q.s.length; let ox = q.dx * k * 1.2 - ((L - 1) * w) / 2;
      for (const wd of q.words) { if (m < 418) this.dg.put(m++, q.x, q.y, q.z, sz * 0.95, q.dx * k * 1.2, rise + 0.95, 0, 0, ...(wd === 11 ? [1, 0.82, 0.25] : wd === 12 ? [1, 0.45, 0.2] : q.c), a, 0, wd, 0, 1.5); }
      for (const ch of q.s) { const cell = ch === '+' ? 10 : +ch; if (m < 418) this.dg.put(m++, q.x, q.y, q.z, sz, ox, rise, 0, 0, ...q.c, a, 0, cell, 0, 1); ox += w; }
    } (this.dg.mesh.material as THREE.ShaderMaterial).uniforms.uAsp.value = cam.aspect; (this.dg.mesh.material as THREE.ShaderMaterial).uniforms.uK.value = cam.aspect < 1 ? 0.72 : 1; this.dg.flush(m);
  }
  clear() { this.ps.length = 0; this.nums.length = 0; for (const l of this.live) { l.m.removeFromParent(); l.m.visible = false; l.pool.push(l.m); } this.live.length = 0; }
}
const smooth3 = (k: number) => { const t = clamp((k - 0.35) / 0.65); return t * t * (3 - 2 * t); };
