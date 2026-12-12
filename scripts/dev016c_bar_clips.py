#!/usr/bin/env python3
"""C4A: pure R4 bars and open R4/8 clips, scoped seated surface evidence.

No elastic snap/clutch proof, arbitrary slide, hinges or runtime approval.
Inspect full bar-length inset core, not only the clip's central slice.
"""
import argparse
from collections import Counter
import json
from math import cos,sin,pi,hypot
from pathlib import Path
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN,PIN,members,sha
from dev016a_baseline import require,write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces,clip_polygon,same,EPS
from connection_profiles import apply
from dev016c_wheel_family import axis_frame,canonical,bounds
from dev016c_centered_wheels import add,neg,mul,relative_pose
from dev016c_technic_pins import features_unique
from dev016c_technic_axles import section_segments,ray_radius

FAMILY="pure-round-bar-open-clip-v1"
RADIUS=4
CORE=RADIUS*cos(pi/16)-EPS
REFERENCES=("30374.dat","4085c.dat")

def interface(f,role):
    s=f.get("sections",[])
    return (f.get("kind")==("bar" if role=="male" else "clip") and f.get("role")==role
            and f.get("source") in ("ldcad_shadow","ldcad_inline") and f.get("confidence")==1
            and f.get("centered") and not f.get("occupied") and not f.get("group")
            and f.get("caps")=="none" and set(f.get("freedoms",[]))==({"rotate","slide"} if role=="male" else {"rotate"})
            and len(s)==1 and s[0][0]=="round" and abs(s[0][1]-RADIUS)<=EPS and not s[0][3]
            and (8<=s[0][2]<=400 if role=="male" else abs(s[0][2]-8)<=EPS))

def local_faces(faces,center,axis):
    axis_frame(axis)
    return [tuple(canonical(p,center,axis) for p in tri) for tri in faces]

def radial_rays(faces,y,n=32):
    segs=list(section_segments(faces,y))
    return [ray_radius(segs,k*2*pi/n) for k in range(n)]

def cylinder_intrusion(local,length,radial=CORE):
    planes=[((cos((2*k+1)*pi/16),0,sin((2*k+1)*pi/16)),radial) for k in range(16)]
    planes.extend([((0,1,0),length/2-EPS),((0,-1,0),length/2-EPS)])
    for tri in local:
        if any(max(p[j] for p in tri)<lo or min(p[j] for p in tri)>hi
               for j,lo,hi in ((0,-4,4),(1,-length/2,length/2),(2,-4,4))):
            continue
        poly=list(tri)
        for normal,limit in planes:
            poly=clip_polygon(poly,normal,limit)
            if not poly: break
        if poly: return True
    return False

def bar_proof(local,length):
    pts=[p for tri in local for p in tri]
    if not pts: return None,{"reason":"empty_bar"}
    lo,hi=min(p[1] for p in pts),max(p[1] for p in pts)
    radial=max(hypot(p[0],p[2]) for p in pts)
    if abs(lo+length/2)>EPS or abs(hi-length/2)>EPS or radial>4+EPS:
        return None,{"reason":"bar_envelope_mismatch","axial_bounds":[lo,hi],"max_radius":radial}
    signature=[]
    for y in (-length*.35,0,length*.35):
        rr=radial_rays(local,y)
        signature.append([round(x,6) if x is not None else None for x in rr])
        if any(x is None or not 3.85<=x<=4+EPS for x in rr):
            return None,{"reason":"bar_not_uniform_round_section","rays":signature}
    # Require source triangles on both end planes covering the axis, not
    # merely an open tube with matching outer radius.
    for y in (lo,hi):
        caps=[tri for tri in local if all(abs(p[1]-y)<=EPS for p in tri)]
        found=False
        for tri in caps:
            pp=[(p[0],p[2]) for p in tri]
            area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pp,pp[1:]+pp[:1]))
            cross=[a[0]*b[1]-a[1]*b[0] for a,b in zip(pp,pp[1:]+pp[:1])]
            if abs(area)>1e-8 and (all(v>=-1e-8 for v in cross) or all(v<=1e-8 for v in cross)):
                found=True
                break
        if not found: return None,{"reason":"bar_end_not_capped"}
    return {"length":length,"max_radius":radial,"section_rays":signature},{"reason":"pass"}

