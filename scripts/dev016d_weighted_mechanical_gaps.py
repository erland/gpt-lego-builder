#!/usr/bin/env python3
"""D5A: reproducible exact-ID weighted gap triage from pinned C5 evidence.

A metadata family or a source witness is an opportunity, never a runtime
approval. Do not inherit evidence from a normalized root to an inactive ID.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN
from connection_profiles import D4_SCOPED_STUD_IDS, verified_aliases
from dev016d_mechanical_graph import d3c_context
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016d_complex_receivers import weights
from dev016c_technic_pins import friction_verdict, verdict
from dev016d_mechanical_seats import nominal_seat
from connection_profiles import Pose
from mechanical_profiles import pose_of

C1='5ad527af26b54a6a550f9b049f2653806399ca08449b65ce6bb20c9bc4498df3'
PINS='915ca20b1f4f323d5940ea8fb1b717e774a36f27f3813a14904d5963b2f56bb2'
AXLES='fd332907ad8e59de3ddd0a56c0b3cffb50db63924cdb75538c4c0e3f5f5fbafe'
SNAPSHOT='18ea0b968b82cd45f3ea1c96f5eae6bb418bebba1bb240d0f9cfe5eb5d5aef60'


def classify(row, conditional=False):
    if conditional: return 'measured_elastic_interference'
    if row is None: return 'no_exact_source_record'
    if row['status']!='mechanical_candidate': return row['status']
    authored=[f for f in row['mechanical_features'] if f.get('source') in ('ldcad_shadow','ldcad_inline')
              and f.get('confidence')==1 and not f.get('occupied') and not f.get('group')]
    male=[f for f in authored if f['role']=='male' and f['kind'] in ('pin','axle')]
    if any(any(s[3] for s in f['sections']) for f in male):
        return 'flexible_axial_metadata_needs_fit_evidence'
    if any(f['kind']=='axle' and len(f['sections'])==1 and f['sections'][0][0]=='axle' for f in male):
        return 'rigid_single_section_axle'
    if male: return 'other_rigid_axial_male'
    if any(f['kind']=='axle_hole' for f in authored): return 'keyed_receiver'
    if any(f['kind']=='pin_hole' for f in authored): return 'round_receiver'
    return 'other_mechanical_metadata'


def run(archive,snapshot):
    require(digest(snapshot['sets'])==snapshot['snapshot_sha256']==SNAPSHOT,'frozen basket drift')
    active=set(D4_SCOPED_STUD_IDS)|set(d3c_context().boxes)|set(verified_aliases())
    w=weights(snapshot)
    require(len(active)==2672 and sum(w.values())==11899 and sum(w[k] for k in active)==7032,'D4 baseline drift')
    with ZipFile(archive) as z:
        data=[]
        for name,expected in (('mechanical-wheel',C1),('technic-pin',PINS),('technic-axle',AXLES)):
            d=json.loads(z.read('full/'+name+'-evidence.json'))
            require(digest(d)==expected and d['catalog_fingerprint']==CATALOG_PIN and d['shadow_commit']==PIN,'source drift: '+name)
            data.append(d)
    c1,pins,axles=data
    require(pins['c1_record_sha256']==axles['c1_record_sha256']==C1,'source lineage drift')
    conditional=set();excess=[]
    for r in pins['conditional_friction_pairs']:
        m=pins['friction_pins'][r['pin']][r['pin_half_index']];h=pins['holes'][r['hole']][r['hole_end_index']]
        require(friction_verdict(m,h)=='elastic_fit_unverified' and verdict(m,h)=='interference','friction proof changed')
        require(nominal_seat('pin',m,h,Pose(),pose_of(r,'pin'),'male','hole') is None,'elastic candidate admitted')
        conditional.add(r['pin']);excess.append(r['radial_envelope_excess_ldu'])
    require(len(excess)==474,'historical friction partition drift')
    records={};counts=Counter();units=Counter()
    for k in sorted((set(c1['records'])|set(w))-active):
        row=c1['records'].get(k);family=classify(row,k in conditional)
        counts[family]+=1;units[family]+=w[k]
        if w[k] or family=='rigid_single_section_axle':
            records[k]={'family':family,'inventory_units':w[k],
                        'source_status':row['status'] if row else 'absent',
                        'pin_observations':sorted({x['reason'] for x in pins['records'].get(k,{}).get('observations',[])}),
                        'axle_observations':sorted({x['reason'] for x in axles['records'].get(k,{}).get('observations',[])})}
    require(sum(units.values())==4867,'gap partition drift')
    rigid=[k for k,v in records.items() if v['family']=='rigid_single_section_axle']
    return {'scope':'offline weighted triage only, not verified usability','catalog_fingerprint':CATALOG_PIN,
            'source_record_sha256':{'c1':C1,'pins':PINS,'axles':AXLES},'snapshot_sha256':SNAPSHOT,
            'active_exact_ids':len(active),'active_inventory_units':7032,'inventory_denominator':11899,
            'gap_inventory_units':4867,'family_counts':dict(counts),'family_inventory_units':dict(units),
            'friction_replay':{'strict_rejected_pairs':len(excess),'male_ids':sorted(conditional),
                               'radial_excess_ldu_min':min(excess),'radial_excess_ldu_max':max(excess)},
            'rigid_axle_study':{'ids':rigid,'inventory_units':sum(w[k] for k in rigid)},
            'weighted_records':records,'production_profiles_added':0}


def selftest():
    f={'source':'ldcad_shadow','confidence':1,'role':'male','kind':'axle','sections':[['axle',6,40,False]]}
    row={'status':'mechanical_candidate','mechanical_features':[f]}
    assert classify(row)=='rigid_single_section_axle'
    assert classify(row,True)=='measured_elastic_interference'
    assert classify(dict(row,mechanical_features=[dict(f,sections=[['round',6.25,2,True],['axle',6,20,False]])]))=='flexible_axial_metadata_needs_fit_evidence'
    assert classify(dict(row,mechanical_features=[dict(f,source='primitive')]))=='other_mechanical_metadata'
    assert classify(dict(row,status='partial_metadata_or_geometry'))=='partial_metadata_or_geometry'
    assert classify(None)=='no_exact_source_record'
    print('DEV016D5A weighted family classification PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path);p.add_argument('--snapshot',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args();selftest()
    if a.archive:
        require(a.snapshot and a.output,'missing replay inputs')
        report=run(a.archive,json.loads(a.snapshot.read_text()));write_json(a.output,report)
        print(json.dumps({k:v for k,v in report.items() if k!='weighted_records'},sort_keys=True))
