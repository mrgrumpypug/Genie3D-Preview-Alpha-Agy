import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import type { GuidanceAnchorSide, GuidanceCardSpec } from './types';
import { GuidanceGraphic, MonochromeCountdownRing } from './GuidanceGraphics';
import './guidanceCards.css';

interface FloatingGuidanceCardProps {
  spec: GuidanceCardSpec;
  motionLoopsEnabled?: boolean;
  sidebarOpen?: boolean;
  onPrimary: (dontShowAgain: boolean) => void;
  onSecondary?: () => void;
  onDismiss?: (dontShowAgain: boolean) => void;
  /** Render inline inside a showcase gallery instead of a fixed portal. */
  inline?: boolean;
}

interface Coords {
  top: number;
  left: number;
}

interface WorkspaceBounds {
  topBound: number;
  bottomBound: number;
  leftBound: number;
  rightBound: number;
}

function getWorkspaceBounds(sidebarOpen: boolean): WorkspaceBounds {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const titleEl = document.querySelector<HTMLElement>('.titlebar-container');
  const statusEl = document.querySelector<HTMLElement>('[data-guide-anchor="status-bar"]');
  const sidebarEl = sidebarOpen
    ? document.querySelector<HTMLElement>('[data-guide-anchor="project-hub-panel"]')
    : null;

  const titleBottom = titleEl ? titleEl.getBoundingClientRect().bottom : 38;
  const statusTop = statusEl ? statusEl.getBoundingClientRect().top : vh - 26;
  const sidebarRight = sidebarEl ? Math.max(0, sidebarEl.getBoundingClientRect().right) : 0;

  return {
    topBound: Math.max(12, Math.round(titleBottom) + 12),
    bottomBound: Math.min(vh - 12, Math.round(statusTop) - 12),
    leftBound: Math.max(12, Math.round(sidebarRight) + 16),
    rightBound: vw - 12,
  };
}

function computeAnchoredPosition(
  anchorRect: DOMRect,
  cardWidth: number,
  cardHeight: number,
  preferredSide: GuidanceAnchorSide,
  align: 'start' | 'center' | 'end',
  offset: number,
  bounds: WorkspaceBounds
): Coords {
  const fits = (side: GuidanceAnchorSide) => {
    if (side === 'right') return anchorRect.right + offset + cardWidth <= bounds.rightBound;
    if (side === 'left') return anchorRect.left - offset - cardWidth >= bounds.leftBound;
    if (side === 'bottom') return anchorRect.bottom + offset + cardHeight <= bounds.bottomBound;
    return anchorRect.top - offset - cardHeight >= bounds.topBound;
  };

  let side = preferredSide;
  if (!fits(side)) {
    const order: GuidanceAnchorSide[] =
      preferredSide === 'right'
        ? ['right', 'left', 'bottom', 'top']
        : preferredSide === 'left'
        ? ['left', 'right', 'bottom', 'top']
        : preferredSide === 'bottom'
        ? ['bottom', 'top', 'right', 'left']
        : ['top', 'bottom', 'right', 'left'];
    side = order.find(fits) ?? preferredSide;
  }

  let top = 0;
  let left = 0;

  if (side === 'right' || side === 'left') {
    left = side === 'right' ? anchorRect.right + offset : anchorRect.left - offset - cardWidth;
    if (align === 'start') top = anchorRect.top;
    else if (align === 'end') top = anchorRect.bottom - cardHeight;
    else top = anchorRect.top + anchorRect.height / 2 - cardHeight / 2;
  } else {
    top = side === 'bottom' ? anchorRect.bottom + offset : anchorRect.top - offset - cardHeight;
    if (align === 'start') left = anchorRect.left;
    else if (align === 'end') left = anchorRect.right - cardWidth;
    else left = anchorRect.left + anchorRect.width / 2 - cardWidth / 2;
  }

  return {
    left: Math.max(bounds.leftBound, Math.min(bounds.rightBound - cardWidth, Math.round(left))),
    top: Math.max(bounds.topBound, Math.min(bounds.bottomBound - cardHeight, Math.round(top))),
  };
}

