#!/usr/bin/env python3
"""C3A: standard 2L Technic pins and 1L round counterbored holes.

Complete authored metadata plus independently expanded source surfaces.
Only nominal centered seating, no elastic/clutch, arbitrary slide, axle or
production approval. Retain all rejected geometry and metadata as unresolved.
"""
import argparse
from collections import Counter
import json
from math import hypot
from pathlib import Path
import time
import zipfile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same, EPS, clip_polygon
from dev016c_wheel_family import standard_sections, canonical, bounds, slice_clearance, axis_frame
from dev016c_centered_wheels import add, neg, mul, relative_pose, isometric_pin_transform

FAMILY="technic-standard-2l-pin-1l-counterbore-v2"
PIN_PROFILE=[("round",6.25,2,True),("round",6,16,False),("round",8,4,False),
             ("round",6,16,False),("round",6.25,2,True)]
HOLE_PROFILE=[("round",8,2,False),("round",6,16,False),("round",8,2,False)]
# Faceted radius-8/16-sided surfaces differ by 8*(1-cos(pi/16))
# ~0.154 LDU; allow at most 0.20 radial difference in nominal seat.
RADIAL_TESS=0.20
BANDS=((0,2,"collar",8),(2,18,"shaft",6),(18,20,"lip",8))
REFERENCES=("3673.dat","2780.dat","32000.dat")
FRICTION_PRIMITIVES={"confric.dat","confric5.dat"}
FRICTION_MAX_RADIUS=6.30  # bounded experimental candidate class, not a collision tolerance

def authored(f,role,sections):
    return (f.get("kind")==("pin" if role=="male" else "pin_hole") and f.get("role")==role
            and f.get("source") in ("ldcad_shadow","ldcad_inline") and f.get("confidence")==1
            and f.get("centered") and not f.get("occupied") and not f.get("group")
            and f.get("caps")=="none" and set(f.get("freedoms",[]))=={"rotate","slide"}
            and standard_sections(f,sections))

def seg_distance(a,b):
    dx,dz=b[0]-a[0],b[1]-a[1]
    d=dx*dx+dz*dz
    t=max(0,min(1,-(a[0]*dx+a[1]*dz)/d)) if d else 0
    return hypot(a[0]+t*dx,a[1]+t*dz)

def polygon_radial(poly):
    """Min/max radius of a clipped planar polygon's projection. Min can
    lie inside a projected polygon, not merely on a vertex or edge.
    """
    pts=[(x,z) for x,y,z in poly]
    edges=list(zip(pts,pts[1:]+pts[:1]))
    area=sum(a[0]*b[1]-a[1]*b[0] for a,b in edges)
    cross=[a[0]*b[1]-a[1]*b[0] for a,b in edges]
    inside=abs(area)>1e-10 and (all(v>=-1e-10 for v in cross) or all(v<=1e-10 for v in cross))
    return (0.0 if inside else min(seg_distance(a,b) for a,b in edges),max(hypot(*p) for p in pts))

def radial_bands(faces):
    """Check all clipped surfaces in the interiors of three axial bands.
    EPS at nominal transition planes is excluded and explicitly reported.
    This is not a watertight-solid or contact-force test.
    """
    out={}
    for lo,hi,name,nominal in BANDS:
        radial=[]
        for tri in faces:
            if max(p[1] for p in tri)<lo+EPS or min(p[1] for p in tri)>hi-EPS:
                continue
            poly=clip_polygon(list(tri),(0,-1,0),-(lo+EPS))
            poly=clip_polygon(poly,(0,1,0),hi-EPS)
            if poly:
                radial.append(polygon_radial(poly))
        require(radial,"empty "+name+" band")
        out[name]={"min_radius":round(min(x[0] for x in radial),6),
                   "max_radius":round(max(x[1] for x in radial),6)}
    return out

def local_faces(faces,origin,axis):
    return [tuple(canonical(p,origin,axis) for p in tri) for tri in faces]

def pin_half(faces,center,axis):
    axis_frame(axis)
    b=bounds(faces,center,axis)
    if abs(b[0][1]+20)>EPS or abs(b[1][1]-20)>EPS:
        return None,{"reason":"not_exact_40_ldu_pin","bounds":b}
    local=local_faces(faces,center,axis)
    if max(hypot(p[0],p[2]) for tri in local for p in tri)>8+RADIAL_TESS:
        return None,{"reason":"extra_pin_body_protrusion","bounds":b}
    obs=radial_bands(local)
    limits={k:v["max_radius"] for k,v in obs.items()}
    # A retaining lip is required, not just a cylinder of radius six.
    # Actual source lip can be 6.5; metadata's flexible nominal 6.25
    # does not assert an exact solid profile. Counterbore must clear it.
    if not (7.8<limits["collar"]<=8+RADIAL_TESS and
            5.8<limits["shaft"]<=6+RADIAL_TESS and 6.2<limits["lip"]<=6.8):
        return None,{"reason":"pin_surface_profile_mismatch","bands":obs,"bounds":b}
    return {"anchor":center,"outward":axis,"bands":obs,"bounds":b}, {"reason":"pass","bands":obs}

