import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CompanionWorkspace } from '../src/features/phone/workspaceDesktop.ts';
import { RemoteDesktop } from '../src/features/phone/remoteDesktop.ts';
import { createIdentity, encrypt, decrypt, remoteCommand } from '../src/features/phone/remoteClient.ts';
const view = () => ({ project: 'Real project', mode: 'Image to 3D', stage: 'Mask review', prompt: '', inputs: [{ id: 'selected', name: 'photo.png', role: 'staged', selected: true, order: 0 }], fields: [{ id: 'steps', label: 'Steps', value: 40, min: 1, max: 100, step: 1 }], actions: [{ id: 'generate', label: 'Generate 3D', enabled: true }], notice: '' });
const mutation = (workspace, extra = {}) => ({ type: 'workspace_action', revision: workspace.snapshot().revision, operationId: crypto.randomUUID(), selectedIds: ['selected'], action: 'generate', ...extra });

test('authoritative edits publish once, stale phones conflict, wrong selections never start a job', async () => {
  const workspace = new CompanionWorkspace(); let state = view(); let starts = 0;
  const publish = () => workspace.publish({ view: state, edit(field, value) { state = { ...state, fields: state.fields.map(item => item.id === field ? { ...item, value } : item) }; publish(); }, act() { starts++; } });
  publish(); const original = workspace.snapshot();
  const edited = await workspace.command('one', mutation(workspace, { type: 'workspace_edit', field: 'steps', value: 50 }));
  assert.equal(edited.workspace.fields[0].value, 50); assert.equal(edited.workspace.busy, false);
  const stale = await workspace.command('two', mutation(workspace, { revision: original.revision, type: 'workspace_edit', field: 'steps', value: 20 }));
  assert.equal(stale.conflict, true); assert.equal(workspace.snapshot().fields[0].value, 50);
  assert.equal((await workspace.command('one', mutation(workspace, { selectedIds: ['wrong'] }))).conflict, true);
  await assert.rejects(workspace.command('one', mutation(workspace, { type: 'workspace_edit', field: 'steps', value: 3.5 })), /increment/);
  assert.equal(starts, 0);
});

test('concurrent phones and transport retries execute one operation, including an ambiguous submission', async () => {
  const workspace = new CompanionWorkspace(); let starts = 0, release;
  workspace.publish({ view: view(), act: async () => { starts++; await new Promise(resolve => release = resolve); throw new Error('Response lost after backend accepted'); } });
  const command = mutation(workspace);
  const first = workspace.command('one', command), retry = workspace.command('one', command);
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal((await workspace.command('two', { ...command, operationId: crypto.randomUUID() })).conflict, true);
  release(); await assert.rejects(first, /Response lost/); await assert.rejects(retry, /Response lost/);
  await assert.rejects(workspace.command('one', command), /Response lost/);
  await assert.rejects(workspace.command('one', { ...command, action: 'another' }), /reused/);
  assert.equal(starts, 1);
  const restarted = new CompanionWorkspace(); restarted.publish({ view: view(), act() { starts++; } });
  assert.equal((await restarted.command('one', command)).conflict, true); assert.equal(starts, 1);
});

test('desktop edits during preflight are rejected before submission; received bytes require explicit owned staging', async () => {
  const workspace = new CompanionWorkspace(); let starts = 0, release;
  workspace.publish({ view: view(), act: async () => { await new Promise(resolve => release = resolve); workspace.assertReviewed(); starts++; } });
  const pending = workspace.command('one', mutation(workspace));
  await new Promise(resolve => setTimeout(resolve, 0));
  workspace.publish({ view: { ...view(), prompt: 'Changed on desktop' } }); release();
  await assert.rejects(pending, /changed before submission/); assert.equal(starts, 0);
  const file = new File(['exact bytes'], 'original.png', { type: 'image/png' }); let staged;
  workspace.publish({ view: { ...view(), stage: 'Input', inputs: [] } });
  workspace.receive('one', 'receipt', file); workspace.setIntake(input => { staged = input; });
  const received = await workspace.command('one', { type: 'workspace_get' });
  assert.equal(received.workspace.inputs[0].role, 'received'); assert.equal(received.workspace.inputs[0].selected, false); assert.equal(staged, undefined);
  assert.equal(received.workspace.inputs[0].preview, 'receipt');
  await assert.rejects(workspace.command('two', mutation(workspace, { type: 'workspace_edit', field: 'stage_received', value: 'receipt' })), /Return the desktop/);
  await workspace.command('one', mutation(workspace, { type: 'workspace_edit', field: 'stage_received', value: 'receipt' }));
  assert.equal(staged, file); assert.equal(await staged.text(), 'exact bytes');
});

