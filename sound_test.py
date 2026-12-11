"""Offline audition and optional live pygame sound-test panel."""
import argparse, math, sys
from array import array
from pathlib import Path
from pokey_audio import Audio, RATE, CLOCK, TICK_CLOCKS, write_wav
from sound_sequence import EFFECTS
HZ = CLOCK / TICK_CLOCKS
SCENARIOS = EFFECTS + ('held_thrust','overlap','hum','hum_extra_life')
# The entry program continues silently after the audible envelope. These are
# listening windows, not modifications to the sequencer or gameplay timing.
SECONDS = {'red_entry':2.5,'green_entry':2.5,'extra_life':2.1,'red_fuse':2.6,'green_fuse':2.6,'high_score':2.6,
           'held_thrust':3,'overlap':4,'hum':25.4,'hum_extra_life':25.4}

def render(name, seconds=None):
    a = Audio(gain=2.0)
    pcm = array('h')
    count = math.ceil((seconds if seconds is not None else SECONDS.get(name,1.5))*HZ)
    if name in EFFECTS: a.start(name)
    if name.startswith('hum'): a.seq.sfreq=255
    for tick in range(count):
        if name == 'held_thrust' and tick < HZ*2 and tick%4 == 0: a.start('thrust')
        if name == 'overlap':
            if tick in (0,64,128): a.start('red_fire')
            if tick in (32,96,160): a.start('green_fire')
            if tick==85: a.start('explosion')
            if tick==170: a.start('extra_life')
        if name == 'hum_extra_life' and tick in (500,2500): a.start('extra_life')
        # HUM runs once per game frame, MODSND four times. Use the original
        # $60 timer and decrement every 16 frames, then release AUDCTL.
        hum = None
        if name.startswith('hum') and tick%4 == 0:
            frame = tick//4
            hum = (max(0,96-frame//16), frame&255)
        pcm.extend(a.tick(hum))
    return pcm

def playback_buffer(pcm, channels):
    """Convert native mono signed 16-bit samples to the mixer channel layout."""
    if channels == 1:
        return pcm.tobytes()
    if channels == 2:
        stereo = array('h', [0]) * (2 * len(pcm))
        stereo[0::2] = pcm
        stereo[1::2] = pcm
        return stereo.tobytes()
    raise ValueError(f'Unsupported output channel count: {channels}')

def gui():
    try: import pygame
    except ImportError: raise SystemExit('Install pygame-ce: python -m pip install pygame-ce')
    pygame.mixer.pre_init(RATE,-16,1,512)
    pygame.init()
    screen=pygame.display.set_mode((760,650)); pygame.display.set_caption('Space Duel — Native POKEY sound test')
    fmt = pygame.mixer.get_init()
    if fmt is None or fmt[:2] != (RATE, -16) or fmt[2] not in (1, 2):
        raise SystemExit(f'Audio device opened in unexpected format: {fmt}')
    channels = fmt[2]
    print(f'Audio output: {RATE} Hz, signed 16-bit, {channels} channel(s)')
    font=pygame.font.Font(None,26); title=pygame.font.Font(None,35)
    clock=pygame.time.Clock(); cursor=0; cache={}; sound=None; running=True
    while running:
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: running=False
            elif ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_ESCAPE: running=False
                elif ev.key==pygame.K_UP: cursor=(cursor-1)%len(SCENARIOS)
                elif ev.key==pygame.K_DOWN: cursor=(cursor+1)%len(SCENARIOS)
                elif ev.key==pygame.K_SPACE:
                    if sound: sound.stop()
                elif ev.key in (pygame.K_RETURN,pygame.K_KP_ENTER):
                    if sound: sound.stop()
                    name=SCENARIOS[cursor]
                    if name not in cache:
                        screen.fill((12,15,20));screen.blit(title.render('Generating '+name+'...',True,(230,230,230)),(22,25));pygame.display.flip()
                        cache[name]=pygame.mixer.Sound(buffer=playback_buffer(render(name), channels))
                    sound=cache[name]; sound.play()
        screen.fill((12,15,20));screen.blit(title.render('SPACE DUEL  /  POKEY AUDIO',True,(230,230,230)),(22,16))
        screen.blit(font.render('Up/Down: select   Enter: play   Space: stop   Esc: exit',True,(155,170,190)),(22,54))
        for i,name in enumerate(SCENARIOS):
            y=96+i*29
            if i==cursor: pygame.draw.rect(screen,(39,58,77),(15,y-3,730,28))
            screen.blit(font.render(f'{i+1:02d}   {name.replace("_"," ")}',True,(238,238,238) if i==cursor else (180,190,200)),(26,y))
        pygame.display.flip();clock.tick(30)
    pygame.quit()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--effect',choices=SCENARIOS);p.add_argument('--wav',type=Path);p.add_argument('--seconds',type=float)
    p.add_argument('--all',type=Path,metavar='DIRECTORY');p.add_argument('--list',action='store_true')
    args=p.parse_args()
    if args.seconds is not None and not 0<args.seconds<=120:p.error('--seconds must be between 0 and 120')
    if args.list:print('\n'.join(SCENARIOS));return
    if args.all:
        args.all.mkdir(parents=True,exist_ok=True)
        for name in SCENARIOS:
            print(name,flush=True);write_wav(args.all/(name+'.wav'),render(name,args.seconds))
    elif args.effect:
        path=args.wav or Path(args.effect+'.wav');write_wav(path,render(args.effect,args.seconds));print(path)
    else:gui()
if __name__=='__main__':main()
