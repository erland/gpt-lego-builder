#!/usr/bin/env python3
"""D1B2A: independent evidence for multiple underside seat levels.

Conservative horizontal slabs enclosing ALL source surface slices. No
point sampling or arbitrary void/overlap exemption. Nominal fit only.
Keep all historical B2A evidence unchanged; candidate projections cannot
become active until reviewed and digest-bound.
"""
import argparse,json,zipfile
from math import floor,ceil
from pathlib import Path
from hashlib import sha256
from audit_shadow_sources import CATALOG_PIN,PIN,members,sha
from dev016a_baseline import require,write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces,clip_polygon,core_intrusion,bottom_seats,same
from dev016b_stud_compiler import feature_record,xyz
from read_shadow_connectors import Reader,standard_points
from connection_profiles import (TOL,IDENTITY,Pose,PROFILES,SUPPORT_PLATES,
    MULTILEVEL_RECEIVERS,REVIEWED_IDENTITY_ALIASES,MULTILEVEL_PROFILE_SHA256,B2A_RECORD_SHA256)

ROOT=Path(__file__).resolve().parents[1]
GEOMETRY_SHA="5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241"

def contained(poly,box):
    lo,hi=box
    return all(lo[i]-TOL<=p[i]<=hi[i]+TOL for p in poly for i in range(3))

def slice_polygon(tri,lo,hi):
    return clip_polygon(clip_polygon(list(tri),(0,-1,0),-lo),(0,1,0),hi)

def verify_cover(faces,boxes):
    """Check all triangular pieces at every exact Y boundary.
    Horizontal faces at a boundary must be covered by an adjacent box.
    An AABB over every material slice is a conservative envelope, not a
    proof of a watertight solid or assembly trajectory.
    """
    if not faces or not boxes or any(abs(a[1][1]-b[0][1])>TOL for a,b in zip(boxes,boxes[1:])):
        return False
    for tri in faces:
        ymin,ymax=min(p[1] for p in tri),max(p[1] for p in tri)
        if ymin<boxes[0][0][1]-TOL or ymax>boxes[-1][1][1]+TOL:
            return False
        if ymin==ymax:
            if not any(contained(tri,b) for b in boxes): return False
            continue
        seen=False
        for box in boxes:
            lo,hi=box
            if ymax<=lo[1] or ymin>=hi[1]: continue
            poly=slice_polygon(tri,lo[1],hi[1])
            if not poly or not contained(poly,box): return False
            seen=True
        if not seen: return False
    return True

def outward(v,lower):
    near_int=round(v)
    if abs(v-near_int)<=TOL: return near_int
    return (floor(v*1000) if lower else ceil(v*1000))/1000

def derive_boxes(faces,seats):
    pts=[p for tri in faces for p in tri]
    low,high=outward(min(p[1] for p in pts),True),outward(max(p[1] for p in pts),False)
    levels=sorted({low,high}|{p[1] for p in seats if low<p[1]<high})
    require(len(levels)<=17,"slab budget")
    boxes=[]
    for y0,y1 in zip(levels,levels[1:]):
        points=[]
        for tri in faces:
            if max(p[1] for p in tri)<=y0 or min(p[1] for p in tri)>=y1: continue
            points.extend(slice_polygon(tri,y0,y1))
        require(bool(points),"empty slab cannot be inferred")
        boxes.append(((outward(min(p[0] for p in points),True),y0,outward(min(p[2] for p in points),True)),
                      (outward(max(p[0] for p in points),False),y1,outward(max(p[2] for p in points),False))))
    require(verify_cover(faces,boxes),"derived slab cover not conservative")
    return boxes

def exact_alias(gz,names,alias,target):
    raw=gz.read(names["parts/"+alias])
    lines=raw.decode("utf-8-sig").splitlines()
    require(any(l.strip().lower()=="0 ~moved to "+target.removesuffix(".dat") for l in lines),"missing official moved-to header")
    refs=[l.split(None,14) for l in lines if l.strip() and l.split()[0]!="0"]
    require(len(refs)==1 and len(refs[0])==15 and refs[0][:2]==["1","16"],"alias not single geometry reference")
    f=refs[0]; v=tuple(map(float,f[2:14]))
    require(f[14].lower()==target and v[:3]==(0,0,0) and v[3:]==IDENTITY,"alias not exact identity")
    return {"target":target,"sha256":sha256(raw).hexdigest(),"identity":True}

