import type { CSSProperties, KeyboardEvent } from 'react';
import type { MenuAction, MenuSnapshot } from './modelMenuProtocol';
import { rectOf } from './modelMenuProtocol';

export const menuPanelStyle: CSSProperties = { borderRadius: 16, padding: 6, display: 'flex', flexDirection: 'column', gap: 2, boxSizing: 'border-box' };
const rowStyle: CSSProperties = { minHeight: 44, flexShrink: 0, padding: '6px 8px', border: 0, borderRadius: 11, color: 'var(--text-primary)', background: 'transparent', textAlign: 'left', fontSize: 14, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 11 };
export function menuKeys(event: KeyboardEvent<HTMLElement>, back: () => void) {
  const items = [...event.currentTarget.querySelectorAll<HTMLElement>('[role^="menuitem"]:not(:disabled), .omnibox-popup-action:not(:disabled)')];
  const current = items.indexOf(document.activeElement as HTMLElement);
  let index: number | undefined;
  if (event.key === 'ArrowDown') index = (current + 1) % items.length;
  if (event.key === 'ArrowUp') index = (current - 1 + items.length) % items.length;
  if (event.key === 'Home') index = 0;
  if (event.key === 'End') index = items.length - 1;
  if (index !== undefined) { event.preventDefault(); items[index]?.focus(); }
  if (event.key === 'Escape' || event.key === 'ArrowLeft' || event.key === 'Tab') { event.preventDefault(); event.stopPropagation(); back(); }
}

export function ModelPanel({ snapshot, onAction }: { snapshot: MenuSnapshot; onAction: (action: MenuAction) => void }) {
  const { models: visibleModels, selectedModelId, intakeMode, totalVramGb, instructionsOpen: isInstructionsOpen } = snapshot;
  return <>
            {/* Header: MODEL + Gear Icon (no horizontal divider) */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '4px 8px 6px',
              }}
            >
              <span style={{ fontSize: 10, fontWeight: 700, letterSpacing: '0.08em', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                {intakeMode === 'multi' ? '3D RECONSTRUCTION' : 'MODEL'}
              </span>

              {/* Settings / Gear Icon */}
              <button
                type="button"
                onClick={() => onAction({ type: 'manager', panel: 'model' })}
                aria-label="Manage models"
                className="omnibox-popup-action"
                data-tooltip="Manage models"
                data-tooltip-align="right"
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--text-primary)',
                  cursor: 'pointer',
                  width: 28,
                  height: 28,
                  padding: 0,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  borderRadius: '50%',
                  transition: 'color 0.15s ease, background 0.15s ease',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.color = 'var(--text-primary)';
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.08)';
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.color = 'var(--text-primary)';
                  e.currentTarget.style.background = 'transparent';
                }}
              >
                <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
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
                ? (m.status_message || 'Unsupported GPU capacity or model adapter.')
                : undefined;

              return (
                <div
                  key={m.id}
                  className="omnibox-popup-row"
                  role="menuitemradio" aria-checked={isSelected} tabIndex={0}
                  onClick={() => onAction({ type: 'model', panel: 'model', id: m.id })}
                  onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onAction({ type: 'model', panel: 'model', id: m.id }); } }}
                  style={{
                    padding: '0 8px',
                    minHeight: 44,
                    borderRadius: 11,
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
                    onAction({ type: 'trim', panel: 'model' });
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
                  {/* Shared text inset; selection uses the existing highlight. */}
                  <span
                    style={{
                      fontSize: 14,
                      fontWeight: isSelected ? 600 : 500,
                      color: isSelected ? '#fff' : 'var(--text-primary)',
                      whiteSpace: 'normal',
                      minWidth: 0,
                    }}
                  >
                    {m.name}
                  </span>

                  {/* Right: Actions & Exception Indicators */}
                  <div style={{ display: 'grid', gridTemplateColumns: '20px 28px', alignItems: 'center', justifyItems: 'center', gap: 6, flexShrink: 0, marginLeft: 8 }}>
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
                          gridColumn: 1,
                        }}
                      >
                        <svg
                          width="16"
                          height="16"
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
                        onClick={e => { e.stopPropagation(); onAction({ type: 'download', panel: 'model', id: m.id }); }}
                        aria-label={`Install ${m.name}`}
                        className="omnibox-popup-action"
                        data-tooltip={`Download ${m.name}`}
                        data-tooltip-align="right"
                        style={{
                          width: 28,
                          height: 28,
                          gridColumn: 2,
                          borderRadius: '50%',
                          background: 'rgba(255, 255, 255, 0.06)',
                          border: '1px solid rgba(255, 255, 255, 0.14)',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: 'var(--text-primary)',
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
                          e.currentTarget.style.color = 'var(--text-primary)';
                        }}
                      >
                        <svg
                          width="16"
                          height="16"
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

            {/* Instructions Submenu Trigger Item (same-document glass portal) */}
            {intakeMode === 'single' && (
              <div
                data-menu-trigger="instructions"
                className="omnibox-popup-row"
                role="menuitem"
                tabIndex={0}
                aria-haspopup="menu"
                aria-expanded={isInstructionsOpen}
                onKeyDown={event => {
                  if (event.key === 'Enter' || event.key === ' ' || event.key === 'ArrowRight') {
                    event.preventDefault(); event.stopPropagation();
                    onAction({ type: 'open', panel: 'instructions', anchor: rectOf(event.currentTarget), keyboard: true });
                  }
                }}
                onClick={event => onAction({ type: 'open', panel: 'instructions', anchor: rectOf(event.currentTarget), keyboard: event.detail === 0 })}
                onMouseEnter={event => onAction({ type: 'open', panel: 'instructions', anchor: rectOf(event.currentTarget) })}
                onMouseLeave={() => onAction({ type: 'leave', panel: 'model' })}
                style={{
                  padding: '6px 8px',
                  minHeight: 44,
                  borderRadius: 11,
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
                    fontSize: 14,
                    fontWeight: 500,
                    color: isInstructionsOpen ? '#fff' : 'var(--text-primary)',
                  }}
                >
                  Instructions
                </span>

                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  style={{ color: 'var(--text-muted)', margin: '0 7px 0 8px', flexShrink: 0 }}
                >
                  <polyline points="9 18 15 12 9 6" />
                </svg>
              </div>
            )}

  </>;
}

