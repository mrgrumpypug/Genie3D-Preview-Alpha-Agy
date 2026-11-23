"""Test the documented external-field native route on exact saved source meshes."""
import argparse,json,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.field_v2 import transfer,read_triangles
from genie3d_api.surfaces.quad_layout_v2 import run,RELEASE
from scripts.diagnostics.surface_v2_topology_trace import read_obj,topology

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False);report=[]
    for name in ('car','panda'):
        cached=Path(args.input)/name/'part-0/layout';folder=root/name;folder.mkdir()
        source=folder/'source.obj';shutil.copyfile(cached/'source.obj',source)
        field,fields=transfer(source,cached,folder/'field')
        config=folder/'prep.txt';shutil.copyfile(cached/'prep.txt',config)
        empty=folder/'features.sharp';empty.write_text('0\n')
        runtime=run([RELEASE/'quadwild.exe',source,2,config,empty,field],folder/'trace.log',180)
        stages=[]
        for filename in ('source.obj','source_rem.obj','source_rem_p0.obj'):
            p,f=read_obj(folder/filename);a=topology(p,f);stages.append(dict(stage=filename,**a))
        expected=stages[0]['euler'];valid=all(not s['boundary_edges'] and not s['nonmanifold_edges'] and not s['disconnected_vertex_fans'] and s['euler']==expected for s in stages)
        result=dict(case=name,valid=valid,field=fields,runtime=runtime,stages=stages);report.append(result)
        (root/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='stages'}),flush=True)
    if not all(r['valid'] for r in report):raise SystemExit(1)
