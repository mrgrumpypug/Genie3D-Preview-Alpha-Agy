"""Prepare an offline review using real native evaluated surface edges."""
import argparse
import base64
import json
from pathlib import Path
import struct
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.subdivision import grid_layout


def payload(folder):
    original=folder/'original.glb';proposal=folder/'proposal.glb'
    encode=lambda p:base64.b64encode(p.read_bytes()).decode()
    parts=sorted(folder.glob('part-*')) if (folder/'documents.json').exists() else [folder]
    wire=[];controls=0;quads=0;gap=0.
    for part in parts:
        if not proposal.is_file():break
        doc=json.loads((part/'document.json').read_text());binary=part/'tessellation/basis.bin'
        if not binary.exists():binary=next((part/'tessellation').glob('*.bin'))
        with binary.open('rb') as stream:
            if stream.read(8)!=b'GNSUBD2\0':raise ValueError('Unexpected native sample file')
            nv,ns,nnz,level=struct.unpack('<4I',stream.read(16))
            stream.seek(24+4*(ns+1)+28*nnz)
            points=np.fromfile(stream,dtype='<f8',count=ns*3).reshape(-1,3)
        resolution=round(np.sqrt(ns/len(doc['faces'])))-1
        layout=grid_layout(doc,resolution);wire.extend(points[layout['wire']].ravel().tolist())
        controls+=len(doc['points']);quads+=len(doc['faces'])
        # The line samples are the native surface samples; account for the GLB
        # and WebGL Float32 precision, not a raw cage's surface distance.
        gap=max(gap,float(np.abs(points-points.astype(np.float32)).max()))
    return dict(name=folder.name,original=encode(original),proposal=encode(proposal) if proposal.is_file() else None,
        wire=wire,controls=controls,quads=quads,float32_sample_rounding_max=gap,
        report=json.loads((folder/'report.json').read_text()) if (folder/'report.json').exists() else {'status':'incomplete'},accepted=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',nargs='+',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--images',help='Optional saved benchmark root containing case/input.png')
    parser.add_argument('--assessment',help='Optional full-object audit folder with report.json')
    parser.add_argument('--cases',nargs='+',required=True);args=parser.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=False)
    cases=[payload(next(Path(p)/name for p in args.input if (Path(p)/name/'documents.json').exists() or (Path(p)/name/'document.json').exists())) for name in args.cases]
    if args.images:
        for case in cases:
            path=Path(args.images)/case['name']/'input.png'
            if path.exists():case['image']=base64.b64encode(path.read_bytes()).decode()
    if args.assessment:
        assessments=json.loads((Path(args.assessment)/'report.json').read_text())
        for case in cases:
            case['assessment']=next(a for a in assessments if a['case']==case['name'])
    (root/'data.json').write_text(json.dumps(cases,separators=(',',':')))
    print(json.dumps([dict(name=c['name'],proposal=bool(c['proposal']),controls=c['controls'],quads=c['quads']) for c in cases]))
