import random, unittest
from pokey_audio import Audio, Chip, POLY, RATE
from sound_sequence import EFFECTS, CLOCK, TICK_CLOCKS
from sound_test import render

class Tests(unittest.TestCase):
    def test_clock_pulses(self):
        for div in (28,114):
            c=Chip();c.write(15,7);c.write(8,int(div==114));c.write(0,9);c.write(1,0xa5)
            c.remaining=[10,256,256,256]
            self.assertEqual(c.events(div*30),[(0,0),(div*10,5),(div*20,0),(div*30,5)])
    def test_reload_after_overflow(self):
        c=Chip();c.write(15,7);c.remaining=[10,256,256,256];c.write(1,0xa5)
        c.events(28*4);c.write(0,1)
        self.assertEqual(c.events(28*10),[(0,0),(28*6,5),(28*8,0),(28*10,5)])
    def test_switch_prescaler_preserves_counter(self):
        c=Chip();c.write(15,7);c.remaining=[10,256,256,256];c.write(1,0xa5);c.write(0,9)
        c.events(112);c.write(8,1)
        self.assertEqual(c.events(600),[(0,0),(684-112,5)])
    def test_against_scalar_timer(self):
        r=random.Random(2026); c=Chip();c.write(15,7)
        reg=c.reg.copy();remaining=c.remaining.copy();out=[0]*4;inv=[0]*4;phase=0
        def level():return sum(reg[i*2+1]&15 for i in range(4) if reg[i*2+1]&16 or out[i]^inv[i])
        for _ in range(250):
            addr=r.randrange(9); val=r.choice((0,1,128,129)) if addr==8 else r.randrange(256)
            c.write(addr,val);reg[addr]=val
            n=r.randrange(1,1600); expect=[(0,level())]
            for t in range(1,n+1):
                phase+=1
                if phase%(114 if reg[8]&1 else 28):continue
                for i in (2,3,0,1):
                    remaining[i]-=1
                    if remaining[i]:continue
                    remaining[i]=reg[i*2]+1
                    ctl=reg[i*2+1]
                    if ctl&128 or POLY[5][phase%31]:
                        if ctl&32:out[i]^=1
                        else:
                            b=4 if ctl&64 else 9 if reg[8]&128 else 17
                            out[i]=POLY[b][phase%len(POLY[b])]
                    if i>=2:inv[i-2]=1
                    v=level()
                    if v!=expect[-1][1]:expect.append((t,v))
            self.assertEqual(c.events(n),expect)
            self.assertEqual(c.remaining,remaining)
            self.assertEqual(c.output,out)
    def test_exact_sample_count_and_silence(self):
        a=Audio();samples=[]
        for _ in range(250):samples.extend(a.tick())
        self.assertEqual(len(samples),250*TICK_CLOCKS*RATE//CLOCK)
        self.assertFalse(any(samples))
    def test_every_effect_audible(self):
        for name in EFFECTS:
            with self.subTest(name=name):
                pcm=render(name)
                self.assertGreater(max(pcm)-min(pcm),100)
                self.assertLess(max(abs(x) for x in pcm),32767)
    def test_hum_and_extra_life(self):
        a=Audio();a.seq.sfreq=255;a.tick((96,0));self.assertEqual(a.chips[1].reg[8],1)
        a.start('extra_life');a.tick((96,1));self.assertTrue(a.seq.point[4])
        a.tick((0,2));self.assertEqual(a.chips[1].reg[8],0)
    def test_render_deterministic(self):self.assertEqual(render('overlap'),render('overlap'))
if __name__=='__main__':unittest.main()
