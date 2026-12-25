import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { Animator, type Meta } from './anim';

interface Proto { scene: THREE.Object3D; clips: THREE.AnimationClip[]; meta: Meta; tex: THREE.Texture; geom: THREE.BufferGeometry; used: number }
const protos = new Map<string, Proto>(), wait = new Map<string, Promise<Proto>>(), loader = new GLTFLoader();
/** 화면이 바뀌어 상대 경로가 달라져도 같은 곳을 찾도록 문서 위치를 기준으로 삼는다. */
export const assetUrl = (p: string) => new URL(`${import.meta.env.BASE_URL}${p}`, document.baseURI).href;

/** 손맵 조명: 어두운 면을 완전히 죽이지 않고 차가운 색으로 감싸며, 윤곽에 붓터치 같은 역광을 준다. 그림의 알파는 스스로 빛나는 정도(1 = 안 빛남)다. */
export function paintedMaterial(map: THREE.Texture | null, o: { rim?: number; glow?: boolean; side?: THREE.Side; vertexColors?: boolean } = {}) {
  const m = new THREE.MeshLambertMaterial({ map, vertexColors: o.vertexColors ?? false, side: o.side ?? THREE.DoubleSide });
  const u = { uFlash: { value: new THREE.Color(0, 0, 0) }, uDissolve: { value: 0 }, uRim: { value: o.rim ?? 0.5 }, uRimC: { value: new THREE.Color('#ffe9c4') } };
  m.userData.u = u;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vObj;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uFlash,uRimC; uniform float uDissolve,uRim; varying vec3 vObj;\nfloat hsh(vec3 p){return fract(sin(dot(floor(p*26.),vec3(12.9,78.2,37.7)))*43758.5);}')
      .replace('#include <map_fragment>', o.glow ? 'vec4 tx=texture2D(map,vMapUv); float glw=clamp((1.-tx.a)*2.,0.,1.); diffuseColor*=vec4(tx.rgb,1.);' : '#include <map_fragment>')
      .replace('#include <lights_lambert_pars_fragment>', THREE.ShaderChunk.lights_lambert_pars_fragment.replace('saturate( dot( geometryNormal, directLight.direction ) )', 'smoothstep(-.35,.95,dot(geometryNormal,directLight.direction))'))
      .replace('#include <opaque_fragment>', `${o.glow ? 'outgoingLight=mix(outgoingLight,diffuseColor.rgb*1.45,glw);' : ''}
        float fr=pow(1.-saturate(dot(normalize(vViewPosition),normal)),2.6);
        outgoingLight+=uRimC*fr*uRim*(.35+.65*saturate(normal.y+.35))*(.4+diffuseColor.rgb);
        outgoingLight+=uFlash;
        if(uDissolve>0.){float h=hsh(vObj); if(h<uDissolve) discard; outgoingLight=mix(outgoingLight,vec3(1.6,.62,.2),smoothstep(uDissolve+.16,uDissolve,h));}
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => `painted${o.glow ? 1 : 0}`;
  return m;
}

function load(id: string): Promise<Proto> {
  const have = protos.get(id); if (have) { have.used = performance.now(); return Promise.resolve(have); }
  let w = wait.get(id);
  if (!w) {
    w = loader.loadAsync(assetUrl(`models/${id}.glb`)).then((g) => {
      let mesh!: THREE.SkinnedMesh; g.scene.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) mesh = o as THREE.SkinnedMesh; }); const mat = mesh.material as THREE.MeshStandardMaterial, tex = mat.map!; tex.anisotropy = 4; mat.dispose();
      const p: Proto = { scene: g.scene, clips: g.animations, meta: g.scene.userData as Meta, tex, geom: mesh.geometry, used: performance.now() }; protos.set(id, p); wait.delete(id); return p;
    }, (e) => { wait.delete(id); throw e; });
    wait.set(id, w);
  }
  return w;
}
/** 전투나 화면에 들어가기 전에 필요한 모델을 모두 받아 둔다. */
export async function loadModels(ids: Iterable<string>, tick?: (done: number, all: number) => void) {
  const l = [...new Set(ids)]; let n = 0; tick?.(0, l.length);
  await Promise.all(l.map((i) => load(i).catch(() => load(i)).then(() => tick?.(++n, l.length))));
}
export const modelMeta = (id: string) => protos.get(id)?.meta;
/** 화면에 없는 몬스터를 오래된 것부터 버린다. */
export function trimModels(keep: Set<string>, max = 26) {
  const old = [...protos.entries()].filter(([k]) => !keep.has(k)).sort((a, b) => a[1].used - b[1].used);
  while (protos.size > max && old.length) { const [k, p] = old.shift()!; p.geom.dispose(); p.tex.dispose(); (p.tex.image as ImageBitmap)?.close?.(); protos.delete(k); }
}

type U = { uFlash: { value: THREE.Color }; uDissolve: { value: number }; uRim: { value: number }; uRimC: { value: THREE.Color } };
export class Model {
  root = new THREE.Group(); body = new THREE.Group(); mesh?: THREE.SkinnedMesh; anim = new Animator(); height = 1.2; radius = 0.3; style = 'slash'; meta?: Meta; readonly u: U; ready: Promise<void>;
  mat = paintedMaterial(null, { glow: true }); bone: Record<string, THREE.Object3D> = {}; private lid?: THREE.Object3D; private blinkT = 1 + Math.random() * 3; private dead = false;
  constructor(public id: string) {
    this.u = this.mat.userData.u as U; this.root.add(this.body); const p = protos.get(id);
    if (p) { this.attach(p); this.ready = Promise.resolve(); } else this.ready = load(id).then((q) => { if (!this.dead) this.attach(q); });
  }
  private attach(p: Proto) {
    const s = clone(p.scene), k = p.meta.scale; p.used = performance.now(); this.meta = p.meta; this.mat.map = p.tex; this.mat.needsUpdate = true;
    s.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) { const m = this.mesh = o as THREE.SkinnedMesh; m.material = this.mat; m.castShadow = true; m.frustumCulled = false; } else if ((o as THREE.Bone).isBone) this.bone[o.name] = o; });
    this.body.add(s); this.body.scale.setScalar(k); this.height = p.meta.height * k; this.radius = p.meta.radius * k; this.style = p.meta.style; this.lid = this.bone.lid; this.anim.attach(s, p.meta, p.clips);
  }
  update(dt: number, springs = true) {
    this.anim.update(dt, springs); const c = this.anim.current; this.blinkT -= dt; if (this.blinkT < -0.12) this.blinkT = 1.6 + Math.random() * 3.5;
    if (this.lid) { const shut = this.blinkT < 0 || c === 'hit' || c === 'die' || c === 'stun'; this.lid.scale.setScalar(shut ? 1 : 0.01); }
    this.u.uFlash.value.multiplyScalar(Math.exp(-dt * 13));
  }
  flash(c: THREE.ColorRepresentation, k = 1) { this.u.uFlash.value.set(c).multiplyScalar(k); }
  dispose() { this.dead = true; this.anim.dispose(); this.mat.dispose(); this.mesh?.skeleton.dispose(); this.root.removeFromParent(); }
}
