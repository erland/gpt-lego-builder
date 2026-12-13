#!/usr/bin/env python3
"""D5D: bounded round-receiver study using the existing C3A pin proof.

Archived C1 metadata partitions the full inactive family. Only the exact
20 LDU counterbore profile is replayed against pinned source geometry.
Endpoint-authored metadata uses its documented axial midpoint without
inventing reverse orientations. No runtime activation or new fit criteria.
"""
import argparse
from collections import Counter
from copy import deepcopy
import json
from math import sqrt
from pathlib import Path
from zipfile import ZipFile

from audit_shadow_sources import CATALOG_PIN, PIN, members, sha
from assembly_graph import analyze
from connection_profiles import D4_SCOPED_STUD_IDS, Pose, apply, near, verified_aliases
from mechanical_profiles import MechanicalProfiles, runtime_context, frame_box, same_box, pose_of, add, scale, axis_frame
from dev016a_baseline import require, write_json
from dev016a_normalize import digest
from dev016b_bottom_seats import source_faces, same
from dev016b_stud_compiler import feature_record, xyz
from dev016c_technic_pins import PIN_PROFILE, HOLE_PROFILE, authored, pin_half, hole_end, witness
from dev016c_wheel_family import MECHANICAL
from dev016d_complex_receivers import weights, mouth, compile_part, prepared_index
from dev016d_mechanical_graph import node, d3c_index, d3c_context
from dev016d_mechanical_seats import replay_pair, rotate_at_opening
from dev016d_multilevel_seats import GEOMETRY_SHA
from dev016d_weighted_mechanical_gaps import classify, C1, PINS, SNAPSHOT
from read_shadow_connectors import Reader

ROOT=Path(__file__).resolve().parents[1]
SCOPE='799cd1d1cf828b5800a5862151a3f19aaec0b7a84a9a41c2fc843677a73d3843'
ARCHIVE='2631f1675e41327c2d80de2ad1cb8ca7f5d134e8c56d3242e71a7cdf4117913d'


def active_ids():
    return set(D4_SCOPED_STUD_IDS)|set(verified_aliases())|set(d3c_context().boxes)


def receivers(row):
    return [f for f in row['mechanical_features'] if f['kind']=='pin_hole' and f['role']=='female'
            and f.get('source') in ('ldcad_shadow','ldcad_inline') and f.get('confidence')==1
            and not f.get('occupied') and not f.get('group')]


def eligible(f):
    # Only an exact symmetric R8/2 R6/16 R8/2 profile. Reuse the existing
    # metadata gate; only the position convention may differ.
    return (isinstance(f.get('centered'),bool)
            and [tuple(s) for s in f.get('sections',[])]==HOLE_PROFILE
            and authored(dict(f,centered=True),'female',HOLE_PROFILE))


def metadata_bucket(fs):
    if any(eligible(f) for f in fs): return 'standard_20_ldu'
    radii=[{s[1] for s in f['sections'] if s[0]=='round'} for f in fs]
    if any({6,4}<=r for r in radii): return 'stepped_round_r6_r4'
    if any(4 in r for r in radii): return 'other_round_r4'
    if any({8,6}<=r for r in radii): return 'other_round_r8_r6'
    if fs and all(f['sections'] and all(s[0]=='square' for s in f['sections']) for f in fs):
        return 'square_only'
    return 'other_pin_hole_metadata'


def scope_from_archive(archive,snapshot):
    require(sha(archive)==ARCHIVE,'C5 archive drift')
    with ZipFile(archive) as z:
        c1=json.loads(z.read('full/mechanical-wheel-evidence.json'))
        pins=json.loads(z.read('full/technic-pin-evidence.json'))
    require(digest(c1)==C1 and digest(pins)==PINS and pins['c1_record_sha256']==C1,'source lineage drift')
    active=active_ids();w=weights(snapshot)
    ids=sorted(k for k,r in c1['records'].items() if k not in active and classify(r)=='round_receiver')
    centered=[];endpoint=[];counts=Counter();units=Counter();weighted={}
    for k in ids:
        fs=receivers(c1['records'][k]);label=metadata_bucket(fs)
        if any(eligible(f) and f['centered'] for f in fs): centered.append(k)
        if any(eligible(f) and not f['centered'] for f in fs): endpoint.append(k)
        counts[label]+=1;units[label]+=w[k]
        if w[k]: weighted[k]=[w[k],label]
    return {'c1_record_sha256':C1,'c3a_record_sha256':PINS,'family_ids_sha256':digest(ids),
            'family_ids':len(ids),'family_inventory_units':sum(w[k] for k in ids),
            'centered_targets':centered,'endpoint_targets':endpoint,
            'male_controls':sorted(set(pins['pins'])&active),
            'metadata_bucket_counts':dict(counts),'metadata_bucket_inventory_units':dict(units),
            'weighted_records':weighted}


