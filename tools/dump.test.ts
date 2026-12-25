/// <reference types="node" />
import { test } from 'vitest';
import { writeFileSync } from 'node:fs';
import { MONSTERS } from '../src/data/monsters';
test('dump', () => { writeFileSync('art/looks.json', JSON.stringify(Object.fromEntries(MONSTERS.map((m) => [m.id, { star: m.star, el: m.el, role: m.role, name: m.name, boss: m.boss, sk: m.skills.map((s) => s.k), ...m.look }])), null, 0)); });
import { THEMES } from '../src/art/themes';
test('themes', () => { writeFileSync('art/themes.json', JSON.stringify(Object.fromEntries(Object.entries(THEMES).map(([k, t]) => [k, t.tiles])), null, 0)); });
