import unittest
from main import restart_maze
from shaft_layout import fixture_cells,nearby_beams,MAX_BEAMS,viewer_weight
from liminal import light_plan

class ShaftLayoutTests(unittest.TestCase):
    def test_fixture_alignment_and_bounded_selection(self):
        for theme in ("backrooms","poolrooms","mall","classic"):
            for size in (5,21,201):
                maze,_=restart_maze(size,size,95,theme=theme)
                lights=fixture_cells(maze,theme,95)
                self.assertTrue(all(not maze[z][x] for x,z in lights))
                if theme=="classic":
                    self.assertFalse(lights)
                elif theme=="backrooms":
                    self.assertEqual(lights,light_plan(maze,95)[0])
                elif theme=="poolrooms":
                    self.assertTrue(all((x+2*z)%5==3 for x,z in lights))
                else:
                    self.assertTrue(all((x+z)%3==0 for x,z in lights))
                for eye in ((1,.62,1),(size//2,.62,size//2),(size-2,.62,size-2)):
                    selected=nearby_beams(lights,eye)
                    self.assertLessEqual(len(selected),MAX_BEAMS)
                    self.assertEqual(selected,nearby_beams(lights,eye))
                    self.assertTrue(set(selected)<=lights)
                    self.assertTrue(all((x-eye[0])**2+(z-eye[2])**2<=3.1**2 for x,z in selected))


    def test_viewer_weight_fades_inside_volume_and_at_range(self):
        p=(1,1)
        self.assertEqual(viewer_weight(p,(1,.62,1)),0.)
        self.assertEqual(viewer_weight(p,(1.5,.62,1)),0.)
        self.assertGreater(viewer_weight(p,(2,.62,1)),.9)
        self.assertEqual(viewer_weight(p,(3,.62,1)),1.)
        self.assertEqual(viewer_weight(p,(5,.62,1)),0.)
        values=[viewer_weight(p,(1+i*.01,.62,1)) for i in range(401)]
        self.assertTrue(all(0<=v<=1 for v in values))
        self.assertLess(max(abs(a-b) for a,b in zip(values,values[1:])),.04)