def load_scope():
    scope=json.loads((ROOT/'docs/evidence/dev016d-d5d-source-scope.json').read_text())
    require(digest(scope)==SCOPE,'committed D5D scope drift')
    return scope


def check_snapshot(snapshot,scope):
    require(digest(snapshot['sets'])==snapshot['snapshot_sha256']==SNAPSHOT,'inventory drift')
    active=active_ids();w=weights(snapshot)
    require(len(active)==2672 and sum(w[k] for k in active)==7032 and sum(w.values())==11899,'baseline drift')
    selected=set(scope['centered_targets'])|set(scope['endpoint_targets'])
    require(len(selected)==144 and sum(w[k] for k in selected)==43 and not selected&active,'study scope drift')
    require(all(w[k]==r[0] and k not in active for k,r in scope['weighted_records'].items())
            and sum(r[0] for r in scope['weighted_records'].values())==601,'weighted source scope drift')
    return w,selected


def frames(f,source_midpoint):
    axis=tuple(f['axis']);axis_frame(axis)
    p=tuple(f['position'])
    if f['centered']:
        require(same(p,source_midpoint),'centered source frame mismatch')
        return [(p,axis),(p,scale(axis,-1))]
    # pyldraw3 ConnectionFeature.axial_midpoint: noncentered position
    # denotes the start of [0,length] along axis. Do not invent a reverse
    # direction for a noncentered authored interface.
    require(f['length']==20 and same(add(p,scale(axis,10)),source_midpoint),'endpoint frame mismatch')
    return [(tuple(source_midpoint),axis)]


def geometry(parts,gz,names,k):
    g=parts.geometry(k.removesuffix('.dat'))
    require(g.complete and g.bounds and str(g.connection_metadata.coverage)=='complete','partial source')
    faces,hashes=source_faces(gz,names,k)
    b=tuple(tuple(fn(p[i] for t in faces for p in t) for i in range(3)) for fn in (min,max))
    require(all(same(p,q) for p,q in zip(b,(xyz(g.bounds.min),xyz(g.bounds.max)))),'independent bounds mismatch')
    return g,faces,hashes


def reviewed_male(parts,gz,names,k,ctx):
    g,faces,hashes=geometry(parts,gz,names,k);proofs=[]
    for f in map(feature_record,g.connection_metadata.features):
        if not authored(f,'male',PIN_PROFILE): continue
        for direction in (tuple(f['axis']),scale(f['axis'],-1)):
            p,obs=pin_half(faces,tuple(f['position']),direction)
            if p and same_box(frame_box(p['anchor'],p['outward'],p['bounds']),ctx.boxes[k]):
                proofs.append({**p,'geometry_hashes':hashes})
    # Only already reviewed compact interfaces may be counterparts.
    out=[]
    for m in ctx.male_interfaces[k]:
        found=next((p for p in proofs if all(near(x,y) for key in ('anchor','outward') for x,y in zip(p[key],m[key]))),None)
        require(found is not None,'reviewed pin geometry drift '+k)
        if found not in out: out.append(found)
    require(out,'no reviewed rigid pin')
    return out


