// Playwright visual & functional verification for Floating Guidance, Tutorial & Banner Cards.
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
  const store = useGuidanceStore();

  window.__guidanceQa = {
    setSurface,
    openPreferences: () => store.setPreferencesOpen(true),
    openGallery: () => store.setShowcaseOpen(true),
    skipTour: () => store.skipTutorial(),
    restartTour: () => store.restartGuidedTour(),
  };

  return (
    <div style={{ width: '100vw', height: '100vh', background: '#07070E', color: '#E2E8F0', position: 'relative', display: 'flex', flexDirection: 'column' }}>
      <header style={{ height: 42, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 16px', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
        <div style={{ display: 'flex', gap: 14, fontSize: 13 }}>
          <span>Genie3D Preview Alpha</span>
          <button type="button" onClick={() => store.setPreferencesOpen(true)} style={{ background: 'transparent', border: 'none', color: '#93C5FD', cursor: 'pointer' }}>Help</button>
        </div>
        <button data-guide-anchor="save-export" type="button" style={{ padding: '6px 12px', borderRadius: 8, background: '#2563EB', color: '#fff', border: 'none' }}>Save Project</button>
      </header>
      <div style={{ flex: 1, position: 'relative', display: 'grid', placeItems: 'center' }}>
        {surface === 'drop' && (
          <>
            <button data-guide-anchor="new-empty-scene" type="button" style={{ position: 'absolute', top: 16, right: 16, padding: '7px 14px', borderRadius: 10, background: 'rgba(15,23,42,0.78)', color: '#E2E8F0', border: '1px solid rgba(255,255,255,0.14)' }}>+ New Empty 3D Scene</button>
            <div data-guide-anchor="omnibox" style={{ width: 620, height: 140, borderRadius: 22, background: 'rgba(14,14,26,0.78)', border: '1px solid rgba(96,165,250,0.28)', padding: 18, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
              <span style={{ color: '#94A3B8' }}>Drop an image or describe your 3D model</span>
              <button data-guide-anchor="modes" type="button" style={{ alignSelf: 'flex-start', padding: '4px 10px', borderRadius: 999, background: 'rgba(59,130,246,0.15)', color: '#93C5FD', border: 'none' }}>Modes</button>
            </div>
          </>
        )}
        {surface === 'viewport' && (
          <div style={{ width: '100%', height: '100%', position: 'relative' }}>
            <div data-guide-anchor="modeling-context" style={{ height: 44, borderBottom: '1px solid rgba(255,255,255,0.08)', display: 'flex', alignItems: 'center', padding: '0 16px' }}>Undo · Redo · Contextual Bar</div>
            <div data-guide-anchor="modeling-rail" style={{ position: 'absolute', top: 58, left: 14, width: 46, height: 260, borderRadius: 14, background: 'rgba(15,23,42,0.78)', border: '1px solid rgba(255,255,255,0.12)' }} />
          </div>
        )}
      </div>
      <GuidanceHost activeSurface={surface} />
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
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.on('pageerror', (e) => pageErrors.push(e.message));

    await page.goto(url, { waitUntil: 'domcontentloaded' });
    await page.locator('[data-testid="guidance-card-tour-welcome"]').waitFor({ state: 'visible' });
    await page.waitForTimeout(280);
    const welcomePath = join(SCREENSHOT_DIR, 'guidance-welcome-banner.png');
    await page.screenshot({ path: welcomePath, animations: 'disabled' });

    // Advance to anchored omnibox card
    await page.getByRole('button', { name: 'Get started' }).click();
    await page.locator('[data-testid="guidance-card-tour-omnibox"]').waitFor({ state: 'visible' });
    const omniboxPath = join(SCREENSHOT_DIR, 'guidance-anchored-omnibox.png');
    await page.screenshot({ path: omniboxPath, animations: 'disabled' });

    // Skip tour, switch to viewport, verify video-slot anchored tip with Don't show again
    await page.getByRole('button', { name: 'Skip tutorial' }).click();
    await page.evaluate(() => window.__guidanceQa.setSurface('viewport'));
    await page.locator('[data-testid="guidance-card-tip-viewport-rail"]').waitFor({ state: 'visible' });
    const viewportTipPath = join(SCREENSHOT_DIR, 'guidance-viewport-video-tip.png');
    await page.screenshot({ path: viewportTipPath, animations: 'disabled' });

    // Open Gallery showing normal, mini-video, and timed_serious monochrome countdown circle
    await page.evaluate(() => window.__guidanceQa.openGallery());
    await page.locator('[data-testid="guidance-countdown-ring"]').waitFor({ state: 'visible' });
    const galleryPath = join(SCREENSHOT_DIR, 'guidance-gallery-and-timer.png');
    await page.screenshot({ path: galleryPath, animations: 'disabled' });

    assert.deepEqual(pageErrors, []);
    console.log(JSON.stringify({ passed: true, screenshots: [welcomePath, omniboxPath, viewportTipPath, galleryPath] }, null, 2));
  } finally {
    await browser.close();
    await new Promise((done) => server.close(done));
  }
}

run().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
