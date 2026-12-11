"""Linked-pair motion and damage primitives: ASTRD2 RIGTHRUST/POSBAR/DORIGID. Combat integration is in station_battle.py; fidelity limits are documented in docs/FIDELITY.md."""
from dataclasses import dataclass, field
from engine import W,H,cos8,sin8,wrap_y,Shot
from ship_explosion import ShipExplosion
from station_damage import drain_shield, rod_vector

def signed(n,bits=8):
    n &= (1<<bits)-1
    return n-(1<<bits) if n&(1<<(bits-1)) else n

def mult(a,b): return a*b//256

def clamp(v): return max(-64,min(63,v//256))*256+(v&255)

def damp(v): return v-(v//256+1) if v>0 else v-v//256 if v<0 else 0

@dataclass
class End:
    x:int=0; y:int=0; angle:int=0; vx:int=0; vy:int=0
    thrust:bool=False; last_fire:bool=False
    shots:list=field(default_factory=list)
    damaged:bool=False; explosion:ShipExplosion|None=None; absent:bool=False
    delay:int=0; entry:int=0; shield:bool=False; shield_energy:int=0xf000

@dataclass
class Station:
    drone:bool=True
    x:int=W//2; y:int=H//2; vx:int=128; vy:int=128
    bar:int=128; angular:int=0; frame:int=0
    ships:list=field(default_factory=lambda:[End(),End()])
    fuse:int=0x80
    straddle:int=0
    def damage(self,i,force=False):
        """DSTXSHIP station branches; return outcome for the collision caller."""
        s=self.ships[i]
        if s.absent or s.explosion is not None:return "inactive"
        if not force and (s.entry or s.shield):
            if not s.entry:s.shield_energy=drain_shield(s.shield_energy,True,True)
            return "shield"
        if not any(p.damaged for p in self.ships):
            s.damaged=True; s.explosion=ShipExplosion(counter=0xb8)
            return "partial"
        s.explosion=ShipExplosion();s.delay=0xa0
        if self.fuse>=0x80:self.fuse=0x7f
        return "fatal"
    def rod(self):
        # DRAWROD chooses the first non-exploding, visible endpoint (1 then 0).
        for i in (1,0):
            s=self.ships[i]
            if not s.absent and s.explosion is None:
                return s,rod_vector(self.x,self.y,s.x,s.y,self.fuse)
        return None
    def __post_init__(self): self.positions()
    def thrust(self,i):
        a=((self.bar>>8) ^ (128 if i else 0)); r=(self.ships[i].angle-a)&255
        s,c=sin8(r),cos8(r)
        self.angular=signed(self.angular+mult(s,40),16)
        t=mult(s,240)
        self.vy=clamp(self.vy+signed(2*mult(cos8(a),t)))
        self.vx=clamp(self.vx+signed(2*mult(cos8(a+64),t)))
        t=mult(c,240)
        self.vx=clamp(self.vx+signed((cos8(a)*t)//128))
        self.vy=clamp(self.vy+signed((sin8(a)*t)//128))
    def positions(self):
        a=self.bar>>8; dx=cos8(a)*2;dy=sin8(a)*2
        for i,s in enumerate(self.ships):
            sign=1 if i==0 else -1
            s.x=self.x+sign*dx; s.y=self.y+sign*dy
            # POSBAR uses the high angular byte, with a factor of six.
            s.vx=signed(self.vx//256+-sign*6*mult(-sin8(a^128),self.angular//256))
            s.vy=signed(self.vy//256+-sign*6*mult(cos8(a^128),self.angular//256))
    def tick(self,p0=(False,)*4,p1=(False,)*4,cage=False,emit=None):
        controls=(p0,p0 if self.drone else p1)
        for i,s in enumerate(self.ships):
            if s.entry:s.entry=(s.entry+2)&255
            if s.absent and s.damaged and self.fuse>=0x80:
                s.absent=False;s.entry=2
            left,right,thrust,fire,*extra=controls[i]
            shield=bool(extra and extra[0])
            if self.drone and i==1:s.angle=self.ships[0].angle
            else:s.angle=(s.angle+(2 if s.damaged else 4)*(int(left)-int(right)))&255
            s.thrust=thrust
            # FIRE1 searches descending slots; PRTSTTABLE starts at slot 0
            # for damaged ships, leaving any previously fired shots alive.
            used={getattr(shot,"station_slot",-1) for shot in s.shots}
            slot=next((n for n in range(0 if s.damaged else 3,-1,-1) if n not in used),None)
            if fire and not s.last_fire and not s.shield and not s.absent and s.explosion is None and slot is not None:
                dx=cos8(s.angle)//2;dy=sin8(s.angle)//2
                limit=lambda n:max(-111,min(111,n))
                shot=Shot((s.x+dx+dx//2)%W,wrap_y(s.y+dy+dy//2),limit(dx+s.vx),limit(dy+s.vy))
                shot.station_slot=slot;s.shots.append(shot)
                if emit:emit(("red_fire","green_fire")[i])
            s.last_fire=fire
            s.shield=shield and not s.absent and s.explosion is None and bool(s.shield_energy>>8)
            if s.shield:
                if emit:emit(("red_shield","green_shield")[i])
                s.shield_energy=drain_shield(s.shield_energy,True)
        # DORIGID processes end 1 first, then end 0. POSBAR uses the
        # cached offsets and rotation terms from end 1 for end 0.
        for i in (1,0):
            # In drone mode DORIGID loads X=0 before RIGTHRUST,
            # even during the end-1 pass. This doubles the end-0 torque.
            if self.ships[i].delay:continue
            if self.ships[i].thrust and (self.drone or i==self.frame%2):
                self.thrust(0 if self.drone else i)
                if emit:emit("thrust")
            a=(self.bar>>8)^128
            dx,dy=2*cos8(a),2*sin8(a)
            if i==1 or self.ships[1].delay:
                if i==0:a=self.bar>>8;dx,dy=2*cos8(a),2*sin8(a)
                rx=signed(6*mult(-sin8(a),self.angular//256));ry=signed(6*mult(cos8(a),self.angular//256))
                self.ships[i].x=self.x+dx;self.ships[i].y=self.y+dy
                self.ships[i].vx=signed(self.vx//256+rx);self.ships[i].vy=signed(self.vy//256+ry)
            else:
                self.ships[0].x=self.x-dx;self.ships[0].y=self.y-dy
                self.ships[0].vx=signed(self.vx//256-rx);self.ships[0].vy=signed(self.vy//256-ry)
        self.bar=(self.bar+self.angular)&65535
        if not any(s.thrust for s in self.ships):
            self.vx=damp(self.vx);self.vy=damp(self.vy);self.angular=damp(self.angular)
        if cage:
            # CKSTRADDLE tests the high bytes after POSBAR, before MOTION.
            a,b=self.ships
            if abs(signed(a.x//256-b.x//256))<16:self.straddle &= ~1
            if abs(signed(a.y//256-b.y//256))<12:self.straddle &= ~2
            # MOTION descending slots: pair, end 1, end 0. PREVXBAR /
            # PREVYBAR reverse the bar only if moving towards that edge.
            for obj in (self,self.ships[1],self.ships[0]):
                if obj is not self and obj.absent:continue
                for axis,limit,bit in (('x',W,1),('y',H,2)):
                    vel='v'+axis; v=getattr(obj,vel)
                    raw=getattr(obj,axis)+(v//256 if obj is self else v)
                    if not self.straddle&bit and not 0<=raw<limit:
                        if obj is not self:
                            setattr(obj,vel,signed(-v))
                        if obj is not self or axis=='x':self.angular=signed(-self.angular,16)
                        bv=getattr(self,vel)
                        if (raw<0 and bv<0) or (raw>=limit and bv>=0):setattr(self,vel,signed(-bv,16))
                        setattr(obj,axis,0 if raw<0 else limit-1)
                        for end in self.ships:
                            if end.shield and end.shield_energy>>8:end.shield_energy=drain_shield(end.shield_energy,True)
                    else:setattr(obj,axis,raw%W if axis=='x' else wrap_y(raw))
        else:
            self.x=(self.x+self.vx//256)%W;self.y=wrap_y(self.y+self.vy//256)
            for s in self.ships:
                if not s.absent:s.x=(s.x+s.vx)%W;s.y=wrap_y(s.y+s.vy)
        for s in self.ships:
            for shot in s.shots:shot.tick(self.frame)
            s.shots[:]=[sh for sh in s.shots if sh.life>0]
        for s in self.ships:
            if s.explosion is not None:
                s.explosion.tick(self.frame)
                if not s.explosion.counter:s.explosion=None;s.absent=True
        # DRAWROD decrements the fuse only if a live ship draws the rod.
        if 0<self.fuse<0x80:
            survivor=next((s for s in reversed(self.ships) if not s.absent and s.explosion is None),None)
            if survivor is not None:
                self.fuse-=1
                if not self.fuse:
                    if emit:emit("stop_fuse");emit("explosion")
                    survivor.explosion=ShipExplosion();survivor.delay=0x20
        self.frame+=1
