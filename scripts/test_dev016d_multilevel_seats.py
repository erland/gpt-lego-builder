#!/usr/bin/env python3
"""D1B2A: nominal multi-level graph, exact source cover and export gate."""
import copy,json,tempfile,unittest
from pathlib import Path
from connection_profiles import Pose,YAWS,part_support,load_level_profiles
from assembly_graph import PhysicalPart,analyze
from dev016d_multilevel_seats import verify_cover,derive_boxes
from model_validation import load_schema,validate_model
ROOT=Path(__file__).resolve().parents[1]

class Multilevel(unittest.TestCase):
    def nodes(self,kind,spacer="3023.dat",yaw=YAWS[0],plate=(0,-8,10),slope=None):
        x=-10 if kind=="11477.dat" else 0
        if slope is None: slope=(x,0,0)
        frame=Pose(rotation=yaw)
        return [PhysicalPart(("base",),"3022.dat",Pose(rotation=yaw)),
                PhysicalPart(("spacer",),spacer,Pose(frame.point(plate),yaw)),
                PhysicalPart(("slope",),kind,Pose(frame.point(slope),yaw))]
    def test_exact_three_part_connections(self):
        for kind,n in (("11477.dat",1),("15068.dat",2)):
            for spacer in ("3023.dat","3023b.dat"):
                for yaw in YAWS:
                    r=analyze(self.nodes(kind,spacer,yaw))
                    self.assertEqual(r["result"],"pass",r)
                    self.assertEqual(len(r["edges"]),3,r)
                    edges=[e for e in r["edges"] if ["slope"] in (e["a"],e["b"])]
                    self.assertEqual(len(edges),2)
                    self.assertEqual({p[1] for e in edges for p in e["centres_ldu"]},{0,-8})
                    self.assertTrue(all(len(e["centres_ldu"])==n for e in edges))
                    self.assertFalse(r["body_overlaps"])
            self.assertEqual(part_support(kind)["seating_planes_ldu"],[-8,0])
        self.assertEqual(part_support("3023.dat")["canonical_part_id"],"3023b.dat")
        self.assertEqual(part_support("3023a.dat")["kind"],"standard_stud_oriented_supplier")
        self.assertFalse(part_support("3023a.dat")["oriented_bottom_seats_ldu"])
    def test_wrong_height_collision_duplicate(self):
        for kind in ("11477.dat","15068.dat"):
            x=-10 if kind=="11477.dat" else 0
            for kwargs in ({"plate":(0,-8,-10)},{"plate":(0,-16,10)},
                           {"plate":(0,-6,10)},{"slope":(x,2,0)},
                           {"slope":(x+10,0,0)},{"slope":(x,-8,0)}):
                self.assertNotEqual(analyze(self.nodes(kind,**kwargs))["result"],"pass",kwargs)
            a=self.nodes(kind); a.append(PhysicalPart(("duplicate",),a[-1].part_id,a[-1].pose))
            self.assertEqual(analyze(a)["result"],"fail")
    def test_cover_is_all_surfaces_not_global_waiver(self):
        boxes=[((-10,-16,-20),(10,-8,20)),((-10,-8,-20),(10,0,0))]
        mesh=[((-10,-16,-20),(10,-16,20),(10,-8,20)),
              ((-10,-8,-20),(10,0,-20),(10,-8,0)),
              ((-10,-8,20),(10,-8,20),(0,-8,0))]
        self.assertTrue(verify_cover(mesh,boxes))
        self.assertFalse(verify_cover(mesh+[((-1,-9,10),(1,-7,10),(1,-7,11))],boxes))
        self.assertFalse(verify_cover(mesh+[((-1,-7,10),(1,-7,10),(0,-7,11))],boxes))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"catalog/verified-stud-profiles.json";p.parent.mkdir()
            d=json.loads((ROOT/"catalog/verified-stud-profiles.json").read_text())
            d["multilevel_profiles"]["receivers"]["11477.dat"]["boxes"][1][1][2]=-8
            p.write_text(json.dumps(d))
            with self.assertRaises(ValueError): load_level_profiles(Path(td))
    def test_real_sequence_model(self):
        catalog=json.loads((ROOT/"catalog/catalog.json").read_text())
        if catalog["source"]["kind"]!="official_release": return
        for kind,x,spacer in (("11477.dat",-10,"3023.dat"),("15068.dat",0,"3023b.dat")):
            m=json.loads((ROOT/"schemas/examples/simple-table.valid.json").read_text())
            sm=m["submodels"][0];p=sm["parts"][0];p["ldraw_part"]="3022.dat"
            q=copy.deepcopy(p);q.update(instance_id="p002",ldraw_part=spacer)
            q["placement"]["position"].update(x=0,y=-8,z=10)
            s=copy.deepcopy(p);s.update(instance_id="p003",ldraw_part=kind)
            s["placement"]["position"].update(x=x,y=0,z=0)
            sm["parts"].extend((q,s));sm["build_steps"]=[["p001"],["p002"],["p003"]]
            r=validate_model(m,load_schema(ROOT),catalog)
            self.assertEqual(r["result"],"pass",r)
            self.assertEqual(r["checks"]["sequence_connectivity"],"passed")
            self.assertEqual(len(r["buildability"]["edges"]),3)
            q["placement"]["position"]["z"]=-10
            self.assertEqual(validate_model(m,load_schema(ROOT),catalog)["result"],"fail")
if __name__=="__main__": unittest.main()