export const FloatingGuidanceCard: React.FC<FloatingGuidanceCardProps> = ({
  spec,
  motionLoopsEnabled = true,
  sidebarOpen = false,
  onPrimary,
  onSecondary,
  onDismiss,
  inline = false,
}) => {
  const cardRef = useRef<HTMLDivElement>(null);
  const [dontShowAgain, setDontShowAgain] = useState(false);
  const [videoFailed, setVideoFailed] = useState(false);
  const [coords, setCoords] = useState<Coords | null>(null);
  const [bannerCompact, setBannerCompact] = useState(false);
  const [anchorFound, setAnchorFound] = useState(spec.placement.kind === 'banner' || inline);

  const totalTimer = spec.dismissMode === 'timed_serious' ? Math.max(1, spec.timerSeconds ?? 4) : 0;
  const [remainingSeconds, setRemainingSeconds] = useState(totalTimer);

  useEffect(() => {
    setDontShowAgain(false);
    setVideoFailed(false);
    setBannerCompact(false);
    setRemainingSeconds(totalTimer);
  }, [spec.id, totalTimer]);

  useEffect(() => {
    if (totalTimer <= 0) return;
    const started = performance.now();
    const interval = window.setInterval(() => {
      const elapsed = (performance.now() - started) / 1000;
      const next = Math.max(0, totalTimer - elapsed);
      setRemainingSeconds(next);
      if (next <= 0) {
        window.clearInterval(interval);
      }
    }, 80);
    return () => window.clearInterval(interval);
  }, [spec.id, totalTimer]);

  useLayoutEffect(() => {
    if (inline) {
      setAnchorFound(true);
      setCoords(null);
      setBannerCompact(false);
      return;
    }

    let rafId = 0;

    const update = () => {
      const card = cardRef.current;
      if (!card) return;
      const bounds = getWorkspaceBounds(sidebarOpen);

      if (spec.placement.kind === 'anchored') {
        const { anchorId, preferredSide = 'bottom', align = 'center', offset = 12 } = spec.placement;
        const el = document.querySelector<HTMLElement>(`[data-guide-anchor="${anchorId}"]`);
        if (!el) {
          setAnchorFound(false);
          return;
        }
        const anchorRect = el.getBoundingClientRect();
        if (anchorRect.width === 0 && anchorRect.height === 0) {
          setAnchorFound(false);
          return;
        }
        const cardRect = card.getBoundingClientRect();
        const next = computeAnchoredPosition(
          anchorRect,
          cardRect.width || 300,
          cardRect.height || 260,
          preferredSide,
          align,
          offset,
          bounds
        );
        setBannerCompact(false);
        setAnchorFound(true);
        setCoords(next);
        return;
      }

      // Banner placement: keep centered in open workspace whitespace (never clip Omnibox/Phone/StatusBar)
      const pos = spec.placement.position;
      if (pos === 'center') {
        setBannerCompact(false);
        setAnchorFound(true);
        setCoords(null);
        return;
      }

      const omniboxEl = document.querySelector<HTMLElement>('[data-guide-anchor="omnibox"]');
      const phoneEl = document.querySelector<HTMLElement>('[data-guide-anchor="phone-pairing"]');
      const wordmarkEl = document.querySelector<HTMLElement>('[data-guide-anchor="wordmark"]');

      const lowestObstacleBottom = Math.max(
        omniboxEl ? omniboxEl.getBoundingClientRect().bottom : 0,
        phoneEl ? phoneEl.getBoundingClientRect().bottom : 0
      );
      const highestObstacleTop = wordmarkEl
        ? wordmarkEl.getBoundingClientRect().top
        : omniboxEl
        ? omniboxEl.getBoundingClientRect().top
        : bounds.bottomBound;

      const availableBottomH =
        lowestObstacleBottom > 0 ? bounds.bottomBound - (lowestObstacleBottom + 14) : bounds.bottomBound - bounds.topBound;
      const availableTopH =
        highestObstacleTop < bounds.bottomBound ? highestObstacleTop - 14 - bounds.topBound : bounds.bottomBound - bounds.topBound;

      const useTopInstead = pos === 'bottom' && availableBottomH < 106 && availableTopH >= availableBottomH;
      const effectiveBandH = useTopInstead ? availableTopH : pos === 'bottom' ? availableBottomH : availableTopH;

      const shouldCompact = effectiveBandH < 245 && !spec.toggles?.length;
      if (shouldCompact !== bannerCompact) {
        setBannerCompact(shouldCompact);
        return;
      }

      const cardRect = card.getBoundingClientRect();
      const cardW = cardRect.width || (shouldCompact ? 480 : 324);
      const cardH = cardRect.height || (shouldCompact ? 90 : 220);

      const availW = Math.max(200, bounds.rightBound - bounds.leftBound);
      const left = Math.max(
        bounds.leftBound,
        Math.min(bounds.rightBound - cardW, Math.round(bounds.leftBound + (availW - cardW) / 2))
      );

      let top: number;
      if (useTopInstead || pos === 'top') {
        const bandTop = bounds.topBound;
        const bandBottom = Math.max(bandTop + cardH, highestObstacleTop - 14);
        top = Math.round(bandTop + Math.max(0, (bandBottom - bandTop - cardH) / 2));
      } else {
        const bandTop = lowestObstacleBottom > 0 ? lowestObstacleBottom + 14 : bounds.bottomBound - cardH;
        const bandBottom = bounds.bottomBound;
        top = Math.round(bandTop + Math.max(0, (bandBottom - bandTop - cardH) / 2));
        top = Math.min(bounds.bottomBound - cardH, Math.max(bounds.topBound, top));
      }

      setAnchorFound(true);
      setCoords({ top, left });
    };

    update();
    const scheduleUpdate = () => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(update);
    };

    const observer = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(scheduleUpdate) : null;
    if (spec.placement.kind === 'anchored') {
      const targetEl = document.querySelector<HTMLElement>(`[data-guide-anchor="${spec.placement.anchorId}"]`);
      if (targetEl && observer) observer.observe(targetEl);
    }
    if (cardRef.current && observer) observer.observe(cardRef.current);

    window.addEventListener('resize', scheduleUpdate);
    window.addEventListener('scroll', scheduleUpdate, true);
    return () => {
      cancelAnimationFrame(rafId);
      observer?.disconnect();
      window.removeEventListener('resize', scheduleUpdate);
      window.removeEventListener('scroll', scheduleUpdate, true);
    };
  }, [inline, spec, sidebarOpen, bannerCompact]);

  const isSeriousLocked = spec.dismissMode === 'timed_serious' && remainingSeconds > 0.05;
  const showBackdrop =
    !inline &&
    (spec.dismissMode === 'timed_serious' ||
      (spec.placement.kind === 'banner' && Boolean(spec.placement.backdrop)));

  const placementClass =
    inline
      ? ''
      : spec.placement.kind === 'banner'
      ? `banner-${spec.placement.position}`
      : 'is-anchored';

  const cardStyle: React.CSSProperties | undefined = inline
    ? { position: 'relative', zIndex: 1 }
    : coords
    ? {
        top: coords.top,
        left: coords.left,
        bottom: 'auto',
        transform: 'none',
        visibility: anchorFound ? 'visible' : 'hidden',
      }
    : spec.placement.kind === 'anchored'
    ? { top: 80, left: 80, visibility: anchorFound ? 'visible' : 'hidden' }
    : undefined;

  const canCloseX = spec.dismissMode !== 'timed_serious' && Boolean(onDismiss);
  const showVideo = spec.variant === 'video' && Boolean(spec.videoSrc) && motionLoopsEnabled && !videoFailed;

  const cardNode = (
    <>
      {showBackdrop && <div className="guidance-backdrop" aria-hidden="true" />}
      <div
        ref={cardRef}
        role={spec.dismissMode === 'timed_serious' ? 'alertdialog' : 'dialog'}
        aria-label={spec.title}
        data-testid={`guidance-card-${spec.id}`}
        className={`guidance-card is-${spec.size} ${placementClass} ${bannerCompact ? 'is-banner-compact' : ''}`}
        style={cardStyle}
      >
        <div className={`guidance-hero ratio-${spec.ratio} tone-${spec.tone}`}>
          {showVideo ? (
            <video
              className="guidance-hero-video"
              src={spec.videoSrc}
              autoPlay
              loop
              muted
              playsInline
              onError={() => setVideoFailed(true)}
            />
          ) : spec.imageSrc ? (
            <img
              className="guidance-hero-image"
              src={spec.imageSrc}
              alt={spec.title}
            />
          ) : (
            <GuidanceGraphic
              id={spec.graphicId}
              animated={spec.variant === 'video' && motionLoopsEnabled}
            />
          )}

          {spec.variant === 'video' && (
            <span className="guidance-video-badge">
              {spec.videoSrc && !videoFailed ? 'Loop' : 'Loop · TBD'}
            </span>
          )}

          {canCloseX && (
            <button
              type="button"
              className="guidance-close-btn"
              aria-label="Dismiss message"
              onClick={() => onDismiss?.(dontShowAgain)}
            >
              ×
            </button>
          )}
        </div>

        <div className="guidance-body">
          <div className="guidance-copy-col">
            {(spec.eyebrow || (spec.stepIndex !== undefined && spec.stepTotal)) && (
              <div className="guidance-eyebrow">
                {spec.eyebrow || `Step ${(spec.stepIndex ?? 0) + 1} of ${spec.stepTotal}`}
              </div>
            )}

            <h3 className="guidance-title">{spec.title}</h3>
            <p className="guidance-text">{spec.body}</p>

            {spec.toggles && spec.toggles.length > 0 && (
              <div className="guidance-toggle-list">
                {spec.toggles.map((toggle) => (
                  <div key={toggle.id} className="guidance-toggle-row">
                    <div className="guidance-toggle-copy">
                      <span className="guidance-toggle-label">{toggle.label}</span>
                      {toggle.description && (
                        <span className="guidance-toggle-desc">{toggle.description}</span>
                      )}
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={toggle.checked}
                      aria-label={toggle.label}
                      className={`guidance-switch ${toggle.checked ? 'is-on' : ''}`}
                      onClick={() => toggle.onChange(!toggle.checked)}
                    >
                      <span className="guidance-switch-knob" />
                    </button>
                  </div>
                ))}
              </div>
            )}

            {spec.dismissMode === 'dont_show_again' && (
              <label className="guidance-dont-show">
                <input
                  type="checkbox"
                  checked={dontShowAgain}
                  onChange={(e) => setDontShowAgain(e.target.checked)}
                />
                <span>Don&apos;t show this message again</span>
              </label>
            )}
          </div>

          <div className="guidance-actions">
            {spec.secondaryLabel && onSecondary && (
              <button
                type="button"
                className="guidance-secondary-btn"
                onClick={onSecondary}
              >
                {spec.secondaryLabel}
              </button>
            )}
            <button
              type="button"
              className="guidance-primary-btn"
              disabled={isSeriousLocked}
              onClick={() => onPrimary(dontShowAgain)}
            >
              {spec.dismissMode === 'timed_serious' && (
                <MonochromeCountdownRing
                  remainingSeconds={remainingSeconds}
                  totalSeconds={totalTimer}
                />
              )}
              <span>{spec.primaryLabel}</span>
            </button>
          </div>
        </div>
      </div>
    </>
  );

  if (inline || typeof document === 'undefined') {
    return cardNode;
  }

  return createPortal(cardNode, document.body);
};
