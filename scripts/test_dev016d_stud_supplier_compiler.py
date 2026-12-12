#!/usr/bin/env python3
import unittest
from connection_profiles import Pose,YAWS,IDENTITY,LevelReceiver,PROFILES
from dev016b_oriented_seats import FRAMES,protrusions_only_studs
from dev016d_stud_supplier_compiler import supplier_shape,pair,receiver,witness

class SupplierTests(unittest.TestCase):
    def setUp(self):
        self.p=supplier_shape(((-20,-4,-20),(20,8,20)),PROFILES["3022.dat"].top_centres)
    def test_existing_receiver_and_generated_receiver(self):
        for key in ("3022.dat","3070b.dat","3069b.dat"):
            target=receiver(key)
            for frame in FRAMES:
                w=witness(self.p,target,key,frame)
                self.assertIsNotNone(w,(key,frame))
                self.assertEqual(w["checks"]["penetration"],"collision")
                self.assertEqual(w["checks"]["wrong_axis"],"unsupported")
                self.assertEqual(w["checks"]["gap"],"no_match")
    def test_no_general_exemption(self):
        target=receiver("3070b.dat")
        self.assertEqual(pair(self.p,target,Pose((0,-8,0)))[0],"collision")
        self.assertEqual(pair(self.p,target,Pose((10,-8,10)))[0],"nominal_witness")
        self.assertEqual(pair(self.p,target,Pose((10,-6,10)))[0],"collision")
        # A second unmatched protrusion cannot enter merely because one
        # correctly positioned stud is seated.
        self.assertEqual(pair(self.p,LevelReceiver(((-10,8,0),),(((-20,0,-10),(20,8,10)),)),
                              Pose((0,-8,10)))[0],"collision")
    def test_unknown_protrusion_and_invalid_shape(self):
        self.assertFalse(protrusions_only_studs([((0,-4,0),(20,-4,0),(0,0,0))],[(0,0,0)],0))
        with self.assertRaises(ValueError):
            supplier_shape(((-4,-4,-4),(4,8,4)),[(0,0,0)])
if __name__=="__main__": unittest.main()
