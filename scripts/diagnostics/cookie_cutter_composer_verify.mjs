// Actual first-screen DropZone + cutter editor under Strict Mode; isolated API fixtures by default.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium }=createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output=resolve(process.argv[2]),realPrompt=process.argv.includes('--real-prompt');mkdirSync(output,{recursive:false});
const appRoot=resolve('genie3d-app'),fixtureId=join(appRoot,'src','__cutter_composer.tsx').replaceAll('\\','/');
const fixture=`import React,{useState}from'react';import{createRoot}from'react-dom/client';import{DropZone}from'./components/DropZone';import{CookieCutterWorkspace}from'./features/cookie-cutter/CookieCutterWorkspace';import{useProjectStore}from'./store/useProjectStore';import{useMediaLibraryStore}from'./store/useMediaLibraryStore';import{useDevStore}from'./store/useDevStore';import'./styles/globals.css';useDevStore.setState({legacyGeneration:false});
window.routes=[];window.imports=[];useMediaLibraryStore.setState({importFiles:async files=>{window.imports.push(files.map(f=>f.name));return[];}});window.projectNow=()=>JSON.stringify(useProjectStore.getState());
function Fixture(){const[tool,setTool]=useState(null),[open,setOpen]=useState(false),[input,setInput]=useState(),[normal,setNormal]=useState([]),[batch,setBatch]=useState([]),[cookie,setCookie]=useState([]);return <div style={{position:'fixed',inset:0}}>{open&&<CookieCutterWorkspace initialInput={input} onClose={()=>setOpen(false)}/>}<div style={{visibility:open?'hidden':undefined}} inert={open}><DropZone isIntro={false} initialStagedFiles={normal} onStagedFilesChange={setNormal} initialBatchFiles={batch} onBatchFilesChange={setBatch} batchSelected={tool==='batch'} onSelectBatch={()=>setTool('batch')} onClearBatch={()=>setTool(null)} onOpenBatch={files=>window.routes.push({kind:'batch-image',names:files.map(f=>f.name)})} cookieCutterSelected={tool==='cookie'} initialCookieCutterFiles={cookie} onCookieCutterFilesChange={setCookie} onSelectCookieCutter={()=>setTool('cookie')} onClearCookieCutter={()=>setTool(null)} onOpenCookieCutter={value=>{setInput(value);setOpen(true);}} onImageDropped={file=>window.routes.push({kind:'single',name:file.name})} onMultipleImages={files=>window.routes.push({kind:'multi',names:files.map(f=>f.name)})} onPromptSubmit={prompt=>window.routes.push({kind:'normal-prompt',prompt})}/></div></div>};const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<React.StrictMode><Fixture/></React.StrictMode>);`;
const server=await createServer({configFile:false,root:appRoot,logLevel:'error',server:{host:'127.0.0.1',port:0,watch:{ignored:['**/src-tauri/**']}},plugins:[{name:'cutter-composer-fixture',resolveId(id){if(id==='/__cutter_composer.tsx')return fixtureId;},load(id){if(id===fixtureId)return fixture;},configureServer(instance){instance.middlewares.use((req,res,next)=>{if(req.url!=='/')return next();res.setHeader('Content-Type','text/html');res.end('<html><body style="margin:0;background:#080b12"><div id="root"></div><script type="module" src="/@vite/client"></script><script type="module" src="/__cutter_composer.tsx"></script></body></html>');});}}]});await server.listen();
const report={status:'running',real_prompt:realPrompt,errors:[],checks:[],prompts:[],unexpected:[]};let browser,page;
const models=['4b','9b'].map((size,i)=>({id:`flux2-klein-${size}`,name:`FLUX test ${size}`,is_installed:true,status:'Comfortable',status_message:'Ready',tier:'Balanced',tested_vram_mb:4096,adapter_available:true,manifest:{model:{role:'text_to_reference'},capabilities:{text_to_image:true},hardware_profile:{precision:'fp16'}}}));
models.push({...models[0],id:'shape-only',name:'Shape model',manifest:{capabilities:{text_to_image:false,single_image_to_mesh:true}}});
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});page.on('pageerror',e=>report.errors.push(e.message));
  let png,mode='success',release;
  await page.route('http://127.0.0.1:8765/**',async route=>{
    const path=new URL(route.request().url()).pathname;
    if(path==='/models/preflight')return route.fulfill({json:{models,total_vram_mb:8192}});
    if(path==='/text2image'){
      const body=route.request().postDataBuffer().toString('utf8');report.prompts.push(body);
      if(mode==='real')return route.continue();
      if(mode==='busy')return route.fulfill({status:409,json:{error:'Another image or mesh generation is still running.'}});
      if(mode==='invalid')return route.fulfill({json:{image_b64:btoa('invalid image')}});
      if(mode==='delayed')await new Promise(done=>release=done);
      try{return await route.fulfill({json:{image_b64:png,model_id:'flux2-klein-9b'}});}catch{ return; }
    }
    if(path==='/library_fixture.png')return route.fulfill({contentType:'image/png',body:Buffer.from(png,'base64')});
    report.unexpected.push(path);return route.fulfill({json:{}});
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`,{waitUntil:'domcontentloaded',timeout:120000});
  const selectCookie=async()=>{const button=page.getByRole('button',{name:'Tools',exact:true});if(await button.count())await button.click();else await page.getByRole('button',{name:'Batch processing',exact:true}).click();await page.getByRole('menuitemcheckbox',{name:'Cookie cutter',exact:true}).click();};
  await selectCookie();await page.getByRole('button',{name:'Clear Cookie cutter selection',exact:true}).waitFor();assert.equal(await page.getByRole('dialog').count(),0);
  await page.getByText('Drop an image or describe your cookie cutter',{exact:true}).waitFor();await page.getByRole('button',{name:/Cookie cutter image model/}).click();assert.equal(await page.getByText('Shape model',{exact:true}).count(),0);assert.equal(await page.getByText('Instructions',{exact:true}).count(),0);await page.getByText('FLUX test 9b',{exact:true}).click();
  await page.getByText('MODEL',{exact:true}).waitFor({state:'hidden'});await page.screenshot({path:join(output,'first-screen-cookie-cutter.png')});
  const baseline=await page.evaluate(()=>window.projectNow());
  const waitForPreparedEditor=async()=>{
    const editor=page.getByRole('dialog',{name:'Cookie cutter',exact:true});await editor.waitFor();
    await page.waitForFunction(()=>document.querySelectorAll('.cutter-tabs button')[1]?.disabled===false);
    assert.equal(await editor.getByRole('heading',{name:'Start with an image',exact:true}).count(),0);
    assert.equal(await editor.getByRole('button',{name:'Choose image',exact:true}).count(),0);
    assert.equal(await editor.getByRole('button',{name:'Open design',exact:true}).count(),0);
    assert.equal(await editor.locator('.cutter-source').count(),0);
    assert.equal(await editor.getByRole('button',{name:'Extract subject with AI',exact:true}).isEnabled(),true);
    await editor.getByRole('heading',{name:'Image preparation',exact:true}).waitFor();
  };

  png=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');x.fillStyle='white';x.fillRect(0,0,256,256);x.fillStyle='black';x.beginPath();x.arc(128,128,85,0,Math.PI*2);x.fill();return c.toDataURL('image/png').split(',')[1];});
  const file={name:'circle.png',mimeType:'image/png',buffer:Buffer.from(png,'base64')};
  const picker=page.waitForEvent('filechooser');await page.getByRole('button',{name:'Choose image for cookie cutter',exact:true}).click();await(await picker).setFiles(file);
  await page.getByRole('button',{name:'Create cookie cutter from image',exact:true}).waitFor();await page.waitForFunction(()=>!document.querySelector('button[aria-label="Create cookie cutter from image"]')?.disabled);
  await page.getByRole('button',{name:'Create cookie cutter from image',exact:true}).click();await page.getByRole('dialog').waitFor();await waitForPreparedEditor();assert.equal(report.prompts.length,0);assert.deepEqual(await page.evaluate(()=>window.imports),[]);assert.deepEqual(await page.evaluate(()=>window.routes),[]);assert.equal(await page.evaluate(()=>window.projectNow()),baseline);
  await page.screenshot({path:join(output,'image-handoff-editor.png')});await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();report.checks.push('selection stays in composer, image model selectable in normal mode, file picker hands off without project/media/3D mutation');
  // Drop replaces this tool's image, multiple-file drop preserves the last valid choice.
  const dropTarget=page.locator('[data-genie-omnibox] [role="presentation"]').first();
  const transfer=await page.evaluateHandle(value=>{const d=new DataTransfer();d.items.add(new File([Uint8Array.from(atob(value),c=>c.charCodeAt(0))],'dropped.png',{type:'image/png'}));return d;},png);
  await dropTarget.dispatchEvent('drop',{dataTransfer:transfer});await transfer.dispose();await page.locator('[data-genie-omnibox]').getByRole('img').filter({hasNot:page.locator('nothing')}).first().waitFor();
  await page.waitForFunction(()=>!document.querySelector('button[aria-label="Create cookie cutter from image"]')?.disabled);
  await page.getByRole('button',{name:'Create cookie cutter from image',exact:true}).click();await waitForPreparedEditor();await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();
  const multiple=await page.evaluateHandle(value=>{const d=new DataTransfer();for(const name of ['one.png','two.png'])d.items.add(new File([Uint8Array.from(atob(value),c=>c.charCodeAt(0))],name,{type:'image/png'}));return d;},png);await dropTarget.dispatchEvent('drop',{dataTransfer:multiple});await multiple.dispose();await page.getByRole('alert').filter({hasText:'one image'}).waitFor();
  // Clipboard file path uses the same staged intake.
  await page.evaluate(value=>{const d=new DataTransfer();d.items.add(new File([Uint8Array.from(atob(value),c=>c.charCodeAt(0))],'pasted.png',{type:'image/png'}));window.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}));},png);await page.waitForFunction(()=>!document.querySelector('button[aria-label="Create cookie cutter from image"]')?.disabled);await page.getByRole('button',{name:'Create cookie cutter from image',exact:true}).click();await waitForPreparedEditor();await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();report.checks.push('drop, replacement, multiple-file rejection and paste route to cutter');
  // Clear selection returns to independent normal staging; returning restores cutter staging.
  await page.getByRole('button',{name:'Clear Cookie cutter selection',exact:true}).click();await selectCookie();await page.getByRole('button',{name:'Create cookie cutter from image',exact:true}).waitFor();
  const remove=page.getByRole('button',{name:'Remove pasted.png',exact:true});await remove.click();
  const textarea=page.locator('textarea');await textarea.fill('friendly fox');const before=report.prompts.length;await textarea.press('Enter');await page.getByRole('dialog').waitFor();await page.getByText('Image generated. Review the outline before exporting.',{exact:true}).waitFor();await waitForPreparedEditor();
  assert.equal(report.prompts.length,before+1,'Strict Mode must admit one generation only');assert.ok(report.prompts.at(-1).includes('name="model_id"\r\n\r\nflux2-klein-9b'));assert.ok(report.prompts.at(-1).includes('name="enable_view_optimizer"\r\n\r\nfalse'));assert.equal(await page.evaluate(()=>window.projectNow()),baseline);assert.deepEqual(await page.evaluate(()=>window.routes),[]);assert.deepEqual(await page.evaluate(()=>window.imports),[]);
  await page.screenshot({path:join(output,'prompt-handoff-editor.png')});await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();report.checks.push('prompt Enter uses selected model, one Strict Mode submission, generated image becomes validated cutter without normal pipeline');
  mode='busy';await textarea.press('Enter');await page.getByRole('alert').filter({hasText:'still running'}).waitFor();mode='success';await page.getByRole('button',{name:'Generate again',exact:true}).click();await page.getByText('Image generated. Review the outline before exporting.',{exact:true}).waitFor();await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();
  mode='invalid';await textarea.press('Enter');await page.getByRole('alert').waitFor();assert.equal(await page.getByRole('button',{name:'Generate again',exact:true}).isEnabled(),true);await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();
  mode='delayed';const pending=report.prompts.length;await textarea.press('Enter');await page.waitForFunction(()=>document.querySelector('.cutter-status')?.textContent.includes('Generating cutter image'));await page.waitForTimeout(100);assert.equal(report.prompts.length,pending+1);await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();release?.();mode='success';await page.waitForTimeout(200);assert.equal(await page.getByRole('dialog').count(),0);report.checks.push('hardware-busy retry, invalid image recovery and closed-editor late response suppression');
  await textarea.fill('');await page.getByRole('button',{name:'Cookie cutter',exact:true}).click();await page.getByRole('menuitemcheckbox',{name:'Batch processing',exact:true}).click();await page.getByRole('button',{name:'Clear Batch processing selection',exact:true}).waitFor();await textarea.fill('three stars');await textarea.press('Enter');await page.getByRole('menu',{name:'Batch prompt options',exact:true}).waitFor();assert.deepEqual(await page.evaluate(()=>window.routes),[]);await textarea.fill('');
  await page.getByRole('button',{name:'Clear Batch processing selection',exact:true}).click();await selectCookie();await page.setViewportSize({width:480,height:900});await page.screenshot({path:join(output,'mobile-composer.png')});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));report.checks.push('mutually exclusive Batch/cutter pills, Batch prompt choice, responsive first-screen layout');
  if(realPrompt){
    await page.setViewportSize({width:1280,height:900});await page.getByRole('button',{name:/Cookie cutter image model/}).click();await page.getByText('FLUX test 4b',{exact:true}).click();await page.getByText('MODEL',{exact:true}).waitFor({state:'hidden'});
    mode='real';await textarea.fill('a simple five-pointed star');const before=report.prompts.length,responsePromise=page.waitForResponse(r=>r.url().endsWith('/text2image'),{timeout:300000});await textarea.press('Enter');const response=await responsePromise,body=await response.json();report.real_status=response.status();report.real_model=body.model_id;
    assert.equal(response.status(),200,body.error);assert.equal(report.prompts.length,before+1);assert.equal(body.model_id,'flux2-klein-4b');writeFileSync(join(output,'real-generated-image.png'),Buffer.from(body.image_b64,'base64'));
    await page.getByText('Image generated. Review the outline before exporting.',{exact:true}).waitFor({timeout:30000});await page.waitForFunction(()=>!document.querySelector('button.btn-primary')?.disabled,{timeout:30000});
    await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();await page.screenshot({path:join(output,'real-prompt-cutter.png')});report.checks.push('actual local FLUX4B prompt → returned PNG → traced outline → watertight cutter/Three preview');
    assert.deepEqual(await page.evaluate(()=>window.imports),[]);await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();
  }
  assert.deepEqual(report.errors,[]);assert.deepEqual(report.unexpected,[]);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);if(page){report.buttons=await page.locator('button').evaluateAll(nodes=>nodes.map(n=>({text:n.textContent,label:n.getAttribute('aria-label'),role:n.getAttribute('role')}))).catch(()=>[]);await page.screenshot({path:join(output,'failure.png')}).catch(()=>{});}throw error;}
finally{writeFileSync(join(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await server.close();}
console.log(JSON.stringify({status:report.status,checks:report.checks,errors:report.errors,prompt_requests:report.prompts.length}));
