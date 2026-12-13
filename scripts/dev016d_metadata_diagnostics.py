#!/usr/bin/env python3
"""D4C offline: distinguish primitive observations from authored semantics.

Reuses the D4B physical mouth proof. Never changes the historical reader,
its unresolved-issue gate, the runtime index or the physical proof thresholds.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, resolve, sha
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same
from dev016b_stud_compiler import feature_record, xyz
from dev016d_complex_receivers import refined_profile, weights
from dev016d_geometry_mouths import D4A_RECORD, geometric_mouths, no_conflict
from dev016d_multilevel_seats import GEOMETRY_SHA, verify_cover
from dev016d_receiver_compiler import prove_planes, checked_profile
from connection_profiles import D4A_COMPLEX_RECEIVERS, active_supplier, TOL
from read_shadow_connectors import Reader, numbers

D4B_RECORD = 'f8cb80822edf6d94cc436664e0e5fc03b0e651adeea9c3d448282edbe88aa48e'
TARGET = {'independent_reader_unresolved', 'metadata_conflict'}


def primitive_observation(f, shape):
    """Only a matching, non-authored round cylinder surface observation.

    The primitive reader reports a centred, uncapped female cylinder with
    an outward axis at the bottom. This is not an authored insertion axis
    or a declaration of retention. D4B independently proves the exact
    mouth and full four-LDU wall; no primitive alone can authorize a seat.
    Keep every other feature (including square/round mismatches) blocking.
    """
    s=f.get('sections',[])
    return (shape=='round' and f.get('source')=='primitive'
            and f.get('kind')=='stud_receptacle' and f.get('role')=='female'
            and f.get('confidence')==1 and f.get('centered') is True
            and f.get('caps')=='none' and not f.get('occupied')
            and not f.get('group') and f.get('freedoms')==[]
            and len(f.get('axis',()))==3 and same(f['axis'],(0,1,0))
            and len(s)==1 and len(s[0])==4 and s[0][0]=='round'
            and s[0][1]==6 and s[0][2]>=4 and s[0][3] is False)


def metadata_decision(seat, shape, features, raw):
    at=[f for f in features if len(f.get('position',()))==3 and same(f['position'],seat)]
    rs=[c for c in raw if len(c.get('position',()))==3 and same(c['position'],seat)]
    observations=[f for f in at if primitive_observation(f,shape)]
    authored=[f for f in at if not primitive_observation(f,shape)]
    before=no_conflict(seat,shape,at,rs)
    after=no_conflict(seat,shape,authored,rs)
    # The original independent raw/typed matcher is unchanged: unmatched
    # authored records and any incompatible feature continue to block.
    require(not before or after,'metadata correction lost prior match')
    return {'seat':seat,'shape':shape,'before':before,'after':after,
            'primitive_observations':observations,'other_typed':authored,'raw':rs,
            'reason':'primitive_representation_only' if after and not before else
                     'unchanged_match' if after else 'remaining_metadata_conflict'}


def transform_class(matrix):
    cols=[matrix[i::3] for i in range(3)]
    gram=[sum(x*y for x,y in zip(a,b)) for a in cols for b in cols]
    a,b,c,d,e,f,g,h,i=matrix
    det=a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)
    rigid=all(abs(v-(1 if j in (0,4,8) else 0))<=TOL for j,v in enumerate(gram))
    return {'determinant':det,'gram':gram,'class':
            'orthogonal_reflection' if rigid and det<0 else 'proper_rigid' if rigid else
            'singular' if abs(det)<=TOL else 'scaled_or_sheared'}


def diagnose_issue(issue, reader):
    """Capture the exact failing source record and inherited semantics.

    Never silently repair affine transforms or suppress unknown SNAP types.
    """
    row={'issue':issue}
    path,sep,rest=issue.partition(':'); line,sep2,reason=rest.partition(':')
    if not sep or not sep2 or not line.isdigit(): return row
    n=int(line); row.update(path=path,line=n,reason=reason.strip())
    for kind,archive,table in (('geometry',reader.geometry,reader.g),('shadow',reader.shadow,reader.s)):
        if path not in table: continue
        data=archive.read(table[path]); lines=data.decode('utf-8-sig').splitlines()
        if not 1<=n<=len(lines): continue
        source={'kind':kind,'sha256':sha256(data).hexdigest(),'record':lines[n-1]}
        fs=lines[n-1].split(None,14)
        if kind=='geometry' and len(fs)==15 and fs[0]=='1':
            matrix=numbers(' '.join(fs[5:14]),9)
            source.update(position=numbers(' '.join(fs[2:5]),3),matrix=matrix,transform=transform_class(matrix))
            child,error=resolve(fs[14],path,reader.gk)
            source.update(reference=fs[14],resolved_child=child,resolve_error=error)
            if child in reader.cache:
                connectors,issues=reader.cache[child]
                source.update(child_connectors=connectors,child_issues=sorted(issues))
        row.setdefault('source_records',[]).append(source)
    return row


def compile_part(ident,g,reader,gz,names):
    if not g.complete or not g.bounds: return {'status':'partial_geometry'}
    faces,hashes=source_faces(gz,names,ident)
    bounds=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
    require(all(same(a,b) for a,b in zip(bounds,(xyz(g.bounds.min),xyz(g.bounds.max)))),'independent bounds mismatch')
    mouths=geometric_mouths(faces)
    reader.work=0; raw,issues=reader.read('parts/'+ident)
    features=list(map(feature_record,g.connection_metadata.features))
    decisions=[metadata_decision(p,m['shape'],features,raw) for p,m in sorted(mouths.items())]
    row={'geometry_hashes':hashes,'bounds':bounds,'triangle_count':len(faces),
         'metadata_coverage':str(g.connection_metadata.coverage),'decisions':decisions,
         'reader_issues':[diagnose_issue(i,reader) for i in sorted(issues)]}
    if not mouths: return {**row,'status':'no_complete_geometric_mouth'}
    if issues: return {**row,'status':'independent_reader_unresolved'}
    seats=tuple(tuple(d['seat']) for d in decisions if d['after'])
    if not seats: return {**row,'status':'metadata_conflict'}
    try:
        profile,measure=refined_profile(faces,seats)
        require(verify_cover(faces,profile.boxes),'body cover mismatch')
        witnesses=prove_planes(ident,profile)
    except ValueError as exc:
        return {**row,'status':'unresolved_evidence','detail':str(exc)[:180]}
    return {**row,'status':'geometric_receiver_candidate','profile':{'seats':profile.seats,'boxes':profile.boxes},
            'witnesses':witnesses,'body_measure':measure}


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,research):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog['source']['kind']=='official_release' and catalog['source']['fingerprint']==CATALOG_PIN,'catalog drift')
    require(sha(archive)==GEOMETRY_SHA,'geometry archive drift')
    require(digest(snapshot['sets'])==snapshot['snapshot_sha256'],'snapshot drift')
    a=json.loads((research/'d4a-complex-receiver-evidence.json').read_text())
    b=json.loads((research/'d4b-geometry-mouth-evidence.json').read_text())
    require(digest(a)==D4A_RECORD and digest(b)==D4B_RECORD,'prior record drift')
    controls={k for k,v in a.items() if v['status']=='scoped_receiver_candidate'}
    selected={k for k,v in b.items() if v['status'] in TARGET}-controls
    w=weights(snapshot)
    require(len(selected)==15 and sum(w[k] for k in selected)==445 and len(controls)==13,'scope drift')
    require(not selected&D4A_COMPLEX_RECEIVERS.keys(),'previously active target')
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift')
        names=members(gz,'ldraw/',2*1024*1024*1024);reader=Reader(sz,gz,members(sz,'shadow/',32*1024*1024),names)
        for i,k in enumerate(sorted(selected|controls)):
            if i%16==0: clear_part_geometry_cache(parts);reader.cache.clear()
            try: row=compile_part(k,parts.geometry(k.removesuffix('.dat')),reader,gz,names)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row={'status':'unresolved_evidence','detail':str(exc)[:180]}
            records[k]={**row,'prior_status':b[k]['status'],'inventory_units':w[k],'control':k in controls}
    approved={k for k in selected if records[k]['status']=='geometric_receiver_candidate'}
    reproduced={k for k in controls if records[k]['status']=='geometric_receiver_candidate'}
    prior={k for k in controls if b[k]['status']=='geometric_receiver_candidate'}
    require(len(prior)==5 and prior<=reproduced,'prior geometric control regression')
    for k in reproduced:
        require(all(any(same(p,q) for q in a[k]['profile']['seats']) for p in records[k]['profile']['seats']),'unexpected control seat '+k)
    for k in selected:
        if b[k]['status']=='independent_reader_unresolved':
            require(records[k]['status']=='independent_reader_unresolved','reader omission no longer blocked '+k)
    status=Counter(records[k]['status'] for k in selected)
    summary={'scope':'offline_metadata_diagnostics_not_runtime','d4a_record_sha256':D4A_RECORD,'d4b_record_sha256':D4B_RECORD,
             'catalog_fingerprint':CATALOG_PIN,'geometry_archive_sha256':GEOMETRY_SHA,'shadow_commit':PIN,
             'selected_ids':len(selected),'selected_inventory_units':sum(w[k] for k in selected),
             'status_counts':dict(status),'weighted_status_counts':{s:sum(w[k] for k in selected if records[k]['status']==s) for s in sorted(status)},
             'candidate_ids':len(approved),'candidate_inventory_units':sum(w[k] for k in approved),
             'controls':{k:records[k]['status'] for k in sorted(controls)},'record_sha256':digest(records),'production_profiles_added':0}
    write_json(research/'d4c-metadata-diagnostics.json',records)
    write_json(research/'d4c-metadata-summary.json',summary)
    print('DEV016D4C_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))
    # Exact replay of the previously verified five candidates, not a new
    # automatically admitted result from the isolated-seat experiment.
    require(summary['record_sha256']=='436204a52b8dbd1a3dade61694d1c24ee503f6cd66e532bc9a8a3eb0d6ab75c7','D4C record drift')
    index={'format':'scoped-complex-upright-receivers-v1','catalog_fingerprint':CATALOG_PIN,
           'geometry_archive_sha256':GEOMETRY_SHA,'source_record_sha256':summary['record_sha256'],
           'profiles':{k:records[k]['profile'] for k in sorted(approved)}}
    raw=json.dumps(index,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    require((Path(__file__).resolve().parents[1]/'catalog/verified-geometric-receivers.json').read_bytes()==raw,'D4C exact committed index differs from source replay')
    (research/'d4c-prepared-geometric-receivers.json').write_bytes(raw)
    probe_single_stud(records,selected,archive,research)


def single_stud_reference():
    # Known existing source-bound 1x1 plate; a test fixture, never a part exception.
    supplier=active_supplier('3024.dat')
    require(len(supplier.studs)==1 and supplier.studs[0].anchor==(0,0,0)
            and supplier.studs[0].outward==(0,-1,0),'single stud fixture drift')
    return {'3024.dat':supplier}


def probe_single_stud(records, selected, archive, research):
    # Re-expand only graph failures whose complete geometric and metadata
    # evidence already passed. No source-reader issue or tolerance waiver.
    targets={k for k in selected if records[k]['status']=='unresolved_evidence'
             and records[k].get('detail','').startswith('no graph witness with negative checks on plane ')}
    require(len(targets)==4,'isolated seat study partition drift')
    result={}
    with ZipFile(archive) as gz:
        names=members(gz,'ldraw/',2*1024*1024*1024)
        for k in sorted(targets):
            row=records[k]; seats=tuple(tuple(d['seat']) for d in row['decisions'] if d['after'])
            require(seats and not row['reader_issues'],'unresolved input to witness probe')
            faces,hashes=source_faces(gz,names,k)
            require(hashes==row['geometry_hashes'],'source dependencies changed')
            mouths=geometric_mouths(faces)
            require(all(p in mouths for p in seats),'mouth replay drift')
            profile,measure=refined_profile(faces,seats)
            require(verify_cover(faces,profile.boxes),'body cover mismatch')
            try:
                witnesses=prove_planes(k,profile,reference_suppliers=single_stud_reference())
            except ValueError as exc:
                result[k]={'status':'no_single_stud_witness','detail':str(exc),'inventory_units':row['inventory_units']}
                continue
            result[k]={'status':'single_stud_receiver_candidate','profile':{'seats':profile.seats,'boxes':profile.boxes},
                       'witnesses':witnesses,'body_measure':measure,'geometry_hashes':hashes,'inventory_units':row['inventory_units']}
    approved=[v for v in result.values() if v['status']=='single_stud_receiver_candidate']
    summary={'scope':'offline_alternative_reference_only','selected_ids':len(targets),'selected_inventory_units':sum(records[k]['inventory_units'] for k in targets),
             'candidate_ids':len(approved),'candidate_inventory_units':sum(v['inventory_units'] for v in approved),'record_sha256':digest(result),'production_profiles_added':0}
    write_json(research/'d4c-single-stud-evidence.json',result)
    write_json(research/'d4c-single-stud-summary.json',summary)
    print('DEV016D4C_SINGLE_STUD_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))
    require(summary['record_sha256']=='8dbcea2ecd5623a241215c1f04c7575b8216c4bcb9b2c833e8e132ac305a6d8c','isolated witness record drift')
    index={'format':'scoped-complex-upright-receivers-v1','catalog_fingerprint':CATALOG_PIN,
           'geometry_archive_sha256':GEOMETRY_SHA,'source_record_sha256':summary['record_sha256'],
           'profiles':{k:v['profile'] for k,v in sorted(result.items()) if v['status']=='single_stud_receiver_candidate'}}
    raw=json.dumps(index,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    require((Path(__file__).resolve().parents[1]/'catalog/verified-isolated-receivers.json').read_bytes()==raw,'isolated committed index differs from source replay')
    (research/'d4c-prepared-isolated-receivers.json').write_bytes(raw)


def selftest():
    p=(0,8,0)
    f={'source':'primitive','kind':'stud_receptacle','role':'female','confidence':1.0,'centered':True,
       'caps':'none','occupied':False,'group':None,'freedoms':[],'axis':[0,1,0],
       'sections':[['round',6,4,False]],'position':p}
    d=metadata_decision(p,'round',[f],[])
    assert not d['before'] and d['after'] and d['reason']=='primitive_representation_only'
    for bad in (dict(f,source='ldcad_shadow'),dict(f,occupied=True),dict(f,role='male'),dict(f,axis=[0,-1,0]),
                dict(f,sections=[['round',5,4,False]]),dict(f,sections=[['round',6,3,False]]),dict(f,sections=[['round',6,4,True]])):
        assert not metadata_decision(p,'round',[f,bad],[])['after']
    assert not metadata_decision(p,'square',[f],[])['after']
    assert not metadata_decision(p,'round',[f],[{'position':p,'gender':'M'}])['after']
    authored=dict(f,source='ldcad_shadow',centered=False,caps='one',axis=[0,-1,0],freedoms=['rotate'])
    raw={'position':p,'gender':'F','caps':'one','center':False,'slide':False,'group':'',
         'rotation':[1,0,0,0,1,0,0,0,1],'sections':[['R',6,4]]}
    assert metadata_decision(p,'round',[f,authored],[raw])['after']
    assert not metadata_decision(p,'round',[f,authored],[])['after']
    assert transform_class((1,0,0,0,-1,0,0,0,1))['class']=='orthogonal_reflection'
    assert transform_class((2,0,0,0,1,0,0,0,2))['class']=='scaled_or_sheared'
    assert transform_class((1,0,0,0,0,0,0,0,1))['class']=='singular'
    assert transform_class((1,0,0,0,1,0,0,0,1))['class']=='proper_rigid'
    # Exercise actual reader omissions with a small source archive. The
    # diagnosis must identify the exact line and preserve the original block.
    with TemporaryDirectory() as td:
        shadow,geometry=Path(td)/'s.zip',Path(td)/'g.zip'
        with ZipFile(shadow,'w') as z:
            z.writestr('shadow/p/fixture.dat','0 !LDCAD SNAP_CYL [gender=F] [secs=R 6 4] [caps=one]')
        with ZipFile(geometry,'w') as z:
            z.writestr('ldraw/p/fixture.dat','0 fixture')
            z.writestr('ldraw/parts/reflected.dat','1 16 0 0 0 1 0 0 0 -1 0 0 0 1 fixture.dat')
            z.writestr('ldraw/parts/scaled.dat','1 16 0 0 0 2 0 0 0 1 0 0 0 2 fixture.dat')
        with ZipFile(shadow) as sz,ZipFile(geometry) as gz:
            reader=Reader(sz,gz,members(sz,'shadow/',100000),members(gz,'ldraw/',100000))
            for name,expected in (('reflected','orthogonal_reflection'),('scaled','scaled_or_sheared')):
                path='parts/'+name+'.dat'
                rows,issues=reader.read(path)
                assert not rows and len(issues)==1
                d=diagnose_issue(next(iter(issues)),reader)
                source=d['source_records'][0]
                assert d['path']==path and d['line']==1 and source['resolved_child']=='p/fixture.dat'
                assert source['transform']['class']==expected and len(source['child_connectors'])==1
                assert reader.read(path)==(rows,issues)
    # Isolated nominal seat: larger reference plates collide with unlisted
    # studs; the already reviewed one-stud plate must still pass all negatives.
    profile=checked_profile([(0,8,0)],[((-40,0,-40),(40,8,40))])
    try:
        prove_planes('candidate.dat',profile)
    except ValueError as exc:
        assert str(exc).startswith('no graph witness')
    else:
        raise AssertionError('multi-stud reference unexpectedly admitted')
    assert prove_planes('candidate.dat',profile,reference_suppliers=single_stud_reference())[0]['checks']=={'seated':'pass','gap':'fail','penetration':'fail','duplicate':'fail'}
    print('DEV016D4C metadata provenance, transform diagnostics and isolated seat fixture PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('catalog','geometry','shadow','parts-list','shadow-dir','snapshot','research'):
        p.add_argument('--'+name,type=Path)
    a=p.parse_args();selftest()
    if a.geometry:
        require(all(getattr(a,n.replace('-','_')) for n in ('catalog','shadow','parts-list','shadow-dir','snapshot','research')),'missing source inputs')
        run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.research)
