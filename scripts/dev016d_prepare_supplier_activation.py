#!/usr/bin/env python3
"""Prepare a source-bound supplier index; never change runtime admission.
Replay the archived witnesses together, preserving established receiver cases.
"""
import argparse,json
from pathlib import Path
from assembly_graph import analyze
from connection_profiles import compile_supplier,GENERATED_RECEIVERS,BASELINE_ACTIVE_IDS,YAWS,Pose
from dev016a_normalize import digest
from dev016d_receiver_compiler import prove_planes
from dev016d_oriented_graph_replay import node,replay

FULL_INDEX="b20e6237c721655968df30910c17e2e0bd1442c765d42a90a2e18a3c9d64736c"
FULL_RECORDS="32e0285ef069732bb67f431ba875c3b938afdf86209782473009ef752f0bfa3e"
FOCUSED_INDEX="a36d617bc892cdb4acf4b502728f88f7684120c06f388c402e34022eda5c871f"
FOCUSED_RECORDS="1436ae2f2bb2eef23c39e44f91b8afb240d15d7ba9e2636e313f50c03e49dd9e"

def check_plane(ident,p,w,shared):
    pos=w["lower_position"]; rot=w["lower_rotation"]; lower=w["lower"]
    base=node("base",lower,pos,rot); receiver=node("receiver",ident)
    gap=node("base",lower,(pos[0],max(b[1][1] for b in p.boxes)+32,pos[2]),rot)
    penetration=node("base",lower,(pos[0],pos[1]-2,pos[2]),rot)
    def run(*parts): return analyze(parts,research_suppliers=shared)
    r=run(base,receiver)
    return (r["result"]=="pass" and len(r["edges"])==1 and r["edges"][0]["centres_ldu"]==w["centres"]
            and run(gap,receiver)["result"]!="pass" and bool(run(penetration,receiver)["body_overlaps"])
            and bool(run(base,receiver,node("duplicate",ident))["body_overlaps"]))

def check_multilevel(shared):
    count=0
    for kind,x in (("11477.dat",-10),("15068.dat",0)):
        for spacer in ("3023.dat","3023b.dat"):
            for yaw in YAWS:
                frame=Pose(rotation=yaw)
                parts=(node("base","3022.dat",rot=yaw),node("spacer",spacer,frame.point((0,-8,10)),yaw),
                       node("slope",kind,frame.point((x,0,0)),yaw))
                r=analyze(parts,research_suppliers=shared)
                assert r["result"]=="pass" and len(r["edges"])==3, (kind,spacer,yaw,r)
                assert {p[1] for e in r["edges"] if ["slope"] in (e["a"],e["b"]) for p in e["centres_ldu"]}=={0,-8}
                count+=1
    return count

def prepare(index,records):
    hashes=digest(index),digest(records)
    if hashes not in ((FULL_INDEX,FULL_RECORDS),(FOCUSED_INDEX,FOCUSED_RECORDS)):
        raise ValueError("Unpinned source evidence")
    shared={}; excluded={}
    for ident,faces in sorted(index["profiles"].items()):
        if [{k:v for k,v in f.items() if k!="witnesses"} for f in records[ident]["faces"]]!=faces:
            raise ValueError("Supplier index/evidence disagreement: "+ident)
        try: shared[ident]=compile_supplier(ident,faces)
        except ValueError as exc: excluded[ident]=str(exc)
    compiled_ids=len(shared)
    planes=[(ident,p,w) for ident,p in GENERATED_RECEIVERS.items() for w in prove_planes(ident,p)]
    assert len(planes)==710
    # Exclude an upgrade only when removing that very receiver profile
    # demonstrably restores the archived regression. No hand-coded IDs.
    for ident,p,w in planes:
        if check_plane(ident,p,w,shared): continue
        candidate=shared.pop(ident,None)
        if candidate is None or not check_plane(ident,p,w,shared):
            raise ValueError("Unresolved previous receiver regression: "+ident)
        excluded[ident]="existing receiver plane regression; retain old receiver profile"
    assert all(check_plane(ident,p,w,shared) for ident,p,w in planes), "Existing plane replay failed"
    multilevel=check_multilevel(shared)
    combined=replay(index,records,shared=shared)
    assert not combined["rejected"], combined["rejected"]
    assert set(combined["accepted"])==set(shared)
    payload={**index,"format":"prepared-oriented-stud-supplier-v1","scope":"offline_prepared_not_active",
             "source_index_sha256":hashes[0],"source_record_sha256":hashes[1],
             "profiles":{k:index["profiles"][k] for k in sorted(shared)}}
    report={"source_index_sha256":hashes[0],"source_record_sha256":hashes[1],
            "source_candidate_ids":len(index["profiles"]),"compiled_ids":compiled_ids,
            "prepared_ids":len(shared),"new_ids":len(set(shared)-BASELINE_ACTIVE_IDS),"upgrades":len(set(shared)&BASELINE_ACTIVE_IDS),
            "excluded":excluded,"combined_checks":combined["checks"],"prior_receiver_planes":len(planes),
            "prior_multilevel_cases":multilevel,"prepared_index_sha256":digest(payload),
            "prepared_index_bytes":len(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()),
            "active_exact_ids_unchanged":len(BASELINE_ACTIVE_IDS),"production_activation":False}
    return payload,report

def main():
    p=argparse.ArgumentParser();p.add_argument("--research",type=Path,required=True);a=p.parse_args()
    index=json.loads((a.research/"d2b1-supplier-index.json").read_text())
    records=json.loads((a.research/"d2b1-supplier-evidence.json").read_text())
    payload,report=prepare(index,records)
    active=json.loads((Path(__file__).resolve().parents[1]/"catalog/verified-oriented-suppliers.json").read_text())
    assert digest(active)=="c6ba73050c8304c8bb5e16f6d591f1cedb1e2573e8b9cd3e882da4863d28f557"
    assert payload["profiles"]=={k:v for k,v in active["profiles"].items() if k in index["profiles"]}, "Prepared supplier replay drift"
    (a.research/"d2b2-prepared-supplier-index.json").write_text(json.dumps(payload,sort_keys=True,separators=(",",":")))
    (a.research/"d2b2-prepared-supplier-summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("DEV016D2B2_PREPARED "+json.dumps(report,sort_keys=True))

if __name__=="__main__": main()
