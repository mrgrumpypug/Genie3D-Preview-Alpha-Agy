import React from 'react';
import { useProjectStore } from '../../../store/useProjectStore';

interface ExportConfigPaneProps {
  format: string; // 'stl' | 'glb' | 'obj' | '3mf' | 'fbx' | 'ply'
  onClose: () => void;
  onStartExport: () => void;
}

const FORMAT_META: Record<string, { title: string; subtitle: string; icon: React.ReactNode; sizeMb: number }> = {
  stl: {
    title: 'Export STL',
    subtitle: 'Export a watertight mesh in STL format for 3D printing. Optimize and repair your model to ensure the best print results.',
    sizeMb: 24.8,
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M12 2L2 22h20L12 2z" />
      </svg>
    ),
  },
  glb: {
    title: 'Export GLB',
    subtitle: 'Self-contained binary glTF format containing geometry, textures, materials, and hierarchy. Best for web, AR, and modern 3D.',
    sizeMb: 18.2,
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
        <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
        <line x1="12" y1="22.08" x2="12" y2="12" />
      </svg>
    ),
  },
  obj: {
    title: 'Export OBJ',
    subtitle: 'Universal Wavefront polygon geometry file compatible with nearly every 3D modeler, CAD tool, and rendering pipeline.',
    sizeMb: 31.4,
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="16" y1="13" x2="8" y2="13" />
        <line x1="16" y1="17" x2="8" y2="17" />
        <polyline points="10 9 9 9 8 9" />
      </svg>
    ),
  },
  '3mf': {
    title: 'Export 3MF',
    subtitle: '3D printing package containing the current mesh geometry and selected units, ready to open in a slicer.',
    sizeMb: 14.6,
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <polygon points="12 2 2 7 12 12 22 7 12 2" />
        <polyline points="2 17 12 22 22 17" />
        <polyline points="2 12 12 17 22 12" />
      </svg>
    ),
  },
  fbx: {
    title: 'Export FBX',
    subtitle: 'Binary FBX for DCC apps and game engines. Exports static geometry, normals, UVs, vertex colors, and base-color materials with embedded textures. Scene transforms are baked; animation and PBR material channels are not exported.',
    sizeMb: 28.1,
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
        <line x1="9" y1="3" x2="9" y2="21" />
      </svg>
    ),
  },
  ply: {
    title: 'Export PLY',
    subtitle: 'Polygon File Format supporting dense vertex colors, point clouds, scanning coordinates, and surface normals.',
    sizeMb: 26.5,
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <circle cx="12" cy="12" r="1" />
        <circle cx="12" cy="5" r="1" />
        <circle cx="12" cy="19" r="1" />
        <circle cx="5" cy="12" r="1" />
        <circle cx="19" cy="12" r="1" />
        <circle cx="7" cy="7" r="1" />
        <circle cx="17" cy="17" r="1" />
        <circle cx="7" cy="17" r="1" />
        <circle cx="17" cy="7" r="1" />
      </svg>
    ),
  },
};

