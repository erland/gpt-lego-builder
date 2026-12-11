#!/usr/bin/env python3
"""Check the frozen DEV-016A measurement basket without downloading mutable CSVs."""
import argparse
from collections import Counter
import json
from pathlib import Path
from dev016a_baseline import BASKET, require, write_json
from dev016a_normalize import digest, plain_name

def verify(snapshot, baseline, catalog):
    require(snapshot["format"]==1, "Unknown frozen format")
    require(snapshot["catalog_fingerprint"]==baseline["catalog_fingerprint"],"Catalog fingerprint drift")
    require(snapshot["normalization_mapping_sha256"]==baseline["normalization"]["mapping_sha256"],"Normalization mapping drift")
    sets=snapshot["sets"]
    mapping=snapshot["verified_plain_mappings"]
    require(set(sets)==set(BASKET),"Frozen set basket drift")
    require(digest(sets)==snapshot["snapshot_sha256"],"Frozen snapshot hash mismatch")
    require(digest(mapping)==snapshot["verified_mapping_sha256"],"Frozen independent mapping hash mismatch")
    for number,record in mapping.items():
        ident=record["ldraw"]
        require(number.isdigit() and ident==number+".dat" and ident in baseline["parts"],"Invalid reviewed ID mapping")
        require(plain_name(record["rebrickable_name"])==plain_name(catalog["parts"][ident]["description"]) and plain_name(record["rebrickable_name"]) is not None,"Independent name mapping mismatch")
        require(list(plain_name(record["rebrickable_name"])[1:])==record["dimensions_studs"],"Mapping dimensions mismatch")
    active=set(baseline["active_profile_ids"])
    records=baseline["parts"]
    totals=Counter()
    measured={}
    for owner,row in sets.items():
        require((row["theme"],row["split"])==BASKET[owner],"Theme/split drift")
        counts=Counter()
        for number,color,qty,spare in row["expanded_rows"]:
            require(type(qty) is int and qty>0 and type(spare) is bool,"Invalid frozen inventory row")
            if spare:
                counts["spare_units"]+=qty
                continue
            counts["reported_nonspare_units"]+=qty
            ident=number.lower()+".dat"
            if ident in records:
                counts["exact_id_mapped_units"]+=qty
                counts["exact_id_"+records[ident]["reader_status"]+"_units"]+=qty
                counts["exact_id_active_candidate_units"]+=qty*int(ident in active)
            else:
                counts["unmapped_exact_id_units"]+=qty
            verified=number in mapping and mapping[number]["ldraw"] in active
            counts["verified_plain_design_units" if verified else "not_yet_verified_units"]+=qty
        counts["unresolved_container_units"]=sum(row["unresolved_containers"].values())
        require(counts["exact_id_mapped_units"]==sum(counts["exact_id_"+k+"_units"] for k in ("candidate","partial","no_data")),"Mapped status partition mismatch")
        require(counts["reported_nonspare_units"]==counts["exact_id_mapped_units"]+counts["unmapped_exact_id_units"],"Inventory partition mismatch")
        require(counts["reported_nonspare_units"]==counts["verified_plain_design_units"]+counts["not_yet_verified_units"],"Verification partition mismatch")
        original=Counter(snapshot["baseline_per_set"][owner]["counts"])
        for k in ("reported_nonspare_units","spare_units","unresolved_container_units"):
            require(counts[k]==original[k],"Frozen denominator drift")
        require(snapshot["baseline_per_set"][owner]["source_set_reported_num_parts"]==counts["reported_nonspare_units"],"Expanded set count disagrees with source")
        totals.update(counts)
        measured[owner]=dict(counts)
    # The source snapshot is frozen; future evidence may change numerator.
    require(totals["reported_nonspare_units"]==snapshot["baseline_counts"]["reported_nonspare_units"],"Frozen total drift")
    # Same production baseline and reader counts must reproduce the archived baseline.
    if active==set(snapshot["baseline_active_ids"]) and baseline["reader_status_counts"]==snapshot["baseline_reader_status_counts"]:
        require(totals==Counter(snapshot["baseline_counts"]),"Historical baseline count mismatch")
        for owner,counts in measured.items():
            require(Counter(counts)==Counter(snapshot["baseline_per_set"][owner]["counts"]),"Historical set count mismatch")
    return {"scope":"frozen inventory rows; verified plain-design baseline, no automatic approval of aliases or assemblies",
            "snapshot_sha256":snapshot["snapshot_sha256"],"mapping_sha256":snapshot["verified_mapping_sha256"],
            "counts":dict(totals),"sets":measured,"verified_plain_design_unit_percent":round(100*totals["verified_plain_design_units"]/(totals["reported_nonspare_units"]+totals["unresolved_container_units"]),4)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot","baseline","catalog","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    data=verify(json.loads(a.snapshot.read_text()),json.loads(a.baseline.read_text()),json.loads(a.catalog.read_text()))
    write_json(a.output,data)
    print("DEV016A_FROZEN_VERIFIED "+json.dumps(data,sort_keys=True))
if __name__=="__main__":
    main()
