// Synthetic browser qualification only. Public discovery, actual WebRTC and real PWA UI;
// no user images, desktop trust or reconstruction API. Requires Playwright outside the repo.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync } from 'node:fs';
import { resolve, dirname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
if (!process.env.GENIE_BROWSER_MODULES) throw new Error('Set GENIE_BROWSER_MODULES to the available Playwright node_modules directory.');
const { chromium } = createRequire(resolve(process.env.GENIE_BROWSER_MODULES, '../package.json'))('playwright');
const script = `import {PeerDesktop} from './genie3d-app/src/features/phone/peerDesktop.ts';
window.fixture={requests:[],chunks:0,received:0};
class Receiver extends PeerDesktop { async command(device,command) {
 if(command.type==='chunk'){window.fixture.chunks++;await new Promise(r=>setTimeout(r,75))}
 return super.command(device,command);
} }
window.fixture.ready=(async()=>{
 const d=new Receiver(await PeerDesktop.register(),async()=>{},async()=>{window.fixture.received++},items=>window.fixture.requests=items,()=>{});
 window.fixture.desktop=d;d.start();return await d.code();
})();`;
const bundle = await build({ stdin: { contents: script, resolveDir: root, loader: 'ts' }, bundle: true, write: false, format: 'esm', platform: 'browser' });
const dist = resolve(root, 'Genie3D-Companion/apps/pwa/dist');
const server = createServer((request, response) => {
  const pathname = new URL(request.url, 'http://localhost').pathname;
  if (pathname === '/fixture') { response.setHeader('Content-Type', 'text/html'); response.end('<script type="module" src="/fixture.js"></script>'); return; }
  if (pathname === '/fixture.js') { response.setHeader('Content-Type', 'text/javascript'); response.end(bundle.outputFiles[0].text); return; }
  const file = resolve(dist, pathname === '/' ? 'index.html' : '.' + pathname);
  if (!file.startsWith(dist + sep) || !existsSync(file) || !statSync(file).isFile()) { response.writeHead(404); response.end(); return; }
  response.setHeader('Content-Type', file.endsWith('.js') ? 'text/javascript' : file.endsWith('.css') ? 'text/css' : file.endsWith('.html') ? 'text/html' : 'application/octet-stream');
  response.end(readFileSync(file));
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = 'http://127.0.0.1:' + server.address().port;
let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const desktopContext = await browser.newContext();
  const phoneContext = await browser.newContext({ viewport: { width: 393, height: 852 } });
  const desktop = await desktopContext.newPage(), phone = await phoneContext.newPage();
  await desktop.goto(base + '/fixture');
  await desktop.waitForFunction(() => window.fixture?.ready);
  const invite = await desktop.evaluate(() => window.fixture.ready);
  await phone.goto(base + '/#code=' + invite.code);
  await desktop.waitForFunction(() => window.fixture.requests.length > 0, null, { timeout: 25000 });
  const number = await desktop.evaluate(() => window.fixture.requests[0].number);
  await phone.waitForFunction(n => document.querySelector('dialog')?.textContent.includes(n), number);
  await desktop.evaluate(() => window.fixture.desktop.decide(window.fixture.requests[0], true));
  await phone.waitForFunction(() => document.querySelector('#status-text')?.textContent.startsWith('Connected'), null, { timeout: 60000 });
  console.log('Actual PWA connected:', await phone.locator('#status-text').innerText());
  const data = await phone.evaluate(async () => {
    const canvas = document.createElement('canvas'); canvas.width = canvas.height = 640;
    const ctx = canvas.getContext('2d'), data = ctx.createImageData(640,640);
    for (let i = 0; i < data.data.length; i += 65536) crypto.getRandomValues(data.data.subarray(i, Math.min(i + 65536, data.data.length)));
    ctx.putImageData(data,0,0);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
    return Array.from(new Uint8Array(await blob.arrayBuffer()));
  });
  const buffer = Buffer.from(data);
  await phone.locator('[data-tab="transfers"]').click();
  await phone.locator('#file-input').setInputFiles([1,2,3].map(i => ({ name: `photo-${i}.png`, mimeType: 'image/png', buffer })));
  await phone.getByRole('button', { name: 'Pause photo-1.png', exact: true }).click();
  await phone.waitForTimeout(250);
  const before = await desktop.evaluate(() => window.fixture.chunks);
  await phone.waitForTimeout(350);
  if (before !== await desktop.evaluate(() => window.fixture.chunks)) throw new Error('Chunks continued while paused.');
  console.log('Pause: no new chunks');
  mkdirSync(resolve(root, 'output/verification'), { recursive: true });
  await phone.locator('#queue-list').evaluate(list => { list.scrollTop = 0; });
  await phone.screenshot({ path: resolve(root, 'output/verification/companion-transfer-controls-20261025.png'), fullPage: true });
  await phone.getByRole('button', { name: 'Resume photo-1.png', exact: true }).click();
  await phone.waitForTimeout(250);
  if (await desktop.evaluate(() => window.fixture.chunks) <= before) throw new Error('Resume did not continue chunks.');
  console.log('Resume: chunks continued');
  await phone.getByRole('button', { name: 'Cancel photo-1.png', exact: true }).click();
  await phone.getByRole('button', { name: 'Cancel all transfers', exact: true }).click();
  await phone.waitForFunction(() => Array.from(document.querySelectorAll('#queue-list .queue-status')).every(x => x.textContent === 'Cancelled'));
  await phone.waitForTimeout(500);
  if (await desktop.evaluate(() => window.fixture.received) !== 0) throw new Error('Cancelled image was delivered.');
  const tiny = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jG6kAAAAASUVORK5CYII=', 'base64');
  await phone.locator('#file-input').setInputFiles({ name: 'completed.png', mimeType: 'image/png', buffer: tiny });
  await phone.waitForFunction(() => Array.from(document.querySelectorAll('#queue-list .queue-status')).some(x => x.textContent.includes('Sent to computer')));
  await phone.locator('#file-input').setInputFiles([5,6].map(i => ({ name: `photo-${i}.png`, mimeType: 'image/png', buffer })));
  await phone.getByRole('button', { name: 'Cancel all transfers', exact: true }).click();
  await phone.waitForFunction(() => Array.from(document.querySelectorAll('#queue-list .queue-status')).filter(x => x.textContent === 'Cancelled').length === 5);
  if (await phone.locator('#queue-list .queue-status').filter({ hasText: 'Sent to computer' }).count() !== 1 || await desktop.evaluate(() => window.fixture.received) !== 1) throw new Error('Cancel all changed a completed receipt.');
  console.log('Cancel all preserves the completed photo and its receipt');
  console.log('PASS: per-file pause/resume/cancel, Cancel all, zero canceled photo intake; separate browser contexts, real public discovery/WebRTC.');
  await desktop.evaluate(() => window.fixture.desktop.stop());
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