def receiver(parts,gz,names,k,scope):
    g,faces,hashes=geometry(parts,gz,names,k);fs=[(feature_record(f),f) for f in g.connection_metadata.features]
    require(classify({'status':'mechanical_candidate','mechanical_features':[r for r,_ in fs if r['kind'] in MECHANICAL]})=='round_receiver',
            'fresh family drift '+k)
    selected=[(r,f) for r,f in fs if eligible(r)]
    require(any(r['centered'] for r,_ in selected)==(k in scope['centered_targets'])
            and any(not r['centered'] for r,_ in selected)==(k in scope['endpoint_targets']),'fresh metadata drift '+k)
    observations=[];proofs=[];seen=set()
    for r,f in selected:
        try:
            poses=frames(r,xyz(f.axial_midpoint))
        except (ValueError,AssertionError) as exc:
            observations.append({'source_feature':r,'reason':str(exc)[:180]});continue
        for center,axis in poses:
            key=center,axis
            if key in seen: continue
            seen.add(key)
            try:
                p,obs=hole_end(faces,center,axis)
            except (ValueError,AssertionError) as exc:
                p=None;obs={'reason':str(exc)[:180]}
            observations.append({'source_feature':r,'center':center,'axis':axis,**obs})
            if p: proofs.append({**p,'geometry_hashes':hashes})
    if proofs and not all(same_box(frame_box(proofs[0]['opening'],proofs[0]['insertion_axis'],proofs[0]['bounds']),
                                    frame_box(p['opening'],p['insertion_axis'],p['bounds'])) for p in proofs):
        return {'status':'inconsistent_source_envelopes','observations':observations,'geometry_hashes':hashes},[]
    return {'status':'source_proof' if proofs else 'no_strict_interface_evidence',
            'observations':observations,'geometry_hashes':hashes,'proofs':proofs},proofs


def graph_witness(mid,hid,m,h,w,base):
    # Same compact format and validator as production; never widen the
    # through-slab bounds, radial tolerance, occupancy or collision gate.
    index={'format':'nominal-mechanical-seats-v1',
           'boxes':{mid:base.boxes[mid],hid:frame_box(h['opening'],h['insertion_axis'],h['bounds'])},
           'male_interfaces':{mid:[{k:m[k] for k in ('anchor','outward')}]},
           'hole_interfaces':{hid:[{k:h[k] for k in ('opening','insertion_axis')}]},
           'pairs':[[mid,hid,'pin',0,0]]}
    if hid in base.boxes or hid in D4_SCOPED_STUD_IDS or hid in verified_aliases(): return None,['already_active']
    try: ctx=MechanicalProfiles(json.loads(json.dumps(index)))
    except ValueError as exc: return None,[str(exc)]
    a=node('a',mid);b=node('b',hid,pose_of(w,'pin'))
    def graph(nodes): return analyze(nodes,research_mechanics=ctx)
    r=graph([a,b])
    if r['result']!='pass' or len(r['edges'])!=1 or r['edges'][0]['type']!='nominal_pin_seat':
        return None,sorted({f['code'] for f in r['findings']})
    replay_pair('pin',m,h,w) # 24 world orientations, exact seat/occupancy negatives
    world=Pose((17,-33,41),(1,0,0,0,0,-1,0,1,0))
    require(graph([node('a',mid,world.compose(a.pose)),node('b',hid,world.compose(b.pose))])['result']=='pass','rotated graph failed')
    axis=apply(b.pose.rotation,h['insertion_axis']); lateral=axis_frame(axis)[0];q=sqrt(.5)
    negatives=[Pose(add(b.pose.position,scale(axis,4)),b.pose.rotation),Pose(add(b.pose.position,lateral),b.pose.rotation),
               rotate_at_opening(b.pose,h,(1,0,0,0,0,-1,0,1,0)),rotate_at_opening(b.pose,h,(q,0,q,0,1,0,-q,0,q))]
    require(all(graph([a,node('b',hid,p)])['result']!='pass' for p in negatives),'wrong seat passed')
    require(graph([a,b,node('c',mid)])['result']!='pass','duplicate pin passed')
    return {'male':mid,'receiver':hid,'male_proof':m,'receiver_proof':h,'witness':w,
            'index':index,'checks':{'graph_positive':2,'graph_negative':5,'nominal_world_poses':24}},[]


def compact_projection(accepted):
    projection = {k:[{j:c[j] for j in ('male','receiver','index','witness','checks')} for c in v]
                  for k,v in sorted(accepted.items())}
    # Source geometry returns tuples, whereas archived JSON contains lists.
    # Compare exactly in the persisted representation, without rounding or
    # relaxing any coordinate, witness or geometry requirement.
    return json.loads(json.dumps(projection, allow_nan=False))


