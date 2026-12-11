import unittest
from fighter_battle import FighterGame
from battle import Rock
from engine import Shot
from mines import Mine,mine_limits
from saucers import Saucer
from comets import Comet
OFF=(False,)*5
class FighterTests(unittest.TestCase):
    def clean(self,**kw):
        g=FighterGame(seed=17,**kw);g.rocks=[None]*17;g.rocks[0]=Rock(0,0,0,0,4,0);g.mines.slots=[None]*6
        for s in g.fighters:s.entry=0
        return g
    def test_independent(self):
        g=self.clean();a,b=g.fighters;self.assertGreater(a.x,b.x)
        self.assertEqual([s.reserve for s in g.fighters],[2,2]);g.tick_fighters((True,False,True,True,False),OFF)
        self.assertEqual((a.angle,b.angle),(4,0));self.assertEqual((len(a.shots),len(b.shots)),(1,0))
    def test_rock_owner(self):
        g=self.clean();g.rocks[1]=Rock(1000,1000,0,0,1,0);g.fighters[1].shots=[Shot(1000,1000,0,0)];g.tick_fighters(OFF,OFF)
        self.assertEqual([s.points for s in g.fighters],[0,110])
    def test_friendly_fire(self):
        g=self.clean();a,b=g.fighters;a.shots=[Shot(b.x,b.y,0,0)];g.tick_fighters(OFF,OFF)
        self.assertEqual(a.points,510);self.assertTrue(b.opponent_hit);self.assertEqual(b.explosion.counter,0xe0);self.assertEqual(b.reserve,2);self.assertFalse(b.damaged)
        for _ in range(300):g.tick_fighters(OFF,OFF)
        self.assertTrue(g.active(1));self.assertEqual(b.reserve,2)
    def test_shield(self):
        g=self.clean();a,b=g.fighters;b.shield=True
        self.assertEqual(g.damage_end(1,opponent=0),'shield');self.assertEqual(a.points,0);self.assertEqual(b.shield_energy,0xd800)
    def test_crippled_return(self):
        g=self.clean(initial_lives=1);a,b=g.fighters;g.damage_end(1,force=True)
        for _ in range(400):g.tick_fighters(OFF,OFF)
        self.assertTrue(g.active(1));self.assertTrue(b.damaged);self.assertFalse(g.over)
        self.assertTrue(b.entry)
        # Original ENTER protects the crippled fighter during reincarnation.
        self.assertEqual(g.damage_end(1,opponent=0),'shield')
        while b.entry:g.tick_fighters(OFF,OFF)
        g.damage_end(1,opponent=0);self.assertEqual(a.points,260)
    def test_reserve_spent(self):
        g=self.clean();g.damage_end(1,force=True)
        for _ in range(400):g.tick_fighters(OFF,OFF)
        self.assertTrue(g.active(1));self.assertFalse(g.fighters[1].damaged);self.assertEqual(g.fighters[1].reserve,1)
    def test_both_exhausted(self):
        g=self.clean(initial_lives=1);g.damage_end(0,force=True);g.damage_end(1,force=True)
        for _ in range(400):g.tick_fighters(OFF,OFF)
        self.assertTrue(g.over)
    def test_extra_life_owner(self):
        g=self.clean(bonus=100);g.award(100,1);self.assertEqual([s.reserve for s in g.fighters],[2,3])
    def test_mine_table(self):
        for d in range(1,4):
            for slot in range(6):
                self.assertEqual(mine_limits(d,slot,1,competitive=True),mine_limits(d,slot,100,competitive=True))
        self.assertEqual(mine_limits(2,0,99,competitive=True),(96,12))
    def test_mine_score(self):
        g=self.clean();g.mines.slots[0]=Mine(1000,1000,32,6,color=7);g.fighters[1].shots=[Shot(1000,1000,0,0)];g.tick_fighters(OFF,OFF)
        self.assertEqual([s.points for s in g.fighters],[0,110])
    def test_damaged_controls(self):
        g=self.clean();b=g.fighters[1];b.damaged=True;g.tick_fighters(OFF,(True,False,False,True,False));self.assertEqual(b.angle,2)
        for _ in range(5):g.tick_fighters(OFF,OFF);g.tick_fighters(OFF,(False,False,False,True,False))
        self.assertEqual(len(b.shots),1)
    def test_stress(self):
        g=FighterGame(seed=42,invincible=True)
        for i in range(12000):g.tick_fighters((i%19<3,False,True,i%7==0,False),(False,i%17<4,True,i%9==0,False))
        self.assertFalse(g.over);self.assertGreater(g.score,0);self.assertEqual(g.fighters[0].frame,g.fighters[1].frame)
