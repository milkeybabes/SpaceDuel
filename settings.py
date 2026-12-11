"""Home-use settings panel; option values from A2NAME.MAC GTOPTN/BONLVL.
The original uses physical DIP switches, not an editable on-screen menu.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import json, os, tempfile
from hud import text_lines, screen_lines

OPTIONS=(('lives','SHIPS',(3,4,5,6)),
         ('difficulty','DIFFICULTY',('easy','normal','medium','hard')),
         ('bonus','BONUS LIFE',(0,8000,10000,15000)))

@dataclass
class Settings:
    lives:int=3
    difficulty:str='normal'
    bonus:int=10000
    @classmethod
    def load(cls,path):
        result=cls()
        try:
            values=json.loads(Path(path).read_text(encoding='utf-8'))
        except (OSError,ValueError):return result
        if not isinstance(values,dict):return result
        for key,_,choices in OPTIONS:
            value=values.get(key)
            if type(value) is type(getattr(result,key)) and value in choices:setattr(result,key,value)
        return result
    def change(self,row,delta):
        key,_,choices=OPTIONS[row]
        setattr(self,key,choices[(choices.index(getattr(self,key))+delta)%len(choices)])
    def save(self,path):
        path=Path(path)
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,prefix=path.name+'.',delete=False) as f:
                tmp=Path(f.name);json.dump(asdict(self),f,indent=2);f.write('\n')
            os.replace(tmp,path)
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
    def game_options(self):
        return dict(initial_lives=self.lives,difficulty=self.difficulty,bonus=self.bonus)

def settings_lines(settings,row,error=False):
    yield from screen_lines(text_lines('GAME OPTIONS',-132,-272,6,14))
    for i,(key,title,_) in enumerate(OPTIONS):
        value=getattr(settings,key);value='NONE' if key=='bonus' and not value else str(value).upper()
        col=7 if i==row else 2
        yield from screen_lines(text_lines(title,-360,-144+i*80,col,14))
        yield from screen_lines(text_lines(value,100,-144+i*80,col,14))
        if i==row:yield from screen_lines(text_lines('SELECT',-480,-144+i*80,6,12,.5))
    yield from screen_lines(text_lines('UP DOWN SELECT   LEFT RIGHT CHANGE',-396,136,3,14,.8))
    yield from screen_lines(text_lines('ENTER SAVE AND RESTART',-252,200,7,14))
    yield from screen_lines(text_lines('ESC OR F2 CANCEL',-192,248,7,12))
    if error:yield from screen_lines(text_lines('CANNOT SAVE SETTINGS',-228,304,4,14))
