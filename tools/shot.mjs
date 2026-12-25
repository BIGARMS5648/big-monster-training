import { createRequire } from 'node:module';
const { chromium } = createRequire('/tmp/x.js')('playwright');
const [, , url, out, w = '1400', h = '900', wait = 'done'] = process.argv;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +w, height: +h } }); p.on('console', (m) => ['error', 'warning'].includes(m.type()) && console.log(m.type(), m.text().slice(0, 300))); p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 400)));
let bad = null; p.on('pageerror', () => (bad = 1)); p.on('response', (r) => r.status() >= 500 && (bad = 1));
await p.goto(url); for (let i = 0; i < 150 && !bad && (await p.title()) !== wait; i++) await p.waitForTimeout(200);
if (bad || (await p.title()) !== wait) { console.log('FAILED'); await b.close(); process.exit(1); } console.log('ms', await p.evaluate(() => window.done)); await p.screenshot({ path: out }); await b.close();
