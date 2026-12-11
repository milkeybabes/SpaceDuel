"""Native dwarf/comet lifecycle: INCOMET, STCOMET, DOCOMETS, KLMI7.
Original vector paths from AS2ROM. Integration boundaries in checklist.
"""
from dataclasses import dataclass,field
from engine import W,H,wrap_y,cos8,sin8
from mines import mine_atan
from saucers import signed,contact
DWARF=((0,24,0),(4,-16,6),(18,0,6),(-16,-10,6),(6,-18,6),(-12,12,6),(-12,-12,6),(6,18,6),(-16,10,6),(18,0,6),(4,16,6))
COMET=((8,0,0),(15,8,1),(-16,-3,1),(7,15,1),(-11,-12,1),(-3,16,1),(-3,-16,1),(-11,12,1),(7,-15,1),(-16,3,1),(15,-8,1),(-15,-8,1),(16,3,1),(-7,-15,1),(11,12,1),(3,-16,1),(3,16,1),(11,-12,1),(-7,15,1),(16,-3,1),(-15,8,1))

def comet_lines(grown,frame):
    x=y=0;c=(frame&7) if grown else 3
    for dx,dy,z in (COMET if grown else DWARF):
        nx,ny=x+dx,y+dy
        if z and c:yield x,y,nx,ny,c,14 if grown else 12
        x,y=nx,ny

def direction(x,y,target,wrap=False):
    dx=target.x//256-x//256;dy=target.y//256-y//256
    if wrap:
        if dx>=19:dx-=32
        elif dx<-19:dx+=32
        if dy>=14:dy-=24
        elif dy<-14:dy+=24
    return mine_atan(dx,dy)

