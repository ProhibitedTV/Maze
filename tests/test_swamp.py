import unittest
import numpy as np
from main import restart_maze
from swamp import (water_cells,boardwalk_cells,plan_trees,root_mesh,crown_mesh,reed_mesh,
                   wood_pixels,swamp_ripples,WATER,BED,MAX_TREES,MAX_REEDS)
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll
from expedition import Expedition
from atmosphere import Atmosphere
from environment_skies import panorama

class SwampTests(unittest.TestCase):
    def test_walkways_and_plants(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","swamp")
            original,_=restart_maze(w,h,95,"direct","jungle")
            self.assertEqual(maze,original)
            wet=set(water_cells(maze));dry=set(boardwalk_cells(maze))
            self.assertEqual(len(wet|dry),w*h)
            self.assertFalse(wet&dry)
            self.assertTrue(set(tour.path)<=dry)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            trees=list(plan_trees(maze,95))
            self.assertTrue(trees)
            self.assertEqual(trees,list(plan_trees(maze,95)))
            self.assertLessEqual(len(trees),MAX_TREES)
            for tree in trees:
                self.assertIn((tree.x,tree.z),wet)
                for _,tri in root_mesh(tree):
                    for x,y,z in tri:
                        self.assertLessEqual(abs(x-tree.x),.5)
                        self.assertLessEqual(abs(z-tree.z),.5)
                self.assertTrue(all(y>=1.90 for _,tri in crown_mesh(tree) for x,y,z in tri))
            reeds=list(reed_mesh(maze,95))
            self.assertEqual(reeds,list(reed_mesh(maze,95)))
            self.assertLessEqual(len(reeds),MAX_REEDS*6)
            for _,tri in reeds:
                self.assertTrue(all((int(np.floor(x+.5)),int(np.floor(z+.5))) in wet for x,y,z in tri))
        self.assertLess(BED,WATER)
        self.assertLess(WATER,0.)

    def test_materials_and_atmosphere(self):
        for fn in (wood_pixels,swamp_ripples):
            a=fn(128)
            self.assertEqual(a.shape,(128,128,3))
            self.assertTrue(np.array_equal(a,fn(128)))
            self.assertGreater(a.std(),5.)
        sky=panorama("swamp",256,128)
        self.assertGreater(sky.std(),8.)
        self.assertGreater(np.abs(sky.astype(float)-panorama("jungle",256,128)).mean(),8.)
        a=Atmosphere("swamp",95)
        a.advance(2.)
        self.assertGreater(a.sample().water_offset,0.)

    def test_rotation_poll_and_clear(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"swamp"),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("alpine",1)
        self.assertIn("swamp",p.options)
        maze,tour=restart_maze(9,9,95,"direct","swamp")
        e=Expedition();e.begin(maze,tour,"swamp",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
