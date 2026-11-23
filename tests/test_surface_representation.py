"""Source binding, protected seams, ambiguity and actual evaluator roundtrip."""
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

from genie3d_api.surfaces import intent, organic_v3, representation_v3 as rep, subdivision
from genie3d_api.surfaces.analysis_v3 import AnalysisConfig, analyze, geometry_hash
from genie3d_api.surfaces.autocorrect import digest


class RepresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        n = 33
        p = np.array([[x, y, .03*(x*x+y*y)] for x in np.linspace(-1, 1, n) for y in np.linspace(-1, 1, n)])
        faces = []
        for i in range(n-1):
            for j in range(n-1):
                a = i*n+j; faces.extend([[a, a+n, a+n+1], [a, a+n+1, a+1]])
        cls.source = trimesh.Trimesh(p.copy(), faces, process=False)
        cls.source.vertices[:, 2] += np.random.default_rng(84931).normal(0, 1e-5, len(p))
        cls.binding = intent.source_reference(cls.source)
        cls.bundle = intent.from_analysis(analyze(cls.source, replace(AnalysisConfig(), detector_samples=128, descriptor_samples=64)), cls.source, cls.binding)
        allowed = np.flatnonzero((abs(p[:, 0]) < .85) & (abs(p[:, 1]) < .85))
        cls.ann = organic_v3.annotation(cls.source, allowed.tolist(), np.setdiff1d(np.arange(len(p)), allowed).tolist(), provenance='portable explicit chart permissions')
        cls.pp = json.loads(Path('docs/agent/SURFACE_V3_STAGE4_PROFILE.json').read_text(encoding='utf-8'))
        cls.profile = json.loads(Path('docs/agent/SURFACE_V3_STAGE5_PROFILE.json').read_text(encoding='utf-8'))
        cls.layout, cls.ids = rep._permissions(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, lambda: None)
        cls.target = cls.source.copy()
        cls.target.vertices[:, 2] += cls.layout['weights']*(p[:, 2]-cls.source.vertices[:, 2])
        cls.native = (subdivision.ROOT/'output/experiments/surface-rebuild-build/Release/genie-subdivision.exe').is_file()
        if cls.native:
            with tempfile.TemporaryDirectory() as tmp:
                cls.value, cls.result, cls.report = rep.fit(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, cls.target, np.eye(4), cls.profile, Path(tmp)/'fit')

    def value_copy(self):
        if not self.native:
            self.skipTest('Pinned native evaluator not installed')
        return copy.deepcopy(self.value)

    def test_fit_retains_exact_source_exterior_graph_locks_and_topology(self):
        self.value_copy()
        locked = self.layout['weights'] == 0
        np.testing.assert_array_equal(self.result.vertices[locked], self.source.vertices[locked])
        np.testing.assert_array_equal(self.result.faces, self.source.faces)
        self.assertGreater(np.linalg.norm(self.result.vertices-self.source.vertices), 0)
        self.assertEqual(digest(self.bundle.graph), self.value['graph_sha256'])

    def test_irregular_support_keeps_exact_interior_hard_pin(self):
        self.value_copy()
        bundle = copy.deepcopy(self.bundle); pin = int(self.ids[len(self.ids)//2])
        region = next(r for r in bundle.graph['regions'] if pin in json.loads(bundle.artifacts[r['support']])['vertices'])
        bundle.graph['constraints'].append(dict(id='interior-pin', kind='fixed-position', target=region['id'], hard=True, priority=1000,
            author='portable test', residual='position-minus-target', units='source-local', tolerance=dict(value=0, provenance='exact-source-index'),
            vertex=pin, position=self.source.vertices[pin].tolist()))
        target = self.target.copy(); target.vertices[pin] = self.source.vertices[pin]
        with tempfile.TemporaryDirectory() as tmp:
            value, result, report = rep.fit(self.source, bundle, self.binding, self.ann, self.pp, target, np.eye(4), self.profile, Path(tmp)/'pin')
        np.testing.assert_array_equal(result.vertices[pin], self.source.vertices[pin])
        self.assertNotIn(pin, value['mapping']['vertex_ids'])
        bundle.graph['constraints'][-1]['position'][2] += .00001
        with self.assertRaisesRegex(ValueError, 'conflict'):
            rep._permissions(self.source, bundle, self.binding, self.ann, self.pp, lambda: None)

    def test_native_save_load_reevaluation_has_exact_geometry_hash(self):
        value = self.value_copy()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'representation.json'
            rep.save(path, value, self.source, self.bundle, self.binding)
            loaded = rep.load(path, self.source, self.bundle, self.binding)
            actual, _ = rep.restore(loaded, self.source, self.bundle, self.binding, Path(tmp)/'restore')
            self.assertEqual(value, loaded)
            np.testing.assert_array_equal(actual.vertices, self.result.vertices)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                rep.save(path, value, self.source, self.bundle, self.binding)

    def test_stale_source_graph_frame_and_version_reject(self):
        for mutation in (lambda v: v['source'].update(geometry_sha256='0'*64),
                         lambda v: v.update(graph_sha256='0'*64),
                         lambda v: v.update(version=2),
                         lambda v: v['source']['local_to_document'].__setitem__(3, 1.)):
            value = self.value_copy(); mutation(value)
            with self.assertRaises(ValueError):
                rep.validate(value, self.source, self.bundle, self.binding)

    def test_corrupt_mapping_weights_and_cage_metadata_reject(self):
        for mutation in (lambda v: v['mapping']['vertex_ids'].__setitem__(0, 0),
                         lambda v: v['mapping']['locations'][0].__setitem__(1, .1234),
                         lambda v: v['weights'].__setitem__(0, 1.1),
                         lambda v: v['surface']['pins'].append(0),
                         lambda v: v.update(extra='unexpected')):
            value = self.value_copy(); mutation(value)
            with self.assertRaises(ValueError):
                rep.validate(value, self.source, self.bundle, self.binding)

    def test_modified_controls_cannot_restore_with_stale_result_hash(self):
        value = self.value_copy(); value['surface']['points'][40][2] += .00001
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                rep.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'bad')

    def test_target_cannot_move_protected_vertex(self):
        target = self.target.copy(); target.vertices[0, 2] += 1e-6
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'protection'):
                rep.fit(self.source, self.bundle, self.binding, self.ann, self.pp, target, np.eye(4), self.profile, Path(tmp)/'bad')
            self.assertFalse((Path(tmp)/'bad').exists())

    def test_two_sheets_with_distinct_vertices_are_rejected_as_overlapping(self):
        source = self.source.copy()
        other = self.source.copy(); other.vertices += [.013, .017, .2]
        combined = trimesh.util.concatenate([source, other])
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            rep.mapping(combined, np.arange(len(combined.vertices)), np.eye(4), 8)

    def test_folded_projection_and_singular_frame_reject(self):
        with self.assertRaisesRegex(ValueError, 'ambiguous|folded|singular'):
            rep.mapping(trimesh.creation.icosphere(subdivisions=2), np.arange(162), np.eye(4), 8)
        with self.assertRaises(ValueError):
            rep.mapping(self.source, self.ids, np.zeros((4, 4)), 8)

    def test_cancellation_and_actual_allocation_failure_do_not_write_output(self):
        def cancel():
            raise RuntimeError('cancelled')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cancel.json'
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                rep.save(path, self.value_copy(), self.source, self.bundle, self.binding, check_cancel=cancel)
            self.assertFalse(path.exists())
            with patch.object(subdivision, 'build_basis', side_effect=MemoryError('actual allocation')):
                with self.assertRaises(MemoryError):
                    rep.fit(self.source, self.bundle, self.binding, self.ann, self.pp, self.target, np.eye(4), self.profile, Path(tmp)/'oom')
            self.assertFalse((Path(tmp)/'oom/representation.json').exists())

    def test_zero_free_ram_does_not_block_native_fit(self):
        value = self.value_copy()
        with tempfile.TemporaryDirectory() as tmp, patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            restored, _ = rep.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'zero')
        self.assertEqual(geometry_hash(restored.vertices, restored.faces), value['result_sha256'])

    def test_corrupt_duplicate_key_and_noncanonical_json_reject(self):
        self.value_copy()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'bad.json'
            for content in ('{"schema":1,"schema":2}', json.dumps(self.value, indent=2)):
                path.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    rep.load(path, self.source, self.bundle, self.binding)


if __name__ == '__main__':
    unittest.main()
