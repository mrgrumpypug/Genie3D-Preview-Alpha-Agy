import { useEffect, useRef, useState } from 'react';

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

  if (!status || status.phase === 'ready') return null;
  const busy = submitting || !['required', 'error'].includes(status.phase);
  const start = async () => {
    setSubmitting(true);
    setRequestError('');
    try {
      const response = await fetch(`${API}/setup/start`, { method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Genie-Setup': '1' },
        body: JSON.stringify({ existingRoot: existingRoot.trim() || null, includeConcepts }) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Could not start AI setup.');
    } catch (error) { setRequestError(error instanceof Error ? error.message : String(error)); }
    finally { setSubmitting(false); }
  };

  return <div ref={dialogRef} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="ai-setup-title"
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
    }}
    style={{ position: 'fixed', inset: '36px 0 0', zIndex: 12000, background: '#080b12', display: 'grid', placeItems: 'center', color: '#e2e8f0', overflow: 'auto' }}>
    <section style={{ width: 'min(620px, 90vw)', padding: 32 }}>
      <h1 id="ai-setup-title">Set up Genie 3D</h1>
      <p>One setup for Hunyuan3D 2.1 single-image generation and Fusion 2.5 multi-image generation.</p>
      <p>Windows 64-bit, NVIDIA GPU with at least 8 GB VRAM, 16 GB RAM and an up-to-date NVIDIA driver required.</p>
      <p>AI runtime: about 2.8 GiB. Required models: {gib(status.requiredBytes)} GiB from Hugging Face. Keep at least 26 GiB free for installation.</p>
      <details>
        <summary>Download and storage options</summary>
        <p>Projects and models stay on this computer when the application is uninstalled.</p>
        <p style={{ overflowWrap: 'anywhere' }}>Storage: {status.dataDirectory}</p>
        <label style={{ display: 'block' }}>Existing Genie3D model folder (optional)
          <input aria-label="Existing model folder" value={existingRoot} disabled={busy}
            onChange={event => setExistingRoot(event.target.value)} style={{ display: 'block', width: '100%', margin: '8px 0 16px' }} />
        </label>
        <label><input type="checkbox" checked={includeConcepts} disabled={busy}
          onChange={event => setIncludeConcepts(event.target.checked)} /> Also install optional text-to-image models (larger download; Hugging Face access may be required)</label>
      </details>
      <p role="status" aria-live="polite">{status.message}</p>
      {status.total > 0 && <>
        <progress aria-label="Current download" value={status.downloaded} max={status.total} style={{ width: '100%' }} />
        <p>{gib(status.downloaded)} / {gib(status.total)} GiB</p>
      </>}
      {status.file && <p style={{ fontSize: 12, overflowWrap: 'anywhere' }}>{status.file}</p>}
      {(status.error || requestError) && <p role="alert" style={{ color: '#fda4af', whiteSpace: 'pre-wrap' }}>{requestError || status.error}</p>}
      <button type="button" className="btn-primary" disabled={busy} onClick={() => void start()}>
        {busy ? 'Setting up…' : status.phase === 'error' ? 'Retry setup' : 'Download and set up'}
      </button>
      <p style={{ fontSize: 12, color: '#94a3b8' }}>Interrupted downloads resume after retry. If Hugging Face is unavailable, retry later or use a verified existing model folder.</p>
    </section>
  </div>;
}
