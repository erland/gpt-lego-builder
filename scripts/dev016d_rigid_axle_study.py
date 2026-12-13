#!/usr/bin/env python3
"""D5B offline rigid cross-axle study; no new runtime profiles.

Retain C3B metadata and receiver gates. An alternate male proof requires a
closed connected source mesh, full triangle containment in the existing cross,
unchanged section samples and continuous eight-ray bearing over a centered
engagement interval. No new nominal clearance or elastic allowance.
"""
import argparse
from collections import Counter, defaultdict
import json
from math import sqrt
from pathlib import Path
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from assembly_graph import analyze
from connection_profiles import SCOPED_STUD_IDS, Pose, apply, verified_aliases
from mechanical_profiles import MechanicalProfiles, runtime_context, frame_box, same_box, pose_of, add, scale, axis_frame
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same, EPS, clip_polygon
from dev016b_stud_compiler import feature_record, xyz
from dev016c_technic_axles import (SLOPE, axle_interface, axle_proof, hole_proof,
    pair_witness, section_signature, local_faces, bounds)
from dev016d_complex_receivers import weights
from dev016d_mechanical_graph import node
from dev016d_mechanical_seats import rotate_at_opening
from dev016d_multilevel_seats import GEOMETRY_SHA
from dev016d_weighted_mechanical_gaps import classify, C1, AXLES, SNAPSHOT
from dev016c_wheel_family import MECHANICAL

ROOT=Path(__file__).resolve().parents[1]
SCOPE='c4b48f377d700dc7802b9611293f28c8d87706dbaec3e466b9f02c8c17a56956'


def scope_from_archive(archive):
    with ZipFile(archive) as z:
        c1=json.loads(z.read('full/mechanical-wheel-evidence.json'))
        axles=json.loads(z.read('full/technic-axle-evidence.json'))
    require(digest(c1)==C1 and digest(axles)==AXLES and axles['c1_record_sha256']==C1,'archive provenance drift')
    active=set(SCOPED_STUD_IDS)|set(verified_aliases())|set(runtime_context().boxes)
    targets={role:sorted(k for k,v in c1['records'].items() if k not in active and classify(v)==family)
             for role,family in (('male','rigid_single_section_axle'),('female','keyed_receiver'))}
    scope={'c1_record_sha256':C1,'targets':targets,'controls':{'male':sorted(axles['axles']),'female':sorted(axles['holes'])}}
    require(digest(scope)==SCOPE,'archived catalogue partition drift')
    return scope


def arm(swap=False):
    p=[(0,1,2+EPS),(0,-1,2+EPS)]+[(s,t*SLOPE,6+EPS) for s in (-1,1) for t in (-1,1)]
    return [((b,0,a) if swap else (a,0,b),lim) for a,b,lim in p]


def contained(faces):
    # Subtract one convex arm, then test each remaining polygon in the
    # other. Vertex-only tests miss triangles bridging the concave corners.
    a,b=arm(),arm(True)
    for tri in faces:
        poly=list(tri)
        for n,lim in a:
            if any(sum(x*y for x,y in zip(n,p))>lim+1e-9 for p in poly):
                out=clip_polygon(poly,tuple(-v for v in n),-lim)
                if any(sum(x*y for x,y in zip(m,p))>cap+1e-9 for p in out for m,cap in b):
                    return False
            poly=clip_polygon(poly,n,lim)
            if not poly: break
    return True


def closed_connected(faces):
    # Fail closed on nonmanifold/T-junction/disconnected meshes. Exact
    # expanded coordinates only; no welding tolerance or repair.
    edges=defaultdict(list)
    for i,tri in enumerate(faces):
        if len(set(tri))!=3: return False
        for a,b in zip(tri,tri[1:]+tri[:1]):
            edges[tuple(sorted((a,b)))].append(i)
    if not edges or any(len(v)!=2 for v in edges.values()): return False
    adj=defaultdict(set)
    for a,b in edges.values(): adj[a].add(b);adj[b].add(a)
    seen={0}; todo=[0]
    while todo:
        for j in adj[todo.pop()]-seen: seen.add(j);todo.append(j)
    return len(seen)==len(faces)


