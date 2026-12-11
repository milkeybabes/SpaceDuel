"""LASTROCK/ONSLAUGHT/FRM0F/NEWAST and FRCFLD source-derived helpers."""
from engine import W,H
ENTER_COMETS=(2,3,4,5,6,7,8,8,8,8,8,8,8,8,8,8)
ENTER_DWARFS=(3,4,5,6,7,8,9,10,11,12,12,12,12,12,12,12)
def quota(wave,level):
    i=min(15,((wave+level)&255)//4)
    return ENTER_COMETS[i],ENTER_DWARFS[i]
def force_field(frame):
    """AS2ROM FRCFLD, ENTPARAMS and FRCALC; logical screen coordinates."""
    f=frame&255
    color=((f>>4) or 1)&7
    intensity=8|(f&7)
    pts=((1,767),(1024,767),(1024,0),(1,0),(1,767))
    for a,b in zip(pts,pts[1:]):yield *a,*b,color,intensity

def wall_axis(position,velocity,limit,enabled):
    """MOTION clamps the offending axis, otherwise wraps it."""
    if enabled and not 0<=position<limit:return (0 if position<0 else limit-1),-velocity,True
    return position%limit,velocity,False
