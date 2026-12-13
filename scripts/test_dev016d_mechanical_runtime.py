#!/usr/bin/env python3
"""D3C actual default graph and package CLI acceptance (no offline injection)."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import os
from assembly_graph import PhysicalPart, analyze, Limits
from connection_profiles import ACTIVE_PART_IDS, Pose, apply, part_support
from mechanical_profiles import runtime_context, pair_poses, pose_of, add, scale

ROOT=Path(__file__).resolve().parents[1]

def selftest():
    ctx=runtime_context()
    assert len(ctx.boxes)==289 and len(ACTIVE_PART_IDS|ctx.boxes.keys())==2534
    assert part_support('2780.dat')['status']=='unsupported'
    count=0
    for (mid,hid),rows in ctx.pairs.items():
        for family,m,h,row in rows:
            a=PhysicalPart(('a',),mid,Pose());b=PhysicalPart(('b',),hid,pose_of(row,family))
            g=analyze([a,b]);assert g['result']=='pass' and len(g['edges'])==1 and g['edges'][0]['type']=='nominal_'+family+'_seat',(mid,hid)
            # Reuse actual default graph for negative placement and occupancy.
            axis=apply(b.pose.rotation,h['insertion_axis'])
            gap=PhysicalPart(('b',),hid,Pose(add(b.pose.position,scale(axis,4)),b.pose.rotation))
            assert analyze([a,gap])['result']!='pass',(mid,hid,'gap')
            assert analyze([a,b,PhysicalPart(('c',),mid,Pose())])['result']!='pass',(mid,hid,'duplicate')
            count+=1
    assert count==1784
    from dev016d_mechanical_seats import rotate_at_opening
    from mechanical_profiles import axis_frame
    from math import sqrt
    evidence=json.loads((ROOT/'docs/evidence/dev016d-d5d-activation-evidence.json').read_text())
    new=0
    for hid,rows in evidence['accepted'].items():
        assert part_support(hid)['mechanical_evidence']=='D5D approved nominal mechanical index'
        for c in rows:
            mid=c['male'];a=PhysicalPart(('a',),mid,Pose());b=PhysicalPart(('b',),hid,pose_of(c['witness'],'pin'))
            assert analyze([a,b])['result']=='pass'
            h=c['index']['hole_interfaces'][hid][0];axis=apply(b.pose.rotation,h['insertion_axis']);q=sqrt(.5)
            for p in (Pose(add(b.pose.position,axis_frame(axis)[0]),b.pose.rotation),
                      rotate_at_opening(b.pose,h,(1,0,0,0,0,-1,0,1,0)),rotate_at_opening(b.pose,h,(q,0,q,0,1,0,-q,0,q))):
                assert analyze([a,PhysicalPart(('b',),hid,p)])['result']!='pass'
            world=Pose((17,-33,41),(1,0,0,0,0,-1,0,1,0))
            assert analyze([PhysicalPart(('a',),mid,world.compose(a.pose)),PhysicalPart(('b',),hid,world.compose(b.pose))])['result']=='pass'
            new+=1
    assert new==5
    assert all(part_support(k)['status']=='unsupported' for k in evidence['graph_rejected_ids']+evidence['unresolved_ids'])
    print('DEV016D5D five activated seats: default graph and source negatives PASS')
    assert pair_poses(['3673.dat','10197.dat']) and not pair_poses(['2780.dat','10197.dat'])
    print('DEV016D3C default mechanical graph PASS: 1784 positives, 3568 negative checks')


def check_cli(runtime,flat,workspace,template,full=False):
    """Use actual ZIP resources and existing CLI; no special delivery gate."""
    catalog=runtime/('assets/catalog.json' if flat else 'catalog/catalog.json')
    if json.loads(catalog.read_text())['source']['kind']!='official_release':
        return {'scope':'fixture_not_run','positive':0,'negative':0,'cli_calls':0}
    e=json.loads((ROOT/'docs/evidence/dev016d-d3b-final-results.json').read_text())
    cases=e['graph']['mixed_examples']+e['acceptance']['examples']
    if not full:
        cases=[cases[0],next(x for x in cases if x.get('kind')=='opposite_pin_halves')]
    extension=json.loads((ROOT/'docs/evidence/dev016d-d5d-activation-evidence.json').read_text())['accepted']
    added=[{'kind':'d5d_receiver','parts':[{'part':row['male'],'position':[0,0,0],'rotation':[1,0,0,0,1,0,0,0,1]},
                 {'part':hid,**row['witness']['hole_pose_relative_pin']}]} for hid,rows in extension.items() for row in rows]
    cases+=added if full else added[:1]
    workspace.mkdir(parents=True,exist_ok=True)
    results={'scope':'actual_nominal_runtime_cli','positive':0,'negative':0,'cli_calls':0}
    def run(script,*args,expected=0):
        p=subprocess.run([sys.executable,'-B',str(runtime/'scripts'/script),*map(str,args)],cwd=workspace,
                         env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=60)
        assert p.returncode==expected,(script,p.returncode,p.stdout,p.stderr)
        results['cli_calls']+=1
    base=json.loads(template.read_text())
    for i,case in enumerate(cases):
        model=copy.deepcopy(base);part=model['submodels'][0]['parts'][0];rows=[]
        for j,r in enumerate(case['parts']):
            q=copy.deepcopy(part);q.update(instance_id=f'p{j+1:03}',ldraw_part=r['part'])
            q['placement']={'position':dict(zip('xyz',r['position'])),'rotation':r['rotation']};rows.append(q)
        sm=model['submodels'][0];sm['parts']=rows;sm['build_steps']=[[q['instance_id']] for q in rows]
        f=workspace/f'd3c-{i}.json';report=workspace/f'd3c-{i}-report.json';out=workspace/f'd3c-{i}.ldr'
        f.write_text(json.dumps(model));run('validate_model.py',f,catalog,'--report',report)
        d=json.loads(report.read_text());assert d['checks']['sequence_connectivity']=='passed' and len(d['buildability']['edges'])==len(rows)-1
        run('export_validated_model.py',f,catalog,out,'--format','ldr')
        assert out.read_text().count('0 STEP')==len(rows)-1 and all(r['part'] in out.read_text() for r in case['parts'])
        out.unlink();results['positive']+=1
        # Both a disconnected part and an overlapping duplicate must fail export.
        for variant in ('gap','duplicate'):
            bad=copy.deepcopy(model);s=bad['submodels'][0]
            if variant=='gap':s['parts'][-1]['placement']['position']['x']+=1000
            else:
                q=copy.deepcopy(s['parts'][-1]);q['instance_id']='p004';s['parts'].append(q);s['build_steps'].append(['p004'])
            f.write_text(json.dumps(bad));run('validate_model.py',f,catalog,'--report',report,expected=1)
            assert json.loads(report.read_text())['result']!='pass'
            run('export_validated_model.py',f,catalog,out,'--format','ldr',expected=1)
            assert not out.exists();results['negative']+=1
    return results


if __name__=='__main__': selftest()
