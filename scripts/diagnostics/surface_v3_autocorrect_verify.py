"""Frozen Stage3 local proof. Truth is evaluation-only; no app/model inference."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
import psutil
import trimesh

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.analysis_v3 import analyze,geometry_hash
from genie3d_api.surfaces import intent
from genie3d_api.surfaces.autocorrect import propose,qualify,digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.features_v2 import recover_target
from scripts.diagnostics.surface_v2_features_verify import boss

PROFILE=Path(__file__).resolve().parents[2]/'docs/agent/SURFACE_V3_STAGE3_PROFILE.json'


def fixture(family,seed,transform=None):
    clean=boss()
    for _ in range(family['subdivisions']):clean=clean.subdivide()
    source=clean.copy();rng=np.random.default_rng(seed)
    source.vertices+=rng.normal(0,max(clean.extents)*family['normal_noise_extent_sigma'],(len(source.vertices),1))*clean.vertex_normals
    matrix=np.eye(4);scale=1.
    if transform:
        scale=transform['scale'];matrix=trimesh.transformations.rotation_matrix(np.radians(transform['angle_degrees']),[1.,2.,3.])
        matrix[:3,:3]*=scale;matrix[:3,3]=np.asarray([.37,-.21,.43])*scale
        clean.apply_transform(matrix);source.apply_transform(matrix)
    return clean,source,matrix,scale


def _metrics(points,truth,ids):
    ids=np.asarray(ids,dtype=int)
    if not len(ids):return None
    error=np.linalg.norm(points[ids]-truth[ids],axis=1)
    return dict(count=len(ids),rms=float(np.sqrt(np.mean(error**2))),p95=float(np.quantile(error,.95)),maximum=float(error.max()))


def evaluate(clean,source,candidate,matrix,scale,floor):
    """Clean geometry and fixture dimensions are available only here."""
    p=np.asarray(source.vertices);q=np.asarray(candidate.mesh.vertices);truth=np.asarray(clean.vertices)
    moved=np.asarray(candidate.receipt['moved_vertices'],dtype=int);exterior=np.setdiff1d(np.arange(len(p)),moved)
    local=trimesh.transform_points(truth,np.linalg.inv(matrix));radial=np.linalg.norm(local[:,:2],axis=1)
    attachment=np.flatnonzero((abs(local[:,2]-.1)<.05)&(abs(radial-.45)<.06))
    regions={}
    for name,ids in [('core',candidate.receipt['core_vertices']),('collar',candidate.receipt['collar_vertices']),('attachment',attachment),('exterior',exterior)]:
        before,after=_metrics(p,truth,ids),_metrics(q,truth,ids)
        reduction=None if before is None or before['rms']==0 else 1-after['rms']/before['rms']
        regions[name]=dict(before=before,after=after,noise_reduction=reduction)
    fit=candidate.receipt['fit'];axis=matrix[:3,:3]@np.array([0.,0.,1.]);axis/=np.linalg.norm(axis)
    radius_error=None if fit is None else abs(fit['radius']/(.45*scale)-1)
    axis_error=None if fit is None else float(np.degrees(np.arccos(np.clip(abs(np.asarray(fit['axis'])@axis),0,1))))
    core=np.asarray(candidate.receipt['core_vertices'],dtype=int);circularity=None
    if len(core):
        values=trimesh.transform_points(q[core],np.linalg.inv(matrix));r=np.linalg.norm(values[:,:2],axis=1)
        circularity=dict(radius_p95_relative_error=float(np.quantile(abs(r-.45),.95)/.45),cross_section_radial_spread_fraction=float((np.quantile(r,.95)-np.quantile(r,.05))/.45))
    core_pass=regions['core']['noise_reduction'] is not None and regions['core']['noise_reduction']>=.5
    collar=regions['collar'];collar_pass=collar['before'] is None or collar['after']['rms']<=collar['before']['rms']+floor
    return dict(regions=regions,radius_relative_error=radius_error,axis_error_degrees=axis_error,circularity=circularity,
                passed=bool(core_pass and collar_pass and radius_error is not None and radius_error<=.01 and axis_error<=.5),
                scope='Frozen controlled synthetic truth only; no truth enters candidate generation')


def baseline_worker(input_path,output,seed):
    from genie3d_api.surfaces.rebuild_v2 import rebuild
    with np.load(input_path,allow_pickle=False) as data:source=trimesh.Trimesh(data['vertices'],data['faces'],process=False)
    _,_,_,report=rebuild(source,Path(output)/'rebuild',target_quads=800,seed=seed)
    (Path(output)/'baseline-result.json').write_text(json.dumps(report,indent=2))


def legacy_rebuild(source_path,folder,seed):
    from genie3d_api.surfaces.quad_layout_v2 import terminate_tree
    folder.mkdir();started=time.monotonic()
    with (folder/'worker.log').open('wb') as log:
        proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--baseline-worker',str(source_path),str(folder),str(seed)],stdout=log,stderr=log,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            while proc.poll() is None:
                if time.monotonic()-started>120:terminate_tree(proc);return dict(status='timeout-unqualified',seconds=time.monotonic()-started,accepted=False)
                time.sleep(.2)
            path=folder/'baseline-result.json'
            if proc.returncode or not path.exists():return dict(status='failed-unqualified',exit_code=proc.returncode,seconds=time.monotonic()-started,accepted=False,details='Owned worker.log and retained partial artifacts')
            return dict(status='completed-unqualified',seconds=time.monotonic()-started,accepted=False,rebuild=json.loads(path.read_text()))
        finally:
            if proc.poll() is None:terminate_tree(proc)


def run_case(root,name,family,seed,profile,transform=None,baseline=False):
    folder=root/name;folder.mkdir();clean,source,matrix,scale=fixture(family,seed,transform)
    source_hash=geometry_hash(source.vertices,source.faces)
    np.savez(folder/'source.npz',vertices=source.vertices,faces=source.faces)
    np.savez(folder/'evaluation-only-truth.npz',vertices=clean.vertices,faces=clean.faces)
    source.export(folder/'original.glb');clean.export(folder/'evaluation-only-truth.glb')
    reloaded=load_mesh((folder/'original.glb').read_bytes())
    if not np.array_equal(reloaded.faces,source.faces) or not np.array_equal(reloaded.vertices,np.asarray(source.vertices,dtype=np.float32).astype(float)):
        raise ValueError('Cannot establish ordered source Float32 export correspondence')
    floor=float(np.linalg.norm(source.vertices-reloaded.vertices,axis=1).max())
    analysis=analyze(source);binding=intent.source_reference(source);bundle=intent.from_analysis(analysis,source,binding)
    intent.save(folder/'graph'/'intent.json',bundle,source,binding)
    graph_hash=digest(bundle.graph);candidate=propose(source,bundle,binding,profile)
    intent._atomic(folder/'candidate-receipt.json',intent._json(candidate.receipt,intent.MAX_ARTIFACT_BYTES))
    # Exercise persisted receipt rather than trusting a live mutable dict.
    candidate.receipt=json.loads((folder/'candidate-receipt.json').read_bytes())
    validation=qualify(source,bundle,binding,profile,candidate,folder/'validation')
    candidate.mesh.export(folder/'candidate.glb');rendered=load_mesh((folder/'candidate.glb').read_bytes())
    moved=np.asarray(candidate.receipt['moved_vertices'],dtype=int);outside=np.setdiff1d(np.arange(len(source.vertices)),moved)
    export_preserved=bool(np.array_equal(rendered.faces,source.faces) and np.array_equal(rendered.vertices[outside],reloaded.vertices[outside]))
    evaluation=evaluate(clean,source,candidate,matrix,scale,floor)
    decision='correct' if validation['structurally_qualified'] and evaluation['passed'] and export_preserved else ('preserve' if candidate.receipt['choice']=='preserve' else 'reject')
    case=dict(name=name,family=family['id'],seed=seed,transform=transform,source_sha256=source_hash,profile_sha256=digest(profile),graph_sha256=graph_hash,
        vertices=len(source.vertices),triangles=len(source.faces),protected=len(analysis['protected_vertices']),proposal=candidate.receipt['choice'],
        decision=decision,experimental_only=True,source_float32_max_error=floor,export_exterior_preserved=export_preserved,
        core=len(candidate.receipt['core_vertices']),collar=len(candidate.receipt['collar_vertices']),evaluation=evaluation,validation=validation)
    decision_receipt=dict(schema='genie.geometry-correction-decision',version=1,choice=decision,experimental_only=True,production_approved=False,
        source_sha256=source_hash,parent_graph=candidate.receipt['parent_graph'],profile_sha256=digest(profile),candidate_sha256=candidate.receipt['candidate_sha256'],
        validation_sha256=digest(validation),evaluation_sha256=digest(evaluation),output_artifact='candidate.glb',
        output_sha256=hashlib.sha256((folder/'candidate.glb').read_bytes()).hexdigest())
    intent._atomic(folder/'decision.json',intent._json(decision_receipt,intent.MAX_ARTIFACT_BYTES))
    if baseline:
        legacy,legacy_report=recover_target(source,seed=seed);legacy.export(folder/'legacy-recover-target.glb')
        # Same original IDs/measurement domains, no reclassification for the baseline.
        comparison=copy.copy(candidate);comparison.mesh=legacy
        cylinders=[f for f in legacy_report['features'] if f['kind']=='cylinder']
        cylinders.sort(key=lambda f:-(f['high']-f['low']))
        comparison.receipt=dict(candidate.receipt,fit=cylinders[0] if cylinders else None)
        case['recover_target_comparison']=evaluate(clean,source,comparison,matrix,scale,floor)
        case['recover_target_comparison']['changes_exterior']=bool(not np.array_equal(legacy.vertices[outside],source.vertices[outside]))
        case['recover_target_comparison']['accepted']=False
        case['recover_target_comparison']['note']='Legacy proposal on identical source, measured on the same local domains; not independently promoted'
        if family['id']=='original':case['v2_full_rebuild']=legacy_rebuild(folder/'source.npz',folder/'legacy-full-rebuild',seed)
    if geometry_hash(source.vertices,source.faces)!=source_hash or digest(bundle.graph)!=graph_hash:raise RuntimeError('Immutable source/graph changed')
    case['source_and_graph_unchanged']=True
    (folder/'report.json').write_text(json.dumps(case,indent=2))
    print(json.dumps(dict(name=name,decision=decision,core=case['core'],collar=case['collar'],truth_pass=evaluation['passed'],reasons=validation['reasons'])),flush=True)
    return case


def preview(root,cases):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    selected=next((c for c in cases if c['decision']=='correct'),None)
    if selected is None:return
    folder=root/selected['name'];receipt=json.loads((folder/'candidate-receipt.json').read_text());ids=np.asarray(receipt['core_vertices'])
    with np.load(folder/'source.npz',allow_pickle=False) as data:p=data['vertices'];faces=data['faces']
    with np.load(folder/'evaluation-only-truth.npz',allow_pickle=False) as data:truth=data['vertices']
    q=load_mesh((folder/'candidate.glb').read_bytes()).vertices
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    bins=np.linspace(0,max(np.linalg.norm(p[ids]-truth[ids],axis=1).max(),np.linalg.norm(q[ids]-truth[ids],axis=1).max()),45)
    axes[0].hist(np.linalg.norm(p[ids]-truth[ids],axis=1),bins=bins,alpha=.6,label='Original');axes[0].hist(np.linalg.norm(q[ids]-truth[ids],axis=1),bins=bins,alpha=.6,label='Candidate Float32')
    axes[0].set(xlabel='Core error to evaluation-only truth (model units)',ylabel='Source vertex count',title='Same frozen core vertex IDs');axes[0].legend()
    moved=np.linalg.norm(q-p,axis=1);axes[1].scatter(p[:,2],moved,s=1,color='#537c93');axes[1].set(xlabel='Source Z (model units)',ylabel='Displacement including Float32 export error',title='Bounded correction with fixed exterior')
    fig.suptitle(selected['name']+' — local synthetic proof; no production promotion');fig.tight_layout();fig.savefig(root/'proof-preview.png',dpi=150);plt.close(fig)


def main():
    if len(sys.argv)>1 and sys.argv[1]=='--baseline-worker':
        baseline_worker(Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4]));return
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True);parser.add_argument('--development-only',action='store_true');parser.add_argument('--skip-baselines',action='store_true')
    args=parser.parse_args();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    profile=json.loads(PROFILE.read_text());(root/'frozen-profile.json').write_text(json.dumps(profile,indent=2));profile_hash=digest(profile)
    process=psutil.Process();stop=threading.Event();started=time.monotonic();resources=dict(peak_sampled_process_tree_rss_bytes=0,minimum_available_ram_bytes=psutil.virtual_memory().available,available_ram_reserve_bytes=0)
    def sample():
        while not stop.is_set():
            try:resources['peak_sampled_process_tree_rss_bytes']=max(resources['peak_sampled_process_tree_rss_bytes'],sum(p.memory_info().rss for p in [process,*process.children(recursive=True)] if p.is_running()))
            except psutil.NoSuchProcess:pass
            resources['minimum_available_ram_bytes']=min(resources['minimum_available_ram_bytes'],psutil.virtual_memory().available);stop.wait(.1)
    sampler=threading.Thread(target=sample,daemon=True);sampler.start();report=dict(status='running',profile_sha256=profile_hash,cases=[],resources=resources,heldout_run=not args.development_only,baselines_run=not args.skip_baselines)
    try:
        for family in profile['families']:
            for seed in profile['development_seeds']:
                name=family['id']+'-'+str(seed)
                report['cases'].append(run_case(root,name,family,seed,profile,baseline=not args.skip_baselines))
        if not args.development_only:
            family=next(f for f in profile['families'] if f['id']=='dense-low-noise')
            for seed,transform in zip(profile['heldout_seeds'],profile['heldout_transforms']):
                report['cases'].append(run_case(root,'heldout-'+str(seed),family,seed,profile,transform))
        preview(root,report['cases']);report.update(status='completed-local-experiment',qualified_local_cases=sum(c['decision']=='correct' for c in report['cases']),production_approved=False)
        report['code_sha256']={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ('genie3d_api/surfaces/autocorrect.py','scripts/diagnostics/surface_v3_autocorrect_verify.py')}
    except BaseException as error:
        report.update(status='failed',error=f'{type(error).__name__}: {error}');raise
    finally:
        stop.set();sampler.join(2);resources['seconds']=time.monotonic()-started
        (root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(status=report['status'],qualified_local_cases=report['qualified_local_cases'],resources=resources)),flush=True)


if __name__=='__main__':main()
