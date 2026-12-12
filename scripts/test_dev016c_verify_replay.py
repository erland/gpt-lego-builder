#!/usr/bin/env python3
import unittest
from dev016c_verify_replay import ids_from_pairs, inventory, preserve_focused, FAMILIES, classify

class AggregateTests(unittest.TestCase):
    def test_exact_id_union_not_sum(self):
        stud={"a.dat","b.dat"}
        mech={"b.dat","c.dat"}
        strict=stud|mech
        snapshot={"sets":{"s":{"expanded_rows":[["A","0",2,False],["b","0",3,False],
                                                    ["c","0",4,False],["d","0",5,False],["c","0",100,True]]}}}
        sets={"stud":stud,"mechanical":mech,"strict_union":strict,"mechanical_increment":mech-stud,
              "any_candidate_union":strict|{"d.dat"},"elastic_fit_unverified_only":{"d.dat"}}
        total,per,gaps=inventory(snapshot,sets)
        self.assertEqual(total["nonspare_units"],14)
        self.assertEqual(total["strict_union"],9)
        self.assertEqual(total["mechanical_increment"],4)
        self.assertEqual(total["any_candidate_union"],14)
        self.assertEqual(gaps,{"d.dat":5})
        self.assertEqual(total,per["s"])
        self.assertEqual(ids_from_pairs([{"a":"x","b":"y"},{"a":"y","b":"z"}],("a","b")),{"x","y","z"})
        self.assertEqual(classify("d.dat",sets,{},{}),"weaker_candidate_only")
        self.assertEqual(classify("missing.dat",sets,{},{}),"no_exact_catalog_id")
    def test_full_scope_preserves_actual_pairs(self):
        f={k:{spec[1]:[{"example":k}]} for k,spec in FAMILIES.items()}
        f["c1"]["records"]={"a.dat":{"status":"mechanical_candidate"}}
        f["c3a"]["conditional_friction_pairs"]=[{"example":"friction"}]
        full={k:{**v,spec[1]:v[spec[1]]+[{"new":k}]} for k,spec in FAMILIES.items() for v in [f[k]]}
        full["c1"]["records"]={**f["c1"]["records"],"b.dat":{"status":"no_mechanical_features"}}
        self.assertEqual(preserve_focused(f,full)["c2"],1)
        full["c2"]["pairs"]=[{"example":"changed"}]
        with self.assertRaises(ValueError): preserve_focused(f,full)
if __name__=="__main__":
    unittest.main()
