import { useState } from 'react';
import { isTauri } from '@tauri-apps/api/core';
import { SaveExportDialog } from '../save-export/SaveExportDialog';
import { saveExportNavItemStyle } from '../save-export/saveExportStyles';
import type { CutterSlicer } from './export';
import type { CutterMesh } from './geometry';

export type CutterExportKind = 'json' | 'stl' | '3mf' | 'svg' | 'slicer';
type CutterSaveNav = CutterExportKind | 'project' | 'project_as';
const OPTIONS = [
  { group: 'Save', items: [
    { id: 'project', label: 'Save Project', title: 'Save Project', help: 'Save an editable .genie3d project with its images, outline, impressions and settings.' },
    { id: 'project_as', label: 'Save Project As…', title: 'Save Project As', help: 'Save a separate .genie3d project in a new location.' },
  ] },
  { group: 'Export', items: [
    { id: 'json', label: 'Design JSON', title: 'Save cutter design', help: 'Export the editable outline, impression strokes and dimensions as JSON.' },
    { id: 'stl', label: 'STL', title: 'Export STL', help: 'Export the current print part as a solid mesh in millimetres.' },
    { id: '3mf', label: '3MF', title: 'Export 3MF', help: 'Save the current print part as a millimetre 3D print package.' },
    { id: 'svg', label: 'SVG outline', title: 'Save SVG outline', help: 'Save the cutting boundary and impression lines as a dimensioned vector drawing.' },
  ] },
  { group: 'Make', items: [{ id: 'slicer', label: 'Send to Slicer', title: 'Send to slicer', help: 'Save the current print part and open it in your installed slicer.' }] },
] as const;

export function CutterSaveExport({ projectManaged = false, onSaveProject, initialSaveAs = false, initialExport, name, onNameChange, onNameFocus, mesh, validDesign, designIssue, busy, error, notice, draftStatus, slicers, selectedSlicer, slicerError, onSelectSlicer, onScanSlicers, onExport, onClose }: {
  projectManaged?: boolean; onSaveProject?: (saveAs: boolean) => void; initialSaveAs?: boolean; initialExport?: CutterExportKind;
  name: string; onNameChange: (value: string) => void; onNameFocus?: () => void; mesh?: CutterMesh; validDesign: boolean;
  designIssue: string; busy: string; error: string; notice: string; draftStatus: string;
  slicers: CutterSlicer[]; selectedSlicer: string; slicerError: string;
  onSelectSlicer: (id: string) => void; onScanSlicers: () => void;
  onExport: (kind: CutterExportKind) => void; onClose: () => void;
}) {
  const [nav, setNav] = useState<CutterSaveNav>(initialExport || (projectManaged ? initialSaveAs ? 'project_as' : 'project' : 'json'));
  const option = OPTIONS.flatMap(group => [...group.items]).find(item => item.id === nav)!;
  const needsMesh = nav === 'stl' || nav === '3mf' || nav === 'slicer';
  const desktopOnly = nav === '3mf' || nav === 'slicer';
  const slicer = slicers.find(item => item.id === selectedSlicer);
  const projectSave = nav === 'project' || nav === 'project_as';
  const disabled = !!busy || (!projectSave && !validDesign) || (needsMesh && !mesh) || (desktopOnly && !isTauri()) || (nav === 'slicer' && (!slicer?.installed || !slicer.path));
  return <SaveExportDialog onClose={onClose} navigation={<>{OPTIONS.filter(group => projectManaged || group.group !== 'Save').map(group => <div key={group.group}>
    <div className="cutter-export-group">{group.group}</div>
    <div className="cutter-export-links">{group.items.map(item => <button type="button" key={item.id} aria-current={nav === item.id ? 'page' : undefined}
      style={saveExportNavItemStyle(nav === item.id)} onClick={() => setNav(item.id)}>{item.label}</button>)}</div>
  </div>)}</>}>
    <div className="cutter-export-pane">
      <header className="cutter-export-heading"><div><h2>{option.title}</h2><p>{option.help}</p></div><button type="button" className="btn btn-ghost liquid-glass-btn" aria-label="Close Save & Export" onClick={onClose}>✕</button></header>
      <label className="cutter-field cutter-name">Name<input aria-label="Cutter name" value={name} maxLength={80} disabled={!!busy} onFocus={() => onNameFocus?.()} onChange={event => onNameChange(event.target.value)} /></label>
      {!validDesign && <p role="alert" className="cutter-help">{designIssue}{projectSave ? ' Your editable project can still be saved.' : ''}</p>}
      {needsMesh && mesh && <p className="cutter-help">{mesh.dimensions.map(value => value.toFixed(1)).join(' × ')} mm overall · {mesh.triangles.toLocaleString()} triangles</p>}
      {needsMesh && !mesh && <p role="status" className="cutter-help">{designIssue || 'Fix the outline or dimensions before exporting a printable solid.'} You can still save a valid editable design.</p>}
      {desktopOnly && !isTauri() && <p className="cutter-help">Available in the desktop app.</p>}
      {nav === 'slicer' && <>
        <label className="cutter-field">Slicer<select aria-label="Slicer" value={selectedSlicer} disabled={!!busy} onChange={event => onSelectSlicer(event.target.value)}><option value="">Choose a slicer</option>{slicers.filter(item => item.installed).map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <button type="button" className="btn btn-ghost liquid-glass-btn" disabled={!!busy} onClick={onScanSlicers}>Rescan</button>
        {slicerError && <p role="alert">{slicerError}</p>}
      </>}
      <div className="cutter-export-feedback" aria-live="polite">{error ? <p role="alert">{error}</p> : <p>{busy ? `${busy}…` : notice || draftStatus}</p>}</div>
      <footer className="cutter-export-footer"><button type="button" className="btn btn-ghost liquid-glass-btn" onClick={onClose}>Close</button><button type="button" className="btn btn-primary liquid-glass-btn-primary" disabled={disabled} onClick={() => projectSave ? onSaveProject?.(nav === 'project_as') : onExport(nav as CutterExportKind)}>{nav === 'json' ? 'Save design' : option.title}</button></footer>
    </div>
  </SaveExportDialog>;
}
