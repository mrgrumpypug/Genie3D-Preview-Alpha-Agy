"""Whole-object v2 proposal audits and sampled preservation, never ground truth."""
import argparse,json,struct,sys
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.subdivision import build_basis
from genie3d_api.surfaces.validity_v2 import audit,stitch
from genie3d_api.surfaces.quad_layout_v2 import run
import genie3d_api.surfaces.validity_v2 as validity


def native(mesh,root):
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=False);np.savez(root/'mesh.npz',vertices=mesh.vertices,faces=mesh.faces)
    runtime=run([sys.executable,Path(validity.__file__),root/'mesh.npz',root/'native.json'],root/'worker.log',180)
    result=json.loads((root/'native.json').read_text());result['runtime']=runtime
    return result


def preservation(source,proposal,root):
    extent=float(max(source.extents));report={}
    for name,a,b in [('source_to_proposal',source,proposal),('proposal_to_source',proposal,source)]:
        points,faces=trimesh.sample.sample_surface(a,4096,seed=20261107);distances=[];correspondence=[]
        for start in range(0,len(points),128):
            import psutil
            _,d,f=trimesh.proximity.closest_point(b,points[start:start+128]);distances.extend(d);correspondence.extend(f)
        values=np.asarray(distances);np.savez(root/(name+'.npz'),points=points,source_faces=faces,target_faces=correspondence,distances=values)
        report[name]=dict(samples=4096,rms_fraction=float(np.sqrt(np.mean(values**2))/extent),p95_fraction=float(np.quantile(values,.95)/extent),max_sampled_fraction=float(values.max()/extent))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',nargs='+',required=True);parser.add_argument('--output',required=True);parser.add_argument('--cases',nargs='+',default=['car','panda']);args=parser.parse_args()
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False);results=[]
    for name in args.cases:
        folder=next(Path(p)/name for p in args.input if (Path(p)/name/'documents.json').exists())
        out=root/name;out.mkdir();documents=json.loads((folder/'documents.json').read_text());parts=[];audits=[]
        for i,doc in enumerate(documents):
            with (folder/f'part-{i}/tessellation/basis.bin').open('rb') as stream:
                stream.read(8);nv,ns,nnz,level=struct.unpack('<4I',stream.read(16))
            resolution=round(np.sqrt(ns/len(doc['faces'])))-1
            basis=build_basis(doc,resolution=resolution,work_dir=out/f'part-{i}/basis')
            audits.append(audit(doc,basis,out/f'part-{i}/audit'));part,_=stitch(doc,basis);parts.append(part)
        proposal=trimesh.util.concatenate(parts);proposal.vertices=np.asarray(proposal.vertices,dtype=np.float32).astype(float)
        source=load_mesh((folder/'original.glb').read_bytes())
        vertices,inverse=np.unique(source.vertices,axis=0,return_inverse=True);source=trimesh.Trimesh(vertices,inverse[source.faces],process=False)
        assembly=native(proposal,out/'assembly');original=native(source,out/'original')
        result=dict(case=name,accepted=False,reason='Geometry/feature/image review and protected-detail gates remain required',
            rebuilt_components=len(parts),part_audits=audits,assembly=assembly,original=original,
            preservation=preservation(source,proposal,out),qualification='Finite floating-point audits and8192samples; no absolute3Daccuracy claim')
        results.append(result);(root/'report.json').write_text(json.dumps(results,indent=2))
        print(json.dumps(dict(case=name,parts=len(parts),proposal_intersecting_faces=assembly['self_intersecting_face_count'],
            original_intersecting_faces=original['self_intersecting_face_count'],no_detected_proposal_defects=assembly['no_detected_defects'],preservation=result['preservation'])),flush=True)
