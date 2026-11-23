"""Distinct source-derived authoring, exact observations and native replay."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.sparse import csr_matrix, diags, eye, vstack
from scipy.sparse.linalg import lsmr

from genie3d_api.surfaces import authored_subdivision_v3 as author, refined_atlas_v3 as refined
from genie3d_api.surfaces import atlas_v3 as atlas, representation_v3 as base, subdivision
from tests import test_surface_atlas as fixtures


class AuthoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads(Path('docs/agent/SURFACE_V3_STAGE5F_PROFILE.json').read_text(encoding='utf-8'))
        cls.rp = json.loads(Path('docs/agent/SURFACE_V3_STAGE5_PROFILE.json').read_text(encoding='utf-8'))

    def test_only_exact_zero_columns_change_and_initial_observations_are_bit_exact(self):
        points = np.array(base.cage(8)['points']); null = [0, 71, 78, 79, 80]
        ids = np.setdiff1d(np.arange(len(points)), null)
        design = csr_matrix((np.ones(len(ids)), (np.arange(len(ids)), ids)), shape=(len(ids), len(points)))
        source = np.c_[points[ids, 0]*2+3, points[ids, 1]*3-4, points[ids, 0]*.2+points[ids, 1]*.4]
        target = source+np.array([0, 0, 1e-5])
        continued, receipt, _ = author.solve(design, points, source, target, self.rp)
        origin = target.mean(axis=0); system = vstack([design, eye(len(points))*self.rp['ridge']], format='csr')
        scale = 1/np.sqrt(np.asarray(system.multiply(system).sum(axis=0)).ravel()); system = system@diags(scale)
        rhs = np.vstack([target-origin, np.zeros((len(points), 3))])
        original = np.column_stack([lsmr(system, rhs[:, a], atol=1e-12, btol=1e-12, maxiter=600)[0]*scale for a in range(3)])+origin
        np.testing.assert_array_equal(continued[ids], original[ids])
        np.testing.assert_array_equal(design@continued, design@original)
        self.assertEqual(receipt['zero_columns'], null)
        self.assertTrue(receipt['initial_observations_exact'])
        doc = base.cage(8); doc['points'] = continued.tolist(); subdivision.validate(doc)
        doc['points'] = original.tolist()
        with self.assertRaisesRegex(ValueError, 'Degenerate control face'): subdivision.validate(doc)

    def test_no_null_column_fit_is_unchanged(self):
        points = np.array(base.cage(8)['points']); design = eye(len(points), format='csr')
        fitted, receipt, _ = author.solve(design, points, points, points, self.rp)
        self.assertEqual(receipt['zero_columns'], []); np.testing.assert_allclose(fitted, points, atol=1e-14, rtol=0)

    def test_native_duplicate_stencil_order_is_not_canonicalized_by_prior(self):
        points = np.array(base.cage(8)['points']); n = len(points)
        indices = np.column_stack([np.arange(n), (np.arange(n)+1)%n, np.arange(n)]).ravel()
        design = csr_matrix((np.tile([.2, .3, .5], n), indices, np.arange(n+1)*3), shape=(n, n))
        before_indices, before_data = design.indices.copy(), design.data.copy()
        observed = design@points
        author.source_prior(design, points, observed)
        np.testing.assert_array_equal(design.indices, before_indices); np.testing.assert_array_equal(design.data, before_data)
        np.testing.assert_array_equal(design@points, observed)

    def test_rank_deficiency_cancellation_and_actual_oom_propagate(self):
        points = np.array(base.cage(8)['points'])
        with self.assertRaisesRegex(ValueError, 'rank deficient'):
            author.source_prior(csr_matrix((3, len(points))), points, np.zeros((3, 3)))
        def cancel(): raise InterruptedError('cancelled')
        with self.assertRaises(InterruptedError): author.solve(eye(len(points)), points, points, points, self.rp, check_cancel=cancel)
        with patch.object(author, 'lsmr', side_effect=MemoryError('actual allocation')):
            with self.assertRaises(MemoryError): author.solve(eye(len(points)), points, points, points, self.rp)


class RefinedAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.AtlasTests.setUpClass(); cls.f = fixtures.AtlasTests
        cls.profile = json.loads(Path('docs/agent/SURFACE_V3_STAGE5F_PROFILE.json').read_text(encoding='utf-8'))
        if not cls.f.native: return
        f = cls.f
        with tempfile.TemporaryDirectory() as tmp:
            cls.planning, cls.evidence = refined.plan(f.source, f.bundle, f.binding, f.ann, f.pp, np.eye(4), f.rp, cls.profile, Path(tmp)/'plan', adaptive=False)
            try:
                cls.value, cls.result, cls.report = refined.fit(f.source, f.bundle, f.binding, f.ann, f.pp, f.target, cls.planning, f.rp, f.projection, f.profile, Path(tmp)/'fit', authoring_profile=cls.profile, planning_evidence=cls.evidence)
            except ValueError:
                attempt = json.loads((Path(tmp)/'fit/attempt.json').read_text(encoding='utf-8'))
                print(dict(unit_report=attempt['report'], abstentions=attempt['representation']['atlas']['abstentions']), flush=True)
                raise

    def native(self):
        if not self.f.native: self.skipTest('native evaluator absent')

    def test_native_roundtrip_with_zero_available_ram_preserves_global_pin(self):
        self.native(); f = self.f
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); refined.save(root/'atlas.json', self.value, f.source, f.bundle, f.binding)
            value = refined.load(root/'atlas.json', f.source, f.bundle, f.binding)
            with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
                result, report = refined.restore(value, f.source, f.bundle, f.binding, root/'replay')
        np.testing.assert_array_equal(result.vertices, self.result.vertices)
        np.testing.assert_array_equal(result.vertices[f.layout['weights'] == 0], f.source.vertices[f.layout['weights'] == 0])
        np.testing.assert_array_equal(result.faces, f.source.faces); self.assertEqual(report, self.report)

    def test_stale_missing_or_duplicate_authoring_and_source_plans_reject(self):
        self.native(); f = self.f
        mutations = [lambda v: v['authoring'].pop(), lambda v: v['authoring'].append(v['authoring'][0]),
                     lambda v: v['authoring'][0]['receipt'].update(mapping_sha256='0'*64),
                     lambda v: v['planning_evidence'].update(planning_sha256='0'*64), lambda v: v.update(version=2)]
        for mutate in mutations:
            value = deepcopy(self.value); mutate(value)
            with self.assertRaises(ValueError): refined.validate(value, f.source, f.bundle, f.binding)

    def test_corrupt_source_prior_and_initial_samples_reject_on_native_replay(self):
        self.native(); f = self.f
        value = deepcopy(self.value); value['authoring'][0]['receipt']['initial_samples_sha256'] = '0'*64
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'initial continuation samples'):
                refined.restore(value, f.source, f.bundle, f.binding, Path(tmp)/'replay')
        value = deepcopy(self.value); value['authoring'][0]['receipt']['affine']['singular_values'][0] += .01
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'source-derived continuation replay'):
                refined.restore(value, f.source, f.bundle, f.binding, Path(tmp)/'replay')

    def test_empty_coverage_and_global_permission_escape_still_reject(self):
        self.native(); f = self.f; value = deepcopy(self.value); inner = value['atlas']
        inner['patches'] = []; inner['abstentions'] = [dict(id=s['id'], reason='missing support') for s in inner['planning']]; value['authoring'] = []
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'coverage/overlap'):
                refined.restore(value, f.source, f.bundle, f.binding, Path(tmp)/'replay')
        value = deepcopy(self.value); value['atlas']['planning'][0]['allowed_vertices'] = sorted(value['atlas']['planning'][0]['allowed_vertices']+[int(f.ann['protected_vertices'][0])])
        with self.assertRaisesRegex(ValueError, 'global permissions'): refined.validate(value, f.source, f.bundle, f.binding)

    def test_adaptive_split_covers_parent_and_never_reads_target(self):
        self.native(); f = self.f; profile = deepcopy(self.profile); profile['maximum_charts'] = 10
        # Controlled source-only diagnostic forces exactly one well-supported split.
        calls = []
        def pressure(*args, **kwargs):
            name = Path(args[7]).name; calls.append(name)
            return dict(pressure=2 if name == 'chart-1-1' else .5, source_only=True, accepted=False)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(author, 'source_fit_report', side_effect=pressure):
                planning, evidence = refined.plan(f.source, f.bundle, f.binding, f.ann, f.pp, np.eye(4), f.rp, profile, Path(tmp)/'plan', adaptive=True)
        self.assertEqual(len(planning), 10); self.assertEqual(len(calls), 11)
        parent = next(p for p in self.planning if p['id'] == 'chart-1-1'); children = [p for p in planning if p['id'].startswith('chart-1-1-')]
        self.assertEqual(len(children), 2)
        self.assertEqual(set(parent['allowed_vertices']), set().union(*(set(c['allowed_vertices']) for c in children)))
        self.assertEqual(evidence['inadequate_leaves'], [])


if __name__ == '__main__': unittest.main()
