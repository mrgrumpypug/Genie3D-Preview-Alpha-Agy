"""Frozen synchronized-clearance and fresh hybrid-edit qualification."""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import sys
import time
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from genie3d_api.surfaces import path_clearance_v3 as path, synchronized_edit_v3 as sync, edited_detail_v3 as edit, detail_atlas_v3 as detail, atlas_v3, organic_v3, intent
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from scripts.diagnostics import surface_v3_edited_detail_verify as prior, surface_v3_organic_family_verify as family
from scripts.diagnostics.surface_v3_representation_verify import read,write,sha,evaluator_agreement,sampled_error
from scripts.diagnostics.surface_v3_organic_verify import region_error
OLD=ROOT/'output/verification/surface-v3-stage5i-fixture-20261113-a'
OLD_RUN=ROOT/'output/verification/surface-v3-stage5i-final-20261113-a'
OLD_PROOF=ROOT/'output/verification/surface-v3-stage5i-20261113-checkpoint'
PROFILE=ROOT/'docs/agent/SURFACE_V3_STAGE5J_PROFILE.json'
FRESH=ROOT/'docs/agent/SURFACE_V3_STAGE5J_FRESH_PROFILE.json'
CODE=prior.CODE+['genie3d_api/surfaces/path_clearance_v3.py','genie3d_api/surfaces/synchronized_edit_v3.py','scripts/diagnostics/surface_v3_path_clearance_verify.py','tests/test_surface_path_clearance.py','scripts/diagnostics/surface_v3_path_clearance_resume.py','tests/test_surface_path_controls.py']


def snapshot():return {f:sha(ROOT/f) for f in CODE}


def controls():
    a=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
    small=np.array([[0.,0.,0.],[1.,0.,0.],[0.,.1,0.]])
    b=np.array([[2.,0.,0.],[2.1,0.,0.],[2.,.05,0.]])
    target=small.copy();target[1,0]=3.
    tangent=np.array([[-1.,1.,0.],[-1.3,.8,0.],[-1.2,.7,0.]])
    edge=np.array([[-2.,.2,-.2],[-2.,.2,.2],[-2.,.8,0.]])
    return [('co-motion',a,a+[0,0,.001],a+[0,0,1],a+[0,0,1.001],True),
            ('deforming-safe',small,b,target,b+[0,0,1.],True),
            ('vertex-face',a,a*.2+[.1,.1,1.],a,a*.2+[.1,.1,-1.],False),
            ('edge-edge',a,edge,a,edge+[4.,0,0],False),
            ('coplanar',a,a*.2+[2.,.1,0],a,a*.2+[-2.,.1,0],False),
            ('instant-tangent',a,tangent,a,tangent+[2.,-2.,0.],False),
            ('below-margin',a,a+[0,0,1e-11],a,a+[0,0,1e-11],True),
            ('safe-margin',a,a+[0,0,1e-8],a+[0,0,1],a+[0,0,1.00000001],False),
            ('moving-below-margin',a,a+[0,0,1e-11],a+[0,0,1e-5],(a+[0,0,1e-11])+[0,0,1e-5],False),
            ('moving-representable-safe-gap',a,a+[0,0,1e-8],a+[0,0,1e-5],(a+[0,0,1e-8])+[0,0,1e-5],True)]


