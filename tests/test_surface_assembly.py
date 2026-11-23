"""Closed-component ownership, cross-operation locks and atomic rejection."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces import assembly_v3 as assembly, autocorrect, intent
from genie3d_api.surfaces.analysis_v3 import analyze, geometry_hash
from scripts.diagnostics.surface_v3_autocorrect_verify import fixture


class AssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads(Path('docs/agent/SURFACE_V3_STAGE3_PROFILE.json').read_text(encoding='utf-8'))
        _, cls.child, _, _ = fixture(cls.profile['families'][1], 43)
        cls.child_binding = intent.source_reference(cls.child)
        cls.graph = intent.from_analysis(analyze(cls.child), cls.child, cls.child_binding)
        cls.proposal = autocorrect.propose(cls.child, cls.graph, cls.child_binding, cls.profile)
        cls.frame = np.eye(4); cls.frame[0, 3] = -2.2
        second = np.eye(4); second[0, 3] = 2.2
        n = len(cls.child.vertices); m = len(cls.child.faces)
        cls.source = trimesh.Trimesh(np.vstack([assembly.transform(cls.child.vertices, cls.frame), assembly.transform(cls.child.vertices, second)]),
                                    np.vstack([cls.child.faces, cls.child.faces+n]), process=False)
        cls.binding = intent.source_reference(cls.source)
        op = dict(kind='cylinder', profile=cls.profile, feature_id=cls.proposal.receipt['feature_id'], receipt=cls.proposal.receipt)
        cls.pieces = [assembly.component('first', cls.child, cls.graph, cls.child_binding, list(range(n)), list(range(m)), cls.frame, op),
                      assembly.component('second', cls.child, cls.graph, cls.child_binding, list(range(n, 2*n)), list(range(m, 2*m)), second, op)]
        with tempfile.TemporaryDirectory() as tmp:
            cls.value, cls.result, cls.report = assembly.propose(cls.source, cls.binding, cls.pieces, [], Path(tmp)/'assemble')

    def test_both_operations_replay_without_changing_exterior_or_connectivity(self):
        plans, owned, locked = assembly.validate(self.value, self.source, self.binding)
        outside = np.setdiff1d(np.arange(len(self.source.vertices)), owned)
        np.testing.assert_array_equal(self.result.vertices[outside], self.source.vertices[outside])
        np.testing.assert_array_equal(self.result.vertices[locked], self.source.vertices[locked])
        np.testing.assert_array_equal(self.result.faces, self.source.faces)
        self.assertEqual(len(plans), 2)
        for p in plans:
            np.testing.assert_array_equal(self.result.vertices[p['vertices'][p['ids']]], assembly.transform(self.proposal.mesh.vertices[p['ids']], p['frame']))

    def test_overlapping_eligible_permissions_reject_even_identical_deltas(self):
        value = copy.deepcopy(self.value); duplicate = copy.deepcopy(value['pieces'][0]); duplicate['id'] = 'duplicate'; value['pieces'].append(duplicate)
        with self.assertRaisesRegex(ValueError, 'overlapping eligible'):
            assembly.validate(value, self.source, self.binding)

    def test_global_pin_conflict_rejects_whole_assembly_without_source_mutation(self):
        original = geometry_hash(self.source.vertices, self.source.faces)
        pin = self.proposal.receipt['core_vertices'][0]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'global hard source lock'):
                assembly.propose(self.source, self.binding, self.pieces, [pin], Path(tmp)/'pin')
        self.assertEqual(original, geometry_hash(self.source.vertices, self.source.faces))

    def test_off_source_hard_target_is_not_silently_treated_as_pin(self):
        value = copy.deepcopy(self.value); piece = value['pieces'][0]; graph = piece['intent']['graph']; vertex = self.proposal.receipt['core_vertices'][0]
        region = next(r for r in graph['regions'] if vertex in json.loads(piece['intent']['artifacts'][r['support']])['vertices'])
        graph['constraints'].append(dict(id='incompatible-target', kind='fixed-position', target=region['id'], hard=True, priority=1000, author='test',
            residual='position-minus-target', units='source-local', tolerance=dict(value=0, provenance='exact-source-index'), vertex=vertex,
            position=(self.child.vertices[vertex]+[.001, 0, 0]).tolist()))
        with self.assertRaisesRegex(ValueError, 'off-source hard target'):
            assembly.validate(value, self.source, self.binding)

    def test_another_region_cannot_override_explicit_annotation_protection(self):
        pin = self.proposal.receipt['core_vertices'][0]
        eligible = np.r_[self.proposal.receipt['core_vertices'], self.proposal.receipt['collar_vertices']]
        untouched = int(np.setdiff1d(np.arange(len(self.child.vertices)), eligible)[0])
        guard = copy.deepcopy(self.pieces[0]); guard['id'] = 'annotation-guard'
        guard['operation'] = dict(kind='projected-subd', representation={'base': {'annotation': {'protected_vertices': [pin]}}})
        # Isolate the assembly contract from the already tested native child
        # evaluator. The third region owns disjoint support and makes no move.
        with tempfile.TemporaryDirectory() as tmp, patch('genie3d_api.surfaces.fidelity_v3.validate', return_value=np.array([untouched])), patch('genie3d_api.surfaces.fidelity_v3.restore', return_value=(self.child.copy(), {})):
            with self.assertRaisesRegex(ValueError, 'global hard source lock'):
                assembly.propose(self.source, self.binding, self.pieces+[guard], [], Path(tmp)/'annotation')

    def test_stale_parent_child_map_and_invalid_transform_reject(self):
        mutations = [lambda v: v['source'].update(geometry_sha256='0'*64),
                     lambda v: v['pieces'][0]['binding'].update(geometry_sha256='0'*64),
                     lambda v: v['pieces'][0]['local_to_parent'][0].__setitem__(0, 2.),
                     lambda v: v['pieces'][0]['parent_faces'].reverse(),
                     lambda v: v.update(version=2), lambda v: v.update(extra=True)]
        for mutation in mutations:
            value = copy.deepcopy(self.value); mutation(value)
            with self.assertRaises(ValueError):
                assembly.validate(value, self.source, self.binding)

    def test_changed_receipt_and_untyped_offsets_cannot_replay(self):
        for op in [dict(kind='offsets', vertices=[1], offsets=[[1, 0, 0]]), copy.deepcopy(self.pieces[0]['operation'])]:
            value = copy.deepcopy(self.value)
            if op['kind'] == 'cylinder':
                op['receipt']['candidate_sha256'] = '0'*64
            value['pieces'][0]['operation'] = op
            with self.assertRaises(ValueError):
                assembly.validate(value, self.source, self.binding)

    def test_self_contained_roundtrip_and_changed_result_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'assembly.json'; assembly.save(path, self.value, self.source, self.binding)
            value = assembly.load(path, self.source, self.binding)
            result, _ = assembly.restore(value, self.source, self.binding, Path(tmp)/'restore')
            np.testing.assert_array_equal(result.vertices, self.result.vertices)
            with self.assertRaisesRegex(ValueError, 'already exists'):
                assembly.save(path, value, self.source, self.binding)
            value['result_sha256'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                assembly.restore(value, self.source, self.binding, Path(tmp)/'bad')

    def test_failed_full_native_gate_cannot_promote_individually_valid_children(self):
        with tempfile.TemporaryDirectory() as tmp, patch('genie3d_api.surfaces.validity_v2.audit_mesh', return_value=dict(no_detected_defects=False)):
            report = assembly.qualify(self.value, self.source, self.binding, self.result, Path(tmp)/'audit')
        self.assertFalse(report['structurally_qualified']); self.assertEqual(report['choice'], 'preserve-source')

    def test_cancellation_allocation_failure_and_zero_ram_are_transactional(self):
        def cancel():
            raise RuntimeError('cancelled')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'cancel.json'
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                assembly.save(path, self.value, self.source, self.binding, check_cancel=cancel)
            self.assertFalse(path.exists())
            with patch.object(autocorrect, 'propose', side_effect=MemoryError('actual allocation')):
                with self.assertRaises(MemoryError):
                    assembly.propose(self.source, self.binding, self.pieces, [], Path(tmp)/'oom')
            with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
                result, _ = assembly.restore(self.value, self.source, self.binding, Path(tmp)/'zero')
            np.testing.assert_array_equal(result.vertices, self.result.vertices)


if __name__ == '__main__':
    unittest.main()
