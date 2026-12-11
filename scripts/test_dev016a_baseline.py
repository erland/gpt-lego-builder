#!/usr/bin/env python3
"""Tests of conservative audit classifications and source inventory denominators."""
import gzip
import tempfile
import unittest
from pathlib import Path
from dev016a_baseline import BASKET, summarize, inventories
from dev016a_normalize import identity_alias, plain_name, digest, PATTERN
from dev016a_expand_inventory import expand

class BaselineTests(unittest.TestCase):
    def test_conservative_alias_and_name_policy(self):
        target={"3001.dat":{}}
        self.assertEqual(identity_alias("0 = Alias\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat",target),"3001.dat")
        self.assertIsNone(identity_alias("1 16 0 0 1 1 0 0 0 1 0 0 0 1 3001.dat",target))
        self.assertIsNone(identity_alias("1 16 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\n3 16 0 0 0 1 0 0 0 1 0",target))
        self.assertEqual(plain_name("Plate  4 x 2"),("plate",2,4))
        self.assertIsNone(plain_name("Plate 2 x 4 with Clip"))
        self.assertEqual(PATTERN.fullmatch("3001p01.dat")[1],"3001")
        self.assertIsNone(PATTERN.fullmatch("3001c01.dat"))
        self.assertEqual(digest({"b":1,"a":2}),digest({"a":2,"b":1}))
    def test_partial_not_candidate(self):
        self.assertEqual(summarize([], {"unknown meta"})["reader_status"], "partial")
        self.assertEqual(summarize([], set())["reader_status"], "no_data")
    def test_candidate_not_verification(self):
        feature={"gender":"M","sections":[["R",6,4]],"caps":"one","center":False,
                 "slide":False,"group":"","rotation":[1,0,0,0,1,0,0,0,1],
                 "position":[0,0,0]}
        self.assertEqual(summarize([feature],set())["reader_status"],"candidate")
        self.assertEqual(summarize([feature],{"unsupported"})["reader_status"],"partial")
        self.assertEqual(summarize([feature],set())["standard_male_centres"],1)
    def test_expanded_inventory_partition(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            def put(name,value):
                with gzip.open(directory/(name+".csv.gz"),"wt") as f:
                    f.write(value)
            ids={k:i+1 for i,k in enumerate(BASKET)}
            put("inventories","id,version,set_num\n"+"".join(f"{i},1,{k}\n" for k,i in ids.items())+"999,1,fig-1\n")
            put("inventory_parts","inventory_id,part_num,color_id,quantity,is_spare\n"+"".join(f"{i},3001,4,2,f\n{i},unknown,4,3,f\n{i},3001,4,1,t\n" for i in ids.values())+"999,3001,4,1,f\n")
            put("inventory_minifigs","inventory_id,fig_num,quantity\n"+"".join(f"{i},fig-1,2\n" for i in ids.values()))
            put("inventory_sets","inventory_id,set_num,quantity\n")
            put("parts","part_num,name\n3001,Brick 2 x 4\nunknown,Unknown\n")
            put("sets","set_num,num_parts\n"+"".join(f"{k},7\n" for k in ids))
            report=expand(directory,{"active_profile_ids":["3001.dat"],"parts":{"3001.dat":{"reader_status":"candidate"}}},{"parts":{"3001.dat":{"description":"Brick 2 x 4"}}})
            for row in report["sets"].values():
                c=row["counts"]
                self.assertEqual(c["reported_nonspare_units"],7)
                self.assertEqual(c["exact_id_mapped_units"],4)
                self.assertEqual(c["exact_id_candidate_units"],4)
                self.assertEqual(c["unmapped_exact_id_units"],3)
                self.assertEqual(c["verified_plain_design_units"],4)
                self.assertEqual(c["spare_units"],1)
    def test_inventory_preserves_unmapped_and_spares(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            def put(name,value):
                with gzip.open(directory/(name+".csv.gz"),"wt") as f:
                    f.write(value)
            ids={k:i+1 for i,k in enumerate(BASKET)}
            put("inventories","id,version,set_num\n"+"".join(f"{i},1,{k}\n" for k,i in ids.items()))
            put("inventory_parts","inventory_id,part_num,color_id,quantity,is_spare\n"+
                "".join(f"{i},3001,4,2,f\n{i},unknown,4,3,f\n{i},3001,4,1,t\n" for i in ids.values()))
            put("inventory_minifigs","inventory_id,fig_num,quantity\n"+"".join(f"{i},fig-1,1\n" for i in ids.values()))
            put("inventory_sets","inventory_id,set_num,quantity\n")
            value=inventories(directory,{"parts":{"3001.dat":{"production_profile":True}}})
            for row in value["sets"].values():
                self.assertEqual(row["reported_nonspare_part_units"],5)
                self.assertEqual(row["reported_spare_part_units"],1)
                self.assertEqual(row["exact_id_active_profile_candidate_units"],2)
                self.assertEqual(row["separate_minifig_units"],1)
                self.assertIsNone(row["verified_usable_units"])

if __name__=="__main__":
    unittest.main()