def freeze(output):
    previous=prior.load_fixture(OLD);baseline=read(OLD_RUN/'report.json');oldproof=read(OLD_PROOF/'independent-final.json');receipt=read(OLD_PROOF/'final-checkpoint.json')
    if not oldproof['passed'] or oldproof['run_sha256']!=sha(OLD_RUN/'report.json') or receipt['report_sha256']!=sha(OLD_RUN/'report.json'):raise ValueError('Stage5i evidence binding changed')
    output.mkdir(parents=True,exist_ok=False);code=snapshot();profile=read(PROFILE);path.validate_profile(profile)
    write(output/'clearance-profile.json',profile);write(output/'fresh-profile.json',read(FRESH));write(output/'recipe-code.json',code)
    for name in ['profile.json','representation-profile.json','projection-profile.json','authoring-profile.json','detail-profile.json','edit-profile.json']:shutil.copyfile(OLD/name,output/name)
    retained=[];audits={}
    for case,row in zip(previous['cases'],baseline['cases']):
        name=case['name'];shutil.copytree(OLD/name,output/name)
        source=family.load_npz(OLD/name/'input.npz')
        for audit_root in [OLD_RUN/name/'session/source-audit',OLD_RUN/name/'session/source-float32-audit']+[OLD_RUN/name/k/'validation'/p for k in ['translate','rotate','handle'] for p in ['candidate','candidate_float32']]:
            mesh=family.load_npz(audit_root/'mesh.npz')
            expected=source if audit_root.parent.name=='session' else family.load_npz(OLD_RUN/name/audit_root.parent.parent.name/'candidate.npz')
            vertices=expected.vertices.astype(np.float32).astype(float) if 'float32' in audit_root.name else expected.vertices
            if not np.array_equal(mesh.vertices,vertices) or not np.array_equal(mesh.faces,expected.faces):raise ValueError('Baseline audit geometry binding changed')
            native=read(audit_root/'native.json');report=read(audit_root/'report.json')
            if not native['no_detected_defects'] or any(report[k]!=v for k,v in native.items()):raise ValueError('Baseline native audit changed')
            for f in ['mesh.npz','native.json','report.json']:audits[str((audit_root/f).relative_to(ROOT)).replace('\\','/')]=sha(audit_root/f)
        for edit_row in row['edits']:
            kind=edit_row['kind'];folder=output/name/kind;folder.mkdir()
            for f in ['candidate.npz','candidate.glb','edit.json','report.json']:shutil.copyfile(OLD_RUN/name/kind/f,folder/f)
            candidate=family.load_npz(folder/'candidate.npz')
            if geometry_hash(candidate.vertices,candidate.faces)!=edit_row['candidate_sha256']:raise ValueError('Baseline candidate changed')
        retained.append(dict(case=case,report=row))
    write(output/'retained.json',retained);write(output/'reused-audits.json',audits)
    for name,a,b,ta,tb,expected in controls():
        folder=output/'controls'/name;folder.mkdir(parents=True)
        for label,vertices in [('source',np.r_[a,b]),('candidate',np.r_[ta,tb])]:np.savez(folder/(label+'.npz'),vertices=vertices,faces=np.array([[0,1,2],[3,4,5]]))
        family.load_npz(folder/'source.npz').export(folder/'source.glb');write(folder/'expected.json',dict(passed=expected,scope='Standalone pair path control; not a closed application mesh'))
    # Generator recipes and code are fixed above before new truth/noise exist.
    family.freeze(output/'family',FRESH)
    fresh=[];ep=read(output/'family/engine-profile.json')
    for case in read(FRESH)['cases']:
        name=case['name'];folder=output/name;shutil.copytree(output/'family'/name,folder)
        source=family.load_npz(folder/'input.npz');binding=intent.source_reference(source);graph=intent.load(folder/'graph/intent.json',source,binding);ann=read(folder/'annotation.json')
        write(folder/'binding.json',binding);write(folder/'engine-profile.json',ep);write(folder/'family-profile.json',read(FRESH))
        for f in ['cohorts.npz','truth-local.npz']:shutil.copyfile(output/'family'/('family-'+case['family'])/f,folder/f)
        record=dict(name=name,kind='regression',family=case['family'],input_valid=read(folder/'fixture-case.json')['input_valid'])
        try:
            if not record['input_valid']:raise ValueError('Fresh source/truth native audit failed')
            plan=atlas_v3.grid_plan(source,graph,binding,ann,ep,read(folder/'frame.json'));write(folder/'planning.json',plan)
            rp=read(output/'representation-profile.json');hp=read(output/'detail-profile.json');rp.update(cells_per_axis=hp['other_cells'],ridge=hp['other_ridge']);write(folder/'representation-profile.json',rp)
            rest=detail.build_rest(source,graph,binding,ann,ep,plan,rp,read(output/'authoring-profile.json'),read(output/'profile.json'),hp,output/('source-plan-'+name))
            write(folder/'rest.json',rest)
            operations,plan_receipt=prior.source_operations(folder,folder,source,graph,binding,ann,ep,read(output/'edit-profile.json'))
            plan_receipt['fresh_shape_noise']=True;plan_receipt['fresh_recipe_sha256']=sha(FRESH)
            write(folder/'operations.json',operations);write(folder/'source-edit-plan.json',plan_receipt)
            record.update(source_only_plan=True,bases=len(rest['patches']),abstentions=rest['abstentions'])
        except ValueError as error:record['source_plan_failure']=str(error)
        fresh.append(record);print(dict(fresh_source=record),flush=True)
    if snapshot()!=code:raise ValueError('Code changed during source freeze')
    assets={p.relative_to(output).as_posix():sha(p) for p in output.rglob('*') if p.is_file()}
    write(output/'fixture.json',dict(schema='genie.synchronized-clearance-fixture',version=1,assets_sha256=assets,code_sha256=code,native_sha256=sha(edit.NATIVE),
          retained_report_sha256=sha(OLD_RUN/'report.json'),retained_fixture_sha256=sha(OLD/'fixture.json'),retained_independent_sha256=sha(OLD_PROOF/'independent-final.json'),
          fresh=fresh,reused_endpoint_audits=32,reused_numeric_cage_comparisons=24,host_ram_reserve_bytes=0))
    print(dict(fixture_sha256=sha(output/'fixture.json')),flush=True)


