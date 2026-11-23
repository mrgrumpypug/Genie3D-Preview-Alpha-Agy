"""Local proof controls; source truth never enters candidate services."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces.analysis_v3 import analyze,geometry_hash
from genie3d_api.surfaces import intent
from genie3d_api.surfaces.autocorrect import propose,qualify,digest,separation_guard,_triangle_distance
from scripts.diagnostics.surface_v3_autocorrect_verify import fixture,evaluate
from scripts.diagnostics.surface_v2_features_verify import boss


class AutocorrectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads(Path('docs/agent/SURFACE_V3_STAGE3_PROFILE.json').read_text())
        cls.family=cls.profile['families'][1]
        cls.truth,cls.source,cls.matrix,cls.scale=fixture(cls.family,43)
        cls.analysis=analyze(cls.source);cls.binding=intent.source_reference(cls.source)
        cls.bundle=intent.from_analysis(cls.analysis,cls.source,cls.binding)
        cls.candidate=propose(cls.source,cls.bundle,cls.binding,cls.profile)

    def test_positive_proposal_improves_known_truth_and_preserves_all_locks_exterior(self):
        before=geometry_hash(self.source.vertices,self.source.faces);graph=digest(self.bundle.graph)
        c=propose(self.source,self.bundle,self.binding,self.profile)
        self.assertEqual(c.receipt['choice'],'proposal');self.assertGreater(len(c.receipt['core_vertices']),32)
        result=evaluate(self.truth,self.source,c,self.matrix,self.scale,1e-7)
        self.assertTrue(result['passed'],result)
        locked=np.asarray(self.analysis['protected_vertices'],dtype=int)
        np.testing.assert_array_equal(c.mesh.vertices[locked],self.source.vertices[locked])
        outside=np.setdiff1d(np.arange(len(self.source.vertices)),c.receipt['moved_vertices'])
        np.testing.assert_array_equal(c.mesh.vertices[outside],self.source.vertices[outside]);np.testing.assert_array_equal(c.mesh.faces,self.source.faces)
        self.assertEqual(before,geometry_hash(self.source.vertices,self.source.faces));self.assertEqual(graph,digest(self.bundle.graph))

    def test_deterministic_selection_and_explicit_feature_replay(self):
        c=propose(self.source,self.bundle,self.binding,self.profile,feature_id=self.candidate.receipt['feature_id'])
        self.assertEqual(c.receipt,self.candidate.receipt);np.testing.assert_array_equal(c.mesh.vertices,self.candidate.mesh.vertices)

    def test_original_sparse_case_is_preserved_without_disabling_risk_flags(self):
        _,source,_,_=fixture(self.profile['families'][0],43)
        a=analyze(source);b=intent.source_reference(source);g=intent.from_analysis(a,source,b)
        c=propose(source,g,b,self.profile)
        self.assertEqual(c.receipt['choice'],'preserve');self.assertIn('insufficient interior',c.receipt['reasons'][0])
        np.testing.assert_array_equal(c.mesh.vertices,source.vertices)

    def test_clean_original_and_unknown_shapes_abstain(self):
        for source in (boss(),trimesh.creation.icosphere(subdivisions=2)):
            a=analyze(source);b=intent.source_reference(source);g=intent.from_analysis(a,source,b)
            c=propose(source,g,b,self.profile);self.assertEqual(c.receipt['choice'],'preserve')
            np.testing.assert_array_equal(c.mesh.vertices,source.vertices)

    def test_elliptical_and_tapered_alternatives_do_not_authorize_correction(self):
        for kind in ('ellipse','taper'):
            source=boss();p=source.vertices.copy();height=p[:,2]
            if kind=='ellipse':p[:,0]*=1.2;p[:,1]*=.8
            else:p[:,:2]*=(1+.25*(height-height.min())/np.ptp(height))[:,None]
            source.vertices=p;a=analyze(source);b=intent.source_reference(source);g=intent.from_analysis(a,source,b)
            c=propose(source,g,b,self.profile)
            self.assertEqual(c.receipt['choice'],'preserve',kind);np.testing.assert_array_equal(c.mesh.vertices,source.vertices)

    def test_partial_arc_abstains(self):
        source=boss();faces=source.faces[np.asarray(source.triangles_center)[:,0]>0]
        source=trimesh.Trimesh(source.vertices,faces,process=False);source.remove_unreferenced_vertices()
        a=analyze(source);b=intent.source_reference(source);g=intent.from_analysis(a,source,b)
        self.assertEqual(propose(source,g,b,self.profile).receipt['choice'],'preserve')

    def test_explicit_rejection_and_whole_source_lock_are_honored(self):
        graph=copy.deepcopy(self.bundle)
        feature=next(f for f in graph.graph['features'] if f['id']==self.candidate.receipt['feature_id'])
        next(d for d in graph.graph['decisions'] if d['region']==feature['region'])['choice']='reject'
        self.assertEqual(propose(self.source,graph,self.binding,self.profile,feature_id=feature['id']).receipt['choice'],'preserve')
        graph=copy.deepcopy(self.bundle);constraint=copy.deepcopy(graph.graph['constraints'][0]);constraint.update(id='user-entire-lock',target='region-source',author='explicit-user-lock')
        graph.graph['constraints'].append(constraint)
        self.assertEqual(propose(self.source,graph,self.binding,self.profile).receipt['choice'],'preserve')

    def test_annotated_relief_positions_are_preserved_even_inside_a_cylinder(self):
        source=self.source.copy();p=source.vertices.copy();theta=np.arctan2(p[:,1],p[:,0]);radius=np.linalg.norm(p[:,:2],axis=1)
        patch_ids=np.flatnonzero((abs(theta)<.25)&(p[:,2]>.4)&(p[:,2]<.7)&(radius>.4)&(radius<.5))
        bump=.015*np.exp(-(theta[patch_ids]/.15)**2-((p[patch_ids,2]-.55)/.08)**2)
        p[patch_ids,:2]*=(1+bump/radius[patch_ids])[:,None];source.vertices=p
        a=analyze(source);binding=intent.source_reference(source);g=intent.from_analysis(a,source,binding)
        for i,vertex in enumerate(patch_ids.tolist()):
            g.graph['constraints'].append(dict(id=f'annotation-{i}',kind='fixed-position',target='region-source',hard=True,priority=1000,
                author='explicit-protected-relief-control',residual='position-minus-target',units='source-local',
                tolerance=dict(value=0,provenance='exact-source-index'),vertex=vertex,position=p[vertex].tolist()))
        c=propose(source,g,binding,self.profile)
        self.assertGreater(len(patch_ids),0);np.testing.assert_array_equal(c.mesh.vertices[patch_ids],p[patch_ids])

    def test_hard_pin_conflict_and_stale_source_fail_before_any_movement(self):
        source=self.source.copy();source.vertices[0,0]+=.001
        with self.assertRaisesRegex(ValueError,'stale source'):propose(source,self.bundle,self.binding,self.profile)
        g=copy.deepcopy(self.bundle);v=int(self.analysis['protected_vertices'][0])
        g.graph['constraints'].append(dict(id='bad-pin',kind='fixed-position',target='region-source',hard=True,priority=1000,author='explicit-test',
            residual='position-minus-target',units='source-local',tolerance=dict(value=0,provenance='exact-source-index'),vertex=v,position=(self.source.vertices[v]+.1).tolist()))
        with self.assertRaisesRegex(ValueError,'conflict'):propose(self.source,g,self.binding,self.profile)

    def test_receipt_or_geometry_tampering_rejects_before_audit(self):
        for kind in ('receipt','geometry','connectivity'):
            c=copy.deepcopy(self.candidate)
            if kind=='receipt':c.receipt['profile_sha256']='0'*64
            elif kind=='geometry':c.mesh.vertices[0,0]+=.001
            else:c.mesh.faces[0]=c.mesh.faces[0][::-1]
            with tempfile.TemporaryDirectory() as directory,self.assertRaisesRegex(ValueError,'does not match'):
                qualify(self.source,self.bundle,self.binding,self.profile,c,Path(directory)/'audit')

    def test_format_insufficiency_and_zero_reported_ram_are_not_confused(self):
        profile=copy.deepcopy(self.profile);profile['selection']['minimum_core']=300000
        c=propose(self.source,self.bundle,self.binding,profile);self.assertEqual(c.receipt['choice'],'preserve')
        with patch('psutil.virtual_memory',return_value=SimpleNamespace(available=0)):
            c=propose(self.source,self.bundle,self.binding,self.profile)
            self.assertEqual(c.receipt['choice'],'proposal')

    def test_cancellation_and_actual_allocation_failure_preserve_source(self):
        identity=geometry_hash(self.source.vertices,self.source.faces)
        def cancel():raise RuntimeError('explicit cancellation')
        with self.assertRaisesRegex(RuntimeError,'cancellation'):propose(self.source,self.bundle,self.binding,self.profile,check_cancel=cancel)
        with patch('genie3d_api.surfaces.autocorrect._fit',side_effect=MemoryError('allocation failure')),self.assertRaises(MemoryError):
            propose(self.source,self.bundle,self.binding,self.profile)
        self.assertEqual(identity,geometry_hash(self.source.vertices,self.source.faces))

    def test_triangle_clearance_distance_handles_crossed_edges_and_parallel_sheets(self):
        a=np.array([[[0.,0,0],[1,0,0],[0,1,0]]]);b=a+np.array([0,0,.01])
        np.testing.assert_allclose(_triangle_distance(a,b),.01,atol=1e-12)
        source=trimesh.Trimesh(np.vstack([a[0],b[0]]),[[0,1,2],[3,5,4]],process=False)
        candidate=source.copy();candidate.vertices[:3,2]=.02
        guard=separation_guard(source,candidate)
        self.assertFalse(guard['passed']);self.assertGreater(guard['inconclusive_pairs'],0)
        self.assertNotIn('inconclusive_face_pairs',guard)
        detailed=separation_guard(source,candidate,include_pairs=True)
        self.assertEqual(detailed['inconclusive_face_pairs'],[[0,1]])
        self.assertFalse(separation_guard(source,candidate,swept_axes=True)['passed'])

    def test_swept_tangent_axis_can_certify_disjoint_moving_triangle_hulls(self):
        a=np.array([[0.,0,0],[1,0,0],[0,1,0]])
        # Disjoint footprints, but rotated around Z so world AABBs overlap.
        b=a+np.array([.6,.6,0])
        rotation=trimesh.transformations.rotation_matrix(np.radians(10),[0,0,1])
        source=trimesh.Trimesh(np.vstack([a,b]),[[0,1,2],[3,4,5]],process=False);source.apply_transform(rotation)
        candidate=source.copy();candidate.vertices[:3,2]+=.8;candidate.vertices[3:,2]-=.8
        self.assertFalse(separation_guard(source,candidate)['passed'])
        refined=separation_guard(source,candidate,swept_axes=True)
        self.assertTrue(refined['passed']);self.assertGreater(refined['swept_axis_certified_pairs'],0)

    def test_failed_native_audit_cannot_be_promoted(self):
        with tempfile.TemporaryDirectory() as directory,patch('genie3d_api.surfaces.validity_v2.audit_mesh',return_value=dict(no_detected_defects=False)),patch('genie3d_api.surfaces.autocorrect.separation_guard',return_value=dict(passed=True)):
            report=qualify(self.source,self.bundle,self.binding,self.profile,self.candidate,Path(directory)/'audit')
            self.assertFalse(report['structurally_qualified']);self.assertEqual(report['choice'],'reject')

    def test_old_graph_reader_refuses_new_correction_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'intent.json';path.write_bytes(intent._json(self.candidate.receipt,intent.MAX_GRAPH_BYTES))
            with self.assertRaises(ValueError):intent.load(path,self.source,self.binding)


if __name__=='__main__':unittest.main()
