#!/usr/bin/env python3
import unittest
from dev016c_technic_pins import authored, PIN_PROFILE, HOLE_PROFILE, polygon_radial, radial_bands, verdict, witness, friction_source, friction_candidate, friction_verdict, friction_pair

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
    def test_friction_lineage_not_arbitrary_overmeasure(self):
        raw=b"0 test\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 confric5.dat\n1 16 0 0 0 1 0 0 0 -1 0 0 0 -1 confric5.dat\n"
        hashes={"p/confric5.dat":"test_hash"}
        center,axis=(0,0,0),(0,1,0)
        obs={"reason":"pin_surface_profile_mismatch","bounds":((-8,-20,-8),(8,20,8)),
             "bands":{k:{"max_radius":r} for k,r in (("collar",8),("shaft",6.251),("lip",6.5))}}
        self.assertEqual(len(friction_source(raw,hashes,center,axis)),2)
        p=friction_candidate(obs,raw,hashes,center,axis)
        self.assertIsNotNone(p)
        self.assertIsNone(friction_candidate(obs,raw.replace(b"confric5",b"unknown"),hashes,center,axis))
        self.assertIsNone(friction_candidate(obs,raw+b"3 16 0 0 0 1 0 0 0 1 0\n",hashes,center,axis))
        self.assertIsNone(friction_candidate(obs,raw.replace(b"1 0 0 0 -1",b"2 0 0 0 -1"),hashes,center,axis))
        self.assertIsNone(friction_candidate(obs,raw.replace(b"0 -1 0 0 0 -1",b"0 1 0 0 0 1"),hashes,center,axis))
        self.assertIsNone(friction_candidate(dict(obs,bands={**obs["bands"],"shaft":{"max_radius":6.5}}),raw,hashes,center,axis))
        h={"opening":(0,0,-10),"insertion_axis":(0,0,1),"bands":{k:{"min_radius":r} for k,r in (("collar",7.85),("shaft",5.89),("lip",7.85))}}
        self.assertEqual(verdict(p,h),"interference")
        self.assertEqual(friction_verdict(p,h),"elastic_fit_unverified")
        self.assertEqual(friction_pair(p,h)["strict_verdict"],"interference")
        self.assertEqual(friction_verdict(p,h,occupied=True),"occupied")
        self.assertEqual(friction_verdict(p,h,(1,0,0)),"unsupported")
        self.assertIsNone(friction_pair(p,dict(h,bands={**h["bands"],"lip":{"min_radius":6.49}})))
        self.assertIsNone(friction_pair(dict(p,evidence_tier="unknown"),h))
if __name__=="__main__":
    unittest.main()