def continuous_bearing(faces,lo,hi):
    # Intersect every triangle with the eight radial half-planes and
    # merge actual axial intervals. No sampled gap or interpolation credit.
    for dx,dz in ((1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)):
        norm=sqrt(dx*dx+dz*dz);rad=(dx/norm,0,dz/norm);perp=(-dz,0,dx)
        low,high=(5.8,6.2) if norm==1 else (2.65,3.0)
        spans=[]
        for tri in faces:
            if max(p[1] for p in tri)<lo or min(p[1] for p in tri)>hi: continue
            poly=clip_polygon(list(tri),perp,0)
            poly=clip_polygon(poly,tuple(-v for v in perp),0)
            poly=clip_polygon(poly,tuple(-v for v in rad),0)
            poly=clip_polygon(poly,(0,1,0),hi)
            poly=clip_polygon(poly,(0,-1,0),-lo)
            if not poly: continue
            if max(p[1] for p in poly)-min(p[1] for p in poly)<=1e-9: continue
            if any(sum(x*y for x,y in zip(rad,p))<low-1e-9 for p in poly): return False
            poly=clip_polygon(poly,rad,high)
            if poly: spans.append((min(p[1] for p in poly),max(p[1] for p in poly)))
        end=lo
        for a,b in sorted(spans):
            if a>end+1e-9: return False
            end=max(end,b)
        if end<hi-1e-9: return False
    return True


def mesh_axle(faces,hashes,f,axis,lengths):
    length=f['sections'][0][2];center=tuple(f['position'])
    opening=add(center,scale(axis,-length/2));local=local_faces(faces,opening,axis)
    b=bounds(local)
    if not any(abs(b[0][1]-e)<=EPS and abs(b[1][1]-(length-e))<=EPS for e in (0,.5)):
        return None,'axle_length_mismatch'
    if not contained(local): return None,'triangle_outside_nominal_cross'
    if not closed_connected(local): return None,'not_closed_connected_mesh'
    ok,signature=section_signature(local,length,'male')
    if not ok: return None,'axle_cross_section_mismatch'
    for span in sorted(set(lengths),reverse=True):
        if span>length or (length-span)/2<b[0][1] or (length+span)/2>b[1][1]: continue
        if continuous_bearing(local,(length-span)/2,(length+span)/2):
            return {'center':center,'outward':axis,'length':length,'straight_length_ldu':span,
                    'source':{'construction':'closed_cross_mesh_continuous_bearing'},
                    'sections':signature,'geometry_hashes':hashes},'pass_mesh'
    return None,'no_continuous_centered_engagement'


def source_box(role,p):
    if role=='male':
        l=p['length']/2
        return frame_box(p['center'],p['outward'],((-6,-l,-6),(6,l,6)))
    return frame_box(p['opening'],p['insertion_axis'],p['bounds'])


def compile_id(ident,role,parts,gz,names,lengths,control):
    g=parts.geometry(ident.removesuffix('.dat'))
    require(g.complete and g.bounds and str(g.connection_metadata.coverage)=='complete','partial geometry or metadata')
    features=list(map(feature_record,g.connection_metadata.features))
    if not control:
        family='rigid_single_section_axle' if role=='male' else 'keyed_receiver'
        require(classify({'status':'mechanical_candidate','mechanical_features':[f for f in features if f['kind'] in MECHANICAL]})==family,'fresh source family drift')
    fs=[f for f in features if axle_interface(f,role)]
    if not fs: return {'status':'outside_strict_metadata_scope','observations':[]},[]
    faces,hashes=source_faces(gz,names,ident)
    b=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
    require(all(same(p,q) for p,q in zip(b,(xyz(g.bounds.min),xyz(g.bounds.max)))),'independent bounds mismatch')
    raw=gz.read(names['parts/'+ident]);proofs=[];obs=[];seen=set()
    for f in fs:
        axis=tuple(f['axis']);p=tuple(f['position']);l=f['sections'][0][2]
        if role=='male': entries=[(p,axis),(p,scale(axis,-1))]
        else:
            start=add(p,scale(axis,-l/2)) if f['centered'] else p
            entries=[(start,axis),(add(start,scale(axis,l)),scale(axis,-1))]
        for entry,direction in entries:
            key=entry,direction,l
            if key in seen: continue
            seen.add(key)
            try:
                if role=='male':
                    proof,reason=axle_proof(faces,raw,hashes,f,direction)
                    method=reason['reason']
                    if not proof and not control:
                        proof,method=mesh_axle(faces,hashes,f,direction,lengths)
                else:
                    proof,reason=hole_proof(faces,hashes,entry,direction,l);method=reason['reason']
            except ValueError as exc:
                proof=None;method=str(exc)[:120]
            obs.append({'entry':entry,'axis':direction,'length':l,'reason':method})
            if proof: proofs.append(proof)
    if proofs and not all(same_box(source_box(role,proofs[0]),source_box(role,p)) for p in proofs):
        return {'status':'inconsistent_source_envelopes','observations':obs},[]
    return {'status':'interface_evidence' if proofs else 'no_strict_interface_evidence','observations':obs,'geometry_hashes':hashes,'proofs':proofs},proofs


