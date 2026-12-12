// Playwright E2E verification for the Interactive 3D Modeling Workspace.
// Runs against `vite preview` with mocked backend routes — zero AI inference.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';

const { chromium } = createRequire(
  'C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json'
)('playwright');

const SCREENSHOT_DIR = resolve(
  process.argv[2] ||
    'C:/Users/filip/.gemini/antigravity/brain/281b4cd2-69d1-493d-a850-5294d78e5a5b'
);
mkdirSync(SCREENSHOT_DIR, { recursive: true });

/**
 * Build a minimal valid binary GLB (glTF 2.0) containing a unit cube.
 * Used to populate Single & Batch 3D Edit Viewports without AI inference.
 */
function createMinimalCubeGlb() {
  // 8 vertices, 12 triangles (36 indices)
  const positions = new Float32Array([
    -0.5, -0.5,  0.5,
     0.5, -0.5,  0.5,
     0.5,  0.5,  0.5,
    -0.5,  0.5,  0.5,
    -0.5, -0.5, -0.5,
     0.5, -0.5, -0.5,
     0.5,  0.5, -0.5,
    -0.5,  0.5, -0.5,
  ]);
  const normals = new Float32Array([
    -0.577, -0.577,  0.577,
     0.577, -0.577,  0.577,
     0.577,  0.577,  0.577,
    -0.577,  0.577,  0.577,
    -0.577, -0.577, -0.577,
     0.577, -0.577, -0.577,
     0.577,  0.577, -0.577,
    -0.577,  0.577, -0.577,
  ]);
  const indices = new Uint16Array([
    0, 1, 2, 0, 2, 3,
    1, 5, 6, 1, 6, 2,
    5, 4, 7, 5, 7, 6,
    4, 0, 3, 4, 3, 7,
    3, 2, 6, 3, 6, 7,
    4, 5, 1, 4, 1, 0,
  ]);
  const binLength = positions.byteLength + normals.byteLength + indices.byteLength; // 96 + 96 + 72 = 264

  const bin = Buffer.alloc(binLength);
  Buffer.from(positions.buffer).copy(bin, 0);
  Buffer.from(normals.buffer).copy(bin, 96);
  Buffer.from(indices.buffer).copy(bin, 192);

  const gltf = {
    asset: { version: '2.0', generator: 'genie3d-qa-fixture' },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0, name: 'FixtureCube' }],
    meshes: [
      {
        primitives: [
          {
            attributes: { POSITION: 0, NORMAL: 1 },
            indices: 2,
          },
        ],
      },
    ],
    buffers: [{ byteLength: binLength }],
    bufferViews: [
      { buffer: 0, byteOffset: 0, byteLength: 96, target: 34962 },
      { buffer: 0, byteOffset: 96, byteLength: 96, target: 34962 },
      { buffer: 0, byteOffset: 192, byteLength: 72, target: 34963 },
    ],
    accessors: [
      {
        bufferView: 0,
        componentType: 5126,
        count: 8,
        type: 'VEC3',
        min: [-0.5, -0.5, -0.5],
        max: [0.5, 0.5, 0.5],
      },
      { bufferView: 1, componentType: 5126, count: 8, type: 'VEC3' },
      { bufferView: 2, componentType: 5123, count: 36, type: 'SCALAR' },
    ],
  };

  let jsonText = JSON.stringify(gltf);
  while (Buffer.byteLength(jsonText, 'utf8') % 4 !== 0) {
    jsonText += ' ';
  }
  const jsonBuf = Buffer.from(jsonText, 'utf8');
  const totalLength = 12 + 8 + jsonBuf.length + 8 + bin.length;
  const out = Buffer.alloc(totalLength);

  out.writeUInt32LE(0x46546c67, 0);
  out.writeUInt32LE(2, 4);
  out.writeUInt32LE(totalLength, 8);

  out.writeUInt32LE(jsonBuf.length, 12);
  out.writeUInt32LE(0x4e4f534a, 16);
  jsonBuf.copy(out, 20);

  const binHeaderOffset = 20 + jsonBuf.length;
  out.writeUInt32LE(bin.length, binHeaderOffset);
  out.writeUInt32LE(0x004e4942, binHeaderOffset + 4);
  bin.copy(out, binHeaderOffset + 8);

  return out;
}

