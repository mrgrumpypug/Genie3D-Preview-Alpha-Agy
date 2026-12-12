// Playwright visual & overlap verification for Floating Guidance Cards at 1280x760.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFileSync, mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { build } from 'file:///C:/Genie3D_TREE3_TEST/Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';

const { chromium } = createRequire(
  'C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json'
)('playwright');

const SCREENSHOT_DIR = resolve(
  process.argv[2] ||
    'C:/Users/filip/.gemini/antigravity/brain/dfb0420c-d162-4be1-b871-b5bfb34d54a8'
);
mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
  const fixtureSrc = `
import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import './src/styles/globals.css';
import { GuidanceHost } from './src/features/guidance/GuidanceHost';
import { useGuidanceStore } from './src/features/guidance/useGuidanceStore';

function Fixture() {
  const [surface, setSurface] = useState('drop');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [hoverPreviewOpen, setHoverPreviewOpen] = useState(false);
  const store = useGuidanceStore();

  window.__guidanceQa = {
    setSurface,
    setSidebarOpen,
    setHoverPreviewOpen,
    skipTour: () => store.skipTutorial(),
    restartTour: () => store.restartGuidedTour(),
  };

  return (
    <div style={{ width: '100vw', height: '100vh', background: '#07070E', color: '#E2E8F0', position: 'relative', display: 'flex', flexDirection: 'column' }}>
      <header className="titlebar-container" style={{ height: 38, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 16px', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
        <span>Genie3D Preview Alpha</span>
        <span style={{ fontSize: 12, color: '#94A3B8' }}>Help</span>
      </header>
      <div style={{ flex: 1, position: 'relative', display: 'flex', overflow: 'hidden' }}>
        {sidebarOpen && (
          <aside data-guide-anchor="project-hub-panel" style={{ width: 288, height: '100%', background: '#0B0F1A', borderRight: '1px solid rgba(255,255,255,0.08)', padding: 14 }}>
            Project Hub Sidebar
          </aside>
        )}
        <div style={{ flex: 1, position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          {surface === 'drop' && (
            <>
              <div data-guide-anchor="wordmark" style={{ fontSize: 44, fontWeight: 800, color: '#93C5FD', marginBottom: 18 }}>Genie 3D</div>
              <div data-guide-anchor="omnibox" style={{ width: 620, height: 148, borderRadius: 22, background: 'rgba(14,14,26,0.78)', border: '1px solid rgba(96,165,250,0.28)', padding: 18, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                <span style={{ color: '#94A3B8' }}>Drop an image or describe your 3D model</span>
                <button data-guide-anchor="modes" type="button" style={{ alignSelf: 'flex-start', padding: '4px 10px', borderRadius: 999, background: 'rgba(59,130,246,0.15)', color: '#93C5FD', border: 'none' }}>Modes</button>
              </div>
              <div data-guide-anchor="phone-pairing" style={{ marginTop: 24, padding: '8px 16px', borderRadius: 12, background: 'rgba(15,23,42,0.85)', border: '1px solid rgba(255,255,255,0.1)', fontSize: 12 }}>
                Remote offline
              </div>
            </>
          )}
        </div>
      </div>
      <div data-guide-anchor="status-bar" style={{ height: 24, borderTop: '1px solid rgba(255,255,255,0.08)', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', padding: '0 12px', fontSize: 11, color: '#64748B' }}>
        Backend online
      </div>
      <GuidanceHost activeSurface={surface} sidebarOpen={sidebarOpen} hoverPreviewOpen={hoverPreviewOpen} />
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
    external: ['*.woff2'],
    define: { 'process.env.NODE_ENV': '"production"' },
  });
  const jsText = bundle.outputFiles.find((f) => f.path.endsWith('.js')).text;
  const cssText = bundle.outputFiles.find((f) => f.path.endsWith('.css')).text;

  const server = createServer((req, res) => {
    if (req.url === '/app.js') {
      res.setHeader('Content-Type', 'text/javascript');
      res.end(jsText);
    } else if (req.url === '/tutorial/tutorial-reference.svg') {
      res.setHeader('Content-Type', 'image/svg+xml');
      res.end(readFileSync(resolve('genie3d-app/public/tutorial/tutorial-reference.svg')));
    } else {
      res.setHeader('Content-Type', 'text/html');
      res.end(`<body style="margin:0;background:#07070E"><style>${cssText}</style><div id="root"></div><script type="module" src="/app.js"></script></body>`);
    }
  });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  const url = `http://127.0.0.1:${server.address().port}`;

  const browser = await chromium.launch({ headless: true, channel: 'msedge' });
  const pageErrors = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 760 } });
    page.on('pageerror', (e) => pageErrors.push(e.message));

    await page.goto(url, { waitUntil: 'domcontentloaded' });
    // Skip tour so we test the repeating bottom Quick Tip banner & Project Hub gating
    await page.evaluate(() => window.__guidanceQa.skipTour());
    await page.waitForTimeout(300);

    // 1. Assert no stray New Empty 3D Scene button on first screen
    assert.equal(await page.locator('[data-testid="new-empty-scene-btn"]').count(), 0);

    // 2. Assert bottom Quick Tip banner fits cleanly in whitespace (no clipping Phone Pairing or StatusBar)
    const tipBanner = page.locator('[data-testid="guidance-card-tip-first-page-banner"]');
    await tipBanner.waitFor({ state: 'visible' });
    const tipBox = await tipBanner.boundingBox();
    const phoneBox = await page.locator('[data-guide-anchor="phone-pairing"]').boundingBox();
    const statusBox = await page.locator('[data-guide-anchor="status-bar"]').boundingBox();
    assert.ok(tipBox.y >= phoneBox.y + phoneBox.height + 6, `Banner top ${tipBox.y} overlaps phone pairing bottom ${phoneBox.y + phoneBox.height}`);
    assert.ok(tipBox.y + tipBox.height <= statusBox.y - 6, `Banner bottom ${tipBox.y + tipBox.height} clips status bar top ${statusBox.y}`);
    const compactTipPath = join(SCREENSHOT_DIR, 'guidance-first-page-clean.png');
    await page.screenshot({ path: compactTipPath, animations: 'disabled' });

    // 3. Assert tip-project-hub does NOT appear when sidebar is closed
    assert.equal(await page.locator('[data-testid="guidance-card-tip-project-hub"]').count(), 0);

    // 4. Assert hoverPreviewOpen suppresses cards completely
    await page.evaluate(() => window.__guidanceQa.setHoverPreviewOpen(true));
    await page.waitForTimeout(150);
    assert.equal(await page.locator('.guidance-card').count(), 0);
    await page.evaluate(() => window.__guidanceQa.setHoverPreviewOpen(false));

    // 5. Open sidebar -> tip-project-hub appears strictly to the RIGHT of the sidebar
    await page.evaluate(() => window.__guidanceQa.setSidebarOpen(true));
    const hubTip = page.locator('[data-testid="guidance-card-tip-project-hub"]');
    await hubTip.waitFor({ state: 'visible' });
    await page.waitForTimeout(250);
    const hubBox = await hubTip.boundingBox();
    const sidebarBox = await page.locator('[data-guide-anchor="project-hub-panel"]').boundingBox();
    assert.ok(hubBox.x >= sidebarBox.x + sidebarBox.width + 8, `Project Hub card (${hubBox.x}) overlaps open sidebar right (${sidebarBox.x + sidebarBox.width})`);
    const sidebarTipPath = join(SCREENSHOT_DIR, 'guidance-project-hub-right.png');
    await page.screenshot({ path: sidebarTipPath, animations: 'disabled' });

    assert.deepEqual(pageErrors, []);
    console.log(JSON.stringify({ passed: true, screenshots: [compactTipPath, sidebarTipPath] }, null, 2));
  } finally {
    await browser.close();
    await new Promise((done) => server.close(done));
  }
}

run().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