def load_fixture(folder):
    value=read(folder/'fixture.json')
    if value['schema']!='genie.synchronized-clearance-fixture' or value['version'] not in (1,2):raise ValueError('Unsupported synchronized fixture')
    for f,h in value['assets_sha256'].items():
        if sha(folder/f)!=h:raise ValueError('Frozen synchronized asset changed:'+f)
    if snapshot()!=value['code_sha256'] or sha(edit.NATIVE)!=value['native_sha256']:raise ValueError('Frozen synchronized code/evaluator changed')
    for f,h in read(folder/'reused-audits.json').items():
        if sha(ROOT/f)!=h:raise ValueError('Reused endpoint audit changed:'+f)
    return value


def retained(fixture,output,profile):
    rows=[]
    for record in read(fixture/'retained.json'):
        case=record['case'];name=case['name'];source=family.load_npz(fixture/name/'input.npz')
        for old in record['report']['edits']:
            kind=old['kind'];root=output/name/kind;root.mkdir(parents=True);candidate=family.load_npz(fixture/name/kind/'candidate.npz')
            if kind=='identity':
                row=dict(name=name,kind=kind,identity_exact=old['identity_exact'],clearance_reused_from_parent=True,structurally_qualified=old['structurally_qualified'],qualified=False)
            else:
                print('retained-path '+name+' '+kind,flush=True);clearance=path.both(source,candidate,profile);oldgate=old['validation']
                others=bool(oldgate['topology'] and oldgate['orientation']['passed'] and oldgate['orientation_float32']['passed'] and all(a['no_detected_defects'] for a in oldgate['audits'].values()) and old['protection']['passed'] and old['exact_locks_export_faces'] and old['oracle']['passed'] and old['oracle']['exported_float32_exact'] and all(e['passed'] for g in old['evaluator'].values() for e in g.values()))
                structural=bool(others and clearance['passed'])
                row=dict(name=name,kind=kind,old_structurally_qualified=old['structurally_qualified'],structurally_qualified=structural,qualified=bool(case['kind']=='regression' and structural and old['quality']),
                         other_gates_reused_verified=others,clearance=clearance,reused_native_endpoint_receipts=True,real_quality_approved=False,product_approved=False)
            original=fixture/name/('source.glb' if case['kind']=='real' else 'input.glb')
            shutil.copyfile(fixture/name/kind/'candidate.glb' if row['qualified'] else original,root/'delivered.glb');row['delivered_original_bytes_exact']=sha(root/'delivered.glb')==sha(original)
            write(root/'report.json',row);rows.append(row);print(dict(name=name,kind=kind,structural=row['structurally_qualified']),flush=True)
    return rows


def measure_controls(fixture,output,profile):
    rows=[]
    for folder in sorted((fixture/'controls').iterdir()):
        source,candidate=[family.load_npz(folder/(n+'.npz')) for n in ['source','candidate']];expected=read(folder/'expected.json')['passed']
        value=path.both(source,candidate,profile);root=output/'controls'/folder.name;root.mkdir(parents=True)
        row=dict(name=folder.name,expected=expected,actual=value['passed'],passed=value['passed']==expected,clearance=value)
        shutil.copyfile(folder/'source.glb',root/'delivered.glb');row['source_delivered_exact']=sha(folder/'source.glb')==sha(root/'delivered.glb');write(root/'report.json',row);rows.append(row)
    source,candidate=[family.load_npz(fixture/'controls/co-motion'/(n+'.npz')) for n in ['source','candidate']]
    original=path.certify(source,candidate,profile);negatives=[]
    for name in ['axis','hole','overlap','source','profile','frontier','pairs','gap']:
        changed=deepcopy(original)
        if name=='axis':changed['pairs'][0]['witnesses'][0]['axis']=[1.,0.,0.]
        elif name=='hole':changed['pairs'][0]['witnesses']=[]
        elif name=='overlap':changed['pairs'][0]['witnesses']*=2
        elif name=='source':changed['source_sha256']='0'*64
        elif name=='profile':changed['profile']['maximum_depth']=15
        elif name=='frontier':changed['legacy']['inconclusive_face_pairs']=[]
        elif name=='pairs':changed['pairs']=[]
        else:changed['pairs'][0]['minimum_gap_l1']+=1.
        changed['witness_sha256']=digest(changed['pairs']);reason=None
        try:path.verify(changed,source,candidate,profile)
        except ValueError as error:reason=str(error)
        root=output/'negatives'/name;root.mkdir(parents=True);shutil.copyfile(fixture/'controls/co-motion/source.glb',root/'delivered.glb')
        row=dict(name=name,passed=reason is not None,reason=reason,source_delivered_exact=sha(root/'delivered.glb')==sha(fixture/'controls/co-motion/source.glb'));write(root/'report.json',row);negatives.append(row)
    return rows,negatives


