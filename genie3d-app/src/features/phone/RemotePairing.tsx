import { companionWorkspace } from './workspaceDesktop';
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { createPortal } from 'react-dom';
import { listen } from '@tauri-apps/api/event';
import { DirectDesktop } from './directDesktop';
import type { DirectConnectionState } from './directDesktop';
import { DIRECT_PREFIX, formatDirectInvitation } from './directProtocol';
import { PeerDesktop } from './peerDesktop';
import { PEER_SERVICE } from './peerDiscovery';
import { RemoteGeneration } from './remoteGeneration';
import { RemoteDesktop } from './remoteDesktop';
import type { DesktopTrust, PairRequest } from './remoteDesktop';
import { toBase64 } from './remoteClient';
import { companion, remotePairingConfigured } from './remoteConfig';

interface Runtime {
  engine: RemoteDesktop | null;
  tlsPin: string;
  state: DirectConnectionState;
  requests: PairRequest[];
  devices: DesktopTrust['devices'];
  error: string;
  ready: boolean;
  setError: (value: string) => void;
  retry: () => void;
}
const RuntimeContext = createContext<Runtime>({
  engine: null,
  tlsPin: '',
  state: 'off',
  requests: [],
  devices: {},
  error: '',
  ready: false,
  setError: () => {},
  retry: () => {},
});

const STATE_LABELS: Record<DirectConnectionState, string> = {
  off: 'Off',
  checking: 'Checking connection…',
  ready_to_pair: 'Ready to pair',
  awaiting_approval: 'Confirm matching number below',
  connecting: 'Connecting…',
  connected: 'Phone verified · Desktop reachable',
  retrying: 'Retrying connection…',
  unavailable: 'Unavailable',
};

export function useRemotePairingStatus() {
  const { state, devices, requests } = useContext(RuntimeContext);
  return {
    state,
    hasPairedDevices: Object.keys(devices).length > 0,
    hasPendingRequests: requests.length > 0,
  };
}

