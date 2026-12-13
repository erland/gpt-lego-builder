#!/usr/bin/env python3
"""D3B acceptance: reuse the archived proof interfaces in simultaneous graphs.

No production activation. Optional raw source re-expansion rechecks the
exact selected interfaces, not the catalogue or a new candidate search.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from assembly_graph import analyze
from connection_profiles import Pose, apply, multiply, TOL, ACTIVE_PART_IDS
from dev016d_mechanical_graph import (MechanicalReplay, node, same_box,
    spans_conflict, contains, Seat, frame_box, pose_of, add, scale, transpose)
from dev016d_mechanical_seats import seat_keys, nominal_seat, PINS, C1
from dev016c_technic_pins import witness as pin_witness, pin_half, hole_end
from dev016c_technic_axles import pair_witness as axle_witness, axle_proof, hole_proof
from dev016a_normalize import digest
from dev016a_baseline import require
from audit_shadow_sources import members, sha
from dev016b_bottom_seats import source_faces


def inverse(p):
    r=transpose(p.rotation)
    return Pose(scale(apply(r,p.position),-1),r)


def model(nodes):
    return [{'part':n.part_id,'position':n.pose.position,'rotation':n.pose.rotation} for n in nodes]


def check_source(ctx, archive, geometry):
    """Re-expand original source surfaces for every qualified interface.

    This re-executes the original independent nominal surface proof, using
    the exact archived local frames. It does NOT prove general solid fit.
    """
    with ZipFile(archive) as z:
        c1=json.loads(z.read('full/mechanical-wheel-evidence.json'))
    require(digest(c1)==C1,'C1 digest mismatch')
    require(sha(geometry)==c1['f4_reference_source_evidence']['geometry_sha256'],'geometry archive drift')
    by_id={}
    for family,(males,holes) in ctx.interfaces.items():
        for role,rows in (('male',males),('hole',holes)):
            for ident,proofs in rows.items():
                by_id.setdefault(ident,[]).extend((family,role,p) for p in proofs)
    counts=Counter()
    with ZipFile(geometry) as z:
        names=members(z,'ldraw/',2*1024*1024*1024)
        for ident,items in sorted(by_id.items()):
            faces,hashes=source_faces(z,names,ident)
            raw=z.read(names['parts/'+ident])
            for family,role,p in items:
                require(hashes==p['geometry_hashes'],'source dependency drift: '+ident)
                if family=='pin':
                    if role=='male':
                        proof,_=pin_half(faces,p['anchor'],tuple(p['outward']))
                    else:
                        axis=tuple(p['insertion_axis'])
                        proof,_=hole_end(faces,add(p['opening'],scale(axis,10)),axis)
                    if proof is not None: proof={**proof,'geometry_hashes':hashes}
                elif role=='male':
                    f={'sections':[('axle',6,p['length'],False)],'position':p['center']}
                    proof,_=axle_proof(faces,raw,hashes,f,tuple(p['outward']))
                else:
                    proof,_=hole_proof(faces,hashes,p['opening'],tuple(p['insertion_axis']),p['length'])
                require(proof is not None and json.loads(json.dumps(proof))==p,'source surface proof drift: '+ident)
                counts[family+'_'+role]+=1
            counts['exact_ids']+=1
    return {'source_archive_sha256':sha(geometry),'counts':dict(counts),'scope':'reexpanded_nominal_surfaces_not_full_solid_fit'}


def alternate(ctx,family,mid,hid,condition):
    """Enumerate already proven individual interfaces only for offline tests.

    Reuse the same family witness rule. No new extraction or ID allowlist.
    """
    males,holes=ctx.interfaces[family]
    fn=pin_witness if family=='pin' else axle_witness
    for m in males[mid]:
        for h in holes[hid]:
            if not condition(m,h): continue
            w=fn(m,h)
            if w is not None:
                yield m,h,w


def add_alternate(ctx,mid,hid,family,m,h,w):
    rows=ctx.pairs[mid,hid]
    pose=pose_of(w,family)
    if any(f==family and pose_of(row,f)==pose for f,_,_,row in rows): return False
    rows.append((family,m,h,w))
    return True


def simultaneous(archive,collect=None):
    ctx=MechanicalReplay(archive)
    counts=Counter(); examples=[]
    for (mid,hid),rows in sorted(ctx.pairs.items()):
        family,m,h,row=rows[0]
        a=node('a',mid); b=node('b',hid,pose_of(row,family))
        if analyze([a,b],research_mechanics=ctx)['result']!='pass': continue
        keys=seat_keys(family,m,h,a.path,b.path)
        # Two opposite pin halves can be used, but the same physical half
        # cannot. Axles deliberately retain whole-male occupancy.
        if family=='pin':
            for m2,h2,w in alternate(ctx,family,mid,hid,lambda mm,hh: tuple(mm['outward'])==scale(m['outward'],-1) and hh==h):
                if not add_alternate(ctx,mid,hid,family,m2,h2,w): continue
                try:
                    c=node('c',hid,pose_of(w,family)); r=analyze([a,b,c],research_mechanics=ctx)
                    counts['opposite_pin_half_attempts']+=1
                    if r['result']=='pass':
                        require(len(r['edges'])==2 and all(e['type']=='nominal_pin_seat' for e in r['edges']),'unexpected simultaneous pin edges')
                        counts['opposite_pin_half_positive']+=1
                        require(analyze([a,b,c,node('d',hid,b.pose)],research_mechanics=ctx)['result']!='pass','duplicate receiver admitted')
                        require(analyze([a,b,node('c',hid,Pose(add(c.pose.position,scale(m2['outward'],4)),c.pose.rotation))],research_mechanics=ctx)['result']!='pass','gap on opposite seat admitted')
                        counts['opposite_pin_half_negative']+=2
                        if collect is not None:
                            collect((family,mid,hid,m2,h2,w),[a,b,c],[[a,b,c,node('d',hid,b.pose)],[a,b,node('c',hid,Pose(add(c.pose.position,scale(m2['outward'],4)),c.pose.rotation))]])
                        if not any(x['kind']=='opposite_pin_halves' for x in examples): examples.append({'kind':'opposite_pin_halves','parts':model([a,b,c])})
                    else: counts['opposite_pin_half_rejected']+=1
                finally: rows.pop()
                break
        # Actual reverse entry into the same through-hole: both exact
        # interface witnesses exist, but the assembly must reject reuse.
        if not counts['reverse_'+family+'_occupied']:
            length=20 if family=='pin' else h['length']
            end=add(h['opening'],scale(h['insertion_axis'],length))
            for m2,h2,w in alternate(ctx,family,mid,hid,lambda mm,hh: tuple(hh['opening'])==end and tuple(hh['insertion_axis'])==scale(h['insertion_axis'],-1)):
                if not add_alternate(ctx,mid,hid,family,m2,h2,w): continue
                try:
                    c=node('c',mid,b.pose.compose(inverse(pose_of(w,family))))
                    r=analyze([a,b,c],research_mechanics=ctx)
                    require(r['result']=='fail' and any(x.get('reason')=='occupied_mechanical_seat' for x in r['body_overlaps']),'reverse entry did not report occupied seat')
                    counts['reverse_'+family+'_occupied']+=1
                finally: rows.pop()
                break
        # Distinct hole spans of a single receiver, with independent males.
        # Try one alternative per distinct receiver/family. Keep positives
        # only if the existing graph also clears every unrelated body pair.
        if any(x['kind']=='distinct_'+family+'_holes' for x in examples): continue
        def distinct(mm,hh):
            return not any(spans_conflict(x,y) for x in keys if x[0]==b.path for y in seat_keys(family,mm,hh,('c',),b.path) if y[0]==b.path)
        for m2,h2,w in alternate(ctx,family,mid,hid,distinct):
            if not add_alternate(ctx,mid,hid,family,m2,h2,w): continue
            try:
                c=node('c',mid,b.pose.compose(inverse(pose_of(w,family))))
                r=analyze([a,b,c],research_mechanics=ctx);counts['distinct_'+family+'_attempts']+=1
                if r['result']=='pass':
                    require(len(r['edges'])==2 and all(e['type']=='nominal_'+family+'_seat' for e in r['edges']),'unexpected distinct hole edges')
                    counts['distinct_'+family+'_positive']+=1
                    require(analyze([a,b,c,node('d',mid,c.pose)],research_mechanics=ctx)['result']!='pass','duplicate male admitted')
                    counts['distinct_'+family+'_negative']+=1
                    if collect is not None: collect((family,mid,hid,m2,h2,w),[a,b,c],[[a,b,c,node('d',mid,c.pose)]])
                    examples.append({'kind':'distinct_'+family+'_holes','parts':model([a,b,c])});break
                counts['distinct_'+family+'_rejected']+=1
            finally: rows.pop()
    require(counts['opposite_pin_half_positive']==448,'opposite pin half witness drift')
    for family in ('pin','axle'):
        require(counts['distinct_'+family+'_positive']==1 and counts['reverse_'+family+'_occupied']==1,'distinct/reverse seat regression: '+family)
    return {'counts':dict(counts),'examples':examples,'scope':'offline_simultaneous_nominal_seats_not_runtime'}


def selftest():
    from dev016d_mechanical_seats import segment
    def k(a,b,i='p'): return segment(i,a,b)
    a=k((0,0,0),(0,20,0))
    assert spans_conflict(a,k((0,10,0),(0,30,0)))
    assert spans_conflict(a,k((0,20,0),(0,0,0)))
    assert not spans_conflict(a,k((0,20,0),(0,40,0)))
    assert spans_conflict(a,k((-10,10,0),(10,10,0)))
    assert not spans_conflict(a,k((1,0,0),(1,20,0)))
    assert not spans_conflict(a,k((0,0,0),(0,20,0),'q'))
    print('DEV016D3B overlapping occupancy tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path);p.add_argument('--geometry',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();selftest()
    if a.geometry and not a.archive: p.error('--geometry requires --archive')
    if a.archive:
        result=simultaneous(a.archive)
        if a.geometry: result['source_reexpansion']=check_source(MechanicalReplay(a.archive),a.archive,a.geometry)
        text=json.dumps(result,sort_keys=True,indent=2)+'\n'
        if a.output: a.output.write_text(text)
        print(text,end='')
