"""Fixed-camera panda feature retention, relative to immutable source geometry.

Explicit ROIs for this saved Y-up object, not a semantic feature detector. A
high score establishes preservation, never denoising, design intent or accuracy.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh

REGIONS={'left_eye':(.34,.40,.752,.798),'right_eye':(.61,.67,.752,.798),
         'nose_mouth':(.40,.60,.64,.75),'hat_band':(.36,.64,.938,.967)}


def depth(model,source,region,size=48):
    import psutil
    a,b,c,d=region;lower,upper=source.bounds;extent=float(max(source.extents))
    x=np.linspace(lower[0]+a*source.extents[0],lower[0]+b*source.extents[0],size)
    y=np.linspace(lower[1]+c*source.extents[1],lower[1]+d*source.extents[1],size)
    xx,yy=np.meshgrid(x,y);origins=np.column_stack([xx.ravel(),yy.ravel(),np.full(xx.size,upper[2]+extent)])
    values=np.full(len(origins),np.nan)
    for start in range(0,len(origins),64):
        points,ids,_=model.ray.intersects_location(origins[start:start+64],np.tile([0,0,-1],(min(64,len(origins)-start),1)),multiple_hits=False)
        values[start+ids]=points[:,2]
    return values.reshape(size,size)


def retention(reference,candidate,extent):
    from scipy.ndimage import gaussian_filter
    mask=np.isfinite(reference)&np.isfinite(candidate)
    if mask.mean()<.99:raise ValueError('Insufficient joint feature visibility; no retention score')
    # Require complete visibility before filtering so holes cannot be silently
    # interpolated into an apparently improved feature.
    if not mask.all():raise ValueError('Feature ROI contains missing depth samples')
    raw=reference-gaussian_filter(reference,4,mode='reflect')
    trial=candidate-gaussian_filter(candidate,4,mode='reflect')
    energy=float(np.sum(raw**2))
    if energy<extent**2*1e-12:raise ValueError('Source ROI has insufficient relief')
    response=float(np.sum(raw*trial)/energy)
    correlation=float(np.sum(raw*trial)/max(np.linalg.norm(raw)*np.linalg.norm(trial),1e-30))
    return dict(samples=int(mask.sum()),source_relief_rms_fraction=float(np.sqrt(np.mean(raw**2))/extent),
        candidate_relief_rms_fraction=float(np.sqrt(np.mean(trial**2))/extent),source_aligned_relief_response=response,
        relief_correlation=correlation,relief_rmse_fraction=float(np.sqrt(np.mean((raw-trial)**2))/extent),
        depth_rmse_fraction=float(np.sqrt(np.mean((reference-candidate)**2))/extent))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--candidate',required=True);p.add_argument('--output',required=True)
    args=p.parse_args();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    source=load_mesh(Path(args.source).read_bytes());candidate=load_mesh(Path(args.candidate).read_bytes());report={}
    for name,region in REGIONS.items():
        original=depth(source,source,region);proposal=depth(candidate,source,region)
        np.savez(root/f'{name}.npz',source_depth=original,candidate_depth=proposal,normalized_roi=region)
        try:report[name]=retention(original,proposal,max(source.extents))
        except ValueError as error:report[name]={'unqualified':str(error)}
        print(json.dumps({name:report[name]}),flush=True)
    (root/'report.json').write_text(json.dumps(dict(accepted=False,scope='Source feature preservation at fixed front-camera ROIs, not quality/denoising proof',
        normalized_source_xy_rois=REGIONS,grid_size=48,highpass_sigma_pixels=4,regions=report),indent=2))
