"""Native v2 representation/crease/edit/reopen proof. No reconstruction claims."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.subdivision import document,build_basis,evaluate,mesh,grid_layout,apply_edit,validate,METADATA_KEY


def panel():
    n=6;points=[];faces=[]
    for x in np.linspace(-1,1,n+1):
        for z in np.linspace(-.7,.7,n+1):points.append([x,.20*x*x+.10*z*z+.30*max(x,0),z])
    for i in range(n):
        for j in range(n):a=i*(n+1)+j;faces.append([a,a+1,a+n+2,a+n+1])
    creases=[(3*(n+1)+j,3*(n+1)+j+1,2.) for j in range(n)]
    return document(points,faces,creases,identity='curved-panel-v2'),[3*(n+1)+j for j in range(n+1)]


def organic():
    p=np.asarray([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
    points=[];quads=[];lookup={};n=4
    for face in faces:
        a,b,c,d=p[face];grid=[]
        for u in np.linspace(0,1,n+1):
            row=[]
            for v in np.linspace(0,1,n+1):
                q=(1-u)*(1-v)*a+u*(1-v)*b+u*v*c+(1-u)*v*d
                key=tuple(np.round(q,10))
                if key not in lookup:
                    lookup[key]=len(points);q/=np.linalg.norm(q)
                    q*=1+.12*np.sin(q[0]*3)*np.sin(q[1]*2)
                    points.append((q*np.array([.75,1.1,.65])).tolist())
                row.append(lookup[key])
            grid.append(row)
        for i in range(n):
            for j in range(n):quads.append([grid[i][j],grid[i+1][j],grid[i+1][j+1],grid[i][j+1]])
    doc=document(points,quads,identity='organic-cage-v2')
    ids=[i for i,q in enumerate(points) if abs(q[1])<1e-9]
    return doc,ids


def json_value(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,dict):return {k:json_value(v) for k,v in value.items()}
    return value


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    report={'status':'running','cases':[]};started=time.perf_counter()
    try:
        for name,create in [('panel',panel),('organic',organic)]:
            folder=root/name;folder.mkdir();doc,loop=create();resolution=12
            basis=build_basis(doc,resolution=resolution,work_dir=folder/'native')
            data=evaluate(doc,basis);layout=grid_layout(doc,resolution)
            native_error=float(np.max(np.abs(data['positions']-basis['native_positions'])))
            assert native_error<1e-12
            moved=apply_edit(doc,{'kind':'move','ids':loop,'value':[0,.15,0]},0)
            repeated=build_basis(doc,resolution=resolution,work_dir=folder/'repeat')
            assert all(np.array_equal(basis[k],repeated[k]) for k in ('offsets','indices','weights','du','dv','native_positions'))
            edited_basis=build_basis(moved,resolution=resolution,work_dir=folder/'edited-native')
            edited=evaluate(moved,basis)
            edit_error=float(np.max(np.abs(edited['positions']-edited_basis['native_positions'])))
            assert edit_error<1e-12 and not np.array_equal(data['positions'],edited['positions'])
            # Every shared face edge must evaluate to the same positions in reverse order.
            n=resolution+1;edge_rows={};gap=0.
            for fi,face in enumerate(doc['faces']):
                start=fi*n*n
                sides=[[start+i*n for i in range(n)],[start+resolution*n+j for j in range(n)],
                    [start+i*n+resolution for i in range(resolution,-1,-1)],[start+j for j in range(resolution,-1,-1)]]
                for (a,b),rows in zip(zip(face,face[1:]+face[:1]),sides):
                    key=tuple(sorted((a,b)));values=data['positions'][rows if a<b else rows[::-1]]
                    if key in edge_rows:gap=max(gap,float(np.max(np.linalg.norm(values-edge_rows[key],axis=1))))
                    else:edge_rows[key]=values
            assert gap<1e-8
            output=mesh(moved,basis);output.export(folder/'edited.glb')
            scene=trimesh.load(folder/'edited.glb',force='scene',process=False)
            embedded=scene.metadata.get(METADATA_KEY)
            if embedded is None:
                embedded=next((g.metadata[METADATA_KEY] for g in scene.geometry.values() if METADATA_KEY in g.metadata),None)
            assert embedded==moved,'Portable GLB lost v2 control document'
            welded=output.copy();welded.merge_vertices(merge_tex=True,merge_norm=True)
            if name=='organic':assert welded.is_volume and welded.is_watertight and welded.euler_number==2
            payload=dict(document=doc,edited=moved,loop=loop,basis=basis,layout=layout,
                expected=data['positions'],edited_expected=edited['positions'])
            (folder/'fixture.json').write_text(json.dumps(json_value(payload),separators=(',',':')))
            (folder/'document.json').write_text(json.dumps(doc,indent=2));(folder/'edited-document.json').write_text(json.dumps(moved,indent=2))
            case=dict(case=name,controls=len(doc['points']),base_quads=len(doc['faces']),render_triangles=len(output.faces),
                native_position_error=native_error,edited_native_error=edit_error,shared_edge_gap=gap,
                repeated_basis_identical=True,glb_document_roundtrip=True,boundary_control_edges=validate(doc)['boundary_edges'],
                welded_watertight=bool(welded.is_watertight),welded_euler=int(welded.euler_number),
                native_seconds=basis['elapsed_seconds'],basis_nonzeros=len(basis['weights']),native_binary_sha256=basis['binary_sha256'])
            report['cases'].append(case);print(json.dumps(case),flush=True)
        report.update(status='passed',total_seconds=time.perf_counter()-started)
    except Exception as error:
        report.update(status='failed',error=str(error));raise
    finally:(root/'report.json').write_text(json.dumps(report,indent=2))
