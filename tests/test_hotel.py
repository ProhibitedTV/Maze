import unittest
import numpy as np
from hotel import door_plan,carpet_pixels,wallpaper_pixels,MAX_DOORS,CEILING
from main import restart_maze
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll


class HotelTests(unittest.TestCase):
    def test_doors_attach_to_walls_and_do_not_change_route(self):
        for size in (5,21,101,201):
            maze,tour=restart_maze(size,size,95,theme="hotel")
            original=[row[:] for row in maze]
            doors=door_plan(maze,95)
            self.assertTrue(doors)
            self.assertEqual(doors,door_plan(maze,95))
            self.assertLessEqual(len(doors),MAX_DOORS)
            self.assertEqual(len({(x,z) for x,z,_,_,_ in doors}),len(doors))
            for x,z,dx,dz,n in doors:
                self.assertEqual(maze[z][x],0)
                self.assertEqual(abs(dx)+abs(dz),1)
                self.assertEqual(maze[z+dz][x+dx],1)
            self.assertEqual(original,maze)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
        self.assertGreater(CEILING,2.2)

    def test_original_materials(self):
        for generate in (carpet_pixels,wallpaper_pixels):
            a=generate()
            self.assertEqual(a.shape,(128,128,3))
            self.assertTrue(np.array_equal(a,generate()))
            self.assertGreater(a.std(),8)

    def test_hotel_rotation_and_poll(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"hotel"),"hotel")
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
        p.begin("poolrooms",1)
        self.assertIn("hotel",p.options)
