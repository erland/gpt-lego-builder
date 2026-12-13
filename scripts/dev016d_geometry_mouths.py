#!/usr/bin/env python3
"""D4B offline geometric evidence when authored receiver metadata is missing.

Only exact bottommost, closed nominal round/square mouths. Full rectangular
wall patches and an outward entrance rim must be present in source triangles;
no inference from name, approximate mesh sampling alone or missing metadata.
Existing core, bearing, envelope and graph gates remain mandatory.
"""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from zipfile import ZipFile
import json

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same
from dev016b_stud_compiler import feature_record, xyz
from dev016d_complex_receivers import bearing, mouth, raw_agrees, refined_profile, weights
from dev016d_multilevel_seats import GEOMETRY_SHA, verify_cover
from dev016d_receiver_compiler import prove_planes
from connection_profiles import D4A_COMPLEX_RECEIVERS
from read_shadow_connectors import Reader

D4A_RECORD = 'fbdeb1cf0ddedbc3d27f7e4dbe35d754980e3c025b4f937ae791b892903a2b8e'
TARGET_STATUS = {'no_scoped_mouth_metadata', 'no_independent_mouth_witness'}
# Only coordinate canonicalization for nominal tessellation; no new fit tolerance.
PRECISION = 4
EPS = .001


def vertex(p):
    return tuple(round(v, PRECISION) for v in p)


def xz(p):
    return p[0], p[2]


def edge(a,b):
    return tuple(sorted((a,b)))


def wall_spans(faces):
    """Find complete rectangular wall patches, not just coincident edges.

    Two distinct source triangles must partition the same rectangle along
    a shared diagonal. Exact planar wall tiles can stack axially.
    """
    patches=defaultdict(set)
    for tri in faces:
        pts=frozenset(map(vertex,tri)); xy={xz(p) for p in pts}; ys={p[1] for p in pts}
        if len(pts)==3 and len(xy)==2 and len(ys)==2:
            a,b=sorted(xy); lo,hi=sorted(ys)
            if hypot(b[0]-a[0],b[1]-a[1])>EPS and hi-lo>EPS:
                patches[(a,b,lo,hi)].add(pts)
    spans=defaultdict(list)
    for (a,b,lo,hi),tris in patches.items():
        corners={(x,y,z) for x,z in (a,b) for y in (lo,hi)}
        for t,u in combinations(tris,2):
            common=list(t&u)
            if t|u==corners and len(common)==2 and xz(common[0])!=xz(common[1]) and common[0][1]!=common[1][1]:
                spans[(a,b)].append((lo,hi));break
    return spans


def continuous(spans,lo,hi):
    end=lo
    for a,b in sorted(spans):
        if b<=end: continue
        if a>end: return False
        end=max(end,b)
        if end>=hi: return True
    return False


def closed_loops(edges):
    adj=defaultdict(set)
    for a,b in edges:
        adj[a].add(b);adj[b].add(a)
    remaining=set(adj)
    while remaining:
        first=min(remaining); component={first}; todo=[first]
        while todo:
            for b in sorted(adj[todo.pop()] - component):
                component.add(b);todo.append(b)
        remaining-=component
        # No branching, incomplete wall or arbitrary curve fitting.
        if len(component) not in (4,16) or any(len(adj[p])!=2 for p in component): continue
        loop=[first]; prev=None
        while True:
            nxt=min(adj[loop[-1]]-{prev})
            if nxt==first: break
            if nxt in loop: break
            prev=loop[-1];loop.append(nxt)
        if len(loop)==len(component) and nxt==first: yield loop


def nominal_loop(loop):
    cx=round(sum(p[0] for p in loop)/len(loop),PRECISION)
    cz=round(sum(p[1] for p in loop)/len(loop),PRECISION)
    local=[(x-cx,z-cz) for x,z in loop]
    if len(loop)==4:
        if any(abs(abs(x)-6)>EPS or abs(abs(z)-6)>EPS for x,z in local): return None
        if any(abs(a[0]-b[0])>EPS and abs(a[1]-b[1])>EPS for a,b in zip(local,local[1:]+local[:1])): return None
        return (cx,cz),'square'
    if any(abs(hypot(x,z)-6)>EPS for x,z in local): return None
    # Require the actual consecutive wall facets to be in angular order.
    # No star polygon or self-intersecting closed loop is accepted.
    step=pi/8
    angles=[atan2(z,x) for x,z in local]
    deltas=[(b-a)%(2*pi) for a,b in zip(angles,angles[1:]+angles[:1])]
    if not (all(abs(d-step)<EPS for d in deltas) or all(abs(d-(2*pi-step))<EPS for d in deltas)): return None
    return (cx,cz),'round'


