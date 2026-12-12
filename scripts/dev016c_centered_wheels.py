#!/usr/bin/env python3
"""C2: nested wheel pins, symmetric through-bore seats, official tyre recipes.

No runtime approval; clearance is conservative nominal envelope plus sampled
source surfaces, not full solid/elastic fit. Unresolved data stays explicit.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isfinite, hypot
from pathlib import Path
import re
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha, resolve
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, EPS, same, clip_polygon
from connection_profiles import Pose, IDENTITY, apply, multiply, transform, determinant
from dev016c_wheel_family import (axis_frame, canonical, bounds, slice_clearance,
    interface, standard_sections, PIN_SECTIONS, pair_verdict, pair_witness)

FAMILY="nested-isometric-wheel-pin-symmetric-retaining-bore-v2"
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

def isometric_pin_transform(p,r):
    """LDraw geometry may mirror a physical primitive. Accept only an
    orthogonal isometry, not a reflected model placement. Flip a local
    transverse axis solely for the Pose orthonormality check; use original
    transform for all source surfaces and record parity.
    """
    parity=determinant(r)
    require(abs(abs(parity)-1)<=1e-6,"nonunit pin transform")
    proper=r if parity>0 else multiply(r,(-1,0,0,0,1,0,0,0,1))
    Pose(p,proper)
    axis=apply(r,(0,-1,0))
    axis_frame(axis)
    return axis,("proper" if parity>0 else "mirrored_isometry")

def split_pin_mesh(z,names,ident):
    """Expand actual mesh once, assigning every triangle to body or to one
    exact nested rigid wpin2 occurrence. Preserve full source hashes and path.
    Non-isometric transforms are not admitted; their surfaces remain in body.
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
                        axis,parity=isometric_pin_transform(p,r)
                    except ValueError:
                        rejected.append({"route":next_route,"reason":"nonrigid_or_nonorthogonal_pin"})
                    else:
                        target=len(pins)
                        pins.append({"anchor":p,"outward":axis,"route":next_route,"parity":parity,"faces":[]})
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
    """Shadow sections are nominal connection semantics, not an exact mesh
    drawing. Verify the actual narrow bearings away from their transition
    and the full lip interval independently. Do not equate wider groove
    with a mismatch. Log all measured samples even on rejection.
    """
    if not centered_interface(feature):
        return [],[{"reason":"not_exact_symmetric_bore"}]
    center,ax=feature["position"],feature["axis"]
    axis_frame(ax)
    proofs=[]
    observations=[]
    for axis in (tuple(ax),neg(ax)):
        opening=add(center,mul(axis,-12.5))
        b=bounds(faces,opening,axis)
        obs={"opening":opening,"axis":axis,"bounds":b}
        observations.append(obs)
        if abs(b[0][1])>EPS or abs(b[1][1]-25)>EPS:
            obs["reason"]="opening_not_outermost_nominal_25_ldu"
            continue
        local=[tuple(canonical(p,opening,axis) for p in tri) for tri in faces]
        bearings=(0.5,5.0,9.0,16.0,20.0,24.5)
        transitions=(10.5,14.5)
        groove=(11.01,11.25,11.5,11.75,11.99,12.5,13.01,13.5,13.99)
        try:
            samples={str(t):round(slice_clearance(local,t),6) for t in sorted(set(bearings+transitions+groove))}
        except ValueError:
            obs["reason"]="missing_bore_slice"
            continue
        obs["sampled_radial_clearance"]=samples
        if not all(3.8<samples[str(t)]<4.2 for t in bearings):
            obs["reason"]="shaft_surface_mismatch"
            continue
        if not all(samples[str(t)]>3.8 for t in transitions):
            obs["reason"]="transition_obstruction"
            continue
        if not all(samples[str(t)]>lip+0.1 for t in groove):
            obs["reason"]="retaining_groove_clearance_unresolved"
            continue
        obs["reason"]="pass"
        proofs.append({"opening":opening,"insertion_axis":axis,"bounds_in_bore_frame":b,
                       "sampled_radial_clearance":samples,"bore_class":"centered_R4_11_R5_3_R4_11",
                       "allowed_dof":["rotate"],"slide":"only_selected_nominal_seat_not_arbitrary"})
    return proofs,observations

def pin_surface_proof(pin,lip):
    """Actual transformed pin surfaces: axial tip and shaft/lip radii
    cross-check the already verified F4 primitive under an isometry.
    No assumption about reflection symmetry of the entire mesh.
    """
    local=[canonical(p,pin["anchor"],pin["outward"]) for tri in pin["faces"] for p in tri]
    require(bool(local),"empty pin mesh")
    tip=max(p[1] for p in local)
    shaft=[hypot(p[0],p[2]) for p in local if abs(p[1]-11)<1e-5]
    end=[hypot(p[0],p[2]) for p in local if abs(p[1]-12)<1e-5]
    if abs(tip-12)>EPS or not shaft or not end:
        return None
    if not any(abs(v-4)<0.15 for v in shaft) or abs(max(end)-lip)>0.15 or abs(max(shaft)-lip)>0.15:
        return None
    return {"tip_axial":tip,"shaft_end_max_radius":round(max(shaft),6),"tip_max_radius":round(max(end),6)}

