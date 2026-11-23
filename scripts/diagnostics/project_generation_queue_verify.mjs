// Actual App and callbacks, intercepted backend/native adapters; no live inference.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2] || 'output/verification/project-generation-queue-20261121');
mkdirSync(output, { recursive: true });
const root = resolve('genie3d-app'), id = join(root, 'src/__project_queue_fixture.tsx').replaceAll('\\', '/');
const fixture = `import React from 'react';import {createRoot} from 'react-dom/client';import App from './App';
import {projectSessions,useProjectSessions} from './features/projects/projectSessions';import {useProjectStore} from './store/useProjectStore';import {useDevStore} from './store/useDevStore';import {Scene,Mesh,BoxGeometry,MeshStandardMaterial} from 'three';import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js';
import {useProjectExplorer} from './store/useProjectExplorer';
import {reviewProjectSessionsBeforeClose} from './features/projects/closeSessions';
useDevStore.setState({legacyGeneration:false});window.fixture={manager:projectSessions,sessions:useProjectSessions,project:useProjectStore,explorer:useProjectExplorer,
reviewClose:reviewProjectSessionsBeforeClose,
async glb(){const scene=new Scene();scene.add(new Mesh(new BoxGeometry(),new MeshStandardMaterial()));const bytes=new Uint8Array(await new GLTFExporter().parseAsync(scene,{binary:true}));let binary='';for(const byte of bytes)binary+=String.fromCharCode(byte);return btoa(binary);},
async image(){const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d');x.fillStyle='#6090b0';x.fillRect(16,16,32,32);return new Promise(r=>c.toBlob(b=>r(new File([b],'fixture.png',{type:'image/png'}))));},
async startMesh(name){const f=await this.image();const p=useProjectStore.getState();p.setProjectName(name);p.setSourceAsset({file:f,url:URL.createObjectURL(f),byteSize:f.size});p.recordConceptIteration(f,URL.createObjectURL(f),undefined,undefined,'imported');p.updateConceptMask(useProjectStore.getState().activeConceptId,f,URL.createObjectURL(f));
void window.handlers.handleSegmentConfirm(f,false,{steps:30,guidance:6,octree_res:256,bas_relief:false,bas_relief_scale:.05,enhancement_mode:'none',integration_method:'wei_klette',wk_lambda:.5,wk_mu:.5,mesh_upscale:false,mesh_upscale_level:1,auto_displacement:false});}
};createRoot(document.getElementById('root')).render(<React.StrictMode><App/></React.StrictMode>);`;
const server = await createServer({ configFile: false, root, cacheDir: join(output,'vite-cache'), logLevel: 'error', server: { host: '127.0.0.1', port: 0, watch: null }, plugins: [{
  name: 'project-queue-fixture',
  resolveId(path) { if (path === '/__project_queue_fixture.tsx') return id; if (path === '@tauri-apps/api/event') return '\0queue-events'; },
  load(path) { if (path === id) return fixture; if (path === '\0queue-events') return 'export async function listen(){return ()=>{}};export async function emit(){};'; },
  transform(source, path) { if(path.replaceAll('\\','/').endsWith('/src/App.tsx')) return source.replace('// ── Render', 'window.handlers = { handleSegmentConfirm, handlePromptSubmit };\n  // ── Render'); },
  configureServer(instance) { instance.middlewares.use((req,res,next) => { if(req.url !== '/')return next();res.setHeader('Content-Type','text/html');res.end('<body style="margin:0;background:#080b12"><div id="root"></div><script type="module" src="/__project_queue_fixture.tsx"></script></body>'); }); },
}] });
const report = { status:'running',checks:[],errors:[],submissions:[],cancellations:[] };
const check = value => { report.checks.push(value); console.log(value); };
let browser, page, meshCount = 0, fixtureGlb;
const streams = new Map(), pendingText = [];
async function complete(job, error) {
  const routes = streams.get(job) || [];
  assert.ok(routes.length, `observer for ${job}`);
  await Promise.all(routes.map(route => route.fulfill({ contentType:'text/event-stream',body:`data: ${JSON.stringify({progress:1,done:true,error})}\n\n` }).catch(()=>{})));
}
try {
  await server.listen(); browser = await chromium.launch({ headless:true,channel:'msedge' });
  page = await browser.newPage({viewport:{width:1140,height:830}});
  page.on('pageerror', error => report.errors.push(error.message));
  await page.addInitScript(() => {
    localStorage.setItem('genie3d:document_preferences:v1',JSON.stringify({dock:false,history:false,width:380}));
    window.isTauri=false;
    window.__TAURI_INTERNALS__={metadata:{currentWindow:{label:'main'},currentWebview:{label:'main'}},transformCallback:()=>1,
      invoke:async cmd=>cmd==='backend_status'?{phase:'running'}:cmd==='detect_slicers'?[]:cmd.endsWith('is_maximized')?false:null};
  });
  await page.route('https://fonts.googleapis.com/**', route=>route.abort());
  await page.route('http://127.0.0.1:8765/**',async route=>{
    const path=new URL(route.request().url()).pathname;
    if(path==='/generate') { const job=`mesh-${++meshCount}`;report.submissions.push({path,job,body:route.request().postData()});return route.fulfill({json:{job_id:job}}); }
    if(path==='/text2image') {report.submissions.push({path,body:route.request().postData()});pendingText.push(route);return;}
    if(path.startsWith('/status/')) {const job=path.split('/').at(-1);streams.set(job,[...(streams.get(job)||[]),route]);return;}
    if(path.endsWith('/cancel')) {report.cancellations.push(path);return route.fulfill({json:{status:'CANCELLING'}});}
    if(path.startsWith('/download/')) return route.fulfill({status:200,contentType:'model/gltf-binary',body:fixtureGlb});
    if(path==='/generation/availability') return route.fulfill({json:{available:true,simultaneous:false,reason:''}});
    if(path==='/segment_sam2') throw Error('Unexpected segmentation; fixture uses saved cutouts');
    const value=path==='/boot_status'?{progress:100,status:'Ready'}:path==='/health'?{status:'ok',lifecycle_state:'IDLE'}
      :path==='/setup/status'?{phase:'ready'}:path==='/hardware'?{tier:'High',gpu:{name:'Fixture',vram_total:8192,vram_used:0},ram:{total:32,used:4}}
      :path==='/models/preflight'?{models:[],total_vram_mb:8192}:path==='/materials/capabilities'?{ready:false}
      :{items:[],projects:[],groups:[],models:[],count:0,status:'ok'};
    return route.fulfill({json:value});
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`,{waitUntil:'domcontentloaded',timeout:120000});
  await page.waitForFunction(()=>window.handlers && window.fixture.manager.active());
  fixtureGlb=Buffer.from(await page.evaluate(()=>window.fixture.glb()),'base64');
  await page.waitForTimeout(2400);
  await page.evaluate(()=>window.fixture.startMesh('Project A'));
  await page.waitForFunction(()=>window.fixture.manager.active().workspace.jobId==='mesh-1');
  const a=await page.evaluate(()=>window.fixture.manager.active().id);
  await page.keyboard.press('Control+b'); await page.waitForTimeout(350);
  await page.locator('.navigation-underlay .project-generation-spinner').waitFor();
  check('Running project appears before its first result with a compact sidebar spinner');
  const fresh=page.locator('.navigation-underlay').getByRole('button',{name:'New project',exact:true});
  await fresh.click();
  const menu=page.getByRole('menu',{name:'Generation scheduling'});
  await menu.waitFor();
  assert.equal(await menu.getByRole('menuitem',{name:/Simultaneous generation/}).getAttribute('aria-disabled'),'true');
  const choice=menu.getByRole('menuitem',{name:/Queue after all/});
  assert.equal(await choice.evaluate(el=>el===document.activeElement),true);
  await page.screenshot({path:join(output,'scheduling-menu.png')});
  await page.keyboard.press('Escape');assert.equal(await fresh.evaluate(el=>el===document.activeElement),true);
  await fresh.click();await choice.click();
  await page.waitForFunction(a=>window.fixture.manager.active().id!==a,a);
  const b=await page.evaluate(()=>window.fixture.manager.active().id);
  assert.deepEqual(report.cancellations,[]);
  assert.equal(await page.getByRole('textbox',{name:'Describe your idea',exact:true}).isEnabled(),true);
  check('New project opens immediately; old job is preserved; queue choice has keyboard default/Escape focus return');
  await page.getByRole('textbox',{name:'Describe your idea',exact:true}).fill('Project B reference');
  await page.getByRole('textbox',{name:'Describe your idea',exact:true}).press('Enter');
  await page.waitForFunction(()=>window.fixture.manager.active().status==='queued');
  assert.equal(report.submissions.length,1);
  await page.locator('.project-generation-hold').waitFor();
  const queue=page.locator('.navigation-underlay').getByRole('button',{name:/Queue/});
  await queue.click(); await page.screenshot({path:join(output,'project-b-on-hold.png')});
  check('Submitted B inputs stay on hold; no generation request is sent while A owns the lease; Queue appears below New project');
  const oldStreamCount=streams.get('mesh-1').length;
  await Promise.all(streams.get('mesh-1').map(route=>route.abort().catch(()=>{})));
  await page.waitForTimeout(350);
  assert.equal(report.submissions.length,1);
  assert.equal(await page.evaluate(a=>window.fixture.manager.get(a).status,a),'running');
  for(let retry=0;retry<35&&streams.get('mesh-1').length===oldStreamCount;retry++)await page.waitForTimeout(200);
  assert.ok(streams.get('mesh-1').length>oldStreamCount);
  check('Dropped progress connections retain the running lease; the session observer reconnects before any queued work starts');
  await complete('mesh-1');
  await page.waitForFunction(({a,b})=>window.fixture.manager.get(a).project.getState().meshVersionsCount===1&&window.fixture.manager.get(b).status==='running',{a,b});
  await page.waitForFunction(()=>window.fixture.manager.active().workspace.isGeneratingConcept===true);
  assert.equal(await page.evaluate(()=>window.fixture.project.getState().meshVersionsCount),0);
  assert.equal(report.submissions.filter(entry=>entry.path==='/text2image').length,1);
  assert.equal(await page.evaluate(()=>window.fixture.project.getState().projectName),'Project B reference');
  assert.equal(await queue.count(),0);
  check('A completes into A history while B stays visible; B starts automatically after handoff; empty Queue disappears');
  await fresh.click();await choice.click();
  const c=await page.evaluate(()=>window.fixture.manager.active().id);
  await page.getByRole('textbox',{name:'Describe your idea',exact:true}).fill('Project C cancelled');await page.getByRole('textbox',{name:'Describe your idea',exact:true}).press('Enter');
  await page.waitForFunction(()=>window.fixture.manager.active().status==='queued');
  await page.locator('.project-generation-hold').getByRole('button',{name:'Cancel queued generation'}).click();
  await page.waitForFunction(()=>window.fixture.manager.active().status==='idle');
  assert.equal(report.submissions.filter(entry=>entry.path==='/text2image').length,1);
  assert.deepEqual(report.cancellations,[]);
  check('Cancelling queued C retains its project and never cancels B or sends C to the backend');
  await page.getByRole('textbox',{name:'Describe your idea',exact:true}).fill('Retained composer draft');
  const png=await page.evaluate(async()=>{const file=await window.fixture.image();const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(const byte of bytes)binary+=String.fromCharCode(byte);return btoa(binary);});
  await pendingText[0].fulfill({json:{image_b64:png}});
  await page.waitForFunction(b=>window.fixture.manager.get(b).project.getState().conceptIterationsCount===1,b);
  assert.equal(await page.evaluate(()=>window.fixture.project.getState().conceptIterationsCount),0);
  assert.equal(await page.evaluate(()=>window.fixture.manager.active().id),c);
  check('Reference generation also finishes into its originating background project without changing the visible composer');
  await page.locator('.navigation-underlay .project-session-row').filter({hasText:'Project A'}).click();
  await page.waitForFunction(a=>window.fixture.sessions.getState().activeId===a,a);
  assert.equal(await page.evaluate(()=>window.fixture.project.getState().meshVersionsCount),1);
  let ready=false;
  for(let attempt=0;attempt<50&&!ready;attempt++){
    ready=await page.evaluate(async()=>{try{const read=window.fixture.project.getState().activeMeshBlobSupplier;return !!read&&(await read()).size>0;}catch{return false;}});
    if(!ready)await page.waitForTimeout(100);
  }
  assert.equal(ready,true,'loaded viewport supplier');
  await page.locator('.navigation-underlay .project-session-row').filter({hasText:'Retained composer draft'}).click();
  await page.waitForTimeout(400);
  await page.waitForFunction(c=>window.fixture.sessions.getState().activeId===c,c,{timeout:2000});
  assert.equal(await page.getByRole('textbox',{name:'Describe your idea',exact:true}).inputValue(),'Retained composer draft');
  check('Session return restores the originating history and the other project’s composer draft');
  // Keep a synthetic reference running while inspecting the scheduling menu.
  await page.evaluate(()=>{void window.handlers.handlePromptSubmit('Narrow menu fixture');});
  await page.waitForFunction(()=>window.fixture.manager.active().status==='running');
  await page.setViewportSize({width:390,height:700});
  await fresh.click();await menu.waitFor();
  const bounds=await menu.boundingBox();assert.ok(bounds.x>=0&&bounds.x+bounds.width<=390&&bounds.y>=0&&bounds.y+bounds.height<=700);
  await page.screenshot({path:join(output,'scheduling-menu-narrow.png')});await page.keyboard.press('Escape');
  check('Scheduling menu stays inside a narrow viewport');
  await page.setViewportSize({width:1140,height:830});
  await page.evaluate(()=>{for(const session of window.fixture.sessions.getState().sessions){session.project.setState({projectFilePath:session.id+'.genie3d',isDirty:false});window.fixture.manager.setWorkspace(session.id,previous=>({...previous,composerPrompt:undefined}));}window.fixture.closeResult=null;window.fixture.reviewClose().then(result=>window.fixture.closeResult=result);});
  const closeGuard=page.getByRole('alertdialog');await closeGuard.getByRole('heading',{name:'Stop generation and close?'}).waitFor();
  assert.equal(await closeGuard.getByRole('button',{name:'Save & Close',exact:true}).count(),0);
  await page.screenshot({path:join(output,'close-with-generation.png')});
  await closeGuard.getByRole('button',{name:'Keep app open',exact:true}).click();
  await page.waitForFunction(()=>window.fixture.closeResult===false);
  assert.equal(await page.evaluate(()=>window.fixture.manager.active().status),'running');
  check('Existing close guard uses explicit stop/keep controls and cancellation preserves running and queued work');
  assert.deepEqual(report.errors,[]);
  report.status='PASS';
} catch(error) {report.status='FAIL';report.failure=String(error);await page?.screenshot({path:join(output,'failure.png')});throw error;}
finally {writeFileSync(join(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await server.close();}
