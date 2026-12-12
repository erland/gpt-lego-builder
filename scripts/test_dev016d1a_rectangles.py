#!/usr/bin/env python3
"""D1A: independent literals, source-bound exact IDs, real graph and delivery."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from connection_profiles import (PROFILES,LEGACY_PROFILES,RECTANGULAR_EXTENSION,Pose,YAWS,
    part_support,load_rectangular_extension,SHADOW_CATALOG_FINGERPRINT)
from assembly_graph import PhysicalPart,analyze
from buildability_diagnostics import diagnose
from model_validation import load_schema,validate_model
ROOT=Path(__file__).resolve().parents[1]
EXPECTED={"11212.dat":(30,30,8),"2445.dat":(120,20,8),"3027.dat":(160,60,8),
          "3028.dat":(120,60,8),"3029.dat":(120,40,8),"3030.dat":(100,40,8),
          "3033.dat":(100,60,8),"3036.dat":(80,60,8),"3456.dat":(140,60,8),
          "3832.dat":(100,20,8),"41539.dat":(80,80,8),"4282.dat":(160,20,8)}
class Rectangles(unittest.TestCase):
    def test_exact_data_and_tamper(self):
        self.assertEqual({k:(p.x_half,p.z_half,p.height) for k,p in RECTANGULAR_EXTENSION.items()},EXPECTED)
        self.assertEqual(len(PROFILES),22)
        self.assertEqual(len(LEGACY_PROFILES),10)
        self.assertEqual(part_support("11212.dat")["body_half_x_z_height_ldu"],[30,30,8])
        for k in ("11477.dat","15068.dat","65202.dat","11208.dat","2780.dat","11212p01.dat"):
            self.assertEqual(part_support(k)["status"],"unsupported")
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"catalog/verified-stud-profiles.json"; p.parent.mkdir()
            d=json.loads((ROOT/"catalog/verified-stud-profiles.json").read_text())
            d["b1_index"]["profiles"]["11212.dat"][0]=40
            p.write_text(json.dumps(d))
            with self.assertRaises(ValueError): load_rectangular_extension(Path(td))
    def test_cross_profile_graph_and_negatives(self):
        dims={**{k:(p.x_half,p.z_half,p.height) for k,p in LEGACY_PROFILES.items()},**EXPECTED}
        for a,(x,z,h) in dims.items():
            for b,(bx,bz,bh) in dims.items():
                if a not in EXPECTED and b not in EXPECTED: continue
                for pos,rot,result,contacts in (
                    ((bx-x,-bh,bz-z),YAWS[0],"pass",min(x,bx)*min(z,bz)//100),
                    ((bz-x,-bh,bx-z),YAWS[1],"pass",min(x,bz)*min(z,bx)//100),
                    ((bx-x,-bh-8,bz-z),YAWS[0],"fail",0),
                    ((bx-x,-bh+4,bz-z),YAWS[0],"fail",0)):
                    nodes=[PhysicalPart(("a",),a,Pose()),PhysicalPart(("b",),b,Pose(pos,rot))]
                    r=analyze(nodes)
                    self.assertEqual(r["result"],result,(a,b,pos,r["findings"]))
                    self.assertEqual(sum(len(e["centres_ldu"]) for e in r["edges"]),contacts)
        for k in EXPECTED:
            for pos,rot in (((10,-8,0),YAWS[0]),((0,-8,0),(1,0,0,0,0,-1,0,1,0))):
                r=analyze([PhysicalPart(("a",),k,Pose()),PhysicalPart(("b",),k,Pose(pos,rot))])
                self.assertEqual(r["result"],"partial")
    def test_catalog_binding_and_sequence(self):
        m=json.loads((ROOT/"schemas/examples/simple-table.valid.json").read_text())
        p=m["submodels"][0]["parts"][0]; p["ldraw_part"]="11212.dat"
        q=copy.deepcopy(p);q["instance_id"]="p002";q["placement"]["position"]["y"]=-8
        m["submodels"][0]["parts"].append(q);m["submodels"][0]["build_steps"]=[["p001"],["p002"]]
        for kind,fp in (("fixture",SHADOW_CATALOG_FINGERPRINT),("official_release","wrong")):
            with self.assertRaises(ValueError):
                diagnose(m,{"source":{"kind":kind,"fingerprint":fp}})
        catalog=json.loads((ROOT/"catalog/catalog.json").read_text())
        if catalog["source"]["kind"]=="official_release":
            r=validate_model(m,load_schema(ROOT),catalog)
            self.assertEqual(r["result"],"pass",r)
            self.assertEqual(r["checks"]["sequence_connectivity"],"passed")
            q["placement"]["position"]["y"]=-4
            self.assertEqual(validate_model(m,load_schema(ROOT),catalog)["result"],"fail")
if __name__=="__main__": unittest.main()
