import { MemoryCleanup } from './components/MemoryCleanup';
import { RemotePairingProvider } from './features/phone/RemotePairing';
import { useProjectLibraryStore } from './store/useProjectLibraryStore';
import { isShuttingDown, beginShutdown } from './appLifecycle';
import React, { useState, useCallback, useRef } from 'react';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { listen } from '@tauri-apps/api/event';
import { AnimatePresence, motion } from 'framer-motion';
import './styles/globals.css';
import { DropZone } from './components/DropZone';
import { MultiImageInput } from './components/MultiImageInput';
import type { ReconstructionSelection } from './components/MultiImageInput';
import { SegmentView } from './components/SegmentView';
import { ReferenceGenerationVisualizer } from './components/ReferenceGenerationVisualizer';
import { ProgressOverlay } from './components/ProgressOverlay';
import { Viewport3D } from './components/Viewport3D';
import { TitleBar } from './components/TitleBar';
import { DevToolsModal } from './components/DevTools/DevToolsModal';
import { PrintBuildPreview } from './components/PrintBuildPreview';
import { SaveExportHub } from './features/save-export/SaveExportHub';
import { CloseGuardModal } from './components/CloseGuard/CloseGuardModal';
import { HardwareMeter, type HardwareStats } from './components/HardwareMeter';
import { useProjectStore } from './store/useProjectStore';
import { useDevStore } from './store/useDevStore';
import { useMediaLibraryStore } from './store/useMediaLibraryStore';
import { navigationVisible, useExpandedView, useExpandedViewStore } from './store/useExpandedView';
import { FusionInspector } from './components/FusionInspector';
import { SetupWizard } from './components/SetupWizard';
import { BatchWorkspace } from './features/batch/BatchWorkspace';
import { fusionCompletionPolicy } from './components/fusionCompletion';
import {
  WorkspaceRevealShell,
  NavigationUnderlay,
  WorkspaceSurface,
  NavigationHoverPreview,
} from './components/Shell';

const API = 'http://127.0.0.1:8765';

// ── View states ──────────────────────────────────────────────────
type View = 'drop' | 'multi' | 'reference' | 'segment' | 'generating' | 'viewport';

interface AppState {
  view: View;
  imageFile?: File;
  multiFiles?: File[];
  reconstructionSelection?: ReconstructionSelection;
  isSubmittingMulti?: boolean;
  imageUrl?: string;
  cutoutUrl?: string;
  prompt?: string;
  selectedModelId?: string;
  jobId?: string;
  glbUrl?: string;
  generateTexture?: boolean;
  isGeneratingConcept?: boolean;
  isRegenerating?: boolean;
  error?: string;
  fusionAttemptId?: string;
}


interface AppToast {
  id: string;
  type: 'error' | 'warning' | 'info' | 'success';
  title: string;
  message: string;
}

export type ApiConnectionState = 'connecting' | 'loading' | 'ready' | 'offline' | 'reconnecting';

interface NativeBackendStatus {
  phase: 'starting' | 'ready' | 'restarting' | 'external' | 'degraded' | 'stopped' | 'shutting_down';
  message: string;
  managed: boolean;
  pid?: number;
  restartCount: number;
  processTreeGuarded: boolean;
  lastExitReason?: string;
  fatalCrash?: boolean;
}

interface NativeBackendLog {
  stream: 'stdout' | 'stderr';
  line: string;
}

interface ApiStatusProps {
  onStatusChange?: (status: ApiConnectionState, prev: ApiConnectionState, native?: NativeBackendStatus | null) => void;
  contextStatus?: string;
}

const ApiStatus: React.FC<ApiStatusProps> = ({ onStatusChange, contextStatus }) => {
  const [connState, setConnState] = useState<ApiConnectionState>('connecting');
  const [progress, setProgress] = useState<number>(0);
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [nativeStatus, setNativeStatus] = useState<NativeBackendStatus | null>(null);
  const [nativeLog, setNativeLog] = useState<string>('');
  const prevConnStateRef = useRef<ApiConnectionState>('connecting');

  React.useEffect(() => {
    if (!isTauri()) return;

    let disposed = false;
    const unlisten: Array<() => void> = [];
    invoke<NativeBackendStatus>('backend_status')
      .then((status) => {
        if (!disposed) setNativeStatus(status);
      })
      .catch(() => {});
    listen<NativeBackendStatus>('backend-status', ({ payload }) => {
      if (!disposed) setNativeStatus(payload);
    }).then((stop) => disposed ? stop() : unlisten.push(stop));
    listen<NativeBackendLog>('backend-log', ({ payload }) => {
      if (!disposed) setNativeLog(payload.line.slice(0, 100));
    }).then((stop) => disposed ? stop() : unlisten.push(stop));

    return () => {
      disposed = true;
      unlisten.forEach((stop) => stop());
    };
  }, []);

  const nativeStatusRef = useRef(nativeStatus);
  nativeStatusRef.current = nativeStatus;

  React.useEffect(() => {
    const controller = new AbortController();
    let polling = false;
    const stopped = () => controller.signal.aborted || isShuttingDown();
    let isBooted = false;
    let bootRequested = false;

    const requestBoot = async () => {
      if (bootRequested || stopped()) return;
      if (isTauri()) void invoke('frontend_milestone', { milestone: 'start-boot' });
      const response = await fetch(`${API}/start_boot`, { method: 'POST', signal: controller.signal });
      if (response.ok) {
        const result = await response.json();
        bootRequested = result.status !== 'setup_required';
      }
    };

    const checkHealth = async () => {
      if (stopped() || polling) return;
      polling = true;
      try {
        if (!isBooted) {
          const res = await fetch(`${API}/boot_status`, { cache: 'no-store', signal: controller.signal });
          if (res.ok) {
            if (!bootRequested && isTauri()) void invoke('frontend_milestone', { milestone: 'api-reachable' });
            await requestBoot();
            const data = await res.json();
            if (stopped()) return;
            setProgress(data.progress || 0);
            setStatusMsg(data.status || '');
            if (data.progress >= 100) {
              if (isTauri()) void invoke('frontend_milestone', { milestone: 'boot-ready' });
              isBooted = true;
              const next: ApiConnectionState = 'ready';
              const prev = prevConnStateRef.current;
              prevConnStateRef.current = next;
              setConnState(next);
              if (!stopped()) onStatusChange?.(next, prev, nativeStatusRef.current);
            } else {
              const next: ApiConnectionState = 'loading';
              const prev = prevConnStateRef.current;
              prevConnStateRef.current = next;
              setConnState(next);
              if (!stopped()) onStatusChange?.(next, prev, nativeStatusRef.current);
            }
            return;
          }
        }

        const res = await fetch(`${API}/health`, { cache: 'no-store', signal: controller.signal });
        if (res.ok) {
          const data = await res.json();
          if (stopped()) return;
          if (data.status === 'ok') {
            const next: ApiConnectionState = isBooted ? 'ready' : 'loading';
            if (!isBooted) setStatusMsg('API reachable; waiting for initialization');
            const prev = prevConnStateRef.current;
            if (prev !== next) {
              prevConnStateRef.current = next;
              setConnState(next);
              if (!stopped()) onStatusChange?.(next, prev, nativeStatusRef.current);
            }
            return;
          }
        }

        isBooted = false;
        bootRequested = false;
        const next: ApiConnectionState = prevConnStateRef.current === 'ready' ? 'reconnecting' : 'offline';
        const prev = prevConnStateRef.current;
        if (prev !== next) {
          prevConnStateRef.current = next;
          setConnState(next);
          if (!stopped()) onStatusChange?.(next, prev, nativeStatusRef.current);
        }
      } catch {
        if (stopped()) return;
        isBooted = false;
        bootRequested = false;
        const next: ApiConnectionState = prevConnStateRef.current === 'ready' ? 'reconnecting' : 'offline';
        const prev = prevConnStateRef.current;
        if (prev !== next) {
          prevConnStateRef.current = next;
          setConnState(next);
          if (!stopped()) onStatusChange?.(next, prev, nativeStatusRef.current);
        }
      }
      finally { polling = false; }
    };

    checkHealth();
    const interval = setInterval(checkHealth, 2000);
    const stop = () => { clearInterval(interval); controller.abort(); };
    window.addEventListener('genie3d:shutting-down', stop);
    return () => { stop(); window.removeEventListener('genie3d:shutting-down', stop); };
  }, [onStatusChange]);

  const backendStarting = nativeStatus?.phase === 'starting';
  const dotColor =
    backendStarting ? '#FBBF24' : connState === 'ready'
      ? '#34D399'
      : connState === 'loading' || connState === 'reconnecting'
      ? '#FBBF24'
      : connState === 'offline'
      ? '#F87171'
      : '#94A3B8';

  const labelText =
    nativeStatus?.phase === 'shutting_down' ? 'Closing Genie 3D…' :
    backendStarting && connState !== 'loading' ? 'Starting backend…' :
    connState === 'ready'
      ? contextStatus || 'Backend online'
      : connState === 'loading'
      ? `${statusMsg || 'Loading model'} (${progress}%)`
      : connState === 'reconnecting'
      ? nativeStatus?.message || 'Backend reconnecting…'
      : connState === 'offline'
      ? nativeStatus?.message || 'API offline'
      : nativeLog || nativeStatus?.message || 'Connecting…';

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6, userSelect: 'none', flexShrink: 0 }}>
      <div style={{
        width: 7, height: 7, borderRadius: '50%',
        background: dotColor,
        boxShadow: connState === 'ready' ? '0 0 6px #34D399' : connState === 'loading' || connState === 'reconnecting' ? '0 0 6px #FBBF24' : 'none',
        transition: 'background 0.3s, box-shadow 0.3s',
      }} />
      <span style={{ fontSize: 11, color: 'var(--text-dim)', whiteSpace: 'nowrap' }}>
        {labelText}
      </span>
    </div>
  );
};

