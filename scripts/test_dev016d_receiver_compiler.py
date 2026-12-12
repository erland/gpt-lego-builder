#!/usr/bin/env python3
import unittest
from dev016d_receiver_compiler import full_targets,checked_profile,prove_planes,graph
from connection_profiles import MULTILEVEL_RECEIVERS,part_support,place,Pose
from assembly_graph import PhysicalPart,analyze

class GeneratedReceiverTests(unittest.TestCase):
    def test_select_whole_roots_and_exact_weighted_ids(self):
        normal={"a.dat":{"normalized_class":"physical_part_candidate","normalized_id":"a.dat"},
                "b.dat":{"normalized_class":"physical_part_candidate","normalized_id":"a.dat"},
                "c.dat":{"normalized_class":"physical_part_candidate","normalized_id":"c.dat"},
                "x.dat":{"normalized_class":"shortcut_assembly","normalized_id":"x.dat"}}
        snapshot={"sets":{"s":{"expanded_rows":[["b","0",3,False],["x","0",4,False]]}}}
        self.assertEqual(full_targets(normal,snapshot),({"a.dat","b.dat","c.dat"},{"a.dat","c.dat"}))
    def test_injected_profile_never_active(self):
        p=checked_profile([(0,8,0)],[((-10,0,-10),(10,8,10))])
        self.assertIsNone(place("candidate.dat",Pose()))
        self.assertEqual(part_support("candidate.dat")["status"],"unsupported")
        self.assertTrue(prove_planes("candidate.dat",p))
        self.assertNotEqual(analyze([PhysicalPart(("a",),"3022.dat",Pose()),PhysicalPart(("b",),"candidate.dat",Pose((10,-8,10)))])["result"],"pass")
    def test_multilevel_regression_and_invalid_shapes(self):
        for k,r in MULTILEVEL_RECEIVERS.items():
            p=checked_profile(r.seats,r.boxes)
            self.assertEqual({w["plane"] for w in prove_planes(k,p)},{-8,0})
        for seats,boxes in (([(0,8,0)],[((-4,0,-4),(4,8,4))]),
                            ([(0,8,0)],[((-10,0,-10),(10,3,10)),((-10,4,-10),(10,8,10))]),
                            ([(0,6,0)],[((-10,0,-10),(10,8,10))])):
            with self.assertRaises(ValueError): checked_profile(seats,boxes)
if __name__=="__main__": unittest.main()
