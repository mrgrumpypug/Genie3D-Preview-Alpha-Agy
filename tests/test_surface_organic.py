"""General annotated-body behavior on portable synthetic organic geometry."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces import intent,organic_v3
from genie3d_api.surfaces.analysis_v3 import analyze,AnalysisConfig,geometry_hash
from genie3d_api.surfaces.autocorrect import digest


class OrganicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads(Path('docs/agent/SURFACE_V3_STAGE4_PROFILE.json').read_text())
        cls.truth=trimesh.creation.icosphere(subdivisions=5);p=cls.truth.vertices.copy()
        cls.truth.vertices=p*np.array([.7,1.1,.8])*(1+.05*np.sin(p[:,0,None]*3)*np.cos(p[:,2,None]*2))
        cls.source=cls.truth.copy();q=cls.truth.vertices
        allowed=(q[:,1]>-.4)&(q[:,1]<.4)&(q[:,2]>.25)
        rng=np.random.default_rng(43);ids=np.flatnonzero(allowed)
        cls.source.vertices[ids]+=rng.normal(0,max(cls.source.extents)*.0001,(len(ids),1))*cls.source.vertex_normals[ids]
        cls.binding=intent.source_reference(cls.source)
        # Explicit physical scale for this unit mesh; actual panda uses frozen Stage1 configuration.
        config=replace(AnalysisConfig(),spatial_radii=(.05,.1),detector_samples=256,descriptor_samples=128)
        cls.analysis=analyze(cls.source,config);cls.bundle=intent.from_analysis(cls.analysis,cls.source,cls.binding)
        cls.annotations=organic_v3.annotation(cls.source,ids.tolist(),np.flatnonzero(~allowed).tolist(),provenance='synthetic explicit body annotation')
        cls.candidate=organic_v3.propose(cls.source,cls.bundle,cls.binding,cls.annotations,cls.profile)
        cls.mls_profile=json.loads(Path('docs/agent/SURFACE_V3_STAGE4B_PROFILE.json').read_text())
        # Physical neighborhood adapted to this much coarser portable unit mesh.
        cls.mls_profile['solver']['radius_extent_fraction']=.08
        cls.mls_candidate=organic_v3.propose(cls.source,cls.bundle,cls.binding,cls.annotations,cls.mls_profile)

    def test_annotation_assisted_candidate_improves_known_added_noise_without_moving_exterior(self):
        c=self.candidate;self.assertEqual(c.receipt['choice'],'proposal')
        core=c.receipt['core_vertices'];self.assertGreater(len(core),64)
        before=np.sqrt(np.mean(np.sum((self.source.vertices[core]-self.truth.vertices[core])**2,axis=1)))
        after=np.sqrt(np.mean(np.sum((c.mesh.vertices[core]-self.truth.vertices[core])**2,axis=1)))
        self.assertLess(after,before)
        protected=self.annotations['protected_vertices'];np.testing.assert_array_equal(c.mesh.vertices[protected],self.source.vertices[protected])
        risk=self.analysis['protected_vertices'];np.testing.assert_array_equal(c.mesh.vertices[risk],self.source.vertices[risk])
        np.testing.assert_array_equal(c.mesh.faces,self.source.faces)

    def test_source_and_graph_are_immutable_and_replay_is_deterministic(self):
        identity=geometry_hash(self.source.vertices,self.source.faces);g=digest(self.bundle.graph);a=digest(self.annotations)
        c=organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,self.profile)
        self.assertEqual(c.receipt,self.candidate.receipt);np.testing.assert_array_equal(c.mesh.vertices,self.candidate.mesh.vertices)
        self.assertEqual(identity,geometry_hash(self.source.vertices,self.source.faces));self.assertEqual(g,digest(self.bundle.graph));self.assertEqual(a,digest(self.annotations))

    def test_stale_annotation_source_and_parent_graph_reject(self):
        ann=copy.deepcopy(self.annotations);ann['source_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'stale region'):organic_v3.propose(self.source,self.bundle,self.binding,ann,self.profile)
        source=self.source.copy();source.vertices[0,0]+=.01
        with self.assertRaisesRegex(ValueError,'stale source'):organic_v3.propose(source,self.bundle,self.binding,self.annotations,self.profile)

    def test_annotation_overlap_bad_indices_version_and_unknown_fields_reject(self):
        for mutate in (lambda a:a['allowed_vertices'].__setitem__(0,True),lambda a:a['allowed_vertices'].reverse(),
                       lambda a:a['protected_vertices'].append(len(self.source.vertices)),lambda a:a.__setitem__('version',True),
                       lambda a:a.__setitem__('permission',True),lambda a:a['protected_vertices'].append(a['allowed_vertices'][0])):
            ann=copy.deepcopy(self.annotations);mutate(ann)
            with self.assertRaises(ValueError):organic_v3.validate_annotation(ann,self.source)

    def test_empty_permission_and_whole_source_lock_preserve(self):
        ann=organic_v3.annotation(self.source,[],list(range(len(self.source.vertices))),provenance='complete lock')
        c=organic_v3.propose(self.source,self.bundle,self.binding,ann,self.profile)
        self.assertEqual(c.receipt['choice'],'preserve');np.testing.assert_array_equal(c.mesh.vertices,self.source.vertices)

    def test_graph_hard_lock_and_explicit_rejection_take_precedence_over_annotation(self):
        graph=copy.deepcopy(self.bundle)
        graph.graph['constraints'].append(dict(id='whole-source-lock',kind='preserve-source',target='region-source',hard=True,priority=1000,
            author='explicit-source-lock',residual='position-minus-source',units='source-local',tolerance=dict(value=0,provenance='exact-source-index'),vertex=None,position=None))
        self.assertEqual(organic_v3.propose(self.source,graph,self.binding,self.annotations,self.profile).receipt['choice'],'preserve')
        graph=copy.deepcopy(self.bundle);next(d for d in graph.graph['decisions'] if d['region']=='region-source')['choice']='reject'
        self.assertEqual(organic_v3.propose(self.source,graph,self.binding,self.annotations,self.profile).receipt['choice'],'preserve')

    def test_non_source_hard_pin_is_rejected_instead_of_ignored(self):
        graph=copy.deepcopy(self.bundle);vertex=int(self.annotations['protected_vertices'][0])
        graph.graph['constraints'].append(dict(id='conflicting-position',kind='fixed-position',target='region-source',hard=True,priority=1000,
            author='explicit-pin',residual='position-minus-target',units='source-local',tolerance=dict(value=0,provenance='exact-source-index'),vertex=vertex,position=(self.source.vertices[vertex]+.1).tolist()))
        with self.assertRaises(ValueError):organic_v3.propose(self.source,graph,self.binding,self.annotations,self.profile)

    def test_an_interior_source_pin_stays_exact_without_eroding_the_whole_region(self):
        graph=copy.deepcopy(self.bundle);vertex=int(self.candidate.receipt['core_vertices'][len(self.candidate.receipt['core_vertices'])//2])
        graph.graph['constraints'].append(dict(id='one-interior-pin',kind='fixed-position',target='region-source',hard=True,priority=1000,
            author='explicit-source-pin',residual='position-minus-target',units='source-local',tolerance=dict(value=0,provenance='exact-source-index'),vertex=vertex,position=self.source.vertices[vertex].tolist()))
        c=organic_v3.propose(self.source,graph,self.binding,self.annotations,self.profile)
        self.assertEqual(c.receipt['choice'],'proposal');np.testing.assert_array_equal(c.mesh.vertices[vertex],self.source.vertices[vertex])
        self.assertGreater(len(c.receipt['core_vertices']),len(self.candidate.receipt['core_vertices'])*.9)

    def test_profile_movement_budget_rejects_instead_of_clamping(self):
        profile=copy.deepcopy(self.profile);profile['selection']['maximum_movement_extent_fraction']=1e-12
        c=organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,profile)
        self.assertEqual(c.receipt['choice'],'preserve');np.testing.assert_array_equal(c.mesh.vertices,self.source.vertices)

    def test_zero_reported_ram_does_not_change_candidate_or_quality(self):
        for profile,expected in ((self.profile,self.candidate),(self.mls_profile,self.mls_candidate)):
            with patch('psutil.virtual_memory',return_value=SimpleNamespace(available=0)):
                c=organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,profile)
            self.assertEqual(c.receipt,expected.receipt);np.testing.assert_array_equal(c.mesh.vertices,expected.mesh.vertices)

    def test_cancel_and_actual_allocator_failure_leave_source_unchanged(self):
        identity=geometry_hash(self.source.vertices,self.source.faces)
        def cancel():raise RuntimeError('explicit cancellation')
        with self.assertRaisesRegex(RuntimeError,'cancellation'):organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,self.profile,check_cancel=cancel)
        with patch('genie3d_api.surfaces.organic_v3.coo_matrix',side_effect=MemoryError('actual allocation')),self.assertRaises(MemoryError):
            organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,self.profile)
        self.assertEqual(identity,geometry_hash(self.source.vertices,self.source.faces))

    def test_receipt_or_geometry_tampering_cannot_reach_native_approval(self):
        for kind in ('receipt','geometry'):
            c=copy.deepcopy(self.candidate)
            if kind=='receipt':c.receipt['annotation_sha256']='0'*64
            else:c.mesh.vertices[0,0]+=.001
            with tempfile.TemporaryDirectory() as directory,self.assertRaisesRegex(ValueError,'does not match'):
                organic_v3.qualify(self.source,self.bundle,self.binding,self.annotations,self.profile,c,Path(directory)/'audit')

    def test_any_failed_whole_assembly_audit_forces_rejection(self):
        with tempfile.TemporaryDirectory() as directory,patch('genie3d_api.surfaces.validity_v2.audit_mesh',return_value=dict(no_detected_defects=False)):
            r=organic_v3.qualify(self.source,self.bundle,self.binding,self.annotations,self.profile,self.candidate,Path(directory)/'audit')
            self.assertEqual(r['choice'],'reject');self.assertFalse(r['structurally_qualified'])

    def test_annotation_json_roundtrip_and_old_graph_reader_refusal(self):
        ann=json.loads(intent._json(self.annotations,intent.MAX_GRAPH_BYTES));organic_v3.validate_annotation(ann,self.source)
        self.assertEqual(ann,self.annotations)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'intent.json';path.write_bytes(intent._json(self.candidate.receipt,intent.MAX_GRAPH_BYTES))
            with self.assertRaises(ValueError):intent.load(path,self.source,self.binding)

    def test_same_endpoint_normal_can_hide_midpath_triangle_collapse(self):
        source=trimesh.Trimesh([[0.,0,0],[1,0,0],[0,1,0]],[[0,1,2]],process=False)
        candidate=source.copy();candidate.vertices[1:]*=-1
        self.assertGreater(float(source.face_normals[0]@candidate.face_normals[0]),.99)
        self.assertFalse(organic_v3.orientation_path(source,candidate)['passed'])

    def test_quadratic_solver_reduces_known_noise_preserving_all_pins_and_orientation(self):
        c=self.mls_candidate;self.assertEqual(c.receipt['choice'],'proposal')
        ids=self.candidate.receipt['core_vertices']
        before=np.linalg.norm(self.source.vertices[ids]-self.truth.vertices[ids],axis=1)
        after=np.linalg.norm(c.mesh.vertices[ids]-self.truth.vertices[ids],axis=1)
        self.assertLess(np.mean(after**2),np.mean(before**2))
        for ids in (self.annotations['protected_vertices'],self.analysis['protected_vertices']):
            np.testing.assert_array_equal(c.mesh.vertices[ids],self.source.vertices[ids])
        self.assertTrue(organic_v3.orientation_path(self.source,c.mesh)['passed'])
        copy_source=trimesh.Trimesh(self.source.vertices.astype(np.float32).astype(float),self.source.faces,process=False)
        copy_candidate=trimesh.Trimesh(c.mesh.vertices.astype(np.float32).astype(float),c.mesh.faces,process=False)
        self.assertTrue(organic_v3.orientation_path(copy_source,copy_candidate)['passed'])
        replay=organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,self.mls_profile)
        self.assertEqual(replay.receipt,c.receipt)

    def test_local_orientation_backtracking_keeps_anchor_and_avoids_midpath_collapse(self):
        source=trimesh.Trimesh([[0.,0,0],[1,0,0],[0,1,0]],[[0,1,2]],process=False)
        target=source.vertices.copy();target[1:]*=-1
        result,report=organic_v3.constrain_orientation(source,target,8)
        self.assertTrue(report['passed']);self.assertGreater(report['adjusted_vertices'],0)
        np.testing.assert_array_equal(result[0],source.vertices[0])
        candidate=trimesh.Trimesh(result,source.faces,process=False)
        self.assertTrue(organic_v3.orientation_path(source,candidate)['passed'])
        self.assertGreater(np.linalg.norm(result-source.vertices),0)

    def test_float32_unrepresentable_source_cannot_be_made_safe_by_canonical_only_checks(self):
        source=trimesh.Trimesh([[1e9,0,0],[1e9+1,0,0],[1e9,1,0]],[[0,1,2]],process=False)
        target=source.vertices.copy();target[2,1]+=.1
        result,report=organic_v3.constrain_orientation(source,target,3)
        self.assertFalse(report['passed']);self.assertTrue(report['source_fallback'])
        np.testing.assert_array_equal(result,source.vertices)

    def test_nearby_other_component_cannot_contaminate_local_height_fit(self):
        from scipy.sparse import coo_matrix
        size=41;xy=np.stack(np.meshgrid(np.arange(size)*.01,np.arange(size)*.01),axis=-1).reshape(-1,2)
        sheet=np.column_stack([xy,np.zeros(len(xy))]);faces=[]
        for row in range(size-1):
            for col in range(size-1):
                i=row*size+col;faces.extend([[i,i+1,i+size],[i+1,i+size+1,i+size]])
        points=np.vstack([sheet,sheet+[0,0,.001]]);faces=np.asarray(faces)
        source=trimesh.Trimesh(points,np.vstack([faces,faces+len(sheet)]),process=False)
        edges=source.edges_unique;rows=np.r_[edges[:,0],edges[:,1]];cols=np.r_[edges[:,1],edges[:,0]]
        adjacency=coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(len(points),len(points))).tocsr()
        weights=np.zeros(len(points));weights[[20*size+20,len(sheet)+20*size+20]]=1
        solver=copy.deepcopy(self.mls_profile['solver']);solver['radius_extent_fraction']=.1
        target,report=organic_v3._quadratic_fit(source,dict(average=adjacency,weights=weights),solver,lambda:None)
        self.assertEqual(report['fitted_vertices'],2);np.testing.assert_allclose(target,points,atol=1e-14)

    def test_insufficient_local_fit_support_preserves_instead_of_inventing_motion(self):
        profile=copy.deepcopy(self.mls_profile);profile['solver']['radius_extent_fraction']=1e-5
        c=organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,profile)
        self.assertEqual(c.receipt['choice'],'preserve');self.assertGreater(c.receipt['solver']['unsupported_vertices'],0)
        np.testing.assert_array_equal(c.mesh.vertices,self.source.vertices)

    def test_quadratic_solver_validates_configuration_and_propagates_actual_allocation_failure(self):
        for key,value in [('method','unknown'),('neighbors',True),('maximum_prediction_sigma',float('nan')),('unexpected',1)]:
            profile=copy.deepcopy(self.mls_profile);profile['solver'][key]=value
            with self.assertRaises(ValueError):organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,profile)
        with patch('genie3d_api.surfaces.organic_v3.cKDTree',side_effect=MemoryError('actual fit allocation')),self.assertRaises(MemoryError):
            organic_v3.propose(self.source,self.bundle,self.binding,self.annotations,self.mls_profile)


if __name__=='__main__':unittest.main()
