"""Exact interval witnesses and conservative contact/forgery controls."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces import path_clearance_v3 as path

PROFILE = json.loads(Path('docs/agent/SURFACE_V3_STAGE5J_PROFILE.json').read_text(encoding='utf-8'))
A = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])


def mesh(a, b):
    return trimesh.Trimesh(np.r_[a, b], [[0, 1, 2], [3, 4, 5]], process=False)


def split_case():
    a = np.array([[0., 0., 0.], [1., 0., 0.], [0., .1, 0.]])
    b = np.array([[2., 0., 0.], [2.1, 0., 0.], [2., .05, 0.]])
    ta = a.copy(); ta[1, 0] = 3.
    return a, b, ta, b+[0, 0, 1.]


class PathTests(unittest.TestCase):
    def pair(self, a, b, ta, tb):
        return path.pair(a, b, ta, tb, 3., PROFILE)

    def test_common_motion_resolves_legacy_swept_hull_false_positive(self):
        b = A+[0, 0, .001]; source = mesh(A, b); candidate = mesh(A+[0,0,1], b+[0,0,1])
        receipt = path.certify(source, candidate, PROFILE)
        self.assertFalse(receipt['legacy']['passed']); self.assertEqual(receipt['legacy']['inconclusive_pairs'], 1)
        self.assertTrue(receipt['passed']); proof = path.verify(receipt, source, candidate, PROFILE)
        self.assertTrue(proof['passed']); self.assertEqual(proof['witnesses'], 1)

    def test_static_safe_and_large_common_motion_scale_origin(self):
        for scale, offset in [(1., np.zeros(3)), (1e-4, np.array([100., -30., 10.])), (100., np.array([-300., 80., 2.]))]:
            a = A*scale+offset; b = a+[0, 0, .01*scale]; motion = np.array([30., -20., 80.])*scale
            value = path.pair(a,b,a+motion,b+motion,3*scale,PROFILE)
            self.assertTrue(value['passed']); path.verify_pair(a,b,a+motion,b+motion,3*scale,PROFILE,value['witnesses'])

    def test_true_intermediate_vertex_face_contact_with_clear_endpoints_rejects(self):
        b = A*.2+[.1,.1,1.]
        result = self.pair(A,b,A,b-[0,0,2.])
        self.assertFalse(result['passed']); self.assertEqual(result['unresolved']['reason'], 'unproven-interval')

    def test_true_intermediate_edge_crossing_rejects(self):
        b = np.array([[-2., .2, -.2], [-2., .2, .2], [-2., .8, 0.]])
        self.assertFalse(self.pair(A,b,A,b+[4.,0,0])['passed'])

    def test_coplanar_crossing_with_clear_endpoints_rejects(self):
        b = A*.2+[2., .1, 0.]
        self.assertFalse(self.pair(A,b,A,b-[4.,0,0])['passed'])

    def test_single_instant_tangent_contact_rejects(self):
        b = np.array([[-1.,1.,0.],[-1.3,.8,0.],[-1.2,.7,0.]])
        self.assertFalse(self.pair(A,b,A,b+[2.,-2.,0.])['passed'])

    def test_margin_and_touching_endpoints_are_not_certified(self):
        for gap in [0., 1e-11, 1e-10]:
            self.assertFalse(self.pair(A,A+[0,0,gap],A,A+[0,0,gap])['passed'])
        self.assertTrue(self.pair(A,A+[0,0,1e-8],A,A+[0,0,1e-8])['passed'])

    def test_temporal_partition_can_certify_deforming_safe_motion(self):
        a,b,ta,tb = split_case(); value = self.pair(a,b,ta,tb)
        self.assertTrue(value['passed']); self.assertGreater(len(value['witnesses']), 1)
        self.assertGreater(path.verify_pair(a,b,ta,tb,3.,PROFILE,value['witnesses']), 0)

    def test_interval_holes_overlaps_and_axis_forgery_reject(self):
        a,b,ta,tb = split_case(); value = self.pair(a,b,ta,tb); witnesses = value['witnesses']
        for corrupt in [witnesses[:-1], witnesses+[witnesses[0]], [dict(w,axis=[0.,1.,0.]) for w in witnesses]]:
            with self.assertRaises(ValueError):path.verify_pair(a,b,ta,tb,3.,PROFILE,corrupt)
        for field,number in [('depth',17),('index',-1)]:
            corrupt=deepcopy(witnesses);corrupt[0][field]=number
            with self.assertRaises(ValueError):path.verify_pair(a,b,ta,tb,3.,PROFILE,corrupt)

    def test_budget_exhaustion_is_unproven_never_accepted(self):
        a,b,ta,tb=split_case();limited=dict(PROFILE,maximum_nodes_per_pair=1)
        value=path.pair(a,b,ta,tb,3.,limited)
        self.assertFalse(value['passed']);self.assertEqual(value['unresolved']['reason'],'node-format-limit')

    def test_typed_frontier_pair_coverage_geometry_profile_and_gap_reject(self):
        source=mesh(A,A+[0,0,.001]);candidate=mesh(A+[0,0,1.],A+[0,0,1.001])
        original=path.certify(source,candidate,PROFILE)
        for name in ['source','profile','frontier','pairs','gap','axis']:
            value=deepcopy(original)
            if name=='source':value['source_sha256']='0'*64
            elif name=='profile':value['profile']['maximum_depth']=15
            elif name=='frontier':value['legacy']['inconclusive_face_pairs']=[]
            elif name=='pairs':value['pairs']=[]
            elif name=='gap':value['pairs'][0]['minimum_gap_l1']+=.1
            else:value['pairs'][0]['witnesses'][0]['axis']=[1.,0.,0.]
            value['witness_sha256']=path.digest(value['pairs'])
            with self.assertRaises(ValueError):path.verify(value,source,candidate,PROFILE)

    def test_two_precisions_use_actual_rounded_coordinates(self):
        source=mesh(A,A+[0,0,.001000000013]);candidate=mesh(A+[0,0,1.],A+[0,0,1.001000000013])
        with self.assertRaisesRegex(ValueError,'actual rounded'):
            path.certify(source,candidate,PROFILE,precision='float32')
        value=path.both(source,candidate,PROFILE)
        self.assertTrue(value['passed']);self.assertEqual(set(value['proofs']),{'canonical','float32'})
        self.assertNotEqual(value['receipts']['canonical']['source_sha256'],value['receipts']['float32']['source_sha256'])

    def test_nonfinite_topology_and_profile_reject(self):
        source=mesh(A,A+[0,0,.001]);candidate=source.copy();candidate.vertices[0,0]=float('nan')
        with self.assertRaisesRegex(ValueError,'nonfinite'):path.certify(source,candidate,PROFILE)
        candidate=source.copy();candidate.faces=candidate.faces[::-1]
        with self.assertRaisesRegex(ValueError,'topology'):path.certify(source,candidate,PROFILE)
        with self.assertRaisesRegex(ValueError,'undeclared'):path.certify(source,source,dict(PROFILE,minimum_separation_extent_fraction=0.))

    def test_zero_reported_ram_cancellation_and_actual_oom(self):
        source=mesh(A,A+[0,0,.001]);candidate=mesh(A+[0,0,1.],A+[0,0,1.001])
        with patch('psutil.virtual_memory',return_value=SimpleNamespace(available=0)):
            self.assertTrue(path.both(source,candidate,PROFILE)['passed'])
        def cancel():raise InterruptedError('cancelled')
        with self.assertRaises(InterruptedError):path.certify(source,candidate,PROFILE,check_cancel=cancel)
        with patch.object(path,'_axes',side_effect=MemoryError('actual allocation')):
            with self.assertRaises(MemoryError):path.certify(source,candidate,PROFILE)


if __name__ == '__main__':unittest.main()
