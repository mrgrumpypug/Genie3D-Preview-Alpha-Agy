// Genuine Three/worker edit and wireframe proof; no generated-object quality claim.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium }=createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const input=resolve(process.argv[2]),output=resolve(process.argv[3]);mkdirSync(output,{recursive:false});
const fixtures=Object.fromEntries(['panel','organic'].map(name=>[name,JSON.parse(readFileSync(resolve(input,name,'fixture.json'),'utf8'))]));
const fixture=`import * as THREE from'three';import{OrbitControls}from'three/examples/jsm/controls/OrbitControls.js';
const $=id=>document.getElementById(id);const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setSize(900,620);renderer.setPixelRatio(1);$('view').appendChild(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color('#e9edf0');scene.add(new THREE.HemisphereLight(0xffffff,0x3a4658,2));const light=new THREE.DirectionalLight(0xffffff,3);light.position.set(-2,4,5);scene.add(light);
const camera=new THREE.PerspectiveCamera(35,900/620,.01,100),orbit=new OrbitControls(camera,renderer.domElement);orbit.addEventListener('change',()=>renderer.render(scene,camera));
const worker=new Worker('/worker.js',{type:'module'});let seq=0,active,doc,original,basis,layout,surface,wire,cage,buffer,selected=[],past=[],future=[],currentName,renderedRevision=-1;
const pending=new Map();window.latencies=[];worker.onmessage=event=>{const m=event.data,p=pending.get(m.id);if(!p)return;pending.delete(m.id);m.error?p.reject(Error(m.error)):p.resolve(m);};
function update(init=false){return new Promise((resolve,reject)=>{const id=++seq,started=performance.now();pending.set(id,{resolve:m=>{
window.latencies.push({worker:m.elapsed,total:performance.now()-started});if(m.id===seq){buffer=m.result;renderedRevision=m.revision;draw();}resolve(m);},reject});worker.postMessage({id,document:doc,...init?{basis,layout}:{}});});}
function clear(obj){if(!obj)return;scene.remove(obj);obj.geometry.dispose();obj.material.dispose();}
function draw(){clear(surface);clear(wire);clear(cage);const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(buffer.positions,3));geometry.setAttribute('normal',new THREE.BufferAttribute(buffer.normals,3));geometry.setIndex(layout.triangles);
surface=new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({color:0xcbd1d6,roughness:.52,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1}));scene.add(surface);
wire=new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.BufferAttribute(buffer.wire,3)),new THREE.LineBasicMaterial({color:0x172b36,depthTest:true}));wire.visible=$('wire').checked;scene.add(wire);
cage=new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.BufferAttribute(buffer.cage,3)),new THREE.LineBasicMaterial({color:0xaf6237,transparent:true,opacity:.7,depthTest:false}));cage.visible=$('cage').checked;scene.add(cage);renderer.render(scene,camera);
$('selection').textContent=selected.length+' selected controls';$('revision').textContent='Revision '+doc.revision;}
window.choose=async name=>{const f=await(await fetch('/fixture/'+name)).json();active=f;doc=structuredClone(f.document);original=structuredClone(doc);basis=f.basis;layout=f.layout;selected=f.loop;past=[];future=[];currentName=name;$('case').value=name;$('cage').checked=false;
camera.position.set(name==='panel'?2.7:2.6,name==='panel'?3:1.6,3.7);orbit.target.set(0,0,0);orbit.update();await update(true);return window.inspect();};
window.inspect=()=>{let error=0;const expected=doc.revision===0?active.expected:doc.revision===1?active.edited_expected:null;if(expected)for(let i=0;i<expected.length;i++)for(let a=0;a<3;a++)error=Math.max(error,Math.abs(expected[i][a]-buffer.precisePositions[i*3+a]));
let wireError=0;for(let i=0;i<layout.wire.length;i++)for(let a=0;a<3;a++)wireError=Math.max(wireError,Math.abs(buffer.wire[i*3+a]-buffer.positions[layout.wire[i]*3+a]));
return{nativeError:error,wireSampleError:wireError,revision:doc.revision,renderedRevision,controls:doc.points.length,quads:doc.faces.length,triangles:renderer.info.render.triangles,cageVisible:cage.visible,wireVisible:wire.visible,latencies:window.latencies,selected:[...selected]};};
window.move=async amount=>{if(selected.some(i=>doc.pins.includes(i)))throw Error('Pinned controls');past.push(structuredClone(doc));future=[];doc=structuredClone(doc);for(const id of selected)doc.points[id][1]+=amount;doc.revision++;await update();return window.inspect();};
window.undo=async()=>{if(!past.length)return;future.push(structuredClone(doc));const previous=past.pop();previous.revision=doc.revision+1;doc=previous;await update();};
window.redo=async()=>{if(!future.length)return;past.push(structuredClone(doc));const next=future.pop();next.revision=doc.revision+1;doc=next;await update();};
$('move').onclick=()=>window.move(Number($('amount').value));$('undo').onclick=window.undo;$('redo').onclick=window.redo;
$('case').onchange=()=>window.choose($('case').value);$('wire').onchange=()=>{wire.visible=$('wire').checked;renderer.render(scene,camera);};$('cage').onchange=()=>{cage.visible=$('cage').checked;renderer.render(scene,camera);};
$('loop').onclick=()=>{selected=active.loop;draw();};
const raycaster=new THREE.Raycaster();raycaster.params.Line.threshold=.025;
renderer.domElement.addEventListener('click',event=>{const rect=renderer.domElement.getBoundingClientRect(),p=new THREE.Vector2((event.clientX-rect.left)/rect.width*2-1,1-(event.clientY-rect.top)/rect.height*2);raycaster.setFromCamera(p,camera);
const hit=raycaster.intersectObject(wire)[0];if(hit){const edge=layout.edges[Math.floor((hit.index||0)/2/basis.resolution)];if(edge){selected=edge.vertices;draw();}}});
window.save=async()=>{localStorage.setItem('v2-'+currentName,JSON.stringify(doc));const response=await fetch('/saved/'+currentName,{method:'POST',body:JSON.stringify(doc)});if(!response.ok)throw Error('Save failed');};
window.reopen=async()=>{const saved=JSON.parse(localStorage.getItem('v2-'+currentName));doc=saved;await update();return window.inspect();};
$('save').onclick=window.save;$('reopen').onclick=window.reopen;
window.compareOriginal=()=>{let difference=0;for(let i=0;i<active.expected.length;i++)for(let a=0;a<3;a++)difference=Math.max(difference,Math.abs(active.expected[i][a]-buffer.precisePositions[i*3+a]));return difference;};
window.edgeScreen=()=>{const e=layout.edges.find(e=>e.rows.length>2);const v=new THREE.Vector3().fromArray(buffer.positions,e.rows[Math.floor(e.rows.length/2)]*3).project(camera);const r=renderer.domElement.getBoundingClientRect();return{x:r.left+(v.x+1)/2*r.width,y:r.top+(1-v.y)/2*r.height};};
window.dispose=()=>{worker.terminate();orbit.dispose();clear(surface);clear(wire);clear(cage);renderer.dispose();};
window.ready=window.choose('panel');`;
const bundle=await build({bundle:true,write:false,format:'esm',platform:'browser',stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'js'}});
const worker=await build({bundle:true,write:false,format:'esm',platform:'browser',entryPoints:[resolve('genie3d-app/src/features/surfaces/subdivision/worker.ts')]});
const html='<!doctype html><html><meta charset="utf-8"><style>body{font:15px system-ui;margin:24px;background:#f7f8fa;color:#26333d}h1{font-size:23px}nav{display:flex;gap:14px;align-items:center;flex-wrap:wrap}button,select,input{font:inherit}#view{margin-top:18px}canvas{max-width:100%;height:auto}p{max-width:900px}</style><h1>Surface v2 — representation proof</h1><p>Connected subdivision geometry with evaluated surface edges. This tests the evaluator and editing representation; automatic reconstruction of the panda/car is not implemented by this proof.</p><nav><select id="case"><option value="panel">Curved panel / crease</option><option value="organic">Closed organic cage</option></select><label><input id="wire" type="checkbox" checked>Surface wireframe</label><label><input id="cage" type="checkbox">Control cage (separate)</label><button id="loop">Select example loop</button><input id="amount" value="0.15" size="5" aria-label="Y movement"><button id="move">Move selected Y</button><button id="undo">Undo</button><button id="redo">Redo</button><button id="save">Save proof</button><button id="reopen">Reopen proof</button></nav><p><span id="selection"></span> · <span id="revision"></span> · click a surface edge to select its cage endpoints</p><div id="view"></div><script type="module" src="/app.js"></script></html>';
writeFileSync(resolve(output,'index.html'),html);writeFileSync(resolve(output,'app.js'),bundle.outputFiles[0].text);writeFileSync(resolve(output,'worker.js'),worker.outputFiles[0].text);
for(const name of Object.keys(fixtures))writeFileSync(resolve(output,name+'.json'),JSON.stringify(fixtures[name]));
const server=createServer((request,response)=>{
  if(request.url.startsWith('/saved/')&&request.method==='POST'){
    const name=request.url.split('/').at(-1);if(!(name in fixtures)){response.writeHead(404).end();return;}const chunks=[];let size=0;request.on('data',chunk=>{size+=chunk.length;if(size>1024**2){request.destroy();return;}chunks.push(chunk);});request.on('end',()=>{writeFileSync(resolve(output,name+'-saved.json'),Buffer.concat(chunks));response.end('ok');});return;
  }
  let body,type;
  if(request.url.startsWith('/fixture/')){const name=request.url.split('/').at(-1);if(!(name in fixtures)){response.writeHead(404).end();return;}body=JSON.stringify(fixtures[name]);type='application/json';}
  else if(request.url==='/app.js'){body=bundle.outputFiles[0].text;type='text/javascript';}
  else if(request.url==='/worker.js'){body=worker.outputFiles[0].text;type='text/javascript';}
  else{body=html;type='text/html';}
  response.setHeader('Content-Type',type);response.end(body);
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
let browser;const report={status:'running',errors:[],cases:[]};
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});const page=await browser.newPage({viewport:{width:1300,height:900}});page.on('pageerror',e=>report.errors.push(e.message));
  await page.goto('http://127.0.0.1:'+server.address().port);await page.evaluate(()=>window.ready);
  for(const name of ['panel','organic']){
    const before=await page.evaluate(name=>window.choose(name),name);assert.ok(before.nativeError<1e-12);assert.equal(before.wireSampleError,0);assert.equal(before.cageVisible,false);
    await page.screenshot({path:resolve(output,name+'-surface-wireframe.png')});
    await page.getByLabel('Control cage (separate)').check();assert.equal((await page.evaluate(()=>window.inspect())).cageVisible,true);
    await page.screenshot({path:resolve(output,name+'-separate-cage.png')});await page.getByLabel('Control cage (separate)').uncheck();
    const pick=await page.evaluate(()=>window.edgeScreen());await page.mouse.click(pick.x,pick.y);assert.equal((await page.evaluate(()=>window.inspect())).selected.length,2);
    await page.getByRole('button',{name:'Select example loop'}).click();await page.getByRole('button',{name:'Move selected Y'}).click();await page.waitForFunction(()=>window.inspect().revision===1&&window.inspect().renderedRevision===1);
    const edited=await page.evaluate(()=>window.inspect());assert.ok(edited.nativeError<1e-12);assert.equal(edited.wireSampleError,0);
    await page.getByRole('button',{name:'Undo',exact:true}).click();await page.waitForFunction(()=>window.inspect().revision===2&&window.inspect().renderedRevision===2);assert.ok(await page.evaluate(()=>window.compareOriginal())<1e-12);
    await page.getByRole('button',{name:'Redo',exact:true}).click();await page.waitForFunction(()=>window.inspect().revision===3&&window.inspect().renderedRevision===3);
    await page.evaluate(()=>window.save());await page.evaluate(()=>window.move(.1));await page.evaluate(()=>window.reopen());assert.equal((await page.evaluate(()=>window.inspect())).revision,3);
    await page.screenshot({path:resolve(output,name+'-edited.png')});
    report.cases.push({name,before,edited,after:await page.evaluate(()=>window.inspect())});
  }
  assert.deepEqual(report.errors,[]);await page.evaluate(()=>window.dispose());await page.waitForFunction(()=>true);assert.equal(page.workers().length,0);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);throw error;}
finally{writeFileSync(resolve(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await new Promise(done=>server.close(done));}
console.log(JSON.stringify(report));
