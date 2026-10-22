import { useCallback, useEffect, useRef, useState } from 'react';
import { InferenceSettingsControls, ResolutionSettingsControls, settingsSelectStyle } from '../../components/GeometrySettingsControls';
import { ConnectionIcon } from '../../components/ConnectionIcon';
import { generationLayout } from '../../components/generationLayout';
import { GenerationModelSelect, PipelineToggle } from '../../components/GenerationSettingsLayout';
import { SubjectReviewTools, SubjectReviewStatus } from '../../components/SubjectReviewChrome';
import { SparklesIcon, LassoIcon, XIcon } from '../../components/icons/ToolIcons';
import { useProjectLibraryStore } from '../../store/useProjectLibraryStore';
import { BATCH_API, batchRequest, childProjectPath, uploadBatchImages } from './batchApi';
import type { BatchCapacity, BatchGroup, BatchItem } from './batchApi';
import { batchReviewCount, reviewImages, REVIEW_PAGE_SIZE, validateBatchReview } from './batchReviewModel';
import type { BatchReviewDraft } from './batchReviewModel';
import { BatchReviewPreview, BatchReviewThumbnail } from './BatchReviewPreview';
import { BatchSubjectPreparation } from './batchSubjectPreparation';
import './batchReview.css';

interface Props {
  draft: BatchReviewDraft; open: boolean; onClose: () => void;
  onChange: (update: (draft: BatchReviewDraft) => BatchReviewDraft) => void;
  onNotify: (message: string, warning?: boolean) => void;
  onOpenLegacy: (id: string) => void;
}
const activeStatus = (status?: string) => ['RUNNING', 'WAITING', 'CANCELLING'].includes(status || '');
export function BatchReviewWorkspace({ draft, open, onClose, onChange, onNotify, onOpenLegacy }: Props) {
  const [group, setGroup] = useState<BatchGroup | null>(null);
  const [capacity, setCapacity] = useState<BatchCapacity | null>(null);
  const [grid, setGrid] = useState(false);
  const [reselectingId, setReselectingId] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const [selectedJob, setSelectedJob] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [narrow, setNarrow] = useState(() => window.matchMedia('(max-width: 900px)').matches);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [copyStatus, setCopyStatus] = useState('');
  const [revision, setRevision] = useState(0);
  const importing = useRef(false);
  const controllerRef = useRef<AbortController | null>(null);
  const lastMessage = useRef('');
  const returnFocus = useRef<HTMLElement | null>(null);
  const backRef = useRef<HTMLButtonElement>(null);
  const settingsRef = useRef<HTMLButtonElement>(null);
  const sidebarRef = useRef<HTMLElement>(null);
  const preparation = useRef<BatchSubjectPreparation | null>(null);
  const refreshProjects = useProjectLibraryStore(store => store.refresh);
  const selectedLocalIndex = (draft.kind === 'images' ? draft.images : draft.prompts).findIndex(item => item.id === draft.selectedId);
  const change = useCallback((update: (value: BatchReviewDraft) => BatchReviewDraft) => {
    onChange(value => value.id === draft.id ? update(value) : value);
  }, [draft.id, onChange]);

  useEffect(() => {
    const queue = new BatchSubjectPreparation(draft.id, (id, patch) => change(value => ({ ...value,
      images: value.images.map(image => image.id === id ? { ...image, ...patch } : image) })));
    preparation.current = queue;
    return () => { preparation.current = null; void queue.dispose(); };
  }, [draft.id, change]);
  useEffect(() => {
    preparation.current?.sync(draft.images, open && draft.kind === 'images' && !draft.groupId);
  }, [draft.images, draft.kind, draft.groupId, open]);

  useEffect(() => {
    setGroup(null); setError(''); setGrid(false); setPage(0); setSelectedJob(null); lastMessage.current = '';
  }, [draft.id, draft.kind]);
  useEffect(() => {
    if (!draft.groupId && selectedLocalIndex >= 0) setPage(Math.floor(selectedLocalIndex / REVIEW_PAGE_SIZE));
  }, [selectedLocalIndex, draft.groupId, draft.kind]);
  useEffect(() => { setPage(0); setSelectedJob(null); }, [draft.groupId]);
  useEffect(() => () => controllerRef.current?.abort(), []);
  useEffect(() => {
    const media = window.matchMedia('(max-width: 900px)');
    const update = () => setNarrow(media.matches);
    media.addEventListener('change', update);
    return () => media.removeEventListener('change', update);
  }, []);
  useEffect(() => {
    if (!open || !narrow || !settingsOpen) return;
    const panel = sidebarRef.current;
    const controls = () => Array.from(panel?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), select:not(:disabled), summary') || []).filter(element => element.getClientRects().length > 0);
    controls()[0]?.focus();
    const trap = (event: KeyboardEvent) => {
      if (event.key !== 'Tab') return;
      const items = controls(), first = items[0], last = items.at(-1);
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    };
    panel?.addEventListener('keydown', trap);
    return () => panel?.removeEventListener('keydown', trap);
  }, [open, narrow, settingsOpen]);
  useEffect(() => {
    if (!open) return;
    returnFocus.current = document.activeElement as HTMLElement;
    backRef.current?.focus();
    return () => { if (returnFocus.current?.isConnected) returnFocus.current.focus(); };
  }, [open]);
  useEffect(() => {
    if (!open) return;
    const escape = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return;
      if (reselectingId) setReselectingId(null);
      else if (settingsOpen) { setSettingsOpen(false); settingsRef.current?.focus(); }
      else if (!busy) onClose();
    };
    document.addEventListener('keydown', escape);
    return () => document.removeEventListener('keydown', escape);
  }, [open, settingsOpen, reselectingId, busy, onClose]);
  useEffect(() => {
    if (!open || !draft.groupId) return;
    const controller = new AbortController(); let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const value = await batchRequest<BatchGroup>(`/${draft.groupId}?offset=${page * REVIEW_PAGE_SIZE}&limit=${REVIEW_PAGE_SIZE}`, { signal: controller.signal });
        if (controller.signal.aborted) return;
        setGroup(value);
        if (value.message && value.message !== lastMessage.current && value.status !== 'DRAFT') {
          lastMessage.current = value.message; onNotify(value.message, value.status === 'WAITING');
        }
      } catch (reason) { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : String(reason)); }
      finally { if (!controller.signal.aborted) timer = setTimeout(poll, 1800); }
    };
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [open, draft.groupId, page, revision, onNotify]);
  useEffect(() => {
    if (!open || draft.groupId) return;
    const controller = new AbortController();
    const query = new URLSearchParams({ input_kind: draft.kind, ...Object.fromEntries(Object.entries(draft.settings).map(([key, value]) => [key, String(value)])) });
    const timer = setTimeout(() => {
      void batchRequest<BatchCapacity>(`/capacity?${query}`, { signal: controller.signal }).then(value => {
        if (!controller.signal.aborted) setCapacity(value);
      }).catch(() => { if (!controller.signal.aborted) setCapacity(null); });
    }, 200);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [open, draft.kind, draft.settings, draft.groupId]);

  const start = async () => {
    if (importing.current) return;
    const validation = validateBatchReview(draft);
    if (validation) { setError(validation); return; }
    if (draft.kind === 'images' && draft.images.some(item => item.included && !item.preparedFile)) {
      setError('Wait for subject selection, or retry / exclude images that could not be prepared.'); return;
    }
    importing.current = true; setBusy(true); setError('');
    const controller = new AbortController(); controllerRef.current = controller;
    try {
      let id = draft.groupId;
      if (!id) {
        const created = await batchRequest<BatchGroup>('', { method: 'POST', signal: controller.signal,
          headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: draft.name.trim(), input_kind: draft.kind,
            settings: draft.settings, mode: draft.mode, workers: draft.workers, manual_override: draft.manualOverride,
            prompts: draft.kind === 'prompts' ? draft.prompts.map(row => ({ prompt: row.prompt.trim(), count: row.count })) : [] }) });
        id = created.id; change(value => ({ ...value, groupId: created.id })); setGroup(created);
      }
      if (draft.kind === 'images') {
        const files = draft.images.filter(item => item.included).map(item => item.file);
        const report = await uploadBatchImages(id, files.slice(draft.copyCursor), done => {
          const cursor = draft.copyCursor + done;
          setCopyStatus(`Copying images ${cursor.toLocaleString()} / ${files.length.toLocaleString()}`);
          change(value => ({ ...value, copyCursor: cursor }));
        }, controller.signal, new Map(draft.images.filter(item => item.included && item.preparedFile).map(item => [item.file, item.preparedFile!])));
        if (report.rejected.length) onNotify(`${report.rejected.length} images were rejected. ${report.rejected.slice(0, 3).join(' • ')}`, true);
      }
      const copied = await batchRequest<BatchGroup>(`/${id}?limit=1`, { signal: controller.signal });
      if (!copied.total) throw new Error('No valid inputs were copied. This saved group remains available in Batch processing.');
      await batchRequest(`/${id}/start`, { method: 'POST', signal: controller.signal });
      setRevision(value => value + 1); void refreshProjects();
    } catch (reason) { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { importing.current = false; if (!controller.signal.aborted) { setBusy(false); setCopyStatus(''); } }
  };
  const action = async (command: 'cancel' | 'resume' | 'retry') => {
    if (!draft.groupId || importing.current) return;
    importing.current = true; setBusy(true); setError('');
    try { await batchRequest(`/${draft.groupId}/${command}`, { method: 'POST' }); setRevision(value => value + 1); }
    catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { importing.current = false; setBusy(false); }
  };
  const addFiles = (files: File[]) => {
    if (draft.groupId) return;
    const added = reviewImages(files);
    if (added.length !== files.length) onNotify('Some files were skipped. Use PNG, JPEG or WebP images up to 32 MiB.', true);
    change(value => ({ ...value, images: [...value.images, ...added], selectedId: value.selectedId ?? added[0]?.id ?? null }));
  };
  const setKind = (kind: BatchReviewDraft['kind']) => {
    if (draft.groupId) return;
    setReselectingId(null);
    change(value => ({ ...value, kind, selectedId: kind === 'images' ? value.images[0]?.id ?? null : value.prompts[0]?.id ?? null }));
    setPage(0); setGrid(false);
  };
  const addPrompt = () => {
    const row = { id: crypto.randomUUID(), prompt: '', count: 1 };
    change(value => ({ ...value, prompts: [...value.prompts, row], selectedId: row.id }));
    setPage(Math.floor(draft.prompts.length / REVIEW_PAGE_SIZE)); setGrid(false);
  };

  if (!open) return null;
  const locked = !!draft.groupId;
  const localItems = draft.kind === 'images' ? draft.images : draft.prompts;
  const total = locked ? group?.total ?? 0 : localItems.length;
  const pages = Math.max(1, Math.ceil(total / REVIEW_PAGE_SIZE));
  const localPage = localItems.slice(page * REVIEW_PAGE_SIZE, (page + 1) * REVIEW_PAGE_SIZE);
  const image = draft.images.find(item => item.id === draft.selectedId) ?? draft.images[0];
  const reselecting = !!image && reselectingId === image.id;
  const prompt = draft.prompts.find(item => item.id === draft.selectedId) ?? draft.prompts[0];
  const job = group?.items?.find(item => item.id === selectedJob) ?? group?.items?.[0];
  const count = batchReviewCount(draft);
  const previewUrl = (item: BatchItem) => `${BATCH_API}/${draft.groupId}/items/${item.id}/preview?attempt=${item.attempt}&status=${item.status}&stage=${encodeURIComponent(item.stage || '')}`;
  const ready = !validateBatchReview(draft);
  const preparing = !locked && draft.kind === 'images' && draft.images.some(item => item.included && !item.preparedFile);
  const preparedCount = draft.images.filter(item => item.included && item.preparedFile).length;
  const preparationFailed = draft.images.find(item => item.included && item.selectionStatus === 'error');
  const primary = () => {
    if (!locked || group?.status === 'DRAFT') void start();
    else if (activeStatus(group?.status)) void action('cancel');
    else void action('resume');
  };
  return <section className={`batch-review${settingsOpen ? ' br-settings-open' : ''}`} aria-label="Batch review workspace">
    <header className="br-toolbar" style={generationLayout.toolbar}>
      <button ref={backRef} className="btn btn-ghost" style={generationLayout.toolbarButton} disabled={busy} onClick={onClose}>← Back</button>
      {!locked && draft.kind === 'images' && <button className="btn btn-primary" style={{ ...generationLayout.toolbarButton, padding: '0 14px', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: 6 }} disabled={!image || image.selectionStatus === 'selecting'} onClick={() => { setReselectingId(null); if (image) preparation.current?.retry(image.id); }}><SparklesIcon size={14} />Auto Select</button>}
      {!locked && draft.kind === 'images' && <button className="btn btn-ghost" style={{ ...generationLayout.toolbarButton, display: 'inline-flex', alignItems: 'center', gap: 6 }} disabled={!image?.preparedFile || image.selectionStatus === 'selecting'} aria-pressed={reselecting} onClick={() => { setGrid(false); setReselectingId(reselecting ? null : image.id); }}>{reselecting ? <XIcon size={12} /> : <LassoIcon size={14} />}{reselecting ? 'Cancel' : 'Reselect'}</button>}
      {!locked && <div className="br-input-tabs" role="group" aria-label="Batch input type">
        <button className="btn btn-ghost" aria-pressed={draft.kind === 'images'} onClick={() => setKind('images')}>Images</button>
        <button className="btn btn-ghost" aria-pressed={draft.kind === 'prompts'} onClick={() => setKind('prompts')}>Prompts</button>
      </div>}
      {!locked && (draft.kind === 'images' ? <label className="btn btn-ghost br-add-files">+ Add images<input type="file" multiple accept=".png,.jpg,.jpeg,.webp" onChange={event => { addFiles(Array.from(event.target.files || [])); event.target.value = ''; }} /></label> : <button className="btn btn-ghost" style={generationLayout.toolbarButton} onClick={addPrompt}>+ Add prompt</button>)}
      <button className="btn-icon" aria-label={grid ? 'Large preview' : 'Collection grid'} title={grid ? 'Large preview' : 'Collection grid'} aria-pressed={grid} onClick={() => setGrid(value => !value)}><svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg></button>
      {!locked && draft.kind === 'images' && image && <button className="btn btn-ghost" style={generationLayout.toolbarButton} aria-pressed={!image.included} onClick={() => change(value => ({ ...value, images: value.images.map(item => item.id === image.id ? { ...item, included: !item.included } : item) }))}>{image.included ? 'Exclude' : 'Include'}</button>}
      <button ref={settingsRef} className="btn btn-ghost br-settings-toggle" style={generationLayout.toolbarButton} aria-expanded={settingsOpen} onClick={() => setSettingsOpen(value => !value)}>Settings</button>
      <span className="br-title"><ConnectionIcon variant="batch" />Batch processing</span>
    </header>
    <div className="br-layout">
      {!locked && draft.kind === 'images' && <SubjectReviewTools reselecting={reselecting} selecting={image?.selectionStatus === 'selecting'}
        canReselect={!!image?.preparedFile} canRemove={!!image}
        onReselect={() => { setGrid(false); setReselectingId(image.id); }} onAutoSelect={() => { setReselectingId(null); if (image) preparation.current?.retry(image.id); }}
        onRemove={() => { setReselectingId(null); change(value => { const images = value.images.filter(item => item.id !== image.id); return { ...value, images, selectedId: images[0]?.id ?? null }; }); }} />}
      <main className="br-main" inert={narrow && settingsOpen}>
        {!locked && draft.kind === 'images' && <SubjectReviewStatus error={image?.selectionStatus === 'error'} message={reselecting ? 'Draw a loop around the subject you want, then release.' : image?.selectionError || (image?.preparedFile ? 'Object isolated. Review any thumbnail or generate when all photos are ready.' : image?.selectionStatus === 'selecting' ? 'Selecting subject…' : 'Preparing subject selection…')} />}
        {error && <p role="alert" className="br-error">{error}</p>}
        {copyStatus && <p role="status" className="br-notice">{copyStatus}</p>}
        {preparationFailed && !locked && (grid || image?.id !== preparationFailed.id) && <p className="br-notice" role="status"><button className="btn btn-ghost" onClick={() => { change(value => ({ ...value, selectedId: preparationFailed.id })); setGrid(false); }}>Review failed image</button></p>}
        {group && <div className="br-job-summary" aria-live="polite">
          {['QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELLED'].map(status => <span key={status}><b>{group.counts[status] || 0}</b> {status === 'SUCCEEDED' ? 'completed' : status.toLowerCase()}</span>)}
          <progress aria-label="Overall batch progress" max={1} value={group.progress} />
        </div>}
        {group?.message && <p className="br-notice" role="status">{group.message}</p>}
        {!grid && <div className="br-stage">
          {locked ? <>
            <BatchReviewPreview url={job ? previewUrl(job) : undefined} label={job?.name || 'Batch preview'} waiting={!job?.result && job?.status !== 'FAILED'} />
            {job && <div className="br-item-detail"><strong>{job.name}</strong><span>{job.status.toLowerCase()} · {job.stage || 'Waiting'}</span>
              {job.status === 'RUNNING' && <progress aria-label={`${job.name} progress`} max={1} value={job.progress} />}
              {job.error && <p className="br-error">{job.error}</p>}
              {job.result && group && <button className="btn btn-ghost" onClick={() => { onClose(); window.dispatchEvent(new CustomEvent('genie:open-saved-project', { detail: childProjectPath(group, job) })); }}>Open in editor →</button>}
            </div>}
          </> : draft.kind === 'images' ? <>
            <BatchReviewPreview key={`${image?.id}-${reselecting}`} file={reselecting ? image?.file : image?.preparedFile || image?.file} subject={!!image?.preparedFile} label={image?.file.name || 'Image preview'} reselecting={reselecting} onReselect={(polygon, box) => { if (image) preparation.current?.reselect(image.id, polygon, box); setReselectingId(null); }} />
            {image?.selectionError && <p className="br-error" role="alert">{image.selectionError} <button className="btn btn-ghost" onClick={() => preparation.current?.retry(image.id)}>Retry subject selection</button></p>}
          </> : <div className="br-prompt-stage">
            {prompt ? <div className="br-composer">
              <label htmlFor={`batch-prompt-${prompt.id}`}>Prompt {draft.prompts.indexOf(prompt) + 1}</label>
              <textarea id={`batch-prompt-${prompt.id}`} rows={5} maxLength={4000} placeholder="Describe an object to add to this collection" value={prompt.prompt} onChange={event => change(value => ({ ...value, prompts: value.prompts.map(row => row.id === prompt.id ? { ...row, prompt: event.target.value } : row) }))} />
              <div className="br-composer-controls"><label>Variations<input aria-label="Variations for selected prompt" type="number" min={1} max={10000} value={prompt.count} onChange={event => change(value => ({ ...value, prompts: value.prompts.map(row => row.id === prompt.id ? { ...row, count: Number(event.target.value) } : row) }))} /></label>
                <button className="btn btn-ghost" onClick={() => { change(value => { const prompts = value.prompts.filter(row => row.id !== prompt.id); return { ...value, prompts, selectedId: prompts[0]?.id ?? null }; }); setPage(0); }}>Remove prompt</button></div>
            </div> : null}
          </div>}
        </div>}
        <div className={grid ? 'br-grid' : 'br-filmstrip'} aria-label={grid ? 'Collection overview' : 'Independent batch items'}>
          {locked ? group?.items?.map((item, index) => <div key={item.id} className={`br-card${job?.id === item.id ? ' is-selected' : ''}`}>
            <span className="br-number" aria-hidden="true">{page * REVIEW_PAGE_SIZE + index + 1}</span>
            <button aria-label={`Inspect ${item.name}`} aria-pressed={job?.id === item.id} onClick={() => { setSelectedJob(item.id); setGrid(false); }}><span className="br-thumb-art"><img loading="lazy" src={previewUrl(item)} alt={item.name} onLoad={event => { event.currentTarget.style.visibility = 'visible'; }} onError={event => { event.currentTarget.style.visibility = 'hidden'; }} /></span><span className="br-card-name">{item.name}</span><small className={`br-status-${item.status.toLowerCase()}`}>{item.status.toLowerCase()}</small></button>
          </div>) : localPage.map((item, index) => <div key={item.id} className={`br-card${draft.selectedId === item.id ? ' is-selected' : ''}${'included' in item && !item.included ? ' is-excluded' : ''}`}>
            <button title={'file' in item ? item.file.name : undefined} aria-label={`Inspect ${'file' in item ? item.file.name : item.prompt || 'Untitled prompt'}`} aria-pressed={draft.selectedId === item.id} onClick={() => { setReselectingId(null); change(value => ({ ...value, selectedId: item.id })); setGrid(false); }}>
              {'file' in item ? <BatchReviewThumbnail file={item.preparedFile || item.file} label={item.file.name} /> : <span className="br-prompt-card"><span>Prompt {draft.prompts.indexOf(item) + 1}</span><strong>{item.prompt || 'Describe an object'}</strong><small>{item.count} variation{item.count === 1 ? '' : 's'}</small></span>}
              {'file' in item && <span className={`br-number${item.selectionStatus === 'error' ? ' is-error' : ''}`} aria-label={item.selectionStatus || 'queued'}>{page * REVIEW_PAGE_SIZE + index + 1}</span>}
              {'file' in item && <span className="br-card-name">{item.file.name}</span>}
            </button>
            {'included' in item && <label className="br-include"><input type="checkbox" aria-label={`Include ${item.file.name}`} checked={item.included} onChange={event => change(value => ({ ...value, images: value.images.map(row => row.id === item.id ? { ...row, included: event.target.checked } : row) }))} /></label>}
          </div>)}
        </div>
        {pages > 1 && <div className="br-pagination"><button className="btn btn-ghost" aria-label="Previous page" disabled={page === 0} onClick={() => { setPage(value => value - 1); setSelectedJob(null); }}>←</button><span>{page + 1} / {pages}</span><button className="btn btn-ghost" aria-label="Next page" disabled={page + 1 >= pages} onClick={() => { setPage(value => value + 1); setSelectedJob(null); }}>→</button></div>}
      </main>
      {settingsOpen && <button className="br-settings-backdrop" aria-label="Close batch settings" onClick={() => setSettingsOpen(false)} />}
      <aside ref={sidebarRef} className="br-sidebar" style={{ ...generationLayout.sidebar, display: narrow && !settingsOpen ? 'none' : 'flex', width: narrow ? 'min(320px,90%)' : 320 }} role={narrow && settingsOpen ? 'dialog' : undefined} aria-modal={narrow && settingsOpen ? true : undefined} aria-label="Batch generation settings">
        <div className="br-sidebar-scroll" style={generationLayout.body}>
          {narrow && <button className="btn btn-ghost br-sidebar-close" onClick={() => { setSettingsOpen(false); settingsRef.current?.focus(); }}>Close settings ×</button>}
          <fieldset disabled={locked || busy} style={generationLayout.fieldset}>
            <div className="br-settings-heading"><strong style={{ fontSize: 14 }}>Batch generation settings</strong><details className="br-settings-menu"><summary aria-label="Settings menu">Menu</summary><div><label className="br-field">Collection name<input style={settingsSelectStyle} maxLength={120} value={draft.name} onChange={event => change(value => ({ ...value, name: event.target.value }))} /></label></div></details></div>
            <GenerationModelSelect label="Shape model" />
            {draft.kind === 'prompts' && <label className="br-field">Concept image model<select style={settingsSelectStyle} value={draft.settings.concept_model} onChange={event => change(value => ({ ...value, settings: { ...value.settings, concept_model: event.target.value } }))}><option value="flux2-klein-4b">FLUX.2 klein 4B</option><option value="flux2-klein-9b">FLUX.2 klein 9B</option></select></label>}
            <ResolutionSettingsControls value={draft.settings.octree_res} onChange={value => change(previous => ({ ...previous, settings: { ...previous.settings, octree_res: value } }))} />
            <div style={{ height: 1, background: 'var(--border)' }} />
            <div style={{ fontSize: 12, fontWeight: 600 }}>Hunyuan generation</div>
            <InferenceSettingsControls value={draft.settings} onChange={(field, value) => change(previous => ({ ...previous, settings: { ...previous.settings, [field]: value } }))} />
            <details className="br-pipeline-options"><summary>Pipeline options</summary><PipelineToggle label="CADFit" checked={draft.settings.cadfit} onChange={() => change(value => ({ ...value, settings: { ...value.settings, cadfit: !value.settings.cadfit } }))} /><PipelineToggle label="UV textures" checked={draft.settings.generate_texture} onChange={() => change(value => ({ ...value, settings: { ...value.settings, generate_texture: !value.settings.generate_texture } }))} /></details>
            <details className="br-processing"><summary>Processing · {draft.mode === 'tandem' ? 'Tandem' : 'Parallel'}</summary><div className="br-mode" role="group" aria-label="Processing mode">{(['tandem', 'parallel'] as const).map(mode => <button className="btn btn-ghost" key={mode} type="button" aria-pressed={draft.mode === mode} onClick={() => change(value => ({ ...value, mode }))}>{mode === 'tandem' ? 'Tandem' : 'Parallel'}</button>)}</div>
              {draft.mode === 'parallel' && <><label className="br-check"><input type="checkbox" checked={draft.manualOverride} onChange={event => change(value => ({ ...value, manualOverride: event.target.checked }))} />Override worker recommendation</label><label className="br-field">Requested workers<input type="number" min={1} max={8} disabled={!draft.manualOverride} value={draft.workers} onChange={event => change(value => ({ ...value, workers: Number(event.target.value) }))} /></label></>}
              {draft.mode === 'parallel' && <p className="br-capacity" role="status" title={capacity?.message}>{capacity ? `Recommended: ${capacity.recommended_workers} worker${capacity.recommended_workers === 1 ? '' : 's'}` : 'Checking resources…'}</p>}
            </details>
          </fieldset>
        </div>
        <footer className="br-sidebar-footer" style={generationLayout.footer}>
          <button className="btn btn-primary" style={generationLayout.generateButton} disabled={busy || preparing || reselecting || (!locked && !ready) || (locked && !group) || group?.status === 'CANCELLING' || (group?.status === 'COMPLETED' && !group.counts.CANCELLED && !group.counts.QUEUED)} onClick={primary}>{busy ? copyStatus || 'Saving collection…' : preparing ? `Preparing photos · ${preparedCount} / ${count}` : !locked ? `Start batch · ${count} models →` : group?.status === 'DRAFT' ? 'Continue import & start →' : activeStatus(group?.status) ? group?.status === 'CANCELLING' ? 'Cancelling…' : 'Cancel remaining' : group?.status === 'COMPLETED' ? 'Batch complete' : 'Resume unfinished →'}</button>
          {!!group?.counts.FAILED && <button className="btn btn-ghost" disabled={busy} onClick={() => void action('retry')}>Retry {group.counts.FAILED} failed items</button>}
          {draft.groupId && <button className="btn btn-ghost" disabled={busy} onClick={() => onOpenLegacy(draft.groupId!)}>Open saved collection</button>}
        </footer>
      </aside>
    </div>
  </section>;
}
