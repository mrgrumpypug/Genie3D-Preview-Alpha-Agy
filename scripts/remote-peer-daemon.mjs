#!/usr/bin/env node
/**
 * remote-peer-daemon.mjs — Zero-Tauri Node host for Genie3D PeerDesktop.
 * Connects paired mobile devices directly to genie3d_api headless remote sessions.
 */

import fs from 'node:fs/promises';
import path from 'node:path';
import readline from 'node:readline';
import { PeerDesktop } from '../genie3d-app/src/features/phone/peerDesktop.ts';
import { PEER_SERVICE } from '../genie3d-app/src/features/phone/peerDiscovery.ts';
import {
  PREVIEW_3D_DC_CHUNK_BYTES,
  PREVIEW_3D_RELAY_CHUNK_BYTES,
  WORKSPACE_SNAPSHOT_MAX_BYTES,
} from '../genie3d-app/src/features/phone/workspaceProtocol.ts';
import { WORKSPACE_RELAY_JSON_MAX_BYTES } from '../genie3d-app/src/features/phone/workspaceDesktop.ts';

function parseArgs(argv) {
  const out = { apiPort: 8765, trustFile: '', pair: false, autoApprove: false };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--api-port' && argv[i + 1]) out.apiPort = Number(argv[++i]) || 8765;
    else if (arg === '--trust-file' && argv[i + 1]) out.trustFile = argv[++i];
    else if (arg === '--pair') out.pair = true;
    else if (arg === '--auto-approve') out.autoApprove = true;
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
const API_BASE = `http://127.0.0.1:${args.apiPort}`;
const trustPath = args.trustFile || path.join(process.env.APPDATA || process.cwd(), 'com.genie3d.app', 'link-peer-v1.json');

let latestTelemetry = undefined;

async function loadTrust() {
  try {
    const raw = await fs.readFile(trustPath, 'utf8');
    const parsed = JSON.parse(raw);
    if (parsed && parsed.service === PEER_SERVICE && parsed.identity?.privateKey && parsed.desktopId && parsed.devices) {
      return parsed;
    }
  } catch {}
  const fresh = await PeerDesktop.register();
  await saveTrust(fresh);
  return fresh;
}

async function saveTrust(trust) {
  await fs.mkdir(path.dirname(trustPath), { recursive: true });
  await fs.writeFile(trustPath, JSON.stringify(trust, null, 2), 'utf8');
}

function bytesToBase64(bytes) {
  return Buffer.from(bytes).toString('base64');
}

async function apiJson(urlPath, init) {
  const res = await fetch(`${API_BASE}${urlPath}`, init);
  const text = await res.text();
  let parsed = {};
  try { parsed = text ? JSON.parse(text) : {}; } catch {}
  if (!res.ok) {
    throw new Error(parsed.detail || parsed.message || `Backend error ${res.status}`);
  }
  return parsed;
}

async function dispatchHeadlessWorkspace(device, command, direct) {
  const route = direct ? 'direct_p2p' : 'signaling_only';
  const maxChunk = direct ? PREVIEW_3D_DC_CHUNK_BYTES : PREVIEW_3D_RELAY_CHUNK_BYTES;

  if (command.type === 'workspace_get') {
    const workspace = await apiJson(`/remote-sessions/${encodeURIComponent(device)}/snapshot?route=${route}`);
    return { workspace };
  }
  if (command.type === 'workspace_edit') {
    const workspace = await apiJson(`/remote-sessions/${encodeURIComponent(device)}/edit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ field: command.field, value: command.value }),
    });
    return { workspace };
  }
  if (command.type === 'workspace_action') {
    const workspace = await apiJson(`/remote-sessions/${encodeURIComponent(device)}/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: command.action, value: command.value, selectedIds: command.selectedIds }),
    });
    return { workspace };
  }
  if (command.type === 'workspace_projects') {
    const q = new URLSearchParams({
      offset: String(command.offset ?? 0),
      limit: String(command.limit ?? 20),
      ...(command.query ? { query: String(command.query) } : {}),
    });
    return await apiJson(`/remote-sessions/${encodeURIComponent(device)}/projects?${q.toString()}`);
  }
  if (command.type === 'workspace_open_project') {
    const workspace = await apiJson(`/remote-sessions/${encodeURIComponent(device)}/projects/open`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ projectId: command.projectId }),
    });
    return { workspace };
  }
  if (command.type === 'workspace_new_project') {
    const workspace = await apiJson(`/remote-sessions/${encodeURIComponent(device)}/projects/new`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: command.name, mode: command.mode }),
    });
    return { workspace };
  }
  if (command.type === 'workspace_preview_3d') {
    const q = command.format ? `?format=${encodeURIComponent(command.format)}` : '';
    const res = await fetch(`${API_BASE}/remote-sessions/assets/preview/${encodeURIComponent(command.sha256)}${q}`);
    if (!res.ok) throw new Error('3D preview is no longer available.');
    const buf = new Uint8Array(await res.arrayBuffer());
    const offset = Number(command.offset ?? 0);
    const len = Math.min(maxChunk, Number(command.length ?? maxChunk), buf.byteLength - offset);
    const slice = buf.subarray(offset, offset + len);
    return {
      asset: {
        bytes: bytesToBase64(slice),
        offset,
        total: buf.byteLength,
        mime: res.headers.get('content-type')?.split(';')[0] || 'application/x-genie-octa-atlas',
        sha256: command.sha256,
      },
    };
  }
  if (command.type === 'workspace_asset') {
    const res = await fetch(`${API_BASE}/remote-sessions/assets/input/${encodeURIComponent(command.asset)}`);
    if (!res.ok) throw new Error('Preview is no longer available.');
    const buf = new Uint8Array(await res.arrayBuffer());
    const offset = Number(command.offset ?? 0);
    const len = Math.min(PREVIEW_3D_RELAY_CHUNK_BYTES, Number(command.length ?? PREVIEW_3D_RELAY_CHUNK_BYTES), buf.byteLength - offset);
    return {
      asset: {
        bytes: bytesToBase64(buf.subarray(offset, offset + len)),
        offset,
        total: buf.byteLength,
        mime: res.headers.get('content-type')?.split(';')[0] || 'image/webp',
      },
    };
  }
  if (command.type === 'workspace_download') {
    const res = await fetch(`${API_BASE}/remote-sessions/assets/download/${encodeURIComponent(command.asset)}`);
    if (!res.ok) throw new Error('Download expired or unavailable.');
    const buf = new Uint8Array(await res.arrayBuffer());
    const offset = Number(command.offset ?? 0);
    const len = Math.min(maxChunk, Number(command.length ?? maxChunk), buf.byteLength - offset);
    return {
      asset: {
        bytes: bytesToBase64(buf.subarray(offset, offset + len)),
        offset,
        total: buf.byteLength,
        mime: 'model/gltf-binary',
      },
    };
  }
  throw new Error(`Unsupported command: ${command.type}`);
}

