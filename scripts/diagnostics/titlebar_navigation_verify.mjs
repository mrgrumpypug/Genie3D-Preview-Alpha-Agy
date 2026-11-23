// Isolated actual title bar, synthetic stages, no app restart or user files.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const fixture = `
import React from 'react';import{createRoot}from'react-dom/client';
import{TitleBar}from'./src/components/TitleBar/TitleBar';
import{DocumentDock,DocumentNavigationControls}from'./src/features/documents/DocumentDock';
import{useDocumentDock}from'./src/features/documents/store';
import{useProjectStages,useStageNavigation}from'./src/features/navigation/store';import{useDevStore}from'./src/store/useDevStore';import './src/styles/globals.css';
import './src/components/Shell/WorkspaceShell.css';
window.fixture={dev:useDevStore,stage:useStageNavigation,dock:useDocumentDock,restored:[]};
function Fixture(){const[stage,setStage]=React.useState('image');window.fixture.setStage=setStage;useProjectStages({kind:'single',current:stage,preparation:true,result:true,review:false,queue:false},async target=>{window.fixture.restored.push(target);setStage(target)});
return <><TitleBar navigationOpen onStartNew={()=>{}} onToggleNavigation={()=>{}}/><main style={{position:'relative',height:400}}><DocumentDock/><DocumentNavigationControls/></main></>}
createRoot(document.getElementById('root')).render(<Fixture/>);`;
const bundle = await build({ stdin: { contents: fixture, resolveDir: resolve('genie3d-app'), loader: 'tsx' }, bundle: true, write: false, outdir: 'out', format: 'esm', jsx: 'automatic', platform: 'browser', define: { 'process.env.NODE_ENV': '"production"', 'import.meta.env': '{}' } });
const js = bundle.outputFiles.find(file => file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file => file.path.endsWith('.css')).text;
const server = createServer((request, response) => {
  response.setHeader('Content-Type', request.url === '/app.js' ? 'text/javascript' : request.url === '/style.css' ? 'text/css' : 'text/html');
  response.end(request.url === '/app.js' ? js : request.url === '/style.css' ? css : '<html><head><link rel="stylesheet" href="/style.css"></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>');
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
const evidence = resolve(process.argv[2] || 'output/verification/titlebar-stage-placement-20261108'); mkdirSync(evidence, { recursive: true });
let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  await page.route('http://127.0.0.1:8765/**', route => route.fulfill({ json: { items: [], projects: [], count: 0 } }));
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  const back = page.getByRole('button', { name: 'Navigation back', exact: true });
  const forward = page.getByRole('button', { name: 'Navigation forward', exact: true });
  await page.getByRole('button', { name: 'Close project hub (Ctrl+B)', exact: true }).waitFor();
  assert.equal(await back.count(), 1);
  await page.evaluate(() => window.fixture.dev.setState({ experimentalDocumentDock: true }));
  assert.equal(await back.count(), 1);
  assert.equal(await page.locator('.document-dock-titlebar-toggle').count(),0);
  await page.evaluate(()=>window.fixture.dock.getState().open({id:'preview',type:'image',label:'Preview',source:{provider:'fixture',key:'preview'}}));
  const dockToggle=page.getByRole('button',{name:'Hide document dock, keep tabs open',exact:true});
  await dockToggle.waitFor();
  const toggleBox=await dockToggle.boundingBox(),minimizeBox=await page.locator('.window-control[title="Minimize"]').boundingBox();
  assert.equal(Math.round(toggleBox.width),28); assert.equal(Math.round(toggleBox.x+toggleBox.width+4),Math.round(minimizeBox.x));
  const styleOf=node=>{const s=getComputedStyle(node);return {width:s.width,height:s.height,borderRadius:s.borderRadius,background:s.backgroundColor,color:s.color,border:s.borderColor,transition:s.transition,shadow:s.boxShadow};};
  const hubToggle=page.locator('.titlebar-underlay-toggle').first();
  assert.deepEqual(await dockToggle.evaluate(styleOf),await hubToggle.evaluate(styleOf));
  assert.equal(await dockToggle.locator('svg').getAttribute('width'),'17');
  assert.equal(await dockToggle.getAttribute('aria-expanded'),'true');
  assert.equal(await dockToggle.evaluate(node=>node.parentElement.children[1].getAttribute('title')),'Minimize');
  await dockToggle.click(); assert.equal(await page.evaluate(()=>window.fixture.dock.getState().visible),false);
  assert.equal(await page.getByRole('button',{name:'Show document dock',exact:true}).getAttribute('aria-expanded'),'false');
  assert.equal(await page.evaluate(()=>window.fixture.dock.getState().tabs.length),1);
  await page.getByRole('button',{name:'Show document dock',exact:true}).focus(); await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(()=>window.fixture.dock.getState().visible),true);
  await page.evaluate(()=>window.fixture.dev.setState({experimentalDocumentDock:false}));
  assert.equal(await page.locator('.document-dock-titlebar-toggle').count(),0);
  await page.evaluate(()=>window.fixture.dev.setState({experimentalDocumentDock:true}));

  await page.evaluate(() => {
    window.fixture.setStage('image');
  });
  await back.waitFor();
  assert.equal(await back.count(), 1); assert.equal(await forward.count(), 1);
  assert.equal(await back.isEnabled(), true); assert.equal(await forward.isEnabled(), true);
  const geometry = await page.evaluate(() => {
    const hub = document.querySelector('.titlebar-underlay-toggle').getBoundingClientRect();
    const nav = document.querySelector('.titlebar-history').getBoundingClientRect();
    const file = document.querySelector('.titlebar-menu-item').getBoundingClientRect();
    const button = document.querySelector('.titlebar-history button');
    const style = getComputedStyle(button);
    return { hubRight:hub.right,navLeft:nav.left,navRight:nav.right,fileLeft:file.left,navTop:nav.top,iconWidth:button.querySelector('svg').getBoundingClientRect().width,buttonWidth:button.getBoundingClientRect().width,border:style.borderTopWidth,background:style.backgroundColor,cornerArrows:document.querySelectorAll('.document-navigation [aria-label^="Navigation "]').length };
  });
  assert.ok(geometry.hubRight <= geometry.navLeft && geometry.navRight <= geometry.fileLeft);
  assert.ok(geometry.navTop < 32); assert.equal(geometry.iconWidth, 14); assert.equal(geometry.buttonWidth, 26);
  assert.equal(geometry.border, '0px'); assert.equal(geometry.background, 'rgba(0, 0, 0, 0)'); assert.equal(geometry.cornerArrows, 0);
  await page.screenshot({ path: resolve(evidence, 'desktop.png') });
  await back.click(); assert.equal(await back.isDisabled(), true);
  assert.deepEqual(await page.evaluate(() => window.fixture.restored), ['composer']);
  await forward.click();
  await page.keyboard.press('Alt+ArrowRight'); assert.equal(await forward.isDisabled(), true);
  await page.keyboard.press('Alt+ArrowLeft');
  assert.deepEqual(await page.evaluate(() => window.fixture.restored), ['composer','image','model','image']);
  await page.evaluate(() => window.fixture.stage.setState({busy:true}));
  assert.equal(await back.isDisabled(), true); assert.equal(await forward.isDisabled(), true);
  await page.evaluate(() => window.fixture.stage.setState({busy:false}));
  await page.setViewportSize({width:540,height:460});
  assert.ok((await forward.boundingBox()).x < 100);
  await page.getByText('File', {exact:true}).click(); await page.getByText('Open Project…', {exact:true}).waitFor();
  await page.keyboard.press('Escape');
  await page.evaluate(() => localStorage.setItem('genie3d:document_preferences:v1', JSON.stringify({history:false})));
  assert.equal(await back.count(), 1); assert.equal(await forward.count(), 1);
  assert.deepEqual(errors, []);
  writeFileSync(resolve(evidence,'report.json'), JSON.stringify({pass:true,geometry,errors,checks:['standard stage arrows independent of dock flag','titlebar position','small unboxed SVGs','no duplicate corner arrows','click and keyboard stages','disabled endpoints and busy state','narrow File menu','old off preference ignored']},null,2));
  console.log(JSON.stringify({pass:true,evidence,geometry,errors}));
} finally { await browser?.close(); await new Promise(done => server.close(done)); }
