#!/usr/bin/env python3
"""Replay focused C evidence and combine full-catalog results with frozen B.

Measure exact-ID scoped opportunity only; no cross-library/alias inheritance,
physical fit, full solid collision, production validation or target approval.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from audit_shadow_sources import CATALOG_PIN, PIN, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize
from connection_profiles import PROFILES

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/"docs/evidence"
FAMILIES={
    "c1":("mechanical-wheel","pairs",("holder","rim")),
    "c2":("mechanical-centered","pairs",("holder","rim")),
    "c3a":("technic-pin","pairs",("pin","hole")),
    "c3b":("technic-axle","pairs",("axle","hole")),
    "c4a":("bar-clip","pairs",("bar","clip")),
    "c4b":("hinge","candidates",("first","second")),
}

def read(path):
    return json.loads(path.read_text())

def ids_from_pairs(pairs,keys):
    return {p[k] for p in pairs for k in keys}

def load_reports(directory):
    data,summaries={},{}
    for family,(name,key,roles) in FAMILIES.items():
        d=read(directory/(name+"-evidence.json"))
        s=read(directory/(name+"-summary.json"))
        require(digest(d)==s["record_sha256"],"invalid record hash "+family)
        require(d["catalog_fingerprint"]==CATALOG_PIN and d["shadow_commit"]==PIN,"source drift "+family)
        require(s["production_profiles_added"]==0,"unexpected production approval "+family)
        require(len(d["records"])==s["selected_ids"],"record count mismatch "+family)
        count="candidate_pair_count" if family=="c4b" else "pair_witness_count"
        require(len(d[key])==s[count],"pair count mismatch "+family)
        if family=="c4b":
            require(d["strict_verified_pair_count"]==s["strict_verified_pair_count"]==0,"unexpected hinge approval")
        else:
            require(all(p["checks"]["seated"]=="nominal_witness" for p in d[key]),"unexpected nominal status "+family)
        data[family],summaries[family]=d,s
    for family in FAMILIES:
        if family!="c1":
            require(data[family]["c1_record_sha256"]==digest(data["c1"]),"cross-run C1 evidence "+family)
    require(all(p["strict_verdict"]=="interference" and p["evidence_tier"]=="elastic_fit_unverified"
                for p in data["c3a"]["conditional_friction_pairs"]),"conditional friction promoted")
    return data,summaries

def replay(summaries):
    hashes={}
    for family,s in summaries.items():
        old=read(EVIDENCE/("dev016c-"+family+"-results.json"))
        require(s["record_sha256"]==old["record_sha256"],"focused replay drift "+family)
        hashes[family]=s["record_sha256"]
    return hashes

def preserve_focused(focused,full):
    for ident,row in focused["c1"]["records"].items():
        require(full["c1"]["records"].get(ident)==row,"C1 full/focused record drift "+ident)
    counts={}
    for family,(_,key,_) in FAMILIES.items():
        before={digest(p) for p in focused[family][key]}
        after={digest(p) for p in full[family][key]}
        require(before<=after,"full catalog lost scoped pairs "+family)
        counts[family]=len(before)
    before={digest(p) for p in focused["c3a"]["conditional_friction_pairs"]}
    after={digest(p) for p in full["c3a"]["conditional_friction_pairs"]}
    require(before<=after,"full catalog lost friction candidates")
    counts["conditional_friction"]=len(before)
    return counts

def witness_sets(b,mechanical):
    stud=set(b["b1"]["experimental_verified_rectangular_ids"])|set(b["b2a"]["experimental_witness_ids"])|set(b["b2d"]["strict_independent_witness_ids"])
    weak=set(b["b2d"]["experimental_witness_ids"])-stud
    require(len(stud)==b["aggregate"]["strict_union_ids"] and len(stud|weak)==b["aggregate"]["any_union_ids"],"historical B union mismatch")
    families={family:ids_from_pairs(mechanical[family][key],roles)
              for family,(_,key,roles) in FAMILIES.items() if family!="c4b"}
    mech=set().union(*families.values())
    friction=ids_from_pairs(mechanical["c3a"]["conditional_friction_pairs"],("pin","hole"))
    hinges=ids_from_pairs(mechanical["c4b"]["candidates"],("first","second"))
    strict=stud|mech
    return {"stud":stud,"mechanical":mech,"strict_union":strict,
            "mechanical_increment":mech-stud,"weaker_stud_only":weak-strict,
            "elastic_fit_unverified_only":friction-strict,"hinge_candidate_only":hinges-strict,
            "any_candidate_union":strict|weak|friction|hinges,
            **{family+"_nominal":ids for family,ids in families.items()}}

def inventory(snapshot,sets):
    total=Counter()
    per_set={}
    gaps=Counter()
    for owner,row in sorted(snapshot["sets"].items()):
        c=Counter({key:0 for key in sets})
        for number,color,qty,spare in row["expanded_rows"]:
            if spare: continue
            ident=number.lower()+".dat"
            c["nonspare_units"]+=qty
            for key,ids in sets.items():
                c[key]+=qty*int(ident in ids)
            if ident not in sets["strict_union"]:
                gaps[ident]+=qty
        require(c["strict_union"]==c["stud"]+c["mechanical_increment"],"inventory double count")
        total.update(c)
        per_set[owner]=dict(c)
    return dict(total),per_set,gaps

def classify(ident,sets,records,normal):
    if ident in sets["strict_union"]: return "scoped_nominal_opportunity"
    if ident in sets["any_candidate_union"]: return "weaker_candidate_only"
    if ident not in normal: return "no_exact_catalog_id"
    if ident not in records: return "not_physical_root_or_focused_reference"
    return records[ident]["status"]

def aggregate(full,summaries,focused,snapshot,catalog,geometry,b,hashes,preserved):
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"inventory drift")
    require(sha(geometry)==full["c1"]["f4_reference_source_evidence"]["geometry_sha256"],"geometry drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(geometry,catalog,{k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible})
    require(norm["mapping_sha256"]==snapshot["normalization_mapping_sha256"],"normalization drift")
    normal=norm["records"]
    roots={k for k,v in normal.items() if v["normalized_class"]=="physical_part_candidate" and v["normalized_id"]==k}
    records=full["c1"]["records"]
    require(len(roots)==b["aggregate"]["normalized_physical_roots"]==9190,"physical root denominator drift")
    require(len(normal)==b["aggregate"]["raw_catalog_ids"]==25235,"raw denominator drift")
    require(roots<=set(records)<=set(normal),"full mechanical root partition incomplete")
    sets=witness_sets(b,full)
    require(sets["any_candidate_union"]<=set(normal),"candidate outside official catalog")
    focus_sets=witness_sets(b,focused)
    require(focus_sets["strict_union"]<=sets["strict_union"],"nominal union regressed")
    total,per_set,gaps=inventory(snapshot,sets)
    ftotal,_,_=inventory(snapshot,focus_sets)
    require(total["nonspare_units"]==11899 and total["stud"]==b["aggregate"]["inventory"]["strict_exact_id_candidate_units"],"frozen B denominator/count drift")
    require(ftotal["strict_union"]==6596 and len(focus_sets["strict_union"])==2436,"historical focused B+C union drift")
    by_class=defaultdict(Counter)
    by_category=defaultdict(Counter)
    by_id={}
    for ident,row in sorted(normal.items()):
        status=classify(ident,sets,records,normal)
        by_id[ident]=status
        for c in (by_class[row["normalized_class"]],by_category[row["category"]]):
            c["raw_ids"]+=1
            c["raw_"+status]+=1
            if ident in roots:
                c["physical_roots"]+=1
                c["root_"+status]+=1
    gap_rows=[]
    for ident,qty in sorted(gaps.items(),key=lambda x:(-x[1],x[0]))[:40]:
        gap_rows.append({"exact_id":ident,"inventory_units":qty,"status":classify(ident,sets,records,normal),
                         "description":eligible.get(ident,{}).get("description"),
                         "mechanical_kinds":records.get(ident,{}).get("feature_kinds",[]),
                         "weaker_stud_candidate":ident in sets["weaker_stud_only"],
                         "elastic_fit_unverified":ident in sets["elastic_fit_unverified_only"],
                         "hinge_candidate":ident in sets["hinge_candidate_only"]})
    strict_root_ids=sets["strict_union"]&roots
    return {"scope":"experimental exact-ID opportunity; NOT verified usable coverage",
            "catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"normalization_mapping_sha256":norm["mapping_sha256"],
            "snapshot_sha256":snapshot["snapshot_sha256"],"raw_catalog_ids":len(normal),"physical_root_ids":len(roots),
            "mechanical_selected_ids":len(records),"mechanical_root_status_counts":dict(Counter(records[k]["status"] for k in roots)),
            "mechanical_all_selected_status_counts":dict(Counter(v["status"] for v in records.values())),
            "mechanical_root_kind_counts":dict(Counter(kind for k in roots if records[k]["status"]=="mechanical_candidate"
                                                          for kind in set(records[k]["feature_kinds"])&{"pin","pin_hole","axle","axle_hole","bar","clip","hinge","rim_seat","tyre_bead"})),
            "family_pair_counts":{k:len(full[k][spec[1]]) for k,spec in FAMILIES.items()},
            "strict_mechanical_pair_count":sum(len(full[k]["pairs"]) for k in FAMILIES if k!="c4b"),
            "conditional_friction_pair_count":len(full["c3a"]["conditional_friction_pairs"]),
            "strict_hinge_pair_count":0,"id_counts":{k:len(v) for k,v in sets.items()},
            "physical_root_counts":{k:len(v&roots) for k,v in sets.items()},
            "strict_physical_root_percent":round(100*len(strict_root_ids)/len(roots),4),
            "strict_inventory_percent":round(100*total["strict_union"]/total["nonspare_units"],4),
            "focused_inventory":ftotal,"inventory":total,"sets":per_set,
            "top_unresolved_exact_id_inventory_gaps":gap_rows,
            "by_normalized_class":{k:dict(v) for k,v in by_class.items()},
            "by_official_category":{k:dict(v) for k,v in by_category.items()},
            "raw_id_classification":by_id,"evidence_id_sets":{k:sorted(v) for k,v in sets.items()},
            "focused_replay_hashes":hashes,"focused_pairs_preserved":preserved,
            "full_record_hashes":{k:v["record_sha256"] for k,v in summaries.items()},
            "mechanical_evidence_errors":{k:v.get("detail") for k,v in records.items() if v["status"]=="evidence_error"},
            "family_evidence_errors":{k:{i:r.get("detail") for i,r in d["records"].items() if r["status"]=="evidence_error"} for k,d in full.items()},
            "limitations":{"full_mechanical_second_sweep":"not_run","full_stud_second_sweep":"not_run",
                           "strict":"scoped nominal surface/interface witness, not physical fit or whole model validity",
                           "weaker_tiers":"may overlap; never added to strict union",
                           "identity":"exact ID only, no alias inheritance or cross-library compatibility claim",
                           "friction_clip_tyre_hinge":"elastic fit, snap/retention, independent tyre fit, and hinge collision/detents unresolved",
                           "production_profiles_added":0,"physical_studio_acceptance":"not_run","runtime_integration":"not_run",
                           "targets_80_95":"unchanged; feasibility not established"}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--focused",type=Path,required=True)
    p.add_argument("--full",type=Path)
    p.add_argument("--catalog",type=Path)
    p.add_argument("--geometry",type=Path)
    p.add_argument("--snapshot",type=Path,default=EVIDENCE/"dev016a-inventory-snapshot.json")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    focused,fs=load_reports(a.focused)
    hashes=replay(fs)
    print("DEV016C_FOCUSED_REPLAY "+json.dumps({"result":"pass","hashes":hashes},sort_keys=True))
    if not a.full: return
    require(a.catalog and a.geometry,"full catalog inputs required")
    full,summaries=load_reports(a.full)
    preserved=preserve_focused(focused,full)
    out=aggregate(full,summaries,focused,read(a.snapshot),read(a.catalog),a.geometry,
                  read(EVIDENCE/"dev016b-final-results.json"),hashes,preserved)
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"aggregate-mechanical-coverage.json",out)
    summary={k:v for k,v in out.items() if k not in ("raw_id_classification","evidence_id_sets","by_official_category","mechanical_evidence_errors","family_evidence_errors")}
    summary["mechanical_evidence_error_count"]=len(out["mechanical_evidence_errors"])
    summary["family_evidence_error_counts"]={k:len(v) for k,v in out["family_evidence_errors"].items()}
    summary["aggregate_sha256"]=digest(out)
    write_json(a.output/"aggregate-mechanical-summary.json",summary)
    print("DEV016C_AGGREGATE "+json.dumps(summary,sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
