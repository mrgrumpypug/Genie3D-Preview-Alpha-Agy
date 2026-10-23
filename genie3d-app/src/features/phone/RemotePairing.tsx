import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { createPortal } from 'react-dom';
import { listen } from '@tauri-apps/api/event';
import { DirectDesktop } from './directDesktop';
import { DIRECT_PREFIX } from './directProtocol';
import { RemoteGeneration } from './remoteGeneration';
import { RemoteDesktop } from './remoteDesktop';
import type { DesktopTrust, PairRequest } from './remoteDesktop';
import { toBase64 } from './remoteClient';
import { companion, remotePairingConfigured } from './remoteConfig';

interface Runtime { engine: RemoteDesktop | null; requests: PairRequest[]; devices: DesktopTrust['devices']; error: string; ready: boolean; setError: (value: string) => void; retry: () => void }
const RuntimeContext = createContext<Runtime>({ engine: null, requests: [], devices: {}, error: '', ready: false, setError: () => {}, retry: () => {} });

export function RemotePairingProvider({ children }: { children: ReactNode }) {
  const [engine, setEngine] = useState<RemoteDesktop | null>(null);
  const saveTail = useRef<Promise<void>>(Promise.resolve());
  const lifecycle = useRef<Promise<void>>(Promise.resolve());
  const [requests, setRequests] = useState<PairRequest[]>([]);
  const [devices, setDevices] = useState<DesktopTrust['devices']>({});
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => { setEngine(null); setError(''); setAttempt(value => value + 1); }, []);
  useEffect(() => {
    if (!remotePairingConfigured || !isTauri()) return;
    let disposed = false;
    let runningEngine: DirectDesktop | null = null;
    let unlisten: (() => void) | undefined;
    let listenerStarted = false;
    const generation = new RemoteGeneration();
    const save = async (value: DesktopTrust) => {
      const serialized = JSON.stringify(value);
      const next = saveTail.current.catch(() => {}).then(() => invoke<void>('genie_link_remote_save', { value: serialized, direct: true }));
      saveTail.current = next;
      await next;
      if (!disposed) setDevices({ ...value.devices });
    };
    lifecycle.current = lifecycle.current.catch(() => {}).then(async () => {
      if (disposed) return;
      try {
        unlisten = await listen<{ id: string; body: unknown }>('genie-direct:request', event => {
          void (async () => {
            let reply: unknown;
            try {
              if (!runningEngine || disposed) throw new Error('Desktop connection is starting or closed. Retry shortly.');
              reply = await runningEngine.dispatch(event.payload.body);
            } catch (cause) { reply = { error: cause instanceof Error ? cause.message : 'Companion request failed.' }; }
            await invoke('companion_direct_reply', { id: event.payload.id, body: reply });
          })().catch(() => {});
        });
        if (disposed) { unlisten(); return; }
        const address = await invoke<string>('companion_direct_start');
        listenerStarted = true;
        if (disposed) return;
        const base = DIRECT_PREFIX + address;
        const pwa = new URL(companion);
        if (pwa.protocol !== 'https:' && !['localhost', '127.0.0.1'].includes(pwa.hostname)) throw new Error('Companion URL must use HTTPS.');
        const saved = await invoke<string | null>('genie_link_remote_load', { direct: true });
        const trust: DesktopTrust = saved ? JSON.parse(saved) : await DirectDesktop.register(address);
        if (!trust.service?.startsWith(DIRECT_PREFIX)) throw new Error('Invalid direct pairing record.');
        // Direct trust is pinned to keys; changing the local reachable address does not change identity.
        trust.service = base;
        if (!trust.identity?.privateKey || !trust.desktopId || !trust.devices) throw new Error('Saved remote pairing is invalid.');
        if (disposed) return;
        await save(trust);
        if (disposed) return;
        const next = new DirectDesktop(trust, save, async (file, device, transfer) => {
          if (disposed) throw new Error('Desktop is closing. Send the photo again.');
          await invoke('genie_link_remote_receive', { name: file.name, mime: file.type, dataBase64: toBase64(new Uint8Array(await file.arrayBuffer())) });
          generation.remember(device, transfer, file);
        }, items => { if (!disposed) setRequests(items); }, message => { if (!disposed) setError(message); }, (value, device) => generation.start(device, value), async (id, device) => generation.status(device, id));
        runningEngine = next; next.start(); setEngine(next);
      } catch (cause) {
        if (listenerStarted) { await invoke('companion_direct_stop'); listenerStarted = false; }
        unlisten?.();
        if (!disposed) setError(String(cause));
      }
    });
    return () => {
      disposed = true; runningEngine?.stop(); generation.stop(); unlisten?.();
      lifecycle.current = lifecycle.current.catch(() => {}).then(async () => { unlisten?.(); if (listenerStarted) { await invoke('companion_direct_stop'); listenerStarted = false; } });
    };
  }, [attempt]);
  return <RuntimeContext.Provider value={{ engine, requests, devices, error, ready: Boolean(engine), setError, retry }}>{children}</RuntimeContext.Provider>;
}

