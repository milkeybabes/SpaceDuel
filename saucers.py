"""Ordinary and paired super-saucer gameplay, based on ENEMY/SCENT/EFIRE/FIRE3 in ASTRD2.MAC.
Native timing integration is provisional; see README. No CPU or ROM dependency.
"""
from dataclasses import dataclass, field
from engine import W,H,Shot,wrap_y,sin8,cos8

ATANA=(0,2,5,7,10,12,15,17,19,21,23,25,26,28,29,31)
SSPOS=(0x10,0x18,0x20,0x28,0x30)
EXVEL=(-0x10,-8,8,0x10)
SUPER_TIMES=(2,2,3,4,4,5,5,6,6,7,7,7,8,8) # AS2SAC TIME, distance 4..17

def super_y(y,vy,distance):
    # MOTION 92$–100$: high-byte bounds; hold low byte at limits.
    candidate=y+vy
    high=candidate//256
    if not 0<=high<24:high=23 if high<0 else 0
    if high<1:return y+256
    if high==1:return y
    if high+distance==23:return y
    if high+distance>23:return y-256
    return high*256+(candidate&255)

def super_distance_next(distance):
    # CPX #ZSAUCER+NMSAUCER clears carry before ADC #1.
    return distance+1 if distance+1<0x12 else distance

def signed(n):
    n &= 255
    return n-256 if n>=128 else n

