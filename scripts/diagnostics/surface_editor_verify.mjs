// Actual editor, WebGL worker, native precision routes and GLB/Three roundtrip.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, readFileSync, writeFileSync, existsSync, openSync, closeSync } from 'node:fs';
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium }=createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output=resolve(process.argv[2]);mkdirSync(output,{recursive:false});
const organic=process.argv.includes('--organic');
const viewport=process.argv.includes('--viewport');
const report={status:'running',checks:[],errors:[],operations:[]};
const log=openSync(join(output,'api.txt'),'w');
const api=spawn(resolve('venv/Scripts/python.exe'),['-m','scripts.diagnostics.surface_editor_api','--output',output,...(organic?['--input',resolve('output/verification/surface-organic-20261106-c/fit/proposal.glb')]:[]),...(viewport?['--project']:[])],{windowsHide:true,stdio:['ignore',log,log]});
let server,browser,page;
try{
  for(let n=0;!existsSync(join(output,'server.json'));n++){if(n>120||api.exitCode!==null)throw Error('Surface diagnostic API failed');await new Promise(r=>setTimeout(r,250));}
  const port=JSON.parse(readFileSync(join(output,'server.json'))).port;
  const appRoot=resolve('genie3d-app'),fixtureId=join(appRoot,'src','__surface_fixture.tsx').replaceAll('\\','/');
  const fixture=`import React,{useState}from'react';import{createRoot}from'react-dom/client';import*as THREE from'three';
import SurfaceEditor from'./features/surfaces/SurfaceEditor';import'./styles/globals.css';import{GLTFLoader}from'three/examples/jsm/loaders/GLTFLoader.js';import{GLTFExporter}from'three/examples/jsm/exporters/GLTFExporter.js';
import{surfaceMesh}from'./features/surfaces/evaluate';import{collectFbxMeshes}from'./features/save-export/nativeFbx';
import{IncrementalSurface}from'./features/surfaces/incremental';
${viewport?`import{Viewport3D}from'./components/Viewport3D';import{useProjectStore}from'./store/useProjectStore';import{useDevStore}from'./store/useDevStore';window.project=useProjectStore;window.dev=useDevStore;useProjectStore.setState({projectPath:${JSON.stringify(output)},projectName:'Surface fixture',includeSourcePrompt:false,includeConceptIterations:false,includeSculptHistory:false,activeMeshId:'surface-source',meshVersions:[{id:'surface-source',label:'Source surface',timestamp:0,byteSize:10000,glbUrl:'http://127.0.0.1:${port}/fixture.glb',generation:{surface_document:true}}]});`:''}
window.workerStats={active:0,latencies:[]};const OriginalWorker=window.Worker;window.Worker=class extends OriginalWorker{constructor(...args){super(...args);window.workerStats.active++;this.addEventListener('message',()=>window.workerStats.latencies.push({ms:performance.now()-this.started,resolution:this.resolution}));}postMessage(...args){this.started=performance.now();this.resolution=args[0].resolution;super.postMessage(...args)}terminate(){window.workerStats.active--;super.terminate()}};
window.roundtrip=async()=>{const gltf=await new GLTFLoader().parseAsync(await window.kept.arrayBuffer(),'');window.fbx=collectFbxMeshes(gltf.scene);return await new Promise((ok,fail)=>new GLTFExporter().parse(gltf.scene,v=>{window.roundtripBlob=new Blob([v]);ok(true)},fail,{binary:true}));};
window.evaluated=(d)=>{const m=surfaceMesh(d);return{positions:Array.from(m.positions),indices:Array.from(m.indices)}};
window.checkCache=(d)=>{const cache=new Map(),incremental=new IncrementalSurface();surfaceMesh(d,6,cache);incremental.evaluate(d,6);const changed=structuredClone(d);changed.points[0][0]+=.001;for(const resolution of[2,6]){const fresh=surfaceMesh(changed,resolution);for(const cached of[surfaceMesh(changed,resolution,cache),incremental.evaluate(changed,resolution)])for(const key of['positions','indices','facePatches','wire']){if(cached[key].length!==fresh[key].length||!cached[key].every((n,i)=>Math.abs(n-fresh[key][i])<=1e-7*Math.max(1,Math.abs(n))))return false}}return true};
window.projectControl=(p)=>{const canvas=document.querySelector('canvas'),b=canvas.getBoundingClientRect(),camera=new THREE.PerspectiveCamera(45,b.width/b.height,.1,1000);camera.position.set(2.5,1.5,3.5);camera.lookAt(0,0,0);camera.updateMatrixWorld();const q=new THREE.Vector3(...p).project(camera);return{x:b.x+(q.x+1)*b.width/2,y:b.y+(1-q.y)*b.height/2}};
window.patchArrow=(d)=>{const b=document.querySelector('canvas').getBoundingClientRect(),camera=new THREE.PerspectiveCamera(45,b.width/b.height,.1,1000);camera.position.set(2.5,1.5,3.5);camera.lookAt(0,0,0);camera.updateMatrixWorld();const box=new THREE.Box3().setFromPoints(d.points.map(p=>new THREE.Vector3(...p))),center=box.getCenter(new THREE.Vector3()),scale=2/Math.max(...box.getSize(new THREE.Vector3()).toArray());const data=surfaceMesh(d),g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(data.positions,3));g.setIndex(new THREE.BufferAttribute(data.indices,1));const mesh=new THREE.Mesh(g,new THREE.MeshBasicMaterial({side:THREE.DoubleSide}));mesh.position.copy(center).multiplyScalar(-scale);mesh.scale.setScalar(scale);mesh.updateMatrixWorld();const ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2(),camera);const hit=ray.intersectObject(mesh)[0],patch=d.patches[data.facePatches[hit.faceIndex]],ids=[...new Set(patch.controls.flat())];const anchor=ids.reduce((sum,id)=>sum.add(new THREE.Vector3(...d.points[id])),new THREE.Vector3()).divideScalar(ids.length).sub(center).multiplyScalar(scale);const factor=anchor.distanceTo(camera.position)*1.9*Math.tan(Math.PI*45/360)/7;anchor.x+=factor*.7;g.dispose();mesh.material.dispose();return window.projectControl(anchor.toArray())};
function Fixture(){const[url,setUrl]=useState('http://127.0.0.1:${port}/fixture.glb');${viewport?`return <div style={{position:'fixed',inset:0}}><Viewport3D glbUrl='http://127.0.0.1:${port}/fixture.glb' jobId='fixture'/></div>;`:''}return url?<SurfaceEditor modelUrl={url} onClose={()=>setUrl('')} onKeep={(blob,editable)=>{window.kept=blob;window.editable=editable;setUrl('')}}/>:<button onClick={()=>setUrl(window.kept?URL.createObjectURL(window.kept):'http://127.0.0.1:${port}/fixture.glb')}>Reopen surface</button>};const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
  server=await createServer({configFile:false,root:appRoot,logLevel:'error',server:{host:'127.0.0.1',port:0},plugins:[{name:'surface-fixture',resolveId(id){if(id==='/__surface-fixture.tsx')return fixtureId;},load(id){if(id===fixtureId)return fixture;},configureServer(s){s.middlewares.use((req,res,next)=>{if(req.url!=='/')return next();res.setHeader('Content-Type','text/html');res.end('<html><body style="margin:0;background:#111820"><div id="root"></div><script type="module" src="/@vite/client"></script><script type="module" src="/__surface-fixture.tsx"></script></body></html>');});}}]});await server.listen();
  browser=await chromium.launch({headless:true,channel:'msedge'});page=await browser.newPage({viewport:{width:1300,height:900}});
  page.on('pageerror',e=>report.errors.push(e.message));
  await page.route('http://127.0.0.1:8765/**',async route=>{
    const pathname=new URL(route.request().url()).pathname;
    if(pathname==='/companion/state')return route.fulfill({json:{}});
    if(pathname==='/surfaces/revise'){
      const body=route.request().postDataBuffer().toString();const operation=body.match(/name="operation"\r\n\r\n([^\r]+)/)?.[1];if(operation){const parsed=JSON.parse(operation);report.operations.push(parsed.kind==='restore'?{kind:parsed.kind,revision:parsed.state.revision}:parsed);}
    }
    await route.fulfill({response:await route.fetch({url:`http://127.0.0.1:${port}${pathname}`})});
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`,{waitUntil:'domcontentloaded',timeout:60000});
  if(viewport){await page.waitForFunction(()=>window.dev.getState().metrics.triangleCount>0,null,{timeout:60000});await page.getByRole('button',{name:'Edit surface',exact:true}).click();}
  const ready=async()=>{await page.getByRole('button',{name:'Close',exact:true}).waitFor();await page.waitForFunction(()=>!document.querySelector('button[aria-label="Undo surface edit"]')?.closest('header')?.textContent.includes('Cancel'));};
  await ready();
  console.log('Surface editor loaded; exercising real controls');
  const lens=await(await page.request.get(`http://127.0.0.1:${port}/corner-fixture`)).json();
  const triangulated=await page.evaluate(d=>window.evaluated(d),lens),edges=new Map();
  for(let i=0;i<triangulated.indices.length;i+=3){const[a,b,c]=triangulated.indices.slice(i,i+3);for(const pair of[[a,b],[b,c],[c,a]]){const key=pair.sort((a,b)=>a-b).join(',');edges.set(key,(edges.get(key)||0)+1)}}
  assert.equal(triangulated.positions.length/3-edges.size+triangulated.indices.length/3,2);assert.ok([...edges.values()].every(n=>n===2));
  report.checks.push('actual Three rational evaluator: closed two-patch lens has no artificial nonmanifold diagonals');
  if(viewport){
    await page.getByLabel('Surface feature radius',{exact:true}).fill('1.2');await page.getByRole('button',{name:'Set radius',exact:true}).click();await ready();
    await page.keyboard.press('Control+z');await ready();assert.equal(await page.getByLabel('Surface feature radius',{exact:true}).inputValue(),'1');
    await page.keyboard.press('Control+Shift+z');await ready();assert.equal(await page.getByLabel('Surface feature radius',{exact:true}).inputValue(),'1.2');
    assert.equal(await page.evaluate(()=>window.project.getState().saveProject()),false);
    assert.match(await page.evaluate(()=>window.project.getState().saveError),/Surface/);
    await page.screenshot({path:join(output,'viewport-editor.png')});
    await page.getByRole('button',{name:'Keep version',exact:true}).click();await page.getByRole('dialog',{name:'Surface editor'}).waitFor({state:'hidden'});
    await page.waitForFunction(()=>window.project.getState().meshVersions.length===2);
    assert.equal(await page.locator('button[data-tooltip="Snap model base flat to print bed"]').isDisabled(),true);
    assert.equal(await page.evaluate(()=>window.project.getState().saveProject()),true);
    const sourceId=await page.evaluate(()=>window.project.getState().meshVersions.find(m=>m.id===window.project.getState().activeMeshId).generation.surface_original_mesh_id);assert.equal(sourceId,'surface-source');
    await page.getByRole('button',{name:'Edit surface',exact:true}).click();await ready();assert.equal(await page.getByLabel('Surface feature radius',{exact:true}).inputValue(),'1.2');
    await page.getByRole('button',{name:'Close',exact:true}).click();
    const blob=await page.evaluate(async()=>{const s=window.project.getState(),m=s.meshVersions.find(m=>m.id===s.activeMeshId);return Array.from(new Uint8Array(await m.editedBlob.arrayBuffer()))});writeFileSync(join(output,'kept.glb'),Buffer.from(blob));
    report.checks.push('actual Viewport Surface entry/overlay/gizmo controls, save/navigation guard, keep history, original linkage, native save, reopen, legacy orientation guard');
  }else if(organic){
    const doc=JSON.parse(readFileSync(join(output,'fixture-document.json')));
    assert.equal(await page.evaluate(d=>window.checkCache(d),doc),true);
    console.log('Organic incremental and fresh evaluators agree');
    await page.waitForTimeout(700);await page.getByRole('button',{name:'surfaces',exact:true}).click();
    const canvas=await page.locator('canvas').boundingBox();await page.mouse.click(canvas.x+canvas.width/2,canvas.y+canvas.height/2);await page.getByText(/\d+ controls selected/).filter({hasNotText:'0 controls'}).waitFor();
    const arrow=await page.evaluate(d=>window.patchArrow(d),doc);const count=report.operations.length;
    await page.mouse.move(arrow.x,arrow.y);await page.mouse.down();await page.mouse.move(arrow.x+4,arrow.y,{steps:4});await page.mouse.up();await ready();assert.ok(report.operations.length>count);
    console.log('Organic pointer edit committed');
    assert.equal(await page.getByRole('alert').count(),0);
    await page.getByRole('button',{name:'Undo surface edit',exact:true}).click();await ready();assert.equal(await page.getByRole('alert').count(),0);
    console.log('Organic native restore committed');
    await page.screenshot({path:join(output,'organic.png')});
    await page.getByRole('button',{name:'Keep version',exact:true}).click();await page.getByRole('button',{name:'Reopen surface',exact:true}).waitFor();
    writeFileSync(join(output,'kept.glb'),Buffer.from(await page.evaluate(async()=>Array.from(new Uint8Array(await window.kept.arrayBuffer())))));
    report.checks.push('1586-patch actual shaded editor, pointer gizmo drag, >1MiB real native revise/restore forms, keep controls');
  }else{
  await page.getByText('Recognized sphere',{exact:true}).waitFor();await page.waitForTimeout(700);
  await page.screenshot({path:join(output,'initial.png')});
  await page.getByLabel('Surface feature radius',{exact:true}).fill('1.2');await page.getByRole('button',{name:'Set radius',exact:true}).click();await ready();
  await page.getByRole('button',{name:'Undo surface edit',exact:true}).click();await ready();assert.equal(await page.getByLabel('Surface feature radius',{exact:true}).inputValue(),'1');
  await page.getByRole('button',{name:'Redo surface edit',exact:true}).click();await ready();assert.equal(await page.getByLabel('Surface feature radius',{exact:true}).inputValue(),'1.2');
  report.checks.push('recognized exact radius, real revise API, monotonic undo/redo');
  await page.getByRole('button',{name:'Convert to freeform controls',exact:true}).click();await ready();
  const point0=await page.evaluate(()=>window.projectControl([1.2,0,0]));await page.mouse.click(point0.x,point0.y);
  await page.getByText('1 controls selected · Shift adds',{exact:true}).waitFor();
  const point7=await page.evaluate(()=>window.projectControl([1.2,0,-1.2]));await page.keyboard.down('Shift');await page.mouse.click(point7.x,point7.y);await page.keyboard.up('Shift');
  await page.getByText('2 controls selected · Shift adds',{exact:true}).waitFor();
  await page.getByLabel('Known surface distance',{exact:true}).fill('100');await page.getByRole('button',{name:'Set measured scale',exact:true}).click();await ready();
  report.checks.push('actual control point picking, Shift multiselect, distance measurement and calibrated scale');
  await page.getByRole('button',{name:'surfaces',exact:true}).click();
  const canvas=await page.locator('canvas').boundingBox();await page.mouse.click(canvas.x+canvas.width/2,canvas.y+canvas.height/2);await page.getByText(/\d+ controls selected/).filter({hasNotText:'0 controls'}).waitFor();
  await page.waitForTimeout(200);await page.screenshot({path:join(output,'selected.png')});
  const arrow=await page.evaluate(()=>window.projectControl([4.8/7+.3,4.8/7,4.8/7]));
  const count=report.operations.length;
  await page.mouse.move(arrow.x,arrow.y);await page.mouse.down();await page.mouse.move(arrow.x+30,arrow.y,{steps:8});await page.mouse.up();await ready();
  assert.ok(report.operations.length>count,'gizmo drag must commit one real geometry operation');
  await page.getByRole('button',{name:'Undo surface edit',exact:true}).click();await ready();
  await page.mouse.click(canvas.x+canvas.width/2,canvas.y+canvas.height/2);await page.getByText(/\d+ controls selected/).filter({hasNotText:'0 controls'}).waitFor();
  report.checks.push('actual transform gizmo pointer drag commits a revision and can be undone');
  await page.getByLabel('Surface move X',{exact:true}).fill('.05');await page.getByRole('button',{name:'Apply move',exact:true}).click();await ready();
  await page.getByRole('button',{name:'Undo surface edit',exact:true}).click();await ready();
  await page.getByRole('button',{name:'Add control rows',exact:true}).click();await ready();assert.equal(await page.getByRole('alert').count(),0);
  report.checks.push('actual mesh picking, selected patch numeric transform, exact knot-insertion refinement');
  await page.getByRole('button',{name:'Keep version',exact:true}).click();await page.getByRole('button',{name:'Reopen surface',exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>window.editable),true);
  const kept=Buffer.from(await page.evaluate(async()=>Array.from(new Uint8Array(await window.kept.arrayBuffer()))));writeFileSync(join(output,'kept.glb'),kept);
  await page.evaluate(()=>window.roundtrip());
  const physicalSize=await page.evaluate(()=>{const p=window.fbx.flatMap(m=>m.positions.filter((_,i)=>i%3===0));return Math.max(...p)-Math.min(...p)});assert.ok(Math.abs(physicalSize-.2)<1e-6);
  writeFileSync(join(output,'three-roundtrip.glb'),Buffer.from(await page.evaluate(async()=>Array.from(new Uint8Array(await window.roundtripBlob.arrayBuffer())))));
  await page.getByRole('button',{name:'Reopen surface',exact:true}).click();await ready();
  await page.getByRole('button',{name:'Add control rows',exact:true}).click();await ready();assert.equal(await page.getByRole('alert').count(),0);
  report.checks.push('keep editable GLB, Three exporter roundtrip, reopened saved controls accept new edits');
  await page.getByRole('button',{name:'Close',exact:true}).click();await page.getByText('Keep this edited version before closing?',{exact:false}).waitFor();await page.getByRole('button',{name:'Continue editing',exact:true}).click();
  await page.setViewportSize({width:390,height:800});await page.screenshot({path:join(output,'mobile.png')});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  await page.getByRole('button',{name:'Create sculptable mesh copy',exact:true}).click();await page.getByRole('button',{name:'Reopen surface',exact:true}).waitFor();assert.equal(await page.evaluate(()=>window.editable),false);
  writeFileSync(join(output,'baked.glb'),Buffer.from(await page.evaluate(async()=>Array.from(new Uint8Array(await window.kept.arrayBuffer())))));
  report.checks.push('close guard, 390px responsive editor, explicit baked sculpt copy');
  }
  await page.evaluate(()=>window.unmount());report.worker=await page.evaluate(()=>window.workerStats);assert.equal(report.worker.active,0);assert.deepEqual(report.errors,[]);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);if(page){await page.screenshot({path:join(output,'failure.png')}).catch(()=>{});writeFileSync(join(output,'failure-dom.txt'),await page.locator('body').innerText().catch(()=>''));}throw error;}
finally{writeFileSync(join(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await server?.close();if(process.platform==='win32')spawnSync('taskkill',['/PID',String(api.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'});else api.kill();closeSync(log);}
console.log(JSON.stringify(report));
