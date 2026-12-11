"""Weight-free installed bootstrap. No Torch import until verified setup finishes."""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from genie3d_api.setup_download import download, verified

SOURCE = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get('GENIE_DATA_DIR', SOURCE / 'output' / 'installer-sandbox'))
DISTRIBUTION = SOURCE / 'distribution'
RUNTIME = DATA / 'runtime' / 'python'
RUNTIME_SITE = RUNTIME / 'Lib' / 'site-packages'
DERIVED = dict(size=7365943290, sha256='5f21e98a6cb99b13b5e224abaee33929570fff7af2b6a0060001559a04ba9d72')
router = APIRouter(prefix='/setup')
@asynccontextmanager
async def installed_lifespan(_app):
    try:
        yield
    finally:
        if _backend is not None:
            await _backend.stop_schedules()
            await _backend.stop_notifications()
            await _backend.stop_batches()

app = FastAPI(title='Genie3D installed setup', lifespan=installed_lifespan)
# This middleware also handles preflight for the mounted desktop API.
app.add_middleware(CORSMiddleware, allow_origins=['tauri://localhost', 'http://tauri.localhost',
    'https://tauri.localhost', 'http://localhost:1420', 'http://127.0.0.1:1420'],
    allow_methods=['GET', 'POST', 'PATCH', 'DELETE'], allow_headers=['Content-Type', 'X-Genie-Setup'])
_lock = threading.Lock()
_state = dict(phase='required',
              message='Preparing setup', file='', downloaded=0, total=0, error=None)
_backend = None


def update(**values):
    with _lock:
        _state.update(values)


def setup_complete():
    try:
        if not (DATA / 'setup-complete.json').is_file() or not (RUNTIME / 'python.exe').is_file():
            return False
        roots = json.loads((DATA / 'model-roots.json').read_text())
        root = Path(roots.get('existingRoot') or DATA)
        for model in model_lock():
            if not model['default']:
                continue
            for file in model['files']:
                path = existing_target(root, model, file)
                if file['path'].endswith('.ckpt'):
                    path, size = path.with_suffix('.safetensors'), DERIVED['size']
                else:
                    size = file['size']
                if not path.is_file() or path.stat().st_size != size:
                    return False
        return True
    except (OSError, ValueError):
        return False


def model_lock():
    return json.loads((DISTRIBUTION / 'model-lock.json').read_text(encoding='utf-8'))


def target(root, model, file):
    relative = Path(file['path'])
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Invalid model manifest path')
    if model['id'] == 'hunyuan21':
        return root / 'Hunyuan3D-weights' / 'tencent' / 'Hunyuan3D-2.1' / relative
    if model['id'] == 'da3-base':
        return root / 'models' / 'weights' / 'da3-base' / relative
    return root / 'caches' / model['id'] / ('models--' + model['repository'].replace('/', '--')) / 'snapshots' / model['revision'] / relative


def existing_target(root, model, file):
    path = target(root, model, file)
    if model['id'] in ('birefnet', 'sam2'):
        suffix = path.relative_to(root / 'caches' / model['id'])
        for legacy in (root / 'genie3d_api' / 'models' / model['id'], root / 'models' / model['id']):
            candidate = legacy / suffix
            if candidate.is_file():
                return candidate
    return path


