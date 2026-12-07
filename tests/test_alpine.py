import unittest
import numpy as np
from main import restart_maze
from alpine import bank_height,bank_faces,bank_caps,plan_pines,pine_mesh,boulders,snow_pixels,granite_pixels,mountain_panorama,MAX_PINES,MAX_BOULDERS
from jungle import boundary_faces
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll
from expedition import Expedition

class AlpineTests(unittest.TestCase):
    def test_continuous_snow_and_safe_vegetation(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","alpine")
            original,_=restart_maze(w,h,95,"direct","jungle")
            self.assertEqual(maze,original)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            faces=list(bank_faces(maze,95))
            caps=list(bank_caps(maze,95))
            self.assertEqual(len(faces),len(list(boundary_faces(maze))))
            self.assertEqual(len(caps),sum(sum(row) for row in maze)*2)
            cap_points={v for tri in caps for v in tri}
            for dx,dz,quad in faces:
                self.assertIn(quad[2],cap_points)
                self.assertIn(quad[3],cap_points)
                self.assertEqual(quad[0][1],0.)
                self.assertEqual(quad[1][1],0.)
            trees=list(plan_pines(maze,95))
            self.assertTrue(trees)
            self.assertEqual(trees,list(plan_pines(maze,95)))
            self.assertLessEqual(len(trees),MAX_PINES)
            for tree in trees:
                self.assertTrue(maze[tree.z][tree.x])
                for _,tri in pine_mesh(tree):
                    for x,y,z in tri:
                        if y<1.85:
                            self.assertLessEqual(abs(x-tree.x),.5)
                            self.assertLessEqual(abs(z-tree.z),.5)
            rocks=list(boulders(maze,95))
            self.assertEqual(rocks,list(boulders(maze,95)))
            self.assertLessEqual(len(rocks),MAX_BOULDERS)
            for x,z,y,r,h in rocks:
                self.assertTrue(maze[z][x])
                self.assertLess(r,.5)
                self.assertGreater(h,0.)

    def test_original_winter_materials_and_panorama(self):
        for fn in (snow_pixels,granite_pixels):
            a=fn(128)
            self.assertEqual(a.shape,(128,128,3))
            self.assertTrue(np.array_equal(a,fn(128)))
            self.assertGreater(a.std(),4.)
        sky=mountain_panorama(512,256)
        self.assertEqual(sky.shape,(256,512,3))
        self.assertGreater(sky.std(),10.)
        self.assertTrue(np.array_equal(sky,mountain_panorama(512,256)))
        self.assertLess(float(np.abs(sky[:,0].astype(float)-sky[:,-1]).mean()),15.)

    def test_rotation_poll_and_clear(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"alpine"),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("desert",1)
        self.assertIn("alpine",p.options)
        maze,tour=restart_maze(9,9,95,"direct","alpine")
        e=Expedition();e.begin(maze,tour,"alpine",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
