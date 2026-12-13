#!/usr/bin/env python3
"""D2A: generic catalogue-wide upright stud receiver compilation.

All exact physical roots, plus physical-class inventory IDs, are independently
examined. No description/part-ID approval list, no alias inheritance, no
promotion of candidate metadata or contacts. The emitted index is not active
until reviewed, pinned and integrated. Other connection orientations follow
in D2; unproved protrusions remain inside conservative body envelopes.
"""
import argparse,json,zipfile,time
from collections import Counter
from pathlib import Path
from audit_shadow_sources import CATALOG_PIN,PIN,members,sha
from dev016a_baseline import require,write_json
from dev016a_normalize import digest,normalize
from dev016b_stud_compiler import feature_record,xyz,PYLDRAW_PIN
from dev016b_bottom_seats import source_faces,bottom_seats,core_intrusion,same
from dev016d_multilevel_seats import GEOMETRY_SHA,derive_boxes,verify_cover,all_seats
from dev016d_catalog_contract import select_sample
from read_shadow_connectors import Reader
from connection_profiles import (PROFILES,RECEIVER_PROFILES,MULTILEVEL_RECEIVERS,WHEEL_PARTS,LevelReceiver,
    Pose,YAWS,TOL,finite_tuple,near)
from assembly_graph import PhysicalPart,analyze

FORMAT="generated-upright-stud-receiver-v1"
ROOT=Path(__file__).resolve().parents[1]
REFERENCES=("3022.dat","3023b.dat")
REGRESSION={"11477.dat","15068.dat"}
# Historical D2A generation baseline, intentionally excludes the generated
# runtime extension so regeneration reproduces the same exact index.
ACTIVE=set(PROFILES)|set(RECEIVER_PROFILES)|set(WHEEL_PARTS)

def full_targets(normal,snapshot):
    roots={k for k,v in normal.items() if v["normalized_class"]=="physical_part_candidate" and v["normalized_id"]==k}
    inventory={n.lower()+".dat" for row in snapshot["sets"].values() for n,_,_,spare in row["expanded_rows"] if not spare}
    # These are separately checked exact IDs, not approved by the root.
    weighted={k for k in inventory if k in normal and normal[k]["normalized_class"]=="physical_part_candidate"}
    return roots|weighted,roots

def checked_profile(seats,boxes):
    ss=tuple(sorted(finite_tuple(p,3) for p in seats))
    bb=tuple((finite_tuple(lo,3),finite_tuple(hi,3)) for lo,hi in boxes)
    require(1<=len(ss)<=256 and len(set(ss))==len(ss),"seat count/budget")
    require(1<=len(bb)<=16 and all(-320<=lo[i]<hi[i]<=320 for lo,hi in bb for i in range(3)),"body bounds/budget")
    require(all(near(a[1][1],b[0][1]) for a,b in zip(bb,bb[1:])),"slab order/gap")
    # Independent full-mesh cover is required separately. Each used seat
    # has its entire nominal stud box in a single ending slab; cannot grant
    # a cross-slab or arbitrary cavity exemption.
    require(all(any(near(p[1],hi[1]) and p[1]-4>=lo[1]-TOL and
                    all(lo[i]-TOL<=p[i]-6 and p[i]+6<=hi[i]+TOL for i in (0,2))
                    for lo,hi in bb) for p in ss),"seat outside its ending slab")
    return LevelReceiver(ss,bb)

def authored_receivers(fs):
    return [f for f in fs if f["kind"]=="stud_receptacle" and f["role"]=="female" and
            f["source"] in ("ldcad_shadow","ldcad_inline") and f["confidence"]==1 and not f["occupied"]
            and not f["centered"] and f.get("caps")=="one" and not f.get("group")
            and "slide" not in f["freedoms"] and same(f["axis"],(0,-1,0))
            and len(f.get("sections",[]))==1 and f["sections"][0][0] in ("round","square")
            and f["sections"][0][1]==6 and f["sections"][0][2]>=4 and not f["sections"][0][3]]

def graph(ident,profile,lower,pos,yaw=YAWS[0],duplicate=False,*,reference_suppliers=None):
    a=PhysicalPart(("base",),lower,Pose(pos,yaw))
    b=PhysicalPart(("receiver",),ident,Pose())
    nodes=[a,b]
    if duplicate: nodes.append(PhysicalPart(("duplicate",),ident,Pose()))
    return analyze(nodes,research_receivers={ident:profile},research_suppliers=reference_suppliers)