export function RemotePairing({ visible, target }: { visible: boolean; target: HTMLElement | null }) {
  const { engine, requests, devices, error, ready, setError, retry } = useContext(RuntimeContext);
  const [code, setCode] = useState<{ code: string; expiresAt: number; url: string; svg: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const initialized = useRef(false);
  const refresh = useCallback(async () => {
    if (!engine) return;
    setBusy(true); setError(''); setCode(null);
    try {
      const next = await engine.code();
      const url = new URL(companion); url.hash = new URLSearchParams({ address: engine.trust.service.slice(DIRECT_PREFIX.length), code: next.code, key: engine.trust.identity.publicKey }).toString();
      const svg = await invoke<string>('genie_link_remote_qr', { url: url.toString() });
      setCode({ ...next, url: url.toString(), svg });
    } catch (cause) { setError(String(cause)); }
    finally { setBusy(false); }
  }, [engine, setError]);
  useEffect(() => { initialized.current = false; }, [engine]);
  useEffect(() => {
    if (visible && ready && !initialized.current && !requests.length) {
      initialized.current = true;
      void refresh();
    }
  }, [visible, ready, refresh, requests.length]);
  useEffect(() => { const timer = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(timer); }, []);
  async function decide(item: PairRequest, approved: boolean) {
    setBusy(true);
    try { await engine?.decide(item, approved); if (approved) setCode(null); }
    catch (cause) { setError(String(cause)); }
    finally { setBusy(false); }
  }
  const seconds = code ? Math.max(0, Math.ceil((code.expiresAt - now) / 1000)) : 0;
  if (!target) return null;
  return createPortal(<section hidden={!visible} aria-label="Companion 2.0 pairing" style={{ textAlign: 'center', paddingTop: 12 }}>
    <p style={{ color: 'var(--text-muted)', fontSize: 13 }}>Scan in Companion 2.0 to connect directly to this computer. Manual pairing needs the computer address and code.</p>
    {code && seconds > 0 && <>
      <img width={240} height={240} alt="Companion 2.0 pairing QR code" src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(code.svg)}`} style={{ display: 'block', margin: '0 auto' }} />
      <div aria-label="Pairing code" style={{ textAlign: 'center', fontSize: 'clamp(28px, 6vw, 40px)', fontWeight: 800, letterSpacing: '.12em', lineHeight: 1.3, margin: '8px 0', color: '#fff', fontVariantNumeric: 'tabular-nums', userSelect: 'text', textTransform: 'uppercase' }}>{code.code}</div>
      <p style={{ color: 'var(--text-muted)', fontSize: 12, overflowWrap: 'anywhere', userSelect: 'text' }}>{engine?.trust.service.slice(DIRECT_PREFIX.length)}</p>
      <p style={{ color: 'var(--text-muted)', fontSize: 12 }}>Expires in {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</p>
    </>}
    {code && seconds === 0 && <p role="status">Code expired. Generate a new code to pair.</p>}
    {!remotePairingConfigured && <p role="status">Peer pairing is unavailable in this build.</p>}
    {remotePairingConfigured && <button className="btn btn-ghost" type="button" disabled={busy || !ready} onClick={() => void refresh()}>{busy ? 'Preparing…' : 'New pairing code'}</button>}
    {remotePairingConfigured && !ready && error && <button className="btn btn-ghost" type="button" onClick={retry}>Retry connection</button>}
    {requests.map(item => <div key={item.id} style={{ marginTop: 16, padding: 14, border: '1px solid rgba(255,255,255,.2)', borderRadius: 14 }}>
      <strong>{item.name} wants to pair</strong>
      <p>Check that this number matches your phone:</p>
      <div style={{ fontSize: 28, fontWeight: 800, letterSpacing: '.15em', userSelect: 'text' }}>{item.number}</div>
      <div style={{ display: 'flex', justifyContent: 'center', gap: 12, marginTop: 12 }}>
        <button className="btn btn-ghost" disabled={busy} onClick={() => void decide(item, false)}>Decline</button>
        <button className="btn btn-primary" disabled={busy} onClick={() => void decide(item, true)}>Numbers match · Pair</button>
      </div>
    </div>)}
    {Object.entries(devices).map(([id, device]) => <div key={id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 12, gap: 8 }}>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
        {device.name}
        <span style={{ fontSize: 10, padding: '2px 7px', borderRadius: 8, background: 'rgba(54, 180, 137, 0.15)', color: '#63d7ae', border: '1px solid rgba(54, 180, 137, 0.3)', fontWeight: 600 }}>Paired</span>
      </span>
      <button className="btn btn-ghost" disabled={busy} onClick={() => { setBusy(true); void engine?.revoke(id).catch(cause => setError(String(cause))).finally(() => setBusy(false)); }}>Forget</button>
    </div>)}
    {error && <p role="alert" style={{ color: '#ff9b91', fontSize: 12 }}>{error}</p>}
  </section>, target);
}
