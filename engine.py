"""Source-derived fighter motion and vector paths. No CPU, ROM, AVG or pygame dependency."""
from dataclasses import dataclass, field
from artwork import SHIPS, PICTURES, SINE
FPS=1512000/24576
W,H=8192,6144 # position units: 1/8 of a logical screen unit
BEAM=255/256
FAMILIES=('Spinner CW','Spinner CCW','Double pyramid','Cube','Star','Pentagon','Plane','Hexagon','Saucer')


def sin8(a):
    a &= 255
    sign=-1 if a&128 else 1
    a &=127
    return sign*SINE[min(a,128-a)]

def cos8(a): return sin8(a+64)

def friction(v):
    # SHIPFRICTION: negate shifted signed high byte, rounding toward rest.
    return v-(v//128+1) if v>0 else v-v//128 if v<0 else 0

def accelerate(v, component, multiplier=4):
    # MOVE / MOVE2: high byte saturated separately, low byte retained.
    v += component*multiplier
    return (max(-64,min(63,v//256))*256)+(v&255)

def pos(x,y): return x/8*BEAM, (768-y/8)*BEAM

def wrap_y(y):
    if y<0: return (H-256)+(y&255)
    if y>=H: return y&255
    return y

def ship_lines(angle, player=0, thrust=False):
    angle &=255
    sy=-1 if angle>=128 else 1
    a=256-angle if angle>=128 else angle
    sx=-1 if a>=64 else 1
    if a>=64: a=128-a
    p=SHIPS[f'SHP{"AB"[player]}{a//4}']
    x=y=0
    whole=23 if player==0 else 21
    for i,(dx,dy,draw,_) in enumerate(p if thrust else p[:whole]):
        nx,ny=x+dx*sx,y+dy*sy
        if draw:
            yield (x,y,nx,ny,7 if i>=whole else (4 if player==0 else 2),15 if i>=whole else 13)
        x,y=nx,ny

@dataclass
class Animation:
    frame:int=0
    spin:list=field(default_factory=lambda:[0]*4)
    colors:list=field(default_factory=lambda:[0]*4)
    saucer:int=0
    saucer_colors:list=field(default_factory=lambda:[(4,15),(7,14),(1,15)])
    def tick(self):
        # ROTAST / MOVSAU. Low pair advances each frame, high pair every four.
        for i in ([0,1,2,3] if self.frame%4==0 else [0,1]):
            d=1 if i%2==0 else -1
            self.spin[i]=(self.spin[i]+d)%4
            if (d==1 and self.spin[i]==0) or (d==-1 and self.spin[i]==3):
                self.colors[i]=(self.colors[i]+d)%(4 if i>=2 else 3)
        if self.frame%4==0:
            self.saucer=(self.saucer+1)%4
            if self.saucer==0:
                a,b,c=self.saucer_colors; self.saucer_colors=[b,c,a]
        self.frame+=1
    def picture(self,family):
        if family==8: return f'SAUC{self.saucer}'
        prefix,suffix=(('ROCK','1'),('ROCK','2'),('PYRM','1'),('CUBE','1'),('STAR','1'),('PENT','1'),('PLN','1'),('HEXA','1'))[family]
        i=family if family<4 else 2+family%2
        return f'{prefix}{self.spin[i]}{suffix}'
    def palette(self,name):
        if name.startswith('SAU'): return self.saucer_colors[int(name[-1])-1]
        i=2 if name.startswith('PYR') else int(name[-2])-1
        choices=(4,6,1,2) if i==2 else (1,2,4)
        return choices[(self.colors[i]+int(name[-1])-1)%len(choices)],14
    def lines(self,family,color=3):
        x=y=0; c,z=color,14
        for op in PICTURES[self.picture(family)]:
            if op[0]=='c': c,z=op[1:]
            elif op[0]=='palette': c,z=self.palette(op[1])
            else:
                _,dx,dy,draw=op; nx,ny=x+dx,y+dy
                if draw and c and z: yield x,y,nx,ny,c,z
                x,y=nx,ny

@dataclass
class Shot:
    x:int; y:int; vx:int; vy:int; life:int=18
    def tick(self,frame):
        self.x=(self.x+self.vx)%W; self.y=wrap_y(self.y+self.vy)
        if frame%4==0: self.life-=1

@dataclass
class Flight:
    x:int=W//2; y:int=H//2; angle:int=0; vx:int=0; vy:int=0
    shield_energy:int=0xf000; shield:bool=False; thrust:bool=False
    frame:int=0; shots:list=field(default_factory=list); last_fire:bool=False
    anim:Animation=field(default_factory=Animation)
    def tick_inactive(self,exploding=False):
        # MOVE applies SHIPFRICTION on every exploding frame, not just
        # alternating control frames. Absent objects do not move in MOTION.
        if exploding:
            self.vx=friction(self.vx);self.vy=friction(self.vy)
            self.x=(self.x+self.vx//256)%W;self.y=wrap_y(self.y+self.vy//256)
        self.shield=False;self.thrust=False;self.last_fire=False
        for shot in self.shots:shot.tick(self.frame)
        self.shots[:]=[s for s in self.shots if s.life>0]
        self.anim.tick();self.frame+=1
    def tick(self,left=False,right=False,thrust=False,fire=False,shield=False,cage=False,player=0,damaged=False,competitive=False,emit=None):
        # A2IRQ: four increments/decrements per nominal game frame.
        self.angle=(self.angle+(2 if damaged else 4)*(int(left)-int(right)))&255
        # FIRE runs before MOVE and DOSHIELD; edge triggered, four slots.
        slot=next((n for n in range(0 if damaged else 3,-1,-1) if n not in {getattr(s,'fighter_slot',-1) for s in self.shots}),None) if competitive else None
        if fire and not self.last_fire and not self.shield and (slot is not None if competitive else len(self.shots)<4):
            dx=cos8(self.angle)//2; dy=sin8(self.angle)//2
            clamp=lambda n:max(-111,min(111,n))
            self.shots.append(Shot((self.x+dx+dx//2)%W,wrap_y(self.y+dy+dy//2),clamp(dx+self.vx//256),clamp(dy+self.vy//256)))
            if competitive:self.shots[-1].fighter_slot=slot
            if emit:emit(("red_fire","green_fire")[player])
        self.last_fire=fire
        self.thrust=thrust
        if self.frame%2==player:
            if thrust:
                if emit:emit("thrust")
                self.vx=accelerate(self.vx,cos8(self.angle),2 if damaged else 4); self.vy=accelerate(self.vy,sin8(self.angle),2 if damaged else 4)
            else:
                self.vx=friction(self.vx); self.vy=friction(self.vy)
        if cage:
            from onslaught import wall_axis
            self.x,self.vx,hx=wall_axis(self.x+self.vx//256,self.vx,W,True)
            self.y,self.vy,hy=wall_axis(self.y+self.vy//256,self.vy,H,True)
            if shield:
                from station_damage import drain_shield
                for _ in range(int(hx)+int(hy)):
                    if self.shield_energy>>8:self.shield_energy=drain_shield(self.shield_energy)
        else:self.x=(self.x+self.vx//256)%W; self.y=wrap_y(self.y+self.vy//256)
        for s in self.shots: s.tick(self.frame)
        self.shots=[s for s in self.shots if s.life>0]
        self.shield=shield and self.shield_energy>0
        if self.shield:
            if emit:emit(("red_shield","green_shield")[player])
            self.shield_energy-=0x30
            if self.shield_energy<0x1800: self.shield_energy=0
        self.anim.tick(); self.frame+=1
