import unittest
import numpy as np
from poolrooms import reflection_matrix,WATER


class ReflectionTests(unittest.TestCase):
    def test_water_plane_is_fixed_and_reflection_is_reversible(self):
        m=reflection_matrix()
        np.testing.assert_allclose(m@m,np.eye(4),atol=1e-7)
        for p in ((1,WATER,2,1),(4,WATER,8,1)):
            np.testing.assert_allclose(m@p,p,atol=1e-7)
        np.testing.assert_allclose(m@[3,WATER+1,4,1],[3,WATER-1,4,1],atol=1e-7)
