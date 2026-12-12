#!/usr/bin/env python3
import unittest
from dev016c_wheel_family import direct_pins, canonical, interface, PIN_SECTIONS, BORE_SECTIONS, pair_verdict, pair_witness, slice_clearance, rim_proof

class WheelFamilyTests(unittest.TestCase):
    def test_direct_pin_rotation_and_rejection(self):
        raw=b"0 test\n1 16 22 5 0 0 -1 0 1 0 0 0 0 1 wpin2.dat\n1 16 0 0 0 2 0 0 0 1 0 0 0 1 wpin2.dat\n1 16 0 0 0 -1 0 0 0 1 0 0 0 1 wpin2.dat\n"
        self.assertEqual(direct_pins(raw),[(1,(22,5,0),(1,0,0))])
        self.assertEqual(canonical((26,5,0),(22,5,0),(1,0,0)),(0,4,0))
    def test_interface_exact_semantics(self):
        f=dict(kind="pin",role="male",source="ldcad_shadow",confidence=1,occupied=False,centered=False,
               group=None,caps="one",freedoms=["rotate"],sections=PIN_SECTIONS)
        self.assertTrue(interface(f,"male",PIN_SECTIONS))
        for change in (dict(occupied=True),dict(centered=True),dict(freedoms=["slide"]),dict(sections=BORE_SECTIONS),
                       dict(source="heuristic"),dict(caps="none"),dict(confidence=0.5)):
            self.assertFalse(interface(dict(f,**change),"male",PIN_SECTIONS))
    def test_surface_segment_not_vertex_radius(self):
        f=[((4,0,-2),(4,2,-2),(4,2,2)),((4,0,-2),(4,2,2),(4,0,2))]
        self.assertAlmostEqual(slice_clearance(f,1),4)
        with self.assertRaises(ValueError):
            slice_clearance(f,3)
    def test_pair_positive_negative(self):
        b=((-10,-20,-10),(10,0,10)); r=((-8,0,-8),(8,12,8))
        self.assertEqual(pair_verdict(b,r),"nominal_witness")
        self.assertEqual(pair_verdict(b,r,(0,-4,0)),"collision")
        self.assertEqual(pair_verdict(b,r,(0,4,0)),"unsupported")
        self.assertEqual(pair_verdict(b,r,(1,0,0)),"unsupported")
        self.assertEqual(pair_verdict(b,r,axis=(0,-1,0)),"unsupported")
        self.assertEqual(pair_verdict(b,r,used=True),"occupied")
        self.assertIsNone(pair_witness({"body_without_pin_bounds":((-10,-20,-10),(10,1,10))},{"bounds_in_bore_frame":r}))
        self.assertEqual(len(pair_witness({"body_without_pin_bounds":b},{"bounds_in_bore_frame":r})),6)
if __name__=="__main__":
    unittest.main()
