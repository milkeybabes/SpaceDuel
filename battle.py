"""Native single-fighter gameplay and shared enemy-wave engine. See docs/FIDELITY.md."""
from dataclasses import dataclass, field
import random
from engine import Flight, W,H,wrap_y
from saucers import SaucerField
from ship_explosion import ShipExplosion
from mines import Mines
from comets import CometField
from onslaught import quota
from ship_entry import candidate,clear_area,enemies,directed_clear,advance_entry

MOD=(1,2,2,3,2,3,4,3,4,5,4,5,6,5,6,7,6,7)
MIX=(1,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,1)
PICTURE_ORDER=(0,1,2,3,5,6,4,7)
RADII={1:42,2:72,4:132}
BASE_SCORE={1:100,2:50,4:20}
DIFF={'easy':1,'normal':2,'medium':2,'hard':3}  # A2NAME DIFFF
STATION_DIFF={'easy':1,'normal':1,'medium':2,'hard':3}  # A2NAME DIFFS

def rock_speed_limits(wave,d,lo,hi):
    # NEWAST 80$: maximum increase precedes minimum increase. If CMP #$3F
    # rejects the maximum increase, carry remains set into the minimum ADC.
    if wave & (3,1,1,0)[d]:return lo,hi
    proposed=hi+(2,4,5,6)[d]
    carry=int(proposed>=63)
    if not carry:hi=proposed
    if not wave & (7,3,1,0)[d]:
        proposed=lo+(1,3,4,5)[d]+carry
        if proposed<48:lo=proposed
    return lo,hi

def signed(n):
    n &=255
    return n-256 if n&128 else n

def distance(a,b):
    # COLIDE divides the signed difference by two, complements negative bytes.
    n=(a-b)//2
    return n if n>=0 else ~n

def hit(x,y,rock,ship=False):
    dx,dy=distance(rock.x,x),distance(rock.y,y)
    r=RADII[rock.size]+(30 if ship else 0)
    return dx<=r and dy<=r and dx+dy<=r+r//2

