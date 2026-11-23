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

sys.path.insert(0, str(_ROOT))
from genie3d_api.orchestrator.manifest_registry import list_manifests, get_manifest
from genie3d_api.orchestrator.installation import inspect_installation
from genie3d_api.runtime_paths import WEIGHTS as _WEIGHTS_DIR
from genie3d_api.model_downloads import install_model
from genie3d_api.orchestrator.runtime_registry import inspect_runtime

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
    total, used, free = shutil.disk_usage(_WEIGHTS_DIR if _WEIGHTS_DIR.exists() else _WEIGHTS_DIR.anchor)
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
    """Downloads through the same installer and storage as the desktop UI."""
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
        install_model(get_manifest(model_id), report=print)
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
            installed = "[INSTALLED]" if verify_model(mid) else "[AVAILABLE]" if inspect_runtime(get_manifest(mid))['adapter_available'] else "[UNAVAILABLE]"
            print(f"• {mid:16} {installed:11} | {meta['tier']:12} | ~{meta['tested_vram_mb']}MB VRAM | {meta['name']}")
            print(f"  Description: {meta['description']}")
            print(f"  HuggingFace: {meta['repo_id']}\n")
        return

    if args.verify_only:
        print("\n--- Verifying Model Installations ---")
        results = [download_model(mid, verify_only=True) for mid in MODEL_REGISTRY]
        return 0 if all(results) else 1

    if args.model:
        return 0 if download_model(args.model) else 1
    elif args.all:
        results = [download_model(mid) for mid in MODEL_REGISTRY]
        return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
