// Build-only offline viewer. No browser/app launch and no network dependencies.
import {createRequire} from 'node:module';
import {readFileSync, writeFileSync} from 'node:fs';
import {resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
const repo = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(import.meta.url);
const {build} = require(resolve(repo, 'Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js'));
const root = resolve(process.argv[2]);
const report = JSON.parse(readFileSync(resolve(root, 'report.json'), 'utf8'));
if (!report.cases?.length) throw new Error('No completed analysis cases to review');
const cases = report.cases.map(c => JSON.parse(readFileSync(resolve(root, c.name, 'overlay.json'), 'utf8')));
const source = `
import * as THREE from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
const cases=window.analysisData,$=id=>document.getElementById(id);
let current,geometry,mesh,lines,risks,guides,controls,counts;
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));$('view').appendChild(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color('#e7e9eb');scene.add(new THREE.HemisphereLight(0xffffff,0x42494e,2));
const lamp=new THREE.DirectionalLight(0xffffff,2);lamp.position.set(2,3,4);scene.add(lamp);
const camera=new THREE.PerspectiveCamera(36,1,.001,10000);controls=new OrbitControls(camera,renderer.domElement);controls.addEventListener('change',draw);
function draw(){renderer.render(scene,camera)}
function size(){const r=$('view').getBoundingClientRect();renderer.setSize(r.width,r.height);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();draw()}
new ResizeObserver(size).observe($('view'));
function dispose(o){if(!o)return;scene.remove(o);o.geometry?.dispose();o.material?.dispose()}
function refresh(){
 const a=current.analysis,values=new Float32Array(current.vertices.length);values.fill(.7);
 if($('features').checked)for(const f of a.features){const color=f.kind==='plane'?[.2,.52,.7]:[.24,.64,.4];for(const id of f.source_vertices)values.set(color,id*3)}
 if($('ambiguous').checked)for(const id of a.ambiguous_vertices)values.set([.63,.32,.67],id*3);
 geometry.setAttribute('color',new THREE.BufferAttribute(values,3));
 lines.visible=$('edges').checked;risks.visible=$('risk').checked;guides.visible=$('guides').checked;
 const selection=$('feature').value;
 $('evidence').textContent=JSON.stringify(selection==='source'?{source:a.source,limits:a.limits,skipped:a.skipped,mapping:'Exact source vertex/face+barycentric anchors; no proxy was substituted',protection:'All geometry preserved; flags are conservative sampled risk evidence'}:[...a.features,...a.curves].find(f=>f.id===selection),null,2);
 draw()
}
function choose(name){
 current=cases.find(c=>c.name===name);dispose(mesh);dispose(lines);dispose(risks);dispose(guides);
 const a=current.analysis;geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(current.vertices,3));geometry.setIndex(current.faces);geometry.computeVertexNormals();
 mesh=new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({vertexColors:true,roughness:.75,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1}));scene.add(mesh);
 const edgeIds=[...a.edges.boundary_edges.flat(),...a.edges.sharp_edges.flat()];const wire=[];for(const id of edgeIds)wire.push(...current.vertices.slice(id*3,id*3+3));
 lines=new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(wire,3)),new THREE.LineBasicMaterial({color:0x172c36}));scene.add(lines);
 const dots=[];for(const id of a.protected_vertices)dots.push(...current.vertices.slice(id*3,id*3+3));
 risks=new THREE.Points(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(dots,3)),new THREE.PointsMaterial({color:0xb56630,size:a.source.extent*.003,sizeAttenuation:true}));scene.add(risks);
 const guide=[];for(const f of a.features.filter(f=>f.kind==='cylinder')){const c=new THREE.Vector3(...f.center),axis=new THREE.Vector3(...f.axis);guide.push(...c.clone().addScaledVector(axis,f.low).toArray(),...c.clone().addScaledVector(axis,f.high).toArray())}
 for(const f of a.curves){const n=new THREE.Vector3(...f.normal),helper=Math.abs(n.x)<.8?new THREE.Vector3(1,0,0):new THREE.Vector3(0,1,0),x=n.clone().cross(helper).normalize(),y=n.clone().cross(x),c=new THREE.Vector3(...f.center);for(let i=0;i<96;i++)for(const t of [i,i+1]){const angle=t*Math.PI/48;guide.push(...c.clone().addScaledVector(x,Math.cos(angle)*f.radius).addScaledVector(y,Math.sin(angle)*f.radius).toArray())}}
 guides=new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(guide,3)),new THREE.LineBasicMaterial({color:0x654675,depthTest:false,transparent:true,opacity:.8}));scene.add(guides);
 $('feature').replaceChildren();const option=(value,text)=>{const o=document.createElement('option');o.value=value;o.textContent=text;$('feature').appendChild(o)};
 option('source','Source / limitations');for(const f of [...a.features,...a.curves])option(f.id,f.kind+' / '+f.source_vertices.length+' vertices');
 const bounds=new THREE.Box3().setFromObject(mesh),c=bounds.getCenter(new THREE.Vector3()),s=bounds.getSize(new THREE.Vector3()).length();camera.position.copy(c).add(new THREE.Vector3(1.3,.8,1.6).normalize().multiplyScalar(s*1.7));camera.near=s*.001;camera.far=s*100;camera.updateProjectionMatrix();controls.target.copy(c);controls.update();
 $('summary').textContent=a.source.vertices.toLocaleString()+' unchanged source vertices · '+a.source.faces.toLocaleString()+' triangles · '+a.features.length+' primitive hypotheses · '+a.curves.length+' derived circles';
 counts={triangles:current.faces.length/3,features:a.features.length,sourceHash:a.source.geometry_sha256};refresh();size()
}
for(const c of cases){const o=document.createElement('option');o.value=c.name;o.textContent=c.name;$('case').appendChild(o)}
$('case').onchange=()=>choose($('case').value);for(const id of ['features','edges','risk','guides','ambiguous','feature'])$(id).onchange=refresh;
window.inspect=()=>counts;choose(cases[0].name);
`;
const result = await build({stdin:{contents:source,resolveDir:resolve(repo,'genie3d-app'),loader:'js'},bundle:true,write:false,format:'iife',minify:true});
const data = JSON.stringify(cases).replaceAll('<','\\u003c');
const qualification = report.qualification || report.stage;
const escape = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><title>Genie3D Surface v3 · Stage 1</title><style>
*{box-sizing:border-box}body{margin:0;font:14px system-ui;color:#1f2931;background:#f5f6f7}header{padding:18px 24px;border-bottom:1px solid #d8dde1}h1{font-size:21px;margin:0 0 8px}p{margin:6px 0}.controls{padding:12px 24px;display:flex;gap:18px;flex-wrap:wrap}select{max-width:340px}main{display:grid;grid-template-columns:minmax(0,1fr) 360px}#view{height:72vh;min-height:400px}aside{padding:12px;overflow:auto;max-height:75vh;border-left:1px solid #d8dde1}pre{font:12px/1.5 monospace;white-space:pre-wrap;word-break:break-word}footer{padding:14px 24px;font-size:12px}@media(max-width:800px){main{grid-template-columns:1fr}aside{max-height:40vh}}</style>
<header><h1>Surface v3 · Stage 1 recognition</h1><p>Original geometry, geometric hypotheses and protection evidence. Every region remains preserved.</p><p>${escape(qualification)}</p><p id="summary"></p></header>
<div class="controls"><label>Case <select id="case"></select></label><label><input id="features" type="checkbox" checked>Blue planes / green cylinders</label><label><input id="edges" type="checkbox" checked>Boundary / sharp edges</label><label><input id="guides" type="checkbox" checked>Axes / derived circles</label><label><input id="risk" type="checkbox">Amber protection risks</label><label><input id="ambiguous" type="checkbox" checked>Purple overlapping hypotheses</label></div>
<main><div id="view"></div><aside><label>Inspect evidence <select id="feature"></select></label><pre id="evidence"></pre></aside></main><footer>Drag to orbit · scroll to zoom. Source geometry is unchanged. Derived circles are reported, not independently recognized curves. Missing risk flags never authorize correction. No network access required.</footer>
<script>window.analysisData=${data};</script><script>${result.outputFiles[0].text.replaceAll('</script','<\\/script')}</script></html>`;
writeFileSync(resolve(root,'report.html'),html);
console.log(JSON.stringify({status:'built',cases:cases.length,browser_qa:'not-run',bytes:Buffer.byteLength(html)}));
