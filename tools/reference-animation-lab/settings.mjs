// Frozen development baseline from ReferenceGenerationVisualizer.tsx, 2026-10-29.
export const SOURCE_SHA256 = '4D6BB6ED2E5CFDFBCD3872B63D6AED802A3F52BE7085CEEAECE6CFFC578420E0';
// key, label, min, max, step, default
export const GROUPS = [
  ['Motion', [
    ['speed', 'Playback speed', 0, 3, .05, 1],
    ['frequency', 'Wave frequency', .2, 3, .05, 1],
    ['waveA', 'Diagonal wave', 0, 1, .01, .42],
    ['waveB', 'Cross wave', 0, 1, .01, .36],
    ['waveC', 'Orbit wave', 0, 1, .01, .32],
    ['breathe', 'Breathing', 0, 1, .01, .35],
    ['orbit', 'Orbit travel', 0, .5, .01, .25],
  ]],
  ['Grid & squares', [
    ['spacing', 'Grid spacing', .5, 3, .05, 1],
    ['minSize', 'Minimum size', 0, .4, .01, .08],
    ['sizeRange', 'Size variation', 0, .9, .01, .55],
    ['sizeCurve', 'Peak sharpness', .3, 4, .05, 1.5],
    ['noise', 'Size texture', 0, .3, .01, .08],
    ['roundness', 'Corner rounding', 0, .5, .01, .22],
  ]],
  ['Colour & atmosphere', [
    ['hue', 'Base hue', 0, 360, 1, 225],
    ['hueRange', 'Wave hue shift', 0, 120, 1, 38],
    ['hueDrift', 'Slow hue drift', 0, 90, 1, 15],
    ['saturation', 'Saturation', 0, 100, 1, 70],
    ['lightness', 'Lightness', 10, 75, 1, 50],
    ['opacity', 'Square opacity', .1, 2, .05, 1],
    ['fade', 'Trail clearing', .05, 1, .01, .26],
    ['glow', 'Extra glow', 0, 16, 1, 0],
  ]],
  ['Pointer interaction', [
    ['pointer', 'Pointer strength', 0, 1, .05, 1],
    ['radius', 'Spotlight radius', 50, 400, 5, 210],
    ['pointerSize', 'Pointer size lift', 0, .7, .01, .32],
    ['pointerHue', 'Spotlight hue', 0, 360, 1, 200],
  ]],
];
export const FIELDS = GROUPS.flatMap(([, fields]) => fields);
export const DEFAULTS = Object.freeze(Object.fromEntries(FIELDS.map(([key,,,,, value]) => [key, value])));
export function validateSettings(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error('Expected a settings object.');
  const result = {};
  for (const [key, label, min, max] of FIELDS) {
    const number = value[key];
    if (typeof number !== 'number' || !Number.isFinite(number) || number < min || number > max) {
      throw Error(`${label} must be between ${min} and ${max}.`);
    }
    result[key] = number;
  }
  return result;
}
export function parsePreset(text) {
  const data = JSON.parse(text);
  if (data?.format !== 'genie3d-reference-animation' || data.version !== 1) throw Error('Choose a Genie3D animation preset (version 1).');
  return validateSettings(data.settings);
}
export function serializePreset(settings, name = 'My animation') {
  return JSON.stringify({ format: 'genie3d-reference-animation', version: 1, name,
    sourceSha256: SOURCE_SHA256, settings: validateSettings(settings) }, null, 2);
}
