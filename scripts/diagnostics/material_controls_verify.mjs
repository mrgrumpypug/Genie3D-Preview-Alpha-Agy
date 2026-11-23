// Actual settings component; API responses are fixtures and no real API is called.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2]);
mkdirSync(output, { recursive: false });
const fixture = `
import React,{useRef}from'react';import{createRoot}from'react-dom/client';
import{GenerationSettingsControls}from'./src/components/GenerationSettingsControls';
import{FusionSettingsControls}from'./src/components/FusionSettingsControls';
import{useGenerationSettings,generationParameters}from'./src/components/useGenerationSettings';
import'./src/styles/globals.css';
function Fixture(){const settings=useGenerationSettings();const ref=useRef(null);window.parameters=generationParameters(settings);return location.search==='?fusion'?<FusionSettingsControls settings={settings} photos={[]} applyToAll={true} setApplyToAll={()=>{}} overrides={{}} setOverride={()=>{}} legacy={false} fusion25={true} setFusion25={()=>{}}/>:<GenerationSettingsControls settings={settings} optionsSectionRef={ref} adjustScrollToFit={()=>{}} checkScroll={()=>{}} handleToggleMeshUpscale={()=>{}} handleToggleBasRelief={()=>{}} showWarning={false}/>}
const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const bundle = await build({bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',
  define:{'process.env.NODE_ENV':'"production"'},stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'}});
const js = bundle.outputFiles.find(file=>file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file=>file.path.endsWith('.css')).text;
const server = createServer((request,response)=>{
  const [type,body] = request.url==='/app.js'?['text/javascript',js]:request.url==='/style.css'?['text/css',css]:
    ['text/html','<html><head><link rel="stylesheet" href="/style.css"></head><body style="padding:24px;max-width:420px"><div id="root"></div><script type="module" src="/app.js"></script></body></html>'];
  response.setHeader('Content-Type',type);response.end(body);
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const report = {status:'running',api_fixture_only:true,errors:[],unexpectedRequests:[]};
let browser;
try {
  browser = await chromium.launch({headless:true,channel:'msedge'});
  const page = await browser.newPage({viewport:{width:800,height:1000}});
  page.on('pageerror',error=>report.errors.push(error.message));
  let failed = false;
  await page.route('http://127.0.0.1:8765/**',route=>{
    const url = route.request().url();
    if(url.endsWith('/materials/capabilities')) return failed?route.abort():route.fulfill({json:{
      advanced_pbr:{available:false,learned_backend_ready:false,summary:'Linux runtime requires setup'},
      semantic_materials:{available:true,learned_backend_ready:true,summary:'Trained furniture backend ready'},
    }});
    if(url.endsWith('/hardware')) return route.fulfill({json:{tier:'Unknown'}});
    report.unexpectedRequests.push(url);return route.abort();
  });
  for(const mode of ['single','fusion']) {
  await page.goto(`http://127.0.0.1:${server.address().port}${mode==='fusion'?'?fusion':''}`);
  if(mode==='fusion') await page.getByText('Pipeline options',{exact:true}).click();
  const pbr = page.getByRole('switch',{name:'Advanced PBR',exact:true});
  const semantic = page.getByRole('switch',{name:'Semantic Materials',exact:true});
  await page.getByText('Reconstruction · Trained backend ready',{exact:true}).waitFor();
  if(mode==='single') assert.equal(await pbr.isDisabled(),true);
  assert.equal(await semantic.isEnabled(),true);
  await semantic.focus();await page.keyboard.press('Space');
  assert.equal(await semantic.getAttribute('aria-checked'),'true');
  assert.equal(await page.evaluate(()=>window.parameters.semantic_materials),true);
  assert.equal(await page.evaluate(()=>window.parameters.generate_texture),false);
  failed = true;
  await page.evaluate(()=>window.dispatchEvent(new Event('focus')));
  await page.getByText('Reconstruction · Backend status unavailable',{exact:true}).waitFor();
  assert.equal(await semantic.isEnabled(),true,'stored enabled choice can be turned off after backend loss');
  await semantic.click();
  assert.equal(await semantic.getAttribute('aria-checked'),'false');
  assert.equal(await semantic.isDisabled(),true);
  await page.screenshot({path:resolve(output,`${mode}-backend-unavailable.png`)});
  failed = false;
  await page.evaluate(()=>window.dispatchEvent(new Event('focus')));
  await page.getByText('Reconstruction · Trained backend ready',{exact:true}).waitFor();
  await page.screenshot({path:resolve(output,`${mode}-backend-ready.png`)});
  await page.evaluate(()=>window.unmount());
  }
  assert.deepEqual(report.errors,[]);assert.deepEqual(report.unexpectedRequests,[]);
  report.status='passed';
} catch(error) {report.status='failed';report.error=String(error);throw error;}
finally {writeFileSync(resolve(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await new Promise(done=>server.close(done));}
console.log(JSON.stringify(report));
