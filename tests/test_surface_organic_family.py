"""Fixture integrity and source-validity controls for Stage4c, not solver tuning."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces.analysis_v3 import geometry_hash
from scripts.diagnostics import surface_v3_organic_family_verify as family


def audit(valid=True):
    return dict(no_detected_defects=valid, watertight=True, winding_consistent=True, oriented_volume=True)


class OrganicFamilyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads(family.PROFILE.read_text())
        cls.generator = copy.deepcopy(cls.profile['generator']); cls.generator['subdivisions'] = 4
        cls.truth, cls.allowed, cls.features = family.truth_geometry(cls.generator['families']['a'], cls.generator)

    def test_protocol_keeps_frozen_solver_and_fresh_declared_cases(self):
        family.validate_profile(self.profile)
        previous = json.loads(Path('docs/agent/SURFACE_V3_STAGE4B_PROFILE.json').read_text())
        self.assertEqual(self.profile['solver'], previous['solver']); self.assertEqual(self.profile['selection'], previous['selection'])
        self.assertEqual(len(self.profile['cases']), 6)
        self.assertEqual(sum(c['split'] == 'heldout' for c in self.profile['cases']), 4)
        self.assertFalse({c['seed'] for c in self.profile['cases']} & {43, 20261107, 17, 913, 1103, 2909})

    def test_clean_truth_is_deterministic_closed_and_all_features_protected(self):
        other, allowed, features = family.truth_geometry(self.generator['families']['a'], self.generator)
        self.assertEqual(geometry_hash(other.vertices, other.faces), geometry_hash(self.truth.vertices, self.truth.faces))
        self.assertTrue(self.truth.is_volume); self.assertEqual(self.truth.body_count, 1); self.assertEqual(self.truth.euler_number, 2)
        np.testing.assert_array_equal(allowed, self.allowed); np.testing.assert_array_equal(features, self.features)
        self.assertTrue(self.allowed.any()); self.assertTrue(self.features.any()); self.assertFalse((self.allowed & self.features).any())

    def test_fixed_detail_rays_are_visible_and_have_protected_hit_faces(self):
        depths = family.detail_reference(self.truth, self.truth, ~self.allowed, self.profile['front_depth_rois'], 16)
        self.assertEqual(set(depths), {'medallion', 'crest'})
        for values in depths.values():self.assertTrue(np.isfinite(values).all())
        with self.assertRaisesRegex(ValueError, 'unprotected'):
            family.detail_reference(self.truth, self.truth, np.zeros(len(self.truth.vertices), bool), self.profile['front_depth_rois'], 16)

    def test_transform_roundtrip_retains_order_and_uniform_scale(self):
        frame = family.frame_matrix(self.profile['cases'][-1]); moved = family.transform_mesh(self.truth, frame)
        restored = family.transform_mesh(moved, np.linalg.inv(frame))
        np.testing.assert_array_equal(restored.faces, self.truth.faces)
        np.testing.assert_allclose(restored.vertices, self.truth.vertices, atol=1e-14)
        self.assertAlmostEqual(moved.area/self.truth.area, self.profile['cases'][-1]['scale']**2)

    def test_engine_payload_excludes_truth_noise_labels_and_frames(self):
        ep = family.engine_profile(self.profile)
        self.assertEqual(set(ep), {'schema', 'version', 'id', 'selection', 'solver'})
        self.assertNotIn('generator', ep); self.assertNotIn('controls', ep); self.assertNotIn('cases', ep)

    def test_source_gate_requires_both_precisions_and_closed_oriented_geometry(self):
        good = dict(canonical=audit(), float32=audit()); self.assertTrue(family.input_gate(good))
        for precision in ('canonical', 'float32'):
            for key in ('no_detected_defects', 'watertight', 'winding_consistent', 'oriented_volume'):
                bad = copy.deepcopy(good); bad[precision][key] = False
                self.assertFalse(family.input_gate(bad))

    def test_invalid_positive_input_is_retained_and_never_calls_solver(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); fixture = root/'fixture'; output = root/'out'; fixture.mkdir(); output.mkdir()
            case = dict(name='invalid', split='heldout'); (fixture/'invalid').mkdir()
            family.write_json(fixture/'invalid/fixture-case.json', dict(input_valid=True,
                              input_audits=dict(canonical=audit(False), float32=audit()),
                              truth_audits=dict(canonical=audit(), float32=audit())))
            with patch.object(family.organic_v3, 'propose', side_effect=AssertionError('Must reject before proposal')):
                result = family.evaluate_case(fixture, output, case, self.profile, family.engine_profile(self.profile))
            self.assertEqual(result['choice'], 'invalid-positive-input'); self.assertFalse(result['qualified'])
            self.assertFalse(result['proposal_invoked']); self.assertTrue((output/'invalid/report.json').exists())

    def test_frozen_asset_tampering_and_root_escape_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); p = root/'data.json'; family.write_json(p, dict(value=1))
            hashes = {'data.json': family.sha(p)}; family.verify_assets(root, hashes)
            family.write_json(p, dict(value=2))
            with self.assertRaisesRegex(ValueError, 'changed'):family.verify_assets(root, hashes)
            for name in ('../escape.json', str(root.parent/'absolute.json')):
                with self.assertRaisesRegex(ValueError, 'escapes'):family.asset(root, name)

    def test_malformed_profile_rejects_duplicate_seeds_unsafe_labels_and_lower_gate(self):
        mutations = [lambda p:p.update(version=True), lambda p:p['controls'].update(minimum_frozen_core_truth_rms_reduction=.49),
                     lambda p:p['cases'][1].update(seed=p['cases'][0]['seed']), lambda p:p['cases'][0].update(name='../escape'),
                     lambda p:p['cases'][0].update(scale=0), lambda p:p['invalid_controls'][0].update(name='../escape')]
        for mutate in mutations:
            profile = copy.deepcopy(self.profile); mutate(profile)
            with self.assertRaises(ValueError):family.validate_profile(profile)

    def test_real_native_source_audits_distinguish_valid_truth_and_intersecting_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valid = family.audit_pair(self.truth, root/'valid'); self.assertTrue(family.input_gate(valid))
            a = trimesh.creation.box(); b = a.copy(); b.apply_translation([.4, .3, .2])
            intersecting = trimesh.util.concatenate([a, b])
            invalid = family.audit_pair(intersecting, root/'invalid'); self.assertFalse(family.input_gate(invalid))
            self.assertGreater(invalid['canonical']['self_intersecting_face_count'], 0)


if __name__ == '__main__':unittest.main()
