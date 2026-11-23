// Real React editor -> local API -> fresh model reconstruction -> revision/download.
// Does not alter the user's project or substitute model/API responses.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve, basename } from 'node:path';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const [meshPath, referencePath, outputPath] = process.argv.slice(2).map(value => resolve(value));
const revisionOnly = process.argv[5] === '--revision-only';
const viewportMode = process.argv.includes('--viewport');
const fusionOption = process.argv.indexOf('--fusion-source');
const fusionSource = fusionOption >= 0 ? process.argv[fusionOption+1] : '';
if(fusionSource) assert.match(fusionSource,/^[a-fA-F0-9-]{8,36}$/);
mkdirSync(outputPath, { recursive: false });
const source = readFileSync(meshPath), reference = readFileSync(referencePath);
const sourceJob = basename(meshPath,'.glb');
const fixture = `import React,{useCallback,useState}from'react';import{createRoot}from'react-dom/client';
import{MaterialEditor}from'./src/features/materials/MaterialEditor';import{useProjectStore}from'./src/store/useProjectStore';import'./src/styles/globals.css';
${viewportMode?"import{Viewport3D}from'./src/components/Viewport3D';import{useDevStore}from'./src/store/useDevStore';":''}
const nativeFetch=window.fetch.bind(window);window.fetch=async(...args)=>{const response=await nativeFetch(...args);
if(String(args[0]).endsWith('/materials/inspect')){const d=await response.clone().json();await nativeFetch('/inspection',{method:'POST',body:JSON.stringify({status:response.status,detail:d.detail,version:d.version})});}
if(String(args[0]).match(/\\/materials\\/(reconstruct|revise)$/)&&response.ok){const receipt=await response.clone().json();await nativeFetch('/receipt',{method:'POST',body:JSON.stringify(receipt)});}return response;};
useProjectStore.setState({activeMeshId:'live-verification',meshVersions:[{id:'live-verification',glbUrl:location.origin+${JSON.stringify('/download/'+sourceJob)},generation:${JSON.stringify(fusionSource?{reconstruction_id:fusionSource,semantic_materials:true,material_report:{semantic_materials:{applied:false,error:'Material admission failed for lack of free memory.'}}}:{})}}]});
window.fixture={previews:[],kept:0};${viewportMode?"window.fixture.project=useProjectStore;window.fixture.dev=useDevStore;":''}function Fixture(){const[open,setOpen]=useState(true);const brush=useCallback(()=>{},[]);
${viewportMode?"return <Viewport3D glbUrl='/source.glb' hasTexture={true}/>;":''}
return <div style={{position:'relative',width:'100%',height:'100vh'}}>{open&&<MaterialEditor modelUrl='/source.glb' onSurfaceBrush={brush}
onPreview={url=>window.fixture.previews.push(url)} onKeep={async blob=>{const r=await fetch('/keep',{method:'POST',body:blob});if(r.ok)window.fixture.kept++}} onClose={()=>setOpen(false)}/>}</div>}
const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const bundle = await build({bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',
  external:['node:module'],
  define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'},stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'}});
const js = bundle.outputFiles.find(file=>file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file=>file.path.endsWith('.css')).text;
const worker=viewportMode?await build({bundle:true,write:false,format:'esm',platform:'browser',entryPoints:[resolve('genie3d-app/src/features/sculpting/utils/topology.worker.ts')]}):null;
const report={status:'running',real_api:true,real_models:!revisionOnly,errors:[],jobs:[],checks:{}};
const save=()=>writeFileSync(resolve(outputPath,'report.json'),JSON.stringify(report,null,2));
const server=createServer((request,response)=>{
  if(request.url==='/inspection'&&request.method==='POST'){
    const chunks=[];request.on('data',chunk=>chunks.push(chunk));request.on('end',()=>{(report.inspections??=[]).push(JSON.parse(Buffer.concat(chunks)));save();response.end('ok');});return;
  }
  if(request.url==='/receipt'&&request.method==='POST'){
    const chunks=[];request.on('data',chunk=>chunks.push(chunk));request.on('end',()=>{
      const receipt=JSON.parse(Buffer.concat(chunks));report.jobs.push(receipt.job_id);save();console.log('Material job '+receipt.job_id);response.end('ok');});return;
  }
  if(request.url==='/keep'&&request.method==='POST'){
    const chunks=[];let size=0;request.on('data',chunk=>{size+=chunk.length;if(size>96*1024**2){request.destroy();return;}chunks.push(chunk);});
    request.on('end',()=>{writeFileSync(resolve(outputPath,'kept.glb'),Buffer.concat(chunks));response.end('ok');});return;
  }
  const [type,body]=request.url==='/app.js'?['text/javascript',js]:request.url==='/style.css'?['text/css',css]:
    (request.url==='/source.glb'||request.url==='/download/'+sourceJob)?['model/gltf-binary',source]:request.url==='/reference.png'?['image/png',reference]:
    request.url==='/topology.worker.ts'?['text/javascript',worker.outputFiles[0].text]:
    ['text/html','<html><head><link rel="stylesheet" href="/style.css"><style>html,body,#root{margin:0;width:100%;height:100%;overflow:hidden}</style></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>'];
  response.setHeader('Content-Type',type);response.end(body);
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
let browser,page;save();
try{
  let health;
  for(let attempt=0;attempt<60;attempt++){
    try{health=await(await fetch('http://127.0.0.1:8765/health',{signal:AbortSignal.timeout(2000)})).json();break;}
    catch(error){if(attempt===59)throw error;await new Promise(done=>setTimeout(done,500));}
  }
  assert.equal(health.lifecycle_state,'IDLE');
  browser=await chromium.launch({headless:true,channel:'msedge'});
  page=await browser.newPage({viewport:{width:1050,height:1000}});
  page.on('pageerror',error=>{report.errors.push(error.message);save();});
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  if(viewportMode){
    await page.waitForFunction(()=>window.fixture.dev.getState().metrics.triangleCount>0,null,{timeout:60000});
    if(revisionOnly){await page.getByRole('switch',{name:'Textures',exact:true}).click();await page.getByText('Textures OFF',{exact:true}).waitFor();}
    await page.getByRole('button',{name:fusionSource?'Retry materials':'Edit materials',exact:true}).click();
    report.checks.actual_viewport_source_frame=true;
  }
  if(!revisionOnly){
    if(fusionSource) await page.getByText('Rebuild materials from the saved Fusion photos. Geometry will be reused.',{exact:true}).waitFor();
    else {
      await page.getByText('Rebuild materials from the reference image.',{exact:true}).waitFor();
      await page.getByLabel('Choose reference image file',{exact:true}).setInputFiles(referencePath);
    }
    await page.getByRole('button',{name:'Rebuild materials',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('[role="alert"]')||[...document.querySelectorAll('button')].some(b=>b.textContent==='Keep this version'&&!b.disabled),null,{timeout:1800000});
    assert.equal(await page.getByRole('alert').count(),0,await page.getByRole('alert').allTextContents());
    report.checks.fresh_reconstruction=true;save();
    if(viewportMode)await page.getByText('Textures ON',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Show before',exact:true}).click();
    await page.getByRole('button',{name:'Show result',exact:true}).click();
  }else await page.getByLabel('Surface region').waitFor();
  await page.screenshot({path:resolve(outputPath,'reconstructed-editor.png')});
  await page.getByLabel('Roughness',{exact:true}).fill('0.65');
  await page.getByRole('button',{name:'Apply corrections',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('[role="alert"]')||[...document.querySelectorAll('[role="status"]')].some(e=>e.textContent.includes('Material proposal.')),null,{timeout:180000});
  assert.equal(await page.getByRole('alert').count(),0,await page.getByRole('alert').allTextContents());
  if(viewportMode){await page.getByText('Textures ON',{exact:true}).waitFor();report.checks.material_preview_enables_textures=true;await page.screenshot({path:resolve(outputPath,'material-preview-textures-on.png')});}
  await page.getByRole('button',{name:'Undo',exact:true}).click();
  await page.getByRole('button',{name:'Redo',exact:true}).click();
  await page.getByRole('button',{name:'Keep this version',exact:true}).click();
  if(viewportMode){
    await page.waitForFunction(()=>window.fixture.project.getState().meshVersions.length===2);
    const bytes=await page.evaluate(async()=>{const s=window.fixture.project.getState();const m=s.meshVersions.find(m=>m.id===s.activeMeshId);const b=await(await fetch(m.glbUrl)).blob();await fetch('/keep',{method:'POST',body:b});return b.size;});
    assert.ok(bytes>source.length*.5);
  }else await page.waitForFunction(()=>window.fixture.kept===1);
  report.checks.real_revision_history_keep=true;
  if(viewportMode)await page.screenshot({path:resolve(outputPath,'kept-textures-on.png')});
  if(fusionSource&&viewportMode){await page.getByText('Textures ON',{exact:true}).waitFor();assert.equal(await page.getByRole('button',{name:'Retry materials',exact:true}).count(),0);report.checks.fusion_retry_has_visible_textures=true;}
  assert.equal(report.jobs.length,revisionOnly?1:2);assert.deepEqual(report.errors,[]);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);
  await page?.screenshot({path:resolve(outputPath,'failure.png')}).catch(()=>{});
  if(viewportMode)await page?.evaluate(async()=>{const s=window.fixture.project.getState();const m=s.meshVersions.find(m=>m.id===s.activeMeshId);if(m?.editedBlob)await fetch('/keep',{method:'POST',body:m.editedBlob});}).catch(()=>{});
  throw error;}
finally{
  await page?.evaluate(()=>window.unmount?.()).catch(()=>{});save();
  await browser?.close();await new Promise(done=>server.close(done));
}
console.log(JSON.stringify(report));
