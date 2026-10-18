import React, { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { invoke, isTauri } from '@tauri-apps/api/core';
import { listen } from '@tauri-apps/api/event';
import { getCurrentWindow } from '@tauri-apps/api/window';
import type { ModelPreflightInfo, PreflightResponse } from '../types/model_manifest';
import { useDevStore } from '../store/useDevStore';

const API = 'http://127.0.0.1:8765';

export interface ViewOption {
  id: string;
  label: string;
  desc?: string;
}

export const VIEW_OPTIONS: ViewOption[] = [
  { id: 'auto', label: 'Auto (3/4)', desc: 'Geometric 3/4 reconstruction angle' },
  { id: 'three_quarter', label: 'Front 3/4', desc: 'Controlled 35° front three-quarter view' },
  { id: 'front', label: 'Front', desc: 'Orthographic direct frontal view' },
  { id: 'side', label: 'Side Profile', desc: 'Orthographic lateral profile view' },
  { id: 'rear_three_quarter', label: 'Rear 3/4', desc: 'Controlled 145° rear three-quarter view' },
];

export interface ModelPickerProps {
  selectedModelId: string;
  onSelectModel: (modelId: string) => void;
  disabled?: boolean;
  viewMode?: string;
  onSelectViewMode?: (viewMode: string) => void;
  onOpenModelManager?: () => void;
  onDownloadModel?: (modelId: string) => void;
  dropdownPlacement?: 'top' | 'bottom';
  dropdownAlign?: 'left' | 'right';
  intakeMode?: 'single' | 'multi';
}

export const ModelPicker: React.FC<ModelPickerProps> = ({
  selectedModelId,
  onSelectModel,
  disabled = false,
  viewMode = 'auto',
  onSelectViewMode,
  onOpenModelManager,
  onDownloadModel,
  dropdownPlacement = 'top',
  dropdownAlign,
  intakeMode = 'single',
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const legacyGeneration = useDevStore(state => state.legacyGeneration);
  const [isInstructionsOpen, setIsInstructionsOpen] = useState(false);
  const [models, setModels] = useState<ModelPreflightInfo[]>([]);
  const [totalVramGb, setTotalVramGb] = useState<number>(8);

  const containerRef = useRef<HTMLDivElement>(null);
  const instructionsTriggerRef = useRef<HTMLDivElement>(null);
  const instructionsTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Fetch dynamic preflight status from FastAPI backend
  const fetchPreflight = useCallback(async () => {
    try {
      const res = await fetch(`${API}/models/preflight?active_model=${selectedModelId}`);
      if (!res.ok) return;
      const data: PreflightResponse = await res.json();
      if (data && Array.isArray(data.models) && data.models.length > 0) {
        // Also hide retired entries from an older, still-running backend.
        setModels(data.models.filter(model => model.id !== 'llada-image-turbo'));
        if (data.total_vram_mb) {
          setTotalVramGb(Math.round(data.total_vram_mb / 1024));
        }
      }
    } catch {
      // Backend not running or offline; keep safe default models
    }
  }, [selectedModelId]);

  useEffect(() => {
    if (selectedModelId === 'llada-image-turbo') {
      localStorage.setItem('genie3d:selected_model', 'flux2-klein-4b');
      onSelectModel('flux2-klein-4b');
    }
  }, [selectedModelId, onSelectModel]);

  useEffect(() => {
    fetchPreflight();
  }, [fetchPreflight]);

  // Refetch when dropdown opens
  useEffect(() => {
    if (isOpen) {
      fetchPreflight();
    }
  }, [isOpen, fetchPreflight]);

  // Close all submenus when main menu closes
  useEffect(() => {
    if (!isOpen) {
      setIsInstructionsOpen(false);
      invoke('hide_desktop_submenu').catch(() => {});
    }
  }, [isOpen]);

  // Listen for events from desktop submenu popups
  useEffect(() => {
    if (!isTauri()) return;
    let unlistenSelect: (() => void) | undefined;
    let unlistenPointerEnter: (() => void) | undefined;
    let unlistenPointerLeave: (() => void) | undefined;

    listen<{ viewMode: string }>('desktop-submenu:select-view', (event) => {
      if (event.payload?.viewMode && onSelectViewMode) {
        onSelectViewMode(event.payload.viewMode);
      }
      setIsOpen(false);
      setIsInstructionsOpen(false);
      invoke('hide_desktop_submenu').catch(() => {});
    }).then(u => { unlistenSelect = u; }).catch(() => {});

    listen<{ menuType?: string }>('desktop-submenu:pointer-enter', () => {
      if (instructionsTimerRef.current) {
        clearTimeout(instructionsTimerRef.current);
        instructionsTimerRef.current = null;
      }
    }).then(u => { unlistenPointerEnter = u; }).catch(() => {});

    listen<{ menuType?: string }>('desktop-submenu:pointer-leave', () => {
      if (instructionsTimerRef.current) clearTimeout(instructionsTimerRef.current);
      instructionsTimerRef.current = setTimeout(() => {
        invoke('hide_desktop_submenu').catch(() => {});
        setIsInstructionsOpen(false);
      }, 220);
    }).then(u => { unlistenPointerLeave = u; }).catch(() => {});

    return () => {
      if (unlistenSelect) unlistenSelect();
      if (unlistenPointerEnter) unlistenPointerEnter();
      if (unlistenPointerLeave) unlistenPointerLeave();
    };
  }, [onSelectViewMode]);

  // Click outside to dismiss complete hierarchy
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
        setIsInstructionsOpen(false);
        invoke('hide_desktop_submenu').catch(() => {});
      }
    };
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);

  // Keyboard navigation
  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        if (isInstructionsOpen) {
          invoke('hide_desktop_submenu').catch(() => {});
          setIsInstructionsOpen(false);
        } else {
          setIsOpen(false);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, isInstructionsOpen]);

  // Clean up timers and popups on unmount
  useEffect(() => {
    return () => {
      if (instructionsTimerRef.current) clearTimeout(instructionsTimerRef.current);
      invoke('hide_desktop_submenu').catch(() => {});
    };
  }, []);

  const showInstructionsPopup = () => {
    if (instructionsTimerRef.current) {
      clearTimeout(instructionsTimerRef.current);
      instructionsTimerRef.current = null;
    }
    if (instructionsTriggerRef.current) {
      const rect = instructionsTriggerRef.current.getBoundingClientRect();
      let callerLabel = 'main';
      try {
        callerLabel = getCurrentWindow().label;
      } catch {}

      invoke('show_desktop_submenu', {
        anchor: {
          left: rect.left,
          top: rect.top,
          right: rect.right,
          bottom: rect.bottom,
          width: rect.width,
          height: rect.height,
        },
        menuType: 'instructions',
        viewMode,
        callerWindow: callerLabel,
        contentWidth: 175,
        contentHeight: 76,
      }).catch((err) => {
        console.error('[ModelPicker] Failed to show desktop submenu:', err);
      });
      setIsInstructionsOpen(true);
    }
  };

  const handleInstructionsMouseLeave = () => {
    if (instructionsTimerRef.current) clearTimeout(instructionsTimerRef.current);
    instructionsTimerRef.current = setTimeout(() => {
      invoke('hide_desktop_submenu').catch(() => {});
      setIsInstructionsOpen(false);
    }, 350);
  };

  const handleModelMouseEnter = () => {
    if (instructionsTimerRef.current) {
      clearTimeout(instructionsTimerRef.current);
      instructionsTimerRef.current = null;
    }
    if (isInstructionsOpen) {
      invoke('hide_desktop_submenu').catch(() => {});
      setIsInstructionsOpen(false);
    }
  };

  const handleModelClick = (model: ModelPreflightInfo) => {
    onSelectModel(model.id);
    if (!model.is_installed) {
      if (onDownloadModel) {
        onDownloadModel(model.id);
      } else {
        window.dispatchEvent(new CustomEvent('genie3d:download-model', { detail: { modelId: model.id } }));
      }
    }
    setIsOpen(false);
    setIsInstructionsOpen(false);
    invoke('hide_desktop_submenu').catch(() => {});
  };

  const handleDownloadClick = (e: React.MouseEvent, model: ModelPreflightInfo) => {
    e.stopPropagation();
    onSelectModel(model.id);
    if (onDownloadModel) {
      onDownloadModel(model.id);
    } else {
      window.dispatchEvent(new CustomEvent('genie3d:download-model', { detail: { modelId: model.id } }));
    }
  };

  const handleGearClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onOpenModelManager) {
      onOpenModelManager();
    } else {
      window.dispatchEvent(new CustomEvent('genie3d:open-model-manager'));
    }
  };

  const isMultiReconstruction = (m: ModelPreflightInfo) => {
    return !!(
      m.manifest.capabilities.arbitrary_multiview_reconstruction ||
      m.manifest.capabilities.unordered_photos_to_mesh
    );
  };

  const visibleModels = models.filter(m => {
    const isMulti = isMultiReconstruction(m);
    if (intakeMode === 'multi') {
      return isMulti;
    }
    return !isMulti;
  });

  const activeModel = visibleModels.find(m => m.id === selectedModelId) || visibleModels[0];
  const activeHasWarning = activeModel?.status === 'Tight' || activeModel?.status === 'Offloaded';

  if (!legacyGeneration) return <span role="status" style={{ fontSize: 12, color: 'var(--text-muted)' }}
    title={intakeMode === 'multi' ? 'Multiple photos · one GLB generated automatically' : 'Single-image 3D generation'}>
    {intakeMode === 'multi' ? 'Fusion 2.5 · Multiple images' : 'Hunyuan3D 2.1 · Single image'}
  </span>;

  return (
    <div ref={containerRef} style={{ position: 'relative', display: 'inline-flex', alignItems: 'center' }}>
      {/* Pill Selector Button */}
      <button
        type="button"
        onClick={() => !disabled && setIsOpen(prev => !prev)}
        disabled={disabled}
        data-tooltip={`Model: ${(activeModel?.name || selectedModelId || 'Models unavailable')}${activeHasWarning ? ' (VRAM constrained)' : ''}`}
        data-tooltip-align="center"
        style={{
          height: 36,
          padding: '0 12px',
          borderRadius: 18,
          background: isOpen ? 'rgba(59, 130, 246, 0.14)' : 'rgba(255, 255, 255, 0.05)',
          border: `1px solid ${isOpen ? 'rgba(96, 165, 250, 0.35)' : 'rgba(255, 255, 255, 0.12)'}`,
          backdropFilter: 'blur(12px)',
          WebkitBackdropFilter: 'blur(12px)',
          display: 'flex',
          alignItems: 'center',
          gap: 6,
          cursor: disabled ? 'default' : 'pointer',
          color: 'var(--text-primary)',
          fontSize: 12,
          fontWeight: 500,
          outline: 'none',
          transition: 'all 0.18s cubic-bezier(0.4, 0, 0.2, 1)',
          boxShadow: isOpen ? '0 0 14px rgba(59, 130, 246, 0.25)' : 'none',
          userSelect: 'none',
        }}
        onMouseEnter={e => {
          if (!disabled && !isOpen) {
            e.currentTarget.style.background = 'rgba(255, 255, 255, 0.09)';
            e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.22)';
          }
        }}
        onMouseLeave={e => {
          if (!disabled && !isOpen) {
            e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)';
            e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.12)';
          }
        }}
      >
        {/* Exception indicator: only if constrained */}
        {activeHasWarning && (
          <svg
            width="11"
            height="11"
            viewBox="0 0 24 24"
            fill="none"
            stroke="#f59e0b"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ flexShrink: 0 }}
          >
            <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
        )}

        {/* Model Name */}
        <span style={{ whiteSpace: 'nowrap', letterSpacing: '0.01em' }}>
          {(activeModel?.name || selectedModelId || 'Models unavailable')}
        </span>

        {/* Small Chevron Down */}
        <motion.svg
          animate={{ rotate: isOpen ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ color: 'var(--text-muted)', marginLeft: 1 }}
        >
          <polyline points="6 9 12 15 18 9" />
        </motion.svg>
      </button>

      {/* Floating Popover: Main Model Menu */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: dropdownPlacement === 'bottom' ? -6 : 6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: dropdownPlacement === 'bottom' ? -4 : 4, scale: 0.98 }}
            transition={{ duration: 0.16, ease: 'easeOut' }}
            style={{
              position: 'absolute',
              ...(dropdownPlacement === 'bottom'
                ? { top: 'calc(100% + 8px)' }
                : { bottom: 'calc(100% + 8px)' }),
              ...(dropdownAlign === 'right' || (!dropdownAlign && dropdownPlacement === 'top')
                ? { right: 0 }
                : { left: 0 }),
              minWidth: 200,
              background: 'rgba(12, 13, 22, 0.96)',
              backdropFilter: 'blur(20px)',
              WebkitBackdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.12)',
              borderRadius: 12,
              boxShadow: '0 16px 40px rgba(0, 0, 0, 0.65), 0 0 1px rgba(255, 255, 255, 0.15)',
              zIndex: 1000,
              padding: '6px',
              display: 'flex',
              flexDirection: 'column',
              gap: 2,
            }}
          >
            {/* Header: MODEL + Gear Icon (no horizontal divider) */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '4px 8px 6px 8px',
              }}
            >
              <span style={{ fontSize: 10, fontWeight: 700, letterSpacing: '0.08em', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                {intakeMode === 'multi' ? '3D RECONSTRUCTION' : 'MODEL'}
              </span>

              {/* Settings / Gear Icon */}
              <button
                type="button"
                onClick={handleGearClick}
                data-tooltip="Manage models"
                data-tooltip-align="right"
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-dim)',
                  cursor: 'pointer',
                  padding: '3px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  borderRadius: 4,
                  transition: 'color 0.15s ease, background 0.15s ease',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.color = 'var(--text-primary)';
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.color = 'var(--text-dim)';
                  e.currentTarget.style.background = 'transparent';
                }}
              >
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="3" />
                  <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" />
                </svg>
              </button>
            </div>

            {/* Model Rows (aligned left, no unnecessary padding) */}
            {visibleModels.map(m => {
              const isSelected = m.id === selectedModelId;
              const isTightOrOffloaded = m.status === 'Tight' || m.status === 'Offloaded';
              const isUnsupported = m.status === 'Unsupported';
              const isDownloadable = !m.is_installed;

              const warningTooltip = isTightOrOffloaded
                ? `Near VRAM limit (~${(m.tested_vram_mb / 1024).toFixed(1)}GB required, ${totalVramGb}GB detected). Offloading may be active.`
                : isUnsupported
                ? (m.status_message || 'Insufficient VRAM/RAM to run this model safely.')
                : undefined;

              return (
                <div
                  key={m.id}
                  onClick={() => handleModelClick(m)}
                  style={{
                    padding: '6px 8px',
                    borderRadius: 6,
                    background: isSelected ? 'rgba(59, 130, 246, 0.14)' : 'transparent',
                    cursor: 'pointer',
                    opacity: 1,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    transition: 'all 0.12s ease',
                    userSelect: 'none',
                  }}
                  onMouseEnter={e => {
                    handleModelMouseEnter();
                    if (!isSelected) {
                      e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)';
                    }
                  }}
                  onMouseLeave={e => {
                    if (!isSelected) {
                      e.currentTarget.style.background = 'transparent';
                    }
                  }}
                >
                  {/* Left: Checkmark (if selected) + Model Name flush on left */}
                  <div style={{ display: 'flex', alignItems: 'center', minWidth: 0 }}>
                    {isSelected && (
                      <span
                        style={{
                          color: '#60a5fa',
                          fontSize: 11,
                          fontWeight: 700,
                          marginRight: 6,
                          flexShrink: 0,
                        }}
                      >
                        ✓
                      </span>
                    )}
                    <span
                      style={{
                        fontSize: 12,
                        fontWeight: isSelected ? 600 : 500,
                        color: isSelected ? '#fff' : 'var(--text-primary)',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      {m.name}
                    </span>
                  </div>

                  {/* Right: Actions & Exception Indicators */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0, marginLeft: 12 }}>
                    {/* Exception-only Hardware Warning Triangle */}
                    {(isTightOrOffloaded || isUnsupported) && (
                      <span
                        data-tooltip={warningTooltip}
                        data-tooltip-align="right"
                        title={warningTooltip}
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: '#f59e0b',
                        }}
                      >
                        <svg
                          width="12"
                          height="12"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2.4"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        >
                          <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" />
                          <line x1="12" y1="9" x2="12" y2="13" />
                          <line x1="12" y1="17" x2="12.01" y2="17" />
                        </svg>
                      </span>
                    )}

                    {/* Download Action Glyph (available but not installed) */}
                    {isDownloadable && (
                      <button
                        type="button"
                        onClick={(e) => handleDownloadClick(e, m)}
                        data-tooltip={`Download ${m.name}`}
                        data-tooltip-align="right"
                        style={{
                          width: 20,
                          height: 20,
                          borderRadius: '50%',
                          background: 'rgba(255, 255, 255, 0.06)',
                          border: '1px solid rgba(255, 255, 255, 0.14)',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: 'var(--text-muted)',
                          cursor: 'pointer',
                          padding: 0,
                          transition: 'all 0.15s ease',
                        }}
                        onMouseEnter={e => {
                          e.currentTarget.style.background = 'rgba(59, 130, 246, 0.25)';
                          e.currentTarget.style.borderColor = 'rgba(96, 165, 250, 0.5)';
                          e.currentTarget.style.color = '#93c5fd';
                        }}
                        onMouseLeave={e => {
                          e.currentTarget.style.background = 'rgba(255, 255, 255, 0.06)';
                          e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.14)';
                          e.currentTarget.style.color = 'var(--text-muted)';
                        }}
                      >
                        <svg
                          width="10"
                          height="10"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2.5"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        >
                          <line x1="12" y1="4" x2="12" y2="17" />
                          <polyline points="7 12 12 17 17 12" />
                          <line x1="5" y1="20" x2="19" y2="20" />
                        </svg>
                      </button>
                    )}
                  </div>
                </div>
              );
            })}

            {/* Instructions Submenu Trigger Item (flush left, native desktop popup) */}
            {intakeMode !== 'multi' && (
              <div
                ref={instructionsTriggerRef}
                onClick={() => {
                  if (isInstructionsOpen) {
                    invoke('hide_desktop_submenu').catch(() => {});
                    setIsInstructionsOpen(false);
                  } else {
                    showInstructionsPopup();
                  }
                }}
                onMouseEnter={showInstructionsPopup}
                onMouseLeave={handleInstructionsMouseLeave}
                style={{
                  padding: '6px 8px',
                  borderRadius: 6,
                  background: isInstructionsOpen ? 'rgba(255, 255, 255, 0.08)' : 'transparent',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  cursor: 'pointer',
                  transition: 'background 0.12s ease',
                  userSelect: 'none',
                }}
              >
                <span
                  style={{
                    fontSize: 12,
                    fontWeight: 500,
                    color: isInstructionsOpen ? '#fff' : 'var(--text-primary)',
                  }}
                >
                  Instructions
                </span>

                <svg
                  width="10"
                  height="10"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  style={{ color: 'var(--text-muted)', marginLeft: 8 }}
                >
                  <polyline points="9 18 15 12 9 6" />
                </svg>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
