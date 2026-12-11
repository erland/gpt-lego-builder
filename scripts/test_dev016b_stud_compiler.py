#!/usr/bin/env python3
"""Independent synthetic checks for DEV-016B1, no pyldraw3 dependency."""
import unittest
from connection_profiles import Profile
from dev016b_stud_compiler import dimensions_from_plain_name, strict_shadow_grid, graph_oracles

class CompilerTests(unittest.TestCase):
    def test_plain_dimensions_only(self):
        self.assertEqual(dimensions_from_plain_name("Brick 2 x 4",((-40,-4,-20),(40,24,20))),(40,20,24))
        self.assertEqual(dimensions_from_plain_name("Plate 1 x 2",((-20,-4,-10),(20,8,10))),(20,10,8))
        for name,bounds in [("Brick 2 x 4 with Pin",((-40,-4,-20),(40,24,20))),
                            ("Brick 2 x 4",((-40,-4,-20),(40,8,20))),
                            ("Brick 2 x 4",((-40,-4,-20),(50,24,20))),
                            ("Tile 2 x 4",((-40,0,-20),(40,8,20)))]:
            self.assertIsNone(dimensions_from_plain_name(name,bounds))
    def test_grid_fail_closed(self):
        p=Profile("synthetic.dat",20,20,8,"test","test")
        rows=[]
        for gender,points in (("M",p.top_centres),("F",p.seating_centres)):
            for position in points:
                rows.append(dict(gender=gender,sections=[["R",6,4]],caps="one",center=False,
                                 slide=False,group="",rotation=[1,0,0,0,1,0,0,0,1],position=position))
        self.assertTrue(strict_shadow_grid(p,rows,set()))
        self.assertFalse(strict_shadow_grid(p,rows[:-1],set()))
        self.assertFalse(strict_shadow_grid(p,rows,{"unresolved include"}))
        rows[0]["sections"]=[["R",6,3]]
        self.assertFalse(strict_shadow_grid(p,rows,set()))
    def test_graph_family(self):
        for x,z,h in ((10,10,8),(20,10,24),(40,20,24),(80,40,8)):
            self.assertEqual(graph_oracles(Profile("synthetic.dat",x,z,h,"test","test")),7)

if __name__=="__main__":
    unittest.main()
