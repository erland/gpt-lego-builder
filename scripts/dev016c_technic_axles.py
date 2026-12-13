#!/usr/bin/env python3
"""C3B: pure straight axle and exterior through-cross-hole witnesses.

Restricted to cardinal-axis, cardinal-roll, single-section A6 interfaces.
Only a pure legacy axle primitive or the official beveled three-reference
assembly for the entire male part. Female
surfaces independently tested against inset cross core and section rays.
Not a full solid collision, elastic fit, torque or runtime approval.
"""
import argparse
from collections import Counter
import json
from math import cos,sin,pi,hypot,isfinite
from pathlib import Path
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN,PIN,members,sha
from dev016a_baseline import require,write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces,clip_polygon,same,EPS
from connection_profiles import apply
from dev016c_wheel_family import axis_frame,canonical,bounds,dot
from dev016c_centered_wheels import add,neg,mul,relative_pose
from dev016c_technic_pins import features_unique

FAMILY="straight-cross-axle-through-hole-v2"
INSET=0.10
SLOPE=(6-5.602)/2

def axle_interface(f,role):
    s=f.get("sections",[])
    return (f.get("kind")==("axle" if role=="male" else "axle_hole") and f.get("role")==role
            and f.get("source") in ("ldcad_shadow","ldcad_inline") and f.get("confidence")==1
            and not f.get("occupied") and not f.get("group") and f.get("caps")=="none"
            and set(f.get("freedoms",[]))=={"rotate","slide"} and len(s)==1
            and s[0][0]=="axle" and abs(s[0][1]-6)<=EPS and not s[0][3]
            and 10<=s[0][2]<=400 and abs(s[0][2]/10-round(s[0][2]/10))<1e-6
            and (role!="male" or f.get("centered")))

def core_planes(length,roll=0):
    """Union of two convex, beveled arms, shrunk by an explicit margin.
    Normal rotation defines the actual keyed cross roll, not a circle.
    """
    co,si=cos(roll),sin(roll)
    for swap in (False,True):
        planes=[((0,1,0),length-EPS),((0,-1,0),-EPS)]
        for a,b,lim in [(0,1,2-INSET),(0,-1,2-INSET)]+[(s,t*SLOPE,6-INSET) for s in (-1,1) for t in (-1,1)]:
            if swap: a,b=b,a
            planes.append(((co*a-si*b,0,si*a+co*b),lim))
        yield planes

def cross_intrusion(faces,length,roll=0):
    planes=list(core_planes(length,roll))
    for tri in faces:
        if any(max(p[j] for p in tri)<lo or min(p[j] for p in tri)>hi
               for j,lo,hi in ((0,-6,6),(1,EPS,length-EPS),(2,-6,6))):
            continue
        for arm in planes:
            poly=list(tri)
            for normal,limit in arm:
                poly=clip_polygon(poly,normal,limit)
                if not poly: break
            if poly: return True
    return False

def section_segments(faces,y):
    for tri in faces:
        hits=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if (a[1]<=y<b[1]) or (b[1]<=y<a[1]):
                t=(y-a[1])/(b[1]-a[1])
                hits.append((a[0]+t*(b[0]-a[0]),a[2]+t*(b[2]-a[2])))
        if len(hits)==2: yield hits

def ray_radius(segments,theta):
    d=(cos(theta),sin(theta))
    values=[]
    for a,b in segments:
        e=(b[0]-a[0],b[1]-a[1])
        det=d[0]*e[1]-d[1]*e[0]
        if abs(det)<1e-10: continue
        r=(a[0]*e[1]-a[1]*e[0])/det
        u=(a[0]*d[1]-a[1]*d[0])/det
        if r>=-1e-8 and -1e-8<=u<=1+1e-8: values.append(max(0,r))
    return min(values) if values else None

