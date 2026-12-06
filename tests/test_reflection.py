import unittest
import numpy as np
from poolrooms import reflection_matrix,WATER,BASIN,CEILING,wet_cells,caustic_faces
from main import restart_maze


class ReflectionTests(unittest.TestCase):
    def test_water_plane_is_fixed_and_reflection_is_reversible(self):
        m=reflection_matrix()
        np.testing.assert_allclose(m@m,np.eye(4),atol=1e-7)
        for p in ((1,WATER,2,1),(4,WATER,8,1)):
            np.testing.assert_allclose(m@p,p,atol=1e-7)
        np.testing.assert_allclose(m@[3,WATER+1,4,1],[3,WATER-1,4,1],atol=1e-7)

    def test_caustic_geometry_is_restricted_to_wet_basins(self):
        for size in (5,21,101):
            maze,_=restart_maze(size,size,95,theme="poolrooms")
            wet=wet_cells(maze)
            faces=list(caustic_faces(maze))
            floors=[face for face in faces if all(y==BASIN for x,y,z in face)]
            self.assertEqual(len(floors),len(wet))
            self.assertEqual({(round(sum(v[0] for v in face)/4),round(sum(v[2] for v in face)/4)) for face in floors},set(wet))
            for face in faces:
                self.assertEqual(len(face),4)
                self.assertEqual(min(v[1] for v in face),BASIN)
                self.assertIn(max(v[1] for v in face),(BASIN,0.,CEILING))
                self.assertTrue(all(0<x<size-1 and 0<z<size-1 for x,y,z in face))
            self.assertLessEqual(len(faces),5*len(wet))
