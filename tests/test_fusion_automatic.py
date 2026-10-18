"""Automatic complementary reconstruction and input invariants, no inference."""
from pathlib import Path
import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
import trimesh
from tests.test_fusion_assembly import AssemblyTests
from genie3d_api.fusion_automatic import build_automatic, _coherent_owners, CompactSurface, _disk_regions, _free_space_setup, _observed_free_space, _source_scores, rejoin_from_spec, _owners_at, _stable_ownership, _near_polygon
from genie3d_api.fusion_patch_join import boundary_loop
from genie3d_api.fusion_evidence import EvidenceBundle, compute_support, render_depth
from genie3d_api.error_formatter import ReconstructionResourceError


class AutomaticTests(unittest.TestCase):
    def test_truncated_region_generator_releases_source_before_next_load(self):
        import weakref
        from genie3d_api.fusion_automatic import _insert_cores
        from genie3d_api.error_formatter import ReconstructionQualityError
        references=[]
        class Sources:
            def __getitem__(self,index):
                if index:self_test.assertIsNone(references[-1]())
                mesh=trimesh.creation.box()
                for _ in range(2):
                    vertices,faces=trimesh.remesh.subdivide(mesh.vertices,mesh.faces)
                    mesh=trimesh.Trimesh(vertices,faces,process=False)
                references.append(weakref.ref(mesh));return mesh
        def endless_regions(mesh,*args,**kwargs):
            while True:yield np.arange(12)
        def reject_boundary(*args):raise ReconstructionQualityError('not a disk')
        self_test=self
        k=np.array([[4.,0,4],[0,4.,4],[0,0,1.]])
        e=np.eye(4);e[2,3]=2
        evidence=EvidenceBundle(np.ones((2,8,8)),np.stack([k,k]),np.stack([e,e]),
            np.ones((2,8,8)),np.ones((2,8,8),bool),['first','second'])
        with patch('genie3d_api.fusion_automatic._reserve'), \
             patch('genie3d_api.fusion_automatic._source_scores',new=lambda mesh,*args:np.ones(len(mesh.faces))), \
             patch('genie3d_api.fusion_automatic._stable_ownership',new=lambda points,*args:np.ones(len(points),bool)), \
             patch('genie3d_api.fusion_automatic._disk_regions',new=endless_regions), \
             patch('genie3d_api.fusion_automatic.boundary_loop',new=reject_boundary):
            _insert_cores(trimesh.creation.box(),Sources(),[0,1],evidence,np.zeros((1,1,1),int),
                          (2,2,2),np.zeros(3),.01,1,lambda:None)
        self.assertIsNone(references[-1]())

    def test_pruned_collar_predicate_matches_all_segments_with_uneven_edges(self):
        rng=np.random.default_rng(51)
        angles=np.sort(rng.uniform(0,2*np.pi,73));radius=rng.uniform(.3,1.,73)
        boundary=np.c_[np.cos(angles)*radius,np.sin(angles)*radius]
        boundary=np.vstack([boundary,boundary[-1]])
        points=rng.uniform(-1.5,1.5,(2000,2));margin=.02
        segments=np.roll(boundary,-1,axis=0)-boundary
        squared=np.maximum(np.sum(segments**2,axis=1),1e-18)
        difference=points[:,None]-boundary[None]
        along=np.clip(np.sum(difference*segments[None],axis=2)/squared,0,1)
        expected=np.sum((difference-along[...,None]*segments[None])**2,axis=2).min(1)<=margin**2
        np.testing.assert_array_equal(_near_polygon(points,boundary,margin),expected)

    def test_collar_midpoint_pruning_does_not_miss_middle_of_long_edge(self):
        boundary=np.array([[-2.,-.1],[2.,-.1],[2.,.1],[-2.,.1]])
        points=np.array([[0,.15],[0,.25],[np.nan,0],[np.inf,0]])
        np.testing.assert_array_equal(_near_polygon(points,boundary,.06),[True,False,False,False])

    def test_noisy_photo_costs_do_not_turn_a_planar_core_into_a_sliver(self):
        size=40
        yy,xx=np.meshgrid(np.linspace(0,1,size+1),np.linspace(0,1,size+1),indexing='ij')
        vertices=np.c_[xx.ravel(),yy.ravel(),np.zeros(xx.size)]
        faces=[]
        for y in range(size):
            for x in range(size):
                a=y*(size+1)+x;b=a+1;c=b+size+1;d=a+size+1
                faces.extend([[a,b,c],[a,c,d]])
        mesh=trimesh.Trimesh(vertices,faces,process=False)
        scores=np.random.default_rng(42).uniform(.1,1,len(faces))
        regions=list(_disk_regions(mesh,np.ones(len(faces),bool),scores,lambda:None,attempt_budget=1))
        self.assertEqual(len(regions),1)
        self.assertEqual(len(regions[0]),len(faces))
        self.assertEqual(len(boundary_loop(mesh,regions[0])),size*4)
        np.testing.assert_array_equal(mesh.vertices,vertices)

    def test_region_growth_reads_immutable_geometry_arrays_once(self):
        mesh=trimesh.creation.annulus(r_min=.3,r_max=1.,height=.1,sections=24)
        access=dict(faces=0,centers=0)
        class CountedSource:
            face_adjacency=mesh.face_adjacency
            @property
            def faces(self):access['faces']+=1;return mesh.faces
            @property
            def triangles_center(self):access['centers']+=1;return mesh.triangles_center
        regions=list(_disk_regions(CountedSource(),np.ones(len(mesh.faces),bool),np.ones(len(mesh.faces)),lambda:None))
        self.assertTrue(regions)
        self.assertEqual(access,dict(faces=1,centers=1))

    def test_core_ownership_matches_floor_field_and_avoids_transition(self):
        labels=np.array([0,1]).reshape(2,1,1)
        shape=(10,1,1);origin=np.zeros(3)
        points=np.array([[4.7,0,0],[1.,0,0]])
        np.testing.assert_array_equal(_owners_at(points,labels,shape,origin,1.,5),[0,0])
        np.testing.assert_array_equal(_stable_ownership(points,0,labels,shape,origin,1.,5),[False,True])

    def test_replay_rejects_changed_input_before_geometry(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder);source=directory/'source';source.mkdir()
            payload=source/'input.npz';payload.write_bytes(b'original geometry')
            digest=hashlib.sha256(payload.read_bytes()).hexdigest()
            spec=directory/'replay.json'
            spec.write_text(json.dumps(dict(input_directory=str(source),input_sha256={'input.npz':digest})))
            payload.write_bytes(b'changed geometry')
            with patch('genie3d_api.fusion_automatic._insert_cores',side_effect=AssertionError('must not join')):
                with self.assertRaisesRegex(ValueError,'Replay input changed'):
                    rejoin_from_spec(spec)

    def test_hidden_surface_cannot_receive_its_conditioning_photo_ownership(self):
        first=trimesh.creation.box();hidden=first.copy();hidden.apply_translation([0,0,.025])
        mesh=trimesh.util.concatenate([first,hidden])
        k=np.array([[40.,0,32],[0,40.,32],[0,0,1]])
        e=np.eye(4);e[2,3]=2
        depth=render_depth(first,k,e,(64,64))[None]
        evidence=EvidenceBundle(depth,k[None],e[None],np.ones_like(depth),depth>0,['photo'])
        scores=_source_scores(mesh,0,evidence,.001,lambda:None)
        front=first.face_normals[:,2]<-.9
        self.assertTrue(np.any(scores[:len(first.faces)][front]>0))
        self.assertTrue(np.all(scores[len(first.faces):][front]==0))

    def test_photographic_free_space_requires_independent_non_generated_evidence(self):
        depth=np.full((2,16,16),2.,np.float32)
        k=np.array([[8.,0,8],[0,8.,8],[0,0,1]])
        evidence=EvidenceBundle(depth,np.stack([k]*2),np.stack([np.eye(4)]*2),
            np.ones_like(depth),np.ones_like(depth,dtype=bool),['a','b'])
        points=np.array([[0,0,1.],[0,0,2.5]])
        np.testing.assert_array_equal(_observed_free_space(points,evidence,.01,_free_space_setup(evidence)),[True,False])
        evidence.source_ids=['same','same']
        self.assertFalse(_observed_free_space(points,evidence,.01,_free_space_setup(evidence)).any())
        evidence.source_ids=['a','b'];evidence.prior_assisted=[True,True]
        self.assertFalse(_observed_free_space(points,evidence,.01,_free_space_setup(evidence)).any())

    def test_holed_surface_is_partitioned_without_filling_its_opening(self):
        mesh=trimesh.creation.annulus(r_min=.25,r_max=.5,height=.1,sections=32)
        eligible=mesh.face_normals[:,2]>.9
        originals=mesh.vertices.copy()
        regions=list(_disk_regions(mesh,eligible,np.ones(len(mesh.faces)),lambda:None))
        self.assertTrue(regions)
        for selected in regions:
            self.assertTrue(eligible[selected].all())
            self.assertGreaterEqual(len(boundary_loop(mesh,selected)),3)
        np.testing.assert_array_equal(mesh.vertices,originals)

    def test_degenerate_query_faces_do_not_poison_distance_or_original_indices(self):
        box=trimesh.creation.box()
        mesh=trimesh.Trimesh(box.vertices,np.vstack([[0,0,0],box.faces]),process=False)
        original=mesh.faces.copy()
        field=CompactSurface(mesh)
        distance,indices=field._sample_exact(np.array([[0,0,.6],[.6,0,0],[0,0,0]]))
        self.assertEqual(field.excluded_query_faces,1)
        self.assertTrue(np.isfinite(distance).all())
        self.assertTrue(np.all(indices>=1))
        np.testing.assert_array_equal(mesh.faces,original)

    def test_complementary_features_and_original_cores(self):
        meshes,evidence=AssemblyTests().fixture()
        with tempfile.TemporaryDirectory() as folder, patch('psutil.virtual_memory',return_value=SimpleNamespace(available=4*1024**3)):
            result,report=build_automatic(meshes,[0,1],evidence,folder,128)
            self.assertGreater(result.bounds[1,2],.6)
            self.assertLess(result.bounds[0,2],-.6)
            self.assertTrue(result.is_watertight)
            self.assertTrue(report['accepted'],report['core_rejections'])
            self.assertEqual(report['contributors'],2)
            self.assertTrue(all(r['donor_core_unchanged'] for r in report['original_cores']))
            self.assertTrue((Path(folder)/'automatic-provenance.npz').is_file())
            with np.load(Path(folder)/'automatic-provenance.npz') as provenance:
                for number,identity in enumerate(provenance['source_ids']):
                    photo=evidence.source_ids.index(str(identity))
                    selected=provenance['source']==number
                    self.assertTrue(selected.any())
                    np.testing.assert_array_equal(result.triangles[selected],
                        meshes[photo].triangles[provenance['original_face'][selected]])

    def test_order_and_duplicate_sources_do_not_change_fields(self):
        meshes,evidence=AssemblyTests().fixture()
        with tempfile.TemporaryDirectory() as folder, patch('psutil.virtual_memory',return_value=SimpleNamespace(available=4*1024**3)):
            outputs=[]
            for name,surfaces,indices in [('forward',meshes,[0,1]),
                    ('reverse',meshes[::-1],[1,0]),('duplicate',[meshes[1],meshes[0],meshes[0]],[1,0,0])]:
                directory=Path(folder)/name
                result,report=build_automatic(surfaces,indices,evidence,directory,32)
                with np.load(directory/'coherent-ownership.npz') as ownership:
                    outputs.append((result.vertices.copy(),result.faces.copy(),ownership['labels'].copy(),report['source_ids']))
            for actual in outputs[1:]:
                for expected,value in zip(outputs[0][:3],actual[:3]):
                    np.testing.assert_array_equal(expected,value)
                self.assertEqual(outputs[0][3],actual[3])

    def test_four_and_twenty_views_on_distinct_shapes(self):
        # Synthetic camera/evidence acceptance, not a twenty-photo GPU claim.
        for count,shape in [(4,trimesh.creation.box(extents=(.6,.9,1.1))),
                            (20,trimesh.creation.icosphere(subdivisions=2,radius=.5))]:
            k=np.array([[40.,0,32],[0,40.,32],[0,0,1]])
            cameras=[]
            for angle in np.linspace(0,2*np.pi,count,endpoint=False):
                e=np.eye(4); c,s=np.cos(angle),np.sin(angle)
                e[:3,:3]=[[c,0,s],[0,1,0],[-s,0,c]];e[2,3]=2
                cameras.append(e)
            depth=np.stack([render_depth(shape,k,e,(64,64)) for e in cameras])
            evidence=compute_support(EvidenceBundle(depth,np.stack([k]*count),np.stack(cameras),
                np.ones_like(depth),depth>0,[f'photo-{i:02}' for i in range(count)]))
            with tempfile.TemporaryDirectory() as folder, patch('psutil.virtual_memory',return_value=SimpleNamespace(available=4*1024**3)):
                result,report=build_automatic([shape.copy(),shape.copy()],[0,count//2],evidence,folder,32)
                self.assertTrue(result.is_watertight)
                self.assertTrue(np.isfinite(result.vertices).all())
                self.assertEqual(report['resolution'],32)
                np.testing.assert_allclose(result.bounds,shape.bounds,atol=max(shape.extents)*.08)

    def test_coherent_ties_follow_stable_source_order_and_no_quotas(self):
        distances=np.zeros((2,4,4,4),np.float32)
        quality=np.stack([np.ones((4,4,4)),np.full((4,4,4),.1)])
        owners,_=_coherent_owners(distances,quality,.01,1,lambda:None)
        self.assertTrue(np.all(owners==0))

    def test_resource_failure_precedes_geometry(self):
        with patch('psutil.virtual_memory',return_value=SimpleNamespace(available=500*1024**2)):
            with self.assertRaises(ReconstructionResourceError):
                build_automatic([],[],SimpleNamespace(validate=lambda:None),'unused',256)


if __name__=='__main__':unittest.main()
