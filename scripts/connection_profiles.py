"""DEV-014A: conservative nominal standard-stud seating, not a physics engine.

Independent of the model schema, catalogue descriptions, renderer and runtime.
Only explicit, reviewed unpatterned part IDs and studs-up orthogonal yaw.
No claim of a physical impossibility when a standard match is absent.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from runtime_paths import resource_path
from math import isfinite
from types import MappingProxyType

BASE_PROFILE_VERSION = "basic-stud-seating-v1"
PROFILE_VERSION = "basic-stud-seating-v2"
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
    return MappingProxyType(result),data["catalog_fingerprint"]

PILOT_PROFILES, SHADOW_CATALOG_FINGERPRINT = load_pilot_profiles()
PROFILES = MappingProxyType({**BASE_PROFILES,**PILOT_PROFILES})

@dataclass(frozen=True)
class PlacedProfile:
    profile: Profile
    top: tuple[Vec,...]
    underside: tuple[Vec,...]
    # Nominal exterior BODY envelope; studs excluded. No mesh collision claim.
    body_min: Vec
    body_max: Vec

def place(part_id,pose,*,profiles=PROFILES):
    profile=profiles.get(part_id.lower())
    yaw=pose.yaw()
    if profile is None or yaw is None:
        return None
    def point(p):
        return transform(pose.position,yaw,p)
    corners=[point((x,y,z)) for x in (-profile.x_half,profile.x_half)
             for y in (0,profile.height) for z in (-profile.z_half,profile.z_half)]
    return PlacedProfile(profile,tuple(sorted(map(point,profile.top_centres))),
                         tuple(sorted(map(point,profile.seating_centres))),
                         tuple(min(p[i] for p in corners) for i in range(3)),
                         tuple(max(p[i] for p in corners) for i in range(3)))

@dataclass(frozen=True)
class Match:
    status: str
    # Matched world centres, on the stud seating plane.
    centres: tuple[Vec,...]=()
    # Which argument supplies the upper-facing studs.
    stud_owner: int|None=None

def match_pair(a,b):
    """Match only conventional parallel studs-up seating.

    'no_standard_match' is NOT a general physical failure: alternative
    half-stud/tube/sideways connections and access remain unverified.
    An unsupported orientation/part or ambiguous partial lattice alignment
    returns 'unsupported', never a positive edge.
    """
    if a is None or b is None:
        return Match("unsupported")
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

if __name__=="__main__":
    smoke_check()
    print("Connection profile primitive smoke: PASS (scope-limited standard seating)")
