#!/usr/bin/env python3
import unittest
from math import pi
from dev016c_technic_axles import axle_interface,pure_axle_source,section_signature,cross_intrusion,pair_verdict,pair_witness,ray_radius

# The known nominal cross, used only for synthetic regressions. Real source
# evidence is produced separately by the compiler from the pinned archive.
OUTLINE=[(6,0),(5.602,2),(2,2),(2,5.602),(0,6),(-2,5.602),(-2,2),(-5.602,2),
         (-6,0),(-5.602,-2),(-2,-2),(-2,-5.602),(0,-6),(2,-5.602),(2,-2),(5.602,-2)]

def walls(length=20,outline=OUTLINE):
    faces=[]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        p,q=(a[0],0,a[1]),(b[0],0,b[1])
        r,s=(a[0],length,a[1]),(b[0],length,b[1])
        faces.extend(((p,q,s),(p,s,r)))
    return faces

class AxleTests(unittest.TestCase):
    def test_authored_cross_not_round(self):
        f=dict(kind="axle",role="male",source="ldcad_shadow",confidence=1,centered=True,occupied=False,
               group=None,caps="none",freedoms=["rotate","slide"],sections=[("axle",6,80,False)])
        self.assertTrue(axle_interface(f,"male"))
        self.assertFalse(axle_interface(dict(f,sections=[("round",6,80,False)]),"male"))
        self.assertFalse(axle_interface(dict(f,occupied=True),"male"))
    def test_only_axial_scale(self):
        raw=b"0 test\n1 16 40 0 0 0 -80 0 1 0 0 0 0 1 axle.dat\n"
        h={"p/axle.dat":"test_hash"}
        self.assertIsNotNone(pure_axle_source(raw,h,(0,0,0),(1,0,0),80))
        self.assertIsNone(pure_axle_source(raw.replace(b"1 0 0 0 0 1",b"2 0 0 0 0 1"),h,(0,0,0),(1,0,0),80))
        self.assertIsNone(pure_axle_source(raw+b"3 16 0 0 0 1 0 0 0 1 0\n",h,(0,0,0),(1,0,0),80))
    def test_beveled_official_axle_structure(self):
        # Synthetic equivalent of the published 2025-09 construction,
        # checked at two lengths and with malformed source references.
        def root(length):
            half=length/2
            return (f"0 test\n1 16 {half} 0 0 0 -1 0 1 0 0 0 0 1 axleend2.dat\n"
                    f"1 16 {-half} 0 0 0 1 0 1 0 0 0 0 -1 axleend2.dat\n"
                    f"1 16 {half-2.5} 0 0 0 {5-length} 0 1 0 0 0 0 1 axlehol8.dat\n").encode()
        h={"p/axleend2.dat":"end_hash","p/axlehol8.dat":"middle_hash"}
        for n in (80,120):
            proof=pure_axle_source(root(n),h,(0,0,0),(1,0,0),n)
            self.assertEqual(proof["construction"],"beveled_2025_09")
            self.assertEqual(proof["straight_length_ldu"],n-5)
            self.assertEqual(proof["end_inset_ldu"],0.5)
            self.assertEqual(pure_axle_source(root(n),h,(0,0,0),(-1,0,0),n),proof)
        raw=root(80)
        for bad in (raw.replace(b"-75",b"-74"),raw.replace(b"37.5",b"38.5"),
                    raw.replace(b"0 -1 0 1",b"0 -2 0 1"),
                    raw.replace(b"0 1 0 1 0 0 0 0 -1",b"0 -1 0 1 0 0 0 0 -1"),
                    raw.replace(b"0 0 -1 axleend2",b"0 0 -2 axleend2"),
                    raw+b"3 16 0 0 0 1 0 0 0 1 0\n"):
            self.assertIsNone(pure_axle_source(bad,h,(0,0,0),(1,0,0),80))
        self.assertIsNone(pure_axle_source(raw,{"p/axlehol8.dat":"middle_hash"},(0,0,0),(1,0,0),80))
    def test_cross_geometry_and_wrong_roll(self):
        mesh=walls()
        self.assertTrue(section_signature(mesh,20,"male")[0])
        self.assertTrue(section_signature(mesh,20,"female")[0])
        self.assertFalse(cross_intrusion(mesh,20))
        self.assertTrue(cross_intrusion(mesh,20,pi/4))
        self.assertTrue(cross_intrusion(mesh+[((-8,10,-8),(8,10,-8),(0,10,8))],20))
        round_like=[(6,6),(-6,6),(-6,-6),(6,-6)]
        self.assertFalse(section_signature(walls(outline=round_like),20,"female")[0])
    def test_pose_and_occupancy(self):
        a={"center":(0,0,0),"outward":(1,0,0),"length":80}
        h={"opening":(0,0,-10),"insertion_axis":(0,0,1),"length":20,"wrong_roll_45_core_obstruction":True}
        self.assertEqual(pair_verdict(a,h),"nominal_witness")
        self.assertEqual(pair_verdict(a,h,roll=45),"cross_core_collision")
        self.assertEqual(pair_verdict(a,h,used=True),"occupied")
        self.assertEqual(pair_verdict(dict(a,length=10),h),"insufficient_engagement")
        self.assertEqual(pair_verdict(dict(a,length=20,straight_length_ldu=15),h),"insufficient_engagement")
        self.assertEqual(pair_verdict(a,h,(1,0,0)),"unsupported")
        self.assertEqual(pair_witness(a,h)["engagement_ldu"],20)
if __name__=="__main__":
    unittest.main()
