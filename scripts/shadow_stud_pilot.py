#!/usr/bin/env python3
"""F2: small, explicit standard-stud pilot; not a runtime delivery path."""
import argparse
import json
from pathlib import Path
from types import MappingProxyType

from connection_profiles import PROFILES, LEGACY_PROFILES, BASE_PROFILES, Profile, Pose, YAWS, place, match_pair
from assembly_graph import PhysicalPart, analyze
from read_shadow_connectors import standard_points
from audit_shadow_sources import PIN, CATALOG_PIN, sha
from verify_connection_profile_sources import check

# Independent expected nominal dimensions in LDU; verified against real geometry.
# X is long axis, even when the LDraw description lists the short dimension first.
PILOT_DIMENSIONS = {
    "3021.dat": (30,20,8),  # Plate 2 x 3
    "3022.dat": (20,20,8),  # Plate 2 x 2
    "3795.dat": (60,20,8),  # Plate 2 x 6
    "3031.dat": (40,40,8),  # Plate 4 x 4
    "3032.dat": (60,40,8),  # Plate 4 x 6
    "3034.dat": (80,20,8),  # Plate 2 x 8
    "3035.dat": (80,40,8),  # Plate 4 x 8
}

def candidate_profiles(data):
    """Only explicit reviewed part IDs, complete nominal grids on BOTH sides."""
    if data["shadow_commit"]!=PIN or data["catalog_fingerprint"]!=CATALOG_PIN:
        raise ValueError("Unexpected F1 candidate snapshot")
    profiles=dict(BASE_PROFILES)
    for ident,(x,z,h) in PILOT_DIMENSIONS.items():
        p=Profile(ident,x,z,h,"not separately reviewed; see actual archive header","https://library.ldraw.org/")
        raw=data["parts"][ident]
        if raw["status"]!="candidate" or raw["issues"]:
            raise ValueError(f"{ident}: unresolved candidate")
        if standard_points(raw,"M")!=set(p.top_centres) or standard_points(raw,"F")!=set(p.seating_centres):
            raise ValueError(f"{ident}: incomplete or inconsistent standard grid")
        # Confirm actual selected cylinder sections: stud length 4, receiver >=4.
        for gender,points in (("M",p.top_centres),("F",p.seating_centres)):
            for point in points:
                if not any(tuple(c["position"])==point and c["gender"]==gender
                           and len(c["sections"])==1 and c["sections"][0][:2]==["R",6]
                           and (c["sections"][0][2]==4 if gender=="M" else c["sections"][0][2]>=4)
                           and c["caps"]=="one" and not c["center"] and not c["slide"] and not c["group"]
                           and tuple(c["rotation"][i] for i in (1,4,7))==(0,1,0)
                           for c in raw["connectors"]):
                    raise ValueError(f"{ident}: unsupported cylinder seating")
        profiles[ident]=p
    return MappingProxyType(profiles)

