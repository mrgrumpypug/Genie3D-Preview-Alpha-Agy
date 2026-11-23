"""Model-free numerical qualification of the real native Truck/quadfit adapters."""
from pathlib import Path
import argparse
import json
import math
import subprocess
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=False)
    kernel = ROOT / 'tools/surface-kernel/target/release/genie-surface-kernel.exe'
    fit = ROOT / 'output/experiments/surface-fit-build/Release/genie-surface-fit.exe'
    controls = [[[i/3, j/3, 0] for j in range(4)] for i in range(4)]
    parameters = [[i/12, j/12] for i in range(13) for j in range(13)]
    plane = dict(id='plane', controls=controls, weights=[[1.]*4 for _ in range(4)],
                 knots_u=[0]*4+[1]*4, knots_v=[0]*4+[1]*4)
    # Exact rational quarter-cylinder: degree2 U, degree1 V.
    cylinder = dict(id='cylinder', controls=[[[1.,0.,0.],[1.,0.,1.]],
        [[1.,1.,0.],[1.,1.,1.]], [[0.,1.,0.],[0.,1.,1.]]],
        weights=[[1.,1.],[math.sqrt(.5)]*2,[1.,1.]], knots_u=[0.]*3+[1.]*3, knots_v=[0.,0.,1.,1.])
    request = out/'evaluate.json'
    request.write_text(json.dumps({'patches':[plane,cylinder], 'parameters':parameters}))
    (out/'evaluated.json').write_bytes(subprocess.run([str(kernel), str(request), '-'], check=True,capture_output=True).stdout)
    points = json.loads((out/'evaluated.json').read_text())
    plane_error = float(np.max(np.abs(np.asarray(points[0]['positions']) - [[u,v,0] for u,v in parameters])))
    c = np.asarray(points[1]['positions'])
    radial_error = float(np.max(np.abs(np.linalg.norm(c[:,:2],axis=1)-1)))
    def bump(u,v):
        return .12*u*(1-u)*v*(1-v)
    # Shared boundary exact; only interior poles are fitted by upstream sparse QR.
    lines = ['2']
    for offset in [0,1]:
        lines.append('8 0')
        lines.extend(' '.join(map(str,[p[0]+offset,p[1],p[2]])) for row in controls for p in row)
        lines.extend(f'{offset+i/8} {j/8} {bump(i/8,j/8)}' for i in range(9) for j in range(9))
    (out/'fit.txt').write_text('\n'.join(lines))
    started=time.perf_counter()
    for suffix in ['a','b']:
        subprocess.run([str(fit),str(out/'fit.txt'),str(out/f'fitted-{suffix}.txt')],check=True)
    identical=(out/'fitted-a.txt').read_bytes()==(out/'fitted-b.txt').read_bytes()
    fitted=np.asarray([float(v) for v in (out/'fitted-a.txt').read_text().split()[1:]]).reshape(2,4,4,3)
    boundary_error=float(np.max(np.abs(fitted[0,3]-fitted[1,0])))
    fitted_patches=[{**plane,'id':str(i),'controls':p.tolist()} for i,p in enumerate(fitted)]
    request.write_text(json.dumps({'patches':fitted_patches,'parameters':parameters}))
    (out/'fit-evaluated.json').write_bytes(subprocess.run([str(kernel),str(request),'-'],check=True,capture_output=True).stdout)
    fit_points=json.loads((out/'fit-evaluated.json').read_text())
    fit_error=max(float(np.max(np.abs(np.asarray(p['positions'])-[[offset+u,v,bump(u,v)] for u,v in parameters])))
                  for offset,p in enumerate(fit_points))
    report=dict(plane_error=plane_error,rational_cylinder_radius_error=radial_error,
                fitted_surface_error=fit_error,shared_boundary_error=boundary_error,
                repeated_fit_identical=identical,elapsed_seconds=time.perf_counter()-started,
                passed=plane_error<1e-12 and radial_error<1e-12 and fit_error<1e-10 and boundary_error<1e-12 and identical)
    (out/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    if not report['passed']:raise SystemExit(1)


if __name__=='__main__':main()
