// Actual React components with synthetic sources/API. Never opens user media or runs models.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const mainSource=readFileSync(resolve('genie3d-app/src/main.tsx'),'utf8');
const nativeInteractionGuards=mainSource.slice(mainSource.indexOf('// Prevent native browser context menus'),mainSource.indexOf('let windowLabel'));
const fixture = `
import React from 'react';import{createRoot}from'react-dom/client';
import{DocumentDock,DocumentNavigationControls,DocumentOpenButton,useDocumentLayout}from'./src/features/documents/DocumentDock';
import{openDocument,mediaDocument,projectDocument,registerDocumentProjectOpener,documentImageFile}from'./src/features/documents/registry';
import{useDocumentDock}from'./src/features/documents/store';
import{useProjectStages,useStageNavigation}from'./src/features/navigation/store';import{useDevStore}from'./src/store/useDevStore';import{useProjectStore}from'./src/store/useProjectStore';
import{ProjectHubContent}from'./src/components/Shell/ProjectHubContent';
import{ProjectExplorer}from'./src/components/ProjectExplorer';import{useProjectExplorer}from'./src/store/useProjectExplorer';
import{TitleBar}from'./src/components/TitleBar/TitleBar';import{DropZone}from'./src/components/DropZone';import{ArtifactThumbnail}from'./src/components/GenerationHistoryRail';import{DevToolsModal}from'./src/components/DevTools/DevToolsModal';
import './src/styles/globals.css';import './src/components/Shell/WorkspaceShell.css';import './src/components/ProjectExplorer.css';import './src/features/batch/batchReview.css';
${nativeInteractionGuards}
const image='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="160"><rect width="240" height="160" fill="#385b85"/><circle cx="120" cy="80" r="50" fill="#a5c9ef"/></svg>');
const pixels=new Float32Array([-1,0,0,1,0,0,0,1,0]);const binary=btoa(String.fromCharCode(...new Uint8Array(pixels.buffer)));
const gltf={asset:{version:'2.0'},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0}],meshes:[{primitives:[{attributes:{POSITION:0}}]}],buffers:[{uri:'data:application/octet-stream;base64,'+binary,byteLength:36}],bufferViews:[{buffer:0,byteOffset:0,byteLength:36}],accessors:[{bufferView:0,componentType:5126,count:3,type:'VEC3',min:[-1,0,0],max:[1,1,0]}]};
useProjectStore.setState({sourceAsset:{url:image},conceptIterations:[{id:'c1',url:image,byteSize:1,timestamp:0}],meshVersions:[{id:'m1',label:'Triangle model',glbUrl:URL.createObjectURL(new Blob([JSON.stringify(gltf)],{type:'model/gltf+json'})),timestamp:0}],activeMeshId:'m1'});
window.fixture={image,dev:useDevStore,dock:useDocumentDock,stage:useStageNavigation,project:useProjectStore,openDocument,mediaDocument,projectDocument,registerDocumentProjectOpener,documentImageFile};
function NavigationOwner({view,setView}){
useProjectStages({kind:'single',current:view==='home'?'composer':'image',preparation:true,result:false,review:false,queue:false},async stage=>setView(stage==='composer'?'home':'workspace'));
return null;}
function Fixture(){const layout=useDocumentLayout();const[view,setView]=React.useState('home');window.fixture.setView=setView;
const[navigationMounted,setNavigationMounted]=React.useState(true);window.fixture.setNavigationMounted=setNavigationMounted;
return <>{navigationMounted&&<NavigationOwner view={view} setView={setView}/>}<TitleBar onStartNew={()=>{}}/><div className={layout.className} style={{...layout.style,position:'absolute',inset:'32px 0 0'}}>
<div className="project-explorer-layout"><div style={{width:300,height:'90%',overflow:'auto'}}><ProjectHubContent/></div><main style={{position:'absolute',left:320,top:70}}><h2>{view}</h2><input aria-label="Test text input"/><button onClick={()=>setView('workspace')}>Workspace</button><button onClick={()=>useDevStore.getState().setDevModalOpen(true)}>Developer Options</button><ArtifactThumbnail artifact={{id:'m1',label:'Triangle model'}} selected={false} onSelect={()=>setView('model')}/></main></div>
<div style={{position:'absolute',left:320,top:220,width:600,height:600}}><DropZone onImageDropped={()=>{}} onMultipleImages={()=>{}} onStagedFilesChange={files=>window.fixture.staged=files}/></div>
<DocumentDock/><DocumentNavigationControls/><DevToolsModal/></div></>};
createRoot(document.getElementById('root')).render(<Fixture/>);`;
const bundle = await build({ stdin: { contents: fixture, resolveDir: resolve('genie3d-app'), loader: 'tsx' }, bundle: true, write: false, outdir: 'out', format: 'esm', jsx: 'automatic', platform: 'browser', define: { 'process.env.NODE_ENV': '"production"', 'import.meta.env': '{}' }, plugins: [{ name: 'fixture-events', setup(build) { build.onResolve({ filter: /^@tauri-apps\/api\/event$/ }, () => ({ path: 'events', namespace: 'fixture' })); build.onLoad({ filter: /.*/, namespace: 'fixture' }, () => ({ contents: 'export async function listen(){return ()=>{}};export async function emit(){};', loader: 'js' })); } }] });
const js = bundle.outputFiles.find(file => file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file => file.path.endsWith('.css')).text;
const server = createServer((request, response) => {
  response.setHeader('Content-Type', request.url === '/app.js' ? 'text/javascript' : request.url === '/style.css' ? 'text/css' : 'text/html');
  response.end(request.url === '/app.js' ? js : request.url === '/style.css' ? css : '<html><head><link rel="stylesheet" href="/style.css"></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>');
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
const evidence = resolve(process.argv[2] || 'output/verification/document-dock-stages-20261108'); mkdirSync(evidence, { recursive: true });
let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.addInitScript(() => { Object.defineProperty(navigator,'clipboard',{configurable:true,value:{write:async items=>{window.fixture.copied=await items[0].getType('image/png');window.fixture.copyCount=(window.fixture.copyCount||0)+1;}}}); });
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  let writes = 0, fixtureReads = 0;
  await page.route('http://127.0.0.1:8765/**', async route => {
    if (route.request().method() !== 'GET' && !/\/(list|status|recover|recovery)(\?|$)/.test(route.request().url())) { console.log('fixture non-read request', route.request().url()); writes++; }
    const items = ['front', 'rear'].map(id => ({ id, name: id + '.png', url: `http://127.0.0.1:8765/fixture/${id}.svg`, path: id, size: 1000, modifiedAt: 1 }));
    if (route.request().url().includes('/fixture/')) { fixtureReads++; return route.fulfill({ contentType: 'image/png', body: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aF9sAAAAASUVORK5CYII=', 'base64') }); }
    return route.fulfill({ json: { items, projects: [], count: 0, engines: [], models: [] } });
  });
  await page.goto(`http://127.0.0.1:${server.address().port}`);
  await page.getByRole('button', { name: /^Media Library/ }).click();
  await page.getByRole('option').first().waitFor();
  assert.equal(await page.getByRole('button', { name: 'Preview', exact: true }).count(), 0);
  await page.getByRole('button', { name: 'Options for front.png' }).click();
  assert.equal(await page.getByRole('menuitem', { name: 'Preview' }).count(), 0);
  await page.mouse.click(500, 500);
  await page.getByRole('button', { name: 'Developer Options', exact: true }).click();
  await page.getByLabel('Experimental Document Dock', { exact: true }).check();
  await page.keyboard.press('Escape');
  // Close modal through store if the existing dialog Escape contract changes.
  await page.evaluate(() => window.fixture.dev.getState().setDevModalOpen(false));
  await page.getByRole('button', { name: 'Options for front.png' }).click();
  const optionsItems = await page.getByRole('menuitem').allTextContents();
  await page.keyboard.press('Escape');
  await page.getByRole('option').filter({hasText:'front.png'}).click({button:'right'});
  assert.deepEqual(await page.getByRole('menuitem').allTextContents(), optionsItems);
  await page.getByRole('menuitem', { name: 'Preview' }).click();
  await page.getByRole('tab', { name: /front.png/ }).waitFor();
  const bigImage=page.locator('.document-view .br-preview > img'); await bigImage.waitFor();
  assert.equal(await bigImage.getAttribute('draggable'),'false');
  await bigImage.click();
  assert.equal(await page.locator('.document-view .br-preview').evaluate(node=>node===document.activeElement),false);
  assert.equal(await page.evaluate(()=>getSelection()?.toString()),'');
  const sourceBox=await bigImage.boundingBox(), targetBox=await page.locator('[data-genie-document-drop-target]').boundingBox();
  await page.mouse.move(sourceBox.x+sourceBox.width/2,sourceBox.y+sourceBox.height/2); await page.mouse.down();
  await page.mouse.move(sourceBox.x+sourceBox.width/2-20,sourceBox.y+sourceBox.height/2,{steps:4});
  assert.equal(await page.locator('.document-image').getAttribute('data-dragging'),'true');
  assert.equal(await page.locator('.document-drag-thumbnail').evaluate(node=>getComputedStyle(node).visibility),'visible');
  assert.deepEqual(await page.locator('.document-drag-thumbnail').evaluate(node=>[node.width,node.height]),[64,64]);
  await page.mouse.move(targetBox.x+targetBox.width/2,targetBox.y+targetBox.height/2,{steps:12});
  await page.getByText('Release to add image',{exact:true}).waitFor();
  await page.mouse.up();
  await page.waitForFunction(()=>window.fixture.staged?.length===1);
  assert.equal(await page.evaluate(()=>window.fixture.staged[0].name),'front.png');
  assert.equal(await page.locator('.document-image').getAttribute('data-dragging'),null);
  assert.equal(await page.locator('.document-drag-thumbnail').evaluate(node=>getComputedStyle(node).visibility),'hidden');
  assert.equal(await page.evaluate(()=>window.fixture.staged[0].type),'image/png');
  const readsBeforeCancel=fixtureReads;
  const cancelBox=await bigImage.boundingBox();
  await page.mouse.move(cancelBox.x+cancelBox.width/2,cancelBox.y+cancelBox.height/2); await page.mouse.down();
  await page.mouse.move(cancelBox.x+cancelBox.width/2+20,cancelBox.y+cancelBox.height/2,{steps:4}); await page.mouse.up();
  assert.equal(fixtureReads,readsBeforeCancel);
  assert.equal(await page.locator('.document-image').getAttribute('data-dragging'),null);
  const beforeImageDrag=await page.evaluate(()=>JSON.stringify(window.fixture.dock.getState().tabs.find(tab=>tab.id===window.fixture.dock.getState().active).view));
  for(let repeat=0;repeat<3;repeat++){
    const img=await bigImage.boundingBox(),drop=await page.locator('[data-genie-document-drop-target]').boundingBox();
    await page.mouse.move(img.x+img.width/2,img.y+img.height/2); await page.mouse.down();
    await page.mouse.move(img.x+img.width/2-12,img.y+img.height/2,{steps:4});
    await page.mouse.move(drop.x+drop.width/2,drop.y+drop.height/2,{steps:12}); await page.mouse.up();
    assert.equal(await page.locator('.document-image').getAttribute('data-dragging'),null);
  }
  assert.equal(await page.evaluate(()=>JSON.stringify(window.fixture.dock.getState().tabs.find(tab=>tab.id===window.fixture.dock.getState().active).view)),beforeImageDrag);
  await page.keyboard.press('Tab'); await bigImage.focus();
  assert.equal(await bigImage.evaluate(node=>getComputedStyle(node).outlineStyle),'solid');
  await bigImage.click({button:'right'});
  await page.getByRole('menuitem',{name:'Copy image to clipboard',exact:true}).click();
  await page.waitForFunction(()=>window.fixture.copyCount===1);
  assert.equal(await page.evaluate(()=>window.fixture.copied.type),'image/png');
  assert.ok(await page.evaluate(()=>window.fixture.copied.size>0));
  assert.equal(await page.evaluate(async()=>{
    const source=new Uint8Array(await window.fixture.staged[0].arrayBuffer()),copied=new Uint8Array(await window.fixture.copied.arrayBuffer());
    return source.length===copied.length&&source.every((byte,index)=>byte===copied[index]);
  }),true);
  await bigImage.click({button:'right'});
  await page.getByRole('menuitem',{name:'Stage in Omnibox',exact:true}).click();
  assert.equal(await page.evaluate(()=>window.fixture.staged.length),1);
  await page.locator('.document-view .br-preview').focus(); await page.keyboard.press('Control+c');
  await page.waitForFunction(()=>window.fixture.copyCount===2);
  await page.keyboard.press('Shift+F10'); await page.getByRole('menu',{name:'Image actions',exact:true}).waitFor(); await page.keyboard.press('Escape');
  await page.evaluate(()=>window.fixture.openDocument({id:'encoded-preview',type:'image',label:'Encoded preview',source:{provider:'media',key:window.fixture.image}}));
  await page.locator('.document-view .br-preview > img').click({button:'right'});
  await page.getByRole('menuitem',{name:'Copy image to clipboard',exact:true}).click();
  await page.waitForFunction(()=>window.fixture.copyCount===3);
  assert.equal(await page.evaluate(async()=>Array.from(new Uint8Array(await window.fixture.copied.arrayBuffer()).slice(0,4)).join(',')),'137,80,78,71');
  await page.getByRole('button',{name:'Close Encoded preview',exact:true}).click();
  const rear = page.getByRole('option').filter({ hasText: 'rear.png' });
  await rear.hover();
  assert.equal(await page.getByRole('tab').count(), 1); // Hover alone does nothing.
  assert.equal(await rear.getByRole('button', { name: 'Preview', exact: true }).count(),0);
  await rear.click({button:'right'});
  await page.getByRole('menuitem', {name:'Preview',exact:true}).click();
  assert.equal(await page.getByRole('tab').count(), 2);
  for (let i = 0; i < 8; i++) { await page.getByRole('tab', { name: /front.png/ }).click(); await page.getByRole('tab', { name: /rear.png/ }).click(); }
  await rear.focus(); await page.keyboard.press('Shift+F10');
  assert.deepEqual(await page.getByRole('menuitem').allTextContents(),optionsItems);
  await page.getByRole('menuitem', {name:'Preview',exact:true}).click(); assert.equal(await page.getByRole('tab').count(),2);
  await page.getByRole('group',{name:'Media Library controls',exact:true}).getByRole('button',{name:'Grid view',exact:true}).click();
  await rear.click({button:'right'});
  assert.deepEqual(await page.getByRole('menuitem').allTextContents(),optionsItems);
  await page.keyboard.press('Escape');
  await page.getByRole('group',{name:'Media Library controls',exact:true}).getByRole('button',{name:'List view',exact:true}).click();
  const right = await page.locator('.project-explorer-layout').evaluate(node => node.getBoundingClientRect().right);
  await page.getByRole('button', { name: 'Hide document dock, keep tabs open' }).click();
  assert.equal(await page.getByRole('tab').count(), 0);
  assert.equal(await page.locator('.project-explorer-layout').evaluate(node => node.getBoundingClientRect().right), 1440);
  await page.getByRole('button', { name: 'Show document dock' }).click(); assert.equal(await page.getByRole('tab').count(), 2);
  assert.ok(right < 1200);
  await page.locator('.document-view .br-preview').focus(); await page.keyboard.press('+');
  await page.waitForFunction(() => window.fixture.dock.getState().tabs.find(tab=>tab.id==='media:rear').view.fit === false);
  const zoom = await page.evaluate(() => window.fixture.dock.getState().tabs.find(tab=>tab.id==='media:rear').view.zoom);
  await page.getByRole('button', { name: 'Close rear.png', exact: true }).click();
  await page.keyboard.press('Control+Shift+T'); assert.equal(await page.getByRole('tab').count(), 2);
  assert.equal(await page.evaluate(() => window.fixture.dock.getState().tabs.find(tab=>tab.id==='media:rear').view.zoom), zoom);
  await page.getByRole('separator', { name: 'Resize document dock' }).focus(); await page.keyboard.press('ArrowLeft');
  assert.equal(await page.evaluate(() => window.fixture.dock.getState().width), 404);
  assert.equal(await page.locator('.document-tab').first().evaluate(node=>getComputedStyle(node).borderRadius), '8px');
  await page.getByRole('button', {name:'Expand document dock',exact:true}).click();
  assert.equal(await page.locator('.document-dock').evaluate(node=>Math.round(node.getBoundingClientRect().width)),1440);
  assert.equal(await page.locator('.document-dock').evaluate(node=>node.getBoundingClientRect().left),0);
  assert.equal(await page.locator('.project-explorer-layout').evaluate(node=>getComputedStyle(node).visibility),'hidden');
  await page.setViewportSize({width:1280,height:900});
  assert.equal(await page.locator('.document-dock').evaluate(node=>Math.round(node.getBoundingClientRect().width)),1280);
  await page.setViewportSize({width:1440,height:900});
  // Dock dismissal owns its listeners even when workspace navigation is unmounted.
  await page.evaluate(()=>window.fixture.setNavigationMounted(false));
  await page.keyboard.press('Escape');
  assert.equal(await page.evaluate(()=>window.fixture.dock.getState().expanded),false);
  await page.getByRole('button',{name:'Expand document dock',exact:true}).click();
  const exitMouseSession=await page.context().newCDPSession(page);
  const beforeExitUrl=page.url();
  await exitMouseSession.send('Input.dispatchMouseEvent',{type:'mousePressed',button:'back',buttons:8,x:500,y:500,clickCount:1});
  await exitMouseSession.send('Input.dispatchMouseEvent',{type:'mouseReleased',button:'back',buttons:0,x:500,y:500,clickCount:1});
  assert.equal(await page.evaluate(()=>window.fixture.dock.getState().expanded),false);
  assert.equal(await page.evaluate(()=>window.fixture.stage.getState().transition),null);
  assert.equal(page.url(),beforeExitUrl);
  assert.equal(await page.evaluate(() => window.fixture.dock.getState().width),404);
  assert.equal(await page.locator('.project-explorer-layout').evaluate(node=>getComputedStyle(node).visibility),'visible');

  await page.evaluate(()=>window.fixture.setNavigationMounted(true));
  await page.waitForTimeout(300); // A new keyboard gesture after the prior auxiliary mouse sequence.
  await page.getByRole('button', { name: 'Workspace', exact: true }).click();
  await page.keyboard.press('Alt+ArrowLeft');
  await page.waitForFunction(() => window.fixture.stage.getState().back === null);
  assert.equal(await page.evaluate(() => window.fixture.stage.getState().forward), 'image');
  await page.keyboard.press('Alt+ArrowRight');
  await page.waitForFunction(() => window.fixture.stage.getState().back === 'composer');
  await page.getByRole('button',{name:'Expand document dock',exact:true}).click();
  await exitMouseSession.send('Input.dispatchMouseEvent',{type:'mousePressed',button:'back',buttons:8,x:500,y:500,clickCount:1});
  await exitMouseSession.send('Input.dispatchMouseEvent',{type:'mouseReleased',button:'back',buttons:0,x:500,y:500,clickCount:1});
  assert.equal(await page.evaluate(()=>window.fixture.dock.getState().expanded),false);
  assert.equal(await page.evaluate(()=>window.fixture.stage.getState().back),'composer');
  const input = page.getByRole('textbox', { name: 'Test text input' }); await input.fill('Keep text'); await page.keyboard.press('Alt+ArrowLeft');
  assert.equal(await page.evaluate(() => window.fixture.stage.getState().back), 'composer');
  await page.evaluate(() => {
    for (const type of ['pointerdown','mousedown','pointerup','mouseup','auxclick']) document.body.dispatchEvent(new MouseEvent(type, { button:3, bubbles:true, cancelable:true }));
  });
  await page.waitForFunction(() => window.fixture.stage.getState().back === null);
  await page.evaluate(() => {
    for (const type of ['pointerdown','mousedown','pointerup','mouseup','auxclick']) document.body.dispatchEvent(new MouseEvent(type, { button:4, bubbles:true, cancelable:true }));
  });
  await page.waitForFunction(() => window.fixture.stage.getState().back === 'composer');
  assert.equal(await page.evaluate(() => window.fixture.stage.getState().forward), null);
  const mouseSession = await page.context().newCDPSession(page);
  const urlBefore = page.url();
  for (const [button, buttons, index] of [['back',8,0],['forward',16,1]]) {
    await mouseSession.send('Input.dispatchMouseEvent', {type:'mousePressed',button,buttons,x:500,y:500,clickCount:1});
    await mouseSession.send('Input.dispatchMouseEvent', {type:'mouseReleased',button,buttons:0,x:500,y:500,clickCount:1});
    await page.waitForFunction(index => window.fixture.stage.getState().back === (index ? 'composer' : null), index);
    assert.equal(page.url(), urlBefore);
  }
  await page.getByRole('button', {name:'Expand media library',exact:true}).click();
  const expanded = page.getByRole('dialog',{name:'Media Library',exact:true}); await expanded.waitFor();
  await expanded.getByRole('button',{name:'Options for front.png',exact:true}).click();
  await page.getByRole('menuitem',{name:'Preview',exact:true}).click();
  await expanded.waitFor({state:'hidden'});
  await page.getByRole('tab',{name:/front.png/}).waitFor();
  await page.getByRole('button', { name: 'Triangle model', exact: true }).click({button:'right'});
  await page.getByRole('menuitem', { name: 'Send to Preview', exact: true }).click();
  await page.locator('.document-model canvas').waitFor();
  assert.equal(await page.locator('canvas').count(), 1);
  await page.getByRole('button', { name: 'Hide document dock, keep tabs open' }).click(); assert.equal(await page.locator('canvas').count(), 0);
  await page.getByRole('button', { name: 'Show document dock' }).click(); await page.locator('.document-model canvas').waitFor();
  const session = await page.context().newCDPSession(page); await session.send('HeapProfiler.collectGarbage');
  const before = (await session.send('Runtime.getHeapUsage')).usedSize;
  for (let i = 0; i < 12; i++) { await page.getByRole('tab', { name: /front.png/ }).click(); await page.getByRole('tab', { name: /Triangle model/ }).click(); await page.locator('.document-model canvas').waitFor(); }
  await session.send('HeapProfiler.collectGarbage'); const after = (await session.send('Runtime.getHeapUsage')).usedSize;
  assert.ok(after - before < 20 * 1024 * 1024, `Heap grew ${after - before}`);
  await page.waitForTimeout(350); // Allow R3F's initial size observer and first GPU frame to settle.
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
  await page.screenshot({ path: resolve(evidence, 'desktop.png') });
  await page.setViewportSize({ width: 700, height: 650 });
  assert.equal(await page.locator('.project-explorer-layout').evaluate(node => node.getBoundingClientRect().right), 700);
  await page.getByRole('button',{name:'Expand document dock',exact:true}).click();
  assert.equal(await page.locator('.document-dock').evaluate(node=>node.getBoundingClientRect().left),0);
  assert.equal(await page.locator('.document-dock').evaluate(node=>Math.round(node.getBoundingClientRect().width)),700);
  await page.screenshot({path:resolve(evidence,'narrow-full-workspace.png')});
  await page.getByRole('button',{name:'Restore document dock width',exact:true}).click();
  await page.screenshot({ path: resolve(evidence, 'narrow.png') });
  await page.evaluate(() => window.fixture.openDocument({id:'missing',type:'image',label:'Missing image',source:{provider:'project',key:'concept-missing',session:window.fixture.project.getState().documentSessionId}}));
  await page.getByRole('alert').filter({hasText:'This document is missing'}).waitFor();
  await page.getByRole('button',{name:'Close Missing image',exact:true}).click(); await page.keyboard.press('Control+Shift+T');
  await page.getByRole('alert').filter({hasText:'This document is missing'}).waitFor();
  await page.getByLabel('Document dock menu').click(); await page.getByRole('button', { name: 'Close all tabs', exact: true }).click();
  assert.equal(await page.evaluate(() => window.fixture.dock.getState().tabs.length), 0);
  assert.equal(await page.evaluate(() => window.fixture.project.getState().meshVersions.length), 1);
  // A saved-project image remains usable after replacing the active project.
  await page.evaluate(async()=>{
    window.fixture.projectOpenCount=0;
    window.fixture.registerDocumentProjectOpener(async()=>{window.fixture.projectOpenCount++});
    window.fixture.project.setState({projectFilePath:'project-a',documentSessionId:'session-a',multiFiles:null,sourceAsset:{blob:window.fixture.staged[0]}});
    const document=window.fixture.projectDocument({id:'source-0',label:'Project A image',target:{kind:'source',index:0}});
    window.fixture.projectImageId=document.id;
    await window.fixture.openDocument(document);
    window.fixture.project.setState({projectFilePath:'project-b',documentSessionId:'session-b',sourceAsset:{url:window.fixture.image}});
    await window.fixture.openDocument(window.fixture.mediaDocument({id:'other',name:'Other image',url:window.fixture.image}));
  });
  await page.getByRole('tab',{name:/Project A image/}).click();
  await page.locator('.document-image .br-preview img').waitFor();
  assert.equal(await page.evaluate(()=>window.fixture.project.getState().projectFilePath),'project-b');
  assert.equal(await page.evaluate(()=>window.fixture.projectOpenCount),0);
  assert.equal(await page.evaluate(async()=> (await window.fixture.documentImageFile(window.fixture.projectImageId)).size > 0),true);
  await page.getByRole('button',{name:'Close Project A image',exact:true}).click();
  await page.keyboard.press('Control+Shift+T');
  await page.getByRole('tab',{name:/Project A image/}).waitFor();
  assert.equal(await page.evaluate(()=>window.fixture.project.getState().projectFilePath),'project-b');
  assert.equal(await page.evaluate(()=>window.fixture.projectOpenCount),0);
  assert.equal(writes, 0);
  await page.evaluate(() => window.fixture.dev.getState().setExperimentalDocumentDock(false));
  assert.equal(await page.locator('.document-dock').count(), 0); assert.equal(await page.getByRole('button', { name: 'Preview', exact: true }).count(), 0);
  await page.reload();
  assert.equal(await page.evaluate(() => window.fixture.dev.getState().experimentalDocumentDock), false);
  assert.equal(await page.getByRole('button', {name:'Navigation back',exact:true}).count(),1);
  assert.equal(await page.evaluate(() => window.fixture.dock.getState().width), 404);
  assert.deepEqual(errors, []);
  const report = { status: 'PASS', syntheticComponents: true, previewToOmniboxDrag:'PASS', clipboardPngApiFixture:'PASS', chromiumCdpSideButtons: 'PASS', physicalMouseAndNativeWebView: 'NOT RUN', gpuVram: 'NOT MEASURED', modelSwitches: 12, beforeHeap: before, afterHeap: after, apiWrites: writes, pageErrors: errors };
  writeFileSync(resolve(evidence, 'report.json'), JSON.stringify(report, null, 2)); console.log(JSON.stringify(report));
} finally { await browser?.close(); await new Promise(done => server.close(done)); }
