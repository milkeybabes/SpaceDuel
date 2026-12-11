import unittest
from hud import hud_lines, score_lines, score_text, message_lines, text_lines, game_hud
from hud_art import GLYPHS,LIFE_ICONS
from station_battle import StationGame
from battle import Game,Rock
from fighter_battle import FighterGame
from engine import Shot
from saucers import Saucer
from mines import Mine
from comets import Comet

class HudTests(unittest.TestCase):
    def test_original_font(self):
        self.assertEqual(set(GLYPHS),set(' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
        self.assertEqual(GLYPHS['0'],GLYPHS['O'])
        self.assertEqual(GLYPHS['5'],GLYPHS['S'])
        self.assertEqual(list(text_lines(' 1',0,0)),[(32,-24,32,0,7,14)])
    def test_score_format(self):
        self.assertEqual(score_text(0),'     00')
        self.assertEqual(score_text(1230),'   1230')
        self.assertEqual(score_text(10000000),'     00')
    def test_score_origins(self):
        self.assertEqual(next(score_lines(0,0)),(328,-340,328,-364,4,14))
        self.assertEqual(next(score_lines(0,1)),(-392,-340,-392,-364,2,14))
        self.assertEqual(next(score_lines(0,2)),(-80,-328,-80,-352,6,14))
    def test_life_icons(self):
        for slot,advance in enumerate((23.5,22,21.5)):
            s=list(score_lines(0,slot,2));n=len(LIFE_ICONS[slot]);icons=s[-2*n:]
            self.assertEqual(len(s),8+2*n)
            for a,b in zip(icons[:n],icons[n:]):
                self.assertEqual((b[0]-a[0],b[1]-a[1],b[2]-a[2],b[3]-a[3]),(advance,0,advance,0))
    def test_modes(self):
        for mode in range(4):
            s=list(hud_lines(mode,(100,200,300),(0,0)))
            self.assertEqual({v[4] for v in s},{0:{4,2},1:{4},2:{4,2,6},3:{6}}[mode])
    def test_messages(self):
        self.assertEqual(list(message_lines(False,1,0,2)),[])
        s=list(message_lines(False,1,4,2))
        self.assertEqual(s,list(text_lines('BONUS LEVEL  20',-128,-64,7,10)))
        self.assertEqual(list(message_lines(True,0,0,2)),list(text_lines('GAME OVER',-112,-16,6,13)))
    def test_live_hud_all_modes(self):
        for game in (Game(seed=1),FighterGame(seed=1),StationGame(seed=1),StationGame(seed=1,drone=False)):
            self.assertTrue(list(game_hud(game)))
    def test_station_score_ownership(self):
        g=StationGame(seed=9,drone=False)
        g.rocks=[None]*17;g.rocks[0]=Rock(10,10,3,3,4,0);g.mines.slots=[None]*6
        for i,s in enumerate(g.station.ships):
            s.entry=0;g.rocks[i+1]=Rock(1000+i*1000,1000,0,0,1,0)
            s.shots.append(Shot(1000+i*1000,1000,0,0))
        g.tick_station((False,)*5,(False,)*5)
        self.assertEqual(g.player_scores,[100,100]);self.assertEqual(g.score,200)
        g.award(300,1);self.assertEqual(g.player_scores,[100,400]);self.assertEqual(g.score,500)
        g.spawn();self.assertEqual(g.player_scores,[100,400])
