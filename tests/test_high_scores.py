import unittest,tempfile
from pathlib import Path
from high_scores import ScoreBook,table_lines,game_result
from attract_art import FACTORY_TABLES
from attract import Attract
ZERO=(False,)*5
OK=(False,False,False,False,True)
RIGHT=(False,True,False,False,False)
LEFT=(True,False,False,False,False)
class HighScoreTests(unittest.TestCase):
    def test_strict_qualification(self):
        b=ScoreBook();self.assertTrue(b.qualify(1,(5000,)).done);self.assertFalse(b.qualify(1,(5010,)).done)
        self.assertEqual([r.score for r in b.tables[1]],[5010,5000,5000,5000,5000])
    def test_both_competitive(self):
        b=ScoreBook();e=b.qualify(0,(9000,8000));self.assertIs(e.pending[0],b.tables[0][0]);self.assertIs(e.pending[1],b.tables[0][1])
    def test_competitive_tie(self):
        b=ScoreBook();e=b.qualify(0,(9000,9000));self.assertIs(e.pending[1],b.tables[0][0]);self.assertIs(e.pending[0],b.tables[0][1])
    def test_displaced_player(self):
        b=ScoreBook();
        for s in (9000,8000,7000,6000):b.insert(0,s)
        e=b.qualify(0,(5500,5100));self.assertEqual(set(e.pending),{0})
    def test_station_shared(self):
        b=ScoreBook();e=b.qualify(2,(12340,));self.assertIs(e.pending[0],e.pending[1]);self.assertEqual(e.pending[0].green,'A  ')
    def test_controls(self):
        b=ScoreBook();e=b.qualify(1,(6000,));e.tick((RIGHT,ZERO));self.assertEqual(b.tables[1][0].red,'B  ')
        for _ in range(8):e.tick((LEFT,ZERO))
        self.assertEqual(b.tables[1][0].red,'A  ')
        for _ in range(20):e.tick((OK,ZERO))
        self.assertEqual(e.index[0],1)
        for i in range(2):
            for _ in range(5):e.tick((ZERO,ZERO))
            for _ in range(3):e.tick((OK,ZERO))
        self.assertTrue(e.done);self.assertEqual(b.tables[1][0].red,'AAA')
    def test_timeout(self):
        b=ScoreBook();e=b.qualify(1,(6000,))
        for _ in range(19*256):e.tick((ZERO,ZERO))
        self.assertTrue(e.done)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'scores.json';b=ScoreBook(p);e=b.qualify(2,(10000,));r=e.pending[0];r.red='ABC';r.green='XYZ';b.save();c=ScoreBook(p);self.assertEqual(c.tables,b.tables)
    def test_factory_geometry(self):
        b=ScoreBook()
        for mode in (0,2):
            a=list(table_lines(b,mode));ref=FACTORY_TABLES[mode+4]
            self.assertEqual([v[:4] for v in a],[v[:4] for v in ref])
    def test_attract_shared_scores(self):
        b=ScoreBook();a=Attract(1,b);a.in_scores=True;old=list(a.overlay());b.insert(1,12340);self.assertNotEqual(old,list(a.overlay()))
    def test_entry_vectors(self):
        e=ScoreBook().qualify(1,(6000,));q=list(e.lines());self.assertEqual(len(q),341);self.assertEqual(q[-2:],[(208,-32,240,-32,6,10),(256,-32,288,-32,6,10)])
if __name__=='__main__':unittest.main()
