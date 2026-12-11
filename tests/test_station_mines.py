import unittest
from station import Station
from engine import Shot,Flight,W,H
from battle import Game
from mines import Mine,mine_atan,mine_lines

class StationTests(unittest.TestCase):
    def test_start(self):
        s=Station();a,b=s.ships
        self.assertEqual((a.x,a.y,b.x,b.y),(W//2+254,H//2,W//2-254,H//2))
        self.assertEqual((s.bar,s.vx,s.vy,s.angular),(128,128,128,0))
    def test_drone_thrust(self):
        s=Station();s.tick();s.tick((False,False,True,False))
        self.assertEqual((s.vx,s.vy,s.angular,s.bar),(363,127,0,128))
    def test_drone_torque(self):
        s=Station();s.ships[0].angle=s.ships[1].angle=64
        s.tick((False,False,True,False));self.assertEqual(s.angular,38)
    def test_two_player_alternate(self):
        s=Station(False);s.ships[0].angle=s.ships[1].angle=64
        s.tick((False,False,True,False));self.assertEqual(s.angular,19)
        s.tick((False,)*4,(False,False,True,False));self.assertEqual(s.angular,-1)
    def test_controls_and_fire(self):
        s=Station();s.tick((True,False,True,True))
        self.assertEqual([p.angle for p in s.ships],[4,4]);self.assertEqual([len(p.shots) for p in s.ships],[1,1])
        s.tick((False,False,False,True));self.assertEqual([len(p.shots) for p in s.ships],[1,1])
    def test_long_run(self):
        for drone in (True,False):
            s=Station(drone)
            for i in range(10000):
                s.tick((i%5==0,i%13==0,i%3!=0,i%7==0),(i%7==0,i%11==0,i%5!=0,i%9==0))
                for p in s.ships:self.assertTrue(0<=p.x<W and 0<=p.y<H)

class MineTests(unittest.TestCase):
    def test_first_wave(self):
        g=Game(seed=7);self.assertEqual(sum(m is not None for m in g.mines.slots),1)
        m=g.mines.slots[5];self.assertEqual((m.color,m.top,m.turn),(1,0x22,6))
    def test_angle(self):self.assertEqual([mine_atan(*v) for v in [(10,0),(0,10),(-10,0),(0,-10),(0,0)]],[0,64,128,192,32])
    def test_stun_and_recovery(self):
        m=Mine(1000,1000,32,6,0,20,1,9,6);s=Shot(1000,1000,40,-20)
        self.assertFalse(m.hit(s));self.assertEqual((m.speed,m.vx,m.vy,m.color,m.x,m.y),(0,0,0,2,1040,980))
        m.steer(Flight(x=3000,y=980));self.assertEqual(m.speed,16)
    def test_seven_hits(self):
        m=Mine(1000,1000,32,6);s=Shot(1000,1000,0,0)
        for _ in range(6):self.assertFalse(m.hit(s))
        self.assertTrue(m.hit(s))
    def test_art(self):
        lines=list(mine_lines(1,1));self.assertEqual(len(lines),9);self.assertEqual(lines[0],(-8,0,-4,0,1,8));self.assertEqual(lines[-1][2:4],(-4,0))
    def test_color_decay(self):
        g=Game(seed=7,invincible=True);m=g.mines.slots[5];m.color=4;g.mines.tick(g,1023);self.assertEqual(m.color,3)
if __name__=='__main__':unittest.main()
