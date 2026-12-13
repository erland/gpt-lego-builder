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
from math import sqrt, pi
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from assembly_graph import analyze
from connection_profiles import D4_SCOPED_STUD_IDS, Pose, apply, verified_aliases
from mechanical_profiles import MechanicalProfiles, runtime_context, frame_box, same_box, pose_of, add, scale, axis_frame
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same, EPS, clip_polygon
from dev016b_stud_compiler import feature_record, xyz
from dev016c_technic_axles import (SLOPE, axle_interface, axle_proof, hole_proof,
    pair_witness, section_signature, local_faces, bounds, section_segments, ray_radius, cross_intrusion)
from dev016d_complex_receivers import weights
from dev016d_mechanical_graph import node, d3c_context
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
    active=set(D4_SCOPED_STUD_IDS)|set(verified_aliases())|set(d3c_context().boxes)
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


def metadata_failures(f,role):
    """Explain the existing predicate, never reinterpret a feature."""
    s=f.get('sections',[])
    failures=[]
    checks={
        'kind_role': f.get('kind')==('axle' if role=='male' else 'axle_hole') and f.get('role')==role,
        'authored_confidence': f.get('source') in ('ldcad_shadow','ldcad_inline') and f.get('confidence')==1,
        'unoccupied_ungrouped': not f.get('occupied') and not f.get('group'),
        'caps': f.get('caps')=='none',
        'freedoms': set(f.get('freedoms',[]))=={'rotate','slide'},
        'single_section': len(s)==1,
        'centered_male': role!='male' or f.get('centered'),
    }
    if len(s)==1:
        shape,radius,length,flexible=s[0]
        checks.update(shape=shape=='axle',radius=abs(radius-6)<=EPS,rigid=not flexible,
                      length=10<=length<=400 and abs(length/10-round(length/10))<1e-6)
    failures=[k for k,v in checks.items() if not v]
    require(bool(failures)!=bool(axle_interface(f,role)),'metadata diagnostic disagrees with gate')
    return failures


def section_diagnostics(local,length):
    """All slices and both cardinal and diagonal ray sets, no new roll."""
    samples=[]
    for y in (length*.15,length*.5,length*.85):
        segs=list(section_segments(local,y))
        r=[ray_radius(segs,k*pi/8) for k in range(16)]
        samples.append({'axial':y,'rays_22_5_degrees':[None if v is None else round(v,6) for v in r]})
    return {'local_bounds':bounds(local),'samples':samples,
            'cardinal_section_pass':section_signature(local,length,'female')[0],
            'cardinal_core_obstructed':cross_intrusion(local,length),
            'diagonal_core_obstructed':cross_intrusion(local,length,pi/4)}


def missing_cardinal_scope(section):
    """Derived from D5C diagnostics, not from part identities."""
    rays=[r['rays_22_5_degrees'][::2] for r in section['samples']]
    return (any(v is None for r in rays for v in r)
            and all(v is None and j%2==0 or v is not None and
                    (5.8<=v<=6.2 if j%2==0 else 2.65<=v<=3.9)
                    for r in rays for j,v in enumerate(r)))


def closed_slice(points,axis,value):
    """Vertices of the exact intersection of a convex hull and a plane.

    Retain tangent points, coplanar edges and faces. All interpolated
    points lie on the input convex hull; no tolerance or extrapolation.
    """
    out={p for p in points if p[axis]==value}
    for i,a in enumerate(points):
        for b in points[i+1:]:
            if (a[axis]<value<b[axis]) or (b[axis]<value<a[axis]):
                t=(value-a[axis])/(b[axis]-a[axis])
                out.add(tuple(x+t*(y-x) for x,y in zip(a,b)))
    return sorted(out)


