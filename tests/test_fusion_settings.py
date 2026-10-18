import tempfile
import unittest
from PIL import Image
from pathlib import Path
from genie3d_api.fusion_settings import bind_image_settings, candidate_settings, validate_image_settings


class ImageSettingsTests(unittest.TestCase):
    def test_profiles_follow_source_identity_through_reordering(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory)/name for name in ('a.png', 'b.png')]
            for path, color in zip(paths, ('red', 'blue')):
                Image.new('RGB', (16, 16), color).save(path)
            profiles = [dict(steps=25, guidance=5), dict(steps=60, guidance=7)]
            bound = bind_image_settings(paths, profiles)
            self.assertEqual(bound, bind_image_settings(paths[::-1], profiles[::-1]))
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                bind_image_settings([paths[0], paths[0]], profiles)

    def test_cache_profile_changes_only_for_edited_source(self):
        old = dict(steps=40, guidance=6, octree_res=256)
        current = dict(old, image_settings={'edited': dict(steps=60, guidance=7)})
        self.assertEqual(candidate_settings(old, 'untouched'), candidate_settings(current, 'untouched'))
        self.assertNotEqual(candidate_settings(old, 'edited'), candidate_settings(current, 'edited'))
        current['octree_res'] = 512
        self.assertNotEqual(candidate_settings(old, 'untouched'), candidate_settings(current, 'untouched'))

    def test_invalid_profiles_and_empty_defaults(self):
        self.assertEqual(validate_image_settings([], 20), [])
        for invalid in ({}, [dict(steps=40, guidance=6)], [dict(steps=40.5, guidance=6)]*2,
                        [dict(steps=40, guidance=float('nan'))]*2, [dict(steps=40, guidance=6, octree_res=256)]*2):
            with self.assertRaises(ValueError):
                validate_image_settings(invalid, 2)