def clip_proof(local):
    """Three sections with a consistent open sector and seated arc. No
    inferred retention force: the open sector is geometric evidence only.
    Rays that hit distant body surfaces are not treated as an opening.
    """
    observations=[]
    open_rays=set(range(32))
    bearing_rays=set(range(32))
    for y in (-3,0,3):
        rr=radial_rays(local,y)
        observations.append([round(x,6) if x is not None else None for x in rr])
        open_rays&={i for i,r in enumerate(rr) if r is None}
        bearing_rays&={i for i,r in enumerate(rr) if r is not None and 3.85<=r<=4.2}
    if not any(all((i+k)%32 in open_rays for k in range(3)) for i in open_rays):
        return None,{"reason":"no_consistent_open_sector","rays":observations}
    if len(bearing_rays)<16:
        return None,{"reason":"insufficient_seated_bearing_arc","rays":observations}
    if cylinder_intrusion(local,8):
        return None,{"reason":"seated_core_obstructed","rays":observations}
    return {"length":8,"section_rays":observations,"open_ray_indices":sorted(open_rays),
            "bearing_ray_indices":sorted(bearing_rays)},{"reason":"pass"}

def verdict(bar,clip,local,offset=(0,0,0),axis=(0,1,0),used=False):
    if used: return "occupied"
    if not same(axis,(0,1,0)) or not same(offset,(0,0,0)): return "unsupported"
    if bar["length"]<clip["length"]: return "insufficient_engagement"
    if cylinder_intrusion(local,bar["length"]): return "core_collision"
    return "nominal_witness"

def witness(bar,clip,local):
    if verdict(bar,clip,local)!="nominal_witness": return None
    tests={"seated":verdict(bar,clip,local),"gap":verdict(bar,clip,local,(0,bar["length"]+1,0)),
           "lateral_offset":verdict(bar,clip,local,(1,0,0)),
           "noncollinear":verdict(bar,clip,local,axis=(1,0,0)),
           "occupied":verdict(bar,clip,local,used=True)}
    require(all(v!="nominal_witness" for k,v in tests.items() if k!="seated"),"negative pose admitted")
    pose=relative_pose({"anchor":bar["center"],"outward":bar["axis"]},
                       {"opening":clip["center"],"insertion_axis":clip["axis"]})
    require(same(pose.point(clip["center"]),bar["center"]) and same(apply(pose.rotation,clip["axis"]),bar["axis"]),"pose mismatch")
    return {"checks":tests,"clip_pose_relative_bar":{"position":pose.position,"rotation":pose.rotation},
            "engagement_ldu":clip["length"],"arbitrary_slide":"not_verified",
            "snap_insertion_and_retention":"not_verified"}

