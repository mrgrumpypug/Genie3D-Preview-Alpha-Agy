// Real React component + polling hook against a synthetic local progress API.
// No application API calls, project data or GPU work.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { homedir } from 'node:os';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire(join(homedir(), '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json'))('playwright');
const output = resolve(process.argv[2]);
mkdirSync(output, { recursive: false });
const fixture = `
import React,{useState}from'react';import{createRoot}from'react-dom/client';
import{ReferenceGenerationVisualizer}from'./src/components/ReferenceGenerationVisualizer';
import{useReferenceProgress}from'./src/components/useReferenceProgress';
function Fixture(){const[id,setId]=useState('first');window.setRequest=setId;
const progress=useReferenceProgress(location.origin,id);return <ReferenceGenerationVisualizer progress={progress}/>}
const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const bundle = await build({bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',define:{'process.env.NODE_ENV':'"production"'},stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'}});
const js = bundle.outputFiles.find(file=>file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file=>file.path.endsWith('.css')).text;
const replies = new Map([['first',{percent:55,stage:'Generating image · 2/4 steps',done:false}]]);
const requests = [];
const html = `<html><head><link rel="stylesheet" href="/style.css"></head><body style="margin:0;font-family:Arial,sans-serif"><div id="root"></div><script type="module" src="/app.js"></script></body></html>`;
const server = createServer((req,res)=>{
  if(req.url.startsWith('/text2image/progress/')){
    const id=req.url.split('/').at(-1);requests.push(id);
    res.setHeader('Content-Type','application/json');
    if(!replies.has(id)){res.statusCode=404;res.end('{}');return;}
    res.end(JSON.stringify(replies.get(id)));return;
  }
  res.setHeader('Content-Type',req.url==='/app.js'?'text/javascript':req.url==='/style.css'?'text/css':'text/html');
  res.end(req.url==='/app.js'?js:req.url==='/style.css'?css:html);
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
const report={checks:[],errors:[],passed:false};
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});
  const page=await browser.newPage({viewport:{width:1000,height:720},reducedMotion:'reduce'});
  page.on('pageerror',error=>report.errors.push(error.message));
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  const pill=page.getByRole('progressbar',{name:'Reference image generation'});
  await page.waitForFunction(()=>document.querySelector('[role=progressbar]')?.textContent==='55 %');
  assert.equal(await pill.getAttribute('aria-valuenow'),'55');
  assert.match(await pill.getAttribute('aria-valuetext'),/About 55%.*2\/4 steps/);
  for(const [name,width,height] of [['desktop',1000,720],['narrow',320,560]]){
    await page.setViewportSize({width,height});
    const box=await pill.boundingBox();
    assert.ok(Math.abs(box.x+box.width/2-width/2)<1&&Math.abs(box.y+box.height/2-height/2)<1);
    assert.equal(box.height,52);
    assert.match(await pill.evaluate(el=>getComputedStyle(el).backdropFilter),/blur\(18px\)/);
    await page.screenshot({path:resolve(output,`${name}.png`)});
  }
  report.checks.push('Actual glass pill centered within1px on desktop and320px viewport; reduced-motion canvas; accessible estimated percent/stage');
  replies.set('first',{percent:70,stage:'Generating image',done:false});
  await page.waitForFunction(()=>document.querySelector('[role=progressbar]')?.textContent==='70 %');
  replies.set('first',{percent:25,stage:'Preparing model',done:false});
  await page.waitForTimeout(900);
  assert.equal(await pill.innerText(),'70 %');
  report.checks.push('Retry milestones never move the percentage backwards');
  replies.set('second',{percent:5,stage:'Preparing model',done:false});
  await page.evaluate(()=>window.setRequest('second'));
  await page.waitForFunction(()=>document.querySelector('[role=progressbar]')?.textContent==='5 %');
  const oldCount=requests.filter(id=>id==='first').length;
  await page.waitForTimeout(900);
  assert.equal(requests.filter(id=>id==='first').length,oldCount);
  report.checks.push('New request resets immediately and cancels old polling');
  replies.set('second',{percent:100,stage:'Opening image',done:true});
  await page.waitForFunction(()=>document.querySelector('[role=progressbar]')?.textContent==='99 %');
  const completedCount=requests.length;
  await page.waitForTimeout(1000);
  assert.equal(requests.length,completedCount);
  report.checks.push('Backend completion is capped99 until image handoff; polling stops on terminal result');
  await page.evaluate(()=>window.setRequest('unavailable'));
  await page.waitForFunction(()=>document.querySelector('[role=progressbar]')?.textContent==='Working…');
  assert.equal(await pill.getAttribute('aria-valuenow'),null);
  report.checks.push('Older backend/missing progress falls back to indeterminate, never inventing a percentage');
  replies.set('unavailable',{percent:40,stage:'Generating image',done:false});
  await page.waitForFunction(()=>document.querySelector('[role=progressbar]')?.textContent==='40 %');
  await page.evaluate(()=>window.unmount());
  const unmountedCount=requests.length;
  await page.waitForTimeout(1000);
  assert.equal(requests.length,unmountedCount);
  assert.deepEqual(report.errors,[]);
  report.checks.push('Polling reconnects after unavailable data; unmount stops polling; no page errors');
  report.passed=true;
  console.log(JSON.stringify(report,null,2));
}finally{
  writeFileSync(resolve(output,'report.json'),JSON.stringify(report,null,2));
  await browser?.close();await new Promise(resolve=>server.close(resolve));
}
