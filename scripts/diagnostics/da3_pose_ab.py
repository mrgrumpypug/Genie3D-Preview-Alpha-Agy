"""DA3 camera-mode A/B diagnostic on a preserved multi-photo set.

Runs in its own process so every model allocation is returned to the OS on exit.
Writes only to the given output directory. Usage (from repo root):

    .\\venv\\Scripts\\python.exe scripts/diagnostics/da3_pose_ab.py \
        --inputs output/verification/car-inputs-20261001 \
        --out output/verification/da3-raypose-ab

Variants share the same depth head; only the camera source differs. Each is
scored with a camera-agnostic multi-view consistency metric:
  * silhouette: masked 3D points from view i must project inside mask j
  * free-space violation: a point projecting in front of view j's observed
    surface contradicts j (strong evidence of a wrong pose)
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _h(m: np.ndarray) -> np.ndarray:
    if m.shape == (4, 4):
        return m.astype(np.float64)
    out = np.eye(4)
    out[:3] = m
    return out


def consistency(depth, K, w2c, masks, max_points=20000, tol=0.05):
    n, h, w = depth.shape
    w2c = np.stack([_h(m) for m in w2c])
    c2w = np.linalg.inv(w2c)
    rng = np.random.default_rng(0)
    sil, viol, agree, inframe = [], [], [], []
    pairs = {}
    world_all = []
    for i in range(n):
        valid = masks[i] & np.isfinite(depth[i]) & (depth[i] > 0)
        vv, uu = np.nonzero(valid)
        if len(uu) > max_points:
            pick = rng.choice(len(uu), max_points, replace=False)
            uu, vv = uu[pick], vv[pick]
        d = depth[i][vv, uu]
        cam = np.linalg.inv(K[i]) @ np.vstack((uu, vv, np.ones_like(uu))) * d
        world = (c2w[i] @ np.vstack((cam, np.ones((1, cam.shape[1])))))[:3]
        world_all.append(world.T)
        for j in range(n):
            if i == j:
                continue
            cj = w2c[j][:3, :3] @ world + w2c[j][:3, 3:4]
            z = cj[2]
            front = z > 1e-6
            u = np.rint(K[j][0, 0] * cj[0] / np.where(front, z, 1) + K[j][0, 2]).astype(int)
            v = np.rint(K[j][1, 1] * cj[1] / np.where(front, z, 1) + K[j][1, 2]).astype(int)
            inside = front & (u >= 0) & (u < w) & (v >= 0) & (v < h)
            frac_in = float(inside.mean()) if inside.size else 0.0
            if inside.sum() < 50:
                pairs[f"{i}->{j}"] = {"in_frame": frac_in, "silhouette": 0.0, "violation": 1.0, "agree": 0.0}
                sil.append(0.0); viol.append(1.0); agree.append(0.0); inframe.append(frac_in)
                continue
            ui, vi, zi = u[inside], v[inside], z[inside]
            in_mask = masks[j][vi, ui]
            dj = depth[j][vi, ui]
            rel = (zi - dj) / np.maximum(dj, 1e-6)
            s = float(in_mask.mean())
            # Free-space: point lies clearly in front of j's observed object surface.
            fv = float(((rel < -tol) & in_mask).sum() / max(in_mask.sum(), 1))
            ag = float(((np.abs(rel) <= tol) & in_mask).sum() / max(in_mask.sum(), 1))
            pairs[f"{i}->{j}"] = {"in_frame": round(frac_in, 3), "silhouette": round(s, 3),
                                  "violation": round(fv, 3), "agree": round(ag, 3)}
            sil.append(s); viol.append(fv); agree.append(ag); inframe.append(frac_in)
    pts = np.concatenate(world_all)
    center = np.median(pts, axis=0)
    centers = c2w[:, :3, 3]
    fwd = c2w[:, :3, 2]
    up = -c2w[:, :3, 1]
    rel_c = centers - center
    ang = np.degrees(np.arccos(np.clip(
        (rel_c / np.linalg.norm(rel_c, axis=1, keepdims=True)) @
        (rel_c / np.linalg.norm(rel_c, axis=1, keepdims=True)).T, -1, 1)))
    look_at_err = np.degrees(np.arccos(np.clip(np.sum(
        fwd * (-rel_c / np.linalg.norm(rel_c, axis=1, keepdims=True)), axis=1), -1, 1)))
    return {
        "silhouette_mean": round(float(np.mean(sil)), 4),
        "violation_mean": round(float(np.mean(viol)), 4),
        "agree_mean": round(float(np.mean(agree)), 4),
        "in_frame_mean": round(float(np.mean(inframe)), 4),
        "score": round(float(np.mean(sil) - np.mean(viol)), 4),
        "camera_angle_about_object_deg": np.round(ang, 1).tolist(),
        "camera_look_at_error_deg": np.round(look_at_err, 1).tolist(),
        "mean_up_world": np.round(up.mean(axis=0) / max(np.linalg.norm(up.mean(axis=0)), 1e-9), 3).tolist(),
        "pairs": pairs,
    }, pts, up.mean(axis=0)


def preview(points, up, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    up = up / max(np.linalg.norm(up), 1e-9)
    c = points - np.median(points, axis=0)
    # Build a frame with +Y = mean camera up; X = principal horizontal axis.
    flat = c - np.outer(c @ up, up)
    _, _, vt = np.linalg.svd(flat[:: max(1, len(flat) // 5000)], full_matrices=False)
    x = vt[0] - (vt[0] @ up) * up
    x /= max(np.linalg.norm(x), 1e-9)
    z = np.cross(x, up)
    local = np.stack((c @ x, c @ up, c @ z), axis=1)
    sub = local[:: max(1, len(local) // 15000)]
    fig, ax = plt.subplots(1, 3, figsize=(15, 5))
    for a, (i, j, name) in zip(ax, ((0, 1, "side (X-up)"), (2, 1, "front (Z-up)"), (0, 2, "top (X-Z)"))):
        a.scatter(sub[:, i], sub[:, j], s=0.3, c=sub[:, 1], cmap="viridis")
        a.set_aspect("equal"); a.set_title(name)
    fig.suptitle(title)
    fig.savefig(path, dpi=90)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=int, nargs="+", default=[504])
    ap.add_argument("--mesh", action="store_true", help="also fuse a mesh per variant")
    args = ap.parse_args()

    import torch
    from genie3d_api import da3_reconstruction as d3
    from depth_anything_3.utils.io.input_processor import InputProcessor
    from depth_anything_3.utils.io.output_processor import OutputProcessor

    inp = ROOT / args.inputs
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    photos = sorted(str(p) for p in inp.glob("*.jpg"))
    masks = sorted(str(p) for p in inp.glob("cutout-*.png"))
    assert photos and len(photos) == len(masks), "need matching photos and cutouts"

    model = d3._load_model(d3.MODEL_DIR / "model.safetensors", "cuda")
    ln3 = model.head.scratch.output_conv2_aux[-1][2]
    results = {}
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    for res in args.res:
        res = int(round(res / 14) * 14)
        imgs_pil, mask_arr = d3._prepare_square_photos(photos, masks, target_size=res)
        images_cpu, _, _ = InputProcessor()(imgs_pil, process_res=res, process_res_method="upper_bound_resize",
                                            num_workers=1, sequential=True)
        images = images_cpu.to("cuda")[None].float()
        variants = [("camdec", False, False), ("ray", True, False), ("ray_noLN3", True, True)]
        for name, ray, drop_ln in variants:
            model.head.scratch.output_conv2_aux[-1][2] = torch.nn.Identity() if drop_ln else ln3
            torch.cuda.reset_peak_memory_stats()
            t0 = time.perf_counter()
            try:
                with torch.inference_mode(), torch.autocast("cuda", dtype=dtype):
                    raw = model(images, None, None, [], False, ray, "saddle_balanced")
                pred = OutputProcessor()(raw)
            except Exception as exc:
                results[f"{name}@{res}"] = {"error": repr(exc)[:300]}
                print(f"{name}@{res} FAILED: {exc!r}"[:300])
                continue
            dt = time.perf_counter() - t0
            depth = pred.depth.astype(np.float64)
            if depth.shape[1:] != mask_arr.shape[1:]:
                raise RuntimeError(f"depth {depth.shape} vs mask {mask_arr.shape}")
            for interp in ("as_is", "inverted"):
                ex = np.stack([_h(e) for e in pred.extrinsics])
                if interp == "inverted":
                    ex = np.linalg.inv(ex)
                key = f"{name}@{res}:{interp}"
                try:
                    metrics, pts, up = consistency(depth, pred.intrinsics.astype(np.float64), ex, mask_arr)
                except Exception as exc:  # report, keep going
                    results[key] = {"error": repr(exc)}
                    continue
                metrics["seconds"] = round(dt, 2)
                metrics["peak_vram_mb"] = round(torch.cuda.max_memory_allocated() / 2**20, 1)
                metrics["conf_mean"] = round(float(np.mean(pred.conf)), 3)
                results[key] = metrics
                preview(pts, up, out / f"{key.replace(':', '_').replace('@', '_')}.png",
                        f"{key} score={metrics['score']}")
                if args.mesh and interp == "as_is":
                    try:
                        mesh = d3.fuse_depths_to_printable_mesh(
                            pred.depth, pred.intrinsics, pred.extrinsics,
                            pred.conf.astype(np.float32), mask_arr, voxel_resolution=160)
                        mesh.export(out / f"{name}_{res}.glb")
                        metrics["mesh"] = {"vertices": len(mesh.vertices), "extents": np.round(mesh.extents, 3).tolist()}
                    except Exception as exc:
                        metrics["mesh"] = {"error": str(exc)[:300]}
            del raw, pred
            gc.collect()
        del images
        torch.cuda.empty_cache()
    (out / "ab_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    summary = sorted(((v.get("score", -9), k) for k, v in results.items()), reverse=True)
    for score, key in summary:
        r = results[key]
        print(f"{key:32s} score={score:+.3f} sil={r.get('silhouette_mean')} viol={r.get('violation_mean')} "
              f"agree={r.get('agree_mean')} angles={r.get('camera_angle_about_object_deg', [[]])[0]}")


if __name__ == "__main__":
    main()
