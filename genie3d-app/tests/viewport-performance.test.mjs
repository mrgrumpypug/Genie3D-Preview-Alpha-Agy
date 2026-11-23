import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const viewportSource = await readFile(
  new URL('../src/components/Viewport3D.tsx', import.meta.url),
  'utf8',
);

test('dense model pointer picking is registered only for legacy sculpt tools', () => {
  assert.match(
    viewportSource,
    /const needsLegacyMeshPicking = sculptMode !== 'none'[\s\S]*fluidEnabled && sculptMode === 'delete'/,
  );
  assert.match(
    viewportSource,
    /onPointerDown=\{needsLegacyMeshPicking \? handlePointerDown : undefined\}/,
  );
  assert.match(
    viewportSource,
    /onPointerMove=\{needsLegacyMeshPicking \? handlePointerMove : undefined\}/,
  );
});

test('display material synchronization is effect-driven rather than per-frame', () => {
  assert.match(
    viewportSource,
    /useEffect\(\(\) => \{\s*if \(!scene\) return;\s*scene\.traverse[\s\S]*get\(\)\.invalidate\(\);\s*\}, \[scene, showTexture, wireframe, get\]\);/,
  );
});
