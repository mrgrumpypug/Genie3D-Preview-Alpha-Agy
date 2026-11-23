// Offline, inspectable report and actual Three GLB screenshots. Run after measurements.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const root = resolve(process.argv[2]);
const read = path => JSON.parse(readFileSync(resolve(root, path), 'utf8'));
const asset = (path, mime) => existsSync(resolve(root, path)) ? `data:${mime};base64,${readFileSync(resolve(root, path)).toString('base64')}` : null;
const cases = ['panda', 'car'].map(id => ({ id, run: read(`${id}/report.json`), measured: read(`${id}/measurements.json`),
  input: asset(`${id}/input.png`, 'image/png'),
  original: asset(`${id}/surface/original.glb`, 'model/gltf-binary'),
  delivered: asset(`${id}/delivered.glb`, 'model/gltf-binary'),
  proposal: asset(`${id}/surface/fit/proposal.glb`, 'model/gltf-binary'),
  doc: existsSync(resolve(root,`${id}/surface/fit/document.json`)) ? read(`${id}/surface/fit/document.json`) : null,
  camera: existsSync(resolve(root,`${id}/camera.json`)) ? read(`${id}/camera.json`) : null,
  silhouette: asset(`${id}/delivered-silhouette.png`, 'image/png') }));
const environment = read('environment.json');
const data = {cases, environment};
const fixture = `import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
const DATA=JSON.parse(document.getElementById('data').textContent);const $=id=>document.getElementById(id);
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setPixelRatio(1);
renderer.setSize(780,560);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;
$('viewer').appendChild(renderer.domElement);const scene=new THREE.Scene();scene.background=new THREE.Color('#eff1f4');
scene.add(new THREE.HemisphereLight(0xffffff,0x475369,2));const key=new THREE.DirectionalLight(0xffffff,3);key.position.set(-3,5,4);scene.add(key);
const camera=new THREE.PerspectiveCamera(35,780/560,.001,100);const orbit=new OrbitControls(camera,renderer.domElement);orbit.enableDamping=false;
orbit.addEventListener('change',()=>renderer.render(scene,camera));const loader=new GLTFLoader();let object,net,extent,center,frameBox,current,token=0;
function clear(value){if(!value)return;scene.remove(value);value.traverse(n=>{n.geometry?.dispose();if(n.material){for(const m of(Array.isArray(n.material)?n.material:[n.material]))m.dispose();}});}
function buildNet(doc){const lines=[],seen=new Set();for(const patch of doc.patches){const g=patch.controls;
for(let i=0;i<g.length;i++)for(let j=0;j<g[i].length;j++)for(const b of[i+1<g.length?g[i+1][j]:null,j+1<g[i].length?g[i][j+1]:null]){
if(b===null)continue;const a=g[i][j],k=a<b?a+','+b:b+','+a;if(seen.has(k))continue;seen.add(k);lines.push(...doc.points[a],...doc.points[b]);}}
const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(lines,3));
const material=new THREE.LineBasicMaterial({color:0x156875,transparent:true,opacity:.6,depthTest:true});
return new THREE.LineSegments(geometry,material);}
window.renderView=(angle='threequarter',controls=false)=>{if(!object)return;net&&(net.visible=controls);const r=extent*2.65;
camera.up.set(0,1,0);camera.aspect=780/560;camera.fov=35;camera.zoom=1;camera.updateProjectionMatrix();
if(angle==='reference'&&current.camera){const d=current.camera,E=d.world_to_camera,K=d.intrinsics;const inverse=new THREE.Matrix4().set(...E.flat()).invert();
camera.position.setFromMatrixPosition(inverse);camera.up.set(-E[1][0],-E[1][1],-E[1][2]);camera.lookAt(camera.position.clone().add(new THREE.Vector3(E[2][0],E[2][1],E[2][2])));
const n=.001,f=100,w=780,h=560,s=Math.min(w/d.width,h/d.height),dx=(w-d.width*s)/2,dy=(h-d.height*s)/2;
camera.projectionMatrix.set(2*K[0][0]*s/w,0,1-2*(K[0][2]*s+dx)/w,0,0,2*K[1][1]*s/h,2*(K[1][2]*s+dy)/h-1,0,0,0,-(f+n)/(f-n),-2*f*n/(f-n),0,0,-1,0);camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}else{const a=angle==='side'?Math.PI/2:angle==='back'?Math.PI:angle==='front'?0:Math.PI/5;
camera.position.set(center.x+Math.sin(a)*r,center.y+(angle==='threequarter'?.25:0)*r,center.z+Math.cos(a)*r);camera.lookAt(center);camera.updateMatrixWorld(true);
let span=0;for(const x of[frameBox.min.x,frameBox.max.x])for(const y of[frameBox.min.y,frameBox.max.y])for(const z of[frameBox.min.z,frameBox.max.z]){
const p=new THREE.Vector3(x,y,z).project(camera);span=Math.max(span,Math.abs(p.x),Math.abs(p.y));}
camera.zoom=.86/span;camera.updateProjectionMatrix();}
orbit.target.copy(center);renderer.render(scene,camera);return{triangles:renderer.info.render.triangles,lines:renderer.info.render.lines};};
window.selectModel=async(id,kind='delivered')=>{const ticket=++token;current=DATA.cases.find(x=>x.id===id);const uri=current[kind];if(!uri)throw Error('Model unavailable');
const result=await loader.parseAsync(Uint8Array.from(atob(uri.split(',')[1]),c=>c.charCodeAt(0)).buffer,'');if(ticket!==token)return;
clear(object);clear(net);object=result.scene;object.traverse(n=>{if(n.isMesh){n.material?.dispose();n.material=new THREE.MeshStandardMaterial({color:0xc5c9cf,roughness:.68,metalness:0,side:THREE.DoubleSide});}});scene.add(object);
const reference=await loader.parseAsync(Uint8Array.from(atob(current.original.split(',')[1]),c=>c.charCodeAt(0)).buffer,'');
const bounds=new THREE.Box3().setFromObject(reference.scene);frameBox=bounds.clone();center=bounds.getCenter(new THREE.Vector3());extent=Math.max(...bounds.getSize(new THREE.Vector3()).toArray());clear(reference.scene);
net=kind==='proposal'&&current.doc?buildNet(current.doc):null;if(net)scene.add(net);
$('case').value=id;$('kind').value=kind;$('angle').value='threequarter';$('input').src=current.input;$('input').alt=current.run.object+' input image';
$('label').textContent=current.run.object+' — '+(kind==='proposal'&&!current.run.surface?.accepted?'REJECTED proposal, for inspection only':kind);
$('controls').disabled=!net;$('controls').checked=false;
$('download').href=uri;$('download').download=id+'-'+kind+'.glb';return window.renderView();};
$('case').onchange=()=>window.selectModel($('case').value,$('kind').value);$('kind').onchange=()=>window.selectModel($('case').value,$('kind').value);
$('controls').onchange=()=>window.renderView($('angle').value,$('controls').checked);$('angle').onchange=()=>window.renderView($('angle').value,$('controls').checked);
window.ready=window.selectModel('panda');`;
const bundle = await build({bundle:true,write:false,format:'iife',platform:'browser',minify:true,
  stdin:{contents:fixture,resolveDir:resolve('genie3d-app'),loader:'js'}});
