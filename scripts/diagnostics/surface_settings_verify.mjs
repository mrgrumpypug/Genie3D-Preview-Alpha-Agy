import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {resolve,join} from 'node:path';
import {mkdirSync,writeFileSync} from 'node:fs';
import {createServer} from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const{chromium}=createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output=resolve(process.argv[2]);mkdirSync(output,{recursive:false});
const root=resolve('genie3d-app'),id=join(root,'src/__surface_settings.tsx').replaceAll('\\','/');
const fixture=`import React,{useRef,useState}from'react';import{createRoot}from'react-dom/client';import{useGenerationSettings,generationParameters}from'./components/useGenerationSettings';import{GenerationSettingsControls}from'./components/GenerationSettingsControls';import{FusionSettingsControls}from'./components/FusionSettingsControls';import{BatchWorkspace}from'./features/batch/BatchWorkspace';import'./styles/globals.css';
function Fixture(){const settings=useGenerationSettings(),ref=useRef(null),[mode,setMode]=useState('single');window.parameters=()=>generationParameters(settings);return <><nav>{['single','fusion','batch'].map(value=><button key={value} onClick={()=>setMode(value)}>{value} fixture</button>)}</nav><main style={{padding:20,width:440,maxWidth:'100%',margin:'auto'}}>{mode==='single'?<GenerationSettingsControls settings={settings} optionsSectionRef={ref} adjustScrollToFit={()=>{}} checkScroll={()=>{}} handleToggleMeshUpscale={()=>{}} handleToggleBasRelief={()=>{}} showWarning={false}/>:mode==='fusion'?<FusionSettingsControls settings={settings} photos={[]} applyToAll={true} setApplyToAll={()=>{}} overrides={{}} setOverride={()=>{}} legacy={false} fusion25={false} setFusion25={()=>{}}/>:<BatchWorkspace initialGroupId={null} onClose={()=>setMode('single')} onGroupChange={()=>{}} onNotify={()=>{}}/>}</main></>};const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const server=await createServer({root,configFile:false,logLevel:'error',server:{host:'127.0.0.1',port:0},plugins:[{name:'surface-settings',resolveId(name){if(name==='/__surface_settings.tsx')return id},load(name){if(name===id)return fixture},configureServer(s){s.middlewares.use((req,res,next)=>{if(req.url!=='/')return next();res.setHeader('Content-Type','text/html');res.end('<html><body><div id="root"></div><script type="module" src="/@vite/client"></script><script type="module" src="/__surface_settings.tsx"></script></body></html>')})}}]});await server.listen();
const report={status:'running',checks:[],errors:[]};let browser,available=true,batch;
try{
 browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage({viewport:{width:1250,height:1000}});page.on('pageerror',e=>report.errors.push(e.message));
 await page.route('http://127.0.0.1:8765/**',async route=>{const path=new URL(route.request().url()).pathname;
 if(path==='/surfaces/capabilities')return route.fulfill({json:{available,reason:available?null:'Missing qualified fixture worker'}});
 if(path==='/hardware')return route.fulfill({json:{tier:'Medium'}});
 if(path==='/materials/capabilities')return route.fulfill({json:{}});
 if(path==='/batches'&&route.request().method()==='POST'){batch=route.request().postDataJSON();return route.fulfill({status:409,json:{detail:'Fixture stopped before inference'}})}
 if(path==='/batches')return route.fulfill({json:{groups:[]}});
 if(path==='/batches/capacity')return route.fulfill({json:{recommended_workers:1,estimated_capacity:1,ram_free_mb:6000,devices:[],message:'Fixture capacity'}});
 return route.fulfill({json:{}});
 });
 await page.goto(`http://127.0.0.1:${server.httpServer.address().port}`,{waitUntil:'domcontentloaded',timeout:60000});
 const surface=()=>page.getByRole('switch',{name:'Surface finish',exact:true}),cad=()=>page.getByRole('switch',{name:'CADFit',exact:true});
 await surface().click();assert.equal(await cad().getAttribute('aria-checked'),'false');
 await page.getByText('Surface options',{exact:true}).click();await page.getByLabel('Finish strength',{exact:true}).press('End');for(let i=0;i<8;i++)await page.getByLabel('Finish strength',{exact:true}).press('ArrowLeft');await page.getByLabel('Detail preservation',{exact:true}).press('End');await page.getByLabel('Detail preservation',{exact:true}).press('ArrowLeft');await page.getByLabel('Detail preservation',{exact:true}).press('ArrowLeft');
 assert.deepEqual(await page.evaluate(()=>window.parameters().surface_finish_options),{version:1,strength:.6,detail:.9});
 await cad().click();assert.equal(await surface().getAttribute('aria-checked'),'false');report.checks.push('actual single settings toggle, sliders, generation parameters and exclusive CADFit');
 await page.getByRole('button',{name:'fusion fixture',exact:true}).click();await page.getByText('Pipeline options',{exact:true}).click();await surface().click();assert.equal(await cad().getAttribute('aria-checked'),'false');
 assert.equal(await page.evaluate(()=>window.parameters().surface_finish),true);
 available=false;await page.evaluate(()=>window.dispatchEvent(new Event('genie3d:api-reconnected')));await page.getByText('Missing qualified fixture worker',{exact:true}).waitFor();await surface().click();assert.equal(await surface().isDisabled(),true);
 report.checks.push('actual Fusion shared settings, backend reconnect readiness and unavailable toggle');
 available=true;await page.getByRole('button',{name:'batch fixture',exact:true}).click();await surface().click();await page.getByLabel('CADFit finishing',{exact:true}).check();assert.equal(await surface().getAttribute('aria-checked'),'false');await surface().click();assert.equal(await page.getByLabel('CADFit finishing',{exact:true}).isChecked(),false);
 await page.getByRole('button',{name:'Prompts',exact:true}).click();await page.getByLabel('Prompts',{exact:true}).fill('A machined spacer');await page.getByRole('button',{name:'Create group & start',exact:true}).click();await page.getByRole('alert').filter({hasText:'Fixture stopped before inference'}).waitFor();assert.equal(batch.settings.surface_finish,true);assert.equal(batch.settings.cadfit,false);assert.equal(batch.settings.generate_texture,false);
 await page.screenshot({path:join(output,'batch-settings.png')});report.checks.push('actual batch settings exclusivity and JSON request; no inference started');
 await page.evaluate(()=>window.unmount());assert.deepEqual(report.errors,[]);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);throw error}
finally{writeFileSync(join(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await server.close()}
console.log(JSON.stringify(report));
