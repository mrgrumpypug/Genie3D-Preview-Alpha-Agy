// Opt-in internet smoke: synthetic encrypted introduction only; no user files/keys.
import { DiscoveryRoom } from '../../genie3d-app/src/features/phone/peerDiscovery.ts';
let first, second;
const secret = crypto.getRandomValues(new Uint8Array(32));
let received;
const done = new Promise(resolve => { received = resolve; });
const timeout = setTimeout(() => { console.error('FAIL: public discovery did not deliver within 35 seconds'); first?.close(); second?.close(); process.exitCode = 1; }, 35000);
try {
  first = await DiscoveryRoom.open(secret, 'synthetic-smoke', () => {});
  second = await DiscoveryRoom.open(secret, 'synthetic-smoke', message => { if (message.id === 'synthetic-check') received(message); });
  await first.send({ type: 'hello', id: 'synthetic-check', name: 'Synthetic connectivity test' });
  const message = await Promise.race([done, new Promise((_, reject) => setTimeout(() => reject(new Error('No matching encrypted event')), 15000))]);
  if (message.name !== 'Synthetic connectivity test') throw new Error('Unexpected introduction');
  console.log('PASS: public WSS discovery delivered a synthetic authenticated encrypted introduction; no Genie HTTP host, image or application command involved.');
} catch (error) { console.error('FAIL:', error.message); process.exitCode = 1; }
finally { clearTimeout(timeout); first?.close(); second?.close(); secret.fill(0); }
