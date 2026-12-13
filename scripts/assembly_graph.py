"""Bounded nominal standard-stud connectivity (DEV-014B)."""
from dataclasses import dataclass, replace
from collections import defaultdict
from itertools import product
from math import floor
from connection_profiles import Pose, TOL, PROFILE_VERSION, PROFILES, place, place_runtime, requires_oriented, match_pair, stud_box, stud_seated, boxes_overlap, canonical_profile_id

@dataclass(frozen=True)
class Limits:
    parts: int = 10000
    depth: int = 32
    visits: int = 20000
    definitions: int = 10000
    references: int = 20000
    pair_tests: int = 200000
    bucket_visits: int = 1000000
    coordinate: int = 1000000

class BudgetExceeded(ValueError):
    pass

@dataclass(frozen=True)
class PhysicalPart:
    path: tuple[str,...]
    part_id: str
    pose: Pose

def check_position(pose,limits):
    if any(abs(v)>limits.coordinate for v in pose.position):
        raise BudgetExceeded("coordinate")

def analyze(parts,limits=Limits(),*,profiles=PROFILES,research_receivers=None,research_suppliers=None,research_mechanics=None):
    """Pure graph over expanded parts; only verified upright profiles."""
    if len(parts)>limits.parts:
        raise BudgetExceeded("parts")
    nodes=sorted(parts,key=lambda p:p.path)
    if not nodes or len({p.path for p in nodes})!=len(nodes):
        raise ValueError("Empty assembly or duplicate physical path")
    for p in nodes:
        check_position(p.pose,limits)
    if research_mechanics is not None and (profiles is not PROFILES or research_receivers is not None or research_suppliers is not None):
        raise ValueError("Mechanical replay requires the reviewed active stud graph")
    production=profiles is PROFILES and research_receivers is None and research_suppliers is None
    # Resolve only the profile lookup identity in the production graph.
    # Keep physical instance paths and original model/export IDs untouched.
    originals=nodes
    if production and research_mechanics is None:
        nodes=[p if (root:=canonical_profile_id(p.part_id))==p.part_id else replace(p,part_id=root) for p in nodes]
    mechanics=research_mechanics
    if production and mechanics is None:
        from mechanical_profiles import requires_mechanical, runtime_context
        if requires_mechanical(nodes): mechanics=runtime_context()
    oriented=production and (mechanics is not None or requires_oriented(nodes))
    profiles=[place_runtime(p.part_id,p.pose,oriented) if production else place(p.part_id,p.pose,profiles=profiles,research_receivers=research_receivers,research_suppliers=research_suppliers) for p in nodes]
    if mechanics is not None:
        profiles=[mechanics.place(n,p) for n,p in zip(nodes,profiles)]
    occupied=defaultdict(set) if mechanics is not None else None
    unknown=[i for i,p in enumerate(profiles) if p is None]
    parent=list(range(len(nodes)))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b: parent[max(a,b)]=min(a,b)
    def solid(p):
        return ((p.body_min[0],p.body_min[1]-(4 if p.top else 0),p.body_min[2]),p.body_max)
    def depths(box_a,box_b):
        lo,hi=box_a; other_lo,other_hi=box_b
        return tuple(min(hi[k],other_hi[k])-max(lo[k],other_lo[k]) for k in range(3))
    def cells(p):
        low,high=solid(p)
        protrusions=p.pins+(p.oriented_studs or ())
        low=tuple(min([low[k],*(pin.low[k] for pin in protrusions)])-TOL for k in range(3))
        high=tuple(max([high[k],*(pin.high[k] for pin in protrusions)])+TOL for k in range(3))
        return product(*(range(floor(a/80),floor(b/80)+1) for a,b in zip(low,high)))
    def path(i): return list(nodes[i].path)
    edges=[]; collisions=[]; uncertain=[]
    buckets=defaultdict(list)
    pair_tests=0; bucket_visits=0; limited=None
    for i,a in enumerate(profiles):
        if a is None: continue
        keys=list(cells(a)); candidates=set()
        for key in keys:
            for j in buckets[key]:
                if bucket_visits>=limits.bucket_visits:
                    limited="bucket_visits"; break
                bucket_visits+=1
                candidates.add(j)
            if limited: break
        if limited: break
        for j in sorted(candidates):
            b=profiles[j]
            seat=None
            if mechanics is not None:
                # Budget before checking source-bound exact interface poses.
                seat_cost=mechanics.pair_cost(nodes[j],nodes[i])
                if pair_tests+seat_cost>limits.pair_tests:
                    limited="pair_tests"; break
                pair_tests+=seat_cost
                seat=mechanics.seat(nodes[j],nodes[i],b,a)
            if seat is None and a.oriented_studs is not None and b.oriented_studs is not None:
                body_cost=len(a.body_envelopes)*len(b.body_envelopes)
                if pair_tests+body_cost>limits.pair_tests:
                    limited="pair_tests"; break
                pair_tests+=body_cost
                hit=next((d for d in (depths(ab,bb) for ab in a.body_envelopes for bb in b.body_envelopes)
                          if all(v>TOL for v in d)),None)
                if hit:
                    collisions.append({"a":path(j),"b":path(i),"overlap_ldu":list(hit)})
                    continue
            cost=1+(len(a.body_envelopes)*len(b.body_envelopes) if seat is not None else 0)
            if a.oriented_studs is not None and b.oriented_studs is not None:
                cost+=len(a.oriented_studs)*(len(b.oriented_studs)+len(b.underside)+2*len(b.body_envelopes)+len(b.pins))
                cost+=len(b.oriented_studs)*(len(a.underside)+2*len(a.body_envelopes)+len(a.pins))
            if pair_tests+cost>limits.pair_tests:
                limited="pair_tests"; break
            pair_tests+=cost
            match=seat.match if seat is not None else match_pair(b,a)
            body_depths=depths((a.body_min,a.body_max),(b.body_min,b.body_max))
            # Only independently source-checked piecewise envelopes can
            # refine the body test; broad phase and all budgets unchanged.
            if a.wheel_pose is not None or b.wheel_pose is not None:
                overlaps=[depths(solid(a),solid(b))]
            else:
                overlaps=[depths(ab,bb) for ab in a.body_envelopes for bb in b.body_envelopes
                          if seat is None or not seat.permits(ab,bb)]
            hits=[d for d in overlaps if all(v>TOL for v in d)]
            # The oriented representation shares the same broad phase, body
            # collision, budgets and component graph. Only the exact matched
            # stud may enter one verified receiver slab; every other stud
            # and every stud/stud overlap remains a collision.
            if a.oriented_studs is not None and b.oriented_studs is not None:
                for owner,supplier,receiver in ((0,b,a),(1,a,b)):
                    for stud in supplier.oriented_studs:
                        box=(stud.low,stud.high)
                        touched=[r for r in receiver.body_envelopes if boxes_overlap(box,r)]
                        exempt=(seat is None and match.status=="matched" and match.stud_owner==owner
                                and stud.anchor in match.centres and stud_seated(stud,receiver,touched))
                        if not exempt:
                            hits.extend(depths(box,r) for r in touched)
                for sa in a.oriented_studs:
                    for sb in b.oriented_studs:
                        if boxes_overlap((sa.low,sa.high),(sb.low,sb.high)):
                            hits.append(depths((sa.low,sa.high),(sb.low,sb.high)))
            # A receiver retains its entire source body, including every
            # unverified protrusion. Check each standard stud individually;
            # only the exact independently verified seat may admit that stud.
            for owner,lower,upper in ((0,b,a),(1,a,b)):
                if upper.oriented_studs is not None or not upper.receiver_only: continue
                for centre in lower.top:
                    box=stud_box(centre)
                    exempt=(match.status=="matched" and match.kind=="standard_stud_seating"
                            and match.stud_owner==owner and centre in match.centres)
                    if not exempt:
                        for envelope in upper.body_envelopes:
                            d=depths(box,envelope)
                            if all(v>TOL for v in d): hits.append(d)
            # Only the exact oriented matching pin may enter its own wheel.
            for owner,holder,other in ((0,b,a),(1,a,b)):
                for pin in holder.pins:
                    exempt=(match.status=="matched" and match.kind=="wheel_pin_seating"
                            and match.stud_owner==owner and match.centres==(pin.anchor,))
                    if not exempt:
                        d=depths((pin.low,pin.high),solid(other))
                        if all(v>TOL for v in d): hits.append(d)
                    for stud in other.oriented_studs or ():
                        d=depths((pin.low,pin.high),(stud.low,stud.high))
                        if all(v>TOL for v in d): hits.append(d)
            for ap in a.pins:
                for bp in b.pins:
                    d=depths((ap.low,ap.high),(bp.low,bp.high))
                    if all(v>TOL for v in d): hits.append(d)
            if seat is not None:
                occupancy_cost=sum(len(occupied.get(k[0],())) for k in seat.keys)
                if pair_tests+occupancy_cost>limits.pair_tests:
                    limited="pair_tests"; break
                pair_tests+=occupancy_cost
                if mechanics.conflicts(seat.keys,occupied):
                    collisions.append({"a":path(j),"b":path(i),"reason":"occupied_mechanical_seat"})
                    continue
            if hits:
                collisions.append({"a":path(j),"b":path(i),"overlap_ldu":list(hits[0])})
                continue
            if match.status=="matched":
                if seat is not None:
                    for key in seat.keys: occupied[key[0]].add(key)
                edges.append({"a":path(j),"b":path(i),"type":match.kind,
                              ("mechanical_owner" if seat is not None else "pin_owner" if match.kind=="wheel_pin_seating" else "stud_owner"):path(j if match.stud_owner==0 else i),
                              "centres_ldu":[list(p) for p in match.centres]})
                union(j,i)
            elif match.status=="unsupported" or (
                a.top and b.top and body_depths[0]>TOL and body_depths[2]>TOL and
                min(a.body_max[1],b.body_max[1])-max(a.body_min[1]-4,b.body_min[1]-4)>TOL
            ):
                uncertain.append({"a":path(j),"b":path(i),"reason":"unverified_seating_or_lattice"})
        if limited: break
        for key in keys: buckets[key].append(i)
    groups=defaultdict(list)
    for i in range(len(nodes)): groups[find(i)].append(path(i))
    components=sorted(groups.values()) if not limited else None
    partial=bool(unknown or uncertain or limited)
    connectivity="partial" if partial else "passed" if len(components)==1 else "failed"
    geometry="failed" if collisions else "partial" if partial else "passed"
    findings=[{"code":"BV091","severity":"warning","path":path(i),
               "message":"Unsupported part or orientation"} for i in unknown]
    findings.extend({"code":"BV092","severity":"warning",**p} for p in uncertain)
    if limited: findings.append({"code":"BV093","severity":"warning","budget":limited})
    if connectivity=="failed":
        findings.append({"code":"BV101","severity":"error","component_count":len(components),
                         "message":"Disconnected within verified standard-stud and fixed wheel-pin scope"})
    findings.extend({"code":"BV201","severity":"error",**p,
                     "message":"Overlapping conservative profiled bodies or unmatched wheel pins"} for p in collisions)
    return {
        "result":"fail" if "failed" in (connectivity,geometry) else "partial" if partial else "pass",
        "checks":{"connectivity":connectivity,"assembly_geometry":geometry,
                  "sequence_connectivity":"not_checked","stability":"not_checked"},
        "profile_version":PROFILE_VERSION,
        "scope":"offline nominal mechanical seat and stud graph replay; not runtime approval" if research_mechanics is not None else "source-bound nominal mechanical seats and oriented studs; conservative envelopes only" if mechanics is not None else "offline oriented stud/body/occupancy evaluation; no mechanical scope or production approval" if research_suppliers is not None else "source-bound oriented stud/body/occupancy and fixed wheel-pin assembly; conservative envelopes only" if oriented else "upright nominal standard-stud seating (including scoped multilevel bottom receivers) and one fixed wheel-pin assembly; conservative envelopes only",
        "nodes":[{"path":path(i),"part_id":p.part_id,"position_ldu":list(p.pose.position),
                  "rotation":list(p.pose.rotation),"profile_supported":profiles[i] is not None}
                 for i,p in enumerate(originals)],
        "edges":edges,"components":components,
        "isolated_in_verified_graph":[g[0] for g in components if len(g)==1] if components is not None else None,
        "unknown_parts":[path(i) for i in unknown],"uncertain_pairs":uncertain,
        "body_overlaps":collisions,"findings":findings,
        "statistics":{"expanded_parts":len(nodes),"profiled_parts":len(nodes)-len(unknown),
                      "verified_edges":len(edges),"component_count":len(components) if components is not None else None,
                      "pair_tests":pair_tests,"bucket_visits":bucket_visits,"complete":not bool(limited)}
    }
