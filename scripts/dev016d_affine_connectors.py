#!/usr/bin/env python3
"""D4D offline study: source-declared round axial affine inheritance.

LDCad SNAP_CYL semantics: https://www.melkert.net/LDCad/tech/meta
Only circular single-section cylinders, radius unchanged. No general
mirroring of keyed geometry, radial scaling, shear, or runtime activation.
"""
import argparse
import json
from collections import Counter
from math import sqrt, isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from connection_profiles import Pose, apply, multiply, determinant, transform, near
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same
from dev016b_stud_compiler import feature_record, xyz
from dev016d_complex_receivers import refined_profile, weights
from dev016d_geometry_mouths import geometric_mouths
from dev016d_metadata_diagnostics import metadata_decision, primitive_observation, single_stud_reference
from dev016d_multilevel_seats import GEOMETRY_SHA, verify_cover
from dev016d_receiver_compiler import prove_planes
from read_shadow_connectors import Reader

D4C_RECORD='436204a52b8dbd1a3dade61694d1c24ee503f6cd66e532bc9a8a3eb0d6ab75c7'


def affine_round(item, position, matrix):
    s=item['sections']
    require(item['kind']=='cylinder' and len(s)==1 and s[0][0]=='R'
            and not item['center'] and not item['slide'] and not item['group'], 'unsupported cylinder scope')
    # The transform is tested in the local cylinder frame, not global Y.
    old=Pose(item['position'],item['rotation'])
    m=multiply(matrix,old.rotation)
    cols=[m[i::3] for i in range(3)]
    lengths=[sqrt(sum(v*v for v in c)) for c in cols]
    require(all(isfinite(v) and v>0 for v in lengths),'singular or nonfinite transform')
    require(near(lengths[0],1) and near(lengths[2],1),'radial scale not supported')
    require(all(near(sum(x*y for x,y in zip(cols[i],cols[j])),0) for i,j in ((0,1),(0,2),(1,2))), 'shear not supported')
    axial=lengths[1]
    require(near(axial,1) or item['scale'].lower()=='yonly','axial scale not declared')
    r=tuple(m[i]/lengths[i%3] for i in range(9))
    if determinant(r)<0:
        require(item['mirror'].lower()=='cor','reflection not declared')
        # Flip a radial axis, never the cylinder axis or cap ordering.
        r=tuple(-v if i%3==0 else v for i,v in enumerate(r))
    p=Pose(transform(position,matrix,old.position),r)
    length=s[0][2]*axial
    require(isfinite(length) and 0<length<=640,'scaled cylinder length budget')
    return {**item,'position':list(p.position),'rotation':list(p.rotation),
            'sections':[['R',s[0][1],length]],'affine_round':True}


class AffineReader(Reader):
    def __init__(self,*args):
        super().__init__(*args)
        self.repairs={}

    def affine_rows(self,child,position,matrix,source):
        # Atomic: a mixed unsupported reference is still unresolved.
        result=[affine_round(c,position,matrix) for c in child]
        self.repairs[source]={'matrix':matrix,'position':position,'before':child,'after':result}
        return result


def exact(a,b):
    return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))


def open_end(c):
    """Female caps=a closes the origin; the open end is along -Y.

    Keep original metadata intact. This is only an additional observation
    of the independently proven mouth, not a new authored mating rule.
    """
    s=c['sections']
    if (not c.get('affine_round') or c['gender']!='F' or c['caps']!='a'
            or len(s)!=1 or s[0][0]!='R' or not near(s[0][1],6)
            or s[0][2]<4 or c['center'] or c['slide'] or c['group']):
        return None
    p=Pose(c['position'],c['rotation'])
    # -Y along the original cylinder points out of the open underside.
    if not exact(apply(p.rotation,(0,-1,0)),(0,1,0)): return None
    return p.point((0,-s[0][2],0))


