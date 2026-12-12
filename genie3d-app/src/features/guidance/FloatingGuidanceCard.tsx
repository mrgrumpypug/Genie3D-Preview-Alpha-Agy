import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import type { GuidanceAnchorSide, GuidanceCardSpec } from './types';
import { GuidanceGraphic, MonochromeCountdownRing } from './GuidanceGraphics';
import './guidanceCards.css';

interface FloatingGuidanceCardProps {
  spec: GuidanceCardSpec;
  motionLoopsEnabled?: boolean;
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

function computeAnchoredPosition(
  anchorRect: DOMRect,
  cardWidth: number,
  cardHeight: number,
  preferredSide: GuidanceAnchorSide,
  align: 'start' | 'center' | 'end',
  offset: number
): Coords {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const pad = 12;

  const fits = (side: GuidanceAnchorSide) => {
    if (side === 'right') return anchorRect.right + offset + cardWidth <= vw - pad;
    if (side === 'left') return anchorRect.left - offset - cardWidth >= pad;
    if (side === 'bottom') return anchorRect.bottom + offset + cardHeight <= vh - pad;
    return anchorRect.top - offset - cardHeight >= pad;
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
    left: Math.max(pad, Math.min(vw - cardWidth - pad, Math.round(left))),
    top: Math.max(pad, Math.min(vh - cardHeight - pad, Math.round(top))),
  };
}

export const FloatingGuidanceCard: React.FC<FloatingGuidanceCardProps> = ({
  spec,
  motionLoopsEnabled = true,
  onPrimary,
  onSecondary,
  onDismiss,
  inline = false,
}) => {
  const cardRef = useRef<HTMLDivElement>(null);
  const [dontShowAgain, setDontShowAgain] = useState(false);
  const [videoFailed, setVideoFailed] = useState(false);
  const [coords, setCoords] = useState<Coords | null>(null);
  const [anchorFound, setAnchorFound] = useState(spec.placement.kind === 'banner' || inline);

  const totalTimer = spec.dismissMode === 'timed_serious' ? Math.max(1, spec.timerSeconds ?? 4) : 0;
  const [remainingSeconds, setRemainingSeconds] = useState(totalTimer);

  useEffect(() => {
    setDontShowAgain(false);
    setVideoFailed(false);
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
    if (inline || spec.placement.kind !== 'anchored') {
      setAnchorFound(true);
      setCoords(null);
      return;
    }

    const { anchorId, preferredSide = 'bottom', align = 'center', offset = 12 } = spec.placement;
    let rafId = 0;

    const update = () => {
      const el = document.querySelector<HTMLElement>(`[data-guide-anchor="${anchorId}"]`);
      const card = cardRef.current;
      if (!el || !card) {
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
        offset
      );
      setAnchorFound(true);
      setCoords(next);
    };

    update();
    const scheduleUpdate = () => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(update);
    };

    const observer = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(scheduleUpdate) : null;
    const targetEl = document.querySelector<HTMLElement>(`[data-guide-anchor="${anchorId}"]`);
    if (targetEl && observer) observer.observe(targetEl);
    if (cardRef.current && observer) observer.observe(cardRef.current);

    window.addEventListener('resize', scheduleUpdate);
    window.addEventListener('scroll', scheduleUpdate, true);
    return () => {
      cancelAnimationFrame(rafId);
      observer?.disconnect();
      window.removeEventListener('resize', scheduleUpdate);
      window.removeEventListener('scroll', scheduleUpdate, true);
    };
  }, [inline, spec]);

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
    : spec.placement.kind === 'anchored'
    ? {
        top: coords?.top ?? 80,
        left: coords?.left ?? 80,
        visibility: anchorFound ? 'visible' : 'hidden',
      }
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
        className={`guidance-card is-${spec.size} ${placementClass}`}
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
