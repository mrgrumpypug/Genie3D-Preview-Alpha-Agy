import React, { useState, useRef, useEffect, useCallback } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';

export interface TipCard {
  title: string;
  badge?: string;
  description: string;
  mediaType?: 'video' | 'gif' | 'image';
  mediaUrl?: string;
  placeholderVisual?: 'octree' | 'steps' | 'guidance' | 'generic';
}

export interface TipTopic {
  label: string;
  cards: TipCard[];
}

export const SETTINGS_TIPS: Record<string, TipTopic> = {
  octree: {
    label: 'Octree Resolution',
    cards: [
      {
        title: 'Octree Resolution (Mesh Detail)',
        badge: 'Geometry & VRAM',
        description: 'Controls the 3D voxel reconstruction density. Higher octree levels produce sharper edges, finer facial contours, and thinner surfaces, but require significantly more GPU VRAM and processing time.',
        placeholderVisual: 'octree',
      },
      {
        title: 'Recommended Resolution Tiers',
        badge: 'Hardware Guidelines',
        description: '• 128: Ultra-fast generation with lowest VRAM footprint (recommended for laptops or rapid drafts).\n• 256: Best balance of fine surface details and generation speed.\n• 384–512: Studio-grade mesh resolution (requires 12GB+ dedicated VRAM).',
        placeholderVisual: 'octree',
      },
    ],
  },
  steps: {
    label: 'Inference Steps',
    cards: [
      {
        title: 'Diffusion Sampling Steps',
        badge: 'Quality vs Speed',
        description: 'Number of denoising diffusion steps executed by the neural synthesizer. Each step refines organic curvature, aligns surface normals, and eliminates geometric noise artifacts.',
        placeholderVisual: 'steps',
      },
      {
        title: 'Step Tuning Sweet Spot',
        badge: 'Optimization',
        description: '• 15–20 steps: Fast iteration and silhouette validation.\n• 25–40 steps: Clean production geometry with smooth organic curvature.\n• 50+ steps: Maximum detail retention with diminishing returns beyond 60 steps.',
        placeholderVisual: 'steps',
      },
    ],
  },
  guidance: {
    label: 'Guidance Scale',
    cards: [
      {
        title: 'Classifier-Free Guidance (CFG)',
        badge: 'Prompt Adherence',
        description: 'Determines how strictly the 3D generator adheres to your input image or text prompt versus exploring natural physical shape priors to fill in occluded angles.',
        placeholderVisual: 'guidance',
      },
      {
        title: 'CFG Guidance Ranges',
        badge: 'Fidelity Tuning',
        description: '• 3.0–5.0: Softer, organic transitions; more forgiving on noisy or complex inputs.\n• 5.0–7.5: Default sweet spot for tight resemblance to the reference.\n• 8.0–10.0: Strict adherence; sharpens features but can introduce surface ripples on high-contrast backgrounds.',
        placeholderVisual: 'guidance',
      },
    ],
  },
};

interface SettingsTipIconProps {
  tipKey: 'octree' | 'steps' | 'guidance' | string;
  customTopic?: TipTopic;
}

