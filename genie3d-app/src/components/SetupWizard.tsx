import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { BrandMark } from './BrandMark';
import './setupWizard.css';

interface SetupStatus {
  phase: 'required' | 'starting' | 'runtime' | 'models' | 'checking' | 'ready' | 'error';
  message: string;
  file: string;
  downloaded: number;
  total: number;
  requiredBytes: number;
  dataDirectory: string;
  error?: string;
}
const API = 'http://127.0.0.1:8765';
const gib = (bytes: number) => (bytes / 1024 ** 3).toFixed(1);

export function SetupWizard() {
  const [status, setStatus] = useState<SetupStatus | null>(null);
  const [existingRoot, setExistingRoot] = useState('');
  const [includeConcepts, setIncludeConcepts] = useState(false);
  const [requestError, setRequestError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const automaticStart = useRef(false);
  const blocking = Boolean(status && status.phase !== 'ready');
  useEffect(() => {
    if (!blocking) return;
    const previous = document.activeElement;
    dialogRef.current?.focus();
    return () => { if (previous instanceof HTMLElement && previous.isConnected) previous.focus(); };
  }, [blocking]);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const response = await fetch(`${API}/setup/status`, { signal: controller.signal });
        if (response.status === 404) return; // Development builds have no setup wizard.
        if (response.ok) {
          const next: SetupStatus = await response.json();
          setStatus(next);
          if (next.phase === 'ready') return;
        }
      } catch { /* The supervised backend can still be starting. */ }
      if (!controller.signal.aborted) timer = setTimeout(poll, 1000);
    };
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, []);

  const start = async () => {
    setSubmitting(true);
    setRequestError('');
    try {
      const response = await fetch(`${API}/setup/start`, { method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Genie-Setup': '1' },
        body: JSON.stringify({ existingRoot: existingRoot.trim() || null, includeConcepts }) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Could not start setup.');
    } catch (error) { setRequestError(error instanceof Error ? error.message : String(error)); }
    finally { setSubmitting(false); }
  };
  const startFirstRun = useEffectEvent(() => { void start(); });
  useEffect(() => {
    if (import.meta.env.VITE_GENIE_AUTO_SETUP !== '1' || automaticStart.current || status?.phase !== 'required') return;
    automaticStart.current = true;
    startFirstRun();
  }, [status?.phase]);

  if (!status || status.phase === 'ready') return null;
  const busy = submitting || !['required', 'error'].includes(status.phase);

  return <div ref={dialogRef} tabIndex={-1} className="setup-layer" role="dialog" aria-modal="true" aria-labelledby="setup-title"
    onKeyDown={event => {
      event.stopPropagation();
      if (event.key !== 'Tab') return;
      const controls = Array.from(event.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), summary'))
        .filter(element => element.offsetParent !== null);
      const first = controls[0], last = controls[controls.length - 1];
      if (!first) { event.preventDefault(); return; }
      if (event.shiftKey && (document.activeElement === first || document.activeElement === dialogRef.current)) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault(); first.focus();
      }
    }}>
    <section className="setup-card">
      <div className="setup-brand-header">
        <BrandMark variant="master" size={44} />
        <h1 id="setup-title">Set up Genie 3D</h1>
      </div>
      <p>Download the modules for turning one photo or a set of photos into a 3D model.</p>
      <p className="setup-download-size">{gib(status.requiredBytes)} GiB of model files, plus about 2.8 GiB for the runtime.</p>
      <div className="setup-progress" role="status" aria-live="polite">
        <span>{status.message}</span>
        {status.total > 0 && <>
          <progress aria-label="Current download" value={status.downloaded} max={status.total} />
          <span>{gib(status.downloaded)} / {gib(status.total)} GiB</span>
        </>}
        {status.file && <small>{status.file}</small>}
      </div>
      {(status.error || requestError) && <p className="setup-error" role="alert">{requestError || status.error}</p>}
      <details>
        <summary>Download and storage options</summary>
        <p>Windows x64 with an NVIDIA GPU, at least 8 GB of VRAM, and a current driver. Keep at least 26 GiB of disk space free for setup.</p>
        <p className="setup-directory">{status.dataDirectory}</p>
        <label className="setup-folder">Use an existing model folder
          <input aria-label="Existing model folder" value={existingRoot} disabled={busy}
            onChange={event => setExistingRoot(event.target.value)} />
        </label>
        <label><input type="checkbox" checked={includeConcepts} disabled={busy}
          onChange={event => setIncludeConcepts(event.target.checked)} /> Also install text-to-image models</label>
      </details>
      <button type="button" className="btn glass-action liquid-glass-btn-primary" disabled={busy} onClick={() => void start()}>
        {busy ? 'Setting up…' : status.phase === 'error' || requestError ? 'Retry setup' : 'Download modules'}
      </button>
      <small>Interrupted downloads resume when you retry.</small>
    </section>
  </div>;
}
