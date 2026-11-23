// Render before/after using production cubic interpolation at identical scale.
import { registerHooks, createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import assert from 'node:assert/strict';
registerHooks({ resolve(specifier, context, next) {
  try { return next(specifier, context); }
  catch (error) { if (specifier.startsWith('.') && !/\.[a-z]+$/i.test(specifier)) return next(`${specifier}.ts`, context); throw error; }
} });
const { curvePath, flattenCurve } = await import('../../genie3d-app/src/features/cookie-cutter/curves.ts');
const { chromium } = createRequire('C:/Users/filip/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/package.json')('playwright');
const output = resolve(process.argv[2]); mkdirSync(output, { recursive: false });
const before = JSON.parse(readFileSync(resolve(process.argv[3]), 'utf8'));
const after = JSON.parse(readFileSync(resolve(process.argv[4]), 'utf8'));
assert.equal(after.details.paths.length, before.details.paths.length, 'retain every traced stroke');
assert.deepEqual(after.points, before.points, 'detail fairing must retain the outer outline');
let maximumCurveError;
if (process.argv[5]) {
  const centerlines = JSON.parse(readFileSync(resolve(process.argv[5]), 'utf8'));
  const distance = (p, a, b) => { const dx=b[0]-a[0],dy=b[1]-a[1],length=dx*dx+dy*dy,t=length?Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length)):0;return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy); };
  maximumCurveError = 0;
  for (const path of centerlines) {
    const curve = flattenCurve(path.fitted, path.closed, after.curvature, path.corners, .05);
    for (const point of curve) {
      let error=Infinity;for(let i=1;i<path.raw.length;i++)error=Math.min(error,distance(point,path.raw[i-1],path.raw[i]));
      maximumCurveError=Math.max(maximumCurveError,error);
    }
  }
  assert.ok(maximumCurveError <= 2, `rendered curve moved ${maximumCurveError} source pixels`);
}
function svg(design, box = '0 0 1000 1000') {
  const outline = curvePath(design.points, true, design.curvature, design.cornerPoints);
  const paths = design.details.paths.map(path => `<path d="${curvePath(path.points, path.closed, design.curvature, path.corners)}"/>`).join('');
  return `<svg viewBox="${box}" style="width:100%;height:100%"><path d="${outline}" fill="none" stroke="#c59b68" stroke-width="2"/><g fill="none" stroke="#64c8e8" stroke-width="4" stroke-linecap="round" stroke-linejoin="round">${paths}</g></svg>`;
}
const browser = await chromium.launch({ headless: true, channel: 'msedge' });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  for (const [name, box] of [['full', '0 0 1000 1000'], ['eye', '490 90 245 300'], ['cuff-buttons', '390 410 280 300']]) {
    await page.setContent(`<html><body style="margin:0;background:#111620;color:#d9e1eb;font:16px sans-serif"><div style="display:flex;width:1440px;height:1000px">${[[before, 'Before'], [after, 'After']].map(([design, title]) => `<section style="width:720px"><p style="margin:16px">${title}</p><div style="height:940px">${svg(design, box)}</div></section>`).join('')}</div></body></html>`);
    await page.screenshot({ path: join(output, `${name}.png`) });
  }
  writeFileSync(join(output, 'report.json'), JSON.stringify({ production_curve_amount: before.curvature,
    maximum_rendered_curve_error_source_pixels: maximumCurveError,
    before_strokes: before.details.paths.length, after_strokes: after.details.paths.length,
    before_points: before.details.paths.reduce((n, p) => n + p.points.length, 0), after_points: after.details.paths.reduce((n, p) => n + p.points.length, 0) }, null, 2));
} finally { await browser.close(); }
