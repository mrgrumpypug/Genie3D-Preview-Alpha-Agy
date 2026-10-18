import type { CSSProperties } from 'react';

export interface HistoryPreview {
  id: string;
  previewUrl?: string;
  label: string;
  isLoading?: boolean;
  progress?: number;
}

export function ArtifactThumbnail({ artifact, selected, onSelect }: {
  artifact: HistoryPreview; selected: boolean; onSelect: (id: string) => void;
}) {
  return <button type="button" className={`artifact-thumbnail${selected ? ' selected' : ''}${artifact.isLoading ? ' loading' : ''}`}
    aria-label={artifact.label} aria-pressed={selected} data-tooltip={artifact.label}
    onClick={() => onSelect(artifact.id)}
    style={artifact.isLoading ? {
      cursor: 'pointer',
      opacity: selected ? 1 : 0.75,
      border: selected ? '2px solid #38BDF8' : '1px solid rgba(56, 189, 248, 0.4)',
      boxShadow: selected ? '0 0 16px rgba(56, 189, 248, 0.55)' : 'none',
      transition: 'all 0.2s ease',
    } : undefined}>
    {artifact.isLoading ? (
      <div style={{
        width: '100%',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'radial-gradient(circle at center, rgba(56, 189, 248, 0.22), rgba(15, 23, 42, 0.95))',
        borderRadius: 10,
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Animated conic progress ring */}
        <div style={{
          position: 'absolute',
          inset: 0,
          background: `conic-gradient(from 0deg, rgba(56, 189, 248, 0.5) ${(artifact.progress || 0)}%, transparent ${(artifact.progress || 0)}% 100%)`,
          opacity: 0.45,
          maskImage: 'radial-gradient(circle at center, transparent 52%, black 58%)',
          WebkitMaskImage: 'radial-gradient(circle at center, transparent 52%, black 58%)',
        }} />
        <span style={{
          fontSize: 21,
          fontWeight: 800,
          color: '#38BDF8',
          letterSpacing: '-0.5px',
          lineHeight: 1,
          textShadow: '0 0 12px rgba(56, 189, 248, 0.7)',
          zIndex: 2,
        }}>
          {Math.round(artifact.progress ?? 0)}%
        </span>
        <span style={{
          fontSize: 8.5,
          fontWeight: 700,
          color: '#94A3B8',
          textTransform: 'uppercase',
          letterSpacing: '0.6px',
          marginTop: 4,
          zIndex: 2,
        }}>
          Drafting
        </span>
      </div>
    ) : artifact.previewUrl ? (
      <img src={artifact.previewUrl} alt="" draggable={false} />
    ) : (
      <span>◇</span>
    )}
    {selected && <span className="artifact-check" aria-hidden="true" style={{ zIndex: 10 }}>✓</span>}
  </button>;
}

/** The original concept rail, shared with mesh history and source pickers. */
export function GenerationHistoryRail({ artifacts, selectedId, onSelect, label, style }: {
  artifacts: HistoryPreview[]; selectedId: string | null; onSelect: (id: string) => void;
  label: string; style?: CSSProperties;
}) {
  if (!artifacts.length) return null;
  return <div className="generation-history-rail" role="group" aria-label={label} style={style}>
    {artifacts.map(artifact => <ArtifactThumbnail key={artifact.id} artifact={artifact}
      selected={artifact.id === selectedId} onSelect={onSelect} />)}
  </div>;
}
