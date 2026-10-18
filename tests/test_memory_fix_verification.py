"""Behavioral checks for cut_cells: ongoing RAM admission and union equivalence.

These replace the old source-text assertions (which forbade the string
``batch_boolean`` while the implementation still calls it). Run with the
isolated geometry runtime, which provides manifold3d:

    output/experiments/cadfit-runtime/Scripts/python.exe -m unittest tests.test_memory_fix_verification

No models or image inputs.
"""
import json
import shutil
import sys
import unittest
import uuid
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from genie3d_api.error_formatter import ReconstructionResourceError
from genie3d_api.fusion_patch_cells import cut_cells

MIB = 1024 ** 2

_RUNTIME_ONLY = 'the isolated geometry runtime (manifold3d) is required' \
    if find_spec('manifold3d') is None else None


class _FixtureDir:
    """Per-test directory with inherited workspace permissions.

    ``tempfile.mkdtemp`` applies a restrictive 0o700-style DACL on Windows;
    restricted sandboxes then cannot write files inside it. A plain ``mkdir``
    (no mode) inherits the workspace ACLs and stays writable.
    """

    def __init__(self):
        self.root = (Path(__file__).resolve().parents[1] / '.test-tmp'
                     / ('fix-' + uuid.uuid4().hex[:8]))

    def __enter__(self):
        self.root.mkdir(parents=True)
        return self.root

    def __exit__(self, *exc_info):
        shutil.rmtree(self.root, ignore_errors=True)
        return False


def _write_spec(root):
    """Three overlapping boxes; every trimmed piece contains the origin."""
    scales = (1.0, 0.9, 1.0)
    directions = ((1, 0, 0), (-1, 0, 0), (0, 1, 0))
    for index, scale in enumerate(scales):
        trimesh.creation.box(extents=[scale] * 3).export(root / f'{index}.glb')
    spec = {
        'center': [0, 0, 0],
        'resolution': 384,
        'candidates': [
            {'path': f'{index}.glb', 'source_index': index,
             'direction': list(direction), 'quality': 1.0}
            for index, direction in enumerate(directions)
        ],
    }
    (root / 'spec.json').write_text(json.dumps(spec))
    return spec


class OngoingReserveCheckTests(unittest.TestCase):
    @unittest.skipIf(_RUNTIME_ONLY is not None, _RUNTIME_ONLY)
    def test_ram_reserve_is_checked_on_every_iteration(self):
        """Admission must be re-checked while the accumulator grows.

        A once-before-the-loop check consumes one reading and lets the whole
        assembly proceed; this test feeds enough RAM for the first two
        iterations and then drops below the 768 MiB reserve, so only a
        per-iteration check can abort before any output is written.
        """
        with _FixtureDir() as root:
            _write_spec(root)
            readings = iter([900 * MIB, 900 * MIB, 300 * MIB, 300 * MIB])
            with patch('psutil.virtual_memory',
                       side_effect=lambda: SimpleNamespace(
                           available=next(readings))):
                with self.assertRaisesRegex(ReconstructionResourceError,
                                            'RAM reserve'):
                    cut_cells(root / 'spec.json')
            self.assertFalse((root / 'assembled-cells.glb').exists(),
                             'partial output must not be written on reserve abort')
            self.assertFalse((root / 'assembly-report.json').exists())


class UnionEquivalenceTests(unittest.TestCase):
    @unittest.skipIf(_RUNTIME_ONLY is not None, _RUNTIME_ONLY)
    def test_incremental_union_matches_one_shot_batch_union(self):
        """The incremental accumulator must reproduce the batch Boolean result."""
        import manifold3d as manifold
        with _FixtureDir() as root:
            spec = _write_spec(root)
            report = cut_cells(root / 'spec.json')
            incremental = trimesh.load(root / 'assembled-cells.glb',
                                       force='mesh', process=False)
            self.assertTrue(incremental.is_watertight)
            self.assertEqual(report['components'], 1)

            # Reference: the pre-patch algorithm, one-shot batch union.
            folder = root
            candidates = spec['candidates']
            center = np.asarray(spec['center'])
            quality = np.asarray([c['quality'] for c in candidates])
            quality = np.clip(
                np.sqrt(quality / max(float(np.median(quality)), 1e-9)), .5, 2.)
            sites = np.asarray([c['direction'] for c in candidates]) * quality[:, None]
            pieces = []
            for i, item in enumerate(candidates):
                mesh = trimesh.load(folder / item['path'],
                                    force='mesh', process=False)
                trimesh.repair.fix_normals(mesh, multibody=True)
                properties = np.column_stack(
                    [mesh.vertices, np.full(len(mesh.vertices), i)]
                ).astype(np.float32)
                solid = manifold.Manifold(manifold.Mesh(
                    vert_properties=properties,
                    tri_verts=np.asarray(mesh.faces, np.uint32)))
                for j in range(len(candidates)):
                    if i == j:
                        continue
                    normal = sites[i] - sites[j]
                    normal /= np.linalg.norm(normal)
                    solid = solid.trim_by_plane(
                        normal.tolist(), float(normal @ center))
                if not solid.is_empty():
                    pieces.append(solid)
            reference = manifold.Manifold.batch_boolean(pieces,
                                                        manifold.OpType.Add)
            output = reference.to_mesh()
            # Weld through the kernel's explicit topology map exactly as
            # cut_cells does; position rounding alone would leave duplicate
            # coincident vertices and an open mesh.
            properties = np.asarray(output.vert_properties)
            indices = np.arange(len(properties))
            indices[np.asarray(output.merge_from_vert, dtype=int)] = \
                np.asarray(output.merge_to_vert, dtype=int)
            while not np.array_equal(indices, indices[indices]):
                indices = indices[indices]
            reference_mesh = trimesh.Trimesh(properties[:, :3],
                                             indices[np.asarray(output.tri_verts)],
                                             process=False)
            reference_mesh.remove_unreferenced_vertices()

            self.assertTrue(reference_mesh.is_watertight)
            self.assertAlmostEqual(incremental.volume, reference_mesh.volume,
                                   delta=abs(reference_mesh.volume) * 1e-6)
            self.assertAlmostEqual(incremental.area, reference_mesh.area,
                                   delta=abs(reference_mesh.area) * 1e-6)
            np.testing.assert_allclose(incremental.bounds, reference_mesh.bounds,
                                       atol=1e-9)
            self.assertEqual(len(incremental.split(only_watertight=False)), 1)


if __name__ == '__main__':
    unittest.main()