export const ExportConfigPane: React.FC<ExportConfigPaneProps> = ({ format, onClose, onStartExport }) => {
  const {
    exportFilename,
    exportLocation,
    exportUnits,
    applyTransforms,
    repairMesh,
    autoLevelMesh,
    setExportOption,
    browseExportFolder,
    meshVersions,
  } = useProjectStore();

  const meta = FORMAT_META[format.toLowerCase()] || FORMAT_META.stl;
  const activeMesh = meshVersions.length > 0 ? meshVersions[meshVersions.length - 1] : null;
  const baseMeshBytes = activeMesh?.byteSize ?? (12.5 * 1024 * 1024);

  const estimatedExportMb = React.useMemo(() => {
    const fmt = format.toLowerCase();
    let bytes = baseMeshBytes;

    if (fmt === 'stl') {
      if (activeMesh?.triangleCount) {
        bytes = 84 + activeMesh.triangleCount * 50;
      } else {
        bytes = Math.round(baseMeshBytes * 1.15);
      }
    } else if (fmt === 'glb') {
      bytes = baseMeshBytes;
    } else if (fmt === 'obj') {
      if (activeMesh?.triangleCount && activeMesh?.vertexCount) {
        bytes = activeMesh.vertexCount * 32 + activeMesh.triangleCount * 28;
      } else {
        bytes = Math.round(baseMeshBytes * 1.75);
      }
    } else if (fmt === '3mf') {
      bytes = Math.round(baseMeshBytes * 0.55);
    } else if (fmt === 'fbx') {
      bytes = Math.round(baseMeshBytes * 1.35);
    } else if (fmt === 'ply') {
      bytes = Math.round(baseMeshBytes * 1.1);
    }

    const mb = bytes / (1024 * 1024);
    return mb < 0.1 ? '< 0.1' : mb.toFixed(1);
  }, [format, baseMeshBytes, activeMesh]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', padding: '28px 32px', overflowY: 'auto' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 16, marginBottom: 26 }}>
        <div
          style={{
            width: 44,
            height: 44,
            borderRadius: 12,
            background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.2), rgba(79, 70, 229, 0.3))',
            border: '1px solid rgba(59, 130, 246, 0.35)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#60A5FA',
            flexShrink: 0,
          }}
        >
          {meta.icon}
        </div>
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, color: '#F8FAFC', margin: 0, letterSpacing: '-0.3px' }}>
            {meta.title}
          </h2>
          <p style={{ fontSize: 13, color: '#94A3B8', marginTop: 4, lineHeight: 1.45, maxWidth: 520 }}>
            {meta.subtitle}
          </p>
        </div>
      </div>

      {/* Form Fields */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 18, marginBottom: 28 }}>
        {/* Filename */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
          <label style={{ width: 110, fontSize: 13, color: '#94A3B8', fontWeight: 500, flexShrink: 0 }}>
            Filename
          </label>
          <div style={{ flex: 1 }}>
            <input
              type="text"
              value={exportFilename}
              onChange={(e) => setExportOption('exportFilename', e.target.value)}
              style={{
                width: '100%',
                padding: '9px 14px',
                borderRadius: 8,
                background: 'rgba(15, 23, 42, 0.65)',
                border: '1px solid rgba(51, 65, 85, 0.8)',
                color: '#F8FAFC',
                fontSize: 13,
                outline: 'none',
              }}
              onFocus={(e) => (e.currentTarget.style.borderColor = '#3B82F6')}
              onBlur={(e) => (e.currentTarget.style.borderColor = 'rgba(51, 65, 85, 0.8)')}
            />
          </div>
        </div>

        {/* Export Location */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
          <label style={{ width: 110, fontSize: 13, color: '#94A3B8', fontWeight: 500, flexShrink: 0 }}>
            Export location
          </label>
          <div
            onClick={browseExportFolder}
            style={{
              flex: 1,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '8px 14px',
              borderRadius: 8,
              background: 'rgba(15, 23, 42, 0.65)',
              border: '1px solid rgba(51, 65, 85, 0.8)',
              color: '#CBD5E1',
              fontSize: 13,
              cursor: 'pointer',
              userSelect: 'none',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" strokeWidth="2">
                <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
              </svg>
              <span>{exportLocation}</span>
            </div>
            <button
              type="button"
              data-tooltip="Browse Folder"
              style={{
                background: 'transparent',
                border: 'none',
                color: '#94A3B8',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                padding: '2px 4px',
              }}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M3 7v10a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-6l-2-2H5a2 2 0 0 0-2 2z" />
              </svg>
            </button>
          </div>
        </div>

        {/* Units dropdown */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
          <label style={{ width: 110, fontSize: 13, color: '#94A3B8', fontWeight: 500, flexShrink: 0 }}>
            Units
          </label>
          <div style={{ flex: 1 }}>
            <select
              value={exportUnits}
              onChange={(e) => setExportOption('exportUnits', e.target.value as any)}
              style={{
                width: '100%',
                padding: '9px 14px',
                borderRadius: 8,
                background: 'rgba(15, 23, 42, 0.85)',
                border: '1px solid rgba(51, 65, 85, 0.8)',
                color: '#F8FAFC',
                fontSize: 13,
                outline: 'none',
                cursor: 'pointer',
              }}
            >
              <option value="mm">mm (millimeters)</option>
              <option value="cm">cm (centimeters)</option>
              <option value="m">m (meters)</option>
              <option value="in">in (inches)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Checkbox Options */}
      {format.toLowerCase() !== 'fbx' && <div style={{ display: 'flex', flexDirection: 'column', gap: 14, marginBottom: 24 }}>
        <label style={{ display: 'flex', alignItems: 'flex-start', gap: 12, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={applyTransforms}
            onChange={(e) => setExportOption('applyTransforms', e.target.checked)}
            style={{ width: 16, height: 16, marginTop: 2, accentColor: '#3B82F6', cursor: 'pointer' }}
          />
          <div>
            <div style={{ fontSize: 13, fontWeight: 500, color: '#F1F5F9' }}>Apply transforms</div>
            <div style={{ fontSize: 12, color: '#64748B', marginTop: 2 }}>Include position, rotation, and scale</div>
          </div>
        </label>

        <label style={{ display: 'flex', alignItems: 'flex-start', gap: 12, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={repairMesh}
            onChange={(e) => setExportOption('repairMesh', e.target.checked)}
            style={{ width: 16, height: 16, marginTop: 2, accentColor: '#3B82F6', cursor: 'pointer' }}
          />
          <div>
            <div style={{ fontSize: 13, fontWeight: 500, color: '#F1F5F9' }}>Repair mesh before export</div>
            <div style={{ fontSize: 12, color: '#64748B', marginTop: 2 }}>
              Automatically fix non-manifold geometry and close small holes
            </div>
          </div>
        </label>

        <label style={{ display: 'flex', alignItems: 'flex-start', gap: 12, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={autoLevelMesh}
            onChange={(e) => setExportOption('autoLevelMesh', e.target.checked)}
            style={{ width: 16, height: 16, marginTop: 2, accentColor: '#3B82F6', cursor: 'pointer' }}
          />
          <div>
            <div style={{ fontSize: 13, fontWeight: 500, color: '#F1F5F9' }}>Auto-level to build plate</div>
            <div style={{ fontSize: 12, color: '#64748B', marginTop: 2 }}>
              Align model base flat to the print bed and correct camera pitch tilt
            </div>
          </div>
        </label>
      </div>}
      {/* Estimated Size */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '12px 16px', background: 'rgba(15, 23, 42, 0.45)', borderRadius: 10, border: '1px solid rgba(51, 65, 85, 0.4)', marginBottom: 24 }}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" strokeWidth="2">
          <circle cx="12" cy="12" r="10" />
          <line x1="12" y1="16" x2="12" y2="12" />
          <line x1="12" y1="8" x2="12.01" y2="8" />
        </svg>
        <span style={{ fontSize: 13, color: '#94A3B8' }}>Estimated size</span>
        <span style={{ fontSize: 13, fontWeight: 700, color: '#F8FAFC' }}>{estimatedExportMb} MB</span>
        <span style={{ fontSize: 12, color: '#64748B', marginLeft: 8 }}>{format.toLowerCase() === 'fbx' ? '(Includes embedded base-color textures)' : '(May vary after mesh repair)'}</span>
      </div>

      <div style={{ flex: 1 }} />

      {/* Bottom Actions */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 14, paddingTop: 16 }}>
        <button
          type="button"
          onClick={onClose}
          style={{
            padding: '10px 22px',
            borderRadius: 9,
            background: 'rgba(30, 41, 59, 0.6)',
            border: '1px solid rgba(51, 65, 85, 0.8)',
            color: '#CBD5E1',
            fontSize: 13,
            fontWeight: 500,
            cursor: 'pointer',
          }}
          onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(51, 65, 85, 0.7)')}
          onMouseLeave={(e) => (e.currentTarget.style.background = 'rgba(30, 41, 59, 0.6)')}
        >
          Cancel
        </button>

        <button
          type="button"
          onClick={onStartExport}
          style={{
            padding: '10px 28px',
            borderRadius: 9,
            background: 'linear-gradient(135deg, #2563EB 0%, #4F46E5 100%)',
            border: 'none',
            color: '#FFFFFF',
            fontSize: 13,
            fontWeight: 600,
            cursor: 'pointer',
            boxShadow: '0 4px 16px rgba(37, 99, 235, 0.45)',
          }}
          onMouseEnter={(e) => (e.currentTarget.style.boxShadow = '0 6px 22px rgba(37, 99, 235, 0.65)')}
          onMouseLeave={(e) => (e.currentTarget.style.boxShadow = '0 4px 16px rgba(37, 99, 235, 0.45)')}
        >
          {meta.title}
        </button>
      </div>
    </div>
  );
};
