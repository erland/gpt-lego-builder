#!/usr/bin/env python3
"""Verify one fixed wheel-pin combination from actual official geometry + Shadow."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from math import hypot
from audit_shadow_sources import members, resolve, sha, PIN, CATALOG_PIN, SNAP
from read_shadow_connectors import parameters, cylinder
from connection_profiles import WHEEL_KIT as K, Pose, IDENTITY, transform, multiply, place, HOLDER, WHEEL

def verify(shadow,geometry,catalog):
    assert json.loads(catalog.read_text())["source"]["fingerprint"]==CATALOG_PIN
    assert sha(geometry)=="5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241"
    assert K["holder"]=="4600.dat" and K["wheel"]=="4624c01.dat"
    assert K["rim"]=="4624.dat" and K["tyre"]=="3641.dat"
    assert K["holder_body_half_x_z_height"]==[20,20,8]
    hashes={}; shadow_hashes={}
    with ZipFile(shadow) as sz, ZipFile(geometry) as gz:
        assert sz.comment.decode("ascii")==PIN
        s=members(sz,"shadow/",32*1024*1024); g=members(gz,"ldraw/",2*1024*1024*1024)
        def meta(path):
            raw=sz.read(s[path]); shadow_hashes[path]=sha256(raw).hexdigest()
            return [(m[1],parameters(m[2])) for line in raw.decode("utf-8-sig").splitlines()
                    if (m:=SNAP.match(line))]
        def one(path,cmd):
            rows=[p for k,p in meta(path) if k==cmd]
            assert len(rows)==1,(path,cmd,rows)
            return rows[0]
        pin=one("p/wpin.dat","SNAP_CYL")
        assert pin["gender"]=="M" and pin["caps"]=="one" and pin["secs"].split()==["R","4","11","_L","4.25","1"]
        assert K["pin_length"]==12
        assert one("p/wpin2.dat","SNAP_INCL")=={"ref":"wpin.dat"}
        hole=one("parts/4624.dat","SNAP_CYL")
        assert hole["gender"]=="F" and hole["caps"]=="one" and hole["secs"].split()==["R","4","10","R","5","2"]
        assert list(map(float,hole["pos"].split()))==K["wheel_opening"]
        assert list(map(int,hole["ori"].split()))==[1,0,0,0,0,-1,0,1,0]
        rim=one("parts/4624.dat","SNAP_GEN"); tyre=one("parts/3641.dat","SNAP_GEN")
        assert rim["group"]==tyre["group"]=="rim8_6" and (rim["gender"],tyre["gender"])==("M","F")
        assert rim["ori"]==tyre["ori"] and rim["bounding"]=="cyl 10 3.5" and tyre["bounding"]=="cyl 8 3"
        seats=cylinder(one("parts/4600.dat","SNAP_CYL"),"holder")
        assert {tuple(c["position"]) for c in seats}=={(x,8,z) for x in (-10,10) for z in (-10,10)}
        assert all(c["gender"]=="F" and c["sections"]==[["R",6,4]] for c in seats)
        def lines(path):
            raw=gz.read(g[path]); hashes[path]=sha256(raw).hexdigest()
            return [l.split(None,14) for l in raw.decode("utf-8-sig").splitlines() if l.strip()]
        def refs(path):
            return [(tuple(map(float,f[2:5])),tuple(map(float,f[5:14])),f[14].replace("\\","/").lower(),int(f[1]))
                    for f in lines(path) if f[0]=="1"]
        # The official wheel shortcut is exactly two real components with
        # coincident origins; there is no invented tyre/axle geometry.
        assert sorted(refs("parts/4624c01.dat"),key=lambda x:x[2])==[
            ((0,0,0),IDENTITY,"3641.dat",256),((0,0,0),IDENTITY,"4624.dat",16)]
        holders=refs("parts/4600.dat")
        pins=[(p,r) for p,r,ref,c in holders if ref=="wpin2.dat"]
        assert sorted(p for p,r in pins)==sorted(map(tuple,K["pin_anchors"]))
        for p,r in pins:
            sign=1 if p[0]>0 else -1
            assert multiply(r,IDENTITY)==r and (r[1],r[4],r[7])==(-sign,0,0)
        # Shadow includes wpin semantics; official geometry may implement the
        # same pin with different internal primitives. Verify its actual surfaces.
        print("Official wpin2 direct references:",refs("p/wpin2.dat"),flush=True)
        known=set(g)
        calls=0; studs=[]; body=[]; pin_points=[]; wheel=[]; rim_points=[]; rim_faces=[]
        def walk(path,pos,mat,trail,points,holder=False):
            nonlocal calls
            calls+=1
            assert calls<=30000 and len(trail)<32 and path not in trail,(path,"geometry budget")
            raw=gz.read(g[path]); hashes[path]=sha256(raw).hexdigest()
            for line in raw.decode("utf-8-sig").splitlines():
                f=line.split()
                if not f: continue
                if f[0]=="1":
                    p=tuple(map(float,f[2:5])); r=tuple(map(float,f[5:14])); name=" ".join(f[14:])
                    dest,err=resolve(name,path,known)
                    assert dest is not None,(path,name,err)
                    wp=transform(pos,mat,p); wr=multiply(mat,r)
                    target=points
                    if holder and dest=="p/stud.dat":
                        assert Pose(wp,wr).yaw() is not None
                        studs.append(wp)
                    if holder and dest=="p/wpin2.dat":
                        target=pin_points
                    walk(dest,wp,wr,(*trail,path),target,holder and target is body)
                elif f[0] in ("3","4"):
                    face=[transform(pos,mat,tuple(map(float,f[i:i+3]))) for i in range(2,len(f),3)]
                    points.extend(face)
                    if points is rim_points:
                        rim_faces.append(face[:3])
                        if len(face)==4:
                            rim_faces.append([face[0],face[2],face[3]])
        walk("parts/4600.dat",(0,0,0),IDENTITY,(),body,True)
        walk("parts/4624c01.dat",(0,0,0),IDENTITY,(),wheel)
        walk("parts/4624.dat",(0,0,0),IDENTITY,(),rim_points)
        def bounds(points):
            assert points
            return [[round(min(p[i] for p in points),6) for i in range(3)],
                    [round(max(p[i] for p in points),6) for i in range(3)]]
        print("Actual holder, pin, wheel, rim bounds:",bounds(body),bounds(pin_points),bounds(wheel),bounds(rim_points),flush=True)
        assert sorted(studs)==sorted((x,0,z) for x in (-10,10) for z in (-10,10))
        assert bounds(body)==[[-20,-4,-20],[20,8,20]],bounds(body)
        for x,y,z in [(x,8,z) for x in (-20,-16,16,20) for z in (-20,-16,16,20) if abs(x)==abs(z)]:
            assert any(all(abs(a-b)<1e-6 for a,b in zip(p,(x,y,z))) for p in body),(x,y,z)
        holder=place(HOLDER,Pose())
        def encloses(lo,hi,pt): return all(a-1e-5<=v<=b+1e-5 for a,b,v in zip(lo,hi,pt))
        assert all(any(encloses(p.low,p.high,pt) for p in holder.pins) for pt in pin_points),bounds(pin_points)
        # Shadow's _L is a nominal retaining lip, not the shaft radius.
        # At x=33 both the shaft end and the wider retaining lip may occur.
        pin_sections={}
        for sign in (-1,1):
            shaft=[hypot(p[1]-5,p[2]) for p in pin_points
                   if abs(p[0]-sign*33)<1e-5]
            tip=[hypot(p[1]-5,p[2]) for p in pin_points
                 if abs(p[0]-sign*34)<1e-5]
            print("Actual pin shaft/lip radii",sign,sorted(set(round(r,5) for r in shaft)),sorted(set(round(r,5) for r in tip)),flush=True)
            assert shaft and tip and any(abs(r-4)<0.15 for r in shaft),(sign,shaft)
            assert 4<max(shaft)<5 and 4<max(tip)<5,(sign,max(shaft),max(tip))
            assert abs(max(shaft)-4.25)<0.15 and abs(max(tip)-4.25)<0.15
            pin_sections[str(sign)]={"shaft_end_max_radius":round(max(shaft),6),"tip_max_radius":round(max(tip),6)}
        assert all(encloses(K["wheel_min"],K["wheel_max"],pt) for pt in wheel),bounds(wheel)
        # Actual circular rim bore sections at source vertices, independent of Shadow.
        bore={}
        for p in rim_points:
            radius=hypot(p[0],p[1])
            if 3.5<=radius<=6.5:
                bore.setdefault(round(p[2],5),set()).add(round(radius,4))
        bore={str(z):sorted(v) for z,v in sorted(bore.items())}
        print("Actual rim bore radial vertices by axial plane:",bore,flush=True)
        for z,radius in ((8,4),(-2,4)):
            assert any(abs(p[2]-z)<1e-5 and abs(hypot(p[0],p[1])-radius)<1e-4 for p in rim_points),(z,radius)
        # Actual mesh has a wider retaining cavity than Shadow's nominal R5.
        # Intersect triangles with axial planes, then measure the nearest
        # surface segment to the axis, rather than relying on vertex radii.
        def radial_clearance(z):
            nearest=[]
            for face in rim_faces:
                hits=[]
                for a,b in zip(face,face[1:]+face[:1]):
                    if (a[2]<z<b[2]) or (b[2]<z<a[2]):
                        t=(z-a[2])/(b[2]-a[2])
                        hits.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
                if len(hits)==2:
                    a,b=hits
                    dx,dy=b[0]-a[0],b[1]-a[1]
                    d=dx*dx+dy*dy
                    t=max(0,min(1,-(a[0]*dx+a[1]*dy)/d)) if d else 0
                    nearest.append(hypot(a[0]+t*dx,a[1]+t*dy))
            assert nearest,("empty bore slice",z)
            return min(nearest)
        slices={str(z):round(radial_clearance(z),6)
                for z in (7.5,0.5,-1.5,-2.5,-3.25,-3.75,-4.5,-6.5)}
        print("Actual rim minimum radial clearances:",slices,flush=True)
        for z in (7.5,0.5,-1.5,-6.5):
            assert 3.8<slices[str(z)]<4.2,(z,slices)
        lip=max(p["tip_max_radius"] for p in pin_sections.values())
        for z in (-2.5,-3.25,-3.75,-4.5):
            assert slices[str(z)]>lip+0.1,(z,slices,lip)
        return {"result":"pass","scope":"single fixed nominal wheel-pin assembly; not physical roll/clutch proof",
                "shadow_commit":PIN,"catalog_fingerprint":CATALOG_PIN,"geometry_sha256":sha(geometry),
                "holder_body_with_studs_bounds":bounds(body),"pin_bounds":bounds(pin_points),
                "wheel_bounds":bounds(wheel),"rim_bounds":bounds(rim_points),"stud_centres":sorted(studs),
                "pin_anchors":sorted(p for p,r in pins),"pin_sections":pin_sections,"rim_bore_radial_vertices":bore,"rim_radial_clearances":slices,"geometry_hashes":hashes,"shadow_hashes":shadow_hashes,
                "wheel_components":[K["rim"],K["tyre"]],"geometry_walk_calls":calls}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("shadow","geometry","catalog","output"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args(); r=verify(a.shadow,a.geometry,a.catalog)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print("DEV-014F4 wheel kit source evidence PASS:",json.dumps({k:v for k,v in r.items() if not k.endswith("hashes")},sort_keys=True))
if __name__=="__main__": main()
