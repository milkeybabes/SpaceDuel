"""Linked station damage/display primitives from ASTRD2 / AS2ROM.
No emulator dependency. The caller owns collision ordering and respawn safety.
"""
from engine import ship_lines, W, H
from saucer_art import spark_lines

# AS2ROM SHIELD: VCTRSC integer truncation, confirmed against vector ROM.
SHIELD_POINTS=((-18,8),(-9,17),(7,17),(16,8),(16,-8),(7,-17),(-9,-17),(-18,-8),(-18,8))

def shield_lines(energy):
    z=(energy>>12)&15
    if z:
        for (x,y),(nx,ny) in zip(SHIELD_POINTS,SHIELD_POINTS[1:]):
            yield x,y,nx,ny,7,z

def drain_shield(energy, linked=False, impact=False):
    # DOSHIELD/DROPSHI / PDSTXSHIP. Upper-byte cutoff, retain low byte.
    if impact:
        high=((energy>>8)-(0x0c if linked else 0x18))&255
        return ((high if high>=0x18 else 0)<<8)|(energy&255)
    energy=(energy-(0x18 if linked else 0x30))&65535
    return energy if energy>>8>=0x18 else energy&255

def damaged_ship_lines(angle, player, thrust=False, damaged=False, entry=0, frame=0):
    # CLRTHR blanks the rear section after vector 15/14 (zero-based
    # last visible index 14/13). SHPPIC changes the status color on entry.
    # The white thrust status is restored later, even on a damaged ship.
    from engine import SHIPS
    angle &=255; sy=-1 if angle>=128 else 1
    a=256-angle if angle>=128 else angle; sx=-1 if a>=64 else 1
    if a>=64:a=128-a
    path=SHIPS[f'SHP{"AB"[player]}{a//4}']; whole=23 if player==0 else 21
    color,z=(7,((entry^0xf0)&0xf0)>>4) if entry and not frame&4 else (4 if player==0 else 2,13)
    x=y=0
    for i,(dx,dy,draw,_) in enumerate(path if thrust else path[:whole]):
        nx,ny=x+dx*sx,y+dy*sy
        if draw and (not damaged or i<(15 if player==0 else 14) or i>=whole):
            c,b=(7,15) if i>=whole else (color,z)
            if b:yield x,y,nx,ny,c,b
        x,y=nx,ny

def rod_vector(cx,cy,x,y,fuse=0x80):
    """DRAWROD native vector delta in the original scale-2 coordinates."""
    dx=(cx-x+W//2)%W-W//2;dy=(cy-y+H//2)%H-H//2
    if fuse>=0x80:return dx//2,dy//2
    return tuple(2*((v//4)*(fuse*2)//256) for v in (dx,dy))
