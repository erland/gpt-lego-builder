#!/usr/bin/env python3
"""D2B1: catalog-wide oriented standard-stud suppliers, candidate-only.

Reuse B2's actual rigid primitive/primary metadata and full-surface proof.
One face at a time: only its independently verified studs are separated
from the body. Other protrusions remain inside the conservative envelope.
Pair witnesses use the existing active receiver data. No runtime promotion,
multi-face composition, retention, or full solid collision claim.
"""
import argparse,json,time,zipfile
from collections import Counter
from pathlib import Path
from audit_shadow_sources import CATALOG_PIN,PIN,members,sha
from dev016a_baseline import require,write_json
from dev016a_normalize import digest,normalize
from dev016b_stud_compiler import feature_record,xyz,PYLDRAW_PIN
from dev016b_bottom_seats import source_faces,same
from dev016b_oriented_seats import FRAMES,frame_inputs,male_centres,protrusions_only_studs
from dev016d_multilevel_seats import GEOMETRY_SHA
from dev016d_catalog_contract import select_sample
from dev016d_receiver_compiler import full_targets
from connection_profiles import (PROFILES,GENERATED_RECEIVERS,BASELINE_ACTIVE_IDS,LevelReceiver,
    Pose,YAWS,IDENTITY,TOL,near,apply,multiply,box_at,stud_box,boxes_overlap)

FORMAT="generated-oriented-stud-supplier-v1"
# Reference fixtures, NOT an admission list. Also exercise the actual active
# generated receiver family, including a nonrectangular multi-level part.
REFERENCES=("3022.dat","3070b.dat","3069b.dat","11153.dat")
REGRESSION={"3022.dat","99781.dat"}

def transpose(m):
    return tuple(m[j*3+i] for i in range(3) for j in range(3))

def receiver(ident):
    if ident in GENERATED_RECEIVERS:
        return GENERATED_RECEIVERS[ident]
    p=PROFILES[ident]
    # Keep the receiver's unverified top studs inside the full envelope.
    return LevelReceiver(p.seating_centres,(((-p.x_half,-4,-p.z_half),
                                              (p.x_half,p.height,p.z_half)),))

def supplier_shape(bounds,centres):
    lo,hi=bounds
    plane=lo[1]+4
    body=((lo[0],plane,lo[2]),hi)
    require(1<=len(centres)<=256 and len(set(map(tuple,centres)))==len(centres),"stud budget/duplicates")
    require(all(-320<=body[0][i]<body[1][i]<=320 for i in range(3)),"supplier body budget")
    require(all(near(p[1],plane) and all(lo[i]-TOL<=p[i]-6 and p[i]+6<=hi[i]+TOL for i in (0,2))
                for p in centres),"stud envelope outside verified face")
    return {"body":body,"studs":tuple(sorted(map(tuple,centres)))}

def pair(profile,target,pose):
    """Pure scoped pair oracle in the supplier face frame. World placement
    is mapped into this proper rigid frame by the caller. Never waive a
    whole body overlap: each entering stud needs its own exact seat.
    """
    yaw=pose.yaw()
    if yaw is None: return "unsupported",()
    actual=Pose(pose.position,yaw)
    boxes=tuple(box_at(actual,*b) for b in target.boxes)
    seats=tuple(actual.point(p) for p in target.seats)
    if any(boxes_overlap(profile["body"],b) for b in boxes):
        return "collision",()
    contacts=[]
    for p in profile["studs"]:
        sb=stud_box(p)
        touched=[b for b in boxes if boxes_overlap(sb,b)]
        if not touched: continue
        if not any(all(near(x,y) for x,y in zip(p,q)) for q in seats):
            return "collision",()
        # The source-checked receiver seat only admits this exact stud and
        # only within a single ending slab. No arbitrary cavity exemption.
        if len(touched)!=1 or not near(touched[0][1][1],p[1]) or not all(
                touched[0][0][i]-TOL<=sb[0][i] and sb[1][i]<=touched[0][1][i]+TOL for i in range(3)):
            return "unsupported",()
        contacts.append(p)
    return ("nominal_witness",tuple(contacts)) if contacts else ("no_match",())

