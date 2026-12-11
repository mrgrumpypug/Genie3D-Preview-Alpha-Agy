import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';

const require = createRequire(process.env.GENIE_PLAYWRIGHT_PACKAGE ?? import.meta.url);
const { chromium } = require('playwright');
const output = resolve(process.argv[2] ?? 'output/verification/mac-remote');
mkdirSync(output, { recursive: true });

process.env.VITE_GENIE_MAC_REMOTE = '1';
const glb = Buffer.from([0x67, 0x6c, 0x54, 0x46, 2, 0, 0, 0, 12, 0, 0, 0]);
const receipt = { id: 'asset-1', size: glb.length, name: 'fixture.glb', sha256: createHash('sha256').update(glb).digest('hex') };
const client = `
export const MAX_IMAGE = 32 * 1024 * 1024;
export const closePeerSession = () => {};
export const fromBase64 = input => Uint8Array.from(atob(input), value => value.charCodeAt(0));
let online = true, stage = 'Input', uploads = [];
window.setMockHostOnline = value => { online = value; };
export async function requestPeerPairing(code, name, challenge) {
  if (code !== 'ABCD-EFGH') throw new Error('Invalid code');
  challenge('123456');
  await new Promise(resolve => { window.approveMac = resolve; });
  return { service: 'peer://genie3d-v1', deviceId: 'fixture', identity: { privateKey: {} }, desktopPublicKey: 'fixture-key' };
}
export async function uploadRemote(device, photo, progress, options) {
  if (!options.transferId) throw new Error('Missing receipt identity');
  uploads.push({ id: options.transferId, name: photo.name, selected: true });
  progress(100);
}
export async function remoteCommand(device, command) {
  if (!online) throw new TypeError('Fixture offline');
  if (command.action === 'generate') stage = 'Generation';
  if (command.type === 'workspace_get' && stage === 'Generation') stage = 'Result';
  if (command.type === 'workspace_download') return { asset: { offset: 0, total: ${glb.length}, bytes: '${glb.toString('base64')}' } };
  return { workspace: {
    protocol: 1, project: 'Mac photo project', revision: 'r1', stage, inputs: uploads,
    busy: stage === 'Generation', actions: stage === 'Input'
      ? [{ id: 'generate', enabled: Boolean(uploads.length) }]
      : stage === 'Result' ? [{ id: 'prepare_download', enabled: true }] : [],
    ...(command.action === 'prepare_download' ? { download: ${JSON.stringify(receipt)} } : {}),
  } };
}`;

const server = await createServer({
  configFile: false, root: resolve('genie3d-app'), cacheDir: join(output, 'vite-cache-mac'), logLevel: 'error',
  server: { host: '127.0.0.1', port: 0, watch: null },
  plugins: [{
    name: 'mac-remote-transport-fixture',
    enforce: 'pre',
    resolveId(id, importer) {
      if (id === './remoteClient' && /(?:MacRemoteWorkspace\.tsx|remoteWorkspaceFiles\.ts)$/.test(importer || '')) {
        return '\0mac-remote-test-peer';
      }
    },
    load(id) { if (id === '\0mac-remote-test-peer') return client; },
  }],
});

const errors = [];
let browser;
try {
  await server.listen();
  browser = await chromium.launch({ channel: 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1100, height: 760 }, acceptDownloads: true });
  page.on('pageerror', error => errors.push(error.message));
  await page.route('https://fonts.googleapis.com/**', route => route.abort());
  await page.route('https://fonts.gstatic.com/**', route => route.abort());
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`, { waitUntil: 'domcontentloaded' });
  const fonts = await page.evaluate(async () => (await document.fonts.load('650 21px Inter', 'Connect to Genie 3D'))
    .map(font => ({ family: font.family, status: font.status })));
  assert.deepEqual(fonts, [{ family: 'Inter', status: 'loaded' }]);
  await page.getByLabel('Pairing code').fill('ABCD-EFGH');
  await page.getByRole('button', { name: 'Connect', exact: true }).click();
  await page.getByText('123456', { exact: true }).waitFor();
  await page.screenshot({ path: join(output, 'mac-pairing.png') });
  await page.evaluate(() => window.approveMac());
  await page.getByText('Windows host online', { exact: true }).waitFor();
  await page.locator('input[type=file]').setInputFiles({ name: 'fixture.png', mimeType: 'image/png', buffer: Buffer.from([1, 2, 3]) });
  await page.getByRole('button', { name: 'Send photos', exact: true }).click();
  await page.getByText('On host', { exact: true }).waitFor();
  await page.getByRole('button', { name: 'Generate 3D', exact: true }).click();
  const save = page.getByRole('button', { name: 'Download GLB', exact: true });
  await save.waitFor();
  await page.screenshot({ path: join(output, 'mac-workspace.png') });
  const downloadEvent = page.waitForEvent('download');
  await save.click();
  const download = await downloadEvent;
  assert.equal(download.suggestedFilename(), receipt.name);
  assert.deepEqual(readFileSync(await download.path()), glb);
  await page.evaluate(() => window.setMockHostOnline(false));
  await page.getByText('Waiting for the Windows host').waitFor();
  assert.equal(await save.count(), 0);
  assert.deepEqual(errors, []);
  const report = { scope: 'Mac UI and download integrity with a simulated paired host', passed: ['pairing approval', 'photo upload and receipt', 'generation and result', 'verified GLB download', 'lost host'] };
  writeFileSync(join(output, 'mac-remote-report.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report));
} finally {
  await browser?.close();
  await server.close();
}
