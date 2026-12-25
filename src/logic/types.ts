export type Slot = 'weapon' | 'armor' | 'charm';
export type OptKey = 'atk' | 'hp' | 'def' | 'crit' | 'critDmg' | 'haste' | 'leech' | 'elem' | 'cdr';
export interface Gear { uid: number; slot: Slot; star: number; enh: number; name: string; opts: { k: OptKey; v: number }[]; on?: number; lock?: boolean }
export interface Owned { uid: number; id: string; lv: number; xp: number; enh: number; limit: number; lock?: boolean; born: number }
