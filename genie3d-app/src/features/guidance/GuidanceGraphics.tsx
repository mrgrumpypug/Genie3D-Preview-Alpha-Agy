import React from 'react';
import type { GuidanceGraphicId } from './types';

/**
 * Tiny monochrome white-and-dark circular countdown timer for `timed_serious` cards.
 * Ensures the user has time to read critical messages before confirming.
 */
export const MonochromeCountdownRing: React.FC<{
  remainingSeconds: number;
  totalSeconds: number;
}> = ({ remainingSeconds, totalSeconds }) => {
  const safeTotal = Math.max(1, totalSeconds);
  const clamped = Math.max(0, Math.min(safeTotal, remainingSeconds));
  const progress = clamped / safeTotal;
  const radius = 8.5;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - progress);

  return (
    <span
      className="guidance-countdown-ring"
      aria-label={clamped > 0 ? `${Math.ceil(clamped)} seconds remaining` : 'Ready'}
      data-testid="guidance-countdown-ring"
    >
      <svg width="22" height="22" viewBox="0 0 22 22">
        <circle
          cx="11"
          cy="11"
          r={radius}
          fill="#0B0F17"
          stroke="rgba(255,255,255,0.22)"
          strokeWidth="2"
        />
        <circle
          cx="11"
          cy="11"
          r={radius}
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="2"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          transform="rotate(-90 11 11)"
        />
      </svg>
      <span className="guidance-countdown-num">{Math.ceil(clamped)}</span>
    </span>
  );
};

