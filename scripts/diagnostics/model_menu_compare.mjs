// Matched real component captures from preserved pre-edit and current source.
import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const {chromium}=createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const out=resolve('output/verification/native-menu-integration-20261120/comparison');mkdirSync(out,{recursive:true});
const source=readFileSync('scripts/diagnostics/model_menu_integration_verify.mjs','utf8').replace(/\r\n/g,'\n');
const fixture=source.slice(source.indexOf('const fixture = `')+17,source.indexOf('`;\nconst bundle'));
const report={viewport:{width:1100,height:720},results:[]};const browser=await chromium.launch({headless:true,channel:'msedge'});
try {for(const baseline of [true,false]) {
 const bundle=await build({stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'tsx'},bundle:true,write:false,outdir:'out',format:'esm',jsx:'automatic',platform:'browser',define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'},plugins:baseline?[{name:'preserved-source',setup(builder){builder.onLoad({filter:/[\\/]Model(Picker|InstructionsMenu)\.tsx$/},args=>({contents:readFileSync(resolve('output/verification/native-menu-integration-20261120/baseline',args.path.slice(resolve('.').length+1)),'utf8'),loader:'tsx',resolveDir:resolve('genie3d-app/src/components')}));}}]:[]});
 const js=bundle.outputFiles.find(f=>f.path.endsWith('.js')).text,css=bundle.outputFiles.find(f=>f.path.endsWith('.css')).text;
 const server=createServer((req,res)=>{res.setHeader('Content-Type',req.url==='/app.js'?'text/javascript':req.url==='/style.css'?'text/css':'text/html');res.end(req.url==='/app.js'?js:req.url==='/style.css'?css:'<html><head><link rel="stylesheet" href="/style.css"></head><body><div id="root"></div><script type="module" src="/app.js"></script></body></html>');});
 await new Promise(done=>server.listen(0,'127.0.0.1',done));const page=await browser.newPage({viewport:report.viewport});
 try {await page.goto(`http://127.0.0.1:${server.address().port}`);await page.evaluate(()=>window.fixture.dev.setState({legacyGeneration:true}));
 await page.locator('button[data-tooltip="Model: Installed A"]').click();await page.getByRole('menuitem',{name:'Instructions',exact:true}).hover();await page.getByRole('menuitem',{name:'View',exact:true}).hover();await page.getByRole('menuitemradio',{name:'Auto (3/4)',exact:true}).waitFor();await page.waitForTimeout(250);
 const name=baseline?'before':'after';await page.screenshot({path:resolve(out,name+'.png')});
 report.results.push({name,panels:await page.locator('.popup-glass-surface.omnibox-popup').evaluateAll(elements=>elements.map(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return{width:r.width,height:r.height,radius:s.borderRadius,background:s.backgroundImage,filter:s.backdropFilter};}))});
 }finally{await page.close();server.close();}
}}finally{await browser.close();writeFileSync(resolve(out,'report.json'),JSON.stringify(report,null,2));}
console.log(JSON.stringify(report,null,2));
