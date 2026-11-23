"""Bounded edit transport, immutable provenance and scoped cache lifecycle."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from genie3d_api.surfaces import edited_detail_v3 as edit
from tests import test_surface_detail_atlas as parent_fixtures

PROFILE = json.loads(Path('docs/agent/SURFACE_V3_STAGE5I_PROFILE.json').read_text(encoding='utf-8'))


class EditedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent_fixtures.DetailTests.setUpClass(); cls.f = parent_fixtures.DetailTests.f
        if not cls.f.native:
            return
        cls.tmp = tempfile.TemporaryDirectory(); cls.root = Path(cls.tmp.name)
        f = cls.f
        cls.session = edit.Session(parent_fixtures.DetailTests.value, f.source, f.bundle, f.binding, PROFILE, cls.root/'session')
        cls.tokens = dict(expected_parent_sha256=cls.session.parent_sha256, expected_revision=0)
        extent = max(f.source.extents)
        cls.translation = dict(kind='translate', vector=(np.array([1., -.5, .25])/np.linalg.norm([1., -.5, .25])*extent*.0001).tolist())
        cls.rot = dict(kind='rotate', axis=(np.array([1., 2., -1])/np.sqrt(6)).tolist(), angle=.0001, pivot=f.source.centroid.tolist())
        cls.value, cls.result, cls.report = cls.session.author(cls.translation, cls.root/'translation', **cls.tokens)

    @classmethod
    def tearDownClass(cls):
        if cls.f.native:
            cls.session.close(); cls.tmp.cleanup()

    def setUp(self):
        if not self.f.native:
            self.skipTest('native evaluator absent')

    def restore(self, value):
        with tempfile.TemporaryDirectory() as tmp:
            return self.session.restore(value, Path(tmp)/'replay', **self.tokens)

    def test_identity_exact_parent_and_zero_available_ram(self):
        with tempfile.TemporaryDirectory() as tmp, patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            value, result, report = self.session.author(dict(kind='identity'), Path(tmp)/'identity', **self.tokens)
        np.testing.assert_array_equal(result.vertices, parent_fixtures.DetailTests.result.vertices)
        self.assertEqual(value['result_sha256'], parent_fixtures.DetailTests.value['result_sha256'])
        self.assertTrue(report['rest_exact']); self.assertEqual(report['host_ram_reserve_bytes'], 0)

    def test_translation_closed_form_and_source_locks(self):
        g = self.session._layout['weights']; covered = np.zeros(len(g), bool)
        for row in self.session._charts.values():
            covered[row['members']] = True
        expected = parent_fixtures.DetailTests.result.vertices.copy()
        expected[covered] += g[covered, None]*np.array(self.translation['vector'])
        np.testing.assert_allclose(self.result.vertices, expected, atol=2e-14, rtol=0)
        np.testing.assert_array_equal(self.result.vertices[g == 0], self.f.source.vertices[g == 0])
        self.assertEqual(self.report['segment_fraction'], 1.)

    def test_rotation_transports_detail_independent_affine_oracle(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, result, _ = self.session.author(self.rot, Path(tmp)/'rotation', **self.tokens)
        source = self.f.source.vertices; parent = parent_fixtures.DetailTests.result.vertices
        g = self.session._layout['weights']; covered = np.zeros(len(g), bool)
        for row in self.session._charts.values():
            covered[row['members']] = True
        r = edit.rotation(self.rot['axis'], self.rot['angle']); pivot = np.array(self.rot['pivot'])
        expected = parent.copy(); active = covered & (g > 0)
        expected[active] += g[active, None]*((source[active]-pivot)@r.T+pivot-source[active])+(parent[active]-source[active])@(r-np.eye(3)).T
        np.testing.assert_allclose(result.vertices, expected, atol=2e-13, rtol=0)

    def test_native_frame_rigid_covariance_and_strain_rejection(self):
        rest = dict(du=np.array([[2., 0., 0.], [1., 1., 0.]]), dv=np.array([[.3, 3., 0.], [-1., 2., .1]]))
        r = edit.rotation(self.rot['axis'], .0001)
        moved = {k: a@r.T for k, a in rest.items()}
        transform, report = edit.frames(rest, moved, 3., PROFILE)
        np.testing.assert_allclose(transform, np.broadcast_to(r, transform.shape), atol=5e-16)
        self.assertLess(report['maximum_tangent_stretch_deviation'], 1e-14)
        with self.assertRaisesRegex(ValueError, 'frame/strain'):
            edit.frames(rest, {k: a*1.1 for k, a in rest.items()}, 3., PROFILE)
        with self.assertRaisesRegex(ValueError, 'degenerate'):
            edit.frames(rest, dict(du=rest['du'], dv=rest['du']), 3., PROFILE)

    def test_persist_replay_and_fresh_session(self):
        f = self.f
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.session.save(root/'edit.json', self.value, **self.tokens)
            with edit.Session(parent_fixtures.DetailTests.value, f.source, f.bundle, f.binding, PROFILE, root/'fresh') as fresh:
                value = fresh.load(root/'edit.json', **self.tokens)
                result, _ = fresh.restore(value, root/'replay', **self.tokens)
                np.testing.assert_array_equal(result.vertices, self.result.vertices)
            self.assertTrue(fresh.closed); self.assertFalse(fresh._charts); self.assertIsNone(fresh._base_mesh)
            with self.assertRaisesRegex(ValueError, 'closed'):
                fresh.restore(self.value, root/'closed', **self.tokens)

    def test_cage_and_transport_receipt_are_replayed(self):
        for field in ('cage', 'receipt'):
            value = deepcopy(self.value)
            if field == 'cage':
                value['charts'][0]['surface']['points'][0][2] += 1e-6
            else:
                value['charts'][0]['receipt']['transport_sha256'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'cage/transport replay'):
                self.restore(value)

    def test_parent_rehash_revision_and_result_hash_rejected(self):
        value = deepcopy(self.value); value['parent']['detail_receipt']['candidate_sha256'] = '0'*64
        value['parent_sha256'] = edit.digest(value['parent'])
        with self.assertRaisesRegex(ValueError, 'stale bounded edit parent'):
            self.restore(value)
        value = deepcopy(self.value); value['revision'] = 2
        with self.assertRaisesRegex(ValueError, 'revision'):
            self.restore(value)
        value = deepcopy(self.value); value['result_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'result hash'):
            self.restore(value)

    def test_expected_parent_revision_tokens_required(self):
        for tokens in (dict(expected_parent_sha256='0'*64, expected_revision=0), dict(expected_parent_sha256=self.session.parent_sha256, expected_revision=1)):
            with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, 'parent/revision token'):
                self.session.author(dict(kind='identity'), Path(tmp)/'bad', **tokens)

    def test_source_graph_binding_cache_invalidation(self):
        for attr, replacement in (('_source', self.f.source.copy()), ('_bundle', deepcopy(self.f.bundle)), ('_binding', deepcopy(self.f.binding))):
            if attr == '_source': replacement.vertices[0, 0] += .001
            elif attr == '_bundle': replacement.graph['stage5i_test'] = True
            else: replacement['geometry_sha256'] = '0'*64
            with patch.object(self.session, attr, replacement), self.assertRaisesRegex(ValueError, 'source/graph/binding'):
                self.session._verify(lambda: None)
        self.session._verify(lambda: None)

    def test_native_evaluator_and_readonly_cache_invalidation(self):
        row = next(iter(self.session._charts.values()))
        self.assertFalse(row['data']['positions'].flags.writeable)
        data = {k: a.copy() for k, a in row['data'].items()}; data['du'][0, 0] += .001
        with patch.dict(row, data=data), self.assertRaisesRegex(ValueError, 'native cache'):
            self.session._verify(lambda: None)
        with patch.object(edit, 'file_hash', return_value='0'*64), self.assertRaisesRegex(ValueError, 'native evaluator'):
            self.session._verify(lambda: None)

    def test_domain_and_unknown_handle_reject_without_damping(self):
        ops = [dict(kind='translate', vector=[float(max(self.f.source.extents))*.001, 0, 0]), dict(self.rot, angle=.001), dict(kind='handle', chart_id='absent', control_index=0, vector=[0, 0, 0]), dict(kind='translate', vector=[0, 0, 0])]
        reasons = ['control displacement', 'invalid finite number', 'unknown handle', 'no representable']
        for op, reason in zip(ops, reasons):
            with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, reason):
                self.session.author(op, Path(tmp)/'bad', **self.tokens)

    def test_cancellation_actual_oom_do_not_publish(self):
        def cancel(): raise InterruptedError('cancelled')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(InterruptedError):
                self.session.author(self.translation, root/'cancel', check_cancel=cancel, **self.tokens)
            with patch.object(edit.subdivision, 'build_basis', side_effect=MemoryError('actual allocation')):
                with self.assertRaises(MemoryError):
                    self.session.author(self.translation, root/'oom', **self.tokens)
            self.assertFalse((root/'cancel/attempt.json').exists()); self.assertFalse((root/'oom/attempt.json').exists())


if __name__ == '__main__':
    unittest.main()
