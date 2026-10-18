"""
Download Hunyuan3D-2.1 DiT model weights into Hunyuan3D-weights directory.
"""
import os
import sys
from pathlib import Path
from huggingface_hub import hf_hub_download

ROOT_DIR = Path(__file__).resolve().parent.parent
WEIGHTS_DIR = ROOT_DIR / "Hunyuan3D-weights"
TARGET_DIR = WEIGHTS_DIR / "tencent" / "Hunyuan3D-2.1" / "hunyuan3d-dit-v2-1"

def download_21():
    print(f"[*] Target destination: {TARGET_DIR}", flush=True)
    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    repo_id = "tencent/Hunyuan3D-2.1"
    files = [
        "hunyuan3d-dit-v2-1/config.yaml",
        "hunyuan3d-dit-v2-1/model.fp16.ckpt",
    ]

    for f in files:
        sub_name = Path(f).name
        dest_file = TARGET_DIR / sub_name
        if dest_file.exists() and dest_file.stat().st_size > 0:
            print(f"[+] Already exists: {dest_file} ({dest_file.stat().st_size / (1024*1024):.2f} MB)", flush=True)
            continue

        print(f"[*] Downloading {f} from {repo_id} ...", flush=True)
        downloaded_path = hf_hub_download(
            repo_id=repo_id,
            filename=f,
            local_dir=str(WEIGHTS_DIR / "tencent" / "Hunyuan3D-2.1"),
            local_dir_use_symlinks=False,
        )
        print(f"[+] Download complete: {downloaded_path}", flush=True)

    print("\n[SUCCESS] All Hunyuan3D 2.1 shapegen weights are ready in Hunyuan3D-weights!", flush=True)

if __name__ == "__main__":
    download_21()
