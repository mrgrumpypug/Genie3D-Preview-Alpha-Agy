"""Promotion and immutable cached export behavior, without inference."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import trimesh
from PIL import Image
from genie3d_api.fusion_decision import decide_assembly
from genie3d_api.fusion_cached import refuse_saved
from genie3d_api.fusion_evidence import EvidenceBundle, render_depth
from genie3d_api.error_formatter import ReconstructionResourceError


class FusionDecisionTests(unittest.TestCase):
    def test_validated_automatic_reconstruction_needs_no_manual_selection_or_review(self):
        report=dict(revision='automatic-original-regions-v1',accepted=True,per_view_gate_passed=True,
            contributors=2,visual_review='pending',source_preservation_checked=True,seam_checks_passed=True,
            automatic_validation=dict(version=1,passed=True,original_triangles=True,
                                      seam_topology=True,independent_photos=True))
        decided=decide_assembly(report,'fallback-identity')
        self.assertEqual(decided['decision'],'accepted')
        self.assertEqual(decided['promotion_validation'],'automatic')
        self.assertEqual(decided['visual_review'],'pending')
        for key in ('passed','original_triangles','seam_topology','independent_photos'):
            broken={**report,'automatic_validation':{**report['automatic_validation'],key:False}}
            self.assertEqual(decide_assembly(broken,'fallback-identity')['decision'],'rejected')
        for key in ('source_preservation_checked','seam_checks_passed','per_view_gate_passed'):
            self.assertEqual(decide_assembly({**report,key:False},'fallback-identity')['decision'],'rejected')
        self.assertEqual(decide_assembly({**report,'revision':'historical'},'fallback-identity')['decision'],'rejected')

    def test_only_complete_evidence_can_promote(self):
        complete = dict(accepted=True, per_view_gate_passed=True, contributors=2, visual_review='passed')
        self.assertEqual(decide_assembly(complete, 'source')['decision'], 'accepted')
        for key in complete:
            report = dict(complete)
            del report[key]
            with self.subTest(missing=key):
                decided = decide_assembly(report, 'source')
                self.assertEqual(decided['decision'], 'rejected')
                self.assertTrue(decided['rejection_reasons'])
        self.assertEqual(complete, dict(accepted=True, per_view_gate_passed=True, contributors=2, visual_review='passed'))

    def fixture(self, root):
        source = root/'source.reconstruction'
        source.mkdir()
        mesh = trimesh.creation.box([1, .7, .9])
        mesh.export(source/'prior-0.glb')
        e = np.eye(4)
        e[2,3] = 3
        k = np.array([[24.,0,8], [0,24.,8], [0,0,1]])
        d = render_depth(mesh,k,e,(16,16))
        EvidenceBundle(np.stack([d,d]),np.stack([k,k]),np.stack([e,e]),np.ones((2,16,16)),
                       np.stack([d>0,d>0]),['a','b']).save(source/'evidence.npz')
        for name in ('source-0.png','source-1.png','mask-0.png','mask-1.png'):
            Image.new('RGBA',(16,16),'white').save(source/name)
        state=dict(reconstruction_id='source',settings={'generate_texture':False,'octree_res':128},
            sources=[dict(id=i,image=f'source-{n}.png',mask=f'mask-{n}.png') for n,i in enumerate(('a','b'))],
            priors=[dict(path='prior-0.glb',source_id='a',transform=np.eye(4).tolist(),seed=4,model_revision='fixture')])
        (source/'state.json').write_text(json.dumps(state))
        return source

    def assert_preserved(self, source, output):
        state=json.loads(output.with_suffix('.reconstruction').joinpath('state.json').read_text())
        original=trimesh.load(source/'prior-0.glb',force='mesh',process=False)
        original.apply_transform(np.asarray(state['canonical_transform']))
        saved=trimesh.load(output,force='mesh',process=False)
        np.testing.assert_array_equal(saved.faces,original.faces)
        np.testing.assert_allclose(saved.vertices,original.vertices,atol=1e-7)
        self.assertEqual(state['result']['mode'],'prior-only')
        return state

    def test_use_candidate_skips_fusion_and_keeps_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=self.fixture(root)
            output=root/'selected.glb'
            original_bytes=(source/'state.json').read_bytes()
            with patch('genie3d_api.fusion_cached.fuse_candidates',side_effect=AssertionError('must not fuse')), \
                 patch('genie3d_api.fusion_photo_detail.photo_detail_evidence',side_effect=AssertionError('must not match')):
                refuse_saved(source/'state.json',output,'a',action='use_candidate')
            state=self.assert_preserved(source,output)
            self.assertEqual(state['regional_fusion']['decision'],'candidate_only')
            self.assertEqual((source/'state.json').read_bytes(),original_bytes)
            with self.assertRaises(ValueError):
                refuse_saved(source/'state.json',output,'a',action='use_candidate')

    def test_rejected_proposal_saved_separately_reference_owns_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=self.fixture(root)
            output=root/'rejected.glb'
            bad=trimesh.creation.box([3,3,3])
            with patch('genie3d_api.fusion_cached.fuse_candidates',return_value=(bad,dict(accepted=False))), \
                 patch('genie3d_api.fusion_photo_detail.photo_detail_evidence',return_value=(None,None,{})):
                refuse_saved(source/'state.json',output,'a')
            state=self.assert_preserved(source,output)
            self.assertEqual(state['regional_fusion']['decision'],'rejected')
            proposal=trimesh.load(output.with_suffix('.reconstruction')/'regional-proposal.glb',force='mesh')
            np.testing.assert_allclose(proposal.extents,[3,3,3])

    def test_resource_failure_does_not_create_completed_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=self.fixture(root)
            output=root/'failed.glb'
            with patch('genie3d_api.fusion_cached.fuse_candidates',side_effect=ReconstructionResourceError('pressure')), \
                 patch('genie3d_api.fusion_photo_detail.photo_detail_evidence',return_value=(None,None,{})):
                with self.assertRaises(ReconstructionResourceError):
                    refuse_saved(source/'state.json',output,'a')
            self.assertFalse(output.exists())
            state=json.loads((output.with_suffix('.reconstruction')/'state.json').read_text())
            self.assertEqual(state['status'],'failed')

    def test_normal_pipeline_exports_reference_after_rejected_proposal(self):
        from genie3d_api.fusion_engine import run_engine
        from genie3d_api.fusion_evidence import file_identity
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=self.fixture(root)
            photos=[str(source/f'source-{i}.png') for i in range(2)]
            for path,color in zip(photos,('red','blue')): Image.new('RGBA',(16,16),color).save(path)
            shape=root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
            shape.mkdir(parents=True); (shape/'model.safetensors').write_bytes(b'fixture')
            evidence=EvidenceBundle.load(source/'evidence.npz')
            evidence.source_ids=[file_identity(p) for p in photos]
            def stage(target,*,args,**kwargs):
                if 'generate_hunyuan' in target: trimesh.creation.box([1,.7,.9]).export(args[1])
                return {}
            def align(mesh,evidence):
                return mesh,np.eye(4),{'orientation_ambiguous':False}
            output=root/'normal.glb'
            with patch('genie3d_api.gen_runner.WEIGHTS_PATH',str(root)), \
                 patch('genie3d_api.fusion_engine._revision',return_value='fixture'), \
                 patch('genie3d_api.isolated_worker.run_isolated',side_effect=stage), \
                 patch('genie3d_api.fusion_engine.EvidenceBundle.load',return_value=evidence), \
                 patch('genie3d_api.fusion_engine.complementary_views',return_value=[0,1]), \
                 patch('genie3d_api.fusion_engine.align_prior',side_effect=align), \
                 patch('genie3d_api.fusion_photo_detail.photo_detail_evidence',return_value=(None,None,{})), \
                 patch('genie3d_api.fusion_engine.fuse_candidates',return_value=(trimesh.creation.box([3,3,3]),{'accepted':False})):
                    run_engine(photos,output,mask_paths=photos,experimental_assembly=True)
            state=json.loads((output.with_suffix('.reconstruction')/'state.json').read_text())
            self.assertEqual(state['regional_fusion']['decision'],'rejected')
            self.assertEqual(state['result']['mode'],'prior-only')
            result=trimesh.load(output,force='mesh',process=False)
            np.testing.assert_allclose(sorted(result.extents),[.7,.9,1.],atol=1e-6)
            self.assertTrue((output.with_suffix('.reconstruction')/'regional-proposal.glb').is_file())


if __name__=='__main__':
    unittest.main()