def witness(profile,target,ident,frame):
    """Bounded constructive search; require independent gap, penetration,
    occupied duplicate body and wrong-axis negatives. No universal lateral
    negative because another valid seat lattice can exist.
    """
    tried=set()
    plane=profile["studs"][0][1]
    for p in profile["studs"]:
        for yaw in YAWS:
            for s in target.seats:
                q=apply(yaw,s)
                pos=tuple(p[i]-q[i] for i in range(3))
                key=(pos,yaw)
                if key in tried: continue
                tried.add(key)
                if len(tried)>96: return None
                verdict,contacts=pair(profile,target,Pose(pos,yaw))
                if verdict!="nominal_witness": continue
                gap=(pos[0],plane-max(b[1][1] for b in target.boxes)-8,pos[2])
                penetrate=(pos[0],pos[1]+2,pos[2])
                wrong=multiply(FRAMES[1],yaw)
                checks={"seated":verdict,"gap":pair(profile,target,Pose(gap,yaw))[0],
                        "penetration":pair(profile,target,Pose(penetrate,yaw))[0],
                        "wrong_axis":pair(profile,target,Pose(pos,wrong))[0],
                        "duplicate_receiver":"collision" if any(boxes_overlap(b,b) for b in target.boxes) else "unresolved"}
                if checks!={"seated":"nominal_witness","gap":"no_match","penetration":"collision",
                            "wrong_axis":"unsupported","duplicate_receiver":"collision"}: continue
                # Express the same physical pair in original target-local
                # coordinates, then independently transform back.
                inv=transpose(frame)
                local=Pose(apply(inv,pos),multiply(inv,yaw))
                canonical=Pose(apply(frame,local.position),multiply(frame,local.rotation))
                require(pair(profile,target,canonical)==(verdict,contacts),"face-frame replay mismatch")
                return {"reference":ident,"receiver_position_in_supplier_local":local.position,
                        "receiver_rotation_in_supplier_local":local.rotation,"position_in_face_frame":pos,
                        "rotation_in_face_frame":yaw,"centres":contacts,"checks":checks,"attempts":len(tried)}
    return None

def compile_part(ident,g,gz,names):
    fs=[feature_record(f) for f in g.connection_metadata.features]
    if not any(f["kind"]=="stud" and f["role"]=="male" for f in fs):
        return {"status":"no_male_stud_metadata"}
    if not g.complete or str(g.connection_metadata.coverage)!="complete" or not g.bounds:
        return {"status":"partial_geometry_or_metadata"}
    refs=[]
    faces,hashes=source_faces(gz,names,ident,stud_refs=refs)
    bounds=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
    require(all(same(a,b) for a,b in zip(bounds,(xyz(g.bounds.min),xyz(g.bounds.max)))),"independent source bounds mismatch")
    studs=[(tuple(p),tuple(q[i]-p[i] for i in range(3))) for p,q,_ in refs]
    if not studs: return {"status":"no_independent_rigid_stud"}
    admitted=[];reasons=Counter()
    for frame in FRAMES:
        # Skip directions without independent rigid primitives before
        # transforming the full source mesh.
        if not any(same(apply(frame,up),(0,-1,0)) for _,up in studs): continue
        b,mesh,_,f,s=frame_inputs(frame,bounds,faces,[],fs,studs)
        centres,unmatched=male_centres(b,[],f,s)
        if not centres or unmatched:
            reasons["primitive_or_metadata_mismatch"]+=1; continue
        if not protrusions_only_studs(mesh,centres,b[0][1]+4):
            reasons["unexplained_face_protrusion"]+=1; continue
        try:
            profile=supplier_shape(b,centres)
            witnesses=[w for key in REFERENCES if (w:=witness(profile,receiver(key),key,frame)) is not None]
        except ValueError:
            reasons["shape_or_budget_unresolved"]+=1; continue
        if not witnesses:
            reasons["no_scoped_pair_witness"]+=1; continue
        admitted.append({"frame":frame,"body":profile["body"],"studs":profile["studs"],"witnesses":witnesses})
    return {"status":"scoped_supplier_witness" if admitted else "no_conservative_supplier_witness",
            "faces":admitted,"rejections":dict(reasons),"geometry_hashes":hashes,"triangle_count":len(faces)}

def measure(snapshot,approved,roots):
    result={}; total=Counter()
    for key,row in sorted(snapshot["sets"].items()):
        c=Counter({"nonspare_units":0,"active_before":0,"new_supplier_opportunity":0,"active_supplier_upgrade":0})
        for n,color,q,spare in row["expanded_rows"]:
            if spare: continue
            k=n.lower()+".dat"; c["nonspare_units"]+=q
            c["active_before"]+=q*int(k in BASELINE_ACTIVE_IDS)
            c["new_supplier_opportunity"]+=q*int(k in approved-BASELINE_ACTIVE_IDS)
            c["active_supplier_upgrade"]+=q*int(k in approved&BASELINE_ACTIVE_IDS)
        total.update(c);result[key]=dict(c)
    return {"inventory":dict(total),"sets":result,"new_physical_roots":len((approved-BASELINE_ACTIVE_IDS)&roots)}

