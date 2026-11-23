// Actual React material editor; all API/model responses are synthetic fixtures.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2]);
mkdirSync(output, { recursive: false });
const fixture = `import React,{useState,useCallback}from'react';import{createRoot}from'react-dom/client';
import{MaterialEditor}from'./src/features/materials/MaterialEditor';import'./src/styles/globals.css';
import{useMediaLibraryStore}from'./src/store/useMediaLibraryStore';import{useProjectStore}from'./src/store/useProjectStore';
window.fixture={previews:[],kept:0,library:useMediaLibraryStore,project:useProjectStore};function Fixture(){const[open,setOpen]=useState(true);const brush=useCallback(value=>{window.fixture.brush=value},[]);
return <div style={{position:'relative',width:'100%',height:'100vh'}}>{open&&<MaterialEditor modelUrl="/fixture.glb" onSurfaceBrush={brush}
onPreview={url=>window.fixture.previews.push(url)} onKeep={()=>window.fixture.kept++} onClose={()=>setOpen(false)}/>}</div>}
const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const bundle = await build({ bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',
  define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'},stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'} });
const js = bundle.outputFiles.find(file=>file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file=>file.path.endsWith('.css')).text;
const server = createServer((request,response)=>{
  response.setHeader('Content-Type',request.url==='/app.js'?'text/javascript':request.url==='/style.css'?'text/css':request.url==='/fixture.glb'?'model/gltf-binary':'text/html');
  response.end(request.url==='/app.js'?js:request.url==='/style.css'?css:request.url==='/fixture.glb'?'glTFfixture':'<html><head><link rel="stylesheet" href="/style.css"></head><body style="margin:0"><div id="root"></div><script type="module" src="/app.js"></script></body></html>');
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const report={status:'running',fixture_only:true,errors:[],checks:{}};
let browser;
try {
  browser=await chromium.launch({headless:true,channel:'msedge'});
  const page=await browser.newPage({viewport:{width:1100,height:1000}});
  page.on('pageerror',error=>report.errors.push(error.message));
  const images=await page.evaluate(()=>{
    const canvas=document.createElement('canvas');canvas.width=canvas.height=64;
    const ctx=canvas.getContext('2d');ctx.fillStyle='#ddd5c5';ctx.fillRect(0,0,32,64);ctx.fillStyle='#191919';ctx.fillRect(32,0,32,64);
    const reference=canvas.toDataURL().split(',')[1];ctx.fillStyle='rgb(1,0,0)';ctx.fillRect(0,0,32,64);ctx.fillStyle='rgb(2,0,0)';ctx.fillRect(32,0,32,64);
    const labels=canvas.toDataURL().split(',')[1];return{reference,labels};
  });
  const metadata={version:1,revision:0,quality:'proposal_needs_review',camera:{},coverage:{observed_fraction:.4,inferred_fraction:.6,uncovered_fraction:0},
    regions:[{id:1,name:'Cream paint',origin:'reference',base_color:[221,213,197],overrides:{}},{id:2,name:'Black paint',origin:'reference',base_color:[25,25,25],overrides:{}}],
    images:{reference:images.reference,reference_regions:images.labels,region_atlas:images.labels}};
  let submitted='',alignmentSubmitted='',reconstructionSubmitted='';
  let holdAlignment,holdLibraryRead;
  await page.route('http://127.0.0.1:8765/**',async route=>{
    const path=new URL(route.request().url()).pathname;
    if(path==='/materials/inspect')return route.fulfill({json:metadata});
    if(path==='/materials/revise'){submitted=route.request().postData()||'';return route.fulfill({json:{job_id:'fixture-revision'}});}
    if(path==='/status/fixture-revision')return route.fulfill({contentType:'text/event-stream',body:'data: '+JSON.stringify({done:true,error:null})+'\n\n'});
    if(path==='/download/fixture-revision')return route.fulfill({contentType:'model/gltf-binary',body:'glTFrevision'});
    if(path==='/materials/alignment'){
      alignmentSubmitted=route.request().postData()||'';
      if(holdAlignment)await holdAlignment;
      return route.fulfill({json:{camera:{fixture:true},preview:images.reference,reference:images.reference}});
    }
    if(path==='/materials/reconstruct'){reconstructionSubmitted=route.request().postData()||'';return route.fulfill({json:{job_id:'fixture-revision'}});}
    if(path==='/project/library/media/list')return route.fulfill({json:{items:[
      {id:'library-one',name:'Library car.png',modifiedAt:1},{id:'library-two',name:'Library side.png',modifiedAt:2}]}});
    if(path==='/project/library/media/file'){
      if(holdLibraryRead)await holdLibraryRead;
      return route.fulfill({contentType:'image/png',body:Buffer.from(images.reference,'base64')});
    }
    report.errors.push('Unexpected fixture API request '+path);return route.abort();
  });
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  await page.getByText('40% observed · 60% inferred').waitFor();
  await page.getByLabel('Surface region').selectOption('2');
  await page.getByLabel('Roughness',{exact:true}).fill('0.25');
  await page.getByRole('button',{name:'Include',exact:true}).click();
  const canvas=page.getByLabel('Reference region correction');const box=await canvas.boundingBox();
  await canvas.click({position:{x:box.width*.2,y:box.height*.5}});
  await page.getByRole('button',{name:'Brush this region on model'}).click();
  await page.evaluate(()=>window.fixture.brush({face:0,position:[0,0,0],extent:2}));
  await page.getByText(/1 pending strokes/).waitFor();
  await page.getByRole('button',{name:'Apply corrections',exact:true}).click();
  await page.waitForFunction(()=>window.fixture.previews.length>0 && !document.querySelector('button[aria-label="Close materials"]:disabled'));
  assert.match(submitted,/'roughness'|"roughness"/);
  assert.ok(submitted.includes('0.25')&&submitted.includes('name="regions"')&&submitted.includes('name="strokes"'));
  report.checks.region_property_mask_and_surface_revision=true;
  await page.getByRole('button',{name:'Show before',exact:true}).click();
  assert.equal(await page.evaluate(()=>window.fixture.previews.at(-1)),'/fixture.glb');
  await page.getByRole('button',{name:'Show result',exact:true}).click();
  await page.getByRole('button',{name:'Undo',exact:true}).click();
  await page.getByRole('button',{name:'Redo',exact:true}).click();
  await page.getByRole('button',{name:'Check camera alignment',exact:true}).click();
  await page.getByAltText('Reference overlay').waitFor();
  report.checks.comparison_history_and_camera_preview=true;
  // Exercise the actual reference control, store, FormData and camera reset together.
  const png=Buffer.from(images.reference,'base64');
  const referenceInput=page.getByLabel('Choose reference image file');
  const dropArea=page.getByRole('group',{name:'Reference image drop area'});
  const selectedName=page.locator('.material-reference-name');
  const originalProject=await page.evaluate(()=>{
    window.fixture.library.getState().setSelection(['library-two']);
    return JSON.stringify(window.fixture.project.getState());
  });
  await referenceInput.setInputFiles({name:'Disk car.png',mimeType:'image/png',buffer:png});
  await page.getByText('Disk car.png',{exact:true}).waitFor();
  assert.equal(await page.getByAltText('Reference overlay').count(),0);
  await page.getByRole('button',{name:'Media Library',exact:true}).click();
  await page.getByRole('button',{name:'Use Library car.png as reference'}).waitFor();
  await page.evaluate(()=>window.fixture.library.getState().setSelection(['library-two']));
  await page.getByLabel('Search Media Library').fill('car');
  assert.equal(await page.getByRole('button',{name:'Use Library side.png as reference'}).count(),0);
  await page.getByRole('button',{name:'Use Library car.png as reference'}).click();
  await page.getByText('Library car.png',{exact:true}).waitFor();
  assert.deepEqual(await page.evaluate(()=>window.fixture.library.getState().selectedIds),['library-two']);
  assert.equal(await page.evaluate(()=>JSON.stringify(window.fixture.project.getState())),originalProject);
  report.checks.file_picker_and_library_without_navigation=true;
  const internalDrop=async ids=>{
    const data=await page.evaluateHandle(ids=>{const transfer=new DataTransfer();transfer.setData('application/x-genie3d-media-library',JSON.stringify(ids));return transfer;},ids);
    await dropArea.dispatchEvent('dragover',{dataTransfer:data});
    assert.match(await dropArea.getAttribute('class'),/is-dragging/);
    await dropArea.dispatchEvent('drop',{dataTransfer:data});await data.dispose();
  };
  await internalDrop(['library-two']);await page.getByText('Library side.png',{exact:true}).waitFor();
  await internalDrop(['library-one','library-two']);await page.getByRole('alert').filter({hasText:'one reference image'}).waitFor();
  assert.equal(await selectedName.textContent(),'Library side.png');
  const fileDrop=async(name,type,bytes)=>{
    const data=await page.evaluateHandle(({name,type,bytes})=>{const transfer=new DataTransfer();transfer.items.add(new File([Uint8Array.from(bytes)],name,{type}));return transfer;},{name,type,bytes:[...bytes]});
    await dropArea.dispatchEvent('drop',{dataTransfer:data});await data.dispose();
  };
  await fileDrop('Explorer car.png','',png);await page.getByText('Explorer car.png',{exact:true}).waitFor();
  await fileDrop('Invalid.png','image/png',Buffer.from('not an image'));await page.getByRole('alert').filter({hasText:'could not be read as an image'}).waitFor();
  assert.equal(await selectedName.textContent(),'Explorer car.png');
  const urlDrop=async(type,value)=>{
    const data=await page.evaluateHandle(({type,value})=>{const transfer=new DataTransfer();transfer.setData(type,value);return transfer;},{type,value});
    await dropArea.dispatchEvent('drop',{dataTransfer:data});await data.dispose();
  };
  await urlDrop('text/html',`<img src="data:image/png;base64,${images.reference}">`);
  await page.getByText('Browser image',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Check camera alignment',exact:true}).click();
  await page.getByAltText('Reference overlay').waitFor();
  assert.ok(!alignmentSubmitted.includes('name="camera"')&&!alignmentSubmitted.includes('name="adjustments"'));
  await page.getByLabel('Turn',{exact:true}).fill('25');
  await referenceInput.setInputFiles({name:'Reset camera.png',mimeType:'image/png',buffer:png});
  await page.getByText('Reset camera.png',{exact:true}).waitFor();
  let releaseAlignment;holdAlignment=new Promise(resolve=>{releaseAlignment=resolve;});
  await page.getByRole('button',{name:'Check camera alignment',exact:true}).click();
  await page.getByText('Aligning reference camera…',{exact:true}).waitFor();
  assert.equal(await page.getByRole('button',{name:'Media Library',exact:true}).isDisabled(),true);
  await fileDrop('Ignored while busy.png','image/png',png);
  assert.equal(await selectedName.textContent(),'Reset camera.png');
  releaseAlignment();holdAlignment=undefined;
  await page.getByAltText('Reference overlay').waitFor();
  assert.equal(await page.getByLabel('Turn',{exact:true}).inputValue(),'0');
  assert.ok(!alignmentSubmitted.includes('name="camera"'));
  await page.getByRole('button',{name:'Rebuild materials',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('button[aria-label="Close materials"]:disabled'));
  assert.ok(reconstructionSubmitted.includes('name="reference"'));
  report.checks.library_explorer_browser_drops_validation_busy_and_camera_reset=true;
  await page.route('https://fixture.invalid/**',route=>route.abort());
  await urlDrop('text/uri-list','https://fixture.invalid/protected.png');
  await page.getByRole('alert').filter({hasText:'Save the image'}).waitFor();
  assert.equal(await selectedName.textContent(),'Reset camera.png');
  await referenceInput.setInputFiles({name:'Final reference.png',mimeType:'image/png',buffer:png});
  await page.getByText('Final reference.png',{exact:true}).waitFor();
  report.checks.blocked_browser_image_keeps_previous_reference=true;
  let releaseLibrary;holdLibraryRead=new Promise(resolve=>{releaseLibrary=resolve;});
  const pendingRead=page.waitForRequest(request=>request.url().includes('/media/file?'));
  await internalDrop(['library-one']);await pendingRead;
  assert.equal(await page.getByRole('button',{name:'Rebuild materials',exact:true}).isDisabled(),true);
  await referenceInput.setInputFiles({name:'Newer reference.png',mimeType:'image/png',buffer:png});
  await page.getByText('Newer reference.png',{exact:true}).waitFor();
  const finishedRead=page.waitForResponse(response=>response.url().includes('/media/file?'));
  releaseLibrary();holdLibraryRead=undefined;await finishedRead;
  // Await subsequent browser tasks so the older download/decoder has a chance to complete.
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  assert.equal(await selectedName.textContent(),'Newer reference.png');
  report.checks.newest_reference_wins_over_slow_library_read=true;
  await page.screenshot({path:resolve(output,'editor-desktop.png')});
  await page.setViewportSize({width:360,height:900});
  const bounds=await page.getByRole('complementary',{name:'Materials'}).boundingBox();
  assert.ok(bounds.x>=0&&bounds.x+bounds.width<=360);
  await page.screenshot({path:resolve(output,'editor-narrow.png')});
  await page.getByRole('button',{name:'Keep this version',exact:true}).click();
  assert.equal(await page.evaluate(()=>window.fixture.kept),1);
  assert.equal(await page.getByRole('complementary',{name:'Materials'}).count(),0);
  assert.deepEqual(report.errors,[]);
  report.checks.keep_and_narrow_layout=true;report.status='passed';
} catch(error){report.status='failed';report.error=String(error);throw error;}
finally{writeFileSync(resolve(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await new Promise(done=>server.close(done));}
console.log(JSON.stringify(report));