const escape = value => String(value??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = value => value == null ? 'not measured' : value.toFixed(4)+'%';
const gib = value => value == null ? 'not measured' : (value/1024**3).toFixed(2)+' GiB';
const sections = cases.map(c => {const m=c.measured,s=c.run.surface,r=c.run.resources,d=m.deviation;
const rows = [ ['Fresh job',c.run.job_id],['Generation + finish wall time',c.run.elapsed_seconds.toFixed(1)+' s (includes3s settled sample)'],
['Finish outcome',s?.accepted?'Accepted':'REJECTED — '+(s?.reason??'see raw report')],['Finish engine time',s?.elapsed_seconds?.toFixed(2)+' s'],
['Triangles: original → proposal → delivered',[m.original?.triangles,m.proposal?.triangles,m.delivered?.triangles].join(' → ')],
['Components: original → proposal → delivered',[m.original?.components,m.proposal?.components,m.delivered?.components].join(' → ')],
['Euler characteristic: original → proposal → delivered',[m.original?.euler_number,m.proposal?.euler_number,m.delivered?.euler_number].join(' → ')],
['Watertight: original → proposal → delivered',[m.original?.watertight,m.proposal?.watertight,m.delivered?.watertight].join(' → ')],
['Boundary edges: original → proposal → delivered',[m.original?.boundary_edges,m.proposal?.boundary_edges,m.delivered?.boundary_edges].join(' → ')],
['Proposed patches / controls',s?.patch_count+' / '+s?.control_count],['Independent deviation p95 / sampled max',pct(d?.p95_percent)+' / '+pct(d?.maximum_percent)],
['Proposed enclosed-volume change (closed meshes only)',d?.volume_change_percent==null?'Undefined for open/orientation-invalid proposal':pct(d.volume_change_percent)],
['Shared-edge position gap (model units)',s?.continuity?.max_position_gap?.toExponential(3)],
['Tangent-plane angle p95 (includes intentional creases)',s?.continuity?.tangent_plane_angle_degrees?.p95?.toFixed(2)+'°; exact G1/G2 not enforced'],
['Fitted outline IoU: original / proposal / delivered',
[m.silhouette?.original?.iou,m.silhouette?.proposal?.iou,m.silhouette?.delivered?.iou].map(v=>v?.toFixed(4)??'not measured').join(' / ')],
['Original geometry retained in delivered file',String(m.original_geometry_retained)],
['Peak sampled API tree RSS',gib(r.peak_api_tree_rss_bytes)],['Peak sampled API tree private commit',gib(r.peak_api_tree_private_bytes)],
['Minimum sampled available RAM',gib(r.minimum_available_ram_bytes)],['Peak sampled system VRAM',r.peak_system_gpu_used_mib+' MiB'],
['Input SHA256',c.run.input_sha256],['Delivered SHA256',c.run.delivered_sha256]];
return '<section><h2>'+escape(c.run.object)+'</h2><div class="gallery">'+
[['input.png','Input image'],['original-threequarter.png','Fresh generated geometry'],['delivered-threequarter.png','Delivered geometry'],['proposal-controls.png','Proposed control net — '+(s?.accepted?'accepted':'rejected')],['delivered-back.png','Delivered back view'],['delivered-silhouette.png','Outline: overlap grey, input-only red, model-only blue']].map(([file,label])=>'<figure><img src="'+c.id+'/'+file+'" alt="'+escape(label)+'"><figcaption>'+escape(label)+'</figcaption></figure>').join('')+'</div><table>'+rows.map(([a,b])=>'<tr><th>'+escape(a)+'</th><td>'+escape(b)+'</td></tr>').join('')+'</table><p><a href="'+c.id+'/report.json">Run JSON</a> · <a href="'+c.id+'/measurements.json">Independent measurements</a> · <a href="'+c.id+'/resources.jsonl">Resource samples</a> · <a href="'+c.id+'/delivered.glb">Delivered GLB</a></p></section>';}).join('');
const html = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Surface finish — two fresh image trials</title><style>body{font:15px/1.5 system-ui;margin:0;color:#242b34;background:#fafbfc}main{max-width:1240px;margin:32px auto;padding:0 24px}h1{font-size:28px}h2{font-size:21px;margin-top:40px}p{max-width:1000px}a{color:#136574}button,select{font:inherit;padding:6px}nav{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin:16px 0}.live{display:grid;grid-template-columns:1fr 260px;gap:20px;align-items:center}canvas{width:100%;height:auto}#input{width:100%;background:#e8ebef}.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}figure{margin:0}figure img{width:100%;height:230px;object-fit:contain;background:#eff1f4}figcaption{font-size:13px;color:#586370}table{border-collapse:collapse;width:100%;margin-top:18px}th,td{padding:7px 10px;border-bottom:1px solid #d8dde2;text-align:left;vertical-align:top}th{width:42%;font-weight:500}td{overflow-wrap:anywhere}small{color:#586370}@media(max-width:700px){.live{grid-template-columns:1fr}.gallery{grid-template-columns:1fr 1fr}#input{max-width:240px}th{width:45%}}</style><main><h1>Surface finish: two fresh image → 3D trials</h1><p>7 November 2026 · Production local API · Hunyuan3D2.1,40steps, guidance7.5, octree256. Surface finish strength0.3/detail0.75. Texture generation and bas-relief off. Both source images were existing segmented inputs; both meshes were freshly generated for this test.</p><p><strong>These tests evaluate reconstruction and preservation separately.</strong> Finish deviation is relative to the generated mesh. Fitted silhouette IoU is optimized single-view outline agreement. Neither establishes absolute3D accuracy; no ground-truth scans or physical dimensions were supplied. Rejected proposals are never presented as delivered refinements.</p><nav><label>Object <select id="case"><option value="panda">Panda figurine</option><option value="car">Car</option></select></label><label>Geometry <select id="kind"><option value="delivered">Delivered result</option><option value="original">Fresh original</option><option value="proposal">Surface proposal (check outcome)</option></select></label><label>View <select id="angle"><option value="threequarter">Three-quarter</option><option value="front">Front</option><option value="side">Side</option><option value="back">Back</option><option value="reference">Fitted input camera</option></select></label><label><input id="controls" type="checkbox">Control net</label><a id="download">Download displayed GLB</a></nav><div class="live"><div><strong id="label"></strong><div id="viewer"></div><small>Drag to orbit; scroll to zoom. All views use the original model bounds. Neutral clay shading deliberately excludes appearance/textures.</small></div><div><img id="input" alt="Input image"><small>Actual segmented input</small></div></div>'+sections+'<section><h2>Verification method and limits</h2><p>Focused regression suite:18passed. Each trial used the production /generate endpoint with the Surface finish switch enabled and waited for final status/hardware cleanup before the next. Native fitting used Truck, quadfit and deterministic single-thread Instant Meshes. Independent distance sampling uses seed20261107,4096area samples and up to4096vertices per direction; exact point-to-triangle queries, normalized by the largest original extent. The reported maximum is sampled, not a proven Hausdorff bound. JSON and NPZ artifacts preserve the measurements.</p><p>Resource samples are approximately1second apart plus GPU-query overhead. RSS is the API and descendant working set including its baseline; private commit can include paged allocations and is not resident RAM. VRAM includes the desktop. Sampled peaks can miss short spikes. No memory cleaner, model reuse or guard relaxation was used. Single-image inference seed is unspecified because this production route exposes no seed field; deterministic full image-to-3D reproducibility is not claimed.</p><p>Hardware: '+escape(environment.gpu)+' · '+gib(environment.physical_ram_bytes)+' RAM. <a href="environment.json">Environment and source hashes</a> · <a href="runs.json">Full run records</a> · <a href="measurements.json">Independent measurements</a></p></section></main><script id="data" type="application/json">'+JSON.stringify(data).replaceAll('<','\\u003c')+'</script><script>'+bundle.outputFiles[0].text.replaceAll('</script','<\\/script')+'</script></html>';
writeFileSync(resolve(root,'report.html'),html);
const report={status:'running',errors:[],views:[]};let browser;
try{
  browser=await chromium.launch({headless:true,channel:'msedge'});const page=await browser.newPage({viewport:{width:1240,height:950}});
  page.on('pageerror',error=>report.errors.push(error.message));await page.goto('file:///'+resolve(root,'report.html').replaceAll('\\','/'));await page.evaluate(()=>window.ready);
  for(const c of cases)for(const kind of ['original','delivered',...(c.proposal?['proposal']:[])]){
    await page.evaluate(([id,kind])=>window.selectModel(id,kind),[c.id,kind]);
    for(const angle of kind==='proposal'?['threequarter']:['threequarter','side','back','reference']){
      const result=await page.evaluate(([angle])=>window.renderView(angle,false),[angle]);assert.ok(result.triangles>0);
      await page.locator('canvas').screenshot({path:resolve(root,c.id,kind+'-'+angle+'.png')});report.views.push({case:c.id,kind,angle,...result});
    }
    if(kind==='proposal'&&c.doc){const result=await page.evaluate(()=>window.renderView('threequarter',true));assert.ok(result.lines>0);
      await page.locator('canvas').screenshot({path:resolve(root,c.id,'proposal-controls.png')});report.views.push({case:c.id,kind,angle:'controls',...result});}
  }
  await page.reload();await page.evaluate(()=>window.ready);await page.screenshot({path:resolve(root,'report-top.png')});
  const comparison=await browser.newPage({viewport:{width:1500,height:1100}});
  await comparison.setContent('<html><style>body{font:17px/1.4 system-ui;color:#202832;margin:30px;background:white}h1{font-size:28px;margin:0}h2{font-size:22px;margin:18px 0 4px}p{margin:4px 0;color:#52606d}.row{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}figure{margin:0}img{height:320px;width:100%;object-fit:contain;background:#eff1f4}figcaption{font-size:16px}small{font-size:14px}</style><h1>Two fresh image → 3D tests</h1><p>Production Hunyuan3D2.1 ·40steps ·octree256 ·Surface finish enabled ·7November2026</p>'+cases.map(c=>'<h2>'+escape(c.run.object)+'</h2><p>Surface finish: '+escape(c.run.surface?.accepted?'ACCEPTED':'REJECTED — original retained')+' · '+c.run.elapsed_seconds.toFixed(1)+'s total · original '+c.measured.original.triangles.toLocaleString()+'triangles</p><div class="row">'+[['input.png','Input image'],['delivered-threequarter.png','Delivered 3D model — neutral clay'],['proposal-controls.png','Proposed control net — '+(c.run.surface?.accepted?'accepted':'rejected')]].map(([path,label])=>'<figure><img src="'+asset(c.id+'/'+path,'image/png')+'"><figcaption>'+escape(label)+'</figcaption></figure>').join('')+'</div>').join('')+'<p><small>Fresh inference, no cached models. Clay views show geometry, not generated textures. Finish proposals are measured against generated originals; no ground-truth3D accuracy is established. Full topology, deviation, silhouette, timing, memory and hashes are in report.html.</small></p></html>');
  await comparison.screenshot({path:resolve(root,'comparison.png'),fullPage:true});await comparison.close();
  assert.deepEqual(report.errors,[]);report.status='passed';
}catch(error){report.status='failed';report.error=String(error);throw error;}
finally{writeFileSync(resolve(root,'render-report.json'),JSON.stringify(report,null,2));await browser?.close();}
console.log(JSON.stringify(report));