test('encrypted workspace dispatch rejects relay ingress and revoked peers; previews are bounded direct chunks', async () => {
  const workspace = new CompanionWorkspace(); workspace.publish({ view: view() });
  const identity = await createIdentity(), phone = await createIdentity();
  const trust = { service: 'peer://genie3d-v1', desktopId: 'desktop', desktopToken: '', identity, devices: { phone: { name: 'Phone', publicKey: phone.publicKey } } };
  const engine = new RemoteDesktop(trust, async () => {}, async () => {}, () => {}, () => {});
  engine.setWorkspaceHandler((device, command) => workspace.command(device, command));
  const send = async (direct, id = crypto.randomUUID(), command = { type: 'workspace_get' }) => {
    const payload = await encrypt(phone, identity.publicKey, 'phone', id, 'request', { ...command, sentAt: Date.now() });
    return decrypt(phone, identity.publicKey, 'phone', id, 'response', await engine.handle('phone', id, payload, direct));
  };
  assert.match((await send(false)).error, /direct peer/);
  assert.equal((await send(true)).workspace.project, 'Real project');
  const blob = new Blob([new Uint8Array(20000).fill(123)], { type: 'image/png' }); workspace.asset('preview', async () => blob);
  const part = await send(true, undefined, { type: 'workspace_asset', asset: 'preview', offset: 0 });
  assert.equal(part.workspace, undefined); assert.equal(Buffer.from(part.asset.bytes, 'base64').length, 12288);
  workspace.asset('oversize', async () => new Blob([new Uint8Array(262145)]));
  assert.match((await send(true, undefined, { type: 'workspace_asset', asset: 'oversize', offset: 0 })).error, /size limit/);
  delete trust.devices.phone; await assert.rejects(send(true), /trusted/); engine.stop();
});

test('workspace commands cannot use discovery RPC when WebRTC is unavailable', async t => {
  const original = globalThis.RTCPeerConnection, originalSocket = globalThis.WebSocket; let sockets = 0;
  globalThis.RTCPeerConnection = undefined; globalThis.WebSocket = class { constructor() { sockets++; throw new Error('Unexpected relay socket'); } };
  t.after(() => { globalThis.RTCPeerConnection = original; globalThis.WebSocket = originalSocket; });
  await assert.rejects(remoteCommand({ service: 'peer://genie3d-v1', deviceId: 'phone', identity: {}, desktopPublicKey: 'key' }, { type: 'workspace_get' }), /Direct peer connection unavailable/);
  assert.equal(sockets, 0);
});

test('long action admission leaves authenticated reads responsive and presentation-only busy updates do not invalidate reviewed input', async () => {
  const workspace = new CompanionWorkspace(); let release, ran = 0;
  const authority = {};
  workspace.publish({ authority, view: view(), act: async () => {
    workspace.publish({ authority, view: { ...view(), actions: [{ id: 'generate', label: 'Generate 3D', enabled: false }], notice: 'Submitting…' } });
    await new Promise(resolve => release = resolve); workspace.assertReviewed(); ran++;
  } });
  const ack = await workspace.dispatch('phone', mutation(workspace));
  assert.equal(ack.pending, true); assert.equal(ack.workspace.busy, true);
  const current = await workspace.dispatch('phone', { type: 'workspace_get' });
  assert.equal(current.workspace.project, 'Real project');
  release(); await new Promise(resolve => setTimeout(resolve, 10));
  assert.equal(ran, 1); assert.equal((await workspace.dispatch('phone', { type: 'workspace_get' })).workspace.busy, false);
});

test('hidden batch edits invalidate review; active stage arbitration preserves modal authority and restores the live owner', async () => {
  const workspace = new CompanionWorkspace(), base = Symbol(), modal = Symbol();
  const draft = {};
  workspace.publish({ screen: 'drop', authority: draft, view: { ...view(), stage: 'Input' } }, base);
  workspace.setContext({ view: 'drop' });
  const original = workspace.snapshot().revision;
  workspace.publish({ screen: 'drop', authority: {}, view: { ...view(), stage: 'Input' } }, base);
  assert.notEqual(workspace.snapshot().revision, original);
  workspace.publish({ screen: 'batch', priority: 100, view: { ...view(), stage: 'Batch review' } }, modal);
  workspace.setContext({ view: 'batch' }); assert.equal(workspace.snapshot().stage, 'Batch review');
  workspace.publish({ screen: 'drop', view: { ...view(), stage: 'Input' } }, base);
  assert.equal(workspace.snapshot().stage, 'Batch review');
  workspace.clear(modal); workspace.setContext({ view: 'drop' }); assert.equal(workspace.snapshot().stage, 'Input');
});

test('ambiguous backend submission blocks a new operation ID until explicit desktop reset', async () => {
  const workspace = new CompanionWorkspace(); let starts = 0;
  workspace.publish({ view: view(), act: async () => { workspace.beginSubmission(); starts++; throw new Error('No response after submission'); } });
  await assert.rejects(workspace.command('phone', mutation(workspace)), /No response/);
  assert.equal(workspace.snapshot().actions[0].enabled, false);
  await assert.rejects(workspace.command('phone', mutation(workspace)), /status unknown/); assert.equal(starts, 1);
  workspace.clearSubmissionGuard();
  assert.equal(workspace.snapshot().actions[0].enabled, true);
});

