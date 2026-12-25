import type { App, Params } from '../app';
import { adventure } from './adventure';
import { gear } from './gear';
import { lobby, starter } from './lobby';
import { dex, friends, help, quests, settings, shop } from './misc';
import { arena, daily, raid, tower } from './modes';
import { detail, fusion, mons } from './monsters';
import { summon } from './summon';
export const SCREENS: Record<string, (a: App, p: Params) => HTMLElement> = { lobby, starter, adventure, mons, detail, fusion, gear, summon, tower, arena, raid, daily, quests, dex, friends, shop, settings, help };
