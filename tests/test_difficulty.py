import unittest
from battle import Game,rock_speed_limits
from station_battle import StationGame
from mines import mine_limits

class DifficultyTests(unittest.TestCase):
    def test_mode_mapping(self):
        for label,f,s in [('easy',1,1),('normal',2,1),('medium',2,2),('hard',3,3)]:
            self.assertEqual(Game(difficulty=label).difficulty_index,f)
            for drone in (True,False):
                self.assertEqual(StationGame(difficulty=label,drone=drone).difficulty_index,s)
    def test_station_normal_matches_easy(self):
        n=StationGame(seed=2);e=StationGame(seed=2,difficulty='easy')
        for wave in range(1,33):
            self.assertEqual((n.wave,n.level,n.min_speed,n.max_speed,n.rocks,n.mines.slots),(e.wave,e.level,e.min_speed,e.max_speed,e.rocks,e.mines.slots))
            n.new_wave();e.new_wave()
    def test_normal_limits(self):
        f=Game(seed=1);s=StationGame(seed=1)
        for _ in range(7):f.new_wave();s.new_wave()
        self.assertEqual((f.level,f.min_speed,f.max_speed),(9,19,25))
        self.assertEqual((s.level,s.min_speed,s.max_speed),(8,9,21))
    def test_max_rejected_carry(self):
        self.assertEqual(rock_speed_limits(32,2,30,60),(35,60))
    def test_station_mine_table(self):
        self.assertEqual(mine_limits(1,5,2,True),(0x13,5))
        self.assertEqual(mine_limits(2,5,2,False),(0x24,6))
    def test_comet_new_turn_not_written(self):
        g=StationGame(seed=1);g.comets.tick(g,1023)
        self.assertEqual(g.comets.turn,[32,32]);self.assertEqual(g.comets.top,[34,34]);self.assertEqual(g.comets.first,[35,35])
