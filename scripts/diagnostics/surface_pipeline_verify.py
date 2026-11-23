"""Real isolated finish/hardware/API/project qualification without inference."""
import argparse
import json
from pathlib import Path
import time
import uuid
import zipfile
import numpy as np
import trimesh
from fastapi.testclient import TestClient
from genie3d_api.server import app
from genie3d_api import gen_runner
from genie3d_api.surfaces.document import load_mesh,apply_edit,METADATA_KEY
from genie3d_api.project_service import ProjectService

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    client=TestClient(app);report={'status':'running','checks':[]}
    try:
        original=trimesh.creation.icosphere(subdivisions=3).export(file_type='glb')
        response=client.post('/surfaces/reconstruct',data={'settings':json.dumps({'version':1,'strength':.3,'detail':.75})},files={'mesh':('sphere.glb',original)})
        assert response.status_code==200,response.text
        identity=response.json()['job_id'];job=gen_runner.get_job(identity)
        started=time.monotonic()
        while not job.done.wait(.2):
            if time.monotonic()-started>120:job.request_cancel();raise TimeoutError('Isolated surface job exceeded qualification budget')
        assert job.error is None,job.error
        assert job.surface_report['accepted'],job.surface_report
        assert not gen_runner.is_busy(),'Surface job did not release hardware ownership'
        result=client.get(f'/download/{identity}');assert result.status_code==200
        mesh=load_mesh(result.content);doc=mesh.metadata[METADATA_KEY]
        assert doc['solid'] and mesh.is_volume
        streamed=client.get(f'/status/{identity}').text
        assert 'surface_report' in streamed and '"accepted": true' in streamed
        source=client.get(f'/surfaces/{identity}/original');assert source.status_code==200
        original_mesh=load_mesh(original);saved_original=load_mesh(source.content)
        np.testing.assert_array_equal(original_mesh.vertices,saved_original.vertices)
        np.testing.assert_array_equal(original_mesh.faces,saved_original.faces)
        report['checks'].append('actual API submission, hardware admission, isolated native worker, SSE, download, immutable original, hardware release')
        (root/'result.glb').write_bytes(result.content)
        project=root/'surface.genie3d'
        ProjectService.save_project(str(project),{'active_mesh_id':'rebuilt','meshes':[{'id':'original'},{'id':'rebuilt','generation':{'surface_document':True}}]},
            mesh_bytes_list=[source.content,result.content],include_sculpt_history=False)
        saved=ProjectService.load_project(str(project))
        with zipfile.ZipFile(project) as archive:
            reopened=load_mesh(archive.read(saved['project']['meshes'][1]['path']))
        assert reopened.metadata[METADATA_KEY]==doc
        assert apply_edit(doc,{'kind':'radius','feature':'feature-0','radius':1.1},0)['revision']==1
        report['checks'].append('native project original+rebuilt history, controls without sculpt history, reopen and precise edit')
        report.update(status='passed',job=identity,surface=job.surface_report)
    except Exception as error:
        report.update(status='failed',error=str(error));raise
    finally:
        (root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