def friction_source(raw,hashes,center,axis):
    """Only exactly two opposite rigid authored friction-half primitives.
    No extra geometry, scaling, inferred part-name or ID exceptions.
    Geometry proof remains independent of this source classification.
    """
    refs=[]
    for line in raw.decode("utf-8-sig").splitlines():
        f=line.split(None,14)
        if not f or f[0]=="0":
            continue
        if f[0]!="1" or len(f)!=15:
            return None
        child=f[14].replace("\\","/").lower()
        if child not in FRICTION_PRIMITIVES or "p/"+child not in hashes:
            return None
        try:
            v=tuple(map(float,f[2:14]))
            outward,parity=isometric_pin_transform(v[:3],v[3:])
        except ValueError:
            return None
        if not same(v[:3],center):
            return None
        refs.append({"primitive":child,"outward":outward,"parity":parity,"sha256":hashes["p/"+child]})
    if len(refs)!=2 or refs[0]["primitive"]!=refs[1]["primitive"]:
        return None
    if not any(same(r["outward"],axis) for r in refs) or not any(same(r["outward"],neg(axis)) for r in refs):
        return None
    return refs

def friction_candidate(obs,raw,hashes,center,axis):
    """A deliberate interference profile is NOT a nominal fit witness.
    Require exact source lineage and observed bounds from pin_half.
    """
    if obs.get("reason")!="pin_surface_profile_mismatch":
        return None
    b=obs["bands"]
    m={k:v["max_radius"] for k,v in b.items()}
    if not (7.8<m["collar"]<=8+RADIAL_TESS and
            6+RADIAL_TESS<m["shaft"]<=FRICTION_MAX_RADIUS and 6.2<m["lip"]<=6.8):
        return None
    refs=friction_source(raw,hashes,center,axis)
    if not refs:
        return None
    return {"anchor":center,"outward":axis,"bands":b,"bounds":obs["bounds"],
            "source_half_primitives":refs,"geometry_hashes":hashes,
            "evidence_tier":"elastic_fit_unverified"}

def friction_verdict(pin,hole,offset=(0,0,0),axis=(0,1,0),occupied=False):
    """Only the shaft is permitted to be an unresolved interference.
    Never return nominal_witness; unknown geometry or other interference
    cannot be relabeled as friction.
    """
    if occupied:
        return "occupied"
    if not same(axis,(0,1,0)) or not same(offset,(0,0,0)):
        return "unsupported"
    if pin.get("evidence_tier")!="elastic_fit_unverified":
        return "unsupported"
    p,h=pin["bands"],hole["bands"]
    if p["collar"]["max_radius"]>h["collar"]["min_radius"]+RADIAL_TESS or p["lip"]["max_radius"]>h["lip"]["min_radius"]:
        return "interference"
    if not (6+RADIAL_TESS<p["shaft"]["max_radius"]<=FRICTION_MAX_RADIUS and
            6-RADIAL_TESS<=h["shaft"]["min_radius"]<=6+RADIAL_TESS):
        return "unsupported"
    if p["shaft"]["max_radius"]<=h["shaft"]["min_radius"]+RADIAL_TESS:
        return "unsupported"
    return "elastic_fit_unverified"

def friction_pair(pin,hole):
    if friction_verdict(pin,hole)!="elastic_fit_unverified":
        return None
    checks={"seated":friction_verdict(pin,hole),"gap":friction_verdict(pin,hole,(0,4,0)),
            "offset":friction_verdict(pin,hole,(1,0,0)),"noncollinear":friction_verdict(pin,hole,axis=(1,0,0)),
            "partial_insertion":friction_verdict(pin,hole,(0,-2,0)),"occupied":friction_verdict(pin,hole,occupied=True)}
    require(all(v!="elastic_fit_unverified" for k,v in checks.items() if k!="seated"),"invalid friction candidate pose")
    require(verdict(pin,hole)=="interference","friction candidate must not pass strict verdict")
    pose=relative_pose(pin,hole)
    require(same(pose.point(hole["opening"]),pin["anchor"]),"incorrect relative pose")
    return {"checks":checks,"strict_verdict":"interference","evidence_tier":"elastic_fit_unverified",
            "radial_envelope_excess_ldu":round(pin["bands"]["shaft"]["max_radius"]-hole["bands"]["shaft"]["min_radius"],6),
            "hole_pose_relative_pin":{"position":pose.position,"rotation":pose.rotation}}

