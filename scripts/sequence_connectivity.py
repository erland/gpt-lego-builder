"""DEV-014C: verify local STEP end states, not insertion trajectories."""
from dataclasses import dataclass, replace
from assembly_graph import PhysicalPart, Limits, BudgetExceeded, analyze, check_position
from connection_profiles import Pose

@dataclass(frozen=True)
class SequenceLimits:
    steps: int=10000
    local_parts: int=100000
    snapshot_parts: int=100000
    pair_tests: int=200000
    bucket_visits: int=1000000

def check_sequence(model, limits=Limits(), budget=SequenceLimits()):
    """After bounded root expansion. Check each definition in its own frame.

    Children are fully assembled before mounting; their transformed physical
    parts enter the parent atomically at the specified local STEP.
    """
    definitions=model["submodels"]
    rows=[]; findings=[]
    work={"steps":0,"local_parts":0,"snapshot_parts":0,"pair_tests":0,"bucket_visits":0}
    def report(status,complete):
        return {"status":status,"complete":complete,"steps":rows,"findings":findings,
                "statistics":dict(work),"scope":"local STEP end states; child definitions checked once; not insertion paths"}
    if not any("build_steps" in s for s in definitions):
        return report("not_provided",True)
    by_id={s["id"]:s for s in definitions}
    # Validate explicit coverage before executing any physical step. Never
    # infer ordering, even if a model asserts that its sequence was validated.
    total_steps=0; total_items=0
    for s in definitions:
        sid=s["id"]
        expected={a["instance_id"] for a in s.get("parts",[])+s.get("submodel_instances",[])}
        steps=s.get("build_steps")
        if not isinstance(steps,list) or not steps:
            findings.append({"code":"BV301","severity":"error","submodel":sid,"reason":"missing_or_empty_sequence"})
            continue
        total_steps+=len(steps)
        if total_steps>budget.steps:
            findings.append({"code":"BV094","severity":"warning","budget":"steps"})
            return report("failed" if any(f["severity"]=="error" for f in findings) else "partial",False)
        seen=set()
        for number,step in enumerate(steps,1):
            if not isinstance(step,list) or not step or any(not isinstance(i,str) for i in step):
                findings.append({"code":"BV301","severity":"error","submodel":sid,"step":number,"reason":"invalid_step"})
                continue
            total_items+=len(step)
            if total_items>limits.references:
                findings.append({"code":"BV094","severity":"warning","budget":"sequence_items"})
                return report("failed" if any(f["severity"]=="error" for f in findings) else "partial",False)
            for i in step:
                if i not in expected or i in seen:
                    findings.append({"code":"BV301","severity":"error","submodel":sid,"step":number,"instance":i,
                                     "reason":"unknown_or_duplicate_instance"})
                seen.add(i)
        missing=sorted(expected-seen)
        if missing:
            findings.append({"code":"BV301","severity":"error","submodel":sid,"missing_instances":missing,"reason":"incomplete_coverage"})
    if findings:
        return report("failed",False)

    cache={}
    def charge(key,amount):
        if work[key]+amount>getattr(budget,key):
            raise BudgetExceeded("sequence_"+key)
        work[key]+=amount
    def pose(item):
        q=item["placement"]
        p=Pose(tuple(q["position"][a] for a in "xyz"),tuple(q["rotation"]))
        check_position(p,limits)
        return p
    def build(sid):
        if sid in cache: return cache[sid]
        s=by_id[sid]; direct={}
        # Check child definition once in its own frame, even when reused.
        for item in s.get("submodel_instances",[]):
            child=build(item["submodel_id"])
            charge("local_parts",len(child))
            p=pose(item)
            transformed=[]
            for n in child:
                try: world=p.compose(n.pose)
                except ValueError as exc: raise BudgetExceeded("sequence_transform_precision") from exc
                check_position(world,limits)
                transformed.append(PhysicalPart((sid,item["instance_id"],*n.path[1:]),n.part_id,world))
            direct[item["instance_id"]]=transformed
        for item in s.get("parts",[]):
            charge("local_parts",1)
            direct[item["instance_id"]]=[PhysicalPart((sid,item["instance_id"]),item["ldraw_part"],pose(item))]
        cumulative=[]
        for number,step in enumerate(s["build_steps"],1):
            for iid in step:
                cumulative.extend(direct[iid])
            if not cumulative:
                findings.append({"code":"BV301","severity":"error","submodel":sid,"step":number,"reason":"empty_physical_step"})
                continue
            charge("steps",1)
            charge("snapshot_parts",len(cumulative))
            remaining=replace(limits,pair_tests=min(limits.pair_tests,budget.pair_tests-work["pair_tests"]),
                              bucket_visits=min(limits.bucket_visits,budget.bucket_visits-work["bucket_visits"]))
            g=analyze(cumulative,remaining)
            for key in ("pair_tests","bucket_visits"): charge(key,g["statistics"][key])
            c=g["checks"]; comps=g["components"]
            row={"submodel":sid,"step":number,"added_instances":list(step),"physical_parts":len(cumulative),
                 "connectivity":c["connectivity"],"assembly_geometry":c["assembly_geometry"],
                 "component_count":g["statistics"]["component_count"],"verified_edges":len(g["edges"]),
                 "complete":g["statistics"]["complete"]}
            rows.append(row)
            if c["connectivity"]=="failed":
                findings.append({"code":"BV302","severity":"error","submodel":sid,"step":number,
                                 "components":[{"representative":v[0],"size":len(v)} for v in comps],
                                 "message":"Disconnected at local STEP end within verified connection scope"})
            for collision in g["body_overlaps"]:
                findings.append({"code":"BV303","severity":"error","submodel":sid,"step":number,**collision})
            if "partial" in (c["connectivity"],c["assembly_geometry"]):
                findings.append({"code":"BV304","severity":"warning","submodel":sid,"step":number,
                                 "unknown_parts":g["unknown_parts"],"uncertain_pairs":g["uncertain_pairs"]})
            if not g["statistics"]["complete"]:
                raise BudgetExceeded("sequence_graph_work")
        cache[sid]=tuple(cumulative)
        return cache[sid]
    try:
        build(definitions[0]["id"])
    except BudgetExceeded as exc:
        findings.append({"code":"BV094","severity":"warning","budget":str(exc)})
        return report("failed" if any(f["severity"]=="error" for f in findings) else "partial",False)
    status="failed" if any(f["severity"]=="error" for f in findings) else "partial" if findings else "passed"
    return report(status,True)
