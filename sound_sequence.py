"""Native AS2POK register sequencer. No CPU or ROM required at runtime.
Tables extracted from the assembled original AS2POK.MAC. One tick = 6144 clocks.
"""
CLOCK=1512000
TICK_CLOCKS=6144
EFFECTS=('saucer_fire','red_fire','green_fire','red_entry','green_entry','extra_life','explosion','thrust','red_fuse','green_fuse','high_score','red_shield','green_shield','pop')
POINTERS = (
    (0, 0, 1, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 0
    (7, 10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 1
    (0, 0, 0, 0, 0, 0, 21, 10, 0, 0, 0, 0, 0, 0, 0, 0), # 2
    (13, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 3
    (0, 0, 0, 0, 0, 0, 24, 16, 0, 0, 0, 0, 0, 0, 0, 0), # 4
    (0, 0, 0, 0, 33, 38, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 5
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 73, 80, 95, 98), # 6
    (0, 0, 0, 0, 0, 0, 0, 0, 101, 104, 0, 0, 0, 0, 0, 0), # 7
    (62, 69, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 8
    (0, 0, 0, 0, 0, 0, 62, 69, 0, 0, 0, 0, 0, 0, 0, 0), # 9
    (107, 112, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 10
    (27, 30, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 11
    (0, 0, 0, 0, 0, 0, 27, 30, 0, 0, 0, 0, 0, 0, 0, 0), # 12
    (0, 0, 129, 134, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), # 13
)
SOUND = bytes.fromhex(
    '00 00 00 00 00 00 01 08 02 10 00 00 87 20 fe 04 00 00 24 01 03 40 00 00'
    'a4 10 ff 04 00 00 0a ff 00 10 00 00 40 20 01 0a 4a 10 01 06 00 00 24 01'
    '03 40 00 00 09 ff 00 10 00 00 b0 02 00 0f 00 00 c0 01 02 0f 00 00 06 e0'
    '00 01 05 e0 00 01 00 00 af 10 00 01 a0 10 00 01 af 10 00 01 a0 10 00 01'
    'af 10 00 01 a0 10 00 01 af 10 00 01 a0 10 00 01 af 10 00 01 a0 10 00 01'
    'af 10 00 01 a0 10 00 01 00 02 00 0a ff 01 00 04 00 02 00 10 00 00 07 10'
    '01 20 00 00 00 00 a0 01 fe 08 a0 01 fe 04 98 10 04 10 00 00 82 02 01 04'
    '8c 08 ff 03 80 04 00 01 8c 20 ff 01 86 40 ff 01 82 40 ff 01 81 40 ff 01'
    '00 00 c0 10 04 10 00 00 86 50 fe 03 00 00 02 07 00 01 00 00 84 07 00 01'
    '00 00 00 01 04 ff ff 01 04 ff 00 00 af 01 00 40 a3 01 00 40 ad 01 00 40'
    'a7 01 00 40 a5 01 00 40 a3 01 00 40 a4 01 00 40 a1 01 00 40 00 00 20 01'
    '00 03 80 01 10 06 00 00 af 01 fe 02 a0 01 00 01 a3 02 ff 03 00 00 a9 df'
)

class Sequencer:
    def __init__(self):
        self.point=[0]*16; self.current=[0]*16; self.frames=[0]*16; self.count=[0]*16
        self.regs=[[0]*16 for _ in range(2)]; self.writes=[]; self.sfreq=0
        self.init_sound()
    def write(self,chip,reg,value):
        self.regs[chip][reg]=value; self.writes.append((chip,reg,value))
    def init_sound(self):
        for v in (0,7):
            for c in (0,1):self.write(c,15,v)
        for i in range(7,-1,-1):
            for c in (0,1):self.write(c,i,0)
            self.point[i]=self.current[i]=0
        for c in (0,1):self.write(c,8,0)
    def start(self,effect,active=True,high_score=False):
        if not (active or high_score):return
        for i in range(15,-1,-1):
            p=POINTERS[EFFECTS.index(effect)][i]
            if p:self.point[i]=p;self.frames[i]=self.count[i]=1
    def tick(self):
        for i in range(15,-1,-1):
            if not self.point[i]:continue
            self.frames[i]=(self.frames[i]-1)&255
            if self.frames[i]:continue
            self.count[i]=(self.count[i]-1)&255
            if not self.count[i]:
                while True:
                    self.point[i]=(self.point[i]+2)&255
                    offset=self.point[i]*2
                    self.current[i],self.frames[i],_,self.count[i]=SOUND[offset:offset+4]
                    if self.frames[i]:break
                    self.point[i]=self.current[i]
                    if not self.point[i]:break
            else:
                offset=self.point[i]*2
                self.frames[i]=SOUND[offset+1]
                old=self.current[i]; new=(old+SOUND[offset+2])&255
                self.current[i]=((old&240)|(new&15)) if i&1 else new
            self.write(i//8,i%8,self.current[i])
    def hum(self,comtimer,frame):
        if not comtimer:
            self.write(1,2,0); self.write(1,3,0);self.sfreq=0;self.write(1,8,0)
            a,x=255,0
        else:
            self.write(1,8,1)
            if not frame&7 and self.sfreq>=0x30:self.sfreq-=1
            a,x=self.sfreq,0xa3
            self.write(1,2,a);self.write(1,3,x)
        if not self.point[4]:self.write(0,4,(a+1)&255);self.write(0,5,x)