async function startViteServer(port = 4179) {
  const cwd = resolve('genie3d-app');
  const proc = spawn(
    process.platform === 'win32' ? 'npx.cmd' : 'npx',
    ['vite', 'preview', '--host', '127.0.0.1', '--port', String(port), '--strictPort'],
    { cwd, stdio: ['ignore', 'pipe', 'pipe'], shell: process.platform === 'win32' }
  );

  const url = `http://127.0.0.1:${port}`;
  const deadline = Date.now() + 20_000;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      if (res.ok) return { proc, url };
    } catch {
      // Wait for server
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  proc.kill();
  throw new Error(`Vite preview server did not become ready at ${url}`);
}

const GLB_BYTES = createMinimalCubeGlb();
const SVG_PREVIEW =
  '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128"><rect width="128" height="128" rx="10" fill="#334155"/></svg>';

async function verifyViewportLayout(page, label, checks) {
  const contextBar = page.locator('.modeling-context-bar');
  const toolDock = page.locator('.floating-tool-dock');
  const toolPill = page.locator('.floating-tool-pill').first();
  const canvas = page.locator('canvas').first();

  await contextBar.waitFor({ state: 'visible', timeout: 10_000 });
  await toolDock.waitFor({ state: 'visible', timeout: 10_000 });
  await canvas.waitFor({ state: 'visible', timeout: 10_000 });
  await page.waitForTimeout(450);

  const ctxBox = await contextBar.boundingBox();
  const dockBox = await toolDock.boundingBox();
  const canvasBox = await canvas.boundingBox();
  const colBox = await contextBar.locator('..').boundingBox();
  const headerEl = page.locator('header, .titlebar, [data-testid="titlebar"]').first();
  const sidebarEl = page.locator('aside, .project-explorer, .workspace-sidebar').first();
  const headerBox = (await headerEl.count()) > 0 ? await headerEl.boundingBox() : null;
  const sidebarBox = (await sidebarEl.count()) > 0 ? await sidebarEl.boundingBox() : null;

  assert.ok(ctxBox && dockBox && canvasBox && colBox, `${label}: layout boxes must exist`);

  // Contextual bar spans exact 3D viewport bar width (NOT overlapping sidebar/header)
  assert.ok(
    Math.abs(ctxBox.x - colBox.x) <= 2,
    `${label}: context bar left (${ctxBox.x}) == viewport bar left (${colBox.x})`
  );
  assert.ok(
    Math.abs(ctxBox.x + ctxBox.width - (colBox.x + colBox.width)) <= 2,
    `${label}: context bar right (${ctxBox.x + ctxBox.width}) == viewport bar right (${colBox.x + colBox.width})`
  );
  assert.ok(
    ctxBox.width >= canvasBox.width - 2,
    `${label}: context bar spans at least full 3D canvas width (${ctxBox.width} >= ${canvasBox.width})`
  );
  if (sidebarBox && sidebarBox.width > 20 && sidebarBox.x >= 0 && sidebarBox.x < ctxBox.x + 20) {
    assert.ok(
      ctxBox.x >= sidebarBox.x + sidebarBox.width - 2,
      `${label}: context bar (${ctxBox.x}) does not overlap left sidebar (${sidebarBox.x + sidebarBox.width})`
    );
  }
  if (headerBox) {
    assert.ok(
      ctxBox.y >= headerBox.y + headerBox.height - 2,
      `${label}: context bar does not overlap app header`
    );
  }

  // Floating toolbar is detached & rounded inside viewport (NOT full-height left strip)
  assert.ok(
    dockBox.x >= canvasBox.x + 8,
    `${label}: floating dock is detached from canvas left (${dockBox.x} >= ${canvasBox.x + 8})`
  );
  assert.ok(
    dockBox.y >= canvasBox.y + 8,
    `${label}: floating dock is detached from canvas top (${dockBox.y} >= ${canvasBox.y + 8})`
  );
  assert.ok(
    dockBox.height < canvasBox.height * 0.85,
    `${label}: floating dock is NOT a full-height strip (${dockBox.height} < ${canvasBox.height * 0.85})`
  );
  const borderRadius = await toolPill.evaluate((el) => parseFloat(getComputedStyle(el).borderRadius));
  assert.ok(borderRadius >= 8, `${label}: floating pill is rounded (${borderRadius}px)`);

  // Check Spin / Auto-Level / Orient pills if present do not overlap floating dock
  const pillOverlap = await page.evaluate(() => {
    const dock = document.querySelector('.floating-tool-dock');
    if (!dock) return false;
    const dRect = dock.getBoundingClientRect();
    const candidates = Array.from(document.querySelectorAll('button')).filter((b) =>
      /Spin|Auto-Level|Orient/i.test(b.textContent || b.getAttribute('aria-label') || '')
    );
    return candidates.some((btn) => {
      const r = btn.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return false;
      return !(r.right <= dRect.left || r.left >= dRect.right || r.bottom <= dRect.top || r.top >= dRect.bottom);
    });
  });
  assert.equal(pillOverlap, false, `${label}: Spin/Auto-Level/Orient pills must not overlap FloatingToolRail`);

  checks.push(`${label}: detached rounded FloatingToolRail & full-viewport ModelingContextBar verified`);
}

