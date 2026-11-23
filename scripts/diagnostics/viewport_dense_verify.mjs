// Local actual-component qualification using a preserved GLB; never calls the API.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { createReadStream, readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const model = resolve(process.argv[2] ?? 'output/d149b297.glb');
const evidence = resolve(process.argv[3] ?? 'output/verification/viewport-dense-20261029-a');
mkdirSync(evidence, { recursive: true });
const fixture = `
import React from 'react';import{createRoot}from'react-dom/client';
import{Viewport3D}from'./src/components/Viewport3D';
import{useProjectStore}from'./src/store/useProjectStore';import{useDevStore}from'./src/store/useDevStore';
import'./src/styles/globals.css';
useProjectStore.setState({meshVersions:[{id:'fixture',glbUrl:'/mesh.glb',previewUrl:'data:image/png,',timestamp:0}],activeMeshId:'fixture'});
window.fixture={dev:useDevStore,project:useProjectStore};
createRoot(document.getElementById('root')).render(<Viewport3D glbUrl="/mesh.glb" jobId="fixture" hasTexture={false}/>);`;
const options = { bundle:true, write:false, outdir:'out', format:'esm', jsx:'automatic', platform:'browser',
  external:['node:module'],
  define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'} };
const bundle = await build({ ...options, stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'} });
const worker = await build({ ...options, entryPoints:[resolve('genie3d-app/src/features/sculpting/utils/topology.worker.ts')] });
const js=bundle.outputFiles.find(f=>f.path.endsWith('.js')).text;
const css=bundle.outputFiles.find(f=>f.path.endsWith('.css')).text;
const workerJs=worker.outputFiles.find(f=>f.path.endsWith('.js')).text;
const server=createServer((request,response)=>{
  if(request.url==='/mesh.glb'){response.setHeader('Content-Type','model/gltf-binary');createReadStream(model).pipe(response);return;}
  const routes={'/app.js':['text/javascript',js],'/style.css':['text/css',css],'/topology.worker.ts':['text/javascript',workerJs]};
  const [type,body]=routes[request.url]??['text/html','<html><head><link rel="stylesheet" href="/style.css"/><style>html,body,#root{margin:0;width:100%;height:100%;overflow:hidden}</style></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>'];
  response.setHeader('Content-Type',type);response.end(body);
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
let browser;
const report={status:'running',native_acceptance:'not_run',model,errors:[],backendRequests:0};
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});
  const page=await browser.newPage({viewport:{width:1280,height:900},deviceScaleFactor:2});
  page.on('pageerror',error=>report.errors.push(error.message));
  await page.route('http://127.0.0.1:8765/**',route=>{report.backendRequests++;return route.abort();});
  await page.addInitScript(()=>{
    window.draws=0;window.workerStarts=0;window.maxTimerGap=0;
    const NativeWorker=window.Worker;window.Worker=class extends NativeWorker{constructor(...args){super(...args);window.workerStarts++;}};
    const original=HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext=function(...args){
      const context=original.apply(this,args);
      if(context&&args[0]==='webgl2'&&!context.fixtureWrapped){
        context.fixtureWrapped=true;window.gl=context;
        for(const method of ['drawElements','drawArrays']){
          const draw=context[method].bind(context);context[method]=(...values)=>{window.draws++;return draw(...values);};
        }
      }return context;
    };
    let last=performance.now();setInterval(()=>{const now=performance.now();window.maxTimerGap=Math.max(window.maxTimerGap,now-last);last=now;},50);
  });
  await page.goto(`http://127.0.0.1:${server.address().port}`,{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.fixture?.dev.getState().metrics.triangleCount>1000000,{timeout:60000});
  await page.waitForFunction(()=>window.draws>3,{timeout:60000});
  await page.waitForFunction(()=>window.fixture.dev.getState().metrics.validation!=='checking',{timeout:60000});
  await page.waitForTimeout(1200);
  const initial=await page.evaluate(()=>({draws:window.draws,metrics:window.fixture.dev.getState().metrics,
    workers:window.workerStarts,pixels:[document.querySelector('canvas').width,document.querySelector('canvas').clientWidth],
    renderer:window.gl.getParameter(window.gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),maxTimerGap:window.maxTimerGap}));
  await page.waitForTimeout(1200);
  const idle=await page.evaluate(()=>window.draws);
  assert.equal(idle,initial.draws,'idle dense viewport must stop rendering');
  assert.equal(initial.pixels[0],initial.pixels[1],'dense canvas uses DPR1 even at screen DPR2');
  assert.ok(initial.workers>=1,'dense topology must use a worker');
  assert.equal(initial.metrics.triangleCount,1765912);
  const textureSwitch=page.getByRole('switch',{name:'Textures'});
  assert.equal(await textureSwitch.getAttribute('aria-disabled'),'false','GLB maps enable switch despite stale job metadata');
  assert.equal(await textureSwitch.getAttribute('aria-checked'),'true','reopened GLB defaults to its actual textures');
  await textureSwitch.click();
  assert.equal(await textureSwitch.getAttribute('aria-checked'),'false');
  report.clayExport=await page.evaluate(async()=>{
    const blob=await window.fixture.project.getState().activeMeshBlobSupplier();
    const buffer=await blob.arrayBuffer();const view=new DataView(buffer);
    const document=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,20,view.getUint32(12,true))));
    const material=document.materials[0].pbrMetallicRoughness;
    return {baseColorFactor:material.baseColorFactor??[1,1,1,1],roughness:material.roughnessFactor,
      metallic:material.metallicFactor,hasMap:material.baseColorTexture!==undefined};
  });
  assert.deepEqual(report.clayExport.baseColorFactor,[1,1,1,1],'clay display color must not enter exports');
  assert.equal(report.clayExport.hasMap,true,'clay display still exports original maps');
  assert.equal(report.clayExport.roughness,1);assert.equal(report.clayExport.metallic,1);
  await textureSwitch.focus();await page.keyboard.press('Space');
  assert.equal(await textureSwitch.getAttribute('aria-checked'),'true');
  const canvas=page.locator('canvas');const box=await canvas.boundingBox();
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();
  await page.mouse.move(box.x+box.width/2+120,box.y+box.height/2+40,{steps:8});await page.mouse.up();
  await page.waitForTimeout(800);assert.ok(await page.evaluate(()=>window.draws)>idle,'orbit must invalidate demand rendering');
  await page.screenshot({path:resolve(evidence,'dense-viewport.png')});
  assert.equal(report.errors.length,0,report.errors.join('\n'));
  report.status='passed';report.initial=initial;report.idleAdditionalDraws=idle-initial.draws;
}catch(error){report.status='failed';report.error=String(error);throw error;}
finally{writeFileSync(resolve(evidence,'report.json'),JSON.stringify(report,null,2));await browser?.close();await new Promise(done=>server.close(done));}
console.log(JSON.stringify(report));
