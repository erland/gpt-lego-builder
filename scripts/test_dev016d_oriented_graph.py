#!/usr/bin/env python3
"""D2B2: shared graph, not the D2B1 pair oracle."""
import unittest
from connection_profiles import Pose, IDENTITY, compile_supplier, ACTIVE_PART_IDS, apply, multiply
from assembly_graph import PhysicalPart, analyze

SIDE=(1,0,0,0,0,1,0,-1,0)
INV=(1,0,0,0,0,-1,0,1,0)
PART="research-only.dat"
# Synthetic rectangular body with top and -Z studs.
FACES=(
    {"frame":IDENTITY,"body":((-20,0,-24),(20,20,10)),"studs":((-10,0,0),(10,0,0))},
    {"frame":SIDE,"body":((-20,-20,-20),(20,10,4)),"studs":((-10,-20,-10),(10,-20,-10))},
)
def node(name,part,position=(0,0,0),rotation=IDENTITY):
    return PhysicalPart((name,),part,Pose(position,rotation))

class OrientedGraph(unittest.TestCase):
    def setUp(self):
        # SIDE maps local z to face y: -Z is outward. Face z=-local y.
        self.index={PART:compile_supplier(PART,FACES)}
        self.s=node("supplier",PART)
        self.top=node("top","3070b.dat",(-10,-8,0))
        self.side=node("side","3070b.dat",(-10,10,-28),INV)
    def graph(self,*parts):
        return analyze(parts,research_suppliers=self.index)
    def test_two_faces_and_global_rotation(self):
        parts=(self.s,self.top,self.side)
        r=self.graph(*parts)
        self.assertEqual(r["result"],"pass",r)
        self.assertEqual(len(r["edges"]),2)
        for global_rotation in (SIDE,INV):
            transformed=[node(p.path[0],p.part_id,apply(global_rotation,p.pose.position),multiply(global_rotation,p.pose.rotation)) for p in parts]
            self.assertEqual(self.graph(*transformed)["result"],"pass")
    def test_gap_collision_wrong_axis_and_duplicate(self):
        self.assertEqual(self.graph(self.s,node("gap","3070b.dat",(-10,-10,0)))["result"],"fail")
        self.assertEqual(self.graph(self.s,node("penetration","3070b.dat",(-10,-6,0)))["checks"]["assembly_geometry"],"failed")
        self.assertNotEqual(self.graph(self.s,node("wrong","3070b.dat",(-10,10,-28)))["result"],"pass")
        self.assertEqual(self.graph(self.s,self.top,self.side,node("duplicate","3070b.dat",self.side.pose.position,INV))["checks"]["assembly_geometry"],"failed")
    def test_unmatched_stud_and_default_isolation(self):
        self.assertEqual(self.graph(self.s,node("unmatched","3069b.dat",(0,-8,5)))["checks"]["assembly_geometry"],"failed")
        self.assertNotIn(PART,ACTIVE_PART_IDS)
        self.assertEqual(analyze((self.s,self.top))["result"],"partial")
        with self.assertRaises(ValueError):
            compile_supplier(PART,(FACES[0],FACES[0]))
    def test_existing_receiver_can_be_rotated_only_offline(self):
        parts=(node("a","3022.dat"),node("b","3070b.dat",(-10,-8,-10)))
        self.assertEqual(self.graph(*parts)["result"],"pass")
        rotated=[node(p.path[0],p.part_id,apply(INV,p.pose.position),multiply(INV,p.pose.rotation)) for p in parts]
        self.assertEqual(self.graph(*rotated)["result"],"pass")
        self.assertNotEqual(analyze(rotated)["result"],"pass")

if __name__=="__main__":
    unittest.main()
