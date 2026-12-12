import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { resolve } from 'node:path';

registerHooks({
  resolve(specifier, context, next) {
    try {
      return next(specifier, context);
    } catch (error) {
      if (specifier.startsWith('.') && !/\.[a-z]+$/i.test(specifier)) {
        return next(`${specifier}.ts`, context);
      }
      throw error;
    }
  },
});

async function loadGuidanceModules() {
  const { useGuidanceStore } = await import('../src/features/guidance/useGuidanceStore.ts');
  const { FIRST_RUN_TOUR_CARDS, FEATURE_TIP_CARDS, createResetSceneSeriousNotice } = await import(
    '../src/features/guidance/guidanceCatalog.ts'
  );
  return { useGuidanceStore, FIRST_RUN_TOUR_CARDS, FEATURE_TIP_CARDS, createResetSceneSeriousNotice };
}

test('guidance store: first-run tour, skip, restart Guided Use, and dont_show_again persistence', async () => {
  const storeMem = new Map();
  globalThis.localStorage = {
    getItem: (k) => storeMem.get(k) ?? null,
    setItem: (k, v) => storeMem.set(k, String(v)),
    removeItem: (k) => storeMem.delete(k),
  };

  const { useGuidanceStore, FIRST_RUN_TOUR_CARDS, FEATURE_TIP_CARDS, createResetSceneSeriousNotice } =
    await loadGuidanceModules();

  const initial = useGuidanceStore.getState();
  assert.equal(initial.guidedUseEnabled, true);
  assert.equal(initial.hasCompletedFirstRun, false);
  assert.equal(initial.tourStepIndex, 0);

  // Advance and skip tutorial
  initial.advanceTour(FIRST_RUN_TOUR_CARDS.length);
  assert.equal(useGuidanceStore.getState().tourStepIndex, 1);
  useGuidanceStore.getState().skipTutorial();
  assert.equal(useGuidanceStore.getState().hasCompletedFirstRun, true);
  assert.equal(useGuidanceStore.getState().tourStepIndex, 0);

  // Turn Guided Use back on via restartGuidedTour
  useGuidanceStore.getState().restartGuidedTour();
  assert.equal(useGuidanceStore.getState().hasCompletedFirstRun, false);
  assert.equal(useGuidanceStore.getState().guidedUseEnabled, true);

  // Don't show again vs session-only dismiss
  useGuidanceStore.getState().dismissCard('tip-viewport-rail', true);
  useGuidanceStore.getState().dismissCard('tip-viewport-context', false);
  assert.equal(useGuidanceStore.getState().isCardVisible('tip-viewport-rail'), false);
  assert.equal(useGuidanceStore.getState().isCardVisible('tip-viewport-context'), false);
  assert.ok(useGuidanceStore.getState().dismissedForeverIds.includes('tip-viewport-rail'));
  assert.ok(!useGuidanceStore.getState().dismissedForeverIds.includes('tip-viewport-context'));

  // Reset restores all tips
  useGuidanceStore.getState().resetDismissedTips();
  assert.equal(useGuidanceStore.getState().isCardVisible('tip-viewport-rail'), true);

  // Serious timed notice lifecycle
  let confirmed = false;
  const notice = createResetSceneSeriousNotice(() => {
    confirmed = true;
  });
  assert.equal(notice.dismissMode, 'timed_serious');
  assert.ok((notice.timerSeconds ?? 0) >= 3);
  useGuidanceStore.getState().showSeriousNotice(notice);
  assert.equal(useGuidanceStore.getState().activeSeriousNotice?.id, 'serious-reset-scene');
  useGuidanceStore.getState().confirmSeriousNotice();
  assert.equal(confirmed, true);
  assert.equal(useGuidanceStore.getState().activeSeriousNotice, null);

  // Catalog covers both types, placements, and dismiss modes
  const all = [...FIRST_RUN_TOUR_CARDS, ...FEATURE_TIP_CARDS, notice];
  assert.ok(all.some((c) => c.variant === 'graphic'));
  assert.ok(all.some((c) => c.variant === 'video'));
  assert.ok(all.some((c) => c.placement.kind === 'anchored'));
  assert.ok(all.some((c) => c.placement.kind === 'banner'));
  assert.ok(all.some((c) => c.dismissMode === 'skippable'));
  assert.ok(all.some((c) => c.dismissMode === 'dont_show_again'));
  assert.ok(all.some((c) => c.dismissMode === 'timed_serious'));
});

test('guidance design doc exists and covers sizes, ratios, and TBD inventory', () => {
  const doc = readFileSync(resolve('..', 'docs', 'design', 'FLOATING_GUIDANCE_CARDS.md'), 'utf8');
  for (const token of ['mini', 'normal', 'large', 'maxi', 'compact', 'standard', 'square', 'wide', 'timed_serious', 'dont_show_again']) {
    assert.ok(doc.includes(token), `doc missing ${token}`);
  }
});