export const GuidanceGraphic: React.FC<{
  id: GuidanceGraphicId;
  animated?: boolean;
}> = ({ id, animated = false }) => {
  switch (id) {
    case 'welcome_pill':
      // Inspiration #1: floating frosted pill capsule with 3 simple icons
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <g transform="rotate(-3 120 55)">
            <rect
              x="28"
              y="30"
              width="184"
              height="50"
              rx="25"
              fill="rgba(240, 247, 255, 0.88)"
              stroke="rgba(255, 255, 255, 0.6)"
              strokeWidth="1.2"
            />
            {/* Icon 1: Home / Workspace */}
            <path
              d="M64 62v-8l-6-5-6 5v8h4v-5h4v5h4z"
              fill="none"
              stroke="#475569"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {/* Icon 2: AI Spark */}
            <circle cx="120" cy="55" r="9" fill="none" stroke="#475569" strokeWidth="1.7" />
            <circle cx="117" cy="54" r="1.4" fill="#475569" />
            <circle cx="123" cy="54" r="1.4" fill="#475569" />
            {/* Icon 3: Active 3D Grid Pill */}
            <rect x="150" y="37" width="54" height="36" rx="18" fill="rgba(59, 130, 246, 0.18)" />
            <rect x="171" y="48" width="5" height="5" rx="1.4" fill="#1E3A8A" />
            <rect x="178" y="48" width="5" height="5" rx="1.4" fill="#1E3A8A" />
            <rect x="171" y="55" width="5" height="5" rx="1.4" fill="#1E3A8A" />
            <rect x="178" y="55" width="5" height="5" rx="1.4" fill="#1E3A8A" />
          </g>
        </svg>
      );

    case 'upload_trio':
    case 'omnibox_drop':
      // Inspiration #2: 3 tilted rounded dark tiles
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <g transform="translate(48, 30) rotate(-7 22 22)">
            <rect width="44" height="44" rx="12" fill="#151923" stroke="rgba(255,255,255,0.14)" />
            <path d="M16 17l-5 5 5 5M28 17l5 5-5 5" fill="none" stroke="#94A3B8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </g>
          <g transform="translate(98, 25)">
            <rect width="44" height="44" rx="12" fill="#151923" stroke="rgba(255,255,255,0.16)" />
            <rect x="11" y="12" width="22" height="20" rx="4" fill="#EF4444" />
            <text x="22" y="25" textAnchor="middle" fill="#FFF" fontSize="8" fontWeight="700" fontFamily="Inter, sans-serif">3D</text>
          </g>
          <g transform="translate(148, 30) rotate(7 22 22)">
            <rect width="44" height="44" rx="12" fill="#151923" stroke="rgba(255,255,255,0.14)" />
            <rect x="12" y="13" width="20" height="18" rx="4" fill="#38BDF8" />
            <path d="M13 28l5-6 4 4 3-3 6 5H13z" fill="#22C55E" />
            <circle cx="26" cy="18" r="2.2" fill="#FDE047" />
          </g>
        </svg>
      );

    case 'connected_check':
      // Inspiration #3: crisp white circle checkmark
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <circle cx="120" cy="55" r="24" fill="rgba(255,255,255,0.08)" stroke="#FFFFFF" strokeWidth="2.5" />
          <path d="M110 55l7 7 13-14" fill="none" stroke="#FFFFFF" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );

    case 'modeling_rail':
      // Looping placeholder visual (used for video-slot fallback)
      return (
        <svg viewBox="0 0 240 110" className={`guidance-svg ${animated ? 'is-looping' : ''}`} aria-hidden="true">
          <rect x="38" y="22" width="26" height="66" rx="10" fill="rgba(15,23,42,0.85)" stroke="rgba(255,255,255,0.22)" />
          <circle cx="51" cy="36" r="3" fill="#94A3B8" />
          <circle cx="51" cy="55" r="5" fill="#60A5FA" />
          <circle cx="51" cy="74" r="3" fill="#94A3B8" />
          <g className={animated ? 'guidance-orbit-blob' : undefined}>
            <circle cx="136" cy="55" r="21" fill="rgba(96, 165, 250, 0.35)" stroke="#93C5FD" strokeWidth="1.6" />
            <rect x="148" y="40" width="32" height="32" rx="8" fill="rgba(167, 139, 250, 0.35)" stroke="#C4B5FD" strokeWidth="1.6" />
          </g>
        </svg>
      );

    case 'modes_switch':
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <rect x="52" y="34" width="136" height="42" rx="21" fill="rgba(15,23,42,0.75)" stroke="rgba(255,255,255,0.2)" />
          <rect x="58" y="40" width="42" height="30" rx="15" fill="rgba(96,165,250,0.28)" />
          <circle cx="79" cy="55" r="6" fill="#93C5FD" />
          <rect x="114" y="49" width="12" height="12" rx="3" fill="rgba(255,255,255,0.5)" />
          <path d="M160 49l6 12h-12z" fill="rgba(255,255,255,0.5)" />
        </svg>
      );

    case 'scratch_cube':
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <path d="M120 24l30 16v32l-30 16-30-16V40l30-16z" fill="rgba(56,189,248,0.2)" stroke="#E2E8F0" strokeWidth="1.8" strokeLinejoin="round" />
          <path d="M90 40l30 16 30-16M120 56v32" fill="none" stroke="rgba(226,232,240,0.65)" strokeWidth="1.5" />
        </svg>
      );

    case 'context_undo':
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <rect x="44" y="38" width="152" height="34" rx="10" fill="rgba(15,23,42,0.8)" stroke="rgba(255,255,255,0.18)" />
          <path d="M74 55h-12m0 0l4-4m-4 4l4 4" fill="none" stroke="#E2E8F0" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M88 55h12m0 0l-4-4m4 4l-4 4" fill="none" stroke="rgba(226,232,240,0.45)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          <rect x="122" y="51" width="54" height="8" rx="4" fill="rgba(96,165,250,0.35)" />
          <circle cx="154" cy="55" r="6" fill="#FFFFFF" />
        </svg>
      );

    case 'export_formats':
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <rect x="64" y="36" width="112" height="38" rx="12" fill="#2563EB" fillOpacity="0.88" stroke="rgba(255,255,255,0.28)" />
          <path d="M120 46v14m0 0l-5-5m5 5l5-5" fill="none" stroke="#FFF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );

    case 'batch_grid':
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <rect x="64" y="28" width="32" height="24" rx="6" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.25)" />
          <rect x="104" y="28" width="32" height="24" rx="6" fill="rgba(96,165,250,0.28)" stroke="#93C5FD" />
          <rect x="144" y="28" width="32" height="24" rx="6" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.25)" />
          <rect x="64" y="58" width="32" height="24" rx="6" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.25)" />
          <rect x="104" y="58" width="32" height="24" rx="6" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.25)" />
          <rect x="144" y="58" width="32" height="24" rx="6" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.25)" />
        </svg>
      );

    case 'serious_shield':
    default:
      return (
        <svg viewBox="0 0 240 110" className="guidance-svg" aria-hidden="true">
          <circle cx="120" cy="55" r="24" fill="#0B0F17" stroke="#FFFFFF" strokeWidth="2.2" />
          <path d="M120 43v14M120 64v2" stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" />
        </svg>
      );
  }
};
