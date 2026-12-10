"""Bounded nominal standard-stud connectivity (DEV-014B)."""
from dataclasses import dataclass
from collections import defaultdict
from itertools import product
from math import floor
from connection_profiles import Pose, TOL, PROFILE_VERSION, PROFILES, place, match_pair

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

def analyze(parts,limits=Limits(),*,profiles=PROFILES):
    """Pure graph over expanded parts; only verified upright profiles."""
    if len(parts)>limits.parts:
        raise BudgetExceeded("parts")
    nodes=sorted(parts,key=lambda p:p.path)
    if not nodes or len({p.path for p in nodes})!=len(nodes):
        raise ValueError("Empty assembly or duplicate physical path")
    for p in nodes:
        check_position(p.pose,limits)
    profiles=[place(p.part_id,p.pose,profiles=profiles) for p in nodes]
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
    def cells(p):
        # Include protruding studs to identify ambiguous shallow engagement.
        low=(p.body_min[0]-TOL,p.body_min[1]-4-TOL,p.body_min[2]-TOL)
        high=tuple(v+TOL for v in p.body_max)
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
            if pair_tests>=limits.pair_tests:
                limited="pair_tests"; break
            pair_tests+=1
            b=profiles[j]
            depths=tuple(min(a.body_max[k],b.body_max[k])-max(a.body_min[k],b.body_min[k]) for k in range(3))
            if all(d>TOL for d in depths):
                collisions.append({"a":path(j),"b":path(i),"overlap_ldu":list(depths)})
                continue
            match=match_pair(b,a)
            if match.status=="matched":
                edges.append({"a":path(j),"b":path(i),"type":"standard_stud_seating",
                              "stud_owner":path(j if match.stud_owner==0 else i),
                              "centres_ldu":[list(p) for p in match.centres]})
                union(j,i)
            elif match.status=="unsupported" or (
                depths[0]>TOL and depths[2]>TOL and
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
                         "message":"Disconnected within verified upright standard-stud scope"})
    findings.extend({"code":"BV201","severity":"error",**p,
                     "message":"Overlapping nominal upright profiled bodies"} for p in collisions)
    return {
        "result":"fail" if "failed" in (connectivity,geometry) else "partial" if partial else "pass",
        "checks":{"connectivity":connectivity,"assembly_geometry":geometry,
                  "sequence_connectivity":"not_checked","stability":"not_checked"},
        "profile_version":PROFILE_VERSION,
        "scope":"upright nominal standard-stud seating and rectangular body envelopes only",
        "nodes":[{"path":path(i),"part_id":p.part_id,"position_ldu":list(p.pose.position),
                  "rotation":list(p.pose.rotation),"profile_supported":profiles[i] is not None}
                 for i,p in enumerate(nodes)],
        "edges":edges,"components":components,
        "isolated_in_verified_graph":[g[0] for g in components if len(g)==1] if components is not None else None,
        "unknown_parts":[path(i) for i in unknown],"uncertain_pairs":uncertain,
        "body_overlaps":collisions,"findings":findings,
        "statistics":{"expanded_parts":len(nodes),"profiled_parts":len(nodes)-len(unknown),
                      "verified_edges":len(edges),"component_count":len(components) if components is not None else None,
                      "pair_tests":pair_tests,"bucket_visits":bucket_visits,"complete":not bool(limited)}
    }
