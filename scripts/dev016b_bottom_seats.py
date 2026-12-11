#!/usr/bin/env python3
"""DEV-016B2A: underside entry-face evidence for plain tiles/curved slopes.

Candidate evidence only: independent source surfaces and nominal seating
witnesses, no runtime approval, no general mesh-solid or clutch proof.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import cos, sin, pi, isfinite
from pathlib import Path
import re
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize
from dev016b_stud_compiler import feature_record, xyz, REGRESSIONS
from connection_profiles import IDENTITY, PROFILES, YAWS, Pose, transform, multiply
from read_shadow_connectors import Reader

EPS=0.025
FAMILY="bottommost-stud-entry-witness-v1"
PLAIN=re.compile(r"^(?:Tile\s+\d+\s*x\s*\d+(?:\s+with Groove)?|Slope Brick Curved\s+\d+\s*x\s*\d+(?:\s*x\s*(?:\d+(?:\.\d+)?))?)$",re.I)

def selected(description):
    return bool(PLAIN.fullmatch(" ".join(description.split())))

def close(a,b):
    return abs(a-b)<=EPS

def same(a,b):
    return all(close(x,y) for x,y in zip(a,b))

def source_faces(z, names, ident, *, stud_refs=None):
    """Expand actual type-3/4 source surfaces, preserve dependency hashes.
    Winding is irrelevant to surface intersection; missing/unsupported files
    reject evidence. No external files or copied mesh in output.
    """
    hashes={}
    faces=[]
    calls=0
    def walk(path,pos,mat,trail):
        nonlocal calls
        calls+=1
        require(calls<=20000 and len(trail)<32 and path not in trail,"geometry recursion budget/cycle")
        raw=z.read(names[path])
        require(len(raw)<=2_000_000,"geometry member too large")
        hashes[path]=sha256(raw).hexdigest()
        for line in raw.decode("utf-8-sig").splitlines():
            f=line.split()
            if not f:
                continue
            if f[0]=="0":
                require(not any(x in f[1:3] for x in ("!TEXMAP","!DATA")),"unhandled conditional geometry")
                continue
            if f[0]=="1":
                require(len(f)>=15,"bad type-1 reference")
                child=" ".join(f[14:]).replace("\\","/").lower()
                ref=next((k for k in ("p/"+child,"parts/"+child) if k in names),None)
                require(ref is not None,"missing geometry dependency "+child)
                vals=tuple(map(float,f[2:14]))
                require(all(map(isfinite,vals)),"invalid transform")
                world_pos=transform(pos,mat,vals[:3])
                world_mat=multiply(mat,vals[3:])
                if stud_refs is not None and ref in ("p/stud.dat","p/stud2.dat"):
                    try:
                        actual=Pose(world_pos,world_mat)
                    except ValueError:
                        pass  # scaled/mirrored primitive not independently admitted
                    else:
                        stud_refs.append((actual.position,actual.point((0,-1,0)),world_mat))
                walk(ref,world_pos,world_mat,(*trail,path))
            elif f[0] in ("3","4"):
                require(len(f)==2+int(f[0])*3,"bad surface")
                vals=tuple(map(float,f[2:]))
                require(all(map(isfinite,vals)),"invalid vertex")
                vs=tuple(transform(pos,mat,vals[i:i+3]) for i in range(0,len(vals),3))
                faces.append(vs[:3])
                if len(vs)==4:
                    faces.append((vs[0],vs[2],vs[3]))
                require(len(faces)<=150000,"surface budget")
            else:
                require(f[0] in ("2","5"),"unknown geometry record")
    walk("parts/"+ident,(0,0,0),IDENTITY,())
    require(bool(faces),"empty source mesh")
    return faces,dict(sorted(hashes.items()))

def clip_polygon(poly,normal,limit):
    """Clip a polygon against n.p<=limit, including crossing edges."""
    if not poly:
        return []
    def dist(p): return sum(a*b for a,b in zip(normal,p))-limit
    out=[]
    prev=poly[-1]
    d0=dist(prev)
    for cur in poly:
        d1=dist(cur)
        if (d0<=0)!=(d1<=0):
            t=d0/(d0-d1)
            out.append(tuple(a+t*(b-a) for a,b in zip(prev,cur)))
        if d1<=0: out.append(cur)
        prev,d0=cur,d1
    return out

def core_intrusion(faces,seat):
    """Intersect actual triangles with an inset inscribed 16-sided stud core.
    Nominal LDraw radius 6, insertion 4 LDU. Inset avoids intended tangency.
    This is corroborating surface evidence, NOT proof of full solid clearance,
    press-fit or clearance outside the sampled convex core.
    """
    x,y,z=seat
    apothem=6*cos(pi/16)-EPS
    planes=[((cos((2*i+1)*pi/16),0,sin((2*i+1)*pi/16)),
             apothem+x*cos((2*i+1)*pi/16)+z*sin((2*i+1)*pi/16)) for i in range(16)]
    planes.extend([((0,1,0),y+EPS),((0,-1,0),-y+4-EPS)])
    for tri in faces:
        if any(max(p[j] for p in tri)<lo or min(p[j] for p in tri)>hi
               for j,lo,hi in ((0,x-6,x+6),(1,y-4,y+EPS),(2,z-6,z+6))):
            continue
        poly=list(tri)
        for normal,limit in planes:
            poly=clip_polygon(poly,normal,limit)
            if not poly: break
        if poly:
            return True
    return False

def bottom_seats(rows,features,hi):
    """Cross-check authored R/S6 seats with independent Shadow positions.
    Only global bottommost plane, no assumption all receptacles coplanar.
    """
    raw=[]
    for c in rows:
        s=c["sections"]
        p=tuple(c["position"])
        if (c["gender"]=="F" and len(s)==1 and s[0][0] in ("R","S")
                and s[0][1]==6 and s[0][2]>=4 and c["caps"]=="one"
                and not (c["center"] or c["slide"] or c["group"])
                and tuple(c["rotation"][i] for i in (1,4,7))==(0,1,0)):
            raw.append((p,s[0][0],c["source"]))
    all_planes=sorted({p[1] for p,_,_ in raw})
    good={}
    unmatched=[]
    for p,shape,source in raw:
        if not close(p[1],hi[1]):
            continue
        compatible=any(f["kind"]=="stud_receptacle" and f["role"]=="female"
                       and f["source"] in ("ldcad_shadow","ldcad_inline")
                       and f["confidence"]==1 and not f["occupied"] and not f["centered"]
                       and same(f["position"],p) and close(abs(f["axis"][1]),1)
                       and len(f.get("sections",[]))==1
                       and f["sections"][0][0]==("round" if shape=="R" else "square")
                       and close(f["sections"][0][1],6) and f["sections"][0][2]>=4
                       and not f["sections"][0][3]
                       for f in features)
        if compatible:
            good[p]={"position":p,"shape":shape,"shadow_source":source}
        else:
            unmatched.append(p)
    return list(good.values()),all_planes,unmatched

def classify_pair(bounds,seats,lower,position,rotation=IDENTITY):
    """Scoped nominal witness: top studs of existing rectangular profile,
    upper part upright and fixed; no side/inverted/higher-face connection.
    Reject collision or any potentially interfering unmatched stud.
    """
    if rotation not in YAWS:
        return "unsupported",0
    low,high=bounds
    pose=Pose(position,rotation)
    corners=[pose.point((x,y,z)) for x in (-lower.x_half,lower.x_half)
             for y in (0,lower.height) for z in (-lower.z_half,lower.z_half)]
    a=tuple(min(p[i] for p in corners) for i in range(3))
    b=tuple(max(p[i] for p in corners) for i in range(3))
    if all(min(b[i],high[i])-max(a[i],low[i])>EPS for i in range(3)):
        return "collision",0
    if not close(position[1],high[1]):
        return "unsupported",0
    available=[tuple(s["position"]) for s in seats]
    count=0
    for p in map(pose.point,lower.top_centres):
        if p[0]+6<=low[0] or p[0]-6>=high[0] or p[2]+6<=low[2] or p[2]-6>=high[2]:
            continue
        if not any(same(p,q) for q in available):
            return "unsupported",0
        count+=1
    return ("nominal_witness",count) if count else ("unsupported",0)

def witnesses(bounds,seats):
    lower=PROFILES["3022.dat"]
    out=[]
    positions=set()
    for seat in seats:
        p=seat["position"]
        for yaw in YAWS:
            for local in lower.top_centres:
                offset=Pose(rotation=yaw).point(local)
                positions.add((tuple(p[i]-offset[i] for i in range(3)),yaw))
    for pos,yaw in sorted(positions):
        result,count=classify_pair(bounds,seats,lower,pos,yaw)
        if result!="nominal_witness":
            continue
        gap=(pos[0],pos[1]+8,pos[2])
        penetration=(pos[0],pos[1]-2,pos[2])
        half=(pos[0]+10,pos[1],pos[2])
        checks={"seated":result,
                "gap":classify_pair(bounds,seats,lower,gap,yaw)[0],
                "penetration":classify_pair(bounds,seats,lower,penetration,yaw)[0],
                "half_stud":classify_pair(bounds,seats,lower,half,yaw)[0],
                "inverted":classify_pair(bounds,seats,lower,pos,(1,0,0,0,-1,0,0,0,-1))[0]}
        require(checks["gap"]=="unsupported" and checks["penetration"]=="collision"
                and checks["half_stud"]=="unsupported" and checks["inverted"]=="unsupported",
                "negative witness failed")
        out.append({"lower":"3022.dat","lower_position":pos,"lower_rotation":yaw,"contacts":count,"checks":checks})
    return out

def run(catalog,archive,shadow_zip,parts_lst,shadow_dir,frozen):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["fingerprint"]==CATALOG_PIN and catalog["source"]["kind"]=="official_release","catalog drift")
    require(sha(archive)==frozen["geometry_archive_sha256"],"geometry archive drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    records=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible})
    require(records["mapping_sha256"]==frozen["normalization_mapping_sha256"],"normalization drift")
    targets=[k for k,v in sorted(eligible.items()) if
             records["records"][k]["normalized_id"]==k and
             records["records"][k]["normalized_class"]=="physical_part_candidate" and selected(v["description"])]
    require(set(REGRESSIONS)<=set(targets),"required slope regression missing from family selection")
    parts=Parts(parts_lst)
    parts.add_connection_shadow(shadow_dir)
    output={}
    with zipfile.ZipFile(shadow_zip) as sz,zipfile.ZipFile(archive) as gz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        reader=Reader(sz,gz,members(sz,"shadow/",32*1024*1024),names)
        for index,ident in enumerate(targets):
            if index%32==0:
                clear_part_geometry_cache(parts)
                reader.cache.clear()
            row={"description":eligible[ident]["description"],"status":"unresolved"}
            output[ident]=row
            try:
                g=parts.geometry(ident.removesuffix(".dat"))
                fs=[feature_record(f) for f in g.connection_metadata.features]
                row.update(coverage=str(g.connection_metadata.coverage),geometry_complete=g.complete,
                           features=fs,bounds=(xyz(g.bounds.min),xyz(g.bounds.max)) if g.bounds else None)
                if not g.complete or row["coverage"]!="complete" or not row["bounds"]:
                    row["status"]="incomplete_geometry_or_metadata"
                    continue
                reader.work=0
                rows,issues=reader.read("parts/"+ident)
                row["shadow_issues"]=sorted(issues)
                seats,planes,unmatched=bottom_seats(rows,fs,row["bounds"][1])
                row.update(shadow_seating_planes=planes,bottom_seat_candidates=seats,unmatched_bottom_seats=unmatched)
                if issues or unmatched or not seats:
                    row["status"]="independent_metadata_unresolved"
                    continue
                faces,hashes=source_faces(gz,names,ident)
                row["geometry_files_sha256"]=hashes
                row["triangle_count"]=len(faces)
                # Cross-check actual independent mesh extent against pyldraw3.
                points=[p for tri in faces for p in tri]
                limits=(tuple(min(p[i] for p in points) for i in range(3)),
                        tuple(max(p[i] for p in points) for i in range(3)))
                require(all(same(a,b) for a,b in zip(limits,row["bounds"])),"independent bounds mismatch")
                clear=[s for s in seats if not core_intrusion(faces,s["position"])]
                row["clear_core_seats"]=clear
                row["intruding_core_seats"]=[s for s in seats if s not in clear]
                # All bottom seats must be corroborated; no unsupported partial bypass.
                if len(clear)!=len(seats):
                    row["status"]="core_surface_intrusion"
                    continue
                ws=witnesses(row["bounds"],clear)
                row["witnesses"]=ws
                row["status"]="experimental_bottom_witness" if ws else "no_conservative_witness"
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
    require(set(output)==set(targets),"target partition mismatch")
    return {"family":FAMILY,"scope":"bottommost upright receiver candidate evidence only; not production-approved",
            "catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"records":output}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","baseline-results","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    t=time.monotonic()
    evidence=json.loads(a.baseline_results.read_text())["raw_catalog"]
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"frozen inventory drift")
    frozen={"geometry_archive_sha256":evidence["geometry_archive_sha256"],"normalization_mapping_sha256":snapshot["normalization_mapping_sha256"]}
    result=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,frozen)
    rows=result["records"]
    passed={k for k,v in rows.items() if v["status"]=="experimental_bottom_witness"}
    summary={"selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "experimental_witness_ids":sorted(passed),"witness_count":sum(len(rows[k]["witnesses"]) for k in passed),
             "regressions":{k:{key:val for key,val in rows[k].items() if key not in ("features","geometry_files_sha256","witnesses")} for k in REGRESSIONS},
             "inventory_exact_id_witness_candidates":{k:sum(q for n,c,q,s in v["expanded_rows"] if not s and n.lower()+".dat" in passed) for k,v in snapshot["sets"].items()},
             "record_sha256":digest(result),"elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"bottom-seat-evidence.json",result)
    write_json(a.output/"bottom-seat-summary.json",summary)
    print("DEV016B2A_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    # Observations/rejections are not success in themselves; require actual
    # extraction for both regressions and at least one family witness.
    require(all("features" in rows[k] for k in REGRESSIONS),"slope extraction failed")
    require(bool(passed),"no experimental witness")
if __name__=="__main__":
    main()
