"""Verify a real reconstruction archive through the HTTP import/asset boundary."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.project_service import ProjectService
from genie3d_api.project_transfer import router
from genie3d_api.fusion_evidence import EvidenceBundle, file_identity
from genie3d_api.gen_runner import validate_textured_glb


def run(state_path, destination):
    state_path, destination = Path(state_path), Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    state = json.loads(state_path.read_text())
    folder = state_path.parent
    original_id = state['reconstruction_id']
    mesh = folder/'result.glb'
    archive = destination/'fusion-roundtrip.genie3d'
    ProjectService.save_project(str(archive), {'name': 'Fusion verification', 'active_mesh_id': 'mesh',
        'meshes': [{'id': 'mesh', 'generation': {'reconstruction_id': original_id, 'seed': state['settings']['seed']}}]},
        mesh_bytes_list=[mesh.read_bytes()], reconstruction_dirs=[str(folder)])
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    # Only storage location and unrelated media-library ingestion are replaced.
    # Archive writing, validation, source restoration and asset streaming are real.
    with patch('genie3d_api.gen_runner.OUTPUT_DIR', str(destination)), \
         patch('genie3d_api.project_library.extract_pictures_from_archive'):
        with archive.open('rb') as stream:
            response = client.post('/project/import', files={'file': (archive.name, stream, 'application/octet-stream')})
    response.raise_for_status()
    imported = response.json()
    new_id = imported['project']['meshes'][0]['generation']['reconstruction_id']
    assert new_id != original_id
    restored = destination/f'{new_id}.reconstruction'
    for source in state['sources']:
        assert file_identity(restored/source['image']) == source['id']
        assert file_identity(restored/source['mask']) == source['mask_id']
    evidence = EvidenceBundle.load(restored/'evidence.npz')
    assert len(evidence.depth) == len(state['sources'])
    glb = validate_textured_glb(restored/'result.glb')
    streamed = client.get(f"/project/import/{imported['import_id']}/asset",
        params={'entry': imported['project']['meshes'][0]['path']})
    streamed.raise_for_status()
    assert hashlib.sha256(streamed.content).digest() == hashlib.sha256(mesh.read_bytes()).digest()
    client.delete(f"/project/import/{imported['import_id']}").raise_for_status()
    report = {'status': 'passed', 'source_count': len(state['sources']), 'restored_identity': new_id,
        'archive_bytes': archive.stat().st_size, 'texture_validation': glb,
        'verified': ['source/mask identities', 'calibrated evidence', 'embedded textures/UVs', 'streamed mesh bytes', 'new reconstruction identity']}
    (destination/'roundtrip.json').write_text(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('state')
    parser.add_argument('destination')
    args = parser.parse_args()
    print(run(args.state, args.destination))
