// Actual picker/installer UI with synthetic API responses. No model downloads.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { readFileSync, mkdirSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const bundle = await build({ stdin: { contents: `import React from 'react';import{createRoot}from'react-dom/client';import{ModelPicker}from'./src/components/ModelPicker.tsx';import{ModelSubmenuSurface}from'./src/components/ModelSubmenuSurface.tsx';function Fixture(){const[id,setId]=React.useState('flux');window.selected=id;return <ModelPicker selectedModelId={id} onSelectModel={setId} onSelectViewMode={id=>window.selectedView=id}/>};const mode=new URLSearchParams(location.search).get('submenu');createRoot(document.getElementById('root')).render(mode?<ModelSubmenuSurface initialMenuType={mode}/>:<Fixture/>);`, resolveDir: resolve('genie3d-app'), loader: 'tsx' }, bundle: true, write: false, format: 'esm', jsx: 'automatic', platform: 'browser', define: { 'process.env.NODE_ENV': '"production"', 'import.meta.env': '{}' }, plugins: [{name:'fixture-events',setup(build){build.onResolve({filter:/^@tauri-apps\/api\/event$/},()=>({path:'events',namespace:'fixture'}));build.onLoad({filter:/.*/,namespace:'fixture'},()=>({contents:'export async function listen(){return ()=>{}};export async function emit(){};',loader:'js'}));}}] });
const css = readFileSync('genie3d-app/src/styles/globals.css', 'utf8').replace(/@import[^\r\n]+/g, '');
const evidence = resolve('output/verification/popup-glass-20261026');
mkdirSync(evidence, {recursive:true});
const server = createServer((request, response) => {
  if (request.url === '/globals.css') { response.setHeader('Content-Type','text/css'); response.end(css); return; }
  response.setHeader('Content-Type', request.url === '/app.js' ? 'text/javascript' : 'text/html');
  response.end(request.url === '/app.js' ? bundle.outputFiles[0].text : '<html><head><link rel="stylesheet" href="/globals.css"></head><body style="color:white;padding:200px"><div style="position:fixed;inset:0;z-index:-1;background:repeating-linear-gradient(90deg,#172138 0px,#172138 1px,#07070e 1px,#07070e 48px)"></div><div id="root" style="overflow:visible;height:auto;width:auto"></div><script type="module" src="/app.js"></script></body></html>');
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const page = await browser.newPage();
  let state = 'idle', installed = false, posts = 0, reads = 0, fail = true;
  const model = (id, name, available, isInstalled) => ({ id, name, adapter_available: available, runtime_reason: available ? null : 'Runtime adapter is not implemented for this model.', is_installed: isInstalled, status: available ? 'Comfortable' : 'Unsupported', manifest: { capabilities: {} } });
  await page.route('http://127.0.0.1:8765/**', async route => {
    const url = route.request().url();
    if (url.includes('/preflight')) return route.fulfill({ json: { models: [model('flux', 'FLUX fixture', true, true), model('candidate', 'Candidate fixture', true, installed), model('mage', 'Mage fixture', false, false)], total_vram_mb: 8192 } });
    if (route.request().method() === 'POST') { posts++; state = 'downloading'; reads = 0; }
    else if (state === 'downloading' && ++reads > 1) { state = fail ? 'failed' : 'complete'; installed = !fail; }
    return route.fulfill({ json: { state, message: state === 'complete' ? 'Files installed and verified.' : state === 'failed' ? 'Fixture failed; Retry resumes the download.' : state === 'downloading' ? 'Downloading model files.' : '' } });
  });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  const picker = page.getByRole('button', { name: /FLUX fixture/ });
  async function checkGlass() {
    const style = await page.locator('.popup-glass-surface').last().evaluate(element => {
      const computed = getComputedStyle(element);
      return {background:computed.backgroundImage,filter:computed.backdropFilter,border:computed.borderTopColor,shadow:computed.boxShadow};
    });
    assert.match(style.background,/linear-gradient.*0\.78.*0\.72/);
    assert.equal(style.filter,'blur(24px) saturate(1.4)');
    assert.equal(style.border,'rgba(210, 225, 255, 0.2)');
    assert.notEqual(style.shadow,'none');
    return style;
  }
  await picker.click();
  const standard = await checkGlass();
  await page.screenshot({path:resolve(evidence,'model-menu.png')});
  await page.getByRole('button', { name: 'Install Mage fixture', exact: true }).click();
  await page.getByRole('dialog').waitFor();
  assert.deepEqual(await checkGlass(), standard);
  assert.equal(await page.getByRole('dialog').evaluate(element=>getComputedStyle(element.parentElement).backdropFilter),'none');
  await page.screenshot({path:resolve(evidence,'model-installer.png')});
  assert.match(await page.getByRole('dialog').innerText(), /not supported by this version/);
  assert.equal(await page.getByRole('button', { name: 'Download and install', exact: true }).count(), 0);
  assert.equal(posts, 0);
  await page.keyboard.press('Escape');
  await picker.click();
  await page.getByRole('button', { name: 'Manage models' }).click();
  await page.getByRole('combobox').selectOption('candidate');
  await page.getByRole('button', { name: 'Download and install', exact: true }).click();
  await page.getByRole('progressbar').waitFor();
  await page.getByRole('button', { name: 'Retry download', exact: true }).waitFor({ timeout: 12000 });
  fail = false;
  await page.getByRole('button', { name: 'Retry download', exact: true }).click();
  await page.getByText('Files installed and verified.', { exact: true }).waitFor({ timeout: 12000 });
  assert.equal(posts, 2);
  assert.equal(await page.evaluate(() => window.selected), 'flux');
  await page.getByRole('button', { name: 'Close model installation' }).click();
  await picker.click();
  assert.equal(await page.getByRole('button', { name: 'Install Candidate fixture', exact: true }).count(), 0);
  await page.getByText('Candidate fixture', { exact: true }).click();
  assert.equal(await page.evaluate(() => window.selected), 'candidate');
  await page.getByRole('button', { name: /Candidate fixture/ }).click();
  const instructions = page.getByRole('menuitem', { name: 'Instructions', exact: true });
  await instructions.hover();
  const viewTrigger = page.getByRole('menuitem', { name: 'View', exact: true });
  await viewTrigger.hover();
  const viewMenu = page.getByRole('menu', { name: 'View', exact: true });
  await viewMenu.waitFor();
  assert.equal(await viewMenu.evaluate(element=>element.parentElement===document.body),true);
  assert.deepEqual(await checkGlass(),standard);
  // A bright line crosses both panels, proving that underlying pixels are frosted.
  await page.evaluate(()=>{
    const panel=document.querySelector('[data-model-submenu="instructions"]');
    const box=panel.getBoundingClientRect();
    const line=document.createElement('div');line.id='border-fixture';
    Object.assign(line.style,{position:'fixed',left:'0',right:'0',top:(box.top+box.height/2)+'px',height:'2px',background:'#ad9bff',zIndex:'0',pointerEvents:'none'});
    document.body.insertBefore(line,document.body.firstChild);
  });
  await page.screenshot({path:resolve(evidence,'submenu-border.png')});
  await page.getByRole('menuitemradio',{name:'Side Profile',exact:true}).click();
  assert.equal(await page.evaluate(()=>window.selectedView),'side');
  assert.equal(await page.locator('[data-model-submenu]').count(),0);
  await page.getByRole('button', { name: /Candidate fixture/ }).click();
  await instructions.hover();await viewTrigger.click();
  await page.getByRole('menuitemradio',{name:'Side Profile',exact:true}).focus();
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('[data-model-submenu="view"]').count(),0);
  assert.equal(await page.locator('[data-model-submenu="instructions"]').count(),1);
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('[data-model-submenu]').count(),0);
  await page.keyboard.press('Escape');
  // At the right/bottom edge the panels flip and remain inside the viewport.
  await page.setViewportSize({width:540,height:420});
  await page.evaluate(()=>{document.getElementById('root').style.cssText='position:fixed;right:8px;bottom:60px;overflow:visible;height:auto;width:auto';});
  await page.getByRole('button', { name: /Candidate fixture/ }).click();
  await instructions.hover();await viewTrigger.hover();
  await viewMenu.waitFor();
  for(const panel of await page.locator('[data-model-submenu]').all()){
    const rect=await panel.boundingBox();assert.ok(rect.x>=0&&rect.y>=0&&rect.x+rect.width<=540&&rect.y+rect.height<=420);
  }
  await page.mouse.click(10,10);
  assert.equal(await page.locator('[data-model-submenu]').count(),0);
  for (const submenu of ['instructions','view']) {
    await page.goto(`http://127.0.0.1:${server.address().port}/?submenu=${submenu}`);
    assert.deepEqual(await checkGlass(), standard);
  }
  assert.deepEqual(errors, []);
  console.log('PASS: actual picker arrow/gear, unsupported model, progress, failure/retry, verified refresh, selection/Escape; menu/installer/Instructions/View share exact computed glass styles; backdrop stays sharp. No real downloads. Screenshots: '+evidence);
} finally {
  await browser?.close();
  await new Promise(done => server.close(done));
}
