import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';

const require = createRequire(process.env.GENIE_PLAYWRIGHT_PACKAGE ?? import.meta.url);
const { chromium } = require('playwright');
const output = resolve(process.argv[2] ?? 'output/verification/alpha-release');
mkdirSync(output, { recursive: true });
const root = resolve('genie3d-app');
const id = join(root, 'src', '__alpha_fixture.tsx').replaceAll('\\', '/');
const modelLock = JSON.parse(readFileSync('scripts/distribution/model-lock.json', 'utf8'));
const requiredBytes = modelLock.filter(model => model.default)
  .flatMap(model => model.files).reduce((total, file) => total + file.size, 0);
process.env.VITE_GENIE_AUTO_SETUP = '1';

const fixture = `import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { DropZone } from './components/DropZone';
import { SetupWizard } from './components/SetupWizard';
import { SaveExportHub } from './features/save-export/SaveExportHub';
import { ScheduleDialog } from './features/schedules/ScheduleDialog';
import { useDevStore } from './store/useDevStore';
import { useProjectStore } from './store/useProjectStore';
import './styles/globals.css';

function Preview() {
  const experimental = useDevStore(state => state.experimentalTools);
  const [photoMode, setPhotoMode] = useState(false);
  const [promptScheduleOpen, setPromptScheduleOpen] = useState(false);
  window.openPromptSchedule = () => setPromptScheduleOpen(true);
  return <main style={{maxWidth: 750, margin: '100px auto', padding: '0 20px'}}>
    <DropZone onImageDropped={() => {}} onMultipleImages={(files, model) => {
      window.reviewedPhotos = { count: files.length, model };
      return true;
    }}
      photogrammetrySelected={photoMode}
      onSelectPhotogrammetry={() => setPhotoMode(true)} onClearPhotogrammetry={() => setPhotoMode(false)}
      onOpenCookieCutter={experimental ? () => {} : undefined} onSelectCookieCutter={experimental ? () => {} : undefined} />
    <SetupWizard />
    <SaveExportHub />
    {promptScheduleOpen && <ScheduleDialog editing={null} source="prompt_batch" groups={[]}
      onClose={() => setPromptScheduleOpen(false)} />}
  </main>;
}
window.enableExperiments = () => useDevStore.getState().setExperimentalTools(true);
window.openExport = () => useProjectStore.setState({isHubOpen: true, hubNav: 'save_project'});
createRoot(document.getElementById('root')).render(<Preview />);`;

const server = await createServer({
  configFile: false, root, cacheDir: join(output, 'vite-cache-windows'), logLevel: 'error',
  server: { host: '127.0.0.1', port: 0, watch: null },
  plugins: [{
    name: 'alpha-fixture',
    resolveId(file) { if (file === '/__alpha-fixture.tsx') return id; },
    load(file) { if (file === id) return fixture; },
    configureServer(instance) {
      instance.middlewares.use((request, response, next) => {
        if (request.url !== '/') return next();
        response.setHeader('content-type', 'text/html');
        response.end('<!doctype html><meta charset="utf-8"><div id="root"></div><script type="module" src="/__alpha-fixture.tsx"></script>');
      });
    },
  }],
});