def section_signature(faces,length,role):
    """Eight rays at three interior slices; axes must reach nominal arm
    tips and diagonals must be keyed, not a simple round cylinder.
    Full inset female core is checked separately across all surfaces.
    """
    result=[]
    for y in (length*.15,length*.5,length*.85):
        segs=list(section_segments(faces,y))
        r=[ray_radius(segs,k*pi/4) for k in range(8)]
        if any(v is None for v in r):
            return False,result
        result.append({"axial":y,"rays":[round(v,6) for v in r]})
        diag_hi=3.0 if role=="male" else 3.9
        if not (all(5.8<=r[k]<=6.2 for k in (0,2,4,6))
                and all(2.65<=r[k]<=diag_hi for k in (1,3,5,7))):
            return False,result
    return True,result

def pure_axle_source(raw,hashes,center,axis,length):
    """Recognize the legacy full-length primitive or the official 2025-09
    beveled construction: one axial-scaled perimeter and two unscaled
    inward-facing ends. No other root geometry. All transverse columns
    cardinal and unit, no extra bodies, gaps, shear or transverse scaling.
    """
    lines=[x.split(None,14) for x in raw.decode("utf-8-sig").splitlines() if x.strip() and x.split()[0]!="0"]
    refs=[]
    frame=axis_frame(axis)
    for f in lines:
        if len(f)!=15 or f[0]!="1": return None
        child=f[14].replace("\\","/").lower()
        if child not in ("axle.dat","axlehol8.dat","axleend2.dat") or "p/"+child not in hashes: return None
        v=tuple(map(float,f[2:14]))
        if not all(map(isfinite,v)): return None
        p,m=v[:3],v[3:]
        x,y,z=(apply(m,t) for t in ((1,0,0),(0,1,0),(0,0,1)))
        if not all(any(same(t,b) or same(t,neg(b)) for b in (frame[0],frame[2])) for t in (x,z)): return None
        if abs(dot(x,z))>1e-6: return None
        refs.append((child,p,y))
    def middle(ref,name,span):
        child,p,y=ref
        return child==name and (same(y,mul(axis,span)) or same(y,mul(axis,-span))) and same(add(p,mul(y,.5)),center)
    if len(refs)==1 and middle(refs[0],"axle.dat",length):
        return {"construction":"legacy_single_axle","primitive":"p/axle.dat","sha256":hashes["p/axle.dat"],
                "axial_scale_ldu":length,"transverse_scale":1,"end_inset_ldu":0,"straight_length_ldu":length}
    if len(refs)!=3 or length<=5: return None
    mids=[r for r in refs if middle(r,"axlehol8.dat",length-5)]
    ends=[r for r in refs if r[0]=="axleend2.dat"]
    if len(mids)!=1 or len(ends)!=2: return None
    for sign in (-1,1):
        if not any(same(p,add(center,mul(axis,sign*length/2))) and same(y,mul(axis,-sign)) for _,p,y in ends):
            return None
    return {"construction":"beveled_2025_09","primitive_hashes":{k:hashes[k] for k in ("p/axlehol8.dat","p/axleend2.dat")},
            "axial_scale_ldu":length-5,"transverse_scale":1,"end_inset_ldu":0.5,"straight_length_ldu":length-5}

def local_faces(faces,origin,axis):
    return [tuple(canonical(p,origin,axis) for p in tri) for tri in faces]

def axle_proof(faces,raw,hashes,f,axis):
    length=f["sections"][0][2]
    center=tuple(f["position"])
    source=pure_axle_source(raw,hashes,center,axis,length)
    if not source: return None,{"reason":"not_pure_axial_scaled_cross_primitive"}
    opening=add(center,mul(axis,-length/2))
    b=bounds(faces,opening,axis)
    inset=source["end_inset_ldu"]
    if abs(b[0][1]-inset)>EPS or abs(b[1][1]-(length-inset))>EPS:
        return None,{"reason":"axle_length_mismatch","bounds":b,"construction":source}
    local=local_faces(faces,opening,axis)
    for tri in local:
        for x,y,z in tri:
            a,d=abs(x),abs(z)
            if not ((d<=2+EPS and a+SLOPE*d<=6+EPS) or (a<=2+EPS and d+SLOPE*a<=6+EPS)):
                return None,{"reason":"outside_nominal_cross"}
    ok,signature=section_signature(local,length,"male")
    if not ok: return None,{"reason":"axle_cross_section_mismatch","sections":signature}
    return {"center":center,"outward":axis,"length":length,"straight_length_ldu":source["straight_length_ldu"],"source":source,"sections":signature,"geometry_hashes":hashes},{"reason":"pass","construction":source["construction"],"bounds":b}

