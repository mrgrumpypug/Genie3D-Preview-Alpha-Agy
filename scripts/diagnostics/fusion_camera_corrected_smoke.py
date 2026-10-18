"""Immutable camera-hypothesis comparison, with unchanged source detail and resolution."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import argparse
import gc
import hashlib
import json
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
from genie3d_api.fusion_buffers import DiskMeshes,load_geometry,save_geometry
from genie3d_api.fusion_camera_audit import camera_frame_change
from genie3d_api.fusion_evidence import EvidenceBundle,compute_support
from genie3d_api.fusion_automatic import assemble_automatic
from genie3d_api.error_formatter import ReconstructionResourceError


def run(source,pose_report,audit_directory,cached_evidence,output):
    output.mkdir(parents=True,exist_ok=False)
    poses=json.loads(pose_report.read_text())
    hashes=poses['input_sha256']
    if hashlib.sha256(cached_evidence.read_bytes()).hexdigest()!=hashes['evidence.npz']:
        raise ValueError('Pose hypothesis evidence changed')
    for name,digest in hashes.items():
        if name=='evidence.npz':continue
        if Path(name).name!=name or hashlib.sha256((audit_directory/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Pose hypothesis correspondence input changed')
    original=EvidenceBundle.load(cached_evidence)
    spec=json.loads((source/'automatic-spec.json').read_text())
    evidence=EvidenceBundle.load(source/spec['evidence'])
    if evidence.source_ids!=original.source_ids:raise ValueError('Source identity order changed')
    for name in ('depth','intrinsics','extrinsics','confidence','masks','pixel_transforms'):
        if not np.array_equal(getattr(original,name),getattr(evidence,name),equal_nan=True):
            raise ValueError(f'Assembly/pose evidence differs: {name}')
    proposals=[p for p in poses['pairs'] if p['status']=='diagnostic_image_pose_supported' and
               p['image_hold_out_pass'] and p['held_out_depth_pass'] and not p['planar_ambiguity']]
    proposals.sort(key=lambda p:(-p['training_positive_inliers'],p['held_out_image_pixels_percentiles'][1],
                                tuple(evidence.source_ids[i] for i in p['source_indices'])))
    before=evidence.extrinsics.copy();evidence.extrinsics=before.astype(float);changes={}
    for proposal in proposals:
        a,b=proposal['source_indices']
        if a==b or evidence.source_ids[a]==evidence.source_ids[b] or a in changes or b in changes:continue
        if evidence.prior_assisted and (evidence.prior_assisted[a] or evidence.prior_assisted[b]):continue
        relative=np.eye(4);relative[:3]=proposal['relative_pose_source_frame']
        anchor=np.eye(4);anchor[:3]=before[a,:3]
        camera=relative@anchor
        if not np.allclose(camera,proposal['proposed_world_to_camera'],atol=1e-6):
            raise ValueError('Pose hypothesis gauge mismatch')
        transform=camera_frame_change(before[b],camera)
        evidence.extrinsics[b]=camera[:before.shape[1]]
        changes[b]=dict(source_id=evidence.source_ids[b],reference_source_id=evidence.source_ids[a],
                        world_to_camera=camera.tolist(),surface_world_transform=transform.tolist(),
                        held_out_evidence=proposal)
    if not changes:raise ValueError('No supported independent camera hypothesis available')
    evidence.support=evidence.conflict=None
    evidence=compute_support(evidence.validate())
    evidence.save(output/'corrected-evidence.npz')
    names=[];input_hashes={}
    for index,(name,photo) in enumerate(zip(spec['surfaces'],spec['source_indices'])):
        if Path(name).name!=name:raise ValueError('Invalid source buffer basename')
        original_path=source/name;target=output/f'corrected-input-{index}.npz'
        input_hashes[name]=hashlib.sha256(original_path.read_bytes()).hexdigest()
        if photo in changes:
            mesh=load_geometry(original_path);old_vertices=np.asarray(mesh.vertices).copy();old_faces=np.asarray(mesh.faces).copy()
            transform=np.asarray(changes[photo]['surface_world_transform'])
            mesh.apply_transform(transform)
            if not np.array_equal(mesh.faces,old_faces):raise ValueError('Rigid camera correction changed topology')
            expected=np.c_[old_vertices,np.ones(len(old_vertices))]@transform.T
            if not np.allclose(mesh.vertices,expected[:,:3],atol=1e-10):raise ValueError('Source detail transform mismatch')
            save_geometry(target,mesh);del mesh,old_vertices,old_faces,expected
        else:
            shutil.copy2(original_path,target)
            visual=original_path.with_suffix('.visual.glb')
            if visual.is_file():shutil.copy2(visual,target.with_suffix('.visual.glb'))
        names.append(target);gc.collect()
    correction=dict(status='camera_hypothesis_only',accepted=False,live_promoted=False,
                    pose_report_sha256=hashlib.sha256(pose_report.read_bytes()).hexdigest(),
                    evidence_sha256=hashes['evidence.npz'],input_surface_sha256=input_hashes,
                    resolution=spec['resolution'],changes=list(changes.values()),
                    global_registration_validated=False,physical_scale='uncalibrated')
    (output/'camera-correction.json').write_text(json.dumps(correction,indent=2))
    del original,before;gc.collect()
    print(f"Testing {len(changes)} supported camera hypotheses at saved resolution {spec['resolution']}",flush=True)
    try:
        result,report=assemble_automatic(DiskMeshes(names),spec['source_indices'],evidence,output,spec['resolution'],
                                         log=lambda m:print(m,flush=True))
        report.update(assembly_checks_passed=report['accepted'],accepted=False,live_promoted=False,
                      status='diagnostic_camera_hypothesis',global_registration_validated=False)
    except Exception as error:
        report=dict(status='resource_blocked' if isinstance(error,ReconstructionResourceError) else 'diagnostic_failed',
                    accepted=False,live_promoted=False,reason=str(error))
        (output/'report.json').write_text(json.dumps(report,indent=2));raise
    (output/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({key:report.get(key) for key in ('status','assembly_checks_passed','contributors','components','per_view_gate_passed')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('source','pose-report','audit-directory','cached-evidence','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();run(args.source,args.pose_report,args.audit_directory,args.cached_evidence,args.output)
