"""Independently inspect actual front-end STL and live-API 3MF artifacts."""
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import trimesh

root = Path(sys.argv[1]).resolve()
frontend = json.loads((root / "frontend-report.json").read_text())
results = []
namespace = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
for expected in frontend["results"]:
    kind = expected["kind"]
    stl = trimesh.load(root / f"{kind}.stl", force="mesh")
    with zipfile.ZipFile(root / f"{kind}.3mf") as package:
        assert package.testzip() is None
        model = ET.fromstring(package.read("3D/3dmodel.model"))
    assert model.attrib["unit"] == "millimeter"
    vertices = [[float(v.attrib[key]) for key in ("x", "y", "z")] for v in model.findall(".//m:vertex", namespace)]
    faces = [[int(v.attrib[key]) for key in ("v1", "v2", "v3")] for v in model.findall(".//m:triangle", namespace)]
    converted = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    for name, mesh in (("stl", stl), ("3mf", converted)):
        assert mesh.is_watertight and mesh.is_winding_consistent, (kind, name, "topology")
        assert len(mesh.split()) == 1 and mesh.volume > 0, (kind, name, "solid")
        np.testing.assert_allclose(mesh.extents, expected["dimensions"], atol=0.0001)
        np.testing.assert_allclose(mesh.volume, expected["volume"], rtol=0.00001)
        assert abs(mesh.bounds[0, 2]) < 0.00001, (kind, name, "bed")
    # The existing auto-level contract also centres the footprint on the bed.
    centred_bounds = stl.bounds.copy()
    centred_bounds[:, :2] -= stl.bounds[:, :2].mean(axis=0)
    np.testing.assert_allclose(converted.bounds, centred_bounds, atol=0.0001)
    results.append({"kind": kind, "dimensions_mm": converted.extents.tolist(), "volume_mm3": float(converted.volume), "watertight": True, "connected": True, "grip_on_bed": True})
report = {"status": "passed", "results": results}
(root / "independent-report.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report))