def hole_proof(faces,hashes,opening,axis,length,*,section_check=section_signature):
    b=bounds(faces,opening,axis)
    if abs(b[0][1])>EPS or abs(b[1][1]-length)>EPS:
        return None,{"reason":"not_exterior_through_slab","bounds":b}
    local=local_faces(faces,opening,axis)
    ok,signature=section_check(local,length,"female")
    if not ok: return None,{"reason":"not_keyed_cross_section","sections":signature}
    if cross_intrusion(local,length):
        return None,{"reason":"inset_cross_core_obstructed","sections":signature}
    if not cross_intrusion(local,length,pi/4):
        return None,{"reason":"wrong_roll_not_geometrically_rejected","sections":signature}
    return {"opening":opening,"insertion_axis":axis,"length":length,"bounds":b,"sections":signature,
            "wrong_roll_45_core_obstruction":True,"geometry_hashes":hashes},{"reason":"pass"}

def pair_verdict(axle,hole,offset=(0,0,0),axis=(0,1,0),roll=0,used=False):
    if used: return "occupied"
    if not same(axis,(0,1,0)) or not same(offset,(0,0,0)): return "unsupported"
    if axle.get("straight_length_ldu",axle["length"])<hole["length"]: return "insufficient_engagement"
    if roll==45 and hole.get("wrong_roll_45_core_obstruction"): return "cross_core_collision"
    if roll%90!=0: return "unsupported"
    return "nominal_witness"

def pair_witness(axle,hole):
    if pair_verdict(axle,hole)!="nominal_witness": return None
    checks={"seated":pair_verdict(axle,hole),"gap":pair_verdict(axle,hole,(0,axle["length"]+1,0)),
            "lateral_offset":pair_verdict(axle,hole,(1,0,0)),"noncollinear":pair_verdict(axle,hole,axis=(1,0,0)),
            "wrong_roll_45":pair_verdict(axle,hole,roll=45),"occupied":pair_verdict(axle,hole,used=True)}
    require(all(v!="nominal_witness" for k,v in checks.items() if k!="seated"),"negative pose admitted")
    target=add(axle["center"],mul(axle["outward"],-hole["length"]/2))
    pose=relative_pose({"anchor":target,"outward":axle["outward"]},hole)
    require(same(pose.point(hole["opening"]),target) and same(apply(pose.rotation,hole["insertion_axis"]),axle["outward"]),"pose mismatch")
    return {"checks":checks,"hole_pose_relative_axle":{"position":pose.position,"rotation":pose.rotation},
            "engagement_ldu":hole["length"],"allowed_dof":["none_at_nominal_seat"],"arbitrary_slide":"not_verified"}