def exact_cardinal_radius(faces,y,k):
    """Nearest actual source triangle intersection on one cardinal ray.

    A pair of exact plane cuts computes a point or interval on the line.
    Never bridges a gap between separate triangles.
    """
    radial=0 if k in (0,4) else 2
    transverse=2-radial
    sign=1 if k in (0,2) else -1
    hits=[]
    for tri in faces:
        if not min(p[1] for p in tri)<=y<=max(p[1] for p in tri): continue
        if not min(p[transverse] for p in tri)<=0<=max(p[transverse] for p in tri): continue
        exact=[tuple(Fraction(v) for v in p) for p in tri]
        points=closed_slice(exact,1,Fraction(y))
        points=closed_slice(points,transverse,Fraction(0))
        if points:
            lo=min(sign*p[radial] for p in points)
            hi=max(sign*p[radial] for p in points)
            if hi>=0: hits.append(max(Fraction(0),lo))
    return min(hits) if hits else None


def closed_cardinal_signature(faces,length,role):
    """Preserve all original samples and dimensional limits.

    The legacy ray implementation ignores point intersections and can
    omit coplanar boundaries. Require exact cardinal hits, including
    the old nonmissing ones; diagonals retain the original algorithm.
    """
    require(role=='female','C2 restricted to keyed receivers')
    result=[]
    recovered=0
    for y in (length*.15,length*.5,length*.85):
        segs=list(section_segments(faces,y))
        r=[ray_radius(segs,k*pi/4) for k in range(8)]
        for k in (0,2,4,6):
            exact=exact_cardinal_radius(faces,y,k)
            if exact is None: return False,result
            # Existing hits must agree to the original ray numerical
            # precision. Exact radii themselves use unchanged limits.
            if r[k] is not None and abs(float(exact)-r[k])>1e-8:
                return False,result
            recovered+=int(r[k] is None)
            if not Fraction('5.8')<=exact<=Fraction('6.2'): return False,result
            r[k]=float(exact)
        if any(r[k] is None or not 2.65<=r[k]<=3.9 for k in (1,3,5,7)):
            return False,result
        result.append({'axial':y,'rays':[round(v,6) for v in r]})
    return recovered>0,result


def topology_diagnostics(faces):
    """Compare exact edge incidence before and after collinear subdivision.

    No vertex welding, coordinate rounding, face removal or mesh repair.
    Only unmatched edges are split at existing unmatched-edge endpoints.
    Binary float coordinates are converted exactly to rationals. A negative
    result is not proof of a physical gap; budget exhaustion is inconclusive.
    """
    exact=[tuple(tuple(Fraction(v) for v in p) for p in tri) for tri in faces]
    edges=defaultdict(list)
    for i,tri in enumerate(exact):
        if len(set(tri))!=3:
            return {'classification':'degenerate_triangle'}
        a,b,c=tri
        u=tuple(y-x for x,y in zip(a,b));v=tuple(y-x for x,y in zip(a,c))
        if all(u[j]*v[k]==u[k]*v[j] for j,k in ((0,1),(0,2),(1,2))):
            return {'classification':'degenerate_triangle'}
        for a,b in zip(tri,tri[1:]+tri[:1]):
            edges[tuple(sorted((a,b)))].append(i)
    counts=Counter(map(len,edges.values()))
    out={'edge_incidence':dict(sorted(counts.items()))}
    if not edges or any(n>2 for n in counts):
        return {**out,'classification':'nonmanifold_or_empty'}
    boundary=[edge for edge,ids in edges.items() if len(ids)==1]
    vertices=sorted({p for edge in boundary for p in edge})
    if len(boundary)*len(vertices)>2_000_000:
        return {**out,'classification':'diagnostic_budget_exceeded'}
    refined=defaultdict(list)
    for edge,ids in edges.items():
        a,b=edge
        if len(ids)==2:
            refined[edge].extend(ids);continue
        d=tuple(y-x for x,y in zip(a,b));j=next(i for i in range(3) if d[i])
        cuts=[(Fraction(0),a),(Fraction(1),b)]
        for p in vertices:
            t=(p[j]-a[j])/d[j]
            if 0<t<1 and all(p[k]==a[k]+t*d[k] for k in range(3)):
                cuts.append((t,p))
        cuts.sort()
        for (_,p),(_,q) in zip(cuts,cuts[1:]):
            refined[tuple(sorted((p,q)))].extend(ids)
    out['subdivided_edge_incidence']=dict(sorted(Counter(map(len,refined.values())).items()))
    if any(len(ids)!=2 or ids[0]==ids[1] for ids in refined.values()):
        return {**out,'classification':'unresolved_edge_incidence'}
    adj=defaultdict(set)
    for i,j in refined.values(): adj[i].add(j);adj[j].add(i)
    seen={0};todo=[0]
    while todo:
        for i in adj[todo.pop()]-seen: seen.add(i);todo.append(i)
    return {**out,'classification':('disconnected' if len(seen)!=len(faces) else
                                    'exact_subdivision_closes_incidence' if boundary else 'closed_exact_incidence')}


