#!/usr/bin/env python3
"""DEV-015C: actual packaged CLI, deterministic model/STEP/BOM evidence."""
from copy import deepcopy
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, redirect_stderr
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import zipfile

from test_reference_acceptance import LAYOUTS, read_ldraw

ROOT=Path(__file__).resolve().parents[1]
PROFILES=("beginner","standard","experienced","expert")
CASES={"racer":9,"layered-building":57,"twin-towers":59,"tower":3}

def load(p): return json.loads(p.read_text(encoding="utf-8"))
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def fixtures(project,dest):
    base=load(project/"schemas/examples/simple-table.valid.json")
    def part(i,name,x,y,z,col=4):
        p=deepcopy(base["submodels"][0]["parts"][0])
        p.update(instance_id=i,ldraw_part=name,color=col)
        p["placement"]["position"]=dict(x=x,y=y,z=z)
        return p
    def model(label,subs):
        m=deepcopy(base)
        m["metadata"].update(model_id=label,name=label,description="DEV-015C reference")
        m["requirements"].update(source_prompt=label,design_intent="Nominal layered assembly acceptance",max_parts=100)
        m["dimensions"].update(min=dict(x=-160,y=-300,z=-100),max=dict(x=160,y=50,z=100))
        m["submodels"]=subs
        return m
    def definition(id,parts):
        return dict(id=id,name=id,parts=parts,submodel_instances=[],build_steps=[[p["instance_id"]] for p in parts])
    def layers(id,basepart,xs,zs,n):
        parts=[part(id+"-base",basepart,0,0,0,7)]
        for l in range(n):
            for x in xs:
                for z in zs:
                    parts.append(part(f"{id}-p{len(parts):03}","3003.dat",x,-24*(l+1),z,[4,1,14,15][l%4]))
        return definition(id,parts)
    child=layers("tower","3031.dat",[-20,20],[-20,20],7)
    parent=definition("main",[part("main-base","3035.dat",0,0,0,7)])
    for i,x in enumerate([-40,40]):
        parent["submodel_instances"].append(dict(instance_id=f"mount{i}",submodel_id="tower",color=16,
            placement=dict(position=dict(x=x,y=-8,z=0),rotation=[1,0,0,0,1,0,0,0,1])))
        parent["build_steps"].append([f"mount{i}"])
    refs=project/"examples/buildability-references"
    dest.mkdir()
    for label,m in {
        "racer":load(refs/"pilot-racer.json"),
        "tower":load(refs/"tower.json"),
        "layered-building":model("layered-building",[layers("main","3035.dat",[-60,-20,20,60],[-20,20],7)]),
        "twin-towers":model("twin-towers",[parent,child]),
    }.items(): save(dest/(label+".json"),m)

def metrics(model):
    defs={s["id"]:s for s in model["submodels"]}
    def expanded(s): return len(s["build_steps"])+sum(expanded(defs[i["submodel_id"]]) for i in s.get("submodel_instances",[]))
    sizes=[len(st) for s in defs.values() for st in s["build_steps"]]
    types=[]
    for s in defs.values():
        refs={p["instance_id"]:(p["ldraw_part"],p["color"]) for p in s.get("parts",[])}
        refs.update({i["instance_id"]:(i["submodel_id"],i.get("color",16)) for i in s.get("submodel_instances",[])})
        types.extend(len({refs[i] for i in st}) for st in s["build_steps"])
    return dict(local_steps=len(sizes),expanded_steps=expanded(model["submodels"][0]),
                step_sizes=sizes,max_distinct_types=max(types),distinct_types_per_step=types)

