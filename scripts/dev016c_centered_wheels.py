#!/usr/bin/env python3
"""C2: nested wheel pins, symmetric through-bore seats, official tyre recipes.

No runtime approval; clearance is conservative nominal envelope plus sampled
source surfaces, not full solid/elastic fit. Unresolved data stays explicit.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha, resolve
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, EPS, same
from connection_profiles import Pose, IDENTITY, apply, multiply, transform
from dev016c_wheel_family import (axis_frame, canonical, bounds, slice_clearance,
    interface, standard_sections, PIN_SECTIONS, pair_verdict, pair_witness)

FAMILY="nested-rigid-wheel-pin-symmetric-retaining-bore-v1"
CENTERED=[("round",4,11,False),("round",5,3,False),("round",4,11,False)]
PIN_PATH="p/wpin2.dat"

def neg(v):
    return tuple(-x for x in v)

def add(a,b):
    return tuple(x+y for x,y in zip(a,b))

def mul(v,k):
    return tuple(x*k for x in v)

def transpose(m):
    return tuple(m[j*3+i] for i in range(3) for j in range(3))

def centered_interface(f):
    return (f["kind"]=="pin_hole" and f["role"]=="female" and f["source"] in ("ldcad_shadow","ldcad_inline")
            and f["confidence"]==1 and not f["occupied"] and f["centered"]
            and not f.get("group") and f.get("caps")=="none"
            and set(f.get("freedoms",[]))=={"rotate","slide"} and standard_sections(f,CENTERED))

def split_pin_mesh(z,names,ident):
    """Expand actual mesh once, assigning every triangle to body or to one
    exact nested rigid wpin2 occurrence. Preserve full source hashes and path.
    Improper transforms are not admitted; their surfaces remain in body.
    """
    hashes={}
    body=[]
    pins=[]
    rejected=[]
    calls=0
    known=set(names)
    def walk(path,pos,mat,trail,route,owner):
        nonlocal calls
        calls+=1
        require(calls<=30000 and len(trail)<32 and path not in trail,"geometry recursion budget/cycle")
        raw=z.read(names[path])
        require(len(raw)<=2_000_000,"geometry member budget")
        hashes[path]=sha256(raw).hexdigest()
        for i,line in enumerate(raw.decode("utf-8-sig").splitlines(),1):
            f=line.split()
            if not f:
                continue
            if f[0]=="0":
                require(not any(x in f[1:3] for x in ("!TEXMAP","!DATA")),"unhandled conditional geometry")
                continue
            if f[0]=="1":
                require(len(f)>=15,"bad geometry reference")
                child,err=resolve(" ".join(f[14:]),path,known)
                require(child is not None,("unresolved geometry",path,err))
                v=tuple(map(float,f[2:14]))
                require(all(map(isfinite,v)),"nonfinite transform")
                p=transform(pos,mat,v[:3])
                r=multiply(mat,v[3:])
                next_route=(*route,(path,i))
                target=owner
                if child==PIN_PATH and owner is None:
                    try:
                        pose=Pose(p,r)
                        axis=apply(pose.rotation,(0,-1,0))
                        axis_frame(axis)
                    except ValueError:
                        rejected.append({"route":next_route,"reason":"nonrigid_or_nonorthogonal_pin"})
                    else:
                        target=len(pins)
                        pins.append({"anchor":p,"outward":axis,"route":next_route,"faces":[]})
                walk(child,p,r,(*trail,path),next_route,target)
            elif f[0] in ("3","4"):
                require(len(f)==2+int(f[0])*3,"bad surface")
                v=tuple(map(float,f[2:]))
                require(all(map(isfinite,v)),"nonfinite surface")
                pts=tuple(transform(pos,mat,v[j:j+3]) for j in range(0,len(v),3))
                out=body if owner is None else pins[owner]["faces"]
                out.append(pts[:3])
                if len(pts)==4:
                    out.append((pts[0],pts[2],pts[3]))
                require(len(body)+sum(len(p["faces"]) for p in pins)<=150000,"surface budget")
            else:
                require(f[0] in ("2","5"),"unsupported geometry record")
    walk("parts/"+ident,(0,0,0),IDENTITY,(),(),None)
    require(bool(body),"missing non-pin body")
    return body,pins,rejected,dict(sorted(hashes.items()))

def centered_rim_proof(faces,feature,lip):
    if not centered_interface(feature):
        return [],"not_exact_symmetric_bore"
    center,ax=feature["position"],feature["axis"]
    axis_frame(ax)
    proofs=[]
    reasons=[]
    for axis in (tuple(ax),neg(ax)):
        opening=add(center,mul(axis,-12.5))
        b=bounds(faces,opening,axis)
        if abs(b[0][1])>EPS or abs(b[1][1]-25)>EPS:
            reasons.append("opening_not_outermost_nominal_25_ldu")
            continue
        local=[tuple(canonical(p,opening,axis) for p in tri) for tri in faces]
        try:
            samples={str(t):round(slice_clearance(local,t),6) for t in (0.5,5.0,10.5,11.25,11.75,12.5,13.75,14.5,24.5)}
        except ValueError:
            reasons.append("missing_bore_slice")
            continue
        if not all(3.8<samples[str(t)]<4.2 for t in (0.5,5.0,10.5,14.5,24.5)):
            reasons.append("shaft_surface_mismatch")
            continue
        if not all(samples[str(t)]>lip+0.1 for t in (11.25,11.75,12.5,13.75)):
            reasons.append("retaining_groove_clearance_unresolved")
            continue
        proofs.append({"opening":opening,"insertion_axis":axis,"bounds_in_bore_frame":b,
                       "sampled_radial_clearance":samples,"bore_class":"centered_R4_11_R5_3_R4_11",
                       "allowed_dof":["rotate"],"slide":"only_selected_nominal_seat_not_arbitrary"})
    return proofs,sorted(set(reasons))

def overlaps(a,b):
    return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>EPS for i in range(3))

def checked_pair(holder,rim,offset=(0,0,0),axis=(0,1,0),used=False):
    """Separate pin subtrees prevent unrelated wheel pins from inflating
    the body's global envelope. Body still must be behind the selected seat.
    Other pin envelopes must not overlap the complete rim envelope.
    """
    r=rim["bounds_in_bore_frame"]
    v=pair_verdict(holder["body_without_pins_bounds"],r,offset,axis,used)
    if v!="nominal_witness":
        return v
    if any(overlaps(b,r) for b in holder["other_pin_bounds"]):
        return "collision"
    return v

def relative_pose(h,r):
    hm=tuple(x for v in axis_frame(h["outward"]) for x in v)
    rm=tuple(x for v in axis_frame(r["insertion_axis"]) for x in v)
    rot=multiply(transpose(hm),rm)
    return Pose(add(h["anchor"],neg(apply(rot,r["opening"]))),rot)

def witnesses(h,r):
    verdict=checked_pair(h,r)
    if verdict!="nominal_witness":
        return None
    tests={"seated":verdict,"gap":checked_pair(h,r,(0,4,0)),
           "offset":checked_pair(h,r,(1,0,0)),"noncollinear_axis":checked_pair(h,r,axis=(1,0,0)),
           "penetration":checked_pair(h,r,(0,-4,0)),"occupied":checked_pair(h,r,used=True)}
    require(all(v!="nominal_witness" for k,v in tests.items() if k!="seated"),"negative case admitted")
    pose=relative_pose(h,r)
    require(same(pose.point(r["opening"]),h["anchor"]) and same(apply(pose.rotation,r["insertion_axis"]),h["outward"]),"pose mismatch")
    return {"checks":tests,"rim_pose_relative_holder":{"position":pose.position,"rotation":pose.rotation}}

def recipe(z,names,catalog,ident):
    """Read official shortcut recipe, not heuristic inferred tyre matching.
    An official recipe is distinct from independently proven tyre fit.
    """
    raw=z.read(names["parts/"+ident])
    components=[]
    for line in raw.decode("utf-8-sig").splitlines():
        f=line.split(None,14)
        if not f or f[0]=="0":
            continue
        if f[0]!="1" or len(f)!=15:
            return None
        child=f[14].replace("\\","/").lower()
        if child not in catalog["parts"] or "parts/"+child not in names:
            return None
        v=tuple(map(float,f[2:14]))
        pose=Pose(v[:3],v[3:])
        name=" ".join(catalog["parts"][child]["description"].split())
        role="rim" if re.match(r"^Wheel Rim\b",name,re.I) else "tyre" if re.match(r"^(Tyre|Tire)\b",name,re.I) else None
        if not role:
            return None
        components.append({"id":child,"role":role,"position":pose.position,"rotation":pose.rotation,
                           "color":f[1],"sha256":sha256(z.read(names["parts/"+child])).hexdigest()})
    if len(components)!=2 or {c["role"] for c in components}!={"rim","tyre"}:
        return None
    return {"official_shortcut":ident,"root_sha256":sha256(raw).hexdigest(),"components":components,
            "evidence_tier":"official_two_component_recipe_only","tyre_fit_independently_verified":False}

def run(catalog,archive,shadow,c1):
    require(catalog["source"]["fingerprint"]==CATALOG_PIN and catalog["source"]["kind"]=="official_release","catalog drift")
    require(c1["catalog_fingerprint"]==CATALOG_PIN and c1["shadow_commit"]==PIN,"C1 source drift")
    require(sha(archive)==c1["f4_reference_source_evidence"]["geometry_sha256"],"geometry archive drift")
    lip=max(v["tip_max_radius"] for v in c1["f4_reference_source_evidence"]["pin_sections"].values())
    holders={}
    rims={}
    records={}
    recipes={}
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for ident,row in sorted(c1["records"].items()):
            fs=row.get("mechanical_features",[])
            male=[f for f in fs if interface(f,"male",PIN_SECTIONS)]
            female=[f for f in fs if centered_interface(f)]
            # Actual complete metadata is mandatory for pair witnesses; official
            # recipes may be documented even if tyre metadata is partial.
            if row["status"]=="mechanical_candidate" and (male or female):
                rec={"status":"no_conservative_witness","male_metadata_count":len(male),"centered_bore_metadata_count":len(female)}
                records[ident]=rec
                try:
                    if male:
                        body,pins,rejected,hashes=split_pin_mesh(gz,names,ident)
                        rec["nested_pin_count"]=len(pins)
                        rec["rejected_pin_instances"]=rejected
                        rec["matched_pin_count"]=0
                        for i,p in enumerate(pins):
                            if not any(same(f["position"],p["anchor"]) and same(f["axis"],p["outward"]) for f in male):
                                continue
                            rec["matched_pin_count"]+=1
                            bb=bounds(body,p["anchor"],p["outward"])
                            if bb[1][1]>EPS:
                                continue
                            require(bool(p["faces"]),"empty pin mesh")
                            others=[bounds(q["faces"],p["anchor"],p["outward"]) for j,q in enumerate(pins) if j!=i]
                            holders.setdefault(ident,[]).append({"anchor":p["anchor"],"outward":p["outward"],"route":p["route"],
                                "body_without_pins_bounds":bb,"other_pin_bounds":others,"geometry_hashes":hashes})
                    if female and re.match(r"^Wheel Rim\b"," ".join(row["description"].split()),re.I):
                        faces,hashes=source_faces(gz,names,ident)
                        reasons=[]
                        for f in female:
                            proofs,why=centered_rim_proof(faces,f,lip)
                            reasons.extend(why)
                            for proof in proofs:
                                rims.setdefault(ident,[]).append({**proof,"geometry_hashes":hashes})
                        rec["bore_rejections"]=sorted(set(reasons))
                    if ident in holders or ident in rims:
                        rec["status"]="scoped_interface_evidence"
                except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                    rec.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                    holders.pop(ident,None)
                    rims.pop(ident,None)
        # Discover all official wheel/tyre shortcuts, not just C1 samples.
        recipe_errors={}
        for ident,meta in sorted(catalog["parts"].items()):
            if (not meta["usable_as_model_part"] or meta["library_type"].casefold()!="shortcut"
                    or not re.match(r"^Wheel Rim\b"," ".join(meta["description"].split()),re.I)):
                continue
            try:
                entry=recipe(gz,names,catalog,ident)
                if entry:
                    recipes[ident]=entry
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                recipe_errors[ident]=str(exc)[:180]
    pairs=[]
    for hi,hs in sorted(holders.items()):
        for ri,rs in sorted(rims.items()):
            for h in hs:
                for r in rs:
                    w=witnesses(h,r)
                    if w:
                        pairs.append({"holder":hi,"rim":ri,"pin_anchor":h["anchor"],"pin_axis":h["outward"],
                                      "rim_opening":r["opening"],"rim_axis":r["insertion_axis"],**w})
    return {"family":FAMILY,"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"c1_record_sha256":digest(c1),
            "records":records,"holders":holders,"rims":rims,"pairs":pairs,"recipes":recipes,"recipe_errors":recipe_errors}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","c1","snapshot","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    t=time.monotonic()
    c1=json.loads(a.c1.read_text())
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"inventory drift")
    result=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,c1)
    pairs=result["pairs"]
    verified={p[k] for p in pairs for k in ("holder","rim")}
    c1_ids={p[k] for p in c1["pairs"] for k in ("holder","rim")}
    inv={}
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for n,color,q,spare in row["expanded_rows"]:
            if not spare:
                c["total"]+=q
                c["c1_c2_union_exact_id_witness_units"]+=q*int(n.lower()+".dat" in (verified|c1_ids))
                c["c2_incremental_exact_id_witness_units"]+=q*int(n.lower()+".dat" in verified-c1_ids)
        inv[owner]=dict(c)
    reg={"chassis_record":result["records"].get("65202.dat"),
         "rim_record":result["records"].get("11208.dat"),
         "chassis_rim_witnesses":[p for p in pairs if p["holder"]=="65202.dat" and p["rim"]=="11208.dat"],
         "official_recipe":result["recipes"].get("11208c01.dat")}
    summary={"selected_ids":len(result["records"]),"status_counts":dict(Counter(v["status"] for v in result["records"].values())),
             "nested_holder_ids":sorted(result["holders"]),"centered_bore_ids":sorted(result["rims"]),
             "witness_holder_ids":sorted({p["holder"] for p in pairs}),"witness_rim_ids":sorted({p["rim"] for p in pairs}),
             "pair_witness_count":len(pairs),"official_recipe_count":len(result["recipes"]),
             "recipe_errors":result["recipe_errors"],"regression_60312":reg,"inventory_exact_id_candidates":inv,
             "record_sha256":digest(result),"elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"mechanical-centered-evidence.json",result)
    write_json(a.output/"mechanical-centered-summary.json",summary)
    print("DEV016C2_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require("65202.dat" in result["records"] and "11208.dat" in result["records"],"60312 observations missing")
    require(bool(reg["official_recipe"]),"official 11208c01 rim/tyre recipe missing")
    require({c["id"] for c in reg["official_recipe"]["components"]}=={"11208.dat","11209.dat"},"60312 shortcut components differ")
    require("11208.dat" in result["rims"],"centered 11208 source geometry not corroborated")
    require(bool(pairs),"no centered bore pair witness")
if __name__=="__main__":
    main()
