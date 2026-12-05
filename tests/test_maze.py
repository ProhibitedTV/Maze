import math
import unittest
from collections import deque
import numpy as np
from maze_generator import generate_maze
from pathfinding import find_path,find_neighbors,explore_path
from tour import Tour
from camera import Camera


class MazeTests(unittest.TestCase):
    def test_connected_perfect_mazes(self):
        for w,h in [(3,3),(5,11),(21,21),(101,61)]:
            for seed in range(5):
                grid,start,end=generate_maze(w,h,seed=seed)
                self.assertEqual(grid,generate_maze(w,h,seed=seed)[0])
                self.assertTrue(all(grid[0]) and all(grid[-1]))
                self.assertTrue(all(row[0] and row[-1] for row in grid))
                seen={start}
                queue=deque([start])
                edges=0
                while queue:
                    cell=queue.popleft()
                    for neighbor in find_neighbors(grid,cell):
                        edges+=1
                        if neighbor not in seen:
                            seen.add(neighbor)
                            queue.append(neighbor)
                self.assertEqual(len(seen),sum(row.count(0) for row in grid))
                self.assertEqual(edges//2,len(seen)-1)
                path=find_path(start,end,grid)
                self.assertEqual((path[0],path[-1]),(start,end))
                self.assertTrue(all(b in find_neighbors(grid,a) for a,b in zip(path,path[1:])))

    def test_invalid_and_unreachable(self):
        for dims in [(2,3),(4,5),(3,0)]:
            with self.assertRaises(ValueError):
                generate_maze(*dims)
        self.assertEqual(find_path((0,0),(2,0),[[0,1,0]]),[])
        self.assertEqual(find_path((1,0),(0,0),[[0,1]]),[])
        self.assertEqual(find_path((0,0),(0,0),[[0]]),[(0,0)])

    def test_tour_turns_at_center_and_is_frame_independent(self):
        path=[(1,1),(2,1),(2,2),(3,2)]
        a,b=Tour(path,speed=1,turn_speed=math.pi),Tour(path,speed=1,turn_speed=math.pi)
        a.advance(1.25)
        self.assertEqual(a.position,(2,1))
        for _ in range(125):
            b.advance(.01)
        np.testing.assert_allclose(a.position,b.position,atol=1e-6)
        self.assertAlmostEqual(a.yaw,b.yaw)
        a.advance(10)
        self.assertTrue(a.finished)
        self.assertEqual(a.position,(3,2))

    def test_camera_world_and_sky_rotation(self):
        camera=Camera()
        camera.follow((4,8),0)
        view=camera.get_view_matrix()
        np.testing.assert_allclose(view @ [4,.62,8,1],[0,0,0,1],atol=1e-6)
        sky=camera.get_view_matrix_without_translation()
        camera.follow((10,20),0)
        np.testing.assert_allclose(sky,camera.get_view_matrix_without_translation())
        camera.follow((10,20),math.pi/2)
        self.assertFalse(np.allclose(sky,camera.get_view_matrix_without_translation()))
        np.testing.assert_allclose(camera.get_view_matrix_without_translation()[:3,3],0)


    def test_exploration_follows_corridors_and_backtracks(self):
        backtracked=False
        for seed in range(30):
            maze,start,end=generate_maze(21,21,seed=seed)
            route=explore_path(start,end,maze,seed=seed)
            self.assertEqual(route,explore_path(start,end,maze,seed=seed))
            self.assertEqual((route[0],route[-1]),(start,end))
            self.assertNotIn(end,route[:-1])
            self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(route,route[1:])))
            self.assertLessEqual(len(route),2*sum(row.count(0) for row in maze)-1)
            self.assertGreaterEqual(len(route),len(find_path(start,end,maze)))
            backtracked |= len(set(route))<len(route)
        self.assertTrue(backtracked)

    def test_exploration_invalid_and_unreachable(self):
        self.assertEqual(explore_path((0,0),(2,0),[[0,1,0]]),[])
        self.assertEqual(explore_path((1,0),(0,0),[[0,1]]),[])
        self.assertEqual(explore_path((0,0),(0,0),[[0]]),[(0,0)])