def outward_rim(faces,loop,centre,y):
    # Every wall edge must border an actual horizontal entrance face on the
    # outside of the cavity. A bare open tube or outer wall is not a seat.
    rim=defaultdict(list)
    for tri in faces:
        pts=list(map(vertex,tri))
        if not all(p[1]==y for p in pts): continue
        for i,j,k in ((0,1,2),(1,2,0),(2,0,1)):
            rim[edge(xz(pts[i]),xz(pts[j]))].append(xz(pts[k]))
    for a,b in zip(loop,loop[1:]+loop[:1]):
        def side(p): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        if not any(side(centre)*side(p)<-EPS for p in rim[edge(a,b)]): return False
    return True


def geometric_mouths(faces):
    hi=round(max(p[1] for tri in faces for p in tri),PRECISION)
    spans=wall_spans(faces)
    # A true bottommost open mouth: complete four-LDU wall, no axial gaps.
    edges={e for e,intervals in spans.items() if continuous(intervals,hi-4,hi)}
    if len(edges)>4096: raise ValueError('wall edge budget')
    proved={}
    for loop in closed_loops(edges):
        nominal=nominal_loop(loop)
        if nominal is None: continue
        (x,z),shape=nominal;seat=(x,hi,z)
        if not outward_rim(faces,loop,(x,z),hi): continue
        rays=bearing(faces,seat,shape)
        if rays is None: continue
        proved[seat]={'position':seat,'shape':shape,'wall_facets':len(loop),'bearing_rays_ldu':rays}
        require(len(proved)<=256,'mouth budget')
    return proved


def no_conflict(seat,shape,features,raw):
    # Missing metadata is allowed only with the stronger geometric evidence.
    # Any explicitly incompatible metadata at this exact seat stays blocked.
    at=[f for f in features if len(f.get('position',()))==3 and same(f['position'],seat)]
    rs=[c for c in raw if len(c.get('position',()))==3 and same(c['position'],seat)]
    if any(not mouth(f) or f['sections'][0][0]!=shape for f in at): return False
    if rs and not at: return False
    return all(any(raw_agrees(f,c) for f in at) for c in rs) and all(any(raw_agrees(f,c) for c in rs) for f in at)


