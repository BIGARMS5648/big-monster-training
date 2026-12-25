/** 몬스터 생김새 자료. 블렌더 제작기(blender/kit)가 art/looks.json으로 받아 모델을 만든다. */
export type Kind =
  | 'cloth' | 'fur' | 'metal' | 'leather' | 'skin' | 'wood' | 'bone' | 'stone' | 'leaf' | 'scale' | 'feather'
  | 'wax' | 'hair' | 'crystal' | 'mail' | 'quarter' | 'stripe' | 'glow' | 'membrane' | 'straw' | 'cap' | 'brick'
  | 'plank' | 'roof' | 'bark' | 'foliage' | 'plaster' | 'glass' | 'ice' | 'lava' | 'flat';
export interface TileDef { k: Kind; c: string; c2?: string; c3?: string }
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
/** 재질 칸 약속: 0 몸 1 천 2 금속 3 가죽 4 털/머리 5 무기자루 6 빛/보석 7 망토/날개 */
export type Weapon = 'sword' | 'great' | 'axe' | 'hammer' | 'mace' | 'spear' | 'halberd' | 'scythe' | 'dagger' | 'bow' | 'crossbow' | 'staff' | 'wand' | 'book' | 'lute' | 'lantern' | 'claw' | 'fork' | 'sickle' | 'anchor' | 'torch' | 'bell' | 'censer' | 'none';
export interface Look {
  rig: 'biped' | 'quad' | 'critter' | 'floater';
  scale?: number; face: FaceDef; tiles: TileDef[];
  /** 비율: 머리, 몸통 폭, 다리, 팔 굵기 */
  head?: number; wide?: number; leg?: number; arm?: number; torsoH?: number;
  kind?: string; hair?: string; hat?: string; ears?: string; horns?: string; snout?: string;
  torso?: 'tunic' | 'plate' | 'robe' | 'leather' | 'bare' | 'mail'; skirt?: 'short' | 'long' | 'tasset' | 'none';
  shoulders?: 'plate' | 'spike' | 'fur' | 'leaf' | 'none'; back?: string; tail?: string; weapon?: Weapon; offhand?: 'shield' | 'kite' | 'tower' | 'dagger' | 'book' | 'lantern' | 'claw' | 'none';
  head2?: string; extras?: string[];
}
