// Actual ModelPicker and shared panels, synthetic API and optional native bridge.
// Browser evidence cannot certify Windows material, HWND interaction or DPI.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const out = resolve(process.argv[2] || 'output/verification/native-menu-integration-20261120/components');
mkdirSync(out, { recursive: true });
const fixture = `
import React from 'react';import{createRoot}from'react-dom/client';
import{ModelPicker}from'./src/components/ModelPicker';import{useDevStore}from'./src/store/useDevStore';import './src/styles/globals.css';
const models=[{id:'a',name:'Installed A',is_installed:true,status:'Ready'},{id:'b',name:'Installed B',is_installed:true,status:'Tight'},
 {id:'c',name:'Download C',is_installed:false,status:'Ready'},{id:'d',name:'Unavailable D',is_installed:true,status:'Unsupported',adapter_available:false},
 {id:'multi',name:'Multi model',is_installed:true,status:'Ready',multi:true},{id:'image',name:'Image model',is_installed:true,status:'Ready',image:true}]
 .map(m=>({...m,tested_vram_mb:4096,manifest:{capabilities:{arbitrary_multiview_reconstruction:!!m.multi,text_to_image:!!m.image}}}));
window.fetch=async()=>({ok:true,json:async()=>({models,total_vram_mb:8192})});
useDevStore.setState({legacyGeneration:false});
const tracked=new Map();const add=EventTarget.prototype.addEventListener,remove=EventTarget.prototype.removeEventListener;
EventTarget.prototype.addEventListener=function(type,fn,options){if(this===window||this===document){const key=(this===window?'window:':'document:')+type+':'+(typeof options==='boolean'?options:!!options?.capture);if(!tracked.has(key))tracked.set(key,new Set());tracked.get(key).add(fn);}return add.call(this,type,fn,options)};
EventTarget.prototype.removeEventListener=function(type,fn,options){if(this===window||this===document){const key=(this===window?'window:':'document:')+type+':'+(typeof options==='boolean'?options:!!options?.capture);tracked.get(key)?.delete(fn);}return remove.call(this,type,fn,options)};
window.fixture={events:[],dev:useDevStore,listeners:()=>Object.fromEntries([...tracked].filter(([,v])=>v.size).map(([k,v])=>[k,v.size]))};
function Fixture(){const[id,setId]=React.useState('a');const[view,setView]=React.useState('auto');const[mode,setMode]=React.useState('single');const[pos,setPos]=React.useState({left:680,top:360});
 Object.assign(window.fixture,{setMode,setPos,setId});
 return <><button id="outside" style={{position:'fixed',left:30,top:30}}>Outside</button><div style={{position:'fixed',...pos}}><ModelPicker selectedModelId={id} viewMode={view} intakeMode={mode}
 onSelectModel={id=>{window.fixture.events.push(['model',id]);setId(id)}} onSelectViewMode={id=>{window.fixture.events.push(['view',id]);setView(id)}}
 onDownloadModel={id=>window.fixture.events.push(['download',id])} onOpenModelManager={()=>window.fixture.events.push(['manager'])}/></div></>}
createRoot(document.getElementById('root')).render(<React.StrictMode><Fixture/></React.StrictMode>);`;
const bundle=await build({stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'},bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',define:{'process.env.NODE_ENV':'"development"','import.meta.env':'{}'}});
const js=bundle.outputFiles.find(f=>f.path.endsWith('.js')).text;
const css=bundle.outputFiles.find(f=>f.path.endsWith('.css')).text;
const server=createServer((req,res)=>{res.setHeader('Content-Type',req.url==='/app.js'?'text/javascript':req.url==='/style.css'?'text/css':'text/html');res.end(req.url==='/app.js'?js:req.url==='/style.css'?css:'<html><head><link rel="stylesheet" href="/style.css"></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>');});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
let browser,page;const report={checks:[],errors:[]};
const check=name=>report.checks.push(name);
try {
 browser=await chromium.launch({headless:true,channel:'msedge'});page=await browser.newPage({viewport:{width:1100,height:720}});
 page.on('pageerror',e=>report.errors.push(e.message));
 await page.goto(`http://127.0.0.1:${server.address().port}`);
 await page.getByRole('status').waitFor();assert.equal(await page.locator('button[data-tooltip="Model: Installed A"]').count(),0);check('normal single remains automatic status');
 await page.evaluate(()=>window.fixture.dev.setState({legacyGeneration:true}));
 const pill=page.locator('button[data-tooltip="Model: Installed A"]');
 const menu=kind=>page.locator('[data-model-submenu="'+kind+'"]:not([aria-hidden="true"]):visible');
 const open=async()=>{await pill.click();await menu('model').waitFor();};
 await open();const row=menu('model').getByRole('menuitemradio',{name:'Installed A',exact:true});
 assert.equal(await row.getAttribute('aria-checked'),'true');assert.equal(await row.evaluate(e=>getComputedStyle(e).minHeight),'44px');
 assert.equal(await row.locator('span').first().evaluate(e=>getComputedStyle(e).fontSize),'14px');check('actual shared model rows retain dimensions and selected state');
 await menu('model').getByRole('menuitem',{name:'Instructions',exact:true}).hover();await menu('instructions').waitFor();
 await menu('instructions').getByRole('menuitem',{name:'View',exact:true}).hover();await menu('view').waitFor();
 assert.equal(await menu('instructions').getByRole('menuitem',{name:'Custom Instructions'}).isDisabled(),true);
 await page.screenshot({path:resolve(out,'contained-cascade.png')});
 await menu('view').getByRole('menuitemradio',{name:'Front 3/4',exact:true}).click();
 await menu('model').waitFor({state:'hidden'});assert.deepEqual(await page.evaluate(()=>window.fixture.events),[['view','three_quarter']]);check('contained hover cascade and view callback exactly once');
 await open();const trigger=menu('model').getByRole('menuitem',{name:'Instructions',exact:true});await trigger.focus();await page.keyboard.press('ArrowRight');
 await menu('instructions').getByRole('menuitem',{name:'View',exact:true}).waitFor();await page.waitForFunction(()=>document.activeElement?.getAttribute('data-menu-trigger')==='view');await page.keyboard.press('ArrowRight');await menu('view').waitFor();await page.waitForFunction(()=>document.activeElement?.closest('[data-model-submenu="view"]'));
 await page.keyboard.press('Escape');await menu('view').waitFor({state:'hidden'});await page.waitForFunction(()=>document.activeElement?.getAttribute('data-menu-trigger')==='view');
 await page.keyboard.press('Escape');await menu('instructions').waitFor({state:'hidden'});await page.waitForFunction(()=>document.activeElement?.getAttribute('data-menu-trigger')==='instructions');
 await page.keyboard.press('Escape');await menu('model').waitFor({state:'hidden'});check('keyboard opens and deepest Escape restores each trigger');
 await open();await menu('model').getByRole('button',{name:'Install Download C',exact:true}).click();await menu('model').waitFor({state:'hidden'});
 await open();await menu('model').getByRole('button',{name:'Manage models',exact:true}).click();await menu('model').waitFor({state:'hidden'});
 assert.deepEqual((await page.evaluate(()=>window.fixture.events)).slice(-2),[['download','c'],['manager']]);check('download and manager callbacks preserve owner routing');
 await open();await menu('model').getByRole('menuitemradio').filter({hasText:'Unavailable D'}).click();await menu('model').waitFor({state:'hidden'});
 assert.equal((await page.evaluate(()=>window.fixture.events)).length,3);check('unavailable adapter cannot select');
 await open();await page.locator('#outside').click();await menu('model').waitFor({state:'hidden'});check('outside click dismisses');
 await page.evaluate(()=>window.fixture.setMode('multi'));await page.locator('button[data-tooltip="Model: Multi model"]').click();await menu('model').waitFor();
 await menu('model').getByRole('menuitemradio').first().waitFor();assert.equal(await menu('model').getByRole('menuitemradio').count(),1);assert.equal(await menu('model').getByRole('menuitem',{name:'Instructions',exact:true}).count(),0);await page.keyboard.press('Escape');check('multi filtering and absence of single instructions preserved');
 await page.evaluate(()=>window.fixture.setMode('cutter'));await page.getByRole('button',{name:'Cookie cutter image model: Image model'}).click();await menu('model').waitFor();await menu('model').getByRole('menuitemradio').first().waitFor();assert.equal(await menu('model').getByRole('menuitemradio').count(),1);await page.keyboard.press('Escape');check('cutter fallback and filtering preserved');
 await page.evaluate(()=>{window.fixture.setMode('single');window.fixture.setId('a');window.fixture.setPos({left:5,top:45})});
 const nextPill=page.locator('button[data-tooltip="Model: Installed A"]');await nextPill.click();await menu('model').waitFor();
 const box=await menu('model').boundingBox();assert.ok(box.x>=8&&box.y>=8&&box.y+box.height<=712);check('browser edge fallback remains contained');
 await page.locator('#outside').click();
 await page.waitForFunction(()=>!document.querySelector('[data-model-submenu]'));
 const listenersBefore=await page.evaluate(()=>window.fixture.listeners());
 for(let n=0;n<100;n++) {await nextPill.click();await menu('model').waitFor();await page.keyboard.press('Escape');await page.waitForFunction(()=>!document.querySelector('[data-model-submenu]'));}
 const listenersAfter=await page.evaluate(()=>window.fixture.listeners());assert.deepEqual(listenersAfter,listenersBefore);report.listeners={before:listenersBefore,after:listenersAfter};check('100 actual-component open/close cycles without accumulating global listeners');
 assert.deepEqual(report.errors,[]);report.status='PASS';
} catch(error) {report.status='FAIL';report.failure=String(error.stack||error);if(page){await page.screenshot({path:resolve(out,'failure.png')});writeFileSync(resolve(out,'failure.html'),await page.content());}process.exitCode=1;}
finally {await browser?.close();server.close();writeFileSync(resolve(out,'report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));}