import { workspaceJobUpdate } from '../src/features/phone/workspaceJobState.ts';
import { build } from '../../Genie3D-Companion/apps/pwa/node_modules/esbuild/lib/main.js';

test('job state retains supplied progress across unknown fields and distinguishes backend cancellation from completion', () => {
  const running = workspaceJobUpdate('job', { state: 'RUNNING', progress: 0.375, done: false, log: 'Building geometry' });
  assert.equal(running.state, 'Running'); assert.equal(running.progress, 0.375);
  const cancelling = workspaceJobUpdate('job', { state: 'CANCELLING', progress: NaN, done: false }, running);
  assert.equal(cancelling.state, 'Cancelling'); assert.equal(cancelling.progress, 0.375);
  const cancelled = workspaceJobUpdate('job', { state: 'CANCELLED', progress: 0.375, done: true, error: 'Generation cancelled' }, cancelling);
  assert.equal(cancelled.state, 'Cancelled'); assert.notEqual(cancelled.progress, 1);
  assert.equal(workspaceJobUpdate('job', { done: false }).progress, undefined);
});

test('phone download reconstructs exact direct chunks and verifies the complete checksum before returning bytes', async t => {
  const workspace = new CompanionWorkspace(); workspace.publish({ view: view() });
  const data = crypto.getRandomValues(new Uint8Array(65536)); const bytes = new Uint8Array(220000);
  for (let offset = 0; offset < bytes.length; offset += data.length) bytes.set(data.subarray(0, Math.min(data.length, bytes.length - offset)), offset);
  let valid = true;
  await workspace.prepareDownload(new Blob([bytes]), 'current.glb', () => valid);
  const file = workspace.snapshot().download;
  const bundled = await build({ stdin: { contents: "export { downloadWorkspaceFile } from './packages/pairing-client/workspaceClient.ts';", resolveDir: new URL('../../Genie3D-Companion/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1') }, bundle: true, write: false, format: 'esm', platform: 'node', plugins: [{ name: 'paired-command-boundary', setup(builder) {
    builder.onResolve({ filter: /^\.\/client$/ }, () => ({ path: 'command', namespace: 'fixture' }));
    builder.onLoad({ filter: /.*/, namespace: 'fixture' }, () => ({ contents: 'export const remoteCommand = (device, command) => globalThis.__workspaceDownloadCommand(device, command);' }));
  } }] });
  const { downloadWorkspaceFile } = await import('data:text/javascript;base64,' + Buffer.from(bundled.outputFiles[0].contents).toString('base64'));
  t.after(() => delete globalThis.__workspaceDownloadCommand);
  let calls = 0;
  globalThis.__workspaceDownloadCommand = async (_, command) => { calls++; return workspace.command('phone', command); };
  assert.deepEqual(await downloadWorkspaceFile({}, file), bytes); assert.ok(calls > 4);
  await assert.rejects(downloadWorkspaceFile({}, { ...file, sha256: '0'.repeat(64) }), /checksum/);
  valid = false;
  await assert.rejects(downloadWorkspaceFile({}, file), /expired|changed/);
  await assert.rejects(workspace.prepareDownload(new Blob([new Uint8Array(33554433)]), 'large.glb', () => true), /32 MiB/);
});

test('long transfers retain retry safety without exhausting the 1024-command replay window', async () => {
  const identity = await createIdentity(), phone = await createIdentity();
  const trust = { service: 'peer://genie3d-v1', desktopId: 'desktop', desktopToken: '', identity, devices: { phone: { name: 'Phone', publicKey: phone.publicKey } } };
  let received;
  const engine = new RemoteDesktop(trust, async () => {}, async file => { received = await file.text(); }, () => {}, () => {});
  const send = async (command, id = crypto.randomUUID()) => {
    const payload = await encrypt(phone, identity.publicKey, 'phone', id, 'request', { ...command, sentAt: Date.now() });
    return decrypt(phone, identity.publicKey, 'phone', id, 'response', await engine.handle('phone', id, payload, true));
  };
  const bytes = new Uint8Array(1030).fill(65), digest = Buffer.from(await crypto.subtle.digest('SHA-256', bytes)).toString('base64');
  const beginId = crypto.randomUUID(), begin = { type: 'begin', transfer: 'long-photo', name: 'photo.png', mime: 'image/png', size: bytes.length, digest };
  await send(begin, beginId);
  let previousId;
  for (let offset = 0; offset < bytes.length; offset++) {
    previousId = crypto.randomUUID();
    const reply = await send({ type: 'chunk', transfer: 'long-photo', offset, bytes: 'QQ==' }, previousId);
    assert.equal(reply.offset, offset + 1);
  }
  assert.equal((await send({ type: 'chunk', transfer: 'long-photo', offset: 1029, bytes: 'QQ==' }, previousId)).offset, 1030);
  await send(begin, beginId); // An old begin replay must not reset the active buffer.
  assert.equal((await send({ type: 'finish', transfer: 'long-photo' })).stored, true);
  assert.equal(received, 'A'.repeat(1030)); engine.stop();
});
