import { DEFAULTS, GROUPS, FIELDS, validateSettings, parsePreset, serializePreset } from './settings.mjs';
import { createRenderer } from './renderer.mjs';
const $ = id => document.getElementById(id);
const STORAGE = 'genie3d.reference-animation-lab.v1';
const builtins = {
  original: DEFAULTS,
  calm: { ...DEFAULTS, speed: .4, frequency: .65, breathe: .6, hueRange: 20, fade: .18 },
  electric: { ...DEFAULTS, speed: 1.5, frequency: 1.4, hue: 250, hueRange: 60, sizeRange: .7, glow: 6 },
  minimal: { ...DEFAULTS, speed: .6, spacing: 1.4, sizeRange: .25, hueRange: 0, hueDrift: 0, noise: 0, opacity: .55 },
};
let settings = { ...DEFAULTS }, presets = [], savedMessage = '';
try {
  const saved = JSON.parse(localStorage.getItem(STORAGE) || 'null');
  if (saved) {
    settings = validateSettings(saved.draft);
    presets = (Array.isArray(saved.presets) ? saved.presets : []).slice(0, 50).map(p => ({ name: String(p.name).slice(0, 80), settings: validateSettings(p.settings) }));
    savedMessage = 'Restored your last draft.';
  }
} catch { savedMessage = 'Saved browser data could not be loaded. Export presets to keep a portable copy.'; }
function status(message) { $('status').textContent = message; }
function persist(message) {
  try { localStorage.setItem(STORAGE, JSON.stringify({ draft: settings, presets })); if (message) status(message); }
  catch { status('Browser storage is unavailable or full. Export JSON to keep your work.'); }
}
const motion = matchMedia('(prefers-reduced-motion: reduce)');
let playing = !motion.matches, time = 0, last = performance.now(), animationFrame;
function syncPlay() { $('play').textContent = playing ? 'Pause' : 'Play'; $('motion-note').hidden = !motion.matches; }
syncPlay();
motion.addEventListener('change', () => { if (motion.matches) playing = false; syncPlay(); });
const draft = createRenderer($('draft'), () => settings, () => time);
let original = null;
function refresh() {
  for (const [key] of FIELDS) {
    $(`range-${key}`).value = settings[key]; $(`number-${key}`).value = settings[key];
  }
  $('preset').value = Object.keys(builtins).find(key => FIELDS.every(([field]) => settings[field] === builtins[key][field])) || 'custom';
  draft.clear(); draft.repaint();
}
for (const [name, fields] of GROUPS) {
  const group = document.createElement('details'); group.open = true;
  const summary = document.createElement('summary'); summary.textContent = name; group.append(summary);
  for (const [key, label, min, max, step] of fields) {
    const wrapper = document.createElement('div'); wrapper.className = 'control';
    const head = document.createElement('div'); head.className = 'control-head';
    const text = document.createElement('label'); text.htmlFor = `range-${key}`; text.textContent = label;
    const number = document.createElement('input'); number.type = 'number'; number.id = `number-${key}`; number.setAttribute('aria-label', `${label} value`);
    const range = document.createElement('input'); range.type = 'range'; range.id = `range-${key}`;
    for (const input of [number, range]) { input.min = min; input.max = max; input.step = step; input.value = settings[key]; }
    function change(input) {
      const value = input.valueAsNumber;
      if (!Number.isFinite(value) || value < min || value > max) { input.setCustomValidity(`Enter a number between ${min} and ${max}.`); input.reportValidity(); return; }
      input.setCustomValidity(''); settings = { ...settings, [key]: value }; refresh(); persist('Draft saved in this browser.');
    }
    range.addEventListener('input', () => change(range)); number.addEventListener('change', () => change(number));
    head.append(text, number); wrapper.append(head, range); group.append(wrapper);
  }
  $('controls').append(group);
}
function renderPresets() {
  $('saved-list').replaceChildren();
  presets.forEach((preset, index) => {
    const row = document.createElement('div'); row.className = 'saved-item';
    const load = document.createElement('button'); load.textContent = preset.name; load.title = `Load ${preset.name}`;
    load.onclick = () => { settings = { ...preset.settings }; $('preset-name').value = preset.name; refresh(); persist(`Loaded ${preset.name}.`); };
    const remove = document.createElement('button'); remove.textContent = '×'; remove.setAttribute('aria-label', `Delete preset ${preset.name}`);
    remove.onclick = () => { presets.splice(index, 1); renderPresets(); persist('Preset removed. Current draft retained.'); };
    row.append(load, remove); $('saved-list').append(row);
  });
}
$('preset').onchange = () => { settings = { ...builtins[$('preset').value] }; refresh(); persist('Starting point loaded.'); };
$('reset').onclick = () => { settings = { ...DEFAULTS }; refresh(); persist('Original settings restored. Your saved presets are retained.'); };
$('play').onclick = () => { playing = !playing; last = performance.now(); syncPlay(); };
$('restart').onclick = () => { time = 0; last = performance.now(); draft.clear(); original?.clear(); draft.repaint(); original?.repaint(); };
$('step').onclick = () => { playing = false; time += 1 / 60; syncPlay(); draft.repaint(); original?.repaint(); };
$('time').oninput = () => { playing = false; time = Number($('time').value); syncPlay(); draft.clear(); original?.clear(); draft.repaint(); original?.repaint(); };
function layout() {
  const comparing = $('compare').checked;
  $('original-stage').hidden = !comparing; $('stages').classList.toggle('comparing', comparing);
  const size = $('size').value, ratios = { square: 1, wide: 16 / 9, portrait: 9 / 16 };
  const area = document.querySelector('.stage-area').getBoundingClientRect();
  const vertical = matchMedia('(max-width:720px)').matches && comparing;
  const availableWidth = (area.width - (comparing && !vertical ? 12 : 0)) / (comparing && !vertical ? 2 : 1);
  const availableHeight = (area.height - (vertical ? 12 : 0)) / (vertical ? 2 : 1);
  const ratio = ratios[size] || availableWidth / availableHeight;
  const width = Math.min(availableWidth, availableHeight * ratio), height = width / ratio;
  for (const figure of document.querySelectorAll('figure')) { figure.style.width = `${width}px`; figure.style.height = `${height}px`; figure.style.flex = '0 0 auto'; }
}
$('compare').onchange = () => {
  if ($('compare').checked) {
    $('original-stage').hidden = false;
    original = createRenderer($('original'), () => DEFAULTS, () => time);
    draft.clear();
  } else { original?.dispose(); original = null; }
  layout();
};
$('size').onchange = layout;
const layoutObserver = new ResizeObserver(layout); layoutObserver.observe(document.querySelector('.stage-area'));
$('show-label').onchange = () => { document.querySelector('.preview-label').hidden = !$('show-label').checked; };
$('save').onclick = () => {
  const name = $('preset-name').value.trim();
  if (!name) { status('Give this version a name first.'); $('preset-name').focus(); return; }
  if (presets.length >= 50) { status('50 presets saved. Export a copy or remove one before saving another.'); return; }
  presets.push({ name, settings: { ...settings } }); renderPresets(); persist(`Saved ${name}.`);
};
function download(blob, filename) {
  const url = URL.createObjectURL(blob), anchor = document.createElement('a'); anchor.href = url; anchor.download = filename; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
$('export').onclick = () => {
  download(new Blob([serializePreset(settings, $('preset-name').value.trim() || 'My animation')], { type: 'application/json' }), 'genie3d-animation-preset.json');
  status('Preset exported. Keep this file to share or restore the look.');
};
$('import').onclick = () => $('file').click();
$('file').onchange = async () => {
  const file = $('file').files[0]; if (!file) return;
  try {
    if (file.size > 100000) throw Error('Preset file is too large (maximum 100 KB).');
    const next = parsePreset(await file.text()); settings = next; refresh(); persist('Preset imported into your draft.');
  } catch (error) { status(`Import failed: ${error.message}`); }
  finally { $('file').value = ''; }
};
$('snapshot').onclick = () => $('draft').toBlob(blob => { if (blob) { download(blob, 'genie3d-animation.png'); status('Animation frame saved as PNG. Loading text is a preview overlay and is excluded.'); } });
function tick(now) {
  if (playing && !document.hidden) time += Math.min((now - last) / 1000, .1);
  last = now; $('time').max = Math.max(60, Math.ceil(time)); $('time').value = time; $('time-value').textContent = `${time.toFixed(2)}s`;
  const rect = $('draft').getBoundingClientRect(); $('dimensions').textContent = `${Math.round(rect.width)} × ${Math.round(rect.height)}`;
  animationFrame = requestAnimationFrame(tick);
}
refresh(); renderPresets(); layout(); status(savedMessage || 'Original settings loaded. Ready to explore.'); animationFrame = requestAnimationFrame(tick);
window.addEventListener('pagehide', () => { cancelAnimationFrame(animationFrame); draft.dispose(); original?.dispose(); layoutObserver.disconnect(); });