def prepare_index(base,accepted,record_sha256):
    """Append every proven nominal seat; reuse the current compact format."""
    index=deepcopy(base)
    for hid,rows in sorted(accepted.items()):
        require(hid not in index['boxes'] and rows,'non-new receiver or empty evidence')
        for row in rows:
            mid=row['male'];candidate=row['index']
            require(row['receiver']==hid and row['checks']=={'graph_negative':5,'graph_positive':2,'nominal_world_poses':24},'incomplete source graph evidence')
            require(candidate['pairs']==[[mid,hid,'pin',0,0]] and candidate['boxes'][mid]==index['boxes'][mid],'source counterpart drift')
            m=candidate['male_interfaces'][mid][0];h={**candidate['hole_interfaces'][hid][0],'length':20}
            mi=index['male_interfaces'][mid].index(m)
            b=candidate['boxes'][hid]
            require(hid not in index['boxes'] or index['boxes'][hid]==b,'receiver box drift')
            index['boxes'][hid]=b;hs=index['hole_interfaces'].setdefault(hid,[])
            if h not in hs: hs.append(h)
            pair=[mid,hid,'pin',mi,hs.index(h)]
            require(pair not in index['pairs'],'duplicate source seat')
            index['pairs'].append(pair)
    index['source_extensions']=[{'stage':'D5D','record_sha256':record_sha256,'added_ids':sorted(accepted)}]
    return index


def activation_evidence():
    return json.loads((ROOT/'docs/evidence/dev016d-d5d-activation-evidence.json').read_text())


def verify_activation(summary,accepted):
    evidence=activation_evidence()
    require(summary==evidence['summary'] and compact_projection(accepted)==evidence['accepted'],'source activation evidence drift')
    index=prepare_index(d3c_index(),evidence['accepted'],summary['record_sha256'])
    require(index==json.loads((ROOT/'catalog/verified-mechanical-seats.json').read_text()),'committed activation index differs from actual source')
    return index


def stepped_mouth(f):
    # Reuse the established upright stud-mouth predicate. The R4 step
    # is not an allowed engagement region, and a pin hole is not a stud
    # receiver without the independent existing geometry and graph proof.
    return (f.get('kind')=='pin_hole' and mouth(f) and f['sections'][0][0]=='round'
            and {4,6}<={s[1] for s in f['sections'] if s[0]=='round'})


def stepped_scope_from_archive(archive,snapshot):
    with ZipFile(archive) as z:
        c1=json.loads(z.read('full/mechanical-wheel-evidence.json'))
    require(digest(c1)==C1,'stepped source lineage drift')
    active=active_ids();w=weights(snapshot)
    ids=sorted(k for k,r in c1['records'].items()
               if k not in active and classify(r)=='round_receiver'
               and metadata_bucket(receivers(r))=='stepped_round_r6_r4')
    selected=[k for k in ids if any(stepped_mouth(f) for f in receivers(c1['records'][k]))]
    return {'family_ids':len(ids),'family_inventory_units':sum(w[k] for k in ids),
            'family_ids_sha256':digest(ids),'selected_ids':selected,'selected_ids_sha256':digest(selected),
            'selected_inventory_units':sum(w[k] for k in selected),
            'scope':'Existing upright authored R6 mouth with R4 deeper section; not physical fit or activation'}