// ── Bottom Status Bar ────────────────────────────────────────────
const StatusBar: React.FC<{
  isIntro?: boolean;
  onStatusChange?: (status: ApiConnectionState, prev: ApiConnectionState, native?: NativeBackendStatus | null) => void;
  contextStatus?: string;
}> = ({ isIntro = false, onStatusChange, contextStatus }) => {
  const [hardwareStats, setHardwareStats] = useState<HardwareStats | null>(null);

  React.useEffect(() => {
    if (!isTauri()) return;

    // Fetch initial stats immediately
    invoke<HardwareStats>('get_hardware_stats')
      .then(setHardwareStats)
      .catch(() => {});

    // Listen for live 1-second telemetry broadcast from Rust
    let unlisten: (() => void) | undefined;
    listen<HardwareStats>('hardware-stats', (event) => {
      setHardwareStats(event.payload);
    }).then(fn => {
      unlisten = fn;
    });

    return () => {
      if (unlisten) unlisten();
    };
  }, []);

  const cpuPct = hardwareStats?.cpuUsagePercent ?? 0;
  const gpuPct = hardwareStats?.gpuUsagePercent;
  const ramUsedGb = hardwareStats ? (hardwareStats.ramUsedBytes / (1024 ** 3)).toFixed(1) : '0';
  const ramTotalGb = hardwareStats ? (hardwareStats.ramTotalBytes / (1024 ** 3)).toFixed(0) : '0';
  const ramPct = hardwareStats && hardwareStats.ramTotalBytes > 0
    ? (hardwareStats.ramUsedBytes / hardwareStats.ramTotalBytes) * 100
    : 0;

  const vramUsedGb = hardwareStats?.vramUsedBytes != null ? (hardwareStats.vramUsedBytes / (1024 ** 3)).toFixed(1) : null;
  const vramTotalGb = hardwareStats?.vramTotalBytes != null ? (hardwareStats.vramTotalBytes / (1024 ** 3)).toFixed(1) : null;
  const vramPct = hardwareStats?.vramUsedBytes != null && hardwareStats?.vramTotalBytes
    ? (hardwareStats.vramUsedBytes / hardwareStats.vramTotalBytes) * 100
    : 0;

  const gpuTooltip = hardwareStats?.gpuName
    ? `${hardwareStats.gpuName}\nGPU Utilization: ${gpuPct !== null && gpuPct !== undefined ? Math.round(gpuPct) : 0}%\nVRAM: ${vramUsedGb || 0} / ${vramTotalGb || 0} GB`
    : undefined;

  return (
    <div
      style={{
        height: 24,
        width: '100%',
        background: 'var(--bg-base)',
        borderTop: '1px solid var(--border)',
        display: 'flex',
        alignItems: 'center',
        padding: '0 12px',
        zIndex: 1000,
        boxSizing: 'border-box',
      }}
    >

      {/* Spacer pushing telemetry HUD and status to the right */}
      <div style={{ flex: 1 }} />

      {/* Right-aligned telemetry HUD & Backend Status cluster */}
      <motion.div
        initial={isIntro ? { opacity: 0, y: 20 } : { opacity: 1, y: 0 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.38, delay: isIntro ? 1.05 : 0, ease: 'easeOut' }}
        style={{ display: 'flex', alignItems: 'center', gap: 14 }}
      >
        {hardwareStats ? (
          <>
            <HardwareMeter
              label="CPU"
              text={`${Math.round(cpuPct)}%`}
              percent={cpuPct}
            />
            <HardwareMeter
              label="GPU"
              text={gpuPct !== null && gpuPct !== undefined ? `${Math.round(gpuPct)}%` : 'N/A'}
              percent={gpuPct ?? 0}
              tooltip={gpuTooltip}
            />
            <MemoryCleanup><HardwareMeter
              label="RAM"
              text={`${ramUsedGb} / ${ramTotalGb} GB`}
              percent={ramPct}
            /></MemoryCleanup>
            <HardwareMeter
              label="VRAM"
              text={vramUsedGb && vramTotalGb ? `${vramUsedGb} / ${vramTotalGb} GB` : 'N/A'}
              percent={vramPct}
              tooltip={gpuTooltip}
            />
          </>
        ) : (
          <div style={{ fontSize: 11, fontWeight: 400, color: 'var(--text-dim)' }}>
            Telemetry initializing…
          </div>
        )}

        {/* Subtle vertical divider between HW HUD and backend status */}
        <div style={{ width: 1, height: 11, background: 'rgba(255, 255, 255, 0.12)', margin: '0 2px' }} />

        {/* Backend Status */}
        <ApiStatus onStatusChange={onStatusChange} contextStatus={contextStatus} />
      </motion.div>
    </div>
  );
};