def oracle_evidence(error,affine,extent,exact):
    return dict(canonical_maximum=error,affine_maximum=affine,passed=bool(error<=extent*1e-12 and (affine is None or affine<=extent*1e-12)),exported_float32_exact=exact)


def run_fresh(fixture,output,case,profile):
    name=case['name'];folder=fixture/name;root=output/name;root.mkdir();record=dict(name=name,edits=[],fresh_shape_pose_noise=True,real_quality_approved=False,product_approved=False)
    source,binding,graph,ann,pp=prior.previous.frozen_case(folder)
    if 'source_plan_failure' in case:
        record.update(source_plan_failure=case['source_plan_failure'],qualified=False);shutil.copyfile(folder/'input.glb',root/'delivered.glb');write(root/'report.json',record);return record
    print('fresh-parent '+name,flush=True)
    try:
        parent,parent_mesh,parent_report=detail.author(read(folder/'rest.json'),source,graph,binding,root/'parent-author')
    except ValueError as error:
        record.update(parent_failure=str(error),qualified=False);shutil.copyfile(folder/'input.glb',root/'delivered.glb');write(root/'report.json',record);return record
    detail.save(root/'parent.json',parent,source,graph,binding);np.savez(root/'parent-candidate.npz',vertices=parent_mesh.vertices,faces=parent_mesh.faces)
    record['parent_fit']=parent_report;layout=organic_v3.plan(source,graph,binding,ann,pp);g=layout['weights'];truth=family.load_npz(folder/'truth.npz');source32=load_mesh((folder/'input.glb').read_bytes())
    with edit.Session(parent,source,graph,binding,read(fixture/'edit-profile.json'),root/'session') as session:
        tokens=dict(expected_parent_sha256=session.parent_sha256,expected_revision=0)
        for operation in read(folder/'operations.json'):
            kind=operation['kind'];child=root/kind;child.mkdir();row=dict(kind=kind,qualified=False,structurally_qualified=False)
            print('fresh-edit '+name+' '+kind,flush=True)
            try:
                value,candidate,fit=session.author(operation,child/'author',**tokens);session.save(child/'edit.json',value,**tokens)
                np.savez(child/'candidate.npz',vertices=candidate.vertices,faces=candidate.faces);candidate.export(child/'candidate.glb');exported=load_mesh((child/'candidate.glb').read_bytes())
                row['fit']=fit;row['candidate_sha256']=value['result_sha256']
                row['validation']=sync.qualify(session,value,candidate,child/'validation',clearance_profile=profile,**tokens)
                row['protection']=prior.previous.protection(case,folder,source,exported,layout)[0]
                expected,active=prior.oracle(source,parent_mesh,parent,session.root,child/'author',operation,g)
                error=float(np.linalg.norm(expected.vertices-candidate.vertices,axis=1).max());affine=None
                if kind in ['identity','translate','rotate']:affine=float(np.linalg.norm(prior.affine_oracle(source,parent_mesh,operation,g,active)-candidate.vertices,axis=1).max())
                exact=bool(np.array_equal(candidate.vertices[g==0],source.vertices[g==0]) and np.array_equal(exported.vertices[g==0],source32.vertices[g==0]) and np.array_equal(exported.faces,source.faces) and np.array_equal(exported.vertices,candidate.vertices.astype(np.float32).astype(float)))
                row['oracle']=oracle_evidence(error,affine,max(source.extents),exact)
                row['identity_exact']=bool(np.array_equal(candidate.vertices,parent_mesh.vertices)) if kind=='identity' else None
                dt,_=prior.oracle(source,truth,parent,session.root,child/'author',operation,g);ds,_=prior.oracle(source,source,parent,session.root,child/'author',operation,g)
                np.savez(child/'deformed-truth.npz',vertices=dt.vertices,faces=dt.faces);np.savez(child/'deformed-source.npz',vertices=ds.vertices,faces=ds.faces)
                scores={}
                with np.load(folder/'cohorts.npz',allow_pickle=False) as cohorts:
                    for label in ['core','collar']:
                        before,after=region_error(ds,dt,cohorts[label]),region_error(exported,dt,cohorts[label]);scores[label]=dict(before=before,after=after,reduction=1-after['rms']/before['rms'],cohort_size=len(cohorts[label]))
                rp=read(folder/'representation-profile.json');samples=sampled_error(ds,exported,dt,expected,rp);floor=float(np.linalg.norm(source.vertices-source32.vertices,axis=1).max())
                quality=bool(scores['core']['reduction']>=rp['minimum_core_truth_reduction'] and scores['collar']['after']['rms']<=scores['collar']['before']['rms']+floor and all(s['candidate_truth']['rms']<=s['source_truth']['rms']+floor and s['candidate_target']['rms']<=max(source.extents)*rp['maximum_target_rms_extent_fraction'] for s in samples.values()))
                selected=[value['charts'][0],value['charts'][-1]] if kind=='rotate' else ([next(p for p in value['charts'] if p['id']==operation['chart_id'])] if kind=='handle' else [])
                row['evaluator']={}
                for p in selected:
                    destination=child/('evaluator-'+p['id']);destination.mkdir();row['evaluator'][p['id']]=evaluator_agreement(p['surface'],destination)
                structural=bool(exact and row['oracle']['passed'] and row['validation']['structurally_qualified'] and row['protection']['passed'] and (kind!='identity' or row['identity_exact']) and all(e['passed'] for group in row['evaluator'].values() for e in group.values()))
                row.update(scores=scores,samples=samples,quality=quality,structurally_qualified=structural,qualified=bool(structural and quality))
            except ValueError as error:row['failure']=str(error)
            shutil.copyfile(child/'candidate.glb' if row['qualified'] else folder/'input.glb',child/'delivered.glb');row['delivered_original_bytes_exact']=sha(child/'delivered.glb')==sha(folder/'input.glb')
            write(child/'report.json',row);record['edits'].append(row);print(dict(name=name,kind=kind,structural=row['structurally_qualified'],qualified=row['qualified'],failure=row.get('failure')),flush=True)
    record['session_closed']=bool(session.closed and not session._charts and session._base_mesh is None)
    if (root/'handle/edit.json').exists():
        with edit.Session(parent,source,graph,binding,read(fixture/'edit-profile.json'),root/'fresh-session') as fresh:
            tokens=dict(expected_parent_sha256=fresh.parent_sha256,expected_revision=0);value=fresh.load(root/'handle/edit.json',**tokens);restored,_=fresh.restore(value,root/'fresh-handle-replay',**tokens)
            record['fresh_session_persistence_exact']=bool(np.array_equal(restored.vertices,family.load_npz(root/'handle/candidate.npz').vertices))
    record['source_graph_unchanged']=bool(geometry_hash(source.vertices,source.faces)==binding['geometry_sha256'] and digest(graph.graph)==parent['rest']['graph_sha256'])
    write(root/'report.json',record);return record


