#!/usr/bin/env python3
"""D4A: scoped round/curved receiver mouths and conservative Y-slab refinement.

Research only. A typed pin hole is not automatically a stud receiver. Require
independent authored entry agreement, actual full-surface inset clearance,
section bearing evidence and the existing receiver graph's negative controls.
"""
import argparse
from collections import Counter
from math import cos, sin, pi
from pathlib import Path
import json
import re
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize
from dev016b_stud_compiler import feature_record, xyz
from dev016b_bottom_seats import source_faces, core_intrusion, same
from dev016c_technic_axles import section_segments, ray_radius
from dev016d_multilevel_seats import GEOMETRY_SHA, derive_boxes, verify_cover
from dev016d_receiver_compiler import checked_profile, prove_planes, full_targets
from read_shadow_connectors import Reader
from connection_profiles import ACTIVE_PART_IDS
from dev016d_mechanical_graph import d3c_context

FAMILY = re.compile(r"^(?:Slope Brick|Brick|Plate|Tile)\b.*\b(?:Round|Curved)\b", re.I)
# Existing geometrically checked ordinary receivers, not approval exceptions.
CONTROLS = {"3070b.dat", "3024.dat"}


def active_ids():
    return set(ACTIVE_PART_IDS) | set(d3c_context().boxes)


def weights(snapshot):
    out = Counter()
    for row in snapshot["sets"].values():
        for n, _, q, spare in row["expanded_rows"]:
            if not spare:
                out[n.lower()+".dat"] += q
    return out


def targets(catalog, normal, snapshot, active):
    ids, _ = full_targets(normal, snapshot)
    return sorted(k for k in ids-active if normal[k]["class"]=="physical_part_candidate"
                  and FAMILY.search(" ".join(catalog["parts"][k]["description"].split())))


def baseline(normal, snapshot, active, selected):
    w = weights(snapshot)
    require(len(normal)==25235 and len(active)==2533 and active<=normal.keys(), "baseline partition drift")
    require(sum(w.values())==11899, "inventory denominator drift")
    groups={normal[k]["normalized_id"] for k in active if normal[k]["normalized_class"]=="physical_part_candidate"}
    roots={k for k,v in normal.items() if v["normalized_id"]==k and v["class"]=="physical_part_candidate"}
    require(len(roots)==9190, "physical denominator drift")
    variants=Counter(); variant_units=Counter()
    for k,v in normal.items():
        if k not in active and v["normalized_id"] in active and v["class"]==v["normalized_class"]=="physical_part_candidate":
            variants[v["reason"]]+=1; variant_units[v["reason"]]+=w[k]
    return {"active_exact_ids":len(active),"active_normalized_physical_groups":len(groups),
            "physical_root_denominator":len(roots),"inventory_active_exact_id_units":sum(w[k] for k in active),
            "inventory_denominator":sum(w.values()),"family_selected_ids":len(selected),
            "family_gap_units":sum(w[k] for k in selected),"variant_opportunity_ids":dict(variants),
            "variant_opportunity_units":dict(variant_units),"top_mapped_gaps":[[k,w[k]] for k in sorted(w,key=lambda k:(-w[k],k)) if k in normal and k not in active][:25],
            "scope":"exact-ID scoped support opportunity, not verified usable inventory or physical fit"}


def mouth(f):
    s=f.get("sections",[])
    return (f.get("kind") in ("stud_receptacle","pin_hole") and f.get("role")=="female"
            and f.get("source") in ("ldcad_shadow","ldcad_inline") and f.get("confidence")==1
            and not f.get("occupied") and not f.get("centered") and not f.get("group")
            and "slide" not in f.get("freedoms",[]) and f.get("caps") in ("one","none")
            and same(f.get("axis",()),(0,-1,0)) and bool(s) and len(f.get("axis",()))==3
            and s[0][0] in ("round","square") and s[0][1]==6 and s[0][2]>=4 and not s[0][3])


def raw_agrees(f,c):
    s=c.get("sections",[])
    r=c.get("rotation",[])
    return (c.get("gender")=="F" and not c.get("center") and not c.get("slide") and not c.get("group")
            and c.get("caps")==f["caps"] and len(r)==9 and tuple(r[i] for i in (1,4,7))==(0,1,0)
            and len(c.get("position",[]))==3 and same(c["position"],f["position"]) and bool(s)
            and s[0][0]==("R" if f["sections"][0][0]=="round" else "S")
            and s[0][1]==6 and same(s[0][1:],f["sections"][0][1:3]))


def bearing(faces,seat,shape):
    # Full inset-core surface check first; ray samples only corroborate
    # nominal bearing, not the absence of arbitrary solid interference.
    if core_intrusion(faces,seat): return None
    local=[tuple(tuple(p[i]-seat[i] for i in range(3)) for p in tri) for tri in faces]
    signatures=[]
    for y in (-.5,-2,-3.5):
        segments=list(section_segments(local,y)); radii=[]
        for i in range(32):
            theta=i*pi/16
            observed=ray_radius(segments,theta)
            nominal=6 if shape=="round" else 6/max(abs(cos(theta)),abs(sin(theta)))
            # Original 16-sided nominal round faceting allowance (C3A).
            if observed is None or abs(observed-nominal)>.20: return None
            radii.append(round(observed,6))
        signatures.append(radii)
    return signatures


