"""Photo overlays and in-sample depth residuals for a saved calibrated run."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_evidence import EvidenceBundle, render_depth


def run(folder, destination):
    folder, destination = Path(folder), Path(destination)
    state = json.loads((folder/'state.json').read_text())
    evidence = EvidenceBundle.load(folder/'evidence.npz')
    mesh = trimesh.load(folder/'world-mesh.glb', force='mesh')
    size = 320
    sheet = Image.new('RGB', (size*2, (size+28)*len(evidence.depth)), '#181818')
    draw = ImageDraw.Draw(sheet)
    records = []
    for i, depth in enumerate(evidence.depth):
        h, w = depth.shape
        rendered = render_depth(mesh, evidence.intrinsics[i], evidence.extrinsics[i], (h, w))
        observed, predicted = evidence.masks[i], rendered > 0
        inverse = np.linalg.inv(evidence.pixel_transforms[i])
        with Image.open(folder/state['sources'][i]['image']) as photo:
            image = photo.convert('RGB').transform((w, h), Image.Transform.AFFINE, tuple(inverse[:2].ravel()), Image.Resampling.BILINEAR)
        overlay = np.asarray(image).copy()
        overlay[observed & ~binary_erosion(observed)] = [40, 255, 80]
        overlay[predicted & ~binary_erosion(predicted)] = [255, 40, 200]
        valid = observed & predicted & np.isfinite(depth) & (depth > 0)
        residual = np.zeros_like(depth)
        residual[valid] = np.abs(rendered[valid]-depth[valid])/depth[valid]
        heat = np.zeros((h, w, 3), np.uint8)
        heat[..., 0] = np.clip(residual/.1, 0, 1)*255
        heat[..., 2] = np.where(valid, 255-heat[..., 0], 0)
        records.append({'source_index': i, 'silhouette_iou': float((observed & predicted).sum()/max(1, (observed | predicted).sum())),
            'normalized_depth_residual': float(np.median(residual[valid])) if valid.any() else None,
            'processing_resolution': [w, h]})
        y = i*(size+28)
        sheet.paste(Image.fromarray(overlay).resize((size, size)), (0, y+28))
        sheet.paste(Image.fromarray(heat).resize((size, size)), (size, y+28))
        draw.text((8, y+7), f'View {i+1}: photo green / mesh magenta', fill='white')
        draw.text((size+8, y+7), 'Depth residual: blue 0% / red >=10%', fill='white')
    sheet.save(destination)
    destination.with_suffix('.json').write_text(json.dumps({'kind': 'in-sample estimated-depth agreement, not ground truth', 'views': records}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder')
    parser.add_argument('destination')
    args = parser.parse_args()
    run(args.folder, args.destination)
