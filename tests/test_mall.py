import unittest
import numpy as np
from main import restart_maze
from mall import storefronts,terrazzo_pixels,CEILING,MAX_SHOPS,PALETTES
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll


class MallTests(unittest.TestCase):
    def test_storefronts_stay_on_walls_and_preserve_routes(self):
        for size in (5,21,101,201):
            maze,tour=restart_maze(size,size,95,theme="mall")
            original=[row[:] for row in maze]
            shops=storefronts(maze,95)
            self.assertEqual(shops,storefronts(maze,95))
            self.assertTrue(shops)
            self.assertLessEqual(len(shops),MAX_SHOPS)
            self.assertEqual(len({(x,z) for x,z,*_ in shops}),len(shops))
            for x,z,dx,dz,index,closed in shops:
                self.assertEqual(maze[z][x],0)
                self.assertEqual(abs(dx)+abs(dz),1)
                self.assertEqual(maze[z+dz][x+dx],1)
                self.assertIn(index,range(len(PALETTES)))
            self.assertEqual(original,maze)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
        self.assertGreater(CEILING,3.)

    def test_original_floor(self):
        a=terrazzo_pixels()
        self.assertEqual(a.shape,(128,128,3))
        self.assertTrue(np.array_equal(a,terrazzo_pixels()))
        self.assertGreater(a.std(),8)

    def test_world_selection(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"mall"),"mall")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll()
        p.begin("hotel",1)
        self.assertIn("mall",p.options)
