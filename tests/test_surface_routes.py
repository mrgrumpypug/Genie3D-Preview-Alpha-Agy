import json
import unittest
import uuid
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.surfaces.routes import router
from genie3d_api.surfaces.reconstruction import analytic_document
from genie3d_api.surfaces.document import tessellate,load_mesh,METADATA_KEY


class SurfaceRoutesTests(unittest.TestCase):
    def setUp(self):
        app=FastAPI();app.include_router(router);self.client=TestClient(app)
        self.doc=analytic_document({'kind':'sphere','center':[0,0,0],'radius':1.})
        self.blob=tessellate(self.doc).export(file_type='glb')
        self.session=str(uuid.uuid4())

    def revise(self,doc,operation,session=None):
        return self.client.post('/surfaces/revise',data={'document':json.dumps(doc),'operation':json.dumps(operation),
            'base_revision':doc['revision'],'session':session or self.session})

    def test_stale_edit_rejected_but_old_saved_document_opens_in_new_session(self):
        response=self.revise(self.doc,{'kind':'pin','ids':[0]})
        self.assertEqual(response.status_code,200,response.text[:200])
        self.assertEqual(self.revise(self.doc,{'kind':'pin','ids':[1]}).status_code,409)
        second=str(uuid.uuid4())
        inspected=self.client.post('/surfaces/inspect',data={'session':second},files={'mesh':('old.glb',self.blob)})
        self.assertEqual(inspected.status_code,200)
        self.assertEqual(self.revise(self.doc,{'kind':'pin','ids':[1]},second).status_code,200)

    def test_bake_removes_controls_and_retains_calibrated_physical_size(self):
        calibrated=self.revise(self.doc,{'kind':'calibrate','unit':'mm','scale':50})
        self.assertEqual(calibrated.status_code,200)
        result=self.client.post('/surfaces/bake',files={'mesh':('calibrated.glb',calibrated.content)})
        mesh=load_mesh(result.content)
        self.assertNotIn(METADATA_KEY,mesh.metadata)
        self.assertAlmostEqual(float(mesh.extents[0]),.1,places=7)

    def test_malformed_operation_preserves_revision(self):
        self.assertEqual(self.revise(self.doc,[]).status_code,422)
        self.assertEqual(self.revise(self.doc,{'kind':'pin','ids':[0]}).status_code,200)


if __name__=='__main__':unittest.main()
