import React from 'react';
import { motion } from 'framer-motion';
import { useProjectStore, type HubNav } from '../../store/useProjectStore';
import { SaveProjectPane } from './panes/SaveProjectPane';
import { ExportConfigPane } from './panes/ExportConfigPane';
import { ExportProgressPane } from './panes/ExportProgressPane';
import { ExportSuccessPane } from './panes/ExportSuccessPane';
import { SendToSlicerPane } from './panes/SendToSlicerPane';
import { SendToPrinterPane } from './panes/SendToPrinterPane';

export const SaveExportHub: React.FC<{
  meshBlobSupplier?: () => Promise<Blob>;
}> = ({ meshBlobSupplier }) => {
  const {
    isHubOpen,
    closeHub,
    hubNav,
    setHubNav,
    isExporting,
    exportResult,
    exportError,
    runExport,
    cancelExport,
    launchSlicerWithExport,
    saveProject,
  } = useProjectStore();

  const handleStartExport = async () => {
    await runExport(hubNav, meshBlobSupplier);
  };

  const handleLaunchSlicer = async () => {
    // Export the actual format supported by the selected slicer.
    const state = useProjectStore.getState();
    const slicer = state.slicers.find(item => item.id === state.selectedSlicerId);
    if (!slicer?.installed || !slicer.path || state.isExporting) return;
    await runExport(slicer.preferred_format, meshBlobSupplier, state.slicerUnits);
    if (!useProjectStore.getState().exportResult) return;
    // 2. Launch external slicer
    await launchSlicerWithExport();
  };

  if (!isHubOpen) return null;

  const is3DExportNav = ['glb', 'stl', 'obj', '3mf', 'fbx', 'ply'].includes(hubNav);

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 900, pointerEvents: 'auto' }}>
      {/* Click-away backdrop without blur */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2 }}
        onClick={closeHub}
        style={{
          position: 'absolute',
          inset: 0,
          background: 'transparent',
        }}
      />

      {/* Centered / Right-docked Hub Container */}
      <motion.div
        initial={{ opacity: 0, scale: 0.97, x: 20 }}
        animate={{ opacity: 1, scale: 1, x: 0 }}
        exit={{ opacity: 0, scale: 0.97, x: 20 }}
        transition={{ duration: 0.25, ease: 'easeOut' }}
        style={{
          position: 'absolute',
          top: 50,
          right: 32,
          bottom: 32,
          width: 'min(780px, calc(100vw - 64px))',
          maxHeight: 'calc(100vh - 82px)',
          background: 'var(--popup-glass-background)',
          backdropFilter: 'var(--popup-glass-filter)',
          WebkitBackdropFilter: 'var(--popup-glass-filter)',
          borderRadius: 16,
          border: '1px solid rgba(59, 130, 246, 0.22)',
          boxShadow: '0 24px 60px rgba(0, 0, 0, 0.8), 0 0 35px rgba(37, 99, 235, 0.15)',
          display: 'flex',
          overflow: 'hidden',
          zIndex: 910,
        }}
      >
        {/* Left Navigation Sidebar */}
        <div
          style={{
            width: 215,
            borderRight: '1px solid rgba(51, 65, 85, 0.5)',
            background: 'rgba(13, 19, 36, 0.7)',
            padding: '24px 12px',
            display: 'flex',
            flexDirection: 'column',
            gap: 22,
            flexShrink: 0,
            userSelect: 'none',
            overflowY: 'auto',
          }}
        >
          {/* Group 1: RECENT */}
          <div>
            <div
              style={{
                fontSize: 10,
                fontWeight: 700,
                color: '#64748B',
                letterSpacing: '0.8px',
                textTransform: 'uppercase',
                padding: '0 10px 8px 10px',
              }}
            >
              Recent
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <button
                type="button"
                onClick={() => setHubNav('save_project')}
                style={navItemStyle(hubNav === 'save_project')}
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z" />
                  <polyline points="17 21 17 13 7 13 7 21" />
                  <polyline points="7 3 7 8 15 8" />
                </svg>
                <span>Save Project</span>
              </button>

              <button
                type="button"
                onClick={() => {
                  setHubNav('save_project_as');
                  saveProject(true);
                }}
                style={navItemStyle(hubNav === 'save_project_as')}
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                </svg>
                <span>Save Project As...</span>
              </button>
            </div>
          </div>

          {/* Group 2: EXPORT 3D */}
          <div>
            <div
              style={{
                fontSize: 10,
                fontWeight: 700,
                color: '#64748B',
                letterSpacing: '0.8px',
                textTransform: 'uppercase',
                padding: '0 10px 8px 10px',
              }}
            >
              Export 3D
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {[
                { id: 'glb', label: 'GLB', sub: 'Recommended' },
                { id: 'stl', label: 'STL', sub: '3D Print' },
                { id: 'obj', label: 'OBJ', sub: 'Universal' },
                { id: '3mf', label: '3MF', sub: 'Print package' },
                { id: 'fbx', label: 'FBX', sub: 'DCC / game engines' },
                { id: 'ply', label: 'PLY', sub: 'Scan / color' },
              ].map((item) => {
                const isActive = hubNav === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setHubNav(item.id as HubNav)}
                    style={{
                      ...navItemStyle(isActive),
                      cursor: 'pointer',
                    }}
                  >
                    <span
                      style={{
                        fontSize: 10.5,
                        fontWeight: 700,
                        letterSpacing: '0.4px',
                        color: isActive ? '#FFFFFF' : '#94A3B8',
                        background: isActive ? 'rgba(59, 130, 246, 0.22)' : 'rgba(148, 163, 184, 0.1)',
                        border: isActive ? '1px solid rgba(96, 165, 250, 0.4)' : '1px solid rgba(148, 163, 184, 0.2)',
                        padding: '1.5px 5px',
                        borderRadius: 4,
                        lineHeight: '13px',
                        display: 'inline-flex',
                        alignItems: 'center',
                      }}
                    >
                      .{item.label}
                    </span>
                    <span style={{ fontSize: 11, color: isActive ? '#93C5FD' : '#64748B', marginLeft: 'auto' }}>
                      • {item.sub}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Group 3: MAKE */}
          <div>
            <div
              style={{
                fontSize: 10,
                fontWeight: 700,
                color: '#64748B',
                letterSpacing: '0.8px',
                textTransform: 'uppercase',
                padding: '0 10px 8px 10px',
              }}
            >
              Make
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <button
                type="button"
                onClick={() => setHubNav('send_to_slicer')}
                style={navItemStyle(hubNav === 'send_to_slicer')}
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polygon points="12 2 2 7 12 12 22 7 12 2" />
                  <polyline points="2 17 12 22 22 17" />
                  <polyline points="2 12 12 17 22 12" />
                </svg>
                <span>Send to Slicer</span>
              </button>
            </div>
          </div>

          {/* Group 4: EXPERIMENTAL */}
          <div>
            <div
              style={{
                padding: '0 10px 8px 10px',
                display: 'flex',
                alignItems: 'center',
              }}
            >
              <span
                style={{
                  fontSize: 9,
                  fontWeight: 700,
                  color: '#FBBF24',
                  letterSpacing: '0.6px',
                  textTransform: 'uppercase',
                  padding: '1px 5px',
                  borderRadius: 4,
                  border: '1px solid rgba(245, 158, 11, 0.5)',
                  background: 'rgba(245, 158, 11, 0.12)',
                  lineHeight: '13px',
                  display: 'inline-block',
                }}
              >
                Experimental
              </span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <button
                type="button"
                onClick={() => setHubNav('send_to_printer')}
                style={navItemStyle(hubNav === 'send_to_printer')}
              >
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polyline points="6 9 6 2 18 2 18 9" />
                  <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" />
                  <rect x="6" y="14" width="12" height="8" />
                </svg>
                <span>Send to Printer</span>
              </button>
            </div>
          </div>
        </div>

        {/* Right Content Pane */}
        <div style={{ flex: 1, minHeight: 0, minWidth: 0, display: 'flex', flexDirection: 'column', position: 'relative', overflow: 'hidden' }}>
          {exportError && <div role="alert" style={{ position: 'absolute', top: 8, left: 16, right: 16, zIndex: 10, padding: 12, borderRadius: 8, background: '#38171e', color: '#fca5a5', border: '1px solid #7f3345' }}>{exportError}</div>}
          {hubNav === 'save_project' || hubNav === 'save_project_as' ? (
            <SaveProjectPane onClose={closeHub} />
          ) : is3DExportNav ? (
            exportResult ? (
              <ExportSuccessPane onDone={closeHub} />
            ) : isExporting ? (
              <ExportProgressPane format={hubNav} onCancel={cancelExport} />
            ) : (
              <ExportConfigPane format={hubNav} onClose={closeHub} onStartExport={handleStartExport} />
            )
          ) : hubNav === 'send_to_slicer' ? (
            <SendToSlicerPane onClose={closeHub} onLaunchSlicer={handleLaunchSlicer} />
          ) : hubNav === 'send_to_printer' ? (
            <SendToPrinterPane onClose={closeHub} />
          ) : null}
        </div>
      </motion.div>
    </div>
  );
};

function navItemStyle(isActive: boolean): React.CSSProperties {
  return {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '8px 12px',
    borderRadius: 8,
    background: isActive
      ? 'linear-gradient(90deg, rgba(37, 99, 235, 0.35) 0%, rgba(99, 102, 241, 0.4) 100%)'
      : 'transparent',
    border: isActive ? '1px solid rgba(96, 165, 250, 0.4)' : '1px solid transparent',
    color: isActive ? '#FFFFFF' : '#94A3B8',
    fontSize: 12,
    fontWeight: isActive ? 600 : 500,
    cursor: 'pointer',
    textAlign: 'left',
    transition: 'all 0.15s ease-out',
    boxShadow: isActive ? '0 2px 10px rgba(37, 99, 235, 0.3)' : 'none',
  };
}