def run(catalog,archive,shadow,c1):
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(c1["catalog_fingerprint"]==CATALOG_PIN and c1["shadow_commit"]==PIN,"C1 source drift")
    require(sha(archive)==c1["f4_reference_source_evidence"]["geometry_sha256"],"geometry archive drift")
    bars,clips,clip_meshes,records,hinges={},{},{},{},{}
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for ident,row in sorted(c1["records"].items()):
            fs=row.get("mechanical_features",[])
            hf=[f for f in features_unique(fs) if f["kind"]=="hinge"]
            if hf: hinges[ident]={"metadata_status":row["status"],"features":hf,"status":"finger_profile_not_yet_verified"}
            if row["status"]!="mechanical_candidate": continue
            male=[f for f in features_unique(fs) if interface(f,"male")]
            female=[f for f in features_unique(fs) if interface(f,"female")]
            if not male and not female: continue
            rec={"male_candidates":len(male),"female_candidates":len(female),"status":"no_conservative_witness","observations":[]}
            records[ident]=rec
            try:
                faces,hashes=source_faces(gz,names,ident)
                for role,features in (("male",male),("female",female)):
                    seen=set()
                    for f in features:
                        axis,center=tuple(f["axis"]),tuple(f["position"])
                        key=(center,axis,f["sections"][0][2])
                        if key in seen: continue
                        seen.add(key)
                        local=local_faces(faces,center,axis)
                        proof,obs=bar_proof(local,f["sections"][0][2]) if role=="male" else clip_proof(local)
                        rec["observations"].append({"role":role,"center":center,"axis":axis,**obs})
                        if proof:
                            (bars if role=="male" else clips).setdefault(ident,[]).append({**proof,"center":center,"axis":axis,"geometry_hashes":hashes})
                            if role=="female": clip_meshes.setdefault(ident,[]).append(local)
                if ident in bars or ident in clips: rec["status"]="scoped_interface_evidence"
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                rec.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                bars.pop(ident,None)
                clips.pop(ident,None)
                clip_meshes.pop(ident,None)
    pairs=[]
    for bi,bs in sorted(bars.items()):
        for ci,cs in sorted(clips.items()):
            if bi==ci: continue
            found=None
            for i,b in enumerate(bs):
                for j,(c,local) in enumerate(zip(cs,clip_meshes[ci])):
                    w=witness(b,c,local)
                    if w:
                        found={"bar":bi,"clip":ci,"bar_interface_index":i,"clip_interface_index":j,**w}
                        break
                if found: break
            if found: pairs.append(found)
    return {"family":FAMILY,"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"c1_record_sha256":digest(c1),
            "records":records,"bars":bars,"clips":clips,"pairs":pairs,"hinge_candidates":hinges,
            "inset_core_apothem_ldu":CORE,"scope":"nominal seated surface evidence only; snap insertion, retention and full solid fit not verified"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("catalog","geometry","shadow","c1","snapshot","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    t=time.monotonic()
    c1=json.loads(a.c1.read_text())
    snapshot=json.loads(a.snapshot.read_text())
    require(digest(snapshot["sets"])==snapshot["snapshot_sha256"],"inventory drift")
    result=run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,c1)
    pairs=result["pairs"]
    verified={p[k] for p in pairs for k in ("bar","clip")}
    inv={}
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for n,color,q,spare in row["expanded_rows"]:
            if not spare:
                c["total"]+=q
                c["exact_id_nominal_bar_clip_witness_units"]+=q*int(n.lower()+".dat" in verified)
        inv[owner]=dict(c)
    rows=result["records"]
    ref=[p for p in pairs if p["bar"]=="30374.dat" and p["clip"]=="4085c.dat"]
    summary={"selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "bar_interface_ids":sorted(result["bars"]),"clip_interface_ids":sorted(result["clips"]),
             "witness_bar_ids":sorted({p["bar"] for p in pairs}),"witness_clip_ids":sorted({p["clip"] for p in pairs}),
             "pair_witness_count":len(pairs),"reference_pairs":ref,"hinge_candidate_ids":sorted(result["hinge_candidates"]),
             "representatives":{k:rows.get(k) for k in REFERENCES},
             "rejection_counts":dict(Counter(o["reason"] for r in rows.values() for o in r["observations"])),
             "evidence_errors":{k:v.get("detail") for k,v in rows.items() if v["status"]=="evidence_error"},
             "inventory_exact_id_candidates":inv,"record_sha256":digest(result),
             "elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"bar-clip-evidence.json",result)
    write_json(a.output/"bar-clip-summary.json",summary)
    print("DEV016C4A_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require("30374.dat" in result["bars"],"actual standard bar geometry not corroborated")
    require(bool(ref),"30374/4085c nominal clip seat not corroborated")
if __name__=="__main__":
    main()
