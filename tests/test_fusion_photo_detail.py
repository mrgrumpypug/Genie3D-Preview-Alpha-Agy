from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_evidence import project
from genie3d_api.fusion_photo_detail import triangulate_verified,foreground_features


class DetailTests(unittest.TestCase):
    def test_foreground_budget_and_full_pixel_coordinates_survive_crop_translation(self):
        rng=np.random.default_rng(41)
        patch=rng.integers(0,256,(208,208),dtype=np.uint8)
        outputs=[]
        for x,y in ((90,100),(130,125)):
            image=rng.integers(0,256,(512,640),dtype=np.uint8)
            image[y:y+208,x:x+208]=patch
            mask=np.zeros(image.shape,np.uint8);mask[y+8:y+200,x+8:x+200]=255
            points,descriptors=foreground_features(image,mask,maximum=40)
            self.assertEqual(len(points),40)
            self.assertEqual(len(descriptors),40)
            pixels=np.rint(points).astype(int)
            self.assertTrue(mask[pixels[:,1],pixels[:,0]].all())
            outputs.append((points,descriptors))
        np.testing.assert_allclose(outputs[1][0]-outputs[0][0],np.tile([40,25],(40,1)),atol=1e-8)
        np.testing.assert_array_equal(outputs[1][1],outputs[0][1])

    def test_empty_subject_mask_cannot_create_background_features(self):
        image=np.random.default_rng(42).integers(0,256,(128,128),dtype=np.uint8)
        points,descriptors=foreground_features(image,np.zeros(image.shape,np.uint8))
        self.assertEqual(points.shape,(0,2));self.assertIsNone(descriptors)

    def test_affine_feature_budget_keeps_descriptor_rows_attached_to_pixels(self):
        import cv2
        image=np.random.default_rng(84).integers(0,256,(144,160),dtype=np.uint8)
        mask=np.full(image.shape,255,np.uint8)
        few,df=foreground_features(image,mask,maximum=40,affine=True)
        all_points,da=foreground_features(image,mask,maximum=5000,affine=True)
        self.assertEqual(len(few),40)
        matches=cv2.BFMatcher().match(df,da)
        for m in matches:
            self.assertLess(m.distance,1e-5)
            np.testing.assert_allclose(few[m.queryIdx],all_points[m.trainIdx],atol=1e-5)

    def fixture(self):
        points=np.array([[x,y,2.+.03*x] for x in np.linspace(-.4,.4,8) for y in np.linspace(-.3,.3,6)])
        k=np.array([[1200.,0,1024],[0,1200.,768],[0,0,1]])
        a,b=np.eye(4),np.eye(4)
        b[0,3]=-.25
        return points,k,a,b

    def test_registered_detail_recovers_geometry(self):
        points,k,a,b=self.fixture()
        xa,_=project(points,k,a)
        xb,_=project(points,k,b)
        actual,valid,error=triangulate_verified(xa,xb,k,k,a,b)
        self.assertTrue(valid.all())
        np.testing.assert_allclose(actual,points,atol=1e-8)

    def test_same_angle_duplicate_cannot_create_depth(self):
        points,k,a,_=self.fixture()
        xy,_=project(points,k,a)
        _,valid,_=triangulate_verified(xy,xy,k,k,a,a)
        self.assertFalse(valid.any())

    def test_bad_correspondences_are_rejected(self):
        points,k,a,b=self.fixture()
        xa,_=project(points,k,a)
        xb,_=project(points,k,b)
        xb[:,1]+=20
        _,valid,_=triangulate_verified(xa,xb,k,k,a,b)
        self.assertFalse(valid.any())


if __name__=='__main__': unittest.main()
