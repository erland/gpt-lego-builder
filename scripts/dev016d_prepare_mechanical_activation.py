#!/usr/bin/env python3
"""Prepare the exact D3B-approved mechanical subset; no production activation.

Reuses the source-bound archived C5 records and D3B graph and simultaneous
acceptance, then replays the compact index through the identical graph.
"""
import argparse
from collections import defaultdict, Counter
from hashlib import sha256
import json
from pathlib import Path
from assembly_graph import analyze
from connection_profiles import ACTIVE_PART_IDS, Pose, place_runtime, apply
from mechanical_profiles import MechanicalProfiles, pose_of, seat_keys, add, scale, axis_frame
from dev016d_mechanical_graph import MechanicalReplay, node
from dev016d_mechanical_acceptance import simultaneous
from dev016d_mechanical_seats import PINS, CATALOG, SHADOW, C1, rotate_at_opening
from math import sqrt
from dev016a_baseline import require


def compact(archive):
    ctx=MechanicalReplay(archive)
    selected=[]; rejected=[]
    for (mid,hid),rows in sorted(ctx.pairs.items()):
        for f,m,h,w in rows:
            graph=analyze([node('a',mid),node('b',hid,pose_of(w,f))],research_mechanics=ctx)
            if graph['result']=='pass':
                require(len(graph['edges'])==1 and graph['edges'][0]['type']=='nominal_'+f+'_seat','unexpected archived edge')
                selected.append((f,mid,hid,m,h,w))
            else: rejected.append((f,mid,hid,w))
    require(len(selected)==1329 and len(rejected)==39,'D3B graph acceptance drift')
    alternates=[]; models=[]
    def collect(row,positive,negatives):
        alternates.append(row);models.append((positive,negatives))
    sim=simultaneous(archive,collect)
    require(len(alternates)==450,'D3B simultaneous acceptance drift')
    ids={ident for _,mid,hid,_,_,_ in selected for ident in (mid,hid)}
    require(all(mid in ids and hid in ids for _,mid,hid,_,_,_ in alternates),'unexpected alternative part')
    male={};hole={};pairs=[];poses=set()
    def intern(table,ident,value):
        rows=table.setdefault(ident,[])
        if value not in rows: rows.append(value)
        return rows.index(value)
    for f,mid,hid,m,h,w in selected+alternates:
        mp={k:m[k] for k in (('anchor','outward') if f=='pin' else ('center','outward','length'))}
        hp={k:h[k] for k in ('opening','insertion_axis')};hp['length']=20 if f=='pin' else h['length']
        p=pose_of(w,f); key=(mid,hid,p.position,p.rotation)
        if key in poses: continue
        poses.add(key)
        pairs.append([mid,hid,f,intern(male,mid,mp),intern(hole,hid,hp)])
    index={'format':'nominal-mechanical-seats-v1','catalog_fingerprint':CATALOG,'shadow_commit':SHADOW,'c1_record_sha256':C1,
           'source_record_sha256':{k:v[1] for k,v in PINS.items()},'boxes':{k:ctx.boxes[k] for k in sorted(ids)},
           'male_interfaces':male,'hole_interfaces':hole,'pairs':pairs}
    # Serialize before testing: use exactly the representation consumed at runtime.
    raw=json.dumps(index,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    prepared=MechanicalProfiles(json.loads(raw))
    counts=Counter()
    for f,mid,hid,m,h,w in selected+alternates:
        a=node('a',mid);b=node('b',hid,pose_of(w,f))
        r=analyze([a,b],research_mechanics=prepared)
        require(r['result']=='pass' and len(r['edges'])==1 and r['edges'][0]['type']=='nominal_'+f+'_seat','compact index lost source seat')
        seat=prepared.seat(a,b,prepared.place(a,None),prepared.place(b,place_runtime(hid,b.pose,True)))
        require(seat is not None and seat.keys==seat_keys(f,m,h,a.path,b.path),'compact occupancy drift')
        counts[f+'_positive']+=1
        # All stored variants must still reject unrelated duplicate bodies.
        require(analyze([a,b,node('c',mid)],research_mechanics=prepared)['result']!='pass','duplicate male admitted')
        counts['duplicate_rejected']+=1
        axis=apply(b.pose.rotation,h['insertion_axis']); lateral=axis_frame(axis)[0]; q=sqrt(.5)
        for p in (Pose(add(b.pose.position,scale(axis,4)),b.pose.rotation),Pose(add(b.pose.position,lateral),b.pose.rotation),rotate_at_opening(b.pose,h,(1,0,0,0,0,-1,0,1,0)),rotate_at_opening(b.pose,h,(q,0,q,0,1,0,-q,0,q))):
            require(analyze([a,node('b',hid,p)],research_mechanics=prepared)['result']!='pass','invalid pose admitted')
            counts['negative_pose']+=1
    for f,mid,hid,w in rejected:
        require(analyze([node('a',mid),node('b',hid,pose_of(w,f))],research_mechanics=prepared)['result']!='pass','rejected pair admitted')
        counts['prior_rejected']+=1
    for mid,hid,w in ctx.conditional:
        r=analyze([node('a',mid),node('b',hid,pose_of(w,'pin'))],research_mechanics=prepared)
        require(r['result']!='pass' and not any(e['type'].startswith('nominal_') for e in r['edges']),'conditional friction admitted')
        counts['friction_rejected']+=1
    for positive,negatives in models:
        require(analyze(positive,research_mechanics=prepared)['result']=='pass','simultaneous model lost')
        counts['simultaneous_positive']+=1
        for nodes in negatives:
            require(analyze(nodes,research_mechanics=prepared)['result']!='pass','simultaneous negative admitted')
            counts['simultaneous_negative']+=1
    summary={'scope':'prepared_not_active','index_sha256':sha256(raw).hexdigest(),'index_bytes':len(raw),
             'source_pairs':len(selected),'alternative_witnesses':len(alternates),'exact_pose_rows':len(pairs),
             'mechanical_ids':len(ids),'new_ids':len(ids-ACTIVE_PART_IDS),'existing_upgrades':len(ids&ACTIVE_PART_IDS),
             'candidate_union':len(ids|ACTIVE_PART_IDS),'checks':dict(counts),'production_activation':False}
    return raw,summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw,report=compact(a.archive)
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'verified-mechanical-seats.json').write_bytes(raw)
    (a.output/'d3c-preparation.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('DEV016D3C_PREPARED '+json.dumps(report,sort_keys=True))
