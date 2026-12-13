"""Independent literal regression oracles for the diagnostic phase."""
from copy import deepcopy
from pathlib import Path
import json
from assembly_graph import PhysicalPart, Limits, analyze
from buildability_diagnostics import diagnose, expand
from connection_profiles import Pose, IDENTITY, YAWS

ROOT=Path(__file__).resolve().parents[1]
CAT={"source":{"kind":"fixture","fingerprint":"test-fingerprint"}}
def part(i,xyz,kind="3003.dat",rot=IDENTITY):
    return {"instance_id":i,"ldraw_part":kind,"placement":{"position":dict(zip("xyz",xyz)),"rotation":list(rot)}}
def inst(i,target,xyz,rot=IDENTITY):
    d=part(i,xyz,rot=rot)
    del d["ldraw_part"]; d["submodel_id"]=target
    return d
def model(parts=(),children=(),defs=()):
    return {"submodels":[{"id":"main","parts":list(parts),"submodel_instances":list(children)},*defs]}
def check(m,result,groups,edges=None,**kwargs):
    before=deepcopy(m)
    r=diagnose(m,CAT,**kwargs)
    assert r["result"]==result,(r["result"],result,r["findings"])
    assert r["statistics"].get("component_count")==groups,r
    if edges is not None: assert len(r["edges"])==edges,r
    assert m==before and r==diagnose(m,CAT,**kwargs)
    return r
def main():
    check(model([part("a",(0,0,0))]),"pass",1,0)
    tower=model([part("a",(0,0,0),"3001.dat"),part("b",(0,-24,0),"3001.dat"),
                 part("c",(0,-48,0),"3001.dat")])
    r=check(tower,"pass",1,2,expected_parts=3)
    assert r["edges"][0]["stud_owner"]==["main","a"]
    assert len(r["edges"][0]["centres_ldu"])==8
    for pos in ((0,-32,0),(40,0,0),(60,-24,0)):
        check(model([part("a",(0,0,0)),part("b",pos)]),"fail",2,0)
    check(model([part("a",(0,0,0)),part("b",(10,-24,0))]),"partial",2,0)
    check(model([part("a",(0,0,0)),part("b",(0,-26,0))]),"partial",2,0)
    check(model([part("a",(0,0,0)),part("b",(0,-24,0),"2780.dat")]),"partial",2,0)
    check(model([part("a",(0,0,0)),part("b",(0,-24,0),rot=(1,0,0,0,2**-.5,-2**-.5,0,2**-.5,2**-.5))]),"partial",2,0)
    r=check(model([part("a",(0,0,0)),part("b",(0,-12,0)),
                   part("unknown",(200,0,0),"2780.dat")]),"fail",3,0)
    assert r["checks"]["connectivity"]=="partial" and r["checks"]["assembly_geometry"]=="failed"
    assert r["body_overlaps"][0]["overlap_ldu"]==[40,12,40]
    bridge=model([part("left",(-20,0,0)),part("right",(20,0,0)),
                  part("bridge",(0,-8,0),"3020.dat")])
    r=check(bridge,"pass",1,2)
    assert all(len(e["centres_ldu"])==4 for e in r["edges"])
    check(model(bridge["submodels"][0]["parts"][:2]),"fail",2,0)
    legacy=json.loads((ROOT/"examples/studio-compatibility/03-submodels-mpd/model.json").read_text())
    r=check(legacy,"fail",2,2,expected_parts=4)
    assert r["components"]==[[["main","sm001","p001"],["main","sm001","p002"]],
                              [["main","sm002","p001"],["main","sm002","p002"]]]
    leaf={"id":"leaf","parts":[part("p",(20,0,0),"3001.dat",YAWS[1])]}
    mid={"id":"mid","submodel_instances":[inst("inner","leaf",(0,0,20),YAWS[1])]}
    nested=model([], [inst("first","mid",(0,0,0),YAWS[1]),
                      inst("second","mid",(0,-24,0),YAWS[1])], [mid,leaf])
    r=check(nested,"pass",1,1,expected_parts=2)
    assert [n["position_ldu"] for n in r["nodes"]]==[[0,0,0],[0,-24,0]]
    assert all(n["rotation"]==list(YAWS[3]) for n in r["nodes"])
    collided=deepcopy(nested)
    collided["submodels"][0]["submodel_instances"][1]["placement"]["position"]["y"]=-12
    assert len(check(collided,"fail",2,0)["body_overlaps"])==1
    for x in (-80,0,80):
        check(model([part("a",(x,0,0)),part("b",(x,-24.0000005,0))]),"pass",1,1)
    for budget in (Limits(parts=2),Limits(depth=1),Limits(visits=1),Limits(references=2),
                   Limits(definitions=1),Limits(coordinate=1)):
        target=tower if budget.parts==2 or budget.references==2 or budget.coordinate==1 else nested
        r=check(target,"partial",None,limits=budget)
        assert not r["statistics"]["complete"] and r["findings"][0]["code"]=="BV093"
    for budget in (Limits(pair_tests=0),Limits(bucket_visits=0)):
        r=check(tower,"partial",None,limits=budget)
        assert not r["statistics"]["complete"]
    dense=[PhysicalPart((str(i),),"3003.dat",Pose()) for i in range(3)]
    r=analyze(dense,Limits(pair_tests=1))
    assert r["result"]=="fail" and r["components"] is None and len(r["body_overlaps"])==1
    sparse=[PhysicalPart((f"{i:05}",),"3003.dat",Pose((i*100,0,0))) for i in range(10000)]
    r=analyze(sparse)
    assert r["statistics"]["expanded_parts"]==10000 and r["statistics"]["component_count"]==10000
    assert r["statistics"]["pair_tests"]<20000 and r["result"]=="fail"
    print("DEV-014B sparse work:",r["statistics"])
    for invalid in (model([], [inst("x","main",(0,0,0))]),
                    model([part("x",(0,0,0)),part("x",(0,0,0))]),
                    model([part("x",(0,0,0))],defs=[leaf])):
        try: expand(invalid)
        except ValueError: pass
        else: raise AssertionError("Invalid graph accepted")
    try: diagnose(tower,CAT,expected_parts=4)
    except ValueError: pass
    else: raise AssertionError("Count mismatch accepted")
    print("DEV-014B: PASS (connectivity, partial, world overlap, nested yaw, bounded spatial work)")
if __name__=="__main__":
    main()
