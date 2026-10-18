"""Tests for Evidence-Based Multi-View Poisson Fusion."""
from pathlib import Path
import sys
import unittest
import tempfile
import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_evidence import EvidenceBundle, render_depth
from genie3d_api.error_formatter import ReconstructionQualityError
from unittest.mock import patch, MagicMock
from genie3d_api.fusion_seamless import (
    fuse_candidates_seamless,
    extract_evidence_detail_points,
    SEAMLESS_REVISION,
    _unobserved_completion,
)


class EvidencePoissonFusionTests(unittest.TestCase):
    def setUp(self):
        # Create a sphere mesh centered at (0, 0, 0) with radius 1.0
        self.sphere = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
        # Cam 0 at (0, 0, -2.5) looking +Z towards the front of sphere (Z < 0)
        R0 = np.eye(3, dtype=np.float32)
        t0 = np.array([0, 0, 2.5], dtype=np.float32)
        e0 = np.hstack([R0, t0[:, None]])

        # Cam 1 at (0, 0, 2.5) looking -Z towards the back of sphere (Z > 0)
        R1 = np.array([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], dtype=np.float32)
        t1 = np.array([0, 0, 2.5], dtype=np.float32)
        e1 = np.hstack([R1, t1[:, None]])

        k = np.array([[200, 0, 64], [0, 200, 64], [0, 0, 1]], dtype=np.float32)
        depth = np.stack([render_depth(self.sphere, k, e, (128, 128)) for e in (e0, e1)])
        conf = np.ones((2, 128, 128), dtype=np.float32)
        masks = depth > 0
        self.evidence = EvidenceBundle(
            depth=depth, intrinsics=np.stack([k, k]), extrinsics=np.stack([e0, e1]),
            confidence=conf, masks=masks, source_ids=["front", "back"]
        )

    def test_extract_evidence_detail_points(self):
        # Camera 0 is at (0, 0, -2.5) looking towards +Z.
        # Points on the sphere with Z < 0 face camera 0 (normals point towards -Z).
        pts, norms, weights = extract_evidence_detail_points(
            self.sphere, 0, self.evidence, sample_count=5000, cos_threshold=0.25
        )
        self.assertGreater(len(pts), 0)
        # All extracted points must be facing camera 0 (negative Z)
        self.assertTrue(np.all(pts[:, 2] < 0.1))
        # Normals must point towards camera 0 (negative Z component)
        self.assertTrue(np.all(norms[:, 2] < -0.1))

    def test_multi_candidate_poisson_fusion_watertight(self):
        cand1 = self.sphere.copy()
        cand2 = self.sphere.copy()
        cand2.vertices *= 1.02

        with tempfile.TemporaryDirectory() as temp_dir:
            fused, report = fuse_candidates_seamless(
                [cand1, cand2], [0, 1], self.evidence, temp_dir, resolution=64
            )
            self.assertEqual(report["revision"], SEAMLESS_REVISION)
            self.assertEqual(report["candidate_count"], 2)
            self.assertTrue(report["accepted"])
            self.assertEqual(report["components"], 1)
            self.assertTrue(report["is_watertight"])
            self.assertTrue(fused.is_watertight)
            self.assertTrue(Path(temp_dir, "assembled-cells.glb").is_file())

    def test_depth_conflict_cannot_be_rescued_by_completion(self):
        self.evidence.depth[:] = 4.0
        self.evidence.masks[:] = True
        pts, _, _ = extract_evidence_detail_points(self.sphere, 0, self.evidence, sample_count=2000)
        self.assertEqual(len(pts), 0)
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ReconstructionQualityError):
                fuse_candidates_seamless([self.sphere], [0], self.evidence, temp_dir)

    def test_invalid_depth_and_confidence_are_not_evidence(self):
        for field in ('depth', 'confidence'):
            with self.subTest(field=field):
                original = getattr(self.evidence, field).copy()
                getattr(self.evidence, field)[:] = np.nan
                pts, _, _ = extract_evidence_detail_points(self.sphere, 0, self.evidence, sample_count=500)
                self.assertEqual(len(pts), 0)
                setattr(self.evidence, field, original)

    def test_generated_depth_is_not_independent_evidence(self):
        self.evidence.prior_assisted = [True, True]
        pts, _, _ = extract_evidence_detail_points(self.sphere, 0, self.evidence)
        self.assertEqual(len(pts), 0)

    def test_other_photo_free_space_veto(self):
        self.evidence.depth[1] = 10
        self.evidence.masks[1] = True
        pts, _, _ = extract_evidence_detail_points(self.sphere, 0, self.evidence, sample_count=2000)
        self.assertEqual(len(pts), 0)

    def test_completion_excludes_observed_surface_and_free_space(self):
        self.evidence.depth[:] = 1.5
        self.evidence.masks[:] = True
        # Front surface, free space in front, hidden center (occluded in both views).
        result = _unobserved_completion(np.array([[0, 0, -1], [0, 0, -1.2], [0, 0, 0]]), self.evidence)
        np.testing.assert_array_equal(result, [False, False, True])

    def test_camera_facing_hidden_shell_is_rejected(self):
        self.evidence.depth[:] = 1.5
        self.evidence.masks[:] = True
        point = np.array([[0, 0, -0.98]])
        face = np.argmin(self.sphere.face_normals[:, 2])
        with patch('trimesh.sample.sample_surface', return_value=(point, np.array([face]))):
            pts, _, _ = extract_evidence_detail_points(self.sphere, 0, self.evidence)
        self.assertEqual(len(pts), 0)

    def test_source_count_must_match(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                fuse_candidates_seamless([self.sphere], [], self.evidence, temp_dir)

    def test_topology_failures_are_not_reported_as_success(self):
        open_mesh = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]])
        second = self.sphere.copy()
        second.apply_translation([4, 0, 0])
        for failed in (open_mesh, trimesh.util.concatenate([self.sphere, second])):
            with self.subTest(faces=len(failed.faces)), tempfile.TemporaryDirectory() as directory:
                ms = MagicMock()
                ms.current_mesh.return_value.vertex_matrix.return_value = failed.vertices
                ms.current_mesh.return_value.face_matrix.return_value = failed.faces
                with patch('pymeshlab.MeshSet', return_value=ms):
                    _, report = fuse_candidates_seamless([self.sphere], [0], self.evidence, directory)
                self.assertFalse(report['accepted'])
                self.assertFalse(report['visual_quality_verified'])


if __name__ == "__main__":
    unittest.main()
