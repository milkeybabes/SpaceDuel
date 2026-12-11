import unittest
from battle import Game,Rock
from station_battle import StationGame
from comets import Comet,comet_lines,perimeter
from engine import W,H,Flight,Shot
OFF=(False,)*5
class CometTests(unittest.TestCase):
    def test_art(self):
        self.assertEqual(len(list(comet_lines(False,0))),10)
        self.assertEqual(len(list(comet_lines(True,7))),20)
        self.assertEqual(list(comet_lines(True,0)),[])
        self.assertEqual(set((c,z) for *_,c,z in comet_lines(False,6)),{(3,12)})
    def test_perimeter(self):
        for x,y in [(0,0),(31,23),(16,12),(2,22)]:
            t=Flight(x=x*256,y=y*256)
            for a in range(256):
                px,py=perimeter(a,t)
                self.assertTrue(px in (0,W-1) or py in (0,H-1))
                self.assertGreaterEqual(abs(px//256-x),2)
                self.assertGreaterEqual(abs(py//256-y),2)
    def test_transform(self):
        c=Comet(W-2,1000,0,0,vx=5)
        self.assertTrue(c.move(48,36));self.assertTrue(c.grown)
        self.assertEqual((c.x,c.top,c.turn),(3,48,36))
    def test_leaving(self):
        c=Comet(W-2,1000,0,0,vx=5,leaving=True)
        self.assertFalse(c.move(48,36));self.assertFalse(c.grown)
    def test_dwarf_straight(self):
        c=Comet(500,500,0,0);c.steer(Flight(x=500,y=2000),2)
        self.assertEqual((c.angle,c.speed,c.vx,c.vy),(0,6,2,0))
    def test_shot_and_score(self):
        g=Game(seed=7);g.rocks=[None]*17;g.rocks[0]=Rock(100,100,0,0,4,0);g.mines.slots=[None]*6
        c=Comet(1000,1000,0,0);g.comets.slots[0]=c;g.flight.shots=[Shot(1000,1000,0,0)]
        g.comets.tick(g,1);self.assertEqual(g.score,210);self.assertEqual(c.explosion,160);self.assertFalse(g.flight.shots)
        for i in range(200):g.comets.tick(g,i+2)
        self.assertIsNone(g.comets.slots[0])
    def test_station_shot(self):
        g=StationGame(seed=7);c=Comet(1000,1000,0,0);g.comets.slots[0]=c;g.station.ships[1].shots=[Shot(1000,1000,0,0)]
        g.comets.tick(g,1);self.assertEqual(g.score,200);self.assertEqual(g.comets.hits,[0,1])
    def test_forced_spawn(self):
        g=Game(seed=1);self.assertTrue(g.comets.enter(g,0,False));self.assertTrue(g.comets.enter(g,0,True));self.assertEqual(sorted(c.grown for c in g.comets.slots if c),[False,True])
    def test_normal_limit(self):
        g=Game(seed=1);self.assertTrue(g.comets.enter(g));self.assertFalse(g.comets.enter(g))
    def test_runs(self):
        for mode in ('fighter','solo','two'):
            g=Game(seed=13,invincible=True) if mode=='fighter' else StationGame(seed=13,invincible=True,drone=mode=='solo')
            g.new_wave();g.comets.enter(g,0,False);g.comets.enter(g,0,True)
            for i in range(6000):
                if mode=='fighter':g.tick(i%13<4,False,True,i%7==0,False)
                else:g.tick_station((i%13<4,False,True,i%7==0,False),OFF)
            self.assertFalse(g.over)
