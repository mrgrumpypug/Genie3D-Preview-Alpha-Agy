"""Prior stabilization, geometric feasibility, exact native replay and protection."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from scipy.sparse import diags, eye
import trimesh
from genie3d_api.surfaces import prior_regularized_v3 as author, regularized_atlas_v3 as atlas, representation_v3 as base
from tests import test_surface_atlas as fixtures


PROFILE=json.loads(Path('docs/agent/SURFACE_V3_STAGE5G_PROFILE.json').read_text(encoding='utf-8'))
RP=json.loads(Path('docs/agent/SURFACE_V3_STAGE5_PROFILE.json').read_text(encoding='utf-8'))
AP=json.loads(Path('docs/agent/SURFACE_V3_STAGE5E_PROFILE.json').read_text(encoding='utf-8'))


class PriorTests(unittest.TestCase):
    def test_weak_observed_control_matches_prior_ridge_closed_form(self):
        points=np.array(base.cage(8)['points']);weights=np.ones(len(points));weights[0]=1e-8;weights[1]=0
        design=diags(weights,format='csr');source=design@points;target=source.copy();target[0,2]=.001
        rp=deepcopy(RP);rp['ridge']=.001
        before_indices,before_data=design.indices.copy(),design.data.copy()
        controls,receipt,_=author.solve(design,points,source,target,rp,PROFILE)
        expected=1e-8*.001/(1e-16+.001**2)
        self.assertAlmostEqual(controls[0,2],expected,places=14)
        np.testing.assert_allclose(controls[1],points[1],atol=1e-14,rtol=0)
        self.assertLess(np.max(abs(controls)),2);self.assertLess(receipt['maximum_control_prior_fraction'],1)
        np.testing.assert_array_equal(design.indices,before_indices);np.testing.assert_array_equal(design.data,before_data)

    def test_control_envelope_and_unregistered_ridge_reject(self):
        points=np.array(base.cage(8)['points']);rp=deepcopy(RP);rp['ridge']=.001
        with self.assertRaisesRegex(ValueError,'control envelope'):
            author.solve(eye(len(points),format='csr'),points,points,points+100,rp,PROFILE)
        rp['ridge']=.002
        with self.assertRaisesRegex(ValueError,'undeclared'):
            author.solve(eye(len(points)),points,points,points,rp,PROFILE)

    def test_actual_oom_and_cancellation_propagate(self):
        points=np.array(base.cage(8)['points']);rp=deepcopy(RP);rp['ridge']=.001
        def cancel():raise InterruptedError('cancelled')
        with self.assertRaises(InterruptedError):author.solve(eye(len(points)),points,points,points,rp,PROFILE,check_cancel=cancel)
        with patch.object(author,'lsmr',side_effect=MemoryError('actual allocator')):
            with self.assertRaises(MemoryError):author.solve(eye(len(points)),points,points,points,rp,PROFILE)


class SegmentTests(unittest.TestCase):
    def setUp(self):
        self.source=trimesh.Trimesh([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],[[0,1,2],[0,2,3]],process=False)
        self.layout={'weights':np.ones(4)};self.ids=np.arange(4)
        self.fields=[('a',np.array([0,1]),np.ones(2),self.source.vertices[[0,1]]+[0,0,.003]),('b',np.array([2,3]),np.ones(2),self.source.vertices[[2,3]]-[0,0,.003])]

    def test_canonical_and_float32_segment_obeys_seam_and_order(self):
        raw,result,report=atlas.blend(self.source,self.layout,self.ids,self.fields,AP,PROFILE)
        _,reordered,again=atlas.blend(self.source,self.layout,self.ids,self.fields[::-1],AP,PROFILE)
        self.assertTrue(report['passed']);self.assertGreater(report['raw_maximum_seam_edge_delta'],.005)
        self.assertLessEqual(report['segment_fraction'],1/6)
        self.assertLess(1/6-report['segment_fraction'],1e-6)
        self.assertLessEqual(report['maximum_seam_edge_delta'],.001)
        self.assertLessEqual(report['maximum_seam_edge_delta_float32'],.001)
        self.assertGreater(float(np.float32(.0005))*2,.001)
        np.testing.assert_array_equal(result.vertices,reordered.vertices);self.assertEqual(report,again)
        self.assertGreater((report['segment_fraction']+1e-6)*.006,.001)

    def test_coverage_overlap_and_source_pin_are_not_hidden_by_damping(self):
        fields=[('a',self.ids,np.ones(4),self.source.vertices+[0,0,.003]),('b',self.ids,np.ones(4),self.source.vertices-[0,0,.003])]
        _,_,report=atlas.blend(self.source,self.layout,self.ids,fields,AP,PROFILE)
        self.assertFalse(report['passed']);self.assertGreater(report['maximum_overlap_disagreement'],.005)
        _,_,empty=atlas.blend(self.source,self.layout,self.ids,[],AP,PROFILE);self.assertFalse(empty['passed'])
        self.layout['weights'][0]=0
        _,result,report=atlas.blend(self.source,self.layout,np.array([1,2,3]),self.fields,AP,PROFILE)
        np.testing.assert_array_equal(result.vertices[0],self.source.vertices[0]);self.assertTrue(report['passed'])

    def test_segment_cancellation_and_allocator_failure_propagate(self):
        def cancel():raise InterruptedError('cancelled')
        with self.assertRaises(InterruptedError):atlas.blend(self.source,self.layout,self.ids,self.fields,AP,PROFILE,check_cancel=cancel)
        with patch.object(atlas.atlas.np,'zeros_like',side_effect=MemoryError('actual allocator')):
            with self.assertRaises(MemoryError):atlas.blend(self.source,self.layout,self.ids,self.fields,AP,PROFILE)


class NativePriorAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.AtlasTests.setUpClass();cls.f=fixtures.AtlasTests
        if not cls.f.native:return
        f=cls.f
        with tempfile.TemporaryDirectory() as tmp:
            cls.rp,cls.evidence=atlas.select(f.source,f.bundle,f.binding,f.ann,f.pp,f.planning,f.rp,PROFILE,Path(tmp)/'select',cells_candidates=[8])
            cls.value,cls.result,cls.report=atlas.fit(f.source,f.bundle,f.binding,f.ann,f.pp,f.target,f.planning,cls.rp,f.projection,f.profile,Path(tmp)/'fit',authoring_profile=PROFILE,planning_evidence=cls.evidence)

    def native(self):
        if not self.f.native:self.skipTest('native evaluator absent')

    def test_native_save_load_replay_with_zero_available_ram(self):
        self.native();f=self.f
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);atlas.save(root/'atlas.json',self.value,f.source,f.bundle,f.binding);loaded=atlas.load(root/'atlas.json',f.source,f.bundle,f.binding)
            with patch('psutil.virtual_memory',return_value=SimpleNamespace(available=0)):
                restored,report=atlas.restore(loaded,f.source,f.bundle,f.binding,root/'native')
        np.testing.assert_array_equal(restored.vertices,self.result.vertices);self.assertEqual(report,self.report)
        np.testing.assert_array_equal(restored.vertices[f.layout['weights']==0],f.source.vertices[f.layout['weights']==0])

    def test_prior_hash_and_segment_fraction_are_recomputed(self):
        self.native();f=self.f;value=deepcopy(self.value);value['authoring'][0]['receipt']['prior_sha256']='0'*64
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'source prior replay'):atlas.restore(value,f.source,f.bundle,f.binding,Path(tmp)/'native')
        value=deepcopy(self.value);value['segment_fraction']=.5
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'segment replay/result mismatch'):
                atlas.restore(value,f.source,f.bundle,f.binding,Path(tmp)/'native')

    def test_source_selection_uses_first_feasible_registered_option(self):
        self.native();f=self.f
        def options(*args,**kwargs):return [dict(ridge=.001,passed=False),dict(ridge=.01,passed=True)]
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(author,'source_options',side_effect=options):
                rp,evidence=atlas.select(f.source,f.bundle,f.binding,f.ann,f.pp,f.planning,f.rp,PROFILE,Path(tmp)/'select',cells_candidates=[8])
        self.assertEqual(rp['ridge'],.01);self.assertEqual(evidence['selected_index'],1);self.assertTrue(evidence['all_source_checks_pass'])

    def test_stale_selection_permissions_and_missing_receipts_reject(self):
        self.native();f=self.f
        changes=[lambda v:v['planning_evidence'].update(planning_sha256='0'*64),lambda v:v['authoring'].pop(),lambda v:v.update(version=2),lambda v:v['atlas']['planning'][0]['allowed_vertices'].append(int(f.ann['protected_vertices'][-1])),lambda v:v['planning_evidence']['history'].append(deepcopy(v['planning_evidence']['history'][0]))]
        for mutate in changes:
            value=deepcopy(self.value);mutate(value)
            with self.assertRaises(ValueError):atlas.validate(value,f.source,f.bundle,f.binding)


if __name__=='__main__':unittest.main()
