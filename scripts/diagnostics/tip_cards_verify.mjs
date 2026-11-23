// Isolated real-component verification; no application API or models.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2]);
mkdirSync(output, { recursive: false });
const fixture = `
import React from 'react';import{createRoot}from'react-dom/client';
import{SettingsTipIcon,SETTINGS_TIPS}from'./src/components/SettingsTipPopup';
function Fixture(){return <main><h1>Generation settings</h1>{Object.entries(SETTINGS_TIPS).map(([key,topic])=><section key={key}><span>{topic.label}</span><SettingsTipIcon tipKey={key}/></section>)}<section><span>Custom topic</span><SettingsTipIcon tipKey="custom" customTopic={{label:'Custom topic',cards:[{title:'First idea',description:'A short explanation.'},{title:'Second idea',description:'Another short explanation.'}]}}/></section><button id="outside">Outside</button></main>}
const root=createRoot(document.getElementById('root'));window.unmount=()=>root.unmount();root.render(<Fixture/>);`;
const bundle = await build({bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',define:{'process.env.NODE_ENV':'"production"'},stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'}});
const js = bundle.outputFiles.find(file=>file.path.endsWith('.js')).text;
const css = bundle.outputFiles.find(file=>file.path.endsWith('.css')).text;
const html = `<html><head><link rel="stylesheet" href="/style.css"></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>`;
const fixtureCss = `body{margin:0;background:radial-gradient(ellipse at 35% 20%,#333943,#13151a 70%);font-family:Arial,sans-serif;color:#e4e6eb;min-height:100vh}main{box-sizing:border-box;width:260px;margin:40px 24px 0 auto;padding:24px;background:#171a20;border-radius:18px}h1{font-size:16px;margin:0 0 25px}section{display:flex;align-items:center;gap:10px;margin:20px 0;font-size:13px}#outside{margin-top:12px}@media(max-width:400px){main{margin:12px;width:calc(100% - 24px);padding:12px}}`;
const server = createServer((req,res)=>{res.setHeader('Content-Type',req.url==='/app.js'?'text/javascript':req.url==='/style.css'?'text/css':'text/html');res.end(req.url==='/app.js'?js:req.url==='/style.css'?css+fixtureCss:html);});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
const report={checks:[],errors:[]};
try{
 browser=await chromium.launch({headless:true,channel:'msedge'});
 const page=await browser.newPage({viewport:{width:900,height:660},reducedMotion:'reduce'});
 page.on('pageerror',error=>report.errors.push(error.message));
 await page.goto(`http://127.0.0.1:${server.address().port}`);
 const dialog=page.getByRole('dialog');
 const trigger=page.getByRole('button',{name:'Tips for Octree Resolution',exact:true});
 for(const label of ['Octree Resolution','Inference Steps','Guidance Scale','Advanced PBR','Semantic Materials']){
   await page.getByRole('button',{name:`Tips for ${label}`,exact:true}).hover();
   await dialog.waitFor();
   assert.equal(await dialog.locator('h3').count(),1);
   assert.equal(await dialog.locator('p').count(),1);
   assert.equal(await dialog.locator('img,video').count(),0);
   await page.screenshot({path:resolve(output,`${label.replaceAll(' ','-')}.png`)});
   await page.keyboard.press('Escape');
   await dialog.waitFor({state:'hidden'});
 }
 report.checks.push('All five actual cards render concise content without old artwork; Escape dismisses');
 await trigger.hover();await dialog.waitFor();await page.mouse.move(10,10);await dialog.waitFor({state:'hidden'});
 report.checks.push('Hover leave dismisses');
 await trigger.click();await page.mouse.move(10,10);await page.waitForTimeout(350);assert.equal(await dialog.count(),1);
 await page.getByRole('button',{name:'Close tip',exact:true}).click();await dialog.waitFor({state:'hidden'});assert.equal(await trigger.evaluate(el=>el===document.activeElement),true);
 await page.keyboard.press('Enter');await page.getByRole('button',{name:'Close tip',exact:true}).waitFor();
 assert.equal(await page.getByRole('button',{name:'Close tip',exact:true}).evaluate(el=>el===document.activeElement),true);
 await page.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});
 report.checks.push('Click pins card; keyboard activation and close/Escape restore focus');
 await trigger.click();await page.locator('#outside').click();await dialog.waitFor({state:'hidden'});
 await trigger.click();await page.locator('#outside').focus();await dialog.waitFor({state:'hidden'});
 report.checks.push('Outside pointer and focus dismiss');
 await page.getByRole('button',{name:'Tips for Custom topic',exact:true}).click();
 await page.getByRole('button',{name:'Next tip',exact:true}).click();assert.equal(await dialog.locator('h3').innerText(),'Second idea');
 await page.getByRole('button',{name:'Previous tip',exact:true}).click();assert.equal(await dialog.locator('h3').innerText(),'First idea');
 await page.keyboard.press('Escape');
 report.checks.push('Custom topic pagination retained');
 await page.setViewportSize({width:260,height:260});await trigger.click();
 await page.waitForTimeout(100);
 const box=await dialog.boundingBox();assert.ok(box.x>=11&&box.y>=11&&box.x+box.width<=249&&box.y+box.height<=249,JSON.stringify(box));
 assert.equal(await dialog.evaluate(el=>getComputedStyle(el).animationName),'none');
 await page.screenshot({path:resolve(output,'narrow.png')});
 report.checks.push('260px viewport fits; reduced motion respected');
 await page.evaluate(()=>window.unmount());assert.equal(await dialog.count(),0);
 assert.deepEqual(report.errors,[]);
 report.checks.push('Unmount cleans portal; no page errors');
 console.log(JSON.stringify(report,null,2));
}finally{writeFileSync(resolve(output,'report.json'),JSON.stringify(report,null,2));await browser?.close();await new Promise(resolve=>server.close(resolve));}
