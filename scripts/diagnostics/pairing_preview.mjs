// Local UI qualification: real service/client/React panel and native QR renderer.
// Native persistence/intake adapters are isolated in memory; no user data or app restart.
import { createServer } from '../../genie3d-app/node_modules/vite/dist/node/index.js';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, resolve } from 'node:path';
import { spawn } from 'node:child_process';
import { createPairingService } from '../../Genie3D-Companion/services/rendezvous/src/pairing-server.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const app = resolve(root, 'genie3d-app');
const require = createRequire(resolve(app, 'package.json'));
const react = (await import(pathToFileURL(require.resolve('@vitejs/plugin-react')))).default;
const uiPort = Number(process.env.GENIE_PAIRING_PREVIEW_PORT || 1432);
const service = createPairingService({ origins: [`http://localhost:${uiPort}`, `http://127.0.0.1:${uiPort}`] });
await new Promise(done => service.listen(0, '127.0.0.1', done));
const base = `http://127.0.0.1:${service.address().port}`;
const core = '\0pairing-native-preview';
const events = '\0pairing-events-preview';
const entry = '\0pairing-preview-entry';
const coreCode = `let saved = null;
export const isTauri = () => true;
export async function invoke(command, args = {}) {
  if (command === 'genie_link_remote_load') return saved;
  if (command === 'genie_link_remote_save') { saved = args.value; return; }
  if (command === 'genie_link_remote_qr') {
    const response = await fetch('/__pairing-qr?url=' + encodeURIComponent(args.url));
    if (!response.ok) throw new Error(await response.text());
    return response.text();
  }
  if (command === 'genie_link_resume') return null;
  if (command === 'genie_link_start') {
    const url = location.origin + '/#token=local-qa-only';
    return { url, port: ${uiPort}, qrSvg: await invoke('genie_link_remote_qr', { url }) };
  }
  if (command === 'genie_link_stop') return;
  throw new Error('Preview adapter does not support ' + command);
}`;
const entryCode = `import React from 'react';
import { createRoot } from 'react-dom/client';
import { RemotePairingProvider } from '/src/features/phone/RemotePairing.tsx';
import { GenieLinkPanel } from '/src/components/GenieLinkPanel.tsx';
import '/src/styles/globals.css';
createRoot(document.getElementById('root')).render(React.createElement(RemotePairingProvider, null,
  React.createElement('main', {style:{minHeight:'100vh',display:'grid',placeItems:'center',background:'#080b12'}},
    React.createElement('p', {style:{position:'absolute',top:16,color:'#8590a3',fontSize:12}}, 'LOCAL QA · real pairing service and QR · isolated native storage'),
    React.createElement(GenieLinkPanel, {onImagesReceived:()=>{}}))));`;
const vite = await createServer({ root: app, cacheDir: resolve(root, 'output/verification/pairing-preview/vite-cache'), configFile: false, plugins: [react(), {
  name: 'genie-pairing-preview',
  enforce: 'pre',
  resolveId(id) {
    if (id === '@tauri-apps/api/core') return core;
    if (id === '@tauri-apps/api/event') return events;
    if (id === '/pairing-preview-entry.tsx') return entry;
  },
  load(id) {
    if (id === core) return coreCode;
    if (id === events) return 'export async function listen() { return () => {}; }';
    if (id === entry) return entryCode;
  },
  configureServer(server) {
    server.middlewares.use(async (req, res, next) => {
      if (req.url === '/') {
        const html = await server.transformIndexHtml('/', '<!doctype html><html><head><title>Genie pairing local QA</title></head><body><div id="root"></div><script type="module" src="/pairing-preview-entry.tsx"></script></body></html>');
        res.setHeader('Content-Type', 'text/html'); res.end(html); return;
      }
      if (!req.url?.startsWith('/__pairing-qr?')) return next();
      const url = new URL(req.url, 'http://localhost').searchParams.get('url') || '';
      if (!url.startsWith(`http://localhost:${uiPort}/`) || url.length > 2048) { res.statusCode = 400; res.end('Invalid QA URL'); return; }
      const child = spawn('cargo', ['test', '--offline', '--lib', 'genie_link::tests::remote_qr_pairing_link_and_bounds', '--', '--nocapture'], {
        cwd: resolve(app, 'src-tauri'), env: { ...process.env, GENIE_TEST_QR_URL: url }, windowsHide: true,
      });
      let output = ''; child.stdout.on('data', chunk => { output += chunk; });
      child.on('error', () => { res.statusCode = 500; res.end('Native QR diagnostic could not start.'); });
      child.on('close', status => {
        const match = output.match(/GENIE_QR_BEGIN([\s\S]*?)GENIE_QR_END/);
        if (status !== 0 || !match) { res.statusCode = 500; res.end('Native QR diagnostic failed.'); return; }
        res.setHeader('Content-Type', 'image/svg+xml'); res.end(match[1]);
      });
    });
  },
}], define: {
  'import.meta.env.VITE_GENIE_PAIRING_URL': JSON.stringify(base),
  'import.meta.env.VITE_GENIE_COMPANION_URL': JSON.stringify(`http://localhost:${uiPort}/`),
}, server: { host: '127.0.0.1', port: uiPort, strictPort: true } });
await vite.listen();
process.stdout.write(`Pairing local QA: http://localhost:${uiPort}/\n`);
async function close() { await vite.close(); await new Promise(done => service.close(done)); process.exit(0); }
process.on('SIGINT', close); process.on('SIGTERM', close);