def decision(seat,shape,features,raw):
    # An affine cylinder at its open end may corroborate a primitive only
    # if its full length and exact centre independently agree. Do not ignore
    # incompatible authored records or transformed males at this mouth.
    matches=[]; remaining=[]; incompatible=[]
    for c in raw:
        end=open_end(c)
        if end is not None and exact(end,seat):
            if any(primitive_observation(f,shape) and exact(f['position'],seat)
                   and near(f['sections'][0][2],c['sections'][0][2]) for f in features):
                matches.append(c)
                continue
            incompatible.append(c)
        remaining.append(c)
    d=metadata_decision(seat,shape,features,remaining)
    return {**d,'after':d['after'] and not incompatible,'affine_open_end_matches':matches,'unmatched_affine_open_ends':incompatible}


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,research):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog['source']['kind']=='official_release' and catalog['source']['fingerprint']==CATALOG_PIN,'catalog drift')
    require(sha(archive)==GEOMETRY_SHA,'geometry archive drift')
    require(digest(snapshot['sets'])==snapshot['snapshot_sha256'],'snapshot drift')
    prior=json.loads((research/'d4c-metadata-diagnostics.json').read_text())
    require(digest(prior)==D4C_RECORD,'D4C record drift')
    targets={k:v for k,v in prior.items() if not v['control'] and v['status']=='independent_reader_unresolved'}
    w=weights(snapshot)
    require(len(targets)==6 and sum(w[k] for k in targets)==248,'affine scope drift')
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift')
        names=members(gz,'ldraw/',2*1024*1024*1024); sn=members(sz,'shadow/',32*1024*1024)
        for k,old in sorted(targets.items()):
            clear_part_geometry_cache(parts)
            reader=AffineReader(sz,gz,sn,names)
            row={'inventory_units':w[k]};records[k]=row
            try:
                g=parts.geometry(k.removesuffix('.dat'))
                require(g.complete and g.bounds,'partial geometry')
                faces,hashes=source_faces(gz,names,k)
                require(hashes==old['geometry_hashes'],'geometry dependency drift')
                bounds=tuple(tuple(fn(p[i] for tri in faces for p in tri) for i in range(3)) for fn in (min,max))
                require(all(same(a,b) for a,b in zip(bounds,(xyz(g.bounds.min),xyz(g.bounds.max)))),'independent bounds mismatch')
                raw,issues=reader.read('parts/'+k)
                expected={v['issue'].rsplit(':',1)[0] for v in old['reader_issues']}
                row.update(repairs=reader.repairs,reader_issues=sorted(issues),geometry_hashes=hashes)
                if issues or set(reader.repairs)!=expected:
                    row['status']='unresolved_reader';continue
                features=list(map(feature_record,g.connection_metadata.features))
                mouths=geometric_mouths(faces)
                ds=[decision(p,m['shape'],features,raw) for p,m in sorted(mouths.items())]
                row['decisions']=ds
                seats=tuple(tuple(d['seat']) for d in ds if d['after'])
                if not seats: row['status']='no_corroborated_mouth';continue
                profile,measure=refined_profile(faces,seats)
                require(verify_cover(faces,profile.boxes),'body cover mismatch')
                try: witnesses=prove_planes(k,profile)
                except ValueError: witnesses=prove_planes(k,profile,reference_suppliers=single_stud_reference())
                row.update(status='affine_receiver_candidate',profile={'seats':profile.seats,'boxes':profile.boxes},
                           witnesses=witnesses,body_measure=measure)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row.update(status='unresolved_evidence',detail=str(exc)[:180])
    approved=[v for v in records.values() if v['status']=='affine_receiver_candidate']
    summary={'scope':'offline_affine_round_source_study_not_runtime','selected_ids':len(targets),'selected_inventory_units':sum(w[k] for k in targets),
             'status_counts':dict(Counter(v['status'] for v in records.values())),
             'candidate_ids':len(approved),'candidate_inventory_units':sum(v['inventory_units'] for v in approved),
             'record_sha256':digest(records),'production_profiles_added':0}
    write_json(research/'d4d-affine-evidence.json',records)
    write_json(research/'d4d-affine-summary.json',summary)
    print('DEV016D4D_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))
    require(summary['record_sha256']=='b172ea285154e3d88ecdc0eb89cd96c2006a1371ffeb44f64247e6c189ff4418','D4D record drift')
    index={'format':'scoped-complex-upright-receivers-v1','catalog_fingerprint':CATALOG_PIN,
           'geometry_archive_sha256':GEOMETRY_SHA,'source_record_sha256':summary['record_sha256'],
           'profiles':{k:v['profile'] for k,v in sorted(records.items()) if v['status']=='affine_receiver_candidate'}}
    raw=json.dumps(index,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    require((Path(__file__).resolve().parents[1]/'catalog/verified-affine-receivers.json').read_bytes()==raw,'D4D exact committed index differs from source replay')
    (research/'d4d-prepared-affine-receivers.json').write_bytes(raw)


def selftest():
    with TemporaryDirectory() as td:
        s,g=Path(td)/'s.zip',Path(td)/'g.zip'
        with ZipFile(s,'w') as z:
            z.writestr('shadow/p/fixture.dat','0 !LDCAD SNAP_CYL [gender=F] [secs=R 6 4] [caps=a] [mirror=cor] [scale=YOnly]')
        cases={'mirror':'1 0 0 0 -1 0 0 0 1','scale':'-1 0 0 0 -1.25 0 0 0 1',
               'radial':'2 0 0 0 -1 0 0 0 2','shear':'1 0.1 0 0 -1 0 0 0 1','singular':'1 0 0 0 0 0 0 0 1'}
        with ZipFile(g,'w') as z:
            z.writestr('ldraw/p/fixture.dat','0 fixture')
            for k,m in cases.items(): z.writestr('ldraw/parts/'+k+'.dat','1 16 0 4 0 '+m+' fixture.dat')
        with ZipFile(s) as sz,ZipFile(g) as gz:
            sn,gn=members(sz,'shadow/',100000),members(gz,'ldraw/',100000)
            a=AffineReader(sz,gz,sn,gn); legacy=Reader(sz,gz,sn,gn)
            for k in cases:
                path='parts/'+k+'.dat'
                rows,issues=a.read(path)
                assert not legacy.read(path)[0] and legacy.read(path)[1]
                if k not in ('mirror','scale'):
                    assert not rows and issues;continue
                assert len(rows)==1 and not issues
                c=rows[0];length=4 if k=='mirror' else 5
                p=(0,4+length,0)
                assert c['sections']==[['R',6,length]] and exact(open_end(c),p)
                f={'source':'primitive','kind':'stud_receptacle','role':'female','confidence':1,'centered':True,
                   'caps':'none','occupied':False,'group':None,'freedoms':[],'axis':[0,1,0],
                   'sections':[['round',6,length,False]],'position':p}
                assert decision(p,'round',[f],[c])['after']
                assert not decision(p,'round',[],[c])['after']
                assert not decision(p,'round',[dict(f,sections=[['round',6,length+1,False]])],[c])['after']
                assert not decision(p,'round',[f,dict(f,source='ldcad_shadow',role='male')],[c])['after']
            child=legacy.read('p/fixture.dat')[0][0]
            for item,m in ((dict(child,mirror='none'),(1,0,0,0,-1,0,0,0,1)),
                           (dict(child,scale='none'),(1,0,0,0,2,0,0,0,1)),
                           (dict(child,sections=[['A',6,4]]),(1,0,0,0,-1,0,0,0,1))):
                try: affine_round(item,(0,0,0),m)
                except ValueError: pass
                else: raise AssertionError('undeclared affine transform accepted')
    print('DEV016D4D affine inheritance, independent open-end corroboration and negative tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('catalog','geometry','shadow','parts-list','shadow-dir','snapshot','research'): p.add_argument('--'+name,type=Path)
    a=p.parse_args();selftest()
    if a.geometry:
        require(all(getattr(a,n.replace('-','_')) for n in ('catalog','shadow','parts-list','shadow-dir','snapshot','research')),'missing source inputs')
        run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.research)
