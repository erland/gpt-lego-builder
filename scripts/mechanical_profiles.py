"""Shared, bounded nominal mechanical seats for the existing assembly graph.

No archive extraction, catalog compiler, geometry library or network at runtime.
The preparation step admits exact local poses and source-proven pure male and
receiver envelopes; this module never infers a new pair from part names.
"""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runtime_paths import resource_path
from dataclasses import dataclass
from connection_profiles import (ACTIVE_PART_IDS, WHEEL_PARTS, Match, Pose,
    PlacedProfile, TOL, box_at, cardinal, intersection, apply, near, multiply, SHADOW_CATALOG_FINGERPRINT, canonical_profile_id)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(v,s):
    return tuple(x*s for x in v)


def transpose(r):
    return tuple(r[j*3+i] for i in range(3) for j in range(3))


def axis_frame(axis):
    y=tuple(axis)
    if sum(v*v for v in y)!=1 or any(v not in (-1,0,1) for v in y):
        raise ValueError("nonorthogonal axis")
    x=(1,0,0) if y[0]==0 else (0,0,1)
    z=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0])
    return x,y,z


def pose_of(w, family):
    p = w["hole_pose_relative_"+family]
    return Pose(p["position"], p["rotation"])


def segment(instance, a, b):
    # Local, orientation-independent identity of a physical occupied span.
    return instance, tuple(sorted(tuple(round(x, 6) for x in p) for p in (a, b)))


def seat_keys(family, m, h, male_id, hole_id):
    length = 20 if family == "pin" else h["length"]
    if family == "pin":
        a = m["anchor"]
        b = add(a, scale(m["outward"], 20))
    else:
        # Only the centered seat is supported, not arbitrary axial slide.
        # All eligible centered engagements consume the same whole axle.
        a = add(m["center"], scale(m["outward"], -m["length"]/2))
        b = add(m["center"], scale(m["outward"], m["length"]/2))
    c = h["opening"]
    d = add(c, scale(h["insertion_axis"], length))
    return frozenset((segment(male_id, a, b), segment(hole_id, c, d)))


def frame_box(origin, axis, bounds):
    frame=tuple(v for row in axis_frame(axis) for v in row)
    return box_at(Pose(origin,transpose(frame)),*bounds)


def same_box(a,b):
    return all(near(x,y) for p,q in zip(a,b) for x,y in zip(p,q))


def envelope(boxes):
    return (tuple(min(b[0][i] for b in boxes) for i in range(3)),
            tuple(max(b[1][i] for b in boxes) for i in range(3)))


def contains(outer,inner):
    return all(outer[0][i]-TOL<=inner[0][i]<=inner[1][i]<=outer[1][i]+TOL for i in range(3))


def spans_conflict(a,b):
    """Local occupied segments on the same part; touching ends allowed.

    Reject collinear positive-length overlap and interior perpendicular
    crossings. Distinct axes still need the ordinary body collision test.
    """
    if a[0]!=b[0]: return False
    x,y=a[1],b[1]
    lo=tuple(max(x[0][i],y[0][i]) for i in range(3))
    hi=tuple(min(x[1][i],y[1][i]) for i in range(3))
    if any(v-u < -TOL for u,v in zip(lo,hi)): return False
    if any(v-u>TOL for u,v in zip(lo,hi)): return True
    return (
        not any(all(near(lo[i],p[i]) for i in range(3)) for p in x) or
        not any(all(near(lo[i],p[i]) for i in range(3)) for p in y))


@dataclass(frozen=True)
class Seat:
    match: Match
    keys: frozenset
    axis: int
    low: float
    high: float
    male_box: tuple
    receiver_box: tuple
    engagement_box: tuple

    def permits(self,a,b):
        # Only the independently reviewed pure male and the receiver's
        # body envelope(s) may consume the exact nominal engagement volume.
        if same_box(a,self.male_box) and contains(self.receiver_box,b):
            pass
        elif same_box(b,self.male_box) and contains(self.receiver_box,a):
            pass
        else:
            return False
        hit=intersection(a,b)
        return hit is not None and contains(self.engagement_box,hit)