export function RemotePairingProvider({ children }: { children: ReactNode }) {
  const [engine, setEngine] = useState<RemoteDesktop | null>(null);
  const [tlsPin, setTlsPin] = useState('');
  const [state, setState] = useState<DirectConnectionState>('off');
  const saveTail = useRef<Promise<void>>(Promise.resolve());
  const lifecycle = useRef<Promise<void>>(Promise.resolve());
  const [requests, setRequests] = useState<PairRequest[]>([]);
  const [devices, setDevices] = useState<DesktopTrust['devices']>({});
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => {
    setEngine(null);
    setTlsPin('');
    setError('');
    setState('retrying');
    setAttempt(value => value + 1);
  }, []);
  useEffect(() => {
    if (!remotePairingConfigured || !isTauri()) {
      setState('off');
      return;
    }
    let disposed = false;
    let runningPeer: PeerDesktop | null = null;
    let runningDirect: DirectDesktop | null = null;
    let unlisten: (() => void) | undefined;
    let listenerStarted = false;
    const generation = new RemoteGeneration();
    setState(attempt > 0 ? 'retrying' : 'checking');

    const savePeer = async (value: DesktopTrust) => {
      const serialized = JSON.stringify(value);
      const next = saveTail.current.catch(() => {}).then(() => invoke<void>('genie_link_remote_save', { value: serialized, peer: true }));
      saveTail.current = next;
      await next;
      if (!disposed) setDevices({ ...value.devices });
    };

    lifecycle.current = lifecycle.current.catch(() => {}).then(async () => {
      if (disposed) return;
      if (attempt > 0) setState('checking');
      try {
        const pwa = new URL(companion);
        if (pwa.protocol !== 'https:' && !['localhost', '127.0.0.1'].includes(pwa.hostname)) throw new Error('Companion URL must use HTTPS.');

        const onReceiveFile = async (file: File, device: string, transfer: string) => {
          if (disposed) throw new Error('Desktop is closing. Send the photo again.');
          await invoke('genie_link_remote_receive', { name: file.name, mime: file.type, dataBase64: toBase64(new Uint8Array(await file.arrayBuffer())) });
          generation.remember(device, transfer, file);
          companionWorkspace.receive(device, transfer, file);
        };

        // Start the established peer engine; direct reachability depends on the network.
        const savedPeer = await invoke<string | null>('genie_link_remote_load', { peer: true });
        let peerTrust: DesktopTrust;
        try {
          const parsed = savedPeer ? JSON.parse(savedPeer) : null;
          peerTrust = parsed && parsed.service === PEER_SERVICE && parsed.identity?.privateKey && parsed.desktopId && parsed.devices
            ? parsed
            : await PeerDesktop.register();
        } catch {
          peerTrust = await PeerDesktop.register();
        }
        if (disposed) return;
        await savePeer(peerTrust);
        if (disposed) return;

        const peerEngine = new PeerDesktop(
          peerTrust,
          savePeer,
          onReceiveFile,
          items => { if (!disposed) setRequests(items); },
          message => { if (!disposed && message) setError(message); },
          (value, device) => generation.start(device, value),
          async (id, device) => generation.status(device, id),
          nextState => { if (!disposed) setState(nextState); },
        );
        peerEngine.setWorkspaceHandler((device, command) => companionWorkspace.dispatch(device, command));
        runningPeer = peerEngine;
        peerEngine.start();
        setEngine(peerEngine);
        setError('');

        // Best-effort optional DirectDesktop listener when UPnP or companion-direct.json is present
        void (async () => {
          try {
            unlisten = await listen<{ id: string; body: unknown }>('genie-direct:request', event => {
              void (async () => {
                let reply: unknown;
                try {
                  if (!runningDirect || disposed) throw new Error('Desktop connection is starting or closed. Retry shortly.');
                  reply = await runningDirect.dispatch(event.payload.body);
                } catch (cause) { reply = { error: cause instanceof Error ? cause.message : 'Companion request failed.' }; }
                await invoke('companion_direct_reply', { id: event.payload.id, body: reply });
              })().catch(() => {});
            });
            if (disposed) { unlisten(); return; }
            const started = await invoke<string | { address: string; tlsPin?: string }>('companion_direct_start');
            const address = typeof started === 'string' ? started : started.address;
            const pin = typeof started === 'string' ? '' : (started.tlsPin || '');
            listenerStarted = true;
            if (disposed) return;
            const savedDirect = await invoke<string | null>('genie_link_remote_load', { direct: true });
            const directTrust: DesktopTrust = savedDirect ? JSON.parse(savedDirect) : await DirectDesktop.register(address);
            directTrust.service = DIRECT_PREFIX + address;
            const saveDirect = async (value: DesktopTrust) => {
              const serialized = JSON.stringify(value);
              await invoke<void>('genie_link_remote_save', { value: serialized, direct: true });
            };
            await saveDirect(directTrust);
            if (disposed) return;
            runningDirect = new DirectDesktop(
              directTrust,
              saveDirect,
              onReceiveFile,
              items => { if (!disposed && items.length) setRequests(items); },
              () => {},
              (value, device) => generation.start(device, value),
              async (id, device) => generation.status(device, id),
            );
            runningDirect.setWorkspaceHandler((device, command) => companionWorkspace.dispatch(device, command));
            setTlsPin(pin);
            runningDirect.start();
          } catch {
            // Normal on routers without UPnP; PeerDesktop remains active and ready to pair.
            unlisten?.();
            unlisten = undefined;
          }
        })();
      } catch (cause) {
        if (listenerStarted) { await invoke('companion_direct_stop'); listenerStarted = false; }
        unlisten?.();
        if (!disposed) {
          setState('unavailable');
          setError(String(cause));
        }
      }
    });
    return () => {
      disposed = true; runningPeer?.stop(); runningDirect?.stop(); generation.stop(); unlisten?.();
      lifecycle.current = lifecycle.current.catch(() => {}).then(async () => { unlisten?.(); if (listenerStarted) { await invoke('companion_direct_stop'); listenerStarted = false; } });
    };
  }, [attempt]);
  return <RuntimeContext.Provider value={{ engine, tlsPin, state, requests, devices, error, ready: Boolean(engine), setError, retry }}>{children}</RuntimeContext.Provider>;
}

