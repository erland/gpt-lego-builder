#!/usr/bin/env python3
import unittest
from math import cos,sin,pi
from dev016c_bar_clips import interface,bar_proof,clip_proof,cylinder_intrusion,verdict,witness

def walls(length=8,start=0,steps=16,capped=False):
    faces=[]
    for k in range(start,start+steps):
        a,b=[(4*cos(i*pi/8),4*sin(i*pi/8)) for i in (k,k+1)]
        p,q=(a[0],-length/2,a[1]),(b[0],-length/2,b[1])
        r,s=(a[0],length/2,a[1]),(b[0],length/2,b[1])
        faces.extend(((p,q,s),(p,s,r)))
        if capped: faces.extend(((p,q,(0,-length/2,0)),(r,s,(0,length/2,0))))
    return faces

class BarClipTests(unittest.TestCase):
    def test_exact_metadata(self):
        f=dict(kind="clip",role="female",source="ldcad_shadow",confidence=1,centered=True,occupied=False,
               group=None,caps="none",freedoms=["rotate"],sections=[("round",4,8,False)])
        self.assertTrue(interface(f,"female"))
        self.assertFalse(interface(dict(f,occupied=True),"female"))
        self.assertFalse(interface(dict(f,sections=[("round",6,8,False)]),"female"))
    def test_bar_envelope_and_caps(self):
        self.assertIsNotNone(bar_proof(walls(80,capped=True),80)[0])
        self.assertIsNone(bar_proof(walls(80),80)[0])
        self.assertIsNone(bar_proof(walls(80,capped=True)+[((5,0,0),(5,1,0),(5,0,1))],80)[0])
    def test_open_clip_and_full_bar_obstruction(self):
        mesh=walls(8,0,10)
        self.assertIsNotNone(clip_proof(mesh)[0])
        self.assertIsNone(clip_proof(walls())[0])
        self.assertFalse(cylinder_intrusion(mesh,80))
        obstruction=[((-2,20,-2),(2,20,-2),(0,20,2))]
        self.assertFalse(cylinder_intrusion(mesh+obstruction,8))
        self.assertTrue(cylinder_intrusion(mesh+obstruction,80))
        self.assertIsNone(clip_proof(mesh+[((-2,0,-2),(2,0,-2),(0,0,2))])[0])
    def test_pair_pose(self):
        b={"center":(0,40,0),"axis":(0,1,0),"length":80}
        c={"center":(0,4,-20),"axis":(0,-1,0),"length":8}
        mesh=walls(8,0,10)
        self.assertEqual(verdict(b,c,mesh),"nominal_witness")
        self.assertEqual(verdict(b,c,mesh,used=True),"occupied")
        self.assertEqual(verdict(dict(b,length=4),c,mesh),"insufficient_engagement")
        self.assertEqual(verdict(b,c,mesh,(1,0,0)),"unsupported")
        self.assertEqual(witness(b,c,mesh)["engagement_ldu"],8)
if __name__=="__main__":
    unittest.main()
