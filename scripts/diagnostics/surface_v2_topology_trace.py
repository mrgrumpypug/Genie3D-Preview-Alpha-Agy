"""Locate topology loss at file boundaries without healing/replacing geometry."""
import argparse,json,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))


def read_obj(path):
    points=[];faces=[]
    for line in Path(path).open():
        parts=line.split()
        if not parts:continue
        if parts[0]=='v':points.append([float(v) for v in parts[1:4]])
        elif parts[0]=='f':faces.append([int(v.split('/')[0])-1 for v in parts[1:]])
    return np.asarray(points),faces


def topology(points,faces):
    edges=defaultdict(list);incident=defaultdict(set);adjacent=defaultdict(lambda:defaultdict(set));degenerate=0
    for i,face in enumerate(faces):
        p=points[face]
        area=sum((np.cross(p[j]-p[0],p[j+1]-p[0]) for j in range(1,len(p)-1)),start=np.zeros(3))
        if len(set(face))!=len(face) or np.linalg.norm(area)<1e-18:degenerate+=1
        for a,b in zip(face,face[1:]+face[:1]):edges[tuple(sorted((a,b)))].append((i,a,b))
        for v in face:incident[v].add(i)
    for (a,b),uses in edges.items():
        if len(uses)==2:
            f,g=uses[0][0],uses[1][0]
            for v in (a,b):adjacent[v][f].add(g);adjacent[v][g].add(f)
    fans=[]
    for v,faces_at_v in incident.items():
        todo=[next(iter(faces_at_v))];seen=set(todo)
        while todo:
            for f in adjacent[v][todo.pop()]:
                if f not in seen:seen.add(f);todo.append(f)
        if seen!=faces_at_v:fans.append(v)
    boundary=[list(edge) for edge,uses in edges.items() if len(uses)==1]
    return dict(vertices=len(points),referenced_vertices=len(incident),faces=len(faces),euler=len(incident)-len(edges)+len(faces),
        boundary_edges=len(boundary),nonmanifold_edges=sum(len(u)>2 for u in edges.values()),
        inconsistent_shared_edge_winding=sum(len(u)==2 and u[0][1:]==u[1][1:] for u in edges.values()),
        disconnected_vertex_fans=len(fans),degenerate_faces=degenerate,boundary_vertex_ids=sorted(set(v for e in boundary for v in e)),bad_fan_vertex_ids=fans)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=False);report=[]
    for name in ('car','panda'):
        folder=Path(args.input)/name/'part-0/layout'
        for label in ['source.obj','source_rem.obj','source_rem_p0.obj','source_rem_p0_1_quadrangulation.obj','source_rem_p0_3_quadrangulation.obj']:
            path=folder/label
            if not path.exists():continue
            points,faces=read_obj(path);audit=topology(points,faces)
            unique,inverse=np.unique(points,axis=0,return_inverse=True)
            exact=topology(unique,[inverse[f].tolist() for f in faces]) if len(unique)!=len(points) else audit
            row=dict(case=name,stage=label,raw=audit,exact_position_weld=exact,duplicate_positions=len(points)-len(unique))
            report.append(row);print(json.dumps({**row,'raw':{k:v for k,v in audit.items() if not k.endswith('_ids')},'exact_position_weld':{k:v for k,v in exact.items() if not k.endswith('_ids')}}),flush=True)
    (root/'report.json').write_text(json.dumps(report,indent=2))
