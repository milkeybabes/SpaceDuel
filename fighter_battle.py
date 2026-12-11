"""Competitive GAME=0 fighters. DSTRCT, DSTXSHIP, SHPEXP, MOVE, POINTS.
Shared enemy fields, independent ship state and score. See fidelity checklist.
"""
from dataclasses import dataclass
from engine import Flight, W,H,wrap_y,friction
from battle import Game,hit,RADII
from saucers import contact
from ship_explosion import ShipExplosion
from ship_entry import candidate,clear_area,enemies,directed_clear,advance_entry

@dataclass
class Fighter(Flight):
    damaged:bool=False
    entry:int=0
    delay:int=0
    explosion:ShipExplosion|None=None
    opponent_hit:bool=False
    reserve:int=0
    points:int=0
    next_life:int=0
    absent:bool=False

class FighterGame(Game):
    competitive=True
    def __init__(self,**kw):
        self.fighters=[Fighter(),Fighter()]
        super().__init__(flight=self.fighters[0],**kw)
        self.contacts=[set(),set()];self.previous_contacts=[set(),set()]
    def spawn(self):
        for i,s in enumerate(self.fighters):
            s.reserve=self.initial_lives-1;s.next_life=self.bonus
            self.place(i)
            self.sound(("red_entry","green_entry")[i])
    def place(self,i,position=None):
        s=self.fighters[i]
        s.x,s.y=position if position is not None else candidate(self.byte,i,s.x,s.y)
        s.vx &=255;s.vy &=255;s.shield_energy=0xf000;s.shield=False;s.thrust=False
        s.entry=16;s.delay=0;s.explosion=None;s.absent=False
    def active(self,i):
        s=self.fighters[i];return not self.over and not s.absent and s.explosion is None
    def targets(self):return [(i,self.fighters[i]) for i in (1,0) if self.active(i)]
    def target(self,i):return self.fighters[i] if self.active(i) else next((s for _,s in self.targets()),None)
    def shot_lists(self):return [self.fighters[i].shots for i in (1,0)]
    def shot_owner(self,shots):return 0 if shots is self.fighters[0].shots else 1
    def award(self,n,owner=0):
        s=self.fighters[owner];s.points+=n+10*(self.level-1)
        if self.bonus and s.points>=s.next_life:
            s.reserve=min(10,s.reserve+1);s.next_life+=self.bonus;self.sound("extra_life")
        self.score=sum(p.points for p in self.fighters)
    def split(self,i,player=True,owner=0):
        if player and self.rocks[i] and not self.rocks[i].explosion:
            from battle import BASE_SCORE
            self.award(BASE_SCORE[self.rocks[i].size],owner);self.saucers.rock_hit()
        super().split(i,False)
    def damage_end(self,i,contact_id=-2,body=None,force=False,opponent=None):
        s=self.fighters[i]
        if not self.active(i):return 'inactive'
        if not force and (self.invincible or s.shield or s.entry):
            if not self.invincible and not s.entry:
                s.shield_energy=max(0,s.shield_energy-0x1800)
                if s.shield_energy<0x1800:s.shield_energy=0
            self.contacts[i].add(contact_id)
            if body is not None and contact_id not in self.previous_contacts[i]:
                vx,vy=s.vx//256,s.vy//256
                s.vx=(body.vx<<8)|(s.vx&255);s.vy=(body.vy<<8)|(s.vy&255)
                body.vx=vx if abs(vx)>=4 else (-3 if s.x>=body.x else 3)
                body.vy=vy if abs(vy)>=4 else (-3 if s.y>=body.y else 3)
            return 'shield'
        self.sound("explosion")
        s.opponent_hit=opponent is not None
        if s.opponent_hit:self.award(250 if s.damaged else 500,opponent)
        else:s.damaged=True
        s.explosion=ShipExplosion(counter=0xe0 if s.opponent_hit else 0xa0)
        s.delay=160;s.entry=0;s.shield=False;s.thrust=False
        for c in self.comets.slots:
            if c and c.target==i:c.target=1-i
        return 'fatal'
    def safe_entry(self,i,position=None):
        s=self.fighters[i];other=self.fighters[1-i]
        xy=position if position is not None else (s.x,s.y)
        objects=enemies(self)
        if not other.absent:objects.append((other,other.vx//256,other.vy//256))
        return clear_area(*xy,objects) and directed_clear(self,i)
    def return_ship(self,i):
        s=self.fighters[i];other=self.fighters[1-i]
        if self.comtimer:return
        if (not s.opponent_hit or s.damaged) and not s.reserve and other.damaged:return
        # MOVE: new candidate each attempt; don't reset ship or spend a life
        # until the entire NEARBY/EENMWAIT check succeeds.
        xy=candidate(self.byte,i,s.x,s.y)
        if not self.safe_entry(i,xy):return
        self.place(i,xy)
        if (not s.opponent_hit or s.damaged) and s.reserve:s.reserve-=1;s.damaged=False
        s.opponent_hit=False
        self.saucers.reset_spawn()
        self.sound(("red_entry","green_entry")[i])
    def tick_fighters(self,p0,p1):
        if self.over:return
        frame=self.flight.frame;self.contacts=[set(),set()]
        for i,s in enumerate(self.fighters):
            s.entry=advance_entry(s.entry,self.saucers)
            if self.active(i):
                s.tick(*(p0 if i==0 else p1),cage=bool(self.comtimer),player=i,damaged=s.damaged,competitive=True,emit=self.sound)
            else:
                s.tick_inactive(s.explosion is not None)
                if s.explosion:
                    s.explosion.tick(frame)
                    if not s.explosion.counter:s.explosion=None;s.absent=True
                else:
                    if s.delay:s.delay-=1
                    if not s.delay:self.return_ship(i)
        for j,r in enumerate(self.rocks):
            if r is not None and not r.tick():self.rocks[j]=None
        if (frame+1)%4096==0:
            slot=next((j for j in range(5,-1,-1) if self.mines.slots[j] is None),None)
            if slot is not None:self.mines.enter(self,slot)
        self.saucers.tick(self);self.mines.tick(self,frame);self.comets.tick(self,frame)
        for shots in self.shot_lists():
            i=self.shot_owner(shots)
            for shot in reversed(shots[:]):
                # Opponent collision; global COLIDE ordering remains on checklist.
                other=self.fighters[1-i]
                if self.active(1-i) and contact(shot.x,shot.y,other.x,other.y,48):
                    self.damage_end(1-i,opponent=i);shots.remove(shot);continue
                for j in range(16,-1,-1):
                    r=self.rocks[j]
                    if r and not r.explosion and hit(shot.x,shot.y,r):
                        self.split(j,owner=i);shots.remove(shot);break
        a,b=self.fighters
        if self.active(0) and self.active(1) and contact(a.x,a.y,b.x,b.y,96):
            for s in (a,b):s.x=(s.x-(s.vx//256))%W;s.y=wrap_y(s.y-(s.vy//256))
            for axis in ('vx','vy'):
                av,bv=getattr(a,axis),getattr(b,axis)
                setattr(a,axis,(bv&~255)|(av&255));setattr(b,axis,(av&~255)|(bv&255))
        for i,s in self.targets():
            for j in range(16,-1,-1):
                r=self.rocks[j]
                if r and not r.explosion and contact(s.x,s.y,r.x,r.y,RADII[r.size]+48):
                    if self.damage_end(i,j,r)=='fatal':self.split(j,owner=i);break
        self.previous_contacts=self.contacts
        if all(s.absent and s.damaged and not s.reserve for s in self.fighters) and not any(self.shot_lists()):self.over=True
        if not self.over:self.update_onslaught(frame)
