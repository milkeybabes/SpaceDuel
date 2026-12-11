"""Linked-station combat integration. Native DSTRCT/PDSTXSHIP/DORIGID.
See fidelity checklist for remaining full-frame ordering and onslaught work.
"""
from battle import Game, hit, RADII
from saucers import contact
from station import Station, signed
from mines import mine_atan
from engine import W,H
from ship_entry import near_axis,clear_area,enemies

class StationGame(Game):
    def __init__(self, drone=True, **kwargs):
        self.drone=drone
        self.player_scores=[0,0]
        self.station=Station(drone)
        super().__init__(**kwargs)
        self.station.frame=self.flight.frame
        self.contacts=[set(),set()]
        self.previous_contacts=[set(),set()]
        self.lost=False
        self.wait=0

    def spawn(self):
        # NEWPAIR: centered, zero high velocity/angle bytes, rounding $80.
        old=self.station
        self.station=Station(self.drone)
        self.station.frame=self.flight.frame
        for new,prev in zip(self.station.ships,old.ships):
            new.angle=prev.angle;new.shots=prev.shots;new.last_fire=prev.last_fire
            new.entry=0x50
        self.sound("red_entry");self.sound("green_entry")
        self.respawn=0;self.entering=0
        if self.flight.frame:self.saucers.reset_spawn()

    def active(self,i):
        s=self.station.ships[i]
        return not self.over and not s.absent and s.explosion is None

    def targets(self):
        return [(i,self.station.ships[i]) for i in (1,0) if self.active(i)]

    def target(self,i):
        return self.station.ships[i] if self.active(i) else next((s for _,s in self.targets()),None)

    def shot_lists(self):
        return [self.station.ships[i].shots for i in (1,0)]

    def shot_owner(self,shots):
        return 0 if shots is self.station.ships[0].shots else 1

    def award(self,n,owner=0):
        before=self.score
        super().award(n,owner)
        self.player_scores[owner]+=self.score-before

    def damage_end(self,i,contact_id=-2,body=None,force=False):
        st=self.station;s=st.ships[i]
        if not self.active(i):return 'inactive'
        if self.invincible and not force:result='shield'
        else:result=st.damage(i,force)
        if result in ('partial','fatal'):self.sound('explosion')
        if result=='shield':
            self.contacts[i].add(contact_id)
            if contact_id not in self.previous_contacts[i]:
                # REVANGULAR precedes BOUNCE. BOUNCE skips velocity exchange
                # for shots, but not physical objects. Pair high bytes swap.
                st.angular=signed(-st.angular,16)
                if body is not None:
                    vx,vy=st.vx//256,st.vy//256
                    st.vx=(signed(body.vx)<<8)|(st.vx&255)
                    st.vy=(signed(body.vy)<<8)|(st.vy&255)
                    body.vx=vx if vx>=4 or vx<=-4 else (-3 if st.x>=body.x else 3)
                    body.vy=vy if vy>=4 or vy<=-4 else (-3 if st.y>=body.y else 3)
                    if hasattr(body,'angle') and hasattr(body,'speed'):
                        body.angle=(mine_atan(body.vx,body.vy)<<8)|(body.angle&255)
        if result=='fatal' and not self.lost:
            self.lost=True
            self.stop_onslaught()
            # SCRFUL parks rocks at screen edges until the next pair enters.
            # MINVEL enforces the current minimum on enemy velocity bytes.
            for obj in [*self.rocks,*self.mines.slots,*self.saucers.ships,*self.comets.slots]:
                if obj is not None:
                    obj.vx=max(self.min_speed,obj.vx) if obj.vx>=0 else min(-self.min_speed,obj.vx)
                    obj.vy=max(self.min_speed,obj.vy) if obj.vy>=0 else min(-self.min_speed,obj.vy)
        return result

    near_axis=staticmethod(near_axis)

    def safe_entry(self):
        return clear_area(W//2,H//2,enemies(self))

    def tick_station(self,p0,p1):
        st=self.station;frame=self.flight.frame
        if self.over:return
        self.contacts=[set(),set()]
        for end in st.ships:
            if end.entry==0xfe:self.saucers.long_timer=min(1023,self.saucers.long_timer+64)
        st.tick(p0,p1,cage=bool(self.comtimer),emit=self.sound)
        self.flight.frame+=1;self.flight.anim.tick()
        # Rocks on the boundary are held, not destroyed, during a station loss.
        for i,r in enumerate(self.rocks):
            if r is None:continue
            if self.lost and not r.explosion and not (0<=r.x+r.vx<W and 0<=r.y+r.vy<H):continue
            if not r.tick():self.rocks[i]=None
        self.saucers.tick(self)
        self.mines.tick(self,frame)
        self.comets.tick(self,frame)
        for shots in self.shot_lists():
            for shot in reversed(shots[:]):
                for i in range(16,-1,-1):
                    r=self.rocks[i]
                    if r and not r.explosion and hit(shot.x,shot.y,r):
                        self.split(i,owner=self.shot_owner(shots));shots.remove(shot);break
        for j,s in self.targets():
            for i in range(16,-1,-1):
                r=self.rocks[i]
                if r and not r.explosion and contact(s.x,s.y,r.x,r.y,RADII[r.size]+0x30):
                    result=self.damage_end(j,i,r)
                    if result in ('partial','fatal'):
                        self.split(i,owner=j);break
        self.previous_contacts=self.contacts
        if self.lost and all(s.absent for s in st.ships):
            self.stop_onslaught()
            # Both SDELAY counters count down together in DORIG2.
            if any(s.delay for s in st.ships):
                for s in st.ships:s.delay=max(0,s.delay-1)
            elif self.lives<=1:
                self.lives=0;self.over=True
            elif self.safe_entry() and not any(self.comets.slots):
                self.lives-=1;self.spawn();self.lost=False
                self.comtimer=0;self.comoff=False
                self.contacts=[set(),set()];self.previous_contacts=[set(),set()]
        self.update_onslaught(frame)
