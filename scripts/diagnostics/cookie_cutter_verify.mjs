// Actual React + Vite worker + Three + download verification. AI fixture by default;
// --real-ai admits one synthetic-image request through the existing idle API.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output=resolve(process.argv[2]),realAI=process.argv.includes('--real-ai');mkdirSync(output,{recursive:false});
const appRoot=resolve('genie3d-app'),fixtureId=join(appRoot,'src','__cookie_fixture.tsx').replaceAll('\\','/');
const fixture=`import React,{useState}from'react';import{createRoot}from'react-dom/client';
import{CookieCutterWorkspace}from'./features/cookie-cutter/CookieCutterWorkspace';import{SaveExportHub}from'./features/save-export/SaveExportHub';import{DropZone}from'./components/DropZone';import{useProjectStore}from'./store/useProjectStore';import'./styles/globals.css';
function Fixture(){const[open,setOpen]=useState(false),[selected,setSelected]=useState(false),[input,setInput]=useState();window.projectBefore=window.projectBefore||JSON.stringify(useProjectStore.getState());window.projectNow=()=>JSON.stringify(useProjectStore.getState());window.openProjectHub=()=>useProjectStore.getState().openHub('save_project');return <div style={{position:'fixed',inset:0}}>{open?<CookieCutterWorkspace initialInput={input} onClose={()=>setOpen(false)}/>:<DropZone onImageDropped={()=>{}} onMultipleImages={()=>{}} cookieCutterSelected={selected} onSelectCookieCutter={()=>setSelected(true)} onClearCookieCutter={()=>setSelected(false)} onOpenCookieCutter={value=>{setInput(value);setOpen(true);}}/>}<SaveExportHub/></div>};const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const server=await createServer({configFile:false,root:appRoot,logLevel:'error',server:{host:'127.0.0.1',port:0,strictPort:false,watch:{ignored:['**/src-tauri/**']}},plugins:[{
  name:'cookie-fixture',resolveId(id){if(id==='/__cookie-fixture.tsx')return fixtureId;},load(id){if(id===fixtureId)return fixture;},
  configureServer(instance){instance.middlewares.use((req,res,next)=>{if(req.url!=='/')return next();res.setHeader('Content-Type','text/html');res.end('<html><head></head><body style="margin:0;background:#0b0d14"><div id="root"></div><script type="module" src="/@vite/client"></script><script type="module" src="/__cookie-fixture.tsx"></script></body></html>');});},
}]});await server.listen();
const report={status:'running',real_ai:realAI,errors:[],requests:[],checks:[]};let browser;
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});const page=await browser.newPage({viewport:{width:1300,height:950},acceptDownloads:true});
  page.on('pageerror',e=>report.errors.push(e.message));
  let aiMode='success',fixturePng,nativeExportMode='success';
  await page.route('http://127.0.0.1:8765/**',async route=>{
    const url=new URL(route.request().url());report.requests.push(url.pathname);
    if(url.pathname==='/export/upload'){
      const body=route.request().postDataBuffer().toString('latin1');
      assert.ok(body.includes('name="units"\r\n\r\nmm'));assert.ok(body.includes('name="auto_level"\r\n\r\ntrue'));assert.ok(body.includes('name="repair"\r\n\r\nfalse'));
      return nativeExportMode==='fail'?route.fulfill({status:422,json:{detail:'Fixture conversion failed'}}):route.fulfill({json:{status:'completed',path:'C:/fixture/cutter.3mf',size_bytes:1024}});
    }
    if(url.pathname==='/segment_sam2'){
      if(aiMode==='busy')return route.fulfill({status:409,json:{detail:'Another image, mesh or batch generation is using the hardware.'}});
      if(aiMode==='fallback')return route.fulfill({json:{fallback:true,rgba_b64:fixturePng}});
      if(realAI&&aiMode==='real')return route.continue();
      return route.fulfill({json:{fallback:false,rgba_b64:fixturePng}});
    }
    if(url.pathname==='/models/preflight')return route.fulfill({json:{models:[]}});
    if(url.pathname==='/media' || url.pathname==='/projects')return route.fulfill({json:[]});
    return route.fulfill({json:{}});
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`,{waitUntil:'domcontentloaded',timeout:120000});
  if(process.argv.includes('--curves-only')){
    const menu=page.getByRole('dialog',{name:'Save & Export',exact:true});
    const ready=()=>page.waitForFunction(()=>document.querySelectorAll('.cutter-tabs button')[1]?.disabled===false,undefined,{timeout:60000});
    const save=async(nav,action,file)=>{await page.getByRole('button',{name:'Save & Export',exact:true}).click();await menu.getByRole('navigation').getByRole('button',{name:nav,exact:true}).click();const pending=page.waitForEvent('download');await menu.locator('footer').getByRole('button',{name:action,exact:true}).click();await(await pending).saveAs(join(output,file));await menu.getByRole('button',{name:'Close Save & Export',exact:true}).click();};
    await page.getByRole('button',{name:'Tools',exact:true}).click();await page.getByRole('menuitemcheckbox',{name:'Cookie cutter',exact:true}).click();await page.getByRole('button',{name:'Add images',exact:true}).click();await page.getByRole('menuitem',{name:'Open editor',exact:true}).click();
    const baseline=await page.evaluate(()=>window.projectNow());
    const legacy={version:1,name:'Curve sample',points:[[500,100],[900,500],[500,900],[100,500]],settings:{size:90,height:16,wall:1.4,edge:.6,rim:4},details:{mode:'combined',width:.8,setback:2,relief:3,paths:[{points:[[350,450],[500,350],[650,450]],closed:false}]}};
    writeFileSync(join(output,'legacy.json'),JSON.stringify(legacy));await page.locator('input[type=file]').nth(1).setInputFiles(join(output,'legacy.json'));await page.getByRole('button',{name:'Edit outline',exact:true}).click();await ready();
    const outline=page.locator('.cutter-outline .cutter-path');assert.ok(!(await outline.getAttribute('d')).includes('C'));
    await page.screenshot({path:join(output,'straight-before.png')});await page.getByRole('button',{name:'Smooth curves',exact:true}).click();assert.ok((await outline.getAttribute('d')).includes('C'));assert.equal(await page.getByRole('button',{name:'3D preview',exact:true}).isDisabled(),true);await ready();
    await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.ok(!(await outline.getAttribute('d')).includes('C'));await page.getByRole('button',{name:'Redo outline',exact:true}).click();assert.ok((await outline.getAttribute('d')).includes('C'));
    await page.getByRole('button',{name:'Outline point 1',exact:true}).focus();await page.getByRole('button',{name:'Sharp corner',exact:true}).click();assert.equal(await page.getByRole('button',{name:'Sharp corner',exact:true}).getAttribute('aria-pressed'),'true');await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:'Sharp corner',exact:true}).getAttribute('aria-pressed'),'false');
    const hit=await outline.evaluate(path=>{const p=path.getPointAtLength(path.getTotalLength()*.12);const screen=new DOMPoint(p.x,p.y).matrixTransform(path.getScreenCTM());return{x:screen.x,y:screen.y};});await page.mouse.dblclick(hit.x,hit.y);assert.equal(await page.getByRole('button',{name:/^Outline point /}).count(),5);await page.getByRole('button',{name:'Undo outline',exact:true}).click();await ready();
    await page.screenshot({path:join(output,'curved-after.png')});await save('Design JSON','Save design','curved.json');const document=JSON.parse(readFileSync(join(output,'curved.json')));assert.equal(document.curvature,.8);
    await save('SVG outline','Save SVG outline','curved.svg');assert.match(readFileSync(join(output,'curved.svg'),'utf8'),/C /);
    await save('STL','Export STL','curved.stl');assert.ok(readFileSync(join(output,'curved.stl')).readUInt32LE(80)>500);
    await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();await page.locator('.cutter-preview').screenshot({path:join(output,'curved-3d.png')});await page.getByRole('button',{name:'Outline',exact:true}).click();
    await page.getByRole('button',{name:'Edit detail strokes',exact:true}).click();const stroke=page.getByRole('button',{name:'Detail stroke 1',exact:true});assert.ok((await stroke.getAttribute('d')).includes('C'));await stroke.focus();await page.getByRole('button',{name:'Detail point 2',exact:true}).focus();await page.getByRole('button',{name:'Sharp detail corner',exact:true}).click();assert.equal(await page.getByRole('button',{name:'Sharp detail corner',exact:true}).getAttribute('aria-pressed'),'true');await page.getByRole('button',{name:'Undo outline',exact:true}).click();
    const detailHit=await stroke.evaluate(path=>{const p=path.getPointAtLength(path.getTotalLength()*.3),q=new DOMPoint(p.x,p.y).matrixTransform(path.getScreenCTM());return{x:q.x,y:q.y};});await page.mouse.dblclick(detailHit.x,detailHit.y);assert.equal(await page.getByRole('button',{name:/^Detail point /}).count(),4);await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail point /}).count(),3);
    await page.waitForFunction(()=>JSON.parse(localStorage.getItem('genie3d:cookie-cutter:v1')||'{}').curvature===.8);await page.keyboard.press('Escape');await page.getByRole('button',{name:'Add images',exact:true}).click();await page.getByRole('menuitem',{name:'Open editor',exact:true}).click();assert.equal(await page.getByLabel('Curve smoothing',{exact:true}).inputValue(),'0.8');
    await page.getByRole('button',{name:'Straight lines',exact:true}).click();assert.ok(!(await page.locator('.cutter-outline .cutter-path').getAttribute('d')).includes('C'));await page.getByRole('button',{name:'Smooth curves',exact:true}).click();await ready();
    await page.setViewportSize({width:320,height:800});await page.waitForFunction(()=>document.documentElement.scrollWidth<=innerWidth);await page.screenshot({path:join(output,'curves-mobile.png')});assert.equal(await page.locator('.cutter-toolbar').evaluate(node=>node.getBoundingClientRect().height),44);
    assert.equal(await page.locator('.cutter-toolbar').evaluate(node=>getComputedStyle(node).scrollbarWidth),'none');
    assert.ok(await page.locator('.cutter-toolbar').evaluate(node=>{node.scrollLeft=node.scrollWidth;return node.scrollLeft>0;}),'hidden-scrollbar toolbar must still scroll to overflowed actions');
    assert.equal(await page.evaluate(()=>window.projectNow()),baseline);assert.deepEqual(report.errors,[]);report.checks.push('legacy preservation, real cubic editor/worker/STL/SVG, sharp outline/detail nodes, curved-edge insertion, Undo/Redo, saved curve draft, straight mode,320px and project isolation');report.status='passed';
  }else if(process.argv.includes('--layout-only')){
    await page.getByRole('button',{name:'Tools',exact:true}).click();await page.getByRole('menuitemcheckbox',{name:'Cookie cutter',exact:true}).click();await page.getByRole('button',{name:'Add images',exact:true}).click();await page.getByRole('menuitem',{name:'Open editor',exact:true}).click();
    await page.getByRole('button',{name:'Heart',exact:true}).click();await page.waitForFunction(()=>document.querySelectorAll('.cutter-tabs button')[1]?.disabled===false);
    const editorBar=page.getByRole('toolbar',{name:'Cookie cutter editing tools',exact:true});
    await editorBar.getByRole('button',{name:'Remove point',exact:true}).waitFor();
    assert.equal(await page.locator('.cutter-outline').evaluate(node=>getComputedStyle(node).borderRadius),'0px');
    assert.ok(await editorBar.evaluate(node=>node.getBoundingClientRect().bottom<=document.querySelector('.cutter-outline').getBoundingClientRect().top));
    await page.screenshot({path:join(output,'desktop-outline.png')});
    await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();await page.screenshot({path:join(output,'desktop-preview.png')});
    await page.getByRole('button',{name:'Outline',exact:true}).click();
    await page.setViewportSize({width:320,height:800});await page.getByRole('dialog',{name:'Cookie cutter',exact:true}).waitFor();
    await page.waitForFunction(()=>{const node=document.querySelector('.cutter-navbar');return node.scrollWidth<=node.clientWidth;});
    report.layout=await page.locator('.cutter-navbar').evaluate(node=>({width:node.clientWidth,scroll:node.scrollWidth,innerWidth,media:matchMedia('(max-width:380px)').matches,children:[...node.querySelectorAll('button')].map(button=>({text:button.textContent,width:button.getBoundingClientRect().width,padding:getComputedStyle(button).padding,font:getComputedStyle(button).fontSize}))}));
    console.log(JSON.stringify(report.layout));await page.screenshot({path:join(output,'narrow-toolbar.png')});assert.ok(report.layout.scroll<=report.layout.width);report.status='passed';
  }else{
  const menu=page.getByRole('dialog',{name:'Save & Export',exact:true});
  const openExport=async nav=>{if(!await menu.count())await page.getByRole('button',{name:'Save & Export',exact:true}).click();await menu.getByRole('navigation').getByRole('button',{name:nav,exact:true}).click();};
  const closeExport=async()=>{await menu.getByRole('button',{name:'Close Save & Export',exact:true}).click();};
  const exportAction=name=>menu.locator('footer').getByRole('button',{name,exact:true});
  const ready=()=>page.waitForFunction(()=>document.querySelectorAll('.cutter-tabs button')[1]?.disabled===false);
  await page.waitForFunction(()=>!!window.openProjectHub);await page.evaluate(()=>window.openProjectHub());await menu.getByRole('heading',{name:'Save Project',exact:true}).waitFor();
  await menu.getByRole('button',{name:/STL/}).click();await menu.getByRole('heading',{name:'Export STL',exact:true}).waitFor();await page.keyboard.press('Escape');await menu.waitFor({state:'hidden'});report.checks.push('standard reconstruction Save & Export dialog still renders and switches panes');
  await page.getByRole('button',{name:'Tools',exact:true}).click();await page.getByRole('menuitemcheckbox',{name:'Cookie cutter',exact:true}).click();await page.getByRole('button',{name:'Add images',exact:true}).click();await page.getByRole('menuitem',{name:'Open editor',exact:true}).click();
  await page.getByRole('dialog',{name:'Cookie cutter',exact:true}).waitFor();
  assert.equal(await page.getByRole('heading',{name:'Cookie cutter',exact:true}).count(),0);
  assert.equal(await page.locator('.cutter-navbar').evaluate(node=>node.getBoundingClientRect().height),48);
  assert.equal(await page.getByRole('button',{name:'Close cookie cutter',exact:true}).count(),0);
  const editingTools=page.getByRole('toolbar',{name:'Cookie cutter editing tools',exact:true});
  await editingTools.getByRole('button',{name:'Undo outline',exact:true}).waitFor();
  assert.equal(await editingTools.getByRole('button',{name:'Redo outline',exact:true}).isDisabled(),true);
  for(const name of ['Undo outline','Redo outline']) assert.deepEqual(await editingTools.getByRole('button',{name,exact:true}).evaluate(node=>{const style=getComputedStyle(node);return [node.getBoundingClientRect().width,node.getBoundingClientRect().height,style.padding,style.borderRadius];}),[28,28,'0px','6px']);
  await editingTools.getByRole('button',{name:'Remove point',exact:true}).waitFor();
  const checkToolbarMessages=async()=>{
    assert.equal(await editingTools.evaluate(node=>node.getBoundingClientRect().height),44);
    const centers=await editingTools.locator('button').evaluateAll(nodes=>nodes.map(node=>{const rect=node.getBoundingClientRect();return rect.top+rect.height/2;}));
    assert.ok(Math.max(...centers)-Math.min(...centers)<1,'toolbar buttons must share one vertical center');
    assert.equal(await editingTools.locator('.cutter-status,.cutter-tutorial').count(),0);
    assert.equal(await page.locator('.cutter-viewport-stage .cutter-message').count(),2);
    assert.equal(await editingTools.evaluate(node=>/Drag points|Double-click|Drag to draw|Drag to rotate/.test(node.textContent)),false);
    assert.equal(await editingTools.evaluate(node=>getComputedStyle(node).scrollbarWidth),'none');
    assert.equal(await editingTools.evaluate(node=>getComputedStyle(node,'::-webkit-scrollbar').display),'none');
    assert.ok(await page.locator('.cutter-message').evaluateAll(nodes=>nodes.every(node=>getComputedStyle(node).pointerEvents==='none')));
    assert.ok((await page.locator('.cutter-tutorial').innerText()).trim().length>10,'Tip must contain real instructions');
  };
  await checkToolbarMessages();
  assert.equal(await page.locator('.cutter-navbar').getByRole('button',{name:'Undo outline',exact:true}).count(),0);
  assert.equal(await page.locator('.cutter-outline').evaluate(node=>getComputedStyle(node).borderRadius),'0px');
  assert.ok(await editingTools.evaluate(node=>node.getBoundingClientRect().bottom<=document.querySelector('.cutter-outline').getBoundingClientRect().top));
  assert.equal(await page.locator('.cutter-main > .cutter-editor-help,.cutter-main > .cutter-status').count(),0);
  const projectBaseline=await page.evaluate(()=>window.projectNow());
  await page.evaluate(()=>{window.projectSaveKeys=0;window.addEventListener('keydown',event=>{if(event.ctrlKey&&event.key==='s')window.projectSaveKeys++;});});
  await page.keyboard.press('Control+s');await menu.waitFor();assert.equal(await page.evaluate(()=>window.projectSaveKeys),0);
  await page.keyboard.press('Tab');assert.equal(await menu.evaluate(node=>node.contains(document.activeElement)),true);
  await page.keyboard.press('Shift+Tab');assert.equal(await menu.evaluate(node=>node.contains(document.activeElement)),true);
  await page.keyboard.press('Escape');await menu.waitFor({state:'hidden'});await page.getByRole('dialog',{name:'Cookie cutter',exact:true}).waitFor();
  assert.equal(await page.locator('.cutter-settings').getByText('Save & print',{exact:true}).count(),0);await openExport('STL');assert.equal(await exportAction('Export STL').isDisabled(),true);await closeExport();
  await page.getByRole('button',{name:'Heart',exact:true}).click();
  await ready();
  await page.getByLabel('Cookie size',{exact:true}).fill('100');assert.equal(await page.getByRole('button',{name:'3D preview',exact:true}).isDisabled(),true);
  await ready();
  await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();
  assert.equal(await page.getByRole('button',{name:'3D preview',exact:true}).getAttribute('aria-pressed'),'true');
  assert.equal(await page.locator('.cutter-preview').evaluate(node=>getComputedStyle(node).borderRadius),'0px');
  await page.screenshot({path:join(output,'heart-3d.png')});
  await openExport('STL');await page.screenshot({path:join(output,'save-export-stl.png')});const downloadPromise=page.waitForEvent('download');await exportAction('Export STL').click();const download=await downloadPromise;await download.saveAs(join(output,'heart-100mm.stl'));
  const data=readFileSync(join(output,'heart-100mm.stl'));assert.ok(data.readUInt32LE(80)>50);const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
  for(let p=84;p<data.length;p+=50)for(let v=0;v<3;v++)for(let k=0;k<3;k++){const value=data.readFloatLE(p+12+v*12+k*4);min[k]=Math.min(min[k],value);max[k]=Math.max(max[k],value);}
  assert.ok(Math.abs(Math.max(max[0]-min[0],max[1]-min[1])-108)<.1);assert.equal(max[2]-min[2],16);report.checks.push('actual Tools entry, WASM solid, Three preview, exact-size browser STL');
  await closeExport();await page.getByRole('button',{name:'Outline',exact:true}).click();const point=page.getByRole('button',{name:'Outline point 8',exact:true});await point.focus();const before=await point.getAttribute('cx');await page.keyboard.press('ArrowRight');assert.notEqual(await point.getAttribute('cx'),before);
  await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await point.getAttribute('cx'),before);
  await editingTools.getByRole('button',{name:'Redo outline',exact:true}).click();assert.notEqual(await point.getAttribute('cx'),before);
  await editingTools.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await point.getAttribute('cx'),before);
  await point.focus();await page.keyboard.press('ArrowLeft');assert.equal(await editingTools.getByRole('button',{name:'Redo outline',exact:true}).isDisabled(),true);await editingTools.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await point.getAttribute('cx'),before);
  await point.focus();await page.keyboard.press('Delete');assert.equal(await page.locator('.cutter-handle').count(),99);await page.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.locator('.cutter-handle').count(),100);
  await point.focus();await editingTools.getByRole('button',{name:'Remove point',exact:true}).click();assert.equal(await page.locator('.cutter-handle').count(),99);await editingTools.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.locator('.cutter-handle').count(),100);
  const pointerBefore=await point.getAttribute('cx'),box=await point.boundingBox();await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();await page.mouse.move(box.x+box.width/2+8,box.y+box.height/2+4);await page.mouse.up();assert.notEqual(await point.getAttribute('cx'),pointerBefore);await page.getByRole('button',{name:'Undo outline',exact:true}).click();
  const midpoint=await page.locator('.cutter-outline svg').evaluate(svg=>{const handles=svg.querySelectorAll('circle'),a=handles[25],b=handles[26],p=new DOMPoint((Number(a.getAttribute('cx'))+Number(b.getAttribute('cx')))/2,(Number(a.getAttribute('cy'))+Number(b.getAttribute('cy')))/2).matrixTransform(svg.getScreenCTM());return {x:p.x,y:p.y};});await page.mouse.dblclick(midpoint.x,midpoint.y);assert.equal(await page.locator('.cutter-handle').count(),101);await page.getByRole('button',{name:'Undo outline',exact:true}).click();
  await page.getByLabel('Cutting edge',{exact:true}).fill('1.2');await page.getByLabel('Wall thickness',{exact:true}).fill('0.8');await page.getByRole('alert').filter({hasText:'no thicker'}).waitFor();await openExport('STL');assert.equal(await exportAction('Export STL').isDisabled(),true);await closeExport();
  await page.getByLabel('Wall thickness',{exact:true}).fill('1.4');await page.getByLabel('Cutting edge',{exact:true}).fill('0.6');await ready();
  await openExport('Design JSON');const designDownload=page.waitForEvent('download');await exportAction('Save design').click();await(await designDownload).saveAs(join(output,'heart.json'));
  const savedDesign=JSON.parse(readFileSync(join(output,'heart.json'),'utf8'));assert.equal(savedDesign.settings.size,100);
  await openExport('SVG outline');const svgDownload=page.waitForEvent('download');await exportAction('Save SVG outline').click();await(await svgDownload).saveAs(join(output,'heart.svg'));assert.match(readFileSync(join(output,'heart.svg'),'utf8'),/width="100mm"/);
  await page.waitForFunction(()=>localStorage.getItem('genie3d:cookie-cutter:v1')?.includes('100'));
  await closeExport();await page.keyboard.press('Escape');await page.getByRole('button',{name:'Add images',exact:true}).click();await page.getByRole('menuitem',{name:'Open editor',exact:true}).click();assert.equal(await page.getByLabel('Cookie size',{exact:true}).inputValue(),'100');
  report.checks.push('keyboard editing/undo/delete, invalid thickness blocks export, SVG/design download, close/reopen draft');
  fixturePng=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');x.fillStyle='#e09040';x.beginPath();x.moveTo(128,220);x.bezierCurveTo(-45,120,45,-30,128,65);x.bezierCurveTo(211,-30,301,120,128,220);x.fill();return c.toDataURL('image/png').split(',')[1];});
  writeFileSync(join(output,'transparent-heart.png'),Buffer.from(fixturePng,'base64'));
  const imageInputs=page.locator('input[type=file]');await imageInputs.nth(0).setInputFiles(join(output,'transparent-heart.png'));await ready();
  await page.getByRole('button',{name:'Extract subject with AI',exact:true}).click();await page.getByText('AI subject extracted. Review and simplify the outline before export.',{exact:true}).waitFor();
  const goodPoints=await page.locator('.cutter-handle').count();aiMode='fallback';await page.getByRole('button',{name:'Extract subject with AI',exact:true}).click();await page.getByRole('alert').filter({hasText:'AI extraction was unavailable'}).waitFor();assert.equal(await page.locator('.cutter-handle').count(),goodPoints);
  aiMode='busy';await page.getByRole('button',{name:'Extract subject with AI',exact:true}).click();await page.getByRole('alert').filter({hasText:'using the hardware'}).waitFor();assert.equal(await page.locator('.cutter-handle').count(),goodPoints);report.checks.push('real PNG decode/trace, AI reply handling, fallback provenance, hardware-busy preserves outline');
  if(realAI){
    // Use an opaque drawing so trained subject extraction must actually find its boundary.
    const png=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d');x.fillStyle='white';x.fillRect(0,0,512,512);x.fillStyle='#d6863c';x.beginPath();x.moveTo(256,440);x.bezierCurveTo(-90,240,90,-60,256,130);x.bezierCurveTo(422,-60,602,240,256,440);x.fill();return c.toDataURL('image/png').split(',')[1];});
    writeFileSync(join(output,'opaque-heart.png'),Buffer.from(png,'base64'));await imageInputs.nth(0).setInputFiles(join(output,'opaque-heart.png'));await page.getByText('opaque-heart.png',{exact:true}).waitFor();
    aiMode='real';const responsePromise=page.waitForResponse(r=>r.url().endsWith('/segment_sam2'),{timeout:240000});await page.getByRole('button',{name:'Extract subject with AI',exact:true}).click();const response=await responsePromise;report.real_ai_status=response.status();const body=await response.json();report.real_ai_engine=body.engine_used;report.real_ai_fallback=body.fallback;assert.equal(response.status(),200);assert.equal(body.fallback,false);
    await page.getByText('AI subject extracted. Review and simplify the outline before export.',{exact:true}).waitFor({timeout:30000});await ready();report.checks.push('actual local trained subject extraction on synthetic opaque image → validated WASM cutter');
  }
  await page.getByRole('button',{name:'3D preview',exact:true}).click();await page.locator('.cutter-preview canvas').waitFor();await page.screenshot({path:join(output,'image-cutter-3d.png')});
  await page.setViewportSize({width:480,height:900});await page.getByRole('button',{name:'Outline',exact:true}).click();await page.screenshot({path:join(output,'mobile-outline.png'),fullPage:true});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.setViewportSize({width:320,height:800});
  assert.equal(await editingTools.evaluate(node=>getComputedStyle(node).scrollbarWidth),'none');
  await page.waitForFunction(()=>{const node=document.querySelector('.cutter-navbar');return node.scrollWidth<=node.clientWidth;});
  await page.screenshot({path:join(output,'narrow-toolbar.png')});
  assert.ok(await page.locator('.cutter-navbar').evaluate(node=>node.scrollWidth<=node.clientWidth));
  await openExport('STL');await page.screenshot({path:join(output,'mobile-save-export.png')});
  assert.ok(await menu.evaluate(node=>node.getBoundingClientRect().left>=0&&node.getBoundingClientRect().right<=innerWidth));
  assert.ok(await menu.locator('.cutter-export-pane').evaluate(node=>node.scrollWidth<=node.clientWidth));await closeExport();
  await page.setViewportSize({width:1300,height:950});
  await page.locator('input[type=file]').nth(1).setInputFiles(join(output,'heart.json'));await page.getByText('Cutter design opened.',{exact:true}).waitFor();assert.equal(await page.getByLabel('Cookie size',{exact:true}).inputValue(),'100');
  const corrupt=join(output,'invalid.json');writeFileSync(corrupt,'{"version":8}');await page.locator('input[type=file]').nth(1).setInputFiles(corrupt);await page.getByRole('alert').filter({hasText:'Choose a Genie'}).waitFor();assert.equal(await page.getByLabel('Cookie size',{exact:true}).inputValue(),'100');
  const notch=join(output,'narrow-notch.json'),notchDesign={...JSON.parse(readFileSync(join(output,'heart.json'),'utf8')),curvature:0,cornerPoints:[],points:[[100,100],[490,100],[490,700],[510,700],[510,100],[900,100],[900,900],[100,900]]};
  writeFileSync(notch,JSON.stringify(notchDesign));await page.locator('input[type=file]').nth(1).setInputFiles(notch);await ready();
  await page.locator('.cutter-status').getByText(/Ready to export: joined/).waitFor();assert.ok(await page.locator('.cutter-print-adjustments path').count()>0);
  await page.screenshot({path:join(output,'auto-fitted-wall.png')});
  await openExport('STL');assert.equal(await exportAction('Export STL').isEnabled(),true);
  const fittedDownload=page.waitForEvent('download');await exportAction('Export STL').click();await(await fittedDownload).saveAs(join(output,'auto-fitted-notch.stl'));
  await openExport('Design JSON');assert.equal(await exportAction('Save design').isEnabled(),true);
  const recoveryDownload=page.waitForEvent('download');await exportAction('Save design').click();await(await recoveryDownload).saveAs(join(output,'recoverable-design.json'));await menu.getByText('Saved Cookie cutter.json',{exact:true}).waitFor();await closeExport();
  assert.deepEqual(JSON.parse(readFileSync(join(output,'recoverable-design.json'),'utf8')).points,notchDesign.points);
  await page.locator('input[type=file]').nth(1).setInputFiles(join(output,'heart.json'));await ready();report.checks.push('scoped Ctrl+S, modal focus/Escape, 320px menu and automatically fitted narrow wall exports with highlighted areas and preserved source JSON');
  const detailDesign=join(output,'toolbar-details.json');writeFileSync(detailDesign,JSON.stringify({...JSON.parse(readFileSync(join(output,'heart.json'),'utf8')),details:{mode:'outline',width:.8,setback:2,relief:3,paths:[{closed:false,points:[[400,350],[500,400],[600,350]]}]}}));
  await page.locator('input[type=file]').nth(1).setInputFiles(detailDesign);await editingTools.getByRole('button',{name:'Draw detail',exact:true}).waitFor();
  await checkToolbarMessages();await page.locator('.cutter-tutorial').getByText('Select a line · Drag points · Double-click to add · Delete stroke',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Detail stroke 1',exact:true}).focus();await editingTools.getByRole('button',{name:'Remove stroke',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),0);
  await editingTools.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),1);
  await editingTools.getByRole('button',{name:'Redo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),0);await editingTools.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),1);
  await editingTools.getByRole('button',{name:'Draw detail',exact:true}).click();
  await page.locator('.cutter-tutorial').getByText('Drag to draw a detail stroke',{exact:true}).waitFor();
  const detailBox=await page.getByLabel('Editable cookie impression lines',{exact:true}).boundingBox(),detailSide=Math.min(detailBox.width,detailBox.height),detailLeft=detailBox.x+(detailBox.width-detailSide)/2,detailTop=detailBox.y+(detailBox.height-detailSide)/2;
  await page.mouse.move(detailLeft+detailSide*.4,detailTop+detailSide*.5);await page.mouse.down();await page.mouse.move(detailLeft+detailSide*.6,detailTop+detailSide*.55,{steps:8});await page.mouse.up();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),2);
  await editingTools.getByRole('button',{name:'Finish drawing',exact:true}).click();await editingTools.getByRole('button',{name:'Undo outline',exact:true}).click();assert.equal(await page.getByRole('button',{name:/^Detail stroke /}).count(),1);
  await page.screenshot({path:join(output,'detail-toolbar.png')});await page.locator('input[type=file]').nth(1).setInputFiles(join(output,'heart.json'));await ready();
  report.checks.push('two workspace bars, square outline/3D viewport, secondary toolbar point/stroke removal, freehand detail drawing and undo');
  // Desktop command adapters are simulated here; no physical app launch or user save dialog.
  await page.evaluate(()=>{window.isTauri=true;window.nativeCalls=[];window.nativeCancel=false;window.__TAURI_INTERNALS__={invoke:async(cmd,args)=>{window.nativeCalls.push({cmd,args:cmd==='atomic_write_file'?{path:args.path,bytes:args.data.length}:args});if(cmd==='detect_slicers')return [{id:'fixture-3mf',name:'Fixture 3MF slicer',path:'C:/fixture/slicer.exe',installed:true,preferred_format:'3mf'},{id:'fixture-stl',name:'Fixture STL slicer',path:'C:/fixture/slicer.exe',installed:true,preferred_format:'stl'}];if(cmd==='pick_save_path')return window.nativeCancel?null:`C:/fixture/cutter.${args.extension}`;if(cmd==='atomic_write_file')return args.path;return null;}};});
  await openExport('Send to Slicer');await page.getByLabel('Cutter name',{exact:true}).fill('Native adapter fixture');await page.getByRole('button',{name:'Rescan',exact:true}).click();await page.getByLabel('Slicer',{exact:true}).selectOption('fixture-3mf');
  await page.getByRole('button',{name:'Send to slicer',exact:true}).click();await menu.getByText('Opened cutter in Fixture 3MF slicer.',{exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>window.nativeCalls.filter(c=>c.cmd==='launch_slicer').length),1);
  nativeExportMode='fail';await page.getByRole('button',{name:'Send to slicer',exact:true}).click();await page.getByRole('alert').filter({hasText:'Fixture conversion failed'}).waitFor();assert.equal(await page.evaluate(()=>window.nativeCalls.filter(c=>c.cmd==='launch_slicer').length),1);
  nativeExportMode='success';await page.getByLabel('Slicer',{exact:true}).selectOption('fixture-stl');await page.getByRole('button',{name:'Send to slicer',exact:true}).click();await menu.getByText('Opened cutter in Fixture STL slicer.',{exact:true}).waitFor();assert.equal(await page.evaluate(()=>window.nativeCalls.filter(c=>c.cmd==='launch_slicer').length),2);assert.ok(await page.evaluate(()=>window.nativeCalls.some(c=>c.cmd==='atomic_write_file'&&c.args.bytes>1000)));
  await page.evaluate(()=>window.nativeCancel=true);await page.getByRole('button',{name:'Send to slicer',exact:true}).click();await ready();assert.equal(await page.evaluate(()=>window.nativeCalls.filter(c=>c.cmd==='launch_slicer').length),2);
  await closeExport();assert.equal(await page.evaluate(()=>window.projectNow()),projectBaseline);report.checks.push('pointer drag/insert, native STL/3MF/slicer adapters, failed/cancelled export never launches, project store unchanged');
  await page.evaluate(()=>window.unmount());assert.deepEqual(report.errors,[]);report.checks.push('responsive layout, design reimport, invalid design preserves existing cutter, clean unmount');report.status='passed';
  }
}catch(error){report.status='failed';report.error=String(error);throw error;}
finally{writeFileSync(join(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await server.close();}
console.log(JSON.stringify(report));
