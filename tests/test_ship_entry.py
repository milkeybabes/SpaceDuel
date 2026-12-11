import unittest
from battle import Game,Rock
from engine import Flight,Shot,friction,ship_lines
from fighter_battle import FighterGame
from station_battle import StationGame
from station_damage import damaged_ship_lines
from ship_entry import candidate,near_axis,clear_area,directed_clear,advance_entry
from saucers import Saucer,SaucerField
from comets import Comet
OFF=(False,)*5
class EntryTests(unittest.TestCase):
    def clean(self):
        g=Game(seed=1);g.rocks=[None]*17;g.rocks[0]=Rock(0,0,0,0,4,0);g.mines.slots=[None]*6
        g.saucers.ships=[None,None];g.comets.slots=[None]*8
        return g
    def test_placement(self):
        for i in range(256):
            for player in (0,1):
                x,y=candidate(iter((i,i)).__next__,player,33,79)
                self.assertIn(x//256,range(16,27) if not player else range(5,16))
                self.assertIn(y//256,range(5,19));self.assertEqual((x&255,y&255),(33,79))
    def test_proximity(self):
        for d in range(-12,13):
            for v in (-8,0,8):
                self.assertEqual(near_axis(d,v),abs(d)<=3 or (3<abs(d)<=7 and ((d>0 and v<0) or (d<0 and v>=0))))
        self.assertTrue(near_axis(255,0));self.assertFalse(near_axis(8,-3))
    def test_entry_timing(self):
        field=SaucerField();v=0x10
        for _ in range(119):v=advance_entry(v,field);self.assertTrue(v)
        self.assertEqual(v,0xfe);self.assertEqual(advance_entry(v,field),0);self.assertEqual(field.long_timer,320)
        self.assertEqual(advance_entry(0,field),0);self.assertEqual(field.long_timer,320)
    def test_original_color(self):
        for i in (0,1):
            for a in range(0,256,4):
                for thrust in (True,False):
                    self.assertEqual(list(ship_lines(a,i,thrust)),list(damaged_ship_lines(a,i,thrust)))
        self.assertTrue(all(v[-2:]==(7,14) for v in damaged_ship_lines(0,0,entry=0x10,frame=0)))
        self.assertTrue(all(v[-2:]==(4,13) for v in damaged_ship_lines(0,0,entry=0x10,frame=4)))
    def test_exploding_drift_and_absence(self):
        f=Flight(vx=0x1800,vy=-0x1000);f.shots=[Shot(100,100,3,4)];x,y=f.x,f.y
        for _ in range(8):
            vx,vy=friction(f.vx),friction(f.vy);x+=vx//256;y+=vy//256;f.tick_inactive(True)
            self.assertEqual((f.x,f.y,f.vx,f.vy),(x,y,vx,vy))
        f.tick_inactive(False);self.assertEqual((f.x,f.y),(x,y));self.assertEqual(f.shots[0].x,127)
    def test_unsafe_respawn_retries(self):
        g=self.clean();g.destroy_ship();g.ship_explosion=None;g.respawn=1;g.byte=lambda:12
        x,y=candidate(g.byte,0,g.flight.x,g.flight.y);g.rocks[1]=Rock(x,y,0,0,4,0,160)
        g.tick();self.assertEqual(g.respawn,1);self.assertEqual(g.entering,0);self.assertNotIn('red_entry',g.sound_events[1:])
        g.rocks[1]=None;g.tick();self.assertEqual(g.respawn,0);self.assertEqual(g.entering,0x10)
    def test_directed_enemy_wait(self):
        g=self.clean();g.saucers.ships[0]=Saucer(0,0,5,0,False,True,5)
        self.assertFalse(directed_clear(g,0));g.saucers.ships[0].rock_target=True;self.assertTrue(directed_clear(g,0))
        g.comets.slots[0]=Comet(0,0,0,0);self.assertFalse(directed_clear(g,0))
    def test_competitive_other_ship_blocks(self):
        g=FighterGame(seed=1);g.rocks=[None]*17;g.mines.slots=[None]*6
        a,b=g.fighters;self.assertFalse(g.safe_entry(0,(b.x,b.y)))
        b.absent=True;self.assertTrue(g.safe_entry(0,(b.x,b.y)))
    def test_station_waits_for_comets(self):
        g=StationGame(seed=1);g.rocks=[None]*17;g.rocks[0]=Rock(0,0,0,0,4,0);g.mines.slots=[None]*6
        g.lost=True
        for end in g.station.ships:end.absent=True;end.explosion=None;end.delay=0
        c=Comet(0,0,0,0,vx=1,vy=1);g.comets.slots[0]=c
        g.tick_station(OFF,OFF);self.assertTrue(g.lost);self.assertIs(g.comets.slots[0],c)
        g.comets.slots[0]=None;g.tick_station(OFF,OFF);self.assertFalse(g.lost)
