"""Global authority, overlapping native fields and connected replay contracts."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces import atlas_v3 as atlas, intent, organic_v3, representation_v3 as base, subdivision
from genie3d_api.surfaces.analysis_v3 import AnalysisConfig, analyze
from genie3d_api.surfaces.autocorrect import digest


class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        n = 41
        truth = np.array([[x, y, .12*x+.08*y+.025*x*y] for x in np.linspace(-1, 1, n) for y in np.linspace(-1, 1, n)])
        faces = []
        for i in range(n-1):
            for j in range(n-1):
                a = i*n+j; faces += [[a, a+n, a+n+1], [a, a+n+1, a+1]]
        cls.source = trimesh.Trimesh(truth.copy(), faces, process=False)
        cls.source.vertices[:, 2] += np.random.default_rng(73139).normal(0, 1e-5, len(truth))
        cls.binding = intent.source_reference(cls.source)
        cls.bundle = intent.from_analysis(analyze(cls.source, replace(AnalysisConfig(), detector_samples=128, descriptor_samples=64)), cls.source, cls.binding)
        pin = n*n//2
        region = next(r for r in cls.bundle.graph['regions'] if pin in json.loads(cls.bundle.artifacts[r['support']])['vertices'])
        cls.bundle.graph['constraints'].append(dict(id='interior-source-pin', kind='fixed-position', target=region['id'], hard=True, priority=1000,
            author='unit test', residual='position-minus-target', units='source-local', tolerance=dict(value=0, provenance='exact-source-index'),
            vertex=pin, position=cls.source.vertices[pin].tolist()))
        allowed = np.flatnonzero((abs(truth[:, 0]) < .85) & (abs(truth[:, 1]) < .85))
        cls.ann = organic_v3.annotation(cls.source, allowed.tolist(), np.setdiff1d(np.arange(len(truth)), allowed).tolist(), provenance='explicit connected polynomial unit control')
        cls.pp = json.loads(Path('docs/agent/SURFACE_V3_STAGE4_PROFILE.json').read_text(encoding='utf-8'))
        cls.rp = json.loads(Path('docs/agent/SURFACE_V3_STAGE5_PROFILE.json').read_text(encoding='utf-8'))
        cls.projection = json.loads(Path('docs/agent/SURFACE_V3_STAGE5B_PROFILE.json').read_text(encoding='utf-8'))
        cls.profile = json.loads(Path('docs/agent/SURFACE_V3_STAGE5E_PROFILE.json').read_text(encoding='utf-8'))
        cls.layout, cls.ids = base._permissions(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, lambda: None)
        cls.target = cls.source.copy(); cls.target.vertices += cls.layout['weights'][:, None]*(truth-cls.source.vertices)
        cls.planning = atlas.grid_plan(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, np.eye(4))
        cls.native = (subdivision.ROOT/'output/experiments/surface-rebuild-build/Release/genie-subdivision.exe').is_file()
        if cls.native:
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    cls.value, cls.result, cls.report = atlas.fit(cls.source, cls.bundle, cls.binding, cls.ann, cls.pp, cls.target, cls.planning, cls.rp, cls.projection, cls.profile, Path(tmp)/'fit')
                except ValueError:
                    attempt = Path(tmp)/'fit/attempt.json'
                    if attempt.exists():
                        data = json.loads(attempt.read_text(encoding='utf-8'))
                        print({'unit_atlas_report': data['report'], 'abstentions': data['representation']['abstentions']}, flush=True)
                    raise

    def test_connected_overlap_preserves_global_locks_and_indices(self):
        if not self.native: self.skipTest('native evaluator absent')
        locked = self.layout['weights'] == 0
        np.testing.assert_array_equal(self.result.vertices[locked], self.source.vertices[locked])
        np.testing.assert_array_equal(self.result.faces, self.source.faces)
        self.assertGreater(self.report['overlap_vertices'], 0); self.assertGreaterEqual(self.report['coverage_fraction'], .95)
        self.assertEqual(len(self.value['patches'])+len(self.value['abstentions']), 9)
        self.assertGreater(np.linalg.norm(self.result.vertices-self.source.vertices), 0)

    def test_persistence_and_reordered_chart_inputs_replay_exactly(self):
        if not self.native: self.skipTest('native evaluator absent')
        value = deepcopy(self.value)
        value['planning'].reverse(); value['patches'].reverse(); value['abstentions'].reverse()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); atlas.save(root/'atlas.json', value, self.source, self.bundle, self.binding)
            loaded = atlas.load(root/'atlas.json', self.source, self.bundle, self.binding)
            with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
                restored, report = atlas.restore(loaded, self.source, self.bundle, self.binding, root/'native')
            np.testing.assert_array_equal(restored.vertices, self.result.vertices)
            self.assertEqual(report, self.report)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                atlas.save(root/'atlas.json', value, self.source, self.bundle, self.binding)

    def test_no_local_support_can_bypass_global_protection(self):
        if not self.native: self.skipTest('native evaluator absent')
        value = deepcopy(self.value); extra = int(self.ann['protected_vertices'][0])
        value['planning'][0]['allowed_vertices'] = sorted(value['planning'][0]['allowed_vertices']+[extra])
        with self.assertRaisesRegex(ValueError, 'global permissions'):
            atlas.validate(value, self.source, self.bundle, self.binding)
        value = deepcopy(self.value); value['patches'][0]['representation']['base']['annotation']['provenance'] = 'new global authority'
        with self.assertRaisesRegex(ValueError, 'permission mask'):
            atlas.validate(value, self.source, self.bundle, self.binding)

    def test_stale_bindings_versions_missing_duplicate_and_untyped_data_reject(self):
        if not self.native: self.skipTest('native evaluator absent')
        mutations = [lambda v: v.update(version=2), lambda v: v['source'].update(geometry_sha256='0'*64),
                     lambda v: v.update(graph_sha256='0'*64), lambda v: v['planning'].append(deepcopy(v['planning'][0])),
                     lambda v: v['patches'].append(deepcopy(v['patches'][0])), lambda v: v['patches'].pop(),
                     lambda v: v['patches'][0].update(offsets=[])]
        for mutate in mutations:
            value = deepcopy(self.value); mutate(value)
            with self.assertRaises(ValueError): atlas.validate(value, self.source, self.bundle, self.binding)

    def test_incompatible_child_settings_reject(self):
        if not self.native: self.skipTest('native evaluator absent')
        value = deepcopy(self.value); value['patches'][0]['representation']['projection_profile']['iterations'] = 4
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            atlas.validate(value, self.source, self.bundle, self.binding)

    def test_changed_bounded_native_correspondence_cannot_be_an_offset_patch(self):
        if not self.native: self.skipTest('native evaluator absent')
        value = deepcopy(self.value); value['patches'][0]['representation']['projected_locations'][5][1] += 1e-7
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'correspondence replay'):
                atlas.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'native')

    def test_uncovered_vertices_remain_in_coverage_denominator(self):
        if not self.native: self.skipTest('native evaluator absent')
        value = deepcopy(self.value); value['patches'] = []
        value['abstentions'] = [dict(id=s['id'], reason='declared unavailable chart') for s in value['planning']]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'coverage/overlap'):
                atlas.restore(value, self.source, self.bundle, self.binding, Path(tmp)/'native')

    def test_opposed_overlaps_reject_even_when_their_mean_motion_is_zero(self):
        ids = self.ids; raw = self.source.vertices[ids].copy(); delta = np.array([0, 0, .003])
        fields = [('a', ids, np.ones(len(ids)), raw+delta), ('b', ids, np.ones(len(ids)), raw-delta)]
        result, report = atlas._blend(self.source, self.layout, ids, fields, self.profile)
        self.assertFalse(report['passed']); self.assertGreater(report['maximum_overlap_disagreement'], .005)
        np.testing.assert_allclose(result.vertices, self.source.vertices, rtol=0, atol=1e-15)

    def test_complete_aggregate_native_failure_rejects(self):
        if not self.native: self.skipTest('native evaluator absent')
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(atlas, 'restore', return_value=(self.result, self.report)), patch('genie3d_api.surfaces.validity_v2.audit_mesh', return_value={'no_detected_defects': False}) as audit:
                report = atlas.qualify(self.value, self.source, self.bundle, self.binding, self.result, Path(tmp)/'validation')
        self.assertEqual(audit.call_count, 4); self.assertFalse(report['structurally_qualified']); self.assertEqual(report['choice'], 'preserve-source')

    def test_cancellation_and_actual_allocator_failures_propagate(self):
        def cancel(): raise InterruptedError('cancelled')
        with self.assertRaises(InterruptedError):
            atlas.grid_plan(self.source, self.bundle, self.binding, self.ann, self.pp, np.eye(4), check_cancel=cancel)
        with patch.object(atlas.np, 'zeros_like', side_effect=MemoryError('actual allocator')):
            with self.assertRaises(MemoryError): atlas._blend(self.source, self.layout, self.ids, [], self.profile)

    def test_full_sphere_is_not_an_oriented_height_chart(self):
        sphere = trimesh.creation.icosphere(subdivisions=1)
        with self.assertRaisesRegex(ValueError, 'normals do not admit'):
            atlas.hemisphere_frame(sphere, np.arange(len(sphere.vertices)))

    def test_off_source_global_pin_cannot_be_reinterpreted(self):
        bundle = deepcopy(self.bundle); pin = int(self.ids[len(self.ids)//2])
        region = next(r for r in bundle.graph['regions'] if pin in json.loads(bundle.artifacts[r['support']])['vertices'])
        bundle.graph['constraints'].append(dict(id='off-source-pin', kind='fixed-position', target=region['id'], hard=True, priority=1000,
            author='unit test', residual='position-minus-target', units='source-local', tolerance=dict(value=0, provenance='exact-source-index'),
            vertex=pin, position=(self.source.vertices[pin]+[0, 0, .001]).tolist()))
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            atlas.grid_plan(self.source, bundle, self.binding, self.ann, self.pp, np.eye(4))


if __name__ == '__main__':
    unittest.main()