const trust = await loadTrust();
const pendingShown = new Set();

const peer = new PeerDesktop(
  trust,
  saveTrust,
  async (file, device) => {
    const form = new FormData();
    form.append('file', file, file.name);
    await apiJson(`/remote-sessions/${encodeURIComponent(device)}/inputs`, { method: 'POST', body: form });
  },
  requests => {
    for (const req of requests) {
      if (pendingShown.has(req.id)) continue;
      pendingShown.add(req.id);
      console.log(`[daemon] Pairing request from "${req.name}" — 6-digit SAS: ${req.number}`);
      if (args.autoApprove) {
        void peer.decide(req, true).then(() => console.log(`[daemon] Auto-approved ${req.name}.`));
      } else {
        const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
        rl.question(`Approve "${req.name}" with SAS ${req.number}? (y/N): `, answer => {
          rl.close();
          const ok = /^y(es)?$/i.test(answer.trim());
          void peer.decide(req, ok).then(() => console.log(`[daemon] ${ok ? 'Approved' : 'Declined'} ${req.name}.`));
        });
      }
    }
  },
  err => {
    if (err) console.error(`[daemon] Peer error: ${err}`);
  },
  undefined,
  undefined,
  state => {
    console.log(`[daemon] Connection state: ${state}`);
  },
);

peer.setWorkspaceHandler(dispatchHeadlessWorkspace);
if (typeof peer.setTelemetryProvider === 'function') {
  peer.setTelemetryProvider(() => latestTelemetry);
}
peer.start();
console.log(`[daemon] Headless PeerDesktop started (${Object.keys(trust.devices).length} paired devices).`);

if (args.pair) {
  const { code } = await peer.code();
  console.log(`[daemon] Pairing code: ${code} (valid for 5 minutes)`);
}

// Subscribe to backend telemetry SSE & push live frames over open DataChannels
async function pumpTelemetry() {
  while (true) {
    try {
      const res = await fetch(`${API_BASE}/remote-sessions/_global/telemetry/stream`);
      if (!res.ok || !res.body) throw new Error('Telemetry stream unavailable');
      const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
      let buf = '';
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += value;
        let idx;
        while ((idx = buf.indexOf('\n\n')) >= 0) {
          const raw = buf.slice(0, idx);
          buf = buf.slice(idx + 2);
          for (const line of raw.split('\n')) {
            if (!line.startsWith('data: ')) continue;
            const ev = JSON.parse(line.slice(6));
            if (ev.telemetry) latestTelemetry = ev.telemetry;
            if (typeof peer.pushEvent === 'function') {
              const targetDevices = ev.deviceId && ev.deviceId !== '_global' ? [ev.deviceId] : Object.keys(trust.devices);
              for (const dev of targetDevices) {
                void peer.pushEvent(dev, ev.topic || 'telemetry', ev.telemetry || ev);
              }
            }
          }
        }
      }
    } catch {
      await new Promise(r => setTimeout(r, 2000));
    }
  }
}
void pumpTelemetry();

const shutdown = () => {
  peer.stop();
  process.exit(0);
};
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
