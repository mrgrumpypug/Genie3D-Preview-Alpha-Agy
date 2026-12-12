import { create } from 'zustand';
import type { GuidanceCardSpec } from './types';

const STORAGE_KEY = 'genie3d:guidance_v1';

interface PersistedGuidanceState {
  hasCompletedFirstRun: boolean;
  guidedUseEnabled: boolean;
  motionLoopsEnabled: boolean;
  dismissedForeverIds: string[];
}

const DEFAULT_PERSISTED: PersistedGuidanceState = {
  hasCompletedFirstRun: false,
  guidedUseEnabled: true,
  motionLoopsEnabled: true,
  dismissedForeverIds: [],
};

function readPersisted(): PersistedGuidanceState {
  if (typeof localStorage === 'undefined') return { ...DEFAULT_PERSISTED };
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { ...DEFAULT_PERSISTED };
    const parsed = JSON.parse(raw) as Partial<PersistedGuidanceState>;
    return {
      hasCompletedFirstRun: Boolean(parsed.hasCompletedFirstRun),
      guidedUseEnabled: parsed.guidedUseEnabled !== undefined ? Boolean(parsed.guidedUseEnabled) : true,
      motionLoopsEnabled: parsed.motionLoopsEnabled !== undefined ? Boolean(parsed.motionLoopsEnabled) : true,
      dismissedForeverIds: Array.isArray(parsed.dismissedForeverIds)
        ? parsed.dismissedForeverIds.filter((x): x is string => typeof x === 'string')
        : [],
    };
  } catch {
    return { ...DEFAULT_PERSISTED };
  }
}

function writePersisted(state: PersistedGuidanceState): void {
  if (typeof localStorage === 'undefined') return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage quota / private mode failures
  }
}

export interface SeriousNoticeEntry extends GuidanceCardSpec {
  onConfirm?: () => void;
  onCancel?: () => void;
}

export interface GuidanceState extends PersistedGuidanceState {
  tourStepIndex: number;
  tutorialDemoActive: boolean;
  sessionHiddenIds: string[];
  activeBanner: GuidanceCardSpec | null;
  activeSeriousNotice: SeriousNoticeEntry | null;
  preferencesOpen: boolean;
  showcaseOpen: boolean;

  setGuidedUseEnabled: (enabled: boolean) => void;
  setMotionLoopsEnabled: (enabled: boolean) => void;
  skipTutorial: () => void;
  advanceTour: (totalSteps: number) => void;
  prevTour: () => void;
  completeTour: () => void;
  restartGuidedTour: () => void;
  startInteractiveTutorial: (startStep?: number) => void;
  exitInteractiveTutorial: () => void;
  dismissCard: (id: string, forever?: boolean) => void;
  resetDismissedTips: () => void;
  showBanner: (banner: GuidanceCardSpec) => void;
  closeBanner: () => void;
  showSeriousNotice: (notice: SeriousNoticeEntry) => void;
  confirmSeriousNotice: () => void;
  cancelSeriousNotice: () => void;
  setPreferencesOpen: (open: boolean) => void;
  setShowcaseOpen: (open: boolean) => void;
  isCardVisible: (id: string) => boolean;
}

const initialPersisted = readPersisted();