const report = { checks: [], errors: [] };
let browser;
try {
  await server.listen();
  browser = await chromium.launch({ channel: 'msedge', args: ['--disable-gpu'] });
  const page = await browser.newPage({ viewport: { width: 1100, height: 760 } });
  await page.addInitScript(() => localStorage.setItem('genie3d:multiview_model', 'vggt-omega'));
  page.on('pageerror', error => report.errors.push(error.message));
  let phase = 'required';
  let starts = 0;
  let promptModelInstalled = false;
  let scheduleCreated = null;
  await page.route('http://127.0.0.1:8765/**', route => {
    const url = new URL(route.request().url());
    if (url.pathname === '/setup/start' && route.request().method() === 'POST') {
      starts++;
      assert.deepEqual(route.request().postDataJSON(), { existingRoot: null, includeConcepts: false });
      phase = 'models';
      return route.fulfill({ json: { started: true } });
    }
    if (url.pathname === '/setup/status') {
      return route.fulfill({ json: {
        phase, requiredBytes, dataDirectory: 'C:/Fixture',
        message: phase === 'models' ? 'Downloading Hunyuan3D' : 'Getting the setup ready',
        downloaded: phase === 'models' ? 1024 ** 3 : 0, total: phase === 'models' ? 2 * 1024 ** 3 : 0,
        file: phase === 'models' ? 'Hunyuan shape model' : '',
      } });
    }
    if (url.pathname === '/models/preflight') {
      return route.fulfill({ json: { models: [{ id: 'flux2-klein-4b', name: 'FLUX.2 klein 4B',
        adapter_available: true, is_installed: promptModelInstalled, manifest: { capabilities: { text_to_image: true } } }] } });
    }
    if (url.pathname === '/models/flux2-klein-4b/installation') {
      if (route.request().method() === 'POST') promptModelInstalled = true;
      return route.fulfill({ json: { state: promptModelInstalled ? 'complete' : 'idle', message: '' } });
    }
    if (url.pathname === '/schedules') {
      if (route.request().method() === 'POST') {
        scheduleCreated = route.request().postDataJSON();
        return route.fulfill({ json: { name: 'Weekend photos', ...scheduleCreated } });
      }
      return route.fulfill({ json: { schedules: [] } });
    }
    return route.fulfill({ json: { models: [] } });
  });
  await page.route('https://fonts.googleapis.com/**', route => route.abort());
  await page.route('https://fonts.gstatic.com/**', route => route.abort());
  await page.goto(`http://127.0.0.1:${server.httpServer.address().port}/`, { waitUntil: 'domcontentloaded' });
  await page.getByText('Downloading Hunyuan3D').waitFor();
  assert.equal(starts, 1);
  assert.equal(await page.getByRole('progressbar', { name: 'Current download' }).getAttribute('value'), String(1024 ** 3));
  await page.screenshot({ path: join(output, 'first-run.png') });
  await page.setViewportSize({ width: 360, height: 560 });
  const setup = await page.locator('.setup-card').boundingBox();
  assert.ok(setup.x >= 0 && setup.x + setup.width <= 360);
  await page.screenshot({ path: join(output, 'first-run-narrow.png') });
  phase = 'ready';
  await page.getByRole('dialog', { name: 'Set up Genie 3D' }).waitFor({ state: 'detached' });
  report.checks.push('Required modules start once on first launch, report progress, and fit at 360 px.');

  await page.setViewportSize({ width: 1100, height: 760 });
  const wordmark = page.getByText('Genie 3D', { exact: true });
  await wordmark.evaluate(async element => {
    await document.fonts.load('800 48px Inter', element.textContent ?? '');
    element.setAttribute('data-font-verification', '');
  });
  const typography = await wordmark.evaluate(element => {
    const style = getComputedStyle(element);
    return { weight: style.fontWeight, size: style.fontSize, tracking: style.letterSpacing };
  });
  assert.deepEqual(typography, { weight: '800', size: '48px', tracking: '-2px' });
  const session = await page.context().newCDPSession(page);
  try {
    await session.send('DOM.enable');
    await session.send('CSS.enable');
    const { root } = await session.send('DOM.getDocument');
    const { nodeId } = await session.send('DOM.querySelector', { nodeId: root.nodeId, selector: '[data-font-verification]' });
    const { fonts } = await session.send('CSS.getPlatformFontsForNode', { nodeId });
    assert.ok(fonts.some(font => font.familyName === 'Inter' && font.isCustomFont && font.glyphCount > 0),
      `Expected the bundled Inter to draw the wordmark: ${JSON.stringify(fonts)}`);
  } finally {
    await session.detach();
  }
  report.checks.push('The original wordmark renders in bundled Inter 800 with its original size and letter spacing while font CDNs are blocked.');
  const action = page.locator('button.glass-action');
  assert.ok(await action.isDisabled());
  await page.locator('textarea').first().fill('A brass compass');
  assert.ok(await action.isEnabled());
  const material = await action.evaluate(element => ({
    background: getComputedStyle(element).backgroundImage,
    blur: getComputedStyle(element).backdropFilter,
  }));
  assert.match(material.background, /linear-gradient/);
  assert.match(material.blur, /blur/);
  await page.screenshot({ path: join(output, 'composer-action.png') });
  report.checks.push('Composer primary action retains disabled and active states with tinted glass.');

  const toolsButton = page.getByRole('button', { name: 'Tools', exact: true });
  await toolsButton.click();
  const toolMenu = page.getByRole('menu', { name: 'Tools', exact: true });
  assert.equal(await toolMenu.getByText('Cookie cutter', { exact: true }).count(), 0);
  await toolMenu.getByText('Advanced photogrammetry', { exact: true }).waitFor();
  await toolsButton.click();

  await page.evaluate(() => window.openExport());
  const exportDialog = page.getByRole('dialog', { name: 'Save & Export' });
  await exportDialog.waitFor();
  assert.equal(await exportDialog.getByRole('button', { name: 'Send to Printer' }).count(), 0);
  await exportDialog.getByRole('button', { name: 'Send to Slicer' }).waitFor();
  await page.evaluate(() => window.enableExperiments());
  await exportDialog.getByRole('button', { name: 'Send to Printer' }).waitFor();
  await page.keyboard.press('Escape');
  await toolsButton.click();
  await toolMenu.getByText('Cookie cutter', { exact: true }).waitFor();
  report.checks.push('Cookie Cutter and printer require the developer setting while photo and slicer routes stay available.');
  await toolsButton.click();
  await page.locator('textarea').first().fill('');
  const front = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAAEklEQVR4nGNQD+/6j4wZSBcAADmIIHFUQ6L6AAAAAElFTkSuQmCC', 'base64');
  const back = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAAEklEQVR4nGPod1H5j4wZSBcAACHAH2FE+h1MAAAAAElFTkSuQmCC', 'base64');
  await page.getByRole('button', { name: 'Add images', exact: true }).click();
  const chooserEvent = page.waitForEvent('filechooser');
  await page.getByText('Pick multiple images', { exact: true }).click();
  await (await chooserEvent).setFiles([
    { name: 'front.png', mimeType: 'image/png', buffer: front },
    { name: 'back.png', mimeType: 'image/png', buffer: back },
  ]);
  await page.getByRole('menu', { name: 'Tools' }).getByText('Advanced photogrammetry', { exact: true }).click();
  await page.getByRole('button', { name: 'Continue to Advanced photogrammetry', exact: true }).click();
  await page.waitForFunction(() => window.reviewedPhotos);
  assert.deepEqual(await page.evaluate(() => window.reviewedPhotos), { count: 2, model: 'da3-base' });
  report.checks.push('Previously saved VGGT-Omega preferences route ordinary multi-photo intake through Genie Fusion.');

  await page.evaluate(() => window.openPromptSchedule());
  const schedule = page.getByRole('dialog', { name: 'Schedule prompt' });
  await schedule.getByRole('textbox', { name: 'Prompts' }).fill('A brass compass');
  await schedule.getByRole('button', { name: 'Schedule', exact: true }).click();
  await schedule.getByRole('alert').getByText('Install the text-to-image module before scheduling prompts.').waitFor();
  assert.equal(scheduleCreated, null);
  await schedule.getByRole('button', { name: 'Install text-to-image module' }).click();
  const installer = page.getByRole('dialog', { name: 'Model installation' });
  await installer.getByRole('button', { name: 'Download and install' }).click();
  await schedule.getByRole('textbox', { name: 'Prompts' }).waitFor();
  assert.equal(await schedule.getByRole('textbox', { name: 'Prompts' }).inputValue(), 'A brass compass');
  await schedule.getByRole('button', { name: 'Schedule', exact: true }).click();
  await schedule.waitFor({ state: 'detached' });
  assert.deepEqual(scheduleCreated.prompts, [{ prompt: 'A brass compass', count: 1 }]);
  report.checks.push('Missing text-to-image setup opens the installer and keeps the schedule draft.');
  assert.deepEqual(report.errors, []);
} finally {
  writeFileSync(join(output, 'report.json'), JSON.stringify(report, null, 2));
  await browser?.close();
  await server.close();
}
