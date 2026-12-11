import unittest
from station_battle import StationGame
from battle import Rock
from engine import Shot,W,H
from mines import Mine

OFF=(False,)*5
class StationCombatTests(unittest.TestCase):
    def clean(self,**kw):
        g=StationGame(seed=9,**kw);g.rocks=[None]*17;g.rocks[0]=Rock(10,10,3,3,4,0);g.mines.slots=[None]*6
        for s in g.station.ships:s.entry=0
        return g
    def test_first_wave_and_mode(self):
        for drone in (True,False):
            g=StationGame(seed=3,drone=drone)
            self.assertEqual(g.station.drone,drone);self.assertEqual(g.wave,1)
            self.assertEqual(sum(r is not None for r in g.rocks),3)
            self.assertEqual([s.entry for s in g.station.ships],[0x50]*2)
    def test_shots_both_score(self):
        g=self.clean()
        for i in (0,1):
            g.rocks[i+1]=Rock(1000+i*1000,1000,0,0,1,0)
            g.station.ships[i].shots.append(Shot(1000+i*1000,1000,0,0))
        g.tick_station(OFF,OFF)
        self.assertEqual(g.score,200);self.assertTrue(all(not s.shots for s in g.station.ships))
    def test_mine_hits_both(self):
        g=self.clean();g.mines.slots[5]=Mine(1000,1000,32,6)
        for s in g.station.ships:s.shots.append(Shot(1000,1000,0,0))
        g.tick_station(OFF,OFF);self.assertEqual(g.mines.slots[5].color,3)
    def test_enemy_bullet_hits_green(self):
        g=self.clean();s=g.station.ships[1];g.saucers.shots[0]=[Shot(s.x,s.y,0,0)]
        g.tick_station(OFF,OFF);self.assertTrue(s.damaged);self.assertFalse(g.station.ships[0].damaged)
        self.assertEqual(g.lives,3);self.assertFalse(g.saucers.shots[0])
    def test_rock_ram_scores_and_partial(self):
        g=self.clean();s=g.station.ships[0];g.rocks[1]=Rock(s.x,s.y,0,0,1,0)
        g.tick_station(OFF,OFF);self.assertTrue(s.damaged);self.assertEqual(g.score,100)
    def test_pair_bounce(self):
        g=self.clean();st=g.station;st.angular=123;st.vx=0x345;st.vy=-0x456;st.ships[0].shield=True
        r=Rock(100,100,7,-8,4,0)
        self.assertEqual(g.damage_end(0,1,r),'shield');self.assertEqual(st.angular,-123)
        self.assertEqual((st.vx,st.vy),(0x745,-0x756));self.assertEqual((r.vx,r.vy),(-3,-5))
        g.previous_contacts=g.contacts;g.contacts=[set(),set()];g.damage_end(0,1,r);self.assertEqual(st.angular,-123)
    def test_shot_no_velocity_swap(self):
        g=self.clean();s=g.station;s.angular=42;s.ships[1].shield=True
        v=s.vx,s.vy;g.damage_end(1,30);self.assertEqual((s.vx,s.vy),v);self.assertEqual(s.angular,-42)
    def test_respawn(self):
        g=self.clean();g.damage_end(0,force=True)
        for _ in range(145):g.tick_station(OFF,OFF)
        g.damage_end(0,force=True);self.assertTrue(g.lost)
        for _ in range(900):
            g.tick_station(OFF,OFF)
            if not g.lost:break
        self.assertFalse(g.lost);self.assertEqual(g.lives,2);self.assertTrue(all(not s.damaged for s in g.station.ships))
        self.assertEqual([s.entry for s in g.station.ships],[0x50]*2)
    def test_safe_entry(self):
        g=self.clean();g.rocks[1]=Rock(W//2,H//2,0,0,4,0);self.assertFalse(g.safe_entry())
        g.rocks[1].x=W//2+5*256;g.rocks[1].vx=4;self.assertTrue(g.safe_entry())
    def test_long_runs(self):
        for drone in (True,False):
            g=StationGame(seed=13,drone=drone,invincible=True)
            for i in range(10000):g.tick_station((i%13<4,False,True,i%7==0,False),(False,i%17<5,True,i%11==0,False))
            self.assertFalse(g.over);self.assertGreater(g.score,0)
    def test_last_life(self):
        g=self.clean(initial_lives=1);g.damage_end(0,force=True);g.damage_end(1,force=True)
        for _ in range(900):g.tick_station(OFF,OFF)
        self.assertTrue(g.over);self.assertEqual(g.lives,0)
