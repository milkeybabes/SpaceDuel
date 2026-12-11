import unittest
from collections import defaultdict
from types import SimpleNamespace
from play import keyboard_controls
from high_scores import ScoreBook
from station import Station

KEYS = ('a','d','w','f','SPACE','LCTRL','RCTRL','s','LSHIFT','RSHIFT','LEFT','RIGHT','UP','DOWN')
PG = SimpleNamespace(**{'K_'+key: i for i,key in enumerate(KEYS)})

def controls(solo,*keys):
    return keyboard_controls(defaultdict(bool,{getattr(PG,'K_'+key):True for key in keys}),PG,solo)

class KeyboardTests(unittest.TestCase):
    def test_solo_shield_aliases(self):
        for key in ('s','DOWN','LSHIFT','RSHIFT'):
            with self.subTest(key=key):
                self.assertEqual(controls(True,key),((False,False,False,False,True),(False,)*5))
    def test_multiplayer_shields_are_independent(self):
        for key in ('s','LSHIFT'):
            self.assertEqual(tuple(p[4] for p in controls(False,key)),(True,False))
        for key in ('DOWN','RSHIFT'):
            self.assertEqual(tuple(p[4] for p in controls(False,key)),(False,True))
        self.assertEqual(tuple(p[4] for p in controls(False,'LSHIFT','RSHIFT')),(True,True))
    def test_solo_cursor_aliases(self):
        self.assertEqual(controls(True,'a','w','f','s'),controls(True,'LEFT','UP','LCTRL','RSHIFT'))
        self.assertEqual(controls(True,'d'),controls(True,'RIGHT'))
    def test_multiplayer_movement_and_fire_unchanged(self):
        self.assertEqual(controls(False,'a','w','f','RIGHT','UP','RCTRL'),((True,False,True,True,False),(False,True,True,True,False)))
    def test_solo_station_mirrors_shield(self):
        for key in ('LSHIFT','RSHIFT'):
            st=Station(True)
            st.tick(*controls(True,key))
            self.assertTrue(all(s.shield for s in st.ships))
    def test_initials_shift_confirmation(self):
        for mode,key,player in [(1,'RSHIFT',0),(3,'LSHIFT',0),(0,'RSHIFT',1),(2,'RSHIFT',1),(2,'LSHIFT',0)]:
            with self.subTest(mode=mode,key=key):
                entry=ScoreBook().qualify(mode,(12340,11230))
                for _ in range(3):entry.tick(controls(mode in (1,3),key))
                self.assertEqual(entry.index[player],1)
                if mode in (0,2):self.assertEqual(entry.index[1-player],0)
