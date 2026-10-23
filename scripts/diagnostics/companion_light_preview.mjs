// Disposable loopback browser qualification. Actual broker/crypto/WebRTC, synthetic bytes.
// This does not test native intake, physical phones, GPU inference or cellular networks.
import { createServer } from 'node:http';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
import { createPairingService } from '../../Genie3D-Companion/services/rendezvous/src/pairing-server.mjs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const port = 5175;
const broker = createPairingService({ origins: [`http://127.0.0.1:${port}`] });
await new Promise(done => broker.listen(0, '127.0.0.1', done));
const service = `http://127.0.0.1:${broker.address().port}`;
const entry = `import { RemoteDesktop } from './genie3d-app/src/features/phone/remoteDesktop.ts';
import { requestPairing, remoteCommand, uploadRemote, getDeviceRoute, closePeerSession } from './genie3d-app/src/features/phone/remoteClient.ts';
const output = document.querySelector('pre');
document.querySelector('button').onclick = async event => {
 event.target.disabled = true;
 let desktop, phone, number; const received = [];
 try {
  const trust = await RemoteDesktop.register('${service}');
  desktop = new RemoteDesktop(trust, async () => {}, async file => received.push(new Uint8Array(await file.arrayBuffer())), requests => {
   for (const request of requests) { if (request.number !== number) throw new Error('SAS mismatch'); void desktop.decide(request, true); }
  }, () => {});
  const {code} = await desktop.code(); desktop.start();
  phone = await requestPairing('${service}', code, 'Synthetic browser QA', value => number = value);
  output.textContent = 'SAS approved. Establishing encrypted channel…';
  if (!(await remoteCommand(phone, {type:'ping'})).connected) throw new Error('Encrypted ping failed');
  const route = getDeviceRoute(phone.deviceId);
  output.textContent = 'Authenticated route: ' + route + '. Sending two multi-chunk photos…';
  const images = [new Uint8Array(600000).map((_, i) => i % 251), new Uint8Array(450000).map((_, i) => i % 199)];
  for (const [i, data] of images.entries()) await uploadRemote(phone, new File([data], 'synthetic-' + i + '.png', {type:'image/png'}));
  if (received.length !== 2 || received.some((data, i) => data.length !== images[i].length || data.some((value, n) => value !== images[i][n]))) throw new Error('Photo integrity mismatch');
  await desktop.revoke(phone.deviceId);
  try { await remoteCommand(phone, {type:'ping'}); throw new Error('Revoked channel accepted'); } catch (error) { if (error.message === 'Revoked channel accepted') throw error; }
  output.textContent = 'PASS · SAS approval, authenticated ping, two exact-byte photos, revocation. Observed route: ' + route + '. Same-computer browser test only; cellular/native/GPU untested.';
 } catch (error) { output.textContent = 'FAIL · ' + error.message; }
 finally { if (phone) closePeerSession(phone.deviceId); desktop?.stop(); event.target.disabled = false; }
};`;
const compiled = await build({ stdin: { contents: entry, resolveDir: root, loader: 'ts' }, bundle: true, write: false, format: 'esm', platform: 'browser', target: 'es2022' });
const server = createServer((req, res) => {
 if (req.url === '/light-qa.js') { res.setHeader('Content-Type', 'text/javascript'); res.end(compiled.outputFiles[0].text); return; }
 res.setHeader('Content-Type', 'text/html; charset=utf-8');
 res.end('<!doctype html><html><head><meta charset="utf-8"><title>Companion Light transport QA</title></head><body style="background:#0b1020;color:white;font:16px system-ui;padding:30px"><h1>Companion Light · local transport QA</h1><p>Actual encrypted service and WebRTC, synthetic files, no native intake or GPU.</p><button>Run transport check</button><pre style="white-space:pre-wrap">Ready</pre><script type="module" src="/light-qa.js"></script></body></html>');
});
await new Promise(done => server.listen(port, '127.0.0.1', done));
console.log(`Companion Light local transport QA: http://127.0.0.1:${port}/`);
const shutdown = () => { server.close(); broker.close(); };
process.once('SIGINT', shutdown); process.once('SIGTERM', shutdown);
