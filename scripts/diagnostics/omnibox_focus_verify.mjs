// Isolated actual DropZone; synthetic API responses, no native app or model work.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2] || 'output/verification/tools-dismiss-flash-20261116');
mkdirSync(output, { recursive: true });
const baseline = process.argv.includes('--baseline');
const appRoot = resolve('genie3d-app');
const fixtureId = join(appRoot, 'src', '__omnibox_focus_fixture.tsx').replaceAll('\\', '/');
const fixture = `import React,{useState}from'react';import{createRoot}from'react-dom/client';import{DropZone}from'./components/DropZone';import'./styles/globals.css';
function Fixture(){const[tool,setTool]=useState(null);return <main style={{padding:'160px 40px',maxWidth:800}}><DropZone onImageDropped={()=>{}} onMultipleImages={()=>{}} batchSelected={tool==='batch'} cookieCutterSelected={tool==='cutter'} photogrammetrySelected={tool==='photo'} onSelectBatch={()=>setTool('batch')} onClearBatch={()=>setTool(null)} onSelectCookieCutter={()=>setTool('cutter')} onClearCookieCutter={()=>setTool(null)} onSelectPhotogrammetry={()=>setTool('photo')} onClearPhotogrammetry={()=>setTool(null)} onOpenCookieCutter={()=>{}}/></main>};createRoot(document.getElementById('root')).render(<Fixture/>);`;
const server = await createServer({ configFile: false, root: appRoot, logLevel: 'error', server: { host: '127.0.0.1', port: 0, watch: { ignored: ['**/src-tauri/**'] } }, plugins: [{
  name: 'omnibox-focus-fixture', resolveId(id) { if (id === '/__omnibox_focus_fixture.tsx') return fixtureId; }, load(id) { if (id === fixtureId) return fixture; },
  configureServer(instance) { instance.middlewares.use((req, res, next) => { if (req.url !== '/') return next(); res.setHeader('Content-Type', 'text/html'); res.end('<body style="margin:0;background:#07070e"><div id="root"></div><script type="module" src="/__omnibox_focus_fixture.tsx"></script></body>'); }); },
}] });
await server.listen();
const report = { baseline, checks: [], errors: [] };
let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1000, height: 640 } });
  page.on('pageerror', error => report.errors.push(error.message));
  await page.route('http://127.0.0.1:8765/**', route => {
    const path = new URL(route.request().url()).pathname;
    return route.fulfill({ json: path === '/models/preflight' ? { models: [] } : path === '/media' || path === '/projects' ? [] : {} });
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`);
  const trigger = () => page.getByRole('button', { name: 'Tools', exact: true });
  async function sampleNextClick(button) {
    await button.evaluate(node => {
      window.frameSamples = []; window.framesDone = false;
      document.addEventListener('click', () => {
        const start = performance.now();
        const sample = () => {
          const css = getComputedStyle(node);
          window.frameSamples.push({ ms: performance.now() - start, borderColor: css.borderTopColor, borderStyle: css.borderTopStyle, borderWidth: css.borderTopWidth, radius: css.borderTopLeftRadius, outline: css.outlineStyle, focusVisible: node.matches(':focus-visible') });
          if (performance.now() - start < 350) requestAnimationFrame(sample); else window.framesDone = true;
        };
        requestAnimationFrame(sample);
      }, { capture: true, once: true });
    });
  }
  for (const name of ['Batch processing', 'Cookie cutter', 'Advanced photogrammetry']) {
    await trigger().click();
    await page.getByRole('menuitemcheckbox', { name, exact: true }).click();
    const pill = page.getByRole('button', { name, exact: true });
    await sampleNextClick(pill);
    await page.getByRole('button', { name: `Clear ${name} selection`, exact: true }).click();
    await page.waitForFunction(() => window.framesDone);
    const frames = await page.evaluate(() => window.frameSamples);
    const visibleBorders = frames.filter(frame => frame.borderStyle !== 'none' && parseFloat(frame.borderWidth) > 0 && !['rgba(0, 0, 0, 0)', 'transparent'].includes(frame.borderColor));
    report.checks.push({ action: `clear ${name}`, frames, visibleBorders: visibleBorders.length });
    if (!baseline) assert.equal(visibleBorders.length, 0, `${name} clear must not animate a visible border`);
    assert.equal(await trigger().evaluate(node => node === document.activeElement), true, 'clear preserves focus on Tools');
    assert.equal(frames.some(frame => frame.focusVisible), false, 'pointer clear does not show keyboard focus');
  }
  await trigger().click();
  await sampleNextClick(trigger());
  await page.mouse.click(950, 600);
  await page.waitForFunction(() => window.framesDone);
  assert.equal(await page.getByRole('menu', { name: 'Tools', exact: true }).count(), 0);
  const outsideFrames = await page.evaluate(() => window.frameSamples);
  assert.ok(outsideFrames.every(frame => frame.outline === 'none'));
  if (!baseline) assert.ok(outsideFrames.every(frame => ['rgba(0, 0, 0, 0)', 'transparent'].includes(frame.borderColor)));
  report.checks.push({ action: 'outside dismissal', frames: outsideFrames });
  await trigger().click(); await page.keyboard.press('Escape');
  assert.equal(await page.getByRole('menu', { name: 'Tools', exact: true }).count(), 0);
  if (!baseline) {
    await trigger().focus(); await page.keyboard.press('Tab'); await page.keyboard.press('Shift+Tab');
    const focus = await trigger().evaluate(node => ({ visible: node.matches(':focus-visible'), outline: getComputedStyle(node).outlineStyle }));
    assert.equal(focus.visible, true); assert.equal(focus.outline, 'solid');
    await page.keyboard.press('Enter');
    await page.getByRole('menu', { name: 'Tools', exact: true }).waitFor();
    report.checks.push({ action: 'keyboard focus and menu activation', ...focus });
  }
  assert.deepEqual(report.errors, []);
  report.status = 'passed';
  await page.screenshot({ path: join(output, baseline ? 'baseline.png' : 'fixed.png') });
} finally {
  writeFileSync(join(output, baseline ? 'baseline.json' : 'report.json'), JSON.stringify(report, null, 2));
  await browser?.close(); await server.close();
}
console.log(JSON.stringify({ status: report.status, checks: report.checks.map(({ action, visibleBorders }) => ({ action, visibleBorders })) }));
