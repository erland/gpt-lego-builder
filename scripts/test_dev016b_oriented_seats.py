#!/usr/bin/env python3
"""Synthetic geometry and orientation tests, no pyldraw3 installation."""
import unittest
import io
import zipfile
from audit_shadow_sources import CATALOG_PIN, PIN
from dev016b_bottom_seats import source_faces
from connection_profiles import IDENTITY, PROFILES, Pose, apply, determinant
from dev016b_oriented_seats import FRAMES, selected, frame_inputs, male_centres, protrusions_only_studs, male_pair, male_witnesses, authored_receivers, select_targets

class OrientedTests(unittest.TestCase):
    def test_catalog_selection_not_name_allowlist(self):
        eligible={"a.dat":{"description":"Brick 1 x 2"},"b.dat":{"description":"Wing 2 x 4"},
                  "c.dat":{"description":"Technic Axle"},"d.dat":{"description":"Brick Pattern"}}
        records={k:{"normalized_id":k,"normalized_class":"physical_part_candidate"} for k in eligible}
        records["d.dat"]["normalized_id"]="a.dat"
        candidate={"raw":{k:{"status":v} for k,v in zip(eligible,("stud_candidate","stud_candidate","other_features","variant_deferred_no_inheritance"))},
                   "extracted":{"a.dat":{},"b.dat":{},"c.dat":{}},"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN}
        self.assertEqual(select_targets(eligible,records),["a.dat"])
        self.assertEqual(select_targets(eligible,records,candidate),["a.dat","b.dat"])
        candidate["raw"].pop("d.dat")
        with self.assertRaises(ValueError):
            select_targets(eligible,records,candidate)
    def test_independent_open_stud_and_scaled_rejection(self):
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w") as z:
            z.writestr("parts/test.dat",
                       "0 test\n1 16 0 0 0 0 -1 0 1 0 0 0 0 1 stud2.dat\n"
                       "1 16 10 0 0 2 0 0 0 1 0 0 0 1 stud2.dat\n")
            z.writestr("p/stud2.dat","0 Stud Open\n3 16 0 -4 0 6 0 0 0 0 6\n")
        with zipfile.ZipFile(data) as z:
            refs=[]
            source_faces(z,{k:k for k in z.namelist()},"test.dat",stud_refs=refs)
        self.assertEqual(len(refs),1)
        self.assertEqual(refs[0][:2],((0,0,0),(1,0,0)))
    def test_six_proper_frames(self):
        axes=set()
        for frame in FRAMES:
            Pose(rotation=frame)
            self.assertEqual(determinant(frame),1)
            axes.add(tuple(frame[i] for i in (3,4,5)))
        self.assertEqual(axes,{(0,1,0),(0,-1,0),(1,0,0),(-1,0,0),(0,0,1),(0,0,-1)})
        for name in ("Brick 1 x 1 with Studs on 1 Side","Bracket 1 x 2 - 2 x 2","Brick Round 2 x 2","Brick 1 x 1 Headlight"):
            self.assertTrue(selected(name))
        self.assertFalse(selected("Technic Axle 4"))
    def test_male_primitive_and_metadata(self):
        bounds=((-10,-4,-10),(10,8,10))
        c=dict(gender="M",sections=[["R",6,4]],position=(0,0,0),caps="one",center=False,
               slide=False,group="",rotation=IDENTITY)
        f=dict(kind="stud",role="male",source="ldcad_shadow",confidence=1,occupied=False,centered=False,
               position=(0,0,0),axis=(0,-1,0),caps="one",sections=[("round",6,4,False)])
        self.assertEqual(male_centres(bounds,[c],[f],[((0,0,0),(0,-1,0))]),([(0,0,0)],[]))
        self.assertEqual(male_centres(bounds,[c],[f],[]),([],[]))
        f["axis"]=(0,1,0)
        self.assertEqual(male_centres(bounds,[c],[f],[((0,0,0),(0,-1,0))]),([],[(0,0,0)]))
        f["axis"]=(0,-1,0)
        f["source"]="primitive"
        f["centered"]=True
        self.assertEqual(male_centres(bounds,[],[f],[((0,0,0),(0,-1,0))]),([(0,0,0)],[]))
        f["confidence"]=0
        self.assertEqual(male_centres(bounds,[],[f],[((0,0,0),(0,-1,0))]),([],[(0,0,0)]))
    def test_authored_receiver_not_primitive_or_reverse(self):
        b=((-10,-4,-10),(10,8,10))
        f=dict(kind="stud_receptacle",role="female",source="ldcad_shadow",confidence=1,occupied=False,
               centered=False,position=(0,8,0),axis=(0,-1,0),caps="one",sections=[("round",6,4,False)])
        self.assertEqual(len(authored_receivers(b,[f])),1)
        self.assertEqual(authored_receivers(b,[dict(f,source="primitive")]),[])
        self.assertEqual(authored_receivers(b,[dict(f,axis=(0,1,0))]),[])
        self.assertEqual(authored_receivers(b,[dict(f,freedoms=["slide"])]),[])
        self.assertEqual(authored_receivers(b,[dict(f,position=(0,4,0))]),[])
    def test_protrusion_clipping(self):
        good=[((-4,-4,0),(4,-4,0),(0,0,4)),((-10,0,-10),(10,0,-10),(0,8,0))]
        self.assertTrue(protrusions_only_studs(good,[(0,0,0)],0))
        self.assertFalse(protrusions_only_studs(good+[((-8,-2,0),(8,-2,0),(0,0,4))],[(0,0,0)],0))
        self.assertFalse(protrusions_only_studs(good,[(0,0,0),(20,0,0)],0))
    def test_male_pair_and_witnesses(self):
        b=((-10,-4,-10),(10,8,10)); c=[(0,0,0)]
        p=PROFILES["3022.dat"]
        self.assertEqual(male_pair(b,c,p,(10,-8,10)),("nominal_witness",1))
        self.assertEqual(male_pair(b,c,p,(10,-6,10)),("collision",0))
        self.assertEqual(male_pair(b,c,p,(10,-16,10)),("unsupported",0))
        self.assertEqual(male_pair(b,c,p,(0,-8,10)),("unsupported",0))
        self.assertTrue(male_witnesses(b,c))
if __name__=="__main__":
    unittest.main()
