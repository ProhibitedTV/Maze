import unittest
import numpy as np
from main import restart_maze
from bamboo import plan_culms,culm_quads,leaves,ground_pixels,dapple,MAX_CULMS,MAX_LEAF_SPRAYS
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll
from expedition import Expedition
from environment_skies import panorama

class BambooTests(unittest.TestCase):
    def test_route_and_plant_clearance(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","bamboo")
            original,_=restart_maze(w,h,95,"direct","jungle")
            self.assertEqual(maze,original)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            plants=tuple(plan_culms(maze,95))
            self.assertTrue(plants)
            self.assertEqual(plants,tuple(plan_culms(maze,95)))
            self.assertLessEqual(len(plants),MAX_CULMS)
            for c in plants:
                x,z=int(c.x+.5),int(c.z+.5)
                self.assertTrue(maze[z][x])
                # Check every vertex on representative culms, including
                # both the joint swell and the bent upper stem.
                self.assertLess(abs(c.x-x)+c.radius*1.13,.5)
                self.assertLess(abs(c.z-z)+c.radius*1.13,.5)
            for c in plants[::max(1,len(plants)//40)]:
                for _,quad in culm_quads(c):
                    for x,y,z in quad:
                        if y<1.90:
                            self.assertTrue(maze[int(z+.5)][int(x+.5)])
                self.assertTrue(all(y>=1.90 for _,tri in leaves(c) for x,y,z in tri))

    def test_original_materials_and_panorama(self):
        a=ground_pixels(128)
        self.assertEqual(a.shape,(128,128,3))
        self.assertTrue(np.array_equal(a,ground_pixels(128)))
        self.assertGreater(a.std(),10.)
        self.assertNotEqual(dapple(1.,1.,95),dapple(1.5,2.,95))
        self.assertTrue(all(0.<v<=1. for v in dapple(1.,1.,95)))
        sky=panorama("bamboo",256,128)
        self.assertGreater(sky.std(),8.)
        self.assertGreater(np.abs(sky.astype(float)-panorama("redwood",256,128)).mean(),5.)

    def test_rotation_poll_and_clear(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"bamboo"),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("swamp",1)
        self.assertIn("bamboo",p.options)
        maze,tour=restart_maze(9,9,95,"direct","bamboo")
        e=Expedition();e.begin(maze,tour,"bamboo",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
