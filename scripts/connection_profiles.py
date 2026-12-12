"""DEV-014A: conservative nominal standard-stud seating, not a physics engine.

Independent of the model schema, catalogue descriptions, renderer and runtime.
Only explicit, reviewed unpatterned part IDs and studs-up orthogonal yaw.
No claim of a physical impossibility when a standard match is absent.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from runtime_paths import resource_path
from math import isfinite
from types import MappingProxyType

BASE_PROFILE_VERSION = "basic-stud-seating-v1"
PROFILE_VERSION = "standard-stud-wheel-receiver-v5"
BOTTOM_RECEIVER_SHA256 = "46ae896fda77fbbbce49b871260d1c7bc12c553496687a36e561cfd22afef801"
B2A_RECORD_SHA256 = "7dc89896760c6a518a33c1c9897ec1a88314112f950ec0251fd8d91641125e4d"
B1_INDEX_SHA256 = "f1d34f08280203956b3369f1f42382b0336011ed663d6f41feec0cf764a5bb63"
TOL = 1e-6  # LDU for coordinates, absolute component tolerance for rotation.
PITCH = 20
IDENTITY = (1,0,0,0,1,0,0,0,1)
YAWS = (
    IDENTITY,
    (0,0,1,0,1,0,-1,0,0),
    (-1,0,0,0,1,0,0,0,-1),
    (0,0,-1,0,1,0,1,0,0),
)
Vec = tuple[float,float,float]
Mat = tuple[float,...]

def finite_tuple(values, length):
    result = tuple(values)
    if len(result) != length or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(v) for v in result):
        raise ValueError("Non-finite or invalid transform component")
    return result

def near(a,b):
    return abs(a-b) <= TOL

def apply(matrix, point):
    return tuple(sum(matrix[i*3+j]*point[j] for j in range(3)) for i in range(3))

def multiply(a,b):
    return tuple(sum(a[i*3+k]*b[k*3+j] for k in range(3)) for i in range(3) for j in range(3))

def transform(position, rotation, point):
    return tuple(a+b for a,b in zip(position,apply(rotation,point)))

def determinant(m):
    a,b,c,d,e,f,g,h,i=m
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)

@dataclass(frozen=True)
class Pose:
    position: Vec=(0,0,0)
    rotation: Mat=IDENTITY

    def __post_init__(self):
        p=finite_tuple(self.position,3)
        r=finite_tuple(self.rotation,9)
        if not near(determinant(r),1) or any(
            not near(sum(r[i*3+k]*r[j*3+k] for k in range(3)),int(i==j))
            for i in range(3) for j in range(3)
        ):
            raise ValueError("Rotation must be proper and orthonormal")
        object.__setattr__(self,"position",p)
        object.__setattr__(self,"rotation",r)

    def point(self,local):
        return transform(self.position,self.rotation,local)

    def compose(self,child):
        return Pose(self.point(child.position),multiply(self.rotation,child.rotation))

    def yaw(self):
        # Snap only when every matrix component lies within the stated tolerance.
        return next((r for r in YAWS if all(near(a,b) for a,b in zip(r,self.rotation))),None)

@dataclass(frozen=True)
class Profile:
    part_id: str
    x_half: int
    z_half: int
    height: int
    source_update: str
    source_url: str

    @property
    def top_centres(self):
        return tuple((x,0,z) for x in range(-self.x_half+10,self.x_half,20)
                     for z in range(-self.z_half+10,self.z_half,20))

    @property
    def seating_centres(self):
        # Nominal compatible standard-stud centres at the underside rim plane.
        # Not claims of individual circular sockets or actual clutch forces.
        return tuple((x,self.height,z) for x,_,z in self.top_centres)

BASE_PROFILES = MappingProxyType({
    p.part_id:p for p in (
        Profile("3001.dat",40,20,24,"2004-03","https://library.ldraw.org/parts/3436"),
        Profile("3003.dat",20,20,24,"2022-05","https://library.ldraw.org/parts/3486"),
        Profile("3020.dat",40,20,8,"2002-03","https://library.ldraw.org/parts/4161"),
    )
})

def load_pilot_profiles(root=Path(__file__).resolve().parents[1]):
    data=json.loads(resource_path(root,"catalog/verified-stud-profiles.json").read_text(encoding="utf-8"))
    if (data["format"]!=1 or data["profile_version"]!=PROFILE_VERSION or
            data["license"]!="CC-BY-SA-4.0" or not data["parts"] or
            set(data["parts"]) & set(BASE_PROFILES)):
        raise ValueError("Invalid verified stud profile data")
    result={}
    for ident,dimensions in data["parts"].items():
        if (len(dimensions)!=3 or any(type(v) is not int or v<=0 or v>160 for v in dimensions)
                or dimensions[0]%10 or dimensions[1]%10 or dimensions[2]!=8):
            raise ValueError("Invalid verified plate dimensions: "+ident)
        result[ident]=Profile(ident,*dimensions,"F2 verified official LDraw snapshot",data["shadow_source"])
    return MappingProxyType(result),data["catalog_fingerprint"],data["wheel_kit"]

PILOT_PROFILES, SHADOW_CATALOG_FINGERPRINT, WHEEL_KIT = load_pilot_profiles()
LEGACY_PROFILES = MappingProxyType({**BASE_PROFILES,**PILOT_PROFILES})

def load_rectangular_extension(root=Path(__file__).resolve().parents[1]):
    """Activate only the digest-bound B1 rectangle index that passed the
    independent source and graph checks. No generic candidate promotion.
    """
    data=json.loads(resource_path(root,"catalog/verified-stud-profiles.json").read_text(encoding="utf-8"))
    index=data["b1_index"]
    actual=sha256(json.dumps(index,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if (actual!=B1_INDEX_SHA256 or data["b1_index_sha256"]!=B1_INDEX_SHA256 or
            index["format"]!=1 or index["scope"]!="experimental only" or
            index["family"]!="nominal-rectangular-standard-stud-v1" or
            index["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT or index["shadow_commit"]!=data["shadow_commit"]):
        raise ValueError("DEV-016D1A rectangular profile evidence digest/source mismatch")
    profiles=index["profiles"]
    if len(profiles)!=20 or set(profiles)&set(LEGACY_PROFILES)!=set(PILOT_PROFILES)|{"3020.dat"}:
        raise ValueError("Unexpected B1 profile partition")
    result={}
    for ident,dimensions in profiles.items():
        if (not ident.endswith(".dat") or not ident[:-4].isdigit() or len(dimensions)!=3 or
            any(type(v) is not int or v<=0 or v>160 for v in dimensions) or
            dimensions[0]%10 or dimensions[1]%10 or dimensions[2]!=8):
            raise ValueError("Invalid B1 rectangular dimensions: "+ident)
        if ident in LEGACY_PROFILES:
            p=LEGACY_PROFILES[ident]
            if tuple(dimensions)!=(p.x_half,p.z_half,p.height):
                raise ValueError("B1 overlaps legacy profile with different dimensions: "+ident)
            continue
        result[ident]=Profile(ident,*dimensions,"DEV-016B1 digest-bound official LDraw snapshot",data["shadow_source"])
    if len(result)!=12: raise ValueError("Unexpected B1 extension count")
    return MappingProxyType(result)

RECTANGULAR_EXTENSION = load_rectangular_extension()
PROFILES = MappingProxyType({**LEGACY_PROFILES,**RECTANGULAR_EXTENSION})
@dataclass(frozen=True)
class ReceiverProfile:
    part_id: str
    bounds: tuple[Vec,Vec]
    seats: tuple[Vec,...]

def load_bottom_receivers(root=Path(__file__).resolve().parents[1]):
    """Full body AABB; only independently corroborated bottom seats.
    All other protrusions stay inside the conservative body envelope.
    """
    data=json.loads(resource_path(root,"catalog/verified-stud-profiles.json").read_text(encoding="utf-8"))
    rows=data["bottom_receiver_profiles"]
    actual=sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if (actual!=BOTTOM_RECEIVER_SHA256 or data["bottom_receiver_sha256"]!=BOTTOM_RECEIVER_SHA256
            or data["bottom_receiver_b2a_record_sha256"]!=B2A_RECORD_SHA256
            or data["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT):
        raise ValueError("Bottom receiver evidence digest/source mismatch")
    result={}
    for ident,row in sorted(rows.items()):
        if ident in PROFILES or not ident.endswith(".dat") or set(row)!={"bounds","seats"}:
            raise ValueError("Invalid bottom receiver ID")
        lo,hi=(finite_tuple(v,3) for v in row["bounds"])
        seats=tuple(finite_tuple(p,3) for p in row["seats"])
        if (any(not -320<=lo[i]<hi[i]<=320 for i in range(3)) or not seats or len(seats)>256
                or len(set(seats))!=len(seats) or any(not near(p[1],hi[1]) or
                    any(p[i]-6<lo[i]-TOL or p[i]+6>hi[i]+TOL for i in (0,2)) for p in seats)):
            raise ValueError("Invalid bottom receiver bounds/seats: "+ident)
        result[ident]=ReceiverProfile(ident,(lo,hi),tuple(sorted(seats)))
    return MappingProxyType(result)

RECEIVER_PROFILES=load_bottom_receivers()
SOURCE_BOUND_PARTS = frozenset(PILOT_PROFILES)|frozenset(RECTANGULAR_EXTENSION)|frozenset(RECEIVER_PROFILES)
HOLDER = WHEEL_KIT["holder"]
WHEEL = WHEEL_KIT["wheel"]
HOLDER_PROFILE = Profile(HOLDER,*WHEEL_KIT["holder_body_half_x_z_height"],
                         "F4 official LDraw snapshot","https://library.ldraw.org/parts/9108")
WHEEL_PARTS = frozenset((HOLDER,WHEEL))

def box_at(pose,low,high):
    corners=[pose.point((x,y,z)) for x in (low[0],high[0])
             for y in (low[1],high[1]) for z in (low[2],high[2])]
    return (tuple(min(p[i] for p in corners) for i in range(3)),
            tuple(max(p[i] for p in corners) for i in range(3)))

@dataclass(frozen=True)
class Pin:
    anchor: Vec
    outward: Vec
    low: Vec
    high: Vec

@dataclass(frozen=True)
class PlacedProfile:
    profile: Profile|None
    top: tuple[Vec,...]
    underside: tuple[Vec,...]
    # Nominal exterior BODY envelope; studs excluded. No mesh collision claim.
    body_min: Vec
    body_max: Vec
    pins: tuple[Pin,...]=()
    wheel_pose: Pose|None=None
    receiver_only: bool=False

def place(part_id,pose,*,profiles=PROFILES):
    ident=part_id.lower()
    yaw=pose.yaw()
    if yaw is None:
        return None
    actual=Pose(pose.position,yaw)
    if profiles is PROFILES and ident in RECEIVER_PROFILES:
        p=RECEIVER_PROFILES[ident]
        lo,hi=box_at(actual,*p.bounds)
        return PlacedProfile(None,(),tuple(sorted(map(actual.point,p.seats))),lo,hi,receiver_only=True)
    # Wheel support exists only in the default, evidence-bound profile set.
    if profiles is PROFILES and ident==WHEEL:
        lo,hi=box_at(actual,WHEEL_KIT["wheel_min"],WHEEL_KIT["wheel_max"])
        return PlacedProfile(None,(),(),lo,hi,wheel_pose=actual)
    holder=profiles is PROFILES and ident==HOLDER
    profile=HOLDER_PROFILE if holder else profiles.get(ident)
    if profile is None:
        return None
    def point(p):
        return transform(pose.position,yaw,p)
    corners=[point((x,y,z)) for x in (-profile.x_half,profile.x_half)
             for y in (0,profile.height) for z in (-profile.z_half,profile.z_half)]
    pins=[]
    if holder:
        for anchor in WHEEL_KIT['pin_anchors']:
            sign=1 if anchor[0]>0 else -1
            inner=sign*WHEEL_KIT['pin_inner_x']
            end=anchor[0]+sign*WHEEL_KIT['pin_length']
            radius=WHEEL_KIT['pin_radial_envelope']
            lo,hi=box_at(actual,(min(inner,end),anchor[1]-radius,-radius),
                         (max(inner,end),anchor[1]+radius,radius))
            pins.append(Pin(actual.point(anchor),apply(yaw,(sign,0,0)),lo,hi))
    return PlacedProfile(profile,tuple(sorted(map(point,profile.top_centres))),
                         tuple(sorted(map(point,profile.seating_centres))),
                         tuple(min(p[i] for p in corners) for i in range(3)),
                         tuple(max(p[i] for p in corners) for i in range(3)),tuple(pins))

@dataclass(frozen=True)
class Match:
    status: str
    # Matched world centres, on the stud seating plane.
    centres: tuple[Vec,...]=()
    # Which argument supplies the upper-facing studs.
    stud_owner: int|None=None
    kind: str="standard_stud_seating"

def match_pair(a,b):
    """Match only conventional parallel studs-up seating.

    'no_standard_match' is NOT a general physical failure: alternative
    half-stud/tube/sideways connections and access remain unverified.
    An unsupported orientation/part or ambiguous partial lattice alignment
    returns 'unsupported', never a positive edge.
    """
    if a is None or b is None:
        return Match("unsupported")
    if a.receiver_only or b.receiver_only:
        for owner,lower,upper in ((0,a,b),(1,b,a)):
            if not upper.receiver_only or lower.profile is None or lower.pins or not lower.top:
                continue
            if not near(lower.body_min[1],upper.body_max[1]):
                continue
            # Every potentially overlapping stud must have an exact proven
            # seat. Conservative square footprint: no unverified protrusion
            # may enter the receiver's full envelope.
            overlapping=[p for p in lower.top if all(p[i]+6>upper.body_min[i]+TOL and
                          p[i]-6<upper.body_max[i]-TOL for i in (0,2))]
            if not overlapping: continue
            if any(not any(all(near(x,y) for x,y in zip(p,q)) for q in upper.underside)
                   for p in overlapping):
                return Match("unsupported")
            return Match("matched",tuple(overlapping),owner)
        return Match("no_standard_match")
    if a.wheel_pose is not None or b.wheel_pose is not None:
        for owner,holder,wheel in ((0,a,b),(1,b,a)):
            if wheel.wheel_pose is None or not holder.pins:
                continue
            opening=wheel.wheel_pose.point(WHEEL_KIT["wheel_opening"])
            inward=apply(wheel.wheel_pose.rotation,(0,0,1))
            for pin in holder.pins:
                if all(near(x,y) for x,y in zip(opening,pin.anchor)) and all(
                        near(x,-y) for x,y in zip(inward,pin.outward)):
                    return Match("matched",(pin.anchor,),owner,"wheel_pin_seating")
        return Match("no_standard_match")
    for owner,lower,upper in ((0,a,b),(1,b,a)):
        if not near(lower.body_min[1],upper.body_max[1]):
            continue
        overlap=all(min(lower.body_max[i],upper.body_max[i])-
                    max(lower.body_min[i],upper.body_min[i])>TOL for i in (0,2))
        if not overlap:
            continue
        # Require a common standard lattice in both axes; a half-stud
        # offset (possibly legal by another technique) is not inferred.
        if any(not near((lower.top[0][i]-upper.underside[0][i])/PITCH,
                        round((lower.top[0][i]-upper.underside[0][i])/PITCH))
               for i in (0,2)):
            return Match("unsupported")
        centres=tuple(p for p in lower.top if any(
            all(near(x,y) for x,y in zip(p,q)) for q in upper.underside))
        if centres:
            return Match("matched",centres,owner)
    return Match("no_standard_match")

def smoke_check():
    a=place("3001.dat",Pose())
    b=place("3003.dat",Pose((20,-24,0)))
    assert match_pair(a,b).status=="matched" and len(match_pair(a,b).centres)==4
    assert match_pair(a,place("3003.dat",Pose((20,-32,0)))).status=="no_standard_match"
    assert match_pair(a,place("3003.dat",Pose((10,-24,0)))).status=="unsupported"
    assert match_pair(a,place("unknown.dat",Pose())).status=="unsupported"

def part_support(ident):
    """Deterministic construction aid, not model approval."""
    ident=ident.lower()
    p=PROFILES.get(ident)
    if p is not None:
        return {"part_id":ident,"status":"supported_in_scope","kind":"standard_stud_seating",
                "body_half_x_z_height_ldu":[p.x_half,p.z_half,p.height],
                "orientations":"upright cardinal yaw only","catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT if ident in SOURCE_BOUND_PARTS else None,
                "evidence":"B1 digest-bound rectangle" if ident in RECTANGULAR_EXTENSION else "legacy reviewed rectangle"}
    if ident in RECEIVER_PROFILES:
        p=RECEIVER_PROFILES[ident]
        return {"part_id":ident,"status":"supported_in_scope","kind":"standard_stud_bottom_receiver_only",
                "body_bounds_ldu":p.bounds,"bottom_seats_ldu":p.seats,"orientations":"upright cardinal yaw only",
                "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,"limitations":"no top/side attachment; full body envelope"}
    if ident in WHEEL_PARTS:
        return {"part_id":ident,"status":"supported_in_scope","kind":"fixed_wheel_kit",
                "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,"orientations":"fixed reviewed poses only"}
    return {"part_id":ident,"status":"unsupported","reason":"No active exact-ID connection/body profile; experimental evidence is not runtime support"}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Inspect active scoped connection profiles; no construction or delivery approval.")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--part",nargs="+",help="Exact LDraw part IDs, including .dat")
    group.add_argument("--list",action="store_true",help="List all active exact-ID profiles")
    args=parser.parse_args()
    if args.part or args.list:
        ids=sorted(set(PROFILES)|WHEEL_PARTS|set(RECEIVER_PROFILES)) if args.list else args.part
        print(json.dumps({"profile_version":PROFILE_VERSION,"parts":[part_support(k) for k in ids]},sort_keys=True))
    else:
        smoke_check()
        assert len(RECTANGULAR_EXTENSION)==12 and len(PROFILES)==22
        print("Connection profile primitive smoke: PASS (scope-limited standard seating)")
