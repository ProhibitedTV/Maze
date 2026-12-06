import json
import unittest
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from main import restart_maze
from expedition import Expedition,plan_relics
from spectator import Spectator


class ExpeditionTests(unittest.TestCase):
    def test_discovery_is_actual_and_never_repeated(self):
        maze,tour=restart_maze(21,21,95)
        e=Expedition()
        e.begin(maze,tour,"classic",95)
        self.assertEqual(e.relics,plan_relics(maze,tour.path[0],tour.path[-1],95))
        self.assertLessEqual(len(e.relics),12)
        self.assertEqual(len(e.visited),1)
        self.assertEqual(e.total_relics,0)
        tour.advance(100000)
        e.observe(tour,1)
        expected=set(tour.path)&set(e.relics)
        self.assertEqual(e.found,expected)
        self.assertEqual(e.total_relics,len(expected))
        self.assertEqual(e.completed,1)
        self.assertAlmostEqual(e.total_distance,len(tour.path)-1)
        e.observe(tour,0)
        self.assertEqual(e.total_relics,len(expected))
        self.assertEqual(e.completed,1)
        snapshot=e.snapshot(tour,"hold",False)
        self.assertNotIn("relic_locations",snapshot)
        self.assertNotIn("path",snapshot)
        self.assertLessEqual(len(snapshot["map"]["cells"]),625)
        self.assertLessEqual(len(snapshot["events"]),6)
        maze,new=restart_maze(5,5,96,theme="twilight")
        e.begin(maze,new,"twilight",96)
        self.assertEqual(e.completed,1)
        self.assertEqual(e.chapter,2)

    def test_manual_restart_does_not_count_as_completion(self):
        e=Expedition()
        maze,tour=restart_maze(5,5,95)
        e.begin(maze,tour,"classic",95)
        maze,tour=restart_maze(5,5,96)
        e.begin(maze,tour,"twilight",96)
        self.assertEqual(e.completed,0)
        self.assertEqual(e.chapter,2)

    def test_local_overlay_is_read_only(self):
        s=Spectator(0)
        try:
            self.assertEqual(s.server.server_address[0],"127.0.0.1")
            url=f"http://127.0.0.1:{s.port}"
            s.publish({"schema":1,"world":"classic"})
            with urlopen(url+"/state",timeout=2) as response:
                self.assertEqual(json.load(response)["world"],"classic")
                self.assertEqual(response.headers["Cache-Control"],"no-store")
            with urlopen(url,timeout=2) as response:
                self.assertIn(b"THE ENDLESS LABYRINTH",response.read())
            for request in (url+"/unknown",Request(url+"/state",data=b"{}",method="POST")):
                with self.assertRaises(HTTPError):
                    urlopen(request,timeout=2)
        finally:
            s.close()

    def test_feed_freshness_and_recovery(self):
        now=[10.]
        s=Spectator(0,clock=lambda:now[0])
        try:
            url=f"http://127.0.0.1:{s.port}/state"
            def stale():
                with self.assertRaises(HTTPError) as error:
                    urlopen(url,timeout=2)
                self.assertEqual(error.exception.code,503)
                self.assertEqual(json.load(error.exception),{"schema":1,"status":"unavailable"})
                self.assertEqual(error.exception.headers["Cache-Control"],"no-store")
            stale()
            s.publish({"schema":1,"phase":"paused","world":"tower"})
            now[0]=14.99
            with urlopen(url,timeout=2) as response:
                self.assertEqual(json.load(response)["phase"],"paused")
            now[0]=15.
            stale()
            s.publish({"schema":1,"phase":"paused","world":"tower"})
            with urlopen(url,timeout=2) as response:
                self.assertEqual(json.load(response)["world"],"tower")
            now[0]=19.
            s.publish({"schema":1,"phase":"walk","world":"tower"})
            now[0]=23.
            with urlopen(url,timeout=2) as response:
                self.assertEqual(json.load(response)["phase"],"walk")
        finally:
            s.close()