def verify_geometry(archive):
    require(sha(archive)==GEOMETRY_SHA,"source archive drift")
    result={"receivers":{},"plates":{},"aliases":{}}
    with zipfile.ZipFile(archive) as gz:
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for k,r in sorted(MULTILEVEL_RECEIVERS.items()):
            faces,hashes=source_faces(gz,names,k)
            require(verify_cover(faces,r.boxes),"actual surface outside active slab envelope "+k)
            require(all(not core_intrusion(faces,p) for p in r.seats),"actual inset stud core obstructed "+k)
            result["receivers"][k]={"triangle_count":len(faces),"planes":sorted({p[1] for p in r.seats}),
                                    "seats":r.seats,"boxes":r.boxes,"geometry_hashes":hashes}
        for k,p in sorted(SUPPORT_PLATES.items()):
            refs=[]
            faces,hashes=source_faces(gz,names,k,stud_refs=refs)
            require({pos for pos,_,rot in refs if rot==IDENTITY}==set(p.top_centres) and len(refs)==len(p.top_centres),
                    "independent support plate top grid mismatch "+k)
            require(verify_cover(faces,[((-p.x_half,-4,-p.z_half),(p.x_half,p.height,p.z_half))]),
                    "support plate envelope drift "+k)
            require(all(not core_intrusion(faces,s) for s in p.seating_centres),"support plate inset core obstructed "+k)
            result["plates"][k]={"triangle_count":len(faces),"geometry_hashes":hashes,"top":p.top_centres,
                                  "seats":p.seating_centres}
        for k,v in REVIEWED_IDENTITY_ALIASES.items():
            result["aliases"][k]=exact_alias(gz,names,k,v)
    return result

def all_seats(rows,features,planes):
    """Reuse the actual independent standard-seat matcher at every
    discovered plane. No global-bottom restriction and no generic axis waiver.
    """
    found={}
    for y in planes:
        ss,_,unmatched=bottom_seats(rows,[f for f in features if f["kind"]!="stud_receptacle" or same(f["axis"],(0,-1,0))],(0,y,0))
        require(bool(ss) and not unmatched,"unmatched authored seating plane "+str(y))
        for s in ss:
            found[tuple(s["position"])]=s
    return found

def plate_metadata(reader,gz,names,parts):
    """The plate's small internal underside pin is not a supported
    connection. An explicitly identified mirror of that R4 primitive may
    be omitted by the historical reader, but is included in actual mesh.
    No unreviewed parser omissions accepted.
    """
    out={}
    for k in sorted(set(SUPPORT_PLATES)-set(REVIEWED_IDENTITY_ALIASES)):
        p=PROFILES[k]
        g=parts.geometry(k.removesuffix(".dat"))
        fs=[feature_record(f) for f in g.connection_metadata.features]
        rows,issues=reader.read("parts/"+k)
        ignored=[]
        for issue in sorted(issues):
            path,lineno,reason=issue.split(":",2)
            line=gz.read(names[path]).decode("utf-8-sig").splitlines()[int(lineno)-1].split(None,14)
            require(reason.strip()=="scaled/mirrored inherited connector omitted"
                    and len(line)==15 and line[14].lower()=="stud3.dat" and
                    tuple(map(float,line[2:14]))==(0,4,0,1,0,0,0,-1,0,0,0,1),
                    "unexpected support plate parser omission: "+issue)
            inner,_=reader.local("p/stud3.dat",[])
            require(bool(inner) and all(c["gender"]=="M" and c["sections"]==[["R",4,4]] for c in inner),
                    "omitted internal pin metadata changed")
            ignored.append(issue)
        require(g.complete and g.bounds is not None,"incomplete support plate geometry "+k)
        require(str(g.connection_metadata.coverage)=="complete","support plate authored metadata incomplete "+k)
        require(standard_points({"connectors":rows},"M")==set(p.top_centres),"independent male metadata grid mismatch "+k)
        found=all_seats(rows,fs,[p.height])
        require(set(found)==set(p.seating_centres),"independent female metadata grid mismatch "+k)
        authored={tuple(f["position"]) for f in fs if f["kind"]=="stud" and f["role"]=="male"
                  and f["source"] in ("ldcad_shadow","ldcad_inline") and f["confidence"]==1 and not f["occupied"]
                  and not f["centered"] and f["caps"]=="one" and not f["group"] and "slide" not in f["freedoms"]
                  and same(f["axis"],(0,-1,0)) and f.get("sections")==[("round",6,4,False)]}
        require(authored==set(p.top_centres),"primary authored male grid mismatch "+k)
        out[k]={"coverage":str(g.connection_metadata.coverage),"ignored_internal_pin_records":ignored,
                "top":p.top_centres,"seats":sorted(found)}
    return out

