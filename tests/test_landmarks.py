import unittest
from landmarks import plan_thresholds,threshold_boxes,Passage
from maze_generator import generate_maze
from pathfinding import find_neighbors


class LandmarkTests(unittest.TestCase):
    def test_thresholds_deterministic_clear_and_bounded(self):
        for size in (5,21,101,201):
            maze,start,end=generate_maze(size,size,seed=42)
            plan=plan_thresholds(maze,start,end,42)
            self.assertEqual(plan,plan_thresholds(maze,start,end,42))
            self.assertLessEqual(len(plan),24)
            for i,t in enumerate(plan):
                x,z=t.cell
                self.assertNotIn(t.cell,(start,end))
                self.assertEqual(len(find_neighbors(maze,t.cell)),2)
                for other in plan[:i]:
                    self.assertGreaterEqual(abs(x-other.cell[0])+abs(z-other.cell[1]),4)
                for center,size,material in threshold_boxes(t):
                    cx,cy,cz=center
                    sx,sy,sz=size
                    perpendicular,half=(cz-z,sz/2) if t.axis=="x" else (cx-x,sx/2)
                    if cy-sy/2<1.4:
                        self.assertGreaterEqual(abs(perpendicular)-half,.30-1e-8)
                    else:
                        self.assertGreaterEqual(cy-sy/2,1.4-1e-8)

    def test_passage_swaps_only_at_black_and_recovers(self):
        p=Passage()
        p.request()
        self.assertFalse(p.advance(p.HOLD))
        self.assertEqual(p.opacity,0)
        self.assertFalse(p.advance(p.OUT/2))
        self.assertAlmostEqual(p.opacity,.5)
        self.assertTrue(p.advance(p.OUT/2))
        self.assertEqual(p.opacity,1)
        p.request(immediate=True)
        self.assertFalse(p.advance(p.IN/2))
        self.assertAlmostEqual(p.opacity,.5)
        self.assertFalse(p.advance(p.IN/2))
        self.assertEqual(p.phase,"walk")
        self.assertEqual(p.opacity,0)
        self.assertFalse(p.advance(100))

    def test_manual_restart_fades_first(self):
        p=Passage()
        p.request(immediate=True)
        self.assertEqual(p.phase,"out")
        self.assertTrue(p.advance(p.OUT))
        self.assertEqual(p.opacity,1)