export function RemotePairing({ visible, target }: { visible: boolean; target: HTMLElement | null }) {
  const { engine, tlsPin, state, requests, devices, error, ready, setError, retry } = useContext(RuntimeContext);
  const [code, setCode] = useState<{ code: string; expiresAt: number; url: string; svg: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const initialized = useRef(false);
  const refresh = useCallback(async () => {
    if (!engine) return;
    setBusy(true); setError(''); setCode(null);
    try {
      const next = await engine.code();
      let invitationUrl: string;
      if (engine.trust.service.startsWith(DIRECT_PREFIX)) {
        invitationUrl = formatDirectInvitation(companion, {
          address: engine.trust.service.slice(DIRECT_PREFIX.length),
          code: next.code,
          publicKey: engine.trust.identity.publicKey,
          ...(tlsPin ? { tlsPin } : {}),
        });
      } else {
        const url = new URL(companion);
        url.hash = new URLSearchParams({ code: next.code }).toString();
        invitationUrl = url.toString();
      }
      const svg = await invoke<string>('genie_link_remote_qr', { url: invitationUrl });
      setCode({ ...next, url: invitationUrl, svg });
    } catch (cause) { setError(String(cause)); }
    finally { setBusy(false); }
  }, [engine, tlsPin, setError]);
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
    <div role="status" aria-label="Connection state" data-state={state} style={{ fontSize: 12, fontWeight: 600, color: state === 'connected' ? '#63d7ae' : state === 'unavailable' ? '#ff9b91' : 'var(--text-secondary)', marginBottom: 6 }}>
      {state === 'ready_to_pair' && Object.keys(devices).length ? 'Pairing remembered · Waiting for phone' : STATE_LABELS[state]}
    </div>
    <p style={{ color: 'var(--text-muted)', fontSize: 13, margin: '0 0 12px' }}>
      Point your phone or iPad camera at this QR code, or enter the 8-letter code below in the Companion app. Works on Wi-Fi and away from home while Genie3D is open.
    </p>
    {requests.map(item => <div key={item.id} style={{ marginTop: 8, marginBottom: 16, padding: 16, border: '2px solid rgba(99, 215, 174, .55)', background: 'rgba(54, 180, 137, .12)', borderRadius: 16 }}>
      <strong style={{ fontSize: 16, display: 'block', marginBottom: 4 }}>{item.name} wants to connect</strong>
      <p style={{ margin: '4px 0 8px', fontSize: 13, color: 'var(--text-secondary)' }}>Confirm this 6-digit number matches your phone screen:</p>
      <div style={{ fontSize: 34, fontWeight: 800, letterSpacing: '.16em', color: '#fff', userSelect: 'text' }}>{item.number}</div>
      <div style={{ display: 'flex', justifyContent: 'center', gap: 12, marginTop: 14 }}>
        <button className="btn btn-ghost" disabled={busy} onClick={() => void decide(item, false)}>Decline</button>
        <button className="btn btn-primary" disabled={busy} onClick={() => void decide(item, true)}>Numbers match · Pair</button>
      </div>
    </div>)}
    {code && seconds > 0 && !requests.length && <>
      <img width={240} height={240} alt="Companion 2.0 pairing QR code" src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(code.svg)}`} style={{ display: 'block', margin: '0 auto' }} />
      <div aria-label="Pairing code" style={{ textAlign: 'center', fontSize: 'clamp(28px, 6vw, 40px)', fontWeight: 800, letterSpacing: '.12em', lineHeight: 1.3, margin: '8px 0', color: '#fff', fontVariantNumeric: 'tabular-nums', userSelect: 'text', textTransform: 'uppercase' }}>{code.code}</div>
      <p style={{ color: 'var(--text-muted)', fontSize: 12 }}>Expires in {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</p>
    </>}
    {code && seconds === 0 && <p role="status">Code expired. Tap "New pairing code" below.</p>}
    {!remotePairingConfigured && <p role="status">Peer pairing is unavailable in this build.</p>}
    {remotePairingConfigured && <button className="btn btn-ghost" type="button" disabled={busy || !ready} onClick={() => void refresh()}>{busy ? 'Opening connection…' : 'New pairing code'}</button>}
    {remotePairingConfigured && !ready && error && <button className="btn btn-ghost" type="button" onClick={retry}>Retry connection</button>}
    {Object.entries(devices).map(([id, device]) => <div key={id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 12, padding: '8px 12px', borderRadius: 10, background: 'rgba(255,255,255,.04)', gap: 8 }}>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
        {device.name}
        <span style={{ fontSize: 10, padding: '2px 7px', borderRadius: 8, background: 'rgba(54, 180, 137, 0.15)', color: '#63d7ae', border: '1px solid rgba(54, 180, 137, 0.3)', fontWeight: 600 }}>Pairing remembered</span>
      </span>
      <button className="btn btn-ghost" disabled={busy} onClick={() => { setBusy(true); void engine?.revoke(id).catch(cause => setError(String(cause))).finally(() => setBusy(false)); }}>Forget</button>
    </div>)}
    {error && <p role="alert" style={{ color: '#ff9b91', fontSize: 12 }}>{error}</p>}
  </section>, target);
}
