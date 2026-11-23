"""Rest-fixed detail provenance, native replay, protection and domain limits."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from genie3d_api.surfaces import detail_atlas_v3 as detail, organic_v3
from tests import test_surface_atlas as fixtures

HP = json.loads(Path('docs/agent/SURFACE_V3_STAGE5H_PROFILE.json').read_text(encoding='utf-8'))
AP = json.loads(Path('docs/agent/SURFACE_V3_STAGE5G_PROFILE.json').read_text(encoding='utf-8'))


class DetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.AtlasTests.setUpClass(); cls.f = fixtures.AtlasTests
        if not cls.f.native:
            return
        f = cls.f; rp = deepcopy(f.rp); rp['ridge'] = .001
        # One wide native support retains the full source annotation and pin.
        plan = [dict(id='whole-chart', allowed_vertices=f.ann['allowed_vertices'], frame=np.eye(4).tolist(), failure=None)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cls.rest = detail.build_rest(f.source, f.bundle, f.binding, f.ann, f.pp, plan, rp, AP, f.profile, HP, root/'rest')
            cls.value, cls.result, cls.report = detail.author(cls.rest, f.source, f.bundle, f.binding, root/'author')

    def setUp(self):
        if not self.f.native:
            self.skipTest('native evaluator absent')

    def reject(self, value, reason):
        f = self.f
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, reason):
                detail.restore(value, f.source, f.bundle, f.binding, Path(tmp)/'replay')

    def test_native_roundtrip_source_kernel_and_zero_available_ram(self):
        f = self.f
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            detail.save(root/'detail.json', self.value, f.source, f.bundle, f.binding)
            loaded = detail.load(root/'detail.json', f.source, f.bundle, f.binding)
            with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
                result, report = detail.restore(loaded, f.source, f.bundle, f.binding, root/'replay')
            np.testing.assert_array_equal(result.vertices, self.result.vertices)
            np.testing.assert_array_equal(result.vertices[f.layout['weights'] == 0], f.source.vertices[f.layout['weights'] == 0])
            np.testing.assert_array_equal(result.faces, f.source.faces)
            expected = organic_v3.propose(f.source, f.bundle, f.binding, f.ann, f.pp)
            np.testing.assert_allclose(result.vertices, expected.mesh.vertices, atol=1e-15, rtol=0)
            self.assertTrue(report['source_detail_kernel_replayed']); self.assertTrue(report['rest_fixed_only'])
            self.assertEqual(report['host_ram_reserve_bytes'], 0)

    def test_residual_with_recomputed_hash_is_still_rejected(self):
        v = deepcopy(self.value); p = v['rest']['patches'][0]
        p['residual'][0][2] += .01; p['residual_sha256'] = detail.prior.array_hash(np.array(p['residual']))
        self.reject(v, 'source residual replay mismatch')

    def test_cage_edits_and_stale_prior_are_outside_domain(self):
        v = deepcopy(self.value); v['rest']['patches'][0]['surface']['points'][0][2] += .01
        self.reject(v, 'rest cage changed')
        v = deepcopy(self.value); v['rest']['patches'][0]['prior_receipt']['prior_sha256'] = '0'*64
        self.reject(v, 'stale detail prior receipt')

    def test_arbitrary_delta_even_with_valid_hash_cannot_author_geometry(self):
        v = deepcopy(self.value); row = v['detail_fields'][0]
        row['delta'][0][2] += .01; row['delta_sha256'] = detail.prior.array_hash(np.array(row['delta']))
        self.reject(v, 'differs from source kernel replay')

    def test_changed_kernel_receipt_and_segment_are_rejected(self):
        v = deepcopy(self.value); v['detail_receipt']['candidate_sha256'] = '0'*64
        self.reject(v, 'unauthorized detail kernel receipt')
        v = deepcopy(self.value); v['segment_fraction'] = .5
        self.reject(v, 'segment/result replay mismatch')

    def test_mapping_weights_source_and_permission_reject(self):
        v = deepcopy(self.value); v['rest']['patches'][0]['mapping']['locations'][0][1] += .01
        self.reject(v, 'corrupt detail mapping')
        v = deepcopy(self.value); v['rest']['patches'][0]['weights'][0] += .01
        self.reject(v, 'unauthorized detail weights')
        v = deepcopy(self.value); v['rest']['source']['geometry_sha256'] = '0'*64
        self.reject(v, 'stale detail source/graph')
        v = deepcopy(self.value)
        extra = next(i for i in range(len(self.f.source.vertices)) if i not in v['rest']['annotation']['allowed_vertices'])
        v['rest']['planning'][0]['allowed_vertices'] = sorted(v['rest']['planning'][0]['allowed_vertices']+[extra])
        self.reject(v, 'global permissions')

    def test_frame_comparison_and_profile_are_source_only_and_strict(self):
        row = self.rest['comparison'][0]
        self.assertEqual(row['selected'], 'original')
        self.assertEqual([o['strategy'] for o in row['options']], HP['frame_strategies'])
        self.assertTrue(all(o['source_only'] for o in row['options']))
        v = deepcopy(self.value); v['rest']['comparison'][0]['selected'] = 'quadratic-curvature'
        self.reject(v, 'invalid detail comparison selection')
        v = deepcopy(self.value); v['rest']['detail_profile']['transport'] = 'arbitrary-edit'
        self.reject(v, 'unsupported detail transport')

    def test_curvature_frame_known_paraboloid_preserves_normal(self):
        xy = np.array([[x, y] for x in np.linspace(-1, 1, 11) for y in np.linspace(-1, 1, 11)])
        z = .5*xy[:, 0]**2+2*xy[:, 1]**2
        source = SimpleNamespace(vertices=np.c_[xy, z])
        frame = np.array(detail.curvature_frame(source, np.arange(len(z)), np.eye(4)))
        np.testing.assert_allclose(frame[:3, 0], [0, 1, 0], atol=1e-14)
        np.testing.assert_array_equal(frame[:3, 2], [0, 0, 1])
        self.assertAlmostEqual(np.linalg.det(frame[:3, :3]), 1)

    def test_local_sampling_of_globally_fixed_vertex_is_finite_and_exact(self):
        points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
        source = SimpleNamespace(vertices=points, extents=np.array([1., 1., 0.]))
        target = points.copy(); target[1, 2] += .0001
        layout = dict(weights=np.array([0., .5, 1.]))
        children = [('local-chart', dict(weights=[1., 1., 1.]), np.arange(3))]
        proposal = SimpleNamespace(mesh=SimpleNamespace(vertices=target))
        with np.errstate(divide='raise', invalid='raise'):
            stored, fields = detail._fields(self.rest, source, layout, children, proposal)
        self.assertTrue(np.isfinite(fields[0][3]).all())
        np.testing.assert_array_equal(stored[0]['delta'][0], [0., 0., 0.])
        np.testing.assert_array_equal(fields[0][3][0], points[0])
        np.testing.assert_allclose(fields[0][3][1]-points[1], [0., 0., .0002], rtol=0, atol=1e-20)

    def test_cancellation_and_actual_oom_propagate_without_partial_authoring(self):
        f = self.f
        def cancel():
            raise InterruptedError('cancelled')
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(InterruptedError):
                detail.author(self.rest, f.source, f.bundle, f.binding, Path(tmp)/'cancel', check_cancel=cancel)
            with patch.object(detail.subdivision, 'build_basis', side_effect=MemoryError('actual allocation')):
                with self.assertRaises(MemoryError):
                    detail.author(self.rest, f.source, f.bundle, f.binding, Path(tmp)/'oom')
            self.assertFalse((Path(tmp)/'cancel/attempt.json').exists())
            self.assertFalse((Path(tmp)/'oom/attempt.json').exists())
