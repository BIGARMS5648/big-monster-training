import * as THREE from 'three';
import { Animator } from './anim';
import { Built, Look, buildCreature } from './creature';
import { paintAtlas } from './painter';

interface Proto { built: Built; geom: THREE.BufferGeometry; tex: THREE.CanvasTexture; used: number }
const protos = new Map<string, Proto>();
export const quality = { atlas: 1024 };

/** 손맵 조명: 어두운 면을 완전히 죽이지 않고 차가운 색으로 감싸며, 윤곽에 붓터치 같은 역광을 준다. */
export function paintedMaterial(map: THREE.Texture | null, o: { rim?: number; blink?: boolean; side?: THREE.Side } = {}) {
  const m = new THREE.MeshLambertMaterial({ map, vertexColors: true, side: o.side ?? THREE.DoubleSide });
  const u = { uFlash: { value: new THREE.Color(0, 0, 0) }, uBlink: { value: 0 }, uDissolve: { value: 0 }, uRim: { value: o.rim ?? 0.5 }, uRimC: { value: new THREE.Color('#ffe9c4') } };
  m.userData.u = u;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vObj;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uFlash,uRimC; uniform float uBlink,uDissolve,uRim; varying vec3 vObj;\nfloat hsh(vec3 p){return fract(sin(dot(floor(p*26.),vec3(12.9,78.2,37.7)))*43758.5);}')
      .replace('#include <map_fragment>', o.blink ? 'vec2 tuv=vMapUv; if(tuv.y>.5&&tuv.x<.5) tuv.x+=uBlink*.5; diffuseColor*=texture2D(map,tuv);' : '#include <map_fragment>')
      .replace('#include <lights_lambert_pars_fragment>', THREE.ShaderChunk.lights_lambert_pars_fragment.replace('saturate( dot( geometryNormal, directLight.direction ) )', 'smoothstep(-.35,.95,dot(geometryNormal,directLight.direction))'))
      .replace('#include <opaque_fragment>', `float fr=pow(1.-saturate(dot(normalize(vViewPosition),normal)),2.6);
        outgoingLight+=uRimC*fr*uRim*(.35+.65*saturate(normal.y+.35))*(.4+diffuseColor.rgb);
        outgoingLight+=uFlash;
        if(uDissolve>0.){float h=hsh(vObj); if(h<uDissolve) discard; outgoingLight=mix(outgoingLight,vec3(1.6,.62,.2),smoothstep(uDissolve+.16,uDissolve,h));}
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => `painted${o.blink ? 1 : 0}`;
  return m;
}

function proto(id: string, look: Look): Proto {
  let p = protos.get(id);
  if (!p) {
    const built = buildCreature(look, id), geom = built.geo.build();
    geom.computeBoundingSphere(); geom.boundingSphere!.radius *= 1.6;
    const tex = new THREE.CanvasTexture(paintAtlas(look.face, look.tiles, id, quality.atlas)); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    p = { built, geom, tex, used: 0 }; protos.set(id, p);
  }
  p.used = performance.now(); return p;
}
/** 화면에 없는 몬스터의 텍스처를 오래된 것부터 버린다. */
export function trimModels(keep: Set<string>, max = 26) {
  const old = [...protos.entries()].filter(([k]) => !keep.has(k)).sort((a, b) => a[1].used - b[1].used);
  while (protos.size > max && old.length) { const [k, p] = old.shift()!; p.geom.dispose(); p.tex.dispose(); protos.delete(k); }
}

export class Model {
  root = new THREE.Group(); mesh: THREE.SkinnedMesh; anim: Animator; height: number; radius: number; style: string;
  mat: THREE.MeshLambertMaterial; bone: Record<string, THREE.Bone> = {}; private blinkT = 1 + Math.random() * 3;
  constructor(public id: string, public look: Look) {
    const p = proto(id, look), rig = p.built.rig, bones = rig.names.map((n, i) => { const b = new THREE.Bone(); b.name = n; b.position.set(...rig.pos[i]); this.bone[n] = b; return b; });
    rig.parent.forEach((q, i) => q >= 0 && bones[q].add(bones[i]));
    this.mat = paintedMaterial(p.tex, { blink: true });
    this.mesh = new THREE.SkinnedMesh(p.geom, this.mat); this.mesh.add(bones[0]); this.mesh.updateMatrixWorld(true);
    this.mesh.bind(new THREE.Skeleton(bones, rig.world.map((w) => new THREE.Matrix4().makeTranslation(-w[0], -w[1], -w[2]))), new THREE.Matrix4());
    this.mesh.castShadow = true; this.mesh.frustumCulled = false; this.root.add(this.mesh);
    const s = look.scale ?? 1; this.mesh.scale.setScalar(s); this.height = p.built.height * s; this.radius = p.built.radius * s; this.style = p.built.style;
    this.anim = new Animator(look.rig, rig, bones, p.built.style);
  }
  get u() { return this.mat.userData.u as { uFlash: { value: THREE.Color }; uBlink: { value: number }; uDissolve: { value: number }; uRim: { value: number }; uRimC: { value: THREE.Color } }; }
  update(dt: number, springs = true) {
    this.anim.update(dt, springs); const c = this.anim.current; this.blinkT -= dt; if (this.blinkT < -0.12) this.blinkT = 1.6 + Math.random() * 3.5;
    this.u.uBlink.value = this.blinkT < 0 || c === 'hit' || c === 'die' || c === 'stun' ? 1 : 0; const f = this.u.uFlash.value; f.multiplyScalar(Math.exp(-dt * 13));
  }
  flash(c: THREE.ColorRepresentation, k = 1) { this.u.uFlash.value.set(c).multiplyScalar(k); }
  dispose() { this.mat.dispose(); this.mesh.skeleton.dispose(); this.root.removeFromParent(); }
}