def volume(boxes):
    return sum((hi[0]-lo[0])*(hi[1]-lo[1])*(hi[2]-lo[2]) for lo,hi in boxes)


def refined_profile(faces,seats):
    original=checked_profile(seats,derive_boxes(faces,seats))
    best=original; before=volume(original.boxes)
    low,high=original.boxes[0][0][1],original.boxes[-1][1][1]
    boundaries={b[1][1] for b in original.boxes}
    levels=sorted({p[1] for tri in faces for p in tri if low<p[1]<high and p[1] not in boundaries
                   and all(not (s[1]-4<=p[1]<=s[1]) for s in seats)})
    # One additional cut at an actual source height; cap search cost, use
    # existing exact polygon clipping and slab/profile checks, not voxels.
    if len(levels)>12: levels=[levels[i*(len(levels)-1)//11] for i in range(12)]
    if len(original.boxes)<16:
        for y in levels:
            try:
                candidate=checked_profile(seats,derive_boxes(faces,[*seats,(0,y,0)]))
            except ValueError:
                continue
            if volume(candidate.boxes)<volume(best.boxes) and verify_cover(faces,candidate.boxes): best=candidate
    return best,{"original_volume_ldu3":round(before,6),"refined_volume_ldu3":round(volume(best.boxes),6),"original_slabs":len(original.boxes),"refined_slabs":len(best.boxes)}


def compile_part(ident,g,reader,gz,names,*,mouth_filter=mouth):
    if not g.complete or str(g.connection_metadata.coverage)!="complete" or not g.bounds:
        return {"status":"partial_geometry_or_metadata"}
    fs=[f for f in map(feature_record,g.connection_metadata.features) if mouth(f) and mouth_filter(f)]
    if not fs: return {"status":"no_scoped_mouth_metadata"}
    reader.work=0; raw,issues=reader.read("parts/"+ident)
    if issues: return {"status":"independent_reader_unresolved","issue_count":len(issues)}
    faces,hashes=source_faces(gz,names,ident)
    bounds=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
    require(all(same(a,b) for a,b in zip(bounds,(xyz(g.bounds.min),xyz(g.bounds.max)))),"independent source bounds mismatch")
    proved={}; rejected=Counter()
    for f in fs:
        p=tuple(f["position"])
        if not any(raw_agrees(f,c) for c in raw): rejected["independent_metadata_mismatch"]+=1; continue
        # First 4 LDU only, at actual authored entry; never infer a full bore.
        if p[1]>bounds[1][1] or p[1]-4<bounds[0][1]: rejected["outside_body"]+=1; continue
        rays=bearing(faces,p,f["sections"][0][0])
        if rays is None: rejected["surface_core_or_bearing"]+=1; continue
        proved[p]={"feature_kind":f["kind"],"caps":f["caps"],"first_section":f["sections"][0],"bearing_rays_ldu":rays}
    if not proved: return {"status":"no_independent_mouth_witness","rejections":dict(rejected)}
    seats=tuple(sorted(proved));profile,measure=refined_profile(faces,seats)
    require(verify_cover(faces,profile.boxes),"body cover mismatch")
    witnesses=prove_planes(ident,profile)
    return {"status":"scoped_receiver_candidate","profile":{"seats":profile.seats,"boxes":profile.boxes},
            "mouths":[{"position":p,**proved[p]} for p in seats],"rejections":dict(rejected),
            "body_measure":measure,"witnesses":witnesses,"geometry_hashes":hashes,"triangle_count":len(faces)}


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(sha(archive)==GEOMETRY_SHA,"geometry archive drift")
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"snapshot drift")
    active=active_ids(); eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in active} for k in eligible})
    require(norm["mapping_sha256"]==snapshot["normalization_mapping_sha256"],"normalization drift")
    normal=norm["records"]; selected=targets(catalog,normal,snapshot,active)
    report=baseline(normal,snapshot,active,selected)
    require(report["family_selected_ids"]==122 and report["family_gap_units"]==1039,"family partition drift")
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024);reader=Reader(sz,gz,members(sz,"shadow/",32*1024*1024),names)
        for i,k in enumerate(sorted(set(selected)|CONTROLS)):
            if i%16==0: clear_part_geometry_cache(parts);reader.cache.clear()
            try: records[k]=compile_part(k,parts.geometry(k.removesuffix(".dat")),reader,gz,names)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                records[k]={"status":"unresolved_evidence","error_type":type(exc).__name__,"detail":str(exc)[:180]}
    approved={k for k in selected if records[k]["status"]=="scoped_receiver_candidate"}
    w=weights(snapshot)
    report.update(status_counts=dict(Counter(records[k]["status"] for k in selected)),candidate_ids=len(approved),
                  candidate_inventory_units=sum(w[k] for k in approved),body_refined_ids=sum(records[k]["body_measure"]["refined_slabs"]>records[k]["body_measure"]["original_slabs"] for k in approved),
                  controls={k:records[k]["status"] for k in sorted(CONTROLS)},record_sha256=digest(records),production_profiles_added=0,
                  catalog_fingerprint=CATALOG_PIN,geometry_archive_sha256=GEOMETRY_SHA,shadow_commit=PIN)
    return records,report


