"""DEV-014A: conservative nominal standard-stud seating, not a physics engine.

Independent of the model schema, catalogue descriptions, renderer and runtime.
Exact evidence-bound part IDs, including generated scoped receivers, and studs-up orthogonal yaw.
No claim of a physical impossibility when a standard match is absent.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from functools import lru_cache
import json
from pathlib import Path
from runtime_paths import resource_path
from math import isfinite
from types import MappingProxyType

BASE_PROFILE_VERSION = "basic-stud-seating-v1"
LEGACY_PROFILE_VERSION = "standard-stud-wheel-generated-receivers-v7"
PROFILE_VERSION = "standard-stud-wheel-identity-aliases-v14"
GEOMETRIC_RECEIVER_SHA256 = "4e0a3446d1d2b9b9f8a9968fb5d7873e56c1f0d18be6f594e37be86177e8fd79"
COMPLEX_RECEIVER_SHA256 = "ca1edb8788ea744a55e35615d2b336c0bf3f657f6e35a90d0f6a76a6f5b86ee8"
SUPPLIER_INDEX_SHA256 = "c6ba73050c8304c8bb5e16f6d591f1cedb1e2573e8b9cd3e882da4863d28f557"
GENERATED_RECEIVER_SHA256 = "378215525943b21ff8986e8d5251f9ed483c9a1ac2e0361d52ec10a299d37bb4"
MULTILEVEL_PROFILE_SHA256 = "b2e318e6e83a0bf39851fa67ecdabbe6008d84b6761437fb97897c18e7c137e9"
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
    if (data["format"]!=1 or data["profile_version"]!=LEGACY_PROFILE_VERSION or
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
@dataclass(frozen=True)
class LevelReceiver:
    seats: tuple[Vec,...]
    boxes: tuple[tuple[Vec,Vec],...]

def load_level_profiles(root=Path(__file__).resolve().parents[1]):
    """Reviewed compact source projection. No generic alias inheritance,
    arbitrary clearance claim, or activation of candidate-only records.
    """
    data=json.loads(resource_path(root,"catalog/verified-stud-profiles.json").read_text(encoding="utf-8"))
    index=data["multilevel_profiles"]
    actual=sha256(json.dumps(index,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if (actual!=MULTILEVEL_PROFILE_SHA256 or data["multilevel_profile_sha256"]!=actual
            or data["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT):
        raise ValueError("Multilevel receiver/profile source digest mismatch")
    plates={}
    for ident,dims in index["plate_profiles"].items():
        if (ident in LEGACY_PROFILES or ident in RECTANGULAR_EXTENSION or ident in RECEIVER_PROFILES
                or len(dims)!=3 or any(type(v) is not int or v<=0 or v>160 for v in dims)
                or dims[0]%10 or dims[1]%10 or dims[2]!=8):
            raise ValueError("Invalid reviewed support plate "+ident)
        plates[ident]=Profile(ident,*dims,"D1B2A verified official support plate",data["shadow_source"])
    aliases=index["identity_aliases"]
    for alias,target in aliases.items():
        if (alias==target or alias not in plates or target not in plates or target in aliases
                or tuple(index["plate_profiles"][alias])!=tuple(index["plate_profiles"][target])):
            raise ValueError("Invalid reviewed identity alias")
    receivers={}
    for ident,row in index["receivers"].items():
        if ident not in RECEIVER_PROFILES or set(row)!={"seats","boxes"}:
            raise ValueError("Unexpected multilevel receiver ID")
        old=RECEIVER_PROFILES[ident]
        seats=tuple(sorted(finite_tuple(p,3) for p in row["seats"]))
        boxes=tuple((finite_tuple(lo,3),finite_tuple(hi,3)) for lo,hi in row["boxes"])
        if (not set(old.seats)<=set(seats) or len(seats)!=len(set(seats)) or len(seats)>256
                or len({p[1] for p in seats})<2 or not 1<=len(boxes)<=16
                or any(not -320<=lo[i]<hi[i]<=320 for lo,hi in boxes for i in range(3))):
            raise ValueError("Invalid multilevel receiver seats/boxes")
        # Boxes are contiguous horizontal slabs. Never infer a recess from
        # metadata alone; the independent source checker proves the cover.
        if (any(not near(a[1][1],b[0][1]) for a,b in zip(boxes,boxes[1:]))
                or any(min(b[0][i] for b in boxes)>old.bounds[0][i]+TOL or
                       max(b[1][i] for b in boxes)<old.bounds[1][i]-TOL for i in range(3))
                or any(not any(near(p[1],hi[1]) and p[1]-4>=lo[1]-TOL
                              and all(lo[i]-TOL<=p[i]-6 and p[i]+6<=hi[i]+TOL for i in (0,2))
                              for lo,hi in boxes) for p in seats)):
            raise ValueError("Multilevel receiver partition/seat mismatch")
        receivers[ident]=LevelReceiver(seats,boxes)
    return MappingProxyType(plates),MappingProxyType(receivers),MappingProxyType(aliases)

SUPPORT_PLATES,MULTILEVEL_RECEIVERS,REVIEWED_IDENTITY_ALIASES=load_level_profiles()
PROFILES=MappingProxyType({**PROFILES,**SUPPORT_PLATES})
SOURCE_BOUND_PARTS = frozenset(PILOT_PROFILES)|frozenset(RECTANGULAR_EXTENSION)|frozenset(RECEIVER_PROFILES)|frozenset(SUPPORT_PLATES)
HOLDER = WHEEL_KIT["holder"]
WHEEL = WHEEL_KIT["wheel"]
HOLDER_PROFILE = Profile(HOLDER,*WHEEL_KIT["holder_body_half_x_z_height"],
                         "F4 official LDraw snapshot","https://library.ldraw.org/parts/9108")
WHEEL_PARTS = frozenset((HOLDER,WHEEL))

def load_generated_receivers(root=Path(__file__).resolve().parents[1]):
    """Activate the exact independently replayed D2A index, not arbitrary
    candidates. The historical candidate-only label remains in the payload
    as provenance; approval is this digest-bound, scope-limited loader.
    """
    data=json.loads(resource_path(root,"catalog/verified-stud-profiles.json").read_text(encoding="utf-8"))
    index=data["generated_receiver_index"]
    actual=sha256(json.dumps(index,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if (actual!=GENERATED_RECEIVER_SHA256 or data["generated_receiver_index_sha256"]!=actual
            or index["format"]!="generated-upright-stud-receiver-v1"
            or index["scope"]!="candidate_only_scoped_upright_receiver"
            or index["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT
            or index["shadow_commit"]!=data["shadow_commit"]
            or index["geometry_archive_sha256"]!="5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241"
            or index["normalization_mapping_sha256"]!="5e066366f4d800d6ecd4bd0b55dac06e1707da7100c3bd9485a44cb9c625a64c"
            or index["pyldraw3_commit"]!="b68587999163fa24d92a82cbcc9430ae004201f6"):
        raise ValueError("Generated receiver index/source digest mismatch")
    rows=index["profiles"]
    if len(rows)!=678 or set(rows)&(set(PROFILES)|set(RECEIVER_PROFILES)|WHEEL_PARTS):
        raise ValueError("Generated receiver index partition mismatch")
    return checked_receiver_rows(rows)

def checked_receiver_rows(rows):
    result={}
    for ident,row in sorted(rows.items()):
        if (not ident.endswith(".dat") or ident!=ident.lower() or "/" in ident or "\\" in ident
                or set(row)!={"seats","boxes"}):
            raise ValueError("Invalid scoped receiver ID")
        seats=tuple(sorted(finite_tuple(p,3) for p in row["seats"]))
        boxes=tuple((finite_tuple(lo,3),finite_tuple(hi,3)) for lo,hi in row["boxes"])
        if (not 1<=len(seats)<=256 or len(set(seats))!=len(seats)
                or not 1<=len(boxes)<=16
                or any(not -320<=lo[i]<hi[i]<=320 for lo,hi in boxes for i in range(3))
                or any(not near(a[1][1],b[0][1]) for a,b in zip(boxes,boxes[1:]))
                or any(not any(near(p[1],hi[1]) and p[1]-4>=lo[1]-TOL
                              and all(lo[i]-TOL<=p[i]-6 and p[i]+6<=hi[i]+TOL for i in (0,2))
                              for lo,hi in boxes) for p in seats)):
            raise ValueError("Invalid scoped receiver shape: "+ident)
        result[ident]=LevelReceiver(seats,boxes)
    return MappingProxyType(result)

GENERATED_RECEIVERS=load_generated_receivers()
SOURCE_BOUND_PARTS=SOURCE_BOUND_PARTS|frozenset(GENERATED_RECEIVERS)
BASELINE_ACTIVE_IDS=frozenset(PROFILES)|frozenset(RECEIVER_PROFILES)|WHEEL_PARTS|frozenset(GENERATED_RECEIVERS)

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
    body_boxes: tuple[tuple[Vec,Vec],...]=()
    oriented_studs: tuple[Pin,...]|None=None
    seat_axis: Vec=(0,-1,0)

    @property
    def body_envelopes(self):
        return self.body_boxes or ((self.body_min,self.body_max),)

def stud_box(p):
    x,y,z=p
    return ((x-6,y-4,z-6),(x+6,y,z+6))

def overlap_depths(a,b):
    return tuple(min(a[1][i],b[1][i])-max(a[0][i],b[0][i]) for i in range(3))

def boxes_overlap(a,b):
    return all(v>TOL for v in overlap_depths(a,b))

def place(part_id,pose,*,profiles=PROFILES,research_receivers=None,research_suppliers=None):
    ident=part_id.lower()
    if research_suppliers is not None:
        return place_oriented(ident,pose,research_suppliers,profiles,research_receivers)
    yaw=pose.yaw()
    if yaw is None:
        return None
    actual=Pose(pose.position,yaw)
    # Explicit offline compiler test injection only. Production validation
    # never supplies research_receivers; a candidate is not an active profile.
    level=research_receivers.get(ident) if research_receivers is not None else None
    if level is None and profiles is PROFILES:
        level=GENERATED_RECEIVERS.get(ident)
    if level is not None or (profiles is PROFILES and ident in RECEIVER_PROFILES):
        if level is None:
            p=RECEIVER_PROFILES[ident]
            level=MULTILEVEL_RECEIVERS.get(ident) or LevelReceiver(p.seats,(p.bounds,))
        boxes=tuple(box_at(actual,*b) for b in level.boxes)
        lo=tuple(min(b[0][i] for b in boxes) for i in range(3))
        hi=tuple(max(b[1][i] for b in boxes) for i in range(3))
        return PlacedProfile(None,(),tuple(sorted(map(actual.point,level.seats))),lo,hi,receiver_only=True,body_boxes=boxes)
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

def cardinal(rotation):
    """Snap proper rigid axis-aligned rotations, never reflections."""
    r=tuple(round(x) for x in rotation)
    if any(not near(a,b) for a,b in zip(r,rotation)):
        return None
    try:
        return Pose(rotation=r).rotation
    except ValueError:
        return None

def intersection(a,b):
    lo=tuple(max(a[0][i],b[0][i]) for i in range(3))
    hi=tuple(min(a[1][i],b[1][i]) for i in range(3))
    return (lo,hi) if all(hi[i]-lo[i]>TOL for i in range(3)) else None

@dataclass(frozen=True)
class OrientedProfile:
    boxes: tuple[tuple[Vec,Vec],...]
    studs: tuple[Pin,...]
    seats: tuple[Vec,...]

def compile_supplier(ident,faces):
    """Offline only: combine independently source-proven D2B1 face cuts.
    All removed source surfaces are covered by their individual stud boxes.
    Intersection is safe only with that evidence, not arbitrary model data.
    Preserve existing receiver slabs and known legacy top interfaces.
    """
    if not 1<=len(faces)<=6 or ident in WHEEL_PARTS:
        raise ValueError("Unsupported supplier scope")
    bounds=None
    studs=[]
    axes=set()
    for face in faces:
        frame=cardinal(finite_tuple(face["frame"],9))
        if frame is None:
            raise ValueError("Invalid face frame")
        inv=tuple(frame[j*3+i] for i in range(3) for j in range(3))
        local=Pose(rotation=inv)
        axis=apply(inv,(0,-1,0))
        if axis in axes:
            raise ValueError("Repeated face direction")
        axes.add(axis)
        lo,hi=(finite_tuple(v,3) for v in face["body"])
        if not all(-320<=lo[i]<hi[i]<=320 for i in range(3)):
            raise ValueError("Supplier bounds")
        box=box_at(local,lo,hi)
        bounds=box if bounds is None else intersection(bounds,box)
        if bounds is None:
            raise ValueError("Empty common body")
        centres=tuple(finite_tuple(p,3) for p in face["studs"])
        if not 1<=len(centres)<=256 or len(set(centres))!=len(centres):
            raise ValueError("Stud budget or duplicate")
        for p in centres:
            if not near(p[1],lo[1]) or not all(lo[i]-TOL<=p[i]-6 and p[i]+6<=hi[i]+TOL for i in (0,2)):
                raise ValueError("Stud outside face")
            low,high=box_at(local,*stud_box(p))
            studs.append(Pin(local.point(p),axis,low,high))
    prior=place(ident,Pose())
    boxes=(bounds,)
    seats=()
    if prior is not None:
        if prior.pins or prior.wheel_pose is not None:
            raise ValueError("Mechanical composition unsupported")
        seats=prior.underside
        if prior.receiver_only:
            boxes=tuple(hit for box in prior.body_envelopes if (hit:=intersection(bounds,box)) is not None)
        elif any(not any(s.outward==(0,-1,0) and all(near(x,y) for x,y in zip(s.anchor,p)) for s in studs) for p in prior.top):
            raise ValueError("Existing supplier interface not preserved")
    if not boxes or any(boxes_overlap((s.low,s.high),b) for s in studs for b in boxes):
        raise ValueError("Unresolved common body/stud partition")
    if any(boxes_overlap((s.low,s.high),(t.low,t.high)) for i,s in enumerate(studs) for t in studs[:i]):
        raise ValueError("Overlapping stud envelopes")
    return OrientedProfile(boxes,tuple(studs),seats)

def place_oriented(ident,pose,suppliers,profiles,research_receivers,*,mechanical=False):
    """Use a common oriented body and seat representation in the existing graph.
    Experimental injection only; default callers and production IDs unchanged.
    """
    rotation=cardinal(pose.rotation)
    if rotation is None:
        return None
    if ident in WHEEL_PARTS:
        if not mechanical:
            return None
        base=place(ident,pose,profiles=profiles)
        if base is None:
            return None
        # Preserve the reviewed upright wheel/holder pose and pin envelopes.
        return replace(base,top=(),oriented_studs=tuple(Pin(p,(0,-1,0),*stud_box(p)) for p in base.top))
    actual=Pose(pose.position,rotation)
    candidate=active_supplier(ident) if suppliers is ACTIVE_SUPPLIERS and ident in suppliers else suppliers.get(ident)
    if candidate is None:
        base=place(ident,Pose(),profiles=profiles,research_receivers=research_receivers)
        if base is None or base.pins or base.wheel_pose is not None:
            return None
        candidate=OrientedProfile(base.body_envelopes,
            tuple(Pin(p,(0,-1,0),*stud_box(p)) for p in base.top),base.underside)
    if not isinstance(candidate,OrientedProfile):
        raise ValueError("Expected compiled offline supplier")
    boxes=tuple(box_at(actual,*b) for b in candidate.boxes)
    studs=tuple(Pin(actual.point(s.anchor),apply(rotation,s.outward),*box_at(actual,s.low,s.high)) for s in candidate.studs)
    lo=tuple(min(b[0][i] for b in boxes) for i in range(3))
    hi=tuple(max(b[1][i] for b in boxes) for i in range(3))
    return PlacedProfile(None,(),tuple(map(actual.point,candidate.seats)),lo,hi,
        body_boxes=boxes,oriented_studs=studs,seat_axis=apply(rotation,(0,-1,0)))

def load_active_suppliers(root=Path(__file__).resolve().parents[1]):
    """Admit only the exact approved offline-prepared index, no network or
    source compiler dependency. Preserve the historical payload as evidence."""
    raw=resource_path(root,"catalog/verified-oriented-suppliers.json").read_bytes()
    if sha256(raw).hexdigest()!=SUPPLIER_INDEX_SHA256:
        raise ValueError("Approved oriented supplier index digest mismatch")
    d=json.loads(raw)
    if (d["format"]!="prepared-oriented-stud-supplier-v1" or
        d["scope"]!="offline_prepared_not_active" or
        d["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT or
        d["source_index_sha256"]!="b20e6237c721655968df30910c17e2e0bd1442c765d42a90a2e18a3c9d64736c" or
        d["source_record_sha256"]!="32e0285ef069732bb67f431ba875c3b938afdf86209782473009ef752f0bfa3e"):
        raise ValueError("Approved oriented supplier provenance mismatch")
    result=d["profiles"]
    if (len(result)!=1869 or len(set(result)-BASELINE_ACTIVE_IDS)!=1563 or
            len(set(result)&BASELINE_ACTIVE_IDS)!=306 or WHEEL_PARTS&set(result) or "3956.dat" in result):
        raise ValueError("Approved oriented supplier partition mismatch")
    return MappingProxyType(result)

ACTIVE_SUPPLIERS=load_active_suppliers()
ACTIVE_PART_IDS=BASELINE_ACTIVE_IDS|frozenset(ACTIVE_SUPPLIERS)
SOURCE_BOUND_PARTS=SOURCE_BOUND_PARTS|frozenset(ACTIVE_SUPPLIERS.keys()-BASELINE_ACTIVE_IDS)


def load_complex_receivers(root=Path(__file__).resolve().parents[1], *, filename="verified-complex-receivers.json", expected_sha=COMPLEX_RECEIVER_SHA256,
                           source_sha="fbdeb1cf0ddedbc3d27f7e4dbe35d754980e3c025b4f937ae791b892903a2b8e", count=11):
    raw=resource_path(root,"catalog/"+filename).read_bytes()
    if sha256(raw).hexdigest()!=expected_sha:
        raise ValueError("Complex receiver index digest mismatch")
    d=json.loads(raw)
    if (d["format"]!="scoped-complex-upright-receivers-v1" or d["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT
            or d["geometry_archive_sha256"]!="5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241"
            or d["source_record_sha256"]!=source_sha
            or len(d["profiles"])!=count or set(d["profiles"])&ACTIVE_PART_IDS):
        raise ValueError("Complex receiver index provenance or partition mismatch")
    return checked_receiver_rows(d["profiles"])

D4A_COMPLEX_RECEIVERS=load_complex_receivers()
GEOMETRIC_RECEIVERS=load_complex_receivers(filename="verified-geometric-receivers.json", expected_sha=GEOMETRIC_RECEIVER_SHA256,
    source_sha="436204a52b8dbd1a3dade61694d1c24ee503f6cd66e532bc9a8a3eb0d6ab75c7", count=5)
ISOLATED_RECEIVERS=load_complex_receivers(filename="verified-isolated-receivers.json", expected_sha="2de3a9543e31cd33a677674ae4760cd1fb58bb98751870956e904cd40cc91825",
    source_sha="8dbcea2ecd5623a241215c1f04c7575b8216c4bcb9b2c833e8e132ac305a6d8c", count=4)
AFFINE_RECEIVERS=load_complex_receivers(filename="verified-affine-receivers.json", expected_sha="fd2b35a03210b50433ac9c090a045deb04c37d99e79905daa2313a7530713b54",
    source_sha="b172ea285154e3d88ecdc0eb89cd96c2006a1371ffeb44f64247e6c189ff4418", count=6)
STEPPED_RECEIVERS=load_complex_receivers(filename="verified-stepped-receivers.json", expected_sha="f4fdb6091eb94069fb09c8697233ae98c369eb4f9147b7a7f66a982d6b63035f",
    source_sha="e843d3f7395497136dcd811143dba8900468458e8adf29831a4718a51dd14e84", count=21)
D4_SCOPED_STUD_IDS=ACTIVE_PART_IDS|frozenset(D4A_COMPLEX_RECEIVERS.keys()|GEOMETRIC_RECEIVERS.keys()|ISOLATED_RECEIVERS.keys()|AFFINE_RECEIVERS.keys())
if len(D4A_COMPLEX_RECEIVERS.keys()|GEOMETRIC_RECEIVERS.keys()|ISOLATED_RECEIVERS.keys()|AFFINE_RECEIVERS.keys()|STEPPED_RECEIVERS.keys())!=47:
    raise ValueError("Overlapping complex receiver indexes")
COMPLEX_RECEIVERS=MappingProxyType({**D4A_COMPLEX_RECEIVERS,**GEOMETRIC_RECEIVERS,**ISOLATED_RECEIVERS,**AFFINE_RECEIVERS,**STEPPED_RECEIVERS})
SCOPED_STUD_IDS=ACTIVE_PART_IDS|frozenset(COMPLEX_RECEIVERS)
SOURCE_BOUND_PARTS=SOURCE_BOUND_PARTS|frozenset(COMPLEX_RECEIVERS)


def load_identity_aliases(root=Path(__file__).resolve().parents[1]):
    raw=resource_path(root,"catalog/verified-identity-aliases.json").read_bytes()
    if sha256(raw).hexdigest()!="faad67673142afb4610b2e625acc227db37e343b93733cba9ec891bdedc3fcd2":
        raise ValueError("Verified identity alias index digest mismatch")
    d=json.loads(raw); rows=d["aliases"]
    if (d["format"]!="verified-identity-aliases-v1" or d["catalog_fingerprint"]!=SHADOW_CATALOG_FINGERPRINT
            or d["source_record_sha256"]!="0dfc00ba8eb13afb43d45e5bd985b3503e015e25b54d244d4f4a1af99848f904"
            or len(rows)!=113 or len(set(rows.values()))!=82 or rows.keys()&SCOPED_STUD_IDS
            or rows.keys()&set(rows.values())):
        raise ValueError("Verified identity alias provenance or partition mismatch")
    return MappingProxyType(rows)

IDENTITY_ALIASES=load_identity_aliases()
SOURCE_BOUND_PARTS=SOURCE_BOUND_PARTS|frozenset(IDENTITY_ALIASES)


@lru_cache(maxsize=1)
def verified_aliases():
    from mechanical_profiles import runtime_context
    active=SCOPED_STUD_IDS|runtime_context().boxes.keys()
    if IDENTITY_ALIASES.keys()&active or not set(IDENTITY_ALIASES.values())<=active:
        raise ValueError("Verified identity alias root not in active exact-ID scope")
    return IDENTITY_ALIASES


def canonical_profile_id(ident):
    ident=ident.lower()
    return verified_aliases()[ident] if ident in IDENTITY_ALIASES else ident

@lru_cache(maxsize=1869)
def active_supplier(ident):
    return compile_supplier(ident,ACTIVE_SUPPLIERS[ident])

def requires_oriented(parts):
    """Use legacy upright rectangles/receivers and fixed wheels unchanged
    when no new interface is requested; otherwise use the same graph with
    oriented interfaces and source-bound geometry for the whole assembly."""
    return any(p.part_id.lower() in COMPLEX_RECEIVERS or (p.part_id.lower() in ACTIVE_SUPPLIERS and p.part_id.lower() not in PROFILES)
               or (p.part_id.lower() in ACTIVE_SUPPLIERS and p.pose.yaw() is None
                   and cardinal(p.pose.rotation) is not None) for p in parts)

def place_runtime(ident,pose,oriented):
    ident=canonical_profile_id(ident)
    if ident.lower() in COMPLEX_RECEIVERS:
        # Only the independently reviewed upright receiver scope is active.
        if pose.yaw() is None: return None
        if oriented:
            return place_oriented(ident.lower(),pose,ACTIVE_SUPPLIERS,PROFILES,COMPLEX_RECEIVERS,mechanical=True)
        return place(ident,pose,research_receivers=COMPLEX_RECEIVERS)
    if oriented:
        return place_oriented(ident.lower(),pose,ACTIVE_SUPPLIERS,PROFILES,None,mechanical=True)
    return place(ident,pose)

def stud_seated(stud,receiver,touched):
    """Only its own exact seat, aligned axis and one ending slab admit a stud."""
    if len(touched)!=1 or stud.outward!=receiver.seat_axis:
        return False
    if not any(all(near(x,y) for x,y in zip(stud.anchor,p)) for p in receiver.underside):
        return False
    lo,hi=touched[0]
    axis=next(i for i,v in enumerate(stud.outward) if v)
    rim=hi[axis] if stud.outward[axis]<0 else lo[axis]
    return near(rim,stud.anchor[axis]) and all(lo[i]-TOL<=stud.low[i] and stud.high[i]<=hi[i]+TOL for i in range(3))

def match_oriented(a,b):
    """One exact interface owner per graph edge; ambiguous cases fail closed."""
    contacts=[]
    for owner,supplier,receiver in ((0,a,b),(1,b,a)):
        matched=[]
        for stud in supplier.oriented_studs:
            touched=[box for box in receiver.body_envelopes if boxes_overlap((stud.low,stud.high),box)]
            if touched and stud_seated(stud,receiver,touched):
                matched.append(stud.anchor)
        if matched:
            contacts.append((owner,tuple(sorted(matched))))
    if len(contacts)==1:
        owner,centres=contacts[0]
        return Match("matched",centres,owner)
    return Match("unsupported" if contacts else "no_standard_match")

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
    oriented=a.oriented_studs is not None or b.oriented_studs is not None
    if not oriented and (a.receiver_only or b.receiver_only):
        for owner,lower,upper in ((0,a,b),(1,b,a)):
            if not upper.receiver_only or lower.profile is None or lower.pins or not lower.top:
                continue
            # Match the actual seat height, not the global underside.
            # Studs in the empty recess are not collisions or connections.
            if not any(near(lower.body_min[1],p[1]) for p in upper.underside):
                continue
            overlapping=[p for p in lower.top if any(boxes_overlap(stud_box(p),box)
                                                      for box in upper.body_envelopes)]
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
    if oriented:
        return match_oriented(a,b) if a.oriented_studs is not None and b.oriented_studs is not None else Match("unsupported")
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

def legacy_part_support(ident):
    """Deterministic construction aid, not model approval."""
    ident=ident.lower()
    p=PROFILES.get(ident)
    if p is not None:
        return {"part_id":ident,"status":"supported_in_scope","kind":"standard_stud_seating",
                "body_half_x_z_height_ldu":[p.x_half,p.z_half,p.height],
                "orientations":"upright cardinal yaw only","catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT if ident in SOURCE_BOUND_PARTS else None,
                "evidence":"D1B2A independently checked support plate" if ident in SUPPORT_PLATES else
                           "B1 digest-bound rectangle" if ident in RECTANGULAR_EXTENSION else "legacy reviewed rectangle",
                **({"canonical_part_id":REVIEWED_IDENTITY_ALIASES[ident]} if ident in REVIEWED_IDENTITY_ALIASES else {})}
    if ident in RECEIVER_PROFILES or ident in GENERATED_RECEIVERS:
        level=GENERATED_RECEIVERS.get(ident) or MULTILEVEL_RECEIVERS.get(ident)
        if level is None:
            p=RECEIVER_PROFILES[ident]
            level=LevelReceiver(p.seats,(p.bounds,))
        seats=level.seats
        boxes=level.boxes
        return {"part_id":ident,"status":"supported_in_scope","kind":"standard_stud_bottom_receiver_only",
                "body_bounds_ldu":[[min(b[0][i] for b in boxes) for i in range(3)],
                                   [max(b[1][i] for b in boxes) for i in range(3)]],
                "body_boxes_ldu":boxes,"bottom_seats_ldu":seats,
                "seating_planes_ldu":sorted({v[1] for v in seats}),"orientations":"upright cardinal yaw only",
                "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,"limitations":"no top/side attachment; conservative horizontal slab envelopes",
                "evidence":"D2A generated and replayed index" if ident in GENERATED_RECEIVERS else "D1B reviewed receiver"}
    if ident in WHEEL_PARTS:
        return {"part_id":ident,"status":"supported_in_scope","kind":"fixed_wheel_kit",
                "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,"orientations":"fixed reviewed poses only"}
    return {"part_id":ident,"status":"unsupported","reason":"No active exact-ID connection/body profile; experimental evidence is not runtime support"}

def part_support(ident):
    ident=ident.lower()
    root=canonical_profile_id(ident)
    if root!=ident:
        return {**part_support(root),"part_id":ident,"canonical_part_id":root,
                "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,
                "identity_evidence":"D4E verified identity alias index"}
    result=legacy_part_support(ident)
    if ident in ACTIVE_SUPPLIERS:
        p=active_supplier(ident)
        if result["status"]=="unsupported":
            result={"part_id":ident,"status":"supported_in_scope","kind":"standard_stud_oriented_supplier",
                    "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,"evidence":"D2B2 approved supplier index"}
        result.update(oriented_supplier_evidence="D2B2 approved supplier index",
            oriented_studs_ldu=[{"centre":s.anchor,"outward":s.outward} for s in p.studs],
            oriented_body_boxes_ldu=p.boxes,oriented_bottom_seats_ldu=p.seats,
            orientations="cardinal orthogonal in source-bound oriented graph; legacy upright scope retained",
            oriented_limitations="only listed male studs and preserved bottom seats; nominal clearance, not physical clutch")
    if ident in COMPLEX_RECEIVERS:
        p=COMPLEX_RECEIVERS[ident]
        result={"part_id":ident,"status":"supported_in_scope","kind":"standard_stud_bottom_receiver_only",
                "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT,"evidence":"D5D verified stepped receiver index" if ident in STEPPED_RECEIVERS else "D4D verified affine receiver index" if ident in AFFINE_RECEIVERS else "D4C verified isolated receiver index" if ident in ISOLATED_RECEIVERS else "D4C verified geometric receiver index" if ident in GEOMETRIC_RECEIVERS else "D4A verified complex receiver index",
                "body_boxes_ldu":p.boxes,"bottom_seats_ldu":p.seats,
                "seating_planes_ldu":sorted({v[1] for v in p.seats}),
                "orientations":"upright cardinal yaw only","limitations":"only listed bottom seats; no top/side attachment or physical retention proof"}
    from mechanical_profiles import mechanical_support
    mechanic=mechanical_support(ident)
    if mechanic is not None:
        if result["status"]=="unsupported":
            result={"part_id":ident,"status":"supported_in_scope","kind":"nominal_mechanical_seat",
                    "catalog_fingerprint":SHADOW_CATALOG_FINGERPRINT}
        result.update(mechanic)
    return result

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Inspect active scoped connection profiles; no construction or delivery approval.")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--part",nargs="+",help="Exact LDraw part IDs, including .dat")
    group.add_argument("--list",action="store_true",help="List all active exact-ID profiles")
    args=parser.parse_args()
    if args.part or args.list:
        from mechanical_profiles import runtime_context, pair_poses
        ids=sorted(SCOPED_STUD_IDS|runtime_context().boxes.keys()|verified_aliases().keys()) if args.list else args.part
        report={"profile_version":PROFILE_VERSION,"parts":[part_support(k) for k in ids]}
        if args.part: report["mechanical_pair_poses"]=pair_poses(ids)
        print(json.dumps(report,sort_keys=True))
    else:
        smoke_check()
        assert len(RECTANGULAR_EXTENSION)==12 and len(SUPPORT_PLATES)==2 and len(PROFILES)==24
        assert len(GENERATED_RECEIVERS)==678 and len(BASELINE_ACTIVE_IDS)==706 and len(ACTIVE_PART_IDS)==2269
        print("Connection profile primitive smoke: PASS (scope-limited standard seating)")
