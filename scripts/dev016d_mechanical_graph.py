#!/usr/bin/env python3
"""D3B explicit offline replay in the existing assembly graph.

Only archived strict C3A/C3B pairs, exact nominal relative pose, whole
source bounds, and a single axial slab. This is conservative nominal
surface evidence, not a solid collision/retention or production proof.
"""
import argparse
from dataclasses import dataclass
from collections import defaultdict, Counter
from pathlib import Path
from math import sqrt
import json
from zipfile import ZipFile

from assembly_graph import PhysicalPart, Limits, analyze
from connection_profiles import (ACTIVE_PART_IDS, WHEEL_PARTS, Match, Pose,
    PlacedProfile, TOL, box_at, cardinal, intersection, apply, near)
from dev016d_mechanical_seats import (PINS, CATALOG, SHADOW, C1, nominal_seat,
    pose_of, add, scale, transpose, rotations, rotate_at_opening)
from dev016c_wheel_family import axis_frame
from dev016a_normalize import digest
from dev016a_baseline import require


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


class MechanicalReplay:
    def __init__(self,archive):
        self.pairs=defaultdict(list)
        self.conditional=[]
        self.interfaces={}
        boxes=defaultdict(list)
        self.males=set()
        self.holes=set()
        with ZipFile(archive) as z:
            for family,(name,pin,count) in PINS.items():
                d=json.loads(z.read('full/'+name+'-evidence.json'))
                require(digest(d)==pin,'archive digest drift')
                require((d['catalog_fingerprint'],d['shadow_commit'],d['c1_record_sha256'])==(CATALOG,SHADOW,C1),'source drift')
                require(len(d['pairs'])==count,'pair count drift')
                males=d['pins' if family=='pin' else 'axles']; holes=d['holes']
                self.interfaces[family]=(males,holes)
                for ident,profiles in males.items():
                    for m in profiles:
                        if family=='pin':
                            box=frame_box(m['anchor'],m['outward'],m['bounds'])
                        else:
                            l=m['length']/2
                            box=frame_box(m['center'],m['outward'],((-6,-l,-6),(6,l,6)))
                        boxes[ident].append(box)
                    self.males.add(ident)
                for ident,profiles in holes.items():
                    for h in profiles:
                        boxes[ident].append(frame_box(h['opening'],h['insertion_axis'],h['bounds']))
                    self.holes.add(ident)
                self.conditional.extend((row['pin'],row['hole'],row) for row in d.get('conditional_friction_pairs',[]))
                mi,hi=('pin_half_index','hole_end_index') if family=='pin' else ('axle_interface_index','hole_interface_index')
                for row in d['pairs']:
                    m,h=row[family],row['hole']
                    self.pairs[m,h].append((family,males[m][row[mi]],holes[h][row[hi]],row))
        self.boxes={k:rows[0] for k,rows in boxes.items() if all(same_box(rows[0],x) for x in rows)}
        # Any ambiguous role, existing mechanical fixture, inconsistent source
        # bounds, or pure male with active stud geometry stays unsupported.
        excluded=(self.males&self.holes)|(self.males&ACTIVE_PART_IDS)|WHEEL_PARTS
        self.boxes={k:b for k,b in self.boxes.items() if k not in excluded}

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
                keys=nominal_seat(family,m,h,male.pose,hole.pose,male.path,hole.path)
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


def node(path,ident,pose=Pose()):
    return PhysicalPart((path,),ident,pose)