class MechanicalProfiles:
    """The same placement, collision and occupancy logic for replay and runtime."""
    def __init__(self,index):
        if index['format']!='nominal-mechanical-seats-v1':
            raise ValueError('mechanical index format')
        self.boxes=index['boxes']
        self.source_extensions=index.get('source_extensions',[])
        self.male_interfaces=index['male_interfaces']
        self.hole_interfaces=index['hole_interfaces']
        self.males=set()
        self.holes=set()
        self.pairs=defaultdict(list)
        for mid,hid,family,mi,hi in index['pairs']:
            if family not in ('pin','axle') or mid not in self.boxes or hid not in self.boxes:
                raise ValueError('invalid mechanical pair')
            m=index['male_interfaces'][mid][mi]
            h=index['hole_interfaces'][hid][hi]
            anchor=m['anchor'] if family=='pin' else add(m['center'],scale(m['outward'],-h['length']/2))
            r=multiply(transpose(tuple(v for row in axis_frame(m['outward']) for v in row)),tuple(v for row in axis_frame(h['insertion_axis']) for v in row))
            p=add(anchor,scale(apply(r,h['opening']),-1))
            row={'hole_pose_relative_'+family:{'position':p,'rotation':r}}
            self.pairs[mid,hid].append((family,m,h,row))
            self.males.add(mid);self.holes.add(hid)
        if (self.males&self.holes or self.males&ACTIVE_PART_IDS or set(self.boxes)!=self.males|self.holes or set(self.boxes)&WHEEL_PARTS):
            raise ValueError('ambiguous mechanical profile role')

    def keys_for_pose(self,family,m,h,row,male,hole):
        if male.path==hole.path or cardinal(male.pose.rotation) is None or cardinal(hole.pose.rotation) is None:
            return None
        expected=male.pose.compose(pose_of(row,family))
        if not all(near(a,b) for a,b in zip(expected.position+expected.rotation,hole.pose.position+hole.pose.rotation)):
            return None
        return seat_keys(family,m,h,male.path,hole.path)

    def place(self,node,base):
        ident=node.part_id.lower()
        if ident not in self.males and ident not in self.holes:
            return base
        if ident in WHEEL_PARTS:
            return base
        if ident not in self.boxes or cardinal(node.pose.rotation) is None:
            return None
        world=box_at(node.pose,*self.boxes[ident])
        if base is not None:
            # Keep all reviewed stud envelopes, never trim them to fit a hole.
            if base.pins or base.wheel_pose is not None or base.oriented_studs is None:
                return None
            full=envelope(base.body_envelopes+tuple((s.low,s.high) for s in base.oriented_studs))
            return base if same_box(full,world) else None
        if ident in ACTIVE_PART_IDS:
            return None
        return PlacedProfile(None,(),(),*world,oriented_studs=())

    @staticmethod
    def conflicts(keys,occupied):
        return any(spans_conflict(a,b) for a in keys for b in occupied.get(a[0],()))

    def pair_cost(self,a,b):
        return len(self.pairs.get((a.part_id.lower(),b.part_id.lower()),()))+len(self.pairs.get((b.part_id.lower(),a.part_id.lower()),()))

    def seat(self,a,b,ap,bp):
        candidates=[]
        for owner,male,hole,mp,hp in ((0,a,b,ap,bp),(1,b,a,bp,ap)):
            mid,hid=male.part_id.lower(),hole.part_id.lower()
            if mid not in self.boxes or hid not in self.boxes or mp.oriented_studs or mp.underside or mp.pins or hp.pins or hp.wheel_pose is not None:
                continue
            for family,m,h,row in self.pairs.get((mid,hid),()):
                keys=self.keys_for_pose(family,m,h,row,male,hole)
                if keys is None:
                    continue
                start=hole.pose.point(h['opening']); direction=apply(hole.pose.rotation,h['insertion_axis'])
                axis=next(i for i,v in enumerate(direction) if abs(v)>0.5)
                end=add(start,scale(direction,20 if family=='pin' else h['length']))
                # The entire source body of the receiver lies in the proven
                # through-slab. Studs remain separate, never exempted here.
                world=box_at(hole.pose,*self.boxes[hid]); lo,hi=sorted((start[axis],end[axis]))
                if not near(world[0][axis],lo) or not near(world[1][axis],hi):
                    continue
                # Restrict the exemption transversely as well as axially.
                # The male is source-proven pure pin/cross; its entire world
                # envelope must agree with the archived local bounds. The
                # nominal C3 proof (including its original tessellation
                # margin) is still required, not inferred from this box.
                male_box=box_at(male.pose,*self.boxes[mid])
                radius=8 if family=='pin' else 6
                engagement=frame_box(start,direction,((-radius,0,-radius),(radius,20 if family=='pin' else h['length'],radius)))
                if len(mp.body_envelopes)!=1 or not same_box(mp.body_envelopes[0],male_box):
                    continue
                if any(not contains(world,rb) for rb in hp.body_envelopes):
                    continue
                candidates.append(Seat(Match('matched',(start,),owner,'nominal_'+family+'_seat'),keys,axis,lo,hi,male_box,world,engagement))
        return candidates[0] if len(candidates)==1 else None


