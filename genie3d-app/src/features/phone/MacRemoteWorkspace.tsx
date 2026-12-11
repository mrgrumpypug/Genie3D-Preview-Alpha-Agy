import { useEffect, useRef, useState } from 'react';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { closePeerSession, MAX_IMAGE, requestPeerPairing, uploadRemote, type RemoteDevice } from './remoteClient';
import { PEER_SERVICE } from './peerDiscovery';
import { downloadRemoteGlb, remoteWorkspace } from './remoteWorkspaceFiles';
import type { WorkspaceCommand, WorkspaceSnapshot } from './workspaceProtocol';
import '../../components/setupWizard.css';
import './macRemoteWorkspace.css';

const PAIRING_KEY = 'genie3d.mac.workspace.peer.v1';
type PendingPhoto = { id: string; file: File };
const errorMessage = (reason: unknown) => reason instanceof Error ? reason.message : String(reason);

function rememberedDevice(): RemoteDevice | null {
  try {
    const peer = JSON.parse(localStorage.getItem(PAIRING_KEY) ?? 'null') as RemoteDevice | null;
    return peer?.service === PEER_SERVICE && peer.identity?.privateKey && peer.desktopPublicKey && peer.deviceId ? peer : null;
  } catch {
    return null;
  }
}

export default function MacRemoteWorkspace() {
  const [device, setDevice] = useState(rememberedDevice);
  const [code, setCode] = useState('');
  const [safety, setSafety] = useState('');
  const [snapshot, setSnapshot] = useState<WorkspaceSnapshot | null>(null);
  const [pending, setPending] = useState<PendingPhoto[]>([]);
  const [operation, setOperation] = useState('');
  const [progress, setProgress] = useState<number | null>(null);
  const [error, setError] = useState('');
  const [online, setOnline] = useState(false);
  const active = useRef<AbortController | null>(null);
  const picker = useRef<HTMLInputElement>(null);

  useEffect(() => () => active.current?.abort(), []);

  useEffect(() => {
    if (!device || operation) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const refresh = async () => {
      try {
        const next = await remoteWorkspace(device, { type: 'workspace_get' }, controller.signal);
        if (!controller.signal.aborted) {
          setSnapshot(next);
          setOnline(true);
        }
      } catch {
        if (!controller.signal.aborted) setOnline(false);
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(refresh, 4000);
      }
    };
    void refresh();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [device, operation]);

  async function run(label: string, work: (signal: AbortSignal) => Promise<void>) {
    if (active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setOperation(label);
    setProgress(null);
    setError('');
    try {
      await work(controller.signal);
    } catch (reason) {
      if (!controller.signal.aborted) setError(errorMessage(reason));
    } finally {
      active.current = null;
      setOperation('');
      setProgress(null);
    }
  }

  function pair(event: React.FormEvent) {
    event.preventDefault();
    setSafety('');
    void run('Waiting for approval on Windows', async signal => {
      if (!window.crypto?.subtle) throw new Error('This webview cannot establish the encrypted connection.');
      const peer = await requestPeerPairing(code, 'Genie 3D on Mac', setSafety, signal);
      localStorage.setItem(PAIRING_KEY, JSON.stringify(peer));
      setDevice(peer);
      setSafety('');
    });
  }

  function forget() {
    if (device) closePeerSession(device.deviceId);
    localStorage.removeItem(PAIRING_KEY);
    setDevice(null);
    setSnapshot(null);
    setPending([]);
    setCode('');
    setError('');
    setOnline(false);
  }

  function addFiles(files: FileList | null) {
    const items = Array.from(files ?? []);
    const usable = items.filter(file => /image\/(jpeg|png|webp)/.test(file.type) && file.size > 0 && file.size <= MAX_IMAGE);
    setError(usable.length < items.length ? 'Use JPEG, PNG, or WebP photos up to 32 MB each.' : '');
    setPending(previous => [...previous, ...usable.map(file => ({ id: crypto.randomUUID(), file }))]);
  }

  function send() {
    if (!device) return;
    void run('Sending photos', async signal => {
      for (const { id, file } of pending) {
        setProgress(0);
        await uploadRemote(device, file, setProgress, { transferId: id, signal, uploadMode: 'original' });
        setPending(previous => previous.filter(photo => photo.id !== id));
      }
      setSnapshot(await remoteWorkspace(device, { type: 'workspace_get' }, signal));
    });
  }

  function act(label: string, command: WorkspaceCommand) {
    if (!device) return;
    void run(label, async signal => setSnapshot(await remoteWorkspace(device, command, signal)));
  }

  function save() {
    if (!device) return;
    void run('Downloading GLB', async signal => {
      const result = await remoteWorkspace(device, { type: 'workspace_action', action: 'prepare_download' }, signal);
      if (!result.download) throw new Error('The host has no GLB available.');
      const file = await downloadRemoteGlb(device, result.download, signal, setProgress);
      const name = result.download.name.split(/[\\/]/).at(-1)?.replace(/[^a-zA-Z0-9._-]/g, '_') || 'model.glb';
      if (isTauri()) {
        await invoke('save_remote_glb', await file.arrayBuffer(), { headers: { 'x-genie-filename': name } });
        return;
      }
      const href = URL.createObjectURL(file);
      const link = document.createElement('a');
      link.href = href;
      link.download = name;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(href), 1000);
    });
  }

  const locked = Boolean(operation || snapshot?.busy);
  const canGenerate = online && snapshot?.actions.some(action => action.id === 'generate' && action.enabled) && snapshot.inputs.length > 0;
  const canSave = online && snapshot?.actions.some(action => action.id === 'prepare_download' && action.enabled);

  return <main className="mac-remote">
    <section className="setup-card mac-remote-card" aria-label="Genie 3D workspace">
      {!device ? <>
        <h1>Connect to Genie 3D</h1>
        <p>Open Genie 3D on your Windows computer, then enter its pairing code.</p>
        <form className="mac-remote-form" onSubmit={pair}>
          <label htmlFor="remote-code">Pairing code</label>
          <input id="remote-code" value={code} placeholder="XXXX-XXXX" maxLength={9}
            autoCapitalize="characters" autoComplete="off" disabled={Boolean(operation)}
            onChange={event => setCode(event.target.value)} />
          {safety && <p>Check that both screens show <strong>{safety}</strong> before approving on Windows.</p>}
          <div className="mac-remote-actions">
            <button type="submit" className="btn glass-action" disabled={Boolean(operation) || code.replace(/[ -]/g, '').length !== 8}>Connect</button>
            {operation && <button type="button" className="btn btn-ghost" onClick={() => active.current?.abort()}>Cancel</button>}
          </div>
        </form>
      </> : <>
        <div className="mac-remote-title">
          <h1>{snapshot?.project || 'Genie 3D'}</h1>
          <button type="button" className="btn btn-ghost" disabled={Boolean(operation)} onClick={forget}>Forget on this Mac</button>
        </div>
        <p>{online ? 'Windows host online' : 'Waiting for the Windows host'}</p>
        <input ref={picker} type="file" accept="image/jpeg,image/png,image/webp" multiple hidden
          onChange={event => { addFiles(event.target.files); event.target.value = ''; }} />
        <div className="mac-remote-actions">
          <button type="button" className="btn btn-ghost" disabled={locked || Boolean(canSave)} onClick={() => picker.current?.click()}>Add photos</button>
          {pending.length > 0
            ? <button type="button" className="btn glass-action" disabled={locked || !online} onClick={send}>Send photos</button>
            : canSave
              ? <button type="button" className="btn glass-action" disabled={locked} onClick={save}>Download GLB</button>
              : <button type="button" className="btn glass-action" disabled={locked || !canGenerate}
                  onClick={() => act('Starting generation', { type: 'workspace_action', action: 'generate', operationId: crypto.randomUUID() })}>Generate 3D</button>}
          {canSave && <button type="button" className="btn btn-ghost" disabled={locked}
            onClick={() => act('Creating project', { type: 'workspace_new_project', name: 'Untitled', mode: 'Image to 3D' })}>New project</button>}
        </div>
        {(pending.length > 0 || Boolean(snapshot?.inputs.length)) && <ul className="mac-remote-photos" aria-label="Workspace photos">
          {pending.map(photo => <li key={photo.id}><span>{photo.file.name}</span>
            <button type="button" className="btn btn-ghost" disabled={locked}
              onClick={() => setPending(previous => previous.filter(item => item.id !== photo.id))}>Remove</button></li>)}
          {snapshot?.inputs.map(input => <li key={input.id}><span>{input.name}</span><small>On host</small></li>)}
        </ul>}
      </>}
      {(operation || snapshot?.job?.stage) && <div role="status" className="setup-progress">
        <span>{operation || snapshot?.job?.stage}</span>
        {(progress ?? snapshot?.job?.progress) != null && <progress max={100} value={progress ?? snapshot?.job?.progress} />}
      </div>}
      {(error || snapshot?.job?.error) && <p className="setup-error" role="alert">{error || snapshot?.job?.error}</p>}
    </section>
  </main>;
}
