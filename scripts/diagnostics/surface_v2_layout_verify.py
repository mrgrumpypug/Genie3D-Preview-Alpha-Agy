"""Qualify the new upstream layout on existing small proof geometry first."""
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.quad_layout_v2 import layout

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--target',type=int,default=800);parser.add_argument('--mechanical',action='store_true');args=parser.parse_args()
    source=load_mesh(Path(args.input).read_bytes())
    doc,report=layout(source,args.output,target_quads=args.target,mechanical=args.mechanical)
    Path(args.output,'document.json').write_text(json.dumps(doc,separators=(',',':')))
    print(json.dumps(report))