def prove_planes(ident,profile,*,reference_suppliers=None):
    """For every admitted plane, find an actual graph witness and verify
    independent negative mutations. Limit work per plane, not part count.
    A failure is an unresolved profile, never a permissive fallback.
    """
    references=REFERENCES if reference_suppliers is None else tuple(sorted(reference_suppliers))
    proofs=[]
    for y in sorted({p[1] for p in profile.seats}):
        placements=set()
        found=None
        attempts=0
        for p in (v for v in profile.seats if v[1]==y):
            if found or attempts>=96: break
            for lower in references:
                if found or attempts>=96: break
                for yaw in YAWS:
                    if found or attempts>=96: break
                    centres=(PROFILES[lower].top_centres if reference_suppliers is None else
                             tuple(s.anchor for s in reference_suppliers[lower].studs if s.outward==(0,-1,0)))
                    for local in centres:
                        q=Pose(rotation=yaw).point(local)
                        pos=tuple(p[i]-q[i] for i in range(3))
                        key=(lower,pos,yaw)
                        if key in placements: continue
                        placements.add(key)
                        attempts+=1
                        if attempts>96: break
                        r=graph(ident,profile,lower,pos,yaw,reference_suppliers=reference_suppliers)
                        if r["result"]!="pass" or len(r["edges"])!=1: continue
                        cs=r["edges"][0]["centres_ldu"]
                        if not cs or any(not near(v[1],y) for v in cs): continue
                        far=(pos[0],max(b[1][1] for b in profile.boxes)+32,pos[2])
                        gap=graph(ident,profile,lower,far,yaw,reference_suppliers=reference_suppliers)
                        penetration=graph(ident,profile,lower,(pos[0],pos[1]-2,pos[2]),yaw,reference_suppliers=reference_suppliers)
                        duplicate=graph(ident,profile,lower,pos,yaw,True,reference_suppliers=reference_suppliers)
                        # No universal half-stud negative: another legitimate
                        # plane/lattice could exist. Exact-contact geometry
                        # and unknown collisions stay in the graph gate.
                        if (gap["result"]=="pass" or gap["edges"] or penetration["result"]=="pass"
                                or not penetration["body_overlaps"] or duplicate["result"]=="pass"
                                or not duplicate["body_overlaps"]): continue
                        found={"plane":y,"lower":lower,"lower_position":pos,"lower_rotation":yaw,
                               "centres":cs,"checks":{"seated":r["result"],"gap":gap["result"],
                               "penetration":penetration["result"],"duplicate":duplicate["result"]},
                               "attempts":attempts}
                        break
        require(found is not None,"no graph witness with negative checks on plane "+str(y))
        proofs.append(found)
    return proofs

def compile_part(ident,g,reader,gz,names):
    fs=[feature_record(f) for f in g.connection_metadata.features]
    if not authored_receivers(fs):
        return {"status":"no_upright_authored_receiver"}
    if not g.complete or str(g.connection_metadata.coverage)!="complete" or not g.bounds:
        return {"status":"partial_geometry_or_metadata"}
    reader.work=0
    rows,issues=reader.read("parts/"+ident)
    if issues:
        return {"status":"independent_reader_unresolved","issue_count":len(issues),"issue_examples":sorted(issues)[:3]}
    fs=authored_receivers(fs)
    _,planes,_=bottom_seats(rows,fs,(0,0,0))
    if not planes:
        return {"status":"no_independent_upright_plane"}
    found=all_seats(rows,fs,planes)
    seats=tuple(sorted(found))
    require(len(seats)<=256 and len(planes)<=16,"seat/plane budget")
    faces,hashes=source_faces(gz,names,ident)
    bounds=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
    require(all(same(a,b) for a,b in zip(bounds,(xyz(g.bounds.min),xyz(g.bounds.max)))),"independent source bounds mismatch")
    require(all(not core_intrusion(faces,p) for p in seats),"one or more inset stud cores obstructed")
    # Existing reference profiles are regression cases: preserve their
    # actual source corroboration, but independently derive a new cover.
    boxes=derive_boxes(faces,seats)
    profile=checked_profile(seats,boxes)
    require(verify_cover(faces,profile.boxes),"source surfaces outside derived cover")
    proofs=prove_planes(ident,profile)
    return {"status":"scoped_receiver_witness","profile":{"seats":profile.seats,"boxes":profile.boxes},
            "planes":planes,"geometry_hashes":hashes,"triangle_count":len(faces),"witnesses":proofs}

