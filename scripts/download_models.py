#!/usr/bin/env python3
"""
download_models.py — Genie 3D Model Downloader, Verifier & Quantization Installer
Downloads and verifies the quantized model lineup for the 8GB VRAM RTX 4060 target.

Usage:
  python scripts/download_models.py --list
  python scripts/download_models.py --model flux2-klein-4b
  python scripts/download_models.py --verify-only
  python scripts/download_models.py --all
"""

import os
import sys
import argparse
import shutil
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_WEIGHTS_DIR = _ROOT / "models" / "weights"
_WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(_ROOT))
from genie3d_api.orchestrator.manifest_registry import list_manifests, get_manifest
from genie3d_api.orchestrator.installation import inspect_installation

MODEL_REGISTRY = {
    m['model']['id']: {
        'name': m.get('display', {}).get('name', m['model']['id']),
        'tier': m.get('display', {}).get('tier', 'Experimental'),
        'repo_id': m.get('installation', {}).get('repository'),
        'revision': m.get('installation', {}).get('revision'),
        'estimated_size_gb': m.get('installation', {}).get('estimated_size_gb', 0),
        'allow_patterns': m.get('installation', {}).get('allow_patterns'),
        'target_dir': _WEIGHTS_DIR / m['model']['id'],
        'tested_vram_mb': m.get('hardware_profile', {}).get('tested_vram_mb', 'unmeasured'),
        'description': m.get('display', {}).get('description', ''),
        'extras': m.get('installation', {}).get('extras', []),
        'availability': m.get('availability', {}),
    } for m in list_manifests()
}


def check_disk_space(required_gb: float) -> bool:
    """Checks if current drive has sufficient free space."""
    total, used, free = shutil.disk_usage(_ROOT)
    free_gb = free / (1024 ** 3)
    if free_gb < required_gb:
        print(f"[ERROR] Insufficient disk space: {free_gb:.1f} GB available, {required_gb:.1f} GB required.")
        return False
    return True


def verify_model(model_id: str) -> bool:
    """Checks if model files are installed and valid locally."""
    meta = MODEL_REGISTRY.get(model_id)
    if not meta:
        print(f"[!] Unknown model ID: {model_id}")
        return False

    target_dir: Path = meta["target_dir"]
    if not target_dir.exists():
        return False

    return inspect_installation(get_manifest(model_id))['installed']


def download_model(model_id: str, verify_only: bool = False) -> bool:
    """Downloads and verifies weights using huggingface_hub snapshot_download."""
    meta = MODEL_REGISTRY.get(model_id)
    if not meta:
        print(f"[!] Unknown model ID: {model_id}")
        return False

    print(f"\n==================================================")
    print(f"  Model: {meta['name']}")
    print(f"  Tier:  {meta['tier']} | Target VRAM: ~{meta['tested_vram_mb']}MB")
    print(f"  Repo:  {meta['repo_id']}")
    print(f"==================================================")

    target_dir: Path = meta["target_dir"]

    if verify_only:
        installed = verify_model(model_id)
        status = "[OK] Installed & Verified" if installed else "[MISSING] Not yet installed"
        print(f"Status: {status} (Location: {target_dir})")
        return installed

    if not check_disk_space(meta["estimated_size_gb"]):
        return False

    if meta['availability'].get('state') == 'UNAVAILABLE':
        print(meta['availability'].get('reason', 'Official download unavailable'))
        return False
    try:
        from huggingface_hub import snapshot_download
        print(f"[*] Downloading weights to {target_dir}...")
        snapshot_download(
            repo_id=meta["repo_id"],
            local_dir=str(target_dir),
            revision=meta.get("revision"),
            allow_patterns=meta.get("allow_patterns"),
            resume_download=True,
        )

        for extra in meta['extras']:
            extra_dir = (target_dir / extra['subdirectory']).resolve()
            if not extra_dir.is_relative_to(target_dir.resolve()):
                raise ValueError('Invalid model dependency directory')
            snapshot_download(repo_id=extra['repository'], revision=extra.get('revision'), local_dir=str(extra_dir))

        # Ensure 9B transformer config.json is present
        if model_id == "flux2-klein-9b":
            cfg_path = target_dir / "config.json"
            if not cfg_path.exists():
                import json
                cfg = {
                    "_class_name": "Flux2Transformer2DModel",
                    "_diffusers_version": "0.37.0.dev0",
                    "attention_head_dim": 128,
                    "axes_dims_rope": [32, 32, 32, 32],
                    "eps": 1e-06,
                    "guidance_embeds": False,
                    "in_channels": 128,
                    "joint_attention_dim": 12288,
                    "mlp_ratio": 3.0,
                    "num_attention_heads": 32,
                    "num_layers": 8,
                    "num_single_layers": 24,
                    "out_channels": None,
                    "patch_size": 1,
                    "rope_theta": 2000,
                    "timestep_guidance_channels": 256,
                }
                with open(cfg_path, "w", encoding="utf-8") as f:
                    json.dump(cfg, f, indent=2)

        if not verify_model(model_id):
            print(f"[ERROR] Download incomplete: {inspect_installation(get_manifest(model_id))['missing']}")
            return False
        print(f"[SUCCESS] Download completed and verified: {meta['name']}")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to download {model_id}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Genie 3D Model Downloader & Verifier")
    parser.add_argument("--model", type=str, choices=list(MODEL_REGISTRY.keys()), help="Model ID to download")
    parser.add_argument("--all", action="store_true", help="Download all registered models")
    parser.add_argument("--verify-only", action="store_true", help="Verify installation status without downloading")
    parser.add_argument("--list", action="store_true", help="List registered models and hardware specs")

    args = parser.parse_args()

    if args.list or len(sys.argv) == 1:
        print("\n--- Genie 3D Model Registry (Target: RTX 4060 Laptop, 8GB VRAM) ---")
        for mid, meta in MODEL_REGISTRY.items():
            installed = "[INSTALLED]" if verify_model(mid) else "[AVAILABLE]"
            print(f"• {mid:16} {installed:11} | {meta['tier']:12} | ~{meta['tested_vram_mb']}MB VRAM | {meta['name']}")
            print(f"  Description: {meta['description']}")
            print(f"  HuggingFace: {meta['repo_id']}\n")
        return

    if args.verify_only:
        print("\n--- Verifying Model Installations ---")
        for mid in MODEL_REGISTRY:
            download_model(mid, verify_only=True)
        return

    if args.model:
        download_model(args.model)
    elif args.all:
        for mid in MODEL_REGISTRY:
            download_model(mid)


if __name__ == "__main__":
    main()
