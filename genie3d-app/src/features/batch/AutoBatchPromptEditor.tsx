import { useEffect, useId, useRef, useState } from 'react';
import { BatchPromptEditor } from './BatchPromptEditor';
import { batchRequest } from './batchApi';
import { newVariationSeed, regenerateVariations, rerollVariation, sampleVariations, type AutoBatchDraft } from './autoBatchPlan';
import { requestVariationPlan } from './autoBatchPlannerApi';

export function AutoBatchPromptEditor({ draft, onChange, onClose, onProceed }: {
  draft: AutoBatchDraft;
  onChange: (update: (current: AutoBatchDraft) => AutoBatchDraft) => void;
  onClose: () => void;
  onProceed: (prompts: string[]) => void;
}) {
  const [busy, setBusy] = useState(!draft.plan);
  const [error, setError] = useState('');
  const [needsInstall, setNeedsInstall] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const settingsId = useId();
  const controller = useRef<AbortController | null>(null);
  const mounted = useRef(true);
  const menuButton = useRef<HTMLButtonElement>(null);
  const initial = useRef({ source: draft.source, count: draft.count, seed: draft.seed, hasPlan: !!draft.plan });
  const attempts = useRef(0);

  const generate = async (install = false) => {
    controller.current?.abort();
    const abort = new AbortController(); controller.current = abort;
    setBusy(true); setError('');
    try {
      const status = install
        ? await batchRequest<{ ready: boolean }>('/prompt-planner/install', { method: 'POST', signal: abort.signal })
        : await batchRequest<{ ready: boolean }>('/prompt-planner/status', { signal: abort.signal });
      if (abort.signal.aborted || !mounted.current) return;
      setNeedsInstall(!status.ready);
      if (!status.ready) return;
      const { source, count } = initial.current;
      const seed = attempts.current++ === 0 ? initial.current.seed : newVariationSeed();
      const plan = await requestVariationPlan(source, count, seed, abort.signal);
      if (abort.signal.aborted || !mounted.current) return;
      const rows = sampleVariations(plan, count, seed);
      onChange(current => ({ ...current, seed, plan, choices: {}, rows }));
    } catch (reason) {
      if (!abort.signal.aborted && mounted.current) setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      if (!abort.signal.aborted && mounted.current) setBusy(false);
    }
  };
  useEffect(() => {
    mounted.current = true;
    if (!initial.current.hasPlan) void generate();
    return () => { mounted.current = false; controller.current?.abort(); };
    // One request per opened source/count draft; StrictMode cleanup aborts its first request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const mutate = (update: (current: AutoBatchDraft) => AutoBatchDraft) => {
    // Evaluate outside the React updater so an invalid setting becomes a visible
    // correction message rather than an exception thrown during React rendering.
    try { const next = update(draft); onChange(() => next); setError(''); }
    catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
  };
  const close = () => { controller.current?.abort(); onClose(); };

  return <BatchPromptEditor prompts={draft.rows.map(row => row.prompt)} busy={busy || !draft.plan}
    onClose={close} onProceed={onProceed}
    onChange={prompts => onChange(current => ({ ...current, count: prompts.length,
      rows: prompts.map((prompt, index) => current.rows[index]?.prompt === prompt ? current.rows[index] : {
        id: current.rows[index]?.id ?? crypto.randomUUID(), prompt, selections: current.rows[index]?.selections ?? null, locked: true,
      }),
    }))}
    toolbar={<button ref={menuButton} type="button" className="batch-prompt-add batch-auto-settings-trigger"
      aria-expanded={settingsOpen} aria-controls={settingsId} disabled={!draft.plan || busy}
      onClick={() => setSettingsOpen(open => !open)}>Variations <span aria-hidden="true">⌄</span></button>}
    notice={<>
      {busy && <p className="batch-auto-message" role="status">{needsInstall ? 'Downloading the local planner…' : 'Creating prompt variations…'}</p>}
      {needsInstall && !busy && <div className="batch-auto-message"><p>Create variations privately on this device.</p>
        <button type="button" className="batch-prompt-add" onClick={() => { setNeedsInstall(true); void generate(true); }}>Download local planner · 2.5 GB</button></div>}
      {error && <div className="batch-auto-message batch-iterations-error" role="alert"><p>{error}</p>
        {!draft.plan && !busy && <button type="button" className="batch-prompt-add" onClick={() => void generate()}>Try again</button>}</div>}
      {settingsOpen && draft.plan && <div id={settingsId} className="batch-auto-settings" role="group" aria-label="Variation settings"
        onKeyDown={event => { if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); setSettingsOpen(false); menuButton.current?.focus(); } }}>
        <p>Choose what changes across the batch. Edited prompts stay locked.</p>
        <div className="batch-auto-dimensions">{draft.plan.dimensions.map(dimension => <label key={dimension.id}>
          <span>{dimension.label}</span><select aria-label={dimension.label} value={draft.choices[dimension.id] ?? 'random'}
            onChange={event => { const value = event.target.value; onChange(current => ({ ...current, choices: { ...current.choices, [dimension.id]: value === 'random' ? null : Number(value) } })); }}>
            <option value="random">Randomize</option>{dimension.choices.map((choice, index) => <option key={index} value={index}>{choice}</option>)}
          </select></label>)}</div>
        <button type="button" className="batch-prompt-add" onClick={() => mutate(current => regenerateVariations(current, newVariationSeed()))}>New variations</button>
      </div>}
    </>}
    rowActions={index => <div className="batch-auto-row-actions">
      <button type="button" className="batch-auto-icon" aria-label={`Reroll prompt ${index + 1}`} disabled={busy || draft.rows[index].locked}
        onClick={() => mutate(current => rerollVariation(current, index, newVariationSeed()))}>
        <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="m17 3 4 4-4 4M3 17h3c5 0 7-10 12-10h3M17 13l4 4-4 4M3 7h3c1.5 0 2.8.9 4 2.3M14 14.7c1.2 1.4 2.5 2.3 4 2.3h3" /></svg>
      </button>
      <button type="button" className="batch-auto-icon" aria-label={`${draft.rows[index].locked ? 'Unlock' : 'Lock'} prompt ${index + 1}`}
        aria-pressed={draft.rows[index].locked} onClick={() => mutate(current => ({ ...current, rows: current.rows.map((row, position) => position === index ? { ...row, locked: !row.locked } : row) }))}>
        <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"><rect x="5" y="10" width="14" height="11" rx="2" /><path d={draft.rows[index].locked ? 'M8 10V6a4 4 0 0 1 8 0v4' : 'M8 10V6a4 4 0 0 1 8 0'} /></svg>
      </button>
    </div>} />;
}
