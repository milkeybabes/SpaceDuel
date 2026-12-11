import unittest
from battle import Game,Rock
from engine import Shot
from saucers import atan8,contact,SSPOS

class SaucerTests(unittest.TestCase):
    def test_atan(self):
        self.assertEqual([atan8(x,y) for x,y in [(100,0),(100,100),(0,100),(-101,0),(0,-101)]],[0,32,63,127,192])
    def test_spawn_and_exit(self):
        g=Game(seed=7,invincible=True); f=g.saucers
        self.assertTrue(f.enter(g));s=f.ships[0];self.assertEqual(abs(s.vx),SSPOS[0]);self.assertEqual(f.cooldown[0],60)
        s.x=8191 if s.vx>0 else 0
        self.assertFalse(s.move(1,g.byte))
    def test_fire(self):
        g=Game(seed=1); f=g.saucers;f.enter(g,0,False);s=f.ships[0];s.fire_delay=1
        f.fire(g,0,2,4);self.assertEqual(len(f.shots[0]),1);self.assertEqual(f.shots[0][0].life,36)
        self.assertEqual(s.fire_delay,16)
        for _ in range(3):s.fire_delay=1;f.fire(g,0,2,4)
        self.assertEqual(len(f.shots[0]),2)
    def test_kill(self):
        g=Game(seed=7,invincible=True); f=g.saucers;f.enter(g);s=f.ships[0];s.x=2000;s.y=2000;s.vx=0;s.vy=0;s.min_vx=0
        g.flight.shots=[Shot(2000,2000,0,0)];f.tick(g)
        self.assertEqual(g.score,310);self.assertEqual(s.explosion,160);self.assertFalse(g.flight.shots)
    def test_enemy_shot(self):
        g=Game(seed=7);g.entering=0;f=g.saucers;f.shots[0]=[Shot(g.flight.x,g.flight.y,0,0)];f.tick(g)
        self.assertEqual(g.lives,2);self.assertEqual(g.respawn,160)
    def test_enemy_rock_no_score(self):
        g=Game(seed=7);g.rocks=[None]*17;g.rocks[0]=Rock(1000,1000,0,0,4,0);f=g.saucers;f.shots[0]=[Shot(1000,1000,0,0)];f.tick(g)
        self.assertEqual(g.score,0);self.assertEqual(g.rocks[0].explosion,160)
    def test_first_wave_timed_entry(self):
        g=Game(seed=42,invincible=True)
        for _ in range(1500):
            g.tick()
            if any(g.saucers.ships):break
        self.assertTrue(any(g.saucers.ships));self.assertTrue(g.saucers.ships[0].rock_target)
