#!/usr/bin/env python3
"""DEV-016C1: mechanical candidate census and scoped wheel-pin/rim witnesses.

Only direct rigid wpin2 references and the independently corroborated F4
one-ended retaining-bore class. No tyre/clutch/rolling/whole-model approval.
Other bore classes, nested pins and mechanical features remain candidates.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import hypot, isfinite
from pathlib import Path
import re
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize
from dev016b_stud_compiler import feature_record, xyz, PYLDRAW_PIN
from dev016b_bottom_seats import source_faces, same, EPS
from connection_profiles import PROFILES, WHEEL_PARTS, WHEEL_KIT, Pose, YAWS, IDENTITY, apply
from verify_wheel_kit_sources import verify as verify_f4

FAMILY="direct-rigid-wheel-pin-one-ended-retaining-bore-v1"
MECHANICAL={"pin","pin_hole","axle","axle_hole","bar","clip","hinge","rim_seat","tyre_bead"}
REFERENCES={"4600.dat","4624.dat","3641.dat","4624c01.dat","11208.dat","11209.dat","11208c01.dat","65202.dat",
            "2780.dat","3673.dat","3705.dat","32000.dat","4085c.dat","30374.dat","30383.dat","30386.dat"}
WHEEL_RE=re.compile(r"\b(?:wheel|tyre|tire|chassis|car base|wheel holder)\b",re.I)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def axis_frame(axis):
    """Right-handed frame whose local Y is the outward/insertion axis."""
    y=tuple(axis)
    require(sum(v*v for v in y)==1 and all(v in (-1,0,1) for v in y),"nonorthogonal axis")
    x=(1,0,0) if y[0]==0 else (0,0,1)
    z=cross(x,y)
    return (x,y,z)

def canonical(point,origin,axis):
    delta=tuple(p-o for p,o in zip(point,origin))
    return tuple(dot(delta,v) for v in axis_frame(axis))

def bounds(faces,origin=(0,0,0),axis=(0,1,0)):
    pts=[canonical(p,origin,axis) for tri in faces for p in tri]
    require(bool(pts),"empty geometry")
    return (tuple(min(p[i] for p in pts) for i in range(3)),tuple(max(p[i] for p in pts) for i in range(3)))

def slice_clearance(faces,plane):
    """Nearest radial distance of surface segments at an axial plane.
    Half-open crossing avoids double counting vertices; sample planes are
    interior of nominal bore regions. This is a sampled surface witness,
    not a full solid collision test.
    """
    nearest=[]
    for tri in faces:
        hits=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if (a[1]<=plane<b[1]) or (b[1]<=plane<a[1]):
                t=(plane-a[1])/(b[1]-a[1])
                hits.append((a[0]+t*(b[0]-a[0]),a[2]+t*(b[2]-a[2])))
        if len(hits)==2:
            a,b=hits
            dx,dz=b[0]-a[0],b[1]-a[1]
            d=dx*dx+dz*dz
            t=max(0,min(1,-(a[0]*dx+a[1]*dz)/d)) if d else 0
            nearest.append(hypot(a[0]+t*dx,a[1]+t*dz))
    require(bool(nearest),"empty bore slice")
    return min(nearest)

def direct_pins(raw):
    """Scan all roots, not part-number/name allowlist. Reject scaled/mirrored."""
    out=[]
    for index,line in enumerate(raw.decode("utf-8-sig").splitlines()):
        f=line.split(None,14)
        if len(f)!=15 or f[0]!="1" or f[14].replace("\\","/").lower()!="wpin2.dat":
            continue
        try:
            v=tuple(map(float,f[2:14]))
            pose=Pose(v[:3],v[3:])
            axis=apply(pose.rotation,(0,-1,0))
            axis_frame(axis)
        except ValueError:
            continue
        out.append((index,pose.position,axis))
    return out

def standard_sections(f,sections):
    actual=f.get("sections",[])
    return len(actual)==len(sections) and all(a[0]==b[0] and abs(a[1]-b[1])<=EPS and abs(a[2]-b[2])<=EPS and a[3]==b[3] for a,b in zip(actual,sections))

def interface(f,role,sections):
    return (f["kind"]==("pin" if role=="male" else "pin_hole") and f["role"]==role
            and f["source"] in ("ldcad_shadow","ldcad_inline")
            and f["confidence"]==1 and not f["occupied"] and not f["centered"]
            and not f.get("group") and f.get("caps")=="one" and "slide" not in f.get("freedoms",[])
            and standard_sections(f,sections))

PIN_SECTIONS=[("round",4,11,False),("round",4.25,1,True)]
BORE_SECTIONS=[("round",4,10,False),("round",5,2,False)]

class FilteredRoot:
    """Read-only view with one independently identified root pin omitted.
    Never mutate the pinned archive. Hash original root separately; derived
    root hash in source_faces is deliberately not treated as source hash.
    """
    def __init__(self,z,info,raw,line):
        self.z,self.info=z,info
        self.filtered=("\n".join(x for i,x in enumerate(raw.decode("utf-8-sig").splitlines()) if i!=line)+"\n").encode()
    def read(self,info):
        return self.filtered if info==self.info else self.z.read(info)

def rim_proof(faces,feature,lip_radius):
    pos,axis=feature["position"],feature["axis"]
    b=bounds(faces,pos,axis)
    if b[0][1]<-EPS or b[1][1]<12-EPS:
        return None
    local=[tuple(canonical(p,pos,axis) for p in tri) for tri in faces]
    sample={str(t):round(slice_clearance(local,t),6) for t in (0.5,5.0,9.5,10.5,11.25,11.75)}
    if not all(3.8<sample[str(t)]<4.2 for t in (0.5,5.0,9.5)):
        return None
    if not all(sample[str(t)]>lip_radius+0.1 for t in (10.5,11.25,11.75)):
        return None
    return {"opening":pos,"insertion_axis":axis,"bounds_in_bore_frame":b,"sampled_radial_clearance":sample}

def pair_verdict(holder_body,rim,offset=(0,0,0),axis=(0,1,0),used=False):
    """Both local frames aligned with pin insertion axis +Y. No tolerance
    beyond exact nominal seating. AABB body/rim contact allowed, overlap not.
    """
    a,b=holder_body
    lo,hi=rim
    translated=(tuple(x+d for x,d in zip(lo,offset)),tuple(x+d for x,d in zip(hi,offset)))
    if used:
        return "occupied"
    if all(min(b[i],translated[1][i])-max(a[i],translated[0][i])>EPS for i in range(3)):
        return "collision"
    if not same(axis,(0,1,0)) or not same(offset,(0,0,0)):
        return "unsupported"
    # All non-pin body surfaces must lie behind the seat, a conservative
    # restriction stronger than overlap-free at one rotation.
    if b[1]>EPS or lo[1]<-EPS:
        return "unsupported"
    return "nominal_witness"

def pair_witness(holder,rim):
    b=holder["body_without_pin_bounds"]
    r=rim["bounds_in_bore_frame"]
    if pair_verdict(b,r)!="nominal_witness":
        return None
    checks={"seated":pair_verdict(b,r),"gap":pair_verdict(b,r,(0,4,0)),
            "offset":pair_verdict(b,r,(1,0,0)),"wrong_axis":pair_verdict(b,r,axis=(0,-1,0)),
            "penetration":pair_verdict(b,r,(0,-4,0)),"occupied":pair_verdict(b,r,used=True)}
    require(checks["seated"]=="nominal_witness" and all(v!="nominal_witness" for k,v in checks.items() if k!="seated"),"negative pair accepted")
    return checks

def collect(catalog,archive,shadow_zip,parts_lst,shadow_dir,frozen,snapshot,f4,full_catalog=False):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(sha(archive)==frozen["geometry_archive_sha256"],"geometry archive drift")
    eligible={k:v for k,v in catalog["parts"].items() if v["usable_as_model_part"]}
    norm=normalize(archive,catalog,{k:{"reader_status":"no_data","production_profile":k in PROFILES} for k in eligible})
    require(norm["mapping_sha256"]==frozen["normalization_mapping_sha256"],"normalization drift")
    roots={k for k,v in norm["records"].items() if v["normalized_class"]=="physical_part_candidate" and v["normalized_id"]==k}
    inventory_ids={n.lower()+".dat" for v in snapshot["sets"].values() for n,c,q,s in v["expanded_rows"] if not s}
    parts=Parts(parts_lst)
    parts.add_connection_shadow(shadow_dir)
    output={}
    holders={}
    rims={}
    lip=max(v["tip_max_radius"] for v in f4["pin_sections"].values())
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow_zip) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        pin_roots={}
        for ident in sorted(roots):
            raw=gz.read(names["parts/"+ident])
            refs=direct_pins(raw)
            if refs:
                pin_roots[ident]=refs
        targets=(roots&inventory_ids)|set(pin_roots)|{k for k in roots if WHEEL_RE.search(eligible[k]["description"])}|(REFERENCES&set(eligible))
        if full_catalog:
            targets|=roots
        require({"4600.dat","4624.dat","11208.dat","11209.dat","65202.dat"}<=targets,"required actual references missing")
        for i,ident in enumerate(sorted(targets)):
            if i%32==0:
                clear_part_geometry_cache(parts)
            row={"description":eligible[ident]["description"],"status":"unresolved","direct_pin_count":len(pin_roots.get(ident,[]))}
            output[ident]=row
            try:
                g=parts.geometry(ident.removesuffix(".dat"))
                fs=[feature_record(f) for f in g.connection_metadata.features]
                row.update(coverage=str(g.connection_metadata.coverage),geometry_complete=g.complete,
                           mechanical_features=[f for f in fs if f["kind"] in MECHANICAL],
                           feature_kinds=sorted({f["kind"] for f in fs}))
                if not g.complete or row["coverage"]!="complete":
                    row["status"]="partial_metadata_or_geometry"
                    continue
                row["status"]="mechanical_candidate" if row["mechanical_features"] else "no_mechanical_features"
                if ident in pin_roots:
                    raw=gz.read(names["parts/"+ident])
                    for lineno,pos,axis in pin_roots[ident]:
                        if not any(interface(f,"male",PIN_SECTIONS) and same(f["position"],pos) and same(f["axis"],axis) for f in fs):
                            continue
                        body,hashes=source_faces(FilteredRoot(gz,names["parts/"+ident],raw,lineno),names,ident)
                        bb=bounds(body,pos,axis)
                        hashes.pop("parts/"+ident,None)
                        if bb[1][1]>EPS:
                            continue
                        holders.setdefault(ident,[]).append({"anchor":pos,"outward":axis,"source_line":lineno+1,
                            "body_without_pin_bounds":bb,"root_sha256":sha256(raw).hexdigest(),
                            "remaining_body_dependency_hashes":hashes,"pin_primitive":"p/wpin2.dat"})
                # Description identifies rims, not bore compatibility. Exact
                # metadata and independent source geometry are still required.
                if re.match(r"^Wheel Rim\b"," ".join(eligible[ident]["description"].split()),re.I):
                    bore=[f for f in fs if interface(f,"female",BORE_SECTIONS)]
                    if bore:
                        faces,hashes=source_faces(gz,names,ident)
                        for f in bore:
                            proof=rim_proof(faces,f,lip)
                            if proof:
                                rims.setdefault(ident,[]).append({**proof,"geometry_hashes":hashes})
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                holders.pop(ident,None)
                rims.pop(ident,None)
        require(set(output)==targets,"selected partition mismatch")
    pairs=[]
    for hi,hs in sorted(holders.items()):
        for ri,rs in sorted(rims.items()):
            for h in hs:
                for r in rs:
                    checks=pair_witness(h,r)
                    if checks:
                        pairs.append({"holder":hi,"rim":ri,"pin_anchor":h["anchor"],"pin_axis":h["outward"],
                                      "rim_opening":r["opening"],"rim_axis":r["insertion_axis"],"checks":checks})
    return {"family":FAMILY,"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"pyldraw3_commit":PYLDRAW_PIN,
            "roots_scanned":len(roots),"direct_pin_roots":sorted(pin_roots),"records":output,"holders":holders,"rims":rims,"pairs":pairs,
            "f4_reference_source_evidence":f4}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","parts-list","shadow-dir","snapshot","baseline-results","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument('--full-catalog',action='store_true',help='Extract all normalized physical roots, plus focused reference IDs')
    a=p.parse_args()
    t=time.monotonic()
    evidence=json.loads(a.baseline_results.read_text())["raw_catalog"]
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"inventory drift")
    frozen={"geometry_archive_sha256":evidence["geometry_archive_sha256"],"normalization_mapping_sha256":snapshot["normalization_mapping_sha256"]}
    f4=verify_f4(a.shadow,a.geometry,a.catalog)
    result=collect(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,frozen,snapshot,f4,full_catalog=a.full_catalog)
    rows=result["records"]
    pairs=result["pairs"]
    verified={p[k] for p in pairs for k in ("holder","rim")}
    kinds=Counter(k for v in rows.values() for k in set(v["feature_kinds"])&MECHANICAL if v["status"]=="mechanical_candidate")
    inv={}
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for number,color,qty,spare in row["expanded_rows"]:
            if spare: continue
            ident=number.lower()+".dat"
            c["total"]+=qty
            c["scoped_wheel_pair_exact_id"]+=qty*int(ident in verified)
            for k in set(rows.get(ident,{}).get("feature_kinds",[]))&MECHANICAL:
                c[k+"_candidate"]+=qty
        inv[owner]=dict(c)
    summary={"selection_scope":"full_catalog" if a.full_catalog else "focused","roots_scanned":result["roots_scanned"],"selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "mechanical_kind_candidate_counts":dict(kinds),"direct_pin_roots":result["direct_pin_roots"],
             "witness_holder_ids":sorted({p["holder"] for p in pairs}),"witness_rim_ids":sorted({p["rim"] for p in pairs}),
             "pair_witness_count":len(pairs),"inventory_exact_id_candidates":inv,
             "representatives":{k:rows[k] for k in sorted(REFERENCES&set(rows))},
             "record_sha256":digest(result),"elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"mechanical-wheel-evidence.json",result)
    write_json(a.output/"mechanical-wheel-summary.json",summary)
    print("DEV016C1_SUMMARY "+json.dumps({**summary,"representatives":{k:{**v,"mechanical_features":v.get("mechanical_features",[])[:16]} for k,v in summary["representatives"].items()}},sort_keys=True,separators=(",",":")))
    require(any(p["holder"]=="4600.dat" and p["rim"]=="4624.dat" for p in pairs),"F4 rim/holder reference witness not reproduced")
if __name__=="__main__":
    main()
