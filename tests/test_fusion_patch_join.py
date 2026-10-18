"""Distinct source features survive; mismatched joins cannot contaminate originals."""
import unittest
import numpy as np
import trimesh
from genie3d_api.fusion_patch_join import replace_surface_patch, boundary_loop, validate_seam_intersections, _simple_projection, propose_regional_join, _zipper
from unittest.mock import patch
from types import SimpleNamespace
from genie3d_api.error_formatter import ReconstructionQualityError


class PatchJoinTests(unittest.TestCase):
    def test_zipper_is_minimum_valid_strip_for_unequal_and_welded_contours(self):
        from itertools import combinations
        n,m=4,5
        outer_angle=np.linspace(0,2*np.pi,n,endpoint=False)
        inner_angle=np.linspace(0,2*np.pi,m,endpoint=False)
        vertices=np.vstack([np.c_[np.cos(outer_angle)*1.1,np.sin(outer_angle)*1.1,np.zeros(n)],
                            np.c_[np.cos(inner_angle)*.6,np.sin(inner_angle)*.6,np.zeros(m)]])
        outer=np.arange(n);normal=np.array([0.,0,1.]);edge_limit=2.
        for welded in (False,True):
            inner=np.arange(n,n+m)
            if welded:inner[0]=outer[0]
            a=np.r_[outer,outer[0]];b=np.r_[inner,inner[0]]
            def scalar_price(ids):
                if len(set(ids))<3:return 0.
                tri=vertices[list(ids)];cross=np.cross(tri[1]-tri[0],tri[2]-tri[0])
                area=np.linalg.norm(cross);lengths=np.linalg.norm(tri-np.roll(tri,1,axis=0),axis=1)
                if area<=1e-12 or cross@normal<=area*.1 or lengths.max()>edge_limit:return np.inf
                return float(np.sum(lengths**2))
            minimum=np.inf
            # Exhaust every ordered strip independently of the DP recurrence.
            for advances in combinations(range(n+m),n):
                chosen=set(advances);i=j=0;total=0.
                for step in range(n+m):
                    if step in chosen:total+=scalar_price((a[i],a[i+1],b[j]));i+=1
                    else:total+=scalar_price((a[i],b[j+1],b[j]));j+=1
                minimum=min(minimum,total)
            seam=_zipper(vertices,outer,inner,normal,1.,edge_limit)
            self.assertTrue(np.isfinite(minimum))
            self.assertAlmostEqual(sum(scalar_price(tuple(face)) for face in seam),minimum,places=10)

    def fixture(self):
        reference=trimesh.creation.box()
        for _ in range(4):
            vertices,faces=trimesh.remesh.subdivide(reference.vertices,reference.faces)
            reference=trimesh.Trimesh(vertices,faces,process=False)
        points=reference.vertices.copy()
        top=points[:,2]>.49
        # A distinct reference feature far outside the donor replacement region.
        radius=np.linalg.norm(points[:,:2]-[-.3,0],axis=1)
        points[top,2]-=.025*np.maximum(1-radius[top]/.07,0)
        reference.vertices=points
        donor=reference.copy()
        vertices=donor.vertices.copy()
        radius=np.linalg.norm(vertices[:,:2],axis=1)
        vertices[top,2]+=.04*np.maximum(1-radius[top]/.09,0)
        donor.vertices=vertices
        selected=np.flatnonzero((reference.face_normals[:,2]>.99)&
            (np.linalg.norm(reference.triangles_center[:,:2],axis=1)<.15))
        return reference,donor,selected

    def test_complementary_features_survive_exactly(self):
        reference,donor,selected=self.fixture()
        before_vertices=reference.vertices.copy()
        joined,report=replace_surface_patch(reference,donor,selected,selected)
        self.assertTrue(joined.is_watertight)
        self.assertTrue(report['exterior_unchanged'])
        self.assertTrue(report['donor_core_unchanged'])
        self.assertEqual(report['contributors'],2)
        self.assertAlmostEqual(joined.vertices[:,2].max(),.54)
        np.testing.assert_array_equal(reference.vertices,before_vertices)
        keep=np.ones(len(reference.faces),bool); keep[selected]=False
        np.testing.assert_array_equal(joined.triangles[report['face_source']==0],reference.triangles[keep])
        np.testing.assert_array_equal(joined.triangles[report['face_source']==1],donor.triangles[selected])

    def test_narrow_noncoincident_boundary_has_new_transition_only(self):
        reference,donor,selected=self.fixture()
        # Convex square footprint: radial contraction of a jagged disk can
        # leave overlapping collinear contour segments and must be rejected.
        selected=np.flatnonzero((reference.face_normals[:,2]>.99)&
            (np.abs(reference.triangles_center[:,:2]).max(1)<.12))
        donor.vertices[:,:2]*=.998
        joined,report=replace_surface_patch(reference,donor,selected,selected)
        self.assertGreater(report['transition_faces'],0)
        self.assertTrue(joined.is_watertight)
        self.assertTrue(report['exterior_unchanged'])
        self.assertTrue(report['donor_core_unchanged'])

    def test_incompatible_boundaries_reject_without_editing_inputs(self):
        reference,donor,selected=self.fixture()
        donor.apply_translation([0,0,.03])
        original=reference.vertices.copy()
        with self.assertRaisesRegex(ReconstructionQualityError,'Boundary gap'):
            replace_surface_patch(reference,donor,selected,selected)
        np.testing.assert_array_equal(reference.vertices,original)

    def test_holes_or_disconnected_patches_reject(self):
        reference,_,selected=self.fixture()
        with self.assertRaises(ReconstructionQualityError):
            boundary_loop(reference,np.r_[selected, len(reference.faces)-1])

    def test_new_crossing_or_coplanar_overlap_rejected(self):
        for points in (
            [[.2,.2,-1],[.2,.2,1],[.8,.2,0]],
            [[.1,.1,0],[.2,.1,0],[.1,.2,0]],
        ):
            with self.subTest(points=points):
                mesh=trimesh.Trimesh(vertices=[[0,0,0],[1,0,0],[0,1,0]]+points,faces=[[0,1,2],[3,4,5]],process=False)
                with self.assertRaises(ReconstructionQualityError):
                    validate_seam_intersections(mesh,1,1)

    def test_folded_projection_and_resource_pressure_reject(self):
        self.assertFalse(_simple_projection(np.array([[0,0],[8,8],[0,8],[8,0]])))
        self.assertTrue(_simple_projection(np.array([[0,0],[8,0],[8,8],[0,8]])))
        from genie3d_api.error_formatter import ReconstructionResourceError
        with patch('psutil.virtual_memory',return_value=SimpleNamespace(available=500*1024**2)):
            with self.assertRaises(ReconstructionResourceError):
                propose_regional_join([],[],None,'unused')


if __name__=='__main__': unittest.main()
