#!/usr/bin/env python3
"""Replay source-bound D2B1 witnesses through the shared assembly graph.
Not a production admission list. Rejected combinations remain unavailable.
"""
import argparse,json
from collections import Counter
from pathlib import Path
from assembly_graph import PhysicalPart,analyze
from connection_profiles import compile_supplier,Pose,apply,multiply,near
from dev016a_normalize import digest

def node(name,ident,pos=(0,0,0),rot=(1,0,0,0,1,0,0,0,1)):
    return PhysicalPart((name,),ident,Pose(pos,rot))

def replay(index,records,*,shared=None):
    profiles=index["profiles"] if shared is None else {k:index["profiles"][k] for k in shared}
    accepted={}
    rejected={}
    counts=Counter()
    for ident,faces in sorted(profiles.items()):
        row=records[ident]
        if [{k:v for k,v in f.items() if k!="witnesses"} for f in row["faces"]]!=faces:
            raise ValueError("Supplier index/evidence disagreement: "+ident)
        try:
            candidate=compile_supplier(ident,faces)
        except ValueError as exc:
            rejected[ident]=str(exc)
            continue
        injection={ident:candidate} if shared is None else shared
        s=node("supplier",ident)
        def run(*others):
            return analyze((s,*others),research_suppliers=injection)
        successes=[]
        failed=False
        for f in row["faces"]:
            for w in f["witnesses"]:
                counts["attempted_pairs"]+=1
                r=node("receiver",w["reference"],w["receiver_position_in_supplier_local"],w["receiver_rotation_in_supplier_local"])
                # If both parts have the same ID, the shared profile applies
                # to both, so occupancy is checked on the actual same geometry.
                result=run(r)
                inv=tuple(f["frame"][j*3+i] for i in range(3) for j in range(3))
                expected=sorted(apply(inv,p) for p in w["centres"])
                edge=result["edges"][0] if len(result["edges"])==1 else {}
                actual=sorted(map(tuple,edge.get("centres_ldu",[])))
                if (result["result"]!="pass" or edge.get("stud_owner")!=["supplier"]
                    or len(actual)!=len(expected) or not all(all(near(x,y) for x,y in zip(p,q)) for p,q in zip(actual,expected))):
                    counts["rejected_positive"]+=1
                    failed=True
                    continue
                out=apply(r.pose.rotation,(0,-1,0))
                shifted=lambda name,d: node(name,r.part_id,tuple(x+d*y for x,y in zip(r.pose.position,out)),r.pose.rotation)
                wrong_rotation=multiply(inv,multiply((1,0,0,0,-1,0,0,0,-1),w["rotation_in_face_frame"]))
                wrong=node("wrong",r.part_id,r.pose.position,wrong_rotation)
                if (run(wrong)["result"]=="pass" or run(shifted("gap",8))["result"]=="pass" or
                    run(shifted("penetration",-2))["checks"]["assembly_geometry"]!="failed" or
                    run(r,node("duplicate",r.part_id,r.pose.position,r.pose.rotation))["checks"]["assembly_geometry"]!="failed"):
                    counts["rejected_negative"]+=1
                    failed=True
                    continue
                counts["verified_pairs"]+=1
                successes.append((tuple(f["frame"]),r))
        if failed or not successes:
            rejected[ident]="common graph witness unresolved"
            continue
        # For a multi-face candidate require one actual simultaneous witness,
        # not just independently valid pairs. Bounded by D2B1 witness count.
        if len(faces)>1:
            groups={tuple(f["frame"]):[] for f in faces}
            for frame,r in successes:
                groups[frame].append(r)
            from itertools import product,islice
            multi=False
            for selection in islice(product(*groups.values()),256):
                targets=[node("receiver"+str(i),r.part_id,r.pose.position,r.pose.rotation) for i,r in enumerate(selection)]
                result=run(*targets)
                if result["result"]=="pass" and len(result["edges"])>=len(targets) and all(
                    any(e["a"]==["supplier"] or e["b"]==["supplier"] for e in result["edges"] if [t.path[0]] in (e["a"],e["b"])) for t in targets):
                    multi=True
                    counts["multiface_witnesses"]+=1
                    break
            if not multi:
                rejected[ident]="no simultaneous all-face witness"
                continue
        accepted[ident]={"faces":len(faces),"verified_pairs":len(successes)}
    return {"scope":"offline_candidate_replay","index_sha256":digest(index),"record_sha256":digest(records),
            "candidate_ids":len(profiles),"accepted_ids":len(accepted),"rejected_ids":len(rejected),
            "checks":dict(counts),"accepted":accepted,"rejected":rejected,"production_activation":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--research",type=Path,required=True)
    a=p.parse_args()
    idx=json.loads((a.research/"d2b1-supplier-index.json").read_text())
    records=json.loads((a.research/"d2b1-supplier-evidence.json").read_text())
    report=replay(idx,records)
    (a.research/"d2b2-oriented-graph-summary.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print("DEV016D2B2_GRAPH",json.dumps({k:v for k,v in report.items() if k not in ("accepted","rejected")},sort_keys=True))
    assert "3022.dat" in report["accepted"], report["rejected"].get("3022.dat")
    # 99781 is the real two-face regression: do not claim a positive
    # until all of its archived witnesses and common occupancy are tested.
    assert "99781.dat" in report["accepted"]
    assert report["checks"].get("verified_pairs",0)>0

if __name__=="__main__":
    main()
