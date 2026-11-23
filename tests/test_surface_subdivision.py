import copy
import unittest
import numpy as np
from genie3d_api.surfaces.subdivision import document, validate, apply_edit, topology_key, grid_layout


class SubdivisionContractTests(unittest.TestCase):
    def setUp(self):
        self.doc=document([[0,0,0],[1,0,0],[1,1,.2],[0,1,0]],[[0,1,2,3]])

    def test_topology_and_wire_share_surface_sample_indices(self):
        audit=validate(self.doc);self.assertEqual(audit['boundary_edges'],4)
        layout=grid_layout(self.doc,4)
        self.assertEqual(len(layout['triangles']),4*4*6)
        self.assertEqual(len(layout['edges']),4)
        self.assertLess(int(layout['wire'].max()),25)

    def test_ids_and_winding_are_validated(self):
        bad=copy.deepcopy(self.doc);bad['face_ids']=[]
        with self.assertRaises(ValueError):validate(bad)
        with self.assertRaises(ValueError):document(self.doc['points'],[[0,1,2,3],[0,1,3,2]])

    def test_disconnected_vertex_fan_rejected(self):
        p=self.doc['points']+[[2,0,0],[2,-1,0],[0,-1,0]]
        with self.assertRaisesRegex(ValueError,'vertex fan'):document(p,[[0,1,2,3],[0,4,5,6]])

    def test_degenerate_faces_rejected(self):
        with self.assertRaisesRegex(ValueError,'Degenerate'):document([[0,0,0]]*4,[[0,1,2,3]])

    def test_pin_and_failed_edit_are_transactional(self):
        pinned=apply_edit(self.doc,{'kind':'pin','ids':[0]},0)
        with self.assertRaisesRegex(ValueError,'Pinned'):apply_edit(pinned,{'kind':'move','ids':[0],'value':[1,0,0]},1)
        self.assertEqual(self.doc['revision'],0)
        self.assertEqual(pinned['points'],self.doc['points'])

    def test_edits_keep_topology_and_monotonic_restore(self):
        moved=apply_edit(self.doc,{'kind':'move','ids':[1,2],'value':[.1,0,0]},0)
        self.assertEqual(topology_key(moved),topology_key(self.doc))
        restored=apply_edit(moved,{'kind':'restore','document':self.doc},1)
        self.assertEqual(restored['points'],self.doc['points']);self.assertEqual(restored['revision'],2)
        with self.assertRaisesRegex(ValueError,'Stale'):apply_edit(moved,{'kind':'pin','ids':[1]},0)

    def test_crease_is_real_edge_and_has_supported_sharpness(self):
        bad=copy.deepcopy(self.doc);bad['creases']=[{'edge':[0,2],'sharpness':2}]
        with self.assertRaises(ValueError):validate(bad)
        bad['creases']=[{'edge':[0,1],'sharpness':5}]
        with self.assertRaises(ValueError):validate(bad)

    def test_evaluator_rules_are_versioned(self):
        bad=copy.deepcopy(self.doc);bad['evaluator']['boundary']='none'
        with self.assertRaisesRegex(ValueError,'rules'):validate(bad)


if __name__=='__main__':unittest.main()
