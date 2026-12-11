"""Killer mine core: INKLMINE, KLMINES, DSTRCT, FRCALC, AS2ROM MINE."""
from dataclasses import dataclass,field
from engine import W,H,wrap_y,sin8,cos8,BEAM
from saucers import ATANA,contact,signed
SPEED=(0x58,0x50,0x40,0x38,0x30,0x28,0x20,0x10,8)
TURN=(9,7,6,6,6,6,6,3,2)
RIG_SPEED=(0x7f,0x6f,0x5f,0x4f,0x3f,0x2f,0x1f,0x0f,7)
RIG_TURN=(0x1f,0x17,0x10,0x0c,9,7,6,5,3)

def mine_limits(d,slot,wave,station=False,competitive=False):
    i=(~d&3)+slot
    if competitive:return (0x60,0x60,0x40,0x40,0x30,0x30,0x28,0x28,0x18)[i],(12,12,10,10,6,6,5,5,3)[i]
    top=(RIG_SPEED if station else SPEED)[i]
    turn=(RIG_TURN if station else TURN)[i]
    extra=((wave&255)<<1)&255
    increase=extra+((wave&255)>>7)  # carry from ASL WAVE
    if extra<128 and top+increase<128:top+=increase
    return top,turn
KSPEND=(0x70,0x60,0x60,0x50,0x40,0x18)
KCHEND=(0x18,0x10,0x10,0x0c,8,0xa2)
# The sixth entry in each five-byte table reads the next ROM byte.
MINE_PATH=((-8,0,0),(4,0,1),(4,4,1),(0,4,0),(0,-4,1),(4,-4,1),(4,0,0),(-4,0,1),(-4,-4,1),(0,-4,1),(0,4,1),(-4,4,1))
def mine_atan(x,y):
    # ATAN/COMP use two's complement. DIVIDE is evaluated with zero
    # initial scratch bits (the original retains the previous TEMP2).
    if y<0:return (-mine_atan(x,-y))&255
    if x<0:return (128-mine_atan(-x,y))&255
    if x==y:return 32
    if y>x:return 64-ATANA[(x*16)//y]
    return ATANA[(y*16)//x]

def mine_lines(color,frame):
    x=y=0;z=8|((frame-1)&15) if frame else 8
    for dx,dy,draw in MINE_PATH:
        nx,ny=x+dx,y+dy
        if draw:yield x,y,nx,ny,color,z
        x,y=nx,ny

@dataclass
class Mine:
    x:int;y:int;top:int;turn:int;angle:int=0;speed:int=0;color:int=1;vx:int=0;vy:int=0
    def steer(self,g,track=True):
        goal=mine_atan(signed(g.x//256-self.x//256),signed(g.y//256-self.y//256))
        delta=signed(goal-(self.angle>>8))
        if track:self.angle=(self.angle+(-self.turn if delta<0 else self.turn)*64)&65535
        if self.speed<self.top:
            diff=self.top-self.speed; self.speed+=max(1,diff//2)+(diff&1)
        self.vx=cos8(self.angle>>8)*self.speed//256;self.vy=sin8(self.angle>>8)*self.speed//256
    def hit(self,shot):
        self.speed=self.vx=self.vy=0;self.color+=1
        self.x=(self.x+shot.vx)%W;self.y=wrap_y(self.y+shot.vy)
        return self.color>=8

@dataclass
class Mines:
    slots:list=field(default_factory=lambda:[None]*6)
    def enter(self,game,slot):
        top,turn=mine_limits(game.difficulty_index,slot,game.wave,hasattr(game,"station"),getattr(game,"competitive",False))
        a,b=game.byte(),game.byte()
        x,y=(0,(b%24)*256) if game.flight.frame&128 else ((a%32)*256,0)
        self.slots[slot]=Mine(x,y,top,turn)
    def add(self,game):
        for _ in range(game.level-1):
            slot=next((i for i in range(5,-1,-1) if self.slots[i] is None),None)
            if slot is None:break
            self.enter(game,slot)
    def tick(self,game,frame):
        g=game.flight
        for i,m in enumerate(self.slots):
            if m is None:continue
            leaving=not any(game.rocks)
            if frame%64==i*8+4:
                target=game.target(0 if i%2 else 1) if hasattr(game,"targets") else g
                if target is not None:m.steer(target,not leaving)
            x,y=m.x+m.vx,m.y+m.vy
            if leaving and not (0<=x<W and 0<=y<H):
                self.slots[i]=None;continue
            m.x=x%W;m.y=wrap_y(y)
            if hasattr(game,"targets"):
                self.station_collision(game,i,m)
                if (frame+1)%1024==0:
                    if m.color>1:m.color-=1
                    if m.speed:
                        if m.speed<KSPEND[i]:m.speed+=2
                        if m.turn<KCHEND[i]:m.turn+=1
                continue
            for shot in reversed(g.shots[:]):
                if contact(shot.x,shot.y,m.x,m.y,0x18):
                    g.shots.remove(shot)
                    if m.hit(shot):
                        game.award(100);self.enter(game,i);break
            else:
                if not game.respawn and not game.over and contact(g.x,g.y,m.x,m.y,0x48):
                    game.enemy_hit(m.vx,m.vy,contact_id=19+i,body=m)
            if (frame+1)%1024==0:
                if m.color>1:m.color-=1
                if m.speed:
                    if m.speed<KSPEND[i]:m.speed+=2
                    if m.turn<KCHEND[i]:m.turn+=1

    def station_collision(self,game,i,m):
        for shots in game.shot_lists():
            for shot in reversed(shots[:]):
                if contact(shot.x,shot.y,m.x,m.y,0x18):
                    shots.remove(shot)
                    if m.hit(shot):
                        game.award(100,owner=game.shot_owner(shots))
                        self.enter(game,i);return
        for j,p in game.targets():
            if contact(p.x,p.y,m.x,m.y,0x48):
                game.damage_end(j,19+i,m)