def compile_part(ident,g,reader,gz,names):
    if not g.complete or not g.bounds: return {'status':'partial_geometry'}
    faces,hashes=source_faces(gz,names,ident)
    bounds=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
    require(all(same(a,b) for a,b in zip(bounds,(xyz(g.bounds.min),xyz(g.bounds.max)))),'independent bounds mismatch')
    mouths=geometric_mouths(faces)
    if not mouths: return {'status':'no_complete_geometric_mouth'}
    reader.work=0; raw,issues=reader.read('parts/'+ident)
    if issues: return {'status':'independent_reader_unresolved','issue_count':len(issues)}
    fs=list(map(feature_record,g.connection_metadata.features))
    mouths={p:m for p,m in mouths.items() if no_conflict(p,m['shape'],fs,raw)}
    if not mouths: return {'status':'metadata_conflict'}
    profile,measure=refined_profile(faces,tuple(sorted(mouths)))
    require(verify_cover(faces,profile.boxes),'body cover mismatch')
    return {'status':'geometric_receiver_candidate','profile':{'seats':profile.seats,'boxes':profile.boxes},
            'mouths':list(mouths.values()),'witnesses':prove_planes(ident,profile),'body_measure':measure,
            'geometry_hashes':hashes,'triangle_count':len(faces)}


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,research):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog['source']['kind']=='official_release' and catalog['source']['fingerprint']==CATALOG_PIN,'catalog drift')
    require(sha(archive)==GEOMETRY_SHA,'geometry archive drift')
    require(digest(snapshot['sets'])==snapshot['snapshot_sha256'],'snapshot drift')
    prior=json.loads((research/'d4a-complex-receiver-evidence.json').read_text())
    require(digest(prior)==D4A_RECORD,'D4A source record drift')
    selected={k for k,v in prior.items() if v['status'] in TARGET_STATUS}
    controls={k for k,v in prior.items() if v['status']=='scoped_receiver_candidate'}
    require(len(selected)==48 and len(controls)==13 and not selected&D4A_COMPLEX_RECEIVERS.keys(),'D4B scope drift')
    w=weights(snapshot);require(sum(w[k] for k in selected)==500,'weighted gap drift')
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift')
        names=members(gz,'ldraw/',2*1024*1024*1024);reader=Reader(sz,gz,members(sz,'shadow/',32*1024*1024),names)
        for i,k in enumerate(sorted(selected|controls)):
            if i%16==0: clear_part_geometry_cache(parts);reader.cache.clear()
            try: records[k]=compile_part(k,parts.geometry(k.removesuffix('.dat')),reader,gz,names)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                records[k]={'status':'unresolved_evidence','error_type':type(exc).__name__,'detail':str(exc)[:180]}
    approved={k for k in selected if records[k]['status']=='geometric_receiver_candidate'}
    verified_controls={k for k in controls if records[k]['status']=='geometric_receiver_candidate'}
    require(bool(verified_controls),'no actual D4A control reproduced by geometric proof')
    for k in verified_controls:
        require(all(any(same(p,q) for q in prior[k]['profile']['seats']) for p in records[k]['profile']['seats']),'unexpected control seat '+k)
    summary={'scope':'offline_geometry_only_mouth_study_not_runtime','d4a_record_sha256':D4A_RECORD,
             'catalog_fingerprint':CATALOG_PIN,'geometry_archive_sha256':GEOMETRY_SHA,'shadow_commit':PIN,
             'selected_ids':len(selected),'selected_inventory_units':sum(w[k] for k in selected),
             'candidate_ids':len(approved),'candidate_inventory_units':sum(w[k] for k in approved),
             'status_counts':dict(Counter(records[k]['status'] for k in selected)),
             'weighted_status_counts':{s:sum(w[k] for k in selected if records[k]['status']==s) for s in sorted({records[k]['status'] for k in selected})},
             'controls':{k:records[k]['status'] for k in sorted(controls)},'record_sha256':digest(records),'production_profiles_added':0}
    write_json(research/'d4b-geometry-mouth-evidence.json',records)
    write_json(research/'d4b-geometry-mouth-summary.json',summary)
    print('DEV016D4B_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))


def selftest():
    def ring(r,lo,hi,n=16):
        faces=[]
        for i in range(n):
            a,b=(i*2*pi/n,(i+1)*2*pi/n)
            p=(r*cos(a),lo,r*sin(a));q=(r*cos(b),lo,r*sin(b));s=(q[0],hi,q[2]);t=(p[0],hi,p[2])
            faces.extend(((p,q,s),(p,s,t)))
        return faces
    def rim(r,y,n=16):
        out=[]
        for i in range(n):
            a,b=(i*2*pi/n,(i+1)*2*pi/n)
            p=(r*cos(a),y,r*sin(a));q=(r*cos(b),y,r*sin(b));s=(10*cos(b),y,10*sin(b));t=(10*cos(a),y,10*sin(a))
            out.extend(((p,q,s),(p,s,t)))
        return out
    faces=ring(6,0,4)+rim(6,4)
    assert geometric_mouths(faces)[(0.,4.,0.)]['shape']=='round'
    square=[]
    corners=[(-6,-6),(6,-6),(6,6),(-6,6)]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        p=(a[0],0,a[1]);q=(b[0],0,b[1]);r=(b[0],4,b[1]);t=(a[0],4,a[1])
        outer_a=(a[0]*2,4,a[1]*2);outer_b=(b[0]*2,4,b[1]*2)
        square.extend(((p,q,r),(p,r,t),(t,r,outer_b),(t,outer_b,outer_a)))
    assert geometric_mouths(square)[(0.,4.,0.)]['shape']=='square'
    assert geometric_mouths(ring(6,0,1)+ring(6,1,4)+rim(6,4))
    assert not geometric_mouths(ring(6,0,1)+ring(6,1.1,4)+rim(6,4))
    assert not geometric_mouths(ring(6,0,4))
    assert not geometric_mouths(faces[1:])
    assert not geometric_mouths(ring(8,0,4)+rim(8,4))
    assert not geometric_mouths(faces+[((-1,2,-1),(1,2,-1),(0,2,1))])
    assert no_conflict((0,4,0),'round',[],[])
    assert not no_conflict((0,4,0),'round',[{'position':[0,4,0],'role':'male'}],[])
    assert not no_conflict((0,4,0),'round',[],[{'position':[0,4,0]}])
    print('DEV016D4B closed wall, entrance rim and metadata-conflict tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('catalog','geometry','shadow','parts-list','shadow-dir','snapshot','research'):
        p.add_argument('--'+name,type=Path)
    a=p.parse_args();selftest()
    if a.geometry:
        require(all(getattr(a,n.replace('-','_')) for n in ('catalog','shadow','parts-list','shadow-dir','snapshot','research')),'missing source inputs')
        run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.research)
