"""Single fighter destruction, ASTRD2.MAC MOTION/SHPEXP/EXPSET.
The six authored strokes are in AS2ROM.MAC XPLPIECE.  Offsets are signed
8.8 values (Y,X in the source); the high byte is emitted to the AVG.
"""
from dataclasses import dataclass, field

# Source radix is hexadecimal. Converted to signed decimal, in X,Y order.
DIRECTIONS=((48,-64),(-32,80),(-96,0),(32,96),(112,16),(-64,-64))
STROKES=((-8,-12),(4,-8),(6,2),(-8,8),(-6,2),(4,-4))

@dataclass
class ShipExplosion:
    counter:int=0xa0
    offsets:list=field(default_factory=lambda:list(DIRECTIONS))
    started:bool=False

    def tick(self,frame):
        if not self.counter:return
        # MOTION overwrites the quotient with FRAME & 1, then LSR.
        # Thus ship explosions advance only on odd frames, unlike rocks.
        self.counter=(self.counter+(frame&1))&255
        if not self.counter:return
        # SHPEXP calls EXPSET for every draw below $A2, not just the first.
        if self.counter<0xa2:self.offsets=list(DIRECTIONS)
        for i in range(self.pieces):
            x,y=self.offsets[i];dx,dy=DIRECTIONS[i]
            self.offsets[i]=(x+dx,y+dy)
        self.started=True

    @property
    def pieces(self):
        if not self.counter:return 0
        # The original loop draws at least once, even when its limit is 0.
        return max(1,((self.counter^255)&0x70)>>4)

    def lines(self,player=0):
        if not self.started:return
        for (x,y),(dx,dy) in zip(self.offsets[:self.pieces],STROKES):
            x,y=x//256,y//256
            # Original explicit vector intensity 7 produces AVG intensity 14.
            yield x,y,x+dx,y+dy,4 if player==0 else 2,14
