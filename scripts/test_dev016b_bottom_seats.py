#!/usr/bin/env python3
"""Geometry/witness regression, ordinary CI without pyldraw3."""
import unittest
from connection_profiles import PROFILES, IDENTITY
from dev016b_bottom_seats import selected, core_intrusion, bottom_seats, classify_pair, witnesses

class BottomSeatTests(unittest.TestCase):
    def test_scope(self):
        for name in ("Tile  1 x  2 with Groove","Slope Brick Curved  2 x  1","Slope Brick Curved 2 x 2 x 0.667"):
            self.assertTrue(selected(name))
        self.assertFalse(selected("Slope Brick Curved 2 x 1 with Studs on Side"))
        self.assertFalse(selected("Tile 1 x 2 with Pattern"))
    def test_surface_intersection_not_point_sampling(self):
        self.assertTrue(core_intrusion([((-10,-2,-10),(10,-2,-10),(0,-2,10))],(0,0,0)))
        self.assertFalse(core_intrusion([((-10,-4,-10),(10,-4,-10),(0,-4,10))],(0,0,0)))
        self.assertFalse(core_intrusion([((8,-2,-10),(8,-2,10),(8,-3,0))],(0,0,0)))
        self.assertTrue(core_intrusion([((-1,0,-1),(1,0,-1),(0,0,1))],(0,0,0)))
    def test_separate_planes_and_shape(self):
        def row(pos,shape):
            return dict(gender="F",sections=[[shape,6,4]],position=pos,caps="one",center=False,
                        slide=False,group="",rotation=IDENTITY,source="fixture")
        def feature(pos,shape):
            return dict(kind="stud_receptacle",role="female",source="ldcad_shadow",confidence=1,occupied=False,
                        centered=False,position=pos,axis=(0,-1,0),sections=[(shape,6,4,False)])
        rows=[row((0,0,-10),"S"),row((0,-8,10),"R")]
        fs=[feature((0,0,-10),"square"),feature((0,-8,10),"round")]
        seats,planes,unmatched=bottom_seats(rows,fs,(10,0,20))
        self.assertEqual([x["position"] for x in seats],[(0,0,-10)])
        self.assertEqual(planes,[-8,0])
        self.assertFalse(unmatched)
        fs[0]["sections"]=[("round",6,4,False)]
        self.assertEqual(bottom_seats(rows,fs,(10,0,20))[2],[(0,0,-10)])
    def test_lower_support_all_studs_checked(self):
        bounds=((-10,-16,-20),(10,0,20))
        seats=[{"position":(0,0,-10)}]
        lower=PROFILES["3022.dat"]
        self.assertEqual(classify_pair(bounds,seats,lower,(-10,0,-20)),("nominal_witness",1))
        self.assertEqual(classify_pair(bounds,seats,lower,(-10,0,0)),("unsupported",0))
        self.assertEqual(classify_pair(bounds,seats,lower,(-10,-2,-20)),("collision",0))
        self.assertEqual(classify_pair(bounds,seats,lower,(-10,8,-20)),("unsupported",0))
        self.assertTrue(witnesses(bounds,seats))
if __name__=="__main__":
    unittest.main()
