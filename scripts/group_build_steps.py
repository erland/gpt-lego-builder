#!/usr/bin/env python3
"""DEV-015B: optional conservative grouping of a validated explicit sequence.

Only adjacent local groups, independent old-support attachments, a common
insertion direction and unobstructed sampled visible faces. Not mesh visibility
or insertion simulation. A failed baseline is never repaired by merging.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from math import cos, sin, radians
from itertools import product
import json
from pathlib import Path
from connection_profiles import Pose, place, match_pair, TOL
from model_validation import load_and_validate, load_schema, validate_model
from ldraw_catalog import load_catalog

PROFILES = {"beginner":(2,3), "standard":(5,6), "experienced":(8,12), "expert":(12,20)}
WORK_LIMIT = 200_000
# Same yaw/pitch set as Renderer REV3, world-space direction toward camera.
VIEWS = tuple((-sin(radians(y))*-cos(radians(p)), -sin(radians(p)),
               -cos(radians(y))*cos(radians(p)))
              for p in (30,-30,65,-65) for y in (45,135,225,315))

class Exhausted(ValueError): pass

class Budget:
    def __init__(self, maximum=WORK_LIMIT):
        self.remaining=maximum
    def charge(self):
        if self.remaining<=0: raise Exhausted("grouping work budget")
        self.remaining-=1

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def envelope(p):
    # Stud protrusion is part of the visual envelope, not the body used
    # for the directional approach check. Pins are not a mesh proxy.
    return ((p.body_min[0],p.body_min[1]-(4 if p.top else 0),p.body_min[2]),p.body_max)

def blocked(point, direction, box):
    near=TOL; far=float("inf")
    for p,d,lo,hi in zip(point,direction,*box):
        if abs(d)<TOL:
            if p<=lo+TOL or p>=hi-TOL: return False
            continue
        a,b=(lo-p)/d,(hi-p)/d
        near=max(near,min(a,b)); far=min(far,max(a,b))
        if far<=near+TOL: return False
    return True

def directions(old,new,budget):
    result=set()
    for part in old:
        budget.charge()
        m=match_pair(part,new)
        if m.status!="matched": continue
        if m.kind=="standard_stud_seating":
            result.add((0,-1,0) if m.stud_owner==0 else (0,1,0))
        elif m.kind=="wheel_pin_seating" and m.stud_owner==0:
            result.update(pin.outward for pin in part.pins if (pin.anchor,)==m.centres)
    return result

def clear_approach(part,others,normal,budget):
    axis=next(i for i,v in enumerate(normal) if abs(v)>TOL)
    sign=normal[axis]
    for other in others:
        budget.charge()
        if all(min(part.body_max[i],other.body_max[i])-
               max(part.body_min[i],other.body_min[i])>TOL for i in range(3) if i!=axis):
            if (sign>0 and other.body_max[axis]>part.body_max[axis]+TOL or
                sign<0 and other.body_min[axis]<part.body_min[axis]-TOL):
                return False
    return True

def face_visible(part,others,normal,view,budget):
    axis=next(i for i,v in enumerate(normal) if abs(v)>TOL)
    j,k=(i for i in range(3) if i!=axis)
    lo,hi=envelope(part)
    # Centre plus four inset face samples, all must be clear.
    for u,v in ((.5,.5),*product((.2,.8),repeat=2)):
        point=list(lo)
        point[axis]=hi[axis] if normal[axis]>0 else lo[axis]
        point[j]+=u*(hi[j]-lo[j]); point[k]+=v*(hi[k]-lo[k])
        for other in others:
            budget.charge()
            if blocked(point,view,envelope(other)): return False
    return True

def compatible(old,new,budget):
    if not old or len(new)<2 or any(p is None for p in old+new): return False
    common=None
    for p in new:
        d=directions(old,p,budget)
        common=d if common is None else common & d
        if not common: return False
    # Even if both can attach independently to the prefix, keep new-new
    # interlocking/seating separate rather than assuming order/access.
    for i,p in enumerate(new):
        for q in new[:i]:
            budget.charge()
            if match_pair(p,q).status!="no_standard_match": return False
    for normal in sorted(common):
        others=[old+new[:i]+new[i+1:] for i in range(len(new))]
        if not all(clear_approach(p,q,normal,budget) for p,q in zip(new,others)):
            continue
        for view in VIEWS:
            if dot(normal,view)>TOL and all(face_visible(p,q,normal,view,budget)
                                           for p,q in zip(new,others)):
                return True
    return False

def group_validated(model, schema, catalog, *, profile="experienced",
                    max_per_step=None, preserve_sequence=False, allow_fixture=False,
                    work_limit=WORK_LIMIT):
    """Return candidate and report. Validation is mandatory both before/after."""
    if profile not in PROFILES: raise ValueError("unknown build profile")
    if max_per_step is not None and (type(max_per_step) is not int or max_per_step<1):
        raise ValueError("max_per_step must be a positive integer")
    def valid(m):
        r=validate_model(m,schema,catalog,allow_fixture=allow_fixture)
        return r["result"]=="pass" and all(r["checks"].get(k)=="passed" for k in
            ("schema","catalog","static_structure","build_sequence","connectivity",
             "assembly_geometry","sequence_connectivity"))
    if not valid(model): raise ValueError("baseline must pass full explicit-sequence delivery gate")
    target,usual_max=PROFILES[profile]
    limit=min(target,usual_max) if max_per_step is None else max_per_step
    if max_per_step is not None and any(len(step)>max_per_step for s in model["submodels"]
                                       for step in s["build_steps"]):
        raise ValueError("baseline exceeds explicit step cap; replan before grouping")
    candidate=deepcopy(model)
    before=sum(len(s["build_steps"]) for s in model["submodels"])
    budget=Budget(work_limit)
    reason="grouped"
    try:
        if preserve_sequence:
            reason="explicit_sequence_preserved"
        else:
            for s in candidate["submodels"]:
                # Mounts are atomic. Until their expanded local visibility
                # is handled, keep parent sequences with child mounts intact.
                if s.get("submodel_instances") or len(s["build_steps"])<3: continue
                profiles={}
                for item in s["parts"]:
                    pos=item["placement"]
                    profiles[item["instance_id"]]=place(item["ldraw_part"],Pose(
                        tuple(pos["position"][a] for a in "xyz"),tuple(pos["rotation"])))
                steps=s["build_steps"]
                result=[list(steps[0])]
                old=[profiles[i] for i in steps[0]]
                current=[]
                for step in steps[1:]:
                    if not current:
                        current=list(step); continue
                    proposed=current+step
                    if len(proposed)<=limit and compatible(old,[profiles[i] for i in proposed],budget):
                        current=proposed
                    else:
                        result.append(current)
                        old.extend(profiles[i] for i in current)
                        current=list(step)
                if current: result.append(current)
                s["build_steps"]=result
    except Exhausted:
        candidate=deepcopy(model)
        reason="budget_fallback"
    if not valid(candidate):
        candidate=deepcopy(model)
        reason="validation_fallback"
    after=sum(len(s["build_steps"]) for s in candidate["submodels"])
    if reason=="grouped" and before==after: reason="no_compatible_groups"
    return candidate,{"result":"pass","profile":profile,"target":target,
        "usual_max":usual_max,"merge_limit":limit,"before_steps":before,"after_steps":after,
        "reason":reason,"scope":"nominal independent attachments and sampled envelope visibility; not insertion or mesh proof"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model",type=Path); p.add_argument("catalog",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--profile",choices=PROFILES,default="experienced")
    p.add_argument("--max-per-step",type=int)
    p.add_argument("--preserve-sequence",action="store_true")
    p.add_argument("--allow-fixture",action="store_true",help="CI only")
    a=p.parse_args()
    if a.output.exists() or a.output.resolve() in (a.model.resolve(),a.catalog.resolve()):
        p.error("output must be a new model file")
    root=Path(__file__).resolve().parents[1]
    try:
        model,baseline=load_and_validate(a.model,a.catalog,root,allow_fixture=a.allow_fixture)
        if baseline["result"]!="pass": raise ValueError("baseline delivery gate failed")
        result,report=group_validated(model,load_schema(root),load_catalog(a.catalog),
            profile=a.profile,max_per_step=a.max_per_step,preserve_sequence=a.preserve_sequence,
            allow_fixture=a.allow_fixture)
        with a.output.open("x",encoding="utf-8") as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False,sort_keys=True))
    except (OSError,ValueError,RecursionError) as e:
        print("Build-step grouping BLOCKED: "+str(e))
        return 1
    return 0

if __name__=="__main__": raise SystemExit(main())