def perimeter(a,target):
    # INCO20: select a perimeter point at least two high bytes away on each axis.
    for _ in range(256):
        p=a>>3
        if a&1:
            x=0 if a&2 else W-1
            y=(p if p<24 else (p-24)*3)*256
        else:
            x=p*256;y=0 if a&2 else H-1
        if abs(x//256-target.x//256)>=2 and abs(y//256-target.y//256)>=2:return x,y
        # CMP #2 leaves carry clear for this retry.
        a=(a+0x21)&255
    raise RuntimeError('INCOMET perimeter search exhausted')

@dataclass
class Comet:
    x:int;y:int;target:int;angle:int;top:int=32;turn:int=0
    grown:bool=False;speed:int=0;vx:int=0;vy:int=0;explosion:int=0;leaving:bool=False
    def grow(self,top,turn):
        self.grown=True;self.top=top;self.turn=turn
    def steer(self,target,ramp):
        # ramp includes carry from CPX for slots 4–7.
        if not self.leaving and target is not None:
            delta=signed(direction(self.x,self.y,target,self.grown)-(self.angle>>8))
            self.angle=(self.angle+(-self.turn if delta<0 else self.turn)*64)&65535
        if self.speed<self.top:self.speed+=4+ramp
        self.vx=cos8(self.angle>>8)*self.speed//256
        self.vy=sin8(self.angle>>8)*self.speed//256
    def move(self,top,turn):
        if self.explosion:
            self.explosion+=1+((256-self.explosion)//16)
            if self.explosion>=256:return False
        x,y=self.x+self.vx,self.y+self.vy
        if not (0<=x<W and 0<=y<H) and not self.explosion:
            if self.leaving:return False
            if not self.grown:self.grow(top,turn)
        self.x=x%W;self.y=wrap_y(y)
        return True

@dataclass
class CometField:
    slots:list=field(default_factory=lambda:[None]*8)
    top:list=field(default_factory=lambda:[32,32]);turn:list=field(default_factory=lambda:[32,32]);first:list=field(default_factory=lambda:[32,32]);ramp:list=field(default_factory=lambda:[2,2])
    probability:list=field(default_factory=lambda:[0,0]);hits:list=field(default_factory=lambda:[0,0]);limit:int=1
    starts:list=field(default_factory=lambda:[0,4])
    def target(self,game,i):
        if hasattr(game,'targets'):return game.target(i)
        return None if game.respawn or game.over else game.flight
    def enter(self,game,owner=0,force=None,onslaught=False):
        target=self.target(game,owner)
        if target is None:return False
        indices=range(min(owner*4+3,self.starts[owner]),owner*4-1,-1) if force is None else range(owner*4+3,owner*4-1,-1)
        if onslaught and not hasattr(game,"station"):indices=range(7,-1,-1)
        i=next((i for i in indices if self.slots[i] is None),None)
        if i is None or (force is None and sum(c is not None for c in self.slots)>=self.limit):return False
        x,y=perimeter(game.byte(),target)
        c=Comet(x,y,owner,direction(x,y,target)<<8,self.first[owner])
        if force is True or (force is None and game.byte()<self.probability[owner]):c.grow(self.top[owner],self.turn[owner])
        self.slots[i]=c
        game.saucers.reset_entry(owner)
        return True
    def monster_hit(self,game,owner=0):
        self.hits[owner]+=1;n=self.hits[owner];total=sum(self.hits)
        if getattr(game,'competitive',False):
            if n>=32:self.probability[owner]=min(127,self.probability[owner]+1)
            if n<256 and n%8==0:self.ramp[owner]=min(127,self.ramp[owner]+1)
            if n==3:self.starts[owner]=owner*4+3
            if self.hits[0]%4==0:self.limit+=1 # UPDIF3 adds LMONHITS to itself
        elif hasattr(game,'station'):
            if total>=32:self.probability[owner]=min(127,self.probability[owner]+1)
            if total>=16 and total%16==0:self.ramp[owner]=min(127,self.ramp[owner]+1)
            if game.drone:
                if total in (7,15,37) or total>37 and total%8==0:
                    self.limit+=1;self.starts=[min(3,self.starts[0]+1),min(7,self.starts[1]+1)]
            elif total%16==0:
                self.limit+=1;self.starts=[min(3,self.starts[0]+1),min(7,self.starts[1]+1)]
        else:
            if n>=32 and n%2==0:self.probability[0]=min(127,self.probability[0]+1)
            if n%8==0 and n<256:self.ramp[0]=min(127,self.ramp[0]+1)
            if n in (4,15,25):self.limit+=1;self.starts[0]=min(3,self.starts[0]+1)
    def destroy(self,game,c,owner=0,player=True):
        if c.explosion:return
        c.explosion=0xa0
        if player:
            game.award(200,owner=owner)
            self.monster_hit(game,owner)
        game.sound("explosion")
    def tick(self,game,frame):
        if (frame+1)%1024==0:
            d=game.difficulty_index
            for i in range(2):
                # MDIF20 calculates but never stores NWCACH; only existing
                # comets gain turn in FRCALC. CMP carry feeds speed ADC.
                carry=int(self.turn[i]>=64)
                increase=(1,2,3,4)[d]+carry
                if self.top[i]+increase<128:self.top[i]+=increase
                if self.first[i]<64:self.first[i]+=(2,3,4,5)[d]
        if (frame+1)%256==0:
            for c in self.slots:
                if c and c.grown and not c.explosion:
                    if c.speed<16:c.speed+=1
                    if c.turn<112:c.turn+=2
        for i,c in enumerate(self.slots):
            if c is None:continue
            if getattr(game,"lost",False) or (not hasattr(game,"station") and game.respawn):c.leaving=True
            owner=c.target
            if not c.move(self.top[owner],self.turn[owner]):self.slots[i]=None;continue
            if c.explosion:continue
            if frame%32==i*4:c.steer(self.target(game,owner),self.ramp[i//4]+i//4)
        # COLIDE checks enemy shots against comets only after player targets.
        station=hasattr(game,'targets')
        shots_by_owner=[(game.shot_owner(s),s) for s in game.shot_lists()] if getattr(game,"competitive",False) else [(1,game.station.ships[1].shots),(0,game.station.ships[0].shots)] if station else [(0,game.flight.shots)]
        for owner,shots in shots_by_owner:
            for sh in reversed(shots[:]):
                for c in reversed(self.slots):
                    if c and not c.explosion and contact(sh.x,sh.y,c.x,c.y,0x38):
                        shots.remove(sh);self.destroy(game,c,owner);break
        for owner,p in (game.targets() if station else [(0,game.flight)] if not game.respawn and not game.over else []):
            for i,c in enumerate(self.slots):
                if c and not c.explosion and contact(p.x,p.y,c.x,c.y,0x68):
                    if station:
                        result=game.damage_end(owner,40+i,c)
                        if result in ('partial','fatal'):
                            self.destroy(game,c,owner)
                            for other in self.slots:
                                if other and other.target==owner:other.target=1-owner
                            break
                        if result=='shield' and 40+i not in game.previous_contacts[owner]:c.angle=(mine_atan(c.vx,c.vy)<<8)|(c.angle&255);c.turn//=4
                    else:
                        shield=p.shield or game.entering or game.invincible
                        prev=game.last_contact
                        game.enemy_hit(c.vx,c.vy,40+i,c)
                        if shield and prev!=40+i:c.angle=(mine_atan(c.vx,c.vy)<<8)|(c.angle&255);c.turn//=4
                        if not shield:self.destroy(game,c);break
