import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';
import { webcrypto } from 'node:crypto';

const compile = path => ts.transpileModule(readFileSync(new URL(path, import.meta.url), 'utf8'), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX },
}).outputText;
const api = {};
vm.runInNewContext(compile('../src/features/batch/batchApi.ts'), { exports: api });
const model = {};
vm.runInNewContext(compile('../src/features/batch/batchReviewModel.ts'), { exports: model, crypto: webcrypto, require: () => api });
function callback(path, name, context) {
  const source = readFileSync(new URL(path, import.meta.url), 'utf8');
  const ast = ts.createSourceFile(path, source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  let declaration;
  function visit(node) { if (ts.isVariableDeclaration(node) && node.name.getText(ast) === name) declaration = node; ts.forEachChild(node, visit); }
  visit(ast); assert.ok(declaration, name);
  const code = ts.transpileModule(`globalThis.handler = ${declaration.initializer.getText(ast)}`, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText;
  const sandbox = { useCallback: fn => fn, ...context };
  vm.runInNewContext(code, sandbox); sandbox[name] = sandbox.handler; return sandbox.handler;
}
const file = name => new File(['test'], name, { type: 'image/png', lastModified: 3 });

test('thousands of review images keep original File references and no decoded bytes', () => {
  const files = Array.from({ length: 5000 }, (_, i) => file(`${i}.png`));
  const draft = model.createBatchReview(files);
  assert.equal(draft.images.length, 5000);
  assert.equal(draft.images[4980].file, files[4980]);
  assert.equal(new Set(draft.images.map(item => item.id)).size, 5000);
  assert.equal(draft.mode, 'tandem'); assert.equal(draft.groupId, null);
  draft.images[3].included = false;
  assert.equal(model.batchReviewCount(draft), 4999);
  assert.equal(draft.images.slice(48, 96).length, model.REVIEW_PAGE_SIZE);
  assert.equal(model.validateBatchReview(draft), '');
  assert.equal(model.stageBatchImages([], files).files.length, 5000, 'batch intake must not inherit the 20-view limit');
  const nested = [file('photo.png'), file('photo.png')];
  Object.defineProperty(nested[0], 'webkitRelativePath', { value: 'a/photo.png' });
  Object.defineProperty(nested[1], 'webkitRelativePath', { value: 'b/photo.png' });
  assert.equal(model.stageBatchImages([], nested).files.length, 2);
  assert.equal(model.stageBatchImages(nested, nested).files.length, 2);
});

test('prompt repetitions remain separate definitions and edited counts validate before submission', () => {
  const draft = model.createBatchReview('3 | A brass compass\nA robot');
  assert.equal(model.batchReviewCount(draft), 4);
  assert.equal(draft.prompts[0].prompt, 'A brass compass');
  draft.prompts[1].count = 5;
  assert.equal(model.batchReviewCount(draft), 8);
  draft.prompts[0].count = 1.5; assert.match(model.validateBatchReview(draft), /variations/);
  draft.prompts[0].count = 1; draft.prompts[1].prompt = ' '; assert.match(model.validateBatchReview(draft), /text/);
  const next = model.createBatchReview([file('source.png')]);
  next.settings.steps = 10; assert.equal(draft.settings.steps, 40, 'settings snapshots must not share objects');
});

test('Batch omnibox prompt routes to review without entering interactive generation', () => {
  const routes = [];
  const context = { prompt: 'A robot', isGeneratingConcept: false, batchSelected: true,
    onBatchPromptSubmit: prompt => routes.push(['batch', prompt]), onPromptSubmit: () => routes.push(['single']),
    selectedModelId: 'flux2-klein-4b', viewMode: 'auto', enable3DOptimizer: true };
  callback('../src/components/DropZone.tsx', 'handleSubmitPrompt', context)();
  assert.deepEqual(routes, [['batch', 'A robot']]);
  callback('../src/components/DropZone.tsx', 'handleSubmitPrompt', { ...context, batchSelected: false })();
  assert.deepEqual(routes[1], ['single']);
});

test('Batch paste/picker intake stages until explicit Proceed and bypasses single-object naming', async () => {
  const files = [file('pasted.png')]; let staged = [], opened = 0;
  await callback('../src/components/DropZone.tsx', 'stageImages', {
    isGeneratingConcept: false, batchSelected: true, onOpenBatch: () => { opened++; },
    stageBatchImages: model.stageBatchImages,
    setIntakeError() {}, setStagedFiles: update => { staged = update(staged); },
    setPendingIntake() { assert.fail('must not stage camera views'); },
  })(files);
  assert.equal(staged[0], files[0]); assert.equal(opened, 0);
  callback('../src/components/DropZone.tsx', 'handleContinueImages', {
    pendingIntake: 0, batchSelected: true, stagedFiles: staged,
    handleProcessFile: undefined, onMultipleImages: undefined, multiViewModelId: 'unused',
    setStagedFiles: undefined,
    onOpenBatch: value => { assert.equal(value, staged); opened++; },
  })();
  assert.equal(opened, 1);
  const source = readFileSync(new URL('../src/components/DropZone.tsx', import.meta.url), 'utf8');
  const ast = ts.createSourceFile('DropZone.tsx', source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  let naming;
  function visit(node) {
    if (ts.isCallExpression(node) && node.expression.getText(ast) === 'useEffect' && node.arguments[0]?.getText(ast).includes('store.projectFilePath')) naming = node.arguments[0];
    ts.forEachChild(node, visit);
  }
  visit(ast); assert.ok(naming);
  const sandbox = { batchSelected: true, useProjectStore: { getState() { assert.fail('batch must not inspect or rename the editor project'); } } };
  vm.runInNewContext(`(${naming.getText(ast)})()`, sandbox);
});

function submission(draft, extras = {}) {
  const calls = [], notices = [], importing = { current: false }; let current = draft, refresh = 0;
  const start = callback('../src/features/batch/BatchReviewWorkspace.tsx', 'start', {
    draft, importing, validateBatchReview: model.validateBatchReview, controllerRef: { current: null }, AbortController,
    setBusy() {}, setError: value => { if (value) calls.push(['error', value]); }, setCopyStatus() {}, setGroup() {}, setRevision() {},
    change: update => { current = update(current); }, refreshProjects: async () => { refresh++; }, onNotify: value => notices.push(value),
    batchRequest: async (path, init) => {
      calls.push([path, init?.body ? JSON.parse(init.body) : init?.method]);
      if (!path) return { id: 'batch-id', total: 0, status: 'DRAFT' };
      if (path.includes('?')) return { total: 2 };
      return {};
    },
    uploadBatchImages: async (id, files, progress) => { calls.push(['files', files.map(file => file.name)]); for (let i = 0; i < files.length; i++) progress(i + 1); return { accepted: files.length, rejected: [] }; },
    ...extras,
  });
  return { start, calls, notices, importing, current: () => current, refreshed: () => refresh };
}

test('Start snapshots shared settings and only included files, then starts after copying', async () => {
  const draft = model.createBatchReview([file('a.png'), file('excluded.png'), file('b.png')]);
  draft.images[1].included = false; draft.settings.cadfit = true; draft.settings.steps = 10;
  draft.images.forEach(item => { item.preparedFile = item.file; });
  const run = submission(draft);
  assert.equal(run.calls.length, 0, 'draft review must not perform IO');
  await run.start();
  assert.deepEqual(run.calls.find(row => row[0] === 'files')[1], ['a.png', 'b.png']);
  assert.equal(run.calls[0][1].settings.steps, 10); assert.equal(run.calls[0][1].settings.cadfit, true);
  assert.equal(run.calls.at(-1)[0], '/batch-id/start');
  assert.equal(run.current().copyCursor, 2); assert.equal(run.current().groupId, 'batch-id');
  assert.equal(run.refreshed(), 1);
});

test('prompt start serializes per-prompt counts without uploading files', async () => {
  const draft = model.createBatchReview('2 | Compass\n4 | Robot');
  const run = submission(draft); await run.start();
  assert.deepEqual(run.calls[0][1].prompts, [{ prompt: 'Compass', count: 2 }, { prompt: 'Robot', count: 4 }]);
  assert.equal(run.calls.some(row => row[0] === 'files'), false);
});

test('Start cannot create a group until included subjects have been prepared', async () => {
  const run = submission(model.createBatchReview([file('unprepared.png')]));
  await run.start();
  assert.equal(run.calls.length, 1);
  assert.match(run.calls[0][1], /subject selection/);
  assert.equal(run.current().groupId, null);
});

const preparationModule = {};
vm.runInNewContext(compile('../src/features/batch/batchSubjectPreparation.ts'), {
  exports: preparationModule, AbortController, require: () => ({}),
});
const settle = async () => { for (let i = 0; i < 35; i++) await Promise.resolve(); };
test('subject preparation is serial, saves before publishing, continues failures and retries', async () => {
  let images = model.createBatchReview([file('a.png'), file('bad.png'), file('c.png')]).images;
  const requests = [], writes = []; let fail = true;
  const queue = new preparationModule.BatchSubjectPreparation('draft', (id, patch) => {
    images = images.map(item => item.id === id ? { ...item, ...patch } : item);
    queue.sync(images, true);
  }, source => new Promise((resolve, reject) => requests.push({ source, resolve, reject })), async (id, selected) => {
    writes.push(id); if (fail && selected.name === 'bad.png') throw new Error('Invalid subject');
    return new File([selected], `disk-${selected.name}`);
  });
  queue.sync(images, true); assert.equal(requests.length, 1);
  requests[0].resolve(requests[0].source); await settle();
  assert.equal(images[0].selectionStatus, 'ready'); assert.equal(images[0].preparedFile.name, 'disk-a.png');
  assert.equal(requests.length, 2);
  requests[1].resolve(requests[1].source); await settle();
  assert.match(images[1].selectionError, /Invalid subject/); assert.equal(requests.length, 3);
  requests[2].resolve(requests[2].source); await settle();
  assert.equal(images[2].selectionStatus, 'ready');
  fail = false; queue.retry(images[1].id); assert.equal(requests.length, 4);
  requests[3].resolve(requests[3].source); await settle();
  assert.ok(images.every(item => item.preparedFile)); assert.equal(writes.length, 4);
  queue.retry(images[0].id);
  assert.equal(images[0].preparedFile, undefined, 'Auto Select must clear a completed cutout before preparing again');
  assert.equal(requests.length, 5);
  requests[4].resolve(requests[4].source); await settle();
  assert.equal(images[0].selectionStatus, 'ready');
  await queue.dispose();
});

test('Back pauses new preparation starts and reopening continues; dispose suppresses late result', async () => {
  let images = model.createBatchReview([file('a.png'), file('b.png')]).images;
  const requests = [];
  const queue = new preparationModule.BatchSubjectPreparation('draft', (id, patch) => {
    images = images.map(item => item.id === id ? { ...item, ...patch } : item);
  }, (source, signal) => new Promise(resolve => requests.push({ source, signal, resolve })), async (_id, selected) => selected);
  queue.sync(images, true); queue.sync(images, false);
  requests[0].resolve(requests[0].source); await settle();
  assert.equal(requests.length, 1); assert.ok(images[0].preparedFile);
  queue.sync(images, true); assert.equal(requests.length, 2);
  const disposed = queue.dispose(); assert.equal(requests[1].signal.aborted, true);
  requests[1].resolve(requests[1].source); await disposed;
  assert.equal(images[1].preparedFile, undefined);
});

test('resource refusal pauses new subject requests until failed image is excluded', async () => {
  let images = model.createBatchReview([file('a.png'), file('b.png')]).images;
  const requests = [];
  const queue = new preparationModule.BatchSubjectPreparation('draft', (id, patch) => {
    images = images.map(item => item.id === id ? { ...item, ...patch } : item);
    queue.sync(images, true);
  }, source => new Promise((resolve, reject) => requests.push({ source, resolve, reject })), async (_id, selected) => selected);
  queue.sync(images, true);
  requests[0].reject(new Error('Subject selection failed (409).')); await settle();
  assert.equal(requests.length, 1); assert.match(images[0].selectionError, /Preparation paused/);
  images[0].included = false; queue.sync(images, true);
  assert.equal(requests.length, 2);
  requests[1].resolve(requests[1].source); await settle(); await queue.dispose();
});

test('prepared upload sends both original and selected subject without changing original reference', async () => {
  const bodies = [], uploadApi = {};
  vm.runInNewContext(compile('../src/features/batch/batchApi.ts'), {
    exports: uploadApi, FormData,
    fetch: async (_url, init) => { bodies.push(init.body); return { ok: true, json: async () => ({ id: 'item' }) }; },
  });
  const original = file('original.png'), cutout = file('cutout.png');
  await uploadApi.uploadBatchImages('id', [original], () => {}, new AbortController().signal, new Map([[original, cutout]]));
  assert.equal(await bodies[0].get('image').text(), await original.text());
  assert.equal(bodies[0].get('prepared').name, 'subject.png');
});

test('double start is reserved synchronously and an upload failure retains the saved group/cursor', async () => {
  let release; const gate = new Promise(resolve => { release = resolve; });
  const draft = model.createBatchReview([file('a.png'), file('b.png')]);
  draft.images.forEach(item => { item.preparedFile = item.file; });
  const run = submission(draft, { uploadBatchImages: async (_id, _files, progress) => { progress(1); await gate; throw new Error('Connection interrupted'); } });
  const first = run.start(); await Promise.resolve(); await run.start();
  assert.equal(run.calls.filter(row => row[0] === '').length, 1);
  release(); await first;
  assert.equal(run.current().groupId, 'batch-id'); assert.equal(run.current().copyCursor, 1);
  assert.equal(run.calls.some(row => row[0] === '/batch-id/start'), false);
  assert.match(run.calls.at(-1)[1], /Connection interrupted/);
});

test('queue controls use the existing cancel/resume/retry APIs and refresh errors visibly', async () => {
  for (const command of ['cancel', 'resume', 'retry']) {
    const calls = []; let refreshed = 0;
    const action = callback('../src/features/batch/BatchReviewWorkspace.tsx', 'action', {
      draft: { groupId: 'stable-id' }, importing: { current: false }, setBusy() {}, setError() {}, setRevision() { refreshed++; },
      batchRequest: async (...args) => calls.push(args),
    });
    await action(command); assert.equal(calls[0][0], `/stable-id/${command}`); assert.equal(refreshed, 1);
  }
  const errors = [], reserved = { current: false };
  await callback('../src/features/batch/BatchReviewWorkspace.tsx', 'action', {
    draft: { groupId: 'stable-id' }, importing: reserved, setBusy() {}, setError: message => errors.push(message),
    setRevision() { assert.fail('failed action must not claim a refresh'); }, batchRequest: async () => { throw new Error('Offline'); },
  })('retry');
  assert.match(errors.at(-1), /Offline/); assert.equal(reserved.current, false);
});

test('live queue polling requests one page, retains progress and emits a resource toast once', async () => {
  const paths = [], groups = [], messages = [], controller = new AbortController();
  const value = { id: 'stable', status: 'WAITING', message: 'Waiting for free GPU memory', total: 5000,
    items: [{ id: 'item', status: 'RUNNING', stage: 'Isolating subject', progress: .12, attempt: 1 }] };
  const poll = callback('../src/features/batch/BatchReviewWorkspace.tsx', 'poll', {
    controller, draft: { groupId: 'stable' }, page: 3, REVIEW_PAGE_SIZE: 48, timer: undefined,
    batchRequest: async path => { paths.push(path); return value; }, setGroup: group => groups.push(group),
    lastMessage: { current: '' }, onNotify: (...args) => messages.push(args), setError() { assert.fail('poll must succeed'); },
    setTimeout: () => 1,
  });
  await poll(); await poll();
  assert.equal(paths[0], '/stable?offset=144&limit=48'); assert.equal(groups[0], value);
  assert.equal(groups[0].items[0].progress, .12); assert.equal(messages.length, 1); assert.equal(messages[0][1], true);
});

test('thumbnail decode queue admits at most two bitmaps and revokes URLs after unmount', async () => {
  const exports = {}, cleanup = [], requests = [], revoked = [];
  const jsx = (type, props) => ({ type, props });
  vm.runInNewContext(compile('../src/features/batch/BatchReviewPreview.tsx'), {
    exports, URL: { revokeObjectURL: value => revoked.push(value) },
    require: name => name === 'react' ? { useState: value => [value, () => {}], useRef: () => ({ current: null }), useEffect: fn => cleanup.push(fn()) }
      : name === 'react/jsx-runtime' ? { jsx, jsxs: jsx }
      : { createReviewPreview: () => new Promise(resolve => requests.push(resolve)) },
  });
  for (let i = 0; i < 8; i++) exports.BatchReviewThumbnail({ file: file(`${i}.png`), label: 'Image' });
  assert.equal(requests.length, 2);
  cleanup.forEach(fn => fn());
  requests[0]({ url: 'blob:a' }); requests[1]({ url: 'blob:b' });
  for (let i = 0; i < 20; i++) await Promise.resolve();
  assert.deepEqual(revoked.sort(), ['blob:a', 'blob:b']);
  assert.equal(requests.length, 2, 'unmounted queued tasks must not decode');
});


test('manual selection runs next after current request, ahead of the remaining dataset', async () => {
  let images = model.createBatchReview([file('a.jpg'), file('b.jpg'), file('c.jpg'), file('d.jpg')]).images;
  const requests = [];
  const queue = new preparationModule.BatchSubjectPreparation('priority', (id, patch) => {
    images = images.map(item => item.id === id ? { ...item, ...patch } : item);
    queue.sync(images, true);
  }, (source, _signal, force) => new Promise(resolve => requests.push({ source, force, resolve })), async (_id, selected) => selected);
  queue.sync(images, true);
  queue.retry(images[3].id);
  assert.equal(requests.length, 1, 'manual retry must not overlap GPU requests');
  requests[0].resolve(requests[0].source); await settle();
  assert.equal(requests[1].source.name, 'd.jpg'); assert.equal(requests[1].force, true);
  requests[1].resolve(requests[1].source); await settle();
  assert.equal(requests[2].source.name, 'b.jpg');
  const disposed = queue.dispose(); requests[2].resolve(requests[2].source); await disposed;
});

test('small reviews publish Files without requiring OPFS', async () => {
  let images = model.createBatchReview([file('a.jpg'), file('b.jpg')]).images;
  const queue = new preparationModule.BatchSubjectPreparation('small', (id, patch) => {
    images = images.map(item => item.id === id ? { ...item, ...patch } : item);
    queue.sync(images, true);
  }, async source => source);
  queue.sync(images, true); await settle();
  assert.ok(images.every(image => image.preparedFile === image.file));
  await queue.dispose();
});

test('Fusion and Batch reuse exact source selections; manual Auto Select forces fresh selection', async () => {
  let requests = 0;
  const selection = {};
  vm.runInNewContext(compile('../src/components/multiImageSubjectSelection.ts'), {
    exports: selection, File, FormData, Uint8Array, atob,
    fetch: async () => { requests++; return { ok: true, json: async () => ({ rgba_b64: btoa('cutout') }) }; },
  });
  const source = new File(['source'], 'source.jpg', { type: 'image/jpeg' });
  const first = await selection.autoSelectSubject(source);
  assert.equal(await selection.autoSelectSubject(source), first); assert.equal(requests, 1);
  assert.notEqual(await selection.autoSelectSubject(source, undefined, true), first); assert.equal(requests, 2);
  await selection.autoSelectSubject(new File(['different'], 'source.jpg', { type: 'image/jpeg' }));
  assert.equal(requests, 3, 'same filename must never reuse another image mask');
  const controller = new AbortController(); controller.abort();
  await assert.rejects(selection.autoSelectSubject(source, controller.signal)); assert.equal(requests, 3);
  for (let i = 0; i < 21; i++) await selection.autoSelectSubject(new File(['next'], `${i}.jpg`, { type: 'image/jpeg' }));
  await selection.autoSelectSubject(source); assert.equal(requests, 25, 'old cached images must be evicted');
});


test('large collections retain OPFS persistence and remove only their private draft directory', async () => {
  const exports = {}, writes = [], removals = [];
  const root = {
    getDirectoryHandle: async name => { assert.equal(name, 'genie-batch-large'); return {
      getFileHandle: async name => ({ createWritable: async () => ({ write: async value => writes.push(value), close: async () => {} }), getFile: async () => file(name) }),
    }; },
    removeEntry: async (...args) => removals.push(args),
  };
  vm.runInNewContext(compile('../src/features/batch/batchSubjectPreparation.ts'), {
    exports, AbortController, require: () => ({}), navigator: { storage: { getDirectory: async () => root } },
  });
  let images = model.createBatchReview(Array.from({ length: 21 }, (_, i) => file(`${i}.jpg`))).images;
  const queue = new exports.BatchSubjectPreparation('large', (id, patch) => {
    images = images.map(item => item.id === id ? { ...item, ...patch } : item); queue.sync(images, true);
  }, async source => source);
  queue.sync(images, true);
  for (let i = 0; i < 40; i++) await settle();
  assert.equal(writes.length, 21); assert.ok(images.every(image => image.preparedFile));
  await queue.dispose(); assert.equal(removals.length, 1); assert.equal(removals[0][0], 'genie-batch-large');
});

test('lasso preview maps pan/zoom screen coordinates back into original image pixels', () => {
  const exports = {}; let stateIndex = 0, refIndex = 0, result;
  const states = ['', 1, true, false, { width: 500, height: 400 }, { source: 'fixture', width: 1000, height: 800 }];
  const refs = [{ current: null }, { current: { getBoundingClientRect: () => ({ left: 100, top: 50, width: 500, height: 400 }) } }];
  const jsx = (type, props) => ({ type, props });
  vm.runInNewContext(compile('../src/features/batch/BatchReviewPreview.tsx'), {
    exports, require: name => name === 'react' ? {
      useState: value => [states[stateIndex++] ?? value, () => {}],
      useRef: value => refs[refIndex++] ?? { current: value }, useEffect: () => {},
    } : name === 'react/jsx-runtime' ? { jsx, jsxs: jsx } : {},
  });
  const tree = exports.BatchReviewPreview({ url: 'fixture', label: 'Test', reselecting: true, onReselect: (...args) => { result = args; } });
  const props = tree.props.children.props;
  let capture = false;
  const currentTarget = { focus() {}, setPointerCapture() { capture = true; }, hasPointerCapture: () => capture, releasePointerCapture() { capture = false; } };
  const event = (x, y) => ({ button: 0, pointerId: 1, clientX: x, clientY: y, currentTarget, target: { closest: () => null } });
  props.onPointerDown(event(150, 100)); props.onPointerMove(event(400, 100)); props.onPointerMove(event(400, 300)); props.onPointerUp(event(150, 300));
  assert.deepEqual(JSON.parse(JSON.stringify(result)), [[[100, 100], [600, 100], [600, 500]], [100, 100, 600, 500]]);
});
