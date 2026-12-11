import unittest
from display_layout import layout,BEZEL_OPENING

class DisplayLayoutTests(unittest.TestCase):
    def test_native_bezel(self):
        self.assertEqual(layout(1920,1080,True),((0,0,1920,1080),BEZEL_OPENING))
    def test_no_bezel(self):
        self.assertEqual(layout(1920,1080),(None,(240,0,1440,1080)))
        self.assertEqual(layout(1024,768),(None,(0,0,1024,768)))
    def test_resize(self):
        for w,h in [(1280,720),(1024,768),(2560,1440),(3440,1440),(800,1200),(777,555),(1921,1081)]:
            a,v=layout(w,h,True);x,y,aw,ah=a;vx,vy,vw,vh=v
            self.assertEqual(vw*3,vh*4)
            self.assertGreaterEqual(vx,x+290*aw/1920)
            self.assertGreaterEqual(vy,y+37*ah/1080)
            self.assertLessEqual(vx+vw,x+1630*aw/1920)
            self.assertLessEqual(vy+vh,y+1042*ah/1080)
            self.assertLessEqual(x+aw,w);self.assertLessEqual(y+ah,h)
    def test_tiny_window(self):
        self.assertEqual(layout(1,1,True),(None,(0,0,1,1)))
