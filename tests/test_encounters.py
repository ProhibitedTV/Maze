import unittest
from encounters import plan_wanderer
from main import restart_maze
from tour import Tour


class EncounterTests(unittest.TestCase):
    def test_seeded_placement_and_visibility(self):
        witnessed=0
        for seed in range(120):
            maze,tour=restart_maze(21,21,seed,"direct",theme="backrooms")
            plan=plan_wanderer(tour.path,seed)
            self.assertEqual(plan,plan_wanderer(tour.path,seed))
            if plan is None:
                continue
            witnessed+=1
            a=tour.path[plan.start]
            dx,dz=plan.direction
            self.assertEqual(plan.target,(a[0]+3*dx,a[1]+3*dz))
            self.assertNotIn(plan.target,tour.path[:plan.start+1])
            self.assertTrue(all(maze[a[1]+k*dz][a[0]+k*dx]==0 for k in range(4)))
            self.assertIsNone(plan.pose(tour))
            visible=False
            while not tour.finished:
                tour.advance(1/60)
                pose=plan.pose(tour)
                if pose:
                    visible=True
                    self.assertLess(tour.index+tour.progress,plan.start+1.65)
                    self.assertLessEqual(pose[2],.95)
                    self.assertGreater(pose[2],0)
            self.assertTrue(visible)
            self.assertIsNone(plan.pose(tour))
        self.assertGreater(witnessed,0)
        self.assertLess(witnessed,120)

    def test_short_or_turning_routes_do_not_spawn(self):
        for seed in range(30):
            self.assertIsNone(plan_wanderer(((1,1),(2,1),(2,2),(3,2),(3,3)),seed))
