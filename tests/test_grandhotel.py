import unittest
from main import restart_maze
from grandhotel import hotel_fronts,MAX_ROOMS_PER_FLOOR
from expedition import Expedition
from astral import Journey
from audience import WorldPoll
from tower import RISE
from pathfinding import find_neighbors

class GrandHotelTests(unittest.TestCase):
    def test_shared_layout_and_safe_fronts(self):
        for size in (5,9,21,101,201):
            for seed in (7,95):
                maze,tour=restart_maze(size,size,seed,"direct","grandhotel")
                original,old=restart_maze(size,size,seed,"direct","tower")
                self.assertEqual(maze,original)
                self.assertEqual(tour.path,old.path)
                layout=tour.layout
                fronts=list(hotel_fronts(layout,seed))
                self.assertEqual(fronts,list(hotel_fronts(layout,seed)))
                self.assertEqual(len({f[0] for f in fronts}),len(fronts))
                self.assertLessEqual(len(fronts),2*(MAX_ROOMS_PER_FLOOR+1))
                self.assertEqual(sum(f[-1] for f in fronts),2)
                numbers=set()
                for cell,dx,dz,num,elevator in fronts:
                    floor=layout.floor(cell)
                    self.assertIn(floor,(0,1))
                    self.assertNotIn((dx,dz),layout.open_dirs(cell))
                    self.assertFalse(maze[cell[1]][cell[0]])
                    if not elevator:
                        self.assertTrue((floor+1)*100<num<(floor+2)*100)
                        self.assertNotIn(num,numbers)
                        numbers.add(num)
                self.assertTrue(all(b in find_neighbors(maze,a) for a,b in zip(tour.path,tour.path[1:])))
                exp=Expedition();exp.begin(maze,tour,"grandhotel",seed)
                tour.advance(100000);exp.observe(tour,1)
                self.assertTrue(tour.finished)
                self.assertEqual(exp.completed,1)
                self.assertEqual(tour.world_position[1],RISE)
                self.assertEqual(exp.snapshot(tour,"hold",False)["floor"],1)

    def test_journey_and_vote(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"grandhotel"),"grandhotel")
        self.assertEqual(j.advance(True,False),"jungle")
        self.assertEqual(j.advance(True,False),"redwood")
        self.assertEqual(j.advance(True,False),"desert")
        self.assertEqual(j.advance(True,False),"alpine")
        self.assertEqual(j.advance(True,False),"swamp")
        self.assertEqual(j.advance(True,False),"bamboo")
        self.assertEqual(j.advance(True,False),"library")
        self.assertEqual(j.advance(True,False),"classic")
        p=WorldPoll();p.begin("transit",1)
        self.assertIn("grandhotel",p.options)
