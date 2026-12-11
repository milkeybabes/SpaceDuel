import unittest
from menu import Selector, menu_lines, selector_lines
from menu_art import BOXES, PICTURES, FLASH_BOXES

class MenuTests(unittest.TestCase):
    def test_free_play_requires_select(self):
        s=Selector();self.assertEqual(s.credits,2);self.assertIsNone(s.start())
        s.select();self.assertEqual(s.start(),1);s.open();self.assertEqual(s.credits,2)
    def test_original_order(self):
        s=Selector(); modes=[]
        for _ in range(5):s.select();modes.append(s.selected)
        self.assertEqual(modes,[1,3,2,0,1])
    def test_paid_single_credit(self):
        s=Selector(False);s.select();self.assertTrue(s.locked);self.assertIsNone(s.start());s.coin()
        s.select();self.assertEqual(s.selected,1);s.select();self.assertEqual(s.selected,3)
        s.select();self.assertEqual(s.selected,1);self.assertEqual(s.start(),1);self.assertEqual(s.credits,0)
    def test_paid_two_player(self):
        s=Selector(False);s.coin();s.coin();s.select();s.select();s.select()
        self.assertEqual(s.start(),2);self.assertEqual(s.credits,0)
        s.open();s.coin();s.select();self.assertEqual(s.selected,1)
    def test_last_mode(self):
        s=Selector();s.select();s.select();self.assertEqual(s.start(),3);s.open();s.select();self.assertEqual(s.selected,3)
    def test_credit_limit(self):
        s=Selector(False)
        for _ in range(25):s.coin()
        self.assertEqual(s.credits,18)
    def test_original_geometry(self):
        self.assertEqual(len(BOXES),6);self.assertEqual([len(PICTURES[i]) for i in range(4)],[40,21,41,41]);self.assertEqual(len(FLASH_BOXES),16)
    def test_highlight_phase(self):
        locked=list(menu_lines(2,1,4,True));unlocked=list(menu_lines(2,1,4,False))
        self.assertNotEqual(locked,unlocked);self.assertEqual(sum(x[4:]==(4,14) for x in unlocked),16)
    def test_zero_credit_prompt(self):
        s=Selector(False);self.assertTrue(list(selector_lines(s)));s.frame=32;self.assertFalse(list(selector_lines(s)))
