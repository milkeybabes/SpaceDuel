import unittest
from station import Station
from station_damage import shield_lines,drain_shield,damaged_ship_lines,rod_vector

class DamageTests(unittest.TestCase):
    def test_shield_vector(self):
        lines=list(shield_lines(0xf000))
        self.assertEqual(len(lines),8)
        self.assertEqual(lines[0],(-18,8,-9,17,7,15))
        self.assertEqual(lines[-1],(-18,-8,-18,8,7,15))
    def test_linked_drain(self):
        self.assertEqual(drain_shield(0xf000,True),0xefe8)
        self.assertEqual(drain_shield(0xf012,True,True),0xe412)
        self.assertEqual(drain_shield(0x1800,True),0xe8)
    def test_shield_control(self):
        s=Station();s.tick((False,False,False,False,True))
        self.assertTrue(all(p.shield for p in s.ships))
        self.assertEqual(s.damage(0),'shield')
        self.assertEqual(s.ships[0].shield_energy,0xe3e8)
    def test_partial(self):
        s=Station();self.assertEqual(s.damage(0),'partial')
        self.assertEqual(s.ships[0].explosion.counter,0xb8)
        for _ in range(144):s.tick()
        self.assertTrue(s.ships[0].absent)
        s.tick();self.assertFalse(s.ships[0].absent)
        self.assertEqual(s.ships[0].entry,2)
        self.assertTrue(s.ships[0].damaged)
        self.assertEqual(s.fuse,0x80)
    def test_fuse_either_end(self):
        for player in (0,1):
            s=Station();s.damage(0)
            for _ in range(145):s.tick()
            self.assertEqual(s.damage(player,force=True),'fatal')
            self.assertEqual(s.fuse,0x7f)
            for _ in range(126):s.tick()
            self.assertEqual(s.fuse,1)
            self.assertIsNone(s.ships[1-player].explosion)
            s.tick();self.assertEqual(s.fuse,0)
            self.assertEqual(s.ships[1-player].explosion.counter,0xa0)
            self.assertEqual(s.ships[1-player].delay,0x20)
    def test_damaged_controls(self):
        s=Station();s.ships[0].damaged=True
        s.tick((True,False,False,True))
        self.assertEqual([p.angle for p in s.ships],[2,2])
        for _ in range(3):
            s.tick();s.tick((False,False,False,True))
        self.assertEqual([len(p.shots) for p in s.ships],[1,4])
    def test_rod(self):
        self.assertEqual(rod_vector(4096,3072,4350,3072),(-127,0))
        self.assertEqual(rod_vector(4096,3072,4350,3072,64),(-64,0))
        self.assertEqual(rod_vector(32,3072,7970,3072), (127,0))
    def test_damaged_hull(self):
        for player in (0,1):
            for angle in range(0,256,4):
                whole=list(damaged_ship_lines(angle,player))
                partial=list(damaged_ship_lines(angle,player,damaged=True))
                self.assertEqual(partial,whole[:14 if player==0 else 13])
if __name__=='__main__':unittest.main()