def run_stepped(parts,gz,sz,names,w,output):
    from ldraw.part_geometry import clear_part_geometry_cache
    scope=activation_evidence()['r6r4_scope'];selected=scope['selected_ids']
    require(digest(selected)==scope['selected_ids_sha256'] and len(selected)==42
            and sum(w[k] for k in selected)==213 and not set(selected)&active_ids(),'stepped scope drift')
    reader=Reader(sz,gz,members(sz,'shadow/',32*1024*1024),names)
    records={}
    for i,k in enumerate(selected):
        if i%16==0: clear_part_geometry_cache(parts);reader.cache.clear()
        try:
            g=parts.geometry(k.removesuffix('.dat'))
            fs=list(map(feature_record,g.connection_metadata.features))
            family={'status':'mechanical_candidate','mechanical_features':[r for r in fs if r['kind'] in MECHANICAL]}
            require(classify(family)=='round_receiver' and metadata_bucket(receivers(family))=='stepped_round_r6_r4'
                    and any(stepped_mouth(f) for f in receivers(family)),'fresh stepped metadata drift')
            row=compile_part(k,g,reader,gz,names,mouth_filter=stepped_mouth)
        except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
            row={'status':'unresolved_evidence','detail':str(exc)[:180]}
        records[k]={**row,'inventory_units':w[k]}
    candidates={k:r for k,r in records.items() if r['status']=='scoped_receiver_candidate'}
    summary={'scope':'D5D R6/R4 existing 4 LDU stud-mouth proof; offline only',
             'selected_ids':len(selected),'selected_inventory_units':sum(w[k] for k in selected),
             'status_counts':dict(Counter(r['status'] for r in records.values())),
             'weighted_status_counts':{s:sum(w[k] for k,r in records.items() if r['status']==s)
                                       for s in sorted({r['status'] for r in records.values()})},
             'candidate_ids':len(candidates),'candidate_inventory_units':sum(w[k] for k in candidates),
             'candidate_part_ids':sorted(candidates),'record_sha256':digest(records),
             'production_profiles_added':0}
    write_json(output/'d5d-r6r4-evidence.json',records)
    write_json(output/'d5d-r6r4-summary.json',summary)
    expected=json.loads((ROOT/'docs/evidence/dev016d-d5d-r6r4-family-results.json').read_text())
    require(summary==expected['summary'],'stepped source summary drift')
    projection={k:{j:r[j] for j in ('profile','witnesses','inventory_units')} for k,r in candidates.items()}
    require(json.loads(json.dumps(projection,allow_nan=False))==expected['candidate_profiles'],'stepped source witness drift')
    raw=prepared_index(records,{**summary,'catalog_fingerprint':CATALOG_PIN,'geometry_archive_sha256':GEOMETRY_SHA})
    require(raw==(ROOT/'catalog/verified-stepped-receivers.json').read_bytes(),'stepped source index drift')
    print('DEV016D5D_R6R4 full source activation parity PASS')
    print('DEV016D5D_R6R4_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))


def run(catalog,archive,shadow,parts_list,shadow_dir,snapshot,output):
    from ldraw.parts import Parts
    from ldraw.part_geometry import clear_part_geometry_cache
    require(catalog['source']['kind']=='official_release' and catalog['source']['fingerprint']==CATALOG_PIN,'catalog drift')
    require(sha(archive)==GEOMETRY_SHA,'geometry archive drift')
    scope=load_scope();w,selected=check_snapshot(snapshot,scope)
    parts=Parts(parts_list);parts.add_connection_shadow(shadow_dir);ctx=d3c_context()
    controls={};records={};accepted={}
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        require(sz.comment.decode('ascii')==PIN,'Shadow drift');names=members(gz,'ldraw/',2*1024*1024*1024)
        for k in scope['male_controls']:
            controls[k]=reviewed_male(parts,gz,names,k,ctx)
        for i,k in enumerate(sorted(selected)):
            if i%16==0: clear_part_geometry_cache(parts)
            try: row,proofs=receiver(parts,gz,names,k,scope)
            except (ValueError,KeyError,AssertionError,UnicodeError,RuntimeError) as exc:
                row={'status':'unresolved_evidence','detail':str(exc)[:180]};proofs=[]
            row['inventory_units']=w[k];records[k]=row
            if not proofs: continue
            passes=[];rejected=[]
            for mid,ms in sorted(controls.items()):
                for m in ms:
                    for h in proofs:
                        wit=witness(m,h)
                        if not wit:
                            rejected.append({'male':mid,'reason':'strict_pair_rejected'});continue
                        candidate,why=graph_witness(mid,k,m,h,wit,ctx)
                        if candidate: passes.append(candidate)
                        else: rejected.append({'male':mid,'reason':'graph_rejected','findings':why})
            row['pair_rejections']=rejected
            row['status']='graph_candidate' if passes else 'no_graph_witness_with_reviewed_counterpart'
            if passes: accepted[k]=passes
    require(set(records)==selected and set(accepted)<=selected,'record partition drift')
    result={'records':records,'controls':controls,'accepted':accepted}
    summary={'scope':'D5D offline 20 LDU round receiver study; not runtime',
             'family_ids':scope['family_ids'],'family_inventory_units':scope['family_inventory_units'],
             'metadata_bucket_inventory_units':scope['metadata_bucket_inventory_units'],
             'selected_ids':len(selected),'selected_inventory_units':sum(w[k] for k in selected),
             'male_controls':len(controls),'status_counts':dict(Counter(r['status'] for r in records.values())),
             'weighted_status_counts':{s:sum(w[k] for k,r in records.items() if r['status']==s)
                                       for s in sorted({r['status'] for r in records.values()})},
             'candidate_ids':len(accepted),'candidate_inventory_units':sum(w[k] for k in accepted),
             'candidate_part_ids':sorted(accepted),'candidate_pair_witnesses':sum(map(len,accepted.values())),
             'record_sha256':digest(result),'production_profiles_added':0}
    write_json(output/'d5d-round-receiver-evidence.json',result)
    write_json(output/'d5d-round-receiver-summary.json',summary)
    print('DEV016D5D_SUMMARY '+json.dumps(summary,sort_keys=True,separators=(',',':')))
    verify_activation(summary,accepted)
    print('DEV016D5D full source activation parity PASS')
    with ZipFile(archive) as gz,ZipFile(shadow) as sz:
        run_stepped(parts,gz,sz,members(gz,'ldraw/',2*1024*1024*1024),w,output)


def selftest():
    scope=load_scope()
    evidence=activation_evidence()
    verify_activation(evidence['summary'],evidence['accepted'])

    def source_sequences(value):
        if isinstance(value,dict):
            return {k:source_sequences(v) for k,v in value.items()}
        if isinstance(value,list):
            return tuple(source_sequences(v) for v in value)
        return value

    # Reproduce the live-source vs persisted-JSON failure. A genuine change
    # must still fail; normalization is not a geometric tolerance.
    live=source_sequences(evidence['accepted'])
    assert compact_projection(live)==evidence['accepted']
    verify_activation(evidence['summary'],live)
    changed=deepcopy(evidence['accepted'])
    first=next(iter(changed.values()))[0]
    first['witness']['hole_pose_relative_pin']['position'][0]+=1
    try:
        verify_activation(evidence['summary'],source_sequences(changed))
    except ValueError as exc:
        assert str(exc)=='source activation evidence drift'
    else:
        raise AssertionError('changed source coordinate admitted')
    assert len(set(scope['centered_targets'])|set(scope['endpoint_targets']))==144
    f={'kind':'pin_hole','role':'female','source':'ldcad_shadow','confidence':1,'centered':False,
       'occupied':False,'group':None,'caps':'none','freedoms':['rotate','slide'],'sections':HOLE_PROFILE,
       'axis':(0,0,-1),'position':(3,4,10),'length':20}
    assert eligible(f) and frames(f,(3,4,0))==[((3,4,0),(0,0,-1))]
    center=dict(f,centered=True,position=(3,4,0))
    assert frames(center,(3,4,0))==[((3,4,0),(0,0,-1)),((3,4,0),(0,0,1))]
    for bad in (dict(f,caps='one'),dict(f,freedoms=['rotate']),dict(f,occupied=True),dict(f,group='x'),
                dict(f,confidence=.9),dict(f,sections=[('round',6,20,False)])):
        assert not eligible(bad)
    assert metadata_bucket([dict(f,sections=[('round',6,4,False),('round',4,8,False)])])=='stepped_round_r6_r4'
    step=dict(f,axis=(0,-1,0),freedoms=['rotate'],sections=[('round',6,4,False),('round',4,8,False)])
    assert stepped_mouth(step) and not stepped_mouth(dict(step,freedoms=['rotate','slide']))
    assert not stepped_mouth(dict(step,axis=(0,1,0))) and not stepped_mouth(dict(step,sections=[('round',4,8,False),('round',6,4,False)]))
    # Existing real compact pin pair and exact graph.
    ctx=runtime_context();mid,hid=next((m,h) for (m,h),rows in ctx.pairs.items() if any(r[0]=='pin' for r in rows))
    family,m,h,row=next(r for r in ctx.pairs[mid,hid] if r[0]=='pin')
    assert analyze([node('a',mid),node('b',hid,pose_of(row,family))],research_mechanics=ctx)['result']=='pass'
    print('DEV016D5D exact midpoint, unchanged metadata and existing graph tests PASS')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('catalog','geometry','shadow','parts-list','shadow-dir','snapshot','output','c5-archive'):
        p.add_argument('--'+n,type=Path)
    a=p.parse_args();selftest()
    if a.c5_archive:
        require(a.snapshot is not None,'archive replay needs frozen snapshot')
        snapshot=json.loads(a.snapshot.read_text());check_snapshot(snapshot,load_scope())
        require(scope_from_archive(a.c5_archive,snapshot)==load_scope(),'archived round receiver scope differs')
        require(stepped_scope_from_archive(a.c5_archive,snapshot)==activation_evidence()['r6r4_scope'],'archived stepped scope differs')
        print('DEV016D5D archived catalogue and R6/R4 partition replay PASS')
    if a.geometry:
        require(all(getattr(a,n.replace('-','_')) for n in ('catalog','shadow','parts-list','shadow-dir','snapshot','output')),'missing source inputs')
        run(json.loads(a.catalog.read_text()),a.geometry,a.shadow,a.parts_list,a.shadow_dir,json.loads(a.snapshot.read_text()),a.output)