@dataclass
class Rock:
    x:int; y:int; vx:int; vy:int; size:int; family:int
    explosion:int=0
    def tick(self):
        self.x=(self.x+self.vx)%W; self.y=wrap_y(self.y+self.vy)
        if self.explosion:
            self.explosion+=1+((256-self.explosion)//16)
            if self.explosion<256:
                return True
            return False
        return True

# Explosion counter is signed $A0 through $FF, clearing on overflow.
@dataclass
class Game:
    seed:int|None=None
    difficulty:str='normal'
    initial_lives:int=3
    invincible:bool=False
    bonus:int=10000
    flight:Flight=field(default_factory=Flight)
    saucers:SaucerField=field(default_factory=SaucerField)
    mines:Mines=field(default_factory=Mines)
    comets:CometField=field(default_factory=CometField)
    rocks:list=field(default_factory=lambda:[None]*17)
    wave:int=0; level:int=0; score:int=0; lives:int=0
    min_speed:int=3; max_speed:int=5; modnum:int=0
    delay:int=0; comtimer:int=0; pending_comets:int=0; pending_dwarfs:int=0
    bonus_phase:bool=False; comoff:bool=False
    respawn:int=0; entering:int=0; over:bool=False
    last_contact:int=-1; next_bonus:int=0
    ship_explosion:ShipExplosion|None=None
    sound_events:list=field(default_factory=list,repr=False,compare=False)
    def sound(self,name):
        self.sound_events.append(name)
    def __post_init__(self):
        self.rng=random.Random(self.seed)
        self.lives=self.initial_lives; self.next_bonus=self.bonus
        self.new_wave(); self.spawn()
    @property
    def difficulty_index(self):
        return (STATION_DIFF if hasattr(self,"station") else DIFF)[self.difficulty]
    def byte(self): return self.rng.randrange(256)
    def picture(self):
        i=min(self.wave,18)-1; n=MOD[i]
        if MIX[i]:
            self.modnum-=1
            if self.modnum<0:self.modnum=n
            n=self.modnum
        return PICTURE_ORDER[n]
    def velocity(self,old):
        a=self.byte()&0xbf
        if a&128:a|=0xf0
        v=signed(old+signed(a))
        return (-1 if v<0 else 1)*max(self.min_speed,min(self.max_speed,abs(v)))
    def new_wave(self):
        self.wave+=1; d=self.difficulty_index
        self.level=min(9,self.level+(1,1,2,2)[d]); self.modnum=0
        self.rocks=[None]*17
        for i in range(self.level+2,0,-1):
            family=self.picture(); vx,vy=self.velocity(0),self.velocity(0)
            a=self.byte(); p=(a>>1)&31
            x,y=(0,(p if p<24 else p&23)*256) if a&1 else (p*256,0)
            self.rocks[i]=Rock(x,y,vx,vy,4,family)
        self.min_speed,self.max_speed=rock_speed_limits(self.wave,d,self.min_speed,self.max_speed)
        self.delay=0; self.comtimer=0; self.pending_comets=self.pending_dwarfs=0
        self.bonus_phase=False; self.comoff=False; self.last_contact=-1
        self.saucers.reset_wave()
        self.mines.add(self)
    def spawn(self,position=None):
        # SHPPLACE: right half for fighter A, clipped to safe bands.
        g=self.flight
        g.x,g.y=position if position is not None else candidate(self.byte,0,g.x,g.y)
        g.vx &=255;g.vy &=255; g.shield_energy=0xf000; g.shield=False; g.thrust=False
        self.sound("red_entry")
        self.entering=0x10; self.respawn=0; self.last_contact=-1; self.ship_explosion=None
        if self.flight.frame:self.saucers.reset_spawn()
        self.comoff=False
    def start_onslaught(self):
        # LASTROCK runs only after the last explosion slot clears.
        if self.bonus_phase:return
        self.bonus_phase=True; self.delay=127
        if not self.comoff:
            self.pending_comets,self.pending_dwarfs=quota(self.wave,self.level)
            self.comtimer=0x60
            if hasattr(self,'station'):self.station.straddle=3
    def stop_onslaught(self,clear=False):
        self.pending_comets=self.pending_dwarfs=0; self.comoff=True
        for c in self.comets.slots:
            if c is not None:c.leaving=True
        if clear:
            self.comets.slots=[None]*8
            self.saucers.ships=[None,None];self.saucers.super_active=False
    def update_onslaught(self,frame):
        if any(self.rocks):return
        if not self.bonus_phase:
            self.start_onslaught()
        # ONSLAUGHT: one entrance opportunity per 16 frames; mature first.
        elif self.comtimer and not self.comoff and not frame&15 and (self.pending_comets or self.pending_dwarfs):
            owner=0 if not hasattr(self,'targets') or frame&32 else 1
            grown=bool(self.pending_comets)
            if self.comets.enter(self,owner,grown,onslaught=True):
                if grown:self.pending_comets-=1
                else:self.pending_dwarfs-=1
        if self.comtimer and (frame+1)%16==0:
            self.comtimer-=1
            if not self.comtimer:self.stop_onslaught()
        if self.delay:self.delay-=1
        if self.delay or any(self.comets.slots):return
        if not (self.pending_comets or self.pending_dwarfs):self.comtimer=min(3,self.comtimer)
        if self.comtimer or self.respawn or self.over or getattr(self,'lost',False):return
        self.new_wave()
    def award(self,n,owner=0):
        self.score+=n+10*(self.level-1)
        if self.bonus and self.score>=self.next_bonus:
            self.lives=min(10,self.lives+1); self.next_bonus+=self.bonus; self.sound("extra_life")
    def split(self,i,player=True,owner=0):
        r=self.rocks[i]
        if r is None or r.explosion:return
        if player:
            self.award(BASE_SCORE[r.size],owner);self.saucers.rock_hit()
        size=r.size//2
        self.sound("pop" if size and all(o is not None for o in self.rocks) else "explosion")
        if size:
            for axis in (0,1):
                slot=next((s for s in range(16,-1,-1) if self.rocks[s] is None),None)
                if slot is None:break
                family=self.picture(); vx,vy=self.velocity(r.vx),self.velocity(r.vy)
                x,y=r.x,r.y
                if axis==0:x ^= (vx&31)*2
                else:y ^= (vy&31)*2
                self.rocks[slot]=Rock(x,y,vx,vy,size,family)
        r.explosion=0xa0
    def bounce(self,i):
        r=self.rocks[i]; g=self.flight
        if not self.entering and not self.invincible:
            g.shield_energy=max(0,g.shield_energy-0x1800)
            if g.shield_energy<0x1800:g.shield_energy=0
        if self.last_contact!=i:
            vx,vy=g.vx//256,g.vy//256
            g.vx=(r.vx<<8)|(g.vx&255);g.vy=(r.vy<<8)|(g.vy&255)
            r.vx=vx if abs(vx)>=4 else (-3 if g.x>=r.x else 3)
            r.vy=vy if abs(vy)>=4 else (-3 if g.y>=r.y else 3)
    def enemy_hit(self,vx,vy,contact_id=-2,body=None):
        g=self.flight
        if self.respawn or self.over:return
        if g.shield or self.entering or self.invincible:
            if not self.entering and not self.invincible:
                g.shield_energy=max(0,g.shield_energy-0x1800)
                if g.shield_energy<0x1800:g.shield_energy=0
            if self.last_contact!=contact_id:
                if body:body.vx,body.vy=g.vx//256,g.vy//256
                g.vx=(vx<<8)|(g.vx&255);g.vy=(vy<<8)|(g.vy&255)
            self.last_contact=contact_id
        else:
            self.destroy_ship()
    def destroy_ship(self):
        """Start the separate SHPEXP and SDELAY phases (also used by F7)."""
        if self.respawn or self.over:return
        self.sound("explosion")
        self.lives-=1; self.respawn=160; self.entering=0
        self.stop_onslaught()
        self.flight.shield=False; self.flight.thrust=False
        self.ship_explosion=ShipExplosion()
    def tick(self,left=False,right=False,thrust=False,fire=False,shield=False):
        g=self.flight
        if self.over: g.anim.tick();return
        dead=bool(self.respawn)
        frame=g.frame
        self.entering=advance_entry(self.entering,self.saucers)
        if dead:g.tick_inactive(self.ship_explosion is not None)
        else:g.tick(left,right,thrust,fire,shield,cage=bool(self.comtimer),emit=self.sound)
        if self.respawn:
            if self.ship_explosion is not None:
                self.ship_explosion.tick(frame)
                if not self.ship_explosion.counter:self.ship_explosion=None
            else:
                self.respawn-=1
                if not self.respawn:
                    if self.lives<=0:self.over=True
                    elif self.comtimer:self.respawn=1
                    else:
                        xy=candidate(self.byte,0,g.x,g.y)
                        if clear_area(*xy,enemies(self)) and directed_clear(self,0):self.spawn(xy)
                        else:self.respawn=1
        for i,r in enumerate(self.rocks):
            if r is not None and not r.tick():self.rocks[i]=None
        self.saucers.tick(self)
        self.mines.tick(self,frame)
        self.comets.tick(self,frame)
        # Reverse object/shot order, no wrap-around collision across screen edges.
        for shot in reversed(g.shots[:]):
            for i in range(16,-1,-1):
                r=self.rocks[i]
                if r and not r.explosion and hit(shot.x,shot.y,r):
                    self.split(i);g.shots.remove(shot);break
        contact=self.last_contact if self.last_contact>=17 else -1
        if not dead and not self.respawn and not self.over:
            for i in range(16,-1,-1):
                r=self.rocks[i]
                if r and not r.explosion and hit(g.x,g.y,r,True):
                    if g.shield or self.entering or self.invincible:
                        self.bounce(i);contact=i
                    else:
                        self.split(i);self.destroy_ship();break
        self.last_contact=contact
        self.update_onslaught(frame)
