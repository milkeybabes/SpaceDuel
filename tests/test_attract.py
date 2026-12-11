import unittest
from attract import Attract,CUBX,CUBLTR,cube_lines,demo_controls
from attract_art import COPYRIGHT,FACTORY_TABLES
from engine import W,H

class AttractTests(unittest.TestCase):
    def test_title_geometry(self):
        self.assertEqual(CUBLTR,'SPACEDUEL')
        self.assertEqual(sum(len(list(cube_lines(i,4))) for i in range(1,10)),117)
        self.assertEqual(list(cube_lines(1,4))[0],(36,-24,18,-36,1,14))
        self.assertEqual(list(cube_lines(8,4))[0][-2:],(3,14))
    def test_title_initial_positions(self):
        a=Attract(1);self.assertEqual([(r.x,r.y,r.vx,r.vy) for r in a.game.rocks if r],[(x*256,16*256,0,0) for x in CUBX])
    def test_title_split_retains_letter(self):
        a=Attract(1);g=a.game;r=g.rocks[4];g.split(4)
        self.assertEqual(r.size,2);self.assertIs(g.rocks[4],r)
        self.assertEqual(sum(bool(q and q.explosion) for q in g.rocks),1)
        g.split(4);self.assertTrue(r.explosion)
    def test_original_controls(self):
        self.assertEqual(demo_controls(0xa0,True),(True,True,True,True,False))
        self.assertEqual(demo_controls(0x20,False,True,False),(False,True,False,False,False))
    def test_original_art_counts(self):
        self.assertEqual(len(COPYRIGHT),59);self.assertEqual([len(FACTORY_TABLES[i]) for i in (4,6)],[497,553])
    def test_full_cycle(self):
        a=Attract(1);scenes=[];seen=set()
        for _ in range(15000):
            a.tick();g=a.game
            self.assertEqual(g.score,0);self.assertFalse(g.sound_events);self.assertFalse(g.comtimer)
            if a.in_scores:
                seen.add(a.table_phase)
                if a.table_frame==0:scenes.append((a.special,a.mode))
            if len(scenes)>=4:break
        self.assertEqual(scenes[:4],[(True,1),(False,3),(True,2),(False,0)])
        self.assertEqual(seen,{4,6})
    def test_table_duration(self):
        a=Attract(2);a.in_scores=True
        for _ in range(512):a.tick()
        self.assertEqual(a.table_phase,6)
        for _ in range(512):a.tick()
        self.assertFalse(a.in_scores);self.assertFalse(a.special)

if __name__=='__main__':unittest.main()
