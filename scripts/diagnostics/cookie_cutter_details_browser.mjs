// Actual editor/worker/Three/STL checks. CPU tracing uses the live managed API;
// AI error/late-response scenarios are intercepted to avoid duplicate inference.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output=resolve(process.argv[2]),reference=resolve(process.argv[3]),previewDesign=process.argv.includes('--preview-design');mkdirSync(output,{recursive:false});
const appRoot=resolve('genie3d-app'),fixtureId=join(appRoot,'src','__cookie_details.tsx').replaceAll('\\','/');
const fixture=`import React,{StrictMode,useState}from'react';import{createRoot}from'react-dom/client';import{CookieCutterWorkspace}from'./features/cookie-cutter/CookieCutterWorkspace';import{useProjectStore}from'./store/useProjectStore';import'./styles/globals.css';function Fixture(){const[open,setOpen]=useState(true);window.projectNow=()=>JSON.stringify(useProjectStore.getState());return open?<CookieCutterWorkspace onClose={()=>setOpen(false)}/>:<button onClick={()=>setOpen(true)}>Reopen</button>};createRoot(document.getElementById('root')).render(<StrictMode><Fixture/></StrictMode>);`;
const server=await createServer({configFile:false,root:appRoot,logLevel:'error',server:{host:'127.0.0.1',port:0},plugins:[{name:'cookie-details-fixture',resolveId(id){if(id==='/__cookie_details.tsx')return fixtureId;},load(id){if(id===fixtureId)return fixture;},configureServer(s){s.middlewares.use((req,res,next)=>{if(req.url!=='/')return next();res.setHeader('Content-Type','text/html');res.end('<html><body style="margin:0;background:#0b0d14"><div id="root"></div><script type="module" src="/@vite/client"></script><script type="module" src="/__cookie_details.tsx"></script></body></html>');});}}]});await server.listen();
const report={status:'running',checks:[],errors:[],exports:[]};let browser,page,mode='success',drawing,release;
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});page=await browser.newPage({viewport:{width:1360,height:960},acceptDownloads:true});page.on('pageerror',error=>report.errors.push(error.message));
  await page.route('http://127.0.0.1:8765/cookie-cutter/**',async route=>{
    if(route.request().url().endsWith('/trace')){const response=await route.fetch();drawing=await response.json();assert.equal(response.status(),200,JSON.stringify(drawing));return route.fulfill({response,json:drawing});}
    if(mode==='busy')return route.fulfill({status:409,json:{detail:'Another generation is still running.'}});
    if(mode==='invalid')return route.fulfill({json:{...drawing,paths:[{closed:false,points:[[Infinity,0],[2,2]]}]}});
    if(mode==='delayed')await new Promise(done=>release=done);
    try{return await route.fulfill({json:{...drawing,ai:true,model_id:'flux2-klein-4b'}});}catch{return;}
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`,{waitUntil:'domcontentloaded',timeout:120000});await page.getByRole('heading',{name:'Cookie cutter',exact:true}).waitFor();
  const baseline=await page.evaluate(()=>window.projectNow());
  const ready=()=>page.getByRole('button',{name:'Export STL',exact:true}).waitFor({state:'visible'}).then(()=>page.waitForFunction(()=>!Array.from(document.querySelectorAll('button')).find(b=>b.textContent==='Export STL')?.disabled,undefined,{timeout:60000}));
  if(previewDesign){
    const choose=page.waitForEvent('filechooser');await page.getByRole('button',{name:'Open design',exact:true}).click();await(await choose).setFiles(reference);await ready();
    await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));await page.locator('.cutter-preview').screenshot({path:join(output,'combined.png')});
    await page.getByLabel('Print part',{exact:true}).selectOption('stamp');await ready();await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));await page.locator('.cutter-preview').screenshot({path:join(output,'stamp.png')});
    assert.equal(await page.evaluate(()=>window.projectNow()),baseline);assert.deepEqual(report.errors,[]);report.checks.push('original unmodified design imported and actual worker/Three cutter and stamp captured');report.status='passed';
  }else{
  const choose=page.waitForEvent('filechooser');await page.getByRole('button',{name:'Choose image',exact:true}).click();await(await choose).setFiles(reference);
  await page.getByRole('button',{name:'Trace drawing & details',exact:true}).click();await page.getByLabel('Editable cookie impression lines',{exact:true}).waitFor();
  await ready();const count=await page.getByRole('button',{name:/^Detail stroke /}).count();assert.ok(count>=3);report.strokes=count;
  await page.screenshot({path:join(output,'details-drawing.png')});
  const line=page.getByRole('button',{name:'Detail stroke 1',exact:true});await line.focus();await page.keyboard.press('Delete');assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count-1);await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count);
  await page.getByRole('button',{name:'Detail stroke 1',exact:true}).focus();const handle=page.getByRole('button',{name:'Detail point 1',exact:true});const x=await handle.getAttribute('cx');await handle.focus();await page.keyboard.press('ArrowRight');assert.notEqual(await handle.getAttribute('cx'),x);await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await handle.getAttribute('cx'),x);
  await page.getByRole('button',{name:'Draw detail',exact:true}).click();const box=await page.getByLabel('Editable cookie impression lines',{exact:true}).boundingBox();const side=Math.min(box.width,box.height),left=box.x+(box.width-side)/2,top=box.y+(box.height-side)/2;await page.mouse.move(left+side*.4,top+side*.5);await page.mouse.down();await page.mouse.move(left+side*.5,top+side*.55,{steps:8});await page.mouse.up();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count+1);await page.getByRole('button',{name:'Finish drawing',exact:true}).click();await ready();
  report.checks.push('actual live CPU trace, open/closed inner lines, point editing, draw/remove and full-design undo');
  const download=async(kind)=>{const pending=page.waitForEvent('download');await page.getByRole('button',{name:'Export STL',exact:true}).click();const file=await pending;await file.saveAs(join(output,`${kind}.stl`));const data=readFileSync(join(output,`${kind}.stl`));const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];for(let p=84;p<data.length;p+=50)for(let v=0;v<3;v++)for(let k=0;k<3;k++){const x=data.readFloatLE(p+12+v*12+k*4);min[k]=Math.min(min[k],x);max[k]=Math.max(max[k],x);}report.exports.push({kind,dimensions:max.map((x,i)=>x-min[i]),bed:min[2],triangles:data.readUInt32LE(80)});return max[2]-min[2];};
  assert.equal(await download('combined'),16);await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();await page.screenshot({path:join(output,'combined-3d.png')});
  await page.getByLabel('Print part',{exact:true}).selectOption('stamp');await ready();assert.equal(await download('stamp'),5);await page.screenshot({path:join(output,'stamp-3d.png')});
  await page.getByLabel('Stamp relief',{exact:true}).fill('0');assert.equal(await page.getByRole('button',{name:'Export STL',exact:true}).isDisabled(),true);await page.getByLabel('Stamp relief',{exact:true}).fill('3');await ready();
  await page.getByLabel('Print part',{exact:true}).selectOption('outline');await ready();assert.equal(await download('outline'),16);await page.getByLabel('Print part',{exact:true}).selectOption('combined');await ready();
  report.checks.push('real WASM/Three combined, separate stamp and outer-only meshes, exact STL heights, invalid-setting export guard');
  const saved=page.waitForEvent('download');await page.getByRole('button',{name:'Save design',exact:true}).click();await(await saved).saveAs(join(output,'design.json'));
  const design=JSON.parse(readFileSync(join(output,'design.json')));assert.equal(design.details.paths.length,count+1);
  await page.waitForTimeout(500);await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();await page.getByRole('button',{name:'Reopen',exact:true}).click();await ready();await page.getByRole('button',{name:'Edit detail strokes',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count+1);
  // Reload a reference, then exercise failure retention and stale close guards.
  const again=page.waitForEvent('filechooser');await page.getByRole('button',{name:'Choose image',exact:true}).click();await(await again).setFiles(reference);await page.getByRole('button',{name:'Trace drawing & details',exact:true}).click();await ready();
  mode='busy';await page.getByRole('button',{name:'Prepare details',exact:true}).click();await page.getByRole('alert').filter({hasText:'still running'}).waitFor();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count);
  mode='invalid';await page.getByRole('button',{name:'Prepare details',exact:true}).click();await page.getByRole('alert').waitFor();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count);
  mode='success';await page.getByRole('button',{name:'Prepare details',exact:true}).click();await ready();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),count);
  await page.setViewportSize({width:480,height:900});await page.screenshot({path:join(output,'mobile-details.png')});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  mode='delayed';await page.getByRole('button',{name:'Prepare details',exact:true}).click();await page.getByText('Preparing cookie details…',{exact:true}).waitFor();await page.getByRole('button',{name:'Close cookie cutter',exact:true}).click();release?.();await page.waitForTimeout(250);assert.equal(await page.getByRole('dialog').count(),0);
  assert.equal(await page.evaluate(()=>window.projectNow()),baseline);assert.deepEqual(report.errors,[]);report.checks.push('design/draft reopen, AI busy/invalid/retry/late close guards, mobile layout and unchanged active project');report.status='passed';
  }
}catch(error){report.status='failed';report.error=String(error);await page?.screenshot({path:join(output,'failure.png')}).catch(()=>{});throw error;}
finally{writeFileSync(join(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await server.close();}
console.log(JSON.stringify(report));
