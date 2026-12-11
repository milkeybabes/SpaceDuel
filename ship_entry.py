"""Native ASTRD2 SHPPLACE, NEARBY/NEAR10 and ENTER primitives.
Positions are native 1/8 logical units; velocity arguments to near_axis
are signed high bytes as in Atari's object table.
"""

def candidate(byte, player, x=0, y=0):
    # SHPPLACE writes only position high bytes.
    return (min(26,max(5,(byte()&15)|(16 if player==0 else 0)))*256+(x&255),
            min(18,max(5,byte()&31))*256+(y&255))

def near_axis(delta, velocity):
    delta=((delta+128)&255)-128
    return -3<=delta<=3 or (3<delta<=7 and velocity<0) or (-7<=delta<-3 and velocity>=0)

def clear_area(x,y,objects):
    # NEARBY skips only empty OBJ slots, not exploding objects.
    return not any(near_axis(o.x//256-x//256,vx) and near_axis(o.y//256-y//256,vy)
                   for o,vx,vy in objects if o is not None)

def enemies(game):
    return [(o,o.vx,o.vy) for o in [*game.rocks,*game.comets.slots,*game.mines.slots,*game.saucers.ships] if o is not None]

def directed_clear(game,player):
    # EENMWAIT: native saucers have slot-based targeting, and comets an
    # explicit owner. Exact ETARGET retargeting remains a parity item.
    return not (any(s is not None and not s.rock_target and (i==player or not hasattr(game,'fighters'))
                    for i,s in enumerate(game.saucers.ships)) or
                any(c is not None and (c.target==player or not hasattr(game,'fighters'))
                    for c in game.comets.slots))

def advance_entry(counter, saucers=None):
    if not counter:return 0
    counter=(counter+2)&255
    if not counter and saucers is not None:
        # MAIN LOOP calls LONGTIMER with $40 on ENTER overflow.
        saucers.long_timer=min(1023,saucers.long_timer+64)
    return counter
