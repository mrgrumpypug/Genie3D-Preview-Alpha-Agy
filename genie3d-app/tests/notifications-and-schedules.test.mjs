import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';
import { create } from 'zustand';

function compileTs(relativePath) {
  return ts.transpileModule(readFileSync(new URL(relativePath, import.meta.url), 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
}

function loadStores(fetchImpl) {
  const notificationsApi = {};
  vm.runInNewContext(compileTs('../src/features/notifications/notificationsApi.ts'), {
    exports: notificationsApi,
    fetch: fetchImpl,
    Date,
  });

  const schedulesApi = {};
  vm.runInNewContext(compileTs('../src/features/schedules/schedulesApi.ts'), {
    exports: schedulesApi,
    fetch: fetchImpl,
    Date,
  });

  const schedulesStoreModule = {};
  vm.runInNewContext(compileTs('../src/features/schedules/useSchedulesStore.ts'), {
    exports: schedulesStoreModule,
    require: name => (name === 'zustand' ? { create } : schedulesApi),
  });

  const notificationsStoreModule = {};
  vm.runInNewContext(compileTs('../src/features/notifications/useNotificationsStore.ts'), {
    exports: notificationsStoreModule,
    setTimeout,
    clearTimeout,
    require: name => {
      if (name === 'zustand') return { create };
      if (name.includes('notificationsApi')) return notificationsApi;
      if (name.includes('useSchedulesStore')) return schedulesStoreModule;
      return {};
    },
  });

  return {
    notificationsApi,
    schedulesApi,
    useNotificationsStore: notificationsStoreModule.useNotificationsStore,
    useSchedulesStore: schedulesStoreModule.useSchedulesStore,
  };
}

test('normalizeNotificationList handles empty fixture object gracefully', () => {
  const { notificationsApi } = loadStores(async () => ({ ok: true, json: async () => ({}) }));
  const normalized = notificationsApi.normalizeNotificationList({});
  assert.equal(Array.isArray(normalized.items), true);
  assert.equal(normalized.items.length, 0);
  assert.equal(normalized.total, 0);
  assert.equal(normalized.unread_count, 0);
});

test('notifications store refresh, stream events, and read/remove actions', async () => {
  const calls = [];
  const sample = {
    id: 'n1',
    created_at: 1700000000,
    category: 'batch',
    severity: 'success',
    title: 'Batch ready',
    message: '3 completed.',
    read: false,
    read_at: null,
    action_kind: 'open_batch',
    action_target: 'g1',
  };
  const { useNotificationsStore } = loadStores(async (url, init) => {
    calls.push({ url, method: init?.method || 'GET' });
    if (url.endsWith('/n1/read')) return { ok: true, json: async () => ({ ...sample, read: true }) };
    if (url.endsWith('/read-all')) return { ok: true, json: async () => ({ updated: 1, unread_count: 0 }) };
    if (init?.method === 'DELETE') return { ok: true, json: async () => ({ deleted: true, unread_count: 0 }) };
    return { ok: true, json: async () => ({ items: [sample], total: 1, unread_count: 1 }) };
  });

  await useNotificationsStore.getState().refresh();
  assert.equal(useNotificationsStore.getState().items.length, 1);
  assert.equal(useNotificationsStore.getState().unreadCount, 1);

  await useNotificationsStore.getState().markRead('n1');
  assert.equal(useNotificationsStore.getState().unreadCount, 0);
  assert.equal(useNotificationsStore.getState().items[0].read, true);

  useNotificationsStore.getState().applyStreamEvent('notification', {
    item: { ...sample, id: 'n2', read: false, title: 'New item' },
    unread_count: 1,
  });
  assert.equal(useNotificationsStore.getState().items.length, 2);
  assert.equal(useNotificationsStore.getState().unreadCount, 1);

  await useNotificationsStore.getState().remove('n2');
  assert.equal(useNotificationsStore.getState().items.length, 1);
  assert.ok(calls.some(c => c.method === 'POST'));
});

test('schedules formatting and store CRUD actions', async () => {
  const nowMs = new Date(2026, 11, 6, 14, 0, 0).getTime();
  const baseJob = {
    id: 's1',
    name: 'Morning owls',
    kind: 'prompt_batch',
    enabled: true,
    status: 'SCHEDULED',
    recurrence: 'weekly',
    run_at: null,
    time_of_day: '09:00',
    days_of_week: [0, 2],
    next_run_at: Math.floor(nowMs / 1000) + 3600,
    last_run_at: null,
    last_status: '',
    last_error: '',
    last_group_id: null,
    payload: { prompts: [{ prompt: 'Owl', count: 1 }] },
    created_at: 1,
    updated_at: 1,
  };
  const { schedulesApi, useSchedulesStore } = loadStores(async (url, init) => {
    if (url.endsWith('/toggle')) return { ok: true, json: async () => ({ ...baseJob, enabled: false, status: 'PAUSED' }) };
    if (init?.method === 'POST' && url.endsWith('/run-now')) return { ok: true, json: async () => ({ schedule: { ...baseJob, status: 'RUNNING' }, group_id: 'g1' }) };
    if (init?.method === 'POST') return { ok: true, json: async () => baseJob };
    if (init?.method === 'DELETE') return { ok: true, json: async () => ({ deleted: true }) };
    return { ok: true, json: async () => ({ schedules: [baseJob], active_count: 1 }) };
  });

  assert.equal(schedulesApi.formatScheduleMeta(baseJob, nowMs), 'Mon, Wed · 09:00');
  assert.equal(
    schedulesApi.formatScheduleMeta({ ...baseJob, recurrence: 'once', next_run_at: Math.floor(nowMs / 1000) + 3600 }, nowMs),
    'Today · 15:00',
  );
  assert.equal(schedulesApi.formatScheduleMeta({ ...baseJob, status: 'RUNNING' }, nowMs), 'Running');

  await useSchedulesStore.getState().refresh();
  assert.equal(useSchedulesStore.getState().schedules.length, 1);

  const toggled = await useSchedulesStore.getState().toggle('s1', false);
  assert.equal(toggled.status, 'PAUSED');

  await useSchedulesStore.getState().remove('s1');
  assert.equal(useSchedulesStore.getState().schedules.length, 0);
});