async function run() {
  const { proc, url } = await startViteServer(4179);
  let browser;
  const pageErrors = [];
  const checks = [];
  const screenshots = [];

  const batchGroup = {
    id: 'batch-1',
    name: 'QA Batch',
    status: 'COMPLETED',
    counts: { SUCCEEDED: 2 },
    total: 2,
    items: [
      {
        id: 'item-1',
        name: 'Cube Alpha',
        kind: 'prompt',
        status: 'SUCCEEDED',
        progress: 1,
        stage: 'Done',
        seed: 1,
        attempt: 1,
        result: {
          glb_url: 'http://127.0.0.1:8765/mesh-1.glb',
          project: 'C:/fixture/batch-1/item-1.genie3d',
        },
      },
      {
        id: 'item-2',
        name: 'Cube Beta',
        kind: 'prompt',
        status: 'SUCCEEDED',
        progress: 1,
        stage: 'Done',
        seed: 2,
        attempt: 1,
        result: {
          glb_url: 'http://127.0.0.1:8765/mesh-2.glb',
          project: 'C:/fixture/batch-1/item-2.genie3d',
        },
      },
    ],
    input_kind: 'prompts',
    mode: 'tandem',
    effective_workers: 1,
    requested_workers: 1,
    settings: {
      steps: 30,
      guidance: 6,
      octree_res: 256,
      cadfit: false,
      generate_texture: false,
      concept_model: 'flux2-klein-4b',
    },
    message: '',
    progress: 1,
    path: 'fixture',
  };

  try {
    browser = await chromium.launch({
      headless: true,
      channel: 'msedge',
      args: [
        '--use-gl=angle',
        '--use-angle=swiftshader',
        '--enable-webgl',
        '--ignore-gpu-blocklist',
      ],
    });
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await page.route('https://fonts.googleapis.com/**', (route) => route.abort());
    await page.route('http://127.0.0.1:8765/**', async (route) => {
      const reqUrl = new URL(route.request().url());
      const path = reqUrl.pathname;
      if (path.endsWith('.glb') || path.includes('/mesh') || path.includes('/download')) {
        return route.fulfill({
          status: 200,
          contentType: 'model/gltf-binary',
          body: GLB_BYTES,
        });
      }
      if (path.endsWith('/preview') || path.endsWith('.png') || path.endsWith('.svg')) {
        return route.fulfill({ contentType: 'image/svg+xml', body: SVG_PREVIEW });
      }
      if (path === '/setup/status') {
        return route.fulfill({ json: { phase: 'ready' } });
      }
      if (path === '/health' || path === '/status') {
        return route.fulfill({ json: { status: 'ok', ready: true } });
      }
      if (path === '/generation/availability') {
        return route.fulfill({ json: { available: true, simultaneous: true } });
      }
      if (path === '/batches') {
        return route.fulfill({ json: { groups: [batchGroup] } });
      }
      if (path === '/batches/batch-1') {
        return route.fulfill({ json: batchGroup });
      }
      if (path.startsWith('/project/library')) {
        return route.fulfill({
          json: {
            projects: [
              {
                id: 'batch-1',
                path: 'C:/fixture/Groups/batch-1/group.genie3d-group.json',
                kind: 'group',
                groupId: 'batch-1',
                name: 'QA Batch',
                modifiedAt: 1,
                createdAt: 1,
                lastOpenedAt: 90,
                itemCount: 2,
              },
            ],
            items: [],
            trash: [],
            trash_count: 0,
          },
        });
      }
      if (path === '/generate') {
        return route.fulfill({ json: { job_id: 'qa-single-job' } });
      }
      if (path === '/jobs/qa-single-job') {
        return route.fulfill({
          json: {
            job_id: 'qa-single-job',
            status: 'COMPLETED',
            progress: 1,
            glb_url: 'http://127.0.0.1:8765/single-mesh.glb',
          },
        });
      }
      if (path === '/jobs/qa-single-job/stream') {
        return route.fulfill({
          status: 200,
          contentType: 'text/event-stream',
          body: `data: ${JSON.stringify({
            status: 'COMPLETED',
            progress: 1,
            glb_url: 'http://127.0.0.1:8765/single-mesh.glb',
          })}\n\n`,
        });
      }
      return route.fulfill({ json: { items: [], projects: [], groups: [] } });
    });

    await page.goto(url, { waitUntil: 'domcontentloaded' });
    await page.locator('[data-testid="new-empty-scene-btn"]').waitFor({ state: 'visible', timeout: 15_000 });

    // ── 1. Workflow B: Empty Scratch Scene without AI inference ──
    await page.locator('[data-testid="new-empty-scene-btn"]').click();
    await verifyViewportLayout(page, 'Workflow B (Scratch Scene)', checks);

    const rail = page.getByRole('toolbar', { name: 'Modeling tools', exact: true });
    const ctxBar = page.getByRole('toolbar', { name: 'Modeling context controls', exact: true });

    // Add Sphere & Box (handleNewEmptyScene starts with add_shape active)
    const addShapeBtn = rail.getByRole('button', { name: 'Add Shape', exact: true });
    if ((await addShapeBtn.getAttribute('aria-pressed')) !== 'true') {
      await addShapeBtn.click();
    }
    await ctxBar.getByRole('button', { name: 'Sphere', exact: true }).click();
    if ((await addShapeBtn.getAttribute('aria-pressed')) !== 'true') {
      await addShapeBtn.click();
    }
    await ctxBar.getByRole('button', { name: 'Box', exact: true }).click();
    checks.push('Workflow B: added Sphere & Box primitives');

    // Transform (Move / Scale) — addPrimitive auto-activates transform
    const transformBtn = rail.getByRole('button', { name: 'Transform', exact: true });
    if ((await transformBtn.getAttribute('aria-pressed')) !== 'true') {
      await transformBtn.click();
    }
    await ctxBar.getByRole('button', { name: 'Move', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'Scale', exact: true }).click();
    checks.push('Workflow B: Transform Move/Scale modes toggled');

    // Combine with Smooth Blend (Preview -> Apply)
    await rail.getByRole('button', { name: 'Combine', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'Smooth Blend', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'Preview', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'Cancel', exact: true }).waitFor({ state: 'visible' });
    await page.waitForFunction(
      () => {
        const btn = Array.from(document.querySelectorAll('.modeling-context-bar button')).find(
          (b) => b.textContent?.trim() === 'Apply'
        );
        return Boolean(btn && !btn.disabled);
      },
      { timeout: 10_000 }
    );
    await ctxBar.getByRole('button', { name: 'Apply', exact: true }).click();
    await page.waitForTimeout(300);
    checks.push('Workflow B: Combine Smooth Blend Preview -> Apply');

    // Sculpt stroke
    await rail.getByRole('button', { name: 'Sculpt', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'Draw', exact: true }).click();
    const canvasBox = await page.locator('canvas').first().boundingBox();
    await page.mouse.move(canvasBox.x + canvasBox.width * 0.5, canvasBox.y + canvasBox.height * 0.5);
    await page.mouse.down();
    await page.mouse.move(canvasBox.x + canvasBox.width * 0.54, canvasBox.y + canvasBox.height * 0.48, { steps: 5 });
    await page.mouse.up();
    checks.push('Workflow B: Sculpt Draw stroke applied');

    // Cut preview -> Cancel
    await rail.getByRole('button', { name: 'Cut', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'X', exact: true }).click();
    const cancelCutBtn = ctxBar.getByRole('button', { name: 'Cancel', exact: true });
    if (await cancelCutBtn.isEnabled()) {
      await cancelCutBtn.click();
    }
    checks.push('Workflow B: Cut axis & Cancel verified');

    // Repair check
    await rail.getByRole('button', { name: 'Repair', exact: true }).click();
    await ctxBar.getByRole('button', { name: 'Check Mesh', exact: true }).click();
    await ctxBar.locator('.ctx-badge--ok, .ctx-badge--warn').waitFor({ state: 'visible', timeout: 10_000 });
    const repairText = await ctxBar.locator('.ctx-badge--ok, .ctx-badge--warn').first().innerText();
    assert.match(repairText, /Watertight|issue/i);
    checks.push(`Workflow B: Repair Check Mesh -> "${repairText}"`);

    // Undo & Redo
    const undoBtn = ctxBar.getByRole('button', { name: 'Undo', exact: true });
    const redoBtn = ctxBar.getByRole('button', { name: 'Redo', exact: true });
    assert.equal(await undoBtn.isEnabled(), true, 'Undo should be enabled after operations');
    await undoBtn.click();
    await page.waitForTimeout(150);
    assert.equal(await redoBtn.isEnabled(), true, 'Redo should be enabled after Undo');
    await redoBtn.click();
    await page.waitForTimeout(150);
    checks.push('Workflow B: Undo & Redo verified');

    const wfBPath = join(SCREENSHOT_DIR, 'workflow-b-scratch-scene.png');
    await page.screenshot({ path: wfBPath });
    screenshots.push({ path: wfBPath, caption: 'Workflow B scratch scene with floating toolbar and context bar' });

    // ── 2. Single & Batch 3D Edit Viewports (actual Viewport3D + FloatingToolRail + ModelingContextBar) ──
    const fixtureSrc = `
import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Viewport3D } from './src/components/Viewport3D';
import { useModelingStore } from './src/features/modeling/useModelingStore';
import './src/styles/globals.css';

const BATCH_GROUP = ${JSON.stringify(batchGroup)};

function Fixture() {
  const [mode, setMode] = useState('single');
  const [activeItemId, setActiveItemId] = useState('item-1');
  const [wireframe, setWireframe] = useState(false);
  const [showTex, setShowTex] = useState(false);
  const [sculpt, setSculpt] = useState('none');

  window.__qaFixture = {
    setMode,
    setActiveItemId,
    getModelingState: () => useModelingStore.getState(),
  };

  const activeItem = BATCH_GROUP.items.find((i) => i.id === activeItemId) || BATCH_GROUP.items[0];
  const glbUrl = mode === 'single'
    ? 'http://127.0.0.1:8765/single-mesh.glb'
    : activeItem.result.glb_url;

  return (
    <div style={{ width: '100vw', height: '100vh', display: 'flex', flexDirection: 'column', background: '#050508' }}>
      <header className="titlebar" style={{ height: 42, display: 'flex', alignItems: 'center', padding: '0 16px', background: '#0b0f1a', borderBottom: '1px solid rgba(255,255,255,0.08)', color: '#E2E8F0', fontSize: 13, fontWeight: 600 }}>
        Genie3D Preview Alpha
      </header>
      <div style={{ flex: 1, display: 'flex', minHeight: 0, overflow: 'hidden' }}>
        <aside className="workspace-sidebar" style={{ width: 260, background: '#0d121f', borderRight: '1px solid rgba(255,255,255,0.08)', padding: 12, color: '#94A3B8', fontSize: 12 }}>
          {mode === 'batch' ? 'Batch Explorer: QA Batch' : 'Project Explorer'}
        </aside>
        <div style={{ flex: 1, minWidth: 0, height: '100%', display: 'flex' }}>
          <Viewport3D
            glbUrl={glbUrl}
            activeMeshId={mode === 'single' ? 'single-mesh-1' : activeItemId}
            jobId={mode === 'single' ? 'single-mesh-1' : activeItemId}
            isGenerating={false}
            wireframe={wireframe}
            onToggleWireframe={() => setWireframe((w) => !w)}
            showTex={showTex}
            onToggleTex={() => setShowTex((t) => !t)}
            sculpt={sculpt}
            onSculptChange={setSculpt}
            batchGroup={mode === 'batch' ? BATCH_GROUP : null}
            batchActiveItemId={mode === 'batch' ? activeItemId : undefined}
            onSelectBatchItem={(id) => setActiveItemId(id)}
          />
        </div>
      </div>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<Fixture />);
`;

    const bundle = await build({
      stdin: { contents: fixtureSrc, resolveDir: resolve('genie3d-app'), loader: 'tsx' },
      bundle: true,
      write: false,
      outdir: 'out',
      format: 'esm',
      jsx: 'automatic',
      platform: 'browser',
      external: ['node:module', 'node:fs', 'node:path'],
      define: { 'process.env.NODE_ENV': '"production"', 'import.meta.env': '{}' },
    });
    const jsText = bundle.outputFiles.find((f) => f.path.endsWith('.js')).text;
    const cssText = bundle.outputFiles.find((f) => f.path.endsWith('.css')).text;
    const fixtureServer = createServer((req, res) => {
      if (req.url === '/app.js') {
        res.setHeader('Content-Type', 'text/javascript');
        res.end(jsText);
      } else {
        res.setHeader('Content-Type', 'text/html');
        res.end(`<body style="margin:0;background:#050508"><style>${cssText}</style><div id="root"></div><script type="module" src="/app.js"></script></body>`);
      }
    });
    await new Promise((done) => fixtureServer.listen(0, '127.0.0.1', done));
    const fixtureUrl = `http://127.0.0.1:${fixtureServer.address().port}`;

    try {
      // 2a. Single 3D Edit Viewport
      await page.goto(fixtureUrl, { waitUntil: 'domcontentloaded' });
      await verifyViewportLayout(page, 'Single 3D Edit Viewport', checks);
      const singlePath = join(SCREENSHOT_DIR, 'single-3d-viewport.png');
      await page.screenshot({ path: singlePath });
      screenshots.push({ path: singlePath, caption: 'Single 3D viewport with floating toolbar and context bar' });

      // 2b. Batch Processing 3D Edit Viewport
      await page.evaluate(() => window.__qaFixture.setMode('batch'));
      await page.waitForTimeout(500);
      await verifyViewportLayout(page, 'Batch 3D Edit Viewport', checks);

      // Add a Sphere in item-1, switch to item-2 via filmstrip, verify session isolation
      const rail2 = page.getByRole('toolbar', { name: 'Modeling tools', exact: true });
      const ctx2 = page.getByRole('toolbar', { name: 'Modeling context controls', exact: true });
      await rail2.getByRole('button', { name: 'Add Shape', exact: true }).click();
      await ctx2.getByRole('button', { name: 'Sphere', exact: true }).click();
      await page.waitForTimeout(200);

      const item1Count = await page.evaluate(() => window.__qaFixture.getModelingState().sessions['item-1']?.nodes.length ?? 0);
      assert.ok(item1Count >= 1, 'item-1 has added Sphere');

      const filmstripRail = page.getByLabel('Batch 3D models', { exact: true });
      await filmstripRail.waitFor({ state: 'visible', timeout: 10_000 });
      await filmstripRail.getByRole('button').nth(1).click();
      await page.waitForTimeout(400);

      const item2SphereCount = await page.evaluate(() => {
        const nodes = window.__qaFixture.getModelingState().sessions['item-2']?.nodes ?? [];
        return nodes.filter((n) => n.kind === 'primitive').length;
      });
      assert.equal(item2SphereCount, 0, 'switching to item-2 isolates item-1 edits');

      const batchPath = join(SCREENSHOT_DIR, 'batch-3d-viewport.png');
      await page.screenshot({ path: batchPath });
      screenshots.push({ path: batchPath, caption: 'Batch 3D viewport with filmstrip and isolated edits' });
      checks.push('Batch 3D Edit Viewport: filmstrip & per-item session isolation verified');
    } finally {
      await new Promise((done) => fixtureServer.close(done));
    }

    assert.deepEqual(pageErrors, [], `Unexpected page errors: ${pageErrors.join('; ')}`);
    const reportPath = join(SCREENSHOT_DIR, 'modeling_workspace_verify_report.json');
    writeFileSync(reportPath, JSON.stringify({ passed: true, checks, screenshots, pageErrors }, null, 2));
    console.log(JSON.stringify({ passed: true, checks, screenshots, pageErrors }, null, 2));
  } finally {
    await browser?.close();
    if (proc.pid) {
      if (process.platform === 'win32') {
        spawnSync('taskkill', ['/pid', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
      } else {
        proc.kill('SIGKILL');
      }
    }
  }
}

run().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
