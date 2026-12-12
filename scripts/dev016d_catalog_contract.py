#!/usr/bin/env python3
"""D1R: measure direct pyldraw3 reuse against a common data-only projection.

No production activation. No compatibility or collision decision is inferred
from complete metadata, contact status, a description, or a bounds box.
"""
import argparse,json,importlib.metadata,zipfile,time
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from math import isfinite
from audit_shadow_sources import CATALOG_PIN,PIN,sha,members
from dev016a_baseline import require,write_json
from dev016a_normalize import digest,normalize
from dev016b_stud_compiler import PYLDRAW_PIN,xyz
from dev016d_multilevel_seats import GEOMETRY_SHA
from connection_profiles import PROFILES,Pose,YAWS,HOLDER,WHEEL
from assembly_graph import PhysicalPart,analyze

FORMAT="connection-catalog-candidate-v1"
ROOT=Path(__file__).resolve().parents[1]
# Named parts are regression cases, NEVER an extraction or approval allowlist.
REGRESSION={"3022.dat","3023.dat","3023b.dat","11477.dat","15068.dat","99781.dat",
            "65202.dat","11208.dat","11209.dat","2780.dat","3673.dat","32000.dat",
            "3705.dat","3713.dat","30374.dat","4085c.dat","3937.dat","3938.dat"}

def select_sample(normal,snapshot,eligible,limit=32):
    roots={k for k,v in normal.items() if v["normalized_class"]=="physical_part_candidate" and v["normalized_id"]==k}
    weight=Counter()
    for row in snapshot["sets"].values():
        for number,color,qty,spare in row["expanded_rows"]:
            if not spare: weight[number.lower()+".dat"]+=qty
    # Most frequent exact IDs in frozen development AND holdout inventories;
    # selection is fixed before seeing feature extraction results.
    ranked=sorted((k for k in weight if k in eligible),key=lambda k:(-weight[k],k))[:limit]
    categories={}
    for k in sorted(roots):
        categories.setdefault(normal[k]["category"],k)
    return sorted(set(ranked)|set(categories.values())|(REGRESSION&set(eligible)))

def project_feature(f,roots):
    p=f.profile
    prov=f.connection_provenance
    origin=None
    if prov:
        member=prov.archive_member
        if not member and prov.path:
            for root in roots:
                try:
                    member=prov.path.resolve().relative_to(root.resolve()).as_posix()
                    break
                except ValueError: pass
        origin={"source":str(prov.source),"member":member or (prov.path.name if prov.path else None),
                "line":prov.line_number,"command":prov.command,"include_chain":list(prov.include_chain)}
    # Preserve complete upstream typed profile payload rather than a new
    # partial hand-written cylinder format. StrEnum is JSON serializable.
    row={"kind":str(f.kind),"role":str(f.role),"position":xyz(f.position),
         "axis":xyz(f.axis),"radial":xyz(f.radial),"profile_type":type(p).__name__,
         "profile":asdict(p),"group":f.group,"freedoms":sorted(map(str,f.freedoms)),
         "source":str(f.source),"confidence":float(f.confidence),"occupied":bool(f.occupied),
         "occupied_by":f.occupied_by,"compatible_parts":list(f.compatible_parts),
         "metadata_id":f.metadata_id,"scale_inheritance":f.scale_inheritance,
         "mirror_inheritance":f.mirror_inheritance,"origin":origin}
    # Fail closed on nonfinite/unserializable payload; never silently truncate.
    json.dumps(row,sort_keys=True,allow_nan=False)
    return row

def project_part(parts,ident,roots):
    g=parts.geometry(ident.removesuffix(".dat"))
    r=g.connection_metadata
    fs=sorted((project_feature(f,roots) for f in r.features),key=lambda v:json.dumps(v,sort_keys=True,allow_nan=False))
    bounds=(xyz(g.bounds.min),xyz(g.bounds.max)) if g.bounds else None
    status="complete_metadata_and_geometry" if g.complete and str(r.coverage)=="complete" and bounds else "partial"
    # A full-mesh AABB is only broad phase; it is NOT a solid collision proof.
    return {"status":status,"geometry_complete":g.complete,"metadata_coverage":str(r.coverage),
            "bounds":bounds,"body_status":"broad_phase_only","features":fs,
            "unsupported_record_count":r.unsupported_record_count,"invalid_record_count":r.invalid_record_count,
            "diagnostic_count":len(g.diagnostics)+len(r.diagnostics),"production_status":"not_activated"}

def cases():
    I=YAWS[0]
    out={}
    for ident,x,spacer in (("11477.dat",-10,"3023.dat"),("15068.dat",0,"3023b.dat")):
        base=("3022.dat",(0,0,0),I)
        q=(spacer,(0,-8,10),I)
        s=(ident,(x,0,0),I)
        out[ident+"_two_levels"]=([base,q,s],True)
        out[ident+"_recess_collision"]=([base,(spacer,(0,-8,-10),I),s],False)
        out[ident+"_duplicate"]=([base,q,s,s],False)
        out[ident+"_gap"]=([base,q,(ident,(x,-40,0),I)],False)
    out.update(stud_seated=([("3001.dat",(0,0,0),I),("3003.dat",(0,-24,0),I)],True),
               stud_overlap=([("3001.dat",(0,0,0),I),("3003.dat",(0,0,0),I)],False),
               wheel_seated=([(HOLDER,(0,0,0),I),(WHEEL,(30,5,0),YAWS[3])],True),
               wheel_wrong_way=([(HOLDER,(0,0,0),I),(WHEEL,(30,5,0),YAWS[1])],False),
               wheel_penetration=([(HOLDER,(0,0,0),I),(WHEEL,(18,5,0),YAWS[3])],False))
    return out

