"""Native game selector: A2NAME NAMSEL/CREDDIS, ASTRD2 NXTSTEP/TTPLAYR. English upright; free play or one credit per player. Attract integration lives in play.py and attract.py."""
from dataclasses import dataclass
from hud import text_lines, screen_lines
from menu_art import BOXES, PICTURES, FLASH_BOXES

NXTGAM = (1,3,0,2)
TTPLAYR = (2,1,2,1)

@dataclass
class Selector:
    free_play: bool = True
    credits: int = 0
    last: int = 1
    selected: int = 1
    locked: bool = True
    frame: int = 0

    def __post_init__(self):
        self.open()

    def open(self):
        if self.free_play: self.credits = 2
        self.locked = True
        self.selected = self.last
        self._affordable()

    def _affordable(self):
        if self.credits:
            while TTPLAYR[self.selected] > self.credits:
                self.selected = NXTGAM[self.selected]

    def coin(self):
        if not self.free_play:
            self.credits = min(18,self.credits+1)
            self._affordable()

    def select(self):
        if not self.credits: return
        self.selected = self.last if self.locked else NXTGAM[self.selected]
        self._affordable()
        self.locked = False

    def start(self):
        if self.locked or self.credits < TTPLAYR[self.selected]: return None
        self.credits -= TTPLAYR[self.selected]
        self.last = self.selected
        self.locked = True
        return self.selected

    def tick(self): self.frame = (self.frame+1)&255


def menu_lines(credits, selected, frame, locked, flash=None):
    # NAMSEL always writes the blue grid, then four pictures (3 down to 0),
    # the repeated selected border and the two messages for each quadrant.
    # FLASHCOL = $E0 | (FRAME & $0F); low 3 bits are RGB.
    color = frame&7 if flash is None else flash&7
    yield from BOXES
    for mode in (3,2,1,0):
        yield from PICTURES[mode]
        if credits and not locked and (frame&0x1c)<16 and color:
            for a,b,c,d in FLASH_BOXES[selected,(frame&0x1c)>>2]:
                yield a,b,c,d,color,14
        x = 128 if mode&1 else -408
        y = 248 if mode&2 else -32
        if not credits or (credits<2 and not mode&1 and (locked or mode!=selected)):
            message, col,z = 'ANOTHER COIN', 6 if frame&4 else 4,14
        elif not locked and mode==selected:
            message,col,z = ' PRESS START',7,12
        else:
            message,col,z = ' SELECT GAME',5 if frame&8 else 3,14
        yield from text_lines(message,x,y,col,z)
        yield from text_lines('1 PLAYER' if mode&1 else '2 PLAYERS',x+32,y-128,2,13)
    yield from text_lines('CREDITS ', -112,-256,3,14)
    if credits:yield from text_lines(f'{credits:2d}',80,-256,3,14)


def selector_lines(state):
    if state.credits:
        yield from screen_lines(menu_lines(state.credits,state.selected,state.frame,state.locked))
    elif not state.frame&32:
        # ASTRD2 coin-mode message (not a complete attract screen).
        yield from screen_lines(text_lines('1 COIN 1 PLAYER',-180,-292,6,12))