def run(research,archive,shadow,parts_list,shadow_dir):
    from ldraw.parts import Parts
    b=json.loads((research/"bottom-seat-evidence.json").read_text())
    require(digest(b)==B2A_RECORD_SHA256,"historical B2A record drift")
    source=verify_geometry(archive)
    parts=Parts(parts_list)
    parts.add_connection_shadow(shadow_dir)
    records={}
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        reader=Reader(sz,gz,members(sz,"shadow/",32*1024*1024),names)
        for k,row in sorted(b["records"].items()):
            if row["status"]!="experimental_bottom_witness": continue
            entry={"status":"unresolved","planes":row["shadow_seating_planes"]}
            records[k]=entry
            try:
                reader.work=0
                rows,issues=reader.read("parts/"+k)
                require(not issues,"independent metadata unresolved")
                found=all_seats(rows,row["features"],row["shadow_seating_planes"])
                seats=tuple(sorted(found))
                faces,hashes=source_faces(gz,names,k)
                require(all(not core_intrusion(faces,p) for p in seats),"one or more seat cores obstructed")
                if k in MULTILEVEL_RECEIVERS:
                    p=MULTILEVEL_RECEIVERS[k]
                    require(seats==p.seats,"active multi-level seat data mismatch")
                    require(verify_cover(faces,p.boxes),"active slab envelope not conservative")
                    # The reviewed, possibly wider cover is authoritative;
                    # a tighter candidate cover is not a prerequisite.
                    entry.update(status="active_source_corroborated",seats=seats,boxes=p.boxes,geometry_hashes=hashes)
                else:
                    boxes=derive_boxes(faces,seats)
                    entry.update(status="candidate_all_levels",seats=seats,boxes=boxes,geometry_hashes=hashes)
            except (ValueError,AssertionError,KeyError,UnicodeError,RuntimeError) as exc:
                entry.update(status="unresolved",detail=str(exc)[:240])
        metadata=plate_metadata(reader,gz,names,parts)
    return {"scope":"actual nominal source evidence, no full solid or clutch proof","catalog_fingerprint":CATALOG_PIN,
            "shadow_commit":PIN,"historical_b2a_record_sha256":B2A_RECORD_SHA256,
            "active_profile_sha256":MULTILEVEL_PROFILE_SHA256,"geometry":source,"records":records,"plate_metadata":metadata}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("research","geometry","shadow","parts-list","shadow-dir"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    result=run(a.research,a.geometry,a.shadow,a.parts_list,a.shadow_dir)
    write_json(a.research/"d1b2a-multilevel-evidence.json",result)
    summary={"profile_sha256":MULTILEVEL_PROFILE_SHA256,"record_sha256":digest(result),
             "records":{k:{x:y for x,y in v.items() if x!="geometry_hashes"} for k,v in result["records"].items()},
             "plates":result["plate_metadata"],"aliases":result["geometry"]["aliases"]}
    print("DEV016D1B2A_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require(all(result["records"][k]["status"]=="active_source_corroborated" for k in MULTILEVEL_RECEIVERS),
            "actual multi-level receiver evidence incomplete")
if __name__=="__main__": main()