def write_json(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.pending')
    temporary.write_text(json.dumps(document, indent=2), encoding='utf-8')
    os.replace(temporary, path)


def configure_runtime_files():
    (RUNTIME / 'python314._pth').write_text(
        f'python314.zip\n.\nLib/site-packages\n{SOURCE}\nimport site\n', encoding='utf-8')
    # pip --target places the pinned MSVC runtime DLLs in site-packages. Native
    # extensions also need them beside python.exe on machines without dev tools.
    for path in RUNTIME_SITE.glob('*140*.dll'):
        if not path.name.startswith('vcruntime'):
            destination = RUNTIME / path.name
            if not destination.exists():
                shutil.copy2(path, destination)


def configure_runtime_path():
    (RUNTIME / 'python314._pth').write_text(
        f'python314.zip\n.\nLib/site-packages\n{SOURCE}\nimport site\n', encoding='utf-8')


def install_runtime():
    if (DATA / 'runtime-ready.json').is_file() and (RUNTIME / 'python.exe').is_file():
        configure_runtime_path()
        configure_runtime_files()
        return
    update(phase='runtime', message='Preparing the private Python/CUDA runtime')
    bundled = Path(sys.executable).parent
    if not (RUNTIME / 'python.exe').is_file():
        shutil.copytree(bundled, RUNTIME, dirs_exist_ok=True)
    configure_runtime_path()
    wheels = json.loads((DISTRIBUTION / 'runtime-lock.json').read_text())
    paths = []
    for wheel in wheels:
        update(file=wheel['name'], downloaded=0, total=wheel['size'])
        if wheel.get('bundled'):
            path = DISTRIBUTION / 'wheels' / wheel['bundled']
            if not verified(path, wheel):
                raise ValueError('Bundled runtime wheel failed verification: ' + wheel['name'])
        else:
            path = download([wheel['url']], DATA / 'downloads' / wheel['name'], wheel,
                            lambda count, total: update(downloaded=count, total=total))
        paths.append(str(path))
    update(message='Installing verified runtime packages; this can take several minutes', file='', downloaded=0, total=0)
    command = [str(RUNTIME / 'python.exe'), '-m', 'pip', 'install', '--no-index', '--no-deps',
               '--upgrade', '--target', str(RUNTIME_SITE), *paths]
    with (DATA / 'runtime-install.log').open('a', encoding='utf-8') as log:
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    configure_runtime_files()
    write_json(DATA / 'runtime-ready.json', dict(wheels=len(wheels), completed=time.time()))


def convert_shape(checkpoint):
    destination = checkpoint.with_suffix('.safetensors')
    if verified(destination, DERIVED):
        return
    update(phase='models', message='Preparing memory-efficient Hunyuan weights', file=destination.name, downloaded=0, total=0)
    # A fresh process maps the pinned official checkpoint; no model is instantiated.
    subprocess.run([str(RUNTIME / 'python.exe'), '-m', 'genie3d_api.setup_convert',
                    str(checkpoint), str(destination)], check=True,
                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if not verified(destination, DERIVED):
        raise ValueError('Converted Hunyuan weights differ from the qualified checkpoint')


def install_models(existing_root=None, include_concepts=False):
    models = [model for model in model_lock() if model['default'] or
              (include_concepts and model['id'] == 'flux2-klein-4b')]
    if existing_root:
        root = Path(existing_root).expanduser().resolve(strict=True)
        update(phase='models', message='Verifying existing models; original files are read only')
        for model in models:
            for file in model['files']:
                candidate = existing_target(root, model, file)
                # The converted shape alone is sufficient; no need to retain its original container.
                if file['path'].endswith('.ckpt') and verified(candidate.with_suffix('.safetensors'), DERIVED):
                    continue
                if not verified(candidate, file):
                    raise ValueError(f"Existing folder lacks the pinned {model['name']} / {file['path']}. Retry without that folder to download into app data.")
        shape = root / 'Hunyuan3D-weights/tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1/model.fp16.safetensors'
        if not verified(shape, DERIVED):
            raise ValueError('Existing Hunyuan folder lacks the qualified safetensors conversion; use normal download setup.')
        write_json(DATA / 'model-roots.json', dict(existingRoot=str(root)))
        return
    for model in models:
        for file in model['files']:
            update(phase='models', message=f"Downloading {model['name']}", file=file['path'], downloaded=0, total=file['size'])
            url = f"https://huggingface.co/{model['repository']}/resolve/{model['revision']}/{quote(file['path'], safe='/')}"
            path = download([url, url + '?download=true'], target(DATA, model, file), file,
                            lambda count, total: update(downloaded=count, total=total))
            if file['path'].endswith('.ckpt'):
                convert_shape(path)
    write_json(DATA / 'model-roots.json', dict(existingRoot=None))


def activate_backend():
    global _backend
    if _backend is not None:
        return
    configure_runtime_path()
    if str(RUNTIME_SITE) not in sys.path:
        sys.path.insert(0, str(RUNTIME_SITE))
    sys.executable = str(RUNTIME / 'python.exe')
    from genie3d_api import server
    _backend = server
    app.mount('/', server.app)
    # Mounted ASGI sub-apps do not receive the parent's lifespan events. Start
    # recovery here after verified setup, and stop via installed_lifespan above.
    server.begin_batch_recovery()
    server.begin_schedule_engine()


def run_setup(existing_root=None, include_concepts=False):
    try:
        DATA.mkdir(parents=True, exist_ok=True)
        # Enough for CUDA wheels, installed runtime, original+converted shape and other mandatory models.
        optional_size = sum(f['size'] for m in model_lock() if not m['default'] for f in m['files']) if include_concepts else 0
        if shutil.disk_usage(DATA).free < 26 * 1024**3 + optional_size:
            raise ValueError('Setup needs at least 26 GiB of free disk space (more with optional text-to-image).')
        try:
            gpu = subprocess.run(['nvidia-smi', '--query-gpu=memory.total', '--format=csv,noheader,nounits'],
                capture_output=True, text=True, timeout=20,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (FileNotFoundError, subprocess.TimeoutExpired) as error:
            raise ValueError('Install or update the NVIDIA driver before running setup.') from error
        if gpu.returncode or not any(int(line.strip()) >= 7680 for line in gpu.stdout.splitlines() if line.strip().isdigit()):
            raise ValueError('An NVIDIA GPU with at least 8 GB VRAM and a working NVIDIA driver is required.')
        install_runtime()
        update(phase='checking', message='Checking the installed CUDA runtime', file='', downloaded=0, total=0)
        probe = subprocess.run([str(RUNTIME / 'python.exe'), '-c',
            "import torch; assert torch.cuda.is_available(), 'NVIDIA CUDA is unavailable; update the NVIDIA driver'; "
            "assert torch.cuda.get_device_properties(0).total_memory >= 7.5*1024**3, 'At least 8 GB NVIDIA VRAM is required'; "
            "import torchvision, transformers, diffusers, mcubes, xatlas, pymeshlab"],
            capture_output=True, text=True, errors='replace',
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if probe.returncode:
            raise RuntimeError('Installed runtime check failed: ' + probe.stderr[-1500:])
        install_models(existing_root, include_concepts)
        activate_backend()
        write_json(DATA / 'setup-complete.json', dict(completed=time.time(), runtime='python314-cu126',
                   models=[m['id'] for m in model_lock() if m['default']], inferenceQualified=False))
        update(phase='ready', message='Setup complete. Ready to generate.', error=None)
    except Exception as error:
        update(phase='error', message='Setup paused. Completed downloads are kept; retry is safe.', error=str(error))


class SetupRequest(BaseModel):
    existingRoot: str | None = None
    includeConcepts: bool = False


@router.get('/status')
def setup_status():
    with _lock:
        return dict(_state, dataDirectory=str(DATA), requiredBytes=sum(
            file['size'] for model in model_lock() if model['default'] for file in model['files']))


@router.post('/start')
def setup_start(body: SetupRequest, request: Request):
    if request.headers.get('X-Genie-Setup') != '1':
        raise HTTPException(403, 'Open setup in the desktop application.')
    with _lock:
        if _state['phase'] not in ('required', 'error'):
            raise HTTPException(409, 'Setup is already running or complete.')
        _state.update(phase='starting', error=None)
    threading.Thread(target=run_setup, args=(body.existingRoot, body.includeConcepts), daemon=True).start()
    return {'status': 'started'}


@app.get('/health')
async def health():
    if _backend:
        return await _backend.health()
    return dict(status='ok', app='Genie 3D API', lifecycle_state='SETUP_REQUIRED', setup_required=True)


@app.post('/start_boot')
async def start_boot():
    return await _backend.start_boot() if _backend else {'status': 'setup_required'}


@app.get('/boot_status')
async def boot_status():
    if _backend:
        return await _backend.boot_status()
    with _lock:
        return dict(progress=0, status=_state['message'], setup_required=True)


app.include_router(router)
if setup_complete():
    try:
        activate_backend()
        update(phase='ready', message='Setup complete. Ready to generate.')
    except Exception as error:
        update(phase='error', message='Installed backend could not start. Retry setup.', error=str(error))
