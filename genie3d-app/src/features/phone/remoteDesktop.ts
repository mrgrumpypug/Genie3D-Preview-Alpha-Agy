import { api, createIdentity, decrypt, encrypt, fromBase64, MAX_IMAGE, safetyNumber, toBase64, DEFAULT_ICE_SERVERS } from './remoteClient.ts';
import type { Identity } from './remoteClient';

export interface DesktopTrust {
  service: string; desktopId: string; desktopToken: string; identity: Identity;
  devices: Record<string, { name: string; publicKey: string }>;
  recentTransfers?: Record<string, number>;
  revocations?: string[];
}
export interface PairRequest { id: string; name: string; publicKey: string; number: string; expiresAt: number }
type Transfer = { id: string; name: string; mime: string; size: number; digest: string; data: Uint8Array<ArrayBuffer>; offset: number; seen: number };

// One allocation per active phone, 32 MiB TOTAL across phones, three-minute idle expiry.
// The polling owner stays alive independently of the QR dialog; dispose on app unmount.
export class RemoteDesktop {
  trust: DesktopTrust;
  protected stopped = false;
  private workspaceHandler?: (device: string, command: any) => Promise<unknown>;
  setWorkspaceHandler(handler: (device: string, command: any) => Promise<unknown>) { this.workspaceHandler = handler; }
  private running = false;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private transfers = new Map<string, Transfer>();
  private chunkReplyKeys = new Map<string, string[]>();
  private replies = new Map<string, { payload: string; expires: number }>();
  private decisions = new Set<string>();
  private peerConnections = new Map<string, { pc: RTCPeerConnection; dc: RTCDataChannel | null }>();
  protected save: (value: DesktopTrust) => Promise<void>;
  private onFile: (file: File, device: string, transfer: string) => Promise<void>;
  private handling = new Map<string, Promise<string>>();
  protected onRequests: (requests: PairRequest[]) => void;
  protected onError: (error: string) => void;
  private onStartGeneration?: (params: any, device: string) => Promise<any>;
  private onJobStatus?: (jobId: string, device: string) => Promise<any>;

