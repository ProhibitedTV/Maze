import unittest
import numpy as np
from main import restart_maze
from mall import storefronts,terrazzo_pixels,carve_concourse,CEILING,MAX_SHOPS,PALETTES
from maze_generator import generate_maze
from collections import deque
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

    def test_concourse_preserves_all_routes_and_opens_atriums(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            for seed in (7,95):
                original,start,end=generate_maze(w,h,seed=seed)
                grid=[row[:] for row in original]
                horizontal,center=carve_concourse(grid,seed)
                other=[row[:] for row in original]
                self.assertEqual((horizontal,center),carve_concourse(other,seed))
                self.assertEqual(grid,other)
                self.assertTrue(all(grid[0]) and all(grid[-1]))
                self.assertTrue(all(row[0] and row[-1] for row in grid))
                self.assertTrue(all(grid[z][x]<=original[z][x] for z in range(h) for x in range(w)))
                length=w if horizontal else h
                for a in range(1,length-1):
                    for b in range(center-1,center+2):
                        x,z=(a,b) if horizontal else (b,a)
                        self.assertEqual(grid[z][x],0)
                seen={start}
                queue=deque([start])
                while queue:
                    for point in find_neighbors(grid,queue.popleft()):
                        if point not in seen:
                            seen.add(point)
                            queue.append(point)
                self.assertIn(end,seen)
                self.assertEqual(len(seen),sum(row.count(0) for row in grid))
                if min(w,h)>=9:
                    self.assertGreater(sum(row.count(0) for row in grid),sum(row.count(0) for row in original))

    def test_original_floor(self):
        a=terrazzo_pixels()
        self.assertEqual(a.shape,(128,128,3))
        self.assertTrue(np.array_equal(a,terrazzo_pixels()))
        self.assertGreater(a.std(),8)

    def test_world_selection(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"mall"),"mall")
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
        p.begin("hotel",1)
        self.assertIn("mall",p.options)
