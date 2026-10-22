"""Durable batch scheduling. The API retains metadata, never model tensors."""
from __future__ import annotations

import threading
import time
import hashlib
import json
import sys
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from genie3d_api.batch_store import BatchStore, GroupLease, GROUP_FILE
from genie3d_api.hardware_arbiter import arbiter, memory_snapshot

MAX_WORKERS = 8


def resource_envelope(settings: dict, kind: str) -> tuple[float, float]:
    # Conservative envelopes for the app-owned 2.1 streaming loader. Higher
    # extraction resolution and optional paint need larger working budgets.
    ram, vram = (4096, 3072) if settings['octree_res'] <= 256 else (6144, 5120)
    if settings['generate_texture']:
        ram, vram = max(ram, 8192), max(vram, 6144)
    if kind == 'prompts':
        from genie3d_api.orchestrator.manifest_registry import get_manifest
        profile = (get_manifest(settings['concept_model']) or {}).get('hardware_profile', {})
        ram = max(ram, profile.get('tested_ram_mb', 11800))
        vram = max(vram, profile.get('tested_vram_mb', 7420))
    return float(ram), float(vram)


def profile_key(settings: dict, kind: str, snapshot: dict) -> str:
    code = hashlib.sha256()
    for name in ('batch_scheduler.py', 'hardware_arbiter.py', 'batch_worker.py', 'gen_runner.py', 'hunyuan_memory.py', 'fusion_pipeline.py', 'isolated_worker.py'):
        code.update((Path(__file__).parent / name).read_bytes())
    value = {'pipeline': 'hunyuan21-batch-v1', 'settings': settings, 'kind': kind,
             'code': code.hexdigest(),
             'ram_total_mb': round(snapshot.get('ram_total_mb', 0)),
             'devices': [(d['name'], round(d['total_mb'] / 256) * 256) for d in snapshot['devices']]}
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def capacity(settings: dict, kind: str, snapshot: dict | None = None, qualification_path: Path | None = None) -> dict:
    snapshot = snapshot if snapshot is not None else memory_snapshot()
    ram, vram = resource_envelope(settings, kind)
    possible = min(MAX_WORKERS, int(max(0, snapshot['ram_free_mb'] - 2048) // ram),
                   sum(int(max(0, d['free_mb'] - 512) // vram) for d in snapshot['devices']))
    verified = 1
    if qualification_path and qualification_path.is_file():
        try:
            profiles = json.loads(qualification_path.read_text(encoding='utf-8'))
            profile = profiles.get(profile_key(settings, kind, snapshot), {})
            if profile.get('real_inference') and profile.get('passed'):
                verified = max(1, min(MAX_WORKERS, int(profile['workers'])))
        except (OSError, ValueError, TypeError, KeyError):
            pass
    recommended = max(1, min(possible, verified))
    return dict(recommended_workers=recommended, estimated_capacity=possible, measured_parallel=verified > 1,
                message=('Parallel capacity is measured for these settings and hardware; live admission still applies.' if verified > 1 else
                         'Tandem is recommended until parallel generation is qualified on this hardware. Manual parallel uses live memory guards.'),
                per_worker_ram_mb=ram, per_worker_vram_mb=vram, **snapshot)


class BatchCancelled(Exception):
    pass


class BatchScheduler:
    def __init__(self, store: BatchStore, *, snapshot=memory_snapshot, execute=None, hardware=arbiter, background=True, cleanup=None, validate=None):
        self.store, self.snapshot, self.hardware = store, snapshot, hardware
        self.execute = execute or self._execute
        self._lock = threading.RLock()
        self._enabled: set[str] = set()
        self._cancel: dict[str, threading.Event] = {}
        self._active = {}
        self._leases = {}
        self._pool = ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix='batch-item')
        self._stop = threading.Event()
        self._thread = None
        self.background = background
        self.cleanup = cleanup or self._cleanup
        self._prepared = set()
        self.validate = validate or self._validate

    @staticmethod
    def _cleanup():
        # Importing a model runtime solely to unload it commits hundreds of MiB
        # in an otherwise lightweight queue parent. Only release actual owners.
        module = sys.modules.get('genie3d_api.orchestrator.model_orchestrator')
        owner = getattr(module, '_global_orchestrator', None)
        if owner is not None:
            owner.purge_gpu_memory()
            return
        module = sys.modules.get('genie3d_api.gen_runner')
        if module is not None:
            module.release_mesh_model_owners()
        module = sys.modules.get('genie3d_api.segmentation')
        if module is not None:
            module.purge_all_segmentation_vram(force_all=True)

    @staticmethod
    def _validate(meta):
        from genie3d_api.gen_runner import WEIGHTS_PATH
        shape = Path(WEIGHTS_PATH) / 'tencent' / 'Hunyuan3D-2.1' / 'hunyuan3d-dit-v2-1'
        if not all((shape / name).is_file() for name in ('config.yaml', 'model.fp16.safetensors')):
            raise ValueError('Hunyuan 3D 2.1 shape weights are unavailable. Complete AI setup before starting this group.')
        if meta['input_kind'] == 'prompts':
            from genie3d_api.orchestrator.manifest_registry import get_manifest
            from genie3d_api.orchestrator.installation import inspect_installation
            from genie3d_api.orchestrator.runtime_registry import require_reference_adapter
            manifest = get_manifest(meta['settings']['concept_model'])
            if not manifest or not inspect_installation(manifest)['installed']:
                raise ValueError('The selected concept image model is not installed. Complete AI setup before starting.')
            require_reference_adapter(manifest)
        if meta['settings']['generate_texture']:
            from genie3d_api.fusion_capabilities import texture_requirements
            missing = texture_requirements()
            if missing:
                raise ValueError('Texture dependencies unavailable: ' + ', '.join(missing))

    def recover_startup(self):
        if not self.store.root.exists():
            return
        for path in self.store.root.glob(f'*/{GROUP_FILE}'):
            try:
                identity = path.parent.name
                if self.store.summary(identity)['status'] in ('RUNNING', 'WAITING', 'INTERRUPTED'):
                    self.start(identity)
            except (OSError, ValueError, KeyError):
                continue

    def start(self, identity: str, *, retry_failed: bool = False):
        with self._lock:
            if self._stop.is_set():
                raise ValueError('The batch scheduler is stopping. Reopen the backend before resuming.')
            if identity in self._enabled or any(key[0] == identity for key in self._active):
                raise ValueError('This batch is already running.')
            if not self.store.summary(identity)['total']:
                raise ValueError('Add images or prompts before starting.')
            lease = GroupLease(self.store.folder(identity))
            try:
                meta = self.store.metadata(identity)
                try:
                    self.validate(meta)
                except Exception as error:
                    self.store.state(identity, 'PAUSED', str(error))
                    raise ValueError(str(error)) from error
                self.store.recover(identity, retry_failed=retry_failed)
                requested = self._requested(meta)
                self.store.state(identity, 'RUNNING', workers=requested)
                self._leases[identity] = lease
                self._enabled.add(identity)
                self._prepared.discard(identity)
                self._cancel[identity] = threading.Event()
                if self.background and (self._thread is None or not self._thread.is_alive()):
                    self._thread = threading.Thread(target=self._loop, daemon=True, name='batch-scheduler')
                    self._thread.start()
            except BaseException:
                self._enabled.discard(identity)
                self._leases.pop(identity, None)
                self._cancel.pop(identity, None)
                lease.close()
                raise

    def cancel(self, identity: str):
        self.store.summary(identity)  # Validate before creating cancellation state.
        with self._lock:
            if identity not in self._leases:
                self._leases[identity] = GroupLease(self.store.folder(identity))
            self._enabled.discard(identity)
            self._cancel.setdefault(identity, threading.Event()).set()
            with self.store.db(identity) as db:
                db.execute("UPDATE items SET status='CANCELLED',progress=0 WHERE status='QUEUED'")
            active = any(key[0] == identity for key in self._active)
            self.store.state(identity, 'CANCELLING' if active else 'CANCELLED')
            if not active:
                self._release_group(identity)

    def _release_group(self, identity):
        lease = self._leases.pop(identity, None)
        if lease:
            lease.close()

    def _requested(self, meta, snapshot=None):
        if meta['mode'] != 'parallel':
            return 1
        if meta['manual_override']:
            return meta['requested_workers']
        return capacity(meta['settings'], meta['input_kind'], snapshot or self.snapshot(), self.store.root / 'parallel-profiles.json')['recommended_workers']

    def _execute(self, identity, item, metadata, device, cancel):
        from genie3d_api.isolated_worker import run_isolated
        from genie3d_api.error_formatter import ReconstructionWorkerCrash
        last_log, last_progress = [0.0], [-1.0]
        def update(value=None, message=None):
            now = time.monotonic()
            values = {}
            if value is not None:
                bounded = max(last_progress[0], max(0, min(1, value)))
                if bounded > last_progress[0]:
                    values['progress'] = bounded
                    last_progress[0] = bounded
            if message is not None and now - last_log[0] >= .4:
                values['stage'] = str(message)[-320:]
                last_log[0] = now
            if values:
                self.store.update_item(identity, item['id'], **values)
        def log(message):
            # Real diffusion output arrives between coarse stage callbacks.
            # Log throttling must never suppress a distinct progress event.
            match = re.search(r'(\d+)%', str(message)) if 'Diffusion' in str(message) else None
            update(message=message, value=.44 + .35 * min(1, int(match[1]) / 100) if match else None)
        def check():
            if cancel.is_set() or self._stop.is_set():
                raise BatchCancelled('Batch item cancelled. Resume restarts this item.')
        def dispatch(threads):
            check()
            return run_isolated('genie3d_api.batch_worker:run_item',
                args=[str(self.store.folder(identity)), item, metadata['settings']],
                log=log, progress=lambda value: update(value=value),
                check_cancel=check, work_dir=self.store.folder(identity) / 'workers', cuda_device=device, cpu_threads=threads)
        try:
            return dispatch(2)
        except ReconstructionWorkerCrash:
            check()
            # Mirror Fusion's bounded native-crash retry after tree cleanup,
            # preserving the original attempt and exactly the same seed/settings.
            item = {**item, 'attempt': item['attempt'] + 1}
            self.store.update_item(identity, item['id'], attempt=item['attempt'], progress=0,
                                   stage='Native worker crash; retrying once with one CPU thread.')
            last_progress[0] = -1
            return dispatch(1)

    def tick(self):
        """One scheduler step, also used by deterministic lifecycle tests."""
        with self._lock:
            for key, (future, owner) in list(self._active.items()):
                if not future.done():
                    continue
                identity, item_id = key
                try:
                    result = future.result()
                    self.store.update_item(identity, item_id, status='SUCCEEDED', result=result, progress=1, stage='Saved')
                except BatchCancelled as error:
                    self.store.update_item(identity, item_id, status='CANCELLED', progress=0, error=str(error))
                except Exception as error:
                    from genie3d_api.error_formatter import ReconstructionResourceError
                    message = str(error)
                    self.store.update_item(identity, item_id, status='FAILED', progress=0, error=message[-2000:])
                    if isinstance(error, ReconstructionResourceError) or any(t in message.lower() for t in ('out of memory', 'cuda oom', 'paging-file')):
                        # Resource failures lower concurrency, never quality.
                        self.store.state(identity, workers=1, message='Memory pressure reduced parallel processing to tandem. Retry failed items when ready.')
                finally:
                    # run_isolated has reaped the complete owned process tree
                    # before this future returns; only now can its lease end.
                    self.hardware.release(owner)
                    del self._active[key]
                if identity not in self._enabled and not any(k[0] == identity for k in self._active):
                    self.store.state(identity, 'CANCELLED')
                    if not self._stop.is_set():
                        self._release_group(identity)

            for identity in list(self._enabled):
                summary = self.store.summary(identity)
                running = sum(k[0] == identity for k in self._active)
                if not summary['counts'].get('QUEUED'):
                    if running == 0:
                        self.store.state(identity, 'COMPLETED')
                        self._enabled.discard(identity)
                        self._release_group(identity)
                    continue
                # Keep this run's target fixed while workers own memory. Live
                # free capacity excludes running workers, so recomputing it as
                # the total target would starve a second GPU. Admission below
                # checks remaining capacity; resource downgrades persist here.
                effective = summary['effective_workers']
                if running >= effective:
                    continue
                if identity not in self._prepared:
                    owner = f'batch-prepare-{identity}'
                    if not self.hardware.acquire_exclusive(owner):
                        self.store.state(identity, 'WAITING', 'Waiting for interactive generation to finish.')
                        continue
                    try:
                        self.cleanup()
                        self._prepared.add(identity)
                    finally:
                        self.hardware.release(owner)
                ram, vram = resource_envelope(summary['settings'], summary['input_kind'])
                snap = self.snapshot()
                admitted = False
                reason = 'Waiting for a CUDA GPU and sufficient free memory.'
                for device in sorted(snap['devices'], key=lambda d: d['free_mb'], reverse=True):
                    owner = f'batch-{identity}-{time.time_ns()}'
                    admitted, reason = self.hardware.acquire_batch(owner, device['id'], ram, vram, snap, max_workers=MAX_WORKERS)
                    if admitted:
                        break
                if not admitted:
                    if summary['message'] != reason or summary['status'] != 'WAITING':
                        self.store.state(identity, 'WAITING', reason)
                    continue
                item = self.store.claim(identity)
                if item is None:
                    self.hardware.release(owner)
                    continue
                self.store.state(identity, 'RUNNING', summary['message'] if 'reduced' in summary['message'] else '', workers=effective)
                try:
                    future = self._pool.submit(self.execute, identity, item, summary, device['id'], self._cancel[identity])
                    self._active[(identity, item['id'])] = (future, owner)
                except BaseException:
                    self.hardware.release(owner)
                    self.store.update_item(identity, item['id'], status='QUEUED')
                    raise

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as error:
                # A metadata/drive error pauses admission, not the API server.
                for identity in list(self._enabled):
                    try:
                        self.store.state(identity, 'WAITING', f'Queue needs attention: {error}')
                    except Exception:
                        pass
            self._stop.wait(.5)

    def close(self):
        self._stop.set()
        for event in self._cancel.values():
            event.set()
        if self._thread:
            self._thread.join(timeout=3)
        resumable = list(self._enabled)
        self._enabled.clear()
        self._pool.shutdown(wait=True, cancel_futures=True)
        # Persist any finished/cancelled item and release reservations before
        # shutdown completes. Active groups remain resumable on next startup.
        self.tick()
        for identity in resumable:
            self.store.state(identity, 'INTERRUPTED', 'Generation stopped at shutdown; unfinished items resume on startup.')
        for identity in list(self._leases):
            self._release_group(identity)


_manager = None
_manager_lock = threading.Lock()


def get_manager() -> BatchScheduler:
    global _manager
    with _manager_lock:
        if _manager is None or _manager._stop.is_set():
            root = Path.home() / 'Documents' / 'Genie 3D' / 'Projects' / 'Groups'
            _manager = BatchScheduler(BatchStore(root))
        return _manager
