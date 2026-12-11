import unittest
from ship_explosion import ShipExplosion,DIRECTIONS
from battle import Game,Rock

class ShipExplosionTests(unittest.TestCase):
    def test_first_vectors_and_colours(self):
        e=ShipExplosion();self.assertEqual(list(e.lines()),[]);e.tick(0)
        expected=[(0,-1,-8,-13,4,14),(-1,0,3,-8,4,14),(-1,0,5,2,4,14),(0,0,-8,8,4,14),(0,0,-6,2,4,14)]
        self.assertEqual(list(e.lines()),expected)
        self.assertEqual(list(e.lines(1)),[(*v[:4],2,14) for v in expected])
    def test_initial_reset(self):
        e=ShipExplosion();e.tick(0);first=e.offsets[:];e.tick(1);e.tick(2)
        self.assertEqual(e.offsets,first);e.tick(3)
        self.assertEqual(e.offsets[0],(144,-192))
    def test_count_and_lifetime(self):
        for phase in (0,1):
            e=ShipExplosion();counts=[]
            while e.counter:
                e.tick(len(counts)+phase);counts.append(e.pieces)
            self.assertEqual(len(counts),192-phase)
            self.assertEqual(set(counts),{0,1,2,3,4,5})
            self.assertEqual(counts,sorted(counts,reverse=True))
            self.assertEqual(list(e.lines()),[])
    def test_death_and_delay(self):
        g=Game(seed=5,invincible=True);g.rocks=[None]*17;g.destroy_ship();g.destroy_ship()
        self.assertEqual(g.lives,2);self.assertEqual(g.respawn,160)
        for _ in range(192):g.tick()
        self.assertIsNone(g.ship_explosion);self.assertEqual(g.respawn,160)
        for _ in range(159):g.tick()
        self.assertEqual(g.respawn,1);g.tick();self.assertEqual(g.respawn,0);self.assertEqual(g.lives,2)
    def test_rock_collision_uses_same_effect(self):
        g=Game(seed=1);g.entering=0;g.rocks=[None]*17;g.rocks[0]=Rock(g.flight.x,g.flight.y,0,0,1,0)
        g.tick();self.assertIsInstance(g.ship_explosion,ShipExplosion);self.assertEqual(g.lives,2)
    def test_enemy_collision_uses_same_effect(self):
        g=Game(seed=1);g.entering=0;g.enemy_hit(0,0)
        self.assertIsInstance(g.ship_explosion,ShipExplosion);self.assertEqual(g.lives,2)
