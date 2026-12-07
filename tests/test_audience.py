import unittest
from audience import WorldPoll
from astral import Journey,SECRET_WORLD,NORMAL_WORLDS


class AudienceTests(unittest.TestCase):
    def test_choices_selection_and_manual_skip(self):
        p=WorldPoll()
        p.begin("classic",1)
        self.assertEqual(p.options,("twilight","sanctuary","backrooms"))
        self.assertTrue(p.select(3))
        self.assertEqual(p.snapshot()["selected"],"backrooms")
        self.assertNotIn("votes",p.snapshot())
        self.assertFalse(p.select(9))
        self.assertIsNone(p.consume(False))
        self.assertIsNone(p.snapshot())
        p.begin("twilight",2)
        self.assertTrue(p.select(2))
        self.assertTrue(p.select(0))
        self.assertIsNone(p.consume(True))

    def test_choice_affects_only_completed_journey(self):
        j=Journey("journey",True)
        self.assertEqual(j.advance(False,False,"overgrowth"),"twilight")
        self.assertEqual(j.advance(True,False,"overgrowth"),"overgrowth")
        self.assertEqual(j.advance(True,False,SECRET_WORLD),"poolrooms")
        self.assertEqual(j.advance(True,False),"hotel")
        self.assertEqual(j.advance(True,False),"mall")
        self.assertEqual(j.advance(True,False),"tower")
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
        self.assertEqual(Journey("classic",True).advance(True,False,"overgrowth"),"classic")

    def test_secret_detour_preserves_selected_return(self):
        j=Journey("journey",True)
        p=WorldPoll()
        p.begin(j.current,1)
        p.select(3)
        self.assertEqual(j.advance(True,True,p.consume(True)),SECRET_WORLD)
        p.begin(j.current,2)
        self.assertIsNone(p.snapshot())
        self.assertFalse(p.select(1))
        self.assertEqual(j.advance(True,True,"overgrowth"),"backrooms")
        self.assertEqual(j.advance(True,False),"overgrowth")
