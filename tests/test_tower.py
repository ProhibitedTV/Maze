import unittest
import math
from collections import deque
from main import restart_maze
from tower import TowerLayout,RISE,RUN,HEADROOM,generate_tower
from pathfinding import find_neighbors
from expedition import Expedition
from astral import Journey
from audience import WorldPoll


class TowerTests(unittest.TestCase):
    def test_two_floors_and_single_connected_stair(self):
        for w,h in ((5,5),(9,13),(21,21),(101,61),(201,201)):
            for seed in (7,95):
                maze,start,end=generate_tower(w,h,seed)
                self.assertEqual((maze,start,end),generate_tower(w,h,seed))
                layout=TowerLayout(maze)
                self.assertEqual(layout.width,w)
                self.assertTrue(all(maze[0]) and all(maze[-1]))
                self.assertTrue(all(row[0] and row[-1] for row in maze))
                seen={start}
                queue=deque([start])
                while queue:
                    p=queue.popleft()
                    a=layout.world(p)
                    for n in find_neighbors(maze,p):
                        b=layout.world(n)
                        self.assertAlmostEqual(abs(a[0]-b[0])+abs(a[2]-b[2]),1.)
                        self.assertLessEqual(abs(a[1]-b[1]),RISE/(RUN-1)+1e-9)
                        if n not in seen:
                            seen.add(n)
                            queue.append(n)
                self.assertIn(end,seen)
                self.assertEqual(len(seen),sum(row.count(0) for row in maze))
                self.assertEqual(sum(layout.floor(p)<0 for p in seen),RUN+3)
                self.assertEqual(len({layout.world(p) for p in seen}),len(seen))
                self.assertEqual(layout.world(start)[1],0)
                self.assertEqual(layout.world(end)[1],RISE)
        self.assertGreater(RISE,HEADROOM)

    def test_continuous_elevation_and_floor_aware_completion(self):
        maze,tour=restart_maze(9,9,95,mode="direct",theme="tower")
        other=restart_maze(9,9,95,mode="direct",theme="tower")[1]
        exp=Expedition()
        exp.begin(maze,tour,"tower",95)
        self.assertEqual(exp.snapshot(tour,"walk",False)["floor"],0)
        self.assertTrue(all(tour.layout.floor(p)>=0 for p in exp.relics))
        prev=tour.world_position
        heights=[]
        floors=set()
        while not tour.finished:
            tour.advance(.05)
            pos=tour.world_position
            self.assertLessEqual(math.dist(prev,pos),tour.speed*.05+1e-8)
            prev=pos
            heights.append(pos[1])
            exp.observe(tour,.05)
            floors.add(exp.snapshot(tour,"walk",False)["floor"])
        self.assertTrue(any(0<y<RISE for y in heights))
        self.assertEqual(floors,{-1,0,1})
        self.assertEqual(exp.completed,1)
        self.assertEqual(exp.snapshot(tour,"walk",False)["floor"],1)
        self.assertAlmostEqual(exp.total_distance,tour.distance_traveled)
        self.assertGreater(tour.distance_traveled,len(tour.path)-1)
        other.advance(10000)
        self.assertEqual(other.world_position,tour.world_position)
        self.assertAlmostEqual(other.distance_traveled,tour.distance_traveled)
        self.assertTrue(any("Reached floor 2" in e["text"] for e in exp.events))

    def test_rotation(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,False,"tower"),"tower")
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
        p.begin("mall",1)
        self.assertIn("tower",p.options)
