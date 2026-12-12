#!/usr/bin/env python3
import unittest
from dev016c_hinges import intervals,compatible,surface_bands,assembly_alignment
from connection_profiles import Pose

def f(seq,role,**kw):
    return dict(sequence=seq,first_role=role,centered=True,radius=4,group="test",
                occupied=False,position=(0,0,0),axis=(0,1,0),radial=(1,0,0),**kw)

class HingeTests(unittest.TestCase):
    def test_complement_and_nested(self):
        a,b=f([18,4,18],"female"),f([18,4,18],"male")
        self.assertEqual(len(compatible(a,b)),3)
        self.assertEqual(len(compatible(f([8],"male"),f([4,8,4],"male"))),1)
        self.assertFalse(compatible(a,a))
        self.assertFalse(compatible(a,dict(b,group="other")))
        self.assertFalse(compatible(a,dict(b,radius=6)))
        self.assertFalse(compatible(a,dict(b,occupied=True)))
        self.assertFalse(compatible(a,f([18,5,17],"male")))
        self.assertEqual(intervals(f([4,8],"male"),True),[(-6,2,"female"),(2,6,"male")])
    def test_actual_surface_observation_not_approval(self):
        a=f([8],"male")
        mesh=[((3,-3,-1),(3,3,-1),(3,0,1))]
        self.assertEqual(surface_bands(mesh,a)[0]["near_axis_surface_polygons"],1)
        self.assertEqual(surface_bands([((8,-3,-1),(8,3,-1),(8,0,1))],a)[0]["near_axis_surface_polygons"],0)
    def test_official_pose_alignment_only(self):
        a,b=f([18,4,18],"female"),f([18,4,18],"male")
        w=assembly_alignment(a,b,Pose(),Pose())
        self.assertEqual(w["evidence_tier"],"official_recipe_and_authored_alignment_only")
        self.assertFalse(w["detent_verified"])
        self.assertIsNone(assembly_alignment(a,b,Pose(),Pose((0,1,0))))
        self.assertIsNone(assembly_alignment(a,a,Pose(),Pose()))
        self.assertIsNone(assembly_alignment(a,b,Pose(),Pose((0,0,0),(0,1,0,-1,0,0,0,0,1))))
if __name__=="__main__":
    unittest.main()
