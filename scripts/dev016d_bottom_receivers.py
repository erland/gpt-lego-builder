#!/usr/bin/env python3
"""Project historical B2A scoped evidence into a compact receiver index.
No new profile is automatically activated. CI compares active subset exactly.
"""
import argparse
import json
from pathlib import Path
from dev016a_normalize import digest
from dev016a_baseline import require,write_json
from connection_profiles import B2A_RECORD_SHA256, RECEIVER_PROFILES, TOL

ROOT=Path(__file__).resolve().parents[1]
def project(result,expected):
    require(digest(result)==B2A_RECORD_SHA256==expected["record_sha256"],"B2A historical evidence drift")
    records=result["records"]
    ids=sorted(k for k,v in records.items() if v["status"]=="experimental_bottom_witness")
    require(ids==expected["experimental_witness_ids"],"B2A historical witness ID drift")
    out,rejected={},{}
    for k in ids:
        r=records[k]
        require(r["coverage"]=="complete" and r["geometry_complete"] and not r["shadow_issues"]
                and not r["unmatched_bottom_seats"] and not r["intruding_core_seats"]
                and r["bottom_seat_candidates"]==r["clear_core_seats"] and bool(r["witnesses"]),"Incomplete B2A proof "+k)
        lo,hi=r["bounds"]
        seats=sorted(s["position"] for s in r["clear_core_seats"])
        if (not all(-320<=lo[i]<hi[i]<=320 for i in range(3)) or not seats or len(seats)>256
                or len({tuple(p) for p in seats})!=len(seats)
                or any(abs(p[1]-hi[1])>TOL or any(p[i]-6<lo[i]-TOL or p[i]+6>hi[i]+TOL for i in (0,2)) for p in seats)):
            rejected[k]="outside_conservative_runtime_bounds_or_seat_margin"
            continue
        out[k]={"bounds":r["bounds"],"seats":seats}
    require(set(RECEIVER_PROFILES)<=set(out),"Active receiver missing")
    for k,p in RECEIVER_PROFILES.items():
        require(out[k]==json.loads(json.dumps({"bounds":p.bounds,"seats":p.seats})),"Active receiver source mismatch "+k)
    return {"source_record_sha256":B2A_RECORD_SHA256,"scope":"candidate_only_full_body_bottom_receiver","profiles":out,
            "rejected":rejected,"active_ids":sorted(RECEIVER_PROFILES)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--research",type=Path,required=True)
    a=p.parse_args()
    result=json.loads((a.research/"bottom-seat-evidence.json").read_text())
    expected=json.loads((ROOT/"docs/evidence/dev016b-final-results.json").read_text())["b2a"]
    out=project(result,expected)
    write_json(a.research/"d1b1-bottom-receiver-candidates.json",out)
    print("DEV016D1B1_PROJECTION "+json.dumps({**out,"candidate_profile_sha256":digest(out["profiles"])},sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