def measure(snapshot,approved,roots):
    total=Counter()
    per_set={}
    for owner,row in sorted(snapshot["sets"].items()):
        c=Counter({"nonspare_units":0,"already_active":0,"generated_witness_units":0,"active_or_generated":0})
        for n,color,q,spare in row["expanded_rows"]:
            if spare: continue
            k=n.lower()+".dat"
            c["nonspare_units"]+=q
            c["already_active"]+=q*int(k in ACTIVE)
            c["generated_witness_units"]+=q*int(k in approved-ACTIVE)
            c["active_or_generated"]+=q*int(k in ACTIVE|approved)
        require(c["active_or_generated"]==c["already_active"]+c["generated_witness_units"],"double count")
        total.update(c);per_set[owner]=dict(c)
    return {"inventory":dict(total),"sets":per_set,"physical_root_new_witness_ids":len((approved-ACTIVE)&roots)}

def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,full=False):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(sha(archive)==GEOMETRY_SHA,"geometry archive drift")
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"snapshot drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in ACTIVE} for k in eligible})
    require(norm["mapping_sha256"]==snapshot["normalization_mapping_sha256"],"normalization drift")
    all_ids,roots=full_targets(norm["records"],snapshot)
    require(len(roots)==9190,"physical root denominator drift")
    ids=sorted(all_ids if full else set(select_sample(norm["records"],snapshot,eligible))&all_ids)
    require(REGRESSION<=set(ids),"reference IDs missing")
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir)
    records={}; t=time.monotonic()
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        reader=Reader(sz,gz,members(sz,"shadow/",32*1024*1024),names)
        for i,k in enumerate(ids):
            if i%16==0: clear_part_geometry_cache(parts)
            if i%32==0: reader.cache.clear()
            if i%500==0: print("DEV016D2A_PROGRESS",i,len(ids),round(time.monotonic()-t,1),flush=True)
            # Do not replace active profiles. Re-run the multilevel reference
            # IDs solely to show the general compiler derives their seats.
            if k in ACTIVE and k not in REGRESSION:
                records[k]={"status":"already_active_not_replaced"}
                continue
            try:
                records[k]=compile_part(k,parts.geometry(k.removesuffix(".dat")),reader,gz,names)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                records[k]={"status":"unresolved_evidence","error_type":type(exc).__name__,"detail":str(exc)[:180]}
    approved={k for k,v in records.items() if v["status"]=="scoped_receiver_witness"}
    new=approved-ACTIVE
    index={"format":FORMAT,"scope":"candidate_only_scoped_upright_receiver","catalog_fingerprint":CATALOG_PIN,
           "geometry_archive_sha256":GEOMETRY_SHA,"shadow_commit":PIN,"pyldraw3_commit":PYLDRAW_PIN,
           "normalization_mapping_sha256":norm["mapping_sha256"],
           "profiles":{k:records[k]["profile"] for k in sorted(new)}}
    report={"scope":"full_physical_roots_and_exact_physical_inventory_ids" if full else "stratified_sample",
            "root_count":len(roots),"selected_ids":len(ids),"selected_roots":len(set(ids)&roots),
            "status_counts":dict(Counter(v["status"] for v in records.values())),
            "new_generated_witness_ids":len(new),"multilevel_new_witness_ids":sum(len(records[k]["planes"])>1 for k in new),
            "generated_index_sha256":digest(index),"generated_index_compact_bytes":len(json.dumps(index,sort_keys=True,separators=(",",":")).encode()),
            "evidence_sha256":digest(records),"reference_results":{k:{x:y for x,y in records[k].items() if x!="geometry_hashes"} for k in sorted(REGRESSION)},
            "unresolved_reasons":dict(Counter(v.get("detail",v["status"]) for v in records.values() if v["status"]!="scoped_receiver_witness")),
            **measure(snapshot,approved,roots),"elapsed_seconds":round(time.monotonic()-t,2),
            "production_profiles_added":0,"limitations":["upright bottom receiver scope only; top and side attachments not activated",
            "nominal inset core and conservative envelope, not clutch/solid/assembly trajectory proof",
            "exact IDs checked independently; no implicit pattern/alias inheritance","no runtime activation until reviewed index and package tests"]}
    return index,records,report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--full",action="store_true")
    a=p.parse_args()
    idx,records,report=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.full)
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"d2a-generated-receiver-index.json",idx)
    write_json(a.output/"d2a-receiver-evidence.json",records)
    write_json(a.output/"d2a-receiver-summary.json",report)
    print("DEV016D2A_SUMMARY "+json.dumps(report,sort_keys=True,separators=(",",":")))
    for k in REGRESSION:
        r=records[k]
        require(r["status"]=="scoped_receiver_witness" and tuple(map(tuple,r["profile"]["seats"]))==MULTILEVEL_RECEIVERS[k].seats,
                "generic compiler lost multilevel reference "+k)
    require(report["new_generated_witness_ids"]>0,"no newly witnessed profiles")
    if a.full:
        require(report["selected_roots"]==report["root_count"],"incomplete physical-root sweep")
if __name__=="__main__": main()