def worker(runtime,flat,refs,out):
    out.mkdir(parents=True)
    scripts=runtime/"scripts"; sys.path.insert(0,str(scripts))
    catalog=runtime/("assets/catalog.json" if flat else "catalog/catalog.json")
    assert load(catalog)["source"]["kind"]=="official_release"
    calls=0
    def run(script,*args,expected=0):
        nonlocal calls
        calls+=1
        capture=io.StringIO(); prev=sys.argv
        try:
            sys.argv=[str(scripts/script),*map(str,args)]
            with redirect_stdout(capture),redirect_stderr(capture):
                try: runpy.run_path(str(scripts/script),run_name="__main__"); code=0
                except SystemExit as exc: code=exc.code or 0
        finally: sys.argv=prev
        assert code==expected,(script,args,code,capture.getvalue())
        return capture.getvalue()
    cases={}
    for label,count in CASES.items():
        src=refs/(label+".json"); baseline=load(src)
        fmt="mpd" if len(baseline["submodels"])>1 else "ldr"
        result={}
        base_lines=base_bom=None
        for profile in ("baseline",*PROFILES):
            prefix=out/(label+"-"+profile)
            path=prefix.with_suffix(".json")
            if profile=="baseline": save(path,baseline)
            else:
                report=json.loads(run("group_build_steps.py",src,catalog,"--profile",profile,"--output",path))
                assert report["result"]=="pass" and report["reason"]!="budget_fallback",report
                repeat=out/"repeat.json"
                run("group_build_steps.py",src,catalog,"--profile",profile,"--output",repeat)
                assert path.read_bytes()==repeat.read_bytes()
                repeat.unlink()
            model=load(path)
            restored=deepcopy(model)
            for x,y in zip(restored["submodels"],baseline["submodels"],strict=True):
                assert [i for st in x["build_steps"] for i in st]==[i for st in y["build_steps"] for i in st]
                if y.get("submodel_instances"): assert x["build_steps"]==y["build_steps"]
                x["build_steps"]=y["build_steps"]
            assert restored==baseline
            stat=metrics(model)
            assert stat["expanded_steps"]<=200
            if profile!="baseline":
                limit=dict(beginner=2,standard=5,experienced=8,expert=12)[profile]
                assert max(stat["step_sizes"])<=limit
            proof=out/(prefix.name+"-validation.json")
            run("validate_model.py",path,catalog,"--report",proof)
            validation=load(proof)
            assert validation["result"]=="pass" and validation["statistics"]["expanded_parts"]==count
            assert all(validation["checks"][k]=="passed" for k in ("schema","catalog","static_structure","build_sequence","connectivity","assembly_geometry","sequence_connectivity"))
            export=prefix.with_suffix("."+fmt)
            run("export_validated_model.py",path,catalog,export,"--format",fmt)
            lines,bom=read_ldraw(export.read_bytes(),fmt)
            lines=[l for l in lines if l!="0 STEP"]
            assert sum(bom.values())==count
            if profile=="baseline": base_lines,base_bom=lines,bom
            else: assert lines==base_lines and bom==base_bom
            handoff=out/(prefix.name+"-handoff.json")
            run("renderer_handoff.py","prepare",export,"--internal-model",path,"--catalog",catalog,"--output",handoff)
            assert load(handoff)["text"].encode()==export.read_bytes()
            stat.update(parts=count,source_sha256=digest(export),model_sha256=digest(path),bom=bom,format=fmt)
            result[profile]=stat
        if label in ("layered-building","twin-towers"):
            assert result["experienced"]["expanded_steps"]<=.75*result["baseline"]["expanded_steps"],result
        if label=="tower": assert result["experienced"]["local_steps"]==result["baseline"]["local_steps"]
        cases[label]=result
    # Locked sequence and explicit cap; reject a stale export and bad intermediate.
    source=refs/"layered-building.json"
    locked=out/"locked.json"
    run("group_build_steps.py",source,catalog,"--preserve-sequence","--output",locked)
    assert load(locked)==load(source)
    limited=out/"limited.json"
    run("group_build_steps.py",source,catalog,"--max-per-step",1,"--output",limited)
    assert load(limited)==load(source)
    invalid=load(refs/"tower.json")
    steps=invalid["submodels"][0]["build_steps"]
    steps[1],steps[2]=steps[2],steps[1]
    bad=out/"bad.json"; save(bad,invalid)
    rejected=out/"rejected.json"
    run("group_build_steps.py",bad,catalog,"--output",rejected,expected=1)
    assert not rejected.exists()
    run("renderer_handoff.py","prepare",out/"racer-baseline.ldr","--internal-model",out/"racer-experienced.json","--catalog",catalog,"--output",rejected,expected=1)
    assert not rejected.exists()
    # Existing budget and mixed-direction regression, actual packaged helper.
    from group_build_steps import group_validated
    from model_validation import load_schema
    from ldraw_catalog import load_catalog
    original=load(source)
    grouped,report=group_validated(original,load_schema(runtime),load_catalog(catalog),work_limit=0)
    assert grouped==original and report["reason"]=="budget_fallback"
    save(out/"results.json",dict(cases=cases,cli_calls=calls,negative_checks="pass",budget_fallback="pass"))
    print(f"{runtime}: {len(cases)*5} model/profile cases, {calls} actual CLI calls PASS")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version")
    ap.add_argument("--scope",choices=("project","all"),default="all",help="CLI case matrix; all seven archives still checked")
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--worker",type=Path)
    ap.add_argument("--refs",type=Path)
    ap.add_argument("--flat",action="store_true")
    args=ap.parse_args()
    if args.worker:
        worker(args.worker,args.flat,args.refs,args.output);return
    assert args.version
    dest=args.output.resolve();dest.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as td:
        w=Path(td); runtimes={}
        for target,(layout,flat) in LAYOUTS.items():
            archive=ROOT/"dist"/f"lego-modellbyggaren-{target}-{args.version}.zip"
            with zipfile.ZipFile(archive) as z:
                assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
                assert all(not Path(n).is_absolute() and ".." not in Path(n).parts for n in z.namelist())
                z.extractall(w/target)
            runtimes[target]=(w/target/layout,flat)
        refs=dest/"fixtures";fixtures(runtimes["project"][0],refs)
        def execute(target):
            runtime,flat=runtimes[target]
            cmd=[sys.executable,"-B",str(Path(__file__).resolve()),"--worker",str(runtime),"--refs",str(refs),"--output",str(dest/target)]
            if flat: cmd+=["--flat"]
            p=subprocess.run(cmd,cwd=w,capture_output=True,text=True,timeout=240,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
            assert p.returncode==0,(target,p.stdout,p.stderr)
            print(p.stdout.strip(),flush=True)
            return target,load(dest/target/"results.json")
        with ThreadPoolExecutor(max_workers=4) as pool:
            targets=LAYOUTS if args.scope=='all' else ('project',)
            result=dict(pool.map(execute,targets))
        assert all(r==result["project"] for r in result.values())
        save(dest/"summary.json",dict(result="pass",version=args.version,acceptance_scope=args.scope,archive_integrity_targets=list(runtimes),targets=list(result),
            total_cli_calls=sum(r["cli_calls"] for r in result.values()),**result["project"]))
    print("DEV-015C actual packaged model acceptance: PASS")
if __name__=="__main__": main()