def run(fixture,output):
    manifest=load_fixture(fixture);output.mkdir(parents=True,exist_ok=False);start=time.monotonic();profile=read(fixture/'clearance-profile.json')
    with family.Resources() as resources:
        old=retained(fixture,output,profile);control_rows,negatives=measure_controls(fixture,output,profile)
        fresh=[run_fresh(fixture,output,c,profile) for c in manifest['fresh']]
    load_fixture(fixture)
    value=dict(schema='genie.synchronized-clearance-results',version=1,fixture_sha256=sha(fixture/'fixture.json'),retained=old,controls=control_rows,negatives=negatives,fresh=fresh,
               seconds=time.monotonic()-start,resources=resources.data,reused_endpoint_audits=32,reused_numeric_cage_comparisons=24,real_quality_approved=False,product_approved=False)
    write(output/'report.json',value);print(dict(seconds=value['seconds'],resources=resources.data,retained_structural=sum(r['structurally_qualified'] for r in old),fresh_qualified=sum(r['qualified'] for c in fresh for r in c['edits'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['freeze','run']);parser.add_argument('--fixture',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.action=='freeze':
        with family.Resources() as resource:freeze(args.output.resolve())
        write(args.output/'freeze-resources.json',resource.data)
    else:
        if args.fixture is None:parser.error('--fixture required')
        run(args.fixture.resolve(),args.output.resolve())