export function InstructionsPanel({ snapshot, onAction }: { snapshot: MenuSnapshot; onAction: (action: MenuAction) => void }) {
  const open = (element: HTMLElement, keyboard = false) => onAction({ type: 'open', panel: 'view', anchor: rectOf(element), keyboard });
  return <>
    <button data-menu-trigger="view" type="button" className="omnibox-popup-row" role="menuitem" aria-haspopup="menu" aria-expanded={snapshot.viewOpen}
      onMouseEnter={event => open(event.currentTarget)} onClick={event => open(event.currentTarget, event.detail === 0)}
      onKeyDown={event => { if (event.key === 'ArrowRight') { event.preventDefault(); event.stopPropagation(); open(event.currentTarget, true); } }}
      style={{ ...rowStyle, background: snapshot.viewOpen ? 'rgba(255,255,255,.08)' : 'transparent' }}>
      View <span aria-hidden="true" style={{ marginLeft: 'auto' }}>›</span></button>
    <button type="button" className="omnibox-popup-row" role="menuitem" disabled style={{ ...rowStyle, opacity: .35, cursor: 'default' }}>Custom Instructions</button>
  </>;
}

export function ViewPanel({ snapshot, onAction }: { snapshot: MenuSnapshot; onAction: (action: MenuAction) => void }) {
  return <>
    <span style={{ fontSize: 10, fontWeight: 700, letterSpacing: 1, color: 'var(--text-muted)', padding: '2px 8px' }}>VIEW</span>
    {snapshot.options.map(option => <button key={option.id} type="button" className="omnibox-popup-row" role="menuitemradio" aria-checked={snapshot.viewMode === option.id}
      onClick={() => onAction({ type: 'view', panel: 'view', id: option.id })} title={option.desc}
      style={{ ...rowStyle, fontWeight: snapshot.viewMode === option.id ? 600 : 500, background: snapshot.viewMode === option.id ? 'rgba(59,130,246,.14)' : 'transparent' }}>
      {option.label}</button>)}
  </>;
}

export const menuPanels = { model: ModelPanel, instructions: InstructionsPanel, view: ViewPanel };
