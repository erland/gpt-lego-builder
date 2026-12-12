"""Literal STEP end-state oracles; preserve original order and source."""
from copy import deepcopy
from test_assembly_graph import part, inst, model, CAT, ROOT
from buildability_diagnostics import diagnose
from sequence_connectivity import SequenceLimits
from assembly_graph import Limits
from connection_profiles import YAWS
import json

def steps(m,seq):
    m["submodels"][0]["build_steps"]=seq
    return m

def check(m,overall,sequence,**kwargs):
    before=deepcopy(m)
    r=diagnose(m,CAT,**kwargs)
    assert r["result"]==overall and r["checks"]["sequence_connectivity"]==sequence,r
    assert r==diagnose(m,CAT,**kwargs) and m==before
    return r

def main():
    # Two walls with a bridge: connected final assembly, but step 2 is loose.
    base=model([part("left",(-20,0,0)),part("right",(20,0,0)),part("bridge",(0,-24,0),"3001.dat")])
    r=check(steps(deepcopy(base),[["left"],["right"],["bridge"]]),"fail","failed")
    assert r["checks"]["connectivity"]=="passed"
    assert [s["component_count"] for s in r["sequence"]["steps"]]==[1,2,1]
    f=[f for f in r["findings"] if f["code"]=="BV302"]
    assert len(f)==1 and f[0]["step"]==2 and f[0]["submodel"]=="main"
    assert f[0]["components"]==[{"representative":["main","left"],"size":1},{"representative":["main","right"],"size":1}]
    r=check(steps(deepcopy(base),[["left"],["bridge","right"]]),"pass","passed")
    assert [s["physical_parts"] for s in r["sequence"]["steps"]]==[1,3]
    check(steps(deepcopy(base),[["left","right","bridge"]]),"pass","passed")
    check(steps(deepcopy(base),[["left","right"],["bridge"]]),"fail","failed")
    check(base,"pass","not_provided")
    for seq in ([["left"],["bridge"]],[["left"],["left","right","bridge"]],[["left","right","bridge","x"]],[],[[],["left","right","bridge"]]):
        r=check(steps(deepcopy(base),seq),"fail","failed")
        assert any(f["code"]=="BV301" for f in r["findings"])
    # Actual legacy format fixture: locally complete child, separate mounts.
    m=json.loads((ROOT/"examples/studio-compatibility/03-submodels-mpd/model.json").read_text())
    m["submodels"][0]["build_steps"]=[["sm001"],["sm002"]]
    m["submodels"][1]["build_steps"]=[["p001"],["p002"]]
    r=check(m,"fail","failed")
    assert [(s["submodel"],s["step"],s["component_count"]) for s in r["sequence"]["steps"]]==[
        ("module",1,1),("module",2,1),("main",1,1),("main",2,2)]
    fixed=deepcopy(m)
    fixed["submodels"][0]["submodel_instances"][1]["placement"]["position"].update(x=-50,y=-48)
    r=check(fixed,"pass","passed")
    assert [s["physical_parts"] for s in r["sequence"]["steps"]]==[1,2,2,4]
    del fixed["submodels"][1]["build_steps"]
    check(fixed,"fail","failed")
    # Two nested levels, repeated yaw transforms; check child once, mount twice.
    leaf={"id":"leaf","parts":[part("p",(20,0,0),"3001.dat",YAWS[1])],"build_steps":[["p"]]}
    mid={"id":"mid","submodel_instances":[inst("inner","leaf",(0,0,20),YAWS[1])],"build_steps":[["inner"]]}
    nested=steps(model([], [inst("first","mid",(0,0,0),YAWS[1]),
                      inst("second","mid",(0,-24,0),YAWS[1])], [mid,leaf]),[["first"],["second"]])
    r=check(nested,"pass","passed")
    assert [(s["submodel"],s["physical_parts"]) for s in r["sequence"]["steps"]]==[
        ("leaf",1),("mid",1),("main",1),("main",2)]
    collision=deepcopy(nested)
    collision["submodels"][0]["submodel_instances"][1]["placement"]["position"]["y"]=-12
    r=check(collision,"fail","failed")
    assert any(f["code"]=="BV303" and f["a"]==["main","first","inner","p"] and f["b"]==["main","second","inner","p"] for f in r["findings"])
    # Unsupported final orientation does not invalidate the upright local build.
    tilted=deepcopy(nested)
    tilted["submodels"][0]["submodel_instances"][1]["placement"]["rotation"]=[1,0,0,0,2**-.5,-2**-.5,0,2**-.5,2**-.5]
    r=check(tilted,"partial","partial")
    assert all(s["connectivity"]=="passed" for s in r["sequence"]["steps"][:3])
    for p in (part("b",(10,-24,0)),part("b",(0,-24,0),"2780.dat")):
        r=check(steps(model([part("a",(0,0,0)),p]),[["a"],["b"]]),"partial","partial")
        assert any(f["code"]=="BV304" for f in r["findings"])
    # Aggregate budget: stop without claiming complete sequence; retain known errors.
    for budget in (SequenceLimits(steps=1),SequenceLimits(local_parts=1),
                   SequenceLimits(snapshot_parts=1),SequenceLimits(pair_tests=0),SequenceLimits(bucket_visits=0)):
        r=check(steps(deepcopy(base),[["left"],["bridge","right"]]),"partial","partial",sequence_budget=budget)
        assert not r["sequence"]["complete"] and any(f["code"]=="BV094" for f in r["findings"])
    r=check(steps(deepcopy(base),[["left"],["right"],["bridge"]]),"fail","failed",sequence_budget=SequenceLimits(snapshot_parts=3))
    assert not r["sequence"]["complete"] and any(f["code"]=="BV302" for f in r["findings"])
    r=check(steps(deepcopy(base),[["left"],["bridge","right"]]),"partial","partial",limits=Limits(parts=2))
    assert not r["sequence"]["complete"]
    print("DEV-014C: PASS (local STEP, atomic mounting, final-connected intermediate failure, partial, aggregate limits)")
if __name__=="__main__":
    main()
