"""GIG persistence/reference failures on exact immutable source geometry."""
import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces.analysis_v3 import AnalysisConfig, analyze, geometry_hash
from genie3d_api.surfaces import intent
from scripts.diagnostics.surface_v2_features_verify import boss


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()


def change_artifact(bundle, sha, mutate):
    value = json.loads(bundle.artifacts[sha]); mutate(value); data = canonical(value)
    new_sha = hashlib.sha256(data).hexdigest()
    del bundle.artifacts[sha]; bundle.artifacts[new_sha] = data
    def update(value):
        if type(value) is dict: return {k: update(v) for k, v in value.items()}
        if type(value) is list: return [update(v) for v in value]
        return new_sha if value == sha else value
    bundle.graph = update(bundle.graph)
    item = next(m for m in bundle.graph['artifacts'] if m['sha256'] == new_sha)
    item.update(bytes=len(data), path=f'artifacts/{new_sha}.json')


class IntentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = boss()
        rng = np.random.default_rng(43)
        cls.source.vertices += rng.normal(0, max(cls.source.extents) * .006, (len(cls.source.vertices), 1)) * cls.source.vertex_normals
        cls.report = analyze(cls.source, replace(AnalysisConfig(), detector_samples=2048, descriptor_samples=32))
        cls.binding = intent.source_reference(cls.source)
        cls.template = intent.from_analysis(cls.report, cls.source, cls.binding)

    def setUp(self):
        self.bundle = copy.deepcopy(self.template)

    def check(self, bundle=None, source=None, binding=None):
        return intent.validate(bundle or self.bundle, source or self.source, binding or self.binding)

    def revise(self):
        self.bundle.graph['revision'] = 2
        for decision in self.bundle.graph['decisions']: decision['graph_revision'] = 2
        self.bundle.graph['decisions'][0]['choice'] = 'reject'
        self.bundle.graph['decisions'][0]['reasons'] = ['Explicit diagnostic rejection, original retained.']

    def test_deterministic_conversion_and_graph_only_roundtrip(self):
        again = intent.from_analysis(self.report, self.source, self.binding)
        self.assertEqual(canonical(self.bundle.graph), canonical(again.graph))
        self.assertEqual(self.bundle.artifacts, again.artifacts)
        original = geometry_hash(self.source.vertices, self.source.faces)
        self.assertTrue(any(f['kind'] == 'derived-circle' for f in self.bundle.graph['features']))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'
            intent.save(path, self.bundle, self.source, self.binding)
            reopened = intent.load(path, self.source, self.binding)
            self.assertEqual(self.bundle, reopened)
            intent.save(path, reopened, self.source, self.binding, expected_revision=1)
            self.assertFalse(list(Path(directory).rglob('*.npz')))
        self.assertEqual(geometry_hash(self.source.vertices, self.source.faces), original)
        self.assertTrue(all(d['permitted_movement'] == 0 for d in reopened.graph['decisions']))

    def test_all_unknown_open_source_roundtrips_without_geometry_output(self):
        source = trimesh.Trimesh([[0., 0, 0], [1., 0, 0], [0., 1, 0]], [[0, 1, 2]], process=False)
        report = analyze(source, replace(AnalysisConfig(), descriptor_samples=8))
        binding = intent.source_reference(source)
        bundle = intent.from_analysis(report, source, binding)
        bundle.graph['regions'][0].update(boundary_status='source-edges', boundary_loops=[[0, 1, 2, 0]])
        self.assertEqual(bundle.graph['features'], [])
        self.assertTrue(any(r['id'] == 'region-unknown' for r in bundle.graph['regions']))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'; intent.save(path, bundle, source, binding)
            self.assertEqual(intent.load(path, source, binding), bundle)
        self.assertEqual(source.faces.tolist(), [[0, 1, 2]])

    def test_boundary_loop_cannot_use_an_interior_source_edge(self):
        face = self.source.faces[0].tolist()
        self.bundle.graph['regions'][0].update(boundary_status='source-edges', boundary_loops=[face + face[:1]])
        with self.assertRaisesRegex(ValueError, 'support boundary'): self.check()

    def test_conversion_owns_metadata_and_rejects_malformed_analysis(self):
        binding = copy.deepcopy(self.binding)
        bundle = intent.from_analysis(self.report, self.source, binding)
        bundle.graph['source']['local_to_document'][3] = 12.
        self.assertEqual(binding, self.binding)
        for report in ({}, dict(source=[]), dict(self.report, features=None)):
            with self.assertRaises(ValueError): intent.from_analysis(report, self.source, self.binding)

    def test_version_duplicate_ids_unknown_fields_and_dangling_references_reject(self):
        def future(b): b.graph['version'] = 2
        def boolean_version(b): b.graph['version'] = True
        def duplicate(b): b.graph['regions'].append(copy.deepcopy(b.graph['regions'][0]))
        def dangling(b): b.graph['features'][0]['region'] = 'missing'
        def wrong_type(b): b.graph['regions'][0]['candidate_features'] = [{}]
        def field(b): b.graph['movement_permission'] = True
        for mutate in (future, boolean_version, duplicate, dangling, wrong_type, field):
            with self.subTest(mutate=mutate.__name__):
                bundle = copy.deepcopy(self.template); mutate(bundle)
                with self.assertRaises(ValueError): self.check(bundle)

    def test_stale_source_order_connectivity_and_bytes_identity_reject(self):
        for field in ('vertices', 'faces'):
            changed = self.source.copy()
            if field == 'vertices': changed.vertices[[0, 1]] = changed.vertices[[1, 0]]
            else: changed.faces[0] = changed.faces[0][::-1]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'stale source'): self.check(source=changed)
        binding = dict(self.binding, bytes_sha256='a' * 64)
        with self.assertRaisesRegex(ValueError, 'stale source'): self.check(binding=binding)

    def test_frame_calibration_and_invalid_transform_reject(self):
        for mutate in (lambda s: s['local_to_document'].__setitem__(3, 1.),
                       lambda s: s.__setitem__('units', dict(kind='calibrated', meters_per_unit=.001)),
                       lambda s: s['local_to_document'].__setitem__(0, 0.),
                       lambda s: s['local_to_document'].__setitem__(15, 2.),
                       lambda s: s['local_to_document'].__setitem__(0, float('nan'))):
            bundle = copy.deepcopy(self.template); mutate(bundle.graph['source'])
            with self.assertRaises(ValueError): self.check(bundle)
        binding = intent.source_reference(self.source, meters_per_unit=.001,
                    local_to_document=[2.,0,0,1, 0,3.,0,2, 0,0,4.,3, 0,0,0,1])
        bundle = intent.from_analysis(self.report, self.source, binding)
        self.check(bundle, binding=binding)

    def test_hashed_but_invalid_support_indices_and_faces_reject(self):
        root = self.template.graph['regions'][0]['support']
        for mutate in (lambda s: s['vertices'].__setitem__(0, True),
                       lambda s: s['vertices'].__setitem__(0, len(self.source.vertices)),
                       lambda s: s['vertices'].reverse(),
                       lambda s: s['vertices'].pop(0),
                       lambda s: s.__setitem__('primitive_id', 'another-primitive')):
            bundle = copy.deepcopy(self.template); change_artifact(bundle, root, mutate)
            with self.assertRaises(ValueError): self.check(bundle)

    def test_invalid_barycentric_face_and_anchor_correspondence_reject(self):
        sha = self.template.graph['analysis']['anchors']
        for mutate in (lambda a: a.__setitem__('barycentric', [-.1, .6, .5]),
                       lambda a: a.__setitem__('barycentric', [0., 0., 0.]),
                       lambda a: a.__setitem__('source_face', len(self.source.faces)),
                       lambda a: a.__setitem__('source_vertex', len(self.source.vertices) - 1)):
            bundle = copy.deepcopy(self.template)
            change_artifact(bundle, sha, lambda s: mutate(s['anchors'][0]))
            with self.assertRaises(ValueError): self.check(bundle)
        change_artifact(self.bundle, sha, lambda s: s['anchors'][0].update(source_vertex=None, barycentric=[.2, .3, .5]))
        self.check()  # Genuine interior triangle correspondence is representable.

    def test_primitive_domain_confidence_relationship_and_config_tampering_reject(self):
        def radius(b): next(f for f in b.graph['features'] if f['kind'] == 'cylinder')['parameters']['radius'] = -1
        def axis(b): next(f for f in b.graph['features'] if f['kind'] == 'cylinder')['parameters']['axis'] = [0, 0, 0]
        def confidence(b): b.graph['features'][0]['uncertainty']['calibrated_probability'] = .99
        def relationship(b): b.graph['relationships'][0]['shared_source_vertices'] += 1
        def config(b): b.graph['analysis']['config']['seed'] += 1
        for mutate in (radius, axis, confidence, relationship, config):
            bundle = copy.deepcopy(self.template); mutate(bundle)
            with self.subTest(mutate=mutate.__name__), self.assertRaises(ValueError): self.check(bundle)

    def test_source_coverage_protection_and_unknown_evidence_cannot_disappear(self):
        for target in ('region-source', 'region-unknown'):
            bundle = copy.deepcopy(self.template)
            bundle.graph['regions'] = [r for r in bundle.graph['regions'] if r['id'] != target]
            bundle.graph['decisions'] = [d for d in bundle.graph['decisions'] if d['region'] != target]
            with self.assertRaises(ValueError): self.check(bundle)
        self.bundle.graph['constraints'] = []
        with self.assertRaisesRegex(ValueError, 'protection cannot be dropped'): self.check()

    def test_decisions_never_authorize_movement_or_stale_revision(self):
        for field, value in [('choice', 'correct'), ('permitted_movement', .001), ('graph_revision', 2),
                             ('output_artifact', 'candidate.glb'), ('chosen_feature', 'missing')]:
            bundle = copy.deepcopy(self.template); bundle.graph['decisions'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): self.check(bundle)

    def fixed(self, identifier, position):
        region = next(r for r in self.bundle.graph['regions'] if r['id'] == 'region-protected')
        vertex = json.loads(self.bundle.artifacts[region['support']])['vertices'][0]
        return dict(id=identifier, kind='fixed-position', target=region['id'], hard=True, priority=1000,
                    author='explicit-test-annotation', residual='position-minus-target', units='source-local',
                    tolerance=dict(value=0, provenance='exact-source-index'), vertex=vertex,
                    position=self.source.vertices[vertex].tolist() if position is None else position)

    def test_hard_constraint_conflicts_reject_and_compatible_pins_roundtrip(self):
        pin = self.fixed('pin-one', None); self.bundle.graph['constraints'].append(pin); self.check()
        conflict = copy.deepcopy(pin); conflict['id'] = 'pin-two'; conflict['position'][0] += .1
        self.bundle.graph['constraints'].append(conflict)
        with self.assertRaisesRegex(ValueError, 'conflicting hard'): self.check()
        self.bundle.graph['constraints'].remove(pin)
        with self.assertRaisesRegex(ValueError, 'protection/position conflict'): self.check()

    def test_corrupt_missing_unsafe_and_noncanonical_artifacts_reject(self):
        for case in ('corrupt', 'missing', 'path', 'duplicate-key'):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'intent.json'; intent.save(path, self.template, self.source, self.binding)
                graph = json.loads(path.read_bytes()); item = graph['artifacts'][0]; artifact = Path(directory) / item['path']
                if case == 'corrupt': artifact.write_bytes(b'{}')
                elif case == 'missing': artifact.unlink()
                elif case == 'path': item['path'] = '../outside.json'; path.write_bytes(canonical(graph))
                else: path.write_bytes(b'{"schema":"x","schema":"y"}')
                with self.assertRaises(ValueError): intent.load(path, self.source, self.binding)

    def test_fixed_byte_and_cardinality_limits_are_independent_of_host_ram(self):
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)), tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'; intent.save(path, self.bundle, self.source, self.binding)
            self.assertEqual(intent.load(path, self.source, self.binding), self.bundle)
            with patch.object(intent, 'MAX_GRAPH_BYTES', 16), self.assertRaisesRegex(ValueError, 'byte limit'):
                intent.load(path, self.source, self.binding)
        with patch.object(intent, 'MAX_SUPPORT_ENTRIES', 1), self.assertRaisesRegex(ValueError, 'support entry limit'): self.check()
        with patch.object(intent, 'MAX_TOTAL_ARTIFACT_BYTES', 1), self.assertRaisesRegex(ValueError, 'total artifact'): self.check()

    def test_revision_compare_and_swap_preserves_existing_graph(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'; intent.save(path, self.bundle, self.source, self.binding)
            before = path.read_bytes(); self.revise()
            for revision in (None, 0, 2):
                with self.assertRaisesRegex(ValueError, 'stale write'): intent.save(path, self.bundle, self.source, self.binding, expected_revision=revision)
                self.assertEqual(path.read_bytes(), before)
            intent.save(path, self.bundle, self.source, self.binding, expected_revision=1)
            self.assertEqual(intent.load(path, self.source, self.binding), self.bundle)
            with self.assertRaises(ValueError): intent.save(path, self.template, self.source, self.binding, expected_revision=2)

    def test_cancel_failed_replace_and_actual_oom_preserve_previous_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'; intent.save(path, self.bundle, self.source, self.binding)
            before = path.read_bytes(); self.revise()
            def cancel(): raise RuntimeError('explicit cancellation')
            with self.assertRaisesRegex(RuntimeError, 'cancellation'): intent.save(path, self.bundle, self.source, self.binding, expected_revision=1, check_cancel=cancel)
            with patch.object(intent.os, 'replace', side_effect=OSError('test disk failure')), self.assertRaises(OSError):
                intent.save(path, self.bundle, self.source, self.binding, expected_revision=1)
            self.assertEqual(list(Path(directory).rglob('.intent-*.tmp')), [])
            with patch.object(intent, '_atomic', side_effect=MemoryError('actual allocator failure')), self.assertRaises(MemoryError):
                intent.save(path, self.bundle, self.source, self.binding, expected_revision=1)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(intent.load(path, self.source, self.binding), self.template)

    def test_cancellation_after_support_write_keeps_previous_graph_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'; intent.save(path, self.bundle, self.source, self.binding)
            before = path.read_bytes(); self.revise()
            change_artifact(self.bundle, self.bundle.graph['analysis']['anchors'],
                            lambda s: s['anchors'][0].update(source_vertex=None, barycentric=[.2, .3, .5]))
            calls = 0
            def cancel_at_graph_commit():
                nonlocal calls
                calls += 1
                if calls == len(self.bundle.artifacts) + 3: raise RuntimeError('late cancellation')
            with self.assertRaisesRegex(RuntimeError, 'late cancellation'):
                intent.save(path, self.bundle, self.source, self.binding, expected_revision=1, check_cancel=cancel_at_graph_commit)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(intent.load(path, self.source, self.binding), self.template)
            self.assertEqual(list(Path(directory).rglob('.intent-*.tmp')), [])

    def test_symlink_artifact_target_is_not_followed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'intent.json'; intent.save(path, self.bundle, self.source, self.binding)
            artifact = Path(directory) / self.bundle.graph['artifacts'][0]['path']
            external = Path(directory) / 'external.json'; external.write_bytes(artifact.read_bytes()); artifact.unlink()
            try: artifact.symlink_to(external)
            except OSError as error: self.skipTest('OS symlink privilege unavailable: ' + str(error))
            with self.assertRaisesRegex(ValueError, 'symlink'): intent.load(path, self.source, self.binding)


if __name__ == '__main__':
    unittest.main()