def source_box(role,p):
    if role=='male':
        l=p['length']/2
        return frame_box(p['center'],p['outward'],((-6,-l,-6),(6,l,6)))
    return frame_box(p['opening'],p['insertion_axis'],p['bounds'])


def compile_id(ident,role,parts,gz,names,lengths,control,diagnostic=None,c2=None):
    g=parts.geometry(ident.removesuffix('.dat'))
    require(g.complete and g.bounds and str(g.connection_metadata.coverage)=='complete','partial geometry or metadata')
    features=list(map(feature_record,g.connection_metadata.features))
    if not control:
        family='rigid_single_section_axle' if role=='male' else 'keyed_receiver'
        require(classify({'status':'mechanical_candidate','mechanical_features':[f for f in features if f['kind'] in MECHANICAL]})==family,'fresh source family drift')
    fs=[f for f in features if axle_interface(f,role)]
    if diagnostic is not None:
        kind='axle' if role=='male' else 'axle_hole'
        diagnostic['metadata']=[{'feature':f,'failed_gates':metadata_failures(f,role)}
                                for f in features if f.get('kind')==kind]
        diagnostic['interfaces']=[]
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
            if diagnostic is not None and not proof:
                d={'entry':entry,'axis':direction,'length':l,'reason':method}
                try:
                    origin=add(entry,scale(direction,-l/2)) if role=='male' else entry
                    local=local_faces(faces,origin,direction)
                    d['local_bounds']=bounds(local)
                    if role=='female' and method=='not_keyed_cross_section':
                        d['section']=section_diagnostics(local,l)
                        if c2 is not None and missing_cardinal_scope(d['section']):
                            # Re-run the entire existing receiver proof, not
                            # merely its section gate. Preserve D5B/C evidence.
                            new,why=hole_proof(faces,hashes,entry,direction,l,
                                               section_check=closed_cardinal_signature)
                            c2.append({'entry':entry,'axis':direction,'length':l,
                                       'result':why['reason'],'proof':new})
                    if role=='male' and method=='not_closed_connected_mesh':
                        d['topology']=topology_diagnostics(local)
                except (ValueError,ArithmeticError) as exc:
                    d['diagnostic_error']=str(exc)[:180]
                diagnostic['interfaces'].append(d)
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
    active=set(D4_SCOPED_STUD_IDS)|set(verified_aliases())|set(d3c_context().boxes);w=weights(snapshot)
    require(len(active)==2672 and sum(w[k] for k in active)==7032,'baseline drift')
    selected={k for ids in scope['targets'].values() for k in ids};controls={k for ids in scope['controls'].values() for k in ids}
    require(len(selected)==470 and sum(w[k] for k in selected)==923 and not selected&active and len(controls)==69 and controls<=active,'scope partition drift')
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={};diagnostics={};c2_records={};refs={'male':{},'female':{}};candidates={'male':{},'female':{}}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift');names=members(gz,'ldraw/',2*1024*1024*1024)
        for role in ('female','male'):
            for i,k in enumerate(scope['controls'][role]):
                if i%16==0: clear_part_geometry_cache(parts)
                row,proofs=compile_id(k,role,parts,gz,names,(),True)
                require(proofs and same_box(source_box(role,proofs[0]),d3c_context().boxes[k]),'control proof drift '+k)
                refs[role][k]=proofs;records[k]={**row,'role':role,'control':True,'inventory_units':w[k]}
        lengths={p['length'] for ps in refs['female'].values() for p in ps}
        for role in ('male','female'):
            for i,k in enumerate(scope['targets'][role]):
                if i%16==0: clear_part_geometry_cache(parts)
                diagnostic={};c2=[]
                try: row,proofs=compile_id(k,role,parts,gz,names,lengths,False,diagnostic,c2)
                except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                    row={'status':'unresolved_evidence','detail':str(exc)[:180]};proofs=[]
                records[k]={**row,'role':role,'control':False,'inventory_units':w[k]}
                diagnostics[k]={**diagnostic,'role':role,'status':row['status'],'inventory_units':w[k]}
                if c2: c2_records[k]={'observations':c2,'inventory_units':w[k]}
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
    require(summary['record_sha256']=='097185f504e0fa56c98e6bb32e41da7eab4cfb7497f001274ae4caf0a22786d3',
            'D5B evidence changed during diagnostic-only replay')
    require(set(diagnostics)==selected,'diagnostic coverage drift')
    counts=Counter();units=Counter()
    for row in diagnostics.values():
        labels=set()
        for f in row.get('metadata',[]):
            if row['status']=='outside_strict_metadata_scope':
                labels.update('metadata:'+k for k in f['failed_gates'])
        for d in row.get('interfaces',[]):
            if 'topology' in d: labels.add('topology:'+d['topology']['classification'])
            if 'section' in d:
                s=d['section']
                labels.add('section:cardinal_core_obstructed' if s['cardinal_core_obstructed'] else 'section:cardinal_core_clear')
                labels.add('section:diagonal_core_obstructed' if s['diagonal_core_obstructed'] else 'section:diagonal_core_clear')
            if 'diagnostic_error' in d: labels.add('diagnostic_error')
        for label in labels:
            counts[label]+=1;units[label]+=row['inventory_units']
    diagnostic_summary={'scope':'D5C diagnostics only; nonexclusive labels, no acceptance changes',
                        'selected_ids':len(diagnostics),'selected_inventory_units':sum(w[k] for k in diagnostics),
                        'd5b_record_sha256':summary['record_sha256'],'diagnostic_sha256':digest(diagnostics),
                        'label_counts':dict(sorted(counts.items())),'label_inventory_units':dict(sorted(units.items())),
                        'production_profiles_added':0}
    write_json(output/'d5c-root-cause-evidence.json',diagnostics)
    write_json(output/'d5c-root-cause-summary.json',diagnostic_summary)
    print('DEV016D5C_SUMMARY '+json.dumps(diagnostic_summary,sort_keys=True,separators=(',',':')))
    require(diagnostic_summary['diagnostic_sha256']=='392c4ee58b05b0c6641232348f4314a625bd540c17da7de1fb5d12047e4c196c',
            'D5C baseline diagnostic evidence changed')
    derived={k for k,row in diagnostics.items() if any(
        'section' in d and missing_cardinal_scope(d['section']) for d in row.get('interfaces',[]))}
    require(set(c2_records)==derived and len(derived)==15 and sum(w[k] for k in derived)==149,
            'C2 evidence-derived scope drift')
    c2_accepted={}
    for k,row in sorted(c2_records.items()):
        ps=[d['proof'] for d in row['observations'] if d['proof']]
        if not ps:
            row['status']='no_full_receiver_proof';continue
        if not all(same_box(source_box('female',ps[0]),source_box('female',p)) for p in ps):
            row['status']='inconsistent_source_envelopes';continue
        for j,qs in sorted(refs['male'].items()):
            for p in ps:
                for q in qs:
                    witness=pair_witness(q,p)
                    if witness:
                        result=graph_witness(j,k,q,p,witness)
                        if result: c2_accepted[k]=result;break
                if k in c2_accepted: break
            if k in c2_accepted: break
        row['status']='graph_candidate' if k in c2_accepted else 'no_graph_witness_with_reviewed_counterpart'
    c2_evidence={'records':c2_records,'accepted':c2_accepted}
    c2_summary={'scope':'offline closed cardinal intersections; no runtime activation',
                'selected_ids':len(derived),'selected_inventory_units':sum(w[k] for k in derived),
                'selected_part_ids':sorted(derived),'candidate_ids':len(c2_accepted),
                'candidate_inventory_units':sum(w[k] for k in c2_accepted),
                'candidate_part_ids':sorted(c2_accepted),
                'status_counts':dict(Counter(r['status'] for r in c2_records.values())),
                'record_sha256':digest(c2_evidence),'production_profiles_added':0}
    write_json(output/'d5c2-section-evidence.json',c2_evidence)
    write_json(output/'d5c2-section-summary.json',c2_summary)
    print('DEV016D5C2_SUMMARY '+json.dumps(c2_summary,sort_keys=True,separators=(',',':')))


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
    assert topology_diagnostics(faces)['classification']=='closed_exact_incidence'
    assert topology_diagnostics(faces[:-1])['classification']=='unresolved_edge_incidence'
    # Subdivide one triangle edge exactly, leaving the neighbouring triangle unchanged.
    # Integer-coordinate tetrahedron avoids rounding ambiguity in the test fixture.
    a,b,c,d=(0,0,0),(2,0,0),(0,2,0),(0,0,2)
    tetra=[(a,b,c),(a,d,b),(a,c,d),(b,d,c)]
    mid=(1,0,0)
    split=[(a,mid,c),(mid,b,c)]+tetra[1:]
    assert not closed_connected(split)
    assert topology_diagnostics(split)['classification']=='exact_subdivision_closes_incidence'
    assert topology_diagnostics(split[:-1])['classification']=='unresolved_edge_incidence'
    assert topology_diagnostics(tetra+tetra)['classification']=='nonmanifold_or_empty'
    remote=[tuple(tuple(v+10 for v in p) for p in tri) for tri in tetra]
    assert topology_diagnostics(tetra+remote)['classification']=='disconnected'
    meta={'kind':'axle_hole','role':'female','source':'ldcad_shadow','confidence':1,
          'occupied':False,'group':None,'caps':'none','freedoms':['rotate','slide'],
          'sections':[['axle',6,20,False]],'centered':False}
    assert metadata_failures(meta,'female')==[]
    assert metadata_failures(dict(meta,caps='one'),'female')==['caps']
    assert metadata_failures(dict(meta,sections=[['axle',6,20,True]]),'female')==['rigid']
    sd=section_diagnostics(faces,40)
    assert len(sd['samples'])==3 and all(len(row['rays_22_5_degrees'])==16 for row in sd['samples'])
    # Exact tangent point and coplanar edge are real intersections;
    # neither a missing surface nor separated faces may be bridged.
    point=[((6,10,0),(7,11,1),(7,11,-1))]
    assert ray_radius(list(section_segments(point,10)),0) is None
    assert exact_cardinal_radius(point,10,0)==6
    edge=[((6,10,-1),(6,10,1),(7,9,0))]
    assert exact_cardinal_radius(edge,10,0)==6
    assert exact_cardinal_radius(edge,11,0) is None
    gap=[((6,10,1),(6,11,1),(6,10,2)),((6,10,-1),(6,11,-1),(6,10,-2))]
    assert exact_cardinal_radius(gap,10,0) is None
    closer=[((5,10,0),(5,11,1),(5,11,-1))]
    assert exact_cardinal_radius(point+closer,10,0)==5
    coplanar=[((4,10,0),(6,10,0),(5,10,0))]
    assert exact_cardinal_radius(coplanar,10,0)==4
    for k in (0,2,4,6):
        assert exact_cardinal_radius(faces,20,k)==6
    assert not closed_cardinal_signature(faces,40,'female')[0]  # no recovered ray
    print('DEV016D5C2 exact point/edge intersections, no-gap and nearest-hit tests PASS')
    print('DEV016D5C metadata, section diagnostics and exact edge subdivision tests PASS')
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
