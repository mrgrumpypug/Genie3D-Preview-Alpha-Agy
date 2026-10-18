import { InferenceSettingsControls, ResolutionSettingsControls, settingsSelectStyle } from './GeometrySettingsControls';
import type { useGenerationSettings } from './useGenerationSettings';

export type PhotoInferenceSettings = { steps: number; guidance: number };
export function FusionSettingsControls({ settings, photos, applyToAll, setApplyToAll, overrides, setOverride, legacy, fusion25, setFusion25 }: {
  settings: ReturnType<typeof useGenerationSettings>;
  photos: { key: string; name: string; preview?: string }[];
  applyToAll: boolean; setApplyToAll: (value: boolean) => void;
  overrides: Record<string, PhotoInferenceSettings>;
  setOverride: (key: string, value: PhotoInferenceSettings) => void;
  legacy: boolean; fusion25: boolean; setFusion25: (value: boolean) => void;
}) {
  return <>
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <strong style={{ fontSize: 14 }}>Genie Fusion Settings</strong>
      <details style={{ position: 'relative' }}>
        <summary aria-label="Settings menu" style={{ cursor: 'pointer', fontSize: 11, color: 'var(--text-muted)' }}>Menu</summary>
        <div style={{ position: 'absolute', right: 0, top: 24, width: 210, zIndex: 5, padding: 12, background: 'var(--bg-panel)', border: '1px solid var(--border)', borderRadius: 8, boxShadow: '0 8px 24px #0008' }}>
          <label style={{ display: 'flex', gap: 8, fontSize: 12 }}><input type="checkbox" checked={settings.rememberSettings} onChange={event => settings.setRememberSettings(event.target.checked)} />Remember my 3D options</label>
        </div>
      </details>
    </div>
    <label style={{ fontSize: 11, color: 'var(--text-muted)', letterSpacing: '.7px' }}>MODEL
      <select aria-label="Fusion shape model" value="2.1" style={{ ...settingsSelectStyle, marginTop: 6 }}><option value="2.1">Hunyuan3D 2.1</option></select>
    </label>
    <ResolutionSettingsControls value={settings.genSettings.octree} onChange={value => settings.handleSliderChange('octree', value)} />
    <div style={{ height: 1, background: 'var(--border)' }} />
    <div style={{ fontSize: 12, fontWeight: 600 }}>Hunyuan generation</div>
    <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, cursor: 'pointer' }}>
      <input type="checkbox" checked={applyToAll} onChange={event => setApplyToAll(event.target.checked)} style={{ accentColor: '#3b82f6' }} />Apply to all images
    </label>
    {applyToAll ? <InferenceSettingsControls value={settings.genSettings} onChange={settings.handleSliderChange} /> :
      photos.map((photo, index) => <details key={photo.key} style={{ border: '1px solid var(--border)', padding: '0 10px', borderRadius: 8 }}>
        <summary style={{ cursor: 'pointer', padding: '10px 0', fontSize: 12 }}>
          {photo.preview && <img src={photo.preview} alt="" style={{ width: 28, height: 28, objectFit: 'contain', verticalAlign: 'middle', margin: '0 8px', borderRadius: 4 }} />}
          Image {index + 1}<span style={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontSize: 10, color: 'var(--text-dim)', marginTop: 4 }}>{photo.name}</span>
        </summary>
        <InferenceSettingsControls value={overrides[photo.key] ?? settings.genSettings} onChange={(field, value) => setOverride(photo.key, { steps: (overrides[photo.key] ?? settings.genSettings).steps, guidance: (overrides[photo.key] ?? settings.genSettings).guidance, [field]: value })} />
      </details>)}
    <div style={{ color: 'var(--text-dim)', fontSize: 11, lineHeight: 1.5 }}>Fusion automatically chooses up to four shape candidates. Image settings apply when that photo is selected; all photos contribute evidence.</div>
    <details>
      <summary style={{ cursor: 'pointer', fontSize: 12, padding: '8px 0' }}>Pipeline options</summary>
      <div style={{ fontSize: 11, color: 'var(--text-dim)', lineHeight: 1.5, marginBottom: 12 }}>Depth Anything 3 estimates cameras and depth from all photos, then Fusion combines compatible surfaces.</div>
      {legacy && <label style={{ display: 'flex', gap: 8, fontSize: 12, marginBottom: 12 }}><input type="checkbox" checked={fusion25} onChange={event => setFusion25(event.target.checked)} />Fusion 2.5 surface transfer</label>}
      <PipelineToggle label="CADFit" description="Fit geometric structure before texturing · up to 10 min" checked={settings.cadfit} onChange={() => settings.setCadfit(value => !value)} />
      <PipelineToggle label="Photo textures" description="Project photo colour onto the reconstructed surface" checked={settings.generateTexture} onChange={() => settings.setGenerateTex(value => !value)} />
    </details>
  </>;
}


function PipelineToggle({ label, description, checked, onChange }: { label: string; description: string; checked: boolean; onChange: () => void }) {
  return <button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={onChange}
    style={{ display: 'flex', gap: 10, alignItems: 'center', width: '100%', padding: 0, marginBottom: 14, background: 'transparent', border: 0, cursor: 'pointer', textAlign: 'left' }}>
    <span aria-hidden="true" style={{ position: 'relative', width: 40, height: 22, borderRadius: 11, flexShrink: 0, background: checked ? 'var(--blue-500)' : 'var(--border)' }}>
      <span style={{ position: 'absolute', top: 3, left: checked ? 21 : 3, width: 16, height: 16, borderRadius: '50%', background: '#fff', transition: 'left .2s' }} />
    </span>
    <span><span style={{ display: 'block', fontSize: 13, color: checked ? 'var(--blue-300)' : 'var(--text-muted)' }}>{label}</span>
      <span style={{ display: 'block', fontSize: 11, lineHeight: 1.4, color: 'var(--text-dim)', marginTop: 2 }}>{description}</span></span>
  </button>;
}
