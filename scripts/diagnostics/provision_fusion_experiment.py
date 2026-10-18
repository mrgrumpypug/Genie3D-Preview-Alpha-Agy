"""Provision upstream experiment weights explicitly, outside the app model catalog."""
from pathlib import Path
import hashlib
import json
import torch
from huggingface_hub import hf_hub_download
from romatch import roma_outdoor

root = Path(__file__).resolve().parents[2]/"output/experiments/fusion-weights"
root.mkdir(parents=True, exist_ok=True)
urls = roma_outdoor.__globals__["weight_urls"]
for name, url in (("roma_outdoor.pth", urls["romatch"]["outdoor"]), ("dinov2_vitl14.pth", urls["dinov2"])):
    path = root/name
    if not path.exists():
        torch.hub.download_url_to_file(url, str(path), progress=False)
revision = "184008f877d7ad1ad4c2cd2182a9bd1f63d0e5be"
hf_hub_download("Ruicheng/moge-3-vitl", "model.pt", revision=revision, local_dir=root/"moge3")
files = [root/"roma_outdoor.pth", root/"dinov2_vitl14.pth", root/"moge3/model.pt"]
hashes = {}
for path in files:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8*1024*1024), b''):
            digest.update(block)
    hashes[path.relative_to(root).as_posix()] = digest.hexdigest()
if hashes["moge3/model.pt"] != "9b41b7b9f65ad80aab7ad686f5e9cc0d1fd33f1964022618dfbcd52fc1fb7925":
    raise RuntimeError("MoGe checkpoint digest differs from the published asset provenance")
(root/"provenance.json").write_text(json.dumps({"moge_revision": revision, "sha256": hashes,
    "roma_source": urls["romatch"]["outdoor"], "dinov2_source": urls["dinov2"]}, indent=2))
print("Experiment checkpoints downloaded and fingerprinted.")
