import unittest
import sys
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_evidence import (EvidenceBundle, backproject, project, compute_support,
    normal_depth_step, refinement_accepted, cache_identity, render_depth)
from genie3d_api.fusion_geometry import fuse_sdf, validate_surface, prepare_printable


class EvidenceTests(unittest.TestCase):
    def plane(self, ids=("a", "b"), depths=(2., 2.)):
        depth = np.stack([np.full((16, 16), d) for d in depths]).astype(np.float32)
        return EvidenceBundle(depth, np.repeat(np.array([[[20., 0, 8], [0, 20., 8], [0, 0, 1]]]), 2, 0),
            np.repeat(np.eye(4)[None], 2, 0), np.ones_like(depth), np.ones_like(depth, bool), list(ids))

    def test_projection_roundtrip(self):
        e = self.plane()
        rotation = trimesh.transformations.rotation_matrix(.4, [1, 2, 3])[:3, :3]
        e.extrinsics[:, :3, :3] = rotation
        e.intrinsics[:, 0, 1] = 2.5
        e.extrinsics[:, :3, 3] = [0.2, -0.1, 1.0]
        p = backproject(e.depth[0], e.intrinsics[0], e.extrinsics[0])
        uv, z = project(p.reshape(-1, 3), e.intrinsics[0], e.extrinsics[0])
        yy, xx = np.indices((16, 16))
        np.testing.assert_allclose(uv, np.column_stack([xx.ravel(), yy.ravel()]), atol=1e-5)
        np.testing.assert_allclose(z, 2)

    def test_normal_step_moves_towards_correct_depth(self):
        n = np.array([[0., 0., -1.], [0.6, 0, -0.8]])
        t = normal_depth_step(np.array([0.1, -0.1]), n, np.eye(3))
        np.testing.assert_allclose((n*t[:, None])[:, 2], [0.1, -0.1])

    def test_duplicates_do_not_add_support(self):
        self.assertFalse(compute_support(self.plane(("same", "same"))).support.any())
        self.assertTrue((compute_support(self.plane()).support == 1).all())

    def test_occlusion_is_not_conflict(self):
        e = compute_support(self.plane(depths=(2., 3.)))
        self.assertTrue((e.conflict[0] == 1).all())
        self.assertFalse(e.conflict[1].any())
        self.assertFalse(e.support.any())

    def test_prior_assistance_is_not_independent_evidence(self):
        e = self.plane()
        e.prior_assisted = [False, True]
        self.assertFalse(compute_support(e).support.any())

    def test_invalid_rotation_rejected(self):
        e = self.plane()
        e.extrinsics[0, 0, 0] = 2
        with self.assertRaises(ValueError):
            e.validate()

    def test_regression_gate_is_per_view(self):
        before = {"views": [{"source_id": "a", "silhouette_iou": .9, "depth_residual": .1}], "coverage": .5, "objective": .2}
        after = {"views": [{"source_id": "a", "silhouette_iou": .88, "depth_residual": .09}], "coverage": .8, "objective": .1}
        self.assertFalse(refinement_accepted(before, after))
        after["views"][0]["silhouette_iou"] = .91
        self.assertTrue(refinement_accepted(before, after))

    def test_cache_depends_on_settings_and_revision(self):
        a = cache_identity(["a", "b"], {"seed": 0}, {"model": "v1"})
        self.assertEqual(a, cache_identity(["b", "a"], {"seed": 0}, {"model": "v1"}))
        self.assertNotEqual(a, cache_identity(["a", "b"], {"seed": 1}, {"model": "v1"}))

    def test_zbuffer_and_sdf_preserve_separate_components(self):
        a = trimesh.creation.box([.4, .4, .4])
        b = a.copy()
        a.apply_translation([-.5, 0, 2])
        b.apply_translation([.5, 0, 2])
        mesh = trimesh.util.concatenate([a, b])
        e = self.plane(("same", "same"))
        e = compute_support(e)
        depth = render_depth(mesh, e.intrinsics[0], e.extrinsics[0], (16, 16))
        np.testing.assert_allclose(depth[depth > 0].min(), 1.8, atol=1e-5)
        result, provenance = fuse_sdf(mesh, e, 64)
        self.assertTrue(result.is_watertight)
        self.assertEqual(len(result.split()), 2)
        self.assertFalse(provenance.any())

    def test_print_validator_preserves_legitimate_holes_and_components(self):
        ring = trimesh.creation.annulus(r_min=.2, r_max=.5, height=.2)
        other = ring.copy()
        other.apply_translation([2, 0, 0])
        report = validate_surface(trimesh.util.concatenate([ring, other]), require_closed=True)
        self.assertEqual(report['components'], 2)
        self.assertTrue(report['closed_volume'])

    def test_regularized_refinement_does_not_create_spikes(self):
        from scripts.diagnostics.fusion_benchmark import synthetic_evidence
        from genie3d_api.fusion_geometry import refine_surface
        truth = trimesh.creation.icosphere(subdivisions=2)
        evidence = synthetic_evidence(truth, 4)
        # High-frequency disagreement previously allowed very long, flipped edges.
        noise = np.random.default_rng(4).normal(0, .015, evidence.depth.shape)
        evidence.depth = np.where(evidence.masks, evidence.depth+noise, 0).astype(np.float32)
        compute_support(evidence)
        prior = truth.copy()
        prior.vertices *= .98
        result, _, _ = refine_surface(prior, evidence)
        edges = prior.edges_unique
        lengths = lambda mesh: np.linalg.norm(mesh.vertices[edges[:, 0]]-mesh.vertices[edges[:, 1]], axis=1)
        ratios = lengths(result)/lengths(prior)
        self.assertTrue(np.all((ratios >= .25) & (ratios <= 2.25)))
        self.assertTrue(result.is_volume)

    def test_pairwise_keypoints_form_bounded_tracks(self):
        from genie3d_api.fusion_alternative import KeypointTable, robust_depth_scale
        table = KeypointTable(radius=1.5)
        self.assertEqual(table.add([10., 10.]), table.add([10.6, 10.2]))
        self.assertNotEqual(table.add([10., 10.]), table.add([12., 10.]))
        self.assertAlmostEqual(robust_depth_scale(np.arange(1, 31.), np.arange(1, 31.)*3), 3)
        with self.assertRaises(ValueError):
            robust_depth_scale(np.ones(3), np.ones(3))

    def test_print_copy_preserves_cavity_and_repairs_separate_inverted_solid(self):
        outer = trimesh.creation.box([2, 2, 2])
        inner = trimesh.creation.box([1, 1, 1])
        inner.invert()
        separate = trimesh.creation.box([.5, .5, .5])
        separate.apply_translation([3, 0, 0])
        separate.invert()
        original = trimesh.util.concatenate([outer, inner, separate])
        faces = original.faces.copy()
        printable, report = prepare_printable(original)
        np.testing.assert_array_equal(original.faces, faces)
        self.assertEqual(report['components'], 3)
        self.assertEqual(len(report['orientation_repaired_components']), 1)
        self.assertAlmostEqual(printable.volume, 8-1+.125)


if __name__ == "__main__":
    unittest.main()