def replay(archive):
    ctx=MechanicalReplay(archive); counts=Counter(); admitted=[]; rejected=Counter()
    for (mid,hid),rows in sorted(ctx.pairs.items()):
        for family,m,h,row in rows:
            a=node('a',mid); b=node('b',hid,pose_of(row,family))
            r=analyze([a,b],research_mechanics=ctx)
            if r['result']!='pass':
                counts[family+'_rejected']+=1
                rejected[(family,','.join(sorted(f['code'] for f in r['findings'])))]+=1
                continue
            require(len(r['edges'])==1 and r['edges'][0]['type']=='nominal_'+family+'_seat','unexpected edge')
            counts[family+'_accepted']+=1;admitted.append((a,b,family))
            # Apply a representative non-yaw proper rigid world transform to
            # every admitted pair; D3A already replays all 24 interface poses.
            world=Pose((17,-33,41),(1,0,0,0,0,-1,0,1,0))
            require(analyze([node('a',mid,world.compose(a.pose)),node('b',hid,world.compose(b.pose))],research_mechanics=ctx)['result']=='pass','rotated graph failed')
            counts['positive_rotated']+=1
            # No exemption for a gap, lateral shift or duplicate occupancy.
            axis=apply(b.pose.rotation,h['insertion_axis']); lateral=axis_frame(axis)[0]
            q=sqrt(.5)
            for p in (Pose(add(b.pose.position,scale(axis,4)),b.pose.rotation),Pose(add(b.pose.position,lateral),b.pose.rotation),rotate_at_opening(b.pose,h,(1,0,0,0,0,-1,0,1,0)),rotate_at_opening(b.pose,h,(q,0,q,0,1,0,-q,0,q))):
                require(analyze([a,node('b',hid,p)],research_mechanics=ctx)['result']!='pass','wrong seat passed')
                counts['negative_pose']+=1
            require(analyze([a,b,node('c',mid)],research_mechanics=ctx)['result']!='pass','duplicate male passed')
            counts['negative_duplicate']+=1
    for mid,hid,row in ctx.conditional:
        r=analyze([node('a',mid),node('b',hid,pose_of(row,'pin'))],research_mechanics=ctx)
        require(r['result']!='pass' and not any(e['type'].startswith('nominal_') for e in r['edges']),'conditional friction admitted')
        counts['conditional_friction_rejected']+=1
    require(admitted,'no admitted mechanical graph cases')
    # The same archive pair cannot be admitted by the default runtime graph.
    a,b,_=admitted[0];require(analyze([a,b])['result']!='pass','offline profile leaked into runtime')
    require(analyze([a,b],Limits(pair_tests=0),research_mechanics=ctx)['result']!='pass','budget bypass')
    # Search for a positive actual mixed graph using existing active studs.
    from connection_profiles import place_runtime
    mixed=[]
    for a,b,family in admitted:
        if family in {x['family'] for x in mixed} or b.part_id not in ACTIVE_PART_IDS: continue
        p=place_runtime(b.part_id,b.pose,True)
        if p is None: continue
        for stud in p.oriented_studs or ():
            # 3070b has a single centered receiver at (0,8,0).
            # Match the actual outward direction in any cardinal frame.
            for rot in rotations():
                if apply(rot,(0,-1,0))!=stud.outward: continue
                tile=node('c','3070b.dat',Pose(add(stud.anchor,scale(apply(rot,(0,8,0)),-1)),rot))
                r=analyze([a,b,tile],research_mechanics=ctx)
                if r['result']=='pass' and {e['type'] for e in r['edges']}=={'nominal_'+family+'_seat','standard_stud_seating'}:
                    mixed.append({'family':family,'parts':[{'part':n.part_id,'position':n.pose.position,'rotation':n.pose.rotation} for n in (a,b,tile)]})
                    gap=Pose(add(tile.pose.position,scale(stud.outward,8)),rot)
                    require(analyze([a,b,node('c',tile.part_id,gap)],research_mechanics=ctx)['result']!='pass','mixed gap passed')
                    break
            if family in {x['family'] for x in mixed}: break
        if len(mixed)==2: break
    require(len(mixed)==2,'both mixed family witnesses required')
    return {'scope':'offline_nominal_mechanical_stud_graph_not_runtime','counts':dict(counts),'rejected_findings':{f+':'+c:n for (f,c),n in rejected.items()},'mixed_examples':mixed,'production_profiles_added':0}


def selftest():
    # Synthetic proof injection exercises the existing graph hook without
    # downloading or rebuilding the full catalogue in ordinary CI.
    from dev016c_technic_pins import witness
    m={'anchor':(0,0,0),'outward':(0,1,0),'bands':{'collar':{'max_radius':8},'shaft':{'max_radius':6},'lip':{'max_radius':6.5}}}
    h={'opening':(0,0,0),'insertion_axis':(0,1,0),'bands':{'collar':{'min_radius':8},'shaft':{'min_radius':6},'lip':{'min_radius':8}}}
    ctx=MechanicalReplay.__new__(MechanicalReplay)
    male,hole='replay-pin.dat','replay-hole.dat'
    ctx.males={male};ctx.holes={hole};ctx.boxes={male:((-8,-20,-8),(8,20,8)),hole:((-10,0,-10),(10,20,10))}
    ctx.pairs={(male,hole):[('pin',m,h,witness(m,h))]}
    a,b=node('a',male),node('b',hole,pose_of(witness(m,h),'pin'))
    def graph(*nodes,limits=Limits()): return analyze(nodes,limits,research_mechanics=ctx)
    r=graph(a,b);require(r['result']=='pass' and r['edges'][0]['type']=='nominal_pin_seat','exact seat')
    seat=ctx.seat(a,b,ctx.place(a,None),ctx.place(b,None))
    require(seat.permits(ctx.boxes[male],ctx.boxes[hole]),'valid axial interval')
    require(not seat.permits(ctx.boxes[male],((-10,-4,-10),(10,20,10))),'extra overlap outside seat')
    require(graph(a,node('b',hole,Pose((0,4,0))))['result']!='pass','gap')
    require(graph(a,b,node('c',male))['result']!='pass','duplicate male')
    require(graph(a,b,node('c','3001.dat',Pose((0,-20,0))))['result']!='pass','unrelated body collision')
    require(graph(a,b,limits=Limits(pair_tests=0))['result']!='pass','pair budget')
    require(analyze([a,b])['result']!='pass','default isolation')
    print('DEV016D3B mechanical/stud graph unit tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path);p.add_argument('--output',type=Path)
    args=p.parse_args();selftest()
    if args.archive:
        result=replay(args.archive); text=json.dumps(result,sort_keys=True,indent=2)+'\n'
        if args.output: args.output.write_text(text)
        print(text,end='')