export const SettingsTipIcon: React.FC<SettingsTipIconProps> = ({ tipKey, customTopic }) => {
  const topic = customTopic || SETTINGS_TIPS[tipKey];
  const [isOpen, setIsOpen] = useState(false);
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [popupPos, setPopupPos] = useState<{ top: number; left: number }>({ top: 0, left: 0 });

  const triggerRef = useRef<HTMLButtonElement>(null);
  const closeTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearCloseTimer = () => {
    if (closeTimerRef.current) {
      clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
  };

  const updatePosition = useCallback(() => {
    if (!triggerRef.current) return;
    const rect = triggerRef.current.getBoundingClientRect();
    const popupWidth = 300;
    const popupHeight = 310;

    // By default, float to the left of the side panel into the canvas area
    let left = rect.left - popupWidth - 14;
    if (left < 16) {
      left = rect.right + 14;
    }

    // Align vertically around trigger, clamped safely inside window
    let top = rect.top + rect.height / 2 - popupHeight / 2;
    if (top < 16) top = 16;
    if (top + popupHeight > window.innerHeight - 20) {
      top = window.innerHeight - popupHeight - 20;
    }

    setPopupPos({ top, left });
  }, []);

  const handleOpen = () => {
    clearCloseTimer();
    updatePosition();
    setIsOpen(true);
  };

  const handleCloseDelayed = () => {
    clearCloseTimer();
    closeTimerRef.current = setTimeout(() => {
      setIsOpen(false);
    }, 240);
  };

  useEffect(() => {
    const handleScrollOrResize = () => {
      if (isOpen) updatePosition();
    };
    window.addEventListener('scroll', handleScrollOrResize, true);
    window.addEventListener('resize', handleScrollOrResize);
    return () => {
      window.removeEventListener('scroll', handleScrollOrResize, true);
      window.removeEventListener('resize', handleScrollOrResize);
    };
  }, [isOpen, updatePosition]);

  if (!topic || !topic.cards.length) return null;

  const currentCard = topic.cards[currentCardIndex] || topic.cards[0];
  const totalCards = topic.cards.length;

  const handleNext = (e: React.MouseEvent) => {
    e.stopPropagation();
    setCurrentCardIndex((prev) => (prev + 1) % totalCards);
  };

  const handlePrev = (e: React.MouseEvent) => {
    e.stopPropagation();
    setCurrentCardIndex((prev) => (prev - 1 + totalCards) % totalCards);
  };

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        aria-label={`Tips for ${topic.label}`}
        onClick={() => {
          if (isOpen) {
            setIsOpen(false);
          } else {
            handleOpen();
          }
        }}
        onMouseEnter={handleOpen}
        onMouseLeave={handleCloseDelayed}
        onFocus={handleOpen}
        onBlur={handleCloseDelayed}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: 15,
          height: 15,
          borderRadius: '50%',
          background: isOpen ? 'rgba(59, 130, 246, 0.22)' : 'rgba(255, 255, 255, 0.05)',
          border: isOpen ? '1px solid rgba(96, 165, 250, 0.7)' : '1px solid rgba(148, 163, 184, 0.35)',
          color: isOpen ? '#60A5FA' : '#94A3B8',
          fontSize: 9.5,
          fontWeight: 700,
          lineHeight: 1,
          cursor: 'pointer',
          padding: 0,
          flexShrink: 0,
          boxShadow: isOpen ? '0 0 8px rgba(59, 130, 246, 0.5)' : 'none',
          transition: 'all 0.18s cubic-bezier(0.4, 0, 0.2, 1)',
          outline: 'none',
        }}
        onMouseOver={(e) => {
          e.currentTarget.style.borderColor = 'rgba(96, 165, 250, 0.8)';
          e.currentTarget.style.color = '#60A5FA';
          e.currentTarget.style.transform = 'scale(1.1)';
        }}
        onMouseOut={(e) => {
          if (!isOpen) {
            e.currentTarget.style.borderColor = 'rgba(148, 163, 184, 0.35)';
            e.currentTarget.style.color = '#94A3B8';
            e.currentTarget.style.transform = 'scale(1)';
          }
        }}
      >
        ?
      </button>

      {createPortal(
        <AnimatePresence>
          {isOpen && (
            <motion.div
              initial={{ opacity: 0, scale: 0.94, x: 8 }}
              animate={{ opacity: 1, scale: 1, x: 0 }}
              exit={{ opacity: 0, scale: 0.94, x: 8 }}
              transition={{ duration: 0.18, ease: [0.16, 1, 0.3, 1] }}
              onMouseEnter={clearCloseTimer}
              onMouseLeave={handleCloseDelayed}
              style={{
                position: 'fixed',
                top: popupPos.top,
                left: popupPos.left,
                width: 300,
                zIndex: 99999,
                background: 'linear-gradient(150deg, rgba(15, 23, 42, 0.94) 0%, rgba(10, 15, 30, 0.98) 100%)',
                backdropFilter: 'blur(28px)',
                WebkitBackdropFilter: 'blur(28px)',
                borderRadius: 14,
                border: '1px solid rgba(255, 255, 255, 0.14)',
                boxShadow:
                  '0 24px 50px rgba(0, 0, 0, 0.75), 0 0 0 1px rgba(255, 255, 255, 0.08), 0 0 28px rgba(59, 130, 246, 0.2)',
                overflow: 'hidden',
                display: 'flex',
                flexDirection: 'column',
                userSelect: 'none',
              }}
            >
              {/* Liquid glass top sheen */}
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  right: 0,
                  height: 1,
                  background: 'linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.4), transparent)',
                  pointerEvents: 'none',
                }}
              />

              {/* ── Top Media Preview (Video / GIF / Looping Placeholder) ── */}
              <div
                style={{
                  position: 'relative',
                  width: '100%',
                  height: 120,
                  background: 'radial-gradient(ellipse at center, rgba(30, 41, 59, 0.8) 0%, rgba(10, 15, 30, 0.95) 100%)',
                  borderBottom: '1px solid rgba(51, 65, 85, 0.5)',
                  overflow: 'hidden',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                {currentCard.mediaUrl ? (
                  currentCard.mediaType === 'video' ? (
                    <video
                      src={currentCard.mediaUrl}
                      autoPlay
                      loop
                      muted
                      playsInline
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                    />
                  ) : (
                    <img
                      src={currentCard.mediaUrl}
                      alt={currentCard.title}
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                    />
                  )
                ) : (
                  <PlaceholderVisual type={currentCard.placeholderVisual || 'generic'} />
                )}

                {/* Looping media badge tag */}
                <div
                  style={{
                    position: 'absolute',
                    top: 8,
                    right: 8,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 4,
                    padding: '2px 7px',
                    borderRadius: 12,
                    background: 'rgba(15, 23, 42, 0.75)',
                    backdropFilter: 'blur(8px)',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    color: '#94A3B8',
                    fontSize: 9.5,
                    fontWeight: 600,
                    letterSpacing: '0.4px',
                    pointerEvents: 'none',
                  }}
                >
                  <span
                    style={{
                      width: 5,
                      height: 5,
                      borderRadius: '50%',
                      background: '#34D399',
                      boxShadow: '0 0 6px #34D399',
                    }}
                  />
                  <span>LOOP PREVIEW</span>
                </div>

                {/* Navigation Chevrons if multi-card */}
                {totalCards > 1 && (
                  <>
                    <button
                      type="button"
                      onClick={handlePrev}
                      aria-label="Previous card"
                      style={{
                        position: 'absolute',
                        left: 8,
                        top: '50%',
                        transform: 'translateY(-50%)',
                        width: 24,
                        height: 24,
                        borderRadius: '50%',
                        background: 'rgba(15, 23, 42, 0.75)',
                        border: '1px solid rgba(255, 255, 255, 0.18)',
                        color: '#E2E8F0',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(59, 130, 246, 0.7)')}
                      onMouseLeave={(e) => (e.currentTarget.style.background = 'rgba(15, 23, 42, 0.75)')}
                    >
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <polyline points="15 18 9 12 15 6" />
                      </svg>
                    </button>

                    <button
                      type="button"
                      onClick={handleNext}
                      aria-label="Next card"
                      style={{
                        position: 'absolute',
                        right: 8,
                        top: '50%',
                        transform: 'translateY(-50%)',
                        width: 24,
                        height: 24,
                        borderRadius: '50%',
                        background: 'rgba(15, 23, 42, 0.75)',
                        border: '1px solid rgba(255, 255, 255, 0.18)',
                        color: '#E2E8F0',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease',
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(59, 130, 246, 0.7)')}
                      onMouseLeave={(e) => (e.currentTarget.style.background = 'rgba(15, 23, 42, 0.75)')}
                    >
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <polyline points="9 18 15 12 9 6" />
                      </svg>
                    </button>
                  </>
                )}
              </div>

              {/* ── Content Body: Title, Badge, Description ── */}
              <div style={{ padding: '12px 16px 14px 16px', display: 'flex', flexDirection: 'column' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                  {currentCard.badge && (
                    <span
                      style={{
                        fontSize: 9.5,
                        fontWeight: 700,
                        textTransform: 'uppercase',
                        letterSpacing: '0.6px',
                        padding: '2px 7px',
                        borderRadius: 4,
                        background: 'rgba(59, 130, 246, 0.15)',
                        color: '#93C5FD',
                        border: '1px solid rgba(59, 130, 246, 0.28)',
                      }}
                    >
                      {currentCard.badge}
                    </span>
                  )}
                  {totalCards > 1 && (
                    <span style={{ fontSize: 10, color: '#64748B', fontWeight: 600 }}>
                      {currentCardIndex + 1} of {totalCards}
                    </span>
                  )}
                </div>

                <div
                  style={{
                    fontSize: 13,
                    fontWeight: 700,
                    color: '#F8FAFC',
                    marginBottom: 6,
                    letterSpacing: '-0.2px',
                    lineHeight: 1.35,
                  }}
                >
                  {currentCard.title}
                </div>

                <div
                  style={{
                    fontSize: 11.5,
                    lineHeight: 1.5,
                    color: '#94A3B8',
                    whiteSpace: 'pre-line',
                  }}
                >
                  {currentCard.description}
                </div>

                {/* ── Footer Navigation Dots ── */}
                {totalCards > 1 && (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 6,
                      marginTop: 12,
                      paddingTop: 10,
                      borderTop: '1px solid rgba(51, 65, 85, 0.4)',
                    }}
                  >
                    {topic.cards.map((_, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setCurrentCardIndex(idx);
                        }}
                        aria-label={`Go to tip ${idx + 1}`}
                        style={{
                          width: idx === currentCardIndex ? 16 : 6,
                          height: 6,
                          borderRadius: 3,
                          background: idx === currentCardIndex ? '#3B82F6' : 'rgba(148, 163, 184, 0.28)',
                          border: 'none',
                          padding: 0,
                          cursor: 'pointer',
                          transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
                          boxShadow: idx === currentCardIndex ? '0 0 8px rgba(59, 130, 246, 0.6)' : 'none',
                        }}
                      />
                    ))}
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>,
        document.body
      )}
    </>
  );
};

/** High-aesthetic SVG & canvas animated placeholders for 3D concepts */
function PlaceholderVisual({ type }: { type: 'octree' | 'steps' | 'guidance' | 'generic' }) {
  if (type === 'octree') {
    return (
      <svg width="180" height="95" viewBox="0 0 180 95" fill="none" style={{ overflow: 'visible' }}>
        <defs>
          <linearGradient id="cubeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#2563EB" stopOpacity="0.4" />
          </linearGradient>
          <linearGradient id="cubeTop" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#60A5FA" stopOpacity="0.7" />
            <stop offset="100%" stopColor="#3B82F6" stopOpacity="0.3" />
          </linearGradient>
        </defs>

        {/* Isometric Voxel Grid */}
        <g transform="translate(90, 48)">
          {/* Main outer cube wireframe */}
          <polygon points="0,-32 36,-14 0,4 -36,-14" fill="url(#cubeTop)" stroke="#60A5FA" strokeWidth="1.2" />
          <polygon points="-36,-14 0,4 0,40 -36,22" fill="url(#cubeGrad)" stroke="#38BDF8" strokeWidth="1.2" />
          <polygon points="0,4 36,-14 36,22 0,40" fill="url(#cubeGrad)" stroke="#2563EB" strokeWidth="1.2" opacity="0.85" />

          {/* Subdivided voxel octree grid lines */}
          <line x1="0" y1="-14" x2="0" y2="22" stroke="#93C5FD" strokeDasharray="2,2" strokeWidth="1" opacity="0.6" />
          <line x1="-18" y1="-5" x2="18" y2="-23" stroke="#93C5FD" strokeDasharray="2,2" strokeWidth="1" opacity="0.6" />
          <line x1="-18" y1="13" x2="18" y2="-5" stroke="#93C5FD" strokeDasharray="2,2" strokeWidth="1" opacity="0.6" />

          {/* Glowing voxel sample nodes */}
          <circle cx="0" cy="4" r="3" fill="#60A5FA" />
          <circle cx="18" cy="-5" r="2.5" fill="#38BDF8" />
          <circle cx="-18" cy="13" r="2.5" fill="#38BDF8" />
          <circle cx="0" cy="40" r="2.5" fill="#2563EB" />
        </g>
        <text x="90" y="88" textAnchor="middle" fill="#64748B" fontSize="9" fontWeight="600" letterSpacing="0.8">
          VOXEL OCTREE SUBDIVISION
        </text>
      </svg>
    );
  }

  if (type === 'steps') {
    return (
      <svg width="200" height="95" viewBox="0 0 200 95" fill="none">
        <defs>
          <linearGradient id="stepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#475569" stopOpacity="0.4" />
            <stop offset="50%" stopColor="#6366F1" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#3B82F6" stopOpacity="1" />
          </linearGradient>
        </defs>

        {/* Noise particles at start */}
        <circle cx="30" cy="40" r="1.5" fill="#94A3B8" opacity="0.5" />
        <circle cx="40" cy="30" r="1.5" fill="#94A3B8" opacity="0.6" />
        <circle cx="35" cy="55" r="1.5" fill="#94A3B8" opacity="0.4" />
        <circle cx="48" cy="48" r="1.5" fill="#94A3B8" opacity="0.7" />

        {/* Denoising curve */}
        <path
          d="M 30 50 Q 70 65, 110 38 T 170 32"
          fill="none"
          stroke="url(#stepGrad)"
          strokeWidth="3"
          strokeLinecap="round"
        />

        {/* Step checkpoints */}
        <g transform="translate(30, 50)">
          <circle cx="0" cy="0" r="4" fill="#334155" stroke="#94A3B8" strokeWidth="1.5" />
          <text x="0" y="15" textAnchor="middle" fill="#64748B" fontSize="8" fontWeight="600">t=0</text>
        </g>

        <g transform="translate(110, 38)">
          <circle cx="0" cy="0" r="5" fill="#4F46E5" stroke="#818CF8" strokeWidth="1.5" />
          <text x="0" y="16" textAnchor="middle" fill="#818CF8" fontSize="8" fontWeight="600">t=25</text>
        </g>

        <g transform="translate(170, 32)">
          <circle cx="0" cy="0" r="5.5" fill="#2563EB" stroke="#60A5FA" strokeWidth="2" />
          <circle cx="0" cy="0" r="2" fill="#FFFFFF" />
          <text x="0" y="18" textAnchor="middle" fill="#60A5FA" fontSize="8" fontWeight="700">t=50</text>
        </g>

        <text x="100" y="86" textAnchor="middle" fill="#64748B" fontSize="9" fontWeight="600" letterSpacing="0.8">
          DENOISING DIFFUSION ITERATIONS
        </text>
      </svg>
    );
  }

  if (type === 'guidance') {
    return (
      <svg width="190" height="95" viewBox="0 0 190 95" fill="none">
        <defs>
          <linearGradient id="guidanceVector" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#3B82F6" />
            <stop offset="100%" stopColor="#60A5FA" />
          </linearGradient>
        </defs>

        {/* Input prompt force vector */}
        <line x1="35" y1="46" x2="145" y2="46" stroke="url(#guidanceVector)" strokeWidth="3" strokeLinecap="round" />
        <polygon points="152,46 142,41 142,51" fill="#60A5FA" />

        {/* Divergence bounds */}
        <path d="M 35 46 Q 90 22, 145 28" fill="none" stroke="#475569" strokeDasharray="3,3" strokeWidth="1.2" />
        <path d="M 35 46 Q 90 70, 145 64" fill="none" stroke="#475569" strokeDasharray="3,3" strokeWidth="1.2" />

        {/* Focal alignment target */}
        <circle cx="35" cy="46" r="5" fill="#1E293B" stroke="#60A5FA" strokeWidth="2" />
        <circle cx="152" cy="46" r="6" fill="#2563EB" stroke="#93C5FD" strokeWidth="2" />

        <text x="95" y="38" textAnchor="middle" fill="#93C5FD" fontSize="9" fontWeight="700" letterSpacing="0.5">
          CFG SCALE 7.5 (LOCK)
        </text>
        <text x="95" y="86" textAnchor="middle" fill="#64748B" fontSize="9" fontWeight="600" letterSpacing="0.8">
          PROMPT & GEOMETRY ALIGNMENT
        </text>
      </svg>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, color: '#64748B' }}>
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
        <polygon points="5 3 19 12 5 21 5 3" />
      </svg>
      <span style={{ fontSize: 10, fontWeight: 600, letterSpacing: '0.6px' }}>PREVIEW LOOP</span>
    </div>
  );
}
