import unittest
import numpy as np
from astral import Journey,SECRET_WORLD,NORMAL_WORLDS,sky_pixels,marble_pixels,monuments,armillary_rings
from main import restart_maze
from expedition import Expedition,plan_relics


class AstralTests(unittest.TestCase):
    def test_detour_and_return(self):
        journey=Journey("journey",True)
        self.assertEqual(journey.current,"classic")
        self.assertEqual(journey.advance(False,True),"twilight")
        self.assertEqual(journey.advance(True,True),SECRET_WORLD)
        self.assertEqual(journey.advance(True,True),"sanctuary")
        self.assertEqual(journey.advance(True,False),"backrooms")
        self.assertEqual(Journey("journey").advance(True,True),"twilight")
        self.assertEqual(Journey("journey",True,False).advance(True,True),"twilight")
        self.assertEqual(Journey("classic",True).advance(True,True),"classic")

    def test_seeded_actual_rare_discovery(self):
        for seed in range(10000):
            maze,tour=restart_maze(5,5,seed,"direct")
            if any(p in tour.path and k==2 for p,k in plan_relics(maze,tour.path[0],tour.path[-1],seed).items()):
                break
        else:
            self.fail("No deterministic rare discovery seed")
        exp=Expedition()
        exp.begin(maze,tour,"classic",seed)
        self.assertFalse(exp.rare_found)
        tour.advance(1000)
        exp.observe(tour,1.)
        self.assertTrue(exp.done and exp.rare_found)
        self.assertEqual(Journey("journey",True).advance(exp.done,exp.rare_found),SECRET_WORLD)

    def test_original_assets_and_clearance(self):
        sky=sky_pixels()
        self.assertEqual(sky.shape,(512,1024,3))
        self.assertTrue(np.array_equal(sky,sky_pixels()))
        self.assertGreater(int(sky.max()),180)
        self.assertEqual(marble_pixels().shape,(128,128,3))
        for size in (5,21,201):
            maze,tour=restart_maze(size,size,95,theme=SECRET_WORLD)
            items=monuments(maze,95)
            self.assertEqual(items,monuments(maze,95))
            self.assertTrue(items)
            self.assertLessEqual(len(items),24)
            for x,z,angle in items:
                self.assertEqual(maze[z][x],1)
                for ring in armillary_rings(x,z,angle):
                    self.assertTrue(all(y>1.4 and abs(a-x)<=.4 and abs(b-z)<=.4 for a,y,b in ring))
