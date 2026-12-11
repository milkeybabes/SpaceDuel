"""Original ordinary saucer outlines and shared animated spark vectors.
ASTRD2.MAC PICTUR/70$-74$, SPARK2; AS2ROM.MAC SAUCER; A2SAUC.DAT.
"""
from dataclasses import dataclass, field
import random
from engine import BEAM, sin8, cos8

SAUCER_SCALE = .5 * BEAM
OCTAGON = ((15,5),(5,15),(-5,15),(-15,5),(-15,-5),(-5,-15),(5,-15),(15,-5),(15,5))

def spark_lines(angles, frame, color, intensity=13):
    # SPARK2: two-frame ticks, four rays, phased by 0,8,16,24.
    # MULTIPLY returns the signed high byte; VGVTR multiplies it by four.
    for i in range(3,-1,-1):
        age=(frame//2+i*8)&15
        x=4*(cos8(angles[i])*age//256)
        y=4*(sin8(angles[i])*age//256)
        yield 0,0,x,y,color,intensity
        yield x,y,0,0,color,intensity

@dataclass
class SparkAnimation:
    # Independent visual RNG: never perturb the existing gameplay random stream.
    rng:random.Random=field(default_factory=lambda: random.Random(0x5A7C))
    angles:list=field(default_factory=lambda:[0]*4)
    frame:int=0
    def tick(self,frame):
        if not frame&1:return
        self.frame=frame
        for i in range(3,-1,-1):
            if not ((frame//2+i*8)&15): self.angles[i]=self.rng.randrange(256)
    def lines(self,color):return spark_lines(self.angles,self.frame,color)

def saucer_lines(animation, simple, slot, sparks=None):
    if not simple:
        yield from animation.lines(8)
        return
    color = 4 if slot == 0 else 2
    for (x,y),(nx,ny) in zip(OCTAGON,OCTAGON[1:]):
        yield x,y,nx,ny,color,13
    if sparks is not None:yield from sparks.lines(color)

# PICTUR branches 40$/85$/86$: enemy shots use the shared spark
# buffer with fixed white STAT $64C7 and SCAL 3,0. Player shots
# call SHOT in AS2ROM, which sets SCAL 1,0 and draws four vectors.
ENEMY_SHOT_SCALE = .25 * BEAM
PLAYER_SHOT_SCALE = BEAM

def enemy_shot_lines(sparks):
    return spark_lines(sparks.angles,sparks.frame,7,12)

def player_shot_lines(life, player=0):
    color=4 if player==0 else 2
    z=((((life*8)&0xf0)+0x60)&255)>>4
    for x,y,nx,ny in ((0,0,2,0),(2,0,0,0),(0,0,2,0),(2,0,2,-2)):
        yield x,y,nx,ny,color,z
