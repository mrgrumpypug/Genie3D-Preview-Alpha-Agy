import { GenerationSettingsControls } from './GenerationSettingsControls';
import { useGenerationSettings } from './useGenerationSettings';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useDevStore } from '../store/useDevStore';
import { useProjectStore } from '../store/useProjectStore';
import { useTieredSegmentation } from '../features/segmentation/useTieredSegmentation';
import { InteractiveBoundingBox } from '../features/segmentation/InteractiveBoundingBox';
import { useToolStore } from '../store/useToolStore';
import { ToolRail, ToolOptionsBar } from './ToolRail';
import { GenerationHistoryRail, type HistoryPreview } from './GenerationHistoryRail';
import { ReferenceGenerationVisualizer } from './ReferenceGenerationVisualizer';
import { ModelPicker } from './ModelPicker';
import { postReferenceGeneration } from './referenceGenerationRequest';
import { LassoIcon, SmartBrushIcon, BrushAddIcon, EraserIcon, SparklesIcon, PlusIcon, MinusIcon, XIcon } from './icons/ToolIcons';

const API = 'http://127.0.0.1:8765';

// ─────────────────────────────────────────────────────────────
// Helper: decode base64 RGBA PNG → composite onto maskCanvas
// ─────────────────────────────────────────────────────────────
function applyMaskFromBase64(
  b64: string,
  maskCanvas: HTMLCanvasElement,
  operation: boolean | 'replace' | 'add' | 'subtract',
  onDone: () => void,
  isCurrent: () => boolean = () => true
) {
  const imgEl = new Image();
  imgEl.onload = () => {
    if (!isCurrent()) return;
    if (maskCanvas.width !== imgEl.naturalWidth) maskCanvas.width = imgEl.naturalWidth;
    if (maskCanvas.height !== imgEl.naturalHeight) maskCanvas.height = imgEl.naturalHeight;
    const mctx = maskCanvas.getContext('2d');
    if (!mctx) return;
    const isSub = operation === true || operation === 'subtract';
    const isAdd = operation === 'add';
    if (isSub) {
      const tmp = document.createElement('canvas');
      tmp.width = imgEl.naturalWidth; tmp.height = imgEl.naturalHeight;
      tmp.getContext('2d')!.drawImage(imgEl, 0, 0);
      mctx.globalCompositeOperation = 'destination-out';
      mctx.drawImage(tmp, 0, 0);
      mctx.globalCompositeOperation = 'source-over';
    } else if (isAdd) {
      mctx.globalCompositeOperation = 'source-over';
      mctx.drawImage(imgEl, 0, 0);
    } else {
      mctx.clearRect(0, 0, maskCanvas.width, maskCanvas.height);
      mctx.drawImage(imgEl, 0, 0);
    }
    onDone();
  };
  imgEl.src = `data:image/png;base64,${b64}`;
}



// ─────────────────────────────────────────────────────────────
// Semantic Region-Snapping Mask Operations (SAM-Driven)
// ─────────────────────────────────────────────────────────────
function applyInteractiveMaskMerge(
  maskCanvas: HTMLCanvasElement,
  bgImg: HTMLImageElement,
  maskImg: HTMLImageElement,
  isSubtract: boolean
): void {
  const w = maskCanvas.width;
  const h = maskCanvas.height;
  const mctx = maskCanvas.getContext('2d');
  if (!mctx) return;

  // Read binary region mask returned by SAM 2.1
  const tmp = document.createElement('canvas');
  tmp.width = w;
  tmp.height = h;
  const tctx = tmp.getContext('2d');
  if (!tctx) return;
  tctx.drawImage(maskImg, 0, 0, w, h);
  const brushMask = tctx.getImageData(0, 0, w, h).data;

  // Read source background image for RGB pixel values
  const src = document.createElement('canvas');
  src.width = w;
  src.height = h;
  const sctx = src.getContext('2d');
  if (!sctx) return;
  sctx.drawImage(bgImg, 0, 0, w, h);
  const srcData = sctx.getImageData(0, 0, w, h).data;

  // Read current global selection mask
  const curImgData = mctx.getImageData(0, 0, w, h);
  const curData = curImgData.data;

  for (let i = 0; i < w * h; i++) {
    const idx = i * 4;
    // SAM 2.1 mask threshold (>128 alpha/intensity in region mask)
    if (brushMask[idx] > 128) {
      if (isSubtract) {
        // Boolean Subtract: M_global \ M_brush
        curData[idx + 3] = 0;
      } else {
        // Boolean Add: M_global ∪ M_brush
        curData[idx] = srcData[idx];
        curData[idx + 1] = srcData[idx + 1];
        curData[idx + 2] = srcData[idx + 2];
        curData[idx + 3] = 255;
      }
    }
  }

  mctx.putImageData(curImgData, 0, 0);
}

function applyLocalBrushFallback(
  maskCanvas: HTMLCanvasElement,
  bgImg: HTMLImageElement,
  points: { x: number; y: number }[],
  radius: number,
  isSubtract: boolean
): void {
  const mctx = maskCanvas.getContext('2d');
  if (!mctx || points.length === 0) return;

  mctx.save();
  if (isSubtract) {
    mctx.globalCompositeOperation = 'destination-out';
    mctx.lineCap = 'round';
    mctx.lineJoin = 'round';
    mctx.lineWidth = radius * 2;
    mctx.strokeStyle = 'rgba(0,0,0,1)';
    mctx.beginPath();
    mctx.moveTo(points[0].x, points[0].y);
    for (let i = 1; i < points.length; i++) {
      mctx.lineTo(points[i].x, points[i].y);
    }
    mctx.stroke();
  } else {
    const tmp = document.createElement('canvas');
    tmp.width = maskCanvas.width;
    tmp.height = maskCanvas.height;
    const tctx = tmp.getContext('2d');
    if (!tctx) { mctx.restore(); return; }

    tctx.lineCap = 'round';
    tctx.lineJoin = 'round';
    tctx.lineWidth = radius * 2;
    tctx.strokeStyle = 'rgba(255,255,255,1)';
    tctx.beginPath();
    tctx.moveTo(points[0].x, points[0].y);
    for (let i = 1; i < points.length; i++) {
      tctx.lineTo(points[i].x, points[i].y);
    }
    tctx.stroke();

    tctx.globalCompositeOperation = 'source-in';
    tctx.drawImage(bgImg, 0, 0);

    mctx.globalCompositeOperation = 'source-over';
    mctx.drawImage(tmp, 0, 0);
  }
  mctx.restore();
}


interface SegmentViewProps {
  prompt?: string;
  modelId?: string;
  isGeneratingConcept?: boolean;
  onConfirm: (segmentedBlob: Blob, generateTexture: boolean, params: { steps: number; guidance: number; octree_res: number; bas_relief: boolean; bas_relief_scale: number; enhancement_mode: string; integration_method: string; wk_lambda: number; wk_mu: number; mesh_upscale: boolean; mesh_upscale_level: number; auto_displacement: boolean; cadfit?: boolean; model_version?: string }) => void | Promise<void>;
  onBack?: () => void;
  onForward?: () => void;
}

type ToolMode = 'smart-brush' | 'brush-add' | 'brush-remove' | 'lasso';
const ZOOM_PRESETS = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 4.0];

