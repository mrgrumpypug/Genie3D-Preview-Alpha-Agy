// Actual DropZone -> live planner API -> local CPU model -> editable prompt rows.
// Does not start reference images, meshes, create projects or submit a batch.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2] || 'output/verification/auto-prompt-live-20261121');
mkdirSync(output, { recursive: true });
const root = resolve('genie3d-app'), id = join(root, 'src', '__auto_live_fixture.tsx').replaceAll('\\', '/');
const fixture = `import React from 'react';import{createRoot}from'react-dom/client';import{DropZone}from'./components/DropZone';import'./styles/globals.css';window.received=[];createRoot(document.getElementById('root')).render(<main style={{position:'fixed',inset:0,padding:16,display:'grid',placeItems:'center',background:'#080a12'}}><div style={{width:'100%',maxWidth:740}}><DropZone batchSelected onImageDropped={()=>{}} onMultipleImages={()=>{}} onCustomBatchPromptsSubmit={prompts=>window.received.push(prompts)}/></div></main>);`;
const server = await createServer({ configFile: false, root, logLevel: 'error', server: { host: '127.0.0.1', port: 0, watch: { ignored: ['**/src-tauri/**'] } }, plugins: [{
  name: 'auto-live-fixture', resolveId(path) { if (path === '/__auto_live_fixture.tsx') return id; }, load(path) { if (path === id) return fixture; },
  configureServer(instance) { instance.middlewares.use((req, res, next) => { if (req.url !== '/') return next(); res.setHeader('Content-Type', 'text/html'); res.end('<body style="margin:0"><div id="root"></div><script type="module" src="/__auto_live_fixture.tsx"></script></body>'); }); },
}] });
await server.listen();
const report = { checks: [], errors: [], plan: null, prompts: [] }; let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1100, height: 900 } });
  page.setDefaultTimeout(180000);
  page.on('pageerror', error => report.errors.push(error.message));
  await page.route('https://fonts.googleapis.com/**', route => route.abort());
  await page.route('http://127.0.0.1:8765/**', route => {
    const path = new URL(route.request().url()).pathname;
    if (path.startsWith('/batches/prompt-planner/')) return route.continue();
    return route.fulfill({ json: path === '/models/preflight' ? { models: [] } : { items: [] } });
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`);
  const idea = '16 individual modular assets for a medieval village';
  await page.locator('textarea').fill(idea); await page.locator('textarea').press('Enter');
  const planned = page.waitForResponse(response => response.url().endsWith('/batches/prompt-planner/plan'));
  const started = Date.now();
  await page.getByRole('menuitemradio', { name: /^Auto\b/ }).click();
  const response = await planned;
  assert.equal(response.status(), 200); report.plan = await response.json(); report.seconds = (Date.now() - started) / 1000;
  assert.equal(report.plan.scope, 'collection');
  const editor = page.getByRole('dialog', { name: 'Customize each prompt', exact: true });
  await editor.getByRole('button', { name: 'Edit prompt 16', exact: true }).waitFor({ state: 'attached' });
  report.prompts = await editor.locator('.batch-prompt-text').allTextContents();
  assert.equal(report.prompts.length, 16); assert.equal(new Set(report.prompts).size, 16);
  assert.ok(report.prompts.every(prompt => prompt.startsWith('One individual asset belonging to:')));
  assert.deepEqual(await page.evaluate(() => window.received), []);
  await page.screenshot({ path: join(output, 'live-auto-prompts.png') });
  await editor.getByRole('button', { name: /^Variations/ }).click();
  assert.equal(await editor.getByRole('combobox').count(), report.plan.dimensions.length);
  await page.screenshot({ path: join(output, 'live-auto-modules.png') });
  await editor.getByRole('button', { name: /^Variations/ }).click();
  await editor.getByRole('button', { name: 'Proceed to batch review', exact: true }).click();
  assert.deepEqual(await page.evaluate(() => window.received), [report.prompts]);
  assert.deepEqual(report.errors, []);
  report.checks.push('live local-model API returns a collection plan', 'exact16unique asset prompts populate the actual editor', 'module menu uses actual subject-derived dimensions', 'Proceed preserves final prompts without starting generation');
  report.status = 'passed';
} finally { writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2)); await browser?.close(); await server.close(); }
console.log(JSON.stringify({ status: report.status, checks: report.checks, seconds: report.seconds, errors: report.errors }));
