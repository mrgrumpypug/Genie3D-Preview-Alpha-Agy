import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';

export interface MenuItem {
  label: string;
  shortcut?: string;
  action: () => void;
  checked?: boolean;
}

interface TitleBarMenuProps {
  isOpen: boolean;
  onClose: () => void;
  items: MenuItem[];
}

export const TitleBarMenu: React.FC<TitleBarMenuProps> = ({ isOpen, onClose, items }) => {
  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <div
            style={{ position: 'fixed', inset: 0, zIndex: 900 }}
            onClick={(e) => {
              e.stopPropagation();
              onClose();
            }}
          />
          <motion.div
            initial={{ opacity: 0, y: -2 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -2 }}
            transition={{ duration: 0.1 }}
            style={{
              position: 'absolute',
              top: '100%',
              left: 0,
              background: 'var(--bg-panel)',
              border: '1px solid var(--border)',
              borderRadius: 6,
              padding: '4px',
              zIndex: 1000,
              minWidth: 190,
              boxShadow: '0 8px 24px rgba(0,0,0,0.6)',
            }}
          >
            {items.map((item, idx) => (
              <div
                key={idx}
                className="titlebar-menu-action"
                onClick={(e) => {
                  e.stopPropagation();
                  onClose();
                  item.action();
                }}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '6px 10px',
                  borderRadius: 4,
                  cursor: 'pointer',
                  fontSize: 12,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  {item.checked !== undefined && (
                    <span style={{ width: 12, color: item.checked ? '#38BDF8' : 'transparent', fontSize: 11 }}>
                      ✓
                    </span>
                  )}
                  <span style={{ color: 'var(--text-primary)' }}>{item.label}</span>
                </div>
                {item.shortcut && (
                  <span style={{ color: 'var(--text-dim)', fontSize: 11, marginLeft: 16 }}>
                    {item.shortcut}
                  </span>
                )}
              </div>
            ))}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
};
