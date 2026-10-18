from pathlib import Path
import json
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_cadfit import prepare_resume


class ResumeTests(unittest.TestCase):
    def test_changed_mesh_cannot_reuse_unrelated_analysis(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'experiment.json').write_text(json.dumps({'input_sha256':'original'}))
            with self.assertRaisesRegex(ValueError,'input_sha256'):
                prepare_resume(root,root/'retry/cadfit/input',{'input_sha256':'different'})
            self.assertFalse((root/'retry').exists())

    def test_matching_analysis_copies_without_overwriting_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            old=root/'old'
            stage=old/'cadfit/input'
            stage.mkdir(parents=True)
            report=dict(input_sha256='same',upstream_revision='pinned',seed=0,
                        normalization={'scale':1},compatibility_patches={},filter_sketches=False)
            (old/'experiment.json').write_text(json.dumps(report))
            for name in ('loops_split.json','loops_split_revolve.json',
                'translation_analysis/translation_analysis_summary.json','revolve_analysis/revolve_analysis_summary.json'):
                path=stage/name
                path.parent.mkdir(exist_ok=True)
                path.write_text('[]')
            (stage/'decimated_input.stl').write_bytes(b'preserved proxy')
            retry=root/'retry/cadfit/input'
            result=prepare_resume(old,retry,report)
            self.assertEqual((retry/'decimated_input.stl').read_bytes(),b'preserved proxy')
            self.assertEqual((stage/'decimated_input.stl').read_bytes(),b'preserved proxy')
            self.assertEqual(len(result['files']),5)


if __name__=='__main__': unittest.main()
