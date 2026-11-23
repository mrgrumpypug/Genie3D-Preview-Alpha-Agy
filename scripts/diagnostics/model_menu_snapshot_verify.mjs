// Actual popup roots with an isolated IPC bridge. Does not certify native input/material.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const app = resolve('genie3d-app');
const out = resolve(process.argv[2] || 'output/verification/native-menu-integration-20261120/snapshot-regression');
mkdirSync(out, { recursive: true });
const snapshot = {
  models: ['a', 'b'].map(id => ({ id, name: 'Model ' + id, status: 'Ready', tested_vram_mb: 4096, is_installed: true, adapter_available: true })),
  selectedModelId: 'a', totalVramGb: 8, intakeMode: 'single', viewMode: 'auto', instructionsOpen: false, viewOpen: false,
  options: [{ id: 'auto', label: 'Auto (3/4)' }, { id: 'front', label: 'Front' }],
};
const fixture = `import React from 'react';import{createRoot}from'react-dom/client';import{ModelSubmenuSurface}from'./src/components/ModelSubmenuSurface';
window.fixturePanel=location.pathname.slice(1);window.fixtureLabel='model-menu-session-a-'+window.fixturePanel+'-popup';
window.fixtureInitial={session:'session-a',panel:window.fixturePanel,revision:3,snapshot:${JSON.stringify(snapshot)},focus:true};
window.fixtureActions=[];window.fixtureReceipts=[];window.fixtureListeners=0;
window.fixtureRoot=createRoot(document.getElementById('root'));window.fixtureRoot.render(<React.StrictMode><ModelSubmenuSurface/></React.StrictMode>);`;
const bundle = await build({ stdin: { contents: fixture, resolveDir: app, loader: 'tsx' }, bundle: true, write: false, format: 'esm', jsx: 'automatic',
  define: { 'process.env.NODE_ENV': '"development"' }, plugins: [{ name: 'isolated-popup-bridge', setup(b) {
    b.onResolve({ filter: /^@tauri-apps\/api\/(core|event|window)$/ }, args => ({ path: args.path, namespace: 'bridge' }));
    b.onLoad({ filter: /.*/, namespace: 'bridge' }, ({ path }) => ({ loader: 'js', contents: path.endsWith('/core') ? `
      export const invoke=async(cmd,args)=>{
        if(cmd==='model_menu_ready'){window.fixtureReadyRequested=true;return location.search.includes('late')?new Promise(resolve=>window.fixtureRelease=resolve):window.fixtureInitial;}
        if(cmd==='model_menu_painted')window.fixtureReceipts.push(args);
        if(cmd==='model_menu_action')window.fixtureActions.push(args);
      };` : path.endsWith('/window') ? `export const getCurrentWindow=()=>({label:window.fixtureLabel});` : `
      export const listen=async(name,fn)=>{const handler=e=>fn({payload:e.detail});window.addEventListener(name,handler);window.fixtureListeners++;
        let live=true;return()=>{if(live){live=false;window.removeEventListener(name,handler);window.fixtureListeners--;}};};` }));
  } }] });
