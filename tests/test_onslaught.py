import unittest
from battle import Game,Rock
from station_battle import StationGame
from engine import W,H,Flight
from onslaught import quota,wall_axis,force_field
from station import Station

OFF=(False,)*5

class OnslaughtTests(unittest.TestCase):
    def clean(self,cls=Game):
        g=cls(seed=7,invincible=True);g.rocks=[None]*17;g.mines.slots=[None]*6
        g.saucers.ships=[None,None];g.start_onslaught();return g
    def test_quota(self):
        self.assertEqual(quota(1,2),(2,3));self.assertEqual(quota(2,4),(3,4))
        self.assertEqual(quota(20,9),(8,10));self.assertEqual(quota(100,9),(8,12))
        self.assertEqual(quota(255,1),(2,3))
    def test_no_start_before_last_explosion(self):
        g=Game(seed=7,invincible=True);g.rocks=[None]*17;g.rocks[1]=Rock(0,0,0,0,1,0,0xfe)
        self.assertFalse(g.bonus_phase);g.tick();self.assertFalse(g.bonus_phase);g.tick();self.assertTrue(g.bonus_phase)
        self.assertEqual((g.pending_comets,g.pending_dwarfs),(2,3))
    def test_mature_first_and_slot_override(self):
        g=self.clean();g.comets.limit=1;g.comets.starts=[0,4]
        for f in (0,16,32,48,64):g.update_onslaught(f)
        self.assertEqual((g.pending_comets,g.pending_dwarfs),(0,0))
        self.assertEqual([c.grown for c in g.comets.slots[3:]],[False,False,False,True,True])
        self.assertTrue(all(c.target==0 for c in g.comets.slots if c))
    def test_no_quota_decrement_if_full(self):
        g=self.clean()
        for _ in range(8):self.assertTrue(g.comets.enter(g,0,True,onslaught=True))
        g.update_onslaught(0);self.assertEqual(g.pending_comets,2)
    def test_station_alternates_slot_groups(self):
        g=self.clean(StationGame)
        for f in (0,16,32,48):g.update_onslaught(f)
        self.assertEqual([c.target for c in g.comets.slots if c],[0,0,1,1])
    def test_timeout(self):
        g=self.clean();g.comtimer=1;g.comets.enter(g,0,True,onslaught=True)
        g.update_onslaught(15)
        self.assertEqual((g.comtimer,g.pending_comets,g.pending_dwarfs),(0,0,0));self.assertTrue(g.comoff)
        self.assertTrue(all(c.leaving for c in g.comets.slots if c));self.assertEqual(g.wave,1)
    def test_early_completion_and_next_wave(self):
        g=self.clean();g.delay=0;g.pending_comets=g.pending_dwarfs=0
        g.update_onslaught(0);self.assertEqual(g.comtimer,3)
        for f in (15,31):g.update_onslaught(f);self.assertEqual(g.wave,1)
        g.update_onslaught(47);self.assertEqual(g.wave,2);self.assertFalse(g.bonus_phase)
    def test_wait_for_explosions(self):
        g=self.clean();g.comets.enter(g,0,True,onslaught=True);g.comets.slots[7].explosion=160
        g.delay=g.comtimer=g.pending_comets=g.pending_dwarfs=0
        g.update_onslaught(0);self.assertEqual(g.wave,1)
        g.comets.slots=[None]*8;g.update_onslaught(1);self.assertEqual(g.wave,2)
    def test_force_field(self):
        for f in range(256):
            lines=list(force_field(f));self.assertEqual(len(lines),4)
            self.assertEqual(lines[0][:4],(1,767,1024,767))
            self.assertEqual(lines[-1][2:4],lines[0][:2]);self.assertEqual(lines[0][-1],8|(f&7))
    def test_wall_axis(self):
        for limit in (W,H):
            self.assertEqual(wall_axis(-5,-100,limit,True),(0,100,True))
            self.assertEqual(wall_axis(limit+5,100,limit,True),(limit-1,-100,True))
            self.assertEqual(wall_axis(-5,-100,limit,False),(limit-5,-100,False))
    def test_fighter_cage(self):
        f=Flight(x=W-2,vx=4096,frame=1);f.tick(cage=True)
        self.assertEqual(f.x,W-1);self.assertEqual(f.vx,-4096)
        f=Flight(x=W-2,vx=4096,frame=1);f.tick();self.assertEqual(f.x,14)
    def test_station_cage(self):
        s=Station(x=W-100,vx=4096,frame=1);s.tick(OFF,OFF,cage=True)
        self.assertLess(s.vx,0);self.assertTrue(all(0<=p.x<W and 0<=p.y<H for p in s.ships))
    def test_full_cycles(self):
        for cls in (Game,StationGame,lambda **kw:StationGame(drone=False,**kw)):
            g=self.clean(cls)
            for i in range(6000):
                if not isinstance(g,StationGame):g.tick(left=i%9==0,thrust=True,fire=i%6==0)
                else:g.tick_station((i%9==0,False,True,i%6==0,False),OFF)
                if g.wave==2:break
            self.assertEqual(g.wave,2,cls.__name__)
    def test_death_ends_quota(self):
        g=self.clean();g.destroy_ship();self.assertTrue(g.comoff)
        self.assertEqual((g.pending_comets,g.pending_dwarfs),(0,0))
