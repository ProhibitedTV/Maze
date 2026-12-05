import unittest
import numpy as np
from maze_generator import generate_maze
from overgrowth import plan_vines,vine_mesh,stone_pixels,ground_pixels,courtyard_trees


class GardenTests(unittest.TestCase):
    def test_geometry_is_bounded_seeded_and_clear(self):
        for size in (5,21,101,201):
            maze,_,_=generate_maze(size,size,seed=95)
            vines=plan_vines(maze,95)
            self.assertEqual(vines,plan_vines(maze,95))
            self.assertLessEqual(len(vines),320)
            self.assertTrue(vines)
            for v in vines:
                x,z=v.cell
                dx,dz=v.normal
                self.assertEqual(maze[z][x],0)
                self.assertEqual(maze[z+dz][x+dx],1)
                for color,tri in vine_mesh(v):
                    self.assertTrue(all(0<=c<=1 for c in color))
                    for px,py,pz in tri:
                        depth=(px-x)*dx+(pz-z)*dz
                        self.assertGreaterEqual(depth,.36)
                        self.assertLessEqual(depth,.5)
                        self.assertTrue(0<=py<=1.4)
            trees=courtyard_trees(maze,95)
            self.assertEqual(trees,courtyard_trees(maze,95))
            self.assertLessEqual(len(trees),40)
            for x,z,h in trees:
                self.assertEqual(maze[z][x],1)
                self.assertGreaterEqual(h-.12-.30,1.4)

    def test_original_moss_and_earth_tiles(self):
        for texture in (stone_pixels,ground_pixels):
            p=texture()
            self.assertEqual(p.shape,(128,128,3))
            self.assertEqual(p.dtype,np.uint8)
            self.assertGreater(float(p.std()),3.)
            self.assertTrue(np.array_equal(p,texture()))
