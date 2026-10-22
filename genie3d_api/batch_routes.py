"""Bounded batch intake, collection browsing, controls and saved-artifact access."""
from __future__ import annotations

import asyncio
import os
import re
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from genie3d_api.batch_scheduler import get_manager, capacity, MAX_WORKERS

router = APIRouter(prefix='/batches', tags=['Batch Processing'])


class BatchSettings(BaseModel):
    steps: int = Field(40, ge=10, le=75)
    guidance: float = Field(6, ge=1, le=10)
    octree_res: int = Field(256, ge=128, le=512, multiple_of=64)
    generate_texture: bool = False
    cadfit: bool = False
    concept_model: str = 'flux2-klein-4b'


class PromptInput(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    count: int = Field(1, ge=1, le=10000)


class CreateBatch(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    input_kind: Literal['images', 'prompts']
    settings: BatchSettings = Field(default_factory=BatchSettings)
    mode: Literal['tandem', 'parallel'] = 'tandem'
    workers: int = Field(1, ge=1, le=MAX_WORKERS)
    manual_override: bool = False
    prompts: list[PromptInput] = Field(default_factory=list, max_length=10000)


def guarded(action):
    try:
        return action()
    except FileNotFoundError as error:
        raise HTTPException(404, str(error)) from error
    except (ValueError, OSError) as error:
        raise HTTPException(422, str(error)) from error


@router.get('/capacity')
def batch_capacity(input_kind: Literal['images', 'prompts'] = 'images', octree_res: int = 256,
                   generate_texture: bool = False, concept_model: str = 'flux2-klein-4b',
                   steps: int = Query(40, ge=10, le=75), guidance: float = Query(6, ge=1, le=10), cadfit: bool = False):
    if octree_res not in range(128, 513, 64):
        raise HTTPException(422, 'Use an octree resolution from 128 to 512 in steps of 64.')
    settings = BatchSettings(octree_res=octree_res, generate_texture=generate_texture, concept_model=concept_model,
                             steps=steps, guidance=guidance, cadfit=cadfit)
    return capacity(settings.model_dump(), input_kind, qualification_path=get_manager().store.root / 'parallel-profiles.json')


@router.get('')
def list_batches(limit: int = Query(100, ge=1, le=200)):
    return {'groups': get_manager().store.list_groups(limit)}


@router.post('')
def create_batch(request: CreateBatch):
    if request.input_kind == 'prompts' and not request.prompts:
        raise HTTPException(422, 'Add at least one prompt.')
    if request.input_kind == 'images' and request.prompts:
        raise HTTPException(422, 'Image batches cannot contain prompt definitions.')
    if sum(p.count for p in request.prompts) > 100000 or any(not p.prompt.strip() for p in request.prompts):
        raise HTTPException(422, 'Use nonempty prompts and at most 100,000 items per group.')
    from genie3d_api.orchestrator.manifest_registry import get_manifest
    manifest = get_manifest(request.settings.concept_model)
    if request.input_kind == 'prompts' and (not manifest or not manifest.get('capabilities', {}).get('text_to_image')):
        raise HTTPException(422, 'Choose a supported concept image model.')
    store = get_manager().store
    group = guarded(lambda: store.create(request.name, request.input_kind, request.settings.model_dump(),
                                         request.mode, request.workers, request.manual_override))
    identity = group['id']
    # No concept bytes are created at intake. Only stable prompt/seed records.
    store.add_prompts(identity, ((p.prompt.strip(), p.count) for p in request.prompts))
    return store.summary(identity)


@router.post('/{identity}/images')
async def add_batch_image(identity: str, image: UploadFile = File(...), prepared: UploadFile | None = File(None)):
    manager = get_manager()
    meta = guarded(lambda: manager.store.summary(identity))
    if meta['input_kind'] != 'images' or meta['status'] != 'DRAFT':
        raise HTTPException(409, 'Add images to an image group before starting it.')
    item_id = str(uuid.uuid4())
    folder = manager.store.folder(identity) / 'items' / item_id
    folder.mkdir()
    target = folder / 'source.upload'
    total = 0
    try:
        with target.open('xb') as stream:
            while block := await image.read(1024 * 1024):
                total += len(block)
                if total > 32 * 1024 * 1024:
                    raise ValueError('Each image must be at most 32 MiB.')
                stream.write(block)
            stream.flush()
            os.fsync(stream.fileno())
        def validate():
            from PIL import Image, ImageOps
            with Image.open(target) as source:
                if source.width * source.height > 32_000_000 or source.format not in ('PNG', 'JPEG', 'WEBP'):
                    raise ValueError('Use PNG, JPEG or WebP images of at most 32 megapixels.')
                source.verify()
            with Image.open(target) as source:
                thumb = ImageOps.exif_transpose(source).convert('RGBA')
                thumb.thumbnail((320, 240))
                thumb.save(folder / 'intake-preview.png')
        await asyncio.to_thread(validate)
        if prepared is not None:
            prepared_target = folder / 'prepared.png'
            prepared_size = 0
            with prepared_target.open('xb') as stream:
                while block := await prepared.read(1024 * 1024):
                    prepared_size += len(block)
                    if prepared_size > 64 * 1024 * 1024:
                        raise ValueError('Prepared subject must be at most 64 MiB.')
                    stream.write(block)
                stream.flush()
                os.fsync(stream.fileno())
            from genie3d_api.batch_prepared import record_prepared
            await asyncio.to_thread(record_prepared, target, prepared_target)
        source = target.relative_to(manager.store.folder(identity)).as_posix()
        await asyncio.to_thread(manager.store.add, identity, name=Path(image.filename or 'Image').stem,
                                kind='image', source=source, item_id=item_id)
        return {'id': item_id, 'bytes': total}
    except (ValueError, OSError) as error:
        # Only files created for this rejected upload are removed. Valid queue
        # inputs and completed attempts are never subject to intake cleanup.
        target.unlink(missing_ok=True)
        (folder / 'intake-preview.png').unlink(missing_ok=True)
        (folder / 'prepared.png').unlink(missing_ok=True)
        (folder / 'prepared.json').unlink(missing_ok=True)
        raise HTTPException(422, str(error)) from error


@router.get('/{identity}')
def inspect_batch(identity: str, offset: int = Query(0, ge=0), limit: int = Query(48, ge=1, le=100)):
    def inspect():
        store = get_manager().store
        return {**store.summary(identity), 'items': store.page(identity, offset, limit), 'offset': offset, 'limit': limit}
    return guarded(inspect)


@router.post('/{identity}/start')
@router.post('/{identity}/resume')
def start_batch(identity: str):
    guarded(lambda: get_manager().start(identity))
    return get_manager().store.summary(identity)


@router.post('/{identity}/cancel')
def cancel_batch(identity: str):
    guarded(lambda: get_manager().cancel(identity))
    return get_manager().store.summary(identity)


@router.post('/{identity}/retry')
def retry_batch(identity: str):
    guarded(lambda: get_manager().start(identity, retry_failed=True))
    return get_manager().store.summary(identity)


@router.get('/{identity}/items/{item_id}/{asset}')
def batch_asset(identity: str, item_id: str, asset: Literal['preview', 'glb', 'project']):
    def find():
        store = get_manager().store
        item = store.item(identity, item_id)
        result = item.get('result') or {}
        value = result.get(asset)
        if asset == 'preview' and not value:
            current_preview = f'items/{item["id"]}/attempt-{item["attempt"]:04d}/preview.png'
            value = current_preview if (store.folder(identity) / current_preview).is_file() else f'items/{item["id"]}/intake-preview.png'
        if not value:
            raise FileNotFoundError('Item artifact is not ready.')
        root = store.folder(identity).resolve()
        path = root / value
        if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
            raise FileNotFoundError('Item artifact is missing.')
        mime = {'preview': 'image/png', 'glb': 'model/gltf-binary', 'project': 'application/octet-stream'}[asset]
        filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', item['name'][:90]).strip(' .') or 'Model'
        return FileResponse(path, media_type=mime, filename=filename + ('.genie3d' if asset == 'project' else '.' + ('png' if asset == 'preview' else 'glb')))
    return guarded(find)
