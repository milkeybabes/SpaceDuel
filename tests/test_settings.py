import unittest,tempfile,json
from pathlib import Path
from settings import Settings,OPTIONS,settings_lines
from battle import Game
from fighter_battle import FighterGame
from station_battle import StationGame
from attract import Attract
class SettingsTests(unittest.TestCase):
    def test_default_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';self.assertEqual(Settings.load(p),Settings())
            s=Settings(6,'hard',15000);s.save(p);self.assertEqual(Settings.load(p),s)
            self.assertEqual(len(list(Path(d).iterdir())),1)
    def test_invalid_values(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json';p.write_text('{"lives": 99, "difficulty": "easy", "bonus": 0}')
            self.assertEqual(Settings.load(p),Settings(3,'easy',0));p.write_text('{bad');self.assertEqual(Settings.load(p),Settings())
    def test_cycling_and_vector_art(self):
        s=Settings()
        for i,(key,_,choices) in enumerate(OPTIONS):
            old=getattr(s,key)
            for _ in choices:
                s.change(i,1);self.assertTrue(list(settings_lines(s,i)))
            self.assertEqual(getattr(s,key),old)
    def test_modes_honor(self):
        for cls in (Game,FighterGame,StationGame):
            for bonus in (0,8000,10000,15000):
                g=cls(seed=2,**Settings(6,'hard',bonus).game_options())
                self.assertEqual(g.initial_lives,6);self.assertEqual(g.difficulty,'hard');self.assertEqual(g.bonus,bonus)
                old=g.lives;reserve=getattr(g,'fighters',[None])[0]
                for _ in range(160):g.award(100)
                if reserve:self.assertGreater(reserve.reserve,5) if bonus else self.assertEqual(reserve.reserve,5)
                else:self.assertGreater(g.lives,old) if bonus else self.assertEqual(g.lives,old)
    def test_attract_bonus_message(self):
        a=Attract(1,bonus=0);b=Attract(1,bonus=10000);self.assertLess(len(list(a.overlay())),len(list(b.overlay())))
