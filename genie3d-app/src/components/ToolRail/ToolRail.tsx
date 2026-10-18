import React from 'react';
import { useToolStore } from '../../store/useToolStore';

export const ToolRail: React.FC<{ disabled?: boolean }> = ({ disabled = false }) => {
  const { registeredTools, activeToolId, setActiveTool } = useToolStore();

  const handleToolClick = (toolId: string) => {
    if (disabled) return;
    if (activeToolId === toolId) {
      setActiveTool(null); // Click active tool to toggle off to neutral navigation
    } else {
      setActiveTool(toolId);
    }
  };

  if (registeredTools.length === 0) return null;

  return (
    <div
      role="toolbar"
      aria-label="Tools"
      style={{
        width: 48,
        flexShrink: 0,
        background: 'var(--bg-panel)',
        borderRight: '1px solid var(--border)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        paddingTop: 12,
        paddingBottom: 12,
        gap: 12,
        position: 'relative',
        zIndex: 100,
        pointerEvents: disabled ? 'none' : 'auto',
      }}
    >
      {registeredTools.map(tool => (
        <div key={tool.id} style={{ position: 'relative' }}>
          <button
            data-tool-btn
            className={`btn-icon ${activeToolId === tool.id ? 'active' : ''}`}
            onClick={() => handleToolClick(tool.id)}
            data-tooltip={disabled ? undefined : tool.tooltip}
            disabled={disabled}
            style={{
              fontSize: 16,
              width: 36,
              height: 36,
              padding: 0,
              opacity: disabled ? 0.35 : 1,
              cursor: disabled ? 'not-allowed' : 'pointer',
              transition: 'opacity 0.2s ease',
            }}
          >
            {tool.label}
          </button>
        </div>
      ))}
    </div>
  );
};

export const ToolOptionsBar: React.FC<{ leftControls?: React.ReactNode; emptyHint?: React.ReactNode; children?: React.ReactNode }> = ({ leftControls, emptyHint, children }) => {
  const { registeredTools, activeToolId, activeToolModeId, setActiveToolMode, toolOptions, setToolOption } = useToolStore();
  const tool = registeredTools.find(item => item.id === activeToolId);
  return (
    <div
      role="toolbar"
      aria-label="Active tool settings"
      style={{
        display: 'flex',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: 12,
        padding: '7px 16px',
        flexShrink: 0,
        background: 'var(--bg-panel)',
        borderBottom: '1px solid var(--border)',
        fontSize: 12,
        minHeight: 44,
        boxSizing: 'border-box',
      }}
    >
      {leftControls}
      {!tool && emptyHint}
      {tool?.modes?.map(mode => (
        <button
          key={mode.id}
          className={`btn btn-ghost ${activeToolModeId === mode.id ? 'active' : ''}`}
          aria-pressed={activeToolModeId === mode.id}
          data-tooltip={mode.tooltip}
          onClick={() => setActiveToolMode(mode.id)}
          style={{ padding: '4px 9px', fontSize: 12, display: 'inline-flex', alignItems: 'center', gap: 6 }}
        >
          {mode.icon}
          <span>{mode.label}</span>
        </button>
      ))}
      {tool?.options?.map(option => (
        <label key={option.id} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {option.label}
          <input
            aria-label={option.label}
            type={option.type === 'slider' ? 'range' : option.type === 'toggle' ? 'checkbox' : 'number'}
            min={option.min}
            max={option.max}
            step={option.step}
            checked={option.type === 'toggle' ? Boolean(toolOptions[`${tool.id}:${option.id}`] ?? option.defaultValue) : undefined}
            value={toolOptions[`${tool.id}:${option.id}`] ?? option.defaultValue}
            onChange={event => setToolOption(tool.id, option.id, option.type === 'toggle' ? event.target.checked : Number(event.target.value))}
            style={{ width: 110, accentColor: 'var(--blue-500)' }}
          />
          {option.type !== 'toggle' && (
            <output style={{ minWidth: 30, color: 'var(--text-dim)' }}>
              {toolOptions[`${tool.id}:${option.id}`] ?? option.defaultValue}
            </output>
          )}
        </label>
      ))}
      {children}
    </div>
  );
};