def exercise(profiles):
    """Independent literal oracles. Reuse actual placement, graph and collision logic."""
    count=0
    def verify(name,nodes,expected,edges,components,code=None,centres=None):
        nonlocal count
        p=[PhysicalPart((str(i),),kind,Pose(pos,rot)) for i,(kind,pos,rot) in enumerate(nodes)]
        r=analyze(p,profiles=profiles)
        assert r==analyze(p,profiles=profiles),name
        assert (r["result"],len(r["edges"]),r["statistics"]["component_count"])==(expected,edges,components),(name,r)
        if code:
            assert code in {f["code"] for f in r["findings"]},(name,r)
        if centres is not None:
            assert sorted(len(e["centres_ldu"]) for e in r["edges"])==sorted(centres),(name,r)
        assert r["checks"]["stability"]=="not_checked"
        count+=1
    I=YAWS[0]; Y=YAWS[1]; X=(1,0,0,0,0,-1,0,1,0)
    # Pair all new and original profiles, independently count stud overlap on a common lattice.
    # Align the minimum X/Z edges; use literal expected sizes from the reviewed table.
    dims={"3001.dat":(40,20,24),"3003.dat":(20,20,24),"3020.dat":(40,20,8),**PILOT_DIMENSIONS}
    for lo,(lx,lz,lh) in dims.items():
        for hi,(hx,hz,hh) in dims.items():
            pos=(hx-lx,-hh,hz-lz)
            n=min(lx,hx)*min(lz,hz)//100
            verify(f"{lo}/{hi}",[(lo,(0,0,0),I),(hi,pos,I)],"pass",1,1,centres=[n])
            verify(f"gap {lo}/{hi}",[(lo,(0,0,0),I),(hi,(pos[0],pos[1]-8,pos[2]),I)],"fail",0,2,"BV101")
            verify(f"collision {lo}/{hi}",[(lo,(0,0,0),I),(hi,(pos[0],pos[1]+4,pos[2]),I)],"fail",0,2,"BV201")
            # Rotated upper part has exchanged nominal width/depth.
            n=min(lx,hz)*min(lz,hx)//100
            verify(f"yaw {lo}/{hi}",[(lo,(0,0,0),I),(hi,(hz-lx,-hh,hx-lz),Y)],"pass",1,1,centres=[n])
    for ident,(x,z,h) in PILOT_DIMENSIONS.items():
        verify("one stud column",[(ident,(0,0,0),I),(ident,(2*x-20,-h,0),I)],"pass",1,1,centres=[z//10])
        verify("half stud",[(ident,(0,0,0),I),(ident,(10,-h,0),I)],"partial",0,2,"BV092")
        verify("side contact",[(ident,(0,0,0),I),(ident,(2*x,0,0),I)],"fail",0,2,"BV101")
        verify("sideways",[(ident,(0,0,0),I),(ident,(0,-h,0),X)],"partial",0,2,"BV091")
        verify("unknown",[(ident,(0,0,0),I),("3004.dat",(0,-24,0),I)],"partial",0,2,"BV091")
    # Useful small chassis/floor assembly: two bricks joined by a long plate,
    # then a rotated rectangular plate; no wheel claim yet.
    bridge=[("3003.dat",(-40,0,0),I),("3003.dat",(40,0,0),I),
            ("3795.dat",(0,-8,0),I)]
    verify("bridge",bridge,"pass",2,1,centres=[4,4])
    verify("bridge absent",bridge[:2],"fail",0,2,"BV101")
    verify("chassis",bridge+[("3034.dat",(0,-16,0),Y)],"pass",3,1,centres=[4,4,4])
    assert len(BASE_PROFILES)==3 and place("3795.dat",Pose(),profiles=BASE_PROFILES) is None
    assert analyze([PhysicalPart(("pilot",),"3795.dat",Pose())],profiles=BASE_PROFILES)["result"]=="partial"
    return count

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("candidates","geometry","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    data=json.loads(a.candidates.read_text())
    if data["ldraw_archive_sha256"]!=sha(a.geometry):
        raise ValueError("Candidate geometry mismatch")
    profiles=candidate_profiles(data)
    assert {k:(p.x_half,p.z_half,p.height) for k,p in profiles.items()}=={k:(p.x_half,p.z_half,p.height) for k,p in LEGACY_PROFILES.items()},'Shipped historical pilot data differs from verified source'
    # Reuse A's actual geometry traversal and generalize the rectangular tube
    # grid to both axes. Check studs, body bounds, rim, tubes and protrusion.
    evidence=check(a.geometry,{k:profiles[k] for k in PILOT_DIMENSIONS})
    count=exercise(profiles)
    report={"scope":"offline experimental nominal standard-stud profiles; not runtime or physical acceptance",
            "shadow_commit":PIN,"catalog_fingerprint":CATALOG_PIN,
            "candidate_json_sha256":sha(a.candidates),"geometry_archive_sha256":sha(a.geometry),
            "experimental_profiles":sorted(profiles),"production_profiles":sorted(PROFILES),
            "graph_cases":count,"geometry":evidence,"result":"pass"}
    a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(f"DEV-014F2: {len(profiles)} experimental profiles, {count} graph cases PASS; production data {len(PROFILES)}")
if __name__=="__main__":
    main()
