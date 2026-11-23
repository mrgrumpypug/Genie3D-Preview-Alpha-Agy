"""Separate, preregistered correction of two standalone control descriptions.

The main experiment, original inputs/results and clearance method stay intact.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse
from pathlib import Path
import sys
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from genie3d_api.surfaces import path_clearance_v3 as path
from scripts.diagnostics.surface_v3_representation_verify import read,write,sha
from scripts.diagnostics.surface_v3_organic_family_verify import load_npz
BASE=ROOT/'output/verification/surface-v3-stage5j-fixture-20261113-a'
RUN=ROOT/'output/verification/surface-v3-stage5j-final-20261113-a'
POLICY=ROOT/'docs/agent/SURFACE_V3_STAGE5J_PROFILE.json'
PROFILE=ROOT/'docs/agent/SURFACE_V3_STAGE5J_CONTROLS_PROFILE.json'
CODE=['genie3d_api/surfaces/path_clearance_v3.py','scripts/diagnostics/surface_v3_path_controls_verify.py','tests/test_surface_path_controls.py']


def run(output):
    output.mkdir(parents=True,exist_ok=False);fixture=output/'fixture';fixture.mkdir();profile=read(PROFILE)
    if sha(BASE/'fixture.json')!=profile['base_fixture_sha256']:raise ValueError('Amendment baseline changed')
    write(fixture/'profile.json',profile);write(fixture/'clearance-profile.json',read(POLICY));code={f:sha(ROOT/f) for f in CODE}
    originals={p.parent.name:read(p) for p in (RUN/'controls').glob('*/report.json')}
    if len(originals)!=8 or sum(r['passed'] for r in originals.values())!=6:raise ValueError('Original control results changed')
    original_hashes={name:sha(RUN/'controls'/name/'report.json') for name in originals}
    a=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
    for spec in profile['additional']:
        folder=fixture/spec['name'];folder.mkdir();points=np.r_[a,a+[0,0,spec['gap']]];faces=np.array([[0,1,2],[3,4,5]])
        for label,v in [('source',points),('candidate',points+[0,0,spec['translation_z']])]:np.savez(folder/(label+'.npz'),vertices=v,faces=faces)
        load_npz(folder/'source.npz').export(folder/'source.glb')
    assets={p.relative_to(fixture).as_posix():sha(p) for p in fixture.rglob('*') if p.is_file()}
    write(fixture/'fixture.json',dict(schema='genie.control-amendment-fixture',version=1,base_fixture_sha256=sha(BASE/'fixture.json'),original_reports_sha256=original_hashes,assets_sha256=assets,code_sha256=code))
    # All supplementary inputs and expected semantics are fixed above first.
    results=output/'results';results.mkdir();rows=[];corrections={s['original']:s for s in profile['corrections']}
    for name,old in sorted(originals.items()):
        correction=corrections.get(name);expected=correction['expected'] if correction else old['expected'];scope_check=True
        if name=='below-margin':
            source=load_npz(BASE/'controls'/name/'source.npz');candidate=load_npz(BASE/'controls'/name/'candidate.npz')
            scope_check=bool(np.array_equal(source.vertices,candidate.vertices) and all(not r['legacy']['inconclusive_face_pairs'] for r in old['clearance']['receipts'].values()))
        elif name=='safe-margin':
            candidate=load_npz(BASE/'controls'/name/'candidate.npz')
            scope_check=bool(np.array_equal(candidate.vertices[:3].astype(np.float32),candidate.vertices[3:].astype(np.float32)) and old['clearance']['receipts']['canonical']['passed'] and not old['clearance']['receipts']['float32']['passed'])
        rows.append(dict(name=name,label=correction['label'] if correction else name,original_registered_expected=old['expected'],original_registration_passed=old['passed'],amended_expected=expected,actual=old['actual'],semantic_check=scope_check,passed=bool(scope_check and old['actual']==expected),original_report_sha256=original_hashes[name]))
    for spec in profile['additional']:
        folder=fixture/spec['name'];source,candidate=[load_npz(folder/(n+'.npz')) for n in ['source','candidate']]
        value=path.both(source,candidate,read(POLICY));child=results/spec['name'];child.mkdir()
        row=dict(name=spec['name'],expected=spec['expected'],actual=value['passed'],passed=value['passed']==spec['expected'],clearance=value)
        import shutil
        shutil.copyfile(folder/'source.glb',child/'delivered.glb');row['source_delivered_exact']=sha(child/'delivered.glb')==sha(folder/'source.glb');write(child/'report.json',row);rows.append(row)
    for f,h in assets.items():
        if sha(fixture/f)!=h:raise ValueError('Supplement input changed')
    if {f:sha(ROOT/f) for f in CODE}!=code:raise ValueError('Supplement code changed')
    report=dict(schema='genie.control-amendment-results',version=1,fixture_sha256=sha(fixture/'fixture.json'),base_fixture_sha256=sha(BASE/'fixture.json'),original_registered_passes=6,original_registered_total=8,amended_passes=sum(r['passed'] for r in rows),amended_total=len(rows),cases=rows,all_original_geometries_and_raw_results_unchanged=True,clearance_policy_sha256=sha(POLICY),host_ram_reserve_bytes=0)
    write(results/'report.json',report);print({k:v for k,v in report.items() if k!='cases'},flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();run(args.output.resolve())
