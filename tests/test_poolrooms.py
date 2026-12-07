import unittest
import numpy as np
from main import restart_maze
from poolrooms import wet_cells,tile_pixels,water_pixels,BASIN,WATER,CEILING
from atmosphere import Atmosphere
from astral import Journey
from audience import WorldPoll
from pathfinding import find_neighbors


class PoolroomsTests(unittest.TestCase):
    def test_connected_wet_chambers_and_dry_corridors(self):
        for size in (5,21,101):
            maze,tour=restart_maze(size,size,95,theme="poolrooms")
            wet=wet_cells(maze)
            self.assertTrue(wet)
            self.assertTrue(all(not maze[z][x] and len(find_neighbors(maze,(x,z)))>=3 for x,z in wet))
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            self.assertTrue(any(not v and (x,z) not in wet for z,row in enumerate(maze) for x,v in enumerate(row)))
        self.assertLess(BASIN,WATER)
        self.assertLess(WATER,0)
        self.assertGreater(CEILING,1.68)

    def test_textures_and_water_clock(self):
        for generate in (tile_pixels,water_pixels):
            a=generate()
            self.assertEqual(a.shape,(128,128,3))
            self.assertTrue(np.array_equal(a,generate()))
            self.assertGreater(a.std(),8)
        a=Atmosphere("poolrooms",95)
        a.advance(1)
        self.assertGreater(a.sample().water_offset,0)
        self.assertEqual(Atmosphere("poolrooms",95,False).sample().water_offset,0)

    def test_rotation_and_poll(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"poolrooms"),"poolrooms")
        self.assertEqual(j.advance(True,False),"hotel")
        self.assertEqual(j.advance(True,False),"mall")
        self.assertEqual(j.advance(True,False),"tower")
        self.assertEqual(j.advance(True,False),"transit")
        self.assertEqual(j.advance(True,False),"grandhotel")
        self.assertEqual(j.advance(True,False),"jungle")
        self.assertEqual(j.advance(True,False),"redwood")
        self.assertEqual(j.advance(True,False),"desert")
        self.assertEqual(j.advance(True,False),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll()
        p.begin("overgrowth",1)
        self.assertIn("poolrooms",p.options)
