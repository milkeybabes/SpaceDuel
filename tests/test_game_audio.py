import unittest
from battle import Game
from station_battle import StationGame
from fighter_battle import FighterGame
from game_audio import GameAudio
from pokey_audio import RATE
from engine import FPS

class AudioIntegration(unittest.TestCase):
    def test_entry_all_modes(self):
        for cls,kw,n in [(Game,{},1),(StationGame,{'drone':True},2),(StationGame,{'drone':False},2),(FighterGame,{},2)]:
            g=cls(seed=1,**kw);self.assertEqual(g.sound_events[:n],['red_entry','green_entry'][:n]);a=GameAudio();a.frame(g,0);self.assertFalse(g.sound_events)
    def test_fire_only_on_real_shot(self):
        g=Game(seed=2);g.sound_events.clear();g.tick(fire=True);self.assertIn('red_fire',g.sound_events);g.sound_events.clear();g.tick(fire=True);self.assertNotIn('red_fire',g.sound_events)
    def test_fighter_shield_thrust(self):
        g=Game(seed=2);g.sound_events.clear();g.tick(thrust=True,shield=True);self.assertIn('thrust',g.sound_events);self.assertIn('red_shield',g.sound_events)
    def test_bonus_hum_start_stop(self):
        g=Game(seed=1);a=GameAudio();a.frame(g,0);g.start_onslaught();a.frame(g,1);self.assertEqual(a.core.seq.sfreq,255);self.assertEqual(a.core.chips[1].reg[8],1);g.new_wave();a.frame(g,2);self.assertEqual(a.core.chips[1].reg[8],0)
    def test_rock_and_ship_explosion(self):
        g=Game(seed=1);g.sound_events.clear();i=next(i for i,r in enumerate(g.rocks) if r);g.split(i);g.destroy_ship();self.assertEqual(g.sound_events,['explosion','explosion'])
    def test_audio_no_game_rng_change(self):
        g=StationGame(seed=3);a=GameAudio();g.station.fuse=100;r=g.rng.getstate();n=sum(len(a.frame(g,i)) for i in range(16));self.assertEqual(r,g.rng.getstate());self.assertEqual(n,int(16*RATE/FPS))
    def test_stop_fuse(self):
        a=GameAudio();g=Game(seed=4);g.sound_events=['red_fuse'];a.frame(g,0);g.sound_events=['stop_fuse'];a.frame(g,1);self.assertEqual(a.core.seq.point[0],0);self.assertEqual(a.core.chips[0].reg[1],0)
