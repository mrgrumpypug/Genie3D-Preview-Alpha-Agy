import { useEffect, useRef } from 'react';
import { projectSessions, useProjectSessions } from './projectSessions';

interface Props {
  onComplete: (url: string, jobId: string, report?: Record<string, any>) => Promise<void>;
  onError: (message: string, jobId: string) => void;
}
const API = 'http://127.0.0.1:8765';

function JobObserver({ jobId, onComplete, onError }: Props & { jobId: string }) {
  const callbacks = useRef({ onComplete, onError });
  callbacks.current = { onComplete, onError };
  useEffect(() => {
    let disposed = false, delivered = false, checking = false;
    let stream: EventSource;
    let reconnect: ReturnType<typeof setTimeout> | undefined;
    const onMessage = (event: MessageEvent) => {
      if (disposed || delivered) return;
      let data;
      try { data = JSON.parse(event.data); } catch { return; }
      const session = projectSessions.forJob(jobId);
      if (!session) return;
      if (typeof data.progress === 'number') projectSessions.capture(session.id).setGenerationProgress(data.progress);
      if (!data.done) return;
      delivered = true; stream.close();
      if (data.error) callbacks.current.onError(data.error, jobId);
      else void callbacks.current.onComplete(`${API}/download/${encodeURIComponent(jobId)}`, jobId,
        data.surface_report ? { ...data.material_report, surface_finish: data.surface_report } : data.material_report).catch(error => {
          session.runtime.completing = false;
          callbacks.current.onError(`Result handoff failed: ${String(error)}`, jobId);
        });
    };
    const onError = async () => {
      // Resume observation after transient loss. Never start another model
      // merely because an event connection dropped while the old job still runs.
      if (disposed || delivered || checking) return;
      checking = true;
      stream.close();
      try {
        const response = await fetch(`${API}/jobs/${encodeURIComponent(jobId)}`, { signal: AbortSignal.timeout(5000) });
        if (response.status === 404 && !disposed && !delivered) {
          // Older backends have no identity route. The existing status route
          // distinguishes a missing job from a missing optional endpoint.
          const status = await fetch(`${API}/status/${encodeURIComponent(jobId)}`, { signal: AbortSignal.timeout(5000) });
          void status.body?.cancel().catch(() => {});
          if (status.status !== 404 || disposed || delivered) return;
          delivered = true; stream.close();
          callbacks.current.onError('Generation is no longer available after the backend reconnected. Existing project inputs and results have been retained.', jobId);
        }
      } catch { /* Keep the owner while the backend is unreachable. */ }
      finally {
        checking = false;
        if (!disposed && !delivered) reconnect = setTimeout(connect, 1500);
      }
    };
    function connect() {
      stream = new EventSource(`${API}/status/${encodeURIComponent(jobId)}`);
      stream.onmessage = onMessage;
      stream.onerror = onError;
    }
    connect();
    return () => { disposed = true; stream.close(); if (reconnect) clearTimeout(reconnect); };
  }, [jobId]);
  return null;
}

export function ProjectJobObservers(props: Props) {
  const sessions = useProjectSessions(state => state.sessions);
  return <>{sessions.map(session => session.runtime.activeMeshJobRef.current
    ? <JobObserver key={session.runtime.activeMeshJobRef.current} jobId={session.runtime.activeMeshJobRef.current} {...props} /> : null)}</>;
}
