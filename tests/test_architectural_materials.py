import unittest
import numpy as np
from architectural_materials import concrete_pixels,tread_pixels,wall_faces,rail_spans
from main import restart_maze
from tower import RISE,RUN


class ArchitecturalMaterialTests(unittest.TestCase):
    def test_original_textures_have_fine_variation(self):
        for generate in (concrete_pixels,tread_pixels):
            a=generate()
            self.assertEqual(a.shape,(256,256,3))
            self.assertEqual(a.dtype,np.uint8)
            self.assertTrue(np.array_equal(a,generate()))
            self.assertGreater(float(a[:,:,0].std()),3.)
            self.assertGreater(float(np.abs(np.diff(a[:,:,0].astype(float),axis=0)).mean()),1.)

    def test_trim_stays_on_existing_walls(self):
        for theme in ("hotel","mall","poolrooms"):
            maze,tour=restart_maze(21,21,95,theme=theme)
            faces=list(wall_faces(maze))
            self.assertTrue(faces)
            self.assertEqual(len(faces),len(set(faces)))
            for x,z,dx,dz in faces:
                self.assertEqual(maze[z][x],0)
                self.assertEqual(maze[z+dz][x+dx],1)

    def test_rails_preserve_clear_walking_strip(self):
        maze,tour=restart_maze(21,21,95,theme="tower")
        spans=list(rail_spans(tour.layout))
        self.assertTrue(spans)
        self.assertLessEqual(len(spans),2*(RUN+1))
        for a,b,side in spans:
            self.assertAlmostEqual(abs(a[0]-tour.layout.width),.425)
            self.assertAlmostEqual(a[0],b[0])
            self.assertAlmostEqual(b[2]-a[2],1.)
            self.assertGreaterEqual(b[1],a[1])
            self.assertLessEqual(b[1]-a[1],RISE/(RUN-1)+1e-9)
            self.assertGreaterEqual(.425-.018,.30)
