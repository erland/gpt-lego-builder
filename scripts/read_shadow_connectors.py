#!/usr/bin/env python3
"""Experimental read-only Shadow cylinder candidates; NOT a physical validator."""
import argparse
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import re
import zipfile

from audit_shadow_sources import PIN, CATALOG_PIN, SNAP, members, resolve, sha
from connection_profiles import Pose, IDENTITY

PILOT = ("3001","3003","3020","3004","3005","3010","3009","3622",
         "3021","3022","3023","3024","3795","3031","3032","3034","3035","3710")
PARAM = re.compile(r"\[([A-Za-z0-9_]+)=([^\[\]]*)\]")
CYL_KEYS = set("id group pos ori scale mirror gender secs caps grid center slide".split())
INCL_KEYS = set("id pos ori scale ref grid".split())

def need(ok, message):
    if not ok:
        raise ValueError(message)

def numbers(s, n):
    values = tuple(float(x) for x in s.split())
    need(len(values)==n and all(isfinite(x) and abs(x)<=1e6 for x in values), "invalid numbers")
    return values

def parameters(s):
    out = {}
    while s.strip():
        m = PARAM.match(s.lstrip())
        need(m is not None, "malformed parameter")
        key = m[1].lower()
        need(key not in out, "duplicate parameter")
        out[key] = m[2].strip()
        s = s.lstrip()[m.end():]
    return out

def grids(s):
    if not s:
        return [(0,0,0)]
    m = re.fullmatch(r"(C\s+)?([0-9]+)\s+(C\s+)?([0-9]+)\s+(\S+)\s+(\S+)", s, re.I)
    need(m is not None, "invalid grid")
    nx,nz = int(m[2]),int(m[4])
    dx,dz = numbers(m[5]+" "+m[6],2)
    need(0<nx*nz<=4096 and nx>0 and nz>0, "grid budget")
    return [((x-(nx-1)/2 if m[1] else x)*dx,0,
             (z-(nz-1)/2 if m[3] else z)*dz) for x in range(nx) for z in range(nz)]

def poses(p):
    base = Pose(numbers(p.get("pos","0 0 0"),3),
                numbers(p.get("ori"," ".join(map(str,IDENTITY))),9))
    return [base.compose(Pose(x)) for x in grids(p.get("grid",""))]

def cylinder(p, source):
    need(not(set(p)-CYL_KEYS), "unknown cylinder parameter")
    gender=p.get("gender","M").upper()
    caps=p.get("caps","one")
    secs=p.get("secs","").split()
    need(gender in {"M","F"} and caps.lower() in {"one","none","two","a","b"}, "cylinder gender/caps")
    need(secs and len(secs)%3==0, "invalid sections")
    sections=[]
    for i in range(0,len(secs),3):
        shape=secs[i].upper()
        radius,length=numbers(" ".join(secs[i+1:i+3]),2)
        need(shape in {"R","A","S","_L","L_"} and radius>0 and length>0, "unsupported section")
        sections.append([shape,radius,length])
    for name in ("center","slide"):
        need(p.get(name,"false").lower() in {"true","false"}, "invalid boolean")
    need(p.get("scale","none").lower() in {"none","yonly","ronly","yandr"}, "unknown scale")
    need(p.get("mirror","cor").lower() in {"none","cor"}, "unknown mirror")
    return [{"kind":"cylinder","id":p.get("id",""),"group":p.get("group",""),
             "gender":gender,"sections":sections,"caps":caps.lower(),
             "center":p.get("center","false").lower()=="true",
             "slide":p.get("slide","false").lower()=="true",
             "scale":p.get("scale","none"),"mirror":p.get("mirror","cor"),
             "position":list(t.position),"rotation":list(t.rotation),"source":source}
            for t in poses(p)]

def placed(item,t,override=None):
    pose=t.compose(Pose(tuple(item["position"]),tuple(item["rotation"])))
    return {**item,"id":override or item["id"],"position":list(pose.position),"rotation":list(pose.rotation)}

