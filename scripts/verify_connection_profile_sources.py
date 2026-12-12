"""Verify fixed nominal profiles against the actual official LDraw ZIP.

Not a generic parser; bounded dependency traversal of these specific parts.
Records raw hashes of all referenced geometry files, no third-party geometry
is copied into the project or runtime packages.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from connection_profiles import BASE_PROFILES, BASE_PROFILE_VERSION, RECTANGULAR_EXTENSION, B1_INDEX_SHA256, IDENTITY, transform, multiply

def check(archive,profiles=BASE_PROFILES):
    report={}
    with ZipFile(archive) as z:
        names={}
        for name in z.namelist():
            norm=name.replace("\\","/").lower()
            if norm.startswith("ldraw/"):
                norm=norm[6:]
            if norm.startswith(("parts/","p/")) and norm.endswith(".dat"):
                if norm in names:
                    raise ValueError(f"Duplicate geometry path: {norm}")
                names[norm]=name
        for part,profile in profiles.items():
            hashes={}
            studs=[]
            tubes=[]
            body=set()
            all_points=set()
            calls=0
            observed_header=None
            def walk(path,pos,mat,trail,body_geometry=True,recognize=True):
                nonlocal calls, observed_header
                calls+=1
                if calls>20000 or len(trail)>24 or path in trail:
                    raise ValueError(f"Geometry traversal budget/cycle: {path}")
                raw=z.read(names[path])
                if len(raw)>2_000_000:
                    raise ValueError("Geometry member too large")
                hashes[path]=sha256(raw).hexdigest()
                lines=raw.decode("utf-8-sig",errors="replace").splitlines()
                if not trail:
                    headers=[" ".join(l.split()) for l in lines
                             if l.split()[:3]==["0","!LDRAW_ORG","Part"]]
                    assert len(headers)==1,(part,"official part header",headers)
                    observed_header=headers[0]
                    # Web tracker metadata and the current complete.zip may
                    # differ. Establish the initial archive evidence from its
                    # actual header/hash, not a guessed release string.
                    print(f"{part}: archive header {observed_header}; tracker reviewed update {profile.source_update}",flush=True)
                for line in lines:
                    words=line.split()
                    if not words: continue
                    if words[0]=="1":
                        p=tuple(map(float,words[2:5]))
                        r=tuple(map(float,words[5:14]))
                        ref=" ".join(words[14:]).replace("\\","/").lower()
                        child=next((k for k in ("p/"+ref,"parts/"+ref) if k in names),None)
                        if child is None: raise ValueError(f"Missing dependency {ref} of {path}")
                        world_p=transform(pos,mat,p)
                        world_r=multiply(mat,r)
                        is_stud=recognize and ref=="stud.dat"
                        is_tube=recognize and ref=="stud4.dat"
                        if is_stud:
                            assert world_r==IDENTITY,(part,ref,world_r)
                            studs.append(world_p)
                        if is_tube:
                            tubes.append((world_p,world_r))
                        walk(child,world_p,world_r,(*trail,path),
                             body_geometry and not is_stud and not is_tube,
                             recognize and not is_stud and not is_tube)
                    elif words[0] in ("3","4"):
                        for i in range(2,len(words),3):
                            p=transform(pos,mat,tuple(map(float,words[i:i+3])))
                            p=tuple(round(v,6) for v in p)
                            all_points.add(p)
                            if body_geometry: body.add(p)
            walk("parts/"+part,(0,0,0),IDENTITY,())
            assert sorted(studs)==sorted(profile.top_centres),(part,studs)
            lo=tuple(min(p[i] for p in body) for i in range(3))
            hi=tuple(max(p[i] for p in body) for i in range(3))
            assert lo==(-profile.x_half,0,-profile.z_half),(part,lo)
            assert hi==(profile.x_half,profile.height,profile.z_half),(part,hi)
            # Bottom rim outer corners and inner aperture corners: actual
            # seating plane, 4 LDU nominal side walls. Not inferred from name.
            for x,zhalf in ((profile.x_half,profile.z_half),
                            (profile.x_half-4,profile.z_half-4)):
                for xx in (-x,x):
                    for zz in (-zhalf,zhalf):
                        assert (xx,profile.height,zz) in body,(part,xx,zz,"rim")
            expected_tubes=[((x,4,z),(1,0,0,0,-(profile.height-4)/4,0,0,0,1))
                            for x in range(-profile.x_half+20,profile.x_half,20)
                            for z in range(-profile.z_half+20,profile.z_half,20)]
            assert sorted(tubes)==sorted(expected_tubes),(part,tubes)
            assert min(p[1] for p in all_points)==-4,(part,"stud protrusion")
            report[part]={"tracker_reviewed_update":profile.source_update,
                          "archive_part_header":observed_header,
                          "source_url":profile.source_url,"files_sha256":dict(sorted(hashes.items())),
                          "body_min":lo,"body_max":hi,"stud_centres":sorted(studs),
                          "underside_tubes":tubes,"stud_protrusion_ldu":4,
                          "scope":"nominal standard stud seating; not physical clutch proof"}
    return {"result":"pass","profile_version":BASE_PROFILE_VERSION,"parts":report}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    evidence=check(a.archive)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print(json.dumps(evidence,sort_keys=True))
    # Independent reviewed archive evidence, captured from actual official
    # CI 48589051609. Any dependency drift requires explicit profile review.
    baseline=Path(__file__).resolve().parents[1]/"docs/dev-014a-profile-evidence.json"
    expected=json.loads(baseline.read_text(encoding="utf-8"))
    # Compare JSON values, not Python tuple-versus-list container types.
    if json.loads(json.dumps(evidence))!=expected:
        raise ValueError("Official connection profile source drift: review actual evidence against the pinned archive before updating profiles")
    print("DEV-014A official LDraw profile evidence: PASS (reviewed source hashes match)")
    # Recheck source surfaces of the new profiles on every official CI/release.
    frozen="5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241"
    with a.archive.open("rb") as stream:
        actual=sha256()
        for block in iter(lambda:stream.read(1024*1024),b""): actual.update(block)
    if actual.hexdigest()!=frozen:
        raise ValueError("DEV-016D1A official geometry snapshot drift")
    extension=check(a.archive,RECTANGULAR_EXTENSION)
    evidence["dev016d1a"]={"result":"pass","b1_index_sha256":B1_INDEX_SHA256,"geometry_archive_sha256":frozen,
                          "parts":extension["parts"]}
    a.report.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print("DEV016D1A_SOURCE_PASS "+json.dumps({"new_profiles":len(extension["parts"]),"index_sha256":B1_INDEX_SHA256,
                                             "geometry_archive_sha256":frozen},sort_keys=True))
    from dev016d_multilevel_seats import verify_geometry
    from connection_profiles import SUPPORT_PLATES,MULTILEVEL_PROFILE_SHA256
    plate_evidence=check(a.archive,SUPPORT_PLATES)
    level_evidence=verify_geometry(a.archive)
    evidence["dev016d1b2a"]={"result":"pass","profile_sha256":MULTILEVEL_PROFILE_SHA256,
                           "support_plates":plate_evidence["parts"],"multilevel":level_evidence}
    a.report.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print("DEV016D1B2A_SOURCE_PASS "+json.dumps({"profile_sha256":MULTILEVEL_PROFILE_SHA256,
        "plates":sorted(SUPPORT_PLATES),"receivers":{k:{"planes":v["planes"],"triangle_count":v["triangle_count"]}
          for k,v in level_evidence["receivers"].items()}},sort_keys=True))

if __name__=="__main__":
    main()
