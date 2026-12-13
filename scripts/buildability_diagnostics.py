"""Separate DEV-014B diagnostic; never authorizes or blocks export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from assembly_graph import PhysicalPart, Limits, BudgetExceeded, analyze, check_position
from connection_profiles import Pose, PROFILE_VERSION, SOURCE_BOUND_PARTS, SHADOW_CATALOG_FINGERPRINT, WHEEL_PARTS, requires_oriented
from sequence_connectivity import check_sequence, SequenceLimits
from mechanical_profiles import requires_mechanical

def expand(model,limits=Limits()):
    definitions=model["submodels"]
    if not isinstance(definitions,list) or not definitions: raise ValueError("Missing root")
    if len(definitions)>limits.definitions: raise BudgetExceeded("definitions")
    by_id={s["id"]:s for s in definitions}
    if len(by_id)!=len(definitions): raise ValueError("Duplicate submodel ID")
    ids=set(); refs=0
    for s in definitions:
        for group in (s.get("parts",[]),s.get("submodel_instances",[])):
            if not isinstance(group,list): raise ValueError("Invalid instance list")
            refs+=len(group)
            if refs>limits.references: raise BudgetExceeded("references")
            for item in group:
                iid=item["instance_id"]
                if not isinstance(iid,str) or not iid or iid in ids: raise ValueError("Invalid or duplicate instance ID")
                ids.add(iid)
    def pose(item,parent):
        q=item["placement"]
        p=Pose(tuple(q["position"][a] for a in "xyz"),tuple(q["rotation"]))
        check_position(p,limits)
        try: world=parent.compose(p)
        except ValueError as exc: raise BudgetExceeded("world_transform_precision") from exc
        check_position(world,limits)
        return world
    physical=[]; reached=set(); visits=0
    def walk(sid,path,parent,trail):
        nonlocal visits
        if sid in trail or sid not in by_id: raise ValueError("Cyclic or unknown submodel")
        if len(trail)>=limits.depth: raise BudgetExceeded("depth")
        visits+=1
        if visits>limits.visits: raise BudgetExceeded("visits")
        reached.add(sid)
        s=by_id[sid]
        for item in s.get("parts",[]):
            if len(physical)>=limits.parts: raise BudgetExceeded("parts")
            part=item["ldraw_part"]
            if not isinstance(part,str) or not part: raise ValueError("Invalid part ID")
            physical.append(PhysicalPart((*path,item["instance_id"]),part,pose(item,parent)))
        for item in s.get("submodel_instances",[]):
            walk(item["submodel_id"],(*path,item["instance_id"]),pose(item,parent),(*trail,sid))
    root=definitions[0]["id"]
    walk(root,(root,),Pose(),())
    if reached!=set(by_id) or not physical: raise ValueError("Unreachable submodel or empty assembly")
    return physical

def diagnose(model,catalog,limits=Limits(),*,expected_parts=None,sequence_budget=SequenceLimits()):
    """Use after static preflight in construction flows; catalog is provenance."""
    digest=sha256(json.dumps(model,sort_keys=True,separators=(",",":"),ensure_ascii=False,
                             allow_nan=False).encode("utf-8")).hexdigest()
    binding={"report_version":"buildability-diagnostic-1.1","model_sha256":digest,
             "catalog":{k:catalog.get("source",{}).get(k) for k in ("kind","release","fingerprint")},
             "profile_version":PROFILE_VERSION,"export_gate":"diagnostic_only",
             "limitations":["Nominal directed standard studs, scoped bottom receivers, nominal axial mechanical seats and one fixed wheel-pin combination only; no general mesh, rolling or clutch proof",
                            "Sequence checks local STEP end states only; stability, insertion path and physical build not verified"]}
    try:
        parts=expand(model,limits)
        if (requires_mechanical(parts) or requires_oriented(parts) or any(p.part_id.lower() in (SOURCE_BOUND_PARTS|WHEEL_PARTS) for p in parts)) and (
                catalog.get('source',{}).get('kind')!='official_release' or
                catalog.get('source',{}).get('fingerprint')!=SHADOW_CATALOG_FINGERPRINT):
            raise ValueError('Verified source-bound profiles require the reviewed official LDraw catalog snapshot')
        if expected_parts is not None and len(parts)!=expected_parts:
            raise ValueError("Expanded physical count differs from static preflight")
        report=analyze(parts,limits)
    except BudgetExceeded as exc:
        report={"result":"partial","checks":{"connectivity":"partial","assembly_geometry":"partial",
                    "sequence_connectivity":"not_checked","stability":"not_checked"},
                "nodes":None,"edges":None,"components":None,"isolated_in_verified_graph":None,
                "unknown_parts":None,"uncertain_pairs":None,"body_overlaps":None,
                "findings":[{"code":"BV093","severity":"warning","budget":str(exc)}],
                "statistics":{"expanded_parts":None,"component_count":None,"complete":False}}
    if report["statistics"]["expanded_parts"] is not None:
        sequence=check_sequence(model,limits,sequence_budget)
    else:
        sequence={"status":"partial" if any("build_steps" in s for s in model["submodels"]) else "not_provided",
                  "complete":False,"steps":[],"findings":[],"statistics":{}, "scope":"root expansion unavailable"}
    report["sequence"]=sequence
    report["checks"]["sequence_connectivity"]=sequence["status"]
    report["findings"].extend(sequence["findings"])
    if sequence["status"]=="failed": report["result"]="fail"
    elif sequence["status"]=="partial" and report["result"]=="pass": report["result"]="partial"
    return {**binding,**report}

def main():
    from model_validation import load_json_strict, load_schema, validate_static_model
    from ldraw_catalog import load_catalog
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model",type=Path); p.add_argument("catalog",type=Path)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--allow-fixture",action="store_true",help="Test catalogs only")
    a=p.parse_args()
    if a.model.stat().st_size>16*1024*1024: p.error("Model input exceeds 16 MiB")
    if a.report.resolve() in (a.model.resolve(),a.catalog.resolve()): p.error("Report must not overwrite input")
    model=load_json_strict(a.model); catalog=load_catalog(a.catalog)
    if catalog.get("source",{}).get("kind")!="official_release" and not a.allow_fixture:
        p.error("Official catalog required")
    # Bounded expansion BEFORE legacy recursive static validation.
    report=diagnose(model,catalog)
    if report["statistics"]["expanded_parts"] is not None:
        # Legacy local AABB loop is quadratic. Bound its potential work too.
        legacy_pairs=sum(len(s.get("parts",[]))*(len(s.get("parts",[]))-1)//2 for s in model["submodels"])
        if legacy_pairs>Limits().pair_tests:
            report["static_preflight"]={"result":"not_checked","reason":"legacy_pair_budget"}
            report["findings"].append({"code":"BV093","severity":"warning","budget":"legacy_pair_tests"})
            if report["result"]=="pass": report["result"]="partial"
        else:
            static=validate_static_model(model,load_schema(Path(__file__).resolve().parents[1]),catalog,allow_fixture=a.allow_fixture)
            report["static_preflight"]={"result":static["result"],"checks":static["checks"],
                                       "expanded_parts":static["statistics"]["expanded_parts"]}
            if static["statistics"]["expanded_parts"] is not None and static["statistics"]["expanded_parts"]!=report["statistics"]["expanded_parts"]:
                raise ValueError("Expanded physical count differs from static preflight")
            if static["result"]!="pass": report["result"]="fail"
    else:
        report["static_preflight"]={"result":"not_checked","reason":"expansion_budget"}
    a.report.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("Buildability diagnostic:",report["result"])
    return 0 if report["result"]=="pass" else 1 if report["result"]=="fail" else 2

if __name__=="__main__":
    raise SystemExit(main())