def run(catalog,archive,shadow,c1):
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(c1["catalog_fingerprint"]==CATALOG_PIN and c1["shadow_commit"]==PIN,"C1 source drift")
    require(sha(archive)==c1["f4_reference_source_evidence"]["geometry_sha256"],"geometry archive drift")
    axles,holes,records={},{},{}
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for ident,row in sorted(c1["records"].items()):
            if row["status"]!="mechanical_candidate": continue
            male=[f for f in features_unique(row["mechanical_features"]) if axle_interface(f,"male")]
            female=[f for f in features_unique(row["mechanical_features"]) if axle_interface(f,"female")]
            if not male and not female: continue
            rec={"male_candidates":len(male),"female_candidates":len(female),"status":"no_conservative_witness","observations":[]}
            records[ident]=rec
            try:
                faces,hashes=source_faces(gz,names,ident)
                raw=gz.read(names["parts/"+ident])
                seen=set()
                for f in male:
                    for axis in (tuple(f["axis"]),neg(f["axis"])):
                        key=("male",tuple(f["position"]),axis,f["sections"][0][2])
                        if key in seen: continue
                        seen.add(key)
                        proof,obs=axle_proof(faces,raw,hashes,f,axis)
                        rec["observations"].append({"role":"male","axis":axis,**obs})
                        if proof: axles.setdefault(ident,[]).append(proof)
                for f in female:
                    p,axis,length=tuple(f["position"]),tuple(f["axis"]),f["sections"][0][2]
                    opening=add(p,mul(axis,-length/2)) if f["centered"] else p
                    for entry,direction in ((opening,axis),(add(opening,mul(axis,length)),neg(axis))):
                        key=("female",entry,direction,length)
                        if key in seen: continue
                        seen.add(key)
                        proof,obs=hole_proof(faces,hashes,entry,direction,length)
                        rec["observations"].append({"role":"female","opening":entry,"axis":direction,"length":length,**obs})
                        if proof: holes.setdefault(ident,[]).append(proof)
                if ident in axles or ident in holes: rec["status"]="scoped_interface_evidence"
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                rec.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                axles.pop(ident,None)
                holes.pop(ident,None)
    pairs=[]
    for ai,aa in sorted(axles.items()):
        for hi,hh in sorted(holes.items()):
            if ai==hi: continue
            found=None
            for i,a in enumerate(aa):
                for j,h in enumerate(hh):
                    w=pair_witness(a,h)
                    if w:
                        found={"axle":ai,"hole":hi,"axle_interface_index":i,"hole_interface_index":j,**w}
                        break
                if found: break
            if found: pairs.append(found)
    return {"family":FAMILY,"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"c1_record_sha256":digest(c1),
            "records":records,"axles":axles,"holes":holes,"pairs":pairs,"cross_inset_ldu":INSET,
            "scope":"scoped nominal keyed interface, cardinal roll and through-slab only; not full solid fit"}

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
    verified={p[k] for p in pairs for k in ("axle","hole")}
    inv={}
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for n,color,q,spare in row["expanded_rows"]:
            if not spare:
                c["total"]+=q
                c["exact_id_nominal_axle_witness_units"]+=q*int(n.lower()+".dat" in verified)
        inv[owner]=dict(c)
    rows=result["records"]
    ref=[p for p in pairs if p["axle"]=="3705.dat"]
    summary={"selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "axle_interface_ids":sorted(result["axles"]),"hole_interface_ids":sorted(result["holes"]),
             "witness_axle_ids":sorted({p["axle"] for p in pairs}),"witness_hole_ids":sorted({p["hole"] for p in pairs}),
             "pair_witness_count":len(pairs),"reference_pair_count":len(ref),"reference_pairs":ref[:3],
             "representatives":{k:rows.get(k) for k in ("3705.dat","3706.dat","3713.dat","32123b.dat","32039.dat")},
             "rejection_counts":dict(Counter(o["reason"] for r in rows.values() for o in r["observations"])),
             "evidence_errors":{k:v.get("detail") for k,v in rows.items() if v["status"]=="evidence_error"},
             "inventory_exact_id_candidates":inv,"record_sha256":digest(result),
             "elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"technic-axle-evidence.json",result)
    write_json(a.output/"technic-axle-summary.json",summary)
    print("DEV016C3B_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require("3705.dat" in result["axles"],"3705 actual pure axle geometry not corroborated")
    require(bool(ref),"3705 lacks an independently corroborated through-cross-hole pair")
    prior=json.loads((Path(__file__).resolve().parents[1]/"docs/evidence/dev016c-c3b-failed-results.json").read_text())
    require(set(prior["hole_interface_ids"])<=set(summary["hole_interface_ids"]),"previous cross-hole evidence regressed")
if __name__=="__main__":
    main()
