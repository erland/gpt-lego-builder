#!/usr/bin/env python3
"""DEV-016B1: catalog-wide study; strict rectangular stud profiles only.
No production activation or inheritance of approval from aliases/patterns.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import resource
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize, plain_name
from connection_profiles import PROFILES, Profile, Pose, YAWS
from assembly_graph import PhysicalPart, analyze
from read_shadow_connectors import Reader, standard_points
from verify_connection_profile_sources import check

PYLDRAW_PIN="b68587999163fa24d92a82cbcc9430ae004201f6"
FAMILY="nominal-rectangular-standard-stud-v1"
REGRESSIONS=("11477.dat","15068.dat")
AUTHORED={"ldcad_inline","ldcad_shadow"}

def xyz(v):
    return tuple(round(float(x),6) for x in (v.x,v.y,v.z))

def feature_record(f):
    p=f.profile
    # Retain exact position/axis and provenance classification for later
    # family compilers; no generic contact is promoted to a mating rule.
    row={"kind":str(f.kind),"role":str(f.role),"position":xyz(f.position),
         "axis":xyz(f.axis),"source":str(f.source),"confidence":round(float(f.confidence),6),
         "occupied":bool(f.occupied),"group":f.group,"centered":bool(f.centered),
         "freedoms":sorted(map(str,f.freedoms)),"length":round(float(f.length),6)}
    if hasattr(p,"sections"):
        row["sections"]=[(str(s.shape),round(float(s.radius),6),round(float(s.length),6),bool(s.flexible)) for s in p.sections]
        row["caps"]=str(p.caps)
    return row

def dimensions_from_plain_name(name,bounds):
    parsed=plain_name(name)
    if not parsed or not bounds:
        return None
    kind,a,b=parsed
    h=24 if kind=="brick" else 8
    low,high=bounds
    x,z=high[0],high[2]
    # Restrict to exact ordinary rectangular profiles; one-wide and small
    # sizes can only pass the independent physical primitive/rim checks.
    if low!=(-x,-4,-z) or high!=(x,h,z) or x<=0 or z<=0:
        return None
    if not float(x).is_integer() or not float(z).is_integer() or x%10 or z%10 or max(x,z)>160:
        return None
    if tuple(sorted((int(x)//10,int(z)//10)))!=(a,b):
        return None
    return int(x),int(z),h

def strict_shadow_grid(profile,rows,issues):
    if issues:
        return False
    for gender,points in (("M",profile.top_centres),("F",profile.seating_centres)):
        if standard_points({"connectors":rows},gender)!=set(points):
            return False
        for point in points:
            if not any(tuple(c["position"])==point and c["gender"]==gender and len(c["sections"])==1
                       and c["sections"][0][:2]==["R",6]
                       and (c["sections"][0][2]==4 if gender=="M" else c["sections"][0][2]>=4)
                       and c["caps"]=="one" and not c["center"] and not c["slide"] and not c["group"]
                       and tuple(c["rotation"][i] for i in (1,4,7))==(0,1,0) for c in rows):
                return False
    return True

def graph_oracles(profile):
    """Literal expected geometry for every admitted rectangular candidate."""
    profiles=dict(PROFILES)
    profiles[profile.part_id]=profile
    ident=profile.part_id
    x,z,h=profile.x_half,profile.z_half,profile.height
    I,Y=YAWS[:2]
    X=(1,0,0,0,0,-1,0,1,0)
    cases=[
        ("seated", (0,-h,0),I,"pass",x*z//100,None),
        ("gap",(0,-h-8,0),I,"fail",0,"BV101"),
        ("penetration",(0,-h+4,0),I,"fail",0,"BV201"),
        ("side_contact",(2*x,0,0),I,"fail",0,"BV101"),
        ("half_stud",(10,-h,0),I,"partial",0,"BV092"),
        ("unsupported_orientation",(0,-h,0),X,"partial",0,"BV091"),
        ("yaw",(z-x,-h,x-z),Y,"pass",min(x,z)**2//100,None),
    ]
    # A single 1-stud-wide profile still overlaps at a half-stud offset.
    for name,pos,rot,expected,n,code in cases:
        nodes=[PhysicalPart(("a",),ident,Pose()),PhysicalPart(("b",),ident,Pose(pos,rot))]
        result=analyze(nodes,profiles=profiles)
        actual=sum(len(e["centres_ldu"]) for e in result["edges"])
        require(result["result"]==expected and actual==n,(ident,name,result))
        if code:
            require(code in {f["code"] for f in result["findings"]},(ident,name,code))
        require(result==analyze(nodes,profiles=profiles),"Non-deterministic graph")
    return len(cases)

def verify_rectangular(ident,meta,geometry,bounds,features,reader,archive):
    dims=dimensions_from_plain_name(meta["description"],bounds)
    if not dims:
        return None,"not_plain_rectangular_geometry"
    if not geometry.complete or str(geometry.connection_metadata.coverage)!="complete":
        return None,"incomplete_geometry_or_metadata"
    profile=Profile(ident,*dims,"DEV-016B1 pinned archive","https://library.ldraw.org/")
    # Require independent pyldraw3 top stud primitive locations and authored
    # stud/receptacle records. Actual seating centers must agree with the
    # independently parsed Shadow cylinders, not a feature count alone.
    if {xyz(s.position) for s in geometry.top_studs}!=set(profile.top_centres):
        return None,"top_stud_primitive_mismatch"
    kinds={f["kind"] for f in features if f["source"] in AUTHORED and f["confidence"]==1 and not f["occupied"]}
    if not {"stud","stud_receptacle"}<=kinds:
        return None,"missing_authored_stud_metadata"
    try:
        reader.work=0
        rows,issues=reader.read("parts/"+ident)
        if not strict_shadow_grid(profile,rows,issues):
            return None,"independent_shadow_grid_mismatch"
        proof=check(archive,{ident:profile})["parts"][ident]
        n=graph_oracles(profile)
    except (AssertionError,ValueError,KeyError,UnicodeError) as exc:
        # Keep the precise rejected reason, no blanket geometry bypass.
        return None,"independent_geometry_or_graph_rejected:"+str(exc)[:180]
    return {"dimensions":dims,"family":FAMILY,"graph_oracles":n,"geometry_evidence":proof},None

def compile_catalog(catalog,archive,shadow_zip,parts_lst,shadow_dir,frozen):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"Catalog pin mismatch")
    require(sha(archive)==frozen["geometry_archive_sha256"],"Geometry archive drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    dummy={k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible}
    normalized=normalize(archive,catalog,dummy)
    require(normalized["mapping_sha256"]==frozen["normalization_mapping_sha256"],"Normalization drift")
    records=normalized["records"]
    parts=Parts(parts_lst)
    parts.add_connection_shadow(shadow_dir)
    extracted={}
    raw={}
    verified={}
    rejects=Counter()
    families=defaultdict(Counter)
    with zipfile.ZipFile(shadow_zip) as sz, zipfile.ZipFile(archive) as gz:
        require(sz.comment.decode("ascii")==PIN,"Shadow pin mismatch")
        reader=Reader(sz,gz,members(sz,"shadow/",32*1024*1024),members(gz,"ldraw/",2*1024*1024*1024))
        for index,(ident,row) in enumerate(sorted(records.items())):
            category=row["category"]
            if row["normalized_class"]!="physical_part_candidate" and ident not in REGRESSIONS:
                status="separate_"+row["normalized_class"]
            elif row["normalized_id"]!=ident and ident not in REGRESSIONS:
                status="variant_deferred_no_inheritance"
            else:
                if index%128==0:
                    reader.cache.clear()
                    clear_part_geometry_cache(parts)
                try:
                    g=parts.geometry(ident.removesuffix(".dat"))
                    report=g.connection_metadata
                    fs=sorted((feature_record(f) for f in report.features),key=lambda f:json.dumps(f,sort_keys=True))
                    bounds=(xyz(g.bounds.min),xyz(g.bounds.max)) if g.bounds else None
                    kinds=sorted({f["kind"] for f in fs})
                    status="stud_candidate" if {"stud","stud_receptacle"}&set(kinds) else "other_features" if kinds else "no_features"
                    if not g.complete or str(report.coverage)!="complete":
                        status="partial_metadata_or_geometry"
                    extracted[ident]={"coverage":str(report.coverage),"geometry_complete":g.complete,
                                      "bounds":bounds,"feature_kinds":kinds,"features":fs,
                                      "unsupported_records":report.unsupported_record_count,"invalid_records":report.invalid_record_count,
                                      "diagnostic_count":len(g.diagnostics)}
                    if status=="stud_candidate":
                        proof,reason=verify_rectangular(ident,eligible[ident],g,bounds,fs,reader,archive)
                        if proof:
                            verified[ident]=proof
                            status="verified_rectangular_experimental"
                        else:
                            rejects[reason.split(":")[0]]+=1
                            extracted[ident]["rectangular_rejection"]=reason
                except Exception as exc:
                    # Explicit per-root error; do not make a passing profile.
                    status="extraction_error"
                    extracted[ident]={"error_type":type(exc).__name__,"detail":str(exc)[:180]}
            raw[ident]={"status":status,"normalized_id":row["normalized_id"],"category":category}
            families[category][status]+=1
    require(set(raw)==set(eligible),"Raw catalog partition incomplete")
    require(all(i in extracted and "stud_receptacle" in extracted[i].get("feature_kinds",[]) for i in REGRESSIONS),"Required regression extraction failed")
    require(len(extracted)>=normalized["normalized_physical_type_candidates"],"Incomplete physical-root extraction")
    require(len(verified)>0,"No verified rectangular profiles")
    return {"scope":"experimental build-time study; no activation, no geometry equivalence inferred",
            "catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"pyldraw3_commit":PYLDRAW_PIN,
            "normalization_mapping_sha256":normalized["mapping_sha256"],
            "raw":raw,"extracted":extracted,"verified":verified,
            "category_status":{k:dict(v) for k,v in families.items()},"rectangle_rejections":dict(rejects)}

def summarize(result,snapshot):
    raw=result["raw"]
    verified=set(result["verified"])
    counts=Counter(r["status"] for r in raw.values())
    sets={}
    for owner,row in snapshot["sets"].items():
        units=Counter()
        for number,color,qty,spare in row["expanded_rows"]:
            if not spare:
                units["total"]+=qty
                ident=number.lower()+".dat"
                units["exact_id_experimental_verified_candidate"]+=qty*int(ident in verified)
                units["exact_id_stud_candidate"]+=qty*int(raw.get(ident,{}).get("status") in {"stud_candidate","verified_rectangular_experimental"})
        sets[owner]=dict(units)
    return {"raw_ids":len(raw),"extracted_roots":len(result["extracted"]),"status_counts":dict(counts),
            "experimental_verified_rectangular_ids":sorted(verified),
            "new_experimental_ids":sorted(verified-set(PROFILES)),
            "graph_oracles":sum(x["graph_oracles"] for x in result["verified"].values()),
            "regressions":{i:{k:v for k,v in result["extracted"][i].items() if k!="features"} for i in REGRESSIONS},
            "rectangle_rejections":result["rectangle_rejections"],"inventory_exact_id_candidate_only":sets,
            "production_profiles_added":0}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","baseline-results","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    t=time.monotonic()
    evidence=json.loads(a.baseline_results.read_text())["raw_catalog"]
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"Frozen inventory mismatch")
    frozen={"geometry_archive_sha256":evidence["geometry_archive_sha256"],"normalization_mapping_sha256":snapshot["normalization_mapping_sha256"]}
    result=compile_catalog(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,frozen)
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"stud-compiler.json",result)
    # Separate compact index from research evidence; no runtime loader yet.
    index={"format":1,"scope":"experimental only","family":FAMILY,"catalog_fingerprint":CATALOG_PIN,
           "pyldraw3_commit":PYLDRAW_PIN,"shadow_commit":PIN,
           "profiles":{k:v["dimensions"] for k,v in sorted(result["verified"].items())}}
    write_json(a.output/"experimental-stud-index.json",index)
    summary=summarize(result,snapshot)
    summary["index_sha256"]=digest(index)
    summary["index_bytes"]=(a.output/"experimental-stud-index.json").stat().st_size
    summary["elapsed_seconds"]=round(time.monotonic()-t,2)
    summary["peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    write_json(a.output/"summary.json",summary)
    print("DEV016B_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
if __name__=="__main__":
    main()