export const useGuidanceStore = create<GuidanceState>((set, get) => ({
  ...initialPersisted,
  tourStepIndex: 0,
  tutorialDemoActive: false,
  sessionHiddenIds: [],
  activeBanner: null,
  activeSeriousNotice: null,
  preferencesOpen: false,
  showcaseOpen: false,

  setGuidedUseEnabled: (enabled) =>
    set((state) => {
      const next: PersistedGuidanceState = {
        hasCompletedFirstRun: state.hasCompletedFirstRun,
        guidedUseEnabled: enabled,
        motionLoopsEnabled: state.motionLoopsEnabled,
        dismissedForeverIds: state.dismissedForeverIds,
      };
      writePersisted(next);
      return {
        guidedUseEnabled: enabled,
        sessionHiddenIds: enabled ? [] : state.sessionHiddenIds,
      };
    }),

  setMotionLoopsEnabled: (enabled) =>
    set((state) => {
      const next: PersistedGuidanceState = {
        hasCompletedFirstRun: state.hasCompletedFirstRun,
        guidedUseEnabled: state.guidedUseEnabled,
        motionLoopsEnabled: enabled,
        dismissedForeverIds: state.dismissedForeverIds,
      };
      writePersisted(next);
      return { motionLoopsEnabled: enabled };
    }),

  skipTutorial: () =>
    set((state) => {
      const next: PersistedGuidanceState = {
        hasCompletedFirstRun: true,
        guidedUseEnabled: state.guidedUseEnabled,
        motionLoopsEnabled: state.motionLoopsEnabled,
        dismissedForeverIds: state.dismissedForeverIds,
      };
      writePersisted(next);
      return {
        hasCompletedFirstRun: true,
        tourStepIndex: 0,
        tutorialDemoActive: false,
      };
    }),

  advanceTour: (totalSteps) =>
    set((state) => {
      const nextIndex = state.tourStepIndex + 1;
      if (nextIndex >= totalSteps) {
        const next: PersistedGuidanceState = {
          hasCompletedFirstRun: true,
          guidedUseEnabled: state.guidedUseEnabled,
          motionLoopsEnabled: state.motionLoopsEnabled,
          dismissedForeverIds: state.dismissedForeverIds,
        };
        writePersisted(next);
        return { hasCompletedFirstRun: true, tourStepIndex: 0 };
      }
      return { tourStepIndex: nextIndex };
    }),

  prevTour: () =>
    set((state) => ({
      tourStepIndex: Math.max(0, state.tourStepIndex - 1),
    })),

  completeTour: () =>
    set((state) => {
      const next: PersistedGuidanceState = {
        hasCompletedFirstRun: true,
        guidedUseEnabled: state.guidedUseEnabled,
        motionLoopsEnabled: state.motionLoopsEnabled,
        dismissedForeverIds: state.dismissedForeverIds,
      };
      writePersisted(next);
      return { hasCompletedFirstRun: true, tourStepIndex: 0 };
    }),

  restartGuidedTour: () =>
    set((state) => {
      const next: PersistedGuidanceState = {
        hasCompletedFirstRun: false,
        guidedUseEnabled: true,
        motionLoopsEnabled: state.motionLoopsEnabled,
        dismissedForeverIds: state.dismissedForeverIds,
      };
      writePersisted(next);
      return {
        hasCompletedFirstRun: false,
        guidedUseEnabled: true,
        tourStepIndex: 0,
        tutorialDemoActive: false,
        sessionHiddenIds: [],
      };
    }),

  startInteractiveTutorial: (startStep = 4) =>
    set((state) => {
      const next: PersistedGuidanceState = {
        hasCompletedFirstRun: false,
        guidedUseEnabled: true,
        motionLoopsEnabled: state.motionLoopsEnabled,
        dismissedForeverIds: state.dismissedForeverIds,
      };
      writePersisted(next);
      return {
        hasCompletedFirstRun: false,
        guidedUseEnabled: true,
        tourStepIndex: startStep,
        tutorialDemoActive: true,
        sessionHiddenIds: [],
      };
    }),

  exitInteractiveTutorial: () => set({ tutorialDemoActive: false }),

  dismissCard: (id, forever = false) =>
    set((state) => {
      const sessionHiddenIds = state.sessionHiddenIds.includes(id)
        ? state.sessionHiddenIds
        : [...state.sessionHiddenIds, id];
      const dismissedForeverIds =
        forever && !state.dismissedForeverIds.includes(id)
          ? [...state.dismissedForeverIds, id]
          : state.dismissedForeverIds;

      if (forever) {
        writePersisted({
          hasCompletedFirstRun: state.hasCompletedFirstRun,
          guidedUseEnabled: state.guidedUseEnabled,
          motionLoopsEnabled: state.motionLoopsEnabled,
          dismissedForeverIds,
        });
      }

      return {
        sessionHiddenIds,
        dismissedForeverIds,
        activeBanner: state.activeBanner?.id === id ? null : state.activeBanner,
      };
    }),

  resetDismissedTips: () =>
    set((state) => {
      writePersisted({
        hasCompletedFirstRun: state.hasCompletedFirstRun,
        guidedUseEnabled: true,
        motionLoopsEnabled: state.motionLoopsEnabled,
        dismissedForeverIds: [],
      });
      return {
        guidedUseEnabled: true,
        dismissedForeverIds: [],
        sessionHiddenIds: [],
      };
    }),

  showBanner: (banner) => set({ activeBanner: banner }),
  closeBanner: () => set({ activeBanner: null }),

  showSeriousNotice: (notice) => set({ activeSeriousNotice: notice }),
  confirmSeriousNotice: () => {
    const current = get().activeSeriousNotice;
    set({ activeSeriousNotice: null });
    current?.onConfirm?.();
  },
  cancelSeriousNotice: () => {
    const current = get().activeSeriousNotice;
    set({ activeSeriousNotice: null });
    current?.onCancel?.();
  },

  setPreferencesOpen: (open) => set({ preferencesOpen: open }),
  setShowcaseOpen: (open) => set({ showcaseOpen: open }),

  isCardVisible: (id) => {
    const state = get();
    return !state.dismissedForeverIds.includes(id) && !state.sessionHiddenIds.includes(id);
  },
}));
