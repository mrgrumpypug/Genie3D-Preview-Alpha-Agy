import { RemoteDesktop } from './remoteDesktop.ts';
import type { DesktopTrust, PairRequest } from './remoteDesktop.ts';
import { createIdentity, safetyNumber, sharedSecret } from './remoteClient.ts';
import { DiscoveryRoom, PEER_SERVICE, codeSecret, createPeerCode } from './peerDiscovery.ts';

// The desktop is the application server. Discovery carries no image/command traffic.
export class PeerDesktop extends RemoteDesktop {
  private pairing: DiscoveryRoom | null = null;
  private expires = 0;
  private expiryTimer: ReturnType<typeof setTimeout> | undefined;
  private pending = new Map<string, PairRequest>();
  private consumed = '';
  private rooms = new Map<string, DiscoveryRoom>();
  private opening = new Set<string>();
  private retryTimer: ReturnType<typeof setTimeout> | undefined;
  private generation = 0;
  static async register(): Promise<DesktopTrust> {
    return { service: PEER_SERVICE, desktopId: crypto.randomUUID(), desktopToken: '', identity: await createIdentity(), devices: {} };
  }
  override start(): void {
    this.stopped = false;
    const connect = () => {
      if (this.stopped) return;
      for (const id of Object.keys(this.trust.devices)) void this.listen(id);
      this.retryTimer = setTimeout(connect, 10000);
    };
    connect();
  }
  override stop(): void {
    this.generation++; clearTimeout(this.expiryTimer); clearTimeout(this.retryTimer);
    this.pairing?.close(); this.pairing = null;
    for (const room of this.rooms.values()) room.close(); this.rooms.clear(); this.pending.clear();
    super.stop();
  }
  override async code(): Promise<{ code: string; expiresAt: number }> {
    this.pairing?.close(); this.pending.clear(); this.onRequests([]); this.consumed = '';
    clearTimeout(this.expiryTimer);
    const generation = ++this.generation;
    const code = createPeerCode(); this.expires = Date.now() + 300000;
    const room = await DiscoveryRoom.open(await codeSecret(code), 'pairing', message => {
      if (message.type !== 'hello' || this.stopped || this.expires < Date.now() || generation !== this.generation) return;
      if (typeof message.publicKey !== 'string' || message.publicKey.length !== 88 || typeof message.name !== 'string') return;
      void (async () => {
        if (this.consumed) {
          if (this.consumed === message.id && this.trust.devices[message.id]?.publicKey === message.publicKey) {
            await this.pairing?.send({ type: 'challenge', id: message.id, publicKey: this.trust.identity.publicKey });
            await this.pairing?.send({ type: 'decision', id: message.id, approved: true, publicKey: this.trust.identity.publicKey });
          }
          return;
        }
        const existing = this.pending.get(message.id);
        if (existing && existing.publicKey !== message.publicKey) return;
        if (!existing) {
          if (this.pending.size >= 4 || Object.keys(this.trust.devices).length >= 8) return;
          const number = await safetyNumber(this.trust.identity, message.publicKey as string, message.id);
          if (this.stopped || generation !== this.generation || this.consumed) return;
          this.pending.set(message.id, { id: message.id, name: String(message.name).slice(0, 64), publicKey: message.publicKey as string, number, expiresAt: this.expires });
          this.onRequests([...this.pending.values()]);
        }
        await this.pairing?.send({ type: 'challenge', id: message.id, publicKey: this.trust.identity.publicKey });
      })().catch(() => {});
    });
    if (this.stopped || generation !== this.generation) { room.close(); throw new Error('Pairing was replaced. Generate a fresh code.'); }
    this.pairing = room; this.onError('');
    this.expiryTimer = setTimeout(() => { room.close(); this.pending.clear(); this.onRequests([]); }, 300000);
    return { code, expiresAt: this.expires };
  }
  override async decide(request: PairRequest, approved: boolean): Promise<void> {
    const pending = this.pending.get(request.id);
    if (!pending || pending.publicKey !== request.publicKey || this.expires < Date.now() || this.consumed) throw new Error('Pairing request expired.');
    if (approved) {
      this.consumed = request.id;
      this.trust.devices[request.id] = { name: pending.name, publicKey: pending.publicKey };
      try { await this.save(this.trust); }
      catch (error) { delete this.trust.devices[request.id]; this.consumed = ''; throw error; }
      await this.listen(request.id);
    }
    await this.pairing?.send({ type: 'decision', id: request.id, approved, publicKey: this.trust.identity.publicKey });
    this.pending.delete(request.id);
    if (approved) this.pending.clear();
    this.onRequests([...this.pending.values()]);
  }
  override async revoke(id: string): Promise<void> {
    this.rooms.get(id)?.close(); this.rooms.delete(id);
    await super.revoke(id);
  }
  private async listen(device: string): Promise<void> {
    if (this.rooms.has(device) || this.opening.has(device) || this.stopped) return;
    const peer = this.trust.devices[device]; if (!peer) return;
    this.opening.add(device);
    const replies = new Map<string, Promise<unknown>>();
    try {
      const room = await DiscoveryRoom.open(new Uint8Array(await sharedSecret(this.trust.identity, peer.publicKey)), `device:${device}`, message => {
        if (message.type !== 'offer' || !message.sdp || this.trust.devices[device]?.publicKey !== peer.publicKey || this.stopped) return;
        if (!replies.has(message.id)) {
          if (replies.size >= 16) replies.delete(replies.keys().next().value!);
          replies.set(message.id, this.command(device, { type: 'webrtc-offer', sdp: message.sdp, sentAt: Date.now() }));
        }
        void replies.get(message.id)!.then((answer: any) => {
          if (answer?.sdp && this.trust.devices[device]?.publicKey === peer.publicKey) return this.rooms.get(device)?.send({ type: 'answer', id: message.id, sdp: answer.sdp });
        }).catch(() => {});
      });
      if (this.stopped || this.trust.devices[device]?.publicKey !== peer.publicKey) room.close();
      else { this.rooms.set(device, room); this.onError(''); }
    } catch (error) { if (!this.stopped) this.onError(error instanceof Error ? error.message : 'Peer discovery unavailable.'); }
    finally { this.opening.delete(device); }
  }
}
