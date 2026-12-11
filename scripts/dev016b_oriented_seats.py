#!/usr/bin/env python3
"""B2B: oriented exterior stud faces, experimental only.

Use six rigid face coordinate frames and the existing B2A independent surface
and seating checks. Never infer that an arbitrary recess or another face is
clear, or that a successful single-interface witness approves a whole part.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize
from dev016b_stud_compiler import feature_record, xyz
from dev016b_bottom_seats import (EPS, same, close, source_faces, core_intrusion,
                                  clip_polygon, bottom_seats, witnesses)
from connection_profiles import IDENTITY, PROFILES, YAWS, Pose, apply, multiply, box_at
from read_shadow_connectors import Reader

FAMILY="oriented-exterior-stud-face-witness-v4"
# target-local -> canonical face coordinates. Each proper rigid frame maps
# the indicated raw Shadow +Y axis to canonical +Y, never reflects a part.
# pyldraw3 normalizes LDCad local -Y to its public feature-axis convention.
FRAMES=(
    IDENTITY,
    (1,0,0,0,-1,0,0,0,-1),
    (0,-1,0,1,0,0,0,0,1),
    (0,1,0,-1,0,0,0,0,1),
    (1,0,0,0,0,1,0,-1,0),
    (1,0,0,0,0,-1,0,1,0),
)
SELECT=re.compile(r"^(?:Bracket|Brick|Plate|Tile|Slope Brick)\b",re.I)

def selected(description):
    return bool(SELECT.search(" ".join(description.split())))

def frame_inputs(frame,bounds,faces,rows,features,studs):
    return (box_at(Pose(rotation=frame),*bounds),
            [tuple(apply(frame,p) for p in tri) for tri in faces],
            [{**c,"position":apply(frame,c["position"]),"rotation":multiply(frame,c["rotation"])} for c in rows],
            [{**f,"position":apply(frame,f["position"]),"axis":apply(frame,f["axis"])} for f in features],
            [(apply(frame,p),apply(frame,up)) for p,up in studs])

def male_centres(bounds,rows,features,studs):
    """Match independently traversed rigid stud.dat/stud2.dat references against
    pyldraw3's primitive (-Y, centered) or authored (-Y, entry) convention.
    Only global outermost face; actual source geometry is checked separately.
    """
    plane=bounds[0][1]+4
    raw={tuple(p) for p,up in studs if same(up,(0,-1,0)) and close(p[1],plane)}
    accepted=set()
    for p in raw:
        for f in features:
            if not (f["kind"]=="stud" and f["role"]=="male"
                    and f["confidence"]==1 and not f["occupied"]
                    and not f.get("group") and "slide" not in f.get("freedoms",[])
                    and same(p,f["position"]) and len(f.get("sections",[]))==1
                    and f["sections"][0][0]=="round" and close(f["sections"][0][1],6)
                    and close(f["sections"][0][2],4) and not f["sections"][0][3]):
                continue
            primitive=(f["source"]=="primitive" and f["centered"] and same(f["axis"],(0,-1,0)))
            authored=(f["source"] in ("ldcad_shadow","ldcad_inline") and not f["centered"]
                      and same(f["axis"],(0,-1,0)) and f.get("caps")=="one")
            if primitive or authored:
                accepted.add(p)
                break
    return sorted(accepted),sorted(raw-accepted)

def authored_receivers(bounds,features):
    """Complete pyldraw3 authored metadata, independently corroborated by
    actual source surfaces later. NOT a second-parser match or whole-part
    approval. Retain distinction when legacy reader cannot resolve a part.
    """
    out={}
    for f in features:
        s=f.get("sections",[])
        p=tuple(f["position"])
        if (f["kind"]=="stud_receptacle" and f["role"]=="female"
                and f["source"] in ("ldcad_shadow","ldcad_inline")
                and f["confidence"]==1 and not f["occupied"] and not f["centered"]
                and not f.get("group") and "slide" not in f.get("freedoms",[])
                and f.get("caps")=="one" and same(f["axis"],(0,-1,0))
                and close(p[1],bounds[1][1]) and len(s)==1
                and s[0][0] in ("round","square") and close(s[0][1],6)
                and s[0][2]>=4 and not s[0][3]):
            out[p]={"position":p,"shape":"R" if s[0][0]=="round" else "S",
                    "metadata_source":f["source"]}
    return [out[k] for k in sorted(out)]

def protrusions_only_studs(faces,centres,plane):
    """Clip ALL target surfaces protruding beyond seat plane. Every clipped
    polygon must fit in one proven nominal stud cylinder; convexity makes
    vertex checks sufficient for each polygon. No general collision bypass.
    """
    if not centres:
        return False
    observed=set()
    for tri in faces:
        if min(p[1] for p in tri)>=plane-EPS:
            continue
        poly=clip_polygon(list(tri),(0,1,0),plane-EPS)
        if not poly:
            continue
        matched=[i for i,(x,y,z) in enumerate(centres)
                 if all((p[0]-x)**2+(p[2]-z)**2<=(6+EPS)**2 and p[1]>=plane-4-EPS for p in poly)]
        if len(matched)!=1:
            return False
        observed.add(matched[0])
    return len(observed)==len(centres)

def male_pair(bounds,centres,upper,position,rotation=IDENTITY):
    if rotation not in YAWS or not centres:
        return "unsupported",0
    plane=bounds[0][1]+4
    pose=Pose(position,rotation)
    a,b=box_at(pose,(-upper.x_half,0,-upper.z_half),(upper.x_half,upper.height,upper.z_half))
    target_low=(bounds[0][0],plane,bounds[0][2])
    if all(min(b[i],bounds[1][i])-max(a[i],target_low[i])>EPS for i in range(3)):
        return "collision",0
    if not close(b[1],plane):
        return "unsupported",0
    seats=list(map(pose.point,upper.seating_centres))
    count=0
    for p in centres:
        if p[0]+6<=a[0] or p[0]-6>=b[0] or p[2]+6<=a[2] or p[2]-6>=b[2]:
            continue
        if not any(same(p,q) for q in seats):
            return "unsupported",0
        count+=1
    return ("nominal_witness",count) if count else ("unsupported",0)

def male_witnesses(bounds,centres):
    upper=PROFILES["3022.dat"]
    positions=set()
    for p in centres:
        for yaw in YAWS:
            for local in upper.seating_centres:
                q=apply(yaw,local)
                positions.add((tuple(p[i]-q[i] for i in range(3)),yaw))
    result=[]
    for pos,yaw in sorted(positions):
        verdict,count=male_pair(bounds,centres,upper,pos,yaw)
        if verdict!="nominal_witness":
            continue
        checks={
            "seated":verdict,
            "gap":male_pair(bounds,centres,upper,(pos[0],pos[1]-8,pos[2]),yaw)[0],
            "penetration":male_pair(bounds,centres,upper,(pos[0],pos[1]+2,pos[2]),yaw)[0],
            "half_stud":male_pair(bounds,centres,upper,(pos[0]+10,pos[1],pos[2]),yaw)[0],
            "inverted":male_pair(bounds,centres,upper,pos,FRAMES[1])[0]}
        if checks!={"seated":"nominal_witness","gap":"unsupported","penetration":"collision",
                    "half_stud":"unsupported","inverted":"unsupported"}:
            continue
        result.append({"reference":"3022.dat","reference_position_in_face_frame":pos,
                       "reference_rotation_in_face_frame":yaw,"contacts":count,"checks":checks})
    return result

def analyze_faces(bounds,faces,rows,features,studs,legacy_issues=()):
    accepted=[]
    rejected=Counter()
    for frame in FRAMES:
        b,mesh,r,f,s=frame_inputs(frame,bounds,faces,rows,features,studs)
        female,planes,unmatched=bottom_seats(r,[x for x in f if x["kind"]!="stud_receptacle" or same(x["axis"],(0,-1,0))],b[1])
        tier="independent_shadow_and_surface"
        if legacy_issues:
            # A complete primary report and independent source mesh may
            # produce a scoped hypothesis, not verified second-parser data.
            # Do not silently suppress contradictions from a complete legacy read.
            female=authored_receivers(b,f)
            planes=sorted({x["position"][1] for x in female})
            unmatched=[]
            tier="authored_and_surface_only_legacy_unresolved"
        if female and not unmatched:
            if any(core_intrusion(mesh,v["position"]) for v in female):
                rejected["female_core_surface_intrusion"]+=1
            else:
                try:
                    ws=witnesses(b,female)
                except (ValueError,AssertionError):
                    ws=[]
                if ws:
                    accepted.append({"frame":frame,"role":"receiver","evidence_tier":tier,"centres":female,"planes":planes,
                                     "witnesses":ws})
                else:
                    rejected["female_no_conservative_witness"]+=1
        elif unmatched:
            rejected["female_metadata_mismatch"]+=1
        male,unmatched_m=male_centres(b,r,f,s)
        if male and not unmatched_m:
            if not protrusions_only_studs(mesh,male,b[0][1]+4):
                rejected["male_unexplained_protrusion"]+=1
            else:
                ws=male_witnesses(b,male)
                if ws:
                    accepted.append({"frame":frame,"role":"stud","evidence_tier":"independent_rigid_stud_primitive_and_surface","centres":male,"witnesses":ws})
                else:
                    rejected["male_no_conservative_witness"]+=1
        elif unmatched_m:
            rejected["male_metadata_or_primitive_mismatch"]+=1
    return accepted,dict(rejected)

def select_targets(eligible,records,candidates=None):
    roots={k for k,v in eligible.items() if records[k]["normalized_id"]==k
           and records[k]["normalized_class"]=="physical_part_candidate"}
    targets={k for k in roots if selected(eligible[k]["description"])}
    if candidates is not None:
        require(set(candidates["raw"])==set(eligible),"catalog candidate partition drift")
        require(candidates["catalog_fingerprint"]==CATALOG_PIN and candidates["shadow_commit"]==PIN,
                "catalog candidate source drift")
        require(set(candidates["extracted"])==roots,"catalog candidate root partition drift")
        targets.update(k for k in roots if candidates["raw"][k]["status"] in
                       ("stud_candidate","verified_rectangular_experimental"))
    return sorted(targets)

def run(catalog,archive,shadow_zip,parts_lst,shadow_dir,frozen,*,probe=False,candidates=None):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(sha(archive)==frozen["geometry_archive_sha256"],"geometry archive drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    records=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible})
    require(records["mapping_sha256"]==frozen["normalization_mapping_sha256"],"normalization drift")
    if candidates is not None:
        require(candidates["normalization_mapping_sha256"]==frozen["normalization_mapping_sha256"],"candidate normalization drift")
    targets=select_targets(eligible,records["records"],candidates)
    # Required representative extraction, not an admission allowlist.
    representatives={"3022.dat","4070.dat","99781.dat"}
    require(representatives<=set(targets),"reference selection missing")
    if probe:
        targets=sorted(representatives)
    parts=Parts(parts_lst)
    parts.add_connection_shadow(shadow_dir)
    output={}
    with zipfile.ZipFile(shadow_zip) as sz,zipfile.ZipFile(archive) as gz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        reader=Reader(sz,gz,members(sz,"shadow/",32*1024*1024),names)
        for i,ident in enumerate(targets):
            if i%32==0:
                clear_part_geometry_cache(parts)
                reader.cache.clear()
            row={"description":eligible[ident]["description"],"status":"unresolved"}
            output[ident]=row
            try:
                g=parts.geometry(ident.removesuffix(".dat"))
                fs=[feature_record(f) for f in g.connection_metadata.features]
                row.update(coverage=str(g.connection_metadata.coverage),geometry_complete=g.complete,
                           feature_kinds=sorted({f["kind"] for f in fs}))
                if not g.complete or row["coverage"]!="complete" or not g.bounds:
                    row["status"]="incomplete_geometry_or_metadata"
                    continue
                bounds=(xyz(g.bounds.min),xyz(g.bounds.max))
                row["bounds"]=bounds
                reader.work=0
                rows,issues=reader.read("parts/"+ident)
                row["shadow_issues"]=sorted(issues)
                # The old research reader is not the primary parser. Its
                # unresolved state remains explicit on each receiver tier.
                # Independent male evidence comes from actual rigid stud.dat
                # references, not from skipped legacy records.
                independent=[]
                faces,hashes=source_faces(gz,names,ident,stud_refs=independent)
                points=[p for tri in faces for p in tri]
                limits=(tuple(min(p[j] for p in points) for j in range(3)),
                        tuple(max(p[j] for p in points) for j in range(3)))
                require(all(same(a,b) for a,b in zip(limits,bounds)),"independent bounds mismatch")
                studs=[(tuple(p),tuple(q[i]-p[i] for i in range(3))) for p,q,_ in independent]
                accepted,rejected=analyze_faces(bounds,faces,rows,fs,studs,issues)
                if ident in representatives:
                    row["male_probe"]={"independent_studs":studs,"primary_male_features":[f for f in fs if f["kind"]=="stud"],
                                       "legacy_male_rows":[c for c in rows if c["gender"]=="M"]}
                row.update(geometry_files_sha256=hashes,triangle_count=len(faces),faces=accepted,rejections=rejected,
                           status="experimental_oriented_witness" if accepted else "no_conservative_witness")
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
    require(set(output)==set(targets),"target partition mismatch")
    return {"family":FAMILY,"scope":"experimental external face witnesses, no production approval",
            "catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"records":output}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","baseline-results","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--probe",action="store_true",help="Fast real-source reference acceptance before broad compilation")
    p.add_argument("--catalog-candidates",type=Path,help="Same-run full B1 extraction; broaden beyond description families")
    a=p.parse_args()
    t=time.monotonic()
    evidence=json.loads(a.baseline_results.read_text())["raw_catalog"]
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"inventory drift")
    frozen={"geometry_archive_sha256":evidence["geometry_archive_sha256"],"normalization_mapping_sha256":snapshot["normalization_mapping_sha256"]}
    result=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,frozen,probe=a.probe,candidates=json.loads(a.catalog_candidates.read_text()) if a.catalog_candidates else None)
    rows=result["records"]
    passed={k for k,v in rows.items() if v["status"]=="experimental_oriented_witness"}
    side={k for k in passed if any(f["frame"] not in FRAMES[:2] for f in rows[k]["faces"])}
    male={k for k in passed if any(f["role"]=="stud" for f in rows[k]["faces"])}
    side_male={k for k in passed if any(f["role"]=="stud" and f["frame"] not in FRAMES[:2] for f in rows[k]["faces"])}
    strict={k for k in passed if any(f["evidence_tier"]!="authored_and_surface_only_legacy_unresolved" for f in rows[k]["faces"])}
    primary_only=passed-strict
    tiers=Counter(f["evidence_tier"] for k in passed for f in rows[k]["faces"])
    summary={"scope":"reference_probe" if a.probe else "catalog_stud_candidates" if a.catalog_candidates else "selected_families","selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "experimental_witness_ids":sorted(passed),"side_witness_ids":sorted(side),
             "male_witness_ids":sorted(male),"side_male_witness_ids":sorted(side_male),
             "strict_independent_witness_ids":sorted(strict),"primary_only_witness_ids":sorted(primary_only),
             "face_evidence_tiers":dict(tiers),
             "face_count":sum(len(rows[k]["faces"]) for k in passed),
             "witness_count":sum(len(f["witnesses"]) for k in passed for f in rows[k]["faces"]),
             "representatives":{k:{**{key:val for key,val in rows[k].items() if key not in ("geometry_files_sha256","faces")},
                                   "accepted_faces":[{key:val for key,val in f.items() if key!="witnesses"} for f in rows[k].get("faces",[])]}
                                for k in ("3022.dat","4070.dat","99781.dat")},
             "inventory_exact_id_witness_candidates":{k:sum(q for n,c,q,s in v["expanded_rows"] if not s and n.lower()+".dat" in passed) for k,v in snapshot["sets"].items()},
             "record_sha256":digest(result),"elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0,
             "evidence_errors":{k:{"type":v.get("error_type"),"detail":v.get("detail")} for k,v in rows.items() if v["status"]=="evidence_error"}}
    a.output.mkdir(parents=True,exist_ok=True)
    prefix="oriented-seat-probe" if a.probe else "oriented-seat"
    write_json(a.output/(prefix+"-evidence.json"),result)
    write_json(a.output/(prefix+"-summary.json"),summary)
    print(("DEV016B_PROBE " if a.probe else "DEV016B2B_SUMMARY ")+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require(all("feature_kinds" in rows[k] for k in ("4070.dat","99781.dat")),"representative extraction failed")
    require(bool(passed),"no experimental oriented witness")
    require("3022.dat" in male,"known verified 3022 plate lacks independent male stud witness")
    require(bool(male),"no independent male stud witness")
    require("99781.dat" in side_male,"known bracket lacks independently corroborated exterior side stud witness")
if __name__=="__main__":
    main()
