import unittest
from engine import Animation
from saucer_art import SAUCER_SCALE, saucer_lines

class SaucerArtworkTests(unittest.TestCase):
    def test_reference_bounds(self):
        # Widths measured from isolated original AVG lists at SCAL 2,0,
        # using the supplied reference frontend's 1024x768 coordinate mapping.
        anim = Animation()
        for simple, frame, width in [(True,0,14.94140625),(False,0,13.9453125),(False,1,13.9453125),(False,2,13.9453125),(False,3,13.9453125)]:
            anim.saucer=frame
            lines=list(saucer_lines(anim,simple,0))
            xs=[v for x,y,nx,ny,c,z in lines for v in (x,nx)]
            ys=[v for x,y,nx,ny,c,z in lines for v in (y,ny)]
            self.assertAlmostEqual((max(xs)-min(xs))*SAUCER_SCALE,width)
            self.assertAlmostEqual((max(ys)-min(ys))*SAUCER_SCALE,width)
    def test_slot_colors(self):
        for slot,color in [(0,4),(1,2)]:
            lines=list(saucer_lines(Animation(),True,slot))
            self.assertEqual(len(lines),8)
            self.assertTrue(all(c==color and z==13 for *_,c,z in lines))

    def test_spark_rays(self):
        from saucer_art import spark_lines
        lines=list(spark_lines([0,64,128,192],15,4))
        self.assertEqual(lines,[
            (0,0,0,-32,4,13),(0,-32,0,0,4,13),
            (0,0,-16,0,4,13),(-16,0,0,0,4,13),
            (0,0,0,28,4,13),(0,28,0,0,4,13),
            (0,0,12,0,4,13),(12,0,0,0,4,13)])
    def test_spark_timing_and_color(self):
        from saucer_art import SparkAnimation
        sparks=SparkAnimation(); sparks.tick(1)
        self.assertEqual(sparks.frame,1)
        old=sparks.angles[:]; sparks.tick(2)
        self.assertEqual(sparks.angles,old);self.assertEqual(sparks.frame,1)
        sparks.tick(17)
        self.assertEqual(sparks.angles[::2],old[::2])
        self.assertEqual(len(list(saucer_lines(Animation(),True,1,sparks))),16)
        self.assertTrue(all(c==2 and z==13 for *_,c,z in saucer_lines(Animation(),True,1,sparks)))

    def test_enemy_projectiles(self):
        from saucer_art import SparkAnimation, enemy_shot_lines, ENEMY_SHOT_SCALE
        sparks=SparkAnimation();sparks.angles=[0,64,128,192];sparks.frame=15
        lines=list(enemy_shot_lines(sparks))
        self.assertEqual(len(lines),8)
        self.assertTrue(all(c==7 and z==12 for *_,c,z in lines))
        self.assertEqual(ENEMY_SHOT_SCALE,SAUCER_SCALE/2)
        self.assertEqual(lines[0],(0,0,0,-32,7,12))

    def test_player_projectiles(self):
        from saucer_art import player_shot_lines, PLAYER_SHOT_SCALE
        from engine import BEAM
        self.assertEqual(PLAYER_SHOT_SCALE,BEAM)
        for player,color in [(0,4),(1,2)]:
            for life in range(1,19):
                lines=list(player_shot_lines(life,player))
                self.assertEqual([v[:4] for v in lines],[(0,0,2,0),(2,0,0,0),(0,0,2,0),(2,0,2,-2)])
                self.assertTrue(all(c==color and z==6+life//2 for *_,c,z in lines))
