import React from 'react';
import { motion } from 'framer-motion';
import { useProjectStore } from '../../store/useProjectStore';

export const CloseGuardModal: React.FC = () => {
  const {
    isCloseGuardOpen,
    closeGuardReason,
    closeCloseGuard,
    pendingCloseAction,
    saveProject,
    projectName,
  } = useProjectStore();

  if (!isCloseGuardOpen) return null;

  const handleSaveAndClose = async () => {
    const success = await saveProject(false);
    if (success) {
      const action = pendingCloseAction;
      closeCloseGuard();
      if (action) action();
    }
  };

  const handleDontSave = () => {
    const action = pendingCloseAction;
    closeCloseGuard();
    if (action) action();
  };

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 9999, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      {/* Backdrop */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={closeCloseGuard}
        style={{
          position: 'absolute',
          inset: 0,
          background: 'rgba(2, 6, 23, 0.65)',
          backdropFilter: 'blur(6px)',
        }}
      />

      {/* Modal Dialog */}
      <motion.div
        initial={{ opacity: 0, scale: 0.94, y: 10 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.94, y: 10 }}
        transition={{ duration: 0.2 }}
        style={{
          position: 'relative',
          width: 440,
          background: 'rgba(15, 23, 42, 0.97)',
          border: '1px solid rgba(59, 130, 246, 0.3)',
          borderRadius: 14,
          padding: '24px 28px',
          boxShadow: '0 24px 50px rgba(0, 0, 0, 0.8), 0 0 25px rgba(59, 130, 246, 0.2)',
          zIndex: 10000,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14, marginBottom: 16 }}>
          <div
            style={{
              width: 38,
              height: 38,
              borderRadius: 10,
              background: 'rgba(245, 158, 11, 0.12)',
              border: '1px solid rgba(245, 158, 11, 0.4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#F59E0B',
              flexShrink: 0,
            }}
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
              <line x1="12" y1="9" x2="12" y2="13" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
          </div>
          <div>
            <h3 style={{ margin: 0, fontSize: 17, fontWeight: 700, color: '#F8FAFC' }}>
              Save changes before closing?
            </h3>
            <p style={{ margin: '6px 0 0 0', fontSize: 13, color: '#94A3B8', lineHeight: 1.5 }}>
              {closeGuardReason || `You have unsaved changes in "${projectName}".`}
            </p>
          </div>
        </div>

        {/* Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 10, marginTop: 22, paddingTop: 14, borderTop: '1px solid rgba(51, 65, 85, 0.4)' }}>
          <button
            type="button"
            onClick={closeCloseGuard}
            style={{
              padding: '8px 16px',
              borderRadius: 8,
              background: 'rgba(30, 41, 59, 0.6)',
              border: '1px solid rgba(51, 65, 85, 0.7)',
              color: '#CBD5E1',
              fontSize: 12,
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            Cancel
          </button>

          <button
            type="button"
            onClick={handleDontSave}
            style={{
              padding: '8px 16px',
              borderRadius: 8,
              background: 'rgba(239, 68, 68, 0.12)',
              border: '1px solid rgba(239, 68, 68, 0.35)',
              color: '#FCA5A5',
              fontSize: 12,
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            Don't Save
          </button>

          <button
            type="button"
            onClick={handleSaveAndClose}
            style={{
              padding: '8px 18px',
              borderRadius: 8,
              background: 'linear-gradient(135deg, #2563EB 0%, #4F46E5 100%)',
              border: 'none',
              color: '#FFFFFF',
              fontSize: 12,
              fontWeight: 600,
              cursor: 'pointer',
              boxShadow: '0 3px 12px rgba(37, 99, 235, 0.45)',
            }}
          >
            Save & Close
          </button>
        </div>
      </motion.div>
    </div>
  );
};
