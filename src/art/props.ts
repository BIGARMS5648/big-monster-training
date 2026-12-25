import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { assetUrl } from './model';

/** 블렌더에서 만든 지역별 소품 묶음. 메시 여러 개가 그림 한 장을 나눠 쓴다. */
export interface PropSet { tex: THREE.Texture; geo: Record<string, THREE.BufferGeometry[]> }
/** 자기 묶음 없이 다른 지역 것을 함께 쓰는 곳 */
export const SHARE: Record<string, string> = { tower: 'castle', cathedral: 'abbey' };
const sets = new Map<string, PropSet>(), wait = new Map<string, Promise<PropSet>>(), loader = new GLTFLoader();
export const TALL: Record<string, number> = { tree: 3.6, pine: 4, windmill: 5.5, house: 3.3, abbeywall: 4.2, pillar: 3, arch: 3.6, statue: 2.2, castlewall: 3.6, candlegiant: 4.4, mast: 4.5, lighthouse: 5.6, spire: 4.4, support: 3, forge: 4, watchtower: 5, stand: 2.9, bannerpole: 3, scarecrow: 2.1, boat: 1.6, waxmite: 1.6 };

function load(id: string): Promise<PropSet> {
  const have = sets.get(id); if (have) return Promise.resolve(have);
  let w = wait.get(id);
  if (!w) {
    w = loader.loadAsync(assetUrl(`props/${id}.glb`)).then((g) => {
      const s = { geo: {} } as PropSet;
      g.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const [, name, v] = /^(.*)_(\d+)$/.exec(m.name)!; (s.geo[name] ??= [])[+v] = m.geometry; const t = (m.material as THREE.MeshStandardMaterial).map!; if (!s.tex) { s.tex = t; t.anisotropy = 8; } });
      sets.set(id, s); wait.delete(id); return s;
    }, (e) => { wait.delete(id); throw e; });
    wait.set(id, w);
  }
  return w;
}
export const propSet = (theme: string) => { const s = sets.get(SHARE[theme] ?? theme); if (!s) throw new Error(`소품 묶음을 먼저 불러와야 합니다: ${theme}`); return s; };
/** 지역에 들어가기 전에 그 지역 소품과 공용 소품을 받아 둔다. */
export async function loadProps(theme: string) { await Promise.all([SHARE[theme] ?? theme, 'common'].map((i) => load(i).catch(() => load(i)))); }
/** 지금 쓰지 않는 지역의 소품을 버린다. */
export function trimProps(theme: string) {
  const keep = new Set([SHARE[theme] ?? theme, 'common']);
  for (const [k, s] of sets) if (!keep.has(k)) { for (const l of Object.values(s.geo)) for (const g of l) g?.dispose(); s.tex.dispose(); (s.tex.image as ImageBitmap)?.close?.(); sets.delete(k); }
}
