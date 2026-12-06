import unittest
from community import CommunityExpedition
from main import restart_maze
from expedition import Expedition


class CommunityTests(unittest.TestCase):
    def test_round_requires_all_goals_and_resets_without_double_counting(self):
        c=CommunityExpedition()
        self.assertFalse(c.observe(3,5,299.99))
        self.assertEqual(c.completed,0)
        self.assertTrue(c.observe(3,5,300))
        self.assertFalse(c.observe(3,5,300))
        self.assertEqual(c.snapshot()["round"],2)
        self.assertEqual([g["progress"] for g in c.snapshot()["goals"]],[0,0,0])
        self.assertTrue(c.observe(6,10,600))
        self.assertEqual(c.snapshot()["completed"],2)

    def test_observed_progress_and_manual_restart(self):
        e=Expedition()
        maze,tour=restart_maze(21,21,95)
        e.begin(maze,tour,"classic",95)
        self.assertEqual(e.community.snapshot()["goals"][0]["progress"],0)
        tour.advance(100000)
        e.observe(tour,1)
        s=e.snapshot(tour,"hold",False)["community"]
        self.assertEqual(s["goals"][0]["progress"],1)
        self.assertEqual(s["goals"][1]["progress"],min(e.total_relics,5))
        self.assertEqual(s["goals"][2]["progress"],round(min(e.total_distance,300),1))
        maze,tour=restart_maze(21,21,96)
        e.begin(maze,tour,"twilight",96)
        maze,tour=restart_maze(21,21,97)
        e.begin(maze,tour,"sanctuary",97)
        self.assertEqual(e.community.snapshot(),s)
