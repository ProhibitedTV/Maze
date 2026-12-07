import unittest
import numpy as np
from main import restart_maze
from desert import corner_height,rock_faces,rock_caps,outcrops,sandstone_pixels,sand_pixels,LAYERS,MAX_OUTCROPS
from jungle import boundary_faces
from pathfinding import find_neighbors
from environment_skies import panorama
from astral import Journey
from audience import WorldPoll
from expedition import Expedition

class DesertTests(unittest.TestCase):
    def test_connected_trails_and_closed_rock_boundaries(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","desert")
            original,_=restart_maze(w,h,95,"direct","jungle")
            self.assertEqual(maze,original)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            faces=list(rock_faces(maze,95))
            caps=list(rock_caps(maze,95))
            self.assertEqual(len(faces),len(list(boundary_faces(maze)))*2*(len(LAYERS)-1))
            self.assertEqual(len(caps),sum(sum(row) for row in maze)*2)
            cap_points={v for tri in caps for v in tri}
            for _,tri,dx,dz in faces:
                for x,y,z in tri:
                    self.assertAlmostEqual(x+.5,round(x+.5))
                    self.assertAlmostEqual(z+.5,round(z+.5))
                    top=corner_height(round(x+.5),round(z+.5),95)
                    self.assertGreaterEqual(y,0.)
                    self.assertLessEqual(y,top+1e-9)
                    self.assertIn((x,top,z),cap_points)
            spires=list(outcrops(maze,95))
            self.assertEqual(spires,list(outcrops(maze,95)))
            self.assertLessEqual(len(spires),MAX_OUTCROPS)
            for x,z,y,r,h,phase in spires:
                self.assertTrue(maze[z][x])
                self.assertLess(r,.5)
                self.assertGreater(h,0.)

    def test_materials_and_sky(self):
        for fn in (sandstone_pixels,sand_pixels):
            a=fn(128)
            self.assertEqual(a.shape,(128,128,3))
            self.assertEqual(a.dtype,np.uint8)
            self.assertTrue(np.array_equal(a,fn(128)))
            self.assertGreater(a.std(),10.)
        a=panorama("desert",256,128)
        self.assertGreater(a.std(),8.)
        self.assertGreater(np.abs(a.astype(float)-panorama("redwood",256,128)).mean(),10.)

    def test_rotation_poll_and_clear(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"desert"),"desert")
        self.assertEqual(j.advance(True,False),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("redwood",1)
        self.assertIn("desert",p.options)
        maze,tour=restart_maze(9,9,95,"direct","desert")
        e=Expedition();e.begin(maze,tour,"desert",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