def hole_end(faces,center,axis):
    axis_frame(axis)
    opening=add(center,mul(axis,-10))
    b=bounds(faces,opening,axis)
    if abs(b[0][1])>EPS or abs(b[1][1]-20)>EPS:
        return None,{"reason":"hole_not_exterior_20_ldu_slab","bounds":b}
    local=local_faces(faces,opening,axis)
    obs=radial_bands(local)
    # Interior minimum and sampled actual bore surface must agree with
    # the nominal counterbore/shaft, no obstruction within inset core.
    samples={name:round(slice_clearance(local,(lo+hi)/2),6) for lo,hi,name,_ in BANDS}
    for lo,hi,name,r in BANDS:
        if obs[name]["min_radius"]<r-RADIAL_TESS or not r-RADIAL_TESS<=samples[name]<=r+RADIAL_TESS:
            return None,{"reason":"hole_surface_profile_mismatch","bands":obs,"samples":samples}
    return {"opening":opening,"insertion_axis":axis,"bands":obs,"samples":samples,"bounds":b},{"reason":"pass","bands":obs,"samples":samples}

def verdict(pin,hole,offset=(0,0,0),axis=(0,1,0),occupied=False):
    if occupied:
        return "occupied"
    if not same(axis,(0,1,0)):
        return "unsupported"
    if not same(offset,(0,0,0)):
        return "unsupported"
    for lo,hi,name,r in BANDS:
        # Only known nominal collar and shaft tolerance; the flexible
        # lip must clear the outer counterbore without tolerance credit.
        allowance=0 if name=="lip" else RADIAL_TESS
        if pin["bands"][name]["max_radius"]>hole["bands"][name]["min_radius"]+allowance:
            return "interference"
    return "nominal_witness"

def witness(pin,hole):
    if verdict(pin,hole)!="nominal_witness":
        return None
    tests={"seated":verdict(pin,hole),"gap":verdict(pin,hole,(0,4,0)),
           "offset":verdict(pin,hole,(1,0,0)),"noncollinear":verdict(pin,hole,axis=(1,0,0)),
           "partial_insertion":verdict(pin,hole,(0,-2,0)),"occupied":verdict(pin,hole,occupied=True)}
    require(all(v!="nominal_witness" for k,v in tests.items() if k!="seated"),"negative pose admitted")
    pose=relative_pose(pin,hole)
    require(same(pose.point(hole["opening"]),pin["anchor"]),"incorrect relative pose")
    return {"checks":tests,"hole_pose_relative_pin":{"position":pose.position,"rotation":pose.rotation}}

def features_unique(features):
    return {digest(f):f for f in features}.values()

