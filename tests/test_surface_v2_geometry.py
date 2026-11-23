import unittest
import numpy as np
import trimesh
from genie3d_api.surfaces.features_v2 import plane_candidates, cylinder_candidates, quadratic_target
from genie3d_api.surfaces.rebuild_v2 import circle_distance
from genie3d_api.surfaces.validity_v2 import native_audit


class GeometricRecoveryTests(unittest.TestCase):
    def test_source_normal_constraints_restore_flattened_native_curvature(self):
        import tempfile
        from pathlib import Path
        from scipy.sparse import csr_matrix,eye,vstack
        from scipy.sparse.linalg import lsmr
        from genie3d_api.surfaces.subdivision import document,build_basis,evaluate
        from genie3d_api.surfaces.detail_v2 import hermite_constraints
        points=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
        faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
        doc=document(points,faces);locations=np.array([(f,u,v) for f in range(6) for u in [.2,.4,.6,.8] for v in [.2,.4,.6,.8]])
        with tempfile.TemporaryDirectory() as temp:
            basis=build_basis(doc,locations,work_dir=Path(temp)/'basis');truth=evaluate(doc,basis)
        shape=(len(locations),len(points));du=csr_matrix((basis['du'],basis['indices'],basis['offsets']),shape=shape)
        dv=csr_matrix((basis['dv'],basis['indices'],basis['offsets']),shape=shape)
        flattened=points.copy();flattened[:,2]*=.1
        constraints=hermite_constraints(du,dv,truth['normals'],flattened,length_scale=.03)
        np.testing.assert_allclose(constraints@points.T.ravel(),0,atol=1e-12)
        self.assertGreater(np.linalg.norm(constraints@flattened.T.ravel()),.01)
        system=vstack([eye(24,format='csr')*.001,constraints],format='csr')
        rhs=np.r_[flattened.T.ravel()*.001,np.zeros(constraints.shape[0])]
        restored=lsmr(system,rhs,atol=1e-12,btol=1e-12)[0].reshape(3,8).T
        self.assertLess(np.linalg.norm(restored-points),np.linalg.norm(flattened-points)*.8)
        self.assertLess(np.linalg.norm(constraints@restored.T.ravel()),np.linalg.norm(constraints@flattened.T.ravel())*.01)

    def test_control_subdivision_preserves_the_native_limit_surface(self):
        import tempfile
        from pathlib import Path
        from genie3d_api.surfaces.subdivision import document,build_basis,evaluate
        from genie3d_api.surfaces.refine_v2 import subdivide,child_locations
        p=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]]
        f=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]];parent=document(p,f);child,_=subdivide(parent)
        locations=np.array([(fi,u,v) for fi in range(6) for u in [.15,.4,.7,.9] for v in [.15,.4,.7,.9]])
        with tempfile.TemporaryDirectory() as temp:
            a=evaluate(parent,build_basis(parent,locations,work_dir=Path(temp)/'parent'))
            b=evaluate(child,build_basis(child,child_locations(locations),work_dir=Path(temp)/'child'))
        np.testing.assert_allclose(a['positions'],b['positions'],atol=1e-10)
        np.testing.assert_allclose(a['normals'],b['normals'],atol=1e-7)

    def test_local_quad_refinement_stays_closed_with_original_controls(self):
        from genie3d_api.surfaces.subdivision import document,validate
        from genie3d_api.surfaces.refine_v2 import refine
        points=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]]
        faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
        source=document(points,faces);result,report=refine(source,[1])
        self.assertEqual(validate(result)['boundary_edges'],0);self.assertEqual(validate(result)['euler_number'],2)
        np.testing.assert_array_equal(result['points'][:8],points);self.assertLess(len(result['faces']),len(faces)*4)

    def test_source_detail_anchors_exclude_the_opposite_sheet(self):
        import tempfile
        from pathlib import Path
        from genie3d_api.surfaces.subdivision import document,build_basis
        from genie3d_api.surfaces.detail_v2 import source_anchors
        doc=document([[-2,-2,0],[2,-2,0],[2,2,0],[-2,2,0]],[[0,1,2,3]])
        front=trimesh.Trimesh([[-.3,-.3,0],[.3,-.3,0],[.3,.3,0],[-.3,.3,0]],[[0,1,2],[0,2,3]],process=False)
        back=front.copy();back.vertices[:,2]=.01;back.invert();source=trimesh.util.concatenate([front,back]);points=source.vertices.copy()
        with tempfile.TemporaryDirectory() as temp:
            basis=build_basis(doc,resolution=4,work_dir=Path(temp)/'basis')
            locations,targets,normals,score,report=source_anchors(doc,source,basis,Path(temp)/'anchors',count=256)
        self.assertGreater(report['opposite_or_unsupported'],0);self.assertGreaterEqual(len(targets),64)
        np.testing.assert_allclose(targets[:,2],0,atol=1e-12);self.assertTrue(((locations[:,1:]>=0)&(locations[:,1:]<=1)).all())
        np.testing.assert_array_equal(source.vertices,points)

    def test_unsupported_relief_is_retained_without_freeform_fairing(self):
        from genie3d_api.surfaces.features_v2 import recover_target
        source=trimesh.creation.icosphere(subdivisions=3);source.vertices*=np.array([.75,1.1,.65])
        p=source.vertices.copy();p[:,2]+=.025*np.exp(-((p[:,0]/.12)**2+((p[:,1]-.2)/.12)**2))*(p[:,2]>0)
        source.vertices=p;result,report=recover_target(source,seed=43,freeform_strength=0)
        self.assertEqual(report['features'],[]);np.testing.assert_array_equal(result.vertices,p);np.testing.assert_array_equal(source.vertices,p)

    def test_adaptive_quad_refinement_preserves_two_open_boundaries(self):
        from genie3d_api.surfaces.subdivision import document,validate
        from genie3d_api.surfaces.refine_v2 import refine
        points=[[np.cos(a),np.sin(a),z] for z in [0,.5,1] for a in np.arange(8)*np.pi/4]
        faces=[[j*8+i,j*8+(i+1)%8,(j+1)*8+(i+1)%8,(j+1)*8+i] for j in range(2) for i in range(8)]
        source=document(points,faces);result,report=refine(source,[0,7])
        np.testing.assert_array_equal(result['points'][:len(points)],points);self.assertGreater(len(result['faces']),len(faces))
        self.assertEqual(validate(source)['euler_number'],validate(result)['euler_number'])
        boundary=[edge for edge,entries in validate(result)['edges'].items() if len(entries)==1]
        components=trimesh.graph.connected_components(np.array(boundary),nodes=np.unique(boundary),min_len=1)
        self.assertEqual(len(components),2);self.assertTrue(report['source_topology_preserved'])

    def test_oriented_association_does_not_jump_to_the_opposite_thin_wall(self):
        from genie3d_api.surfaces.correspondence_v2 import OrientedTarget
        target=trimesh.Trimesh([[0,0,0],[1,0,0],[0,1,0],[0,0,.02],[1,0,.02],[0,1,.02]],[[0,1,2],[3,5,4]],process=False)
        q,d,valid,count=OrientedTarget(target).closest(np.array([[.2,.2,.019]]),np.array([[0.,0,1]]))
        self.assertTrue(valid[0]);self.assertEqual(count,1);self.assertAlmostEqual(q[0,2],0);self.assertAlmostEqual(d[0],.019)

    def test_local_trace_guides_keep_source_geometry_and_use_existing_edges(self):
        import tempfile
        from pathlib import Path
        from genie3d_api.surfaces.field_v2 import topology_guides
        source=trimesh.creation.icosphere(subdivisions=3);points=source.vertices.copy();faces=source.faces.copy()
        failed=source.copy();failed.update_faces(np.arange(len(faces))!=0)
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'failed.obj';failed.export(path);rows,report=topology_guides(source,path)
        self.assertGreater(len(rows),0);self.assertLess(report['source_area_fraction'],.03)
        self.assertEqual(report['source_geometry_displacement'],0)
        self.assertTrue(all(0<=fi<len(faces) and 0<=local<3 for _,fi,local in rows))
        np.testing.assert_array_equal(source.vertices,points);np.testing.assert_array_equal(source.faces,faces)

    def test_freeform_backtracking_prevents_new_flipped_cells(self):
        from genie3d_api.surfaces.features_v2 import orientation_safe_target
        mesh=trimesh.creation.icosphere(subdivisions=2);raw=mesh.vertices.copy();proposed=raw.copy();proposed[0]=-raw[0]*2
        result,report=orientation_safe_target(mesh,proposed)
        faces=mesh.faces
        old=np.cross(raw[faces[:,1]]-raw[faces[:,0]],raw[faces[:,2]]-raw[faces[:,0]])
        new=np.cross(result[faces[:,1]]-result[faces[:,0]],result[faces[:,2]]-result[faces[:,0]])
        self.assertTrue((np.einsum('ij,ij->i',old,new)>0).all());self.assertGreater(report['reduced_vertices'],0)
        self.assertLessEqual(np.linalg.norm(result-raw,axis=1).max(),np.linalg.norm(proposed-raw,axis=1).max())
        np.testing.assert_array_equal(mesh.vertices,raw)

    def test_field_transport_retains_tangency_when_the_first_axis_collapses(self):
        from genie3d_api.surfaces.field_v2 import tangent_directions
        result=tangent_directions(np.array([[1.,0,0]]),np.array([[0.,0,1]]),np.array([[1.,0,0]]))
        np.testing.assert_allclose(result,[[0.,1,0]])

    def test_supported_noisy_rim_uses_joint_features_within_existing_envelope(self):
        from scripts.diagnostics.surface_v2_features_verify import boss
        from genie3d_api.surfaces.features_v2 import recover_target
        mesh=boss();truth=mesh.vertices.copy();extent=max(mesh.extents)
        label=[.8*np.sin(np.pi/32),.8*np.cos(np.pi/32),-.1]
        index=int(np.linalg.norm(truth-label,axis=1).argmin())
        mesh.vertices+=np.random.default_rng(20261107).normal(0,extent*.006,(len(mesh.vertices),1))*mesh.vertex_normals
        raw=mesh.vertices.copy();target,report=recover_target(mesh,seed=20261107)
        self.assertLess(np.linalg.norm(target.vertices[index]-truth[index]),.003)
        self.assertLessEqual(np.linalg.norm(target.vertices-raw,axis=1).max(),max(mesh.extents)*.0200000001)
        np.testing.assert_array_equal(mesh.vertices,raw)

    def test_normal_supported_proposals_find_the_smaller_noisy_cap(self):
        from scripts.diagnostics.surface_v2_features_verify import boss
        mesh=boss();mesh.vertices+=np.random.default_rng(43).normal(0,max(mesh.extents)*.006,(len(mesh.vertices),1))*mesh.vertex_normals
        planes=plane_candidates(mesh.vertices,mesh.vertex_normals,max(mesh.extents),seed=43,tolerance=max(mesh.extents)*.012)
        cap=[p for p in planes if abs(p['normal'][2])>.99 and abs(-p['offset']/p['normal'][2]-1.1)<.01]
        self.assertTrue(cap,'Small supported planar cap was missed')

    def test_organic_shape_does_not_become_a_cylinder_or_planar_caps(self):
        mesh=trimesh.creation.icosphere(subdivisions=3)
        mesh.vertices*=np.array([.75,1.1,.65])
        self.assertFalse(cylinder_candidates(mesh.vertices,mesh.vertex_normals,max(mesh.extents),seed=43))
        self.assertFalse(plane_candidates(mesh.vertices,mesh.vertex_normals,max(mesh.extents),seed=43))

    def test_expanded_noisy_organic_support_is_rechecked_for_curvature(self):
        from scripts.diagnostics.surface_v2_features_verify import organic
        mesh=organic();mesh.vertices+=np.random.default_rng(20261107).normal(0,max(mesh.extents)*.006,(len(mesh.vertices),1))*mesh.vertex_normals
        self.assertFalse(plane_candidates(mesh.vertices,mesh.vertex_normals,max(mesh.extents),seed=20261107,tolerance=max(mesh.extents)*.012))

    def test_local_fit_preserves_finite_points_and_correction_envelope(self):
        mesh=trimesh.creation.icosphere(subdivisions=2)
        original=mesh.vertices.copy();mesh.vertices+=np.random.default_rng(71).normal(0,.01,original.shape)
        noisy=mesh.vertices.copy();target,_,_,_=quadratic_target(mesh,correction_fraction=.01)
        self.assertTrue(np.isfinite(target).all())
        self.assertLessEqual(np.linalg.norm(target-noisy,axis=1).max(),max(mesh.extents)*.01000000001)
        np.testing.assert_array_equal(mesh.vertices,noisy)

    def test_feature_projection_uses_radius_axis_and_plane(self):
        curve=dict(center=[1,2,3],normal=[0,0,1],radius=2)
        distance,points=circle_distance(np.array([[4.,2,4],[1,5,3]]),curve)
        np.testing.assert_allclose(points,[[3,2,3],[1,4,3]])
        np.testing.assert_allclose(distance,[np.sqrt(2),1])