const server = createServer((req, res) => {
  res.setHeader('Content-Type', req.url === '/app.js' ? 'text/javascript' : 'text/html');
  res.end(req.url === '/app.js' ? bundle.outputFiles[0].text : '<div id="root"></div><script type="module" src="/app.js"></script>');
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
const browser = await chromium.launch({ headless: true, channel: 'msedge' });
const report = { checks: [], errors: [], scope: 'Actual popup components and IPC boundary; native Windows input remains separate' };
const names = { model: 'Model', instructions: 'Instructions', view: 'View' };
const pages = [];
const settle = page => page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
const send = (page, payload) => page.evaluate(detail => window.dispatchEvent(new CustomEvent('model-menu:snapshot', { detail })), payload);
try {
  for (const panel of Object.keys(names)) {
    const page = await browser.newPage(); pages.push({ panel, page });
    page.on('pageerror', error => report.errors.push(error.message));
    await page.goto(`http://127.0.0.1:${server.address().port}/${panel}`);
    await page.getByRole('menu', { name: names[panel], exact: true }).waitFor();
    await page.waitForFunction(() => window.fixtureListeners === 1);
  }
  report.checks.push('three simultaneous popup roots retain distinct panel identities and one listener each');
  for (const { panel, page } of pages) {
    for (const foreign of Object.keys(names).filter(name => name !== panel)) {
      await send(page, { session: 'session-a', panel: foreign, revision: 5, snapshot, focus: true });
    }
    await send(page, { session: 'old-session', panel, revision: 100, snapshot, focus: true });
    await settle(page);
    assert.equal(await page.locator('[data-model-submenu]').getAttribute('data-model-submenu'), panel);
    assert.equal(await page.evaluate(() => window.fixtureReceipts.some(receipt => receipt.revision === 5 || receipt.session !== 'session-a')), false);
  }
  report.checks.push('foreign panel and session broadcasts neither replace content nor acknowledge paint');
  for (const { panel, page } of pages) {
    const changed = { ...snapshot, viewOpen: true, selectedModelId: 'b', viewMode: 'front' };
    await send(page, { session: 'session-a', panel, revision: 6, snapshot: changed, focus: false });
    await page.waitForFunction(() => window.fixtureReceipts.some(receipt => receipt.revision === 6));
    await send(page, { session: 'session-a', panel, revision: 3, snapshot, focus: true });
    await send(page, { session: 'session-a', panel, revision: 6, snapshot, focus: true });
    await settle(page);
    if (panel === 'view') assert.equal(await page.getByRole('menuitemradio', { name: 'Front', exact: true }).getAttribute('aria-checked'), 'true');
    if (panel === 'instructions') assert.equal(await page.getByRole('menuitem', { name: 'View', exact: true }).getAttribute('aria-expanded'), 'true');
    if (panel === 'model') assert.equal(await page.getByRole('menuitemradio', { name: 'Model b', exact: true }).getAttribute('aria-checked'), 'true');
  }
  report.checks.push('current updates apply; duplicate and older revisions cannot revert any panel');
  for (const { panel, page } of pages) {
    const trigger = panel === 'model' ? page.getByRole('menuitem', { name: 'Instructions', exact: true })
      : panel === 'instructions' ? page.getByRole('menuitem', { name: 'View', exact: true }) : page.getByRole('menuitemradio', { name: 'Front', exact: true });
    await trigger.focus(); await page.keyboard.press(panel === 'view' ? 'Enter' : 'ArrowRight');
    await page.waitForFunction(() => window.fixtureActions.length === 1);
    const { session, action } = await page.evaluate(() => window.fixtureActions[0]);
    assert.equal(session, 'session-a'); assert.equal(action.panel, panel === 'model' ? 'instructions' : 'view');
    assert.equal(action.type, panel === 'view' ? 'view' : 'open');
    if (panel !== 'view') assert.equal(action.keyboard, true);
  }
  report.checks.push('keyboard opening and selection keep correct session/panel after cross-window updates');
  const late = await browser.newPage(); pages.push({ panel: 'instructions', page: late });
  late.on('pageerror', error => report.errors.push(error.message));
  await late.goto(`http://127.0.0.1:${server.address().port}/instructions?late`);
  await late.waitForFunction(() => window.fixtureReadyRequested && typeof window.fixtureRelease === 'function');
  await send(late, { session: 'session-a', panel: 'instructions', revision: 8, snapshot: { ...snapshot, viewOpen: true }, focus: false });
  await late.getByRole('menu', { name: 'Instructions', exact: true }).waitFor();
  await late.evaluate(() => window.fixtureRelease(window.fixtureInitial)); await settle(late);
  assert.equal(await late.getByRole('menuitem', { name: 'View', exact: true }).getAttribute('aria-expanded'), 'true');
  report.checks.push('late bootstrap cannot overwrite a newer received snapshot');
  for (const { page } of pages) {
    await page.evaluate(() => window.fixtureRoot.unmount());
    await page.waitForFunction(() => window.fixtureListeners === 0);
  }
  report.checks.push('all StrictMode popup roots dispose their snapshot listeners');
  assert.deepEqual(report.errors, []); report.status = 'PASS';
} catch (error) { report.status = 'FAIL'; report.failure = String(error.stack || error); process.exitCode = 1; }
finally { await browser.close(); server.close(); writeFileSync(resolve(out, 'report.json'), JSON.stringify(report, null, 2)); console.log(JSON.stringify(report, null, 2)); }
