import unittest
import numpy as np
from material_relief import MATERIALS,height_field,normals_from_height,relief_pixels
from poolrooms import tile_pixels
from architectural_materials import concrete_pixels,tread_pixels
from mall import terrazzo_pixels
from hotel import carpet_pixels,wallpaper_pixels

class ReliefTests(unittest.TestCase):
    def test_normals_and_bounded_relief(self):
        for name,generate in zip(MATERIALS,(tile_pixels,concrete_pixels,tread_pixels,terrazzo_pixels,carpet_pixels,wallpaper_pixels)):
            a=generate()
            h=height_field(name,len(a))
            self.assertTrue(np.array_equal(h,height_field(name,len(a))))
            normals=normals_from_height(h)
            self.assertTrue(np.allclose(np.linalg.norm(normals,axis=2),1))
            self.assertTrue(np.all(normals[:,:,2]>0))
            b=relief_pixels(a,name)
            self.assertEqual(b.dtype,np.uint8)
            self.assertEqual(b.shape,a.shape)
            self.assertTrue(np.array_equal(b,relief_pixels(a,name)))
            delta=b.astype(float)-a
            self.assertGreater(np.count_nonzero(abs(delta)>1),100)
            self.assertLess(abs(delta.mean()),2.)
            self.assertLessEqual(delta.max(),32.)
            self.assertGreaterEqual(delta.min(),-46.)
    def test_constant_and_periodic_normals(self):
        n=normals_from_height(np.zeros((16,16)))
        self.assertTrue(np.array_equal(n,np.broadcast_to([0.,0.,1.],n.shape)))
        h=height_field("ceramic",128)
        self.assertTrue(np.allclose(normals_from_height(np.roll(h,5,axis=1)),np.roll(normals_from_height(h),5,axis=1)))
