import unittest
import numpy as np
from main import restart_maze
from redwood import plan_forest,crown_mesh,forest_floor_pixels,redwood_bark_pixels,MAX_REDWOODS,MAX_FERNS,CANOPY_BOTTOM
from jungle import fern_mesh,LEAF_MARGIN
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll
from environment_skies import panorama

class RedwoodTests(unittest.TestCase):
    def test_forest_topology_and_clearance(self):
        for size in (5,21,101,201):
            maze,tour=restart_maze(size,size,95,"direct","redwood")
            original,_=restart_maze(size,size,95,"direct","jungle")
            self.assertEqual(maze,original)
            ferns,trees=plan_forest(maze,95)
            self.assertEqual((ferns,trees),plan_forest(maze,95))
            self.assertTrue(ferns and trees)
            self.assertLessEqual(len(ferns),MAX_FERNS)
            self.assertLessEqual(len(trees),MAX_REDWOODS)
            for tree in trees:
                self.assertTrue(maze[tree.z][tree.x])
                self.assertLess(tree.radius,.5)
                self.assertGreaterEqual(tree.height,5.2)
                self.assertTrue(all(y>=CANOPY_BOTTOM for _,tri in crown_mesh(tree) for x,y,z in tri))
            for fern in ferns:
                for _,tri in fern_mesh(fern):
                    self.assertTrue(all((x-fern.x)*fern.dx+(z-fern.z)*fern.dz>=.5-LEAF_MARGIN-1e-9 for x,y,z in tri))
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
    def test_materials_and_rotation(self):
        for fn in (forest_floor_pixels,redwood_bark_pixels):
            a=fn(128)
            self.assertEqual(a.shape,(128,128,3))
            self.assertTrue(np.array_equal(a,fn(128)))
            self.assertGreater(a.std(),10.)
        a=panorama("redwood",256,128)
        self.assertGreater(a.std(),8.)
        self.assertGreater(np.abs(a.astype(float)-panorama("jungle",256,128)).mean(),5.)
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"redwood"),"redwood")
        self.assertEqual(j.advance(True,False),"desert")
        self.assertEqual(j.advance(True,False),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("jungle",1)
        self.assertIn("redwood",p.options)
