"""Bounded CPU audit using existing photos/masks/cameras; no model inference."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import cv2
cv2.setNumThreads(2)
cv2.setRNGSeed(0)
from genie3d_api.fusion_evidence import EvidenceBundle
from genie3d_api.fusion_camera_audit import audit_cameras

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--maximum-dimension',type=int,default=1024)
    parser.add_argument('--affine',action='store_true',help='Bounded affine-view feature audit; production path unchanged')
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    state=json.loads((args.source/'state.json').read_text())
    evidence=EvidenceBundle.load(args.source/'evidence.npz')
    paths=[str(args.source/source['image']) for source in state['sources']]
    report=audit_cameras(paths,evidence,args.output,args.maximum_dimension,log=lambda m:print(m,flush=True),affine=args.affine)
    print(json.dumps(dict(feature_counts=report['feature_counts'],pairs=report['pairs'])),flush=True)
