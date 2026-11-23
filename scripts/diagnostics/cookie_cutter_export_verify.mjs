// Production front-end geometry/GLB → existing live API 3MF; no GPU work or project mutation.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
registerHooks({resolve(specifier,context,next){try{return next(specifier,context);}catch(e){if(specifier.startsWith('.')&&!/\.[a-z]+$/i.test(specifier))return next(`${specifier}.ts`,context);throw e;}}});
const Module=(await import('../../genie3d-app/node_modules/manifold-3d/manifold.js')).default;
const {buildCutter,binaryStl}=await import('../../genie3d-app/src/features/cookie-cutter/geometry.ts');
const {DEFAULT_SETTINGS,DEFAULT_DETAILS,sampleOutline,parseDesign,outlineSvg}=await import('../../genie3d-app/src/features/cookie-cutter/model.ts');
const {cutterGlb,exportCutter3mf}=await import('../../genie3d-app/src/features/cookie-cutter/export.ts');
globalThis.FileReader=class{readAsArrayBuffer(blob){blob.arrayBuffer().then(value=>{this.result=value;this.onloadend?.();});}};
const output=resolve(process.argv[2]);mkdirSync(output,{recursive:false});const wasm=await Module();wasm.setup();
const results=[];
const drawing=process.argv[3]?JSON.parse(readFileSync(resolve(process.argv[3]),'utf8')):null;
const design=drawing?parseDesign(JSON.stringify(drawing.version===1?drawing:{version:1,name:'Pug cookie cutter',points:drawing.points,settings:DEFAULT_SETTINGS,details:{...DEFAULT_DETAILS,paths:drawing.paths}})):null;
if(design&&process.argv.includes('--smooth'))design.curvature=.8;
if(design){writeFileSync(join(output,'Pug.cookie.json'),JSON.stringify(design,null,2));writeFileSync(join(output,'Pug.svg'),outlineSvg(design));}
for(const kind of drawing?['combined','stamp','outline']:['heart','star','circle']){
  const mesh=design?buildCutter(wasm,design.points,design.settings,{...design.details,mode:kind},design.curvature,design.cornerPoints):buildCutter(wasm,sampleOutline(kind),{...DEFAULT_SETTINGS,size:100});
  const glb=await cutterGlb(mesh);writeFileSync(join(output,`${kind}.glb`),Buffer.from(await glb.arrayBuffer()));writeFileSync(join(output,`${kind}.stl`),Buffer.from(binaryStl(mesh)));
  const path=await exportCutter3mf(mesh,kind,AbortSignal.timeout(30000),join(output,`${kind}.3mf`));assert.ok(path);
  results.push({kind,path,dimensions:mesh.dimensions,volume:mesh.volume,triangles:mesh.triangles});
}
writeFileSync(join(output,'frontend-report.json'),JSON.stringify({status:'passed',results},null,2));console.log(JSON.stringify({status:'passed',results}));
