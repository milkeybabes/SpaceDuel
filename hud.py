"""Upright English arcade HUD: INSET, DIGLIV, ENTPARAMS, CHKST.
Vector coordinates use the same logical units and beam scale as engine.pos.
"""
from engine import BEAM
from hud_art import GLYPHS,LIFE_ICONS

def text_lines(text,x,y,color=7,intensity=14,scale=1):
    """Baseline origin, y downward, 24-unit character advance (VGAN)."""
    for ch in text:
        for a,b,c,d in GLYPHS[ch]:
            yield x+a*scale,y+b*scale,x+c*scale,y+d*scale,color,intensity
        x+=24*scale

def score_text(score):
    # DIGITS retains final real BCD digit; VGHEX appends phantom zero.
    return f'{(score//10)%1000000:6d}0'

def score_lines(score,slot,reserves=0):
    x,y,color=((208,-340,4),(-512,-340,2),(-200,-328,6))[slot]
    yield from text_lines(score_text(score),x,y,color,14)
    x+=200 # 7 digits * 24 + LIVEPAR 64 at half relative scale
    advance=(23.5,22,21.5)[slot]
    for _ in range(max(0,min(10,reserves))):
        for a,b,c,d,col,z in LIFE_ICONS[slot]:yield x+a,y+b,x+c,y+d,col,z
        x+=advance

def hud_lines(mode,scores,reserves):
    # Game 0 competitive, 1 single fighter, 2 paired two players, 3 solo pair.
    if mode!=3:yield from score_lines(scores[0],0,reserves[0] if mode<2 else 0)
    if mode in (0,2):yield from score_lines(scores[1],1,reserves[1] if mode==0 else 0)
    if mode>=2:
        yield from text_lines('COMBINED SCORE',-192,-364,6,14,.5)
        yield from score_lines(scores[2],2,reserves[0])

def message_lines(over,delay,frame,level):
    if over:yield from text_lines('GAME OVER',-112,-16,6,13)
    elif delay and frame&4:
        yield from text_lines('BONUS LEVEL '+f'{level:2d}'+'0',-128,-64,7,10)

def screen_lines(lines):
    for a,b,c,d,col,z in lines:
        yield (512+a)*BEAM,(384+b)*BEAM,(512+c)*BEAM,(384+d)*BEAM,col,z

def game_hud(game):
    if hasattr(game,'station'):
        mode=3 if game.drone else 2
        scores=(*game.player_scores,game.score)
        # Native lives includes current station; original HITS is spare stock.
        reserves=(max(0,game.lives-1),0)
    elif hasattr(game,'fighters'):
        mode=0;scores=tuple(s.points for s in game.fighters)+(0,)
        reserves=tuple(s.reserve for s in game.fighters)
    else:
        mode=1;scores=(game.score,0,0)
        # Native decrements at destruction, original at entry. During respawn
        # the remaining native count already represents the reserve stock.
        reserves=(max(0,game.lives-int(not game.respawn and not game.over)),0)
    yield from screen_lines(hud_lines(mode,scores,reserves))
    yield from screen_lines(message_lines(game.over,game.delay,game.flight.frame,game.level))
