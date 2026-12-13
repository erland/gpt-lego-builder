#!/usr/bin/env python3
"""D1B1: exact scoped receiver graph, no top/side/unknown bypass."""
import copy,json,tempfile,unittest
from pathlib import Path
from connection_profiles import (Pose,YAWS,place,match_pair,part_support,
    RECEIVER_PROFILES,load_bottom_receivers,SHADOW_CATALOG_FINGERPRINT)
from assembly_graph import PhysicalPart,analyze
from buildability_diagnostics import diagnose
from model_validation import load_schema,validate_model
ROOT=Path(__file__).resolve().parents[1]

class BottomReceivers(unittest.TestCase):
    def graph(self,kind,position,rotation=YAWS[0],lower="3003.dat"):
        return analyze([PhysicalPart(("base",),lower,Pose()),PhysicalPart(("slope",),kind,Pose(position,rotation))])
    def test_scoped_positive_and_negative(self):
        for kind,x,n in (("11477.dat",-10,1),("15068.dat",0,2)):
            p=place(kind,Pose())
            self.assertTrue(p.receiver_only)
            self.assertFalse(p.top)
            self.assertEqual(len(p.underside),2*n)
            for yaw in YAWS:
                # Rotate both positions and bodies around the lower origin.
                # Lower 2x2 rectangle is yaw-symmetric.
                pos=Pose(rotation=yaw).point((x,0,20))
                r=self.graph(kind,pos,yaw)
                self.assertEqual(r["result"],"pass",r)
                self.assertEqual(len(r["edges"][0]["centres_ldu"]),n)
            for pos,rot in (((x,-8,20),YAWS[0]),((x,2,20),YAWS[0]),
                            ((x+10,0,20),YAWS[0]),((x,0,20),(1,0,0,0,-1,0,0,0,-1))):
                self.assertNotEqual(self.graph(kind,pos,rot)["result"],"pass")
            # The other row of studs may now lie harmlessly in the recess.
            self.assertEqual(self.graph(kind,(x,0,0))["result"],"pass")
            self.assertNotEqual(self.graph(kind,(x+10,0,0))["result"],"pass")
            self.assertEqual(part_support(kind)["kind"],"standard_stud_bottom_receiver_only")
            # No inferred male interface or receiver/receiver connection.
            self.assertNotEqual(match_pair(p,place("3003.dat",Pose((0,-40,0)))).status,"matched")
            self.assertNotEqual(match_pair(p,place(kind,Pose((0,-16,0)))).status,"matched")
        self.assertEqual(part_support("2780.dat")["status"],"unsupported")
    def test_body_and_unmatched_studs(self):
        r=self.graph("11477.dat",(0,0,20))
        self.assertEqual(r["result"],"fail")
        self.assertTrue(r["body_overlaps"])
        r=analyze([PhysicalPart(("base",),"3003.dat",Pose()),
                   PhysicalPart(("a",),"11477.dat",Pose((-10,0,20))),
                   PhysicalPart(("b",),"11477.dat",Pose((-10,0,20)))])
        self.assertEqual(r["result"],"fail")
        self.assertTrue(r["body_overlaps"])
    def test_digest_and_catalog_binding(self):
        self.assertEqual(set(RECEIVER_PROFILES),{"11477.dat","15068.dat"})
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"catalog/verified-stud-profiles.json"; p.parent.mkdir()
            d=json.loads((ROOT/"catalog/verified-stud-profiles.json").read_text())
            d["bottom_receiver_profiles"]["11477.dat"]["seats"].append([0,0,10])
            p.write_text(json.dumps(d))
            with self.assertRaises(ValueError): load_bottom_receivers(Path(td))
        m=json.loads((ROOT/"schemas/examples/simple-table.valid.json").read_text())
        p=m["submodels"][0]["parts"][0]; p["ldraw_part"]="3003.dat"
        q=copy.deepcopy(p);q.update(instance_id="p002",ldraw_part="11477.dat")
        q["placement"]["position"].update(x=-10,y=0,z=20)
        m["submodels"][0]["parts"].append(q);m["submodels"][0]["build_steps"]=[["p001"],["p002"]]
        for kind,fp in (("fixture",SHADOW_CATALOG_FINGERPRINT),("official_release","wrong")):
            with self.assertRaises(ValueError): diagnose(m,{"source":{"kind":kind,"fingerprint":fp}})
        catalog=json.loads((ROOT/"catalog/catalog.json").read_text())
        if catalog["source"]["kind"]=="official_release":
            r=validate_model(m,load_schema(ROOT),catalog)
            self.assertEqual(r["result"],"pass",r)
            self.assertEqual(r["checks"]["sequence_connectivity"],"passed")
            q["placement"]["position"]["y"]=-8
            self.assertEqual(validate_model(m,load_schema(ROOT),catalog)["result"],"fail")
if __name__=="__main__": unittest.main()