def graph_witness(mid,hid,m,h,w):
    # Reuse the exact compact index representation and ordinary graph; no
    # change to Seat.permits or occupancy. Only source-proven pure bodies.
    index={'format':'nominal-mechanical-seats-v1','boxes':{mid:source_box('male',m),hid:source_box('female',h)},
           'male_interfaces':{mid:[{k:m[k] for k in ('center','outward','length')}]},
           'hole_interfaces':{hid:[{k:h[k] for k in ('opening','insertion_axis','length')}]},
           'pairs':[[mid,hid,'axle',0,0]]}
    ctx=MechanicalProfiles(json.loads(json.dumps(index)))
    a=node('a',mid);b=node('b',hid,pose_of(w,'axle'))
    def graph(nodes): return analyze(nodes,research_mechanics=ctx)
    r=graph([a,b])
    if r['result']!='pass' or len(r['edges'])!=1 or r['edges'][0]['type']!='nominal_axle_seat': return None
    axis=apply(b.pose.rotation,h['insertion_axis']);lateral=axis_frame(axis)[0];q=sqrt(.5)
    poses=[Pose(add(b.pose.position,scale(axis,m['length']+1)),b.pose.rotation),Pose(add(b.pose.position,lateral),b.pose.rotation),
           rotate_at_opening(b.pose,h,(1,0,0,0,0,-1,0,1,0)),rotate_at_opening(b.pose,h,(q,0,q,0,1,0,-q,0,q))]
    require(all(graph([a,node('b',hid,p)])['result']!='pass' for p in poses),'invalid seat admitted')
    require(graph([a,b,node('c',mid)])['result']!='pass','duplicate male admitted')
    world=Pose((17,-33,41),(1,0,0,0,0,-1,0,1,0))
    require(graph([node('a',mid,world.compose(a.pose)),node('b',hid,world.compose(b.pose))])['result']=='pass','world rotation failed')
    return {'male':mid,'receiver':hid,'male_proof':m,'receiver_proof':h,'witness':w,'checks':{'positive':2,'negative':5},'index':index}


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,output):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog['source']['kind']=='official_release' and catalog['source']['fingerprint']==CATALOG_PIN,'catalog drift')
    require(sha(archive)==GEOMETRY_SHA and digest(snapshot['sets'])==snapshot['snapshot_sha256']==SNAPSHOT,'pinned source drift')
    scope=json.loads((ROOT/'docs/evidence/dev016d-d5b-source-scope.json').read_text());require(digest(scope)==SCOPE and scope['c1_record_sha256']==C1,'scope drift')
    active=set(SCOPED_STUD_IDS)|set(verified_aliases())|set(runtime_context().boxes);w=weights(snapshot)
    require(len(active)==2672 and sum(w[k] for k in active)==7032,'baseline drift')
    selected={k for ids in scope['targets'].values() for k in ids};controls={k for ids in scope['controls'].values() for k in ids}
    require(len(selected)==470 and sum(w[k] for k in selected)==923 and not selected&active and len(controls)==69 and controls<=active,'scope partition drift')
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={};refs={'male':{},'female':{}};candidates={'male':{},'female':{}}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift');names=members(gz,'ldraw/',2*1024*1024*1024)
        for role in ('female','male'):
            for i,k in enumerate(scope['controls'][role]):
                if i%16==0: clear_part_geometry_cache(parts)
                row,proofs=compile_id(k,role,parts,gz,names,(),True)
                require(proofs and same_box(source_box(role,proofs[0]),runtime_context().boxes[k]),'control proof drift '+k)
                refs[role][k]=proofs;records[k]={**row,'role':role,'control':True,'inventory_units':w[k]}
        lengths={p['length'] for ps in refs['female'].values() for p in ps}
        for role in ('male','female'):
            for i,k in enumerate(scope['targets'][role]):
                if i%16==0: clear_part_geometry_cache(parts)
                try: row,proofs=compile_id(k,role,parts,gz,names,lengths,False)
                except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                    row={'status':'unresolved_evidence','detail':str(exc)[:180]};proofs=[]
                records[k]={**row,'role':role,'control':False,'inventory_units':w[k]}
                if proofs: candidates[role][k]=proofs
    accepted={}
    for role,rows in candidates.items():
        for k,ps in sorted(rows.items()):
            other='female' if role=='male' else 'male'
            for j,qs in sorted(refs[other].items()):
                for p in ps:
                    for q in qs:
                        mid,hid,m,h=(k,j,p,q) if role=='male' else (j,k,q,p)
                        witness=pair_witness(m,h)
                        if witness:
                            result=graph_witness(mid,hid,m,h,witness)
                            if result: accepted[k]=result;break
                    if k in accepted: break
                if k in accepted: break
            records[k]['status']='graph_candidate' if k in accepted else 'no_graph_witness_with_reviewed_counterpart'
    require(set(accepted)<=selected,'candidate partition drift')
    summary={'scope':'offline_rigid_axle_through_hole_study_not_runtime','selected_ids':len(selected),'selected_inventory_units':sum(w[k] for k in selected),
             'controls':len(controls),'status_counts':dict(Counter(records[k]['status'] for k in selected)),
             'weighted_status_counts':{s:sum(w[k] for k in selected if records[k]['status']==s) for s in sorted({records[k]['status'] for k in selected})},
             'candidate_ids':len(accepted),'candidate_inventory_units':sum(w[k] for k in accepted),'record_sha256':digest({'records':records,'accepted':accepted}),
             'production_profiles_added':0}
    write_json(output/'d5b-rigid-evidence.json',{'records':records,'accepted':accepted});write_json(output/'d5b-rigid-summary.json',summary)
    print('DEV016D5B_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))


def selftest():
    quarter=[(6,0),(5.602,2),(2,2),(2,5.602)]
    outline=[]
    for _ in range(4):
        outline+=quarter;quarter=[(-z,x) for x,z in quarter]
    low=[(x,0,z) for x,z in outline];high=[(x,40,z) for x,z in outline]
    faces=[]
    for i in range(len(low)):
        j=(i+1)%len(low)
        faces.extend([(low[i],low[j],high[j]),(low[i],high[j],high[i]),((0,0,0),low[i],low[j]),((0,40,0),high[j],high[i])])
    f={'position':(0,20,0),'sections':[['axle',6,40,False]]}
    assert contained(faces) and closed_connected(faces) and continuous_bearing(faces,10,30)
    proof,reason=mesh_axle(faces,{},f,(0,1,0),[20]);assert proof and reason=='pass_mesh'
    assert not contained([((6,20,0),(0,20,6),(0,21,6))]) # bridge over concave corner
    assert not closed_connected(faces[:-1]) and not mesh_axle(faces[:-1],{},f,(0,1,0),[20])[0]
    assert not continuous_bearing([t for i,t in enumerate(faces) if i not in (0,1,60,61)],10,30)
    assert not mesh_axle(faces,{},f,(0,1,0),[50])[0]
    # Existing real compact pair: exercises the same graph with no new index.
    ctx=runtime_context();mid,hid=next((m,h) for (m,h),rows in ctx.pairs.items() if any(r[0]=='axle' for r in rows))
    family,m,h,row=next(r for r in ctx.pairs[mid,hid] if r[0]=='axle')
    assert analyze([node('a',mid),node('b',hid,pose_of(row,family))],research_mechanics=ctx)['result']=='pass'
    print('DEV016D5B closed cross mesh, continuous bearing and unchanged graph tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('catalog','geometry','shadow','parts-list','shadow-dir','snapshot','output'): p.add_argument('--'+n,type=Path)
    p.add_argument('--c5-archive',type=Path)
    a=p.parse_args();selftest()
    if a.c5_archive:
        require(scope_from_archive(a.c5_archive)==json.loads((ROOT/'docs/evidence/dev016d-d5b-source-scope.json').read_text()),'committed source scope differs from archive')
        print('DEV016D5B archived scope replay PASS')
    if a.geometry:
        require(all(getattr(a,n.replace('-','_')) for n in ('catalog','shadow','parts-list','shadow-dir','snapshot','output')),'missing source inputs')
        run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.output)
