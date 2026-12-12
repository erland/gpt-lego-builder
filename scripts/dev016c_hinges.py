#!/usr/bin/env python3
"""C4B: recover full authored finger profiles and source geometry observations.

Complementary axial intervals and official recipes are candidate evidence,
not an independent solid fit, detent, snap or runtime approval.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import acos,degrees,isfinite
from pathlib import Path
import re
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN,PIN,members,sha
from dev016a_baseline import require,write_json
from dev016a_normalize import digest,normalize
from dev016b_stud_compiler import feature_record,xyz,PYLDRAW_PIN
from dev016b_bottom_seats import source_faces,clip_polygon,same,EPS
from connection_profiles import PROFILES,Pose,apply
from dev016c_wheel_family import canonical,axis_frame,dot
from dev016c_technic_pins import polygon_radial
from dev016c_centered_wheels import neg

FAMILY="authored-finger-interval-and-source-surface-candidates-v1"
REFERENCES={"30383.dat","30386.dat","44301b.dat","44302a.dat","44302b.dat","3937.dat","3938.dat"}

def intervals(f,reverse=False):
    """Centered axial intervals, with explicit alternating roles.
    Reversing the axis also reverses interval positions (not role labels).
    """
    s=f["sequence"]
    if not f["centered"] or not s or f["first_role"] not in ("male","female"):
        return []
    if not all(isfinite(x) and x>0 for x in s): return []
    y=-sum(s)/2
    out=[]
    role=f["first_role"]
    for length in s:
        out.append((y,y+length,role))
        y+=length
        role="female" if role=="male" else "male"
    return [(-b,-a,r) for a,b,r in reversed(out)] if reverse else out

def compatible(a,b,reverse=False):
    """Only equal centered spans or a shorter complete interval nested
    in the other's complementary interval. No unmatched male overlap,
    different radius/group, partial interval coverage, or occupancy.
    """
    if (not a.get("group") or a.get("group")!=b.get("group") or
        abs(a["radius"]-b["radius"])>EPS or a.get("occupied") or b.get("occupied")):
        return []
    aa,bb=intervals(a),intervals(b,reverse)
    if not aa or not bb: return []
    matches=[]
    for lo,hi,role in aa:
        for x,y,r in bb:
            if min(hi,y)-max(lo,x)<=EPS: continue
            if role==r or abs(lo-x)>EPS or abs(hi-y)>EPS: return []
            matches.append([lo,hi,role,r])
    if not matches or abs(sum(x[1]-x[0] for x in matches)-min(sum(a["sequence"]),sum(b["sequence"])))>EPS:
        return []
    return matches

def surface_bands(faces,f):
    """Observe actual triangle surfaces in each finger interval. These
    data cannot establish material occupancy or force/retention.
    """
    local=[tuple(canonical(p,f["position"],f["axis"]) for p in tri) for tri in faces]
    evidence=[]
    for lo,hi,role in intervals(f):
        closest=None
        count=0
        for tri in local:
            if max(p[1] for p in tri)<lo+EPS or min(p[1] for p in tri)>hi-EPS: continue
            poly=clip_polygon(list(tri),(0,-1,0),-(lo+EPS))
            poly=clip_polygon(poly,(0,1,0),hi-EPS)
            if not poly: continue
            r,_=polygon_radial(poly)
            closest=r if closest is None else min(closest,r)
            if r<=f["radius"]+EPS: count+=1
        evidence.append({"interval":[lo,hi],"role":role,
                         "nearest_surface_radius":None if closest is None else round(closest,6),
                         "near_axis_surface_polygons":count})
    return evidence

def feature(f,shadow_dir):
    p=f.profile
    row=feature_record(f)
    row.update(sequence=list(p.sequence),radius=float(p.radius),first_role=str(p.first_role),
               detents=list(p.detents),radial=xyz(f.radial),
               lock_angles_status="authored_detents_present" if p.detents else "unknown")
    prov=f.connection_provenance
    if prov:
        source=prov.archive_member
        if not source and prov.path:
            try: source=str(prov.path.resolve().relative_to(shadow_dir.resolve()))
            except ValueError: source=prov.path.name
        row["origin"]={"member":source,"line":prov.line_number,"command":prov.command,
                       "include_chain":list(prov.include_chain)}
    return row

def eligible_feature(f):
    return (f["source"] in ("ldcad_shadow","ldcad_inline") and f["confidence"]==1 and
            not f["occupied"] and f["group"] and f["centered"] and f["radius"]>0 and
            bool(intervals(f)) and set(f["freedoms"]) in ({"rotate"},{"discrete_rotate"}))

def shortcut(z,names,catalog,ident):
    raw=z.read(names["parts/"+ident])
    components=[]
    for line in raw.decode("utf-8-sig").splitlines():
        f=line.split(None,14)
        if not f or f[0]=="0": continue
        if f[0]!="1" or len(f)!=15: return None
        child=f[14].replace("\\","/").lower()
        if child not in catalog["parts"] or "parts/"+child not in names: return None
        v=tuple(map(float,f[2:14]))
        pose=Pose(v[:3],v[3:])
        components.append({"id":child,"position":pose.position,"rotation":pose.rotation,
                           "root_sha256":sha256(z.read(names["parts/"+child])).hexdigest()})
    if len(components)!=2 or components[0]["id"]==components[1]["id"]: return None
    return {"id":ident,"root_sha256":sha256(raw).hexdigest(),"components":components}

def assembly_alignment(a,b,pa,pb):
    ca,cb=pa.point(a["position"]),pb.point(b["position"])
    aa,ab=apply(pa.rotation,a["axis"]),apply(pb.rotation,b["axis"])
    if not same(ca,cb): return None
    reverse=same(aa,neg(ab))
    if not reverse and not same(aa,ab): return None
    matches=compatible(a,b,reverse)
    if not matches: return None
    ra,rb=apply(pa.rotation,a["radial"]),apply(pb.rotation,b["radial"])
    angle=round(degrees(acos(max(-1,min(1,dot(ra,rb))))),6)
    return {"axis_center":ca,"axis_reversed":reverse,"complementary_intervals":matches,
            "observed_unsigned_radial_angle_deg":angle,"detent_verified":False,
            "evidence_tier":"official_recipe_and_authored_alignment_only"}

def run(catalog,archive,shadow,c1,parts_list,shadow_dir,snapshot):
    from ldraw.parts import Parts
    from ldraw.connection_types import FingerProfile
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(c1["catalog_fingerprint"]==CATALOG_PIN and c1["shadow_commit"]==PIN,"C1 source drift")
    require(sha(archive)==c1["f4_reference_source_evidence"]["geometry_sha256"],"geometry archive drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible})
    require(norm["mapping_sha256"]==snapshot["normalization_mapping_sha256"],"normalization drift")
    roots={k for k,v in norm["records"].items() if v["normalized_class"]=="physical_part_candidate" and v["normalized_id"]==k}
    c1_hinges={k for k,v in c1["records"].items() if "hinge" in v.get("feature_kinds",[])}
    targets=(c1_hinges|REFERENCES|{k for k in roots if re.match(r"^Hinge\b"," ".join(eligible[k]["description"].split()),re.I)})&set(eligible)
    parts=Parts(parts_list)
    parts.add_connection_shadow(shadow_dir)
    records,profiles,recipes,recipe_errors={},{},{},{}
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for k,v in sorted(eligible.items()):
            if v["library_type"].casefold()!="shortcut" or not re.match(r"^Hinge\b"," ".join(v["description"].split()),re.I): continue
            try:
                entry=shortcut(gz,names,catalog,k)
                if entry:
                    recipes[k]=entry
                    targets.update(x["id"] for x in entry["components"] if x["id"] in eligible)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                recipe_errors[k]=str(exc)[:180]
        for i,k in enumerate(sorted(targets)):
            if i%16==0: clear_part_geometry_cache(parts)
            row={"description":eligible[k]["description"],"status":"no_authored_finger_profile","profiles":[]}
            records[k]=row
            try:
                g=parts.geometry(k.removesuffix(".dat"))
                row.update(geometry_complete=g.complete,coverage=str(g.connection_metadata.coverage))
                fs=[feature(f,shadow_dir) for f in g.connection_metadata.features if isinstance(f.profile,FingerProfile)]
                row["profiles"]=fs
                if not g.complete or row["coverage"]!="complete":
                    row["status"]="partial_metadata_or_geometry"
                    continue
                unique={}
                for f in fs:
                    if not eligible_feature(f): continue
                    axis_frame(f["axis"])
                    # Retain exact source records above; deduplicate equivalent interfaces.
                    key=digest({k:f[k] for k in ("position","axis","radial","sequence","radius","first_role","group","detents")})
                    unique.setdefault(key,f)
                if not unique: continue
                faces,hashes=source_faces(gz,names,k)
                row["status"]="no_local_geometry_corroboration"
                for f in unique.values():
                    bands=surface_bands(faces,f)
                    # This only establishes presence of joint surfaces; even
                    # complementary bands can still collide in the actual pose.
                    if not any(x["role"]=="male" and x["near_axis_surface_polygons"] for x in bands):
                        continue
                    profiles.setdefault(k,[]).append({**f,"surface_bands":bands,"geometry_hashes":hashes})
                if k in profiles: row["status"]="finger_profile_and_local_surface_evidence"
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                profiles.pop(k,None)
    candidates=[]
    ids=sorted(profiles)
    for i,ai in enumerate(ids):
        for bi in ids[i+1:]:
            found=None
            for j,a in enumerate(profiles[ai]):
                for k,b in enumerate(profiles[bi]):
                    for reverse in (False,True):
                        matches=compatible(a,b,reverse)
                        if matches:
                            found={"first":ai,"second":bi,"first_interface":j,"second_interface":k,"axis_reversed":reverse,
                                   "complementary_intervals":matches,"group":a["group"],
                                   "evidence_tier":"metadata_and_local_geometry_fit_unverified"}
                            break
                    if found: break
                if found: break
            if found: candidates.append(found)
    alignments=[]
    for k,r in sorted(recipes.items()):
        a,b=r["components"]
        pa,pb=Pose(a["position"],a["rotation"]),Pose(b["position"],b["rotation"])
        for i,af in enumerate(profiles.get(a["id"],[])):
            for j,bf in enumerate(profiles.get(b["id"],[])):
                proof=assembly_alignment(af,bf,pa,pb)
                if proof: alignments.append({"recipe":k,"first":a["id"],"second":b["id"],"first_interface":i,"second_interface":j,**proof})
    return {"family":FAMILY,"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"pyldraw3_commit":PYLDRAW_PIN,
            "c1_record_sha256":digest(c1),"records":records,"profiles":profiles,"candidates":candidates,
            "recipes":recipes,"recipe_errors":recipe_errors,"official_alignments":alignments,
            "strict_verified_pair_count":0,"scope":"candidate evidence only; full collision, detents and physical fit unresolved"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","c1","snapshot","parts-list","shadow-dir","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    t=time.monotonic()
    c1=json.loads(a.c1.read_text())
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"inventory drift")
    result=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,c1,a.parts_list,a.shadow_dir,snapshot)
    rows=result["records"]
    candidates=result["candidates"]
    ids={p[k] for p in candidates for k in ("first","second")}
    inv={}
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for n,color,q,spare in row["expanded_rows"]:
            if not spare:
                c["total"]+=q
                c["exact_id_hinge_candidate_units"]+=q*int(n.lower()+".dat" in ids)
        inv[owner]=dict(c)
    ref=[p for p in candidates if {p["first"],p["second"]}=={"3937.dat","3938.dat"}]
    summary={"selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "profile_ids":sorted(result["profiles"]),"candidate_ids":sorted(ids),"candidate_pair_count":len(candidates),
             "candidate_group_counts":dict(Counter(p["group"] for p in candidates)),
             "official_recipe_count":len(result["recipes"]),"official_alignment_count":len(result["official_alignments"]),
             "official_alignments":result["official_alignments"][:20],"reference_pairs":ref,
             "reference_profiles":{k:[{x:f[x] for x in ("group","sequence","radius","first_role","detents","surface_bands")}
                                          for f in result["profiles"].get(k,[])] for k in sorted(REFERENCES)},
             "evidence_errors":{k:v.get("detail") for k,v in rows.items() if v["status"]=="evidence_error"},
             "inventory_exact_id_candidates":inv,"record_sha256":digest(result),
             "elapsed_seconds":round(time.monotonic()-t,2),"strict_verified_pair_count":0,"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"hinge-evidence.json",result)
    write_json(a.output/"hinge-summary.json",summary)
    print("DEV016C4B_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require(bool(ref),"actual 3937/3938 complementary finger-profile and local geometry candidate missing")
if __name__=="__main__":
    main()
