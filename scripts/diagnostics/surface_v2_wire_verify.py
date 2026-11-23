"""Compare native evaluated wire segments with independently reloaded GLB edges."""
import argparse
import json
from pathlib import Path
import struct
import sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.subdivision import grid_layout


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',nargs='+',required=True)
    parser.add_argument('--cases',nargs='+',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args();root=Path(args.output);root.mkdir(parents=True,exist_ok=False);results=[]
    for name in args.cases:
        folder=next(Path(p)/name for p in args.input if (Path(p)/name/'documents.json').exists())
        model=load_mesh((folder/'proposal.glb').read_bytes());extent=float(max(model.extents));lines=[]
        for part in sorted(folder.glob('part-*')):
            doc=json.loads((part/'document.json').read_text())
            with (part/'tessellation/basis.bin').open('rb') as f:
                if f.read(8)!=b'GNSUBD2\0':raise ValueError('Unknown evaluator data')
                nv,ns,nnz,level=struct.unpack('<4I',f.read(16));f.seek(24+4*(ns+1)+28*nnz)
                points=np.fromfile(f,dtype='<f8',count=ns*3).reshape(-1,3)
            resolution=round(np.sqrt(ns/len(doc['faces'])))-1
            lines.append(points[grid_layout(doc,resolution)['wire']].reshape(-1,2,3))
        lines=np.concatenate(lines);distances,_=cKDTree(model.vertices).query(lines.reshape(-1,3))
        # Coordinate keys join duplicate export seam indices for comparison only.
        # This never changes the delivered model or merges separate model parts.
        origin=model.bounds[0];quantum=extent*1e-10
        coords=np.rint((model.vertices-origin)/quantum).astype(np.int64)
        keys=[tuple(p) for p in coords];edges=set()
        for a,b in model.edges:
            edges.add(tuple(sorted((keys[a],keys[b]))))
        wirekeys=np.rint((lines.astype(np.float32).astype(float)-origin)/quantum).astype(np.int64)
        missing=sum(tuple(sorted((tuple(a),tuple(b)))) not in edges for a,b in wirekeys)
        result=dict(case=name,segments=len(lines),maximum_sample_mapping_error_fraction=float(distances.max()/extent),
                    segments_missing_from_exported_triangle_edges=int(missing),coordinate_key_quantum_fraction=1e-10,
                    tolerance_fraction=1e-6,scope='Actual native edge samples/chords versus reloaded GLB, not adaptive screen-space or exact continuous-limit certification')
        result['passed']=bool(result['maximum_sample_mapping_error_fraction']<=1e-6 and missing==0)
        results.append(result);print(json.dumps(result),flush=True)
    report=dict(status='passed' if all(x['passed'] for x in results) else 'failed',cases=results)
    (root/'report.json').write_text(json.dumps(report,indent=2))
    if report['status']!='passed':raise SystemExit(1)