class Reader:
    def __init__(self, shadow, geometry, s, g):
        self.shadow,self.geometry,self.s,self.g=shadow,geometry,s,g
        self.sk,self.gk=set(s),set(g)
        self.cache={}
        self.work=0

    def metas(self,path):
        if path not in self.s:
            return []
        rows=[]
        for i,line in enumerate(self.shadow.read(self.s[path]).decode("utf-8-sig").splitlines(),1):
            m=SNAP.match(line)
            if m:
                rows.append((m[1].upper(),m[2],f"{path}:{i}"))
        return rows

    def local(self,path,inherited,include=False):
        rows=list(inherited)
        issues=set()
        for cmd,args,src in self.metas(path):
            try:
                p=parameters(args)
                if cmd=="SNAP_CYL":
                    new=cylinder(p,src)
                    need(len(rows)+len(new)<=20000,"connector budget")
                    rows.extend(new)
                elif cmd=="SNAP_CLEAR" and not include:
                    need(not(set(p)-{"id"}),"unknown clear parameter")
                    rows=[x for x in rows if p.get("id") and x["id"]!=p["id"]]
                elif cmd=="SNAP_INCL" and not include:
                    need(not(set(p)-INCL_KEYS),"unknown include parameter")
                    dest,error=resolve(p.get("ref",""),path,self.sk)
                    need(dest is not None,f"include {error}")
                    need(numbers(p.get("scale","1 1 1"),3)==(1,1,1),"scaled include")
                    # LDCad includes are nonrecursive; do not silently flatten nested metas.
                    other,problems=self.local(dest,[],include=True)
                    issues.update(problems)
                    ts=poses(p)
                    need(len(rows)+len(other)*len(ts)<=20000,"include expansion budget")
                    rows.extend(placed(x,t,p.get("id")) for t in ts for x in other)
                else:
                    issues.add(f"{src}: unsupported {cmd}")
                need(len(rows)<=20000,"connector budget")
            except ValueError as exc:
                issues.add(f"{src}: {exc}")
        return rows,issues

    def affine_rows(self, child, position, matrix, source):
        """Historical reader remains rigid; offline studies may opt in."""
        raise ValueError("unsupported affine connector inheritance")

    def read(self,path,trail=()):
        need(path not in trail and len(trail)<32,"geometry cycle/depth")
        if path in self.cache:
            return self.cache[path]
        rows,issues=[],set()
        for i,line in enumerate(self.geometry.read(self.g[path]).decode("utf-8-sig",errors="strict").splitlines(),1):
            f=line.strip().split(None,14)
            if not f or f[0]!="1":
                continue
            self.work+=1
            need(self.work<=200000,"geometry reference budget")
            need(len(f)==15,"bad type-1 reference")
            dest,error=resolve(f[14],path,self.gk)
            if dest is None:
                issues.add(f"{path}:{i}: geometry {error}")
                continue
            child,problems=self.read(dest,(*trail,path))
            issues.update(problems)
            if not child:
                continue
            try:
                t=Pose(numbers(" ".join(f[2:5]),3),numbers(" ".join(f[5:14]),9))
            except ValueError:
                try:
                    transformed=self.affine_rows(child,numbers(" ".join(f[2:5]),3),numbers(" ".join(f[5:14]),9),f"{path}:{i}")
                except ValueError:
                    issues.add(f"{path}:{i}: scaled/mirrored inherited connector omitted")
                    continue
                need(len(rows)+len(transformed)<=20000,"connector expansion budget")
                rows.extend(transformed)
                continue
            need(len(rows)+len(child)<=20000,"connector expansion budget")
            rows.extend(placed(x,t) for x in child)
        rows,local_issues=self.local(path,rows)
        issues.update(local_issues)
        # Exact record deduplication (never merge unlike connector semantics).
        rows=list({json.dumps(x,sort_keys=True):x for x in rows}.values())
        self.cache[path]=(rows,issues)
        return rows,issues

def compile_candidates(shadow,geometry,ids=PILOT):
    with zipfile.ZipFile(shadow) as sz,zipfile.ZipFile(geometry) as gz:
        s=members(sz,"shadow/",32*1024*1024)
        g=members(gz,"ldraw/",2*1024*1024*1024)
        reader=Reader(sz,gz,s,g)
        parts={}
        for ident in ids:
            path=f"parts/{ident}.dat"
            try:
                need(path in g,"missing geometry")
                rows,issues=reader.read(path)
                parts[ident+".dat"]={"connectors":rows,"issues":sorted(issues),
                                     "status":"partial" if issues else "candidate" if rows else "no_data"}
            except (ValueError,UnicodeError) as exc:
                parts[ident+".dat"]={"connectors":[],"issues":[str(exc)],"status":"partial"}
        return {"format":1,"scope":"experimental cylinder candidates only; not verified buildability",
                "shadow_archive_sha256":sha(shadow),
                "ldraw_archive_sha256":sha(geometry),"license":"CC-BY-SA-4.0","parts":parts}

def standard_points(part,gender):
    return {tuple(c["position"]) for c in part["connectors"]
            if c["gender"]==gender and len(c["sections"])==1
            and c["sections"][0][0:2]==["R",6] and c["caps"]=="one"
            and not c["center"] and not c["slide"] and not c["group"]
            and tuple(c["rotation"][i] for i in (1,4,7))==(0,1,0)}

def official_oracle(result):
    # Independent existing 3-profile standard seat dimensions (not inferred from output).
    for ident,nx,nz,h in [("3001.dat",4,2,24),("3003.dat",2,2,24),("3020.dat",4,2,8)]:
        part=result["parts"][ident]
        for gender,y in [("M",0),("F",h)]:
            expected={((x-(nx-1)/2)*20,y,(z-(nz-1)/2)*20) for x in range(nx) for z in range(nz)}
            actual=standard_points(part,gender)
            need(actual==expected,f"{ident} {gender}: {sorted(actual)} != {sorted(expected)}")
    return "three_profile_centres_pass"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("shadow","geometry","catalog","output","summary"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    catalog=json.loads(a.catalog.read_text())
    need(catalog["source"]["kind"]=="official_release" and catalog["source"]["fingerprint"]==CATALOG_PIN,
         "Use reviewed official catalog snapshot")
    need(all(i+".dat" in catalog["parts"] for i in PILOT),"Pilot IDs absent from catalogue")
    result=compile_candidates(a.shadow,a.geometry)
    oracle=official_oracle(result)
    # The study workflow verifies the Git tree before creating this archive.
    with zipfile.ZipFile(a.shadow) as source:
        need(source.comment.decode("ascii")==PIN,"Use the pinned Git archive")
    result.update(shadow_commit=PIN,catalog_fingerprint=CATALOG_PIN)
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    summary={"scope":"candidate data, never physical validation","oracle":oracle,
             "candidate_json_sha256":sha(a.output),"shadow_commit":PIN,
             "catalog_fingerprint":CATALOG_PIN,"parts":{
                 ident:{"status":part["status"],"cylinder_candidates":len(part["connectors"]),
                        "standard_male_centres":len(standard_points(part,"M")),
                        "standard_female_centres":len(standard_points(part,"F")),
                        "issues":len(part["issues"])}
                 for ident,part in result["parts"].items()},
             "status_counts":dict(Counter(p["status"] for p in result["parts"].values())),
             "production_profiles":3}
    a.summary.write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":
    main()
