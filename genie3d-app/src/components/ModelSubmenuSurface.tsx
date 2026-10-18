import React, { useState, useEffect, useRef } from 'react';
import { invoke } from '@tauri-apps/api/core';
import { listen, emit } from '@tauri-apps/api/event';

export interface ViewOption {
  id: string;
  label: string;
  desc?: string;
}

const VIEW_OPTIONS: ViewOption[] = [
  { id: 'auto', label: 'Auto (3/4)', desc: 'Geometric 3/4 reconstruction angle' },
  { id: 'three_quarter', label: 'Front 3/4', desc: 'Controlled 35° front three-quarter view' },
  { id: 'front', label: 'Front', desc: 'Orthographic direct frontal view' },
  { id: 'side', label: 'Side Profile', desc: 'Orthographic lateral profile view' },
  { id: 'rear_three_quarter', label: 'Rear 3/4', desc: 'Controlled 145° rear three-quarter view' },
];

interface SubmenuPayload {
  menu_type: string;
  view_mode?: string;
}

interface PointerPayload {
  menuType?: string;
}

export interface ModelSubmenuSurfaceProps {
  initialMenuType?: string;
}

export const ModelSubmenuSurface: React.FC<ModelSubmenuSurfaceProps> = ({ initialMenuType }) => {
  const initialType = initialMenuType || (window.location.hash.includes('view') ? 'view' : 'instructions');
  const [menuType] = useState<string>(initialType);
  const [viewMode, setViewMode] = useState<string>('auto');
  const [isViewHovered, setIsViewHovered] = useState(false);
  const viewItemRef = useRef<HTMLDivElement>(null);
  const viewGraceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    // Listen for updates from Rust/main window
    const unlistenUpdate = listen<SubmenuPayload>('desktop-submenu:update', (event) => {
      if (event.payload?.view_mode) {
        setViewMode(event.payload.view_mode);
      }
    });

    // Listen for pointer events to bridge cross-window hover transitions
    const unlistenPointerEnter = listen<PointerPayload>('desktop-submenu:pointer-enter', (event) => {
      if (event.payload?.menuType === 'view') {
        if (viewGraceTimerRef.current) {
          clearTimeout(viewGraceTimerRef.current);
          viewGraceTimerRef.current = null;
        }
      }
    });

    const unlistenPointerLeave = listen<PointerPayload>('desktop-submenu:pointer-leave', (event) => {
      if (event.payload?.menuType === 'view') {
        if (viewGraceTimerRef.current) clearTimeout(viewGraceTimerRef.current);
        viewGraceTimerRef.current = setTimeout(() => {
          invoke('hide_desktop_submenu', { menuType: 'view' }).catch(() => {});
        }, 220);
      }
    });

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        if (menuType === 'view') {
          invoke('hide_desktop_submenu', { menuType: 'view' }).catch(() => {});
        } else {
          invoke('hide_desktop_submenu', { menuType: 'instructions' }).catch(() => {});
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);

    return () => {
      unlistenUpdate.then(u => u());
      unlistenPointerEnter.then(u => u());
      unlistenPointerLeave.then(u => u());
      window.removeEventListener('keydown', handleKeyDown);
      if (viewGraceTimerRef.current) clearTimeout(viewGraceTimerRef.current);
    };
  }, [menuType]);

  const handleContainerMouseEnter = () => {
    emit('desktop-submenu:pointer-enter', { menuType }).catch(() => {});
  };

  const handleContainerMouseLeave = () => {
    emit('desktop-submenu:pointer-leave', { menuType }).catch(() => {});
  };

  const handleSelectView = (id: string) => {
    setViewMode(id);
    emit('desktop-submenu:select-view', { viewMode: id }).catch(() => {});
    invoke('hide_desktop_submenu').catch(() => {});
  };

  const handleViewHoverOrClick = () => {
    if (viewGraceTimerRef.current) {
      clearTimeout(viewGraceTimerRef.current);
      viewGraceTimerRef.current = null;
    }
    if (viewItemRef.current) {
      const rect = viewItemRef.current.getBoundingClientRect();
      const anchor = {
        left: rect.left,
        top: rect.top,
        right: rect.right,
        bottom: rect.bottom,
        width: rect.width,
        height: rect.height,
      };
      invoke('show_desktop_submenu', {
        anchor,
        menuType: 'view',
        viewMode,
        callerWindow: 'model-instructions-popup',
        contentWidth: 165,
        contentHeight: 182,
      }).catch(() => {});
    }
  };

  const handleOtherRowMouseEnter = () => {
    // When hovering non-view row, start grace timer to close the view popup
    if (viewGraceTimerRef.current) clearTimeout(viewGraceTimerRef.current);
    viewGraceTimerRef.current = setTimeout(() => {
      invoke('hide_desktop_submenu', { menuType: 'view' }).catch(() => {});
    }, 160);
  };

  return (
    <div
      onMouseEnter={handleContainerMouseEnter}
      onMouseLeave={handleContainerMouseLeave}
      data-desktop-popup="true"
      style={{
        width: '100vw',
        height: '100vh',
        background: 'transparent',
        padding: 0,
        boxSizing: 'border-box',
        overflow: 'hidden',
        userSelect: 'none',
        WebkitUserSelect: 'none',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      <div
        style={{
          width: '100%',
          height: '100%',
          background: '#0C0D16',
          border: '1px solid rgba(255, 255, 255, 0.14)',
          borderRadius: 12,
          padding: '6px',
          display: 'flex',
          flexDirection: 'column',
          gap: 2,
          boxSizing: 'border-box',
        }}
      >
        {menuType === 'instructions' ? (
          <>
            {/* View Submenu Trigger (flush left) */}
            <div
              ref={viewItemRef}
              onClick={handleViewHoverOrClick}
              onMouseEnter={() => {
                setIsViewHovered(true);
                handleViewHoverOrClick();
              }}
              onMouseLeave={() => {
                setIsViewHovered(false);
              }}
              style={{
                padding: '6px 8px',
                borderRadius: 6,
                background: isViewHovered ? 'rgba(255, 255, 255, 0.08)' : 'transparent',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                cursor: 'pointer',
                transition: 'background 0.12s ease',
              }}
            >
              <span style={{ fontSize: 12, fontWeight: 500, color: 'var(--text-primary, #E2E8F0)' }}>
                View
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
                style={{ color: 'var(--text-muted, #64748B)', marginLeft: 8 }}
              >
                <polyline points="9 18 15 12 9 6" />
              </svg>
            </div>

            {/* Custom Instructions (Disabled, flush left) */}
            <div
              onMouseEnter={handleOtherRowMouseEnter}
              style={{
                padding: '6px 8px',
                borderRadius: 6,
                display: 'flex',
                alignItems: 'center',
                color: 'var(--text-dim, #334155)',
                opacity: 0.42,
                cursor: 'not-allowed',
              }}
              title="Custom Instructions (Planned)"
            >
              <span style={{ fontSize: 12, fontWeight: 500 }}>
                Custom Instructions
              </span>
            </div>
          </>
        ) : (
          <>
            {/* Header: VIEW (flush left, symmetrical padding) */}
            <div
              style={{
                height: 18,
                padding: '0 8px',
                fontSize: 10,
                fontWeight: 700,
                letterSpacing: '0.08em',
                color: 'var(--text-muted, #64748B)',
                textTransform: 'uppercase',
                display: 'flex',
                alignItems: 'center',
                boxSizing: 'border-box',
              }}
            >
              VIEW
            </div>

            {/* View Options (flush left, symmetrical padding) */}
            {VIEW_OPTIONS.map(opt => {
              const isSelected = viewMode === opt.id;
              return (
                <div
                  key={opt.id}
                  onClick={() => handleSelectView(opt.id)}
                  title={opt.desc}
                  style={{
                    height: 28,
                    padding: '0 8px',
                    borderRadius: 6,
                    background: isSelected ? 'rgba(59, 130, 246, 0.14)' : 'transparent',
                    display: 'flex',
                    alignItems: 'center',
                    cursor: 'pointer',
                    transition: 'background 0.12s ease',
                    boxSizing: 'border-box',
                  }}
                  onMouseEnter={e => {
                    if (!isSelected) e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)';
                  }}
                  onMouseLeave={e => {
                    if (!isSelected) e.currentTarget.style.background = 'transparent';
                  }}
                >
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
                      color: isSelected ? '#fff' : 'var(--text-primary, #E2E8F0)',
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {opt.label}
                  </span>
                </div>
              );
            })}
          </>
        )}
      </div>
    </div>
  );
};
