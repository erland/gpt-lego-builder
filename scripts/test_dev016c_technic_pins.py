#!/usr/bin/env python3
import unittest
from dev016c_technic_pins import authored, PIN_PROFILE, HOLE_PROFILE, polygon_radial, radial_bands, verdict, witness

class TechnicTests(unittest.TestCase):
    def test_exact_profile_and_semantics(self):
        f=dict(kind="pin",role="male",source="ldcad_shadow",confidence=1,centered=True,occupied=False,
               group=None,caps="none",freedoms=["rotate","slide"],sections=PIN_PROFILE)
        self.assertTrue(authored(f,"male",PIN_PROFILE))
        for change in (dict(occupied=True),dict(centered=False),dict(source="primitive"),
                       dict(sections=HOLE_PROFILE),dict(freedoms=["rotate"])):
            self.assertFalse(authored(dict(f,**change),"male",PIN_PROFILE))
    def test_projected_polygon_interior_and_degenerate(self):
        self.assertEqual(polygon_radial([(-2,1,-2),(2,1,-2),(0,1,2)])[0],0)
        self.assertAlmostEqual(polygon_radial([(4,0,-2),(4,1,-2),(4,2,2)])[0],4)
        self.assertAlmostEqual(polygon_radial([(3,0,4),(3,1,4),(3,2,4)])[0],5)
    def test_clipped_band_crossing(self):
        faces=[((8,0,-1),(8,2,-1),(8,1,1)),((6,2,-1),(6,18,-1),(6,10,1)),
               ((8,18,-1),(8,20,-1),(8,19,1))]
        self.assertEqual(radial_bands(faces)["shaft"]["min_radius"],6)
        obstruction=[((-2,3,-2),(2,17,-2),(0,9,2))]
        self.assertEqual(radial_bands(faces+obstruction)["shaft"]["min_radius"],0)
    def test_nominal_and_negative(self):
        p={"anchor":(0,0,0),"outward":(1,0,0),"bands":{k:{"max_radius":r} for k,r in (("collar",8),("shaft",6),("lip",6.5))}}
        h={"opening":(0,0,-10),"insertion_axis":(0,0,1),"bands":{k:{"min_radius":r} for k,r in (("collar",7.85),("shaft",5.89),("lip",7.85))}}
        self.assertEqual(verdict(p,h),"nominal_witness")
        self.assertEqual(len(witness(p,h)["checks"]),6)
        self.assertEqual(verdict(p,h,occupied=True),"occupied")
        self.assertEqual(verdict(p,h,(0,1,0)),"unsupported")
        self.assertEqual(verdict(p,dict(h,bands={**h["bands"],"shaft":{"min_radius":5.7}})),"interference")
        self.assertEqual(verdict(p,dict(h,bands={**h["bands"],"lip":{"min_radius":6.49}})),"interference")
if __name__=="__main__":
    unittest.main()
