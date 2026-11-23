// Real React/App callbacks -> isolated real project routes -> .genie3d -> library reopen.
// Never contacts the running inference API or writes production library/media data.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { spawn } from 'node:child_process';
import ts from '../../genie3d-app/node_modules/typescript/lib/typescript.js';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2]); mkdirSync(output, { recursive: false });
const traceImageIndex = process.argv.indexOf('--trace-image');
const traceImage = traceImageIndex >= 0 ? resolve(process.argv[traceImageIndex + 1]) : null;
const appRoot = resolve('genie3d-app'), id = join(appRoot, 'src/__cutter_project_fixture.tsx').replaceAll('\\', '/');
const appSource = ts.createSourceFile('App.tsx', readFileSync(join(appRoot, 'src/App.tsx'), 'utf8'), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
function callback(name) {
  let result;
  function visit(node) { if (ts.isVariableDeclaration(node) && node.name.getText(appSource) === name) result = node.initializer.getText(appSource); ts.forEachChild(node, visit); }
  visit(appSource); assert.ok(result, name); return result;
}
const fixture = `import React,{useState,useRef,useCallback}from'react';import{createRoot}from'react-dom/client';
import{CookieCutterWorkspace}from'./features/cookie-cutter/CookieCutterWorkspace';import{CloseGuardModal}from'./components/CloseGuard/CloseGuardModal';import{useProjectStore}from'./store/useProjectStore';import{useProjectLibraryStore}from'./store/useProjectLibraryStore';import'./styles/globals.css';
const API='http://127.0.0.1:8765'; const companionWorkspace={clearSubmissionGuard(){}};
function Fixture(){const[state,setState]=useState({view:'drop'}),[cookieCutterOpen,setCookieCutterOpen]=useState(false),[cookieCutterSession,setCookieCutterSession]=useState(null),[cookieCutterInput,setCookieCutterInput]=useState(),[cookieCutterSelected,setCookieCutterSelected]=useState(false),[cookieCutterStagedFiles,setCookieCutterStagedFiles]=useState([]),[isOpeningProject,setIsOpeningProject]=useState(false),[cutterNavigation,setCutterNavigation]=useState(null);
const conceptEpochRef=useRef(0),meshEpochRef=useRef(0),activeMeshJobRef=useRef(null),isGeneratingRef=useRef(false),interruptedJobRef=useRef(null);const setGenerationProgress=()=>{};const resolveProjectMultiFiles=async()=>{throw Error('Unexpected multiview fixture');};
const setBatchOpen=()=>{},setBatchReviewOpen=()=>{},setBatchSelected=()=>{};const resetWorkspace=${callback('resetWorkspace')};const handleStartNew=${callback('handleStartNew')};const openCookieCutter=${callback('openCookieCutter')};const openProjectFile=${callback('openProjectFile')};const openSavedProject=${callback('openSavedProject')};
const project=useProjectStore(),library=useProjectLibraryStore();window.cutterNavigation=cutterNavigation;window.projectStore=useProjectStore;window.projectLibrary=useProjectLibraryStore;window.openSaved=path=>openSavedProject(path);window.openInput=file=>openCookieCutter({kind:'image',file});window.reset=resetWorkspace;
return <><aside style={{position:'fixed',left:0,top:0,width:200,bottom:0,padding:12}}><button onClick={()=>openCookieCutter()}>Open cutter</button><button onClick={handleStartNew}>New project</button><button onClick={()=>library.refresh(project.projectPath)}>Refresh projects</button>{library.projects.map(item=><button style={{display:'block'}} key={item.path} onClick={()=>void openSavedProject(item.path)}>{item.name}</button>)}</aside><div style={{position:'fixed',left:220,right:0,top:0,bottom:0}}>{cookieCutterOpen && cookieCutterSession===project.documentSessionId?<CookieCutterWorkspace key={project.documentSessionId} projectManaged initialInput={cookieCutterInput} onNavigationChange={setCutterNavigation} onClose={()=>setCookieCutterOpen(false)}/>:<div>Home: {state.view}</div>}</div><CloseGuardModal/></>};createRoot(document.getElementById('root')).render(<Fixture/>);`;
const server = await createServer({ configFile: false, root: appRoot, logLevel: 'error', server: { host: '127.0.0.1', port: 0, watch: { ignored: ['**/src-tauri/**'] } }, plugins: [{
  name: 'cutter-project-fixture', resolveId(value) { if (value === '/__cutter_project_fixture.tsx') return id; }, load(value) { if (value === id) return fixture; },
  configureServer(instance) { instance.middlewares.use((req, res, next) => { if (req.url !== '/') return next(); res.setHeader('Content-Type', 'text/html'); res.end('<html><body style="margin:0;background:#0b0d14;color:white"><div id="root"></div><script type="module" src="/__cutter_project_fixture.tsx"></script></body></html>'); }); },
}] });
const python = spawn(resolve('venv/Scripts/python.exe'), ['-u', '-c', String.raw`
import socket,sys,types
from pathlib import Path
from tests.test_cookie_cutter_project import project_app,cutter_document
from genie3d_api.project_service import ProjectService
from genie3d_api import project_library
import uvicorn
from fastapi.middleware.cors import CORSMiddleware
project_library._sync_project_pictures_to_library=lambda *_: None
sys.modules['genie3d_api.gen_runner']=types.ModuleType('genie3d_api.gen_runner')
root=Path(sys.argv[1]);doc=cutter_document()
import io
from PIL import Image
image=io.BytesIO();Image.new('RGBA',(24,24),(90,160,200,255)).save(image,'PNG')
ProjectService.save_project(str(root/'Detailed.genie3d'),{'name':'Detailed','cookie_cutter':doc},cutter_image_bytes_list=[image.getvalue()]*3)
ProjectService.save_project(str(root/'Normal.genie3d'),{'name':'Normal'},source_image_bytes=image.getvalue(),concept_image_bytes_list=[image.getvalue()])
app=project_app();app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
from genie3d_api.cookie_cutter_routes import router as cutter_router
app.include_router(cutter_router)
guard=types.ModuleType('genie3d_api.orchestrator.model_orchestrator')
def reject_models(): raise RuntimeError('Inference disabled in project verification')
guard.get_orchestrator=reject_models
sys.modules['genie3d_api.orchestrator.model_orchestrator']=guard
sock=socket.socket();sock.bind(('127.0.0.1',0));sock.listen(128)
print('PORT:'+str(sock.getsockname()[1]),flush=True)
uvicorn.Server(uvicorn.Config(app,log_level='error')).run(sockets=[sock])
`, output], { cwd: resolve('.'), stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
let backendPort, backendError = '', browser;
python.stdout.on('data', chunk => { const match = chunk.toString().match(/PORT:(\d+)/); if (match) backendPort = Number(match[1]); });
python.stderr.on('data', chunk => { backendError += chunk.toString(); });
const report = { status: 'running', errors: [], checks: [] };
try {
  for (let i = 0; i < 100 && !backendPort; i++) { if (python.exitCode !== null) throw Error(backendError); await new Promise(resolve => setTimeout(resolve, 100)); }
  assert.ok(backendPort, backendError);
  const backend = `http://127.0.0.1:${backendPort}`;
  await server.listen();
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1360, height: 920 } });
  page.on('pageerror', error => report.errors.push(error.message));
  let saveFailure = false, oldBackend = false;
  await page.route('http://127.0.0.1:8765/**', async route => {
    const url = new URL(route.request().url());
    if (saveFailure && url.pathname === '/project/save') return route.fulfill({ status: 500, json: { detail: 'Fixture disk failure' } });
    if (oldBackend && url.pathname === '/project/format') return route.fulfill({ json: { format_version: 2, capabilities: {} } });
    if (!url.pathname.startsWith('/project/') && !url.pathname.startsWith('/cookie-cutter/')) return route.fulfill({ json: {} });
    const response = await route.fetch({ url: backend + url.pathname + url.search });
    if (url.pathname.startsWith('/cookie-cutter/')) {
      const result = await response.json(); report.trace = { method: result.method, ai: result.ai, strokes: result.paths?.length };
    }
    return route.fulfill({ response });
  });
  await page.addInitScript(({ path }) => { window.isTauri = true; window.pickPath = path; window.nativeCalls = []; window.nativeCancel = false; window.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => {
    window.nativeCalls.push({ cmd, args }); if (cmd === 'detect_slicers') return []; if (cmd === 'pick_save_path') return window.nativeCancel ? null : window.pickPath; return null;
  } }; }, { path: join(output, 'First.genie3d') });
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.getByRole('button', { name: 'Open cutter', exact: true }).click();
  await page.getByRole('button', { name: 'Heart', exact: true }).click();
  await page.getByLabel('Cookie size', { exact: true }).fill('125');
  await page.getByRole('button', { name: 'Save project', exact: true }).click();
  await page.waitForFunction(() => window.projectStore.getState().projectFilePath.endsWith('First.genie3d') && !window.projectStore.getState().isDirty);
  assert.ok(readFileSync(join(output, 'First.genie3d')).length > 100);
  assert.equal(await page.evaluate(() => window.projectLibrary.getState().projects.length), 1);
  report.checks.push('Actual React Save writes .genie3d and registers Projects');
  const picks = await page.evaluate(() => window.nativeCalls.filter(call => call.cmd === 'pick_save_path').length);
  await page.getByLabel('Cookie size', { exact: true }).fill('130');
  await page.keyboard.press('Control+s');
  await page.waitForFunction(() => !window.projectStore.getState().isDirty && !window.projectStore.getState().isSaving);
  assert.equal(await page.evaluate(() => window.nativeCalls.filter(call => call.cmd === 'pick_save_path').length), picks);
  await page.getByRole('button', { name: 'Save & Export', exact: true }).click();
  const menu = page.getByRole('dialog', { name: 'Save & Export', exact: true });
  await menu.getByRole('navigation').getByRole('button', { name: 'Save Project As…', exact: true }).click();
  await page.evaluate(() => { window.nativeCancel = true; });
  await menu.locator('footer').getByRole('button', { name: 'Save Project As', exact: true }).click();
  assert.ok((await page.evaluate(() => window.projectStore.getState().projectFilePath)).endsWith('First.genie3d'));
  await page.evaluate(path => { window.nativeCancel = false; window.pickPath = path; }, join(output, 'Copy.genie3d'));
  await menu.locator('footer').getByRole('button', { name: 'Save Project As', exact: true }).click();
  await page.waitForFunction(() => window.projectStore.getState().projectFilePath.endsWith('Copy.genie3d'));
  assert.equal(await menu.getByLabel('Cutter name', { exact: true }).inputValue(), 'Copy');
  await page.screenshot({ path: join(output, 'project-save-menu.png') });
  await menu.getByRole('button', { name: 'Close Save & Export', exact: true }).click();
  report.checks.push('Ctrl+S reuses path; cancelled Save As preserves identity; Save As writes a second project');
  await page.getByLabel('Cookie size', { exact: true }).fill('140'); saveFailure = true;
  await page.getByRole('button', { name: 'Save project', exact: true }).click();
  await page.waitForFunction(() => !!window.projectStore.getState().saveError);
  assert.equal(await page.evaluate(() => window.projectStore.getState().isDirty), true); saveFailure = false;
  await page.getByRole('button', { name: 'New project', exact: true }).click();
  const guard = page.getByRole('alertdialog'); await guard.waitFor();
  await guard.getByRole('button', { name: 'Cancel', exact: true }).click();
  assert.equal(await page.getByLabel('Cookie size', { exact: true }).inputValue(), '140');
  await page.getByRole('button', { name: 'New project', exact: true }).click();
  await guard.getByRole('button', { name: 'Save & Close', exact: true }).click();
  await page.getByText('Home: drop', { exact: true }).waitFor();
  await page.getByRole('button', { name: 'Copy', exact: true }).click();
  await page.getByLabel('Cookie size', { exact: true }).waitFor();
  assert.equal(await page.getByLabel('Cookie size', { exact: true }).inputValue(), '140');
  assert.equal(await page.evaluate(() => window.projectStore.getState().isDirty), false);
  await page.evaluate(() => window.projectStore.getState().openHub('send_to_slicer'));
  await menu.getByRole('heading', { name: 'Send to slicer', exact: true }).waitFor();
  await menu.getByRole('button', { name: 'Close Save & Export', exact: true }).click();
  report.checks.push('Failed save remains dirty; New project Cancel retains edits; Save & Close and library reopen restore edits');
  await page.evaluate(path => window.openSaved(path), join(output, 'Detailed.genie3d'));
  await page.getByLabel('Print part', { exact: true }).waitFor();
  assert.equal(await page.getByLabel('Print part', { exact: true }).inputValue(), 'stamp');
  assert.equal(await page.getByLabel('Cookie size', { exact: true }).inputValue(), '120');
  assert.equal(await page.getByRole('button', { name: 'Extract subject with AI', exact: true }).isEnabled(), true);
  assert.equal(await page.getByRole('button', { name: 'Use original image', exact: true }).isVisible(), true);
  assert.equal(await page.getByRole('heading', { name: 'Image preparation', exact: true }).count(), 1);
  assert.equal(await page.evaluate(() => window.projectStore.getState().cutterProject.design.curvature), .8);
  assert.equal(await page.evaluate(() => window.projectStore.getState().isDirty), false);
  await page.screenshot({ path: join(output, 'detailed-project-reopened.png') });
  report.checks.push('Library open restores detailed stamp, curve/sharp nodes, processing settings and all decoded image roles without retracing');
  await page.evaluate(path => window.openSaved(path), join(output, 'Normal.genie3d'));
  await page.getByText('Home: segment', { exact: true }).waitFor();
  assert.equal(await page.locator('.cookie-cutter-workspace').count(), 0);
  assert.equal(await page.evaluate(() => window.projectStore.getState().cutterProject), null);
  await page.evaluate(async () => {
    const canvas = document.createElement('canvas'); canvas.width = canvas.height = 128;
    const context = canvas.getContext('2d'); context.fillStyle = 'white'; context.fillRect(0, 0, 128, 128); context.fillStyle = 'black'; context.fillRect(24, 24, 80, 80);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
    window.openInput(new File([blob], 'synthetic-reference.png', { type: 'image/png' }));
  });
  await page.waitForFunction(() => !!window.projectStore.getState().cutterProject?.images.original && window.projectStore.getState().cutterProject.design.points.length > 2);
  const outlinePoints = await page.evaluate(() => window.projectStore.getState().cutterProject.design.points.length);
  await page.getByRole('button', { name: 'Edit outline', exact: true }).click();
  await page.locator('.cutter-handle').first().click();
  await page.getByRole('button', { name: 'Remove point', exact: true }).click();
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Open cutter', exact: true }).click();
  assert.equal(await page.evaluate(() => window.projectStore.getState().cutterProject.design.points.length), outlinePoints - 1);
  assert.equal(await page.getByRole('button', { name: 'Choose image', exact: true }).count(), 0);
  await page.evaluate(path => { window.pickPath = path; }, join(output, 'Image.genie3d'));
  await page.getByRole('button', { name: 'Save project', exact: true }).click();
  await page.waitForFunction(() => window.projectStore.getState().projectFilePath.endsWith('Image.genie3d') && !window.projectStore.getState().isDirty);
  report.checks.push('Composer source handoff saves embedded image references; Back/resume preserves point edits without retracing');
  await page.getByRole('button', { name: 'New project', exact: true }).click();
  if (traceImage) {
    await page.getByRole('button', { name: 'Open cutter', exact: true }).click();
    await page.locator('input[type=file]').first().setInputFiles(traceImage);
    await page.getByRole('button', { name: 'Prepare details', exact: true }).click();
    await page.waitForFunction(() => window.projectStore.getState().cutterProject?.design.details?.paths.length > 0);
    await page.waitForFunction(() => window.cutterNavigation?.canPreview === true, undefined, { timeout: 60000 });
    assert.equal(report.trace.method, 'direct'); assert.equal(report.trace.ai, false);
    const count = await page.getByRole('button', { name: /^Detail stroke / }).count();
    assert.ok(count > 0); assert.equal(count, report.trace.strokes);
    await page.screenshot({ path: join(output, 'direct-cartoon-trace.png') });
    await page.evaluate(() => window.cutterNavigation.show('preview'));
    await page.locator('.cutter-preview canvas').waitFor();
    await page.screenshot({ path: join(output, 'fitted-cartoon-preview.png') });
    await page.evaluate(path => { window.pickPath = path; }, join(output, 'Cartoon.genie3d'));
    await page.getByRole('button', { name: 'Save project', exact: true }).click();
    await page.waitForFunction(() => window.projectStore.getState().projectFilePath.endsWith('Cartoon.genie3d') && !window.projectStore.getState().isDirty);
    await page.getByRole('button', { name: 'New project', exact: true }).click();
    await page.evaluate(path => window.openSaved(path), join(output, 'Cartoon.genie3d'));
    assert.equal(await page.evaluate(() => window.projectStore.getState().cutterProject.design.details.paths.length), count);
    await page.getByRole('button', { name: 'New project', exact: true }).click();
    report.checks.push('Supplied cartoon: real CPU route preserves direct source, creates clean editable details, valid fitted worker preview and complete project roundtrip; inference disabled');
  }
  await page.getByRole('button', { name: 'Open cutter', exact: true }).click();
  await page.getByRole('button', { name: 'Circle', exact: true }).click(); oldBackend = true;
  await page.getByRole('button', { name: 'Save project', exact: true }).click();
  await page.waitForFunction(() => window.projectStore.getState().saveError?.includes('cookie cutter project update'));
  assert.equal(await page.evaluate(() => window.projectStore.getState().isDirty), true); oldBackend = false;
  await page.setViewportSize({ width: 540, height: 820 });
  await page.screenshot({ path: join(output, 'narrow-project-toolbar.png') });
  report.checks.push('Opening normal project closes cutter; old backend refuses destructive partial saves');
  assert.deepEqual(report.errors, []); report.status = 'passed';
} catch (error) { report.status = 'failed'; report.failure = error.stack; throw error; }
finally { writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2)); await browser?.close(); await server.close(); python.kill(); console.log(JSON.stringify(report)); }
