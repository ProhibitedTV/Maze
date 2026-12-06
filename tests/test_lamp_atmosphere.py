import unittest
from main import restart_maze
from liminal import light_plan
from lamp_atmosphere import failing_lamps,MAX_FAILING
from atmosphere import Atmosphere
from pathfinding import find_neighbors


class LampAtmosphereTests(unittest.TestCase):
    def test_seeded_bounded_disjoint_corridor_pools(self):
        for size in (5,21,101,201):
            maze,tour=restart_maze(size,size,95,theme="backrooms")
            fixtures,_=light_plan(maze,95)
            lamps=failing_lamps(maze,fixtures,95)
            self.assertTrue(lamps)
            self.assertEqual(lamps,failing_lamps(maze,fixtures,95))
            self.assertLessEqual(len(lamps),MAX_FAILING)
            occupied=set()
            for lamp in lamps:
                self.assertIn(lamp.cell,fixtures)
                self.assertIn(lamp.cell,lamp.cells)
                self.assertFalse(occupied.intersection(lamp.cells))
                occupied.update(lamp.cells)
                for p in lamp.cells:
                    self.assertTrue(p==lamp.cell or p in find_neighbors(maze,lamp.cell))
                    if p!=lamp.cell:
                        self.assertNotIn(p,fixtures)
                self.assertAlmostEqual(lamp.dim(0),lamp.dim(240))
                values=[lamp.dim(i*.1) for i in range(601)]
                self.assertTrue(all(0<=v<=1 for v in values))
                self.assertGreater(max(values),.99)
                self.assertLess(min(values),.001)
                self.assertLess(max(abs(a-b) for a,b in zip(values,values[1:])),.06)

    def test_local_clock_disabled_and_pause(self):
        self.assertIsNone(Atmosphere("backrooms",95,False).sample().lamp_time)
        self.assertIsNone(Atmosphere("hotel",95).sample().lamp_time)
        a=Atmosphere("backrooms",95)
        a.advance(3)
        self.assertEqual(a.sample().lamp_time,3)
        a.advance(0)
        self.assertEqual(a.sample().lamp_time,3)
        a.advance(240)
        self.assertEqual(a.sample().lamp_time,3)
