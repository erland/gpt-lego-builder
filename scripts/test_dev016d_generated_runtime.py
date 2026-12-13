#!/usr/bin/env python3
"""D2A mass activation: all generated planes through the DEFAULT graph.

Source proof is archived and focused source replay is independent. These are
nominal regression cases, not claims about every possible use of a part.
"""
import json,tempfile,unittest
from pathlib import Path
from connection_profiles import (GENERATED_RECEIVERS,ACTIVE_PART_IDS,SOURCE_BOUND_PARTS,
    GENERATED_RECEIVER_SHA256,load_generated_receivers,place,part_support,Pose,YAWS)
from dev016d_receiver_compiler import prove_planes
from assembly_graph import PhysicalPart,analyze
from buildability_diagnostics import diagnose

ROOT=Path(__file__).resolve().parents[1]
class GeneratedRuntime(unittest.TestCase):
    def test_partition_and_tamper(self):
        self.assertEqual(len(GENERATED_RECEIVERS),678)
        self.assertEqual(len(ACTIVE_PART_IDS),2269)
        self.assertTrue(set(GENERATED_RECEIVERS)<=SOURCE_BOUND_PARTS)
        self.assertEqual(sum(len({s[1] for s in p.seats})>1 for p in GENERATED_RECEIVERS.values()),29)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"catalog/verified-stud-profiles.json";p.parent.mkdir()
            d=json.loads((ROOT/"catalog/verified-stud-profiles.json").read_text())
            k=next(iter(GENERATED_RECEIVERS))
            d["generated_receiver_index"]["profiles"][k]["seats"][0][0]+=1
            p.write_text(json.dumps(d))
            with self.assertRaises(ValueError): load_generated_receivers(Path(td))
    def test_all_generated_profiles_default_graph(self):
        count=0
        for ident,p in GENERATED_RECEIVERS.items():
            support=part_support(ident)
            self.assertEqual(support["kind"],"standard_stud_bottom_receiver_only")
            self.assertEqual(support["evidence"],"D2A generated and replayed index")
            self.assertFalse(place(ident,Pose()).top)
            self.assertIsNone(place(ident,Pose(rotation=(1,0,0,0,-1,0,0,0,-1))))
            for w in prove_planes(ident,p):
                pos=tuple(w["lower_position"]); yaw=tuple(w["lower_rotation"])
                base=PhysicalPart(("base",),w["lower"],Pose(pos,yaw))
                receiver=PhysicalPart(("receiver",),ident,Pose())
                r=analyze([base,receiver])
                self.assertEqual(r["result"],"pass",ident)
                self.assertEqual(r["edges"][0]["centres_ldu"],w["centres"],ident)
                gap=PhysicalPart(("base",),base.part_id,Pose((pos[0],max(b[1][1] for b in p.boxes)+32,pos[2]),yaw))
                penetration=PhysicalPart(("base",),base.part_id,Pose((pos[0],pos[1]-2,pos[2]),yaw))
                self.assertEqual(analyze([gap,receiver])["result"],"fail",ident)
                self.assertTrue(analyze([penetration,receiver])["body_overlaps"],ident)
                self.assertTrue(analyze([base,receiver,PhysicalPart(("duplicate",),ident,Pose())])["body_overlaps"],ident)
                count+=1
        self.assertEqual(count,710)
        print("DEV016D2A_RUNTIME_PASS "+json.dumps({"active_exact_ids":len(ACTIVE_PART_IDS),
                  "generated_profiles":len(GENERATED_RECEIVERS),"plane_witnesses":count,
                  "index_sha256":GENERATED_RECEIVER_SHA256},sort_keys=True))
    def test_generated_scope_catalog_binding(self):
        m=json.loads((ROOT/"schemas/examples/simple-table.valid.json").read_text())
        m["submodels"][0]["parts"][0]["ldraw_part"]="3070b.dat"
        for cat in ({"source":{"kind":"fixture","fingerprint":"unknown"}},
                    {"source":{"kind":"official_release","fingerprint":"wrong"}}):
            with self.assertRaises(ValueError): diagnose(m,cat)
        self.assertEqual(part_support("2780.dat")["status"],"unsupported")
if __name__=="__main__": unittest.main()
