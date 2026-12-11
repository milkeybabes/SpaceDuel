"""Native UPDATE/GETINT/SCORES; JSON replaces the cabinet EAROM.
All five rows persist (the original EAROM stored only the first of each table).
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import json
from hud import text_lines,screen_lines
from high_score_art import HEADERS,ENTRY_INSTRUCTIONS

LETTERS=' ABCDEFGHIJKLMNOPQRSTUVWXYZ'
FACTORY=('   ','ORR','SRC','DES','JMR') # ININITLS, first five rows
# ININITLS: 00 00 00, 19 1C 1C, 1D 1C 0D, 0E 0F 1D, 14 17 1C, 16 20 1C
# MOVIN copies only first 15 bytes (five rows).
@dataclass
class Record:
    score:int
    red:str='   '
    green:str='   '

class ScoreBook:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else None
        self.tables=[[Record(5000,n,n if mode==2 else '   ') for n in FACTORY] for mode in range(4)]
        self.error=None
        if self.path is not None and self.path.exists():
            try:
                data=json.loads(self.path.read_text(encoding='utf-8'))
                if data['version']!=1 or len(data['tables'])!=4:raise ValueError('invalid score file version or table count')
                tables=[]
                for table in data['tables']:
                    if len(table)!=5:raise ValueError('invalid table size')
                    rows=[Record(**r) for r in table]
                    for r in rows:
                        if type(r.score)!=int or not 0<=r.score<=9999990 or r.score%10 or any(len(n)!=3 or any(c not in LETTERS for c in n) for n in (r.red,r.green)):raise ValueError('invalid score record')
                    if any(a.score<b.score for a,b in zip(rows,rows[1:])):raise ValueError('unsorted scores')
                    tables.append(rows)
                self.tables=tables
            except (OSError,ValueError,KeyError,TypeError) as exc:
                self.error=str(exc);print('High scores not loaded:',exc)
    def save(self):
        if self.path is None:return
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            tmp=self.path.with_suffix(self.path.suffix+'.tmp')
            tmp.write_text(json.dumps({'version':1,'tables':[[asdict(r) for r in t] for t in self.tables]},indent=2)+'\n',encoding='utf-8')
            tmp.replace(self.path)
        except OSError as exc:self.error=str(exc);print('High scores not saved:',exc)
    def insert(self,mode,score,owner=0):
        score=(int(score)//10%1000000)*10
        t=self.tables[mode]
        index=next((i for i,r in enumerate(t) if score>r.score),None)
        if index is None:return None
        row=Record(score,'A  ' if owner==0 else '   ','A  ' if mode==2 else '   ')
        # Competitive player 2 shares the ordinary initials table.
        if mode==0:row.red='A  '
        t.insert(index,row);t.pop()
        return row
    def qualify(self,mode,scores):
        pending={}
        if mode==0:
            for owner in (1,0):
                row=self.insert(mode,scores[owner],owner)
                if row is not None:pending[owner]=row
            pending={p:r for p,r in pending.items() if any(r is v for v in self.tables[mode])}
        else:
            row=self.insert(mode,scores[0])
            if row is not None:
                pending[0]=row
                if mode==2:pending[1]=row
        return Entry(self,mode,pending)

class Entry:
    def __init__(self,book,mode,pending):
        self.book=book;self.mode=mode;self.pending=pending;self.highlight=list(pending.values());self.index={p:0 for p in pending};self.history={p:0 for p in pending}
        self.frame=0;self.high=0xed;self.done=not pending
    def field(self,p):return 'green' if self.mode==2 and p==1 else 'red'
    def tick(self,controls):
        if self.done:return
        # GETIN6 reads left player first, then right. LASTSW pattern 00111.
        for p in (1,0):
            if p not in self.pending:continue
            left,right,thrust,fire,shield=controls[p]
            row=self.pending[p];field=self.field(p);name=getattr(row,field);i=self.index[p]
            h=((self.history[p]<<1)|int(thrust or fire or shield))&31;self.history[p]=h
            if h==7:
                self.index[p]+=1
                if i==2:
                    del self.pending[p];self.high=0xf1
                else:
                    setattr(row,field,name[:i+1]+'A'+name[i+2:]);self.high=0xf4
            elif self.frame%8==0 and (left or right):
                char=LETTERS[(LETTERS.index(name[i])+(-1 if left else 1))%27]
                setattr(row,field,name[:i]+char+name[i+1:])
        self.frame+=1
        if self.frame%256==0 and not any(any(p) for p in controls):self.high=(self.high+1)&255
        if not self.pending or self.high==0:
            self.pending.clear();self.done=True;self.book.save()
    def lines(self):
        yield from ENTRY_INSTRUCTIONS
        for p in (1,0):
            if p not in self.pending:continue
            row=self.pending[p];name=getattr(row,self.field(p));x=160 if p==0 else -320
            for i,c in enumerate(name):
                if c==' ':yield x+i*48,-32,x+i*48+32,-32,6,10
                else:yield from text_lines(c,x+i*48,-32,6,13,2)

def table_lines(book,mode,highlight=(),frame=0):
    for m in (mode|1,mode&2):
        yield from HEADERS[m]
        for i,r in enumerate(book.tables[m]):
            if not r.score:break
            flash=any(r is h for h in highlight)
            color,z=(frame&7,14) if flash else (2,13)
            x=64 if m&1 else -480;y=i*32
            if m==2:
                yield from text_lines(r.green,x,y,color,z);x+=96
            yield from text_lines(f'{r.score:7d} '+r.red,x,y,color,z)

def game_result(game):
    if hasattr(game,'station'):return (3 if game.drone else 2),(game.score,)
    if hasattr(game,'fighters'):return 0,tuple(s.points for s in game.fighters)
    return 1,(game.score,)
