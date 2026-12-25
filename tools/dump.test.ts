import { test } from 'vitest';
import { writeFileSync } from 'node:fs';
import { MONSTERS } from '../src/data/monsters';
test('dump', () => { writeFileSync('art/looks.json', JSON.stringify(Object.fromEntries(MONSTERS.map((m) => [m.id, { star: m.star, el: m.el, role: m.role, name: m.name, boss: m.boss, ...m.look }])), null, 0)); });
