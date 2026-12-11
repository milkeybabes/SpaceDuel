"""Source-derived attract director: ASTRD2 CHKST/NEWAST/NEWP2/FRCALC,
A2IRQ demo rotations, FIRE/MOVE/DORIGID, AS2CUN title artwork.
Uses native game physics; RNG and full original object ordering not cycle exact.
"""
from battle import Rock
from engine import BEAM, W, H, pos
from fighter_battle import FighterGame
from station_battle import StationGame
from hud import text_lines, screen_lines, hud_lines
from attract_art import COPYRIGHT, FACTORY_TABLES
from menu import NXTGAM
from high_scores import ScoreBook, table_lines

CUBX=(3,6,9,12,15,21,24,27,30)
CUBLTR='SPACE DUEL'.replace(' ','')
# AS2CUN.DAT; units are doubled at the large rock scale.
CUBE=((18,12,0),(-9,6,1),(-24,0,1),(-3,-27,1),(9,-6,1),(24,0,1),(3,27,1),(-24,0,1),(-9,6,1),(6,-33,0),(3,27,1),(7,-20,0))

def cube_lines(slot,size):
    # Original slot colours, with zero replaced by cyan. Letter uses next
    # smaller vector scale; CUBNM finishes at (4,-32) at the large scale.
    color=slot&7 or 3
    scale=size/2
    x=y=0
    for dx,dy,draw in CUBE:
        nx,ny=x+dx*scale,y-dy*scale
        if draw:yield x,y,nx,ny,color,14
        x,y=nx,ny
    letter=CUBLTR[(slot-1)%len(CUBLTR)]
    # Actual large cube final beam: (4,32); glyph baseline at (2,16).
    yield from text_lines(letter,2*size/4,16*size/4,color,14,size/4)

def demo_controls(frame,fire,station=False,thrust=False):
    # A2IRQ: bit 7 rotates left, bit 5 rotates right. FIRE uses random bit 6.
    # MOVE uses frame bit 5 for fighter thrust; DORIGID uses POKEY random.
    return bool(frame&128),bool(frame&32),bool(thrust if station else frame&32),bool(fire),False

class DemoMixin:
    attract=True
    def award(self,n,owner=0):pass # POINTS skips attract
    def sound(self,name):pass # SNDON skips attract
    def update_onslaught(self,frame):pass # no onslaught in attract
    def split(self,i,player=True,owner=0):
        r=self.rocks[i]
        if not self.special or not r or r.explosion:
            return super().split(i,False,owner)
        if r.size==4:
            slot=next((s for s in range(16,-1,-1) if self.rocks[s] is None),None)
            if slot is not None:
                self.rocks[slot]=Rock(r.x,r.y,r.vx,r.vy,r.size,r.family,0xa0)
                r.size=2;r.vx=self.velocity(0);r.vy=self.velocity(0)
                return
        r.explosion=0xa0
    def setup(self,special):
        self.special=special;self.level=self.wave=7 if special else 1
        self.min_speed=3;self.max_speed=5;self.modnum=0
        self.rocks=[None]*17
        for i in range(self.level+2,0,-1):
            family=self.picture()
            if special:x,y,vx,vy=CUBX[i-1]*256,16*256,0,0
            else:
                vx,vy=self.velocity(0),self.velocity(0);a=self.byte();p=(a>>1)&31
                x,y=(0,(p if p<24 else p&23)*256) if a&1 else (p*256,0)
            self.rocks[i]=Rock(x,y,vx,vy,4,family)
        self.mines.slots=[None]*6;self.comets.slots=[None]*8
        self.saucers.long_timer=-1;self.saucers.enemy_timer=0
        self.saucers.fire_timers=[1,1];self.saucers.rock_timer=0
        self.fast_demo=False
    def demo_tick(self,frame):
        self.fast_demo=frame>=512
        # Native control API accepts the same input signals in all modes.
        p=[demo_controls(frame,self.byte()&64,hasattr(self,'station'),self.byte()&128) for _ in range(2)]
        if hasattr(self,'station'):
            if frame<512:
                # Pre-demo motion advances rocks and saucers; no player bodies.
                self.flight.frame+=1;self.flight.anim.tick()
                for i,r in enumerate(self.rocks):
                    if r is not None and not r.tick():self.rocks[i]=None
                self.saucers.tick(self)
                return
            if frame==512:
                self.station.frame=self.flight.frame;self.spawn()
            self.tick_station(*p)
            if self.over:self.over=False;self.lives=3;self.spawn();self.lost=False
        else:
            self.tick_fighters(*p)
            if self.over:self.over=False
        # No lives are consumed during attract; no crippled return from stock.
        for s in getattr(self,'fighters',[]):s.reserve=3
        if hasattr(self,'station'):self.lives=3
        self.mines.slots=[None]*6;self.comets.slots=[None]*8
        self.sound_events.clear()

class DemoFighters(DemoMixin,FighterGame):
    def __init__(self,seed,special):
        super().__init__(seed=seed,initial_lives=4,bonus=0)
        self.setup(special)
        for s in self.fighters:s.absent=True;s.delay=543;s.entry=0
    def return_ship(self,i):
        s=self.fighters[i];s.reserve=3;s.damaged=False
        super().return_ship(i)

class DemoStation(DemoMixin,StationGame):
    def __init__(self,seed,special,drone):
        super().__init__(seed=seed,initial_lives=3,bonus=0,drone=drone)
        self.setup(special)
        for s in self.station.ships:s.absent=True

class Attract:
    def __init__(self,seed=None,scorebook=None,bonus=10000):
        self.game_bonus=bonus
        self.scorebook=scorebook if scorebook is not None else ScoreBook()
        import random
        self.rng=random.Random(seed);self.mode=0;self.special=True;self.frame=0
        self.table_frame=0;self.in_scores=False;self.new_scene()
    def new_scene(self):
        self.frame=0;self.in_scores=False;self.table_frame=0
        # Original mode changes at frame high byte 2, after the title-only intro.
        nextmode=NXTGAM[self.mode]
        seed=self.rng.randrange(2**32)
        self.game=DemoStation(seed,self.special,nextmode==3) if nextmode>=2 else DemoFighters(seed,self.special)
    def tick(self):
        if self.in_scores:
            self.table_frame+=1
            if self.table_frame>=1024:
                self.special=not self.special;self.new_scene()
            return
        if self.frame==512:self.mode=NXTGAM[self.mode]
        self.game.demo_tick(self.frame)
        self.frame+=1
        # FRCALC holds the high byte at 3 until the last rock has cleared.
        if self.frame>=768 and not any(self.game.rocks):
            self.in_scores=True;self.table_frame=0
    @property
    def table_phase(self):return 4 if self.table_frame<512 else 6
    def overlay(self,coin_play=False):
        yield from screen_lines(COPYRIGHT)
        if self.game_bonus:yield from screen_lines(text_lines('BONUS EVERY '+str(self.game_bonus),-216,248,1,14))
        if coin_play and not ((self.table_frame if self.in_scores else self.frame)&32):
            yield from screen_lines(text_lines('1 COIN 1 PLAYER',-180,-292,6,12))
        if self.in_scores:yield from screen_lines(table_lines(self.scorebook,self.table_phase-4))
        else:
            # Attract score display retains 00 for the two fighter sides;
            # no reserves are consumed. The station combined header follows mode.
            yield from screen_lines(hud_lines(self.mode,(0,0,0),(0,0)))
    game_bonus=10000