def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,full=False):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(sha(archive)==GEOMETRY_SHA,"geometry archive drift")
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"snapshot drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in BASELINE_ACTIVE_IDS} for k in eligible})
    require(norm["mapping_sha256"]==snapshot["normalization_mapping_sha256"],"normalization drift")
    targets,roots=full_targets(norm["records"],snapshot)
    require(len(roots)==9190,"physical root denominator drift")
    focused_ids=set(select_sample(norm["records"],snapshot,eligible))&targets
    ids=sorted(targets if full else focused_ids)
    require(REGRESSION<=set(ids),"reference IDs missing")
    with zipfile.ZipFile(shadow) as z: require(z.comment.decode("ascii")==PIN,"Shadow drift")
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir)
    records={}; t=time.monotonic()
    with zipfile.ZipFile(archive) as gz:
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for i,k in enumerate(ids):
            if i%16==0: clear_part_geometry_cache(parts)
            if i%500==0: print("DEV016D2B1_PROGRESS",i,len(ids),round(time.monotonic()-t,1),flush=True)
            try:
                records[k]=compile_part(k,parts.geometry(k.removesuffix(".dat")),gz,names)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                records[k]={"status":"unresolved_evidence","error_type":type(exc).__name__,"detail":str(exc)[:180]}
    approved={k for k,r in records.items() if r["status"]=="scoped_supplier_witness"}
    side={k for k in approved if any(tuple(f["frame"]) not in FRAMES[:2] for f in records[k]["faces"])}
    upgrades=approved&BASELINE_ACTIVE_IDS
    index={"format":FORMAT,"scope":"candidate_only_single_face_supplier","catalog_fingerprint":CATALOG_PIN,
           "geometry_archive_sha256":GEOMETRY_SHA,"shadow_commit":PIN,"pyldraw3_commit":PYLDRAW_PIN,
           "normalization_mapping_sha256":norm["mapping_sha256"],
           "profiles":{k:[{x:y for x,y in f.items() if x!="witnesses"} for f in records[k]["faces"]] for k in sorted(approved)}}
    # Reuse the full extraction, not a second focused compiler run.
    # Historical focused results passed twice on the same pinned source and
    # active receiver index. Full generation must preserve that exact subset.
    focused_records={k:records[k] for k in sorted(focused_ids)}
    focused_index={**index,"profiles":{k:v for k,v in index["profiles"].items() if k in focused_ids}}
    replay={"selected_ids":len(focused_records),"index_sha256":digest(focused_index),
            "record_sha256":digest(focused_records)}
    require(replay=={"selected_ids":122,
                     "index_sha256":"a36d617bc892cdb4acf4b502728f88f7684120c06f388c402e34022eda5c871f",
                     "record_sha256":"1436ae2f2bb2eef23c39e44f91b8afb240d15d7ba9e2636e313f50c03e49dd9e"},
            "D2B1 historical focused subset drift; review before changing evidence")
    report={"focused_replay":replay,"scope":"full_physical_roots_and_exact_physical_inventory_ids" if full else "stratified_sample",
            "root_count":len(roots),"selected_ids":len(ids),"selected_roots":len(set(ids)&roots),
            "status_counts":dict(Counter(r["status"] for r in records.values())),
            "supplier_witness_ids":len(approved),"side_supplier_witness_ids":len(side),
            "new_exact_ids":len(approved-BASELINE_ACTIVE_IDS),"active_profile_supplier_opportunities":len(upgrades),
            "single_face_count":sum(len(records[k]["faces"]) for k in approved),
            "generated_receiver_pair_witnesses":sum(w["reference"] in GENERATED_RECEIVERS for k in approved for f in records[k]["faces"] for w in f["witnesses"]),
            "pair_witness_count":sum(len(f["witnesses"]) for k in approved for f in records[k]["faces"]),
            "index_sha256":digest(index),"record_sha256":digest(records),
            "index_compact_bytes":len(json.dumps(index,sort_keys=True,separators=(",",":")).encode()),
            "regressions":{k:{x:y for x,y in records[k].items() if x!="geometry_hashes"} for k in sorted(REGRESSION)},
            **measure(snapshot,approved,roots),"elapsed_seconds":round(time.monotonic()-t,2),
            "production_profiles_added":0,"limitations":["Single face at a time; no combined-face body or multi-part occupancy proof",
            "Nominal pair evidence, not actual runtime/export support, clutch or insertion trajectory",
            "Independent male primitive and complete primary metadata; unverified protrusions remain in body"]}
    return index,records,report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--full",action="store_true")
    a=p.parse_args()
    idx,records,report=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.full)
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"d2b1-supplier-index.json",idx)
    write_json(a.output/"d2b1-supplier-evidence.json",records)
    write_json(a.output/"d2b1-supplier-summary.json",report)
    print("DEV016D2B1_SUMMARY "+json.dumps(report,sort_keys=True,separators=(",",":")))
    require(records["3022.dat"]["status"]=="scoped_supplier_witness","standard supplier regression failed")
    require(any(tuple(f["frame"]) not in FRAMES[:2] for f in records["99781.dat"].get("faces",[])),"side supplier regression failed")
    require(report["new_exact_ids"]>0 and report["generated_receiver_pair_witnesses"]>0,"no additional supplier evidence")
    if a.full: require(report["selected_roots"]==report["root_count"],"incomplete root sweep")
if __name__=="__main__": main()
