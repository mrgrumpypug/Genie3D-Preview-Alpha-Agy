import { FusionSettingsControls } from './FusionSettingsControls';
import type { PhotoInferenceSettings } from './FusionSettingsControls';
import { useGenerationSettings, generationParameters, PHOTO_SETTINGS } from './useGenerationSettings';
import type { GenerationParameters } from './useGenerationSettings';
import { useCallback, useEffect, useRef, useState } from 'react';
import { appendMultiImageFiles } from './multiImageFiles';
import {
  autoSelectSubject,
  createReviewPreview,
  reselectSubject,
  subjectReviewKey,
} from './multiImageSubjectSelection';
import type { ReviewPreview, SubjectReview } from './multiImageSubjectSelection';
import { LassoIcon, SparklesIcon, XIcon } from './icons/ToolIcons';
import { useDevStore } from '../store/useDevStore';

export interface ReconstructionSelection { reconstructionId?: string; sources?: File[]; files: File[]; kind: 'photos'; views: string[]; settings: GenerationParameters & { seed?: number; fusion25?: boolean; image_settings?: PhotoInferenceSettings[] } }

function freshReview(source: File): SubjectReview {
  return { source, status: 'pending', reviewed: false };
}

export function MultiImageInput({ initialFiles, preparedSelection, onBack, onGenerate, busy, error, modelId }: {
  initialFiles: File[];
  preparedSelection?: ReconstructionSelection;
  onBack: () => void;
  onGenerate: (selection: ReconstructionSelection) => void;
  busy: boolean;
  error?: string;
  modelId?: string;
}) {
  const generationSettings = useGenerationSettings(preparedSelection?.settings, PHOTO_SETTINGS);
  const legacyGeneration = useDevStore(state => state.legacyGeneration);
  const [applyToAll, setApplyToAll] = useState(!preparedSelection?.settings.image_settings?.length);
  const [imageOverrides, setImageOverrides] = useState<Record<string, PhotoInferenceSettings>>(() => Object.fromEntries(
    (preparedSelection?.sources ?? initialFiles).flatMap((file, index) => {
      const value = preparedSelection?.settings.image_settings?.[index];
      return value ? [[subjectReviewKey(file), value]] : [];
    })));
  const [fusion25, setFusion25] = useState(preparedSelection?.settings.fusion25 ?? true);
  const [initialIntake] = useState(() => appendMultiImageFiles([], initialFiles, 20));
  const initialAcceptedFiles = initialIntake.files;
  const [files, setFiles] = useState(initialAcceptedFiles);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [originalPreviews, setOriginalPreviews] = useState<Array<ReviewPreview | undefined>>([]);
  const [reviews, setReviews] = useState<SubjectReview[]>(() => initialAcceptedFiles.map(source => {
    const index = preparedSelection?.sources?.findIndex(file => subjectReviewKey(file) === subjectReviewKey(source)) ?? -1;
    const selectedFile = index >= 0 ? preparedSelection?.files[index] : undefined;
    return selectedFile ? { source, selectedFile, status: 'pending', reviewed: true } : freshReview(source);
  }));
  const reviewsRef = useRef(reviews);
  const [inputError, setInputError] = useState(initialIntake.error);
  const [reselecting, setReselecting] = useState(false);
  const lassoPointsRef = useRef<Array<[number, number]>>([]);
  const [lassoRevision, setLassoRevision] = useState(0);
  const selectionRunRef = useRef(0);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const displayImageRef = useRef<HTMLImageElement | null>(null);

  useEffect(() => {
    if (initialFiles.length > 0 && files.length === 0) {
      const intake = appendMultiImageFiles([], initialFiles, 20);
      setInputError(intake.error);
      if (intake.files.length > 0) {
        setFiles(intake.files);
      }
    }
  }, [initialFiles, files.length]);

  const updateReviews = useCallback((updater: (current: SubjectReview[]) => SubjectReview[]) => {
    const next = updater(reviewsRef.current);
    reviewsRef.current = next;
    setReviews(next);
  }, []);

  useEffect(() => {
    let disposed = false;
    let urls: string[] = [];
    void (async () => {
      const next: Array<ReviewPreview | undefined> = [];
      for (const file of files) {
        if (disposed) break;
        try {
          const preview = await createReviewPreview(file, false);
          urls.push(preview.url);
          next.push(preview);
          if (!disposed) setOriginalPreviews([...next]);
        } catch {
          next.push(undefined);
        }
      }
    })();
    return () => {
      disposed = true;
      urls.forEach(url => URL.revokeObjectURL(url));
    };
  }, [files]);

  useEffect(() => {
    const runId = ++selectionRunRef.current;
    const controller = new AbortController();
    const currentByKey = new Map(reviewsRef.current.map(review => [subjectReviewKey(review.source), review]));
    const nextKeys = new Set(files.map(subjectReviewKey));
    for (const review of reviewsRef.current) {
      if (!nextKeys.has(subjectReviewKey(review.source)) && review.selectedPreviewUrl) URL.revokeObjectURL(review.selectedPreviewUrl);
    }
    updateReviews(() => files.map(file => currentByKey.get(subjectReviewKey(file)) || freshReview(file)));

    void (async () => {
      for (let index = 0; index < files.length; index += 1) {
        if (controller.signal.aborted || selectionRunRef.current !== runId) return;
        const source = files[index];
        const existing = reviewsRef.current.find(review => subjectReviewKey(review.source) === subjectReviewKey(source));
        if (existing?.status === 'ready' && existing.selectedFile) continue;
        updateReviews(current => current.map(review => subjectReviewKey(review.source) === subjectReviewKey(source)
          ? { ...review, status: 'selecting', error: undefined, reviewed: false }
          : review));
        try {
          const selectedFile = existing?.selectedFile || await autoSelectSubject(source, controller.signal);
          const preview = await createReviewPreview(selectedFile, true);
          if (controller.signal.aborted || selectionRunRef.current !== runId) {
            URL.revokeObjectURL(preview.url);
            return;
          }
          updateReviews(current => current.map(review => {
            if (subjectReviewKey(review.source) !== subjectReviewKey(source)) return review;
            if (review.selectedPreviewUrl) URL.revokeObjectURL(review.selectedPreviewUrl);
            return { ...review, selectedFile, selectedPreviewUrl: preview.url, status: 'ready', error: undefined, reviewed: Boolean(existing?.reviewed) };
          }));
        } catch (selectionError) {
          if (controller.signal.aborted || selectionRunRef.current !== runId) return;
          updateReviews(current => current.map(review => subjectReviewKey(review.source) === subjectReviewKey(source)
            ? { ...review, status: 'error', error: selectionError instanceof Error ? selectionError.message : String(selectionError), reviewed: false }
            : review));
        }
      }
    })();

    return () => controller.abort();
  }, [files, updateReviews]);

  useEffect(() => () => {
    reviewsRef.current.forEach(review => {
      if (review.selectedPreviewUrl) URL.revokeObjectURL(review.selectedPreviewUrl);
    });
  }, []);

  const activeIndex = Math.min(selectedIndex, Math.max(0, files.length - 1));
  const activeReview = reviews[activeIndex];
  const activeOriginal = originalPreviews[activeIndex];
  const routeValid = files.length >= 2
    && files.length <= 20;
  const canGenerate = routeValid && reviews.length === files.length
    && reviews.every(review => review.status === 'ready' && Boolean(review.selectedFile));

  const drawCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    const image = displayImageRef.current;
    if (!canvas || !image) return;
    const context = canvas.getContext('2d');
    if (!context) return;
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const points = lassoPointsRef.current;
    if (!reselecting || points.length < 2) return;
    context.save();
    context.strokeStyle = '#60A5FA';
    context.lineWidth = Math.max(2, Math.min(canvas.width, canvas.height) / 180);
    context.lineCap = 'round';
    context.lineJoin = 'round';
    context.shadowColor = 'rgba(37,99,235,.9)';
    context.shadowBlur = 8;
    context.beginPath();
    context.moveTo(points[0][0], points[0][1]);
    points.slice(1).forEach(([x, y]) => context.lineTo(x, y));
    context.stroke();
    context.restore();
  }, [reselecting]);

  const displayUrl = reselecting
    ? activeOriginal?.url
    : activeReview?.selectedPreviewUrl || activeOriginal?.url;

  useEffect(() => {
    displayImageRef.current = null;
    const canvas = canvasRef.current;
    if (!displayUrl || !canvas) return;
    const image = new Image();
    image.onload = () => {
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      displayImageRef.current = image;
      drawCanvas();
    };
    image.src = displayUrl;
    return () => { image.onload = null; };
  }, [displayUrl, drawCanvas, lassoRevision]);

  const add = useCallback((incoming: File[]) => {
    setFiles(current => {
      const result = appendMultiImageFiles(current, incoming, 20);
      setInputError(result.error);
      return result.files;
    });
  }, []);

  useEffect(() => {
    const handleLoadMedia = (e: Event) => {
      const customEvent = e as CustomEvent<{ files: File[] }>;
      if (customEvent.detail?.files?.length && !busy) {
        add(customEvent.detail.files);
      }
    };
    window.addEventListener('genie:load-media', handleLoadMedia);
    return () => window.removeEventListener('genie:load-media', handleLoadMedia);
  }, [busy, add]);

  const removeSelected = () => {
    lassoPointsRef.current = [];
    setLassoRevision(revision => revision + 1);
    setReselecting(false);
    setFiles(previous => previous.filter((_, index) => index !== activeIndex));
    setInputError('');
  };

  const retrySelection = async () => {
    const source = files[activeIndex];
    if (!source) return;
    const sourceKey = subjectReviewKey(source);
    updateReviews(current => current.map(review => subjectReviewKey(review.source) === sourceKey
      ? { ...review, status: 'selecting', error: undefined, reviewed: false }
      : review));
    try {
      const selectedFile = await autoSelectSubject(source);
      const preview = await createReviewPreview(selectedFile, true);
      if (!reviewsRef.current.some(review => subjectReviewKey(review.source) === sourceKey)) {
        URL.revokeObjectURL(preview.url);
        return;
      }
      updateReviews(current => current.map(review => {
        if (subjectReviewKey(review.source) !== sourceKey) return review;
        if (review.selectedPreviewUrl) URL.revokeObjectURL(review.selectedPreviewUrl);
        return { ...review, selectedFile, selectedPreviewUrl: preview.url, status: 'ready', error: undefined, reviewed: false };
      }));
    } catch (selectionError) {
      updateReviews(current => current.map(review => subjectReviewKey(review.source) === sourceKey
        ? { ...review, status: 'error', error: selectionError instanceof Error ? selectionError.message : String(selectionError) }
        : review));
    }
  };

  const canvasPoint = (event: React.PointerEvent<HTMLCanvasElement>): [number, number] => {
    const canvas = event.currentTarget;
    const rect = canvas.getBoundingClientRect();
    return [
      (event.clientX - rect.left) * canvas.width / rect.width,
      (event.clientY - rect.top) * canvas.height / rect.height,
    ];
  };

  const finishReselection = async (event: React.PointerEvent<HTMLCanvasElement>) => {
    if (!reselecting || !activeOriginal || !files[activeIndex]) return;
    event.currentTarget.releasePointerCapture(event.pointerId);
    const points = [...lassoPointsRef.current];
    if (points.length < 3) return;
    const scaleX = activeOriginal.sourceWidth / event.currentTarget.width;
    const scaleY = activeOriginal.sourceHeight / event.currentTarget.height;
    const polygon = points.map(([x, y]) => [Math.round(x * scaleX), Math.round(y * scaleY)] as [number, number]);
    const xs = polygon.map(point => point[0]);
    const ys = polygon.map(point => point[1]);
    const box: [number, number, number, number] = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    const source = files[activeIndex];
    const sourceKey = subjectReviewKey(source);
    setReselecting(false);
    lassoPointsRef.current = [];
    setLassoRevision(revision => revision + 1);
    const previousReview = reviewsRef.current.find(review => subjectReviewKey(review.source) === sourceKey);
    updateReviews(current => current.map(review => subjectReviewKey(review.source) === sourceKey
      ? { ...review, status: 'selecting', error: undefined, reviewed: false }
      : review));
    try {
      const selectedFile = await reselectSubject(source, polygon, box);
      const preview = await createReviewPreview(selectedFile, true);
      if (!reviewsRef.current.some(review => subjectReviewKey(review.source) === sourceKey)) {
        URL.revokeObjectURL(preview.url);
        return;
      }
      updateReviews(current => current.map(review => {
        if (subjectReviewKey(review.source) !== sourceKey) return review;
        if (review.selectedPreviewUrl) URL.revokeObjectURL(review.selectedPreviewUrl);
        return { ...review, selectedFile, selectedPreviewUrl: preview.url, status: 'ready', error: undefined, reviewed: false };
      }));
    } catch (selectionError) {
      updateReviews(current => current.map(review => subjectReviewKey(review.source) === sourceKey
        ? { ...review, status: previousReview?.selectedFile ? 'ready' : 'error', error: selectionError instanceof Error ? selectionError.message : String(selectionError), reviewed: false }
        : review));
    }
  };

  const continueReview = () => {
    if (!canGenerate) return;
    onGenerate({
      reconstructionId: preparedSelection?.reconstructionId,
      sources: reviewsRef.current.map(review => review.source),
      files: reviewsRef.current.map(review => review.selectedFile as File),
      kind: 'photos',
      views: [],
      settings: { ...generationParameters(generationSettings), seed: preparedSelection?.settings.seed ?? 0,
        fusion25: !legacyGeneration || fusion25,
        image_settings: applyToAll ? [] : reviewsRef.current.map(review => imageOverrides[subjectReviewKey(review.source)] ?? { steps: generationSettings.genSettings.steps, guidance: generationSettings.genSettings.guidance }),
        bas_relief: false, mesh_upscale: false, model_id: modelId } as any,
    });
  };

  const statusMessage = activeReview?.error
    ? activeReview.error
    : activeReview?.status === 'selecting'
    ? 'Selecting the main subject…'
    : activeReview?.status === 'error'
      ? activeReview.error || 'Subject selection failed.'
      : reselecting
        ? 'Draw a loop around the subject you want, then release.'
          : activeReview?.status === 'ready'
          ? 'Object isolated. Review any thumbnail or generate when all photos are ready.'
          : files.length === 0
          ? 'No photos loaded. Add 2–20 photos to begin.'
          : 'Preparing subject selection…';

  return (
    <section
      style={{ position: 'relative', width: '100%', height: '100%', display: 'flex', flexDirection: 'column', background: '#050508', overflow: 'hidden' }}
      onDragOver={event => event.preventDefault()}
      onDrop={event => { event.preventDefault(); if (!busy) add(Array.from(event.dataTransfer.files)); }}
    >
      <header style={{
        display: 'flex', alignItems: 'center', gap: 8, height: 48, padding: '0 16px', boxSizing: 'border-box',
        background: 'var(--bg-panel)', borderBottom: '1px solid var(--border)', flexShrink: 0, zIndex: 150, userSelect: 'none',
      }}>
        <button type="button" className="btn btn-ghost" onClick={onBack} disabled={busy} style={{ height: 32, borderRadius: 6, padding: '0 12px', fontSize: 12 }}>← Back</button>
        <button type="button" className="btn btn-primary" disabled={busy || activeReview?.status === 'selecting'} onClick={() => void retrySelection()} style={{ height: 32, borderRadius: 6, padding: '0 14px', fontSize: 12, fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          <SparklesIcon size={14} />
          <span>Auto Select</span>
        </button>
        <button type="button" className="btn btn-ghost" disabled={busy || activeReview?.status !== 'ready'} onClick={() => {
          lassoPointsRef.current = [];
          setLassoRevision(revision => revision + 1);
          setReselecting(value => !value);
        }} style={{ height: 32, borderRadius: 6, padding: '0 12px', fontSize: 12, display: 'inline-flex', alignItems: 'center', gap: 6 }}>
          {reselecting ? (
            <>
              <XIcon size={12} />
              <span>Cancel</span>
            </>
          ) : (
            <>
              <LassoIcon size={14} />
              <span>Reselect</span>
            </>
          )}
        </button>
        <div style={{ flex: 1 }} />
        {modelId && (
          <span style={{
            fontSize: 11,
            fontWeight: 600,
            padding: '3px 8px',
            borderRadius: 6,
            background: modelId === 'vggt-omega' ? 'rgba(245, 158, 11, 0.15)' : 'rgba(59, 130, 246, 0.15)',
            color: modelId === 'vggt-omega' ? '#f59e0b' : '#60a5fa',
            border: `1px solid ${modelId === 'vggt-omega' ? 'rgba(245, 158, 11, 0.3)' : 'rgba(59, 130, 246, 0.3)'}`,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 4,
          }}>
            {modelId === 'vggt-omega' ? 'VGGT-Omega (adapter pending)' : 'Genie Fusion'}
          </span>
        )}
      </header>

      <div style={{ flex: 1, width: '100%', minHeight: 0, display: 'flex', overflow: 'hidden', position: 'relative' }}>
        <nav aria-label="Subject selection tools" style={{
          width: 48, flexShrink: 0, padding: '12px 7px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10,
          background: 'var(--bg-panel)', borderRight: '1px solid var(--border)', zIndex: 25,
        }}>
          <button type="button" className="btn-icon" data-tooltip="Circle to select" aria-pressed={reselecting} disabled={busy || activeReview?.status !== 'ready'} onClick={() => setReselecting(true)} style={{ width: 34, height: 34, borderRadius: 7, color: reselecting ? '#38BDF8' : 'var(--text-muted)', borderColor: reselecting ? 'rgba(56,189,248,.55)' : undefined }}><LassoIcon size={17} /></button>
          <button type="button" className="btn-icon" data-tooltip="Auto Select" disabled={busy || activeReview?.status === 'selecting'} onClick={() => void retrySelection()} style={{ width: 34, height: 34, borderRadius: 7 }}><SparklesIcon size={16} /></button>
          <button type="button" className="btn-icon" data-tooltip="Remove image" disabled={busy || files.length <= 2} onClick={removeSelected} style={{ width: 34, height: 34, borderRadius: 7, color: 'var(--red-400)' }}><XIcon size={14} /></button>
        </nav>

        <div style={{ flex: 1, minWidth: 0, height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden', position: 'relative' }}>
          <div style={{
            height: 44, flexShrink: 0, display: 'flex', alignItems: 'center', gap: 4, padding: '0 12px', boxSizing: 'border-box',
            background: 'var(--bg-panel)', borderBottom: '1px solid var(--border)',
          }}>
            <button type="button" className="btn-icon" disabled style={{ width: 28, height: 28, borderRadius: 6, opacity: .35 }}>←</button>
            <button type="button" className="btn-icon" disabled style={{ width: 28, height: 28, borderRadius: 6, opacity: .35 }}>→</button>
            <div style={{ width: 1, height: 18, background: 'var(--border)', margin: '0 8px 0 4px' }} />
            <span role="status" style={{ color: activeReview?.status === 'error' ? 'var(--red-400)' : 'var(--text-dim)', fontSize: 12, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{statusMessage}</span>
          </div>

          <div style={{ flex: 1, minHeight: 0, position: 'relative', overflow: 'hidden', background: '#050508' }}>
            <div style={{ position: 'absolute', inset: '68px 28px 112px', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
              <canvas
                ref={canvasRef}
                aria-label={files[activeIndex] ? `Subject selection for image ${activeIndex + 1}: ${files[activeIndex].name}` : 'Subject selection preview'}
                onPointerDown={event => {
                  if (!reselecting) return;
                  event.currentTarget.setPointerCapture(event.pointerId);
                  lassoPointsRef.current = [canvasPoint(event)];
                  drawCanvas();
                }}
                onPointerMove={event => {
                  if (!reselecting || !event.currentTarget.hasPointerCapture(event.pointerId)) return;
                  lassoPointsRef.current.push(canvasPoint(event));
                  drawCanvas();
                }}
                onPointerUp={event => void finishReselection(event)}
                style={{
                  display: displayUrl ? 'block' : 'none', width: 'auto', height: 'auto', maxWidth: '100%', maxHeight: '100%',
                  cursor: reselecting ? 'crosshair' : 'default', touchAction: 'none', background: '#85868a',
                  boxShadow: '0 0 0 1px rgba(255,255,255,.04)', userSelect: 'none', WebkitUserSelect: 'none',
                }}
              />
              {!displayUrl && <div role="status" style={{ color: 'var(--text-muted)', fontSize: 13 }}>{statusMessage}</div>}
            </div>

            <div style={{
              position: 'absolute', left: '50%', bottom: 12, transform: 'translateX(-50%)', zIndex: 4,
              display: 'flex', justifyContent: 'center', gap: 8, maxWidth: 'calc(100% - 32px)', overflowX: 'auto', padding: '6px',
            }}>
              {files.map((file, index) => {
                const review = reviews[index];
                const thumbnail = review?.selectedPreviewUrl || originalPreviews[index]?.url;
                return (
                  <button
                    key={subjectReviewKey(file)}
                    type="button"
                    disabled={busy}
                    onClick={() => {
                      lassoPointsRef.current = [];
                      setLassoRevision(revision => revision + 1);
                      setReselecting(false);
                      setSelectedIndex(index);
                    }}
                    aria-label={`Review image ${index + 1}, ${file.name}, ${review?.reviewed ? 'reviewed' : 'not reviewed'}`}
                    aria-pressed={activeIndex === index}
                    style={{
                      position: 'relative', width: 82, height: 78, padding: 5, flex: '0 0 auto', overflow: 'hidden', borderRadius: 10,
                      border: activeIndex === index ? '2px solid #38BDF8' : review?.reviewed ? '1px solid rgba(96,165,250,.8)' : '1px solid var(--border)',
                      background: 'rgba(16,18,26,.94)', cursor: busy ? 'default' : 'pointer',
                      boxShadow: activeIndex === index ? '0 7px 18px rgba(0,0,0,.55), 0 0 14px rgba(56,189,248,.35)' : '0 5px 14px rgba(0,0,0,.45)',
                    }}
                  >
                    {thumbnail
                      ? <img src={thumbnail} alt="" style={{ width: '100%', height: '100%', objectFit: 'contain', borderRadius: 6, background: '#85868a' }} />
                      : <span style={{ color: 'var(--text-dim)', fontSize: 10 }}>{review?.status === 'error' ? 'Error' : 'Selecting…'}</span>}
                    <span style={{
                      position: 'absolute', top: 3, left: 3, width: 22, height: 22, display: 'grid', placeItems: 'center',
                      borderRadius: '50%', background: review?.reviewed ? '#2563EB' : 'rgba(5,5,10,.88)',
                      border: '1px solid rgba(255,255,255,.42)', color: '#fff', fontSize: 11, fontWeight: 700,
                    }}>{index + 1}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <aside style={{
          width: 320, flexShrink: 0, height: '100%', overflow: 'hidden', background: 'var(--bg-panel)', borderLeft: '1px solid var(--border)',
          display: 'flex', flexDirection: 'column', zIndex: 25,
        }}>
          <div style={{ flex: 1, padding: '16px 14px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 16 }}>
            <fieldset disabled={busy} style={{ display: 'flex', flexDirection: 'column', gap: 14, border: 0, padding: 0, margin: 0, minWidth: 0 }}>
              <FusionSettingsControls settings={generationSettings}
                photos={files.map((file, index) => ({ key: subjectReviewKey(file), name: file.name, preview: originalPreviews[index]?.url }))}
                applyToAll={applyToAll} setApplyToAll={value => {
                  if (!value) setImageOverrides(current => Object.fromEntries(files.map(file => {
                    const key = subjectReviewKey(file);
                    return [key, current[key] ?? { steps: generationSettings.genSettings.steps, guidance: generationSettings.genSettings.guidance }];
                  })));
                  setApplyToAll(value);
                }} overrides={imageOverrides} setOverride={(key, value) => setImageOverrides(current => ({ ...current, [key]: value }))}
                legacy={legacyGeneration} fusion25={fusion25} setFusion25={setFusion25} />
            </fieldset>
            <div style={{ color: 'var(--text-secondary)', fontSize: 12, lineHeight: 1.55 }}>
              Add 2–20 photos from different angles. Overlap helps establish geometry. Sparse views may rely heavily on inferred shape; inspect reconstruction support before using the result. Printable geometry is validated separately.
            </div>
            {modelId === 'vggt-omega' && (
              <div role="alert" style={{
                color: '#f59e0b',
                background: 'rgba(245, 158, 11, 0.08)',
                border: '1px solid rgba(245, 158, 11, 0.28)',
                borderRadius: 6,
                padding: '10px 12px',
                fontSize: 12,
                lineHeight: 1.45,
              }}>
                <div style={{ fontWeight: 650, marginBottom: 4 }}>VGGT-Omega (adapter pending)</div>
                VGGT-Omega weights are downloaded, but the multi-view inference adapter is not implemented yet in the backend. Please click <strong>← Back</strong> and select <strong>Genie Fusion</strong> to generate 3D.
              </div>
            )}
            {(inputError || error || !routeValid) && (
              <div role={inputError || error ? 'alert' : 'status'} style={{ color: inputError || error ? 'var(--red-400)' : 'var(--text-muted)', fontSize: 12, lineHeight: 1.4 }}>
                {inputError || error || 'Use 2–20 overlapping photos.'}
              </div>
            )}
          </div>
          <div style={{ padding: '14px 16px', borderTop: '1px solid var(--border)', flexShrink: 0 }}>
            <button type="button" className="btn btn-primary" onClick={continueReview}
              disabled={busy || !canGenerate || reselecting || modelId === 'vggt-omega'}
              style={{ width: '100%', height: 46, borderRadius: 8, fontSize: 14, fontWeight: 650, justifyContent: 'center', textAlign: 'center' }}>
              {busy ? 'Preparing…' : modelId === 'vggt-omega' ? 'Select Genie Fusion to Generate' : files.length === 0 ? 'Add photos to continue' : canGenerate ? 'Generate 3D →' : 'Preparing photos…'}
            </button>
          </div>
        </aside>
      </div>
    </section>
  );
}
