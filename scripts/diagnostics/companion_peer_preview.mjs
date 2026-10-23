// Actual public discovery + actual RTC + existing desktop receiver. Synthetic data only.
// Local HTTP serves the test page; it is not a signaling/mailbox/photo server.
import { createServer } from 'node:http';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const script = `import { PeerDesktop } from './genie3d-app/src/features/phone/peerDesktop.ts';
import { requestPeerPairing, remoteCommand, uploadRemote, getDeviceRoute, closePeerSession } from './Genie3D-Companion/packages/pairing-client/client.ts';
const output = document.querySelector('pre');
document.querySelector('button').onclick = async event => {
 event.target.disabled = true; let desktop, mobile, number, requests = [], approved = false, saved;
 const files = [];
 const approve = () => { if (number && requests.length && !approved) { if (requests[0].number !== number) throw new Error('SAS mismatch'); approved = true; void desktop.decide(requests[0], true); } };
 const make = trust => new PeerDesktop(trust, async value => { saved = structuredClone(value); }, async file => files.push(new Uint8Array(await file.arrayBuffer())), values => { requests = values; approve(); }, () => {}, async () => ({jobId:'fixture-job'}), async () => ({state:'running',progressPercent:37.5}));
 try {
  desktop = make(await PeerDesktop.register()); desktop.start();
  const {code} = await desktop.code(); output.textContent = 'Desktop code generated locally. Discovering desktop over encrypted public introduction…';
  mobile = await requestPeerPairing(code, 'Synthetic phone', value => { number = value; approve(); });
  if (!(await remoteCommand(mobile, {type:'ping'})).connected) throw new Error('Authenticated peer ping failed');
  try { await remoteCommand(mobile,{type:'chunk',transfer:'missing',offset:0,bytes:'AQI='}); throw new Error('Invalid transfer accepted'); } catch(error) { if (!error.message.includes('Transfer expired')) throw error; }
  if (!(await remoteCommand(mobile,{type:'ping'})).connected) throw new Error('Application rejection closed the peer channel');
  const route = getDeviceRoute(mobile.deviceId);
  output.textContent = 'Peer verified through '+route+'. Sending two images directly…';
  const images = [new Uint8Array(600000).map((_,i)=>i%251),new Uint8Array(450000).map((_,i)=>i%199)];
  for (const [index,bytes] of images.entries()) await uploadRemote(mobile,new File([bytes], 'synthetic-'+index+'.png',{type:'image/png'}));
  if (files.length !== 2 || files.some((bytes,index)=>bytes.length!==images[index].length || bytes.some((byte,n)=>byte!==images[index][n]))) throw new Error('Photo integrity mismatch');
  const job = await remoteCommand(mobile,{type:'start_generation',transfers:['synthetic']});
  if (job.jobId!=='fixture-job' || (await remoteCommand(mobile,{type:'job_status',jobId:job.jobId})).progressPercent!==37.5) throw new Error('Command routing failed');
  output.textContent='Two exact-byte images and command routing passed. Restarting desktop receiver to test remembered reconnect…';
  desktop.stop(); closePeerSession(mobile.deviceId); desktop=make(saved); desktop.start();
  if (!(await remoteCommand(mobile,{type:'ping'})).connected) throw new Error('Remembered reconnect failed');
  await desktop.revoke(mobile.deviceId);
  if (desktop.trust.devices[mobile.deviceId]) throw new Error('Revoked key retained');
  output.textContent='PASS · No configured Genie HTTP host. Public encrypted discovery, matching SAS, direct peer ping, two exact-byte multi-chunk photos, fixture job control/status, desktop restart/reconnect and revoke. Observed route: '+route+'. Same computer; physical cellular/native/GPU untested.';
 } catch(error) { output.textContent='FAIL · '+error.message; }
 finally { desktop?.stop(); if(mobile)closePeerSession(mobile.deviceId); event.target.disabled=false; }
};`;
const result = await build({ stdin: { contents: script, resolveDir: root, loader: 'ts' }, bundle: true, write: false, format: 'esm', platform: 'browser', target: 'es2022' });
const server = createServer((req, res) => {
  if (req.url === '/peer-test.js') { res.setHeader('Content-Type','text/javascript'); res.end(result.outputFiles[0].text); return; }
  res.setHeader('Content-Type','text/html; charset=utf-8');
  res.end('<!doctype html><html><head><meta charset="utf-8"><title>Genie3D embedded peer QA</title></head><body style="background:#0b1020;color:white;font:16px system-ui;padding:30px"><h1>Desktop peer server · real discovery and RTC</h1><p>Synthetic local browser test, public encrypted introduction, no Genie HTTP broker. Generation is a fixture.</p><button>Run peer connection check</button><pre style="white-space:pre-wrap">Ready</pre><script type="module" src="/peer-test.js"></script></body></html>');
});
server.listen(5176,'127.0.0.1',()=>console.log('Peer QA ready http://127.0.0.1:5176/'));
process.once('SIGINT',()=>server.close()); process.once('SIGTERM',()=>server.close());
