import unittest
from engine import *
class Test(unittest.TestCase):
    def test_art(self):
        self.assertEqual(len(SHIPS),34); self.assertEqual(len(PICTURES),36)
        for a in range(256):
            for p in (0,1): self.assertTrue(list(ship_lines(a,p,True)))
        anim=Animation()
        for _ in range(64):
            for i in range(9): self.assertTrue(list(anim.lines(i)))
            anim.tick()
    def test_angles(self):
        self.assertEqual([sin8(i) for i in (0,64,128,192)],[0,127,0,-127]); self.assertEqual(cos8(0),127)
        g=Flight(); g.tick(left=True); self.assertEqual(g.angle,4)
    def test_flight(self):
        g=Flight(); g.tick(thrust=True); self.assertEqual((g.vx,g.vy),(508,0)); g.tick(thrust=True); self.assertEqual(g.vx,508)
        for _ in range(150): g.tick(thrust=True)
        self.assertEqual(g.vx//256,63)
        for _ in range(2000): g.tick()
        self.assertEqual(g.vx,0)
    def test_fire(self):
        g=Flight(); g.tick(fire=True); self.assertEqual(len(g.shots),1)
        for _ in range(10): g.tick(fire=True)
        self.assertEqual(len(g.shots),1)
        for _ in range(5): g.tick(); g.tick(fire=True)
        self.assertEqual(len(g.shots),4)
        for _ in range(100): g.tick()
        self.assertFalse(g.shots)
    def test_wrap(self):
        self.assertEqual(wrap_y(-1),6143); self.assertEqual(wrap_y(6145),1)
if __name__=='__main__': unittest.main()
