import unittest
from battle import *
from artwork import EXPLOSIONS
class BattleTests(unittest.TestCase):
    def test_first_wave(self):
        g=Game(seed=3);self.assertEqual(g.level,2);self.assertEqual([r.family for r in g.rocks if r],[0,1,0,1]);self.assertEqual(g.wave,1)
        for r in filter(None,g.rocks):
            self.assertTrue(r.x==0 or r.y==0);self.assertIn(abs(r.vx),range(3,6))
    def test_split_and_score(self):
        g=Game(seed=4);g.split(4);self.assertEqual(g.score,30);self.assertEqual(g.rocks[4].explosion,160)
        mids=[i for i,r in enumerate(g.rocks) if r and r.size==2];self.assertEqual(len(mids),2)
        g.split(mids[0]);self.assertEqual(g.score,90)
        small=next(i for i,r in enumerate(g.rocks) if r and r.size==1);g.split(small);self.assertEqual(g.score,200)
    def test_collision_octagon(self):
        r=Rock(1000,1000,3,3,1,0)
        self.assertTrue(hit(1000+84,1000,r));self.assertTrue(hit(1000+86,1000,r));self.assertFalse(hit(1000+88,1000,r));self.assertFalse(hit(1084,1084,r))
    def test_explosion(self):
        r=Rock(0,0,3,3,4,0,160);n=0
        while r.tick():n+=1;self.assertLess(n,100)
        self.assertEqual(len(EXPLOSIONS),8)
    def test_wave_delay_replaced_by_onslaught(self):
        g=Game(seed=1,invincible=True);g.rocks=[None]*17
        for _ in range(126):g.tick()
        self.assertEqual(g.wave,1);g.tick();self.assertEqual(g.wave,1);self.assertTrue(g.comtimer);self.assertEqual(g.delay,0)
    def test_long_run(self):
        g=Game(seed=2,invincible=True)
        for i in range(20000):g.tick(left=i%12<3,thrust=True,fire=i%7==0,shield=i%60<4)
        self.assertFalse(g.over);self.assertLessEqual(len(g.rocks),17);self.assertGreater(g.score,0)
if __name__=='__main__':unittest.main()