def atan8(x,y):
    # ATAN's negative quadrants use COMP (ones' complement), not negation.
    if y<0:return (~atan8(x,~y))&255
    if x<0:return (~(atan8(~x,y)^0x80))&255
    if x==y:return 32
    if y>x:return (~(ATANA[(x*16)//y]-64))&255
    return ATANA[(y*16)//x]

def contact(x,y,ox,oy,radius):
    dx=(ox-x)//2;dy=(oy-y)//2
    dx=dx if dx>=0 else ~dx;dy=dy if dy>=0 else ~dy
    return dx<=radius and dy<=radius and dx+dy<=radius+radius//2

@dataclass
class Saucer:
    x:int;y:int;vx:int;vy:int;rock_target:bool; simple:bool
    min_vx:int; fire_delay:int=0; explosion:int=0
    def move(self,frame,byte):
        if self.explosion:
            self.explosion+=1+((255-self.explosion)//16)
            return self.explosion<256
        self.x+=self.vx;self.y=wrap_y(self.y+self.vy)
        if not 0<=self.x<W:return False
        if frame%128==2:self.vy=EXVEL[byte()&3]
        if frame%8==0:
            if self.min_vx<0 and self.vx>self.min_vx:self.vx-=1
            elif self.min_vx>0 and self.vx<self.min_vx:self.vx+=1
        return True

@dataclass
class SaucerField:
    ships:list=field(default_factory=lambda:[None,None])
    shots:list=field(default_factory=lambda:[[],[]])
    rock_timer:int=128; max_rock_timer:int=128; enemy_timer:int=127
    enemy_delay:int=160; cooldown:list=field(default_factory=lambda:[0,0])
    long_timer:int=256; hits:int=0
    fire_timers:list=field(default_factory=lambda:[0,0])
    super_active:bool=False
    super_distance:int=4
    super_time:int=2
    min_velocities:list=field(default_factory=lambda:[0,0])
    def reset_wave(self):
        self.rock_timer=self.max_rock_timer;self.enemy_timer=127
    def reset_spawn(self):
        self.max_rock_timer=min(255,self.max_rock_timer+16)
        self.reset_wave()
    def rock_hit(self):
        self.hits+=1;self.rock_timer=min(self.max_rock_timer,self.rock_timer+16)
        self.long_timer=min(1023,self.long_timer+16)
    def reset_entry(self,slot):
        self.enemy_timer=self.enemy_delay
        self.rock_timer=max(self.rock_timer,self.max_rock_timer//4)
    def enter(self,game,slot=0,rock_target=True,force_super=None):
        if self.ships[slot] is not None:return False
        simple=bool(game.byte()&64)
        if slot==0:
            eligible=self.ships[1] is None and not getattr(game,'comtimer',0)
            self.super_active=eligible and (bool(force_super) if force_super is not None else (not (game.byte()&1) and game.level>=3))
        elif self.super_active:return False
        paired=self.super_active and slot==0
        a=game.byte(); y=a&31
        if y>=24:y&=23
        if paired:y&=3
        vx=SSPOS[min(game.wave//4,4)]
        x=0 if a&64 else W-1
        if x:vx=-vx
        self.min_velocities[slot]=vx
        self.ships[slot]=Saucer(x,min(H-1,(y+1)*256),vx*2 if paired else vx,0,rock_target,True if paired else simple,vx,self.fire_timers[slot])
        if paired:
            self.super_distance=game.level+4
            self.sync_super()
        self.cooldown[slot]=60;self.reset_entry(slot)
        return True
    def sync_super(self):
        # SUPRC: the leader owns X; the follower shares its low Y byte,
        # separated by SUPRDIS high bytes. All four enemy shot slots share X.
        if not self.super_active:return
        leader=self.ships[0]
        if leader is None:return
        follower=self.ships[1]
        if follower is None:
            follower=self.ships[1]=Saucer(leader.x,leader.y,leader.vx,0,False,True,self.min_velocities[1],self.fire_timers[1])
        follower.x=leader.x;follower.y=leader.y+self.super_distance*256
        follower.vx=leader.vx;follower.simple=True;follower.explosion=0
        for shots in self.shots:
            for shot in shots:shot.x=leader.x
        self.super_time=SUPER_TIMES[self.super_distance-4]

    def destroy(self,game,slot,owner=0,monster=True):
        # RSAUC3 clears the flag on either saucer's destruction; survivor
        # retains its current velocity, timers and shots.
        s=self.ships[slot]
        if s is None or s.explosion:return
        s.explosion=160;self.super_active=False;game.award(300,owner=owner);game.sound("explosion")
        if monster:self.hits+=1;game.comets.monster_hit(game,owner)
        self.reset_entry(slot)

    def bounce_body(self,slot):
        # BOUNCE redirects follower impacts to the controlling saucer.
        return self.ships[0 if self.super_active else slot]

    def move_super(self,game,frame):
        leader=self.ships[0];follower=self.ships[1]
        if leader is None:self.super_active=False;return
        # MOTION traverses descending slots. A follower edge exit also
        # runs the super edge branch before SUPRC updates it from the leader.
        for i,s in ((1,follower),(0,leader)):
            if s is None:continue
            x=s.x+s.vx
            if not 0<=x<W:
                self.super_distance=super_distance_next(self.super_distance)
                if getattr(game,'lost',False) or game.respawn or getattr(game,'comtimer',0):
                    self.ships[i]=None;self.super_active=False;self.reset_entry(i)
                    if i==0:return
                    # Leader is now ordinary, so let its normal exit run.
                    if not leader.move(frame,game.byte):self.ships[0]=None;self.reset_entry(0)
                    return
            s.x=x%W
            s.y=super_y(s.y,s.vy,self.super_distance) if i==0 else wrap_y(s.y+s.vy)
        self.sync_super()
        if (frame+1)%8==0:
            for s in self.ships:
                if s is None:continue
                if s.vx<s.min_vx and s.min_vx>=0:s.vx+=1
                elif s.vx>s.min_vx and s.min_vx<0:s.vx-=1

    def fire(self,game,slot,frame,rock_count):
        s=self.ships[slot]
        if self.super_active and s is not None and not (frame&0x70):s.vy=EXVEL[game.byte()&3]
        if rock_count>=10 and self.long_timer>=0:return
        # EFIRE runs for inactive slots too, retaining their countdown.
        timer=s.fire_delay if s is not None else self.fire_timers[slot]
        timer=(timer-1)&255
        fast=frame>=128*256 or self.super_active or getattr(game,"fast_demo",False)
        self.fire_timers[slot]=timer if timer else (self.super_time if self.super_active else (9 if fast else 16))
        if s is not None:s.fire_delay=self.fire_timers[slot]
        if timer or s is None or s.explosion:return
        if self.super_active:a=(64,192)[slot]
        else:
            g=game.flight
            target=next((r for r in reversed(game.rocks) if r and not r.explosion),None) if s.rock_target else (game.target(slot) if hasattr(game,"targets") else g)
            if target is None or (target is g and (game.respawn or game.over)):return
            dx=signed((target.x-s.x)//64-s.vx//2);dy=signed((target.y-s.y)//64-s.vy//2)
            a=atan8(dx,dy);err=game.byte()&15
            if frame//256>=0x30:err//=2
            if game.byte()&128:err=~err
            a=(a+err)&255
        if len(self.shots[slot])>=2:return
        div=2 if fast else 4
        dx=cos8(a)//div;dy=sin8(a)//div
        clamp=lambda n:max(-111,min(111,n))
        self.shots[slot].append(Shot((s.x+dx+dx//2)%W,wrap_y(s.y+dy+dy//2),clamp(s.vx+dx),clamp(s.vy+dy),18 if fast else 36))
        game.sound("saucer_fire")
    def tick(self,game):
        frame=game.flight.frame-1; g=game.flight
        count=sum(r is not None for r in game.rocks)
        if frame%256==0:self.max_rock_timer=max(0,self.max_rock_timer-1)
        if frame%128==0:self.enemy_delay=max(9,self.enemy_delay-1)
        if frame%8==0 and count:
            self.rock_timer=max(0,self.rock_timer-1);self.enemy_timer=max(0,self.enemy_timer-1)
            self.cooldown=[max(0,t-1) for t in self.cooldown];self.long_timer-=1
        if frame%4==0 and count and not game.delay and not game.respawn and not game.over and not getattr(game,"lost",False):
            slot=(frame//4)&1
            if (slot==0 or (not self.super_active and (getattr(game,"competitive",False) or frame>=0x2000))) and self.ships[slot] is None and not self.cooldown[slot]:
                ready=not self.rock_timer or not self.enemy_timer or game.level>=count
                allowed=(count<8 or self.long_timer<0) and (not any(self.ships) or self.hits>=60 or self.long_timer<0)
                if ready and allowed:
                    choice=0 if game.wave==1 or getattr(game,"attract",False) else game.byte()&7
                    # ENEMY branch: 1/2 enter a dwarf/comet; 0 targets rocks.
                    if choice in (1,2):game.comets.enter(game,slot)
                    else:self.enter(game,slot,choice==0)
        if frame%4 in (2,3):self.fire(game,frame%4-2,frame,count)
        if self.super_active:
            # The original higher-numbered shot slots move before the saucers.
            for shots in self.shots:
                for sh in shots:sh.tick(frame)
                shots[:]=[sh for sh in shots if sh.life>0]
            self.move_super(game,frame)
        else:
            for i,s in enumerate(self.ships):
                if s and not s.move(frame,game.byte):self.ships[i]=None;self.reset_entry(i)
            for shots in self.shots:
                for sh in shots:sh.tick(frame)
                shots[:]=[sh for sh in shots if sh.life>0]
        if hasattr(game,"targets"):
            self.station_collisions(game)
            return
        # Player shots collide with saucers before rocks, as in COLIDE.
        for sh in reversed(g.shots[:]):
            for i,s in reversed(list(enumerate(self.ships))):
                if s and not s.explosion and contact(sh.x,sh.y,s.x,s.y,32):
                    self.destroy(game,i);g.shots.remove(sh);break
        for shots in self.shots:
            for sh in reversed(shots[:]):
                if not game.respawn and not game.over and contact(sh.x,sh.y,g.x,g.y,48):
                    game.enemy_hit(sh.vx,sh.vy);shots.remove(sh);continue
                for i in range(16,-1,-1):
                    r=game.rocks[i]
                    if r and not r.explosion and contact(sh.x,sh.y,r.x,r.y,{1:42,2:72,4:132}[r.size]):
                        game.split(i,player=False);shots.remove(sh);break
        if not game.respawn and not game.over:
            touching=False
            for i,s in enumerate(self.ships):
                if s and not s.explosion and contact(g.x,g.y,s.x,s.y,80):
                    touching=True
                    body=self.bounce_body(i)
                    game.enemy_hit(body.vx,body.vy,contact_id=17+i,body=body)
                    if game.respawn:
                        if self.super_active:self.destroy(game,i,monster=False)
                        break
            if not touching and game.last_contact>=17:game.last_contact=-1

    def station_collisions(self,game):
        # COLIDE: shots have zero added radius; ship radius is $30.
        for shots in game.shot_lists():
            for sh in reversed(shots[:]):
                for i,s in reversed(list(enumerate(self.ships))):
                    if s and not s.explosion and contact(sh.x,sh.y,s.x,s.y,0x20):
                        self.destroy(game,i,game.shot_owner(shots) if getattr(game,"competitive",False) else (0 if shots is game.station.ships[0].shots else 1));shots.remove(sh);break
        for slot,shots in enumerate(self.shots):
            for sh in reversed(shots[:]):
                for j,p in game.targets():
                    if contact(sh.x,sh.y,p.x,p.y,0x30):
                        game.damage_end(j,30+slot);shots.remove(sh);break
                else:
                    for i in range(16,-1,-1):
                        r=game.rocks[i]
                        if r and not r.explosion and contact(sh.x,sh.y,r.x,r.y,{1:42,2:72,4:132}[r.size]):
                            game.split(i,player=False);shots.remove(sh);break
        for j,p in game.targets():
            for i,s in reversed(list(enumerate(self.ships))):
                if s and not s.explosion and contact(p.x,p.y,s.x,s.y,0x50):
                    result=game.damage_end(j,17+i,self.bounce_body(i))
                    if result in ('partial','fatal'):
                        self.destroy(game,i,owner=j,monster=False);break
