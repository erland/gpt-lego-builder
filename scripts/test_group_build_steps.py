#!/usr/bin/env python3
"""Grouping regressions with actual fixture catalog and full delivery gate."""
from copy import deepcopy
import json
from pathlib import Path
from group_build_steps import group_validated, compatible, Budget
from connection_profiles import place, Pose
from model_validation import load_schema, validate_model
from ldraw_catalog import load_catalog

ROOT=Path(__file__).resolve().parents[1]
schema=load_schema(ROOT)
catalog=load_catalog(ROOT/"catalog/catalog.json")
fixture=catalog["source"]["kind"]=="fixture"
base=json.loads((ROOT/"schemas/examples/simple-table.valid.json").read_text())
s=base["submodels"][0]
def part(i,x,y,z=0,kind="3003.dat"):
    p=deepcopy(s["parts"][0])
    p.update(instance_id=i,ldraw_part=kind)
    p["placement"]["position"]=dict(x=x,y=y,z=z)
    return p
s["parts"] += [part("left",-20,-24),part("right",20,-24)]
s["build_steps"]=[["p001"],["left"],["right"]]
original=deepcopy(base)
def group(m,**kw): return group_validated(m,schema,catalog,allow_fixture=fixture,**kw)
for profile in ("beginner","standard","experienced","expert"):
    out,r=group(base,profile=profile)
    assert r["before_steps"]==3 and r["after_steps"]==2,(profile,r)
    assert out["submodels"][0]["build_steps"]==[["p001"],["left","right"]]
    restored=deepcopy(out); restored["submodels"][0]["build_steps"]=s["build_steps"]
    assert restored==original and base==original
    assert group(out,profile=profile)[0]==out
    assert validate_model(out,schema,catalog,allow_fixture=fixture)["result"]=="pass"
assert group(base,max_per_step=1)[0]==base
assert group(base,preserve_sequence=True)[0]==base
assert group(base,work_limit=0)[1]["reason"]=="budget_fallback"
try: group(base,max_per_step=0)
except ValueError: pass
else: raise AssertionError("invalid cap")
stack=deepcopy(base)
stack["submodels"][0]["parts"][2]["placement"]["position"].update(x=-20,y=-48)
assert group(stack)[0]==stack # second new brick depends on first
mixed=deepcopy(base)
mixed["submodels"][0]["parts"][2]["placement"]["position"].update(x=20,y=24)
assert group(mixed)[0]==mixed # opposite insertion directions
invalid=deepcopy(stack)
invalid["submodels"][0]["build_steps"]=[["p001"],["right"],["left"]]
try: group(invalid)
except ValueError: pass
else: raise AssertionError("must not hide invalid intermediate state")
unknown=deepcopy(base); unknown["submodels"][0]["parts"][2]["ldraw_part"]="999999999.dat"
try: group(unknown)
except ValueError: pass
else: raise AssertionError("unknown baseline")
# Explicitly oversized existing group is not silently split.
grouped=group(base)[0]
try: group(grouped,max_per_step=1)
except ValueError: pass
else: raise AssertionError("explicit cap")
# Real wheel pilot only in official catalog, preserved geometry.
if not fixture:
    racer=json.loads((ROOT/"examples/buildability-references/pilot-racer.json").read_text())
    out,r=group(racer)
    assert r["after_steps"]<r["before_steps"],r
    assert out["submodels"][0]["build_steps"][0]==["front"]
    assert [i for st in out["submodels"][0]["build_steps"] for i in st]==[i for st in racer["submodels"][0]["build_steps"] for i in st]
    print("Racer grouping:",r)
print("DEV-015B grouping tests: PASS")
