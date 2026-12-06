import unittest
import math
from atmosphere import Atmosphere,NEUTRAL,PROFILES


class AtmosphereTests(unittest.TestCase):
    def test_classic_and_disabled_preserve_original(self):
        for theme,enabled in (("classic",True),("twilight",False)):
            a=Atmosphere(theme,95,enabled)
            a.advance(18.)
            self.assertEqual(a.sample(),NEUTRAL)

    def test_seeded_bounded_smooth_cycles(self):
        for theme,(fog,sky,dim,period) in PROFILES.items():
            a=Atmosphere(theme,95)
            b=Atmosphere(theme,95)
            self.assertNotEqual(a.sample(),Atmosphere(theme,96).sample())
            values=set()
            for _ in range(2400):
                x=a.sample()
                self.assertEqual(x,b.sample())
                values.add(x)
                self.assertTrue(fog[0]-1e-9<=x.fog_density<=fog[1]+1e-9)
                self.assertTrue(sky[0]-1e-9<=x.sky_multiplier<=sky[1]+1e-9)
                self.assertTrue(0<=x.dim<=dim+1e-9)
                a.advance(.1)
                b.advance(.1)
                y=a.sample()
                self.assertLess(abs(x.fog_density-y.fog_density),.001)
                self.assertLess(abs(x.sky_multiplier-y.sky_multiplier),.01)
                self.assertLess(abs(x.dim-y.dim),.004)
            self.assertGreater(len(values),100)
            start=Atmosphere(theme,95)
            start.advance(240.)
            self.assertEqual(start.sample(),Atmosphere(theme,95).sample())

    def test_pause_and_invalid_timestep(self):
        a=Atmosphere("backrooms",95)
        before=a.sample()
        a.advance(0)
        self.assertEqual(before,a.sample())
        for dt in (-1,math.inf,math.nan):
            with self.assertRaises(ValueError):
                a.advance(dt)