export const SegmentView: React.FC<SegmentViewProps> = ({ prompt, modelId, isGeneratingConcept = false, onConfirm, onBack: _onBack, onForward }) => {
  const { conceptIterations, meshVersions, activeConceptId, setActiveConceptId, updateConceptMask } = useProjectStore();
  const hasMesh = meshVersions.length > 0;
  const activeConcept = conceptIterations.find(c => c.id === activeConceptId);
  const imageUrl = activeConcept?.url || '';
  const isConceptLoading = Boolean(isGeneratingConcept || (!imageUrl && !activeConcept?.blob));
  // Ingestion depends on File identity. Selection renders must not restart it.
  const imageFile = useMemo(() => activeConcept?.blob
    ? new File([activeConcept.blob], 'concept.png', { type: 'image/png' }) : null,
    [activeConcept?.blob]);

  const isGeneratedImage = useMemo(() => {
    if (activeConcept?.sourceKind === 'generated') return true;
    if (activeConcept?.sourceKind === 'imported') return false;
    if (activeConcept?.prompt && activeConcept.prompt.trim().length > 0) return true;
    return Boolean(prompt && prompt.trim().length > 0);
  }, [activeConcept?.sourceKind, activeConcept?.prompt, prompt]);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const maskCanvasRef = useRef<HTMLCanvasElement>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const lassoPointsRef = useRef<{ x: number; y: number }[]>([]);

  const [isRegenerating, setIsRegenerating] = useState(false);
  const [selectedRailId, setSelectedRailId] = useState<string | null>(null);
  const [rerollProgress, setRerollProgress] = useState(0);

  const effectiveSelectedId = selectedRailId ?? activeConceptId;
  const isDraftingSelected = Boolean(isConceptLoading || (isRegenerating && effectiveSelectedId === 'pending-reroll'));
  const isDraftLoading = Boolean(isDraftingSelected || isRegenerating || isConceptLoading);

  const [rerollPickerOpen, setRerollPickerOpen] = useState(false);
  const [rerollError, setRerollError] = useState<string | null>(null);
  const rerollPickerRef = useRef<HTMLDivElement>(null);
  const [currentPrompt, setCurrentPrompt] = useState(prompt || '');
  const [editablePrompt, setEditablePrompt] = useState(prompt || '');
  const [selectedModelId, setSelectedModelId] = useState<string>(() => modelId || localStorage.getItem('genie3d:selected_model') || 'flux2-klein-4b');
  const [selectedViewMode, setSelectedViewMode] = useState<string>(() => localStorage.getItem('genie3d:reconstruction_view_mode') || 'auto');

  useEffect(() => {
    if (activeConcept?.prompt) {
      setCurrentPrompt(activeConcept.prompt);
      setEditablePrompt(activeConcept.prompt);
    } else if (prompt) {
      setCurrentPrompt(prompt);
      setEditablePrompt(prompt);
    }
  }, [activeConcept?.prompt, prompt]);

  useEffect(() => {
    if (modelId) setSelectedModelId(modelId);
  }, [modelId]);

  useEffect(() => {
    if (!rerollPickerOpen) return;
    const outside = (event: PointerEvent) => {
      const target = event.target as HTMLElement;
      if (rerollPickerRef.current?.contains(target)) return;
      if (target?.closest && (target.closest('[data-desktop-popup]') || target.closest('.model-submenu-portal'))) return;
      setRerollPickerOpen(false);
    };
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') setRerollPickerOpen(false); };
    document.addEventListener('pointerdown', outside);
    document.addEventListener('keydown', escape);
    return () => { document.removeEventListener('pointerdown', outside); document.removeEventListener('keydown', escape); };
  }, [rerollPickerOpen]);

  const handleSelectThumbnail = useCallback((id: string) => {
    setSelectedRailId(id);
    if (id !== 'pending-reroll') {
      setActiveConceptId(id);
    }
  }, [setActiveConceptId]);

  useEffect(() => {
    if (!isRegenerating) {
      setRerollProgress(0);
      setSelectedRailId(null);
      return;
    }
    setSelectedRailId('pending-reroll');
    setRerollProgress(4);
    const startTime = Date.now();
    const targetDurationMs = 12000;
    const interval = setInterval(() => {
      const elapsed = Date.now() - startTime;
      const progressFraction = elapsed / targetDurationMs;
      const simulated = Math.min(95, Math.round((1 - Math.exp(-2.2 * progressFraction)) * 97));
      setRerollProgress(prev => Math.max(prev, simulated));
    }, 100);
    return () => clearInterval(interval);
  }, [isRegenerating]);

  const railArtifacts = useMemo((): HistoryPreview[] => {
    const items: HistoryPreview[] = conceptIterations.map((concept, index) => ({
      id: concept.id,
      previewUrl: concept.url,
      label: `Concept ${index + 1}`,
    }));
    if (isRegenerating) {
      items.push({
        id: 'pending-reroll',
        label: `Drafting Concept ${items.length + 1}…`,
        isLoading: true,
        progress: rerollProgress,
      });
    }
    return items;
  }, [conceptIterations, isRegenerating, rerollProgress]);
  
  const { activeToolId, activeToolModeId, toolOptions, registerTools, setActiveTool, toolSelectionTimestamp } = useToolStore();
  
  const toolMode = (activeToolId as ToolMode) || null;
  const brushMode = (activeToolModeId as 'add' | 'subtract') || 'add';
  const brushSize = (activeToolId ? toolOptions[`${activeToolId}:size`] : undefined) ?? 22;

  useEffect(() => {
    setActiveTool(null);
    return () => {
      setActiveTool(null);
    };
  }, [imageUrl, setActiveTool]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && activeToolId) {
        setActiveTool(null);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [activeToolId, setActiveTool]);

  useEffect(() => {
    registerTools([
      { id: 'lasso', label: <LassoIcon size={18} />, tooltip: 'Lasso Select', target: 'image' },
      { 
        id: 'smart-brush', label: <SmartBrushIcon size={18} />, tooltip: 'Smart Brush', target: 'image',
        modes: [
          { id: 'add', label: 'Add', icon: <PlusIcon size={11} strokeWidth={2.5} /> },
          { id: 'subtract', label: 'Subtract', icon: <MinusIcon size={11} strokeWidth={2.5} /> }
        ],
        options: [{ id: 'size', label: 'Size', type: 'slider', min: 4, max: 250, step: 1, defaultValue: 22 }]
      },
      { id: 'brush-add', label: <BrushAddIcon size={18} />, tooltip: 'Add Brush', target: 'image', options: [{ id: 'size', label: 'Size', type: 'slider', min: 4, max: 250, step: 1, defaultValue: 22 }] },
      { id: 'brush-remove', label: <EraserIcon size={18} />, tooltip: 'Erase Brush', target: 'image', options: [{ id: 'size', label: 'Size', type: 'slider', min: 4, max: 250, step: 1, defaultValue: 22 }] },
    ]);
  }, [registerTools]);

  // ── Mask Snapshot History for Undo/Redo ─────────────────────
  const maskHistoryRef = useRef<ImageData[]>([]);
  const maskHistoryIndexRef = useRef<number>(-1);
  const [canUndoMask, setCanUndoMask] = useState(false);
  const [canRedoMask, setCanRedoMask] = useState(false);

  const pushMaskSnapshot = useCallback(() => {
    const mc = maskCanvasRef.current;
    if (!mc || mc.width === 0 || mc.height === 0) return;
    const ctx = mc.getContext('2d');
    if (!ctx) return;
    try {
      const data = ctx.getImageData(0, 0, mc.width, mc.height);
      const nextStack = maskHistoryRef.current.slice(0, maskHistoryIndexRef.current + 1);
      nextStack.push(data);
      if (nextStack.length > 25) {
        nextStack.shift();
      }
      maskHistoryRef.current = nextStack;
      maskHistoryIndexRef.current = nextStack.length - 1;
      setCanUndoMask(maskHistoryIndexRef.current > 0);
      setCanRedoMask(false);
    } catch {
      // ignore
    }
  }, []);

  const undoMask = useCallback(() => {
    if (maskHistoryIndexRef.current <= 0) return;
    maskHistoryIndexRef.current--;
    const snapshot = maskHistoryRef.current[maskHistoryIndexRef.current];
    const mc = maskCanvasRef.current;
    if (mc && snapshot) {
      const ctx = mc.getContext('2d');
      if (ctx) {
        ctx.putImageData(snapshot, 0, 0);
        drawCompositeRef.current?.();
        setCanUndoMask(maskHistoryIndexRef.current > 0);
        setCanRedoMask(maskHistoryIndexRef.current < maskHistoryRef.current.length - 1);
      }
    }
  }, []);

  const redoMask = useCallback(() => {
    if (maskHistoryIndexRef.current >= maskHistoryRef.current.length - 1) return;
    maskHistoryIndexRef.current++;
    const snapshot = maskHistoryRef.current[maskHistoryIndexRef.current];
    const mc = maskCanvasRef.current;
    if (mc && snapshot) {
      const ctx = mc.getContext('2d');
      if (ctx) {
        ctx.putImageData(snapshot, 0, 0);
        drawCompositeRef.current?.();
        setCanUndoMask(maskHistoryIndexRef.current > 0);
        setCanRedoMask(maskHistoryIndexRef.current < maskHistoryRef.current.length - 1);
      }
    }
  }, []);

  // ── Contextual Viewport Toast with Auto-Fade & Hover-Pause ───
  const [toastVisible, setToastVisible] = useState(false);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const toastRemainingRef = useRef<number>(4000);
  const toastStartTimeRef = useRef<number>(0);

  useEffect(() => {
    if (!activeToolId) {
      setToastVisible(false);
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
      return;
    }

    setToastVisible(true);
    toastRemainingRef.current = 4000;
    toastStartTimeRef.current = Date.now();

    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => {
      setToastVisible(false);
    }, 4000);

    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, [activeToolId, toolSelectionTimestamp]);

  const handleToastMouseEnter = useCallback(() => {
    if (toastTimerRef.current) {
      clearTimeout(toastTimerRef.current);
      toastTimerRef.current = null;
    }
    const elapsed = Date.now() - toastStartTimeRef.current;
    toastRemainingRef.current = Math.max(1500, toastRemainingRef.current - elapsed);
  }, []);

  const handleToastMouseLeave = useCallback(() => {
    toastStartTimeRef.current = Date.now();
    const duration = toastRemainingRef.current;
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => {
      setToastVisible(false);
    }, duration);
  }, []);

  // ── Mask Ownership & Switching ──────────────────────────────
  const prevConceptIdRef = useRef<string | null>(activeConceptId);
  const smartRequestRef = useRef(0);
  const tierPaintRef = useRef(0);
  const navigateWithMask = async (navigate: () => void) => {
    const canvas = maskCanvasRef.current;
    const id = useProjectStore.getState().activeConceptId;
    if (canvas && id) {
      const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/png'));
      if (blob) updateConceptMask(id, blob, URL.createObjectURL(blob));
    }
    navigate();
  };
  useEffect(() => {
    if (prevConceptIdRef.current !== activeConceptId) {
      const pId = prevConceptIdRef.current;
      
      // 1) Save current mask to previous concept asynchronously
      if (pId && maskCanvasRef.current) {
        const mc = maskCanvasRef.current;
        // Check if there is actual drawn mask content by checking pixels?
        // For simplicity, always save.
        mc.toBlob((blob) => {
          if (blob) {
            const url = URL.createObjectURL(blob);
            updateConceptMask(pId, blob, url);
          }
        }, 'image/png');
      }

      prevConceptIdRef.current = activeConceptId;
    }
  }, [activeConceptId, activeConcept, updateConceptMask]);
  const [isSegmenting, setIsSegmenting] = useState(false);
  const [segmentDone, setSegmentDone] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const isSubmittingRef = useRef(false);

  const [showMultiPrompt, setShowMultiPrompt] = useState(false);
  const [isPromptFading, setIsPromptFading] = useState(false);
  const promptFadeTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const promptShownAtRef = useRef<number>(0);
  const promptInitialMouseRef = useRef<{ x: number; y: number } | null>(null);

  const dismissPrompt = useCallback((immediate = false) => {
    if (promptFadeTimerRef.current) {
      clearTimeout(promptFadeTimerRef.current);
      promptFadeTimerRef.current = null;
    }
    if (immediate) {
      setShowMultiPrompt(false);
      setIsPromptFading(false);
      promptInitialMouseRef.current = null;
    } else {
      setIsPromptFading(true);
      promptFadeTimerRef.current = setTimeout(() => {
        setShowMultiPrompt(false);
        setIsPromptFading(false);
        promptInitialMouseRef.current = null;
      }, 2000);
    }
  }, []);

  const generationSettings = useGenerationSettings();
  const { cadfit, generateTexture, modelVersion, hwTier, genSettings, basRelief, setBasRelief, basReliefScale, enhancementMode, integrationMethod, wkLambda, wkMu, meshUpscale, setMeshUpscale, meshUpscaleLevel, autoDisplacement } = generationSettings;

  // Universal scroll tracking and auto-fit helpers
  const [canScrollDown, setCanScrollDown] = useState(false);
  const [footerHeight, setFooterHeight] = useState(96);
  const settingsScrollRef = useRef<HTMLDivElement>(null);
  const contentWrapperRef = useRef<HTMLDivElement>(null);
  const optionsSectionRef = useRef<HTMLDivElement>(null);
  const footerRef = useRef<HTMLDivElement>(null);
  const lastInteractedSectionRef = useRef<HTMLElement | null>(null);
  const prevContentHeightRef = useRef<number>(0);
  const isInitialMountRef = useRef(true);

  const checkScroll = useCallback(() => {
    const el = settingsScrollRef.current;
    if (!el) return;
    const hasMore = el.scrollHeight - el.scrollTop - el.clientHeight > 12;
    setCanScrollDown(hasMore);
  }, []);

  // Ensure sidebar starts strictly at the top on mount and prevent initial auto-scrolling
  useEffect(() => {
    if (settingsScrollRef.current) {
      settingsScrollRef.current.scrollTop = 0;
    }
    checkScroll();

    const timer = setTimeout(() => {
      isInitialMountRef.current = false;
      if (settingsScrollRef.current) {
        settingsScrollRef.current.scrollTop = 0;
      }
      checkScroll();
    }, 500);

    return () => clearTimeout(timer);
  }, [checkScroll]);

  // Universal auto-scroll logic: adjusts scroll position ONLY when a user-interacted menu/section expands
  // so that newly opened content fits by the bottom element without pushing the section top off-screen.
  const adjustScrollToFit = useCallback((targetEl?: HTMLElement | null) => {
    if (isInitialMountRef.current) return;
    const container = settingsScrollRef.current;
    if (!container) return;

    const target = targetEl || lastInteractedSectionRef.current;
    if (!target) return;

    const containerRect = container.getBoundingClientRect();
    const targetRect = target.getBoundingClientRect();

    // Coordinates in container scroll space
    const targetTopInScroll = (targetRect.top - containerRect.top) + container.scrollTop;
    const targetBottomInScroll = (targetRect.bottom - containerRect.top) + container.scrollTop;

    // Ideal scrollTop to align the bottom of the section with the bottom of the container
    const idealScrollTopForBottom = targetBottomInScroll - container.clientHeight + 16;
    // Ideal scrollTop to align the top of the section with the top of the container
    const maxScrollTopForTop = Math.max(0, targetTopInScroll - 8);

    // If bottom is already in view (or above bottom), no need to scroll
    if (idealScrollTopForBottom <= container.scrollTop + 2) {
      return;
    }

    // Scroll up as much as needed to fit the bottom, but never push the top above the container top
    const desiredScrollTop = Math.min(idealScrollTopForBottom, maxScrollTopForTop);

    if (desiredScrollTop > container.scrollTop + 3) {
      container.scrollTo({
        top: desiredScrollTop,
        behavior: 'smooth',
      });
    }
  }, []);

  const triggerFitScroll = useCallback((targetEl?: HTMLElement | null) => {
    if (isInitialMountRef.current) return () => {};
    // Check repeatedly across typical transition frames (80ms, 180ms, 300ms, 450ms)
    const t1 = setTimeout(() => { adjustScrollToFit(targetEl); checkScroll(); }, 80);
    const t2 = setTimeout(() => { adjustScrollToFit(targetEl); checkScroll(); }, 180);
    const t3 = setTimeout(() => { adjustScrollToFit(targetEl); checkScroll(); }, 300);
    const t4 = setTimeout(() => { adjustScrollToFit(targetEl); checkScroll(); }, 450);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      clearTimeout(t4);
    };
  }, [adjustScrollToFit, checkScroll]);

  const handleToggleBasRelief = useCallback(() => {
    setBasRelief(v => {
      const next = !v;
      if (next) {
        triggerFitScroll(optionsSectionRef.current);
      }
      return next;
    });
  }, [triggerFitScroll]);

  const handleToggleMeshUpscale = useCallback(() => {
    setMeshUpscale(v => {
      const next = !v;
      if (next) {
        triggerFitScroll(optionsSectionRef.current);
      }
      return next;
    });
  }, [triggerFitScroll]);

  useEffect(() => {
    if (footerRef.current) {
      setFooterHeight(footerRef.current.offsetHeight);
    }
  }, []);

  useEffect(() => {
    const el = settingsScrollRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      checkScroll();
      if (footerRef.current) {
        setFooterHeight(footerRef.current.offsetHeight);
      }
    });
    ro.observe(el);
    if (footerRef.current) ro.observe(footerRef.current);
    return () => ro.disconnect();
  }, [checkScroll]);

  // Universal ResizeObserver on content wrapper: detects expanding elements after user interaction
  useEffect(() => {
    const contentEl = contentWrapperRef.current;
    if (!contentEl) return;

    const ro = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const height = entry.contentRect.height;
        if (!isInitialMountRef.current && prevContentHeightRef.current > 0 && height > prevContentHeightRef.current + 8) {
          if (lastInteractedSectionRef.current) {
            triggerFitScroll(lastInteractedSectionRef.current);
          }
        }
        prevContentHeightRef.current = height;
      }
      checkScroll();
    });

    ro.observe(contentEl);
    return () => ro.disconnect();
  }, [triggerFitScroll, checkScroll]);

  useEffect(() => {
    checkScroll();
  }, [basRelief, meshUpscale, enhancementMode, integrationMethod, checkScroll]);

  const [zoom, setZoom] = useState(1);
  const zoomRef = useRef(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const panRef = useRef({ x: 0, y: 0 });
  const isPanningRef = useRef(false);
  const panStartRef = useRef({ x: 0, y: 0 });
  const [isSpacePressed, setIsSpacePressed] = useState(false);
  const isSpaceRef = useRef(false);
  const isUserZoomedRef = useRef(false);
  const [isAdaptiveFit, setIsAdaptiveFit] = useState(true);
  const isAdaptiveFitRef = useRef(true);
  const [showZoomMenu, setShowZoomMenu] = useState(false);
  const zoomControlRef = useRef<HTMLDivElement>(null);

  const smartStrokePointsRef = useRef<{ x: number; y: number }[]>([]);

  const brushModeRef = useRef<'add' | 'subtract'>('add');
  const [isAltPressed, setIsAltPressed] = useState(false);
  const isAltRef = useRef(false);

  const toolModeRef = useRef<ToolMode | null>(null);
  const brushSizeRef = useRef(22);
  const isCtrlRef = useRef(false);
  const [isCtrlPressed, setIsCtrlPressed] = useState(false);
  const segEngine = useDevStore((s) => s.segEngine);
  const enableTieredSegmentation = useDevStore((s) => s.enableTieredSegmentation);

  useEffect(() => { toolModeRef.current = toolMode; }, [toolMode]);
  useEffect(() => { brushSizeRef.current = brushSize; }, [brushSize]);
  useEffect(() => { isCtrlRef.current = isCtrlPressed; }, [isCtrlPressed]);
  useEffect(() => { brushModeRef.current = brushMode; }, [brushMode]);
  useEffect(() => { isAltRef.current = isAltPressed; }, [isAltPressed]);

  // Keyboard shortcuts (Ctrl = Erase mode, Alt = Subtract mode, Space = Pan mode)
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === 'Control') setIsCtrlPressed(true);
      if (e.key === 'Alt') {
        e.preventDefault();
        setIsAltPressed(true);
      }
      if (e.code === 'Space' && !['INPUT', 'TEXTAREA', 'BUTTON'].includes((e.target as HTMLElement)?.tagName)) {
        e.preventDefault();
        setIsSpacePressed(true);
        isSpaceRef.current = true;
      }
    };
    const up = (e: KeyboardEvent) => {
      if (e.key === 'Control') setIsCtrlPressed(false);
      if (e.key === 'Alt') {
        setIsAltPressed(false);
      }
      if (e.code === 'Space') {
        setIsSpacePressed(false);
        isSpaceRef.current = false;
      }
    };
    window.addEventListener('keydown', down); window.addEventListener('keyup', up);
    return () => { window.removeEventListener('keydown', down); window.removeEventListener('keyup', up); };
  }, []);

  const bgImgRef = useRef<HTMLImageElement | null>(null);
  const isPainting = useRef(false);
  const lastPos = useRef<{ x: number; y: number } | null>(null);
  const [imgNaturalW, setImgNaturalW] = useState(1);
  const [imgNaturalH, setImgNaturalH] = useState(1);
  const drawCompositeRef = useRef<(() => void) | null>(null);

  // ── Composite renderer ──────────────────────────────────────
  const drawComposite = useCallback(() => {
    const canvas = canvasRef.current; if (!canvas) return;
    const ctx = canvas.getContext('2d'); if (!ctx) return;
    const bgImg = bgImgRef.current; if (!bgImg) return;

    if (canvas.width !== bgImg.naturalWidth) canvas.width = bgImg.naturalWidth;
    if (canvas.height !== bgImg.naturalHeight) canvas.height = bgImg.naturalHeight;

    const mc = maskCanvasRef.current;
    if (mc) {
      if (mc.width !== bgImg.naturalWidth) mc.width = bgImg.naturalWidth;
      if (mc.height !== bgImg.naturalHeight) mc.height = bgImg.naturalHeight;
    }
    const hasMask = mc && segmentDone;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (hasMask) {
      ctx.filter = 'saturate(0.25) brightness(0.55)';
      ctx.drawImage(bgImg, 0, 0);
      ctx.filter = 'none';

      const rect = canvas.getBoundingClientRect();
      const scale = rect.width > 0 ? canvas.width / rect.width : 1;
      const outW = 3 * scale;
      ctx.save();
      const off = document.createElement('canvas');
      off.width = canvas.width; off.height = canvas.height;
      const offCtx = off.getContext('2d');
      if (offCtx) {
        offCtx.drawImage(mc, 0, 0);
        offCtx.globalCompositeOperation = 'source-in';
        offCtx.fillStyle = '#3B82F6';
        offCtx.fillRect(0, 0, canvas.width, canvas.height);
        for (const [dx, dy] of [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]] as [number, number][]) {
          ctx.drawImage(off, dx * outW, dy * outW);
        }
        ctx.shadowColor = 'rgba(59,130,246,0.7)'; ctx.shadowBlur = outW * 3;
        ctx.drawImage(off, 0, 0);
      }
      ctx.restore();
      ctx.drawImage(mc, 0, 0);
    } else {
      ctx.drawImage(bgImg, 0, 0);
    }
  }, [segmentDone]);

  useEffect(() => { drawCompositeRef.current = drawComposite; }, [drawComposite]);

  // ── 4-Tier Progressive Ingestion Pipeline Hook ────────────────────────
  const tieredSeg = useTieredSegmentation({
    onTier0Proposal: (bbox) => {
      console.log('[Tier 0] Frame 1 bounding box handles visible:', bbox);
    },
    onTier1Proposal: (bbox, previewUrl, isCurrent) => {
      const paintId = ++tierPaintRef.current;
      console.log('[Tier 1] Salient object snapped:', bbox);
      const mc = maskCanvasRef.current;
      if (mc && previewUrl) {
        const img = new Image();
        img.onload = () => {
          if (!isCurrent() || paintId !== tierPaintRef.current) return;
          if (mc.width !== img.naturalWidth) mc.width = img.naturalWidth;
          if (mc.height !== img.naturalHeight) mc.height = img.naturalHeight;
          const mctx = mc.getContext('2d');
          if (mctx) {
            mctx.clearRect(0, 0, mc.width, mc.height);
            mctx.drawImage(img, 0, 0);
            setSegmentDone(true);
            drawCompositeRef.current?.();
          }
        };
        img.src = previewUrl;
      }
    },
    onTier2Complete: (rgbaB64, bbox, qualityGates, isCurrent) => {
      const paintId = ++tierPaintRef.current;
      console.log('[Tier 2] BiRefNet production matte complete. BBox:', bbox, 'Quality Gates:', qualityGates);
      const mc = maskCanvasRef.current;
      if (mc && rgbaB64) {
        applyMaskFromBase64(rgbaB64, mc, false, () => {
          setSegmentDone(true);
          drawCompositeRef.current?.();
        }, () => isCurrent() && paintId === tierPaintRef.current);
      }
    },
  });

  // ── Google Circle-to-Search style Lasso Overlay ─────────────
  const renderLassoOverlay = useCallback((curX?: number, curY?: number) => {
    const oc = overlayCanvasRef.current;
    const mc = canvasRef.current;
    if (!oc || !mc) return;
    const ctx = oc.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, oc.width, oc.height);

    const pts = lassoPointsRef.current;
    if (!pts.length) return;

    const mainRect = mc.getBoundingClientRect();
    const ocRect = oc.getBoundingClientRect();
    const scale = mainRect.width / mc.width;

    ctx.save();
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      const sx = pts[i].x * scale + (mainRect.left - ocRect.left);
      const sy = pts[i].y * scale + (mainRect.top - ocRect.top);
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }

    // Dynamic Google neon gradient
    let minX = pts[0].x, maxX = pts[0].x, minY = pts[0].y, maxY = pts[0].y;
    for (const p of pts) {
      if (p.x < minX) minX = p.x;
      if (p.x > maxX) maxX = p.x;
      if (p.y < minY) minY = p.y;
      if (p.y > maxY) maxY = p.y;
    }
    const sx1 = minX * scale + (mainRect.left - ocRect.left);
    const sy1 = minY * scale + (mainRect.top - ocRect.top);
    const sx2 = maxX * scale + (mainRect.left - ocRect.left);
    const sy2 = maxY * scale + (mainRect.top - ocRect.top);

    const grad = ctx.createLinearGradient(sx1, sy1, sx2, sy2);
    grad.addColorStop(0, '#38BDF8');    // Electric Cyan
    grad.addColorStop(0.35, '#818CF8'); // Periwinkle / Blue
    grad.addColorStop(0.7, '#A78BFA');  // Violet
    grad.addColorStop(1, '#F472B6');    // Fuchsia glow

    // Soft translucent wash inside the gesture loop
    ctx.fillStyle = 'rgba(56, 189, 248, 0.09)';
    ctx.fill();

    // Outer neon glow stroke
    ctx.shadowColor = 'rgba(56, 189, 248, 0.9)';
    ctx.shadowBlur = 14;
    ctx.strokeStyle = grad;
    ctx.lineWidth = 3.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.stroke();

    // Secondary crisp center line
    ctx.shadowBlur = 0;
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.85)';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // Glowing spark dot at head
    if (curX !== undefined && curY !== undefined) {
      const ox = curX - ocRect.left;
      const oy = curY - ocRect.top;
      ctx.beginPath();
      ctx.arc(ox, oy, 4.5, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.shadowColor = '#38BDF8';
      ctx.shadowBlur = 12;
      ctx.fill();
    }
    ctx.restore();
  }, []);

  const playLassoRipple = useCallback((minX: number, minY: number, maxX: number, maxY: number) => {
    const oc = overlayCanvasRef.current;
    const mc = canvasRef.current;
    if (!oc || !mc) return;
    const ctx = oc.getContext('2d');
    if (!ctx) return;

    const mainRect = mc.getBoundingClientRect();
    const ocRect = oc.getBoundingClientRect();
    const scale = mainRect.width / mc.width;

    const cx = ((minX + maxX) / 2) * scale + (mainRect.left - ocRect.left);
    const cy = ((minY + maxY) / 2) * scale + (mainRect.top - ocRect.top);
    const baseR = (Math.max(maxX - minX, maxY - minY) / 2) * scale;

    const start = performance.now();
    const duration = 300;
    const animate = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      ctx.clearRect(0, 0, oc.width, oc.height);

      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, baseR * (1 + progress * 0.22), 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(56, 189, 248, ${0.85 * (1 - progress)})`;
      ctx.lineWidth = 3.5 * (1 - progress);
      ctx.shadowColor = '#38BDF8';
      ctx.shadowBlur = 14;
      ctx.stroke();
      ctx.restore();

      if (progress < 1) {
        requestAnimationFrame(animate);
      } else {
        ctx.clearRect(0, 0, oc.width, oc.height);
      }
    };
    requestAnimationFrame(animate);
  }, []);

  // ── Smart Brush Dynamic Overlay & Cursor ─────────────────────
  const renderSmartBrushOverlay = useCallback((clientX: number, clientY: number) => {
    const oc = overlayCanvasRef.current;
    const mc = canvasRef.current;
    if (!oc || !mc) return;
    const ctx = oc.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, oc.width, oc.height);

    const mainRect = mc.getBoundingClientRect();
    const ocRect = oc.getBoundingClientRect();
    const scale = mainRect.width / mc.width;
    const toScreen = (p: { x: number; y: number }) => ({
      x: p.x * scale + (mainRect.left - ocRect.left),
      y: p.y * scale + (mainRect.top - ocRect.top),
    });

    const isSubtract = brushModeRef.current === 'subtract' || isAltRef.current || isCtrlRef.current;
    const strokeColor = isSubtract ? 'rgba(244, 63, 94, 0.40)' : 'rgba(56, 189, 248, 0.40)';
    const glowColor = isSubtract ? 'rgba(244, 63, 94, 0.65)' : 'rgba(56, 189, 248, 0.65)';
    const cssR = Math.max(3, (brushSizeRef.current / 2) * scale);

    // 1. Draw continuous smooth stroke if dragging
    const pts = smartStrokePointsRef.current;
    if (pts.length > 0) {
      ctx.save();
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.lineWidth = Math.max(4, cssR * 2);
      ctx.strokeStyle = strokeColor;
      ctx.shadowColor = glowColor;
      ctx.shadowBlur = 10;

      ctx.beginPath();
      const p0 = toScreen(pts[0]);
      ctx.moveTo(p0.x, p0.y);
      if (pts.length === 1) {
        ctx.arc(p0.x, p0.y, Math.max(2, cssR), 0, Math.PI * 2);
        ctx.fillStyle = strokeColor;
        ctx.fill();
      } else {
        for (let i = 1; i < pts.length - 1; i++) {
          const pCurrent = toScreen(pts[i]);
          const pNext = toScreen(pts[i + 1]);
          const midX = (pCurrent.x + pNext.x) / 2;
          const midY = (pCurrent.y + pNext.y) / 2;
          ctx.quadraticCurveTo(pCurrent.x, pCurrent.y, midX, midY);
        }
        const pLast = toScreen(pts[pts.length - 1]);
        ctx.lineTo(pLast.x, pLast.y);
        ctx.stroke();
      }
      ctx.restore();
    }

    // 2. Draw standard circular brush cursor at pointer position
    const ox = clientX - ocRect.left;
    const oy = clientY - ocRect.top;

    ctx.save();
    // Contrast dark ring
    ctx.beginPath();
    ctx.arc(ox, oy, cssR, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(0, 0, 0, 0.55)';
    ctx.lineWidth = 2.5;
    ctx.stroke();

    // Vibrant mode ring
    const ringCol = isSubtract ? '#F43F5E' : '#38BDF8';
    ctx.beginPath();
    ctx.arc(ox, oy, cssR, 0, Math.PI * 2);
    ctx.strokeStyle = ringCol;
    ctx.lineWidth = 1.5;
    ctx.shadowColor = ringCol;
    ctx.shadowBlur = 6;
    ctx.stroke();

    // Subtle center indicator (+ or -)
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 1.5;
    ctx.shadowColor = 'rgba(0, 0, 0, 0.8)';
    ctx.shadowBlur = 3;
    ctx.beginPath();
    ctx.moveTo(ox - 3.5, oy);
    ctx.lineTo(ox + 3.5, oy);
    if (!isSubtract) {
      ctx.moveTo(ox, oy - 3.5);
      ctx.lineTo(ox, oy + 3.5);
    }
    ctx.stroke();
    ctx.restore();
  }, []);

  // ── Cursor + seed-dot overlay ───────────────────────────────
  const drawCursorOverlay = useCallback((clientX: number, clientY: number) => {
    const oc = overlayCanvasRef.current;
    const mc = canvasRef.current;
    if (!oc || !mc) return;
    const ctx = oc.getContext('2d'); if (!ctx) return;

    const mode = toolModeRef.current;
    if (!mode) {
      ctx.clearRect(0, 0, oc.width, oc.height);
      return;
    }
    if (mode === 'lasso') {
      if (isPainting.current) return;
      ctx.clearRect(0, 0, oc.width, oc.height);
      const rect = oc.getBoundingClientRect();
      const ox = clientX - rect.left;
      const oy = clientY - rect.top;

      ctx.save();
      ctx.beginPath();
      ctx.arc(ox, oy, 8, 0, Math.PI * 2);
      ctx.strokeStyle = '#38BDF8';
      ctx.lineWidth = 2;
      ctx.shadowColor = 'rgba(56, 189, 248, 0.85)';
      ctx.shadowBlur = 10;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(ox, oy, 2.5, 0, Math.PI * 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.fill();

      const L = 5;
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.9)';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(ox - 11, oy); ctx.lineTo(ox - 11 + L, oy);
      ctx.moveTo(ox + 11, oy); ctx.lineTo(ox + 11 - L, oy);
      ctx.moveTo(ox, oy - 11); ctx.lineTo(ox, oy - 11 + L);
      ctx.moveTo(ox, oy + 11); ctx.lineTo(ox, oy + 11 - L);
      ctx.stroke();
      ctx.restore();
      return;
    }

    if (mode === 'smart-brush') {
      renderSmartBrushOverlay(clientX, clientY);
      return;
    }

    ctx.clearRect(0, 0, oc.width, oc.height);

    const isBrush = mode === 'brush-add' || mode === 'brush-remove';
    if (!isBrush) return;

    const rect = oc.getBoundingClientRect();
    const ox = clientX - rect.left;
    const oy = clientY - rect.top;
    const mainRect2 = mc.getBoundingClientRect();
    const cssR = (brushSizeRef.current / 2) / (mc.width / mainRect2.width);
    const ringCol = mode === 'brush-remove' ? 'rgba(255,80,80,0.95)'
      : (mode === 'brush-add' && isCtrlRef.current) ? 'rgba(255,130,130,0.95)'
        : mode === 'brush-add' ? 'rgba(80,220,120,0.95)'
          : isCtrlRef.current ? 'rgba(255,120,120,0.95)'
            : 'rgba(80,200,255,0.95)';

    ctx.save(); ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = 4;
    ctx.beginPath(); ctx.arc(ox, oy, cssR, 0, Math.PI * 2);
    ctx.strokeStyle = ringCol; ctx.lineWidth = 1.5; ctx.stroke(); ctx.restore();

    ctx.save(); ctx.beginPath(); ctx.arc(ox, oy, Math.max(1, cssR - 1), 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(0,0,0,0.3)'; ctx.lineWidth = 0.75; ctx.stroke(); ctx.restore();

    const C = 5; ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,0.85)'; ctx.lineWidth = 1;
    ctx.shadowColor = 'rgba(0,0,0,0.6)'; ctx.shadowBlur = 3; ctx.beginPath();
    ctx.moveTo(ox - C, oy); ctx.lineTo(ox + C, oy);
    ctx.moveTo(ox, oy - C); ctx.lineTo(ox, oy + C); ctx.stroke(); ctx.restore();
  }, [renderSmartBrushOverlay]);

  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    const overlay = overlayCanvasRef.current, container = containerRef.current;
    if (!overlay || !container) return;
    const ro = new ResizeObserver(() => {
      overlay.width = container.clientWidth;
      overlay.height = container.clientHeight;
      setContainerSize({ width: container.clientWidth, height: container.clientHeight });
    });
    ro.observe(container);
    return () => ro.disconnect();
  }, []);

  // Canvas pixel dimensions (1:1 native mapping to source image)
  const canvasHeight = imgNaturalH > 1 ? imgNaturalH : (bgImgRef.current?.naturalHeight || 600);
  const canvasWidth = imgNaturalW > 1 ? imgNaturalW : (bgImgRef.current?.naturalWidth || 600);

  // Usable viewport container space with clean margins
  const paddingX = 48;
  const paddingY = 48;
  const availW = containerSize.width > paddingX ? containerSize.width - paddingX : containerSize.width;
  const availH = containerSize.height > paddingY ? containerSize.height - paddingY : containerSize.height;

  const getFitToViewScale = useCallback(() => {
    if (canvasWidth <= 0 || canvasHeight <= 0 || availW <= 0 || availH <= 0) return 1;
    return Math.min(availW / canvasWidth, availH / canvasHeight);
  }, [canvasWidth, canvasHeight, availW, availH]);

  const getFitWidthScale = useCallback(() => {
    if (canvasWidth <= 0 || availW <= 0) return 1;
    return availW / canvasWidth;
  }, [canvasWidth, availW]);

  const getFitHeightScale = useCallback(() => {
    if (canvasHeight <= 0 || availH <= 0) return 1;
    return availH / canvasHeight;
  }, [canvasHeight, availH]);

  // Adaptive Fit: automatically maintain fitted scale unless manually zoomed/panned
  useEffect(() => {
    if (isAdaptiveFit && canvasWidth > 1 && canvasHeight > 1 && availW > 0 && availH > 0) {
      const fit = Math.min(availW / canvasWidth, availH / canvasHeight);
      const rounded = Math.round(fit * 100) / 100;
      setZoom(rounded);
      zoomRef.current = rounded;
      setPan({ x: 0, y: 0 });
      panRef.current = { x: 0, y: 0 };
    }
  }, [imageUrl, canvasWidth, canvasHeight, availW, availH, isAdaptiveFit]);

  // Click-outside listener for zoom menu
  useEffect(() => {
    if (!showZoomMenu) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (zoomControlRef.current && !zoomControlRef.current.contains(e.target as Node)) {
        setShowZoomMenu(false);
      }
    };
    window.addEventListener('mousedown', handleClickOutside);
    return () => window.removeEventListener('mousedown', handleClickOutside);
  }, [showZoomMenu]);

  // Close zoom menu during drafting/loading animation
  useEffect(() => {
    if (isDraftLoading) {
      setShowZoomMenu(false);
    }
  }, [isDraftLoading]);

  // Keyboard zoom shortcuts (+, -, Ctrl+0, Ctrl+1, Escape)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName?.toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

      if (e.key === 'Escape') {
        setShowZoomMenu(false);
        return;
      }

      if (isDraftLoading) return;

      if (e.key === '+' || e.key === '=' || ((e.ctrlKey || e.metaKey) && (e.key === '+' || e.key === '='))) {
        e.preventDefault();
        setIsAdaptiveFit(false);
        isAdaptiveFitRef.current = false;
        isUserZoomedRef.current = true;
        const next = Math.min(8, Math.round((zoomRef.current * 1.2) * 100) / 100);
        zoomRef.current = next;
        setZoom(next);
      } else if (e.key === '-' || e.key === '_' || ((e.ctrlKey || e.metaKey) && (e.key === '-' || e.key === '_'))) {
        e.preventDefault();
        setIsAdaptiveFit(false);
        isAdaptiveFitRef.current = false;
        isUserZoomedRef.current = true;
        const next = Math.max(0.1, Math.round((zoomRef.current / 1.2) * 100) / 100);
        zoomRef.current = next;
        setZoom(next);
      } else if ((e.ctrlKey || e.metaKey) && e.key === '0') {
        e.preventDefault();
        setIsAdaptiveFit(true);
        isAdaptiveFitRef.current = true;
        isUserZoomedRef.current = false;
        const target = getFitToViewScale();
        setZoom(target);
        zoomRef.current = target;
        setPan({ x: 0, y: 0 });
        panRef.current = { x: 0, y: 0 };
      } else if ((e.ctrlKey || e.metaKey) && e.key === '1') {
        e.preventDefault();
        setIsAdaptiveFit(false);
        isAdaptiveFitRef.current = false;
        isUserZoomedRef.current = true;
      } else if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'Z')) {
        e.preventDefault();
        if (e.shiftKey) {
          redoMask();
        } else {
          undoMask();
        }
        return;
      } else if ((e.ctrlKey || e.metaKey) && (e.key === 'y' || e.key === 'Y')) {
        e.preventDefault();
        redoMask();
        return;
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [getFitToViewScale, undoMask, redoMask]);

  // ── Image loader ────────────────────────────────────────────
  const loadBgImage = useCallback(async (): Promise<HTMLImageElement> => {
    if (bgImgRef.current && bgImgRef.current.src === imageUrl) return bgImgRef.current;
    return new Promise((resolve, reject) => {
      const img = new Image(); img.crossOrigin = 'Anonymous';
      img.onload = () => { bgImgRef.current = img; setImgNaturalW(img.naturalWidth); setImgNaturalH(img.naturalHeight); resolve(img); };
      img.onerror = reject; img.src = imageUrl;
    });
  }, [imageUrl]);

  const handleRegeneratePrompt = useCallback(async (customPrompt?: string, customModelId?: string, customViewMode?: string) => {
    const targetPrompt = (customPrompt ?? currentPrompt ?? prompt ?? '').trim();
    if (!targetPrompt || isRegenerating || isSegmenting) return;
    setIsRegenerating(true);
    setRerollError(null);
    setSelectedRailId('pending-reroll');
    try {
      const activeModelId = customModelId || selectedModelId || modelId || localStorage.getItem('genie3d:selected_model') || 'flux2-klein-4b';
      const enable3DOpt = localStorage.getItem('genie3d:reconstruction_view_optimizer') !== 'false';
      const viewMode = customViewMode || selectedViewMode || localStorage.getItem('genie3d:reconstruction_view_mode') || 'auto';
      const fd = new FormData();
      fd.append('prompt', targetPrompt);
      fd.append('model_id', activeModelId);
      fd.append('view_mode', viewMode);
      fd.append('enable_view_optimizer', String(enable3DOpt));
      // Keep a supervised-restart retry deterministic rather than asking the
      // restarted backend to choose a different concept seed.
      fd.append('seed', String(Math.floor(100000 + Math.random() * 999899999)));
      const res = await postReferenceGeneration(API, fd);
      if (!res.ok) {
        let message = `Re-roll error: ${res.statusText}`;
        try {
          const payload = await res.json();
          message = payload.error || payload.detail || message;
        } catch {}
        throw new Error(message);
      }
      const data = await res.json();
      if (!data.image_b64) throw new Error('No concept image received');

      const byteChars = atob(data.image_b64);
      const byteNums = new Array(byteChars.length);
      for (let i = 0; i < byteChars.length; i++) {
        byteNums[i] = byteChars.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNums);
      const blob = new Blob([byteArray], { type: 'image/png' });
      const newUrl = URL.createObjectURL(blob);

      setRerollProgress(100);
      await new Promise(r => setTimeout(r, 120));
      bgImgRef.current = null;
      useProjectStore.getState().recordConceptIteration(blob, newUrl, targetPrompt, data.view_plan, 'generated');
    } catch (err) {
      console.error('Re-roll concept failed:', err);
      setRerollError(err instanceof Error ? err.message : String(err));
      setRerollPickerOpen(true);
    } finally {
      setSelectedRailId(null);
      setIsRegenerating(false);
    }
  }, [currentPrompt, prompt, selectedModelId, modelId, selectedViewMode, isRegenerating, isSegmenting]);

  const handleRerollSubmit = async () => {
    const clean = editablePrompt.trim();
    if (!clean || isRegenerating || isConceptLoading) return;
    setCurrentPrompt(clean);
    setRerollPickerOpen(false);
    await handleRegeneratePrompt(clean, selectedModelId, selectedViewMode);
  };



  // ── Auto-segment ─────────────────────────────────────────────
  const runAutoSegment = useCallback(async (isInitial = false) => {
    if (!imageFile) return;
    const jobConceptId = activeConceptId;
    setIsSegmenting(true); setSegmentDone(false);
    try {
      const bgImg = await loadBgImage();
      const off = document.createElement('canvas'); off.width = bgImg.naturalWidth; off.height = bgImg.naturalHeight;
      const offCtx = off.getContext('2d');
      if (offCtx) {
        offCtx.drawImage(bgImg, 0, 0);
        const d = offCtx.getImageData(0, 0, off.width, off.height).data;
        let transparent = 0; const sampled = Math.floor((d.length / 4) / 4);
        for (let i = 3; i < d.length; i += 16) if (d[i] < 128) transparent++;
        if (sampled > 0 && transparent / sampled > 0.03) {
          console.log('[SegmentView] Transparent PNG detected: completely bypassing auto segmentation.');
          const mc = maskCanvasRef.current;
          if (mc) {
            mc.width = bgImg.naturalWidth; mc.height = bgImg.naturalHeight;
            const mctx = mc.getContext('2d');
            if (mctx) {
              mctx.clearRect(0, 0, mc.width, mc.height);
              mctx.drawImage(bgImg, 0, 0);
            }
          }
          setSegmentDone(true);
          drawCompositeRef.current?.();
          setIsSegmenting(false);
          pushMaskSnapshot();
          return;
        }
      }
      try {
        const {
          segEngine,
          segMode,
          fillCavities,
          stripShadows,
          smoothBoundaries,
          alphaThreshold,
          maxHoleArea,
          minIslandArea,
        } = useDevStore.getState();

        const fd = new FormData();
        fd.append('image', imageFile, imageFile.name);
        fd.append('mode', 'auto');
        fd.append('engine_id', segEngine || 'birefnet_general');
        fd.append('extraction_mode', segMode || 'whole-object');
        fd.append('fill_cavities', String(fillCavities ?? true));
        fd.append('strip_shadows', String(stripShadows ?? true));
        fd.append('smooth_boundaries', String(smoothBoundaries ?? true));
        fd.append('alpha_threshold', String(alphaThreshold ?? 16));
        fd.append('max_hole_area', String(maxHoleArea ?? 50000));
        fd.append('min_island_area', String(minIslandArea ?? 2000));

        const res = await fetch(`${API}/segment_sam2`, { method: 'POST', body: fd });
        if (!res.ok) throw new Error(`API error: ${res.statusText}`);
        const data = await res.json();
        const mc = maskCanvasRef.current;

        // If this was the initial pass right after drop AND multiple objects were detected:
        if (isInitial && data.multiple_objects_detected) {
          console.log(`[SegmentView] Multiple objects detected (${data.object_count || 2} items). Prompting Circle-to-Select.`);
          resetToolState();
          setActiveTool('lasso');
          setSegmentDone(false);
          if (mc) {
            mc.getContext('2d')?.clearRect(0, 0, mc.width, mc.height);
          }
          drawCompositeRef.current?.();
          setShowMultiPrompt(true);
          setIsPromptFading(false);
          promptShownAtRef.current = Date.now();
          promptInitialMouseRef.current = null;
          return;
        }

        if (data.rgba_b64) {
          if (useProjectStore.getState().activeConceptId === jobConceptId && mc) {
            applyMaskFromBase64(data.rgba_b64, mc, false, () => {
              setSegmentDone(true);
              drawCompositeRef.current?.();
              pushMaskSnapshot();
            });
          } else if (jobConceptId) {
            const targetCanvas = document.createElement('canvas');
            targetCanvas.width = bgImg.naturalWidth;
            targetCanvas.height = bgImg.naturalHeight;
            applyMaskFromBase64(data.rgba_b64, targetCanvas, false, () => {
              targetCanvas.toBlob((b) => {
                if (b) updateConceptMask(jobConceptId, b, URL.createObjectURL(b));
              }, 'image/png');
            });
          }
        }
      } catch (apiErr) {
        console.warn('Auto-segmentation failed:', apiErr);
      }
    } catch (err) { console.error('Segmentation failed:', err); }
    finally { setIsSegmenting(false); }
  }, [imageFile, imageUrl, activeConceptId, updateConceptMask]);

  // ── Circle-to-Search Lasso Segmentation ──────────────────────
  const runLassoSegment = useCallback(async (points: { x: number; y: number }[], box: [number, number, number, number]) => {
    if (points.length < 3 || !imageFile) return;
    const jobConceptId = activeConceptId;
    setIsSegmenting(true);
    try {
      const {
        segEngine,
        segMode,
        fillCavities,
        stripShadows,
        smoothBoundaries,
        alphaThreshold,
        maxHoleArea,
        minIslandArea,
      } = useDevStore.getState();

      const fd = new FormData();
      fd.append('image', imageFile, imageFile.name);
      fd.append('mode', 'lasso');
      fd.append('engine_id', segEngine || 'birefnet_general');
      fd.append('extraction_mode', segMode || 'whole-object');
      fd.append('box', JSON.stringify(box));
      fd.append('polygon', JSON.stringify(points.map(p => [Math.round(p.x), Math.round(p.y)])));
      fd.append('fill_cavities', String(fillCavities ?? true));
      fd.append('strip_shadows', String(stripShadows ?? true));
      fd.append('smooth_boundaries', String(smoothBoundaries ?? true));
      fd.append('alpha_threshold', String(alphaThreshold ?? 16));
      fd.append('max_hole_area', String(maxHoleArea ?? 50000));
      fd.append('min_island_area', String(minIslandArea ?? 2000));

      const res = await fetch(`${API}/segment_sam2`, { method: 'POST', body: fd });
      if (!res.ok) throw new Error(`Lasso API error: ${res.statusText}`);
      const data = await res.json();
      const mc = maskCanvasRef.current;
      if (data.rgba_b64) {
        const op = isCtrlRef.current ? 'subtract' : 'replace';
        if (useProjectStore.getState().activeConceptId === jobConceptId && mc) {
          applyMaskFromBase64(data.rgba_b64, mc, op, () => {
            setSegmentDone(true);
            drawCompositeRef.current?.();
          });
        } else if (jobConceptId && activeConcept) {
          const targetCanvas = document.createElement('canvas');
          targetCanvas.width = imgNaturalW || 1024;
          targetCanvas.height = imgNaturalH || 1024;
          // Note: accurate fallback width/height requires bgImg logic similar to runAutoSegment,
          // but we can just use imgNaturalW state for offscreen drawing.
          applyMaskFromBase64(data.rgba_b64, targetCanvas, op, () => {
            targetCanvas.toBlob((b) => {
              if (b) updateConceptMask(jobConceptId, b, URL.createObjectURL(b));
            }, 'image/png');
          });
        }
      }
    } catch (err) {
      console.error('Circle-to-Select lasso segmentation failed:', err);
    } finally {
      setIsSegmenting(false);
      const oc = overlayCanvasRef.current;
      if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
    }
  }, [imageFile, activeConceptId, updateConceptMask, activeConcept, imgNaturalW, imgNaturalH]);

  useEffect(() => {
    let cancelled = false;
    smartRequestRef.current++;
    setIsSegmenting(false);
    bgImgRef.current = null;
    setSegmentDone(false);
    dismissPrompt(true);
    if (!imageUrl) return;
    loadBgImage().then(async (bgImg) => {
      if (cancelled) return;
      drawCompositeRef.current?.();
      const canvas = maskCanvasRef.current;
      if (canvas) {
        canvas.width = bgImg.naturalWidth;
        canvas.height = bgImg.naturalHeight;
      }
      const savedMask = useProjectStore.getState().conceptIterations.find(c => c.id === activeConceptId)?.maskUrl;
      if (savedMask && canvas) {
        const mask = new Image();
        mask.onload = () => {
          if (cancelled) return;
          canvas.getContext('2d')?.drawImage(mask, 0, 0);
          setSegmentDone(true);
        };
        mask.src = savedMask;
      } else if (enableTieredSegmentation && imageFile) {
        await tieredSeg.startIngestion(imageFile, bgImg);
      } else {
        await runAutoSegment(true);
      }
    }).catch(error => { if (!cancelled) console.error('Image loading failed:', error); });
    return () => { cancelled = true; smartRequestRef.current++; tieredSeg.cancel(); };
    // Only a changed source starts ingestion; mask and tool edits preserve it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [imageUrl, imageFile, activeConceptId, enableTieredSegmentation]);

  useEffect(() => {
    drawComposite();
  }, [containerSize.height, segmentDone, drawComposite]);

  const getCanvasCoords = (e: React.MouseEvent, canvas: HTMLCanvasElement) => {
    const rect = canvas.getBoundingClientRect();
    return { x: (e.clientX - rect.left) * (canvas.width / rect.width), y: (e.clientY - rect.top) * (canvas.height / rect.height) };
  };

  const resetToolState = useCallback(() => {
    isPainting.current = false; lastPos.current = null;
    smartStrokePointsRef.current = [];
    lassoPointsRef.current = [];
    const oc = overlayCanvasRef.current;
    if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
  }, []);

  const handleWheel = useCallback((e: React.WheelEvent) => {
    e.preventDefault();
    setIsAdaptiveFit(false);
    isAdaptiveFitRef.current = false;
    isUserZoomedRef.current = true;

    const container = containerRef.current;
    if (!container) return;

    const rect = container.getBoundingClientRect();
    const mouseX = e.clientX - (rect.left + rect.width / 2);
    const mouseY = e.clientY - (rect.top + rect.height / 2);

    const prevZoom = zoomRef.current;
    const factor = e.deltaY < 0 ? 1.15 : (1 / 1.15);
    const nextZoom = Math.min(8, Math.max(0.1, Math.round(prevZoom * factor * 100) / 100));

    if (Math.abs(nextZoom - prevZoom) < 0.001) return;

    // Zoom towards cursor: adjust pan so point under cursor stays invariant
    const scaleChange = nextZoom / prevZoom;
    const currentPan = panRef.current;
    const newPanX = Math.round(mouseX - (mouseX - currentPan.x) * scaleChange);
    const newPanY = Math.round(mouseY - (mouseY - currentPan.y) * scaleChange);

    zoomRef.current = nextZoom;
    setZoom(nextZoom);
    panRef.current = { x: newPanX, y: newPanY };
    setPan({ x: newPanX, y: newPanY });
  }, []);



  // ── Mouse down (Paint / Pan) ─────────────────────────────────
  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button === 1 || e.button === 2 || (e.button === 0 && (isSpaceRef.current || !toolModeRef.current))) {
      e.preventDefault();
      isPanningRef.current = true;
      panStartRef.current = { x: e.clientX - panRef.current.x, y: e.clientY - panRef.current.y };
      return;
    }
    if (e.button === 0) {
      startPaint(e);
    }
  };

  // ── Paint start ─────────────────────────────────────────────
  const startPaint = (e: React.MouseEvent) => {
    const mode = toolModeRef.current;
    if (!mode) return;
    tieredSeg.cancel();
    smartRequestRef.current++;
    setIsSegmenting(false);
    dismissPrompt(true);
    const mc = canvasRef.current; if (!mc) return;
    const { x, y } = getCanvasCoords(e, mc);
    isPainting.current = true;
    lastPos.current = { x, y };

    if (mode === 'lasso') {
      lassoPointsRef.current = [{ x, y }];
      renderLassoOverlay(e.clientX, e.clientY);
      return;
    }

    if (mode === 'smart-brush') {
      smartStrokePointsRef.current = [{ x, y }];
      renderSmartBrushOverlay(e.clientX, e.clientY);
      return;
    }

    if (!segmentDone) setSegmentDone(true);
    paint(e);
  };

  // ── Paint end ───────────────────────────────────────────────
  const endPaint = async () => {
    if (!isPainting.current) return;
    isPainting.current = false; lastPos.current = null;

    if (toolModeRef.current === 'lasso') {
      const pts = [...lassoPointsRef.current];
      lassoPointsRef.current = [];
      if (pts.length < 3) {
        const oc = overlayCanvasRef.current;
        if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
        return;
      }

      let minX = pts[0].x, maxX = pts[0].x, minY = pts[0].y, maxY = pts[0].y;
      for (const p of pts) {
        if (p.x < minX) minX = p.x;
        if (p.x > maxX) maxX = p.x;
        if (p.y < minY) minY = p.y;
        if (p.y > maxY) maxY = p.y;
      }

      const w = maxX - minX;
      const h = maxY - minY;
      if (w >= 10 && h >= 10) {
        playLassoRipple(minX, minY, maxX, maxY);
        await runLassoSegment(pts, [Math.round(minX), Math.round(minY), Math.round(maxX), Math.round(maxY)]);
        pushMaskSnapshot();
      } else {
        const oc = overlayCanvasRef.current;
        if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
      }
      return;
    }

    if (toolModeRef.current === 'smart-brush') {
      const rawPts = [...smartStrokePointsRef.current];
      smartStrokePointsRef.current = [];
      if (rawPts.length === 0) {
        const oc = overlayCanvasRef.current;
        if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
        return;
      }

      const maskCanvas = maskCanvasRef.current;
      const bgImg = bgImgRef.current;
      if (!maskCanvas || !bgImg) return;
      const request = ++smartRequestRef.current;
      const sourceId = activeConceptId;
      const isCurrent = () => request === smartRequestRef.current && useProjectStore.getState().activeConceptId === sourceId;

      const isSubtract = brushModeRef.current === 'subtract' || isAltRef.current || isCtrlRef.current;

      // Calculate stroke bounding box with 15% contextual padding
      let minX = rawPts[0].x, maxX = rawPts[0].x, minY = rawPts[0].y, maxY = rawPts[0].y;
      for (const p of rawPts) {
        if (p.x < minX) minX = p.x;
        if (p.x > maxX) maxX = p.x;
        if (p.y < minY) minY = p.y;
        if (p.y > maxY) maxY = p.y;
      }
      const bw = maxX - minX;
      const bh = maxY - minY;
      const padX = Math.max(12, bw * 0.15);
      const padY = Math.max(12, bh * 0.15);
      const bbox = [
        Math.max(0, Math.floor(minX - padX)),
        Math.max(0, Math.floor(minY - padY)),
        Math.min(maskCanvas.width, Math.ceil(maxX + padX)),
        Math.min(maskCanvas.height, Math.ceil(maxY + padY)),
      ];

      // Resample stroke: take sparse 5 to 8 equidistant points to prevent point congestion
      const sampledPoints: [number, number][] = [];
      const totalPts = rawPts.length;
      if (totalPts <= 6) {
        for (const p of rawPts) {
          sampledPoints.push([Math.round(p.x), Math.round(p.y)]);
        }
      } else {
        const targetCount = 6;
        for (let i = 0; i < targetCount; i++) {
          const idx = Math.min(totalPts - 1, Math.round((i / (targetCount - 1)) * (totalPts - 1)));
          sampledPoints.push([Math.round(rawPts[idx].x), Math.round(rawPts[idx].y)]);
        }
      }

      // Inverted target prompt: Always positive labels (1) so SAM segments the feature to add OR erase
      const promptLabels = sampledPoints.map(() => 1);

      setIsSegmenting(true);

      try {
        const fd = new FormData();
        fd.append('points', JSON.stringify(sampledPoints));
        fd.append('labels', JSON.stringify(promptLabels));
        fd.append('bbox', JSON.stringify(bbox));
        fd.append('mode', isSubtract ? 'subtract' : 'add');
        fd.append('session_id', 'default');
        if (imageFile) {
          fd.append('image', imageFile, imageFile.name);
        }

        const res = await fetch(`${API}/segment/interactive_prompt`, { method: 'POST', body: fd });
        if (!res.ok) throw new Error(`Interactive prompt failed: ${res.statusText}`);
        const data = await res.json();
        if (!isCurrent()) return;
        if (data.status !== 'ok' || !data.mask_b64) throw new Error(data.error || 'Empty mask returned');

        await new Promise<void>((resolve) => {
          const mImg = new Image();
          mImg.onload = () => {
            if (isCurrent()) applyInteractiveMaskMerge(maskCanvas, bgImg, mImg, isSubtract);
            resolve();
          };
          mImg.onerror = () => resolve();
          mImg.src = `data:image/png;base64,${data.mask_b64}`;
        });
      } catch (err) {
        if (!isCurrent()) return;
        console.warn('[SegmentView] Interactive prompt error, applying local fallback:', err);
        applyLocalBrushFallback(maskCanvas, bgImg, rawPts, brushSizeRef.current / 2, isSubtract);
      } finally {
        if (isCurrent()) {
          const oc = overlayCanvasRef.current;
          if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
          setSegmentDone(true);
          drawCompositeRef.current?.();
          setIsSegmenting(false);
          pushMaskSnapshot();
        }
      }
      return;
    }

    pushMaskSnapshot();
  };

  // ── Mouse move ──────────────────────────────────────────────
  const handleMouseMove = (e: React.MouseEvent) => {
    if (isPanningRef.current) {
      const nx = e.clientX - panStartRef.current.x;
      const ny = e.clientY - panStartRef.current.y;
      panRef.current = { x: nx, y: ny };
      setPan({ x: nx, y: ny });
      isUserZoomedRef.current = true;
      setIsAdaptiveFit(false);
      isAdaptiveFitRef.current = false;
      return;
    }

    const mode = toolModeRef.current;
    if (showMultiPrompt && !isPromptFading) {
      const now = Date.now();
      // Ensure at least 3 seconds of undisturbed visibility before any motion-based fade can begin
      if (now - promptShownAtRef.current >= 3000) {
        if (!promptInitialMouseRef.current) {
          promptInitialMouseRef.current = { x: e.clientX, y: e.clientY };
        } else {
          const dx = e.clientX - promptInitialMouseRef.current.x;
          const dy = e.clientY - promptInitialMouseRef.current.y;
          // Must move deliberately by at least 80px to start the gentle fade out
          if (Math.hypot(dx, dy) >= 80) {
            dismissPrompt(false);
          }
        }
      }
    }

    if (mode === 'lasso' && isPainting.current) {
      const mc = canvasRef.current;
      if (mc) {
        const { x, y } = getCanvasCoords(e, mc);
        const pts = lassoPointsRef.current;
        const last = pts[pts.length - 1];
        if (!last || Math.hypot(x - last.x, y - last.y) >= 4) {
          pts.push({ x, y });
          renderLassoOverlay(e.clientX, e.clientY);
        }
      }
      return;
    }

    if (mode === 'smart-brush' && isPainting.current) {
      const mc = canvasRef.current;
      if (mc) {
        const { x, y } = getCanvasCoords(e, mc);
        const pts = smartStrokePointsRef.current;
        const last = pts[pts.length - 1];
        if (!last || Math.hypot(x - last.x, y - last.y) >= 3) {
          pts.push({ x, y });
          renderSmartBrushOverlay(e.clientX, e.clientY);
        }
      }
      return;
    } else if ((mode === 'brush-add' || mode === 'brush-remove') && isPainting.current) {
      paint(e);
    }
    drawCursorOverlay(e.clientX, e.clientY);
  };

  const handleMouseUp = () => {
    if (isPanningRef.current) {
      isPanningRef.current = false;
      return;
    }
    endPaint();
  };

  const handleMouseLeave = () => {
    if (isPanningRef.current) {
      isPanningRef.current = false;
    }
    const oc = overlayCanvasRef.current;
    if (oc) oc.getContext('2d')?.clearRect(0, 0, oc.width, oc.height);
    endPaint();
  };

  // ── Pure local brush ─────────────────────────────────────────
  const paint = (e: React.MouseEvent) => {
    const mode = toolModeRef.current;
    if (!isPainting.current || mode === 'smart-brush' || mode === 'lasso') return;
    const maskCanvas = maskCanvasRef.current;
    const mc = canvasRef.current;
    const bgImg = bgImgRef.current;
    if (!maskCanvas || !mc || !bgImg) return;
    const { x, y } = getCanvasCoords(e, mc);
    if (!lastPos.current) lastPos.current = { x, y };
    const mctx = maskCanvas.getContext('2d'); if (!mctx) return;
    const isErase = mode === 'brush-remove' || (mode === 'brush-add' && isCtrlRef.current);
    mctx.save();
    mctx.beginPath(); mctx.moveTo(lastPos.current.x, lastPos.current.y); mctx.lineTo(x, y);
    mctx.lineWidth = brushSizeRef.current * 2; mctx.lineCap = 'round'; mctx.lineJoin = 'round';
    if (isErase) {
      mctx.globalCompositeOperation = 'destination-out'; mctx.strokeStyle = 'rgba(0,0,0,1)'; mctx.stroke();
    } else {
      mctx.globalCompositeOperation = 'source-over';
      const pat = mctx.createPattern(bgImg, 'no-repeat'); if (pat) mctx.strokeStyle = pat; mctx.stroke();
    }
    mctx.restore(); lastPos.current = { x, y }; drawComposite();
  };

  // ── Confirm ─────────────────────────────────────────────────
  const handleConfirm = useCallback(async (e?: React.MouseEvent) => {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }
    if (isSubmittingRef.current) return;
    isSubmittingRef.current = true;
    setIsSubmitting(true);

    try {
      const bgImg = bgImgRef.current;
      const mc = maskCanvasRef.current;
      const w = imgNaturalW || mc?.width || bgImg?.naturalWidth || 512;
      const h = imgNaturalH || mc?.height || bgImg?.naturalHeight || 512;
      const exp = document.createElement('canvas');
      exp.width = w; exp.height = h;
      const ctx = exp.getContext('2d');
      if (!ctx) return;

      if (segmentDone && mc) {
        ctx.drawImage(mc, 0, 0);
      } else if (bgImg) {
        ctx.drawImage(bgImg, 0, 0);
      } else {
        return;
      }

      const blob = await new Promise<Blob | null>((resolve) => exp.toBlob(resolve, 'image/png'));
      if (blob) {
        const sourceId = useProjectStore.getState().activeConceptId;
        if (sourceId) useProjectStore.getState().updateConceptMask(sourceId, blob, URL.createObjectURL(blob));
        await onConfirm(blob, generateTexture, {
          steps: genSettings.steps,
          guidance: genSettings.guidance,
          octree_res: genSettings.octree,
          bas_relief: basRelief,
          bas_relief_scale: basReliefScale,
          enhancement_mode: enhancementMode,
          integration_method: integrationMethod,
          wk_lambda: wkLambda,
          wk_mu: wkMu,
          mesh_upscale: meshUpscale,
          mesh_upscale_level: meshUpscaleLevel,
          auto_displacement: autoDisplacement,
          cadfit,
          model_version: modelVersion,
        });
      }
    } catch (err) {
      console.error('Submission error:', err);
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }, [segmentDone, imgNaturalW, imgNaturalH, generateTexture, genSettings, basRelief, basReliefScale, enhancementMode, integrationMethod, wkLambda, wkMu, meshUpscale, meshUpscaleLevel, autoDisplacement, cadfit, modelVersion, onConfirm]);

  const canvasCursor = isSpacePressed
    ? (isPanningRef.current ? 'grabbing' : 'grab')
    : (!activeToolId ? (isPanningRef.current ? 'grabbing' : 'grab') : 'none');

  const isSettingsHigh = genSettings.steps > 30 || genSettings.octree > 256;
  const showWarning = (hwTier === 'Low' && (genSettings.steps > 20 || genSettings.octree > 192)) || (hwTier === 'Medium' && isSettingsHigh);

  // ── Render ──────────────────────────────────────────────────
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', overflow: 'hidden', background: '#050508' }}>

      {/* ── Top Horizontal Toolbar (matches Viewport3D, zIndex 150 elevated above ToolRail & Zoom) ── */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 8, padding: '0 16px',
        height: 48, boxSizing: 'border-box',
        background: 'var(--bg-panel)', borderBottom: '1px solid var(--border)',
        flexShrink: 0, position: 'relative', zIndex: 150, userSelect: 'none',
      }}>

        {/* In-Canvas Re-roll Split Button matching Viewport3D */}
        {isGeneratedImage && (
          <div
            ref={rerollPickerRef}
            style={{
              position: 'relative',
              display: 'flex',
              alignItems: 'center',
              height: 32,
              borderRadius: 7,
              background: 'linear-gradient(135deg, #2563EB 0%, #4F46E5 100%)',
              boxShadow: isRegenerating ? '0 2px 14px rgba(37, 99, 235, 0.45)' : '0 2px 8px rgba(0,0,0,0.3)',
              border: '1px solid rgba(255, 255, 255, 0.2)',
              flexShrink: 0,
            }}
          >
            {/* Primary Action: Regenerate */}
            <button
              type="button"
              disabled={isConceptLoading || isRegenerating || isSegmenting}
              onClick={() => handleRegeneratePrompt(currentPrompt, selectedModelId, selectedViewMode)}
              data-tooltip="Regenerate"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                height: '100%',
                padding: '0 12px',
                background: 'transparent',
                border: 'none',
                color: '#FFFFFF',
                fontSize: 13,
                fontWeight: 600,
                cursor: isConceptLoading || isRegenerating || isSegmenting ? 'not-allowed' : 'pointer',
                opacity: isConceptLoading || isRegenerating || isSegmenting ? 0.6 : 1,
                borderTopLeftRadius: 7,
                borderBottomLeftRadius: 7,
                transition: 'background 0.15s',
              }}
              onMouseEnter={(e) => {
                if (!isConceptLoading && !isRegenerating && !isSegmenting) {
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.12)';
                }
              }}
              onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
            >
              {isRegenerating ? (
                <>
                  <div style={{ width: 13, height: 13, border: '2px solid rgba(255,255,255,0.4)', borderTopColor: '#fff', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
                  <span>Regenerating…</span>
                </>
              ) : (
                <>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />
                    <path d="M21 3v5h-5" />
                    <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />
                    <path d="M8 16H3v5" />
                  </svg>
                  <span>Regenerate</span>
                </>
              )}
            </button>

            {/* Split divider */}
            <div style={{ width: 1, height: 18, background: 'rgba(255, 255, 255, 0.25)' }} />

            {/* Dropdown Chevron */}
            <button
              type="button"
              aria-label="Edit prompt and model settings"
              aria-expanded={rerollPickerOpen}
              disabled={isConceptLoading || isRegenerating || isSegmenting}
              onClick={() => {
                setEditablePrompt(currentPrompt || prompt || '');
                setRerollPickerOpen((open) => !open);
              }}
              data-tooltip="Choose prompt & model"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                height: '100%',
                padding: '0 9px',
                background: 'transparent',
                border: 'none',
                color: '#FFFFFF',
                cursor: isConceptLoading || isRegenerating || isSegmenting ? 'not-allowed' : 'pointer',
                opacity: isConceptLoading || isRegenerating || isSegmenting ? 0.6 : 1,
                borderTopRightRadius: 7,
                borderBottomRightRadius: 7,
                transition: 'background 0.15s',
              }}
              onMouseEnter={(e) => {
                if (!isConceptLoading && !isRegenerating && !isSegmenting) {
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.12)';
                }
              }}
              onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>

            {/* Omnibox Popup: Editable prompt + ModelPicker + Re-roll CTA */}
            <AnimatePresence>
              {rerollPickerOpen && (
                <motion.div
                  initial={{ opacity: 0, y: -6, scale: 0.98 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: -4, scale: 0.98 }}
                  transition={{ duration: 0.16, ease: 'easeOut' }}
                  style={{
                    position: 'absolute',
                    top: 'calc(100% + 8px)',
                    left: 0,
                    width: 440,
                    maxWidth: 'calc(100vw - 32px)',
                    borderRadius: 18,
                    background: 'rgba(14, 14, 26, 0.94)',
                    backdropFilter: 'blur(24px) saturate(1.4)',
                    WebkitBackdropFilter: 'blur(24px) saturate(1.4)',
                    border: '1px solid rgba(255, 255, 255, 0.14)',
                    boxShadow: '0 20px 48px -4px rgba(0, 0, 0, 0.85), 0 0 16px rgba(59, 130, 246, 0.14), 0 0 0 1px rgba(255, 255, 255, 0.05)',
                    padding: '16px 18px 14px 18px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 12,
                    zIndex: 1000,
                    boxSizing: 'border-box',
                  }}
                >
                  {/* Seamless Textarea for editing original prompt */}
                  <div style={{ position: 'relative', width: '100%' }}>
                    <textarea
                      value={editablePrompt}
                      onChange={(e) => setEditablePrompt(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                          e.preventDefault();
                          void handleRerollSubmit();
                        }
                      }}
                      disabled={isRegenerating || isConceptLoading}
                      placeholder="Type prompt to generate 2D concept…"
                      rows={2}
                      style={{
                        width: '100%',
                        display: 'block',
                        background: 'transparent',
                        border: 'none',
                        outline: 'none',
                        color: 'var(--text-primary)',
                        fontFamily: 'inherit',
                        fontSize: 14,
                        lineHeight: 1.45,
                        resize: 'none',
                        padding: 0,
                        margin: 0,
                        boxSizing: 'border-box',
                      }}
                      autoFocus
                    />
                  </div>

                  {rerollError && (
                    <div role="alert" style={{ color: 'var(--red-400)', fontSize: 12, lineHeight: 1.4 }}>
                      {rerollError}
                    </div>
                  )}

                  {/* Bottom row: ModelPicker aligned right next to Arrow CTA button */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'flex-end',
                      gap: 8,
                      position: 'relative',
                      zIndex: 50,
                    }}
                  >
                    <ModelPicker
                      selectedModelId={selectedModelId}
                      onSelectModel={(id) => {
                        setSelectedModelId(id);
                        localStorage.setItem('genie3d:selected_model', id);
                      }}
                      viewMode={selectedViewMode}
                      onSelectViewMode={(mode) => {
                        setSelectedViewMode(mode);
                        localStorage.setItem('genie3d:reconstruction_view_mode', mode);
                      }}
                      dropdownPlacement="bottom"
                      dropdownAlign="right"
                      disabled={isRegenerating || isConceptLoading}
                    />

                    <button
                      type="button"
                      onClick={() => void handleRerollSubmit()}
                      disabled={!editablePrompt.trim() || isRegenerating || isConceptLoading}
                      data-tooltip={
                        isRegenerating
                          ? "Regenerating draft…"
                          : editablePrompt.trim()
                          ? "Regenerate draft (Enter)"
                          : "Type a prompt to regenerate"
                      }
                      data-tooltip-align="right"
                      style={{
                        position: 'relative',
                        zIndex: 60,
                        width: 36,
                        height: 36,
                        borderRadius: '50%',
                        background: editablePrompt.trim() && !isRegenerating
                          ? 'linear-gradient(135deg, var(--blue-500), var(--violet-500))'
                          : 'rgba(255, 255, 255, 0.05)',
                        border: editablePrompt.trim() && !isRegenerating ? 'none' : '1px solid rgba(255, 255, 255, 0.08)',
                        color: editablePrompt.trim() && !isRegenerating ? '#fff' : 'var(--text-dim)',
                        boxShadow: editablePrompt.trim() && !isRegenerating ? 'var(--glow-blue)' : 'none',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: isRegenerating ? 'wait' : editablePrompt.trim() ? 'pointer' : 'default',
                        opacity: editablePrompt.trim() && !isRegenerating ? 1 : 0.38,
                        transition: 'all 0.22s cubic-bezier(0.4, 0, 0.2, 1)',
                        padding: 0,
                        flexShrink: 0,
                      }}
                      onMouseEnter={e => {
                        if (editablePrompt.trim() && !isRegenerating) {
                          e.currentTarget.style.transform = 'translateY(-1px) scale(1.06)';
                          e.currentTarget.style.boxShadow = '0 0 20px rgba(59, 130, 246, 0.8), 0 0 45px rgba(59, 130, 246, 0.4)';
                        }
                      }}
                      onMouseLeave={e => {
                        if (editablePrompt.trim() && !isRegenerating) {
                          e.currentTarget.style.transform = 'translateY(0) scale(1)';
                          e.currentTarget.style.boxShadow = 'var(--glow-blue)';
                        }
                      }}
                    >
                      {isRegenerating ? (
                        <motion.span
                          animate={{ rotate: 360 }}
                          transition={{ repeat: Infinity, duration: 1, ease: 'linear' }}
                          style={{ display: 'inline-block', lineHeight: 1, fontSize: 16 }}
                        >
                          ⟳
                        </motion.span>
                      ) : (
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                          <line x1="5" y1="12" x2="19" y2="12" />
                          <polyline points="12 5 19 12 12 19" />
                        </svg>
                      )}
                    </button>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        {/* AI Auto Select (Imported reference only) */}
        {!isGeneratedImage && (
          <button
            className="btn btn-primary"
            onClick={() => {
              dismissPrompt(true);
              if (enableTieredSegmentation && bgImgRef.current && imageFile) {
                tieredSeg.startIngestion(imageFile, bgImgRef.current);
              } else {
                runAutoSegment(false);
              }
            }}
            disabled={isConceptLoading || isDraftingSelected || isSegmenting || (enableTieredSegmentation && tieredSeg.isProcessing)}
            data-tooltip="Auto Select"
            style={{
              height: 32,
              padding: '0 14px',
              fontSize: 12,
              fontWeight: 600,
              borderRadius: 6,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              flexShrink: 0,
              boxSizing: 'border-box',
              opacity: isConceptLoading ? 0.45 : 1,
              cursor: isConceptLoading || isSegmenting || (enableTieredSegmentation && tieredSeg.isProcessing) ? 'not-allowed' : 'pointer',
              transition: 'opacity 0.25s ease',
            }}
          >
            {isSegmenting ? (
              <>
                <motion.span
                  animate={{ rotate: 360 }}
                  transition={{ repeat: Infinity, duration: 1, ease: 'linear' }}
                  style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', lineHeight: 1 }}
                >
                  ⟳
                </motion.span>
                <span>Running {segEngine === 'birefnet_general' ? 'BiRefNet' : segEngine === 'studio_delta' ? 'Color-Delta' : 'Auto Select'}…</span>
              </>
            ) : (
              <>
                <SparklesIcon size={14} style={{ flexShrink: 0 }} />
                <span>Auto Select</span>
              </>
            )}
          </button>
        )}



        {/* Deselect button */}
        <button
          className="btn btn-ghost"
          onClick={() => {
            dismissPrompt(true);
            resetToolState();
            const mc = maskCanvasRef.current;
            if (mc) {
              mc.getContext('2d')?.clearRect(0, 0, mc.width, mc.height);
              drawCompositeRef.current?.();
              pushMaskSnapshot();
            }
            setSegmentDone(false);
          }}
          disabled={isConceptLoading || !segmentDone || isSegmenting}
          data-tooltip="Clear Mask"
          style={{
            height: 32,
            padding: '0 12px',
            fontSize: 12,
            fontWeight: 500,
            borderRadius: 6,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 5,
            boxSizing: 'border-box',
            color: segmentDone ? 'var(--red-400)' : 'var(--text-dim)',
            opacity: (isConceptLoading || !segmentDone) ? 0.35 : 1,
            cursor: (isConceptLoading || !segmentDone || isSegmenting) ? 'not-allowed' : 'pointer',
            flexShrink: 0,
            transition: 'opacity 0.25s ease',
          }}
        >
          <XIcon size={12} style={{ flexShrink: 0 }} />
          <span>Deselect</span>
        </button>

        {/* Spacer to push Forward button to the right */}
        <div style={{ flex: 1 }} />

        {/* Forward button (if mesh exists) */}
        {hasMesh && onForward && (
          <button
            className="btn btn-ghost"
            onClick={() => void navigateWithMask(onForward)}
            data-tooltip="Open 3D Mesh"
            style={{
              height: 32,
              padding: '0 12px',
              fontSize: 12,
              fontWeight: 500,
              borderRadius: 6,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 5,
              flexShrink: 0,
              boxSizing: 'border-box',
            }}
          >
            Forward →
          </button>
        )}
      </div>

      {/* ── Main content area: Left Panel + Center Column (ToolOptionsBar + Viewport) + Right Panel ── */}
      <div style={{ flex: 1, width: '100%', display: 'flex', overflow: 'hidden', position: 'relative' }}>
        
        {/* Left Side Panel (ToolRail) - extends full height from top horizontal panel to bottom status bar */}
        <div style={{
          position: 'relative',
          zIndex: 100,
          display: 'flex',
          height: '100%',
          flexShrink: 0,
        }}>
          <ToolRail disabled={isConceptLoading} />
        </div>

        {/* Center Viewport Column */}
        <div style={{
          flex: 1,
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          position: 'relative',
        }}>
          {/* Tool Brush Options Bar - chopped to viewport width */}
          <div style={{
            width: '100%',
            opacity: isConceptLoading ? 0.45 : 1,
            pointerEvents: isConceptLoading ? 'none' : 'auto',
            transition: 'opacity 0.2s ease',
            flexShrink: 0,
          }}>
            <ToolOptionsBar
              leftControls={
                <div style={{ display: 'flex', gap: 4, marginRight: 6, alignItems: 'center' }}>
                  <button
                    type="button"
                    className="btn-icon"
                    disabled={!canUndoMask}
                    onClick={undoMask}
                    data-tooltip="Undo (Ctrl+Z)"
                    style={{
                      width: 28,
                      height: 28,
                      fontSize: 13,
                      borderRadius: 6,
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      padding: 0,
                      opacity: canUndoMask ? 1 : 0.35,
                    }}
                  >
                    ←
                  </button>
                  <button
                    type="button"
                    className="btn-icon"
                    disabled={!canRedoMask}
                    onClick={redoMask}
                    data-tooltip="Redo (Ctrl+Y)"
                    style={{
                      width: 28,
                      height: 28,
                      fontSize: 13,
                      borderRadius: 6,
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      padding: 0,
                      opacity: canRedoMask ? 1 : 0.35,
                    }}
                  >
                    →
                  </button>
                  <div style={{ width: 1, height: 18, background: 'var(--border)', margin: '0 4px' }} />
                </div>
              }
              emptyHint={
                <span style={{ color: 'var(--text-dim)', fontSize: 12, opacity: 0.7 }}>
                  No tool selected · Pan & inspect image safely
                </span>
              }
            />
          </div>

          {/* Canvas Area */}
          <div
            ref={containerRef}
          onWheel={handleWheel}
          onContextMenu={e => e.preventDefault()}
          onMouseDown={e => {
            if (e.button === 1 || e.button === 2 || (e.button === 0 && (isSpaceRef.current || !toolModeRef.current))) {
              handleMouseDown(e);
            }
          }}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          style={{
            flex: 1,
            height: '100%',
            position: 'relative',
            overflow: 'hidden',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: '#050508',
            userSelect: 'none',
            WebkitUserSelect: 'none',
            cursor: isSpacePressed ? (isPanningRef.current ? 'grabbing' : 'grab') : (!activeToolId ? (isPanningRef.current ? 'grabbing' : 'grab') : 'default')
          }}
        >
          <div style={{
            transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
            transformOrigin: 'center center',
            display: 'flex',
            position: 'relative',
            userSelect: 'none',
            WebkitUserSelect: 'none',
          }}>
            <canvas
              ref={canvasRef}
              draggable={false}
              onContextMenu={e => e.preventDefault()}
              onMouseDown={handleMouseDown}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
              onMouseLeave={handleMouseLeave}
              style={{
                width: `${canvasWidth}px`,
                height: `${canvasHeight}px`,
                display: 'block',
                cursor: isSpacePressed ? (isPanningRef.current ? 'grabbing' : 'grab') : canvasCursor,
                backgroundImage: 'linear-gradient(45deg, #181922 25%, transparent 25%), linear-gradient(-45deg, #181922 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #181922 75%), linear-gradient(-45deg, transparent 75%, #181922 75%)',
                backgroundSize: '16px 16px',
                backgroundPosition: '0 0, 0 8px, 8px -8px, -8px 0px',
                backgroundColor: '#0f1015',
                userSelect: 'none',
                WebkitUserSelect: 'none',
              }}
            />

            {enableTieredSegmentation && tieredSeg.activeBBox && tieredSeg.tier !== 'idle' && (
              <InteractiveBoundingBox
                bbox={tieredSeg.activeBBox}
                imgWidth={imgNaturalW}
                imgHeight={imgNaturalH}
                canvasDisplayWidth={canvasWidth}
                canvasDisplayHeight={canvasHeight}
                tier={tieredSeg.tier}
                qualityGates={tieredSeg.qualityGates}
                heuristicsMethod={tieredSeg.heuristicsMethod}
                elapsedTimes={tieredSeg.elapsedTimes}
                isProcessing={tieredSeg.isProcessing}
                onBBoxChange={tieredSeg.updateBBox}
                onBBoxCommit={tieredSeg.commitBBoxChange}
              />
            )}
          </div>

          <canvas ref={overlayCanvasRef} draggable={false} onContextMenu={e => e.preventDefault()} style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 20, userSelect: 'none', WebkitUserSelect: 'none' }} />
          <canvas ref={maskCanvasRef} style={{ display: 'none' }} />
          <style>{`@keyframes scan-vertical{0%{top:0%;opacity:0}10%{opacity:1}90%{opacity:1}100%{top:100%;opacity:0}}`}</style>

          <AnimatePresence>
            {isDraftingSelected && (
              <motion.div
                key="concept-loading-visualizer"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.3, ease: 'easeOut' }}
                style={{
                  position: 'absolute',
                  inset: 0,
                  zIndex: 35,
                  pointerEvents: 'auto',
                }}
              >
                <ReferenceGenerationVisualizer
                  model={modelId || localStorage.getItem('genie3d:selected_model') || 'flux2-klein-4b'}
                  label={isRegenerating ? `Regenerating draft${modelId ? ` · ${modelId}` : ''}…` : undefined}
                />
              </motion.div>
            )}
          </AnimatePresence>

          <AnimatePresence>
            {isSegmenting && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden', zIndex: 10 }}>
                <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '3px', background: '#60A5FA', boxShadow: '0 0 15px 4px rgba(96,165,250,0.6)', animation: 'scan-vertical 2s linear infinite' }} />
                <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(to bottom,transparent 0%,rgba(59,130,246,0.15) 100%)', animation: 'scan-vertical 2s linear infinite' }} />
              </motion.div>
            )}
          </AnimatePresence>

          {/* Ambiguous Multi-Object Circle-to-Select HUD Prompt */}
          <AnimatePresence>
            {showMultiPrompt && (
              <div
                style={{
                  position: 'absolute',
                  top: '50%',
                  left: '50%',
                  transform: isPromptFading ? 'translate(-50%, -46%) scale(0.96)' : 'translate(-50%, -50%) scale(1)',
                  opacity: isPromptFading ? 0 : 1,
                  transition: 'opacity 2s cubic-bezier(0.4, 0, 0.2, 1), transform 2s cubic-bezier(0.4, 0, 0.2, 1)',
                  pointerEvents: isPromptFading ? 'none' : 'auto',
                  zIndex: 40,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 16,
                  padding: '16px 20px 16px 24px',
                  background: 'rgba(7, 14, 30, 0.90)',
                  backdropFilter: 'blur(20px)',
                  WebkitBackdropFilter: 'blur(20px)',
                  border: '1px solid rgba(56, 189, 248, 0.4)',
                  borderRadius: 16,
                  boxShadow: '0 20px 50px rgba(0, 0, 0, 0.75), 0 0 35px rgba(56, 189, 248, 0.22)',
                  userSelect: 'none',
                  cursor: 'default',
                  maxWidth: 460,
                }}
              >
                <div style={{
                  width: 44,
                  height: 44,
                  borderRadius: '50%',
                  background: 'linear-gradient(135deg, rgba(56, 189, 248, 0.2), rgba(167, 139, 250, 0.25))',
                  border: '1.5px solid #38BDF8',
                  boxShadow: '0 0 16px rgba(56, 189, 248, 0.55)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  <LassoIcon size={22} color="#38BDF8" strokeWidth={2.2} />
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 3, flex: 1 }}>
                  <div style={{
                    fontSize: 14,
                    fontWeight: 600,
                    color: '#F8FAFC',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    letterSpacing: '0.2px',
                  }}>
                    <span>Multiple objects detected</span>
                    <span style={{
                      fontSize: 10,
                      fontWeight: 700,
                      letterSpacing: '0.5px',
                      textTransform: 'uppercase',
                      padding: '2px 7px',
                      borderRadius: 4,
                      background: 'rgba(56, 189, 248, 0.2)',
                      color: '#38BDF8',
                      border: '1px solid rgba(56, 189, 248, 0.45)',
                    }}>
                      Lasso Ready
                    </span>
                  </div>
                  <div style={{
                    fontSize: 12,
                    color: '#94A3B8',
                    lineHeight: 1.45,
                  }}>
                    Circle the subject you want to turn into 3D with your mouse
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    dismissPrompt(true);
                  }}
                  style={{
                    background: 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    color: '#94A3B8',
                    fontSize: 13,
                    cursor: 'pointer',
                    width: 24,
                    height: 24,
                    borderRadius: '50%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    lineHeight: 1,
                    transition: 'all 0.15s ease',
                    flexShrink: 0,
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.color = '#F8FAFC';
                    e.currentTarget.style.background = 'rgba(255, 255, 255, 0.15)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.color = '#94A3B8';
                    e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)';
                  }}
                  title="Dismiss notification"
                >
                  <XIcon size={13} />
                </button>
              </div>
            )}
          </AnimatePresence>

          <GenerationHistoryRail label="Concept history"
            artifacts={railArtifacts}
            selectedId={effectiveSelectedId} onSelect={handleSelectThumbnail}
            style={{ position: 'absolute', bottom: 12, left: '50%', transform: 'translateX(-50%)',
              zIndex: 50, maxWidth: 'calc(100% - 240px)' }} />

          {/* Contextual tool explanation toast (guaranteed centered horizontally, auto-fading, pause on hover) */}
          <div style={{
            position: 'absolute',
            top: 14,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
            pointerEvents: 'none',
            zIndex: 40,
          }}>
            <AnimatePresence>
              {toastVisible && activeToolId && (
                <motion.div
                  initial={{ opacity: 0, y: -6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  transition={{ duration: 0.2 }}
                  onMouseEnter={handleToastMouseEnter}
                  onMouseLeave={handleToastMouseLeave}
                  style={{
                    background: 'rgba(15, 23, 42, 0.92)',
                    backdropFilter: 'blur(8px)',
                    border: '1px solid rgba(56, 189, 248, 0.5)',
                    borderRadius: 8,
                    padding: '6px 18px',
                    fontSize: 12,
                    color: '#38BDF8',
                    boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
                    pointerEvents: 'auto',
                    cursor: 'default',
                    whiteSpace: 'nowrap',
                    userSelect: 'none',
                  }}
                >
                  {activeToolId === 'lasso' && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <LassoIcon size={14} color="#38BDF8" />
                      <span>Circle to Select active — draw a loop around any subject to isolate and auto-select it</span>
                    </span>
                  )}
                  {activeToolId === 'smart-brush' && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <SmartBrushIcon size={14} color="#38BDF8" />
                      <span>Smart Brush active — paints and snaps to semantic parts · Drag to paint · [ ] to resize</span>
                    </span>
                  )}
                  {activeToolId === 'brush-add' && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <BrushAddIcon size={14} color="#38BDF8" />
                      <span>Add Brush active — manually paint foreground · Drag to paint · Ctrl = Erase · [ ] to resize</span>
                    </span>
                  )}
                  {activeToolId === 'brush-remove' && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <EraserIcon size={14} color="#38BDF8" />
                      <span>Erase Brush active — manually erase mask · Drag to erase · [ ] to resize</span>
                    </span>
                  )}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Compact Viewport Zoom Control & Dropdown Menu */}
          <AnimatePresence>
            {!isDraftLoading && (
              <motion.div
                ref={zoomControlRef}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                transition={{ duration: 0.2 }}
                style={{ position: 'absolute', top: 12, left: 12, zIndex: 55, userSelect: 'none' }}
              >
                <button
              type="button"
              onClick={() => setShowZoomMenu(prev => !prev)}
              aria-haspopup="menu"
              aria-expanded={showZoomMenu}
              aria-label="Viewport zoom options"
              data-tooltip="Zoom options"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 5,
                background: showZoomMenu ? 'rgba(15, 23, 42, 0.95)' : 'rgba(7, 11, 22, 0.82)',
                color: '#F8FAFC',
                fontSize: 12,
                fontWeight: 600,
                padding: '4px 9px',
                minWidth: 64,
                borderRadius: 8,
                backdropFilter: 'blur(10px)',
                WebkitBackdropFilter: 'blur(10px)',
                border: showZoomMenu ? '1px solid rgba(56, 189, 248, 0.6)' : '1px solid rgba(255, 255, 255, 0.14)',
                cursor: 'pointer',
                boxShadow: showZoomMenu ? '0 0 16px rgba(56, 189, 248, 0.25), 0 4px 14px rgba(0,0,0,0.5)' : '0 4px 14px rgba(0,0,0,0.45)',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={(e) => {
                if (!showZoomMenu) {
                  e.currentTarget.style.borderColor = 'rgba(56, 189, 248, 0.45)';
                  e.currentTarget.style.background = 'rgba(15, 23, 42, 0.9)';
                }
              }}
              onMouseLeave={(e) => {
                if (!showZoomMenu) {
                  e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.14)';
                  e.currentTarget.style.background = 'rgba(7, 11, 22, 0.82)';
                }
              }}
            >
              <span style={{ letterSpacing: '0.2px' }}>{Math.round(zoom * 100)}%</span>
              <svg
                width="9"
                height="9"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{
                  opacity: 0.75,
                  transform: showZoomMenu ? 'rotate(180deg)' : 'rotate(0deg)',
                  transition: 'transform 0.18s ease',
                }}
              >
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>

            {/* Dropdown Menu */}
            {showZoomMenu && (
              <div
                role="menu"
                style={{
                  position: 'absolute',
                  top: 'calc(100% + 5px)',
                  left: 0,
                  minWidth: 168,
                  background: 'rgba(10, 15, 30, 0.96)',
                  backdropFilter: 'blur(16px)',
                  WebkitBackdropFilter: 'blur(16px)',
                  border: '1px solid rgba(255, 255, 255, 0.12)',
                  borderRadius: 10,
                  boxShadow: '0 14px 35px rgba(0, 0, 0, 0.7), 0 0 1px rgba(255, 255, 255, 0.2)',
                  padding: '5px 0',
                  zIndex: 60,
                  display: 'flex',
                  flexDirection: 'column',
                }}
              >
                {/* Percentage Presets */}
                <div style={{ display: 'flex', flexDirection: 'column' }}>
                  {ZOOM_PRESETS.map((preset) => {
                    const isSelected = !isAdaptiveFit && Math.round(zoom * 100) === Math.round(preset * 100);
                    return (
                      <button
                        key={preset}
                        type="button"
                        role="menuitem"
                        onClick={() => {
                          setIsAdaptiveFit(false);
                          isAdaptiveFitRef.current = false;
                          isUserZoomedRef.current = true;
                          setZoom(preset);
                          zoomRef.current = preset;
                          setPan({ x: 0, y: 0 });
                          panRef.current = { x: 0, y: 0 };
                          setShowZoomMenu(false);
                        }}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: '5px 12px',
                          fontSize: 12,
                          fontWeight: isSelected ? 600 : 500,
                          color: isSelected ? '#38BDF8' : '#E2E8F0',
                          background: isSelected ? 'rgba(56, 189, 248, 0.12)' : 'transparent',
                          border: 'none',
                          cursor: 'pointer',
                          textAlign: 'left',
                          width: '100%',
                          transition: 'background 0.12s ease, color 0.12s ease',
                        }}
                        onMouseEnter={(e) => {
                          if (!isSelected) {
                            e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                            e.currentTarget.style.color = '#FFFFFF';
                          }
                        }}
                        onMouseLeave={(e) => {
                          if (!isSelected) {
                            e.currentTarget.style.background = 'transparent';
                            e.currentTarget.style.color = '#E2E8F0';
                          }
                        }}
                      >
                        <span>{Math.round(preset * 100)}%</span>
                        {isSelected && <span style={{ color: '#38BDF8', fontSize: 11, fontWeight: 700 }}>✓</span>}
                      </button>
                    );
                  })}
                </div>

                {/* Divider */}
                <div style={{ height: 1, background: 'rgba(255, 255, 255, 0.08)', margin: '4px 0' }} />

                {/* Fit Modes */}
                <div style={{ display: 'flex', flexDirection: 'column' }}>
                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setIsAdaptiveFit(true);
                      isAdaptiveFitRef.current = true;
                      isUserZoomedRef.current = false;
                      const target = getFitToViewScale();
                      setZoom(target);
                      zoomRef.current = target;
                      setPan({ x: 0, y: 0 });
                      panRef.current = { x: 0, y: 0 };
                      setShowZoomMenu(false);
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '5px 12px',
                      fontSize: 12,
                      fontWeight: isAdaptiveFit ? 600 : 500,
                      color: isAdaptiveFit ? '#38BDF8' : '#E2E8F0',
                      background: isAdaptiveFit ? 'rgba(56, 189, 248, 0.12)' : 'transparent',
                      border: 'none',
                      cursor: 'pointer',
                      textAlign: 'left',
                      width: '100%',
                      transition: 'background 0.12s ease, color 0.12s ease',
                    }}
                    onMouseEnter={(e) => {
                      if (!isAdaptiveFit) {
                        e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                        e.currentTarget.style.color = '#FFFFFF';
                      }
                    }}
                    onMouseLeave={(e) => {
                      if (!isAdaptiveFit) {
                        e.currentTarget.style.background = 'transparent';
                        e.currentTarget.style.color = '#E2E8F0';
                      }
                    }}
                  >
                    <span>Fit to View</span>
                    {isAdaptiveFit && <span style={{ color: '#38BDF8', fontSize: 11, fontWeight: 700 }}>✓</span>}
                  </button>

                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setIsAdaptiveFit(false);
                      isAdaptiveFitRef.current = false;
                      isUserZoomedRef.current = true;
                      const target = getFitWidthScale();
                      setZoom(target);
                      zoomRef.current = target;
                      setPan({ x: 0, y: 0 });
                      panRef.current = { x: 0, y: 0 };
                      setShowZoomMenu(false);
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '5px 12px',
                      fontSize: 12,
                      fontWeight: 500,
                      color: '#E2E8F0',
                      background: 'transparent',
                      border: 'none',
                      cursor: 'pointer',
                      textAlign: 'left',
                      width: '100%',
                      transition: 'background 0.12s ease, color 0.12s ease',
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                      e.currentTarget.style.color = '#FFFFFF';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = 'transparent';
                      e.currentTarget.style.color = '#E2E8F0';
                    }}
                  >
                    <span>Fit Width</span>
                  </button>

                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setIsAdaptiveFit(false);
                      isAdaptiveFitRef.current = false;
                      isUserZoomedRef.current = true;
                      const target = getFitHeightScale();
                      setZoom(target);
                      zoomRef.current = target;
                      setPan({ x: 0, y: 0 });
                      panRef.current = { x: 0, y: 0 };
                      setShowZoomMenu(false);
                    }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '5px 12px',
                      fontSize: 12,
                      fontWeight: 500,
                      color: '#E2E8F0',
                      background: 'transparent',
                      border: 'none',
                      cursor: 'pointer',
                      textAlign: 'left',
                      width: '100%',
                      transition: 'background 0.12s ease, color 0.12s ease',
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                      e.currentTarget.style.color = '#FFFFFF';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = 'transparent';
                      e.currentTarget.style.color = '#E2E8F0';
                    }}
                  >
                    <span>Fit Height</span>
                  </button>
                </div>

                {/* Divider */}
                <div style={{ height: 1, background: 'rgba(255, 255, 255, 0.08)', margin: '4px 0' }} />

                {/* Actual Pixels (1:1) */}
                {(() => {
                  const isActualPixels = !isAdaptiveFit && Math.round(zoom * 100) === 100;
                  return (
                    <button
                      type="button"
                      role="menuitem"
                      onClick={() => {
                        setIsAdaptiveFit(false);
                        isAdaptiveFitRef.current = false;
                        isUserZoomedRef.current = true;
                        setZoom(1);
                        zoomRef.current = 1;
                        setPan({ x: 0, y: 0 });
                        panRef.current = { x: 0, y: 0 };
                        setShowZoomMenu(false);
                      }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '5px 12px',
                        fontSize: 12,
                        fontWeight: isActualPixels ? 600 : 500,
                        color: isActualPixels ? '#38BDF8' : '#E2E8F0',
                        background: isActualPixels ? 'rgba(56, 189, 248, 0.12)' : 'transparent',
                        border: 'none',
                        cursor: 'pointer',
                        textAlign: 'left',
                        width: '100%',
                        transition: 'background 0.12s ease, color 0.12s ease',
                      }}
                      onMouseEnter={(e) => {
                        if (!isActualPixels) {
                          e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                          e.currentTarget.style.color = '#FFFFFF';
                        }
                      }}
                      onMouseLeave={(e) => {
                        if (!isActualPixels) {
                          e.currentTarget.style.background = 'transparent';
                          e.currentTarget.style.color = '#E2E8F0';
                        }
                      }}
                    >
                      <span>Actual Pixels (1:1)</span>
                      {isActualPixels && <span style={{ color: '#38BDF8', fontSize: 11, fontWeight: 700 }}>✓</span>}
                    </button>
                  );
                })()}
              </div>
            )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

        {/* ── 3D Generation Settings Panel (Fixed) ── */}
        <div style={{
          width: 320,
          flexShrink: 0,
          height: '100%',
          position: 'relative',
          overflow: 'hidden',
          background: 'var(--bg-panel)',
          borderLeft: '1px solid var(--border)',
          zIndex: 25,
          display: 'flex',
          flexDirection: 'column',
          pointerEvents: isConceptLoading ? 'none' : 'auto',
        }}>
          {/* Scrollable Settings Content Area */}
          <div
            ref={settingsScrollRef}
            onScroll={checkScroll}
            onClickCapture={(e) => {
              const target = e.target as HTMLElement;
              const section = target.closest('[data-section]') as HTMLElement
                || target.closest('label, button, input, select')?.parentElement
                || target;
              lastInteractedSectionRef.current = section;
            }}
            style={{
              flex: 1,
              width: '100%',
              display: 'flex',
              flexDirection: 'column',
              padding: '16px 14px',
              overflowY: 'auto',
              overflowX: 'hidden',
              position: 'relative',
              opacity: isConceptLoading ? 0.55 : 1,
              transition: 'opacity 0.2s ease',
            }}
          >
            <div ref={contentWrapperRef} style={{ display: 'flex', flexDirection: 'column', gap: 14, width: '100%' }}>
              <GenerationSettingsControls settings={generationSettings}
                optionsSectionRef={optionsSectionRef} adjustScrollToFit={adjustScrollToFit} checkScroll={checkScroll}
                handleToggleMeshUpscale={handleToggleMeshUpscale} handleToggleBasRelief={handleToggleBasRelief}
                showWarning={showWarning} />

            </div>
          </div>

          {/* ── Gradient Fade Indicator (more content below) ── */}
          <div
            style={{
              position: 'absolute',
              bottom: footerHeight,
              left: 0,
              right: 0,
              height: 38,
              background: 'linear-gradient(to bottom, rgba(14, 14, 26, 0) 0%, rgba(14, 14, 26, 0.72) 60%, rgba(14, 14, 26, 0.96) 100%)',
              pointerEvents: 'none',
              opacity: canScrollDown ? 1 : 0,
              transition: 'opacity 0.22s ease',
              zIndex: 12,
            }}
          />

          {/* ── Floating Round Button with Arrow Pointing Down ── */}
          <button
            onClick={() => {
              const el = settingsScrollRef.current;
              if (el) {
                el.scrollBy({ top: 140, behavior: 'smooth' });
              }
            }}
            data-tooltip="More settings"
            aria-label="Scroll down for more settings"
            style={{
              position: 'absolute',
              bottom: footerHeight + 10,
              left: '50%',
              transform: canScrollDown ? 'translateX(-50%) scale(1)' : 'translateX(-50%) scale(0.6)',
              width: 28,
              height: 28,
              borderRadius: '50%',
              background: 'rgba(20, 22, 38, 0.94)',
              backdropFilter: 'blur(8px)',
              WebkitBackdropFilter: 'blur(8px)',
              border: '1px solid rgba(59, 130, 246, 0.4)',
              boxShadow: '0 4px 14px rgba(0, 0, 0, 0.6), 0 0 10px rgba(59, 130, 246, 0.25)',
              color: 'var(--blue-400)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              zIndex: 15,
              opacity: canScrollDown ? 1 : 0,
              pointerEvents: canScrollDown ? 'auto' : 'none',
              transition: 'opacity 0.22s cubic-bezier(0.4, 0, 0.2, 1), transform 0.22s cubic-bezier(0.4, 0, 0.2, 1), background 0.15s ease, border-color 0.15s ease',
              padding: 0,
            }}
            onMouseEnter={e => {
              e.currentTarget.style.background = 'rgba(30, 36, 62, 0.98)';
              e.currentTarget.style.borderColor = 'var(--blue-400)';
              e.currentTarget.style.color = '#fff';
              e.currentTarget.style.transform = 'translateX(-50%) scale(1.12)';
            }}
            onMouseLeave={e => {
              e.currentTarget.style.background = 'rgba(20, 22, 38, 0.94)';
              e.currentTarget.style.borderColor = 'rgba(59, 130, 246, 0.4)';
              e.currentTarget.style.color = 'var(--blue-400)';
              e.currentTarget.style.transform = canScrollDown ? 'translateX(-50%) scale(1)' : 'translateX(-50%) scale(0.6)';
            }}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="6 9 12 15 18 9" />
            </svg>
          </button>

          {/* ── Locked Bottom Action Footer with Thin Horizontal Divider ── */}
          <div
            ref={footerRef}
            style={{
              flexShrink: 0,
              padding: '14px 16px 16px',
              background: 'var(--bg-panel)',
              borderTop: '1px solid var(--border)',
              display: 'flex',
              flexDirection: 'column',
              gap: 8,
              boxShadow: '0 -4px 18px rgba(0, 0, 0, 0.35)',
              zIndex: 10,
            }}
          >
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleConfirm}
              disabled={isConceptLoading || isDraftingSelected || isSegmenting || isSubmitting}
              style={{
                width: '100%',
                justifyContent: 'center',
                padding: '14px',
                fontSize: 14,
                cursor: (isConceptLoading || isSegmenting || isSubmitting) ? 'not-allowed' : 'pointer',
                opacity: (isConceptLoading || isSegmenting || isSubmitting) ? 0.5 : 1,
                transition: 'opacity 0.25s ease',
              }}
            >
              {isSubmitting ? 'Synthesizing...' : 'Generate 3D →'}
            </button>
          </div>
        </div>

      </div>
    </div>
  );
};