def local_body_limit(faces,rim,offset=(0,0,0)):
    """Clip body surfaces to the outward infinite prism swept by the full
    rim AABB. No body surface may intrude beyond the seat in this prism.
    Unlike global body AABB, distant chassis projections do not block
    seating. This is a conservative surface witness, not a solid proof.
    """
    lo,hi=rim
    lo=add(lo,offset)
    hi=add(hi,offset)
    limit=None
    for tri in faces:
        if any(max(p[j] for p in tri)<lo[j]-EPS or min(p[j] for p in tri)>hi[j]+EPS for j in (0,2)):
            continue
        poly=list(tri)
        for normal,bound in (((1,0,0),hi[0]+EPS),((-1,0,0),-lo[0]+EPS),
                             ((0,0,1),hi[2]+EPS),((0,0,-1),-lo[2]+EPS)):
            poly=clip_polygon(poly,normal,bound)
            if not poly:
                break
        if poly:
            y=max(p[1] for p in poly)
            limit=y if limit is None else max(limit,y)
    return limit

def overlaps(a,b):
    return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>EPS for i in range(3))

def checked_pair(holder,rim,offset=(0,0,0),axis=(0,1,0),used=False,*,body_faces=None):
    """Require local outward clearance and separate other pin envelopes.
    A non-mating pose is never admitted, even if it happens to be clear.
    """
    if used:
        return "occupied"
    r=rim["bounds_in_bore_frame"]
    placed=(add(r[0],offset),add(r[1],offset))
    if not same(axis,(0,1,0)):
        return "unsupported"
    if body_faces is None:
        verdict=pair_verdict(holder["body_without_pins_bounds"],r,offset,axis,used)
        if verdict!="nominal_witness":
            return verdict
    else:
        limit=local_body_limit(body_faces,r,offset)
        if limit is not None and limit>placed[0][1]+EPS:
            return "collision"
        if not same(offset,(0,0,0)) or r[0][1]<-EPS:
            return "unsupported"
    if any(overlaps(b,placed) for b in holder["other_pin_bounds"]):
        return "collision"
    return "nominal_witness"

def relative_pose(h,r):
    hm=tuple(x for v in axis_frame(h["outward"]) for x in v)
    rm=tuple(x for v in axis_frame(r["insertion_axis"]) for x in v)
    rot=multiply(transpose(hm),rm)
    return Pose(add(h["anchor"],neg(apply(rot,r["opening"]))),rot)

def witnesses(h,r,body_faces=None):
    def check(offset=(0,0,0),axis=(0,1,0),used=False):
        return checked_pair(h,r,offset,axis,used,body_faces=body_faces)
    verdict=check()
    if verdict!="nominal_witness":
        return None
    tests={"seated":verdict,"gap":check((0,4,0)),
           "offset":check((1,0,0)),"noncollinear_axis":check(axis=(1,0,0)),
           "penetration":check((0,-4,0)),"occupied":check(used=True)}
    require(all(v!="nominal_witness" for k,v in tests.items() if k!="seated"),"negative case admitted")
    pose=relative_pose(h,r)
    require(same(pose.point(r["opening"]),h["anchor"]) and same(apply(pose.rotation,r["insertion_axis"]),h["outward"]),"pose mismatch")
    return {"checks":tests,"rim_pose_relative_holder":{"position":pose.position,"rotation":pose.rotation},
            "max_body_axial_in_rim_prism":local_body_limit(body_faces,r["bounds_in_bore_frame"]) if body_faces is not None else None}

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
    holder_bodies={}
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
                        rec["pin_geometry_rejections"]=0
                        for i,p in enumerate(pins):
                            if not any(same(f["position"],p["anchor"]) and same(f["axis"],p["outward"]) for f in male):
                                continue
                            rec["matched_pin_count"]+=1
                            pin_proof=pin_surface_proof(p,lip)
                            if not pin_proof:
                                rec["pin_geometry_rejections"]+=1
                                continue
                            bb=bounds(body,p["anchor"],p["outward"])
                            others=[bounds(q["faces"],p["anchor"],p["outward"]) for j,q in enumerate(pins) if j!=i]
                            holders.setdefault(ident,[]).append({"anchor":p["anchor"],"outward":p["outward"],"route":p["route"],
                                "parity":p["parity"],"pin_surface_proof":pin_proof,
                                "body_without_pins_bounds":bb,"other_pin_bounds":others,"geometry_hashes":hashes})
                            holder_bodies.setdefault(ident,[]).append([tuple(canonical(v,p["anchor"],p["outward"]) for v in tri) for tri in body])
                    if female and re.match(r"^Wheel Rim\b"," ".join(row["description"].split()),re.I):
                        faces,hashes=source_faces(gz,names,ident)
                        observations=[]
                        for f in female:
                            proofs,obs=centered_rim_proof(faces,f,lip)
                            observations.extend(obs)
                            for proof in proofs:
                                rims.setdefault(ident,[]).append({**proof,"geometry_hashes":hashes})
                        rec["bore_observations"]=observations
                        rec["bore_rejections"]=sorted({o["reason"] for o in observations if o["reason"]!="pass"})
                    if ident in holders or ident in rims:
                        rec["status"]="scoped_interface_evidence"
                except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                    rec.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                    holders.pop(ident,None)
                    holder_bodies.pop(ident,None)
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
            for h,body_faces in zip(hs,holder_bodies[hi]):
                for r in rs:
                    w=witnesses(h,r,body_faces)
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
    require(len({tuple(p["pin_anchor"]) for p in reg["chassis_rim_witnesses"]})==4,"not all four 65202/11208 chassis pin seats corroborated")
if __name__=="__main__":
    main()
