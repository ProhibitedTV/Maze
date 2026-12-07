import unittest
from collections import deque
import numpy as np
from transit import carve_platform,track_opening,station_signs,sign_pixels,RAIL_Z,PLATFORM_EDGE,TRACK_BACK
from maze_generator import generate_maze
from main import restart_maze
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll

class TransitTests(unittest.TestCase):
    def test_platform_preserves_topology_and_sealed_navigation(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            original,start,end=generate_maze(w,h,seed=95)
            maze,tour=restart_maze(w,h,95,theme="transit",mode="direct")
            self.assertEqual(maze,restart_maze(w,h,95,theme="transit")[0])
            self.assertTrue(all(maze[0]) and all(maze[-1]))
            self.assertTrue(all(row[0] and row[-1] for row in maze))
            self.assertTrue(all(not maze[z][x] for z in (1,2,3) for x in range(1,w-1)))
            self.assertTrue(all(not maze[z][x] for z,row in enumerate(original) for x,v in enumerate(row) if not v))
            seen={start}; queue=deque([start])
            while queue:
                for n in find_neighbors(maze,queue.popleft()):
                    if n not in seen:
                        seen.add(n);queue.append(n)
            self.assertEqual(len(seen),sum(row.count(0) for row in maze))
            self.assertEqual(tour.path[-1],end)
            self.assertTrue(all(z>=1 for x,z in tour.path))
            self.assertTrue(all(TRACK_BACK<z<PLATFORM_EDGE for z in RAIL_Z))
            self.assertTrue(all(1<=x<w-1 for x in station_signs(w)))
            self.assertLessEqual(len(station_signs(w)),24)
        self.assertTrue(track_opening(2,1,0,-1))
        self.assertFalse(track_opening(2,2,0,-1))

    def test_sign_and_rotation(self):
        a=sign_pixels()
        self.assertEqual(a.shape,(32,128,3))
        self.assertTrue(np.array_equal(a,sign_pixels()))
        self.assertGreater(a.std(),20)
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"transit"),"transit")
        self.assertEqual(j.advance(True,False),"grandhotel")
        self.assertEqual(j.advance(True,False),"jungle")
        self.assertEqual(j.advance(True,False),"redwood")
        self.assertEqual(j.advance(True,False),"desert")
        self.assertEqual(j.advance(True,False),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("tower",1)
        self.assertIn("transit",p.options)