def run(catalog,archive,shadow,c1):
    require(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,"catalog drift")
    require(c1["catalog_fingerprint"]==CATALOG_PIN and c1["shadow_commit"]==PIN,"C1 source drift")
    require(sha(archive)==c1["f4_reference_source_evidence"]["geometry_sha256"],"geometry archive drift")
    pins={}
    friction_pins={}
    holes={}
    records={}
    with zipfile.ZipFile(archive) as gz,zipfile.ZipFile(shadow) as sz:
        require(sz.comment.decode("ascii")==PIN,"Shadow drift")
        names=members(gz,"ldraw/",2*1024*1024*1024)
        for ident,row in sorted(c1["records"].items()):
            if row["status"]!="mechanical_candidate":
                continue
            male=[f for f in features_unique(row["mechanical_features"]) if authored(f,"male",PIN_PROFILE)]
            female=[f for f in features_unique(row["mechanical_features"]) if authored(f,"female",HOLE_PROFILE)]
            if not male and not female:
                continue
            rec={"male_candidates":len(male),"female_candidates":len(female),"status":"no_conservative_witness","observations":[]}
            records[ident]=rec
            try:
                faces,hashes=source_faces(gz,names,ident)
                for role,features in (("male",male),("female",female)):
                    seen=set()
                    for f in features:
                        for axis in (tuple(f["axis"]),neg(f["axis"])):
                            key=(tuple(f["position"]),axis)
                            if key in seen:
                                continue
                            seen.add(key)
                            fn=pin_half if role=="male" else hole_end
                            proof,obs=fn(faces,f["position"],axis)
                            rec["observations"].append({"role":role,"position":f["position"],"axis":axis,**obs})
                            if proof:
                                (pins if role=="male" else holes).setdefault(ident,[]).append({**proof,"geometry_hashes":hashes})
                            elif role=="male":
                                candidate=friction_candidate(obs,gz.read(names["parts/"+ident]),hashes,f["position"],axis)
                                if candidate:
                                    friction_pins.setdefault(ident,[]).append(candidate)
                if ident in pins or ident in holes:
                    rec["status"]="scoped_interface_evidence"
                elif ident in friction_pins:
                    rec["status"]="elastic_fit_unverified"
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                rec.update(status="evidence_error",error_type=type(exc).__name__,detail=str(exc)[:180])
                pins.pop(ident,None)
                friction_pins.pop(ident,None)
                holes.pop(ident,None)
    # One reproducible nominal pair per compatible part-ID pair, plus
    # retain all qualified interfaces. Avoid combinatorial duplicate poses.
    pairs=[]
    for pi,ps in sorted(pins.items()):
        for hi,hs in sorted(holes.items()):
            if pi==hi:
                continue
            found=None
            for i,p in enumerate(ps):
                for j,h in enumerate(hs):
                    w=witness(p,h)
                    if w:
                        found={"pin":pi,"hole":hi,"pin_half_index":i,"hole_end_index":j,**w}
                        break
                if found: break
            if found:
                pairs.append(found)
    conditional=[]
    for pi,ps in sorted(friction_pins.items()):
        for hi,hs in sorted(holes.items()):
            if pi==hi:
                continue
            found=None
            for i,p in enumerate(ps):
                for j,h in enumerate(hs):
                    w=friction_pair(p,h)
                    if w:
                        found={"pin":pi,"hole":hi,"pin_half_index":i,"hole_end_index":j,**w}
                        break
                if found: break
            if found:
                conditional.append(found)
    return {"family":FAMILY,"catalog_fingerprint":CATALOG_PIN,"shadow_commit":PIN,"c1_record_sha256":digest(c1),
            "records":records,"pins":pins,"holes":holes,"pairs":pairs,
            "friction_pins":friction_pins,"conditional_friction_pairs":conditional,
            "radial_tessellation_allowance_ldu":RADIAL_TESS,"excluded_transition_margin_ldu":EPS,
            "scope":"scoped nominal round pin interface only; not full solid/elastic fit or production"}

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
    rows=result["records"]
    pairs=result["pairs"]
    verified={p[k] for p in pairs for k in ("pin","hole")}
    conditional=result["conditional_friction_pairs"]
    conditional_ids={p[k] for p in conditional for k in ("pin","hole")}
    inv={}
    for owner,row in snapshot["sets"].items():
        c=Counter()
        for n,color,q,spare in row["expanded_rows"]:
            if not spare:
                c["total"]+=q
                c["exact_id_nominal_pin_hole_witness_units"]+=q*int(n.lower()+".dat" in verified)
                c["exact_id_elastic_unverified_only_units"]+=q*int(n.lower()+".dat" in conditional_ids-verified)
        inv[owner]=dict(c)
    reg={k:rows.get(k) for k in REFERENCES}
    reference_pairs=[p for p in pairs if p["pin"] in REFERENCES[:2] and p["hole"]=="32000.dat"]
    summary={"selected_ids":len(rows),"status_counts":dict(Counter(v["status"] for v in rows.values())),
             "pin_interface_ids":sorted(result["pins"]),"hole_interface_ids":sorted(result["holes"]),
             "witness_pin_ids":sorted({p["pin"] for p in pairs}),"witness_hole_ids":sorted({p["hole"] for p in pairs}),
             "pair_witness_count":len(pairs),"reference_pairs":reference_pairs,"representatives":reg,
             "friction_candidate_pin_ids":sorted(result["friction_pins"]),
             "conditional_friction_pair_count":len(conditional),
             "conditional_reference_pairs":[p for p in conditional if p["pin"]=="2780.dat" and p["hole"]=="32000.dat"],
             "inventory_exact_id_candidates":inv,"record_sha256":digest(result),
             "elapsed_seconds":round(time.monotonic()-t,2),"production_profiles_added":0}
    a.output.mkdir(parents=True,exist_ok=True)
    write_json(a.output/"technic-pin-evidence.json",result)
    write_json(a.output/"technic-pin-summary.json",summary)
    print("DEV016C3A_SUMMARY "+json.dumps(summary,sort_keys=True,separators=(",",":")))
    require(all(reg.values()),"missing actual Technic reference extraction")
    require(any(p["pin"]=="3673.dat" for p in reference_pairs),"3673/32000 nominal witness not corroborated")
    require("2780.dat" not in result["pins"],"friction reference incorrectly approved as nominal")
    require(bool(summary["conditional_reference_pairs"]),"2780/32000 separate elastic-fit candidate not corroborated")
    # Keep every previously corroborated strict hole, without treating the
    # failed overall C3A run as a completed acceptance.
    prior=json.loads((Path(__file__).resolve().parents[1]/"docs/evidence/dev016c-c3a-failed-results.json").read_text())
    require(set(prior["witness_hole_ids"])<=set(summary["witness_hole_ids"]),"strict round hole witnesses regressed")
if __name__=="__main__":
    main()
