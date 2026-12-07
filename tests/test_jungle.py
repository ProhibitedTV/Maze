import unittest
import numpy as np
from collections import deque
from main import restart_maze
from maze_generator import generate_maze
from pathfinding import find_neighbors
from jungle import (boundary_faces,plan_plants,fern_mesh,canopy_mesh,MAX_FERNS,MAX_TREES,
                    LEAF_MARGIN,CANOPY_BOTTOM,trail_pixels,foliage_pixels,bark_pixels)
from environment_skies import panorama
from expedition import Expedition
from astral import Journey
from audience import WorldPoll

class JungleTests(unittest.TestCase):
    def test_connected_glades_and_bounded_plant_clearance(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","jungle")
            original,start,end=generate_maze(w,h,seed=95)
            self.assertEqual(maze,restart_maze(w,h,95,"direct","jungle")[0])
            self.assertTrue(all(maze[0]) and all(maze[-1]))
            self.assertTrue(all(row[0] and row[-1] for row in maze))
            self.assertTrue(all(maze[z][x]<=original[z][x] for z in range(h) for x in range(w)))
            visited={start};queue=deque([start])
            while queue:
                for p in find_neighbors(maze,queue.popleft()):
                    if p not in visited:
                        visited.add(p);queue.append(p)
            self.assertEqual(len(visited),sum(row.count(0) for row in maze))
            self.assertEqual(tour.path[-1],end)
            faces=set(boundary_faces(maze))
            self.assertTrue(faces)
            ferns,trees=plan_plants(maze,95)
            self.assertEqual((ferns,trees),plan_plants(maze,95))
            self.assertTrue(ferns and trees)
            self.assertLessEqual(len(ferns),MAX_FERNS)
            self.assertLessEqual(len(trees),MAX_TREES)
            for fern in ferns:
                self.assertIn((fern.x,fern.z,fern.dx,fern.dz),faces)
                for _,tri in fern_mesh(fern):
                    for x,y,z in tri:
                        outward=(x-fern.x)*fern.dx+(z-fern.z)*fern.dz
                        self.assertGreaterEqual(outward,.5-LEAF_MARGIN-1e-9)
                        self.assertGreaterEqual(y,0.)
            for tree in trees:
                self.assertTrue(maze[tree.z][tree.x])
                self.assertLess(tree.radius,.5)
                self.assertTrue(all(y>=CANOPY_BOTTOM for _,tri in canopy_mesh(tree) for x,y,z in tri))

    def test_materials_and_tropical_sky(self):
        for fn in (trail_pixels,foliage_pixels,bark_pixels):
            a=fn(128)
            self.assertEqual(a.shape,(128,128,3))
            self.assertEqual(a.dtype,np.uint8)
            self.assertTrue(np.array_equal(a,fn(128)))
            self.assertGreater(a.std(),10)
        a=panorama("jungle",256,128)
        self.assertEqual(a.shape,(128,256,3))
        self.assertGreater(a.std(),8)
        self.assertGreater(np.abs(a.astype(float)-panorama("overgrowth",256,128)).mean(),8.)

    def test_rotation_poll_and_actual_clear(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"jungle"),"jungle")
        self.assertEqual(j.advance(True,False),"redwood")
        self.assertEqual(j.advance(True,False),"desert")
        self.assertEqual(j.advance(True,False),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("grandhotel",1)
        self.assertIn("jungle",p.options)
        maze,tour=restart_maze(9,9,95,"direct","jungle")
        e=Expedition();e.begin(maze,tour,"jungle",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
