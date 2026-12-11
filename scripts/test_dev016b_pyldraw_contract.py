#!/usr/bin/env python3
"""Actual pinned pyldraw3 integration contract, run only in research CI."""
import unittest
from ldraw.connection_metadata import parse_ldcad_commands
from dev016b_stud_compiler import feature_record
from dev016b_oriented_seats import male_centres, authored_receivers
from connection_profiles import IDENTITY

class ActualMetadataTests(unittest.TestCase):
    def test_authored_ldcad_axis_contract(self):
        report=parse_ldcad_commands("test",[
            "SNAP_CYL [id=studC] [gender=M] [caps=one] [secs=R 6 4]",
            "SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0]",
        ])
        self.assertEqual(report.invalid_record_count,0)
        self.assertEqual(report.unsupported_record_count,0)
        rows=[feature_record(f) for f in report.features]
        male=next(f for f in rows if f["role"]=="male")
        female=next(f for f in rows if f["role"]=="female")
        self.assertEqual(male["axis"],(0,-1,0))
        self.assertEqual(female["axis"],(0,-1,0))
        self.assertFalse(male["centered"])
        b=((-10,-4,-10),(10,8,10))
        self.assertEqual(male_centres(b,[],[male],[((0,0,0),(0,-1,0))]),([(0,0,0)],[]))
        self.assertEqual(len(authored_receivers(b,[female])),1)
    def test_authored_oriented_ldcad_axis(self):
        report=parse_ldcad_commands("test",[
            "SNAP_CYL [id=studC] [gender=M] [caps=one] [secs=R 6 4] [ori=0 -1 0 1 0 0 0 0 1]",
        ])
        self.assertEqual(report.invalid_record_count,0)
        f=feature_record(report.features[0])
        self.assertEqual(f["axis"],(1,0,0))
if __name__=="__main__":
    unittest.main()
