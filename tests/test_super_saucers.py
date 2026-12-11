import unittest
from battle import Game,Rock
from station_battle import StationGame
from engine import W,H,Shot
from saucers import SUPER_TIMES,super_y,super_distance_next

OFF=(False,)*5
class SuperSaucerTests(unittest.TestCase):
    def setup_pair(self, cls=Game):
        g=cls(seed=13,invincible=True);g.level=3;g.wave=3
        g.rocks=[None]*17;g.rocks[0]=Rock(20,20,3,3,4,0)
        g.mines.slots=[None]*6
        f=g.saucers;self.assertTrue(f.enter(g,0,False,force_super=True));s,t=f.ships
        s.x=2000;s.y=1024;s.vx=32;s.vy=0;t.vy=0;f.sync_super()
        return g,f,s,t
    def test_formation(self):
        g,f,s,t=self.setup_pair()
        self.assertEqual(f.super_distance,7);self.assertEqual(f.super_time,4)
        self.assertTrue(s.simple and t.simple);self.assertEqual(t.y-s.y,7*256)
        self.assertEqual(t.x,s.x);self.assertEqual(t.vx,s.vx)
        f.shots=[[Shot(100,200,3,4)],[Shot(400,800,4,5)]];f.move_super(g,1)
        self.assertEqual(t.x,s.x);self.assertEqual(t.y-s.y,7*256)
        self.assertTrue(all(sh.x==s.x for shots in f.shots for sh in shots))
    def test_natural_eligibility(self):
        for level in (1,2,3,9):
            g=Game(seed=2);g.level=level;g.byte=lambda:0
            g.saucers.enter(g)
            self.assertEqual(g.saucers.super_active,level>=3)
        for blocked in ('onslaught','other slot'):
            g=Game(seed=2);g.level=9;g.byte=lambda:0
            if blocked=='onslaught':g.comtimer=1
            else:g.saucers.enter(g,1)
            g.saucers.enter(g)
            self.assertFalse(g.saucers.super_active)
    def test_both_directions_and_cap(self):
        for direction in (-1,1):
            g,f,s,t=self.setup_pair();s.x=0 if direction<0 else W-1;s.vx=direction*32;f.sync_super()
            f.move_super(g,1);self.assertEqual(f.super_distance,9)
            self.assertEqual(s.x,W-32 if direction<0 else 31)
            self.assertEqual(s.x,t.x);self.assertEqual(t.y-s.y,9*256)
            self.assertEqual(super_distance_next(16),17);self.assertEqual(super_distance_next(17),17)
    def test_fast_shots(self):
        g,f,s,t=self.setup_pair()
        for i in (0,1):
            f.ships[i].fire_delay=1;f.fire(g,i,18+i,1)
            sh=f.shots[i][0];self.assertEqual(sh.life,18);self.assertEqual(sh.vx,32)
            self.assertEqual(sh.vy,63 if i==0 else -64);self.assertEqual(f.fire_timers[i],4)
            for _ in range(4):f.ships[i].fire_delay=1;f.fire(g,i,18+i,1)
            self.assertEqual(len(f.shots[i]),2)
    def test_either_destroyed(self):
        for cls in (Game,StationGame):
            for i in (0,1):
                g,f,s,t=self.setup_pair(cls);target=f.ships[i];survivor=f.ships[1-i]
                shots=g.flight.shots if cls==Game else g.station.ships[0].shots
                shots.append(Shot(target.x,target.y,0,0));g.flight.frame=2;f.tick(g)
                self.assertFalse(f.super_active);self.assertEqual(target.explosion,160)
                self.assertIs(f.ships[1-i],survivor);self.assertEqual(g.score,320)
                self.assertFalse(shots)
    def test_bounce_redirect(self):
        g,f,s,t=self.setup_pair(StationGame);self.assertIs(f.bounce_body(1),s)
        f.destroy(g,0);self.assertIs(f.bounce_body(1),t)
    def test_exit_when_parked(self):
        g,f,s,t=self.setup_pair();g.respawn=1;s.x=W-1;s.vx=32;f.sync_super();f.move_super(g,1)
        self.assertFalse(f.super_active);self.assertEqual(f.ships,[None,None])
    def test_long_runs(self):
        for cls in (Game,StationGame):
            g,f,s,t=self.setup_pair(cls)
            for i in range(6000):
                if cls==Game:g.tick(i%13<4,False,True,i%7==0,False)
                else:g.tick_station((i%13<4,False,True,i%7==0,False),OFF)
            self.assertFalse(g.over)
