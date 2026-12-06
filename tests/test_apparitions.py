import unittest
from encounters import plan_encounter,plan_wanderer,ThresholdApparition,APPARITION_WORLDS
from main import restart_maze

class ApparitionTests(unittest.TestCase):
    def test_original_distribution_and_rare_thresholds(self):
        found=0
        for theme in sorted(APPARITION_WORLDS):
            count=0
            for seed in range(80):
                maze,tour=restart_maze(21,21,seed,"direct",theme)
                plan=plan_encounter(tour,seed,theme)
                self.assertEqual(plan,plan_encounter(tour,seed,theme))
                original=plan_wanderer(tour.path,seed)
                if original is not None:
                    self.assertEqual(plan,original)
                if not isinstance(plan,ThresholdApparition):
                    continue
                count+=1
                c=plan.corridor
                self.assertNotIn(c.target,tour.path[:c.start+1])
                x,z=tour.path[c.start]
                dx,dz=c.direction
                self.assertTrue(all(not maze[z+i*dz][x+i*dx] for i in range(4)))
                seen=False
                while not tour.finished:
                    tour.advance(1/30)
                    pose=plan.pose(tour)
                    if pose and pose[2]>=.6:
                        seen=True
                self.assertTrue(seen)
                self.assertIsNone(plan.pose(tour))
            self.assertLess(count,40)
            found+=count
        self.assertGreater(found,0)

    def test_multilevel_never_uses_atlas_coordinates(self):
        for seed in range(30):
            _,tour=restart_maze(9,9,seed,"direct","tower")
            self.assertIsNone(plan_encounter(tour,seed,"tower"))