def compare_contacts(parts):
    from ldraw.model import parse_model
    from ldraw.inspection import inspect_model
    out={}
    for name,(nodes,expected) in cases().items():
        graph=analyze([PhysicalPart((str(i),),kind,Pose(pos,rot)) for i,(kind,pos,rot) in enumerate(nodes)])
        require((graph["result"]=="pass")==expected,"independent runtime regression drift "+name)
        ldr="0 Probe\n"+"\n".join("1 4 "+" ".join(map(str,(*pos,*rot)))+" "+kind for kind,pos,rot in nodes)+"\n"
        try:
            inspected=inspect_model(parse_model(ldr),parts)
            counts=Counter(str(c.status) for c in inspected.connection_contacts())
            out[name]={"expected_gate_pass":expected,"existing_graph_result":graph["result"],
                       "existing_edges":len(graph["edges"]),"direct_contact_counts":dict(counts),
                       "direct_inspection_complete":inspected.complete,
                       "contact_only_would_accept":bool(counts["confirmed"])}
        except Exception as exc:
            out[name]={"expected_gate_pass":expected,"existing_graph_result":graph["result"],
                       "direct_error":type(exc).__name__+": "+str(exc)[:180]}
    return out

def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(sha(archive)==GEOMETRY_SHA,"geometry archive drift")
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"snapshot drift")
    with zipfile.ZipFile(shadow) as z: require(z.comment.decode("ascii")==PIN,"Shadow drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible})
    require(norm["mapping_sha256"]==snapshot["normalization_mapping_sha256"],"normalization drift")
    ids=select_sample(norm["records"],snapshot,eligible)
    require(REGRESSION<=set(ids),"regression IDs absent")
    t=time.monotonic()
    parts=Parts(parts_list)
    parts.add_connection_shadow(shadow_dir)
    startup=time.monotonic()-t
    roots=(shadow_dir,parts_list.parent)
    def extract():
        result={}
        for i,k in enumerate(ids):
            if i%16==0: clear_part_geometry_cache(parts)
            try: result[k]=project_part(parts,k,roots)
            except Exception as exc: result[k]={"status":"extraction_error","error_type":type(exc).__name__,"detail":str(exc)[:160],
                                              "features":[],"production_status":"not_activated"}
        return result
    t=time.monotonic(); data=extract(); cold=time.monotonic()-t
    t=time.monotonic(); repeat=extract(); replay=time.monotonic()-t
    require(digest(data)==digest(repeat),"non-deterministic candidate projection")
    require(all(data[k]["status"]!="extraction_error" for k in REGRESSION),"mandatory regression extraction failed")
    index={"format":FORMAT,"scope":"candidate_only","catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,
           "pyldraw3_commit":PYLDRAW_PIN,"normalization_mapping_sha256":norm["mapping_sha256"],"parts":data}
    raw=json.dumps(index,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    t=time.monotonic(); loaded=json.loads(raw); load_time=time.monotonic()-t
    require(digest(loaded)==digest(index),"data-only projection round trip mismatch")
    t=time.monotonic()
    for _ in range(10):
        for k in ids: require(k in loaded["parts"],"index lookup missing")
    lookup=time.monotonic()-t
    cases_out=compare_contacts(parts)
    distribution=importlib.metadata.distribution("pyldraw3")
    complete=sum(r["status"]=="complete_metadata_and_geometry" for r in data.values())
    require(complete>0,"empty complete sample")
    report={"scope":"architecture spike; sample candidate data, not verified usable coverage",
            "sample_ids":ids,"sample_count":len(ids),"status_counts":dict(Counter(r["status"] for r in data.values())),
            "feature_kind_counts":dict(Counter(f["kind"] for r in data.values() for f in r["features"])),
            "profile_type_counts":dict(Counter(f["profile_type"] for r in data.values() for f in r["features"])),
            "index_sha256":digest(index),"repeat_identical":True,"index_compact_bytes":len(raw),
            "direct_library_bytes_excluding_dependencies":sum(distribution.locate_file(f).stat().st_size for f in (distribution.files or []) if distribution.locate_file(f).is_file()),
            "geometry_archive_compressed_bytes":archive.stat().st_size,
            "shadow_archive_compressed_bytes":shadow.stat().st_size,
            "timing_seconds":{"direct_startup":round(startup,6),"extraction_with_bounded_cache":round(cold,6),
                              "repeat_extraction":round(replay,6),"index_parse":round(load_time,6),"ten_index_lookup_passes":round(lookup,6)},
            "direct_contact_comparison":cases_out,
            "negative_models_with_confirmed_contacts":sum(not r["expected_gate_pass"] and r.get("contact_only_would_accept",False) for r in cases_out.values()),
            "production_profiles_added":0,"limitations":["No equivalent collision engine in comparison","Index does not contain verified body/interface proofs yet",
                "Sample timing/size not a full catalog or end-to-end runtime benchmark","No package/runtime dependency installed by this spike"]}
    return index,report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    idx,report=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()))
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"d1r-candidate-catalog.json",idx)
    write_json(a.output/"d1r-architecture-comparison.json",report)
    print("DEV016D1R_SUMMARY "+json.dumps(report,sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
