#!/usr/bin/env python3
"""D4E offline identity inheritance study, not production admission.

A declared alias must be an untransformed colour-16 wrapper at every
link to an active root. Compare actual source triangles and independent
connector records. Pattern grouping alone never implies identity.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from connection_profiles import D4_SCOPED_STUD_IDS
from dev016d_mechanical_graph import d3c_context
from dev016a_baseline import require, write_json
from dev016a_normalize import digest, normalize, identity_alias
from dev016b_bottom_seats import source_faces
from dev016b_stud_compiler import feature_record
from dev016d_complex_receivers import weights
from dev016d_multilevel_seats import GEOMETRY_SHA
from read_shadow_connectors import Reader

MAPPING='5e066366f4d800d6ecd4bd0b55dac06e1707da7100c3bd9485a44cb9c625a64c'


def partition(normal, active, snapshot):
    require(len(normal)==25235 and len(active)==2559 and active<=normal.keys(),'active scope drift')
    w=weights(snapshot)
    require(sum(w.values())==11899 and sum(w[k] for k in active)==7032,'inventory drift')
    candidates={k:v for k,v in normal.items() if k not in active and v['normalized_id'] in active
                and v['class']==v['normalized_class']=='physical_part_candidate'
                and v['reason'] in ('declared_identity_alias','documented_pattern_base')}
    aliases={k:v['normalized_id'] for k,v in candidates.items() if v['reason']=='declared_identity_alias'}
    patterns={k:v['normalized_id'] for k,v in candidates.items() if v['reason']=='documented_pattern_base'}
    require(len(aliases)==180 and len(patterns)==3040 and not sum(w[k] for k in candidates),'variant partition drift')
    return aliases,patterns


def wrapper_chain(gz,names,normal,ident,root):
    path=[]; seen=set(); k=ident
    while k!=root:
        require(k not in seen and len(path)<32,'alias cycle/depth')
        seen.add(k)
        row=normal[k]
        require(row['reason']=='declared_identity_alias' and row['class']=='physical_part_candidate','nonidentity link')
        raw=gz.read(names['parts/'+k]); text=raw.decode('utf-8-sig')
        # Do not silently interpret geometry-altering conditional directives.
        require(not any(x.upper() in ('!TEXMAP','!DATA','INVERTNEXT') for line in text.splitlines()
                        if line.startswith('0 ') for x in line.split()[1:]),'conditional wrapper')
        target=identity_alias(text,normal)
        require(target is not None and target==row['target'],'not exact identity wrapper')
        path.append({'id':k,'target':target,'sha256':sha256(raw).hexdigest()});k=target
    require(bool(path),'empty identity chain')
    return path


def surface_signature(faces):
    # Exact numeric coordinates, not rounded/tolerance-expanded. Ignore only
    # triangle winding and ordering, not multiplicity or different tessellation.
    def vertex(p): return tuple(0.0 if x==0 else float(x) for x in p)
    return digest(sorted(tuple(sorted(vertex(p) for p in tri)) for tri in faces))


def raw_signature(rows):
    # Preserve all authored connector parameters, including group, ID,
    # axis, scale, mirror and caps. Only source location is nonsemantic.
    return digest(sorted(json.dumps({k:v for k,v in row.items() if k!='source'},sort_keys=True) for row in rows))


def typed_signature(g):
    require(g.complete and g.bounds and str(g.connection_metadata.coverage)=='complete','partial typed geometry/metadata')
    def vec(p): return tuple(float(x) for x in (p.x,p.y,p.z))
    rows=[]
    for f in g.connection_metadata.features:
        require(hasattr(f.profile,'sections'),'unreviewed typed connector family')
        r=feature_record(f)
        r.update(position=vec(f.position),axis=vec(f.axis),confidence=float(f.confidence),length=float(f.length),
                 sections=[(str(s.shape),float(s.radius),float(s.length),bool(s.flexible)) for s in f.profile.sections])
        rows.append(json.dumps(r,sort_keys=True,allow_nan=False))
    return digest({'bounds':[vec(g.bounds.min),vec(g.bounds.max)],'features':sorted(rows)})


def inspect(ident,parts,reader,gz,names):
    faces,hashes=source_faces(gz,names,ident)
    reader.work=0; raw,issues=reader.read('parts/'+ident)
    require(not issues,'unresolved independent reader')
    require(bool(raw),'no independent connector records')
    return {'surface_sha256':surface_signature(faces),'triangles':len(faces),
            'raw_connector_sha256':raw_signature(raw),'raw_connector_count':len(raw),
            'typed_sha256':typed_signature(parts.geometry(ident.removesuffix('.dat'))),
            'geometry_hashes':hashes}


def equivalent(a,b):
    return all(a[k]==b[k] for k in ('surface_sha256','triangles','raw_connector_sha256','raw_connector_count','typed_sha256'))


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,research):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog['source']['kind']=='official_release' and catalog['source']['fingerprint']==CATALOG_PIN,'catalog drift')
    require(sha(archive)==GEOMETRY_SHA and digest(snapshot['sets'])==snapshot['snapshot_sha256'],'source/snapshot drift')
    active=set(D4_SCOPED_STUD_IDS)|set(d3c_context().boxes)
    eligible={k:v for k,v in catalog['parts'].items() if v['usable_as_model_part']}
    n=normalize(archive,catalog,{k:{'reader_status':'no_data','production_profile':k in active} for k in eligible})
    require(n['mapping_sha256']==snapshot['normalization_mapping_sha256']==MAPPING,'normalization drift')
    normal=n['records']; aliases,patterns=partition(normal,active,snapshot)
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);records={}; roots={}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift')
        names=members(gz,'ldraw/',2*1024*1024*1024); sn=members(sz,'shadow/',32*1024*1024)
        for i,(ident,root) in enumerate(sorted(aliases.items())):
            if i%16==0: clear_part_geometry_cache(parts)
            reader=Reader(sz,gz,sn,names)
            row={'root':root};records[ident]=row
            try:
                row['chain']=wrapper_chain(gz,names,normal,ident,root)
                if root not in roots:
                    roots[root]=inspect(root,parts,reader,gz,names)
                row['variant']=inspect(ident,parts,reader,gz,names)
                row['status']='identity_candidate' if equivalent(row['variant'],roots[root]) else 'geometry_or_metadata_mismatch'
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row.update(status='unresolved_evidence',detail=str(exc)[:180])
    accepted={k:v['root'] for k,v in records.items() if v['status']=='identity_candidate'}
    summary={'scope':'offline_identity_alias_study_not_runtime','catalog_fingerprint':CATALOG_PIN,
             'geometry_archive_sha256':GEOMETRY_SHA,'shadow_commit':PIN,'normalization_mapping_sha256':MAPPING,
             'active_ids':len(active),'selected_alias_ids':len(aliases),'pattern_ids_deferred':len(patterns),
             'candidate_ids':len(accepted),'candidate_inventory_units':0,'status_counts':dict(Counter(v['status'] for v in records.values())),
             'record_sha256':digest({'roots':roots,'aliases':records}),'candidate_mapping_sha256':digest(accepted),'production_profiles_added':0}
    write_json(research/'d4e-identity-evidence.json',{'roots':roots,'aliases':records})
    write_json(research/'d4e-identity-candidates.json',accepted)
    write_json(research/'d4e-identity-summary.json',summary)
    print('DEV016D4E_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))
    require(summary['record_sha256']=='0dfc00ba8eb13afb43d45e5bd985b3503e015e25b54d244d4f4a1af99848f904','D4E record drift')
    index={'format':'verified-identity-aliases-v1','catalog_fingerprint':CATALOG_PIN,
           'source_record_sha256':summary['record_sha256'],'aliases':accepted}
    raw=json.dumps(index,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    require((Path(__file__).resolve().parents[1]/'catalog/verified-identity-aliases.json').read_bytes()==raw,'D4E exact committed index differs from source replay')
    (research/'d4e-prepared-identity-aliases.json').write_bytes(raw)


def selftest():
    with TemporaryDirectory() as td:
        p=Path(td)/'source.zip'
        wrapper='1 16 0 0 0 1 0 0 0 1 0 0 0 1 root.dat'
        with ZipFile(p,'w') as z:
            z.writestr('ldraw/parts/root.dat','3 16 0 0 0 6 0 0 0 0 6')
            z.writestr('ldraw/parts/alias.dat',wrapper)
            z.writestr('ldraw/parts/chain.dat',wrapper.replace('root.dat','alias.dat'))
            z.writestr('ldraw/parts/shift.dat',wrapper.replace('16 0 0 0','16 1 0 0'))
            z.writestr('ldraw/parts/extra.dat',wrapper+'\n3 16 0 0 0 6 0 0 0 0 6')
            z.writestr('ldraw/parts/pattern.dat',wrapper)
        normal={k+'.dat':{'reason':'declared_identity_alias','class':'physical_part_candidate','target':'root.dat'}
                for k in ('alias','chain','shift','extra','pattern')}
        normal['root.dat']={'reason':'separate_id','class':'physical_part_candidate','target':'root.dat'}
        normal['chain.dat']['target']='alias.dat';normal['pattern.dat']['reason']='documented_pattern_base'
        with ZipFile(p) as z:
            names=members(z,'ldraw/',100000)
            assert len(wrapper_chain(z,names,normal,'chain.dat','root.dat'))==2
            root,_=source_faces(z,names,'root.dat'); alias,_=source_faces(z,names,'chain.dat')
            assert surface_signature(root)==surface_signature(alias)==surface_signature([tuple(reversed(root[0]))])
            assert surface_signature(root)!=surface_signature(root+root)
            for k in ('shift','extra','pattern'):
                try: wrapper_chain(z,names,normal,k+'.dat','root.dat')
                except ValueError: pass
                else: raise AssertionError('unverified variant admitted')
    r={'position':[0,0,0],'gender':'F','sections':[['R',6,4]],'source':'a:1','caps':'one'}
    assert raw_signature([r])==raw_signature([dict(r,source='b:2')])
    assert raw_signature([r])!=raw_signature([dict(r,caps='none')])
    print('DEV016D4E identity wrapper, exact surface and metadata negative tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('catalog','geometry','shadow','parts-list','shadow-dir','snapshot','research'): p.add_argument('--'+name,type=Path)
    a=p.parse_args();selftest()
    if a.geometry:
        require(all(getattr(a,n.replace('-','_')) for n in ('catalog','shadow','parts-list','shadow-dir','snapshot','research')),'missing source inputs')
        run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.research)
