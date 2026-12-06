import unittest
import numpy as np
from environment_skies import panorama,SKIES
from environment_zones import zone,zone_index,ZONES,ceiling_heights,ceiling_steps,textile_variant
from main import restart_maze
from hotel import CEILING as HOTEL_CEILING
from mall import CEILING as MALL_CEILING

class EnvironmentTests(unittest.TestCase):
    def test_distinct_periodic_sky_panoramas(self):
        images=[]
        for theme in SKIES:
            a=panorama(theme,256,128)
            self.assertEqual(a.shape,(128,256,3))
            self.assertEqual(a.dtype,np.uint8)
            self.assertTrue(np.array_equal(a,panorama(theme,256,128)))
            self.assertGreater(a.std(),8)
            # Adjacent longitude seam columns should match as closely as
            # neighboring samples, except for isolated point stars.
            a=a.astype(float)
            self.assertLess(np.median(np.abs(a[:,0]-a[:,-1])),4.)
            self.assertLess(np.abs(a[:,0]-a[:,-1]).mean(),8.)
            images.append(a)
        for i,a in enumerate(images):
            for b in images[i+1:]:
                self.assertGreater(np.abs(a-b).mean(),12.)

    def test_zones_stable_and_distinct(self):
        for theme,profiles in ZONES.items():
            selected={zone(theme,x,z,95) for x in range(0,101,5) for z in range(0,101,5)}
            self.assertEqual(selected,set(profiles))
            self.assertEqual(zone_index(10,10,95),zone_index(14,14,95))
            self.assertEqual(zone(theme,10,10,95),zone(theme,10,10,95))

    def test_ceiling_changes_are_sealed_and_route_preserving(self):
        for theme,base in (("hotel",HOTEL_CEILING),("mall",MALL_CEILING)):
            maze,tour=restart_maze(21,21,95,theme=theme)
            before=[row[:] for row in maze]
            heights=ceiling_heights(maze,theme,base)
            self.assertEqual(set(heights),{(x,z) for z,row in enumerate(maze) for x,v in enumerate(row) if not v})
            self.assertEqual(min(heights.values()),base)
            self.assertGreater(max(heights.values()),base)
            edges=list(ceiling_steps(heights))
            expected={(frozenset(((x,z),(x+dx,z+dz)))) for (x,z),y in heights.items()
                      for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)) if (x+dx,z+dz) in heights and heights[x+dx,z+dz]!=y}
            actual=[frozenset(((x,z),(x+dx,z+dz))) for x,z,dx,dz,lo,hi in edges]
            self.assertEqual(len(actual),len(set(actual)))
            self.assertEqual(set(actual),expected)
            self.assertEqual(maze,before)
            self.assertTrue(all(p in heights for p in tour.path))

    def test_original_alternate_textiles(self):
        source=np.full((128,128,3),100,dtype=np.uint8)
        for kind in ("carpet","wallpaper"):
            a=textile_variant(source,kind)
            self.assertEqual(a.shape,source.shape)
            self.assertTrue(np.array_equal(a,textile_variant(source,kind)))
            self.assertGreater(a.std(),3.)
            self.assertTrue(np.array_equal(source,np.full_like(source,100)))


    def test_outdoor_masonry_and_sky_direction(self):
        from outdoor_materials import masonry_pixels,wall_light,PROFILES
        a=masonry_pixels("twilight")
        b=masonry_pixels("sanctuary")
        self.assertEqual(a.shape,(256,256,3))
        self.assertTrue(np.array_equal(a,masonry_pixels("twilight")))
        self.assertGreater(np.abs(a.astype(float)-b).mean(),20.)
        for theme in PROFILES:
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                low=wall_light(theme,dx,dz,0.)
                high=wall_light(theme,dx,dz,1.4)
                self.assertTrue(all(0<=l<=h<=1 for l,h in zip(low,high)))
            self.assertNotEqual(wall_light(theme,1,0,1.4),wall_light(theme,-1,0,1.4))
