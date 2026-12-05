import unittest
import numpy as np
from maze_generator import generate_maze
from pathfinding import explore_path,find_path,find_neighbors
from liminal import open_rooms,light_plan,wallpaper_pixels,carpet_pixels,LAMP_BOTTOM,CEILING_HEIGHT


class LiminalTests(unittest.TestCase):
    def test_rooms_preserve_connectivity_and_bounds(self):
        for w,h in ((5,5),(21,31),(101,101),(201,201)):
            maze,start,end=generate_maze(w,h,seed=95)
            original=[r[:] for r in maze]
            rooms=open_rooms(maze,95)
            duplicate=[r[:] for r in original]
            self.assertEqual(rooms,open_rooms(duplicate,95))
            self.assertEqual(maze,duplicate)
            self.assertIn((2,2),rooms)
            self.assertLessEqual(len(rooms),48)
            self.assertTrue(all(maze[0]) and all(maze[-1]))
            self.assertTrue(all(row[0] and row[-1] for row in maze))
            self.assertTrue(all(maze[z][x]<=original[z][x] for z in range(h) for x in range(w)))
            for x,z in rooms:
                self.assertTrue(all(maze[z+dz][x+dx]==0 for dx in (-1,0,1) for dz in (-1,0,1)))
            route=explore_path(start,end,maze,seed=95)
            self.assertEqual((route[0],route[-1]),(start,end))
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(route,route[1:])))
            self.assertTrue(find_path(start,end,maze))

    def test_lights_stay_in_corridors_and_above_walking_volume(self):
        maze,_,_=generate_maze(21,21,seed=95)
        open_rooms(maze,95)
        lamps,light=light_plan(maze,95)
        self.assertEqual((lamps,light),light_plan(maze,95))
        self.assertTrue(lamps)
        self.assertTrue(all(maze[z][x]==0 for x,z in lamps))
        self.assertEqual(len(light),sum(r.count(0) for r in maze))
        self.assertTrue(all(.43<=v<=1. for v in light.values()))
        self.assertTrue(all(light[p]==1. for p in lamps))
        self.assertGreater(LAMP_BOTTOM,1.4)
        self.assertLess(LAMP_BOTTOM,CEILING_HEIGHT)

    def test_original_material_tiles(self):
        for generate in (wallpaper_pixels,carpet_pixels):
            pixels=generate()
            self.assertEqual(pixels.shape,(128,128,3))
            self.assertEqual(pixels.dtype,np.uint8)
            self.assertTrue(np.array_equal(pixels,generate()))
            self.assertGreater(float(pixels.std()),2.)
