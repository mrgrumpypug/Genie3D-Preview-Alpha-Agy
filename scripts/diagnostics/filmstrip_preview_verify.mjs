// Actual filmstrip, document registry and stores; synthetic images only, no models/API writes.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const fixture = `
import React from 'react';import{createRoot}from'react-dom/client';
import{GenerationHistoryRail}from'./src/components/GenerationHistoryRail';
import{useProjectStore}from'./src/store/useProjectStore';import{useDevStore}from'./src/store/useDevStore';
import{useDocumentDock}from'./src/features/documents/store';
import './src/styles/globals.css';import './src/features/documents/documents.css';
const image='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect width="100" height="100" fill="#778899"/></svg>');
const concepts=['a','b'].map(id=>({id,url:image,blob:new Blob([id]),maskBlob:new Blob(['mask-'+id]),byteSize:1,timestamp:0}));
useProjectStore.setState({conceptIterations:concepts,activeConceptId:'a',meshVersions:[{id:'mesh',label:'Mesh',glbUrl:image,timestamp:0}]});
useDevStore.setState({experimentalDocumentDock:true});
window.fixture={dev:useDevStore,dock:useDocumentDock,project:useProjectStore,selected:[],regenerated:[],opens:[]};
const open=useDocumentDock.getState().open;useDocumentDock.setState({open:doc=>{window.fixture.opens.push(doc.label);open(doc);}});
window.addEventListener('contextmenu',e=>e.preventDefault());
function Fixture(){const selected=useProjectStore(s=>s.activeConceptId);return <>
<button id="outside">Outside</button>
<div style={{position:'absolute',top:90,left:16,width:320,overflow:'hidden'}}>
<GenerationHistoryRail label="References" selectedId={selected} artifacts={[{id:'a',label:'Reference A',previewUrl:image},{id:'b',label:'Reference B',previewUrl:image},{id:'pending',label:'Drafting',isLoading:true}]}
onSelect={id=>{window.fixture.selected.push(id);useProjectStore.getState().setActiveConceptId(id);}}/></div>
<div style={{position:'absolute',top:220,left:16}}><GenerationHistoryRail label="Regeneration source" selectedId={null} artifacts={[{id:'b',label:'Regenerate B',previewUrl:image}]} onSelect={id=>window.fixture.regenerated.push(id)}/></div>
<div style={{position:'absolute',top:350,left:16}}><GenerationHistoryRail label="Meshes" selectedId={null} artifacts={[{id:'mesh',label:'Mesh',previewUrl:image}]} onSelect={id=>window.fixture.selected.push(id)}/></div>
<div style={{position:'fixed',bottom:4,right:4}}><GenerationHistoryRail label="Edge" selectedId={null} artifacts={[{id:'b',label:'Edge reference',previewUrl:image}]} onSelect={()=>{}}/></div>
</>};createRoot(document.getElementById('root')).render(<Fixture/>);`;
const bundle = await build({ stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'},bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'} });
const js=bundle.outputFiles.find(f=>f.path.endsWith('.js')).text,css=bundle.outputFiles.find(f=>f.path.endsWith('.css')).text;
const server=createServer((req,res)=>{res.setHeader('Content-Type',req.url==='/app.js'?'text/javascript':req.url==='/style.css'?'text/css':'text/html');res.end(req.url==='/app.js'?js:req.url==='/style.css'?css:'<html><head><link rel="stylesheet" href="/style.css"></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>');});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const evidence=resolve('output/verification/filmstrip-preview-menu-20261121');mkdirSync(evidence,{recursive:true});
let browser;const checks=[];
try {
  browser=await chromium.launch({headless:true,channel:'msedge'});
  const page=await browser.newPage({viewport:{width:900,height:600}});
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('http://127.0.0.1:8765/**',route=>route.fulfill({json:{items:[],projects:[]}}));
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  const a=page.getByRole('button',{name:'Reference A',exact:true}),b=page.getByRole('button',{name:'Reference B',exact:true});
  const command=page.getByRole('menuitem',{name:'Send to Preview',exact:true});
  const openMenu=async target=>{await target.click({button:'right'});await command.waitFor();};
  const closed=()=>command.waitFor({state:'hidden'});
  const state=()=>page.evaluate(()=>({selected:window.fixture.selected,regenerated:window.fixture.regenerated,opens:window.fixture.opens,active:window.fixture.project.getState().activeConceptId,visible:window.fixture.dock.getState().visible}));
  await b.click();await b.hover();
  assert.equal(await page.locator('.document-open-action').count(),0);
  assert.deepEqual((await state()).opens,[]);assert.equal((await state()).active,'b');checks.push('plain click/hover selects without Preview overlay or opening');
  await a.focus();await page.keyboard.press('Enter');
  assert.equal((await state()).active,'a');assert.deepEqual((await state()).opens,[]);checks.push('keyboard Enter retains selection behavior');
  await b.click({button:'right'});await command.waitFor();
  assert.equal((await state()).active,'a');assert.equal(await command.evaluate(n=>n===document.activeElement),true);
  await command.click();
  assert.deepEqual((await state()).opens,['Reference B']);assert.equal((await state()).active,'a');assert.equal((await state()).visible,true);checks.push('right-click opens clicked reference exactly once without selecting it');
  await b.focus();await page.keyboard.press('Shift+F10');await command.waitFor();await page.keyboard.press('Escape');
  assert.equal(await page.getByRole('menu').count(),0);assert.equal(await b.evaluate(n=>n===document.activeElement),true);checks.push('Shift+F10 and Escape return focus');
  await b.press('ContextMenu');await command.waitFor();await page.keyboard.press('ArrowDown');await page.keyboard.press('Home');await page.keyboard.press('End');await page.keyboard.press('Enter');
  assert.deepEqual((await state()).opens,['Reference B','Reference B']);checks.push('ContextMenu key and menu keyboard activation');
  await openMenu(a);await page.locator('#outside').click();await closed();checks.push('outside click dismisses without opening');
  await openMenu(a);
  // Click the upper portion: the open menu below A can cover B's center.
  await b.click({button:'right',position:{x:30,y:10}});await command.waitFor();assert.equal(await page.getByRole('menu').count(),1);
  assert.equal(await page.getByRole('menu').getAttribute('aria-label'),'Reference B actions');checks.push('only one thumbnail menu remains open');
  await page.keyboard.press('Tab');await closed();checks.push('Tab dismisses and continues keyboard navigation');
  await openMenu(a);await page.evaluate(()=>window.dispatchEvent(new Event('scroll')));await closed();checks.push('scroll dismisses');
  await openMenu(a);await page.setViewportSize({width:800,height:600});await closed();checks.push('resize dismisses');
  await page.getByRole('button',{name:'Drafting',exact:true}).click({button:'right'});assert.equal(await page.getByRole('menu').count(),0);checks.push('pending artifact cannot open Preview menu');
  await page.evaluate(()=>window.fixture.dev.setState({experimentalDocumentDock:false}));
  await a.click({button:'right'});assert.equal(await page.getByRole('menu').count(),0);checks.push('dock-disabled behavior preserved');
  await page.evaluate(()=>window.fixture.dev.setState({experimentalDocumentDock:true}));assert.equal(await page.getByRole('menu').count(),0);
  await page.getByRole('button',{name:'Mesh',exact:true}).click({button:'right'});await command.click();assert.equal((await state()).opens.at(-1),'Mesh');checks.push('mesh history uses same explicit command');
  await page.getByRole('button',{name:'Regenerate B',exact:true}).click({button:'right'});await page.keyboard.press('Escape');assert.deepEqual((await state()).regenerated,[]);
  await page.getByRole('button',{name:'Regenerate B',exact:true}).click();assert.deepEqual((await state()).regenerated,['b']);checks.push('regeneration-source callback unchanged and context dismissal does not regenerate');
  const masks=await page.evaluate(async()=>Promise.all(window.fixture.project.getState().conceptIterations.map(async c=>[c.id,await c.maskBlob.text()])));
  assert.deepEqual(masks,[['a','mask-a'],['b','mask-b']]);checks.push('reference masks remain intact');
  for(const width of [900,360]){
    await page.setViewportSize({width,height:600});await page.getByRole('button',{name:'Edge reference',exact:true}).click({button:'right'});await command.waitFor();
    const bounds=await page.getByRole('menu').boundingBox();assert.ok(bounds.x>=8&&bounds.y>=8&&bounds.x+bounds.width<=width-7&&bounds.y+bounds.height<=593);
    await page.screenshot({path:resolve(evidence,`menu-${width}.png`)});await page.keyboard.press('Escape');
  }checks.push('menu stays inside desktop/narrow viewport and outside clipped rail');
  assert.deepEqual(errors,[]);
  const report={status:'PASS',checks,pageErrors:errors,nativeDesktop:'not exercised; actual components in isolated browser'};
  writeFileSync(resolve(evidence,'report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
} finally {await browser?.close();await new Promise(done=>server.close(done));}
