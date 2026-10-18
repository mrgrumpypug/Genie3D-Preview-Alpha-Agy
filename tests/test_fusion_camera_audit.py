import unittest
import numpy as np
from genie3d_api.fusion_evidence import project
from genie3d_api.fusion_camera_audit import predicted_fundamental,epipolar_pixels,depth_camera_points,depth_pose_proposal,affine_mutual_matches,image_pose_proposal,camera_frame_change


class CameraAuditTests(unittest.TestCase):
    def test_camera_frame_change_preserves_conditioned_pixels_depth_and_shape(self):
        points,ka,kb,old,new=self.fixture()
        angle=.2;new[:3,:3]=[[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]]
        change=camera_frame_change(old[:3],new)
        corrected=(np.c_[points,np.ones(len(points))]@change.T)[:,:3]
        before,z_before=project(points,ka,old);after,z_after=project(corrected,ka,new)
        np.testing.assert_allclose(before,after,atol=1e-10);np.testing.assert_allclose(z_before,z_after,atol=1e-12)
        np.testing.assert_allclose(np.linalg.norm(np.diff(points,axis=0),axis=1),
                                   np.linalg.norm(np.diff(corrected,axis=0),axis=1),atol=1e-12)

    def test_invalid_or_reflected_camera_cannot_deform_conditioned_surface(self):
        for matrix in (np.diag([-1.,1,1,1]),np.diag([1.001,1,1,1]),np.diag([1.2,1,1,1]),np.full((4,4),np.nan)):
            with self.assertRaises(ValueError):camera_frame_change(np.eye(4),matrix)

    def fixture(self):
        points=np.array([[x,y,2+.1*x-.05*y] for x in np.linspace(-.4,.4,8) for y in np.linspace(-.3,.3,6)])
        ka=np.array([[1100.,0,600],[0,1080.,400],[0,0,1]])
        kb=np.array([[900.,0,500],[0,920.,350],[0,0,1]])
        a=np.eye(4);b=np.eye(4);b[0,3]=-.3;b[1,3]=.02
        return points,ka,kb,a,b

    def test_known_cameras_fit_and_wrong_correspondences_disagree(self):
        points,ka,kb,a,b=self.fixture()
        xa,_=project(points,ka,a);xb,_=project(points,kb,b)
        f=predicted_fundamental(ka,kb,a,b)
        np.testing.assert_allclose(epipolar_pixels(xa,xb,f),0,atol=1e-10)
        xb[:,1]+=8
        self.assertGreater(np.median(epipolar_pixels(xa,xb,f)),3)

    def test_pixel_resize_and_crop_keep_camera_check_consistent(self):
        points,ka,kb,a,b=self.fixture()
        ha=np.array([[.5,0,-30],[0,.5,17],[0,0,1]])
        hb=np.array([[.75,0,12],[0,.75,-23],[0,0,1]])
        xa,_=project(points,ha@ka,a);xb,_=project(points,hb@kb,b)
        np.testing.assert_allclose(epipolar_pixels(xa,xb,predicted_fundamental(ha@ka,hb@kb,a,b)),0,atol=1e-10)

    def test_same_camera_cannot_validate_a_depth_baseline(self):
        _,ka,_,a,_=self.fixture()
        self.assertIsNone(predicted_fundamental(ka,ka,a,a))

    def depth_fixture(self,planar=False,wide=False):
        k=np.array([[180.,0,75],[0,180.,75],[0,0,1]])
        a=np.eye(4);b=np.eye(4);b[0,3]=-.2
        yy,xx=np.mgrid[:150,:150]
        rays=np.c_[xx.ravel(),yy.ravel(),np.ones(xx.size)]@np.linalg.inv(k).T
        depths=[];masks=[]
        for camera in (a,b):
            center=np.array([0.,0,3.])+camera[:3,3]
            squared=np.sum(rays*rays,axis=1);dot=rays@center
            discriminant=dot**2-squared*(center@center-1.)
            mask=discriminant>0
            depth=(dot-np.sqrt(np.maximum(discriminant,0)))/squared
            if planar:mask=np.ones(len(rays),bool);depth=np.full(len(rays),3.)
            depths.append(np.where(mask,depth,0).reshape(150,150));masks.append(mask.reshape(150,150))
        samples=range(18,133,7) if wide else range(40,111,7)
        xa=np.array([[x,y] for y in samples for x in samples],float)
        points,valid=depth_camera_points(xa,k,k,depths[0],masks[0]);xa=xa[valid];points=points[valid]
        xb,_=project(points,k,b)
        wrong=b.copy();angle=.035
        wrong[:3,:3]=[[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]]
        return xa,xb,k,a,b,wrong,depths,masks

    def propose(self,fixture):
        xa,xb,k,a,b,wrong,depths,masks=fixture
        return depth_pose_proposal(xa,xb,k,k,a,wrong,depths[0],masks[0],depths[1],masks[1],k,k)

    def test_depth_pose_recovers_wrong_camera_on_held_out_curved_surface(self):
        fixture=self.depth_fixture();result=self.propose(fixture)
        self.assertEqual(result['status'],'diagnostic_pose_supported')
        self.assertGreater(result['before_held_out_pixels_percentiles'][0],5)
        self.assertLess(result['after_held_out_pixels_percentiles'][1],.01)
        np.testing.assert_allclose(result['proposed_world_to_camera'],fixture[4],atol=1e-5)
        self.assertFalse(result['accepted'])

    def test_planar_depth_cannot_approve_whole_object_correction(self):
        result=self.propose(self.depth_fixture(planar=True))
        self.assertTrue(result['image_hold_out_pass'])
        self.assertFalse(result['nonplanar'])
        self.assertEqual(result['status'],'pose_requires_more_evidence')

    def test_bad_held_out_tracks_are_not_rescued_by_good_training_fit(self):
        fixture=self.depth_fixture();xa,xb=fixture[:2]
        order=np.lexsort((xa[:,0],xa[:,1]));xb[order[::4],1]+=12
        result=self.propose(fixture)
        self.assertGreater(result['training_inliers'],24)
        self.assertFalse(result['image_hold_out_pass'])
        self.assertEqual(result['status'],'pose_requires_more_evidence')

    def test_depth_sampling_preserves_resized_and_cropped_pixel_frame(self):
        xa,_,k,_,_,_,depths,masks=self.depth_fixture()
        transform=np.array([[.6,0,-8],[0,.6,5],[0,0,1.]])
        moved=np.c_[xa,np.ones(len(xa))]@transform.T
        p,v=depth_camera_points(xa,k,k,depths[0],masks[0])
        q,w=depth_camera_points(moved[:,:2],transform@k,k,depths[0],masks[0])
        np.testing.assert_array_equal(v,w);np.testing.assert_allclose(p,q,atol=1e-12)

    def test_affine_descriptor_duplicates_are_one_track_per_location(self):
        xy=np.array([[10,10],[10.2,10.2],[30,10],[30.1,10.1],[50,10],[50.2,10.1]],float)
        descriptors=np.repeat(np.eye(3,dtype=np.float32)*100,2,axis=0)
        matches=affine_mutual_matches(xy,descriptors,xy+np.array([2,8]),descriptors)
        self.assertEqual(len(matches),3)
        for m in matches:self.assertEqual(m.queryIdx//2,m.trainIdx//2)

    def test_distinct_ambiguous_affine_locations_are_rejected(self):
        xy=np.array([[10,10],[30,10],[50,10]],float)
        descriptors=np.ones((3,8),np.float32)
        self.assertEqual(affine_mutual_matches(xy,descriptors,xy,descriptors),[])

    def image_propose(self,fixture):
        xa,xb,k,a,_,_,depths,masks=fixture
        return image_pose_proposal(xa,xb,k,k,a,depths[0],masks[0],depths[1],masks[1],k,k)

    def test_image_pose_recovers_independent_geometry_and_predicted_depth_scale(self):
        import cv2
        cv2.setRNGSeed(0)
        fixture=self.depth_fixture(wide=True);result=self.image_propose(fixture)
        self.assertEqual(result['status'],'diagnostic_image_pose_supported')
        np.testing.assert_allclose(result['proposed_world_to_camera'],fixture[4],atol=1e-5)
        self.assertFalse(result['accepted'])

    def test_image_agreement_cannot_hide_wrong_target_depth(self):
        import cv2
        cv2.setRNGSeed(0)
        fixture=self.depth_fixture();fixture[-2][1]*=1.5
        result=self.image_propose(fixture)
        self.assertTrue(result['image_hold_out_pass'])
        self.assertFalse(result['held_out_depth_pass'])
        self.assertEqual(result['status'],'image_pose_requires_more_evidence')

    def test_image_pose_training_fit_cannot_override_corrupted_held_out_points(self):
        import cv2
        cv2.setRNGSeed(0)
        fixture=self.depth_fixture(wide=True);xa,xb=fixture[:2]
        order=np.lexsort((xa[:,0],xa[:,1]));xb[order[::4],1]+=12
        result=self.image_propose(fixture)
        self.assertGreater(result['training_positive_inliers'],24)
        self.assertFalse(result['image_hold_out_pass'])
        self.assertEqual(result['status'],'image_pose_requires_more_evidence')

    def test_planar_image_pose_remains_ambiguous(self):
        import cv2
        cv2.setRNGSeed(0)
        result=self.image_propose(self.depth_fixture(planar=True))
        self.assertNotEqual(result['status'],'diagnostic_image_pose_supported')
        self.assertFalse(result['accepted'])


if __name__=='__main__':unittest.main()
