"""Compare a dense-source QuadriFlow cage, never a production replacement.

Blender is an isolated CPU diagnostic dependency. No source decimation, welding,
fairing or inferred symmetry is performed before layout. Limit evaluation and
all geometry tests use the existing pinned native evaluator and audit engine.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[2]


def worker(root):
    import bpy
    import numpy as np
    source=np.load(root/'source.npz')
    config=json.loads((root/'config.json').read_text())
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    model=bpy.data.meshes.new('dense original')
    # Blender rejects edges whose component differences are all <=1e-4 in
    # object units, even on a topologically valid dense mesh. A reversible
    # power-of-two unit conversion preserves the stored Float32 coordinates.
    points=source['points'];faces=source['faces']
    edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
    shortest=float(np.max(np.abs(points[edges[:,0]]-points[edges[:,1]]),axis=1).min())
    if shortest<=0:raise ValueError('Source has a zero-length edge')
    scale=2.**max(0,int(np.ceil(np.log2(.001/shortest))))
    model.from_pydata((points*scale).tolist(),[],faces.tolist());model.update()
    obj=bpy.data.objects.new('dense original',model);bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    params=dict(mode='FACES',target_faces=config['target_faces'],seed=20261108,
        use_mesh_symmetry=False,use_preserve_sharp=config['preserve_sharp'],use_preserve_boundary=True,
        preserve_attributes=False,smooth_normals=True)
    started=time.monotonic();result=bpy.ops.object.quadriflow_remesh(**params)
    sizes=[len(p.vertices) for p in obj.data.polygons]
    report=dict(engine='Blender QuadriFlow',version=bpy.app.version_string,
        build_hash=bpy.app.build_hash.decode(),parameters=params,result=sorted(result),
        seconds=time.monotonic()-started,vertices=len(obj.data.vertices),faces=len(sizes),
        non_quad_faces=sum(n!=4 for n in sizes),unit_scale=scale,minimum_source_edge_linf=shortest)
    (root/'layout-report.json').write_text(json.dumps(report,indent=2))
    if result!={'FINISHED'} or any(n!=4 for n in sizes):raise RuntimeError('QuadriFlow did not produce an all-quad layout')
    p=np.empty(len(obj.data.vertices)*3);obj.data.vertices.foreach_get('co',p)
    np.savez(root/'layout.npz',points=p.reshape(-1,3)/scale,faces=np.asarray([list(p.vertices) for p in obj.data.polygons],dtype=int))


def compare(args):
    import numpy as np
    sys.path.insert(0,str(ROOT))
    from genie3d_api.surfaces.document import load_mesh
    from genie3d_api.surfaces.subdivision import document,validate,build_basis,mesh,render_resolution,grid_layout
    from genie3d_api.surfaces.validity_v2 import audit,audit_mesh
    from genie3d_api.surfaces.quad_layout_v2 import run
    from genie3d_api.surfaces.rebuild_v2 import fit
    from scripts.diagnostics.surface_v2_detail_verify import measure
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    path=Path(args.input).resolve();original=path.read_bytes();source=load_mesh(original)
    report=dict(accepted=False,status='running',source_sha256=hashlib.sha256(original).hexdigest(),
        scope='Dense-source layout comparison; not semantic feature recovery or a quality acceptance',
        fit_options=dict(enabled=args.fit,oriented=args.oriented,normal_weight=args.normal_weight,
            iterations=args.iterations,source_anchors=24000,preserve_differentials=True))
    implementation=[Path(__file__).resolve(),*[ROOT/'genie3d_api/surfaces'/f'{name}.py' for name in
        ['document','subdivision','detail_v2','rebuild_v2','collision_v2','correspondence_v2','validity_v2']]]
    report['implementation_sha256']={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in implementation}
    started=time.monotonic()
    try:
        shutil.copyfile(path,root/'original.glb')
        np.savez(root/'source.npz',points=source.vertices,faces=source.faces)
        (root/'config.json').write_text(json.dumps(dict(target_faces=args.faces,preserve_sharp=args.preserve_sharp)))
        if args.layout:
            previous=Path(args.layout).resolve();receipt=json.loads((previous/'report.json').read_text())
            if receipt['source_sha256']!=report['source_sha256']:raise ValueError('Saved layout has a different source')
            for name in ['layout.npz','layout-report.json']:shutil.copyfile(previous/name,root/name)
            report['reused_layout']=dict(path=str(previous),sha256=hashlib.sha256((root/'layout.npz').read_bytes()).hexdigest())
        else:
            report['resources']=run([args.blender_executable,'-b','-t','2','--python-exit-code','1','-P',Path(__file__).resolve(),
                '--','--blender-worker',root],root/'worker.log',240)
        data=np.load(root/'layout.npz');doc=document(data['points'],data['faces'])
        topo=validate(doc)
        report['layout_topology']=dict(controls=len(doc['points']),faces=len(doc['faces']),boundary_edges=topo['boundary_edges'],
            euler=topo['euler_number'],source_euler=int(source.euler_number),source_watertight=bool(source.is_watertight))
        if topo['boundary_edges'] or topo['euler_number']!=source.euler_number:
            raise ValueError('Dense layout changed closure or source Euler characteristic')
        (root/'initial-document.json').write_text(json.dumps(doc,separators=(',',':')))
        basis=build_basis(doc,resolution=render_resolution(doc),work_dir=root/'initial-basis')
        initial=mesh(doc,basis);initial.export(root/'initial.glb')
        report['initial_audit']=audit(doc,basis,root/'initial-audit')
        stages={'initial':initial};report['source_audit']=audit_mesh(source,root/'source-audit')
        if args.fit:
            doc,report['fit']=fit(doc,source,root/'fit',preserve_differentials=True,
                anchor_source=source,anchor_count=24000,oriented=args.oriented,
                anchor_normal_weight=args.normal_weight,iterations=args.iterations)
            basis=build_basis(doc,resolution=render_resolution(doc),work_dir=root/'tessellation')
            result=mesh(doc,basis);stages['fitted']=result
            report['final_audit']=audit(doc,basis,root/'final-audit')
        else:result=initial
        result.export(root/'proposal.glb');(root/'document.json').write_text(json.dumps(doc,separators=(',',':')))
        if args.panda:measure(source,stages,root)
        folder=root/'render';folder.mkdir()
        for name,value in [('original',source),('proposal',result)]:
            np.savez(folder/f'{name}.npz',points=value.vertices,faces=value.faces,normals=value.vertex_normals)
        edges=grid_layout(doc,basis['resolution'])['edges']
        from genie3d_api.surfaces.subdivision import evaluate
        positions=evaluate(doc,basis)['positions'];np.save(folder/'wire.npy',positions[[e['rows'] for e in edges]])
        views=[dict(name='front',direction=[0,0,1]),dict(name='threequarter',direction=[1.3,.7,1.6])]
        if args.panda:views+=[dict(name='head-front',direction=[0,0,1],center_fraction=[.5,.77,.5],zoom=.48),
            dict(name='head-threequarter',direction=[.65,.2,1.6],center_fraction=[.5,.77,.5],zoom=.48)]
        (folder/'manifest.json').write_text(json.dumps(dict(accepted=False,parts=[dict(file='wire.npy')],views=views)))
        if args.render:report['render_resources']=run([args.blender_executable,'-b','-t','2','--python-exit-code','1','-P',
            ROOT/'scripts/diagnostics/surface_v2_render.py','--','--blender',folder],folder/'worker.log',180)
        report.update(status='comparison',controls=len(doc['points']),quads=len(doc['faces']))
    except Exception as error:
        report.update(status='failed',error=f'{type(error).__name__}: {error}');raise
    finally:
        report['seconds']=time.monotonic()-started
        report['source_unchanged']=hashlib.sha256(path.read_bytes()).hexdigest()==report['source_sha256']
        (root/'report.json').write_text(json.dumps(report,indent=2))
        print(json.dumps({k:v for k,v in report.items() if k not in ['initial_audit','source_audit','final_audit','fit']}),flush=True)


if __name__=='__main__':
    if '--blender-worker' in sys.argv:worker(Path(sys.argv[sys.argv.index('--blender-worker')+1]))
    else:
        parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
        parser.add_argument('--faces',type=int,default=12000);parser.add_argument('--panda',action='store_true')
        parser.add_argument('--fit',action='store_true');parser.add_argument('--render',action='store_true')
        parser.add_argument('--preserve-sharp',action='store_true',help='Compare automatic upstream sharp-feature preservation')
        parser.add_argument('--layout',help='Reuse a saved layout only after matching its original source hash')
        parser.add_argument('--oriented',action='store_true',help='Require same-side target correspondence for inverse fitting')
        parser.add_argument('--normal-weight',type=float,default=0.,help='Opt-in dense source slope constraints,0..4')
        parser.add_argument('--iterations',type=int,choices=range(1,4),default=3)
        parser.add_argument('--blender-executable',default='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
        compare(parser.parse_args())
