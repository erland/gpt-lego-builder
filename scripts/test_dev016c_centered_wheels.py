#!/usr/bin/env python3
import io
import unittest
import zipfile
from dev016c_centered_wheels import (centered_interface, CENTERED, split_pin_mesh,
    checked_pair, witnesses, recipe)
from connection_profiles import IDENTITY

class CenteredTests(unittest.TestCase):
    def test_exact_centered_semantics(self):
        f=dict(kind="pin_hole",role="female",source="ldcad_shadow",confidence=1,occupied=False,centered=True,
               group=None,caps="none",freedoms=["rotate","slide"],sections=CENTERED)
        self.assertTrue(centered_interface(f))
        for change in (dict(occupied=True),dict(centered=False),dict(caps="one"),dict(freedoms=["rotate"]),
                       dict(sections=[("round",4,25,False)]),dict(source="shortcut")):
            self.assertFalse(centered_interface(dict(f,**change)))
    def test_nested_pin_lineage_and_other_pins(self):
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w") as z:
            z.writestr("parts/test.dat","0 test\n1 16 22 5 0 0 -1 0 1 0 0 0 0 1 s\\a.dat\n"
                       "1 16 22 5 80 0 -1 0 1 0 0 0 0 1 s\\a.dat\n3 16 0 0 0 0 0 1 0 1 0\n")
            z.writestr("parts/s/a.dat","0 sub\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 wpin2.dat\n")
            z.writestr("p/wpin2.dat","0 pin\n3 16 0 0 0 0 -12 0 4 -11 0\n")
        with zipfile.ZipFile(data) as z:
            body,pins,rejected,hashes=split_pin_mesh(z,{k:k for k in z.namelist()},"test.dat")
        self.assertEqual(len(body),1)
        self.assertEqual(len(pins),2)
        self.assertEqual(pins[0]["outward"],(1,0,0))
        self.assertNotEqual(pins[0]["route"],pins[1]["route"])
        self.assertFalse(rejected)
        self.assertEqual(len(hashes),3)
    def test_pair_checks_and_pose(self):
        h={"anchor":(22,5,0),"outward":(1,0,0),"body_without_pins_bounds":((-20,-40,-20),(20,0,20)),
           "other_pin_bounds":[((60,0,-4),(80,12,4))]}
        r={"opening":(0,0,-12.5),"insertion_axis":(0,0,1),"bounds_in_bore_frame":((-14,0,-14),(14,25,14))}
        self.assertEqual(checked_pair(h,r),"nominal_witness")
        w=witnesses(h,r)
        self.assertEqual(len(w["checks"]),6)
        self.assertEqual(checked_pair(dict(h,other_pin_bounds=[((-4,1,-4),(4,12,4))]),r),"collision")
        self.assertEqual(checked_pair(h,r,used=True),"occupied")
        self.assertEqual(checked_pair(h,r,(0,-4,0)),"collision")
    def test_official_recipe_not_fit(self):
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w") as z:
            z.writestr("parts/a.dat","0 assembly\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 r.dat\n1 256 0 0 0 1 0 0 0 1 0 0 0 1 t.dat\n")
            z.writestr("parts/r.dat","0 rim\n")
            z.writestr("parts/t.dat","0 tyre\n")
        with zipfile.ZipFile(data) as z:
            r=recipe(z,{k:k for k in z.namelist()},{"parts":{"r.dat":{"description":"Wheel Rim 10 x 14"},"t.dat":{"description":"Tyre 10 x 14"}}},"a.dat")
        self.assertEqual({x["id"] for x in r["components"]},{"r.dat","t.dat"})
        self.assertFalse(r["tyre_fit_independently_verified"])
if __name__=="__main__":
    unittest.main()
