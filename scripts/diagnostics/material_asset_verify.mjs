// Real saved GLB in Three.js: relighting, novel views and portable export.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const [assetPath,cameraPath,outputPath,beforePath]=process.argv.slice(2).map(value=>resolve(value));
mkdirSync(outputPath,{recursive:false});
const asset=readFileSync(assetPath),camera=JSON.parse(readFileSync(cameraPath,'utf8'));
const before=beforePath?readFileSync(beforePath):null;
const fixture=`import * as THREE from'three';import{GLTFLoader}from'three/examples/jsm/loaders/GLTFLoader.js';
import{GLTFExporter}from'three/examples/jsm/exporters/GLTFExporter.js';import{RoomEnvironment}from'three/examples/jsm/environments/RoomEnvironment.js';
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setSize(640,640);renderer.setPixelRatio(1);
renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1;
document.body.appendChild(renderer.domElement);const scene=new THREE.Scene();scene.background=new THREE.Color('#10111a');
const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromScene(new RoomEnvironment(),.04).texture;
const key=new THREE.DirectionalLight('#ffffff',3);key.position.set(-3,5,4);scene.add(key);
const fill=new THREE.HemisphereLight('#ffffff','#22252d',.5);scene.add(fill);
const data=${JSON.stringify(camera)};const K=data.intrinsics,E=data.world_to_camera;
const view=new THREE.PerspectiveCamera(35,1,.01,100);const inverse=new THREE.Matrix4().set(...E.flat()).invert();
const sourcePosition=new THREE.Vector3().setFromMatrixPosition(inverse);const up=new THREE.Vector3(-E[1][0],-E[1][1],-E[1][2]);
const forward=new THREE.Vector3(E[2][0],E[2][1],E[2][2]);view.position.copy(sourcePosition);view.up.copy(up);view.lookAt(sourcePosition.clone().add(forward));
const n=.01,f=100,w=data.width,h=data.height;view.projectionMatrix.set(2*K[0][0]/w,0,1-2*K[0][2]/w,0,0,2*K[1][1]/h,2*K[1][2]/h-1,0,0,0,-(f+n)/(f-n),-2*f*n/(f-n),0,0,-1,0);view.projectionMatrixInverse.copy(view.projectionMatrix).invert();
const loader=new GLTFLoader();let current,original;window.ready=(async()=>{current=(await loader.loadAsync('/asset.glb')).scene;scene.add(current);
if(${Boolean(before)}){original=(await loader.loadAsync('/before.glb')).scene;original.visible=false;scene.add(original);}
await renderer.compileAsync(scene,view);window.renderAsset('reference','neutral');})();
window.renderAsset=(angle,lighting,before=false)=>{if(!current)return;current.visible=!before;if(original)original.visible=before;
key.color.set(lighting==='warm'?'#ffd0a0':lighting==='cool'?'#aecfff':'#ffffff');key.position.set(lighting==='warm'?4:-3,lighting==='cool'?1:5,lighting==='cool'?-3:4);
if(angle==='reference'){view.position.copy(sourcePosition);view.up.copy(up);view.lookAt(sourcePosition.clone().add(forward));}
else{const center=new THREE.Box3().setFromObject(current).getCenter(new THREE.Vector3());const radius=sourcePosition.distanceTo(center);const a=Number(angle)*Math.PI/180;
view.position.set(center.x+Math.sin(a)*radius,center.y+radius*.13,center.z+Math.cos(a)*radius);view.up.set(0,1,0);view.lookAt(center);}
renderer.render(scene,view);return{triangles:renderer.info.render.triangles,calls:renderer.info.render.calls};};
window.exportAsset=async()=>{current.visible=true;if(original)original.visible=false;const result=await new GLTFExporter().parseAsync(current,{binary:true});const response=await fetch('/roundtrip',{method:'POST',body:result});if(!response.ok)throw Error('Export receipt failed');return result.byteLength;};`;
const bundle=await build({bundle:true,write:false,format:'esm',platform:'browser',stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'js'}});
const js=bundle.outputFiles[0].text;
const server=createServer((request,response)=>{
  if(request.url==='/roundtrip'&&request.method==='POST'){
    const chunks=[];let size=0;request.on('data',chunk=>{size+=chunk.length;if(size>128*1024**2){request.destroy();return;}chunks.push(chunk);});
    request.on('end',()=>{writeFileSync(resolve(outputPath,'three-export.glb'),Buffer.concat(chunks));response.end('ok');});return;
  }
  const [type,body]=request.url==='/app.js'?['text/javascript',js]:request.url==='/asset.glb'?['model/gltf-binary',asset]:request.url==='/before.glb'?['model/gltf-binary',before]:
    ['text/html','<html><body style="margin:0"><script type="module" src="/app.js"></script></body></html>'];
  response.setHeader('Content-Type',type);response.end(body);
});
await new Promise(done=>server.listen(0,'127.0.0.1',done));
const report={status:'running',errors:[],views:[]};let browser;
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});
  const page=await browser.newPage({viewport:{width:640,height:640}});page.on('pageerror',error=>report.errors.push(error.message));
  await page.goto(`http://127.0.0.1:${server.address().port}`);await page.evaluate(()=>window.ready);
  for(const[angle,lighting,name,isBefore]of[['reference','neutral','reference-neutral',false],['reference','warm','reference-warm',false],['reference','cool','reference-cool',false],
    [90,'neutral','right',false],[180,'neutral','back',false],[-90,'neutral','left',false],...before?[['reference','neutral','before',true],[180,'neutral','before-back',true],[90,'neutral','before-right',true]]:[]]){
    const render=await page.evaluate(([angle,lighting,before])=>window.renderAsset(angle,lighting,before),[angle,lighting,isBefore]);
    assert.ok(render.triangles>0);await page.screenshot({path:resolve(outputPath,name+'.png')});report.views.push({name,...render});
  }
  report.export_bytes=await page.evaluate(()=>window.exportAsset());assert.ok(report.export_bytes>asset.length*.5);assert.deepEqual(report.errors,[]);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);throw error;}
finally{writeFileSync(resolve(outputPath,'report.json'),JSON.stringify(report,null,2));await browser?.close();await new Promise(done=>server.close(done));}
console.log(JSON.stringify(report));
