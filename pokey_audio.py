"""Space Duel's two POKEYs: audio-only, /28 and /114 clock modes.
Digital clock and distortion behaviour based on the public MAME POKEY
implementation (BSD-3-Clause, Brad Oliver, Eric Smith, Juergen Buchmueller).
https://github.com/mamedev/mame/blob/master/src/devices/sound/pokey.cpp
This is an independent event-based implementation, not a full POKEY emulator.
No ROM or audio samples required. The analogue output mix is not calibrated.
"""
from array import array
import math, sys, wave
from sound_sequence import CLOCK, TICK_CLOCKS, Sequencer
RATE = 48000

def polynomial(bits):
    mask = (1 << bits) - 1
    state = 0 if bits < 9 else mask
    out = bytearray()
    for _ in range(mask):
        if bits < 9:
            state = ((state << 1) | (1 ^ ((state >> 2 ^ state >> (bits-1)) & 1))) & mask
        elif bits == 9:
            state = (state >> 1) | (((state ^ (state >> 5)) & 1) << 8)
        else:
            state = ((state >> 1) & 0xff7f) | (((state >> 8 ^ state >> 13) & 1) << 7) | ((state & 1) << 16)
        out.append(state & 1)
    return bytes(out)

POLY = {b: polynomial(b) for b in (4, 5, 9, 17)}

class Chip:
    def __init__(self):
        self.reg = [0]*16
        self.remaining = [256]*4  # unsigned 8-bit counters initially zero
        self.output = [0]*4
        self.invert = [0]*4
        self.phase = 0

    def write(self, reg, value):
        if reg == 8 and value & 0x7e:
            raise ValueError('Unsupported AUDCTL mode: %02x' % value)
        if reg == 15 and value not in (0, 3, 7):
            raise ValueError('Unsupported SKCTL mode: %02x' % value)
        self.reg[reg] = value
        if reg == 15 and not value & 3:
            self.phase = 0

    def level(self):
        return sum((self.reg[2*i+1] & 15) for i in range(4)
                   if (self.reg[2*i+1] & 16) or (self.output[i] ^ self.invert[i]))

    def events(self, clocks):
        """Return relative-clock level changes, preserving divider phase and counter state.
        Timer reload happens only at overflow, not on writes to AUDF.
        Both prescalers advance even when not selected. Slow-mode borrow is one clock.
        """
        events = [(0, self.level())]
        if not self.reg[15] & 3:
            return events
        start = self.phase
        end = start + clocks
        div = 114 if self.reg[8] & 1 else 28
        first = (start // div + 1)*div
        pulses = end//div - start//div
        due = []
        for i in range(4):
            n = self.remaining[i]
            period = self.reg[2*i] + 1
            while n <= pulses:
                due.append((first + (n-1)*div, i))
                n += period
            self.remaining[i] = n - pulses
        # MAME processes timer 3/4 before 1/2 when due at the same instant.
        due.sort(key=lambda x:(x[0], (x[1]+2)%4))
        for t,i in due:
            control = self.reg[2*i+1]
            if control & 128 or POLY[5][t%31]:
                if control & 32:
                    self.output[i] ^= 1
                else:
                    bits = 4 if control & 64 else 9 if self.reg[8] & 128 else 17
                    self.output[i] = POLY[bits][t%len(POLY[bits])]
            if i >= 2:
                self.invert[i-2] = 1
            level = self.level()
            if level != events[-1][1]:
                events.append((t-start, level))
        self.phase = end
        return events

class Audio:
    """Native sequencer + dual chips. Each tick emits 195 or 196 mono PCM samples.
    Integer area integration at exactly 48 kHz (31.5 chip clocks/sample).
    No per-effect waveform reset or resampling drift.
    """
    def __init__(self, gain=0.8):
        self.seq = Sequencer()
        self.chips = [Chip(), Chip()]
        self.gain = gain
        self.area = 0
        self.left = 63  # sample length in half-clocks
        self.dc = self.prev = 0.0
        self.lp = 0.0
        self.alpha = math.exp(-2*math.pi*7000/RATE)
        self.dc_alpha = math.exp(-2*math.pi*20/RATE)
        self.flush()

    def flush(self):
        for c,r,v in self.seq.writes:
            self.chips[c].write(r,v)
        self.seq.writes.clear()

    def start(self,effect,active=True,high_score=False):
        self.seq.start(effect,active,high_score)

    def tick(self, hum=None):
        if hum is not None:
            self.seq.hum(*hum)
        self.seq.tick()
        self.flush()
        ev = [(t,c,v) for c,chip in enumerate(self.chips) for t,v in chip.events(TICK_CLOCKS)]
        ev.sort(key=lambda e:e[0])
        levels = [0,0]
        previous = 0
        pcm = array('h')
        def segment(units, level):
            while units:
                n = min(units,self.left)
                self.area += level*n
                self.left -= n
                units -= n
                if not self.left:
                    # Deliberately labelled listening mix; board analogue transfer not measured.
                    x = self.area / (63*120)
                    self.lp = self.alpha*self.lp+(1-self.alpha)*x
                    self.dc = self.lp-self.prev+self.dc_alpha*self.dc
                    self.prev = self.lp
                    pcm.append(max(-32768,min(32767,round(self.dc*self.gain*32767))))
                    self.area = 0
                    self.left = 63
        for t,c,v in ev:
            segment((t-previous)*2, sum(levels))
            levels[c] = v
            previous = t
        segment((TICK_CLOCKS-previous)*2,sum(levels))
        return pcm

def write_wav(path, pcm):
    data = array('h',pcm)
    if sys.byteorder != 'little': data.byteswap()
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE); f.writeframes(data.tobytes())