// ── App ──────────────────────────────────────────────────────────
export default function App() {
  const legacyGeneration = useDevStore(state => state.legacyGeneration);
  const [state, setState] = useState<AppState>(() => ({
    view: 'drop',
    selectedModelId: localStorage.getItem('genie3d:selected_model') || 'flux2-klein-4b',
  }));
  const [generationProgress, setGenerationProgress] = useState<number>(0);
  const [batchOpen, setBatchOpen] = useState(false);
  const [batchSelected, setBatchSelected] = useState(false);
  const [batchGroupId, setBatchGroupId] = useState<string | null>(null);
  const closeBatch = useCallback(() => setBatchOpen(false), []);
  const clearBatchSelection = useCallback(() => setBatchSelected(false), []);
  const openBatch = useCallback(() => {
    setBatchSelected(true);
    setBatchOpen(true);
  }, []);
  React.useEffect(() => {
    const open = (event: Event) => {
      setBatchGroupId((event as CustomEvent<string | undefined>).detail || null);
      openBatch();
    };
    window.addEventListener('genie:open-batch', open);
    return () => window.removeEventListener('genie:open-batch', open);
  }, [openBatch]);
  const [isIntro, setIsIntro] = useState<boolean>(true);
  const [navigationRequestedOpen, setNavigationOpen] = useState(false);
  const expandedViewCount = useExpandedViewStore(state => state.activeCount);
  const isNavigationOpen = navigationVisible(navigationRequestedOpen, expandedViewCount);
  const isHubOpen = useProjectStore(s => s.isHubOpen);
  useExpandedView(isHubOpen);

  const [isHoverPreviewOpen, setIsHoverPreviewOpen] = useState(false);
  const hoverPreviewTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const hoverLeaveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const toggleNavigation = useCallback(() => {
    setIsHoverPreviewOpen(false);
    if (hoverPreviewTimerRef.current) clearTimeout(hoverPreviewTimerRef.current);
    if (hoverLeaveTimerRef.current) clearTimeout(hoverLeaveTimerRef.current);
    setNavigationOpen(prev => !prev);
  }, []);

  const handleHoverNavigationEnter = useCallback(() => {
    if (isNavigationOpen) return;
    if (hoverLeaveTimerRef.current) {
      clearTimeout(hoverLeaveTimerRef.current);
      hoverLeaveTimerRef.current = null;
    }
    hoverPreviewTimerRef.current = setTimeout(() => {
      setIsHoverPreviewOpen(true);
    }, 110);
  }, [isNavigationOpen]);

  const handleHoverNavigationLeave = useCallback(() => {
    if (hoverPreviewTimerRef.current) {
      clearTimeout(hoverPreviewTimerRef.current);
      hoverPreviewTimerRef.current = null;
    }
    hoverLeaveTimerRef.current = setTimeout(() => {
      if (!useExpandedViewStore.getState().activeCount) setIsHoverPreviewOpen(false);
    }, 240);
  }, []);

  const handlePopupMouseEnter = useCallback(() => {
    if (hoverLeaveTimerRef.current) {
      clearTimeout(hoverLeaveTimerRef.current);
      hoverLeaveTimerRef.current = null;
    }
  }, []);

  const handlePopupMouseLeave = useCallback(() => {
    hoverLeaveTimerRef.current = setTimeout(() => {
      if (!useExpandedViewStore.getState().activeCount) setIsHoverPreviewOpen(false);
    }, 180);
  }, []);

  // Dismiss hover sneak-peek if user clicks outside
  React.useEffect(() => {
    if (!isHoverPreviewOpen) return;
    const handleGlobalMouseDown = (e: MouseEvent) => {
      if (useExpandedViewStore.getState().activeCount) return;
      const target = e.target as HTMLElement | null;
      if (target && !target.closest('.titlebar-underlay-toggle') && !target.closest('.navigation-hover-preview')) {
        setIsHoverPreviewOpen(false);
      }
    };
    window.addEventListener('mousedown', handleGlobalMouseDown);
    return () => window.removeEventListener('mousedown', handleGlobalMouseDown);
  }, [isHoverPreviewOpen]);
  const isGeneratingRef = useRef(false);
  const meshRequestRef = useRef<{ sourceConceptId?: string; generation?: Record<string, unknown> } | null>(null);
  const meshEpochRef = useRef(0);
  const conceptEpochRef = useRef(0);
  const activeMeshJobRef = useRef<string | null>(null);
  const projectInputRef = useRef<HTMLInputElement>(null);
  const [isOpeningProject, setIsOpeningProject] = useState(false);
  const wasReady = useRef(false);
  const interruptedJobRef = useRef<{ jobId?: string; timestamp: number } | null>(null);

  const [toast, setToast] = useState<AppToast | null>(null);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const showToast = useCallback((t: Omit<AppToast, 'id'>, durationMs = 6000) => {
    if (isShuttingDown()) return;
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    const newToast: AppToast = { ...t, id: String(Date.now()) };
    setToast(newToast);
    if (durationMs > 0) {
      toastTimerRef.current = setTimeout(() => {
        setToast(null);
      }, durationMs);
    }
  }, []);
  const notifyBatch = useCallback((message: string, warning = false) => {
    showToast({ type: warning ? 'warning' : 'info', title: 'Batch processing', message }, 8000);
  }, [showToast]);

  const handleApiStatusChange = useCallback((status: ApiConnectionState, prev: ApiConnectionState, native?: NativeBackendStatus | null) => {
    if (isShuttingDown()) return;
    const recovering = wasReady.current;
    if (status === 'ready') wasReady.current = true;
    if (recovering && (prev === 'offline' || prev === 'reconnecting') && status === 'ready') {
      const isInterrupted = interruptedJobRef.current && (Date.now() - interruptedJobRef.current.timestamp < 45000);
      if (isInterrupted || native?.fatalCrash) {
        showToast({
          type: 'error',
          title: 'Backend Recovered After Crash',
          message: native?.lastExitReason
            ? `Backend restarted after fatal crash (${native.lastExitReason}). The active 3D generation was aborted.`
            : 'Backend restarted after unexpected termination. The previous 3D generation could not be recovered.',
        }, 10000);
      } else {
        showToast({
          type: 'success',
          title: 'Backend Reconnected',
          message: 'Backend server is online and verified healthy.',
        }, 5000);
      }
      window.dispatchEvent(new CustomEvent('genie3d:api-reconnected'));
    } else if (prev === 'ready' && (status === 'offline' || status === 'reconnecting')) {
      showToast({
        type: 'warning',
        title: 'Backend Connection Lost',
        message: native?.phase === 'restarting'
          ? 'The backend exited unexpectedly. Its supervisor is restarting it.'
          : 'The backend is not responding. Checking its connection…',
      }, 7000);
    }
  }, [showToast]);

  React.useEffect(() => {
    useProjectStore.getState().initNativeEnvironment();
    const timer = setTimeout(() => {
      setIsIntro(false);
    }, 2200);
    return () => clearTimeout(timer);
  }, []);

  // Periodic idle memory dump (every 45s when idle)
  React.useEffect(() => {
    const interval = setInterval(() => {
      if (!isGeneratingRef.current && state.view !== 'generating') {
        fetch('http://127.0.0.1:8765/memory/clean', { method: 'POST' }).catch(() => {});
      }
    }, 45000);
    return () => clearInterval(interval);
  }, [state.view]);

  // ── Handlers ──────────────────────────────────────────────────
  const handleImageDropped = useCallback((file: File, url: string) => {
    const baseName = file.name.replace(/\.[^/.]+$/, '');
    useProjectStore.getState().clearProjectSession();
    useProjectStore.getState().setProjectName(baseName);
    useProjectStore.getState().setSourceAsset({
      file,
      url,
      sourceKind: 'imported',
      byteSize: file.size,
    });
    useProjectStore.getState().recordConceptIteration(file, url, undefined, undefined, 'imported');
    void useMediaLibraryStore.getState().importFiles([file]);
    setState({ view: 'segment', imageFile: file, imageUrl: url, prompt: undefined });
  }, []);

  const handleMultipleImages = useCallback((files: File[], modelId?: string) => {
    useProjectStore.getState().clearProjectSession();
    useProjectStore.getState().setProjectName(files[0]?.name.replace(/\.[^/.]+$/, '') || 'Untitled project');
    useProjectStore.getState().setMultiFiles(files);
    // A single-image model/stale preference must not leak into photo routing.
    const effectiveMultiModel = modelId === 'da3-base' ? 'da3-base' : 'genie-fusion';
    void useMediaLibraryStore.getState().importFiles(files);
    setState(previous => ({ ...previous, view: 'multi', multiFiles: files, selectedModelId: effectiveMultiModel }));
  }, []);

  const handleReconstruct = useCallback(async (selection: ReconstructionSelection) => {
    if (isGeneratingRef.current) return;
    const fusion25 = !useDevStore.getState().legacyGeneration || selection.settings.fusion25 === true;
    isGeneratingRef.current = true;
    const epoch = ++meshEpochRef.current;
    const effectiveModelId = (selection.settings as any).model_id === 'da3-base' ? 'da3-base' : 'genie-fusion';
    meshRequestRef.current = { generation: { ...selection.settings, fusion25, model_id: effectiveModelId,
      input_count: selection.files.length, octree_res: selection.settings.octree_res } };
    activeMeshJobRef.current = null;
    const file = selection.files[0];
    const preview = URL.createObjectURL(file);
    setGenerationProgress(0);
    setState(previous => ({ ...previous, view: 'generating', jobId: undefined,
      reconstructionSelection: selection, multiFiles: selection.sources || previous.multiFiles, cutoutUrl: preview, imageUrl: preview,
      isSubmittingMulti: true, generateTexture: selection.settings.generate_texture, error: undefined }));
    try {
      const form = new FormData();
      selection.files.forEach(file => form.append('images', file));
      (selection.sources || selection.files).forEach(file => form.append('source_images', file));
      form.append('input_kind', selection.kind);
      form.append('model_id', effectiveModelId);
      form.append('views', JSON.stringify(selection.views));
      if (selection.reconstructionId) form.append('reconstruction_id', selection.reconstructionId);
      Object.entries(selection.settings).forEach(([key, value]) => {
        // Multipart duplicates can override the canonical backend above.
        if (key !== 'model_id' && key !== 'fusion25') form.append(key, typeof value === 'object' ? JSON.stringify(value) : String(value));
      });
      form.append('fusion25', String(fusion25));
      const response = await fetch(`${API}/reconstruct`, { method: 'POST', body: form });
      let result: any = null;
      try {
        result = await response.json();
      } catch {}
      if (epoch !== meshEpochRef.current) {
        if (result?.job_id) fetch(`${API}/jobs/${result.job_id}/cancel`, { method: 'POST' }).catch(() => {});
        return;
      }
      if (!response.ok) {
        const errorDetail = result?.detail || result?.error || `Reconstruction request rejected (HTTP ${response.status})`;
        throw new Error(typeof errorDetail === 'string' ? errorDetail : JSON.stringify(errorDetail));
      }
      if (typeof result?.job_id !== 'string' || !result.job_id) throw new Error('Reconstruction returned no generation job. Please try again.');
      meshRequestRef.current = { generation: { ...meshRequestRef.current?.generation,
        reconstruction_id: result.reconstruction_id, pipeline: result.pipeline, seed: result.seed } };
      activeMeshJobRef.current = result.job_id;
      useProjectStore.getState().setSourceAsset({ file, url: preview, byteSize: file.size });
      useProjectStore.getState().setMultiFiles(selection.sources || selection.files);
      setState(previous => ({ ...previous, view: 'generating', jobId: result.job_id,
        imageUrl: preview, isSubmittingMulti: false, generateTexture: selection.settings.generate_texture }));
    } catch (error) {
      if (epoch !== meshEpochRef.current) return;
      isGeneratingRef.current = false;
      URL.revokeObjectURL(preview);
      let message = 'Reconstruction failed';
      if (error instanceof Error) {
        message = error.message;
      } else if (typeof error === 'string') {
        message = error;
      }
      if (message.includes('Failed to fetch')) {
        message = 'Unable to reach the Genie 3D backend (http://127.0.0.1:8765). Ensure the service is running.';
      }
      setState(previous => ({ ...previous, view: 'multi', jobId: undefined,
        cutoutUrl: undefined, imageUrl: undefined, isSubmittingMulti: false, error: message }));
    }
  }, []);

  const handlePromptSubmit = useCallback(async (
    promptText: string,
    modelId?: string,
    viewMode?: string,
    enableViewOptimizer: boolean = true,
  ) => {
    const effectiveModelId = modelId || localStorage.getItem('genie3d:selected_model') || 'flux2-klein-4b';
    try {
      localStorage.setItem('genie3d:selected_model', effectiveModelId);
    } catch {}

    const safeName = promptText.trim().replace(/[<>:"/\\|?*\x00-\x1f]/g, ' ').replace(/\s+/g, ' ').slice(0, 60).replace(/[ .]+$/, '');
    useProjectStore.getState().clearProjectSession();
    useProjectStore.getState().setProjectName(safeName || 'Untitled project');
    useProjectStore.getState().incrementRevision();

    const epoch = ++conceptEpochRef.current;

    setState(prev => ({
      ...prev,
      view: 'segment',
      imageFile: undefined,
      imageUrl: undefined,
      cutoutUrl: undefined,
      isGeneratingConcept: true,
      prompt: promptText,
      selectedModelId: effectiveModelId,
      error: undefined,
    }));

    try {
      const fd = new FormData();
      fd.append('prompt', promptText);
      fd.append('model_id', effectiveModelId);
      fd.append('view_mode', viewMode || 'auto');
      fd.append('enable_view_optimizer', String(enableViewOptimizer));

      const res = await fetch(`${API}/text2image`, { method: 'POST', body: fd });
      if (!res.ok) {
        let errMsg = `Concept error: ${res.statusText}`;
        try {
          const errData = await res.json();
          if (errData.error) errMsg = errData.error;
        } catch {}
        throw new Error(errMsg);
      }
      const data = await res.json();
      if (!data.image_b64) throw new Error('No concept image generated');

      const byteCharacters = atob(data.image_b64);
      const byteNumbers = new Array(byteCharacters.length);
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNumbers);
      const blob = new Blob([byteArray], { type: 'image/png' });
      const safeName = promptText.trim().replace(/[<>:"/\\|?*\x00-\x1f]/g, ' ').replace(/\s+/g, ' ').slice(0, 60).replace(/[ .]+$/, '');
      const file = new File([blob], `${safeName || 'prompt'}_concept.png`, { type: 'image/png' });
      const url = URL.createObjectURL(blob);

      if (epoch !== conceptEpochRef.current) return;

      const currentName = useProjectStore.getState().projectName;
      useProjectStore.getState().clearProjectSession();
      useProjectStore.getState().setProjectName(currentName || safeName || 'Untitled project');
      useProjectStore.getState().setSourceAsset({
        file,
        blob,
        url,
        prompt: promptText,
        sourceKind: 'generated',
        byteSize: blob.size,
      });
      useProjectStore.getState().recordConceptIteration(blob, url, promptText, data.view_plan, 'generated');

      setState(prev => ({
        ...prev,
        view: 'segment',
        imageFile: file,
        imageUrl: url,
        prompt: promptText,
        selectedModelId: effectiveModelId,
        isGeneratingConcept: false,
      }));
    } catch (err) {
      if (epoch !== conceptEpochRef.current) return;
      setState(prev => ({ ...prev, view: 'drop', error: String(err), isGeneratingConcept: false }));
    }
  }, []);



  const handleSegmentConfirm = useCallback(async (blob: Blob, generateTexture: boolean, params: { steps: number, guidance: number, octree_res: number, bas_relief: boolean, bas_relief_scale: number, enhancement_mode: string, integration_method: string, wk_lambda: number, wk_mu: number, mesh_upscale: boolean, mesh_upscale_level: number, auto_displacement: boolean, cadfit?: boolean, model_version?: string }) => {
    if (isGeneratingRef.current) return;
    params = { ...params, model_version: useDevStore.getState().legacyGeneration ? params.model_version || '2.1' : '2.1' };
    isGeneratingRef.current = true;
    const epoch = ++meshEpochRef.current;
    activeMeshJobRef.current = null;

    meshRequestRef.current = { sourceConceptId: useProjectStore.getState().activeConceptId || undefined,
      generation: { ...params, generateTexture } };
    const cutoutUrl = URL.createObjectURL(blob);
    setState(prev => ({ ...prev, view: prev.view === 'viewport' ? 'viewport' : 'generating',
      isRegenerating: prev.view === 'viewport', jobId: undefined, cutoutUrl }));
    setGenerationProgress(0);
    try {
      const fd = new FormData();
      fd.append('image', blob, 'segmented.png');
      fd.append('generate_texture', String(generateTexture));
      fd.append('steps', String(params.steps));
      fd.append('guidance', String(params.guidance));
      fd.append('octree_res', String(params.octree_res));
      fd.append('bas_relief', String(params.bas_relief));
      fd.append('bas_relief_scale', String(params.bas_relief_scale));
      fd.append('enhancement_mode', params.enhancement_mode);
      fd.append('integration_method', params.integration_method);
      fd.append('wk_lambda', String(params.wk_lambda));
      fd.append('wk_mu', String(params.wk_mu));
      fd.append('mesh_upscale', String(params.mesh_upscale));
      fd.append('mesh_upscale_level', String(params.mesh_upscale_level));
      fd.append('auto_displacement', String(params.auto_displacement));
      fd.append('cadfit', String(params.cadfit ?? false));
      fd.append('model_version', params.model_version || '2.1');

      const res = await fetch(`${API}/generate`, { method: 'POST', body: fd });
      if (!res.ok) {
        let errMsg = `Generate error: ${res.statusText}`;
        try {
          const errData = await res.json();
          if (errData.error) errMsg = errData.error;
        } catch { }
        throw new Error(errMsg);
      }
      const { job_id } = await res.json();
      if (epoch !== meshEpochRef.current) {
        if (job_id) fetch(`${API}/jobs/${job_id}/cancel`, { method: 'POST' }).catch(() => {});
        return;
      }
      activeMeshJobRef.current = job_id;
      setState(prev => ({ ...prev, jobId: job_id, generateTexture: generateTexture }));
    } catch (err) {
      if (epoch !== meshEpochRef.current) return;
      isGeneratingRef.current = false;
      setState(prev => ({ ...prev, error: String(err), view: prev.isRegenerating ? 'viewport' : 'segment', isRegenerating: false }));
    }
  }, []);

  const handleGenerationComplete = useCallback(async (glbUrl: string, expectedJobId?: string) => {
    if (!expectedJobId || activeMeshJobRef.current !== expectedJobId) return;
    const provenance = meshRequestRef.current;
    const generation = provenance?.generation;
    if (generation?.reconstruction_id && (generation?.pipeline === 'fusion-evidence-v1' ||
      generation?.pipeline === 'fusion-2.5-surface-transfer-v1')) {
      let activate = false;
      let message = 'Assembly not applied. Result review is unavailable.';
      try {
        const response = await fetch(`${API}/reconstruction/${encodeURIComponent(String(generation.reconstruction_id))}`);
        if (!response.ok) throw new Error('Reconstruction decision unavailable');
        const document = await response.json();
        const policy = fusionCompletionPolicy(document, generation.cached_fusion_only === true,
          generation.cached_fusion_action === 'use_candidate' ? 'use_candidate' : 'assemble');
        activate = policy.activate;
        message = policy.message;
      } catch { /* Preserve the active model when new decision metadata is unavailable. */ }
      if (activeMeshJobRef.current !== expectedJobId) return;
      if (message) showToast({ type: activate ? 'info' : 'error', title: activate ? 'Preserved surface' : 'Assembly not applied', message }, 10000);
      if (!activate) {
        activeMeshJobRef.current = null;
        isGeneratingRef.current = false;
        setState(prev => ({ ...prev, isRegenerating: false, jobId: undefined, error: message,
          fusionAttemptId: String(generation.reconstruction_id) }));
        return;
      }
    }
    let size = 14 * 1024 * 1024;
    try {
      const head = await fetch(glbUrl, { method: 'HEAD' });
      const len = head.headers.get('content-length');
      if (len) size = parseInt(len, 10);
    } catch {}

    if (activeMeshJobRef.current !== expectedJobId) return;
    activeMeshJobRef.current = null;
    useProjectStore.getState().recordMeshVersion(glbUrl, undefined, size, undefined, undefined, provenance || undefined);
    isGeneratingRef.current = false;
    setState(prev => ({ ...prev, view: 'viewport', glbUrl, isRegenerating: false }));

    // Immediately autodump RAM post generation
    setTimeout(() => {
      fetch('http://127.0.0.1:8765/memory/clean', { method: 'POST' }).catch(() => {});
    }, 1200);
  }, [showToast]);

  const handleMeshRegenerate = useCallback(async (sourceId: string) => {
    if (isGeneratingRef.current) return;
    const project = useProjectStore.getState();
    const source = project.conceptIterations.find(concept => concept.id === sourceId);
    if (!source) throw new Error('Select a source image first.');
    project.setActiveConceptId(sourceId);
    if (!source.maskBlob) {
      setState(prev => ({ ...prev, view: 'segment', imageUrl: source.url,
        imageFile: source.blob ? new File([source.blob], 'concept.png', { type: source.blob.type }) : prev.imageFile }));
      return;
    }
    const selectedMesh = project.meshVersions.find(mesh => mesh.id === project.activeMeshId);
    const settings = selectedMesh?.generation;
    if (!settings) throw new Error('Open the image editor to choose generation settings for this result.');
    await handleSegmentConfirm(source.maskBlob, Boolean(settings.generateTexture),
      settings as Parameters<typeof handleSegmentConfirm>[2]);
  }, [handleSegmentConfirm]);

  const handleGenerationError = useCallback((msg: string, expectedJobId?: string) => {
    if (!expectedJobId || activeMeshJobRef.current !== expectedJobId) return;
    activeMeshJobRef.current = null;
    isGeneratingRef.current = false;

    const isConnLost = msg.toLowerCase().includes('connection') || msg.toLowerCase().includes('lost') || msg.toLowerCase().includes('terminated');
    if (isConnLost) {
      interruptedJobRef.current = {
        jobId: state.jobId,
        timestamp: Date.now(),
      };
    }
    showToast({
      type: 'error',
      title: isConnLost ? 'Generation Interrupted' : 'Generation Error',
      message: isConnLost
        ? 'Connection to generation server was lost mid-progress. The watchdog is restarting the server...'
        : msg,
    }, 8000);
    setState(prev => ({ ...prev, error: msg, isRegenerating: false, isSubmittingMulti: false,
      view: prev.isRegenerating ? 'viewport' : prev.multiFiles ? 'multi' : prev.imageFile ? 'segment' : 'drop' }));
    fetch('http://127.0.0.1:8765/memory/clean', { method: 'POST' }).catch(() => {});
  }, [showToast, state.jobId]);

  const resetWorkspace = useCallback(() => {
    conceptEpochRef.current++;
    meshEpochRef.current++;
    const ownedJob = activeMeshJobRef.current;
    activeMeshJobRef.current = null;
    if (ownedJob) fetch(`${API}/jobs/${ownedJob}/cancel`, { method: 'POST' }).catch(() => {});
    isGeneratingRef.current = false;
    interruptedJobRef.current = null;
    useProjectStore.getState().clearProjectSession();
    setState(prev => {
      if (prev.cutoutUrl) URL.revokeObjectURL(prev.cutoutUrl);
      return {
        view: 'drop',
        selectedModelId: prev.selectedModelId || localStorage.getItem('genie3d:selected_model') || 'flux2-klein-4b',
      };
    });
    setGenerationProgress(0);
  }, []);

  const handleStartNew = useCallback(() => {
    const project = useProjectStore.getState();
    if (project.isSaving) {
      setState(previous => ({ ...previous, error: 'Wait for the project to finish saving.' }));
      return;
    }
    if (project.isDirty) project.openCloseGuard('Save changes before starting a new project?', resetWorkspace);
    else resetWorkspace();
  }, [resetWorkspace]);

  const handleBack = useCallback(() => {
    conceptEpochRef.current++;
    fetch(`${API}/pipeline/unload`, { method: 'POST' }).catch(() => {});
    setState(prev => ({
      ...prev,
      view: 'drop',
      selectedModelId: prev.selectedModelId || (typeof localStorage !== 'undefined' ? localStorage.getItem('genie3d:selected_model') : null) || 'flux2-klein-4b',
      isGeneratingConcept: false,
    }));
  }, []);

  const handleViewportBack = useCallback(() => {
    fetch(`${API}/pipeline/unload`, { method: 'POST' }).catch(() => {});
    const project = useProjectStore.getState();
    const isMultiProject = Boolean(
      (state.multiFiles && state.multiFiles.length > 0) ||
      (project.multiFiles && project.multiFiles.length > 0) ||
      (project.conceptIterations.length === 0 && project.meshVersions.some(m => (Number(m.generation?.input_count) || 0) > 1 || m.generation?.reconstruction_id))
    );

    if (isMultiProject) {
      const files = state.multiFiles || project.multiFiles || undefined;
      setState(prev => ({
        ...prev,
        view: 'drop',
        multiFiles: files,
        imageFile: undefined,
        imageUrl: undefined,
      }));
      return;
    }

    setState(prev => ({
      ...prev,
      view: (project.conceptIterations.length > 0 || (prev.imageFile && prev.imageUrl)) ? 'segment' : 'drop',
    }));
  }, [state.multiFiles]);

  const requestOpenProject = useCallback(() => {
    if (isGeneratingRef.current || isOpeningProject) {
      setState(previous => ({ ...previous, error: 'Finish or cancel the current operation before opening a project.' }));
      return;
    }
    const open = () => projectInputRef.current?.click();
    const project = useProjectStore.getState();
    if (project.isDirty) project.openCloseGuard('Open another project?', open);
    else open();
  }, [isOpeningProject]);

  const resolveProjectMultiFiles = async (
    project: ReturnType<typeof useProjectStore.getState>,
    activeMesh?: (ReturnType<typeof useProjectStore.getState>)['meshVersions'][0]
  ): Promise<File[]> => {
    if (project.multiFiles && project.multiFiles.length > 0) {
      return project.multiFiles;
    }

    const reconId = activeMesh?.generation?.reconstruction_id as string | undefined;
    if (reconId) {
      try {
        const reconRes = await fetch(`${API}/reconstruction/${encodeURIComponent(reconId)}`);
        if (reconRes.ok) {
          const reconData = await reconRes.json();
          if (Array.isArray(reconData.sources) && reconData.sources.length > 0) {
            const fetched: File[] = [];
            for (const s of reconData.sources) {
              const assetRes = await fetch(`${API}/reconstruction/${encodeURIComponent(reconId)}/asset/${encodeURIComponent(s.image)}`);
              if (assetRes.ok) {
                const blob = await assetRes.blob();
                fetched.push(new File([blob], s.image, { type: blob.type || 'image/png' }));
              }
            }
            if (fetched.length > 0) return fetched;
          }
        }
      } catch {}
    }

    const expectedCount = Number(activeMesh?.generation?.input_count) || 0;
    if (expectedCount > 1) {
      try {
        const libRes = await fetch(`${API}/project/library/media/list`);
        if (libRes.ok) {
          const libData = await libRes.json();
          const items: Array<{ id: string; name: string; url: string }> = libData.items || [];
          const photoItems = items.filter(it => !it.name.includes('_concept_') && !it.name.endsWith('_source.png') && !it.name.includes('_mask'));

          const match = project.projectName.match(/^(.*?)(\d+)$/);
          if (match) {
            const stemPrefix = match[1];
            const seqPattern = new RegExp(`^${stemPrefix.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\d+`, 'i');
            const matched = photoItems.filter(it => seqPattern.test(it.name.replace(/\.[^/.]+$/, '')));
            if (matched.length >= expectedCount) {
              matched.sort((a, b) => a.name.localeCompare(b.name));
              const slice = matched.slice(0, expectedCount);
              const fetched = await Promise.all(slice.map(async item => {
                const res = await fetch(item.url);
                return new File([await res.blob()], item.name, { type: 'image/jpeg' });
              }));
              if (fetched.length === expectedCount) return fetched;
            }
          }
        }
      } catch {}
    }

    if (project.sourceAsset?.blob) {
      return [new File([project.sourceAsset.blob], `${project.projectName}_original.png`, { type: project.sourceAsset.blob.type || 'image/png' })];
    }

    return [];
  };

  const openProjectFile = async (file: File, savedPath?: string) => {
    if (isOpeningProject || isGeneratingRef.current) return;
    setIsOpeningProject(true);
    try {
      await useProjectStore.getState().importProject(file);
      if (savedPath) {
        useProjectStore.setState({ projectFilePath: savedPath, projectName: file.name.replace(/\.genie3d$/i, ''), projectPath: savedPath.replace(/[\\/][^\\/]+$/, ''), isCustomName: true });
        useProjectLibraryStore.getState().remember(savedPath);
      }
      meshEpochRef.current++;
      activeMeshJobRef.current = null;
      const project = useProjectStore.getState();
      const concept = project.conceptIterations.find(item => item.id === project.activeConceptId);
      const mesh = project.meshVersions.find(item => item.id === project.activeMeshId);
      const isMulti = Boolean(
        (project.multiFiles && project.multiFiles.length > 0) ||
        (mesh?.generation?.input_count && Number(mesh.generation.input_count) > 1) ||
        mesh?.generation?.reconstruction_id ||
        (project.conceptIterations.length === 0 && mesh)
      );

      if (isMulti) {
        const resolved = await resolveProjectMultiFiles(project, mesh);
        project.setMultiFiles(resolved, { restored: true });
        setState({
          view: mesh ? 'viewport' : 'drop',
          glbUrl: mesh?.glbUrl,
          generateTexture: Boolean(mesh?.generation?.generateTexture),
          multiFiles: resolved,
          imageFile: undefined,
          imageUrl: undefined,
          prompt: undefined,
          selectedModelId: (mesh?.generation?.model_id as string) || 'da3-base',
        });
      } else {
        const image = concept?.blob || project.sourceAsset?.blob;
        setState({
          view: mesh ? 'viewport' : concept ? 'segment' : 'drop',
          glbUrl: mesh?.glbUrl,
          generateTexture: Boolean(mesh?.generation?.generateTexture),
          imageFile: image ? new File([image], 'project-image.png', { type: image.type }) : undefined,
          imageUrl: concept?.url || project.sourceAsset?.url,
          prompt: concept?.prompt || project.sourceAsset?.prompt,
          multiFiles: undefined,
        });
      }
    } catch (error) {
      setState(previous => ({ ...previous, error: error instanceof Error ? error.message : String(error) }));
    } finally { setIsOpeningProject(false); }
  };

  React.useEffect(() => {
    const openSaved = (event: Event) => {
      const path = (event as CustomEvent<string>).detail;
      if (isOpeningProject || isGeneratingRef.current || state.isGeneratingConcept || useProjectStore.getState().isSaving) {
        setState(previous => ({ ...previous, error: 'Finish the current operation before opening another project.' }));
        return;
      }
      const open = async () => {
        try {
          const response = await fetch(`${API}/project/library/file?path=${encodeURIComponent(path)}`);
          if (!response.ok) throw new Error('Saved project is missing or cannot be read.');
          await openProjectFile(new File([await response.blob()], path.split(/[\\/]/).pop()!), path);
        } catch (error) { setState(previous => ({ ...previous, error: String(error) })); }
      };
      const project = useProjectStore.getState();
      if (project.isDirty) project.openCloseGuard('Save changes before opening another project?', () => { void open(); });
      else void open();
    };
    const reset = () => resetWorkspace();
    window.addEventListener('genie:open-saved-project', openSaved);
    window.addEventListener('genie:project-deleted', reset);
    return () => {
      window.removeEventListener('genie:open-saved-project', openSaved);
      window.removeEventListener('genie:project-deleted', reset);
    };
  });

  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        setNavigationOpen(prev => !prev);
      } else if (e.ctrlKey && e.key.toLowerCase() === 'n') {
        e.preventDefault();
        handleStartNew();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleStartNew]);

  React.useEffect(() => {
    if (!isTauri()) {
      const handleBeforeUnload = (e: BeforeUnloadEvent) => {
        if (useProjectStore.getState().isDirty) {
          e.preventDefault();
          e.returnValue = '';
        }
      };
      window.addEventListener('beforeunload', handleBeforeUnload);
      return () => window.removeEventListener('beforeunload', handleBeforeUnload);
    }

    // Keep Rust informed of project dirty state for instant taskbar close handling
    const unsubDirty = useProjectStore.subscribe((state, prev) => {
      if (state && prev && state.isDirty !== prev.isDirty) {
        void invoke('set_project_dirty', { dirty: state.isDirty }).catch(() => {});
      }
    });
    void invoke('set_project_dirty', { dirty: useProjectStore.getState().isDirty }).catch(() => {});

    let unlisten: (() => void) | undefined;
    void listen('window-close-requested', async () => {
      const project = useProjectStore.getState();
      const doExit = async () => {
        beginShutdown();
        try {
          await invoke('exit_app');
        } catch (err) {
          console.warn('exit_app invoke error:', err);
        }
      };

      if (project.isDirty) {
        await invoke('restore_and_focus_window').catch(() => {});
        project.openCloseGuard(undefined, doExit);
      } else {
        await doExit();
      }
    }).then(fn => {
      unlisten = fn;
    });

    return () => {
      unsubDirty();
      if (unlisten) unlisten();
    };
  }, []);

  // ── Render ────────────────────────────────────────────────────
  return (
    <RemotePairingProvider>
    <div style={{ width: '100vw', height: '100vh', display: 'flex', flexDirection: 'column', overflow: 'hidden', background: 'transparent' }}>
      <TitleBar
        onStartNew={handleStartNew}
        onOpenProject={requestOpenProject}
        isIntro={isIntro}
        navigationOpen={isNavigationOpen}
        onToggleNavigation={toggleNavigation}
        onHoverNavigationEnter={handleHoverNavigationEnter}
        onHoverNavigationLeave={handleHoverNavigationLeave}
      />
      <input ref={projectInputRef} type="file" accept=".genie3d" style={{ display: 'none' }}
        onChange={event => { const file = event.target.files?.[0]; event.target.value = ''; if (file) void openProjectFile(file); }} />
      {isOpeningProject && <div role="status" style={{ position: 'fixed', inset: 0, zIndex: 9000,
        background: '#080b12dd', display: 'grid', placeItems: 'center', color: 'white' }}>Opening project…</div>}
      <DevToolsModal />
      <SetupWizard />
      <SaveExportHub />
      <CloseGuardModal />
      {batchOpen && <BatchWorkspace initialGroupId={batchGroupId} onClose={closeBatch} onGroupChange={setBatchGroupId} onNotify={notifyBatch} />}

      {/* Workspace Region: Clipping boundary between static TitleBar and static StatusBar */}
      <WorkspaceRevealShell open={isNavigationOpen} onOpenChange={setNavigationOpen}>
        <NavigationUnderlay onStartNew={handleStartNew} />

        <WorkspaceSurface>
          <AnimatePresence mode="wait">
          {state.view === 'drop' && (
            <motion.div
              key="drop"
              style={{ position: 'absolute', inset: 0 }}
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <DropZone
                onImageDropped={handleImageDropped}
                onMultipleImages={handleMultipleImages}
                onPromptSubmit={handlePromptSubmit}
                isGeneratingConcept={state.isGeneratingConcept}
                isIntro={isIntro}
                selectedModelId={state.selectedModelId}
                initialStagedFiles={state.multiFiles}
                batchSelected={batchSelected}
                onOpenBatch={openBatch}
                onClearBatch={clearBatchSelection}
                onStagedFilesChange={files => setState(prev => {
                  if (prev.view !== 'drop') return prev;
                  if (prev.multiFiles === files) return prev;
                  return { ...prev, multiFiles: files.length > 0 ? files : undefined };
                })}
              />
            </motion.div>
          )}

          {state.view === 'multi' && (
            <motion.div key="multi" style={{ position: 'absolute', inset: 0 }} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
              <MultiImageInput
                initialFiles={(state.multiFiles && state.multiFiles.length > 0 ? state.multiFiles : useProjectStore.getState().multiFiles) || []}
                preparedSelection={state.reconstructionSelection}
                onBack={handleBack}
                onGenerate={handleReconstruct}
                busy={Boolean(state.isSubmittingMulti)}
                error={state.error}
                modelId={state.selectedModelId}
              />
            </motion.div>
          )}

          {state.view === 'reference' && (
            <motion.div key="reference" style={{ position: 'absolute', inset: 0 }}
              initial={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: .25 }}>
              <ReferenceGenerationVisualizer model={state.selectedModelId} />
            </motion.div>
          )}

          {state.view === 'segment' && (
            <motion.div
              key="segment"
              style={{ position: 'absolute', inset: 0 }}
              initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }}
              transition={{ duration: 0.35, ease: 'easeOut' }}
            >
              <SegmentView
                prompt={state.prompt}
                modelId={state.selectedModelId}
                isGeneratingConcept={state.isGeneratingConcept}
                onConfirm={handleSegmentConfirm}
                onBack={handleBack}
                onForward={() => setState(prev => ({ ...prev, view: 'viewport' }))}
              />
            </motion.div>
          )}

          {state.view === 'generating' && (
            <motion.div
              key="generating"
              style={{ position: 'absolute', inset: 0 }}
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            >
              <div style={{
                position: 'absolute',
                inset: 0,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                background: '#050508',
                overflow: 'hidden',
              }}>
                {(state.cutoutUrl || state.imageUrl) ? (
                  /* Animated 3D print build preview is restored for both single and multi-photo reconstruction.
                     WebView2 memory is bounded at the SSE text ingestion layer, preserving visual fidelity. */
                  <PrintBuildPreview
                    imageUrl={state.cutoutUrl || state.imageUrl!}
                    progress={generationProgress}
                    prompt={state.prompt}
                  />
                ) : (
                  <div style={{
                    display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                    height: '100%', gap: 16, textAlign: 'center', padding: 24,
                  }}>
                    <div style={{
                      width: 56, height: 56, borderRadius: 18,
                      background: 'linear-gradient(135deg, rgba(59,130,246,0.2) 0%, rgba(139,92,246,0.2) 100%)',
                      border: '1px solid rgba(96,165,250,0.3)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      boxShadow: '0 8px 32px rgba(59,130,246,0.25)',
                    }}>
                      <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <polygon points="12 2 2 7 12 12 22 7 12 2" />
                        <polyline points="2 17 12 22 22 17" />
                        <polyline points="2 12 12 17 22 12" />
                      </svg>
                    </div>
                    <h3 style={{ fontSize: 18, fontWeight: 700, color: 'var(--text-primary)', margin: 0 }}>
                      Synthesizing 3D Object
                    </h3>
                    {state.prompt && (
                      <p style={{
                        fontSize: 13, color: 'var(--text-secondary)', maxWidth: 540,
                        background: 'rgba(255,255,255,0.03)', padding: '10px 18px', borderRadius: 10,
                        border: '1px solid var(--border)', lineHeight: 1.5,
                      }}>
                        "{state.prompt}"
                      </p>
                    )}
                  </div>
                )}
              </div>

              {/* Progress overlay slides up */}
              <AnimatePresence>
                {state.jobId && (
                  <ProgressOverlay
                    jobId={state.jobId}
                    onComplete={url => handleGenerationComplete(url, state.jobId)}
                    onError={message => handleGenerationError(message, state.jobId)}
                    onProgressChange={setGenerationProgress}
                  />
                )}
              </AnimatePresence>
            </motion.div>
          )}

          {state.view === 'viewport' && state.glbUrl && (
            <motion.div
              key="viewport"
              style={{ position: 'absolute', inset: 0 }}
              initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
              transition={{ duration: 0.4, ease: 'easeOut' }}
            >
              <Viewport3D
                glbUrl={state.glbUrl}
                jobId={state.jobId || ''}
                isGenerating={state.isRegenerating}
                onRegenerate={handleMeshRegenerate}
                hasTexture={state.generateTexture ?? false}
                originalFileName={state.imageFile?.name || (state.prompt ? 'prompt_generation' : undefined)}
                onStartNew={handleStartNew}
                onBack={handleViewportBack}
              />
              {legacyGeneration && <FusionInspector disabled={state.isRegenerating} attemptIdentity={state.fusionAttemptId}
                onFuse={async (identity, sourceId, texture, action = 'assemble') => {
                if (isGeneratingRef.current) throw new Error('Another generation is running.');
                isGeneratingRef.current = true;
                const epoch = ++meshEpochRef.current;
                try {
                  const form = new FormData();
                  form.append('preferred_source_id', sourceId);
                  form.append('generate_texture', String(texture));
                  form.append('action', action);
                  const response = await fetch(`${API}/reconstruction/${encodeURIComponent(identity)}/fuse`, { method: 'POST', body: form });
                  const result = await response.json();
                  if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Fusion could not start.');
                  if (epoch !== meshEpochRef.current) {
                    void fetch(`${API}/jobs/${result.job_id}/cancel`, { method: 'POST' });
                    return;
                  }
                  meshRequestRef.current = { generation: { model_id: 'da3-base', input_count: result.input_count,
                    reconstruction_id: result.reconstruction_id, pipeline: result.pipeline, preferred_source_id: sourceId,
                    cached_fusion_only: true, cached_fusion_action: action,
                    generate_texture: result.generate_texture } };
                  activeMeshJobRef.current = result.job_id;
                  setGenerationProgress(0);
                  setState(previous => ({ ...previous, jobId: result.job_id, isRegenerating: true,
                    generateTexture: result.generate_texture, error: undefined }));
                } catch (cause) { if (epoch === meshEpochRef.current) isGeneratingRef.current = false; throw cause; }
              }} onRefine={(selection, photos) => setState(previous => ({ ...previous,
                view: 'multi', selectedModelId: 'da3-base', multiFiles: photos, reconstructionSelection: selection,
                error: undefined }))} />}
              {state.isRegenerating && state.jobId && <ProgressOverlay jobId={state.jobId}
                onComplete={url => handleGenerationComplete(url, state.jobId)} onError={message => handleGenerationError(message, state.jobId)}
                onProgressChange={setGenerationProgress} />}
            </motion.div>
          )}
        </AnimatePresence>

        {state.view === 'drop' && <button type="button" className="batch-entry-button" onClick={openBatch}>Batch processing</button>}
        {/* Error toast */}
        <AnimatePresence>
          {state.error && (
            <motion.div
              initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 30 }}
              onClick={() => setState(prev => ({ ...prev, error: undefined }))}
              style={{
                position: 'fixed', bottom: 32, left: '50%', transform: 'translateX(-50%)',
                background: 'rgba(239,68,68,0.15)',
                border: '1px solid rgba(239,68,68,0.4)',
                borderRadius: 12, padding: '12px 20px',
                color: '#FCA5A5', fontSize: 13, maxWidth: 480,
                backdropFilter: 'blur(16px)', zIndex: 400, cursor: 'pointer',
              }}
            >
              ⚠ {state.error} <span style={{ marginLeft: 12, opacity: 0.6 }}>(click to dismiss)</span>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Global Toast Notification */}
        <AnimatePresence>
          {toast && (
            <motion.div
              initial={{ opacity: 0, y: -20, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -15, scale: 0.95 }}
              transition={{ duration: 0.25 }}
              style={{
                position: 'fixed',
                top: 42,
                right: 20,
                zIndex: 14000,
                display: 'flex',
                alignItems: 'flex-start',
                gap: 12,
                padding: '12px 18px',
                maxWidth: 420,
                borderRadius: 12,
                background: 'rgba(10, 15, 30, 0.94)',
                backdropFilter: 'blur(16px)',
                WebkitBackdropFilter: 'blur(16px)',
                border: `1px solid ${
                  toast.type === 'error'
                    ? 'rgba(239, 68, 68, 0.45)'
                    : toast.type === 'warning'
                    ? 'rgba(245, 158, 11, 0.45)'
                    : toast.type === 'success'
                    ? 'rgba(52, 211, 153, 0.45)'
                    : 'rgba(56, 189, 248, 0.45)'
                }`,
                boxShadow: '0 12px 36px rgba(0, 0, 0, 0.6), 0 0 20px rgba(0, 0, 0, 0.4)',
                color: '#F8FAFC',
              }}
            >
              <div style={{
                fontSize: 18,
                lineHeight: 1,
                marginTop: 1,
                color:
                  toast.type === 'error'
                    ? '#EF4444'
                    : toast.type === 'warning'
                    ? '#F59E0B'
                    : toast.type === 'success'
                    ? '#34D399'
                    : '#38BDF8',
              }}>
                {toast.type === 'error' ? '✕' : toast.type === 'warning' ? '⚠️' : toast.type === 'success' ? '✓' : 'ℹ️'}
              </div>
              <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 3 }}>
                <div style={{ fontSize: 13, fontWeight: 700, letterSpacing: '0.2px' }}>
                  {toast.title}
                </div>
                <div style={{ fontSize: 12, color: '#94A3B8', lineHeight: 1.4 }}>
                  {toast.message}
                </div>
              </div>
              <button
                onClick={() => setToast(null)}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#64748B',
                  cursor: 'pointer',
                  fontSize: 14,
                  padding: '0 4px',
                  lineHeight: 1,
                }}
                onMouseEnter={(e) => (e.currentTarget.style.color = '#F8FAFC')}
                onMouseLeave={(e) => (e.currentTarget.style.color = '#64748B')}
              >
                ✕
              </button>
            </motion.div>
          )}
        </AnimatePresence>
        </WorkspaceSurface>

        {/* On-Hover Sneak Peek Overlay Popup */}
        <NavigationHoverPreview
          isOpen={isHoverPreviewOpen && !isNavigationOpen}
          onMouseEnter={handlePopupMouseEnter}
          onMouseLeave={handlePopupMouseLeave}
          onStartNew={handleStartNew}
        />
      </WorkspaceRevealShell>

      {/* VS Code style bottom status bar with Live Hardware HUD */}
      <StatusBar
        isIntro={isIntro}
        onStatusChange={handleApiStatusChange}
        contextStatus={
          state.isGeneratingConcept
            ? 'Generating reference'
            : state.isRegenerating
            ? 'Regenerating draft'
            : (state.view === 'generating' || isGeneratingRef.current || activeMeshJobRef.current)
            ? 'Generating 3D'
            : undefined
        }
      />
    </div>
    </RemotePairingProvider>
  );
}