  constructor(trust: DesktopTrust, save: (value: DesktopTrust) => Promise<void>,
    onFile: (file: File, device: string, transfer: string) => Promise<void>, onRequests: (requests: PairRequest[]) => void,
    onError: (error: string) => void, onStartGeneration?: (params: any, device: string) => Promise<any>,
    onJobStatus?: (jobId: string, device: string) => Promise<any>) {
    this.trust = trust; this.save = save; this.onFile = onFile; this.onRequests = onRequests; this.onError = onError;
    this.onStartGeneration = onStartGeneration; this.onJobStatus = onJobStatus;
  }
  static async register(service: string): Promise<DesktopTrust> {
    const data = await api<{ desktopId: string; desktopToken: string }>(service, '/v2/desktops', '', {});
    return { service, ...data, identity: await createIdentity(), devices: {} };
  }
  private path(suffix: string) { return `/v2/desktops/${this.trust.desktopId}${suffix}`; }
  private request<T = any>(suffix: string, body?: unknown, method?: string): Promise<T> {
    return api<T>(this.trust.service, this.path(suffix), this.trust.desktopToken, body, method);
  }
  code(): Promise<{ code: string; expiresAt: number }> { return this.request('/codes', { publicKey: this.trust.identity.publicKey }); }
  async decide(request: PairRequest, approved: boolean): Promise<void> {
    if (this.decisions.has(request.id)) return;
    this.decisions.add(request.id);
    try {
      if (approved) {
        // Pin the locally inspected key before service approval. Never auto-import server trust.
        this.trust.devices[request.id] = { name: request.name, publicKey: request.publicKey };
        await this.save(this.trust);
      }
      await this.request(`/requests/${request.id}/decision`, { approved });
    } catch (error) {
      // An interrupted approval response may already have committed on the service.
      // Keep the pinned key on ambiguous network errors; a retry is idempotent.
      if (approved && error && typeof error === 'object' && 'status' in error && [401, 403, 404, 409].includes(Number(error.status))) {
        delete this.trust.devices[request.id]; await this.save(this.trust);
      }
      throw error;
    } finally { this.decisions.delete(request.id); }
  }
  async revoke(id: string): Promise<void> {
    // Stop trusting locally even if the service is unavailable. Retry remote deletion later.
    delete this.trust.devices[id]; this.transfers.delete(id);
    const existingPeer = this.peerConnections.get(id);
    if (existingPeer) { existingPeer.dc?.close(); existingPeer.pc.close(); this.peerConnections.delete(id); }
    if ((this.trust.service.startsWith('peer:') || this.trust.service.startsWith('direct:'))) { await this.save(this.trust); return; }
    this.trust.revocations = [...new Set([...(this.trust.revocations || []), id])];
    await this.save(this.trust);
    await this.request(`/devices/${id}`, undefined, 'DELETE');
    this.trust.revocations = this.trust.revocations.filter(value => value !== id);
    await this.save(this.trust);
  }
  start(): void { this.stopped = false; void this.poll(); }
  stop(): void {
    this.stopped = true;
    clearTimeout(this.timer);
    this.transfers.clear();
    this.replies.clear(); this.chunkReplyKeys.clear();
    for (const [, peer] of this.peerConnections) { peer.dc?.close(); peer.pc.close(); }
    this.peerConnections.clear();
  }
  protected async command(device: string, value: any, direct = false): Promise<unknown> {
    if (!value || typeof value !== 'object') throw new Error('Invalid transfer message.');
    const at = Date.now();
    if (!Number.isFinite(value.sentAt) || Math.abs(at - value.sentAt) > 120000) throw new Error('Transfer message expired. Check both device clocks and try again.');
    for (const [id, transfer] of this.transfers) if (at - transfer.seen > 180000) this.transfers.delete(id);
    if (String(value.type).startsWith('workspace_')) {
      if (!direct) throw new Error('Workspace requires a direct peer connection.');
      if (!this.workspaceHandler) throw new Error('Workspace control is unavailable in this desktop build.');
      return this.workspaceHandler(device, value);
    }
    if (value.directOnly === true && !direct) throw new Error('A direct peer connection is required.');
    if (value.type === 'ping') return { connected: true };

    // WebRTC DataChannel connection negotiation
    if (this.trust.service.startsWith('direct:') && value.type === 'webrtc-offer') throw new Error('Direct HTTPS mode does not use discovery or ICE servers.');
    if (value.type === 'webrtc-offer' && value.sdp && typeof RTCPeerConnection !== 'undefined') {
      try {
        const old = this.peerConnections.get(device);
        old?.dc?.close(); old?.pc.close();
        const pc = new RTCPeerConnection({ iceServers: DEFAULT_ICE_SERVERS });
        this.peerConnections.set(device, { pc, dc: null });
        pc.ondatachannel = (e) => {
          const dc = e.channel;
          if (this.stopped || !this.trust.devices[device] || this.peerConnections.get(device)?.pc !== pc) { dc.close(); return; }
          this.peerConnections.set(device, { pc, dc });
          let tail = Promise.resolve();
          dc.onmessage = (evt) => {
            tail = tail.then(async () => {
              if (typeof evt.data !== 'string' || evt.data.length > 65536) throw new Error('Invalid channel message size.');
              const { id, payload } = JSON.parse(evt.data);
              const reply = await this.handle(device, id, payload, true);
              if (dc.readyState === 'open') dc.send(JSON.stringify({ id, payload: reply }));
            }).catch(() => { dc.close(); pc.close(); });
          };
        };
        await pc.setRemoteDescription(new RTCSessionDescription(value.sdp));
        const answer = await pc.createAnswer();
        await pc.setLocalDescription(answer);
        await new Promise<void>((resolve) => {
          if (pc.iceGatheringState === 'complete') return resolve();
          const check = () => {
            if (pc.iceGatheringState === 'complete') {
              pc.removeEventListener('icegatheringstatechange', check);
              resolve();
            }
          };
          pc.addEventListener('icegatheringstatechange', check);
          setTimeout(() => { pc.removeEventListener('icegatheringstatechange', check); resolve(); }, 10000);
        });
        return { type: 'webrtc-answer', sdp: pc.localDescription };
      } catch (err) {
        return { error: 'WebRTC answer failed: ' + String(err) };
      }
    }

    // Remote status and 3D generation control
    if (value.type === 'desktop_status') {
      return { connected: true, pendingTransfers: this.transfers.size, activeDevices: Object.keys(this.trust.devices).length };
    }
    if (value.type === 'start_generation') {
      if (this.onStartGeneration) {
        return await this.onStartGeneration(value, device);
      }
      throw new Error('Remote generation is unavailable in this desktop build.');
    }
    if (value.type === 'job_status') {
      if (this.onJobStatus) {
        return await this.onJobStatus(String(value.jobId || ''), device);
      }
      throw new Error('Remote job status is unavailable in this desktop build.');
    }

    if (value.type === 'begin') {
      if (typeof value.transfer !== 'string' || value.transfer.length > 80 || typeof value.name !== 'string' || value.name.length > 255
        || !['image/png', 'image/jpeg', 'image/webp'].includes(value.mime) || !Number.isInteger(value.size) || value.size <= 0 || value.size > MAX_IMAGE
        || typeof value.digest !== 'string' || !/^[A-Za-z0-9+/]{43}=$/.test(value.digest)) throw new Error('Unsupported image or size.');
      const total = [...this.transfers.entries()].filter(([id]) => id !== device).reduce((n, [, transfer]) => n + transfer.size, 0);
      if (total + value.size > MAX_IMAGE) throw new Error('Another phone is transferring. Try again shortly.');
      this.transfers.set(device, { id: value.transfer, name: value.name, mime: value.mime, size: value.size, digest: value.digest,
        data: new Uint8Array(value.size), offset: 0, seen: at });
      return { accepted: true };
    }
    if (value.type === 'cancel_transfer') {
      if (typeof value.transfer !== 'string' || value.transfer.length > 80) throw new Error('Invalid transfer.');
      const active = this.transfers.get(device);
      if (active?.id === value.transfer) this.transfers.delete(device);
      return { cancelled: true, transfer: value.transfer };
    }
    const transfer = this.transfers.get(device);
    if (!transfer || transfer.id !== value.transfer) throw new Error('Transfer expired. Send the photo again.');
    transfer.seen = at;
    if (value.type === 'chunk') {
      if (typeof value.bytes !== 'string' || value.bytes.length > 524288) throw new Error('Image chunk too large.');
      const bytes = fromBase64(value.bytes);
      if (value.offset !== transfer.offset || bytes.length === 0 || transfer.offset + bytes.length > transfer.size) throw new Error('Unexpected image chunk.');
      transfer.data.set(bytes, transfer.offset); transfer.offset += bytes.length;
      return { offset: transfer.offset };
    }
    if (value.type !== 'finish' || transfer.offset !== transfer.size) throw new Error('Incomplete image.');
    try {
      if (toBase64(new Uint8Array(await crypto.subtle.digest('SHA-256', transfer.data))) !== transfer.digest) throw new Error('Image checksum mismatch.');
      const fingerprint = toBase64(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${device}:${transfer.id}`))));
      const recent = this.trust.recentTransfers ||= {};
      for (const [key, expiry] of Object.entries(recent)) if (expiry < at) delete recent[key];
      if (recent[fingerprint]) throw new Error('This transfer was already submitted. Check desktop intake before sending again.');
      if (Object.keys(recent).length >= 256) throw new Error('Transfer limit reached. Try again in a few minutes.');
      // Durable replay guard precedes intake. A crash in between requires a fresh transfer;
      // it must never silently duplicate a previously imported photo after restart.
      recent[fingerprint] = at + 300000;
      await this.save(this.trust);
      const name = Array.from(transfer.name, character => character === '/' || character === '\\' || character.charCodeAt(0) < 32 || character.charCodeAt(0) === 127 ? '_' : character).join('');
      await this.onFile(new File([transfer.data], name, { type: transfer.mime }), device, transfer.id);
      return { stored: true, transfer: transfer.id };
    } finally { this.transfers.delete(device); }
  }
  protected async handle(device: string, id: string, payload: string, direct = false): Promise<string> {
    if (typeof id !== 'string' || !/^[a-zA-Z0-9-]{1,80}$/.test(id) || typeof payload !== 'string') throw new Error('Invalid encrypted message.');
    const peer = this.trust.devices[device];
    if (!peer || this.stopped) throw new Error('Phone is no longer trusted.');
    // Authenticate even cached requests. Share the same replay cache across both transports.
    const command = await decrypt(this.trust.identity, peer.publicKey, device, id, 'request', payload);
    if (this.trust.devices[device]?.publicKey !== peer.publicKey || this.stopped) throw new Error('Phone is no longer trusted.');
    const cacheable = !['workspace_get', 'workspace_asset', 'workspace_download'].includes(command.type);
    const key = `${device}:${id}`;
    for (const [replyId, reply] of this.replies) if (reply.expires < Date.now()) this.replies.delete(replyId);
    if (cacheable && this.replies.size >= 1024 && !this.replies.has(key)) throw new Error('Desktop command window is full. Wait a moment and retry.');
    const cached = cacheable ? this.replies.get(key) : undefined;
    if (cached && cached.expires > Date.now()) return cached.payload;
    const pending = this.handling.get(key);
    if (pending) return pending;
    const task = (async () => {
      let result;
      try { result = await this.command(device, command, direct); }
      catch (error) { result = { error: error instanceof Error ? error.message : 'Command failed.' }; }
      const reply = await encrypt(this.trust.identity, peer.publicKey, device, id, 'response', result);
      if (cacheable) {
        this.replies.set(key, { payload: reply, expires: Date.now() + 180000 });
        if (command.type === 'chunk') {
          // The sender waits for each chunk ACK. Keep a bounded retry tail, not
          // thousands of chunk replies that would exhaust the command window.
          const keys = this.chunkReplyKeys.get(device) || []; keys.push(key);
          while (keys.length > 32) this.replies.delete(keys.shift()!);
          this.chunkReplyKeys.set(device, keys);
        }
      }
      return reply;
    })();
    this.handling.set(key, task);
    try { return await task; } finally { this.handling.delete(key); }
  }
  private async poll(): Promise<void> {
    if (this.stopped || this.running) return;
    this.running = true;
    try {
      for (const id of [...(this.trust.revocations || [])]) {
        await this.request(`/devices/${id}`, undefined, 'DELETE');
        this.trust.revocations = this.trust.revocations?.filter(value => value !== id);
        await this.save(this.trust);
      }
      const pending = await this.request<Array<Omit<PairRequest, 'number'>>>('/requests');
      const requests = await Promise.all(pending.map(async item => ({ ...item, number: await safetyNumber(this.trust.identity, item.publicKey, item.id) })));
      if (this.stopped) return;
      this.onRequests(requests);
      const messages = await this.request<Array<{ id: string; device: string; payload: string }>>('/messages');
      for (const message of messages) {
        if (this.stopped) return;
        if (!this.trust.devices[message.device]) continue;
        const payload = await this.handle(message.device, message.id, message.payload);
        await this.request(`/messages/${message.id}`, { payload });
      }
      for (const [id, reply] of this.replies) if (reply.expires < Date.now()) this.replies.delete(id);
      this.onError('');
    } catch (error) { if (!this.stopped) this.onError(error instanceof Error ? error.message : 'Pairing service unavailable.'); }
    finally { this.running = false; if (!this.stopped) this.timer = setTimeout(() => void this.poll(), 1500); }
  }
}
