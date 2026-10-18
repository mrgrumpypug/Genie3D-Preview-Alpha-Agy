"""Save/reopen a real Fusion 2.5 GLB and its local evidence through project APIs."""
from pathlib import Path
import argparse
import json
import shutil
import sys
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
import trimesh
from genie3d_api.fusion_25 import artifact_hash, geometry_hash, REVISION
from genie3d_api.project_service import ProjectService
from genie3d_api.project_transfer import router


def run(source, result, output):
    source, result, output = map(Path, (source, result, output))
    output.mkdir(parents=True, exist_ok=False)
    report = json.loads((result/'report.json').read_text(encoding='utf-8'))
    if not report['accepted'] or not report['source_artifacts_unchanged']:
        raise ValueError('Requires a completed genuine blend with immutable inputs')
    state = json.loads((source/'state.json').read_text(encoding='utf-8'))
    identity = str(uuid.uuid4())
    work = output/f'{identity}.reconstruction'
    work.mkdir()
    names = {'evidence.npz'}
    names.update(s[k] for s in state['sources'] for k in ('image', 'mask'))
    names.update(p['path'] for p in state['priors'])
    for name in sorted(names):
        if Path(name).name != name:
            raise ValueError('Expected local artifact basename')
        shutil.copy2(source/name, work/name)
    for name in ('fusion25-weights.npz', 'fusion25-world.glb'):
        shutil.copy2(result/name, work/name)
    shutil.copy2(result/'contributions.glb', work/'fusion25-contributions.glb')
    shutil.copy2(result/'result.glb', work/'result.glb')
    state.update(reconstruction_id=identity, status='complete', regional_fusion=report,
        canonical_transform=report['canonical_transform'],
        result=dict(mesh_path='result.glb', mode='evidence-guided', pipeline=REVISION))
    state['settings'].update(fusion25=True, fusion_strategy=REVISION)
    state['cache_key'] = None  # This packages a diagnostic, not an inference cache claim.
    (work/'state.json').write_text(json.dumps(state, indent=2), encoding='utf-8')
    (work/'fusion25-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    archive = output/'Fusion-2.5-car.genie3d'
    generation = dict(reconstruction_id=identity, pipeline=REVISION, fusion25=True,
        cadfit=False, input_count=len(state['sources']))
    ProjectService.save_project(str(archive), dict(name='Fusion 2.5 car', active_mesh_id='fused',
        meshes=[dict(id='fused', generation=generation)]),
        mesh_bytes_list=[(work/'result.glb').read_bytes()], reconstruction_dirs=[str(work)])
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        with patch('genie3d_api.gen_runner.OUTPUT_DIR', str(output)), \
             patch('genie3d_api.project_library.extract_pictures_from_archive'):
            with archive.open('rb') as stream:
                response = client.post('/project/import', files={'file': (archive.name, stream, 'application/octet-stream')})
        response.raise_for_status()
        restored = response.json()
        try:
            mesh_entry = restored['project']['meshes'][0]
            imported_id = mesh_entry['generation']['reconstruction_id']
            imported = output/f'{imported_id}.reconstruction'
            asset = client.get(f"/project/import/{restored['import_id']}/asset", params={'entry': mesh_entry['path']})
            asset.raise_for_status()
            streamed_path = output/'reopened.glb'
            streamed_path.write_bytes(asset.content)
            original_hash = artifact_hash(result/'result.glb')
            checks = dict(mesh_bytes_identical=artifact_hash(streamed_path) == original_hash,
                geometry_identical=geometry_hash(trimesh.load(streamed_path, force='mesh', process=False)) == report['export_geometry_hash'],
                restored_result_identical=artifact_hash(imported/'result.glb') == original_hash,
                source_artifacts_identical=all(artifact_hash(work/n) == artifact_hash(imported/n) for n in names),
                diagnostics_identical=artifact_hash(work/'fusion25-report.json') == artifact_hash(imported/'fusion25-report.json'),
                weights_identical=artifact_hash(work/'fusion25-weights.npz') == artifact_hash(imported/'fusion25-weights.npz'),
                engine_setting_preserved=mesh_entry['generation'].get('fusion25') is True,
                active_mesh_preserved=restored['project']['active_mesh_id'] == 'fused',
                identity_remapped=imported_id != identity)
            summary = dict(status='passed' if all(checks.values()) else 'failed', checks=checks,
                archive=str(archive), archive_bytes=archive.stat().st_size, input_photograph_count=len(state['sources']),
                original_geometry_hash=report['export_geometry_hash'],
                note='Real project archive/import/asset streaming; library ingestion and output location substituted. Native UI not tested.')
            (output/'roundtrip.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
            if not all(checks.values()):
                raise AssertionError(summary)
            print(json.dumps(summary), flush=True)
        finally:
            client.delete(f"/project/import/{restored['import_id']}").raise_for_status()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('source', 'result', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args()
    existed = args.output.exists()
    try:
        run(args.source, args.result, args.output)
    except BaseException as error:
        if not existed and args.output.is_dir():
            (args.output/'failure.json').write_text(json.dumps(dict(status='failed', reason=str(error)), indent=2), encoding='utf-8')
        raise
