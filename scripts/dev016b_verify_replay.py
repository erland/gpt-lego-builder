#!/usr/bin/env python3
"""Check historical B1/B2A evidence and aggregate deduplicated scoped witnesses.

Exact-ID inventory counts are potential only, not verified cross-library
mappings or evidence of complete model export. No production activation.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from dev016a_baseline import require, write_json
from dev016a_normalize import digest

ROOT=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads(path.read_text())

def baseline(research):
    hist=read(ROOT/"docs/evidence/dev016b-b1-results.json")
    old_a=read(ROOT/"docs/evidence/dev016b-b2a-results.json")
    b1=read(research/"summary.json")
    b2a=read(research/"bottom-seat-summary.json")
    for key in ("index_sha256","raw_ids","extracted_roots","status_counts","experimental_verified_rectangular_ids","graph_oracles"):
        require(b1[key]==hist[key],"B1 replay drift: "+key)
    require(b2a["record_sha256"]==old_a["record_sha256"],"B2A replay drift")
    require(digest(read(research/"experimental-stud-index.json"))==b1["index_sha256"],"B1 index hash invalid")
    print("DEV016B_REPLAY "+json.dumps({"b1_index_sha256":b1["index_sha256"],"b2a_record_sha256":b2a["record_sha256"],"result":"pass"},sort_keys=True))
    return b1,b2a

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("baseline","aggregate"),required=True)
    p.add_argument("--research",type=Path,required=True)
    a=p.parse_args()
    b1,b2a=baseline(a.research)
    if a.mode=="baseline":
        return
    b2=read(a.research/"oriented-seat-summary.json")
    data=read(a.research/"oriented-seat-evidence.json")
    require(digest(data)==b2["record_sha256"],"Oriented evidence hash invalid")
    require(b2["scope"]=="catalog_stud_candidates","Full candidate sweep required")
    require(len(data["records"])==b2["selected_ids"],"Oriented count mismatch")
    old=read(ROOT/"docs/evidence/dev016b-b2c-results.json")
    require(set(old["strict_independent_witness_ids"])<=set(b2["strict_independent_witness_ids"]),"Existing independent witnesses regressed")
    probe=read(a.research/"oriented-seat-probe-evidence.json")
    for key,record in probe["records"].items():
        require(record==data["records"][key],"Reference probe/full repeat mismatch: "+key)
    snapshot=read(ROOT/"docs/evidence/dev016a-inventory-snapshot.json")
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"Inventory snapshot drift")
    strict=set(b1["experimental_verified_rectangular_ids"])|set(b2a["experimental_witness_ids"])|set(b2["strict_independent_witness_ids"])
    any_ids=strict|set(b2["experimental_witness_ids"])
    # Set membership unions avoid double counting multiple faces/compilers.
    sets={}
    total=Counter()
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for number,color,qty,spare in row["expanded_rows"]:
            if spare:
                continue
            ident=number.lower()+".dat"
            c["nonspare_units"]+=qty
            c["strict_exact_id_candidate_units"]+=qty*int(ident in strict)
            c["any_exact_id_candidate_units"]+=qty*int(ident in any_ids)
        total.update(c)
        sets[owner]=dict(c)
    require(total["nonspare_units"]==11899,"Frozen total mismatch")
    out={"scope":"experimental exact-ID opportunity; not verified usable coverage",
         "raw_catalog_ids":b1["raw_ids"],"normalized_physical_roots":b1["extracted_roots"],
         "oriented_candidate_ids":b2["selected_ids"],"strict_union_ids":len(strict),"any_union_ids":len(any_ids),
         "weaker_only_ids":len(any_ids-strict),"strict_union_percent_of_physical_roots":round(100*len(strict)/b1["extracted_roots"],4),
         "inventory":dict(total),"sets":sets,"b1_index_sha256":b1["index_sha256"],
         "b2a_record_sha256":b2a["record_sha256"],"oriented_record_sha256":b2["record_sha256"],
         "side_male_ids":len(b2["side_male_witness_ids"]),"probe_full_repeat":"pass",
         "production_profiles_added":0,"full_oriented_repeat":"not_run"}
    write_json(a.research/"aggregate-stud-coverage.json",out)
    print("DEV016B_AGGREGATE "+json.dumps(out,sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
