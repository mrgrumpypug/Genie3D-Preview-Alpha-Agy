"""Measure pre-patch batch assembly vs current incremental assembly.

Runs ``cut_cells`` twice in isolated fresh workers (the cadfit geometry
runtime) on identical cached synthetic geometry and compares peak/settled
memory, elapsed time and output geometry, without touching the working tree.

* Variant ``new`` imports the current ``genie3d_api/fusion_patch_cells.py``.
* Variant ``old`` executes the pre-patch function embedded below, extracted
  verbatim from ``git show HEAD:genie3d_api/fusion_patch_cells.py`` at
  authoring time (function ``cut_cells`` only). It is measurement material,
  not a second implementation to maintain.

Run from the repository root with the app venv:

    .\\venv\\Scripts\\python.exe scripts/diagnostics/fusion_cells_union_compare.py --output <new-dir>

Exit code 0 means both variants completed and the output-geometry checks
passed. The memory delta is reported honestly without a pass/fail gate.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNTIME = REPO_ROOT / 'output' / 'experiments' / 'cadfit-runtime' / 'Scripts' / 'python.exe'

# ---------------------------------------------------------------------------
# Pre-patch cut_cells, verbatim from HEAD (7352e0b) at 2026-10-12.
# Uses pieces-accumulation plus one batch_boolean call.
# ---------------------------------------------------------------------------
OLD_CUT_CELLS_SOURCE = r'''
def cut_cells(spec_path,*,log=lambda m:None,progress=lambda v:None,check_cancel=lambda:None):
    import manifold3d as manifold
    import psutil
    spec_path=Path(spec_path)
    folder=spec_path.parent
    spec=json.loads(spec_path.read_text())
    center=np.asarray(spec['center'])
    candidates=spec['candidates']
    quality=np.asarray([c['quality'] for c in candidates])
    quality=np.clip(np.sqrt(quality/max(float(np.median(quality)),1e-9)),.5,2.)
    sites=np.asarray([c['direction'] for c in candidates])*quality[:,None]
    pieces=[]
    before_faces=[]
    for i,item in enumerate(candidates):
        check_cancel()
        if psutil.virtual_memory().available<768*1024**2:
            raise ReconstructionResourceError('Region cuts stopped at the RAM reserve; sources retained.')
        if Path(item['path']).name!=item['path']: raise ValueError('Invalid source asset')
        mesh=trimesh.load(folder/item['path'],force='mesh',process=False)
        if not mesh.is_watertight:
            trimesh.repair.fill_holes(mesh)
            trimesh.repair.fix_inversion(mesh)
            trimesh.repair.fix_winding(mesh)
        trimesh.repair.fix_normals(mesh,multibody=True)
        before_faces.append(len(mesh.faces))
        properties=np.column_stack([mesh.vertices,np.full(len(mesh.vertices),i)]).astype(np.float32)
        solid=manifold.Manifold(manifold.Mesh(vert_properties=properties,tri_verts=np.asarray(mesh.faces,np.uint32)))
        if solid.status()!=manifold.Error.NoError:
            raise ReconstructionQualityError(f'Source surface cannot form a valid solid: {solid.status()}')
        for j in range(len(candidates)):
            if i==j: continue
            normal=sites[i]-sites[j]
            normal/=np.linalg.norm(normal)
            solid=solid.trim_by_plane(normal.tolist(),float(normal@center))
        if solid.is_empty(): continue
        pieces.append(solid)
        progress(.6*(i+1)/len(candidates))
    check_cancel()
    result=manifold.Manifold.batch_boolean(pieces,manifold.OpType.Add)
    if result.status()!=manifold.Error.NoError or result.is_empty():
        raise ReconstructionQualityError('Region boundaries could not be joined; source candidates retained.')
    output=result.to_mesh()
    properties=np.asarray(output.vert_properties)
    faces=np.asarray(output.tri_verts)
    owners=np.rint(properties[faces,3].mean(1)).astype(int).clip(0,len(candidates)-1)
    # Use the kernel's explicit topology map. Position rounding can merge
    # distinct nearby seam vertices and destroy an otherwise valid solid.
    indices=np.arange(len(properties))
    indices[np.asarray(output.merge_from_vert,dtype=int)]=np.asarray(output.merge_to_vert,dtype=int)
    while not np.array_equal(indices,indices[indices]):
        indices=indices[indices]
    mesh=trimesh.Trimesh(properties[:,:3],indices[faces],process=False)
    mesh.remove_unreferenced_vertices()
    if not mesh.is_watertight:
        raise ReconstructionQualityError('Joined region export is not watertight; sources retained.')
    # A closed Boolean result can still contain exposed cut caps: visible steps
    # caused by disagreement between source surfaces. Do not call that a fit.
    extent=max(float(np.ptp(mesh.vertices,axis=0).max()),1e-9)
    exposed_cut=np.zeros(len(mesh.faces),dtype=bool)
    for i in range(len(candidates)):
        for j in range(i):
            normal=sites[i]-sites[j]
            normal/=np.linalg.norm(normal)
            on_plane=np.abs((mesh.triangles-center)@normal).max(axis=1)<extent*2e-6
            parallel=np.abs(mesh.face_normals@normal)>.9999
            exposed_cut|=on_plane&parallel
    cut_area_fraction=float(mesh.area_faces[exposed_cut].sum()/max(mesh.area,1e-12))
    shares=np.bincount(owners,weights=mesh.area_faces,minlength=len(candidates))/max(mesh.area,1e-12)
    sources=np.array([c['source_index'] for c in candidates])
    np.savez_compressed(folder/'assembly-ownership.npz',vertices=mesh.vertices,faces=mesh.faces,source_index=sources[owners])
    mesh.export(folder/'assembled-cells.glb')
    overlay=mesh.copy()
    palette=np.array([[72,156,240,255],[240,171,65,255],[179,105,225,255],[230,95,132,255]],np.uint8)
    overlay.visual.face_colors=palette[owners%len(palette)]
    overlay.export(folder/'assembly-regions.glb')
    components=len(mesh.split(only_watertight=False))
    report=dict(revision=REVISION,method='coverage-weighted direct region cuts and solid union',
        accepted=bool(components==1 and np.count_nonzero(shares>.001)>=2 and cut_area_fraction<.001),topology_preserved=False,
        exposed_cut_area_fraction=cut_area_fraction,seam_review_required=bool(cut_area_fraction>=.001),
        candidate_count=len(candidates),source_indices=sources.tolist(),surface_area_shares=shares.tolist(),
        components=components,additional_components=max(0,components-1),source_faces=before_faces,
        faces=len(mesh.faces),resolution=spec['resolution'],resampled=False,
        summary=f'{np.count_nonzero(shares>.001)} contributing surfaces; {components} components; original surface detail retained between cuts.',
        limitations='Coverage cells use planar boundaries. Seam steps and arbitrary local close-up insertion need further refinement; no automatic CADFit replacement.')
    (folder/'assembly-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    progress(1.)
    return report
'''


def make_worker_code() -> str:
    """Return the worker script text with the embedded old source."""
    header = (
        "import gc, json, sys, threading, time\n"
        "from pathlib import Path\n"
        "import numpy as np\n"
        "import trimesh\n"
        "import psutil\n"
        "\n"
        "repo_root, variant_dir, variant, old_source = json.loads(sys.argv[1])\n"
        "sys.path.insert(0, repo_root)\n"
        "from genie3d_api.error_formatter import (ReconstructionQualityError,\n"
        "                                         ReconstructionResourceError)\n"
        "\n"
        "class Sampler(threading.Thread):\n"
        "    def __init__(self):\n"
        "        super().__init__(daemon=True)\n"
        "        self.stop = False\n"
        "        self.peak_rss = 0\n"
        "        self.peak_private = 0\n"
        "        self.samples = 0\n"
        "        self._proc = psutil.Process()\n"
        "    def run(self):\n"
        "        while not self.stop:\n"
        "            try:\n"
        "                mi = self._proc.memory_info()\n"
        "                self.peak_rss = max(self.peak_rss, mi.rss)\n"
        "                private = getattr(self._proc.memory_full_info(), 'private', mi.rss)\n"
        "                self.peak_private = max(self.peak_private, private)\n"
        "                self.samples += 1\n"
        "            except Exception:\n"
        "                pass\n"
        "            time.sleep(0.02)\n"
        "\n"
        "def run():\n"
        "    if variant == 'new':\n"
        "        from genie3d_api.fusion_patch_cells import cut_cells as fn\n"
        "    else:\n"
        "        namespace = dict(Path=Path, json=json, np=np, trimesh=trimesh,\n"
        "                         REVISION='coverage-cells-v1',\n"
        "                         ReconstructionQualityError=ReconstructionQualityError,\n"
        "                         ReconstructionResourceError=ReconstructionResourceError)\n"
        "        exec(old_source, namespace)\n"
        "        fn = namespace['cut_cells']\n"
        "    available_mib_start = psutil.virtual_memory().available / 2**20\n"
        "    sampler = Sampler()\n"
        "    sampler.start()\n"
        "    started = time.perf_counter()\n"
        "    outcome = dict(exit='ok')\n"
        "    try:\n"
        "        report = fn(str(Path(variant_dir) / 'spec.json'))\n"
        "        outcome['report'] = report\n"
        "    except Exception as exc:  # noqa: BLE001 - worker must record and exit\n"
        "        outcome = dict(exit='error', error=f'{type(exc).__name__}: {exc}')\n"
        "    outcome['elapsed_s'] = time.perf_counter() - started\n"
        "    sampler.stop = True\n"
        "    sampler.join(timeout=5)\n"
        "    gc.collect()\n"
        "    mi = psutil.Process().memory_info()\n"
        "    outcome['peak_rss_mib'] = sampler.peak_rss / 2**20\n"
        "    outcome['peak_private_mib'] = sampler.peak_private / 2**20\n"
        "    outcome['settled_rss_mib'] = mi.rss / 2**20\n"
        "    outcome['settled_private_mib'] = (\n"
        "        getattr(psutil.Process().memory_full_info(), 'private', mi.rss) / 2**20)\n"
        "    outcome['samples'] = sampler.samples\n"
        "    outcome['available_mib_start'] = available_mib_start\n"
        "    outcome['available_mib_end'] = psutil.virtual_memory().available / 2**20\n"
        "    (Path(variant_dir) / 'worker-report.json').write_text(\n"
        "        json.dumps(outcome, indent=2), encoding='utf-8')\n"
        "    print('WORKER', variant, outcome['exit'])\n"
        "\n"
        "if __name__ == '__main__':\n"
        "    run()\n"
    )
    return header + '\n' + OLD_CUT_CELLS_SOURCE.lstrip('\n') + '\n'


def build_fixtures(output: Path, candidates: int, subdivisions: int) -> None:
    """Write candidate boxes; ``subdivisions`` is the number of subdivide()
    passes (12 faces * 4**passes per box)."""
    import trimesh
    fixtures = output / 'fixtures'
    fixtures.mkdir(parents=True, exist_ok=True)
    directions = []
    for k in range(candidates):
        angle = 2 * np.pi * k / candidates
        directions.append([float(np.cos(angle)), 0.0, float(np.sin(angle))])
    spec = {'center': [0.0, 0.0, 0.0], 'resolution': 384, 'candidates': []}
    for index, direction in enumerate(directions):
        scale = 1.0 if index % 2 == 0 else 0.92
        box = trimesh.creation.box(extents=[scale] * 3)
        for _ in range(subdivisions):
            box = box.subdivide()
        box.export(fixtures / f'{index}.glb')
        spec['candidates'].append(dict(path=f'{index}.glb', source_index=index,
                                       direction=direction, quality=1.0))
    (fixtures / 'spec.json').write_text(json.dumps(spec, indent=2),
                                        encoding='utf-8')
    print(f'fixtures: {candidates} boxes, {subdivisions} subdivide passes'
          f' ({len(box.faces)} faces each)')


def run_variant(output: Path, variant: str, timeout_s: int, blas_threads=None) -> dict:
    variant_dir = output / variant
    variant_dir.mkdir(parents=True, exist_ok=True)
    fixtures = output / 'fixtures'
    for glb in fixtures.glob('*.glb'):
        shutil.copy2(glb, variant_dir / glb.name)
    shutil.copy2(fixtures / 'spec.json', variant_dir / 'spec.json')
    worker_py = output / f'worker_{variant}.py'
    worker_py.write_text(make_worker_code(), encoding='utf-8')
    payload = [str(REPO_ROOT), str(variant_dir), variant, OLD_CUT_CELLS_SOURCE]
    log_path = output / f'worker_{variant}.log'
    with open(log_path, 'w', encoding='utf-8') as log_file:
        env = dict(os.environ)
        if blas_threads is not None:
            env['OPENBLAS_NUM_THREADS'] = str(blas_threads)
        try:
            completed = subprocess.run(
                [str(RUNTIME), str(worker_py), json.dumps(payload)],
                stdout=log_file, stderr=subprocess.STDOUT,
                timeout=timeout_s, check=False, env=env)
        except subprocess.TimeoutExpired:
            return dict(variant=variant, exit='timeout', elapsed_s=timeout_s)
    report_path = variant_dir / 'worker-report.json'
    if report_path.is_file():
        worker = json.loads(report_path.read_text(encoding='utf-8'))
        worker['returncode'] = completed.returncode
        worker['variant'] = variant
        return worker
    return dict(variant=variant, exit='missing-report',
                returncode=completed.returncode,
                log=str(log_path))


def load_geometry(variant_dir: Path):
    import trimesh
    mesh = trimesh.load(variant_dir / 'assembled-cells.glb', force='mesh',
                        process=False)
    with np.load(variant_dir / 'assembly-ownership.npz') as data:
        owners = np.asarray(data['source_index'])
    report = json.loads((variant_dir / 'assembly-report.json').read_text(
        encoding='utf-8'))
    return mesh, owners, report


def compare_geometry(old_dir: Path, new_dir: Path) -> dict:
    checks = []
    old_mesh, old_owners, old_report = load_geometry(old_dir)
    new_mesh, new_owners, new_report = load_geometry(new_dir)
    info = dict(
        old=dict(vertices=len(old_mesh.vertices), faces=len(old_mesh.faces),
                 watertight=bool(old_mesh.is_watertight),
                 components=old_report['components'],
                 volume=float(old_mesh.volume), area=float(old_mesh.area),
                 exposed_cut_area_fraction=old_report['exposed_cut_area_fraction'],
                 accepted=old_report['accepted']),
        new=dict(vertices=len(new_mesh.vertices), faces=len(new_mesh.faces),
                 watertight=bool(new_mesh.is_watertight),
                 components=new_report['components'],
                 volume=float(new_mesh.volume), area=float(new_mesh.area),
                 exposed_cut_area_fraction=new_report['exposed_cut_area_fraction'],
                 accepted=new_report['accepted']))

    def check(name, ok, detail):
        checks.append(dict(name=name, ok=bool(ok), detail=detail))

    check('both_watertight', old_mesh.is_watertight and new_mesh.is_watertight,
          f'{old_mesh.is_watertight} vs {new_mesh.is_watertight}')
    check('components_equal',
          old_report['components'] == new_report['components'],
          f"{old_report['components']} vs {new_report['components']}")
    rel = lambda a, b: abs(a - b) / max(abs(b), 1e-12)
    check('volume_equal_1e-6',
          rel(old_mesh.volume, new_mesh.volume) <= 1e-6,
          f"{old_mesh.volume!r} vs {new_mesh.volume!r}")
    check('area_equal_1e-6', rel(old_mesh.area, new_mesh.area) <= 1e-6,
          f'{old_mesh.area!r} vs {new_mesh.area!r}')
    check('bounds_equal_1e-9',
          np.allclose(old_mesh.bounds, new_mesh.bounds, atol=1e-9),
          f'{old_mesh.bounds.tolist()} vs {new_mesh.bounds.tolist()}')
    check('exposed_cut_fraction_equal',
          rel(old_report['exposed_cut_area_fraction'],
              new_report['exposed_cut_area_fraction']) <= 1e-6
          or abs(old_report['exposed_cut_area_fraction']
                 - new_report['exposed_cut_area_fraction']) <= 1e-9,
          f"{old_report['exposed_cut_area_fraction']} vs "
          f"{new_report['exposed_cut_area_fraction']}")
    check('accepted_flag_equal',
          old_report['accepted'] == new_report['accepted'],
          f"{old_report['accepted']} vs {new_report['accepted']}")
    old_hist = np.bincount(old_owners, minlength=old_report['candidate_count'])
    new_hist = np.bincount(new_owners, minlength=new_report['candidate_count'])
    check('ownership_area_equal_1e-6',
          np.allclose(old_hist / max(old_hist.sum(), 1),
                      new_hist / max(new_hist.sum(), 1), atol=1e-6),
          f'{old_hist.tolist()} vs {new_hist.tolist()}')
    check('report_shares_equal_1e-6',
          np.allclose(old_report['surface_area_shares'],
                      new_report['surface_area_shares'], atol=1e-6),
          f"{old_report['surface_area_shares']} vs "
          f"{new_report['surface_area_shares']}")
    info['checks'] = checks
    info['all_checks_passed'] = all(c['ok'] for c in checks)
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True,
                        help='fresh output directory (must not exist)')
    parser.add_argument('--candidates', type=int, default=6)
    parser.add_argument('--subdivisions', type=int, default=7,
                        help='subdivide() passes per fixture box (default 7: '
                             '~197k faces per box)')
    parser.add_argument('--timeout', type=int, default=600)
    parser.add_argument('--blas-threads', type=int, choices=range(1, 33),
                        help='set both fresh worker BLAS pools for a controlled threading comparison')
    parser.add_argument('--spec', type=Path,
                        help='existing assembly-cells.json; copy exact cached inputs instead of synthetic boxes')
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.exists():
        print(f'error: output directory already exists: {output}')
        return 2
    if not RUNTIME.is_file():
        print(f'error: isolated geometry runtime missing: {RUNTIME}')
        return 2
    output.mkdir(parents=True)
    print(f'output: {output}')
    print(f'runtime: {RUNTIME}')
    print('current source (new variant): '
          f'{REPO_ROOT / "genie3d_api" / "fusion_patch_cells.py"}')
    if args.spec:
        source_spec = args.spec.resolve()
        spec = json.loads(source_spec.read_text(encoding='utf-8'))
        fixtures = output / 'fixtures'
        fixtures.mkdir()
        for item in spec['candidates']:
            name = item['path']
            if Path(name).name != name:
                raise ValueError('Cached input must be a local filename')
            shutil.copy2(source_spec.parent / name, fixtures / name)
        (fixtures / 'spec.json').write_text(json.dumps(spec, indent=2), encoding='utf-8')
    else:
        build_fixtures(output, args.candidates, args.subdivisions)
    results = {}
    for variant in ('old', 'new'):
        print(f'running {variant} variant in isolated worker ...')
        results[variant] = run_variant(output, variant, args.timeout, args.blas_threads)
        result = results[variant]
        print(f'  {variant}: exit={result.get("exit")} '
              f'elapsed={result.get("elapsed_s"):.2f}s '
              f'peak_rss={result.get("peak_rss_mib"):.1f} MiB '
              f'peak_private={result.get("peak_private_mib"):.1f} MiB')
    comparison = None
    if results['old'].get('exit') == 'ok' and results['new'].get('exit') == 'ok':
        comparison = compare_geometry(output / 'old', output / 'new')
        for check in comparison['checks']:
            status = 'PASS' if check['ok'] else 'FAIL'
            print(f"  [{status}] {check['name']}: {check['detail']}")
        print(f"  all_checks_passed: {comparison['all_checks_passed']}")
    else:
        print('  geometry comparison skipped: a variant did not complete')
    report = dict(
        generated=time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        candidates=len(spec['candidates']) if args.spec else args.candidates,
        subdivisions=None if args.spec else args.subdivisions,
        source_spec=str(args.spec.resolve()) if args.spec else None,
        blas_threads=args.blas_threads,
        runtime=str(RUNTIME), variants=results, geometry=comparison)
    if comparison is not None:
        delta_peak_rss = (results['old'].get('peak_rss_mib', 0)
                          - results['new'].get('peak_rss_mib', 0))
        delta_peak_private = (results['old'].get('peak_private_mib', 0)
                              - results['new'].get('peak_private_mib', 0))
        report['memory_delta_mib'] = dict(
            old_minus_new_peak_rss=delta_peak_rss,
            old_minus_new_peak_private=delta_peak_private)
        print('memory delta (old minus new): '
              f'peak RSS {delta_peak_rss:+.1f} MiB, '
              f'peak private {delta_peak_private:+.1f} MiB')
    (output / 'report.json').write_text(json.dumps(report, indent=2),
                                        encoding='utf-8')
    print(f'report: {output / "report.json"}')
    if comparison is not None and not comparison['all_checks_passed']:
        return 1
    if results['old'].get('exit') != 'ok' or results['new'].get('exit') != 'ok':
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
