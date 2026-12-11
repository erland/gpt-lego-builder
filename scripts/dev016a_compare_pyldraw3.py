#!/usr/bin/env python3
"""Compare pinned pyldraw3 to existing verified examples; research only."""
import argparse
from collections import Counter
import importlib.metadata
import json
from pathlib import Path
import time
from connection_profiles import Pose, YAWS, HOLDER, WHEEL
from assembly_graph import PhysicalPart, analyze

from ldraw.parts import Parts
from ldraw.model import parse_model
from ldraw.inspection import inspect_model
from dev016a_baseline import SAMPLES, write_json

PIN = "b68587999163fa24d92a82cbcc9430ae004201f6"

def run(parts_lst, shadow_dir, baseline):
    parts = Parts(parts_lst)
    parts.add_connection_shadow(shadow_dir)
    samples = {}
    for ident in SAMPLES:
        raw = baseline["parts"].get(ident + ".dat")
        if raw is None:
            samples[ident] = {"status":"absent_from_official_catalog"}
            continue
        try:
            r = parts.connection_metadata(ident)
            samples[ident] = {"status":"observed", "metadata_coverage":str(r.coverage),
                              "features":len(r.features),
                              "kinds":dict(Counter(str(f.kind) for f in r.features)),
                              "sources":dict(Counter(str(f.source) for f in r.features)),
                              "unsupported_records":r.unsupported_record_count,
                              "invalid_records":r.invalid_record_count,
                              "diagnostics":len(r.diagnostics),
                              "old_reader_status":raw["reader_status"],
                              "old_cylinder_candidates":raw["cylinder_candidates"]}
        except Exception as exc:
            samples[ident] = {"status":"error","error_type":type(exc).__name__,"detail":str(exc)}
    cases = {"stud_seated":((0,-24,0),True), "stud_gap":((0,-32,0),False),
             "far_apart":((0,-200,0),False), "overlapping_same_position":((0,0,0),False)}
    observations = {}
    for name,(position,expected) in cases.items():
        xyz = " ".join(map(str, position))
        model = parse_model("0 Probe\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\n"
                            f"1 4 {xyz} 1 0 0 0 1 0 0 0 1 3003.dat\n")
        try:
            inspected = inspect_model(model, parts)
            contacts = inspected.connection_contacts()
            confirmed = sum(str(c.status)=="confirmed" for c in contacts)
            observations[name] = {"expected_confirmed_contact":expected, "confirmed_contacts":confirmed,
                                  "potential_contacts":sum(str(c.status)=="potential" for c in contacts),
                                  "agrees":bool(confirmed)==expected, "inspection_complete":inspected.complete,
                                  "diagnostics":len(inspected.diagnostics)}
        except Exception as exc:
            observations[name] = {"expected_confirmed_contact":expected,"error_type":type(exc).__name__,
                                  "detail":str(exc),"agrees":False}
    # Reuse literal previously verified F4 test geometry and compare contact
    # detection against the existing independent graph. Contact != collision.
    I,L,R=YAWS[0],YAWS[1],YAWS[3]
    holder=(HOLDER,(0,0,0),I)
    wheel=(WHEEL,(30,5,0),R)
    mech_cases={
        "wheel_seated":[holder,wheel],
        "wheel_gap":[holder,(WHEEL,(50,5,0),R)],
        "wheel_wrong_way":[holder,(WHEEL,(30,5,0),L)],
        "wheel_offset":[holder,(WHEEL,(30,6,0),R)],
        "wheel_duplicate_collision":[holder,wheel,wheel],
        "wheel_penetration":[holder,(WHEEL,(18,5,0),R)],
        "brick_collision":[("3001.dat",(0,0,0),I),("3003.dat",(0,0,0),I)],
    }
    mechanical={}
    for name,nodes in mech_cases.items():
        oracle=analyze([PhysicalPart((str(i),),kind,Pose(pos,rot)) for i,(kind,pos,rot) in enumerate(nodes)])
        ldr="0 Probe\n"+"\n".join("1 4 "+" ".join(map(str,(*pos,*rot)))+" "+kind for kind,pos,rot in nodes)+"\n"
        try:
            inspected=inspect_model(parse_model(ldr),parts)
            contacts=inspected.connection_contacts()
            confirmed=sum(str(c.status)=="confirmed" for c in contacts)
            mechanical[name]={"existing_graph_result":oracle["result"],
                              "existing_edges":len(oracle["edges"]),
                              "existing_findings":sorted({f["code"] for f in oracle["findings"]}),
                              "confirmed_contacts":confirmed,
                              "potential_contacts":sum(str(c.status)=="potential" for c in contacts),
                              "inspection_complete":inspected.complete,
                              "diagnostics":len(inspected.diagnostics)}
        except Exception as exc:
            mechanical[name]={"existing_graph_result":oracle["result"],"error_type":type(exc).__name__,"detail":str(exc)}
    return {"scope":"sample comparison, not approval of library or production profiles", "mechanical_cases":mechanical,
            "pyldraw3_commit":PIN, "installed_version":importlib.metadata.version("pyldraw3"),
            "samples":samples, "pair_cases":observations,
            "observed_samples":sum(x["status"]=="observed" for x in samples.values()),
            "agreement_cases":sum(x["agrees"] for x in observations.values()),
            "total_pair_cases":len(observations)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("parts-list","shadow","baseline","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    t=time.monotonic()
    report=run(a.parts_list,a.shadow,json.loads(a.baseline.read_text()))
    repeat=run(a.parts_list,a.shadow,json.loads(a.baseline.read_text()))
    if report != repeat:
        raise RuntimeError("Non-deterministic comparison output")
    report["repeat_identical"]=True
    distribution=importlib.metadata.distribution("pyldraw3")
    report["pyldraw3_installed_bytes"]=sum(distribution.locate_file(f).stat().st_size for f in (distribution.files or []) if distribution.locate_file(f).is_file())
    write_json(a.output,report)
    print("DEV016A_PYLDRAW_SUMMARY "+json.dumps(report,sort_keys=True,separators=(",",":")))
    print(f"Observed {report['observed_samples']} sample parts, agreement {report['agreement_cases']}/{report['total_pair_cases']}; elapsed {time.monotonic()-t:.2f}s")
    if report["observed_samples"] == 0:
        raise RuntimeError("pyldraw3 produced no observations")
if __name__=="__main__":
    main()
