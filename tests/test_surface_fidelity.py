"""Projection fidelity, bounded correspondence and persistence contracts."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces import fidelity_v3 as fidelity, intent, organic_v3, representation_v3 as base, subdivision
from genie3d_api.surfaces.analysis_v3 import AnalysisConfig, analyze, geometry_hash


class FidelityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = (subdivision.ROOT/'output/experiments/surface-rebuild-build/Release/genie-subdivision.exe').is_file()
        n = 33
        points = np.array([[x, y, .4*x+.3*y] for x in np.linspace(-1, 1, n) for y in np.linspace(-1, 1, n)])
        faces = []
        for i in range(n-1):
            for j in range(n-1):
                a = i*n+j; faces.extend([[a, a+n, a+n+1], [a, a+n+1, a+1]])
        cls.truth = trimesh.Trimesh(points.copy(), faces, process=False)
        cls.source = cls.truth.copy()
        normal = np.array([-.4, -.3, 1.]); normal /= np.linalg.norm(normal)
        cls.source.vertices += np.random.default_rng(83479).normal(0, 2e-5, (len(points), 1))*normal
        cls.binding = intent.source_reference(cls.source)
        cls.bundle = intent.from_analysis(analyze(cls.source, replace(AnalysisConfig(), detector_samples=128, descriptor_samples=64)), cls.source, cls.binding)
        allowed = np.flatnonzero((abs(points[:, 0]) < .85) & (abs(points[:, 1]) < .85))
        cls.ann = organic_v3.annotation(cls.source, allowed.tolist(), np.setdiff1d(np.arange(len(points)), allowed).tolist(), provenance='explicit oblique-plane control')
        cls.pp = json.loads(Path('docs/agent/SURFACE_V3_STAGE4_PROFILE.json').read_text(encoding='utf-8'))
        cls.profile = json.loads(Path('docs/agent/SURFACE_V3_STAGE5_PROFILE.json').read_text(encoding='utf-8'))
        cls.projection = json.loads(Path('docs/agent/SURFACE_V3_STAGE5B_PROFILE.json').read_text(encoding='utf-8'))
        cls.layout, cls.ids = base._permissions(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, lambda: None)
        cls.target = cls.source.copy()
        cls.target.vertices += cls.layout['weights'][:, None]*(cls.truth.vertices-cls.source.vertices)
        if cls.native:
            with tempfile.TemporaryDirectory() as tmp:
                cls.value, cls.result, cls.report = fidelity.fit(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, cls.target, np.eye(4), cls.profile, cls.projection, Path(tmp)/'fit')

    def value_copy(self):
        if not self.native:
            self.skipTest('Pinned native evaluator not installed')
        return copy.deepcopy(self.value)

    def test_closest_projection_removes_oblique_normal_noise_better_than_fixed_parameters(self):
        value = self.value_copy()
        with tempfile.TemporaryDirectory() as tmp:
            fixed, _ = base.restore(value['base'], self.source, self.bundle, self.binding, Path(tmp)/'fixed')
        core = self.layout['core']
        rms = lambda mesh: np.sqrt(np.mean(np.sum((mesh.vertices[core]-self.truth.vertices[core])**2, axis=1)))
        self.assertLess(rms(self.result), rms(fixed)*.5)
        locked = self.layout['weights'] == 0
        np.testing.assert_array_equal(self.result.vertices[locked], self.source.vertices[locked])
        np.testing.assert_array_equal(self.result.faces, self.source.faces)

    def test_roundtrip_reruns_native_projection_and_matches_exact_hash(self):
        value = self.value_copy()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'projection.json'
            fidelity.save(path, value, self.source, self.bundle, self.binding)
            loaded = fidelity.load(path, self.source, self.bundle, self.binding)
            restored, _ = fidelity.restore(loaded, self.source, self.bundle, self.binding, Path(tmp)/'replay')
            self.assertEqual(value, loaded)
            np.testing.assert_array_equal(self.result.vertices, restored.vertices)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                fidelity.save(path, value, self.source, self.bundle, self.binding)

    def test_tampered_bounded_parameters_fail_deterministic_replay(self):
        value = self.value_copy(); value['projected_locations'][20][1] += .000001
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'correspondence replay'):
                fidelity.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'tampered')

    def test_nested_surface_and_result_hash_changes_reject(self):
        for kind in ('surface', 'result'):
            value = self.value_copy()
            if kind == 'surface':
                value['base']['surface']['points'][40][2] += 1e-5
            else:
                value['result_sha256'] = '0'*64
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                    fidelity.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'bad')

    def test_version_source_and_out_of_bound_correspondence_reject(self):
        for mutation in (lambda v: v.update(version=2), lambda v: v.update(unexpected=1),
                         lambda v: v['base'].update(graph_sha256='0'*64),
                         lambda v: v['projected_locations'][0].__setitem__(0, 64),
                         lambda v: v['projection_profile'].update(iterations=True)):
            value = self.value_copy(); mutation(value)
            with self.assertRaises(ValueError):
                fidelity.validate(value, self.source, self.bundle, self.binding)

    def test_singular_surface_tangents_reject(self):
        data = dict(du=np.ones((3, 3)), dv=np.ones((3, 3)), positions=np.ones((3, 3)))
        with self.assertRaisesRegex(ValueError, 'singular fitted tangent'):
            fidelity._step(data, np.zeros((3, 3)), self.projection)

    def test_actual_projection_displacement_bound_cannot_be_silently_clipped(self):
        value = self.value_copy(); profile = copy.deepcopy(self.projection)
        profile['maximum_parameter_displacement_cells'] = 1e-8
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'chart bounds'):
                fidelity.project(value['base'], self.source, self.bundle, self.binding, profile, Path(tmp)/'bounded')

    def test_cancellation_allocation_failure_and_zero_available_ram(self):
        value = self.value_copy()
        def cancel():
            raise RuntimeError('cancelled')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cancel.json'
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                fidelity.save(path, value, self.source, self.bundle, self.binding, check_cancel=cancel)
            self.assertFalse(path.exists())
            with patch.object(subdivision, 'build_basis', side_effect=MemoryError('actual allocation')):
                with self.assertRaises(MemoryError):
                    fidelity.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'oom')
            with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
                restored, _ = fidelity.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'zero')
            self.assertEqual(geometry_hash(restored.vertices, restored.faces), value['result_sha256'])


if __name__ == '__main__':
    unittest.main()