# Exact reviewed D3B proof subset, generated by the offline preparation script.
MECHANICAL_INDEX_SHA256 = "94f5ac3ed43a1ea65f16eed6faf7bad1124f3eb786869091d00cfdfaa9253b32"

@lru_cache(maxsize=1)
def runtime_context():
    raw=resource_path(Path(__file__).resolve().parents[1],"catalog/verified-mechanical-seats.json").read_bytes()
    if sha256(raw).hexdigest()!=MECHANICAL_INDEX_SHA256:
        raise ValueError("Reviewed mechanical index digest mismatch")
    index=json.loads(raw)
    if index['catalog_fingerprint']!=SHADOW_CATALOG_FINGERPRINT or len(index['pairs'])!=1784 or len(index['boxes'])!=289:
        raise ValueError("Reviewed mechanical index provenance/count mismatch")
    result=MechanicalProfiles(index)
    if len(set(result.boxes)-ACTIVE_PART_IDS)!=265:
        raise ValueError("Reviewed mechanical index partition mismatch")
    return result


def requires_mechanical(parts):
    ctx=runtime_context()
    return any(p.part_id.lower() in ctx.boxes and p.part_id.lower() not in ACTIVE_PART_IDS for p in parts)


def mechanical_support(ident):
    ctx=runtime_context()
    if ident not in ctx.boxes:
        return None
    # Report the exact scope, not a blanket claim of all hole/roll/slide fits.
    stage=next((x['stage'] for x in ctx.source_extensions if ident in x['added_ids']),'D3C')
    return {"mechanical_evidence":stage+" approved nominal mechanical index",
            "mechanical_roles":["male" if ident in ctx.males else "receiver"],
            "mechanical_body_bounds_ldu":ctx.boxes[ident],
            "mechanical_interfaces_ldu":ctx.male_interfaces.get(ident,ctx.hole_interfaces.get(ident,[])),
            "mechanical_limitations":"only stored nominal axial seats; no arbitrary roll/slide, elastic fit or physical retention"}


def pair_poses(ids):
    wanted=defaultdict(list)
    for ident in sorted({x.lower() for x in ids}):
        wanted[canonical_profile_id(ident)].append(ident)
    return [{"male":male,"receiver":receiver,"family":family,
             "receiver_pose_relative_male":row["hole_pose_relative_"+family]}
            for (mid,hid),rows in sorted(runtime_context().pairs.items())
            if mid in wanted and hid in wanted for family,_,_,row in rows
            for male in wanted[mid] for receiver in wanted[hid]]
