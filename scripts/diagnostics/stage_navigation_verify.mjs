// Actual App, synthetic assets and intercepted API/native adapters. No live app restart or inference.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2]); mkdirSync(output, { recursive: false });
const appRoot = resolve('genie3d-app'), fixtureId = join(appRoot, 'src/__stage_fixture.tsx').replaceAll('\\', '/');
const fixture = `import React from'react';import{createRoot}from'react-dom/client';import App from'./App';
import{useProjectStore}from'./store/useProjectStore';import{useProjectExplorer}from'./store/useProjectExplorer';
import{useStageNavigation}from'./features/navigation/store';import{useDevStore}from'./store/useDevStore';
import{useDocumentDock}from'./features/documents/store';import{sampleOutline,DEFAULT_SETTINGS}from'./features/cookie-cutter/model';
import{decodeCutterImage}from'./features/cookie-cutter/image';import{BoxGeometry,Mesh,MeshStandardMaterial,Scene}from'three';import{GLTFExporter}from'three/examples/jsm/exporters/GLTFExporter.js';
useDevStore.setState({legacyGeneration:false});
window.fixture={project:useProjectStore,explorer:useProjectExplorer,stage:useStageNavigation,dev:useDevStore,dock:useDocumentDock,
async reset(){while(useStageNavigation.getState().busy||useProjectExplorer.getState().navigating)await new Promise(done=>setTimeout(done,10));window.dispatchEvent(new Event('genie:project-deleted'));await new Promise(done=>setTimeout(done,500));},
async image(){const canvas=document.createElement('canvas');canvas.width=canvas.height=128;const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,128,128);ctx.fillStyle='black';ctx.fillRect(24,24,80,80);return new Promise(resolve=>canvas.toBlob(blob=>resolve(new File([blob],'source.png',{type:'image/png'}))));},
async cutter(){await this.reset();await new Promise(done=>setTimeout(done,100));const image=await decodeCutterImage(await this.image());useProjectStore.getState().updateCutterProject({schema_version:1,design:{version:1,name:'Fixture cutter',points:sampleOutline('heart'),settings:{...DEFAULT_SETTINGS},curvature:0},sourceName:'source.png',prompt:'A fixture cutter',editor:{mode:'auto',threshold:128,tolerance:3,detailThreshold:160,minimumLength:8,editDetails:false,preview:false,raw:null},images:{original:image,image,drawing:image}});},
async normal(multi=false){await this.reset();await new Promise(done=>setTimeout(done,100));const project=useProjectStore.getState(),file=await this.image();if(multi){const files=[file,new File([file],'other.png',{type:'image/png'})];project.setMultiFiles(files);for(const source of files)await project.setPhotoSelection(source,source,true);}else{project.setSourceAsset({file,blob:file,url:URL.createObjectURL(file),sourceKind:'imported'});project.recordConceptIteration(file,URL.createObjectURL(file),undefined,undefined,'imported');project.updateConceptMask(useProjectStore.getState().activeConceptId,file,URL.createObjectURL(file));}const scene=new Scene();scene.add(new Mesh(new BoxGeometry(),new MeshStandardMaterial()));const buffer=await new GLTFExporter().parseAsync(scene,{binary:true});const blob=new Blob([buffer],{type:'model/gltf-binary'});project.recordMeshVersion(URL.createObjectURL(blob),blob,blob.size,24,12,{generation:multi?{input_count:2}:{},sourceConceptId:useProjectStore.getState().activeConceptId});useProjectStore.setState({isDirty:false});},
};createRoot(document.getElementById('root')).render(<React.StrictMode><App/></React.StrictMode>);`;
const server = await createServer({ configFile: false, root: appRoot, logLevel: 'error', server: { host: '127.0.0.1', port: 0, watch: { ignored: ['**/src-tauri/**'] } }, plugins: [{
  name: 'stage-fixture',
  resolveId(id) { if (id === '/__stage_fixture.tsx') return fixtureId; if (id === '@tauri-apps/api/event') return '\0stage-events'; },
  load(id) { if (id === fixtureId) return fixture; if (id === '\0stage-events') return 'export async function listen(){return ()=>{}};export async function emit(){};'; },
  configureServer(instance) { instance.middlewares.use((req, res, next) => { if (req.url !== '/') return next(); res.setHeader('Content-Type', 'text/html'); res.end('<html><body style="margin:0;background:#080b12"><div id="root"></div><script type="module" src="/__stage_fixture.tsx"></script></body></html>'); }); },
}] });
const report = { status: 'running', errors: [], checks: [], writes: [] };const check=text=>{report.checks.push(text);console.log(text);}; let browser, page;
try {
  await server.listen(); browser = await chromium.launch({ headless: true, channel: 'msedge' });
  page = await browser.newPage({ viewport: { width: 1360, height: 920 } });
  page.on('pageerror', error => report.errors.push(error.message));
  await page.addInitScript(() => {
    localStorage.setItem('genie3d:document_preferences:v1', JSON.stringify({ dock: false, history: false, width: 380 }));
    window.isTauri = false;
    window.__TAURI_INTERNALS__ = { metadata: { currentWindow: { label: 'main' }, currentWebview: { label: 'main' } }, transformCallback: () => 1,
      invoke: async cmd => cmd === 'backend_status' ? { phase: 'running' } : cmd === 'detect_slicers' ? [] : cmd.endsWith('is_maximized') ? false : null };
  });
  await page.route('http://127.0.0.1:8765/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (route.request().method() === 'POST') report.writes.push(path);
    if (/\/(generate|reconstruct|text2image|extract|prepare|start)$/.test(path)) throw Error(`Unexpected work: ${path}`);
    const response = path === '/boot_status' ? { progress: 100, status: 'Ready' }
      : path === '/health' ? { status: 'ok' }
        : path === '/setup/status' ? { phase: 'ready' }
          : path === '/hardware' ? { tier: 'High', gpu: { name: 'Fixture', vram_total: 8192, vram_used: 0 }, ram: { total: 32, used: 4 } }
            : path === '/models/preflight' ? { models: [], total_vram_mb: 8192 }
              : path === '/materials/capabilities' ? { ready: false }
                : path.startsWith('/batches/') && /\/queue$/.test(path) ? { id: 'queue', name: 'Fixture queue', total: 0, items: [], status: 'DRAFT', counts: {}, progress: 0, mode: 'tandem', effective_workers: 1 }
                  : { items: [], projects: [], groups: [], models: [], count: 0, status: 'ok' };
    return route.fulfill({ json: response });
  });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`, { waitUntil: 'domcontentloaded', timeout: 120000 });
  const back = page.getByRole('button', { name: 'Navigation back', exact: true }), forward = page.getByRole('button', { name: 'Navigation forward', exact: true });
  await back.waitFor(); assert.equal(await back.count(), 1); assert.equal(await forward.count(), 1);
  assert.equal(await back.isDisabled(), true); assert.equal(await forward.isDisabled(), true);
  await page.waitForTimeout(2400);
  check('Standard titlebar controls render with legacy history:false; empty stages disabled');

  await page.evaluate(() => window.fixture.cutter());
  await forward.waitFor({ state: 'visible' }); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'cutter');
  await forward.click(); await page.getByRole('region', { name: 'Cookie cutter', exact: true }).waitFor();
  await page.waitForFunction(() => window.fixture.stage.getState().forward === 'cutter-preview');
  assert.equal(await page.getByRole('button', { name: 'Close cookie cutter', exact: true }).count(), 0);
  await page.getByLabel('Cookie size', { exact: true }).fill('125');
  await page.waitForFunction(() => window.fixture.stage.getState().forward === 'cutter-preview');
  const design = await page.evaluate(() => JSON.stringify(window.fixture.project.getState().cutterProject.design));
  const undo = page.getByRole('button', { name: 'Undo outline', exact: true });
  assert.equal(await undo.isEnabled(), true);
  await forward.click(); await page.locator('.cutter-preview canvas').waitFor();
  assert.equal(await forward.isDisabled(), true); await back.click();
  assert.equal(await undo.isEnabled(), true);
  await back.click(); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'cutter');
  assert.equal(await page.getByRole('region', { name: 'Cookie cutter', exact: true }).count(), 0);
  await forward.click(); assert.equal(await undo.isEnabled(), true);
  assert.equal(await page.evaluate(() => JSON.stringify(window.fixture.project.getState().cutterProject.design)), design);
  check('Cutter editor/preview/composer stage sequence preserves design and local Undo/Redo');

  await page.waitForFunction(() => window.fixture.stage.getState().forward === 'cutter-preview');
  await forward.click(); await page.locator('.cutter-preview canvas').waitFor();
  await page.getByRole('button', { name: 'Show project structure', exact: true }).click();
  await page.getByRole('button', { name: 'Original image', exact: true }).click();
  await page.locator('.project-asset-view main img').waitFor(); assert.equal(await forward.isDisabled(), true);
  assert.equal(await page.locator('.cookie-cutter-workspace canvas').count(), 0);
  await back.click(); await page.getByRole('region', { name: 'Cookie cutter', exact: true }).waitFor();
  await page.locator('.cutter-preview canvas').waitFor(); await back.click();
  await page.getByRole('button', { name: 'Detail strokes', exact: true }).click();
  await page.getByLabel('Editable cookie impression lines', { exact: true }).waitFor();
  await page.getByRole('button', { name: 'Cutter settings', exact: true }).click();
  await page.getByRole('heading', { name: 'Cutter settings (mm)', exact: true }).waitFor();
  await back.click();
  await page.getByRole('button', { name: 'Save & Export', exact: true }).filter({ hasText: 'Save & Export' }).click();
  await page.getByRole('dialog', { name: 'Save & Export', exact: true }).waitFor();
  assert.equal(await forward.isDisabled(), true); await back.click();
  await page.getByRole('dialog', { name: 'Save & Export', exact: true }).waitFor({ state: 'hidden' });
  await page.screenshot({ path: join(output, 'cutter-project-desktop.png') });
  check('Cutter Project panel shows actual source/prompt/design/settings/export; side views return to owning stage');

  await page.setViewportSize({ width: 700, height: 700 });
  await page.getByRole('button', { name: 'Original image', exact: true }).click();
  await page.waitForFunction(() => !window.fixture.explorer.getState().open);
  await back.click(); await page.screenshot({ path: join(output, 'cutter-narrow.png') });
  await page.setViewportSize({ width: 1360, height: 920 });
  await page.evaluate(() => window.fixture.explorer.getState().setOpen(false));
  await page.evaluate(() => window.fixture.project.setState({ isSaving: true }));
  assert.equal(await back.isDisabled(), true); assert.equal(await forward.isDisabled(), true);
  await page.evaluate(() => window.fixture.project.setState({ isSaving: false }));
  check('Narrow panel dismissal and save-operation disabled state');

  await page.evaluate(() => window.fixture.normal());
  await page.waitForFunction(() => window.fixture.stage.getState().forward === 'image');
  await forward.click(); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'model');
  assert.equal(await page.getByRole('button', { name: '← Back', exact: true }).count(), 0);
  assert.equal(await page.getByRole('button', { name: 'Forward →', exact: true }).count(), 0);
  await page.waitForFunction(() => [...document.querySelectorAll('button')].some(button => button.textContent.includes('Generate 3D') && !button.disabled));
  const concept = await page.evaluate(() => window.fixture.project.getState().activeConceptId);
  await forward.click(); await page.waitForFunction(() => window.fixture.project.getState().activeMeshBlobSupplier !== null);
  await page.waitForTimeout(600);
  await back.click(); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'model');
  assert.equal(await page.evaluate(() => window.fixture.project.getState().activeConceptId), concept);
  await page.keyboard.press('Alt+ArrowLeft'); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'image');
  await page.keyboard.press('Alt+ArrowRight'); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'model');
  check('Actual image/mask/model components retain selected assets and share keyboard stage navigation');

  await page.evaluate(() => window.fixture.normal(true));
  await page.waitForFunction(() => window.fixture.stage.getState().forward === 'photos');
  await forward.click(); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'model');
  await back.click(); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'photos');
  assert.equal(await page.evaluate(() => window.fixture.project.getState().multiFiles.length), 2);
  check('Actual multi-image review Back preserves original files for composer and Forward');
  await page.evaluate(() => window.fixture.reset());
  await page.waitForFunction(() => window.fixture.stage.getState().forward === null && !window.fixture.stage.getState().busy);
  await page.getByRole('button', { name: 'Tools', exact: true }).click();
  await page.getByRole('menuitemcheckbox', { name: 'Batch processing', exact: true }).click();
  await page.locator('textarea').fill('A toy car'); await page.locator('textarea').press('Enter');
  await page.getByRole('region', { name: 'Batch review workspace', exact: true }).waitFor();
  assert.equal(await page.getByRole('button', { name: '← Back', exact: true }).count(), 0);
  assert.equal(await forward.isDisabled(), true);
  await back.click(); await page.waitForFunction(() => window.fixture.stage.getState().forward === 'batch-review');
  await forward.click(); await page.getByRole('region', { name: 'Batch review workspace', exact: true }).waitFor();
  await back.click();
  await page.evaluate(() => window.dispatchEvent(new CustomEvent('genie:open-batch', { detail: 'queue' })));
  await page.getByRole('dialog', { name: 'Batch processing', exact: true }).waitFor();
  await back.click(); await page.getByRole('region', { name: 'Batch review workspace', exact: true }).waitFor();
  assert.equal(await forward.isEnabled(), true); await forward.click();
  await page.getByRole('dialog', { name: 'Batch processing', exact: true }).waitFor();
  check('Batch review/composer/existing queue use available stages without submitting a batch');
  assert.deepEqual(report.errors, []);
  assert.equal(report.writes.some(path => /\/(generate|reconstruct|text2image)$/.test(path)), false);
  report.status = 'PASS'; writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2)); console.log(JSON.stringify(report));
} catch (error) {
  report.status = 'FAIL'; report.failure = String(error); writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2));
  await page?.screenshot({ path: join(output, 'failure.png') }); throw error;
} finally { await browser?.close(); await server.close(); }
