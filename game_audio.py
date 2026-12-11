"""Live Space Duel audio: original sequencer, four IRQs per game update.
The presentation adapter does not consume the gameplay RNG.
"""
from array import array
from collections import deque
import random
from pokey_audio import Audio, RATE
from sound_test import playback_buffer

class GameAudio:
    def __init__(self, gain=2.0):
        self.core=Audio(gain); self.humming=False
        self.random=random.Random(0x504f4b45)
    def stop_fuse(self):
        seq=self.core.seq
        for i in (0,1,6,7):seq.point[i]=0
        for i in (1,7):seq.write(0,i,0)
    def frame(self, game, frame):
        events=game.sound_events[:];game.sound_events.clear()
        for e in events:
            if e=='stop_fuse':self.stop_fuse()
            else:self.core.start(e)
        st=getattr(game,'station',None)
        if st is not None and 0<st.fuse<128 and self.random.randrange(8)==0:
            # FUSECK: POKEY random low 3 bits, and ship 0 explosion flag.
            if any(not s.absent and s.explosion is None for s in st.ships):
                self.core.start('red_fuse' if st.ships[0].explosion is not None else 'green_fuse')
        timer=game.comtimer if not game.over else 0
        if timer and not self.humming:self.core.seq.sfreq=255
        self.humming=bool(timer)
        pcm=array('h')
        for i in range(4):pcm.extend(self.core.tick((timer,frame&255) if i==0 else None))
        return pcm

class Playback:
    """One mixer channel, queued PCM blocks; no looping samples or music player."""
    def __init__(self,pg):
        self.pg=pg;self.channel=None;self.pending=deque();self.buffer=array('h');self.game=None;self.core=None
        fmt=pg.mixer.get_init()
        if fmt is None or fmt[:2]!=(RATE,-16) or fmt[2] not in (1,2):
            print('Audio unavailable: mixer format',fmt);return
        self.channels=fmt[2];self.channel=pg.mixer.Channel(0)
        print(f'Native POKEY audio: {RATE} Hz, signed 16-bit, {self.channels} channel(s)')
    def stop(self, reset=False):
        if self.channel is not None:self.channel.stop()
        self.pending.clear();self.buffer=array('h')
        if reset:self.game=None;self.core=None
    def frame(self,game,frame):
        if self.channel is None:game.sound_events.clear();return
        if game is not self.game:
            self.stop(reset=True);self.game=game;self.core=GameAudio()
        self.buffer.extend(self.core.frame(game,frame))
        # Two game frames per block (~32 ms), one block queued on the mixer.
        if len(self.buffer)>=1500:
            self.pending.append(self.pg.mixer.Sound(buffer=playback_buffer(self.buffer,self.channels)))
            self.buffer=array('h')
            # Prevent an indefinitely growing latency during a stalled device.
            while len(self.pending)>6:self.pending.popleft()
        self.pump()
    def pump(self):
        c=self.channel
        if c is None or not self.pending:return
        if not c.get_busy():c.play(self.pending.popleft())
        if self.pending and c.get_queue() is None:c.queue(self.pending.popleft())
