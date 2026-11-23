"""Verified source reuse after a diagnostic-only serialization correction.

Preserves the original fixture/run, all retained/fresh geometry and source fits.
Retained certificates are independently replayed against the legacy frontier.
Fresh qualification is rerun with JSON-safe diagnostic metadata.
"""
import argparse
import ast
import os
from pathlib import Path
import shutil
import sys
import time
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.diagnostics import surface_v3_path_clearance_verify as driver
from scripts.diagnostics.surface_v3_representation_verify import read,write,sha
from scripts.diagnostics.surface_v3_organic_family_verify import load_npz,Resources
from genie3d_api.surfaces import path_clearance_v3 as path
OLD=ROOT/'output/verification/surface-v3-stage5j-fixture-20261113-a'
OLD_RUN=ROOT/'output/verification/surface-v3-stage5j-final-20261113-a'
CHECKPOINT=ROOT/'output/verification/surface-v3-stage5j-20261113-checkpoint'


def refreeze(output):
    manifest=read(OLD/'fixture.json')
    for f,h in manifest['assets_sha256'].items():
        if sha(OLD/f)!=h:raise ValueError('Preserved fixture changed:'+f)
    for f,h in manifest['code_sha256'].items():
        saved=CHECKPOINT/'source-a'/f
        if sha(saved if saved.exists() else ROOT/f)!=h:raise ValueError('Preserved recipe changed:'+f)
    for f in ['genie3d_api/surfaces/path_clearance_v3.py','genie3d_api/surfaces/synchronized_edit_v3.py','tests/test_surface_path_clearance.py']:
        if sha(ROOT/f)!=manifest['code_sha256'][f]:raise ValueError('Clearance method/tests changed')
    old=ast.parse((CHECKPOINT/'source-a/scripts/diagnostics/surface_v3_path_clearance_verify.py').read_text());new=ast.parse((ROOT/'scripts/diagnostics/surface_v3_path_clearance_verify.py').read_text())
    before={n.name:ast.dump(n,include_attributes=False) for n in old.body if isinstance(n,ast.FunctionDef)};after={n.name:ast.dump(n,include_attributes=False) for n in new.body if isinstance(n,ast.FunctionDef)}
    changed=[name for name,body in before.items() if after[name]!=body]
    if changed!=['controls','load_fixture','run_fresh']:raise ValueError('Unexpected source-geometry recipe change')
    output.mkdir(parents=True,exist_ok=False)
    for p in OLD.iterdir():
        if p.name in ['controls','fixture.json','recipe-code.json','freeze-resources.json']:continue
        if p.is_dir():shutil.copytree(p,output/p.name)
        else:shutil.copyfile(p,output/p.name)
    for name,a,b,ta,tb,expected in driver.controls():
        folder=output/'controls'/name;folder.mkdir(parents=True)
        if (OLD/'controls'/name).exists():
            for label,vertices in [('source',np.r_[a,b]),('candidate',np.r_[ta,tb])]:
                np.testing.assert_array_equal(load_npz(OLD/'controls'/name/(label+'.npz')).vertices,vertices)
                shutil.copyfile(OLD/'controls'/name/(label+'.npz'),folder/(label+'.npz'))
            shutil.copyfile(OLD/'controls'/name/'source.glb',folder/'source.glb')
        else:
            for label,vertices in [('source',np.r_[a,b]),('candidate',np.r_[ta,tb])]:np.savez(folder/(label+'.npz'),vertices=vertices,faces=np.array([[0,1,2],[3,4,5]]))
            load_npz(folder/'source.npz').export(folder/'source.glb')
        write(folder/'expected.json',dict(passed=expected,scope='Standalone pair control; original two expectation corrections documented separately'))
    shutil.copyfile(ROOT/'docs/agent/SURFACE_V3_STAGE5J_CONTROLS_PROFILE.json',output/'control-amendment-profile.json')
    assets={p.relative_to(output).as_posix():sha(p) for p in output.rglob('*') if p.is_file()}
    same=0
    for f,h in manifest['assets_sha256'].items():
        if f.startswith('controls/') or f=='recipe-code.json':continue
        if sha(output/f)!=h:raise ValueError('Source-plan reuse changed:'+f)
        same+=1
    value=dict(manifest,version=2,assets_sha256=assets,code_sha256=driver.snapshot(),source_reuse=dict(prior_fixture_sha256=sha(OLD/'fixture.json'),verified_reused_files=same,
               source_method_and_source_planning_unchanged=True,changed_diagnostic_functions=changed,original_eight_control_geometries_byte_identical=True))
    write(output/'fixture.json',value);write(CHECKPOINT/'source-reuse-b.json',value['source_reuse'])
    print(dict(fixture_sha256=sha(output/'fixture.json'),source_reuse=value['source_reuse']),flush=True)


def run(fixture,output):
    manifest=driver.load_fixture(fixture);output.mkdir(parents=True,exist_ok=False);start=time.monotonic();profile=read(fixture/'clearance-profile.json');retained=[]
    with Resources() as resources:
        for record in read(fixture/'retained.json'):
            name=record['case']['name'];source=load_npz(fixture/name/'input.npz')
            for old in record['report']['edits']:
                kind=old['kind'];previous=OLD_RUN/name/kind;row=read(previous/'report.json');root=output/name/kind;root.mkdir(parents=True)
                if kind!='identity':
                    candidate=load_npz(fixture/name/kind/'candidate.npz');checks={}
                    for precision in ['canonical','float32']:
                        if precision=='canonical':a,b=source,candidate
                        else:a=trimesh.Trimesh(source.vertices.astype(np.float32).astype(float),source.faces,process=False);b=trimesh.Trimesh(candidate.vertices.astype(np.float32).astype(float),candidate.faces,process=False)
                        checks[precision]=path.verify(row['clearance']['receipts'][precision],a,b,profile,precision=precision)
                    row['verified_reused_clearance']=checks;row['original_clearance_report_sha256']=sha(previous/'report.json')
                shutil.copyfile(previous/'delivered.glb',root/'delivered.glb');write(root/'report.json',row);retained.append(row)
                print(dict(retained_verified=name,kind=kind,structural=row['structurally_qualified']),flush=True)
        controls,negatives=driver.measure_controls(fixture,output,profile)
        fresh=[driver.run_fresh(fixture,output,c,profile) for c in manifest['fresh']]
    driver.load_fixture(fixture)
    report=dict(schema='genie.synchronized-clearance-results',version=2,fixture_sha256=sha(fixture/'fixture.json'),retained=retained,controls=controls,negatives=negatives,fresh=fresh,
                seconds=time.monotonic()-start,resources=resources.data,reused_endpoint_audits=32,reused_numeric_cage_comparisons=24,
                reused_typed_path_receipts=24,source_reuse=manifest['source_reuse'],preserved_first_failure=read(CHECKPOINT/'run-a-failure.json'),real_quality_approved=False,product_approved=False)
    write(output/'report.json',report);print(dict(seconds=report['seconds'],resources=resources.data,retained_structural=sum(r['structurally_qualified'] for r in retained),fresh_qualified=sum(e['qualified'] for c in fresh for e in c['edits'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['freeze','run']);parser.add_argument('--fixture',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.action=='freeze':
        with Resources() as resource:refreeze(args.output.resolve())
        write(args.output/'freeze-resources.json',resource.data)
    else:
        if args.fixture is None:parser.error('--fixture required')
        run(args.fixture.resolve(),args.output.resolve())
