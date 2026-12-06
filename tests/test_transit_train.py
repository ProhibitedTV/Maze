import unittest
from transit_train import train_positions,car_count,CAR_LENGTH,CAR_WIDTH,CAR_GAP,TRACK_CENTER,PERIOD,MAX_CARS
from transit import PLATFORM_EDGE,TRACK_BACK
from atmosphere import Atmosphere,NEUTRAL

class TrainTests(unittest.TestCase):
    def test_seeded_bounded_motion(self):
        for w in (5,9,21,101,201):
            for seed in (0,95,97):
                self.assertEqual(train_positions(w,seed,0),())
                self.assertEqual(train_positions(w,seed,119),())
                self.assertLessEqual(car_count(w),MAX_CARS)
                samples=[train_positions(w,seed,t*.25) for t in range(280)]
                self.assertTrue(any(samples))
                for i,positions in enumerate(samples):
                    self.assertEqual(positions,train_positions(w,seed,i*.25+PERIOD))
                    self.assertLessEqual(len(positions),car_count(w))
                    self.assertTrue(all(x+CAR_LENGTH/2>.5 and x-CAR_LENGTH/2<w-1.5 for x in positions))
                    self.assertTrue(all(abs((b-a)-(CAR_LENGTH+CAR_GAP))<1e-9 for a,b in zip(positions,positions[1:])))
        # Include the furthest projecting window and door trim in clearance.
        self.assertLess(TRACK_CENTER+CAR_WIDTH/2+.06,PLATFORM_EDGE)
        self.assertGreater(TRACK_CENTER-CAR_WIDTH/2-.06,TRACK_BACK)

    def test_train_time_independent_of_atmosphere_setting(self):
        for enabled in (True,False):
            a=Atmosphere("transit",95,enabled)
            a.advance(3.5)
            self.assertEqual(a.sample().transit_time,3.5)
            self.assertEqual(a.sample().transit_time,3.5)
            a.advance(240.)
            self.assertEqual(a.sample().transit_time,3.5)
        self.assertIsNone(Atmosphere("classic",95,False).sample().transit_time)
