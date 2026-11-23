// Synthetic actual-component / production-PWA browser check. No real reconstruction or private trust.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync } from 'node:fs';
import { resolve, dirname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const script = `import React from 'react'; import {createRoot} from 'react-dom/client';
import {DropZone} from './src/components/DropZone.tsx';
import {SegmentView} from './src/components/SegmentView.tsx';
import {useProjectStore} from './src/store/useProjectStore.ts';
import * as THREE from 'three'; import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js';
import {PeerDesktop} from './src/features/phone/peerDesktop.ts';
import {companionWorkspace} from './src/features/phone/workspaceDesktop.ts';
window.fixture={requests:[],received:[],starts:[]};
window.fixture.prepareDownload=async()=>{const geometry=new THREE.BoxGeometry(1,1,1),material=new THREE.MeshStandardMaterial(),mesh=new THREE.Mesh(geometry,material);try{const bytes=await new GLTFExporter().parseAsync(mesh,{binary:true});window.fixture.downloadBytes=Array.from(new Uint8Array(bytes));await companionWorkspace.prepareDownload(new Blob([bytes]),'fixture-current.glb',()=>true)}finally{geometry.dispose();material.dispose()}};
function DesktopFixture(){const[stage,setStage]=React.useState('input');return stage==='input'?React.createElement(DropZone,{onImageDropped:(file,url)=>{const store=useProjectStore.getState();store.clearProjectSession();store.setSourceAsset({file,url,byteSize:file.size,sourceKind:'imported'});store.recordConceptIteration(file,url,undefined,undefined,'imported');store.updateConceptMask(useProjectStore.getState().activeConceptId,file,URL.createObjectURL(file),undefined,false);setStage('mask');return true},onMultipleImages:()=>true,onPromptSubmit:(...args)=>{window.fixture.starts.push(args)}}):React.createElement(SegmentView,{onBack:()=>setStage('input'),onConfirm:async(blob,texture,params)=>{window.fixture.generated={bytes:Array.from(new Uint8Array(await blob.arrayBuffer())),texture,params}}})}
createRoot(document.getElementById('desktop')).render(React.createElement(DesktopFixture));
window.fixture.ready=(async()=>{
 class Receiver extends PeerDesktop { async command(device,command,direct=false){if(command.type==='chunk'&&window.fixture.slowNative){window.fixture.nativeChunks=(window.fixture.nativeChunks||0)+1;await new Promise(resolve=>setTimeout(resolve,30))}return super.command(device,command,direct)} }
 const engine=new Receiver(await PeerDesktop.register(),async()=>{},async(file,device,transfer)=>{window.fixture.received.push({name:file.name,size:file.size,bytes:Array.from(new Uint8Array(await file.arrayBuffer()))});companionWorkspace.receive(device,transfer,file)},requests=>window.fixture.requests=requests,()=>{});
 engine.setWorkspaceHandler((device,command)=>companionWorkspace.dispatch(device,command));window.fixture.desktop=engine;engine.start();return engine.code();
})();`;
const bundle = await build({ stdin: { contents: script, resolveDir: resolve(root,'genie3d-app'), loader:'tsx' }, jsx:'automatic',bundle:true,write:false,format:'esm',platform:'browser',loader:{'.css':'empty','.svg':'dataurl','.png':'dataurl'},define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'} });
const dist=resolve(root,'Genie3D-Companion/apps/pwa/dist');
const server=createServer((request,response)=>{
 const pathname=new URL(request.url,'http://localhost').pathname;
 if(pathname==='/fixture'){response.setHeader('Content-Type','text/html');response.end('<html><body style="margin:0;background:#0b1020;color:white"><div id="desktop" style="width:100vw;height:100vh"></div><script type="module" src="/fixture.js"></script></body></html>');return}
 if(pathname==='/native-fixture'){response.setHeader('Content-Type','text/html');response.end(readFileSync(resolve(root,'Genie3D-Companion/apps/ios/Genie3DCompanion/PeerAssets/index.html')));return}
 if(pathname==='/peer.js'){response.setHeader('Content-Type','text/javascript');response.end(readFileSync(resolve(root,'Genie3D-Companion/apps/ios/Genie3DCompanion/PeerAssets/peer.js')));return}
 if(pathname==='/fixture.js'){response.setHeader('Content-Type','text/javascript');response.end(bundle.outputFiles[0].text);return}
 const file=resolve(dist,pathname==='/'?'index.html':'.'+pathname);
 if(!file.startsWith(dist+sep)||!existsSync(file)||!statSync(file).isFile()){response.writeHead(404);response.end();return}
 response.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':file.endsWith('.html')?'text/html':'application/octet-stream');response.end(readFileSync(file));
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const base='http://127.0.0.1:'+server.address().port;
let browser;
try {
 browser=await chromium.launch({headless:true,channel:'msedge'});
 const desktopContext=await browser.newContext({viewport:{width:1280,height:850}});
 await desktopContext.route('http://127.0.0.1:8765/**',route=>route.fulfill({status:200,contentType:'application/json',body:'{"items":[],"models":[]}'}));
 const desktop=await desktopContext.newPage();desktop.on('pageerror',error=>console.log('DESKTOP ERROR',error.message));
 await desktop.goto(base+'/fixture');await desktop.waitForFunction(()=>window.fixture?.ready);await desktop.locator('textarea').first().fill('From desktop');
 const pair=async invite=>{
  const context=await browser.newContext({viewport:{width:393,height:852}}),page=await context.newPage();
  page.on('pageerror',error=>console.log('PWA ERROR',error.message));await page.goto(base+'/#code='+invite.code);
  await desktop.waitForFunction(()=>window.fixture.requests.length>0,null,{timeout:30000});
  const number=await desktop.evaluate(()=>window.fixture.requests[0].number);
  await page.waitForFunction(number=>document.querySelector('dialog')?.textContent.includes(number),number);
  await desktop.evaluate(()=>window.fixture.desktop.decide(window.fixture.requests[0],true));
  await page.waitForFunction(()=>document.querySelector('#desktop-workspace textarea'),null,{timeout:60000});return page;
 };
 const phone=await pair(await desktop.evaluate(()=>window.fixture.ready));
 await phone.waitForFunction(()=>document.querySelector('#desktop-workspace textarea')?.value==='From desktop',null,{timeout:20000});
 assert.equal(await phone.locator('.workspace-heading h2').innerText(),'Workspace');
 assert.equal(await phone.locator('.workspace-omnibox textarea').count(),1);
 assert.equal(await phone.locator('#connection-card').evaluate(element=>element.open),false);
 assert.equal(await phone.locator('.workspace-omnibox #btn-home-gallery').count(),1);
 await phone.locator('#desktop-workspace textarea').fill('From phone');
 assert.equal(await phone.locator('[data-action="continue"]').isDisabled(),true);
 await phone.locator('[data-save-prompt]').click();
 await desktop.waitForFunction(()=>document.querySelector('textarea')?.value==='From phone');
 console.log('PASS actual desktop omnibox -> PWA -> acknowledged actual omnibox');
 const second=await pair(await desktop.evaluate(()=>window.fixture.desktop.code()));
 await second.waitForFunction(()=>document.querySelector('#desktop-workspace textarea')?.value==='From phone',null,{timeout:30000});
 await phone.locator('#desktop-workspace textarea').fill('Unsaved phone edit');
 await desktop.locator('textarea').first().fill('Desktop changed meanwhile');
 await second.waitForFunction(()=>document.querySelector('#desktop-workspace textarea')?.value==='Desktop changed meanwhile',null,{timeout:20000});
 await phone.locator('[data-save-prompt]').click();await phone.waitForFunction(()=>document.querySelector('#desktop-workspace [role=status]')?.textContent.includes('changed'));
 assert.equal(await desktop.locator('textarea').first().inputValue(),'Desktop changed meanwhile');assert.equal(await phone.locator('#desktop-workspace textarea').inputValue(),'Unsaved phone edit');
 await phone.locator('[data-refresh]').click();await phone.waitForFunction(()=>document.querySelector('#desktop-workspace textarea')?.value==='Desktop changed meanwhile');
 console.log('PASS second companion synchronization and preserved conflicting draft');
 const png=Buffer.from(await phone.evaluate(async()=>{const canvas=document.createElement('canvas');canvas.width=canvas.height=64;const context=canvas.getContext('2d');context.fillStyle='#35a9f2';context.fillRect(0,0,64,64);const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));return Array.from(new Uint8Array(await blob.arrayBuffer()))}));
 await phone.locator('#file-input').setInputFiles({name:'synthetic.png',mimeType:'image/png',buffer:png});
 await desktop.waitForFunction(()=>window.fixture.received.length===1,null,{timeout:30000});
 assert.deepEqual(await desktop.evaluate(()=>window.fixture.received[0].bytes),Array.from(png));
 await phone.locator('#desktop-workspace summary').filter({hasText:'Received photos'}).waitFor({timeout:20000});
 await phone.locator('#desktop-workspace summary').filter({hasText:'Received photos'}).click();
 await phone.getByRole('button',{name:'Stage in workspace',exact:true}).waitFor({timeout:20000});
 await phone.waitForFunction(()=>document.querySelector('#desktop-workspace [data-stage]')?.closest('article')?.querySelector('img')?.naturalWidth>0,null,{timeout:20000});
 assert.equal(await desktop.locator('img[alt="synthetic.png"]').count(),0);
 await phone.getByRole('button',{name:'Stage in workspace',exact:true}).click();
 await phone.waitForFunction(()=>!!document.querySelector('#desktop-workspace .compact-input.is-selected button[aria-label=\"synthetic.png, selected\"]'),null,{timeout:20000});
 await phone.waitForFunction(()=>document.querySelector('#desktop-workspace .compact-input img')?.complete&&document.querySelector('#desktop-workspace .compact-input img')?.naturalWidth>0,null,{timeout:20000});
 console.log('PASS exact transfer bytes, receipt != staging, actual DropZone staging and direct preview');
 await phone.evaluate(()=>window.scrollTo(0,0));
 mkdirSync(resolve(root,'output/verification'),{recursive:true});await phone.screenshot({path:resolve(root,'output/verification/companion-native-workspace-20261026.png'),fullPage:false});
 await phone.reload();await phone.waitForFunction(()=>!!document.querySelector('#desktop-workspace .compact-input button[aria-label^=\"synthetic.png,\"]'),null,{timeout:60000});
 console.log('PASS saved reconnect restores authoritative staged input');
 await phone.getByRole('button',{name:'Review input',exact:true}).click();
 await phone.getByRole('button',{name:'Generate 3D',exact:true}).waitFor({timeout:30000});
 await phone.waitForFunction(()=>!document.querySelector('button[data-action="generate"]')?.disabled,null,{timeout:30000});
 await phone.locator('#desktop-workspace summary').filter({hasText:'Generation settings'}).click();
 await phone.locator('input[data-field="steps"]').fill('32');await phone.locator('input[data-field="steps"]').dispatchEvent('change');
 await phone.waitForFunction(()=>document.querySelector('#desktop-workspace [role=status]')?.textContent==='Desktop acknowledged.');
 await phone.locator('#desktop-workspace summary').filter({hasText:'Refine mask'}).click();
 await phone.locator('#mask-erase').check();
 const box=await phone.locator('#workspace-mask').boundingBox();
 await phone.mouse.move(box.x+box.width*0.4,box.y+box.height*0.5);await phone.mouse.down();await phone.mouse.move(box.x+box.width*0.6,box.y+box.height*0.5,{steps:5});await phone.mouse.up();
 await phone.waitForFunction(()=>document.querySelector('button[data-action=generate]') && !document.querySelector('button[data-action=generate]').disabled && !document.querySelector('#desktop-workspace [role=status]')?.textContent.includes('operation is running'));
 await phone.getByRole('button',{name:'Generate 3D',exact:true}).click();
 await desktop.waitForFunction(()=>window.fixture.generated,null,{timeout:20000});
 assert.equal(await desktop.evaluate(()=>window.fixture.generated.params.steps),32);
 const erased=await desktop.evaluate(async()=>{const bytes=Uint8Array.from(window.fixture.generated.bytes),image=await createImageBitmap(new Blob([bytes],{type:'image/png'}));const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;canvas.getContext('2d').drawImage(image,0,0);return canvas.getContext('2d').getImageData(Math.floor(image.width/2),Math.floor(image.height/2),1,1).data[3]});
 assert.equal(erased,0);
 console.log('PASS actual SegmentView settings, remote brush changes persisted mask, existing confirm receives reviewed cutout/settings (backend callback stubbed)');
 await desktop.evaluate(()=>window.fixture.prepareDownload());
 await phone.getByRole('button',{name:'Save GLB to phone',exact:true}).waitFor({timeout:20000});
 const downloadEvent=phone.waitForEvent('download');
 await phone.getByRole('button',{name:'Save GLB to phone',exact:true}).click();
 const downloaded=await downloadEvent;
 const saved=resolve(root,'output/verification/companion-workspace-fixture.glb');await downloaded.saveAs(saved);
 assert.deepEqual(Array.from(readFileSync(saved)),await desktop.evaluate(()=>window.fixture.downloadBytes));
 console.log('PASS actual direct P2P GLB download, complete checksum verification and browser file save (synthetic cube, not a generated user result)');
 const nativeContext=await browser.newContext(),native=await nativeContext.newPage();
 await native.addInitScript(()=>{window.nativeEvents=[];window.GenieNative={result:text=>{const event=JSON.parse(text);window.nativeEvents.push(event);if(event.type==='upload'&&event.state==='importing'&&window.nativeRecord)window.commitCancel=window.geniePeer.execute({action:'upload_control',record:window.nativeRecord,uploadId:event.uploadId,control:'cancel'})}}});
 await native.goto(base+'/native-fixture');await native.waitForFunction(()=>window.geniePeer);
 const nativeInvite=await desktop.evaluate(()=>window.fixture.desktop.code());
 await native.evaluate(code=>{window.geniePeer.execute({action:'pair',code}).then(record=>window.nativeRecord=record).catch(error=>window.nativeError=error.message)},nativeInvite.code);
 await desktop.waitForFunction(()=>window.fixture.requests.length>0,null,{timeout:30000});
 const nativeNumber=await desktop.evaluate(()=>window.fixture.requests[0].number);
 await native.waitForFunction(number=>window.nativeEvents.some(event=>event.type==='sas'&&event.number===number),nativeNumber);
 await desktop.evaluate(()=>window.fixture.desktop.decide(window.fixture.requests[0],true));
 await native.waitForFunction(()=>window.nativeRecord||window.nativeError,null,{timeout:60000});assert.equal(await native.evaluate(()=>window.nativeError),undefined);
 await desktop.evaluate(()=>window.fixture.slowNative=true);
 await native.evaluate(async()=>{const canvas=document.createElement('canvas');canvas.width=canvas.height=640;const ctx=canvas.getContext('2d'),data=ctx.createImageData(640,640);for(let offset=0;offset<data.data.length;offset+=65536)crypto.getRandomValues(data.data.subarray(offset,Math.min(offset+65536,data.data.length)));ctx.putImageData(data,0,0);const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));window.nativePhoto=Array.from(new Uint8Array(await blob.arrayBuffer()));let binary='';for(const byte of window.nativePhoto)binary+=String.fromCharCode(byte);window.nativePhoto64=btoa(binary);window.nativeUploadID=crypto.randomUUID();window.nativeUpload=window.geniePeer.execute({action:'upload',record:window.nativeRecord,bytes:window.nativePhoto64,name:'native-original.png',uploadId:window.nativeUploadID}).catch(error=>{window.nativeUploadError=error.message})});
 await native.waitForFunction(()=>window.nativeEvents.some(event=>event.type==='upload'&&event.state==='uploading'),null,{timeout:30000});
 assert.equal((await native.evaluate(()=>window.geniePeer.execute({action:'upload_control',record:window.nativeRecord,uploadId:window.nativeUploadID,control:'pause'}))).applied,true);
 await new Promise(resolve=>setTimeout(resolve,150));const pausedChunks=await desktop.evaluate(()=>window.fixture.nativeChunks);
 await new Promise(resolve=>setTimeout(resolve,150));assert.equal(await desktop.evaluate(()=>window.fixture.nativeChunks),pausedChunks);
 await native.evaluate(()=>window.geniePeer.execute({action:'upload_control',record:window.nativeRecord,uploadId:window.nativeUploadID,control:'cancel'}));
 await native.waitForFunction(()=>window.nativeUploadError,null,{timeout:10000});assert.equal(await desktop.evaluate(()=>window.fixture.received.length),1);
 await native.evaluate(()=>{window.nativeUploadID=crypto.randomUUID();window.nativeEvents=[];window.nativeUpload=window.geniePeer.execute({action:'upload',record:window.nativeRecord,bytes:window.nativePhoto64,name:'native-original.png',uploadId:window.nativeUploadID}).then(receipt=>window.nativeReceipt=receipt).catch(error=>window.nativeUploadError=error.message)});
 await native.waitForFunction(()=>window.nativeEvents.some(event=>event.type==='upload'&&event.state==='uploading'));
 await native.evaluate(()=>window.geniePeer.execute({action:'upload_control',record:window.nativeRecord,uploadId:window.nativeUploadID,control:'pause'}));
 await native.evaluate(()=>window.geniePeer.execute({action:'upload_control',record:window.nativeRecord,uploadId:window.nativeUploadID,control:'resume'}));
 await native.waitForFunction(()=>window.nativeReceipt,null,{timeout:30000});
 assert.equal((await native.evaluate(()=>window.commitCancel)).applied,false);
 assert.deepEqual(await desktop.evaluate(()=>window.fixture.received[1].bytes),await native.evaluate(()=>window.nativePhoto));
 console.log('PASS bundled native engine CSP/pairing, exact original PNG, actual progress, pause/resume/cancel and protected final commit (browser engine qualification; native device UI untested)');



} finally {await browser?.close();await new Promise(resolve=>server.close(resolve));}