class IntersectionAuditTests(unittest.TestCase):
    def test_local_fit_freeze_keeps_unrelated_detail_update(self):
        import tempfile
        from pathlib import Path
        from copy import deepcopy
        from genie3d_api.surfaces.subdivision import document,build_basis
        from genie3d_api.surfaces.collision_v2 import safe_fit_step
        points=[[-1,-1,0],[2,-1,0],[2,2,0],[-1,2,0]]
        points.extend([[x/2,y/2,1e-8] for x in range(3) for y in range(3)])
        points.extend([[3,0,0],[4,0,0],[4,1,0],[3,1,0]])
        faces=[[0,1,2,3]]
        for x in range(2):
            for y in range(2):
                a=4+x*3+y;faces.append([a,a+3,a+4,a+1])
        faces.append([13,14,15,16]);original=document(points,faces);proposed=deepcopy(original)
        proposed['points'][8][2]=-.1
        for i in range(13,17):proposed['points'][i][2]=.1
        with tempfile.TemporaryDirectory() as temp:
            basis=build_basis(original,resolution=4,work_dir=Path(temp)/'basis')
            result,report=safe_fit_step(original,proposed,basis,Path(temp)/'commit')
        self.assertEqual(report['status'],'accepted-step');self.assertGreater(report['frozen_controls'],0)
        self.assertEqual(result['points'][8],original['points'][8])
        self.assertAlmostEqual(result['points'][13][2],.1)

    def test_closed_valence_two_corner_survives_surface_triangulation(self):
        import tempfile
        from pathlib import Path
        from genie3d_api.surfaces.subdivision import document,build_basis,validate
        from genie3d_api.surfaces.validity_v2 import stitch
        points=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],[-.75,-.75,1],[0,0,1]]
        faces=[[0,3,2,1],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,9,8],[5,6,7,9],[9,7,4,8]]
        doc=document(points,faces);self.assertEqual(validate(doc)['boundary_edges'],0)
        self.assertEqual(np.count_nonzero(np.asarray(faces)==8),2)
        with tempfile.TemporaryDirectory() as temp:
            basis=build_basis(doc,resolution=4,work_dir=Path(temp)/'basis');result,_=stitch(doc,basis)
        self.assertTrue(result.is_watertight);self.assertEqual(result.euler_number,2)
        self.assertEqual(len(np.unique(np.sort(result.faces,axis=1),axis=0)),len(result.faces))

    def test_fairing_backtracks_nonlocal_contacts_without_removing_faces(self):
        import tempfile
        from pathlib import Path
        from genie3d_api.surfaces.collision_v2 import safe_fairing
        a=trimesh.creation.icosphere(subdivisions=1);a.apply_translation([-1.5,0,0])
        b=trimesh.creation.icosphere(subdivisions=1);b.apply_translation([1.5,0,0])
        source=trimesh.util.concatenate([a,b]);points=source.vertices.copy();faces=source.faces.copy()
        target=source.copy();target.vertices[len(a.vertices):,0]-=2
        with tempfile.TemporaryDirectory() as temp:
            result,report=safe_fairing(source,target,Path(temp)/'audit')
        self.assertEqual(report['status'],'passed');self.assertGreater(report['reduced_vertices'],0)
        np.testing.assert_array_equal(result.faces,faces);np.testing.assert_array_equal(source.vertices,points)

    def test_owned_worker_cleanup_includes_redirector_descendants(self):
        import subprocess,sys,psutil
        from genie3d_api.surfaces.quad_layout_v2 import terminate_tree
        code="import subprocess,sys,time; p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); print(p.pid,flush=True); time.sleep(60)"
        proc=subprocess.Popen([sys.executable,'-c',code],stdout=subprocess.PIPE,text=True,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            child=int(proc.stdout.readline());self.assertTrue(psutil.pid_exists(child))
            terminate_tree(proc);self.assertFalse(psutil.pid_exists(child));self.assertIsNotNone(proc.poll())
        finally:
            if proc.poll() is None:terminate_tree(proc)
            proc.stdout.close()

    def test_crossing_and_coplanar_distinct_triangles_are_detected(self):
        points=np.array([[-1,-1,0],[1,-1,0],[0,1,0],[0,-.5,-1],[0,-.5,1],[0,.5,0]],float)
        report=native_audit(points,[[0,1,2],[3,4,5]])
        self.assertEqual(report['self_intersecting_face_count'],2)
        points[3:]=[[-.5,-.5,0],[.5,-.5,0],[0,.5,0]]
        report=native_audit(points,[[0,1,2],[3,4,5]])
        self.assertEqual(len(report['coplanar_overlap_pairs']),1)
        self.assertFalse(report['no_detected_defects'])

    def test_legitimate_shared_edge_is_distinct_from_foldover(self):
        points=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],float)
        report=native_audit(points,[[0,1,2],[2,1,3]])
        self.assertTrue(report['no_detected_defects'])
        points[3]=[.2,.2,0]
        report=native_audit(points,[[0,1,2],[2,1,3]])
        self.assertEqual(len(report['shared_edge_foldover_pairs']),1)
        self.assertFalse(report['no_detected_defects'])


if __name__=='__main__':unittest.main()
