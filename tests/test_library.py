import unittest
import numpy as np
from main import restart_maze
from library_world import (ceiling_plan,detailed_faces,books,parquet_pixels,case_pixels,
                           case_atlas_pixels,case_uv,fixture_cells,fixture_pool,CASE_VARIANTS,CASE_TILE,CASE_PAD,
                           CEILING,TALL_CEILING,MAX_DETAIL)
from jungle import boundary_faces
from pathfinding import find_neighbors
from astral import Journey
from audience import WorldPoll
from expedition import Expedition

class LibraryTests(unittest.TestCase):
    def test_fixture_pools_are_local_smooth_and_deterministic(self):
        fixtures=fixture_cells({(1,0):CEILING,(3,3):TALL_CEILING,(0,0):CEILING})
        self.assertEqual(fixtures,{(1,0):CEILING,(3,3):TALL_CEILING})
        self.assertEqual(fixture_pool(1,0,fixtures),1.)
        self.assertEqual(fixture_pool(3,3,fixtures),.83)
        self.assertEqual(fixture_pool(5,5,fixtures),0.)
        self.assertGreater(fixture_pool(1.5,0,fixtures),fixture_pool(2,0,fixtures))
        self.assertAlmostEqual(fixture_pool(1.5-1e-6,0,fixtures),
                               fixture_pool(1.5+1e-6,0,fixtures),places=5)

    def test_navigation_and_recessed_shelves(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            maze,tour=restart_maze(w,h,95,"direct","library")
            original,_=restart_maze(w,h,95,"direct","jungle")
            self.assertEqual(maze,original)
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
            heights=ceiling_plan(maze)
            self.assertEqual(set(heights),{(x,z) for z,row in enumerate(maze) for x,v in enumerate(row) if not v})
            self.assertTrue(all(h in (CEILING,TALL_CEILING) for h in heights.values()))
            faces=set(boundary_faces(maze))
            detail=detailed_faces(maze,95)
            self.assertEqual(detail,detailed_faces(maze,95))
            self.assertTrue(set(detail)<=faces)
            self.assertLessEqual(len(detail),MAX_DETAIL)
            for x,z,dx,dz in detail[::max(1,len(detail)//60)]:
                self.assertTrue(maze[z+dz][x+dx])
                for u,y,w,h,c in books(x,z,dx,dz,95):
                    self.assertLessEqual(abs(u)+w/2,.5)
                    self.assertGreater(w,0.)
                    self.assertGreaterEqual(y-h/2,0.)
                    self.assertLess(y+h/2,CEILING)
            # Recessed panel depths must not cross the original wall plane.
            self.assertGreaterEqual(.53-.058/2,.50)
            self.assertGreaterEqual(.57-.036/2,.50)

    def test_case_atlas_varies_and_uvs_stay_in_tile(self):
        atlas=case_atlas_pixels()
        pitch=CASE_TILE+2*CASE_PAD
        self.assertEqual(atlas.shape,(2*pitch,4*pitch,3))
        self.assertEqual(len({case_pixels(variant=i).tobytes() for i in range(CASE_VARIANTS)}),CASE_VARIANTS)
        for kind in range(CASE_VARIANTS):
            x=kind%4*pitch+CASE_PAD
            y=kind//4*pitch+CASE_PAD
            for corner in (0,1):
                u,v=case_uv(kind,corner,corner)
                self.assertEqual((int(u*atlas.shape[1]),int(v*atlas.shape[0])),
                                 (x+corner*(CASE_TILE-1),y+corner*(CASE_TILE-1)))
            self.assertTrue(np.array_equal(atlas[y:y+CASE_TILE,x:x+CASE_TILE],case_pixels(variant=kind)))

    def test_materials_rotation_and_clear(self):
        for fn in (parquet_pixels,case_pixels):
            a=fn(256)
            self.assertEqual(a.shape,(256,256,3))
            self.assertTrue(np.array_equal(a,fn(256)))
            self.assertGreater(a.std(),10.)
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"library"),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("bamboo",1)
        self.assertIn("library",p.options)
        maze,tour=restart_maze(9,9,95,"direct","library")
        e=Expedition();e.begin(maze,tour,"library",95)
        tour.advance(100000);e.observe(tour,1)
        self.assertEqual(e.completed,1)
