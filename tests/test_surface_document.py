import copy
import unittest
import tempfile
from pathlib import Path
import numpy as np
import trimesh

from genie3d_api.surfaces.document import validate,tessellate,apply_edit,load_mesh,evaluate,capture_controls,retain_controls,METADATA_KEY
from genie3d_api.surfaces.reconstruction import analytic,analytic_document,options
from genie3d_api.surfaces.runtime import capabilities


class SurfaceDocumentTests(unittest.TestCase):
    def test_node_scale_applies_inverse_transpose_to_preserved_normals(self):
        normal=np.array([.2,.3,1.]);normal/=np.linalg.norm(normal)
        source=trimesh.Trimesh([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],vertex_normals=np.tile(normal,(3,1)),process=False)
        matrix=np.diag([2.,.5,1.,1.]);scene=trimesh.Scene();scene.add_geometry(source,transform=matrix)
        loaded=load_mesh(scene.export(file_type='glb'));expected=normal/np.diag(matrix)[:3];expected/=np.linalg.norm(expected)
        np.testing.assert_allclose(loaded.vertex_normals,np.tile(expected,(3,1)),atol=1e-7)

    def test_glb_readback_preserves_explicit_surface_normals(self):
        points=[[0,0,0],[1,0,0],[1,1,0],[0,1,0]];faces=[[0,1,2],[0,2,3]]
        normals=np.array([[0,0,1],[.2,0,1],[.2,.2,1],[0,.2,1]],float)
        normals/=np.linalg.norm(normals,axis=1)[:,None]
        source=trimesh.Trimesh(points,faces,vertex_normals=normals,process=False)
        for parts in (1,2):
            scene=trimesh.Scene()
            for i in range(parts):
                matrix=np.eye(4);matrix[0,3]=i*3
                scene.add_geometry(source,node_name=f'part-{i}',geom_name=f'geometry-{i}',transform=matrix)
            loaded=load_mesh(scene.export(file_type='glb'))
            for i in range(parts):
                ids=np.flatnonzero((loaded.vertices[:,0]>=i*3)&(loaded.vertices[:,0]<=i*3+1))
                np.testing.assert_allclose(loaded.vertex_normals[ids],normals,atol=1e-7)

    def sphere(self):
        return analytic_document({'kind':'sphere','center':[0,0,0],'radius':1.})

    def test_exact_rational_sphere_is_closed_and_preserves_controls_through_glb(self):
        doc=self.sphere()
        mesh=tessellate(doc,8)
        self.assertTrue(mesh.is_volume)
        self.assertTrue(mesh.is_watertight)
        np.testing.assert_allclose(np.linalg.norm(mesh.vertices,axis=1),1,atol=1e-12)
        loaded=load_mesh(mesh.export(file_type='glb'))
        self.assertEqual(loaded.metadata[METADATA_KEY],doc)
        np.testing.assert_allclose(tessellate(loaded.metadata[METADATA_KEY],8).vertices,mesh.vertices)

    def test_two_patch_closed_lens_does_not_gain_nonmanifold_diagonal_edges(self):
        from genie3d_api.surfaces.reconstruction import document
        doc=document();shared={}
        for side in (1,-1):
            grid=[]
            for i in range(4):
                row=[]
                for j in range(4):
                    boundary=i in (0,3) or j in (0,3)
                    key=(i,j) if boundary else (side,i,j)
                    if key not in shared:
                        shared[key]=len(doc['points']);doc['points'].append([i/3,j/3,0 if boundary else side*.5])
                    row.append(shared[key])
                grid.append(row)
            doc['patches'].append({'id':str(side),'controls':grid,'weights':[[1]*4 for _ in range(4)],
                'knots_u':[0]*4+[1]*4,'knots_v':[0]*4+[1]*4,'orientation':side})
        mesh=tessellate(doc)
        self.assertEqual(mesh.euler_number,2)
        self.assertTrue(mesh.is_volume)
        self.assertTrue(mesh.is_watertight)
        self.assertTrue((np.bincount(mesh.edges_unique_inverse)==2).all())

    def test_exact_cylinder_caps_and_radius_edit(self):
        doc=analytic_document({'kind':'cylinder','center':[0,0,0],'axis':[0,0,1],
                               'radius':1.,'low':-1.,'high':1.})
        mesh=tessellate(doc,8)
        self.assertTrue(mesh.is_volume)
        self.assertTrue(mesh.is_watertight)
        revised=apply_edit(doc,{'kind':'radius','feature':'feature-0','radius':2.},0)
        result=tessellate(revised,8)
        np.testing.assert_allclose(result.extents,[4,4,2],atol=1e-10)
        self.assertEqual(doc['revision'],0)
        self.assertEqual(revised['revision'],1)

    def test_pin_stale_and_invalid_edits_are_transactional(self):
        doc=self.sphere();before=copy.deepcopy(doc)
        pinned=apply_edit(doc,{'kind':'pin','ids':[0]},0)
        with self.assertRaisesRegex(ValueError,'pinned'):
            apply_edit(pinned,{'kind':'move','ids':[0],'value':[1,0,0]},1)
        with self.assertRaisesRegex(ValueError,'revision'):
            apply_edit(pinned,{'kind':'pin','ids':[1]},0)
        with self.assertRaises(ValueError):apply_edit(doc,{'kind':'move','ids':[0],'value':[float('nan'),0,0]},0)
        self.assertEqual(doc,before)

    def test_invalid_knots_weights_and_references_rejected(self):
        for action in [lambda d:d['patches'][0]['weights'][0].__setitem__(0,0),
                       lambda d:d['patches'][0]['controls'][0].__setitem__(0,9999),
                       lambda d:d['patches'][0]['knots_u'].__setitem__(2,-1)]:
            doc=self.sphere();action(doc)
            with self.assertRaises(ValueError):validate(doc)

    def test_recognition_and_options(self):
        self.assertEqual(analytic(trimesh.creation.icosphere(subdivisions=2))['kind'],'sphere')
        self.assertEqual(analytic(trimesh.creation.cylinder(radius=.5,height=2,sections=64))['kind'],'cylinder')
        self.assertIsNone(analytic(trimesh.creation.box()))
        for value in [{'strength':-1},{'detail':float('inf')},{'unknown':1},[],False]:
            with self.assertRaises(ValueError):options(value)

    def test_refinement_preserves_exact_geometry_seams_and_history(self):
        original=self.sphere()
        refined=apply_edit(original,{'kind':'refine'},0)
        parameters=np.random.default_rng(7).random((77,2))
        for before,after in zip(original['patches'],refined['patches']):
            np.testing.assert_allclose(evaluate(before,original['points'],parameters),evaluate(after,refined['points'],parameters),atol=2e-15)
        self.assertTrue(tessellate(refined).is_volume)
        restored=apply_edit(refined,{'kind':'restore','state':original},1)
        self.assertEqual(restored['revision'],2)
        self.assertEqual(restored['points'],original['points'])

    @unittest.skipUnless(capabilities()['available'],'Build the qualified native precision worker for this check')
    def test_precision_uses_native_solver_and_conflicting_pins_do_not_commit(self):
        doc=apply_edit(self.sphere(),{'kind':'convert','feature':'feature-0'},0)
        before=copy.deepcopy(doc)
        planar=apply_edit(doc,{'kind':'planarize','ids':[0,1,3,4],'normal':[0,0,1]},1)
        np.testing.assert_allclose(np.asarray(planar['points'])[[0,1,3,4],2],-.5,atol=1e-9)
        self.assertEqual(doc,before)
        pinned=apply_edit(doc,{'kind':'pin','ids':[0]},1)
        with self.assertRaisesRegex(ValueError,'conflict'):
            apply_edit(pinned,{'kind':'planarize','ids':[0,1,3,4],'normal':[0,0,1]},2)
        with self.assertRaisesRegex(ValueError,'Convert'):
            apply_edit(self.sphere(),{'kind':'planarize','ids':[0,1,3],'normal':[0,1,0]},0)

    def test_symmetry_and_pins_are_transactional(self):
        doc=apply_edit(self.sphere(),{'kind':'convert','feature':'feature-0'},0)
        moved=apply_edit(doc,{'kind':'move','ids':[0],'value':[.1,0,0],'symmetry':'x'},1)
        np.testing.assert_allclose(moved['points'][0],[1.1,0,0])
        np.testing.assert_allclose(moved['points'][13],[-1.1,0,0],atol=1e-12)
        pinned=apply_edit(doc,{'kind':'pin','ids':[13]},1)
        with self.assertRaisesRegex(ValueError,'pinned'):
            apply_edit(pinned,{'kind':'move','ids':[0],'value':[.1,0,0],'symmetry':'x'},2)

    def test_calibrated_mesh_exports_and_native_document_survive(self):
        from genie3d_api.export_service import ExportService
        doc=apply_edit(self.sphere(),{'kind':'calibrate','unit':'mm','scale':50.},0)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.glb';tessellate(doc).export(source)
            for fmt in ('stl','3mf','obj','glb'):
                target=root/f'out.{fmt}'
                ExportService.export_geometry(str(source),fmt,str(target),units='mm',repair_mesh=False)
                if fmt=='glb':self.assertEqual(load_mesh(target.read_bytes()).metadata[METADATA_KEY],doc)
                else:
                    if fmt=='3mf':
                        import zipfile
                        from xml.etree import ElementTree as ET
                        with zipfile.ZipFile(target) as package:xml=ET.fromstring(package.read('3D/3dmodel.model'))
                        ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
                        vertices=[[float(v.attrib[k]) for k in ('x','y','z')] for v in xml.findall('.//m:vertex',ns)]
                        faces=[[int(v.attrib[k]) for k in ('v1','v2','v3')] for v in xml.findall('.//m:triangle',ns)]
                        loaded=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
                    else:loaded=trimesh.load(target,force='mesh')
                    np.testing.assert_allclose(loaded.extents,[100,100,100],atol=1e-5)
                    self.assertTrue(loaded.is_watertight)

    def test_texture_seam_duplication_retains_controls_but_shape_change_rejected(self):
        mesh=tessellate(self.sphere())
        snapshot=capture_controls(mesh)
        duplicate=trimesh.Trimesh(vertices=mesh.vertices[mesh.faces].reshape(-1,3),faces=np.arange(len(mesh.faces)*3).reshape(-1,3),process=False)
        retain_controls(snapshot,duplicate)
        self.assertEqual(duplicate.metadata[METADATA_KEY],mesh.metadata[METADATA_KEY])
        duplicate.apply_scale(1.01)
        with self.assertRaisesRegex(ValueError,'changed'):retain_controls(snapshot,duplicate)

    def test_texture_failure_or_changed_geometry_retains_accepted_editable_surface(self):
        from genie3d_api.surfaces.document import paint_preserving_controls
        mesh=tessellate(self.sphere())
        def fail(value):raise RuntimeError('paint failed')
        def change(value):
            changed=value.copy();changed.apply_scale(1.1);return changed
        for painter in (fail,change):
            retained,error=paint_preserving_controls(mesh,painter)
            self.assertTrue(error)
            self.assertEqual(retained.metadata[METADATA_KEY],mesh.metadata[METADATA_KEY])
            np.testing.assert_array_equal(retained.vertices,mesh.vertices)

    def test_native_project_without_history_keeps_controls_and_calibration(self):
        import zipfile
        from genie3d_api.project_service import ProjectService
        doc=apply_edit(self.sphere(),{'kind':'calibrate','unit':'mm','scale':50},0)
        blob=tessellate(doc).export(file_type='glb')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'surface.genie3d'
            ProjectService.save_project(str(path),{'active_mesh_id':'surface','meshes':[{'id':'surface','generation':{'surface_document':True}}]},
                mesh_bytes_list=[blob],include_sculpt_history=False,include_source=False,include_concepts=False)
            loaded=ProjectService.load_project(str(path))
            self.assertEqual(loaded['manifest']['required_capabilities'],{'surface_controls':1})
            self.assertFalse(loaded['project']['sculpt']['has_history'])
            with zipfile.ZipFile(path) as archive:reopened=load_mesh(archive.read(loaded['project']['meshes'][0]['path']))
            self.assertEqual(reopened.metadata[METADATA_KEY],doc)
            self.assertEqual(apply_edit(doc,{'kind':'radius','feature':'feature-0','radius':1.1},1)['revision'],2)


if __name__=='__main__':unittest.main()