def prepared_index(records,report):
    # Admit only the complete independently verified family output, not
    # hand-selected IDs; controls never replace a previously active profile.
    require(digest(records)==report["record_sha256"],"complex family record digest drift")
    rows={k:v["profile"] for k,v in records.items()
          if k not in CONTROLS and v["status"]=="scoped_receiver_candidate"}
    require(len(rows)==report["candidate_ids"],"complex candidate partition drift")
    index={"format":"scoped-complex-upright-receivers-v1",
           "catalog_fingerprint":report["catalog_fingerprint"],
           "geometry_archive_sha256":report["geometry_archive_sha256"],
           "source_record_sha256":report["record_sha256"],"profiles":rows}
    return json.dumps(index,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def selftest():
    # Use actual triangulated square/cylindrical surfaces, no injected pass.
    def ring(r,lo,hi):
        faces=[]
        for i in range(16):
            a,b=(i*pi/8,(i+1)*pi/8)
            p=(r*cos(a),lo,r*sin(a));q=(r*cos(b),lo,r*sin(b));s=(q[0],hi,q[2]);t=(p[0],hi,p[2])
            faces.extend(((p,q,s),(p,s,t)))
        return faces
    assert bearing(ring(6,0,4),(0,4,0),"round") is not None
    assert bearing(ring(8,0,4),(0,4,0),"round") is None
    assert bearing(ring(6,0,4)[:-2],(0,4,0),"round") is None
    obstruction=((-1,2,-1),(1,2,-1),(0,2,1))
    assert bearing(ring(6,0,4)+[obstruction],(0,4,0),"round") is None
    f={"kind":"pin_hole","role":"female","source":"ldcad_shadow","confidence":1,"occupied":False,"centered":False,"group":None,"freedoms":["rotate"],"caps":"none","axis":[0,-1,0],"position":[0,8,0],"sections":[["round",6,5,False],["round",4,7,False]]}
    c={"gender":"F","center":False,"slide":False,"group":"","caps":"none","rotation":[1,0,0,0,1,0,0,0,1],"position":[0,8,0],"sections":[["R",6,5],["R",4,7]]}
    assert mouth(f) and raw_agrees(f,c)
    assert not mouth(dict(f,freedoms=["slide"])) and not mouth(dict(f,sections=[["round",6,3,False]])) and not mouth(dict(f,sections=[["round",6,5,True]]))
    assert not raw_agrees(f,dict(c,position=[0,7,0])) and not raw_agrees(f,dict(c,sections=[["R",6,4]]))
    # Closed stepped exterior with a nominal radius-6 inset cavity; test
    # conservative slab cover separately from seat inference.
    def wall(r,lo,hi): return ring(r,lo,hi)
    faces=wall(8,0,4)+wall(10,4,12)+wall(6,8,12)
    # Complete the closed exterior and open cavity with actual annuli/caps.
    def annulus(inner,outer,y):
        out=[]
        for i in range(16):
            a,b=i*pi/8,(i+1)*pi/8
            p=(inner*cos(a),y,inner*sin(a));q=(outer*cos(a),y,outer*sin(a))
            r=(outer*cos(b),y,outer*sin(b));s=(inner*cos(b),y,inner*sin(b))
            out.extend(((p,q,r),(p,r,s)) if inner else ((p,q,r),))
        return out
    faces+=annulus(0,8,0)+annulus(8,10,4)+annulus(6,10,12)+annulus(0,6,8)
    p,m=refined_profile(faces,[(0,12,0)])
    assert verify_cover(faces,p.boxes) and m["refined_slabs"]==2 and m["refined_volume_ldu3"]<m["original_volume_ldu3"]
    print("DEV016D4A mouth evidence and conservative slab tests PASS")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","output"):
        p.add_argument("--"+name,type=Path)
    a=p.parse_args();selftest()
    if a.geometry:
        require(all(getattr(a,n.replace("-","_")) for n in ("catalog","shadow","parts-list","shadow-dir","snapshot","output")),"missing source inputs")
        records,report=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()))
        a.output.mkdir(parents=True,exist_ok=True)
        write_json(a.output/"d4a-complex-receiver-evidence.json",records)
        write_json(a.output/"d4a-complex-receiver-summary.json",report)
        raw=prepared_index(records,report)
        (a.output/"d4a-prepared-complex-receivers.json").write_bytes(raw)
        committed=Path(__file__).resolve().parents[1]/"catalog/verified-complex-receivers.json"
        require(committed.read_bytes()==raw,"D4A exact committed index differs from pinned source replay")
        print("DEV016D4A_SUMMARY "+json.dumps(report,sort_keys=True,separators=(",",":")))
