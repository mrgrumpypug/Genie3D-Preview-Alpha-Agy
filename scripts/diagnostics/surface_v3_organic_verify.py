"""Freeze/measure annotated panda organic experiment, separate from production."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time

for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
import psutil
from PIL import Image
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces import intent,organic_v3
from genie3d_api.surfaces.analysis_v3 import analyze,geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import MaterialCamera,render_buffers,render_preview,look_at_camera
from scripts.diagnostics.surface_v2_relief_verify import depth,retention

BASE=Path('output/verification/surface-image-benchmark-20261107-a/panda')
PROFILE=Path('docs/agent/SURFACE_V3_STAGE4_PROFILE.json')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_fixture(folder):
    folder=Path(folder);manifest=json.loads((folder/'fixture.json').read_text())
    for name,value in manifest['sha256'].items():
        if sha(folder/name)!=value:raise ValueError('Frozen fixture asset changed: '+name)
    profile=json.loads((folder/'profile.json').read_text())
    if digest(profile)!=manifest['profile_sha256']:raise ValueError('Frozen profile mismatch')
    source=load_mesh((folder/'source.glb').read_bytes())
    binding=intent.source_reference(source,bytes_sha256=sha(folder/'source.glb'))
    graph=intent.load(folder/'graph/intent.json',source,binding)
    ann=json.loads((folder/'annotation.json').read_text());organic_v3.validate_annotation(ann,source)
    if digest(graph.graph)!=manifest['graph_sha256'] or digest(ann)!=manifest['annotation_sha256']:
        raise ValueError('Frozen graph/annotation manifest mismatch')
    return source,binding,graph,ann,profile,manifest


def freeze(folder,profile_path=PROFILE):
    folder.mkdir(parents=True,exist_ok=False);profile=json.loads(Path(profile_path).read_text())
    paths={'source.glb':BASE/'surface/original.glb','reference-camera.json':BASE/'camera.json','reference.png':BASE/'input.png'}
    for name,path in paths.items():
        key={'source.glb':'source_bytes_sha256','reference-camera.json':'reference_camera_sha256','reference.png':'reference_image_sha256'}[name]
        if sha(path)!=profile[key]:raise ValueError('Frozen input identity mismatch: '+name)
        shutil.copyfile(path,folder/name)
    source=load_mesh((folder/'source.glb').read_bytes());binding=intent.source_reference(source,bytes_sha256=profile['source_bytes_sha256'])
    if binding['geometry_sha256']!=profile['source_geometry_sha256']:raise ValueError('Unexpected panda ordered source')
    graph=intent.load('output/verification/surface-v3-stage2-20261111-b/panda/intent.json',source,binding)
    intent.save(folder/'graph/intent.json',graph,source,binding)
    q=(source.vertices-source.bounds[0])/source.extents
    box=profile['normalized_source_body_box'];allowed=((q>=box['minimum'])&(q<=box['maximum'])).all(axis=1)
    evidence=json.loads(graph.artifacts[graph.graph['analysis']['evidence']]);allowed[evidence['protected_vertices']]=False
    ann=organic_v3.annotation(source,np.flatnonzero(allowed).tolist(),np.flatnonzero(~allowed).tolist(),provenance=profile['annotation_origin'])
    intent._atomic(folder/'annotation.json',intent._json(ann,intent.MAX_GRAPH_BYTES))
    layout=organic_v3.plan(source,graph,binding,ann,profile)
    np.savez(folder/'cohorts.npz',core=layout['core'],collar=layout['collar'],injected=np.sort(np.r_[layout['core'],layout['collar']]))
    camera=MaterialCamera.from_dict(json.loads((folder/'reference-camera.json').read_text()))
    center=source.bounds.mean(axis=0);extent=max(source.extents)
    views={'reference':camera.to_dict(),'front':look_at_camera(center+[0,0,extent*2.5],center,512,512).to_dict(),
           'threequarter':look_at_camera(center+np.asarray([1,.3,2])*extent,center,512,512).to_dict()}
    (folder/'views.json').write_text(json.dumps(views,indent=2));(folder/'profile.json').write_text(json.dumps(profile,indent=2))
    depths={key:depth(source,source,roi,size=profile['roi_grid_size']) for key,roi in profile['front_depth_rois'].items()}
    for value in depths.values():
        if not np.isfinite(value).all():raise ValueError('Frozen detail ROI has incomplete visibility')
    np.savez(folder/'protected-depths.npz',**depths)
    _,face_ids,_=render_buffers(source,camera);coremask=np.zeros(len(source.vertices),bool);coremask[layout['core']]=True
    pixel_core=np.zeros(face_ids.shape,bool);valid=face_ids>=0;pixel_core[valid]=coremask[source.faces[face_ids[valid]]].all(axis=1)
    np.save(folder/'body-pixel-mask.npy',pixel_core)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    raw=render_preview(source,camera);overlay=raw.copy();eligible=np.zeros(face_ids.shape,bool);eligible[valid]=allowed[source.faces[face_ids[valid]]].all(axis=1)
    overlay[valid,:3]=(overlay[valid,:3]*.5+np.asarray([205,143,64])*.5).astype(np.uint8)
    overlay[eligible,:3]=[58,157,133]
    fig,axes=plt.subplots(1,2,figsize=(10,5));axes[0].imshow(raw);axes[1].imshow(overlay)
    for ax in axes:ax.axis('off')
    axes[0].set_title('Frozen original and saved reference camera');axes[1].set_title('Manual body eligibility: green\nAll other geometry: protected amber')
    fig.tight_layout();fig.savefig(folder/'annotation-preview.png',dpi=140);plt.close(fig)
    names=['source.glb','reference-camera.json','reference.png','annotation.json','cohorts.npz','views.json','profile.json','protected-depths.npz','body-pixel-mask.npy']
    manifest=dict(schema='genie.organic-fixture',version=1,source_sha256=binding['geometry_sha256'],graph_sha256=digest(graph.graph),
        profile_sha256=digest(profile),annotation_sha256=digest(ann),core=len(layout['core']),collar=len(layout['collar']),
        sha256={name:sha(folder/name) for name in names},scope='Explicit annotated fixture, no automatic semantic recognition')
    (folder/'fixture.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest),flush=True)


def region_error(mesh,truth,ids):
    if not len(ids):return None
    e=np.linalg.norm(np.asarray(mesh.vertices)[ids]-truth.vertices[ids],axis=1)
    return dict(vertices=len(ids),rms=float(np.sqrt(np.mean(e*e))),maximum=float(e.max()))


def silhouette(mesh,camera,target,body_mask):
    rendered=render_buffers(mesh,camera)[0]>0
    def iou(mask):
        intersection=int(np.count_nonzero(rendered&target&mask));union=int(np.count_nonzero((rendered|target)&mask))
        return dict(iou=intersection/max(1,union),intersection=intersection,union=union)
    return dict(whole=iou(np.ones_like(target)),body=iou(body_mask))


def run_case(root,name,seed,fixture):
    base,binding0,graph0,ann0,profile,manifest=load_fixture(fixture);source=base.copy()
    with np.load(fixture/'cohorts.npz',allow_pickle=False) as data:core=data['core'];collar=data['collar'];injected=data['injected']
    if seed is not None:
        rng=np.random.default_rng(seed);source.vertices[injected]+=rng.normal(0,max(base.extents)*profile['controls']['normal_noise_extent_sigma'],(len(injected),1))*base.vertex_normals[injected]
        binding=intent.source_reference(source);graph=intent.from_analysis(analyze(source),source,binding)
        ann=organic_v3.annotation(source,ann0['allowed_vertices'],ann0['protected_vertices'],provenance=ann0['provenance'],origin_source_sha256=binding0['geometry_sha256'])
    else:binding,graph,ann=binding0,graph0,ann0
    folder=root/name;folder.mkdir();sourcehash=geometry_hash(source.vertices,source.faces);graphhash=digest(graph.graph)
    np.savez(folder/'input.npz',vertices=source.vertices,faces=source.faces);source.export(folder/'input.glb')
    intent.save(folder/'graph/intent.json',graph,source,binding)
    intent._atomic(folder/'annotation.json',intent._json(ann,intent.MAX_GRAPH_BYTES))
    candidate=organic_v3.propose(source,graph,binding,ann,profile)
    intent._atomic(folder/'candidate-receipt.json',intent._json(candidate.receipt,intent.MAX_ARTIFACT_BYTES))
    candidate.receipt=json.loads((folder/'candidate-receipt.json').read_bytes())
    validation=organic_v3.qualify(source,graph,binding,ann,profile,candidate,folder/'validation')
    candidate.mesh.export(folder/'candidate.glb');rendered=load_mesh((folder/'candidate.glb').read_bytes());source32=load_mesh((folder/'input.glb').read_bytes())
    outside=np.setdiff1d(np.arange(len(source.vertices)),candidate.receipt['moved_vertices'])
    export_exact=bool(np.array_equal(rendered.faces,source.faces) and np.array_equal(rendered.vertices[outside],source32.vertices[outside]))
    floor=float(np.linalg.norm(source.vertices-source32.vertices,axis=1).max())
    camera=MaterialCamera.from_dict(json.loads((fixture/'reference-camera.json').read_text()));target=np.asarray(Image.open(fixture/'reference.png').convert('RGBA'))[:,:,3]>127
    body_mask=np.load(fixture/'body-pixel-mask.npy',allow_pickle=False)
    outlines=dict(input=silhouette(source32,camera,target,body_mask),candidate=silhouette(rendered,camera,target,body_mask))
    features={}
    with np.load(fixture/'protected-depths.npz',allow_pickle=False) as depths:
        for key,roi in profile['front_depth_rois'].items():
            reference=depths[key];current=depth(rendered,base,roi,size=profile['roi_grid_size'])
            features[key]=retention(reference,current,max(base.extents))
            features[key]['exact_depth_equal']=bool(np.array_equal(reference,current))
    preservation=export_exact and all(f['exact_depth_equal'] for f in features.values())
    errors={}
    for label,ids in [('frozen_core',core),('frozen_collar',collar)]:
        before,after=region_error(source,base,ids),region_error(rendered,base,ids)
        errors[label]=dict(before=before,after=after,reduction=None if before['rms']==0 else 1-after['rms']/before['rms'])
    if seed is not None:
        core_pass=errors['frozen_core']['reduction']>=profile['controls']['minimum_frozen_core_truth_rms_reduction']
        collar_pass=errors['frozen_collar']['after']['rms']<=errors['frozen_collar']['before']['rms']+floor
        independent=bool(core_pass and collar_pass)
        choice='correct-control' if validation['structurally_qualified'] and preservation and independent else 'reject-control'
    else:
        independent=False;choice='review-unqualified' if validation['structurally_qualified'] and preservation else 'preserve'
    # Original photograph outline non-regression is necessary, never sufficient.
    nonregression=outlines['candidate']['whole']['iou']>=outlines['input']['whole']['iou'] and outlines['candidate']['body']['iou']>=outlines['input']['body']['iou']
    if seed is not None and not nonregression:choice='reject-control'
    case=dict(name=name,seed=seed,choice=choice,production_approved=False,original_quality_approved=False,
        source_sha256=sourcehash,graph_sha256=graphhash,annotation_sha256=digest(ann),profile_sha256=digest(profile),
        frozen_core=len(core),frozen_collar=len(collar),proposal_core=len(candidate.receipt['core_vertices']),moved=len(candidate.receipt['moved_vertices']),
        proposal=candidate.receipt,validation=validation,detail_retention=features,exact_protected_and_exterior=preservation,
        reference_silhouettes=outlines,reference_nonregression=nonregression,source_float32_roundtrip_floor=floor,
        body_correspondence_errors=errors,independent_control_improvement=independent,
        caveat='Original generated mesh is reference only for injected-noise control; residual or preserved detail is not evidence of real-figurine accuracy')
    decision=dict(schema='genie.organic-decision',version=1,choice=choice,experimental_only=True,production_approved=False,
        source_sha256=sourcehash,graph_sha256=graphhash,annotation_sha256=digest(ann),profile_sha256=digest(profile),
        candidate_sha256=candidate.receipt['candidate_sha256'],validation_sha256=digest(validation),output_artifact='candidate.glb',output_sha256=sha(folder/'candidate.glb'))
    intent._atomic(folder/'decision.json',intent._json(decision,intent.MAX_GRAPH_BYTES))
    if geometry_hash(source.vertices,source.faces)!=sourcehash or digest(graph.graph)!=graphhash:raise RuntimeError('Immutable source/graph changed')
    case['source_and_graph_unchanged']=True
    (folder/'report.json').write_text(json.dumps(case,indent=2))
    print(json.dumps(dict(name=name,choice=choice,core_reduction=errors['frozen_core']['reduction'],collar_reduction=errors['frozen_collar']['reduction'],structural=validation['structurally_qualified'],detail_exact=preservation)),flush=True)
    return case


def run(fixture,root,development_only=False):
    root.mkdir(parents=True,exist_ok=False);_,_,_,_,profile,manifest=load_fixture(fixture)
    started=time.monotonic();stop=threading.Event();process=psutil.Process();resources=dict(peak_sampled_tree_rss_bytes=0,minimum_available_ram_bytes=psutil.virtual_memory().available,available_ram_reserve_bytes=0)
    def sample():
        while not stop.is_set():
            try:resources['peak_sampled_tree_rss_bytes']=max(resources['peak_sampled_tree_rss_bytes'],sum(p.memory_info().rss for p in [process,*process.children(recursive=True)] if p.is_running()))
            except psutil.NoSuchProcess:pass
            resources['minimum_available_ram_bytes']=min(resources['minimum_available_ram_bytes'],psutil.virtual_memory().available);stop.wait(.1)
    sampler=threading.Thread(target=sample,daemon=True);sampler.start()
    report=dict(status='running',fixture_sha256=sha(fixture/'fixture.json'),profile_sha256=digest(profile),heldout_run=not development_only,cases=[],resources=resources)
    try:
        report['cases'].append(run_case(root,'original',None,fixture))
        seeds=profile['controls']['development_seeds']+([] if development_only else profile['controls']['heldout_seeds'])
        for seed in seeds:report['cases'].append(run_case(root,'control-'+str(seed),seed,fixture))
        report.update(status='completed-organic-experiment',qualified_controls=sum(c['choice']=='correct-control' for c in report['cases']),production_approved=False)
        report['code_sha256']={p:sha(p) for p in ('genie3d_api/surfaces/organic_v3.py','genie3d_api/surfaces/autocorrect.py','scripts/diagnostics/surface_v3_organic_verify.py')}
    except BaseException as error:report.update(status='failed',error=f'{type(error).__name__}: {error}');raise
    finally:
        stop.set();sampler.join(2);resources['seconds']=time.monotonic()-started;(root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(status=report['status'],qualified_controls=report['qualified_controls'],resources=resources)),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['freeze','run']);parser.add_argument('--fixture',type=Path);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--development-only',action='store_true')
    parser.add_argument('--profile',type=Path,default=PROFILE,help='Profile to freeze; defaults to retained Stage4 profile')
    args=parser.parse_args()
    if args.action=='freeze':freeze(args.output.resolve(),args.profile)
    else:
        if args.fixture is None:parser.error('--fixture required')
        run(args.fixture.resolve(),args.output.resolve(),args.development_only)


if __name__=='__main__':main()
