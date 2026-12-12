import React from 'react';
import { createPortal } from 'react-dom';
import { FloatingGuidanceCard } from './FloatingGuidanceCard';
import { FEATURE_TIP_CARDS, FIRST_RUN_TOUR_CARDS } from './guidanceCatalog';
import { useGuidanceStore } from './useGuidanceStore';
import type { GuidanceCardSpec, GuidanceSurface } from './types';

interface GuidanceHostProps {
  activeSurface: GuidanceSurface;
  sidebarOpen?: boolean;
  hoverPreviewOpen?: boolean;
  onOpenTutorialModel?: () => void;
  onExitTutorialModel?: () => void;
}

export const GuidanceHost: React.FC<GuidanceHostProps> = ({
  activeSurface,
  sidebarOpen = false,
  hoverPreviewOpen = false,
  onOpenTutorialModel,
  onExitTutorialModel,
}) => {
  const {
    hasCompletedFirstRun,
    guidedUseEnabled,
    motionLoopsEnabled,
    tourStepIndex,
    tutorialDemoActive,
    dismissedForeverIds,
    sessionHiddenIds,
    activeBanner,
    activeSeriousNotice,
    preferencesOpen,
    showcaseOpen,
    setGuidedUseEnabled,
    setMotionLoopsEnabled,
    skipTutorial,
    advanceTour,
    dismissCard,
    resetDismissedTips,
    closeBanner,
    confirmSeriousNotice,
    cancelSeriousNotice,
    setPreferencesOpen,
    setShowcaseOpen,
    exitInteractiveTutorial,
  } = useGuidanceStore();

  const isVisible = (id: string) =>
    !dismissedForeverIds.includes(id) && !sessionHiddenIds.includes(id);

  const tutorialRefPill =
    tutorialDemoActive && activeSurface === 'viewport' && typeof document !== 'undefined'
      ? createPortal(
          <div className="tutorial-reference-pill" data-testid="tutorial-reference-pill">
            <img
              src="/tutorial/tutorial-reference.svg"
              alt="Tutorial reference figurine"
              className="tutorial-reference-thumb"
            />
            <div className="tutorial-reference-meta">
              <span className="tutorial-reference-label">Tutorial Reference</span>
              <span className="tutorial-reference-sub">Sample 3D Figurine</span>
            </div>
            {onExitTutorialModel && (
              <button
                type="button"
                className="tutorial-reference-exit"
                onClick={() => {
                  exitInteractiveTutorial();
                  onExitTutorialModel();
                }}
              >
                Exit demo
              </button>
            )}
          </div>,
          document.body
        )
      : null;

  // 1. Highest priority: serious timed notice (with monochrome circular timer)
  if (activeSeriousNotice) {
    return (
      <>
        {tutorialRefPill}
        <FloatingGuidanceCard
          spec={activeSeriousNotice}
          motionLoopsEnabled={motionLoopsEnabled}
          sidebarOpen={sidebarOpen}
          onPrimary={() => confirmSeriousNotice()}
          onSecondary={() => cancelSeriousNotice()}
        />
      </>
    );
  }

  // 2. Guided Use Preferences card (Inspiration #3 toggle-row layout)
  if (preferencesOpen) {
    const prefsSpec: GuidanceCardSpec = {
      id: 'guided-use-preferences',
      surface: 'global',
      variant: 'graphic',
      size: 'normal',
      ratio: 'compact',
      tone: 'ocean',
      dismissMode: 'skippable',
      placement: { kind: 'banner', position: 'center', backdrop: true },
      graphicId: 'connected_check',
      title: 'Guided Use & Tips',
      body: 'Tune how Genie3D shows floating tutorials, looping preview clips, and feature tips.',
      primaryLabel: 'Done',
      secondaryLabel: 'Reset hidden tips',
      toggles: [
        {
          id: 'guided-use-toggle',
          label: 'Guided Use tutorials',
          description: 'Show helpful cards near new tools and features',
          checked: guidedUseEnabled,
          onChange: (next) => setGuidedUseEnabled(next),
        },
        {
          id: 'motion-loops-toggle',
          label: 'Looping preview clips',
          description: 'Play subtle looping animations on video-slot cards',
          checked: motionLoopsEnabled,
          onChange: (next) => setMotionLoopsEnabled(next),
        },
      ],
    };
    return (
      <>
        {tutorialRefPill}
        <FloatingGuidanceCard
          spec={prefsSpec}
          motionLoopsEnabled={motionLoopsEnabled}
          sidebarOpen={sidebarOpen}
          onPrimary={() => setPreferencesOpen(false)}
          onSecondary={() => resetDismissedTips()}
          onDismiss={() => setPreferencesOpen(false)}
        />
      </>
    );
  }

  // 3. Guidance Card Gallery (Help -> Guidance Card Gallery)
  if (showcaseOpen) {
    const gallerySpecs: GuidanceCardSpec[] = [
      { ...FIRST_RUN_TOUR_CARDS[0], id: 'gallery-normal', size: 'normal', ratio: 'standard' },
      { ...FEATURE_TIP_CARDS[2], id: 'gallery-video', size: 'mini', ratio: 'compact' },
      {
        id: 'gallery-serious',
        surface: 'global',
        variant: 'graphic',
        size: 'large',
        ratio: 'wide',
        tone: 'obsidian',
        dismissMode: 'timed_serious',
        timerSeconds: 3,
        placement: { kind: 'banner', position: 'center' },
        graphicId: 'serious_shield',
        eyebrow: 'Large · Wide · Timed Serious',
        title: 'Critical confirmation timer',
        body: 'Tiny monochrome circular timer ensures important notices are read before confirming.',
        primaryLabel: 'Understood',
      },
    ];
    return (
      <div
        className="guidance-backdrop"
        style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 24, overflowY: 'auto' }}
        onClick={() => setShowcaseOpen(false)}
      >
        <div
          style={{ display: 'flex', flexWrap: 'wrap', gap: 18, justifyContent: 'center', maxWidth: 1120 }}
          onClick={(e) => e.stopPropagation()}
        >
          {gallerySpecs.map((item) => (
            <FloatingGuidanceCard
              key={item.id}
              spec={item}
              inline
              motionLoopsEnabled={motionLoopsEnabled}
              onPrimary={() => setShowcaseOpen(false)}
              onDismiss={() => setShowcaseOpen(false)}
            />
          ))}
        </div>
      </div>
    );
  }

  // Suppress non-modal guidance while the user hovers to peek at the Project Hub sidebar
  if (hoverPreviewOpen) {
    return tutorialRefPill;
  }

  // 4. Explicit centered banner announcement
  if (activeBanner && (activeBanner.surface === 'global' || activeBanner.surface === activeSurface)) {
    return (
      <>
        {tutorialRefPill}
        <FloatingGuidanceCard
          spec={activeBanner}
          motionLoopsEnabled={motionLoopsEnabled}
          sidebarOpen={sidebarOpen}
          onPrimary={(forever) => {
            dismissCard(activeBanner.id, forever);
            closeBanner();
          }}
          onDismiss={(forever) => {
            dismissCard(activeBanner.id, forever);
            closeBanner();
          }}
        />
      </>
    );
  }

  // 5. First-run / Interactive Guided Tour (drop Steps 1-4 -> viewport Steps 5-8)
  if (guidedUseEnabled && !hasCompletedFirstRun) {
    const activeTourCard = FIRST_RUN_TOUR_CARDS[tourStepIndex];
    if (activeTourCard && activeTourCard.surface === activeSurface) {
      return (
        <>
          {tutorialRefPill}
          <FloatingGuidanceCard
            spec={activeTourCard}
            motionLoopsEnabled={motionLoopsEnabled}
            sidebarOpen={sidebarOpen}
            onPrimary={() => {
              const nextCard = FIRST_RUN_TOUR_CARDS[tourStepIndex + 1];
              if (activeTourCard.surface === 'drop' && nextCard?.surface === 'viewport') {
                onOpenTutorialModel?.();
              }
              advanceTour(FIRST_RUN_TOUR_CARDS.length);
            }}
            onSecondary={() => skipTutorial()}
            onDismiss={() => skipTutorial()}
          />
        </>
      );
    }
  }

  // 6. Contextual feature tips (at most one per surface; sidebar tips only show when sidebar is open)
  if (guidedUseEnabled && hasCompletedFirstRun) {
    const nextTip = FEATURE_TIP_CARDS.find(
      (card) =>
        card.surface === activeSurface &&
        isVisible(card.id) &&
        (card.requiresSidebarOpen ? sidebarOpen : !sidebarOpen || card.surface !== 'drop')
    );
    if (nextTip) {
      return (
        <>
          {tutorialRefPill}
          <FloatingGuidanceCard
            spec={nextTip}
            motionLoopsEnabled={motionLoopsEnabled}
            sidebarOpen={sidebarOpen}
            onPrimary={(forever) => dismissCard(nextTip.id, forever)}
            onDismiss={(forever) => dismissCard(nextTip.id, forever)}
          />
        </>
      );
    }
  }

  return tutorialRefPill;
};
