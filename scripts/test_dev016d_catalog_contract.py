#!/usr/bin/env python3
import unittest
from dev016d_catalog_contract import select_sample,cases
from assembly_graph import PhysicalPart,analyze
from connection_profiles import Pose
class ContractTests(unittest.TestCase):
    def test_selection_not_hardcoded(self):
        normal={k:{"normalized_class":"physical_part_candidate","normalized_id":k,"category":c}
                for k,c in (("a.dat","one"),("b.dat","one"),("c.dat","two"),("d.dat","two"))}
        snapshot={"sets":{"x":{"expanded_rows":[["b","0",9,False],["d","0",2,False],["a","0",99,True]]}}}
        self.assertEqual(select_sample(normal,snapshot,normal,limit=1),["a.dat","b.dat","c.dat"])
        normal["e.dat"]={"normalized_class":"physical_part_candidate","normalized_id":"e.dat","category":"three"}
        self.assertIn("e.dat",select_sample(normal,snapshot,normal,limit=1))
    def test_positive_and_negative_runtime_oracles(self):
        for name,(nodes,expected) in cases().items():
            r=analyze([PhysicalPart((str(i),),k,Pose(p,o)) for i,(k,p,o) in enumerate(nodes)])
            self.assertEqual(r["result"]=="pass",expected,(name,r))
if __name__=="__main__": unittest.main()
